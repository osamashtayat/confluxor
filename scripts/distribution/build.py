#!/usr/bin/env python3
"""Build unsigned private Confluxor bundles from the exact committed Git tree."""

import argparse
import datetime
import gzip
import hashlib
import json
import os
from pathlib import Path
import platform
import re
import shutil
import stat
import subprocess
import sys
import tarfile
import tempfile
import xml.etree.ElementTree as ET
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
import https_library
import mac_app

ROOT = Path(__file__).resolve().parents[2]
RIDS = ("osx-arm64", "osx-x64", "linux-arm64", "linux-x64", "win-arm64", "win-x64")
NOTICE_NAMES = ("LICENSE", "LICENSE-BASE.txt", "NOTICE", "COPYRIGHT", "THIRD-PARTY-NOTICES.md")
WORKER = "src/Confluxor.Worker/Confluxor.Worker.csproj"
CLI = "tools/ConfluxorCli/ConfluxorCli.csproj"
VERSION = re.compile(r"(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)(?:-[0-9A-Za-z]+(?:[.-][0-9A-Za-z]+)*)?")
PILOT_TEMPLATES = (
    "management.launch-agent.plist.in", "management.service.in", "management-public.env.example",
)
RUNTIME_SERVICING_MINIMUM = 16
NOTICE_PATTERN = re.compile(r"^(?:licen[cs]e|notice|third[-_ ]?party[-_ ]?notices|copyright)(?:\..+)?$", re.I)
NPGSQL_LICENSE = "2e1d9cc6ed4eb7fe6fa82091846c06b4f58571a2c3b54777db6baeca10dd2d74"


def run(args, cwd, env=None, capture=False):
    return subprocess.run(
        args, cwd=cwd, env=env, check=True, text=True,
        stdout=subprocess.PIPE if capture else None,
    ).stdout


def native_rid():
    system = {"Darwin": "osx", "Linux": "linux", "Windows": "win"}.get(platform.system())
    arch = {"aarch64": "arm64", "arm64": "arm64", "amd64": "x64", "x86_64": "x64"}.get(
        platform.machine().lower()
    )
    rid = f"{system}-{arch}"
    if rid not in RIDS:
        raise ValueError("Unsupported build host. Specify a supported --rid.")
    return rid


def file_digest(path, algorithm="sha256"):
    digest = hashlib.new(algorithm)
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def write_json(path, value):
    with path.open("w", encoding="utf-8", newline="\n") as stream:
        json.dump(value, stream, indent=2, sort_keys=True)
        stream.write("\n")


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def regular_files(directory):
    for path in sorted(directory.rglob("*")):
        if path.is_symlink() or not (path.is_file() or path.is_dir()):
            raise ValueError(f"Unexpected link or special file in {directory.name}: {path.name}")
        if path.is_file():
            yield path


def bundle_mode(path):
    if path.name in {"confluxor", "Confluxor.Worker", "ConfluxorHost", "DatabaseOperations",
                     "local-identity-signer", "local-portal", "Confluxor", "Confluxor.SubscriptionIngress",
                     "Confluxor.SenderSetup", "Confluxor.CredentialGuard", "confluxor-certificate-lists"}:
        return 0o755
    if path.suffix in {".sh", ".command"} and (os.name == "nt" or path.stat().st_mode & stat.S_IXUSR):
        return 0o755
    return 0o644


def inventory(directory, mode=None):
    return [
        {
            "path": path.relative_to(directory).as_posix(),
            "sha256": file_digest(path),
            "size": path.stat().st_size,
            "mode": format(mode(path) if mode else stat.S_IMODE(path.stat().st_mode), "04o"),
        }
        for path in regular_files(directory)
    ]


