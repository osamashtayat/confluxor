#!/usr/bin/env python3
"""Reconcile offline distribution evidence without publishing or reading credentials."""

import argparse
import base64
import hashlib
import json
import re
import struct
import subprocess
import sys
import tarfile
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path, PurePosixPath
from urllib.parse import urlsplit

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "distribution"))
import https_library as native_https


LOCKS = {
    "frontend/portal/package-lock.json": "portal runtime inputs and build/test tools",
    "tools/browser-verification/package-lock.json": "browser verification only",
    "web/package-lock.json": "website build/runtime inputs, outside the product packages",
}
CRYPTO = {
    "management-tls": ["Kestrel", "TLS", "hostname", "OS runtime"],
    "provider-tls": ["TLS", "hostname", "certificate pin", "revocation"],
    "database-trust": ["TLS", "VerifyFull", "SCRAM-SHA-256", "Npgsql"],
    "oidc": ["OAuth PKCE S256", "RS256", "PS256", "issuer and key pinning"],
    "provider-authority": ["ES256", "SHA-256", "signed intent and charge"],
    "aws-authentication": ["Signature Version 4", "HMAC-SHA-256"],
    "github-ingestion": ["HMAC-SHA-256", "fixed-time signature comparison"],
    "integrity": ["SHA-256", "Git object identifiers"],
    "hybrid-tls": ["TLS 1.3", "X25519MLKEM768", "OpenSSL"],
    "recovery-archive": ["CMS", "recipient certificates", "content encryption"],
}
CRYPTO_KEYWORDS = {
    "management-tls": ("SslProtocols", "HttpsConnectionAdapterOptions"),
    "provider-tls": ("RevocationMode", "CertificateRevocationCheckMode"),
    "database-trust": ("VerifyFull", "SCRAM-SHA-256"),
    "oidc": ("RS256", "PS256", "code_challenge_method"),
    "provider-authority": ("ES256", "final-native-charge"),
    "aws-authentication": ("AWS4-HMAC-SHA256",),
    "github-ingestion": ("X-Hub-Signature-256",),
    "integrity": ("SHA256.HashData", ".sha256"),
    "hybrid-tls": ("X25519MLKEM768",),
    "recovery-archive": ("EncryptedCms", "EnvelopedCms", "aes256"),
}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def read_json(path):
    return json.loads(path.read_bytes(), object_pairs_hook=unique_object)


def unique_object(pairs):
    result = dict(pairs)
    require(len(result) == len(pairs), "Duplicate JSON property")
    return result


def relative(path):
    value = PurePosixPath(path)
    require(value.parts and not value.is_absolute() and ".." not in value.parts and value.as_posix() == path,
            "Noncanonical package path")
    return value


