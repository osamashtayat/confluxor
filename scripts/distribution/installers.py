#!/usr/bin/env python3
"""Build offline native package candidates and package-manager metadata."""

import argparse
import gzip
import hashlib
import json
import os
from pathlib import Path
import platform
import plistlib
import re
import shutil
import stat
import subprocess
import sys
import tempfile
from urllib.parse import urlsplit
import xml.etree.ElementTree as ET

sys.path.insert(0, str(Path(__file__).resolve().parent))
import https_library

ROOT = Path(__file__).resolve().parents[2]
HOMEPAGE = "https://github.com/mmeshref/confluxor"
APPLE_PACKAGE_PREFIX = "io.github.mmeshref.confluxor"
WINGET_PREFIX = "mmeshref.Confluxor"
WIX = "http://wixtoolset.org/schemas/v4/wxs"
WIX_UI = WIX + "/ui"
UPGRADE_CODES = {
    "cli": "9383e11d-c6a3-4209-afaa-a7665d98cd45",
    "runtime": "a418ff11-5151-4044-bfe5-517dd4af8169",
}
ARCHITECTURES = {
    "pkg": {"osx-arm64": "arm64", "osx-x64": "x86_64"},
    "msi": {"win-arm64": "arm64", "win-x64": "x64"},
    "deb": {"linux-arm64": "arm64", "linux-x64": "amd64"},
}
DEBIAN_DEPENDENCIES = (
    "ca-certificates, libc6 (>= 2.36), libgcc-s1, libgssapi-krb5-2, "
    "libicu76 | libicu72, libssl3t64 | libssl3, libstdc++6, zlib1g"
)
PRODUCTS = {
    "cli": ("Confluxor CLI", "Standalone engineer client for a Confluxor installation"),
    "runtime": ("Confluxor Runtime", "Confluxor Worker and local installation guidance"),
}


def version_value(value):
    if not re.fullmatch(r"(?:0|[1-9][0-9]{0,2})\.(?:0|[1-9][0-9]{0,2})\.(?:0|[1-9][0-9]{0,4})", value):
        raise argparse.ArgumentTypeError("use a numeric major.minor.patch package version")
    if any(int(part) > bound for part, bound in zip(value.split("."), (255, 255, 65535))):
        raise argparse.ArgumentTypeError("package version exceeds native MSI version limits")
    return value


def release_url(value):
    if not re.fullmatch(r"https://[A-Za-z0-9./_:-]+", value):
        raise argparse.ArgumentTypeError("use a credential-free HTTPS artifact directory URL")
    url = urlsplit(value)
    if (
        url.scheme != "https"
        or not url.netloc
        or not re.fullmatch(r"[A-Za-z0-9.-]+(?::[0-9]+)?", url.netloc)
        or not re.fullmatch(r"(?:/[A-Za-z0-9._-]+)*/?", url.path)
        or any(segment in {".", ".."} for segment in url.path.split("/"))
        or url.query
        or url.fragment
    ):
        raise argparse.ArgumentTypeError("use a credential-free HTTPS artifact directory URL")
    return value.rstrip("/")


def tool(name):
    path = shutil.which(name)
    if path is None:
        raise ValueError(f"required packaging tool is unavailable: {name}")
    return path


def run(name, *arguments, **kwargs):
    return subprocess.run([tool(name), *map(str, arguments)], check=True, **kwargs)


def artifact_name(product, version, rid, package_format):
    return f"confluxor-{product}-{version}-{rid}.{package_format}"


def digest_for(path):
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def write_json(path, value):
    path.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def staged_payload(root, product, rid):
    # Check every entry before copying. Native packages must own only regular files.
    for path in (root, root / product, root / product / rid):
        if path.is_symlink() or not path.is_dir():
            raise ValueError(f"expected a real payload directory: {path}")
    source = root / product / rid
    if (source / "chatgpt").exists() and (product, rid) != ("runtime", "osx-arm64"):
        raise ValueError("ChatGPT programs require the Apple Silicon runtime")
    required = {
        "cli": ["confluxor"],
        "runtime": ["Confluxor.Worker", "host/ConfluxorHost"],
    }[product]
    for path in source.rglob("*"):
        mode = path.lstat().st_mode
        if not (stat.S_ISREG(mode) or stat.S_ISDIR(mode)):
            raise ValueError(f"payload contains a link or special file: {path}")
    extension = ".exe" if rid.startswith("win-") else ""
    for name in required:
        path = source / f"{name}{extension}"
        if not path.is_file() or (not extension and not path.stat().st_mode & stat.S_IXUSR):
            raise ValueError(f"missing executable payload: {path}")
    if product == "runtime" and not (source / "onboarding.html").is_file():
        raise ValueError(f"missing runtime onboarding guide: {source / 'onboarding.html'}")
    return source


