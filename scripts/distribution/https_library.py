"""Build the personal ChatGPT sender's HTTPS library from pinned source archives. Nothing is downloaded here."""

import ctypes
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tarfile

PINS = "deploy/crypto/https-library.json"
BRIDGE = "deploy/crypto/hybrid-curl.c"
RECORD = "https-library.json"
ROOT_NAME = "root.der"
LIBRARY = "bridge.dylib"
# The sender refuses a larger root file.
MAXIMUM_ROOT_BYTES = 32768
# The package itself also runs on older versions, but the ChatGPT setup allows only macOS 27 (TestedVersions in SenderSetup.cs).
MACOS = "27.0"
# A folder that only root could create, so no other account can supply OpenSSL settings or modules.
NO_FOLDER = "/var/empty/confluxor-openssl"
EXPORTS = {
    "ox_curl_initialize", "ox_curl_transfer", "ox_curl_transfer_revocation_v1", "ox_curl_transfer_revocation_v2",
    "ox_curl_transfer_connected_v1", "ox_curl_source_open_v1", "ox_curl_source_send_v1", "ox_curl_source_receive_v1",
    "ox_curl_source_close_v1",
}
SYSTEM_LIBRARIES = {
    "/usr/lib/libSystem.B.dylib",
    "/System/Library/Frameworks/CoreFoundation.framework/Versions/A/CoreFoundation",
    "/System/Library/Frameworks/SystemConfiguration.framework/Versions/A/SystemConfiguration",
}
OPENSSL_OPTIONS = ("darwin64-arm64-cc", "no-shared", "no-tests", "no-docs", "no-apps", "no-module", "no-legacy",
                   "no-autoload-config", f"--prefix={NO_FOLDER}", f"--openssldir={NO_FOLDER}")
CURL_OPTIONS = (
    "--enable-option-checking=fatal",
    "--disable-shared", "--enable-static", "--disable-dependency-tracking", "--enable-threaded-resolver",
    "--disable-openssl-auto-load-config", "--without-ca-bundle", "--without-ca-path", "--without-ca-fallback",
    "--without-zlib", "--without-brotli", "--without-zstd", "--without-libpsl", "--without-nghttp2", "--without-ngtcp2",
    "--without-nghttp3", "--without-libidn2", "--without-libssh2", "--without-gssapi",
    "--disable-ftp", "--disable-file", "--disable-ipfs", "--disable-ldap", "--disable-ldaps", "--disable-rtsp",
    "--disable-dict", "--disable-telnet", "--disable-tftp", "--disable-pop3", "--disable-imap", "--disable-smtp",
    "--disable-gopher", "--disable-mqtt", "--disable-websockets", "--disable-alt-svc", "--disable-hsts", "--disable-doh",
    "--disable-cookies", "--disable-aws", "--disable-manual", "--disable-docs", "--disable-libcurl-option",
)


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def checked_pins(pins):
    sources = pins["sources"]
    if pins["schemaVersion"] != 1 or [source["name"] for source in sources] != ["curl", "openssl"]:
        raise ValueError("The HTTPS library needs exactly the pinned curl and OpenSSL sources.")
    for source in sources:
        if (not re.fullmatch(r"[0-9]+(?:\.[0-9]+){2}", source["version"]) or
                not re.fullmatch(re.escape(f"{source['name']}-{source['version']}") + r"\.tar\.(?:gz|xz)", source["archive"]) or
                not re.fullmatch(r"[A-Za-z0-9.]+", source["licenseFile"]) or
                not re.fullmatch(r"[0-9a-f]{64}", source["sha256"])):
            raise ValueError(f"The pin of {source['name']} is not valid.")
    if not re.fullmatch(r"[0-9a-f]{64}", pins["root"]["sha256"] or ""):
        raise ValueError("The root certificate for OpenAI is not approved yet.")
    return pins