def source_snapshot(revision, source, scratch):
    snapshot = scratch / "source.tar"
    with snapshot.open("wb") as handle:
        subprocess.run(
            ["git", "archive", "--format=tar", revision],
            cwd=ROOT, check=True, stdout=handle,
        )
    with tarfile.open(snapshot) as archive:
        for entry in archive:
            name = Path(entry.name)
            if name.is_absolute() or ".." in name.parts or not (entry.isfile() or entry.isdir()):
                raise ValueError(f"Unexpected Git archive member: {entry.name}")
            destination = source / name
            if entry.isdir():
                destination.mkdir(parents=True, exist_ok=True)
                continue
            destination.parent.mkdir(parents=True, exist_ok=True)
            with archive.extractfile(entry) as stream, destination.open("xb") as target:
                shutil.copyfileobj(stream, target)
            destination.chmod(entry.mode & 0o755)


def require_serviced_sdk(version):
    exact = re.fullmatch(r"10\.0\.([0-9]{3})", version)
    patch = int(exact[1]) if exact else -1
    # Microsoft shipped the December 2026 security fix in both active SDK bands.
    if not (116 <= patch < 200 or 405 <= patch < 500):
        raise ValueError("Distribution requires a serviced .NET 10 SDK (10.0.116 or 10.0.405 at minimum).")


def require_serviced_runtime(observed, assembly, rid):
    runtime_names = {f"Microsoft.NETCore.App.Runtime.{rid}"}
    if assembly == "Confluxor.Worker":
        runtime_names.add(f"Microsoft.AspNetCore.App.Runtime.{rid}")
    # The publish result is authoritative for runtime selection, not the SDK version.
    selected = {name: [] for name in runtime_names}
    for entry, kind in observed:
        if kind == "runtimepack":
            name, version = entry.rsplit("/", 1)
            if name in selected:
                selected[name].append(version)
    for name, versions in sorted(selected.items()):
        if len(versions) != 1:
            raise ValueError(f"{assembly} must publish one exact {name} pack.")
        require_serviced_pack(versions[0], name)


def require_serviced_pack(version, name):
    exact = re.fullmatch(r"10\.0\.(0|[1-9][0-9]*)", version)
    if not exact or int(exact[1]) < RUNTIME_SERVICING_MINIMUM:
        raise ValueError(f"{name} must use a stable .NET 10.0 runtime pack at or above 10.0.{RUNTIME_SERVICING_MINIMUM}.")


def package_inventory(publish_dir, assets_file, assembly, rid, source, sdk_root):
    assets = read_json(assets_file)
    deps = read_json(publish_dir / f"{assembly}.deps.json")
    target = deps["runtimeTarget"]["name"]
    if not target.endswith(f"/{rid}"):
        raise ValueError(f"{assembly} resolved an unexpected runtime target.")
    package_folders = [Path(folder) for folder in assets["packageFolders"]]
    observed = {
        (name.removeprefix("runtimepack."), details["type"])
        for name, details in deps["libraries"].items()
        if details["type"] in {"package", "runtimepack"}
    }
    require_serviced_runtime(observed, assembly, rid)
    apphost_name = f"Microsoft.NETCore.App.Host.{rid}"
    host_downloads = {
        dependency["name"]: dependency["version"]
        for dependency in assets["project"]["frameworks"]["net10.0"].get("downloadDependencies", [])
    }
    if apphost_name in host_downloads:
        version_range = host_downloads[apphost_name].strip("[]").split(", ")
        if len(set(version_range)) != 1:
            raise ValueError(f"Cannot determine the exact apphost package for {rid}.")
        require_serviced_pack(version_range[0], apphost_name)
        observed.add((f"{apphost_name}/{version_range[0]}", "apphost"))
        sdk_apphost = None
    else:
        apphost_version, = (
            entry.rsplit("/", 1)[1] for entry, kind in observed
            if kind == "runtimepack" and entry.startswith("Microsoft.NETCore.App.Runtime.")
        )
        filename = "apphost.exe" if rid.startswith("win-") else "apphost"
        source_host = sdk_root / "packs" / apphost_name / apphost_version / "runtimes" / rid / "native" / filename
        sdk_apphost = {"name": apphost_name, "version": apphost_version, "templateSha256": file_digest(source_host)}
    packages = []
    for entry, kind in sorted(observed):
        name, version = entry.rsplit("/", 1)
        relative = Path(name.lower()) / version
        folder = next((path / relative for path in package_folders if (path / relative).is_dir()), None)
        if folder is None:
            raise ValueError(f"Cannot find the restored package for {entry}.")
        metadata = ET.parse(folder / f"{name.lower()}.nuspec").getroot().find("{*}metadata")
        archive = folder / f"{name.lower()}.{version}.nupkg"
        output = publish_dir / "third-party" / relative
        output.mkdir(parents=True)
        for item in sorted(folder.iterdir()):
            if item.is_file() and NOTICE_PATTERN.match(item.name):
                shutil.copyfile(item, output / item.name)
        repository = metadata.find("{*}repository")
        upstream = repository.attrib if repository is not None else {}
        if (name, version) == ("Npgsql", "10.0.4"):
            license_file = source / "scripts/distribution/licenses/Npgsql-10.0.4.txt"
            if file_digest(license_file) != NPGSQL_LICENSE:
                raise ValueError("The Npgsql upstream license bytes differ from their pinned checksum.")
            shutil.copyfile(license_file, output / "LICENSE.txt")
        packages.append({
            "name": name,
            "version": version,
            "type": kind,
            "license": metadata.findtext("{*}license"),
            "copyright": metadata.findtext("{*}copyright"),
            "repository": upstream,
            "archiveSha256": file_digest(archive),
            "notices": [
                path.relative_to(publish_dir).as_posix() for path in regular_files(output)
            ],
        })
    audit = [
        {
            "code": message["code"],
            "level": message["level"],
            "package": message.get("libraryId"),
        }
        for message in assets.get("logs", [])
        if message["code"] in {"NU1900", "NU1901", "NU1902", "NU1903", "NU1904", "NU1905"}
    ]
    write_json(publish_dir / f"{assembly}.dependencies.json", {
        "schemaVersion": 1,
        "runtimeTarget": target,
        "projects": sorted(name for name, details in deps["libraries"].items() if details["type"] == "project"),
        "packages": packages,
        "sdkAppHost": sdk_apphost,
        "nugetAuditMessages": audit,
        "scope": "Published .NET runtime dependency graph. Host OS libraries and tooling are external.",
    })