def validate_producer(source, product, rid, version):
    producer = source / "distribution.json"
    identity = json.loads(producer.read_text(encoding="utf-8"))
    revision = identity.get("sourceRevision", "")
    if (
        identity.get("schemaVersion") != 1
        or identity.get("product") != product
        or identity.get("rid") != rid
        or identity.get("version") != version
        or not re.fullmatch(r"[0-9a-f]{40}", revision)
    ):
        raise ValueError("the staged producer identity does not match the requested package")
    actual = [
        {"path": path.relative_to(source).as_posix(), "size": path.stat().st_size,
         "sha256": digest_for(path)}
        for path in sorted(source.rglob("*")) if path.is_file() and path != producer
    ]
    expected = [{key: item[key] for key in ("path", "size", "sha256")} for item in identity["files"]]
    if sorted(actual, key=lambda item: item["path"]) != sorted(expected, key=lambda item: item["path"]):
        raise ValueError("staged payload paths, sizes or digests differ from the producer inventory")
    return revision, digest_for(producer)


def stage_unix_payload(source, root, install_path):
    target = root / install_path
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copytree(source, target)


def normalize_unix_modes(root):
    # Source modes and the builder's umask must not control installed access.
    root.chmod(0o755)
    for path in root.rglob("*"):
        if not path.is_symlink():
            executable = path.is_dir() or bool(path.stat().st_mode & stat.S_IXUSR)
            path.chmod(0o755 if executable else 0o644)


def write_xml(root, destination):
    ET.indent(root)
    ET.ElementTree(root).write(destination, encoding="utf-8", xml_declaration=True)


