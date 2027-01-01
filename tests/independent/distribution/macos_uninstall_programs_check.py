"""Check that the macOS uninstaller removes the packaged ChatGPT programs and nothing else there."""

import importlib.util
from pathlib import Path
import tempfile
import unittest


spec = importlib.util.spec_from_file_location(
    "lifecycle", Path(__file__).with_name("macos_lifecycle_behaviour_check.py"))
lifecycle = importlib.util.module_from_spec(spec)
spec.loader.exec_module(lifecycle)


class MacUninstallProgramsTests(unittest.TestCase):
    """Unlike the shared host, this sudo really deletes, but only inside the temporary folder."""

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.base = Path(folder.name).resolve()
        self.host = lifecycle.Host(self.base, [lifecycle.DEFAULT])
        self.library = self.base / "Library/Confluxor"
        self.other = self.base / "Library/Other/keep"
        self.other.parent.mkdir(parents=True)
        self.other.touch()
        for name in ("setup/Confluxor.SenderSetup", "package/guard/Confluxor.CredentialGuard",
                     "package/sender/Confluxor.Worker"):
            path = self.library / name
            path.parent.mkdir(parents=True)
            path.touch()
        self.script = lifecycle.UNINSTALLER.read_text(encoding="utf-8").replace(
            "/Library/Confluxor", str(self.library))
        self.sudo()

    def sudo(self, refuse="nothing"):
        self.host.program("sudo", f"""
echo "$*" >> "{self.base}/sudo-calls"
case $1 in
    /bin/rm|/bin/rmdir)
        [[ "$*" != *"{refuse}"* ]] || exit 1
        for path in "$@"; do case $path in /bin/rm|/bin/rmdir|-rf|--|"{self.base}"/*) ;; *) exit 9 ;; esac; done
        exec "$@" ;;
    /usr/sbin/pkgutil) exit 0 ;;
esac
exit 9""")

    def calls(self):
        path = self.base / "sudo-calls"
        return path.read_text().splitlines() if path.exists() else []

    def uninstall(self, answer="y\n"):
        return self.host.run(self.script, answer)

    def assert_programs_left(self):
        self.assertTrue((self.library / "setup/Confluxor.SenderSetup").exists())
        self.assertTrue((self.library / "package/guard/Confluxor.CredentialGuard").exists())
        self.assertTrue(self.host.installed.exists())

    def test_programs_and_the_empty_folder_are_removed(self):
        result = self.uninstall()
        self.assertEqual(0, result.returncode, result.stderr)
        self.assertFalse(self.library.exists())
        self.assertFalse(self.host.installed.exists())
        self.assertTrue(self.other.exists())
        self.assertIn(str(self.library), result.stdout.split("Continue?")[0])
        self.assertNotIn("still has", result.stdout)

    def test_everything_else_in_the_folder_is_kept_and_named(self):
        (self.library / "chatgpt.lock").touch()
        ledger = self.library / "kept-ledger-example/ledger"
        ledger.mkdir(parents=True)
        (ledger / "used").write_text("permit")
        result = self.uninstall()
        self.assertEqual(0, result.returncode, result.stderr)
        self.assertEqual(["chatgpt.lock", "kept-ledger-example"],
                         sorted(path.name for path in self.library.iterdir()))
        self.assertEqual("permit", (ledger / "used").read_text())
        self.assertFalse(self.host.installed.exists())
        self.assertIn(f"{self.library} still has", result.stdout)

    def test_a_link_in_place_of_the_programs_is_removed_but_not_followed(self):
        (self.library / "package").rename(self.base / "Library/target")
        (self.library / "package").symlink_to(self.base / "Library/target")
        result = self.uninstall()
        self.assertEqual(0, result.returncode, result.stderr)
        self.assertFalse(self.library.exists())
        self.assertTrue((self.base / "Library/target/sender/Confluxor.Worker").exists())

    def test_saying_no_changes_nothing(self):
        for answer in ("n\n", "\n", ""):
            with self.subTest(answer=answer):
                self.assertEqual(0, self.uninstall(answer).returncode)
                self.assertEqual([], self.calls())
                self.assertEqual([], self.host.stopped())
                self.assert_programs_left()

    def test_an_active_setup_is_refused_with_the_programs_in_place(self):
        (self.library / "chatgpt-setup.json").touch()
        result = self.uninstall()
        self.assertEqual(1, result.returncode)
        self.assertIn("Nothing was changed", result.stderr)
        self.assertEqual([], self.calls())
        self.assertEqual([], self.host.stopped())
        self.assert_programs_left()

    def assert_late_setup_is_refused(self, name):
        # The setup program is the only way to take such a setup away again.
        host = self.base / "Applications/Confluxor/host/ConfluxorHost"
        host.write_text(host.read_text() + f'touch "{self.library / name}"\n')
        result = self.uninstall()
        self.assertEqual(1, result.returncode, result.stdout)
        self.assertIn("Nothing was removed", result.stderr)
        self.assertEqual([], self.calls())
        self.assert_programs_left()

    def test_a_setup_record_made_while_the_services_stop_keeps_the_programs(self):
        self.assert_late_setup_is_refused("chatgpt-setup.json")

    def test_a_chatgpt_folder_made_while_the_services_stop_keeps_the_programs(self):
        self.assert_late_setup_is_refused("ChatGPT")

    def test_the_uninstaller_stays_when_the_programs_cannot_be_removed(self):
        self.sudo(refuse=str(self.library))
        result = self.uninstall()
        self.assertNotEqual(0, result.returncode)
        self.assertNotIn("was removed", result.stdout)
        self.assertTrue(self.host.installed.exists())
        self.assertFalse(any("pkgutil" in call for call in self.calls()))
        self.sudo()
        self.assertEqual(0, self.uninstall().returncode)
        self.assertFalse(self.library.exists())
        self.assertFalse(self.host.installed.exists())


if __name__ == "__main__":
    unittest.main()