def publish(source, scratch, project, assembly, rid, output, version, revision, env, sdk_root, *,
            with_mac_subscription_ingress=False):
    build_dir = scratch / "msbuild" / rid / assembly
    run(
        [
            "dotnet", "publish", str(project), "-c", "Release", "-r", rid, "--self-contained", "true",
            "--artifacts-path", str(build_dir), "--output", str(output), "-m:1",
            "-p:ContinuousIntegrationBuild=true", "-p:UseSharedCompilation=false",
            "-p:PackAsTool=false", "-p:PublishTrimmed=false", "-p:PublishAot=false",
            "-p:PublishSingleFile=false", "-p:NuGetAudit=true", "-p:NuGetAuditMode=all",
            f"-p:Version={version}", f"-p:SourceRevisionId={revision}",
            *(["-p:ConfluxorPublishMacSubscriptionIngress=true"] if with_mac_subscription_ingress else []),
        ],
        source, env,
    )
    launcher = output / (assembly + (".exe" if rid.startswith("win-") else ""))
    if not launcher.is_file():
        raise ValueError(f"The {rid} publish did not create the {assembly} launcher.")
    if not rid.startswith("win-"):
        launcher.chmod(0o755)
    if with_mac_subscription_ingress:
        frontend = output / "Confluxor.SubscriptionIngress"
        if frontend.is_symlink() or not frontend.is_file() or not frontend.stat().st_mode & stat.S_IXUSR:
            raise ValueError("The Worker publish did not produce the executable subscription ingress.")
    for path in output.glob("*.pdb"):
        path.unlink()
    package_inventory(
        output, build_dir / "obj" / project.stem / "project.assets.json", assembly, rid, source, sdk_root
    )


def convert(source, assembly, env):
    directory = source / "packaging-projects" / assembly
    run(["dotnet", "project", "convert", f"tools/ConfluxorHost/{assembly}.cs", "-o", str(directory)], source, env)
    return directory / f"{assembly}.csproj"