def macos_runtime_preinstall():
    # Runs before the runtime package replaces files. A Worker still loaded from
    # the old files would keep serving the previous version, so stop it first and
    # refuse to install over a service that cannot be stopped.
    return """#!/bin/bash
set -u
installed=/Applications/Confluxor
host="$installed/host/ConfluxorHost"
user="$(/usr/bin/stat -f%Su /dev/console 2>/dev/null || true)"
if [[ -z $user || $user == root || ! -x $host ]]; then exit 0; fi
uid="$(/usr/bin/id -u "$user")"
as_user() { /bin/launchctl asuser "$uid" "$@"; }
stop_profile() {
    local command=("$host" local stop)
    [[ $1 == default ]] || command=("$host" local --profile "$1" stop)
    as_user /usr/bin/sudo -H -u "$user" "${command[@]}"
}
# The label of a job gives its profile.
profile_of() {
    local name="${1#org.confluxor.local.}"
    name="${name%.*}"
    if [[ $1 == org.confluxor.local.named.* ]]; then printf '%s\\n' "${name#named.}"; else printf 'default\\n'; fi
}
# A loaded job ends its line in the listing. An entry for a disabled job does not.
still_listed() {
    /usr/bin/awk -v label="$1" '$NF == label { found = 1 } END { exit !found }' <<<"$2"
}
# The loaded jobs of this installation's profiles. A profile belongs to another
# installation when its Worker or a sender runs from somewhere else. The database
# does not run from an installation, so the Worker's launch file beside its own tells
# which one it belongs to. Without that file it counts as this one.
installed_jobs() {
    local listing label details record loaded="" foreign=" "
    listing="$(as_user /bin/launchctl print "gui/$uid")" || return 1
    while IFS= read -r label; do
        [[ -n $label ]] || continue
        if ! details="$(as_user /bin/launchctl print "gui/$uid/$label" 2>/dev/null)"; then
            # A job that ended since the listing is gone. One still listed may be running.
            listing="$(as_user /bin/launchctl print "gui/$uid")" || return 1
            ! still_listed "$label" "$listing" || return 1
            continue
        fi
        loaded="$loaded$label"$'\\n'
        if [[ $label == *.postgres ]]; then
            record="$(/usr/bin/sed -n 's/^[[:space:]]*path = //p' <<<"$details")"
            record="${record%.postgres.plist}.management.plist"
            [[ ! -f $record ]] || /usr/bin/grep -qF "<string>$installed/" "$record" || foreign="$foreign$(profile_of "$label") "
        else
            /usr/bin/grep -qF "program = $installed/" <<<"$details" || foreign="$foreign$(profile_of "$label") "
        fi
    done < <(/usr/bin/grep -oE 'org\\.confluxor\\.local(\\.named\\.[^[:space:]]+)?\\.(management|postgres|sender-metered|sender-subscription)' <<<"$listing" | /usr/bin/sort -u)
    while IFS= read -r label; do
        [[ -z $label || $foreign == *" $(profile_of "$label") "* ]] || printf '%s\\n' "$label"
    done <<<"$loaded"
}
unreadable() {
    printf 'Could not read the running services. Nothing was replaced.\\n' >&2
    exit 1
}
jobs="$(installed_jobs)" || unreadable
[[ -n $jobs ]] || exit 0
printf 'Stopping the running Confluxor service before installing the update.\\n'
profiles="$(while IFS= read -r label; do profile_of "$label"; done <<<"$jobs" | /usr/bin/sort -u)"
while IFS= read -r name; do
    if ! stop_profile "$name"; then
        printf 'Confluxor could not be stopped. Run local stop from Terminal, then install again. Nothing was replaced.\\n' >&2
        exit 1
    fi
done <<<"$profiles"
jobs="$(installed_jobs)" || unreadable
if [[ -n $jobs ]]; then
    printf 'Confluxor services are still loaded. Nothing was replaced.\\n' >&2
    exit 1
fi
exit 0
"""


def validate_chatgpt(chat, product, arch):
    if (product, arch) != ("runtime", "arm64"):
        raise ValueError("ChatGPT programs require the Apple Silicon runtime")
    for folder, allowed in (
        (chat, {"setup", "package"}),
        (chat / "package", {"guard", "sender", "certificate-lists", "transport"}),
    ):
        if folder.is_symlink() or not folder.is_dir():
            raise ValueError(f"expected a ChatGPT directory: {folder}")
        for entry in folder.iterdir():
            if entry.name not in allowed or entry.is_symlink() or not entry.is_dir():
                raise ValueError(f"unexpected ChatGPT entry: {entry}")
    for name in (
        "setup/Confluxor.SenderSetup",
        "package/guard/Confluxor.CredentialGuard",
        "package/certificate-lists/confluxor-certificate-lists",
        "package/sender/Confluxor.Worker",
        "package/sender/Confluxor.SubscriptionIngress",
        "package/sender/local-identity-signer",
    ):
        path = chat / name
        if path.is_symlink() or not path.is_file() or not path.stat().st_mode & stat.S_IXUSR:
            raise ValueError(f"missing executable ChatGPT program: {path}")
    # Without the library, finish refuses. A partial one must never be packaged.
    transport = chat / "package/transport"
    if transport.is_dir() and any(transport.iterdir()):
        https_library.checked_folder(transport)


