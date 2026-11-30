"""Regressions found by the 1.17.1 independent audit."""

import errno
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest import mock

from display_fixtures import HERE, LUA, Sandbox, USER_MONITORS_LUA
import test_config_safety


class DisplacedFileIsNeverDeleted(Sandbox):
    """After RENAME_EXCHANGE the staging name holds the user's file."""

    def test_unreadable_displaced_file_is_swapped_back(self):
        path = self.ctl.MONITORS_LUA
        before = self.ctl.path_fingerprint(path)
        real = self.ctl._fingerprint_at

        def flaky(dir_fd, name):
            if name.startswith(".screens-"):
                raise OSError(errno.EAGAIN, "file changed while reading", name)
            return real(dir_fd, name)

        with mock.patch.object(self.ctl, "_fingerprint_at", flaky):
            with self.assertRaises(OSError):
                self.ctl.write_private_file(path, "-- new\n", expected_snapshot=before)
        self.assertEqual(Path(path).read_text(encoding="utf-8"), USER_MONITORS_LUA)
        self.assertEqual([n for n in os.listdir(os.path.dirname(path)) if n.startswith(".screens-")], [])

    def test_displaced_file_is_kept_when_swap_back_fails(self):
        path = self.ctl.MONITORS_LUA
        before = self.ctl.path_fingerprint(path)
        real_fp, real_rename = self.ctl._fingerprint_at, self.ctl._renameat2
        calls = []

        def flaky(dir_fd, name):
            if name.startswith(".screens-"):
                raise OSError(errno.EAGAIN, "file changed while reading", name)
            return real_fp(dir_fd, name)

        def rename(*args):
            calls.append(args)
            if len(calls) > 1:
                raise OSError(errno.EIO, "injected")
            return real_rename(*args)

        with mock.patch.object(self.ctl, "_fingerprint_at", flaky), mock.patch.object(self.ctl, "_renameat2", rename):
            with self.assertRaises(OSError):
                self.ctl.write_private_file(path, "-- new\n", expected_snapshot=before)
        parent = os.path.dirname(path)
        kept = [Path(parent, n).read_text(encoding="utf-8") for n in os.listdir(parent) if n.startswith(".screens-")]
        self.assertEqual(kept, [USER_MONITORS_LUA])


class RestoreAuditRegressions(Sandbox):
    _prepare_restore_case = test_config_safety.TransactionalRestore._prepare_restore_case

    def _originals(self):
        manifest = self.ctl.load_originals_manifest()
        out = {}
        for key, path in (("monitors.lua", self.ctl.MONITORS_LUA), ("bindings.lua", self.ctl.BINDINGS_LUA),
                          ("shell.json", self.ctl.SHELL_JSON)):
            data = Path(self.ctl.originals_dir(), manifest["files"][key].get("name") or key).read_bytes()
            out[path] = data
        return out

    def test_restore_from_a_tty_without_hyprland_keeps_the_restored_files(self):
        self._prepare_restore_case()
        originals = self._originals()
        self.ctl.reload_hypr = lambda *a, **k: False
        self.assertEqual(self.ctl.restore_original(), 0)
        for path, data in originals.items():
            self.assertEqual(Path(path).read_bytes(), data, path)

    def test_ctrl_c_during_restore_rolls_back(self):
        self._prepare_restore_case()
        paths = [self.ctl.MONITORS_LUA, self.ctl.BINDINGS_LUA, self.ctl.SHELL_JSON]
        before = {p: Path(p).read_bytes() for p in paths}
        real = self.ctl._apply_restore_action
        seen = []

        def interrupted(action):
            seen.append(action)
            if len(seen) == 2:
                raise KeyboardInterrupt
            return real(action)

        self.ctl._apply_restore_action = interrupted
        self.assertEqual(self.ctl.restore_original(), 5)
        self.assertEqual({p: Path(p).read_bytes() for p in paths}, before)

    def test_rerun_after_a_hard_kill_finishes_the_restore(self):
        self._prepare_restore_case()
        originals = self._originals()
        # A SIGKILL after the first file leaves it restored and the rest edited.
        first = self.ctl.MONITORS_LUA
        fp = self.ctl.path_fingerprint(first)
        self.ctl.write_private_file(first, originals[first], mode=fp["mode"], expected_snapshot=fp)
        self.assertEqual(self.ctl.restore_original(), 0)
        for path, data in originals.items():
            self.assertEqual(Path(path).read_bytes(), data, path)


@unittest.skipUnless(LUA, "lua not installed")
class RecoverInternalReenables(Sandbox):
    def test_recovery_rule_overrides_a_merged_disabled_rule(self):
        evals = []
        c = self.ctl
        c.drm_connected_names = lambda: ["eDP-1"]
        c.snapshot = lambda: {"monitors": [{"name": "eDP-1", "enabled": False, "description": "Panel"}]}
        c.try_write_monitors_lua = lambda *a, **k: False
        c.remember_layout = lambda *a, **k: None
        c.run = lambda cmd, *a, **k: evals.append(cmd[2]) if cmd[:2] == ["hyprctl", "eval"] else None
        c.recover_internal(quiet=True)
        self.assertEqual(len(evals), 1)
        with tempfile.TemporaryDirectory() as tmp:
            toggle = os.path.join(tmp, "toggle.lua")
            Path(toggle).write_text('hl.monitor({ output = "eDP-1", disabled = true })\n', encoding="utf-8")
            runtime = os.path.join(tmp, "eval.lua")
            Path(runtime).write_text(evals[0] + "\n", encoding="utf-8")
            out = subprocess.run([LUA, os.path.join(HERE, "hypr_rules_model.lua"), toggle, runtime, "--",
                                  "eDP-1=Panel"], capture_output=True, text=True, check=True).stdout
        self.assertNotIn("disabled=true", out)


if __name__ == "__main__":
    unittest.main()