def git(repo, *arguments, accepted=(0,)):
    result = subprocess.run(["git", "-C", str(repo), *arguments], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    require(result.returncode in accepted, "Git input could not be read at the exact revision")
    return result.stdout


def git_bytes(repo, revision, path):
    relative(path)
    return git(repo, "show", f"{revision}:{path}")


def referenced_file(root, item):
    path = root.joinpath(*relative(item["path"]).parts)
    require(path.resolve() == path and path.is_file() and path.stat().st_size == item["size"] and
            digest(path) == item["sha256"], "Package payload or manifest hash differs")
    return path


def portable_artifacts(payload, manifest):
    records = []
    for artifact in manifest["artifacts"]:
        path = referenced_file(payload / "artifacts", artifact)
        if path.name.endswith(".tar.gz"):
            name = path.name.removesuffix(".tar.gz")
            version = re.escape(manifest["version"])
            parts = re.fullmatch(rf"confluxor-(cli|runtime)-{version}-(linux-arm64|osx-arm64)", name)
            require(parts is not None, "Unexpected portable product or RID")
            root = payload / parts[1] / parts[2]
            expected = {member.relative_to(root).as_posix(): digest(member) for member in root.rglob("*") if member.is_file()}
            seen = {}
            with tarfile.open(path, "r|gz") as archive:
                for member in archive:
                    entry = relative(member.name)
                    require(len(entry.parts) > 1 and entry.parts[0] == name and member.isfile(),
                            "Unexpected archive entry or nonregular payload")
                    key = PurePosixPath(*entry.parts[1:]).as_posix()
                    require(key in expected and key not in seen, "Unknown or duplicate portable archive member")
                    with archive.extractfile(member) as stream:
                        seen[key] = hashlib.file_digest(stream, "sha256").hexdigest()
            require(seen == expected, "Portable archive contents differ from staged artifact")
            records.append({**artifact, "scope": "portable bundle", "members": seen})
            continue
        require(path.suffix == ".nupkg", "Unexpected distribution artifact format")
        with zipfile.ZipFile(path) as archive:
            names = [entry.filename for entry in archive.infolist() if not entry.is_dir()]
            require(len(set(names)) == len(names), "Duplicate package entry")
            for name in names:
                relative(name)
            nuspec, = [name for name in names if "/" not in name and name.endswith(".nuspec")]
            metadata = ET.fromstring(archive.read(nuspec)).find("{*}metadata")
            require(metadata is not None and metadata.findtext("{*}id") == "Confluxor.Engineer.Cli" and
                    metadata.findtext("{*}version") == manifest["version"], "Tool package identity differs")
            licenses = metadata.find("{*}license")
            graph, = [name for name in names if name.endswith(".deps.json")]
            graph_input = json.loads(archive.read(graph), object_pairs_hook=unique_object)
            target = graph_input["runtimeTarget"]["name"]
            members = {name: hashlib.sha256(archive.read(name)).hexdigest() for name in names}
            records.append({**artifact, "scope": "framework-dependent CLI tool", "members": members,
                            "dependencies": [data.attrib for data in metadata.findall(".//{*}dependency")],
                            "resolvedLibraries": graph_input["targets"][target],
                            "license": licenses.text if licenses is not None else None,
                            "hasDebugSymbols": any(name.endswith(".pdb") for name in names)})
    require(len(records) == 5, "Expected four portable bundles and one CLI tool package")
    return records


def native_packages(directory, payload, source, readback, cache):
    manifest = read_json(directory / "native-packages.json")
    outputs = {}
    for line in readback.read_text().splitlines():
        match = re.fullmatch(r"([a-zA-Z0-9_.-]+) ([a-f0-9]{64}) ([0-9]+) source payload files verified", line)
        require(match is not None and match[1] not in outputs, "Invalid or duplicate independent package readback")
        outputs[match[1]] = (match[2], int(match[3]))
    rows = []
    wanted = {(platform, product) for platform in ("linux-arm64", "osx-arm64") for product in ("cli", "runtime")}
    for record in manifest["packages"]:
        artifact = referenced_file(directory, record["artifact"])
        receipt_path = artifact.with_name(artifact.name + ".receipt.json")
        dimensions = record["rid"], record["product"]
        require(dimensions in wanted and record["sourceRevision"] == source and
                digest(receipt_path) == record["receiptSha256"], "Native package receipt provenance differs")
        producer_root = payload / record["product"] / record["rid"]
        producer_path = producer_root / "distribution.json"
        producer = read_json(producer_path)
        require(record["producerManifestSha256"] == digest(producer_path) and
                all(producer[key] == record[key] for key in ("sourceRevision", "rid", "product", "version")),
                "Native package producer provenance differs")
        expected = {referenced_file(producer_root, item) for item in producer["files"]}
        observed = {path for path in producer_root.rglob("*") if path.is_file() and path != producer_path}
        require(expected == observed and len(expected) == len(producer["files"]),
                "Staged package has a missing, duplicate or unexpected file")
        receipt = read_json(receipt_path)
        require(all(receipt[key] == record[key] for key in (
            "sourceRevision", "producerManifestSha256", "rid", "product", "artifact", "signature", "format")),
            "Native package metadata differs from receipt")
        require(outputs.pop(artifact.name, None) == (record["artifact"]["sha256"], len(expected) + 1),
                "Independent extraction receipt differs from the producer file count or native package digest")
        notices = {}
        for item in producer["files"]:
            parts = relative(item["path"]).parts
            if len(parts) > 3 and parts[0] == "third-party":
                identity = f"{parts[1]}/{parts[2]}"
                notices.setdefault(identity, {})["/".join(parts[3:])] = item["sha256"]
        package_inputs = [{"identity": name, "packagedNoticeFiles": files,
                           "evidence": nuget_evidence(cache, name, {"type": "package"})}
                          for name, files in sorted(notices.items())]
        wanted.remove(dimensions)
        rows.append({**record, "extractedPayloadFiles": len(expected) + 1, "packagedNoticeComponents": package_inputs})
    require(not wanted and not outputs, "Missing package or unexpected readback for the selected ARM64 reference artifacts")
    return sorted(rows, key=lambda row: (row["rid"], row["product"]))


def nuget_evidence(cache, identity, library):
    name, version = identity.rsplit("/", 1)
    if library["type"] == "project":
        return {"license": "LicenseRef-Confluxor-Public-1.1", "basis": "tracked product source"}
    name = name.removeprefix("runtimepack.").lower()
    folder = cache / name / version.lower()
    archive = folder / f"{name}.{version.lower()}.nupkg"
    if not archive.is_file():
        return {"license": None, "basis": "package archive unavailable"}
    with archive.open("rb") as stream:
        archive_hash = base64.b64encode(hashlib.file_digest(stream, "sha512").digest()).decode("ascii")
    hash_file = archive.with_name(archive.name + ".sha512")
    require(hash_file.is_file() and hash_file.read_text().strip() == archive_hash,
            f"Raw NuGet archive digest differs for {identity}")
    # Signed NuGet packages can have a different restore content hash from
    # the full archive digest. Compare each hash to its own provenance.
    expected = library.get("sha512", "").removeprefix("sha512-")
    content_hash = read_json(folder / ".nupkg.metadata").get("contentHash")
    require(not expected or expected == content_hash, f"NuGet restore content hash differs for {identity}")
    with zipfile.ZipFile(archive) as package:
        specifications = [entry for entry in package.namelist() if entry.endswith(".nuspec") and "/" not in entry]
        require(len(specifications) == 1, "NuGet archive has ambiguous licensing metadata")
        specification = ET.fromstring(package.read(specifications[0])).find("{*}metadata")
        require(specification is not None and specification.findtext("{*}id", "").lower() == name and
                specification.findtext("{*}version") == version, "NuGet manifest identity differs")
        license_node = specification.find("{*}license")
        notices = {entry: hashlib.sha256(package.read(entry)).hexdigest()
                   for entry in package.namelist()
                   if "/" not in entry and any(term in entry.lower() for term in ("license", "notice", "copyright"))}
        license_value = license_node.text if license_node is not None and license_node.get("type") == "expression" else None
        return {"license": license_value, "notices": notices, "archiveSha512": archive_hash, "restoreContentHash": content_hash,
                "basis": "local archive digest and restore metadata",
                "sourceDeclaredSha512": bool(library.get("sha512"))}


def resolved_graphs(payload, cache):
    expected = {
        path
        for rid in ("linux-arm64", "osx-arm64")
        for path in (
            f"cli/{rid}/confluxor.deps.json",
            f"runtime/{rid}/Confluxor.Worker.deps.json",
            f"runtime/{rid}/host/ConfluxorHost.deps.json",
            f"runtime/{rid}/database/DatabaseOperations.deps.json",
        )
    }
    expected.update({
        "runtime/osx-arm64/chatgpt/setup/Confluxor.SenderSetup.deps.json",
        "runtime/osx-arm64/chatgpt/package/guard/Confluxor.CredentialGuard.deps.json",
        "runtime/osx-arm64/chatgpt/package/certificate-lists/confluxor-certificate-lists.deps.json",
        "runtime/osx-arm64/chatgpt/package/sender/Confluxor.Worker.deps.json",
    })
    paths = sorted(payload.rglob("*.deps.json"))
    require({path.relative_to(payload).as_posix() for path in paths} == expected,
            "Missing or unexpected dependency graph in the reference payloads")
    results = []
    for path in paths:
        doc = read_json(path)
        target = doc["runtimeTarget"]["name"]
        target_nodes = doc["targets"][target]
        libraries = doc["libraries"]
        require(set(target_nodes) <= set(libraries), "Dependency graph contains an undeclared assembly component")
        components = []
        for name, node in sorted(target_nodes.items()):
            edges = sorted(f"{dependency}/{version}" for dependency, version in node.get("dependencies", {}).items())
            require(set(edges) <= set(target_nodes), "Dependency graph points outside the resolved runtime graph")
            components.append({"identity": name, "kind": libraries[name]["type"], "dependencies": edges,
                               "runtimeAssets": sorted(node.get("runtime", {})), "nativeAssets": sorted(node.get("native", {})),
                               "evidence": nuget_evidence(cache, name, libraries[name])})
        producer_path = path.with_name(path.name.removesuffix(".deps.json") + ".dependencies.json")
        producer = read_json(producer_path)
        require(producer["runtimeTarget"] == target, "Published producer runtime target differs")
        host = producer["sdkAppHost"]
        if host is not None:
            rid = target.rsplit("/", 1)[-1]
            require(host["name"] == f"Microsoft.NETCore.App.Host.{rid}" and
                    re.fullmatch(r"[a-f0-9]{64}", host["templateSha256"]),
                    "Invalid SDK apphost provenance")
        results.append({"path": path.relative_to(payload).as_posix(), "sha256": digest(path),
                        "producer": {"path": producer_path.relative_to(payload).as_posix(),
                                     "sha256": digest(producer_path)},
                        "target": target, "components": components, "sdkAppHost": host})
    return results


def https_library(repo, revision, payload):
    """The ChatGPT sender's native library, which no NuGet graph names. None when this package has none."""
    folder = payload / "runtime/osx-arm64/chatgpt/package/transport"
    # The installer also treats an empty folder as a package without the library.
    if not folder.is_symlink() and (not folder.exists() or folder.is_dir() and not any(folder.iterdir())):
        return None
    require(folder.is_dir() and not folder.is_symlink(), "HTTPS library is not in a real folder")
    record = native_https.checked_folder(folder)
    pins = json.loads(git_bytes(repo, revision, "deploy/crypto/https-library.json"), object_pairs_hook=unique_object)
    bridge = hashlib.sha256(git_bytes(repo, revision, "deploy/crypto/hybrid-curl.c")).hexdigest()
    require(record["inputs"] == pins and record["bridgeSourceSha256"] == bridge,
            "HTTPS library was built from other inputs than this revision names")
    return {"path": folder.relative_to(payload).as_posix(), "files": record["files"], "bridgeSourceSha256": bridge,
            "root": pins["root"],
            "components": [{**{key: item[key] for key in ("name", "version", "url", "sha256", "license")},
                            "licenseTextSha256": digest(folder / "third-party" / item["name"] / item["version"] / "LICENSE.txt")}
                           for item in pins["sources"]]}


def npm_target(packages, parent, dependency):
    relative(dependency)
    require(re.fullmatch(r"(?:@[\w.-]+/)?[\w.-]+", dependency) is not None, "Unsupported npm dependency name")
    root = PurePosixPath(parent)
    for directory in (root, *root.parents):
        if directory.name == "node_modules":
            continue
        candidate = str(directory / "node_modules" / dependency)
        if candidate in packages:
            return candidate
    return None


def lock_graph(repo, commit, path, scope):
    raw = git_bytes(repo, commit, path)
    lock = json.loads(raw, object_pairs_hook=unique_object)
    require(lock["lockfileVersion"] == 3, "Unsupported npm lockfile version")
    packages = lock["packages"]
    result = []
    unresolved = []
    for location, node in sorted(packages.items()):
        if location:
            relative(location)
        effective = {}
        for kind in ("dependencies", "devDependencies", "optionalDependencies", "peerDependencies"):
            for name in sorted(node.get(kind, {})):
                resolution = npm_target(packages, location, name)
                if resolution is None:
                    optional = kind == "optionalDependencies" or (
                        kind == "peerDependencies" and node.get("peerDependenciesMeta", {}).get(name, {}).get("optional"))
                    require(optional, "Required npm lockfile dependency is unresolved")
                    unresolved.append({"from": location, "name": name, "kind": kind})
                else:
                    effective.setdefault(kind, {})[name] = resolution
        upstream = urlsplit(node.get("resolved", ""))
        # Never export a private registry/path/credential from a lockfile.
        public_url = upstream.geturl() if (upstream.scheme, upstream.netloc) == ("https", "registry.npmjs.org") and not (
            upstream.query or upstream.fragment) else None
        result.append({"path": location, "name": node.get("name") or (
            location.rsplit("node_modules/", 1)[-1] if location else lock["name"]),
            "version": node.get("version"), "license": node.get("license"), "integrity": node.get("integrity"),
            "registry": public_url, "development": node.get("dev", False), "edges": effective})
    return {"path": path, "sha256": hashlib.sha256(raw).hexdigest(), "scope": scope,
            "packages": result, "unresolvedOptional": unresolved}


def available_crypto_boundaries(repo, revision):
    result = []
    for boundary, tokens in CRYPTO_KEYWORDS.items():
        references = set()
        for token in tokens:
            output = git(repo, "grep", "-l", "-F", "-e", token, revision, "--", "src", "scripts", "deploy", accepted=(0, 1))
            references.update(line.partition(":")[2] for line in output.decode().splitlines())
        result.append({"boundary": boundary, "mechanismsForReview": CRYPTO[boundary],
                       "scope": "source capability only", "observedSources": [
                           {"path": path, "sha256": hashlib.sha256(git_bytes(repo, revision, path)).hexdigest()}
                           for path in sorted(references)]})
    return result



def native_subscription_ingress(repo, revision, payload, version, sbom):
    source = "deploy/native/subscription-ingress.swift"
    executable = "Confluxor.SubscriptionIngress"
    rid = "osx-arm64"
    product = "runtime"
    root = payload / product / rid
    producer = root / "distribution.json"
    items = [item for item in read_json(producer)["files"] if item["path"] == executable]
    if not items and not git(repo, "ls-tree", revision, "--", source):
        return None

    # These exact files establish the source controls and the opt-in producer
    # path. The existing package and archive verification establishes byte
    # correspondence, not compiler reproducibility or deployed trust.
    anchors = {
        source: (
            b"import CryptoKit", b"import Network", b"import Security",
            b"set_min_tls_protocol_version(tls.securityProtocolOptions, .TLSv13)",
            b"set_max_tls_protocol_version(tls.securityProtocolOptions, .TLSv13)",
            b"set_tls_resumption_enabled(tls.securityProtocolOptions, false)",
            b"SecPKCS12Import", b"kSecImportToMemoryOnly: true", b"SHA256.hash",
        ),
        "src/Confluxor.Worker/Confluxor.Worker.csproj": (
            b"PublishMacSubscriptionIngress", b"/usr/bin/xcrun swiftc",
            b"deploy/native/subscription-ingress.swift", b"$(PublishDir)Confluxor.SubscriptionIngress",
        ),
        "scripts/distribution/build.py": (
            b"-p:ConfluxorPublishMacSubscriptionIngress=true",
            b'assembly == "Confluxor.Worker" and rid.startswith("osx-")',
        ),
    }
    sources = []
    for path, markers in sorted(anchors.items()):
        raw = git_bytes(repo, revision, path)
        require(all(marker in raw for marker in markers), "Native subscription ingress source or producer controls differ")
        sources.append({"path": path, "sha256": hashlib.sha256(raw).hexdigest()})

    boundary = {
        "boundary": "native-subscription-ingress",
        "mechanismsForReview": [
            "Network.framework TLS 1.3 minimum and maximum", "TLS session resumption disabled",
            "Security.framework memory-only PKCS#12 import requested", "CryptoKit SHA-256 certificate pin",
        ],
        "scope": "source capability only",
        "observedSources": sources,
    }
    if not items:
        return boundary

    require(len(items) == 1 and items[0]["mode"] == "0755", "Native ingress executable manifest entry differs")
    item = items[0]
    artifact = referenced_file(root, item)
    with artifact.open("rb") as stream:
        header = stream.read(32)
    require(len(header) == 32, "Native subscription ingress Mach-O header is truncated")
    magic, cpu_type, _, file_type = struct.unpack_from("<IIII", header)
    require((magic, cpu_type, file_type) == (0xFEEDFACF, 0x0100000C, 2),
            "Native subscription ingress is not an ARM64 Mach-O executable")

    portable_name = f"confluxor-{product}-{version}-{rid}.tar.gz"
    portable, = [row for row in sbom["producerArtifacts"] if row["path"] == portable_name]
    native, = [row for row in sbom["nativePackages"] if row["rid"] == rid and row["product"] == product]
    require(portable["members"].get(executable) == item["sha256"] and
            native["format"] == "pkg" and native["producerManifestSha256"] == digest(producer),
            "Native ingress portable or independently verified package linkage differs")
    boundary["scope"] = "source capability and verified artifact correspondence"
    boundary["artifactEvidence"] = {
        "rid": rid,
        "product": product,
        "format": "Mach-O 64-bit ARM64 executable",
        "stagedMember": {key: item[key] for key in ("path", "sha256", "size", "mode")},
        "portableArchive": {key: portable[key] for key in ("path", "sha256")},
        "nativePackage": {key: native["artifact"][key] for key in ("path", "sha256")},
        "producerManifestSha256": native["producerManifestSha256"],
        "nativePackageReceiptSha256": native["receiptSha256"],
    }
    return boundary

def build(args):
    repo, payload, sealed, cache = (p.resolve(strict=True) for p in (args.source, args.payload, args.sealed, args.nuget_cache))
    revision = args.revision
    require(re.fullmatch("[a-f0-9]{40}", revision), "Full source commit is required")
    tree = git(repo, "rev-parse", "--verify", revision + "^{tree}").decode().strip()
    manifest_path = payload / "artifacts/distribution.json"
    manifest = read_json(manifest_path)
    require(manifest["sourceRevision"] == revision and manifest["portal"], "Distribution producer differs")
    identity = {"revision": revision, "tree": tree, "producer": digest(manifest_path),
                "nativeInventory": digest(sealed / "native-packages.json"),
                "independentPackageReadback": digest(args.package_readback)}
    sbom = {"schema": "confluxor-sbom-v1", "identity": identity, "producerArtifacts": portable_artifacts(payload, manifest),
            "nativePackages": native_packages(sealed, payload, revision, args.package_readback, cache),
            "runtimeGraphs": resolved_graphs(payload, cache),
            "javascriptLocks": [lock_graph(repo, revision, path, scope) for path, scope in LOCKS.items()],
            "notices": {path: hashlib.sha256(git_bytes(repo, revision, f"docs/legal/{path}" if path in ("LICENSE-BASE.txt", "COPYRIGHT") else path)).hexdigest()
                        for path in ("LICENSE", "LICENSE-BASE.txt", "NOTICE", "COPYRIGHT", "THIRD-PARTY-NOTICES.md")},
            "open": ["Portal/npm dependency reachability is not bundle-byte attribution.",
                     "Missing license expressions require review of packaged license terms.",
                     "CLI tool package carries debug symbols. Public provenance/privacy review remains required.",
                     "External runtime, base image, platform and install channels require exact target inventories.",
                     "Release signing, legal attribution and public disclosure approval remain separate."]}
    library = https_library(repo, revision, payload)
    if library is not None:
        sbom["httpsLibrary"] = library
    canonical = "docs/architecture/cryptographic-inventory.md"
    boundaries = available_crypto_boundaries(repo, revision)
    ingress = native_subscription_ingress(repo, revision, payload, manifest["version"], sbom)
    if ingress is not None:
        boundaries.append(ingress)
    cbom = {"schema": "confluxor-cbom-v1", "identity": identity, "canonicalSource": canonical,
            "canonicalSha256": hashlib.sha256(git_bytes(repo, revision, canonical)).hexdigest(),
            "boundaries": boundaries,
            "open": ["Source anchors are review inputs rather than proof of deployed primitives.",
                     "Exact selected algorithms, peer trust, system libraries, key custody and runtime configuration vary by deployment.",
                     "External provider and OS cryptography are outside the software artifact graph."]}
    return {"sbom.json": sbom, "cbom.json": cbom}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("operation", choices=("generate", "verify"))
    for name in ("source", "payload", "sealed", "package-readback", "nuget-cache", "output"):
        parser.add_argument("--" + name, required=True, type=Path)
    parser.add_argument("--revision", required=True)
    args = parser.parse_args()
    # Keep output paths private and durable, and reject links/escape paths.
    from os import environ, umask
    umask(0o077)
    custody = Path(environ["CONFLUXOR_ENGINEERING_CUSTODY"]).resolve(strict=True)
    root = args.output.absolute()
    require(root.resolve() == root and root != custody and root.is_relative_to(custody) and
            custody.stat().st_mode & 0o077 == 0, "Private canonical engineering custody output is required")
    result = build(args)
    if args.operation == "generate":
        root.mkdir(mode=0o700)
    for filename, value in result.items():
        raw = (json.dumps(value, indent=2, sort_keys=True, ensure_ascii=False) + "\n").encode()
        path = root / filename
        if args.operation == "generate":
            with path.open("xb") as stream:
                stream.write(raw)
        else:
            require(path.resolve(strict=True) == path and path.read_bytes() == raw,
                    "Inventory output differs from its exact inputs")
    print(f"{args.operation}: 2 inventories, {len(result['sbom.json']['runtimeGraphs'])} runtime graphs, "
          f"{len(result['sbom.json']['nativePackages'])} native packages, {len(result['cbom.json']['boundaries'])} crypto boundaries")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