def build_macos(source, product, version, arch, work, output):
    name, _ = PRODUCTS[product]
    root = work / "root"
    install_path = "Applications/Confluxor" if product == "runtime" else "usr/local/lib/confluxor/cli"
    has_chatgpt = os.path.lexists(source / "chatgpt")
    if has_chatgpt:
        validate_chatgpt(source / "chatgpt", product, arch)
    stage_unix_payload(source, root, install_path)
    if has_chatgpt:
        (root / "Library").mkdir()
        (root / install_path / "chatgpt").rename(root / "Library/Confluxor")
    if product == "cli":
        paths = root / "private/etc/paths.d"
        paths.mkdir(parents=True)
        (paths / "confluxor-cli").write_text(f"/{install_path}\n", encoding="ascii")

    normalize_unix_modes(root)
    identifier = f"{APPLE_PACKAGE_PREFIX}.{product}"
    component = work / f"{product}.pkg"
    arguments = []
    if product == "runtime":
        scripts = work / "scripts"
        scripts.mkdir()
        preinstall = scripts / "preinstall"
        preinstall.write_text(macos_runtime_preinstall(), encoding="ascii")
        preinstall.chmod(0o755)
        arguments = ["--scripts", scripts]
    fixed = []
    if list(root.rglob("*.app")):
        # pkgbuild lets Installer update a bundle wherever the user moved it; the runtime must stay together.
        plist = work / "components.plist"
        run("pkgbuild", "--analyze", "--root", root, plist)
        components = plistlib.loads(plist.read_bytes())
        for item in components:
            item["BundleIsRelocatable"] = False
            # Going back to an older version must replace the app too.
            item["BundleIsVersionChecked"] = False
        plist.write_bytes(plistlib.dumps(components))
        fixed = ["--component-plist", plist]
    run("pkgbuild", *fixed, "--root", root, "--identifier", identifier, "--version", version,
        "--ownership", "recommended", "--install-location", "/", *arguments, component,
        env={**os.environ, "COPYFILE_DISABLE": "1"})

    distribution = ET.Element("installer-gui-script", minSpecVersion="2")
    ET.SubElement(distribution, "title").text = name
    ET.SubElement(distribution, "options", customize="never", hostArchitectures=arch)
    ET.SubElement(distribution, "domains", enable_anywhere="false",
                  enable_currentUserHome="false", enable_localSystem="true")
    volume = ET.SubElement(distribution, "volume-check")
    ET.SubElement(ET.SubElement(volume, "allowed-os-versions"), "os-version", min="14.0")
    ET.SubElement(distribution, "license", file="LICENSE.txt")
    ET.SubElement(distribution, "conclusion", file="conclusion.html")
    ET.SubElement(ET.SubElement(distribution, "choices-outline"), "line", choice=product)
    ET.SubElement(ET.SubElement(distribution, "choice", id=product, visible="false"),
                  "pkg-ref", id=identifier)
    ET.SubElement(distribution, "pkg-ref", id=identifier, version=version,
                  onConclusion="none").text = component.name
    distribution_path = work / "Distribution"
    write_xml(distribution, distribution_path)
    resources = work / "resources"
    resources.mkdir()
    (resources / "LICENSE.txt").write_bytes((ROOT / "LICENSE").read_bytes() + b"\n\nINCORPORATED BASE TERMS (NOT AN INDEPENDENT GRANT)\n" + (ROOT / "docs" / "legal" / "LICENSE-BASE.txt").read_bytes())
    next_step = (
        "In Finder, open Applications, then Confluxor, and open onboarding.html. "
        "Follow that guide to configure your installation and explicitly start it."
        if product == "runtime"
        else "Open a new login shell and run confluxor help to get started."
    )
    (resources / "conclusion.html").write_text(
        f'<!doctype html><html lang="en"><meta charset="utf-8"><title>{name}</title>'
        f'<h1>{name} installed</h1><p>{next_step}</p></html>\n', encoding="utf-8",
    )
    run("productbuild", "--distribution", distribution_path, "--package-path", work,
        "--resources", resources, output)


def stable_wix_id(prefix, path):
    return prefix + hashlib.sha256(path.as_posix().encode("utf-8")).hexdigest()[:32]


