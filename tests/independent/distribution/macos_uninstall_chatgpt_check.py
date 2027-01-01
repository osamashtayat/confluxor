"""Check runtime removal with a simulated macOS ChatGPT setup."""

import importlib.util
from pathlib import Path
import tempfile
import unittest


spec = importlib.util.spec_from_file_location(
    "lifecycle", Path(__file__).with_name("macos_lifecycle_behaviour_check.py"))
lifecycle = importlib.util.module_from_spec(spec)
spec.loader.exec_module(lifecycle)


class MacUninstallChatGPTTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        base = Path(folder.name).resolve()
        self.host = lifecycle.Host(base, [lifecycle.DEFAULT])
        self.library = base / "Library/Confluxor"
        self.library.mkdir(parents=True)
        self.script = lifecycle.UNINSTALLER.read_text(encoding="utf-8").replace(
            "/Library/Confluxor", str(self.library))

    def assert_refused(self):
        # Record even a sudo call that would leave the installation untouched.
        sudo = self.host.base / "sudo"
        calls = self.host.base / "sudo-calls"
        self.host.program("sudo", f'echo "$*" >> "{calls}"\n' + sudo.read_text())
        result = self.host.run(self.script, "y\n")
        self.assertEqual(1, result.returncode, result.stdout)
        # Host.run also substitutes the fake sudo path in printed instructions.
        stderr = result.stderr.replace(str(sudo), "sudo")
        self.assertIn("sudo sender-setup uninstall", stderr)
        self.assertIn("Nothing was changed", stderr)
        self.assertEqual("", result.stdout)
        self.assertFalse(calls.exists())
        self.assertEqual([], self.host.stopped())
        self.assertEqual([], self.host.removals())
        self.assertEqual([lifecycle.DEFAULT], self.host.left())

    def assert_removed(self, *before):
        result = self.host.run(self.script, "y\n")
        self.assertEqual(0, result.returncode, result.stderr)
        self.assertEqual([*before, f"/bin/rm -rf -- {self.host.installed}"], self.host.removals())

    def test_setup_record(self):
        (self.library / "chatgpt-setup.json").touch()
        self.assert_refused()

    def test_broken_record_link(self):
        (self.library / "chatgpt-setup.json").symlink_to("missing")
        self.assert_refused()

    def test_chatgpt_folder_alone(self):
        (self.library / "ChatGPT").mkdir()
        self.assert_refused()

    def test_inaccessible_library(self):
        mode = self.library.stat().st_mode
        self.addCleanup(self.library.chmod, mode)
        self.library.chmod(0)
        self.assert_refused()

    def test_retained_files_after_setup_removal(self):
        (self.library / "package").mkdir()
        (self.library / "chatgpt.lock").touch()
        (self.library / "kept-ledger-example").mkdir()
        # Only the packaged programs go. The lock and the ledger of used permits stay.
        self.assert_removed(f"/bin/rm -rf -- {self.library}/setup {self.library}/package")

    def test_absent_library(self):
        self.library.rmdir()
        self.assert_removed()


if __name__ == "__main__":
    unittest.main()
