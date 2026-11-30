"""Execute packaged helpers as installed programs against disposable tools."""

import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from test_workspaces import load_ctl

ROOT = Path(__file__).resolve().parents[1]
HELPER = ROOT / "scripts" / "nightlight-ctl"


class NightlightHelper(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.bin = self.root / "bin"
        self.bin.mkdir()
        (self.bin / "python3").symlink_to(sys.executable)
        self.state = self.root / "hyprsunset.running"
        self.log = self.root / "commands.log"
        self.env = os.environ.copy()
        self.env.update({"PATH": str(self.bin),
                         "TEST_HYPRSUNSET_STATE": str(self.state),
                         "TEST_COMMAND_LOG": str(self.log)})

    def tearDown(self):
        self.tmp.cleanup()

    def command(self, name, body):
        path = self.bin / name
        path.write_text("#!/bin/sh\n" + body + "\n", encoding="utf-8")
        path.chmod(0o755)
        return path

    def run_helper(self, *args):
        return subprocess.run([str(HELPER), *args], env=self.env,
                              capture_output=True, text=True, check=False)

    def configure_tools(self, hypr_exit="0"):
        self.command("pgrep", 'test -e "$TEST_HYPRSUNSET_STATE"')
        self.command("uwsm-app", ': > "$TEST_HYPRSUNSET_STATE"')
        self.command("hyprctl", 'printf "%s\\n" "$*" >> "$TEST_COMMAND_LOG"; exit ' + hypr_exit)
        self.command("omarchy-shell", 'exit 0')

    def test_direct_execution_and_shebang(self):
        self.assertTrue(os.access(HELPER, os.X_OK))
        self.assertTrue(HELPER.read_text(encoding="utf-8").startswith("#!/usr/bin/env python3\n"))
        self.configure_tools()
        self.state.touch()
        result = self.run_helper("set", "4000")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.log.read_text(encoding="utf-8").splitlines(), ["hyprsunset temperature 4000"])

    def test_starts_missing_service_without_stopping_shared_process(self):
        self.configure_tools()
        result = self.run_helper("set", "6500")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue(self.state.exists())
        self.assertEqual(self.log.read_text(encoding="utf-8").splitlines(), [
            "hyprsunset temperature 6500", "hyprsunset identity",
        ])

    def test_freshly_started_service_gets_time_to_listen(self):
        self.configure_tools()
        self.command("hyprctl", 'printf "%s\\n" "$*" >> "$TEST_COMMAND_LOG"; '
                     'test -e "$TEST_HYPRSUNSET_STATE.ready" && exit 0; : > "$TEST_HYPRSUNSET_STATE.ready"; exit 1')
        result = self.run_helper("set", "4000")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.log.read_text(encoding="utf-8").splitlines(), ["hyprsunset temperature 4000"] * 2)

    def test_compositor_command_failure_is_propagated(self):
        self.configure_tools(hypr_exit="9")
        self.state.touch()
        result = self.run_helper("set", "4200")
        self.assertEqual(result.returncode, 9)
        self.assertEqual(self.log.read_text(encoding="utf-8").splitlines(), ["hyprsunset temperature 4200"])

    def test_missing_launcher_and_invalid_values_fail_cleanly(self):
        self.command("pgrep", "exit 1")
        result = self.run_helper("set", "4000")
        self.assertEqual(result.returncode, 127)
        result = self.run_helper("set", "1000")
        self.assertEqual(result.returncode, 2)


class RestoreHelper(unittest.TestCase):
    def test_no_snapshot_check_does_not_create_user_directories(self):
        with tempfile.TemporaryDirectory() as home:
            ctl = load_ctl()
            ctl.BACKUP_DIR = os.path.join(home, ".local/state/im0001gt.screens")
            ctl.ensure_private_dir(ctl.BACKUP_DIR)
            ctl.write_restore_helper()
            helper = Path(ctl.restore_helper_path())
            self.assertTrue(os.access(helper, os.X_OK))
            before = sorted(str(path.relative_to(home)) for path in Path(home).rglob("*"))
            env = os.environ.copy()
            env.update({"HOME": home, "XDG_STATE_HOME": os.path.join(home, ".local/state")})
            result = subprocess.run([str(helper)], env=env, capture_output=True, text=True, check=False)
            after = sorted(str(path.relative_to(home)) for path in Path(home).rglob("*"))
            self.assertEqual(result.returncode, 2, result.stderr)
            self.assertIn("no first-install snapshot", result.stderr)
            self.assertEqual(after, before)


if __name__ == "__main__":
    unittest.main()