def write_windows_source(source, product, version, arch, work):
    ET.register_namespace("", WIX)
    ET.register_namespace("ui", WIX_UI)

    def element(parent, tag, **attributes):
        return ET.SubElement(parent, f"{{{WIX}}}{tag}", attributes)

    name, _ = PRODUCTS[product]
    root = ET.Element(f"{{{WIX}}}Wix")
    package = element(root, "Package", Name=name, Manufacturer="Confluxor", Version=version,
                      Scope="perMachine", UpgradeCode=UPGRADE_CODES[product], InstallerVersion="500")
    element(package, "MajorUpgrade", Schedule="afterInstallInitialize",
            DowngradeErrorMessage="A newer version of [ProductName] is already installed.")
    # Windows Installer's built-in version properties can report Windows 8.1
    # compatibility values on modern Windows. Query the native registry view.
    os_build = element(package, "Property", Id="WINDOWSBUILDNUMBER", Secure="yes")
    element(os_build, "RegistrySearch", Id="FindWindowsBuildNumber", Root="HKLM",
            Key=r"SOFTWARE\Microsoft\Windows NT\CurrentVersion", Name="CurrentBuildNumber",
            Type="raw", Bitness="always64")
    machine_arch = element(package, "Property", Id="WINDOWSNATIVEARCH", Secure="yes")
    element(machine_arch, "RegistrySearch", Id="FindWindowsArchitecture", Root="HKLM",
            Key=r"SYSTEM\CurrentControlSet\Control\Session Manager\Environment",
            Name="PROCESSOR_ARCHITECTURE", Type="raw", Bitness="always64")
    native_arch = {"x64": "AMD64", "arm64": "ARM64"}[arch]
    element(package, "Launch", Condition="Installed OR (WINDOWSBUILDNUMBER >= 22000)",
            Message="This package requires Windows 11 build 22000 or newer.")
    element(package, "Launch", Condition=f'Installed OR (WINDOWSNATIVEARCH ~= "{native_arch}")',
            Message=f"This package requires native {arch} Windows.")
    element(package, "MediaTemplate", EmbedCab="yes")
    element(package, "Property", Id="ARPURLINFOABOUT", Value=HOMEPAGE)
    if product == "runtime":
        element(package, "Property", Id="ARPHELPLINK", Value=HOMEPAGE)
        element(package, "StandardDirectory", Id="ProgramMenuFolder")
    ET.SubElement(package, f"{{{WIX_UI}}}WixUI", Id="WixUI_Minimal")
    license_path = work / "license.rtf"
    license_text = ((ROOT / "LICENSE").read_text(encoding="ascii").rstrip() + "\n\nINCORPORATED BASE TERMS (NOT AN INDEPENDENT GRANT)\n" + (ROOT / "docs" / "legal" / "LICENSE-BASE.txt").read_text(encoding="ascii").rstrip())
    license_text = license_text.replace("\\", r"\\").replace("{", r"\{").replace("}", r"\}")
    license_path.write_text(
        r"{\rtf1\ansi\deff0{\fonttbl{\f0 Arial;}}\f0\fs20 " +
        license_text.replace("\n", r"\par " + "\n") + "}", encoding="ascii",
    )
    element(package, "WixVariable", Id="WixUILicenseRtf", Value=str(license_path))

    feature = element(package, "Feature", Id="Main", Title=name, Level="1")
    program_files = element(package, "StandardDirectory", Id="ProgramFiles6432Folder")
    brand = element(program_files, "Directory", Id="ConfluxorProgramFiles", Name="Confluxor")
    install = element(brand, "Directory", Id="ProductFiles",
                      Name="CLI" if product == "cli" else "Runtime")
    directories = {Path("."): install}
    names = set()
    for path in sorted(source.rglob("*")):
        relative = path.relative_to(source)
        folded_path = relative.as_posix().casefold()
        if folded_path in names:
            raise ValueError(f"Windows payload has a case-insensitive collision: {relative}")
        names.add(folded_path)
        parent = directories[relative.parent]
        if path.is_dir():
            directories[relative] = element(parent, "Directory", Id=stable_wix_id("d", relative),
                                            Name=relative.name)
            continue
        component_id = stable_wix_id("c", relative)
        component = element(parent, "Component", Id=component_id, Guid="*", Bitness="always64")
        element(feature, "ComponentRef", Id=component_id)
        file = element(component, "File", Id=stable_wix_id("f", relative), Source=str(path),
                       Name=relative.name, KeyPath="yes")
        if product == "cli" and relative == Path("confluxor.exe"):
            element(component, "Environment", Id="AddConfluxorCliPath", Name="Path",
                    Action="set", System="yes", Part="last", Value="[ProductFiles]")
        elif product == "runtime" and relative == Path("onboarding.html"):
            element(file, "Shortcut", Id="ConfluxorSetupGuide", Directory="ProgramMenuFolder",
                    Name="Confluxor Setup Guide", Advertise="yes")

    wix_source = work / "package.wxs"
    write_xml(root, wix_source)
    return wix_source


