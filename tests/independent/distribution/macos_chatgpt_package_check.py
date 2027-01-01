"""Offline checks for the Apple Silicon runtime's ChatGPT programs."""

import importlib.util
import json
from pathlib import Path
import re
import shutil
import subprocess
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


build = load("distribution/build.py")
installers = load("distribution/installers.py")
release = load("release/inventory.py")
PROJECTS = {
    "setup": ("Confluxor.SenderSetup", "Confluxor.SenderSetup"),
    "package/guard": ("Confluxor.CredentialGuard", "Confluxor.CredentialGuard"),
    "package/certificate-lists": ("Confluxor.CertificateLists.Refresh", "confluxor-certificate-lists"),
    "package/sender": ("Confluxor.Worker", "Confluxor.Worker"),
}
PROGRAMS = {f"{folder}/{name}" for folder, (_, name) in PROJECTS.items()} | {
    "package/sender/Confluxor.SubscriptionIngress", "package/sender/local-identity-signer",
}
RUNTIME = {"Confluxor.Worker": 0o755, "host/ConfluxorHost": 0o755, "onboarding.html": 0o644}
LIBRARY = "Library/Confluxor"
APP = "Applications/Confluxor"


def put(path, mode=0o644):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b"fixture")
    path.chmod(mode)


def programs(chat):
    for name in PROGRAMS:
        put(chat / name, 0o775)
    put(chat / "setup/support.dll", 0o664)
    for folder in chat.rglob("*"):
        if folder.is_dir():
            folder.chmod(0o775)