def unpack(archive, folder, name):
    """Return the archive's only top folder. Links are refused, and the data filter refuses devices and unsafe paths."""
    folder.mkdir()
    try:
        with tarfile.open(archive) as source:
            members = source.getmembers()
            for member in members:
                path = Path(member.name)
                if path.is_absolute() or ".." in path.parts or path.parts[:1] != (name,):
                    raise ValueError(f"{archive.name} contains an unexpected path.")
                if member.issym() or member.islnk():
                    raise ValueError(f"{archive.name} contains a link.")
            source.extractall(folder, members, filter="data")
    except tarfile.TarError as error:
        raise ValueError(f"{archive.name} cannot be unpacked safely.") from error
    return folder / name


def capture(command, *, env=None):
    return subprocess.run(command, check=True, text=True, stdout=subprocess.PIPE, env=env).stdout


def compile_library(sources, bridge, work, output):
    # Only Apple's tools: a Homebrew compiler, library or setting must not reach the product.
    env = {"PATH": "/usr/bin:/bin:/usr/sbin:/sbin", "HOME": str(work), "TMPDIR": str(work), "LC_ALL": "C",
           "SOURCE_DATE_EPOCH": "0", "ZERO_AR_DATE": "1"}
    target = f"-mmacosx-version-min={MACOS}"
    flags = f"-O2 {target} -ffile-prefix-map={work}=."
    jobs = f"-j{os.cpu_count() or 1}"

    def run(command, folder):
        subprocess.run(command, cwd=folder, env=env, check=True, stdout=subprocess.DEVNULL)

    installed = work / "openssl"
    # OpenSSL compiles with relative paths and stores its flags in the library, so no flag may name a folder of this Mac.
    run(["/usr/bin/perl", "./Configure", *OPENSSL_OPTIONS, target], sources["openssl"])
    run(["/usr/bin/make", jobs, "build_libs"], sources["openssl"])
    run(["/usr/bin/make", "install_dev", f"DESTDIR={installed}"], sources["openssl"])
    openssl = installed / NO_FOLDER.lstrip("/")
    run(["./configure", "CC=/usr/bin/cc", f"CFLAGS={flags}", f"--prefix={work / 'curl'}", f"--with-openssl={openssl}",
         *CURL_OPTIONS], sources["curl"])
    run(["/usr/bin/make", jobs, "-C", "lib", "install"], sources["curl"])
    run(["/usr/bin/make", "-C", "include", "install"], sources["curl"])
    run(["/usr/bin/cc", "-std=c11", *flags.split(), f"-ffile-prefix-map={bridge.parent}=bridge", "-Wall", "-Wextra", "-Werror", "-arch", "arm64", "-dynamiclib",
         "-install_name", "libconfluxor-oauth.dylib", "-Wl,-dead_strip",
         *(f"-Wl,-exported_symbol,_{name}" for name in sorted(EXPORTS)),
         f"-I{work / 'curl/include'}", f"-I{openssl / 'include'}", str(bridge),
         str(work / "curl/lib/libcurl.a"), str(openssl / "lib/libssl.a"), str(openssl / "lib/libcrypto.a"),
         "-framework", "SystemConfiguration", "-framework", "CoreFoundation", "-o", str(output)], work)


def initialize(library):
    return ctypes.CDLL(str(library)).ox_curl_initialize()


def inspect_library(library, work):
    if capture(["/usr/bin/lipo", "-archs", str(library)]).split() != ["arm64"]:
        raise ValueError("The HTTPS library is not built for Apple Silicon only.")
    loads = {line.split(" (", 1)[0].strip() for line in capture(["/usr/bin/otool", "-L", str(library)]).splitlines()[1:]}
    if loads - {"libconfluxor-oauth.dylib"} != SYSTEM_LIBRARIES:
        raise ValueError("The HTTPS library loads something other than the expected macOS libraries.")
    exports = {line.split()[-1] for line in capture(["/usr/bin/nm", "-gU", str(library)]).splitlines() if line.strip()}
    if exports != {f"_{name}" for name in EXPORTS}:
        raise ValueError("The HTTPS library does not offer exactly the expected functions.")
    content = library.read_bytes()
    # The parent also holds the source of the bridge.
    if any(path in content for path in (str(work.parent).encode(), b"/Users/", b"/opt/homebrew", b"/usr/local")):
        raise ValueError("The HTTPS library contains a path of the build Mac.")
    # The library itself compares the versions of curl and OpenSSL with the ones in its source.
    if initialize(library) != 1:
        raise ValueError("The HTTPS library refuses its own curl or OpenSSL version.")


