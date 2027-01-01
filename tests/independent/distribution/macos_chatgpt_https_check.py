"""Offline checks for the sender's HTTPS library, root certificate and licences in the Mac package."""

import importlib.util
import io
import json
from pathlib import Path
import re
import shutil
import subprocess
import tarfile
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[3]


def load(script):
    spec = importlib.util.spec_from_file_location(Path(script).stem, ROOT / "scripts" / script)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


https = load("distribution/https_library.py")
build = load("distribution/build.py")
installers = load("distribution/installers.py")
release = load("release/inventory.py")
TRANSPORT = "chatgpt/package/transport"
NAMES = {"bridge.dylib", "root.der", "https-library.json", "third-party/curl/1.2.3/LICENSE.txt",
         "third-party/openssl/4.5.6/LICENSE.txt"}


def archive(path, folder, license_name, extra=()):
    with tarfile.open(path, "w:gz") as output:
        for name, kind, value in ((f"{folder}/{license_name}", tarfile.REGTYPE, f"{folder} terms"),
                                  (f"{folder}/configure", tarfile.REGTYPE, "fixture"), *extra):
            member = tarfile.TarInfo(name)
            member.type = kind
            if kind == tarfile.REGTYPE:
                member.size = len(value)
                output.addfile(member, io.BytesIO(value.encode()))
            else:
                member.linkname = value
                output.addfile(member)