def build_windows(source, product, version, arch, work, output):
    wix_source = write_windows_source(source, product, version, arch, work)
    run("wix", "build", wix_source, "-arch", arch, "-ext", "WixToolset.UI.wixext",
        "-intermediateFolder", work / "obj", "-o", output)


def build_debian(source, product, version, arch, work, output):
    name, description = PRODUCTS[product]
    root = work / "root"
    install_path = f"usr/lib/confluxor/{product}"
    stage_unix_payload(source, root, install_path)
    if product == "cli":
        bin_dir = root / "usr/bin"
        bin_dir.mkdir(parents=True)
        (bin_dir / "confluxor").symlink_to("../lib/confluxor/cli/confluxor")
    metadata = root / "DEBIAN"
    metadata.mkdir()
    (metadata / "control").write_text(
        f"Package: confluxor-{product}\nVersion: {version}\nArchitecture: {arch}\n"
        f"Section: utils\nPriority: optional\nMaintainer: Confluxor <confluxor@users.noreply.github.com>\n"
        f"Depends: {DEBIAN_DEPENDENCIES}\nHomepage: {HOMEPAGE}\nDescription: {name}\n {description}.\n",
        encoding="utf-8",
    )
    normalize_unix_modes(root)
    run("dpkg-deb", "--build", "--root-owner-group", root, output)


def build(args):
    architectures = ARCHITECTURES[args.format]
    if args.rid not in architectures:
        raise ValueError(f"target {args.rid} is incompatible with {args.format}")
    source = staged_payload(args.payload.absolute(), args.product, args.rid)
    output = args.output.absolute()
    output.mkdir(parents=True, exist_ok=True)
    name = artifact_name(args.product, args.version, args.rid, args.format)
    destination = output / name
    receipt = output / f"{name}.receipt.json"
    if os.path.lexists(destination) or os.path.lexists(receipt):
        raise ValueError(f"refusing to replace an existing package or receipt: {destination}")
    handlers = {"pkg": build_macos, "msi": build_windows, "deb": build_debian}
    with tempfile.TemporaryDirectory(prefix=".confluxor-package-", dir=output) as temporary:
        work = Path(temporary)
        package = work / name
        snapshot = work / "payload" / args.product / args.rid
        shutil.copytree(source, snapshot, symlinks=True)
        staged_payload(work / "payload", args.product, args.rid)
        revision, producer_digest = validate_producer(snapshot, args.product, args.rid, args.version)
        handlers[args.format](snapshot, args.product, args.version, architectures[args.rid], work, package)
        receipt_source = work / receipt.name
        write_json(receipt_source, {
            "schemaVersion": 1,
            "sourceRevision": revision,
            "version": args.version,
            "product": args.product,
            "rid": args.rid,
            "format": args.format,
            "installerRecipeSha256": digest_for(Path(__file__).resolve()),
            "producerManifestSha256": producer_digest,
            "buildHost": {"system": platform.system(), "architecture": platform.machine()},
            "artifact": {"path": name, "size": package.stat().st_size, "sha256": digest_for(package)},
            "signature": "unsigned-private-development",
        })
        os.link(package, destination)
        try:
            os.link(receipt_source, receipt)
        except OSError:
            if package.samefile(destination):
                destination.unlink()
            raise
    print(destination)