def stage(source, inputs, pins, work, output):
    checked_pins(pins)
    files = {item["archive"]: item["sha256"] for item in pins["sources"]} | {ROOT_NAME: pins["root"]["sha256"]}
    if inputs.is_symlink() or not inputs.is_dir() or {path.name for path in inputs.iterdir()} != set(files):
        raise ValueError("The folder with the HTTPS library's inputs must hold exactly: " + ", ".join(sorted(files)))
    work = work.resolve() / "https-library"
    if re.search(r"\s", f"{work}{source}"):
        raise ValueError("The HTTPS library cannot be built in a folder whose path has a space.")
    work.mkdir()
    for name, expected in files.items():
        if (inputs / name).is_symlink() or not (inputs / name).is_file():
            raise ValueError(f"{name} must be a regular file.")
        # The copy is checked, so a later change of the original has no effect.
        shutil.copyfile(inputs / name, work / name)
        if digest(work / name) != expected:
            raise ValueError(f"{name} differs from its pinned SHA-256.")
    if not 0 < (work / ROOT_NAME).stat().st_size <= MAXIMUM_ROOT_BYTES:
        raise ValueError("The root certificate has an unexpected size.")
    sources, licenses = {}, {}
    for item in pins["sources"]:
        name = f"{item['name']}-{item['version']}"
        sources[item["name"]] = unpack(work / item["archive"], work / f"{item['name']}-source", name)
        text = sources[item["name"]] / item["licenseFile"]
        if text.is_symlink() or not text.is_file() or not text.stat().st_size:
            raise ValueError(f"{item['archive']} has no licence text {item['licenseFile']}.")
        licenses[f"third-party/{item['name']}/{item['version']}/LICENSE.txt"] = text.read_bytes()
    library = work / LIBRARY
    compile_library(sources, source / BRIDGE, work, library)
    inspect_library(library, work)
    output.mkdir(parents=True)
    shutil.copyfile(library, output / LIBRARY)
    shutil.copyfile(work / ROOT_NAME, output / ROOT_NAME)
    for name, text in licenses.items():
        (output / name).parent.mkdir(parents=True)
        (output / name).write_bytes(text)
    (output / RECORD).write_text(json.dumps({
        "schemaVersion": 1, "inputs": pins, "bridgeSourceSha256": digest(source / BRIDGE),
        "files": {name: digest(output / name) for name in (LIBRARY, ROOT_NAME)},
    }, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    for path in output.rglob("*"):
        path.chmod(0o755 if path.is_dir() else 0o644)


def checked_folder(folder):
    """Check a staged library against its own record and return the record."""
    found = set()
    for path in folder.rglob("*"):
        if path.is_symlink() or not (path.is_file() or path.is_dir()):
            raise ValueError("The HTTPS library's folder contains a link or special file.")
        if path.is_file():
            found.add(path.relative_to(folder).as_posix())
    if RECORD not in found:
        raise ValueError("The HTTPS library has no record.")
    record = json.loads((folder / RECORD).read_text(encoding="utf-8"))
    if record["schemaVersion"] != 1:
        raise ValueError("The HTTPS library's record has an unknown version.")
    pins = checked_pins(record["inputs"])
    texts = {f"third-party/{item['name']}/{item['version']}/LICENSE.txt" for item in pins["sources"]}
    if found != {LIBRARY, ROOT_NAME, RECORD} | texts:
        raise ValueError("The HTTPS library, its root certificate or its licences are not complete, or something else is there.")
    if not all((folder / name).stat().st_size for name in texts):
        raise ValueError("A licence text of the HTTPS library is empty.")
    if (record["files"] != {name: digest(folder / name) for name in (LIBRARY, ROOT_NAME)} or
            record["files"][ROOT_NAME] != pins["root"]["sha256"]):
        raise ValueError("The HTTPS library or its root certificate differs from its record.")
    return record