class PackageChecks(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.source = self.root / "runtime/osx-arm64"
        for name, mode in RUNTIME.items():
            put(self.source / name, mode)
        self.chat = self.source / "chatgpt"

    def test_setup_layout(self):
        layout = (ROOT / "src/Confluxor.SenderSetup/SetupLayout.cs").read_text()
        names = dict(re.findall(r'(\w+)\s*=\s*"([^"]+)"', layout))

        def child(field, parent):
            return re.search(rf'{field} => Path.Combine\({parent}, "([^"]+)"\)', layout)[1]

        self.assertEqual("/" + LIBRARY, names["Library"] + "/" + child("Base", "Library"))
        self.assertEqual("package", child("Package", "Base"))
        guard = child("GuardPrograms", "Programs")
        sender = child("SenderPrograms", "Programs")
        expected = {guard + "/" + names["GuardProgramName"],
                    names["ListsFolderName"] + "/" + names["ListsProgramName"]}
        expected.update(sender + "/" + names[key] for key in ("SenderProgramName", "TlsHelperName", "OwnerHelperName"))
        self.assertEqual(expected, {name.removeprefix("package/") for name in PROGRAMS if name.startswith("package/")})

    def refused(self, product="runtime", arch="arm64"):
        work = Path(tempfile.mkdtemp(dir=self.root))
        output = work / "out.pkg"
        with patch.object(installers, "run") as run:
            with self.assertRaises(ValueError):
                installers.build_macos(self.source, product, "1.0.0", arch, work, output)
            run.assert_not_called()
            self.assertFalse(output.exists())

    def test_missing_program(self):
        programs(self.chat)
        for name in sorted(PROGRAMS):
            with self.subTest(name=name):
                (self.chat / name).unlink()
                self.refused()
                put(self.chat / name, 0o755)

    def test_non_executable_program(self):
        programs(self.chat)
        (self.chat / "package/sender/local-identity-signer").chmod(0o644)
        self.refused()

    def test_unexpected_entries(self):
        programs(self.chat)
        for name in ("other", "package/other"):
            with self.subTest(name=name):
                (self.chat / name).mkdir()
                self.refused()
                (self.chat / name).rmdir()

    def test_wrong_mac_payload(self):
        programs(self.chat)
        for product, arch in (("cli", "arm64"), ("runtime", "x86_64")):
            with self.subTest(product=product):
                self.refused(product, arch)

    def test_other_staged_payloads(self):
        for product, rid in (("cli", "osx-arm64"), ("runtime", "osx-x64"),
                             ("runtime", "linux-arm64"), ("runtime", "win-x64")):
            with self.subTest(product=product, rid=rid):
                source = self.root / product / rid
                for name, mode in (RUNTIME if product == "runtime" else {"confluxor": 0o755}).items():
                    extension = ".exe" if rid.startswith("win-") and mode == 0o755 else ""
                    put(source / (name + extension), mode)
                installers.staged_payload(self.root, product, rid)
                (source / "chatgpt").mkdir()
                with self.assertRaises(ValueError):
                    installers.staged_payload(self.root, product, rid)

    def test_transport_directory_allowed(self):
        programs(self.chat)
        (self.chat / "package/transport").mkdir()
        with patch.object(installers, "run"):
            installers.build_macos(self.source, "runtime", "1.0.0", "arm64", self.root, self.root / "out.pkg")
        self.assertTrue((self.root / "root" / LIBRARY / "package/transport").is_dir())

    def test_publish_and_inventory(self):
        is_file = Path.is_file

        def run(command, *args, **kwargs):
            if command[0] == "/usr/bin/swiftc":
                put(Path(command[-1]), 0o755)
            return {"--version": "10.0.405", "--list-sdks": "10.0.405 [/fixture/sdk]",
                    "show": "1"}.get(command[1], "a" * 40)

        def snapshot(revision, source, scratch):
            for name in build.NOTICE_NAMES:
                put(source / ("docs/legal" if name in ("LICENSE-BASE.txt", "COPYRIGHT") else "") / name)

        def publish(source, scratch, project, assembly, rid, output, *args, with_mac_subscription_ingress=False):
            folder = output.relative_to(scratch / "output").as_posix()
            calls[folder] = (project.as_posix(), assembly, rid, with_mac_subscription_ingress)
            put(output / assembly, 0o755)
            put(output / (assembly + ".dependencies.json"))
            if with_mac_subscription_ingress:
                put(output / "Confluxor.SubscriptionIngress", 0o755)

        for enabled in (False, True):
            calls = {}
            output = self.root / str(enabled)
            args = SimpleNamespace(output=output, version="1.0.0", rid=build.RIDS, with_portal=False,
                                   committed_source=True, with_mac_subscription_ingress=enabled)
            with (self.subTest(enabled=enabled), patch.object(build.platform, "system", return_value="Darwin"),
                  patch.object(Path, "is_file", lambda p: str(p) == "/usr/bin/swiftc" or is_file(p)),
                  patch.object(shutil, "which", return_value="fixture"), patch.object(build, "run", side_effect=run) as runner,
                  patch.object(build, "source_snapshot", snapshot), patch.object(build, "convert", return_value=Path("fixture")),
                  patch.object(build, "copy_runtime_overlay"), patch.object(build.mac_app, "build"),
                  patch.object(build, "publish", publish), patch.object(build, "add_archive"), patch("builtins.print")):
                build.build(args)
                prefix = "runtime/osx-arm64/chatgpt/"
                expected = {prefix + folder: (f"src/{project}/{project}.csproj", assembly, "osx-arm64",
                                              folder == "package/sender")
                            for folder, (project, assembly) in PROJECTS.items()}
                self.assertEqual(expected, {k: v for k, v in calls.items() if "/chatgpt" in k})
                for rid in build.RIDS:
                    self.assertEqual(enabled and rid.startswith("osx-"), calls["runtime/" + rid][3])
                runtime = output / "runtime/osx-arm64"
                self.assertEqual(1, sum(c.args[0][-1].endswith("/local-identity-signer") for c in runner.call_args_list))
                self.assertEqual((runtime / "local-identity-signer").read_bytes(),
                                 (runtime / "chatgpt/package/sender/local-identity-signer").read_bytes())
                files = json.loads((runtime / "distribution.json").read_text())["files"]
                modes = {item["path"]: item["mode"] for item in files if item["path"].startswith("chatgpt/")}
                wanted = {"chatgpt/" + path: "0755" for path in PROGRAMS}
                wanted.update({f"chatgpt/{folder}/{name}.dependencies.json": "0644"
                               for folder, (_, name) in PROJECTS.items()})
                self.assertEqual(wanted, modes)

    def test_exact_dependency_paths(self):
        paths = {f"cli/{rid}/confluxor" for rid in ("linux-arm64", "osx-arm64")}
        paths.update(f"runtime/{rid}/{name}" for rid in ("linux-arm64", "osx-arm64")
                     for name in ("Confluxor.Worker", "host/ConfluxorHost", "database/DatabaseOperations"))
        paths.update(f"runtime/osx-arm64/chatgpt/{folder}/{name}" for folder, (_, name) in PROJECTS.items())

        def graph(name):
            target = "test/" + name.split("/")[1]
            build.write_json(self.root / (name + ".deps.json"),
                             {"runtimeTarget": {"name": target}, "targets": {target: {}}, "libraries": {}})
            build.write_json(self.root / (name + ".dependencies.json"), {"runtimeTarget": target, "sdkAppHost": None})

        for name in paths:
            (self.root / name).parent.mkdir(parents=True, exist_ok=True)
            graph(name)
        with self.subTest(case="exact"):
            self.assertEqual({name + ".deps.json" for name in paths},
                             {g["path"] for g in release.resolved_graphs(self.root, {})})
        extra = "runtime/osx-arm64/extra"
        graph(extra)
        with self.subTest(case="extra"), self.assertRaises(ValueError):
            release.resolved_graphs(self.root, {})
        (self.root / "runtime/osx-arm64/chatgpt/package/sender/Confluxor.Worker.deps.json").unlink()
        with self.subTest(case="substitution"), self.assertRaises(ValueError):
            release.resolved_graphs(self.root, {})
        (self.root / (extra + ".deps.json")).unlink()
        with self.subTest(case="missing"), self.assertRaises(ValueError):
            release.resolved_graphs(self.root, {})


@unittest.skipUnless(shutil.which("pkgbuild"), "requires Apple package tools")
class FinishedPackage(unittest.TestCase):
    def check_package(self, include_chat):
        with tempfile.TemporaryDirectory() as folder:
            work = Path(folder).resolve()
            source = work / "source"
            expected = {f"{APP}/{name}": mode for name, mode in RUNTIME.items()}
            for name, mode in RUNTIME.items():
                put(source / name, mode)
            if include_chat:
                programs(source / "chatgpt")
                for name in PROGRAMS:
                    expected[f"{LIBRARY}/{name}"] = 0o755
                expected[f"{LIBRARY}/setup/support.dll"] = 0o644
            for name in list(expected):
                for parent in Path(name).parents:
                    expected[str(parent)] = 0o755
            output = work / "out.pkg"
            installers.build_macos(source, "runtime", "1.0.0", "arm64", work, output)
            subprocess.run(["pkgutil", "--expand", output, work / "expanded"], check=True)
            component = work / "expanded/runtime.pkg"
            scripts = component / "Scripts"
            self.assertEqual(["preinstall"], [p.name for p in scripts.iterdir() if not p.name.startswith("._")])
            self.assertEqual(installers.macos_runtime_preinstall().encode(), (scripts / "preinstall").read_bytes())
            bom = subprocess.check_output(["lsbom", component / "Bom"], text=True)
            actual = {}
            for line in bom.splitlines():
                name, mode, owner, *_ = line.split("\t")
                if Path(name).name.startswith("._"):
                    continue
                self.assertEqual("0/0", owner, name)
                actual[str(Path(name))] = int(mode, 8) & 0o7777
            self.assertEqual(expected, actual)

    def test_root_owned_runtime_and_programs(self):
        self.check_package(True)

    def test_unchanged_runtime_without_chatgpt(self):
        self.check_package(False)


if __name__ == "__main__":
    unittest.main()