def seal(args):
    records = []
    candidates = sorted(path for path in args.packages.iterdir()
                        if path.suffix.lstrip(".") in ARCHITECTURES)
    if not candidates:
        raise ValueError("no native package candidates found")
    for package in candidates:
        receipt = package.with_name(f"{package.name}.receipt.json")
        if package.is_symlink() or receipt.is_symlink() or not package.is_file() or not receipt.is_file():
            raise ValueError(f"a native package or its receipt is missing or invalid: {package.name}")
        record = json.loads(receipt.read_text(encoding="utf-8"))
        if (
            record.get("schemaVersion") != 1
            or record.get("signature") != "unsigned-private-development"
            or record.get("format") not in ARCHITECTURES
            or record.get("rid") not in ARCHITECTURES[record["format"]]
            or record.get("product") not in PRODUCTS
            or package.name != artifact_name(record["product"], record["version"], record["rid"], record["format"])
            or record.get("artifact") != {
                "path": package.name, "size": package.stat().st_size, "sha256": digest_for(package)
            }
        ):
            raise ValueError(f"native package receipt does not match the artifact: {package.name}")
        records.append({**record, "receiptSha256": digest_for(receipt)})
    identities = {(record["version"], record["sourceRevision"], record["installerRecipeSha256"])
                  for record in records}
    if len(identities) != 1:
        raise ValueError("native packages must share the source revision, package version and installer recipe")
    output = args.output.absolute()
    if os.path.lexists(output):
        raise ValueError(f"refusing to replace an existing assembled directory: {output}")
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".confluxor-assembly-", dir=output.parent) as temporary:
        review = Path(temporary) / "native"
        review.mkdir()
        checksums = []
        for record in records:
            artifact = record["artifact"]["path"]
            receipt = f"{artifact}.receipt.json"
            expected = [(artifact, record["artifact"]["sha256"]), (receipt, record["receiptSha256"])]
            for name, digest in expected:
                shutil.copyfile(args.packages / name, review / name)
                if digest_for(review / name) != digest:
                    raise ValueError(f"native candidate changed during assembly: {name}")
                checksums.append(f"{digest}  {name}\n")
        manifest = review / "native-packages.json"
        write_json(manifest, {"schemaVersion": 1, "packages": records})
        checksums.append(f"{digest_for(manifest)}  {manifest.name}\n")
        (review / "NATIVE-SHA256SUMS").write_text("".join(checksums), encoding="ascii")
        if os.path.lexists(output):
            raise ValueError(f"assembled output appeared during verification: {output}")
        review.rename(output)
    print(output / "native-packages.json")


def artifact_metadata(args, package_format):
    results = {}
    for rid in ARCHITECTURES[package_format]:
        name = artifact_name(args.product, args.version, rid, package_format)
        package = args.packages / name
        if package.is_symlink() or not package.is_file() or not package.stat().st_size:
            raise ValueError(f"missing or invalid package: {package}")
        results[rid] = (f"{args.base_url}/{name}", digest_for(package))
    return results


def homebrew(args, artifacts):
    name, description = PRODUCTS[args.product]
    digest_arm = artifacts["osx-arm64"][1]
    digest_intel = artifacts["osx-x64"][1]
    uri = f"{args.base_url}/confluxor-{args.product}-#{{version}}-#{{arch}}.pkg"
    caveat = (
        "In Finder, open Applications, then Confluxor, and open onboarding.html."
        if args.product == "runtime"
        else "Open a new login shell and run confluxor help to get started."
    )
    return {
        f"Casks/confluxor-{args.product}.rb":
            f'cask "confluxor-{args.product}" do\n'
            '  arch arm: "osx-arm64", intel: "osx-x64"\n\n'
            f'  version "{args.version}"\n'
            f'  sha256 arm:   "{digest_arm}",\n'
            f'         intel: "{digest_intel}"\n\n'
            f'  url "{uri}"\n  name "{name}"\n  desc "{description}"\n'
            f'  homepage "{HOMEPAGE}"\n\n'
            '  depends_on macos: ">= :sonoma"\n\n'
            f'  pkg "confluxor-{args.product}-#{{version}}-#{{arch}}.pkg"\n\n'
            f'  uninstall pkgutil: "{APPLE_PACKAGE_PREFIX}.{args.product}"\n\n'
            f'  caveats <<~EOS\n    {caveat}\n  EOS\nend\n'
    }