def copy_runtime_overlay(source, runtime):
    for name in PILOT_TEMPLATES:
        shutil.copyfile(source / "deploy/pilot" / name, runtime / name)
    overlay = source / "deploy/distribution/runtime"
    for path in regular_files(overlay):
        target = runtime / path.relative_to(overlay)
        target.parent.mkdir(parents=True, exist_ok=True)
        with path.open("rb") as stream, target.open("xb") as output:
            shutil.copyfileobj(stream, output)
        target.chmod(0o755 if path.stat().st_mode & stat.S_IXUSR else 0o644)


def add_archive(directory, archive, prefix, commit_time):
    files = list(regular_files(directory))
    if archive.suffix == ".zip":
        dos_epoch = datetime.datetime.fromtimestamp(
            max(commit_time, 315532800), datetime.timezone.utc
        ).timetuple()[:6]
        with zipfile.ZipFile(archive, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as output:
            for path in files:
                name = f"{prefix}/{path.relative_to(directory).as_posix()}"
                info = zipfile.ZipInfo(name, dos_epoch)
                info.create_system = 3
                info.external_attr = (stat.S_IFREG | bundle_mode(path)) << 16
                info.compress_type = zipfile.ZIP_DEFLATED
                with output.open(info, "w") as target, path.open("rb") as source:
                    shutil.copyfileobj(source, target)
        return

    with archive.open("wb") as compressed, gzip.GzipFile(
        filename="", mode="wb", fileobj=compressed, mtime=commit_time, compresslevel=6,
    ) as stream, tarfile.open(fileobj=stream, mode="w|") as output:
        for path in files:
            name = f"{prefix}/{path.relative_to(directory).as_posix()}"
            info = output.gettarinfo(str(path), name)
            info.uid = info.gid = 0
            info.uname = info.gname = ""
            info.mtime = commit_time
            info.mode = bundle_mode(path)
            with path.open("rb") as source:
                output.addfile(info, source)


def stage_portal(source, scratch, env):
    portal = source / "frontend/portal"
    npm = shutil.which("npm")
    npm_env = dict(env, npm_config_cache=str(scratch / "npm-cache"), npm_config_fund="false")
    run([npm, "ci", "--ignore-scripts"], portal, npm_env)
    run([npm, "run", "build"], portal, npm_env)
    notices = portal / "dist" / "third-party"
    packages = []
    for relative, details in sorted(read_json(portal / "package-lock.json")["packages"].items()):
        if not relative or details.get("dev"):
            continue
        destination = notices / relative.removeprefix("node_modules/")
        destination.mkdir(parents=True, exist_ok=True)
        for path in sorted((portal / relative).iterdir()):
            if path.is_file() and NOTICE_PATTERN.match(path.name):
                shutil.copyfile(path, destination / path.name)
        packages.append({
            "name": relative.removeprefix("node_modules/"),
            "version": details["version"],
            "integrity": details.get("integrity"),
            "license": details.get("license"),
            "notices": [path.relative_to(portal / "dist").as_posix() for path in regular_files(destination)],
        })
    write_json(portal / "dist" / "portal.dependencies.json", {
        "schemaVersion": 1,
        "scope": "Production package-lock entries. The built assets may include only part of each package.",
        "packages": packages,
    })
    return portal / "dist"


def build(args):
    for executable in ("git", "dotnet", *(("node", "npm") if args.with_portal else ())):
        if shutil.which(executable) is None:
            raise ValueError(f"Required executable is missing: {executable}")
    if not args.committed_source and run(["git", "status", "--porcelain"], ROOT, capture=True).strip():
        raise ValueError("For a private candidate start from a clean checkout, or explicitly select --committed-source.")
    revision = run(["git", "rev-parse", "HEAD"], ROOT, capture=True).strip()
    commit_time = int(run(["git", "show", "-s", "--format=%ct", revision], ROOT, capture=True).strip())
    rids = sorted(set(args.rid or [native_rid()]))
    if args.with_mac_subscription_ingress and (
        platform.system() != "Darwin" or not any(rid.startswith("osx-") for rid in rids)
    ):
        raise ValueError("The subscription ingress requires a macOS SDK and at least one macOS target.")
    https_inputs = getattr(args, "https_library_inputs", None)
    if https_inputs and (platform.system() != "Darwin" or "osx-arm64" not in rids):
        raise ValueError("The ChatGPT HTTPS library requires the Apple Silicon target on a Mac.")
    output = args.output.parent.resolve() / args.output.name
    if output.exists() or output.is_symlink():
        raise ValueError("Choose a new --output directory.")
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".confluxor-build-", dir=output.parent) as work:
        scratch = Path(work)
        payload = scratch / "output"
        artifacts = payload / "artifacts"
        artifacts.mkdir(parents=True)
        source = scratch / "source"
        source_snapshot(revision, source, scratch)
        # Open pins stop the build here, before anything is compiled.
        https_pins = https_library.checked_pins(read_json(source / https_library.PINS)) if https_inputs else None
        for name in ("Directory.Build.props", "Directory.Packages.props"):
            (scratch / name).write_text("<Project />\n", encoding="utf-8")
        env = dict(
            os.environ, DOTNET_GENERATE_ASPNET_CERTIFICATE="false", DOTNET_CLI_TELEMETRY_OPTOUT="1",
            DOTNET_CLI_USE_MSBUILD_SERVER="0", DOTNET_SKIP_FIRST_TIME_EXPERIENCE="1",
            NUGET_HTTP_CACHE_PATH=str(scratch / "nuget-http"),
        )
        sdk = run(["dotnet", "--version"], source, env, capture=True).strip()
        require_serviced_sdk(sdk)
        listed_sdks = run(["dotnet", "--list-sdks"], source, env, capture=True).splitlines()
        sdk_path, = (line.split(" [", 1)[1][:-1] for line in listed_sdks if line.startswith(f"{sdk} ["))
        sdk_root = Path(sdk_path).parent
        converted = {name: convert(source, name, env) for name in ("ConfluxorHost", "DatabaseOperations")}
        portal = stage_portal(source, scratch, env) if args.with_portal else None
        identity = {
            "schemaVersion": 1,
            "version": args.version,
            "sourceRevision": revision,
            "dotnetSdk": sdk,
            "portalBuildTools": {
                "node": run(["node", "--version"], source, env, capture=True).strip(),
                "npm": run([shutil.which("npm"), "--version"], source, env, capture=True).strip(),
            } if portal else None,
            "signature": "unsigned-private-development",
        }
        run([
            "dotnet", "pack", CLI, "-c", "Release", "-m:1",
            "--artifacts-path", str(scratch / "nuget-tool-build"), "--output", str(artifacts),
            "-p:ContinuousIntegrationBuild=true", "-p:UseSharedCompilation=false",
            "-p:NuGetAudit=true", "-p:NuGetAuditMode=all",
            f"-p:Version={args.version}", f"-p:SourceRevisionId={revision}",
        ], source, env)
        for rid in rids:
            cli = payload / "cli" / rid
            runtime = payload / "runtime" / rid
            for project, assembly, directory in (
                (Path(CLI), "confluxor", cli),
                (Path(WORKER), "Confluxor.Worker", runtime),
                (converted["ConfluxorHost"], "ConfluxorHost", runtime / "host"),
                (converted["DatabaseOperations"], "DatabaseOperations", runtime / "database"),
            ):
                publish(source, scratch, project, assembly, rid, directory, args.version, revision, env, sdk_root,
                        with_mac_subscription_ingress=args.with_mac_subscription_ingress and
                        assembly == "Confluxor.Worker" and rid.startswith("osx-"))
            copy_runtime_overlay(source, runtime)
            if rid == "osx-arm64":
                if platform.system() != "Darwin" or not Path("/usr/bin/swiftc").is_file():
                    raise ValueError("Apple Silicon runtime packaging requires the macOS Swift toolchain.")
                for swift_source, executable in (("LocalIdentitySigner.swift", "local-identity-signer"),
                                                 ("LocalPortal.swift", "local-portal")):
                    run(["/usr/bin/swiftc", "-O", "-target", "arm64-apple-macos14.0",
                         "-module-cache-path", str(scratch / "swift-module-cache"),
                         str(source / "deploy/distribution/native" / swift_source), "-o", str(runtime / executable)],
                        source, env)
                mac_app.build(source, runtime, scratch / "app", args.version, env)
                chat = runtime / "chatgpt"
                for project, assembly, folder in (
                    ("Confluxor.SenderSetup", "Confluxor.SenderSetup", "setup"),
                    ("Confluxor.CredentialGuard", "Confluxor.CredentialGuard", "package/guard"),
                    ("Confluxor.CertificateLists.Refresh", "confluxor-certificate-lists", "package/certificate-lists"),
                    ("Confluxor.Worker", "Confluxor.Worker", "package/sender"),
                ):
                    publish(source, scratch, Path("src") / project / f"{project}.csproj", assembly, rid,
                            chat / folder, args.version, revision, env, sdk_root,
                            with_mac_subscription_ingress=assembly == "Confluxor.Worker")
                shutil.copy2(runtime / "local-identity-signer", chat / "package/sender/local-identity-signer")
                if https_inputs:
                    https_library.stage(source, https_inputs, https_pins, scratch, chat / "package/transport")

            if portal:
                shutil.copytree(portal, runtime / "console")
            for product, directory in (("cli", cli), ("runtime", runtime)):
                for name in NOTICE_NAMES:
                    notice_source = source / (f"docs/legal/{name}" if name in ("LICENSE-BASE.txt", "COPYRIGHT") else name)
                    shutil.copyfile(notice_source, directory / name)
                write_json(directory / "distribution.json", {
                    **identity, "product": product, "rid": rid,
                    "portal": bool(portal and product == "runtime"), "files": inventory(directory, bundle_mode),
                })
                prefix = f"confluxor-{product}-{args.version}-{rid}"
                extension = ".zip" if rid.startswith("win-") else ".tar.gz"
                add_archive(directory, artifacts / (prefix + extension), prefix, commit_time)
        archived_files = inventory(artifacts)
        write_json(artifacts / "distribution.json", {
            **identity, "artifacts": archived_files, "rids": rids, "portal": bool(portal),
        })
        checksums = "".join(f"{item['sha256']}  {item['path']}\n" for item in inventory(artifacts))
        with (artifacts / "SHA256SUMS").open("w", encoding="utf-8", newline="\n") as stream:
            stream.write(checksums)
        if output.exists() or output.is_symlink():
            raise ValueError("The --output directory appeared during the build.")
        payload.rename(output)
    print(f"Built unsigned private Confluxor {args.version} for {', '.join(rids)} at {output}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--version", required=True, help="Version in MAJOR.MINOR.PATCH[-PRERELEASE] form")
    parser.add_argument("--output", required=True, type=Path, help="A new output directory")
    parser.add_argument("--rid", action="append", choices=RIDS, help="Target RID. Repeat for additional architectures.")
    parser.add_argument("--with-portal", action="store_true", help="Build the optional console into runtime bundles")
    parser.add_argument("--with-mac-subscription-ingress", action="store_true",
                        help="Include the TLS 1.3 subscription receiver ingress in macOS runtime bundles")
    parser.add_argument("--https-library-inputs", type=Path, metavar="DIRECTORY",
                        help="Build the ChatGPT sender's HTTPS library from the pinned archives and root certificate in this folder")
    parser.add_argument("--committed-source", action="store_true", help="Build committed HEAD even if the checkout has edits")
    args = parser.parse_args()
    prerelease = args.version.partition("-")[2].split(".")
    leading_zero = any(item.isdecimal() and len(item) > 1 and item.startswith("0") for item in prerelease)
    if not VERSION.fullmatch(args.version) or leading_zero:
        parser.error("Supply a version in MAJOR.MINOR.PATCH[-PRERELEASE] form.")
    try:
        sys.path.insert(0, str(ROOT / "scripts"))
        from engineering_custody import verification_checkout, verify
        verification_checkout(ROOT)
        verify(os.environ["CONFLUXOR_ENGINEERING_CUSTODY"], [args.output.absolute()])
        build(args)
    except (ValueError, OSError, subprocess.CalledProcessError) as error:
        parser.exit(1, f"Distribution build failed: {error}\n")


if __name__ == "__main__":
    main()