class HttpsChecks(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.inputs = self.root / "inputs"
        self.inputs.mkdir()
        archive(self.inputs / "curl-1.2.3.tar.gz", "curl-1.2.3", "COPYING")
        archive(self.inputs / "openssl-4.5.6.tar.gz", "openssl-4.5.6", "LICENSE.txt")
        (self.inputs / "root.der").write_bytes(b"root")
        self.pins = {
            "schemaVersion": 1,
            "sources": [self.source("curl", "1.2.3", "curl", "COPYING"),
                        self.source("openssl", "4.5.6", "Apache-2.0", "LICENSE.txt")],
            "root": {"name": "Fixture", "origin": "https://example.test/root", "sha256": https.digest(self.inputs / "root.der")},
        }
        self.compiled = []

    def source(self, name, version, terms, license_file):
        file = f"{name}-{version}.tar.gz"
        return {"name": name, "version": version, "archive": file, "url": f"https://example.test/{file}",
                "license": terms, "licenseFile": license_file, "sha256": https.digest(self.inputs / file)}

    def repin(self):
        for source in self.pins["sources"]:
            source["sha256"] = https.digest(self.inputs / source["archive"])

    def compile(self, sources, bridge, work, output):
        self.assertEqual({"curl", "openssl"}, set(sources))
        for name, folder in sources.items():
            self.assertTrue((folder / "configure").is_file(), name)
        self.assertEqual(ROOT / "deploy/crypto/hybrid-curl.c", bridge)
        self.compiled.append(output)
        output.write_bytes(b"library")

    def stage(self):
        work = Path(tempfile.mkdtemp(dir=self.root))
        output = work / "transport"
        with patch.object(https, "compile_library", self.compile), patch.object(https, "inspect_library") as inspect:
            https.stage(ROOT, self.inputs, self.pins, work, output)
            inspect.assert_called_once()
        return output

    def refused(self):
        before = len(self.compiled)
        with self.assertRaises(ValueError):
            self.stage()
        self.assertEqual(before, len(self.compiled), "nothing may be compiled")

    def test_proposed_pins(self):
        pins = json.loads((ROOT / "deploy/crypto/https-library.json").read_text())
        self.assertEqual(["curl", "openssl"], [source["name"] for source in pins["sources"]])
        for source in pins["sources"]:
            self.assertRegex(source["sha256"], "^[0-9a-f]{64}$")
            self.assertTrue(source["url"].startswith(("https://curl.se/download/", "https://github.com/openssl/openssl/releases/")))
            self.assertTrue(source["url"].endswith("/" + source["archive"]))
            self.assertIn(source["version"], source["archive"])
        if pins["root"]["sha256"] is None:
            with self.assertRaisesRegex(ValueError, "root certificate"):
                https.checked_pins(pins)
        else:
            https.checked_pins(pins)

    def test_bad_pins(self):
        https.checked_pins(self.pins)
        changes = (lambda p: p.update(schemaVersion=2), lambda p: p["sources"].pop(), lambda p: p["sources"].reverse(),
                   lambda p: p["sources"][0].update(sha256="A" * 64), lambda p: p["sources"][0].update(archive="../x.tar.gz"),
                   lambda p: p["sources"][0].update(licenseFile="../COPYING"), lambda p: p["sources"][1].update(version="a/b"),
                   lambda p: p["root"].update(sha256=None))
        for index, change in enumerate(changes):
            with self.subTest(index=index):
                pins = json.loads(json.dumps(self.pins))
                change(pins)
                with self.assertRaises(ValueError):
                    https.checked_pins(pins)

    def test_complete_result(self):
        output = self.stage()
        self.assertEqual(NAMES, {p.relative_to(output).as_posix() for p in output.rglob("*") if p.is_file()})
        self.assertEqual({0o644}, {p.stat().st_mode & 0o7777 for p in output.rglob("*") if p.is_file()})
        self.assertEqual("curl-1.2.3 terms", (output / "third-party/curl/1.2.3/LICENSE.txt").read_text())
        record = json.loads((output / "https-library.json").read_text())
        self.assertEqual(self.pins, record["inputs"])
        self.assertEqual({"bridge.dylib": https.digest(output / "bridge.dylib"), "root.der": self.pins["root"]["sha256"]},
                         record["files"])
        self.assertEqual(https.digest(ROOT / "deploy/crypto/hybrid-curl.c"), record["bridgeSourceSha256"])

    def test_changed_inputs(self):
        for name in ("curl-1.2.3.tar.gz", "openssl-4.5.6.tar.gz", "root.der"):
            with self.subTest(name=name):
                path = self.inputs / name
                original = path.read_bytes()
                path.write_bytes(original + b"x")
                self.refused()
                path.write_bytes(original)
        self.stage()

    def test_missing_extra_and_linked_inputs(self):
        path = self.inputs / "root.der"
        path.rename(self.root / "root.der")
        self.refused()
        path.symlink_to(self.root / "root.der")
        self.refused()
        path.unlink()
        (self.root / "root.der").rename(path)
        (self.inputs / "other").write_bytes(b"x")
        self.refused()

    def test_unsafe_archives(self):
        cases = {"traversal": ("curl-1.2.3/../../escaped", tarfile.REGTYPE, "x"), "absolute": ("/escaped", tarfile.REGTYPE, "x"),
                 "second folder": ("other/file", tarfile.REGTYPE, "x"), "link": ("curl-1.2.3/link", tarfile.SYMTYPE, "../../escaped"),
                 "hard link": ("curl-1.2.3/link", tarfile.LNKTYPE, "../escaped"),
                 "inner link": ("curl-1.2.3/link", tarfile.SYMTYPE, "configure"),
                 "device": ("curl-1.2.3/pipe", tarfile.FIFOTYPE, "")}
        for name, extra in cases.items():
            with self.subTest(name=name):
                archive(self.inputs / "curl-1.2.3.tar.gz", "curl-1.2.3", "COPYING", [extra])
                self.repin()
                self.refused()
                self.assertFalse(list(self.root.rglob("escaped")))

    def test_archive_without_its_license(self):
        archive(self.inputs / "curl-1.2.3.tar.gz", "curl-1.2.3", "OTHER")
        self.repin()
        self.refused()

    def test_root_size(self):
        for size, good in ((0, False), (32768, True), (32769, False)):
            with self.subTest(size=size):
                (self.inputs / "root.der").write_bytes(b"x" * size)
                self.pins["root"]["sha256"] = https.digest(self.inputs / "root.der")
                self.stage() if good else self.refused()

    def test_compile_commands(self):
        calls = []
        with (patch.object(https.subprocess, "run", lambda command, **options: calls.append((command, options))),
              patch.dict(https.os.environ, {"CFLAGS": "-I/opt/homebrew/include", "OPENSSL_CONF": "/x", "PATH": "/opt/homebrew/bin"})):
            sources = {name: self.root / f"{name}-source" for name in ("curl", "openssl")}
            https.compile_library(sources, self.root / "source/hybrid-curl.c", self.root, self.root / "bridge.dylib")
        for command, options in calls:
            with self.subTest(command=command[:2]):
                self.assertTrue(command[0] == "./configure" or command[0].startswith("/usr/bin/"), command[0])
                self.assertEqual({"PATH", "HOME", "TMPDIR", "LC_ALL", "SOURCE_DATE_EPOCH", "ZERO_AR_DATE"}, set(options["env"]))
                self.assertEqual("/usr/bin:/bin:/usr/sbin:/sbin", options["env"]["PATH"])
                self.assertIs(True, options["check"])
                self.assertNotIn("homebrew", " ".join(command))
        openssl, = (command for command, _ in calls if "./Configure" in command)
        self.assertNotIn(str(self.root), " ".join(openssl))
        self.assertLessEqual({"no-shared", "no-module", "no-autoload-config"}, set(openssl))
        configure, = (command for command, _ in calls if command[0] == "./configure")
        # Without the first, configure only warns about an option that it does not know.
        self.assertLessEqual({"--enable-option-checking=fatal", "--disable-openssl-auto-load-config", "--without-ca-bundle",
                              "--without-ca-path", "--without-ca-fallback"}, set(configure))
        link = calls[-1][0]
        self.assertEqual({f"-Wl,-exported_symbol,_{name}" for name in https.EXPORTS},
                         {part for part in link if "exported_symbol" in part})
        self.assertIn(f"-ffile-prefix-map={self.root / 'source'}=bridge", link)
        self.assertIn(str(self.root / "source/hybrid-curl.c"), link)

    def test_build_folder_with_a_space(self):
        self.root = self.root / "with space"
        self.root.mkdir()
        with self.assertRaisesRegex(ValueError, "space"):
            self.stage()
        self.assertEqual([], self.compiled)

    def test_library_runs_where_the_setup_runs(self):
        """The setup allows only the macOS versions on which the sender's network limit was tested."""
        setup = (ROOT / "src/Confluxor.SenderSetup/SenderSetup.cs").read_text()
        supported = [int(major) for major in re.search(r"TestedVersions = \[([0-9, ]+)\]", setup)[1].split(",")]
        self.assertTrue(supported)
        self.assertLessEqual(int(https.MACOS.split(".")[0]), min(supported))

    def test_inspection(self):
        exports = "\n".join(f"0000 T _{name}" for name in sorted(https.EXPORTS))
        loads = "x.dylib:\n\tlibconfluxor-oauth.dylib (c)\n" + "".join(f"\t{name} (c)\n" for name in sorted(https.SYSTEM_LIBRARIES))
        library = self.root / "library"

        def inspect(content=b"clean", loads=loads, exports=exports, arch="arm64", ready=1):
            library.write_bytes(content)
            answers = {"otool": loads, "nm": exports, "lipo": arch}
            with (patch.object(https, "capture", lambda command, *rest: answers[Path(command[0]).name]),
                  patch.object(https, "initialize", return_value=ready)):
                https.inspect_library(library, Path("/private/build/https-library"))

        inspect()
        for name, change in {
            "foreign library": {"loads": loads + "\t/opt/homebrew/lib/libssl.4.dylib (c)\n"},
            "missing function": {"exports": exports.replace("_ox_curl_transfer_connected_v1", "_other")},
            "extra function": {"exports": exports + "\n0000 T _SSL_new"}, "architecture": {"arch": "x86_64"},
            "versions": {"ready": 0}, "Homebrew path": {"content": b"a/opt/homebrew/etc"},
            "build path": {"content": b"a/private/build/https-library/x"}, "source path": {"content": b"a/private/build/source/x"},
            "home folder": {"content": b"a/Users/someone/x"},
        }.items():
            with self.subTest(name=name), self.assertRaises(ValueError):
                inspect(**change)

    def run_build(self, inputs, rids):
        is_file = Path.is_file

        def put(path, mode=0o644):
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(b"fixture")
            path.chmod(mode)

        def run(command, *args, **kwargs):
            if command[0] == "/usr/bin/swiftc":
                put(Path(command[-1]), 0o755)
            return {"--version": "10.0.405", "--list-sdks": "10.0.405 [/fixture/sdk]", "show": "1"}.get(command[1], "a" * 40)

        def snapshot(revision, source, scratch):
            for name in build.NOTICE_NAMES:
                put(source / ("docs/legal" if name in ("LICENSE-BASE.txt", "COPYRIGHT") else "") / name)
            put(source / "deploy/crypto/https-library.json")
            (source / "deploy/crypto/https-library.json").write_text(json.dumps(self.pins))

        def publish(source, scratch, project, assembly, rid, output, *args, **kwargs):
            put(output / assembly, 0o755)

        def stage(source, folder, pins, work, output):
            self.staged.append((folder, pins))
            put(output / "bridge.dylib")

        self.staged = []
        output = Path(tempfile.mkdtemp(dir=self.root)) / "out"
        args = SimpleNamespace(output=output, version="1.0.0", rid=rids, with_portal=False, committed_source=True,
                               with_mac_subscription_ingress=False, https_library_inputs=inputs)
        with (patch.object(build.platform, "system", return_value="Darwin"),
              patch.object(Path, "is_file", lambda p: str(p) == "/usr/bin/swiftc" or is_file(p)),
              patch.object(shutil, "which", return_value="fixture"), patch.object(build, "run", side_effect=run),
              patch.object(build, "source_snapshot", snapshot), patch.object(build, "convert", return_value=Path("fixture")),
              patch.object(build, "copy_runtime_overlay"), patch.object(build.mac_app, "build"),
              patch.object(build, "publish", publish), patch.object(build, "add_archive"),
              patch.object(build.https_library, "stage", stage), patch("builtins.print")):
            build.build(args)
        return output

    def test_build_option(self):
        output = self.run_build(self.inputs, ["osx-arm64", "linux-arm64"])
        self.assertEqual([(self.inputs, self.pins)], self.staged)
        self.assertEqual(["runtime/osx-arm64/" + TRANSPORT + "/bridge.dylib"],
                         [p.relative_to(output).as_posix() for p in output.rglob("bridge.dylib")])
        files = json.loads((output / "runtime/osx-arm64/distribution.json").read_text())["files"]
        self.assertEqual("0644", {item["path"]: item["mode"] for item in files}[TRANSPORT + "/bridge.dylib"])

    def test_build_without_option(self):
        output = self.run_build(None, ["osx-arm64"])
        self.assertEqual([], self.staged)
        self.assertFalse((output / "runtime/osx-arm64" / TRANSPORT).exists())

    def test_build_refuses_other_targets(self):
        with self.assertRaisesRegex(ValueError, "Apple Silicon"):
            self.run_build(self.inputs, ["linux-arm64"])

    def test_build_refuses_open_pins(self):
        self.pins["root"]["sha256"] = None
        with self.assertRaisesRegex(ValueError, "root certificate"):
            self.run_build(self.inputs, ["osx-arm64"])

    def package(self):
        source = self.root / "runtime/osx-arm64"
        shutil.rmtree(source, ignore_errors=True)
        chat = source / "chatgpt"
        for name in ("setup/Confluxor.SenderSetup", "package/guard/Confluxor.CredentialGuard",
                     "package/certificate-lists/confluxor-certificate-lists", "package/sender/Confluxor.Worker",
                     "package/sender/Confluxor.SubscriptionIngress", "package/sender/local-identity-signer"):
            (chat / name).parent.mkdir(parents=True, exist_ok=True)
            (chat / name).write_bytes(b"fixture")
            (chat / name).chmod(0o755)
        shutil.copytree(self.stage(), source / TRANSPORT)
        return chat

    def test_package_needs_a_complete_library(self):
        installers.validate_chatgpt(self.package(), "runtime", "arm64")
        for name in sorted(NAMES):
            with self.subTest(missing=name):
                chat = self.package()
                (chat / "package/transport" / name).unlink()
                with self.assertRaises(ValueError):
                    installers.validate_chatgpt(chat, "runtime", "arm64")
        for name in ("revocations.pem", "third-party/other/1/LICENSE.txt"):
            with self.subTest(extra=name):
                chat = self.package()
                path = chat / "package/transport" / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(b"x")
                with self.assertRaises(ValueError):
                    installers.validate_chatgpt(chat, "runtime", "arm64")
        chat = self.package()
        root, record = (chat / "package/transport" / name for name in ("root.der", "https-library.json"))
        root.write_bytes(b"other")
        with self.subTest(case="changed root"), self.assertRaises(ValueError):
            installers.validate_chatgpt(chat, "runtime", "arm64")
        changed = json.loads(record.read_text())
        changed["files"]["root.der"] = https.digest(root)
        record.write_text(json.dumps(changed))
        with self.subTest(case="unapproved root"), self.assertRaises(ValueError):
            installers.validate_chatgpt(chat, "runtime", "arm64")

    def test_package_refuses_changed_parts(self):
        for name, content in (("bridge.dylib", b"other"), ("third-party/curl/1.2.3/LICENSE.txt", b""), ("https-library.json", None)):
            with self.subTest(name=name):
                chat = self.package()
                path = chat / "package/transport" / name
                if content is None:
                    content = json.dumps(json.loads(path.read_text()) | {"schemaVersion": 2}).encode()
                path.write_bytes(content)
                with self.assertRaises(ValueError):
                    installers.validate_chatgpt(chat, "runtime", "arm64")

    def test_release_record(self):
        payload = self.root
        self.package()
        repo = self.root / "repo"
        (repo / "deploy/crypto").mkdir(parents=True)
        shutil.copy2(ROOT / "deploy/crypto/hybrid-curl.c", repo / "deploy/crypto")

        def commit(pins):
            (repo / "deploy/crypto/https-library.json").write_text(json.dumps(pins))
            for command in (["init", "-q"], ["add", "."], ["-c", "user.name=t", "-c", "user.email=t@example.test",
                                                         "-c", "commit.gpgsign=false", "commit", "-qm", "x", "--allow-empty"]):
                subprocess.run(["git", "-C", repo, *command], check=True)
            return subprocess.check_output(["git", "-C", repo, "rev-parse", "HEAD"], text=True).strip()

        revision = commit(self.pins)
        record = release.https_library(repo, revision, payload)
        self.assertEqual([("curl", "1.2.3", "curl"), ("openssl", "4.5.6", "Apache-2.0")],
                         [(c["name"], c["version"], c["license"]) for c in record["components"]])
        self.assertTrue(all(len(c["licenseTextSha256"]) == 64 for c in record["components"]))
        transport = self.root / "runtime/osx-arm64" / TRANSPORT
        (transport / "bridge.dylib").write_bytes(b"other")
        with self.subTest(case="changed library"), self.assertRaises(ValueError):
            release.https_library(repo, revision, payload)
        self.package()
        other = json.loads(json.dumps(self.pins))
        other["sources"][0]["sha256"] = "0" * 64
        with self.subTest(case="other pins"), self.assertRaises(ValueError):
            release.https_library(repo, commit(other), payload)
        for case, name, content in (("changed root", "root.der", b"other"), ("extra file", "other", b"x"),
                                    ("empty licence", "third-party/curl/1.2.3/LICENSE.txt", b"")):
            self.package()
            (transport / name).write_bytes(content)
            with self.subTest(case=case), self.assertRaises(ValueError):
                release.https_library(repo, revision, payload)
        self.package()
        with (repo / "deploy/crypto/hybrid-curl.c").open("a") as stream:
            stream.write("\n")
        with self.subTest(case="other bridge source"), self.assertRaises(ValueError):
            release.https_library(repo, commit(self.pins), payload)
        shutil.rmtree(transport)
        transport.mkdir()
        with self.subTest(case="empty folder"):
            self.assertIsNone(release.https_library(repo, revision, payload))
        transport.rmdir()
        with self.subTest(case="no library"):
            self.assertIsNone(release.https_library(repo, revision, payload))


if __name__ == "__main__":
    unittest.main()