def winget(args, artifacts):
    name, description = PRODUCTS[args.product]
    identifier = (f"{WINGET_PREFIX}.CLI" if args.product == "cli" else f"{WINGET_PREFIX}.Runtime")
    schema = "1.6.0"
    base = f"PackageIdentifier: {identifier}\nPackageVersion: {args.version}\n"
    root = f"manifests/{identifier[0].lower()}/{identifier.replace('.', '/')}/{args.version}"
    installers = "".join(
        f"- Architecture: {ARCHITECTURES['msi'][rid]}\n"
        f"  InstallerUrl: {json.dumps(url)}\n  InstallerSha256: {digest.upper()}\n"
        for rid, (url, digest) in artifacts.items()
    )
    return {
        f"{root}/{identifier}.yaml":
            base + f"DefaultLocale: en-US\nManifestType: version\nManifestVersion: {schema}\n",
        f"{root}/{identifier}.locale.en-US.yaml":
            base + f"PackageLocale: en-US\nPublisher: Confluxor\nPackageName: {name}\n"
            f"License: Confluxor Public License 1.1\nShortDescription: {description}\nPackageUrl: {HOMEPAGE}\n"
            f"ManifestType: defaultLocale\nManifestVersion: {schema}\n",
        f"{root}/{identifier}.installer.yaml":
            base + "InstallerType: msi\nScope: machine\nMinimumOSVersion: 10.0.22000.0\n"
            "UpgradeBehavior: install\nInstallers:\n" + installers +
            f"ManifestType: installer\nManifestVersion: {schema}\n",
    }


def channels(args):
    package_format, render = {"homebrew": ("pkg", homebrew), "winget": ("msi", winget)}[args.channel]
    files = render(args, artifact_metadata(args, package_format))
    args.output.mkdir(parents=True, exist_ok=False)
    for name, contents in files.items():
        path = args.output / name
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("x", encoding="utf-8", newline="\n") as stream:
            stream.write(contents)
    print(args.output)


def apt_index(args):
    # dpkg-scanpackages produces relative filenames for the flat repository.
    # The generated index is an input to the separately authorised signing step.
    package_dir = args.repository.resolve()
    if not package_dir.is_dir() or not list(package_dir.glob("*.deb")):
        raise ValueError("APT indexing requires a dedicated directory containing .deb files")
    if any(path.is_symlink() or not path.is_file() for path in package_dir.glob("*.deb")):
        raise ValueError("APT indexing requires regular .deb files")
    target = package_dir / "Packages.gz"
    if os.path.lexists(target):
        raise ValueError(f"refusing to replace an existing APT index: {target}")
    result = run("dpkg-scanpackages", "--multiversion", ".", cwd=package_dir, stdout=subprocess.PIPE)
    if not result.stdout.strip():
        raise ValueError("no packages were found by dpkg-scanpackages")
    with target.open("xb") as stream:
        stream.write(gzip.compress(result.stdout, mtime=0))
    print(target)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(required=True)
    binary = commands.add_parser("build", help="build a native package from a staged product")
    binary.add_argument("--payload", required=True, type=Path)
    binary.add_argument("--rid", required=True)
    binary.add_argument("--format", required=True, choices=ARCHITECTURES)
    binary.set_defaults(handler=build)
    metadata = commands.add_parser("channels", help="render metadata from both exact architecture packages")
    metadata.add_argument("channel", choices=("homebrew", "winget"))
    metadata.add_argument("--packages", required=True, type=Path)
    metadata.add_argument("--base-url", required=True, type=release_url)
    metadata.set_defaults(handler=channels)
    for command in (binary, metadata):
        command.add_argument("--output", required=True, type=Path)
        command.add_argument("--version", required=True, type=version_value)
        command.add_argument("--product", required=True, choices=PRODUCTS)
    assembler = commands.add_parser("seal", help="verify and inventory native packages using their build receipts")
    assembler.add_argument("--packages", required=True, type=Path)
    assembler.add_argument("--output", required=True, type=Path)
    assembler.set_defaults(handler=seal)
    apt = commands.add_parser("apt-index", help="index a private flat APT repository without signing it")
    apt.add_argument("--repository", required=True, type=Path)
    apt.set_defaults(handler=apt_index)
    args = parser.parse_args()
    try:
        sys.path.insert(0, str(ROOT / "scripts"))
        from engineering_custody import verification_checkout, verify
        verification_checkout(ROOT)
        verify(os.environ["CONFLUXOR_ENGINEERING_CUSTODY"], [value.absolute() for name, value in vars(args).items() if name in {"payload", "packages", "output", "repository"}])
        args.handler(args)
    except (KeyError, TypeError, ValueError, OSError, subprocess.CalledProcessError) as failure:
        parser.exit(1, f"error: {failure}\n")


if __name__ == "__main__":
    main()
