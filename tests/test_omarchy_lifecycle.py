"""Exercise Omarchy's actual plugin scripts with a disposable HOME only."""

import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OMARCHY_BIN = Path("/usr/share/omarchy/bin")
SOURCE_BASE = subprocess.run(
    ["git", "-C", str(ROOT), "rev-parse", "--verify", "refs/remotes/origin/main"],
    capture_output=True, text=True, check=False,
)
AVAILABLE = (SOURCE_BASE.returncode == 0 and
             all((OMARCHY_BIN / name).exists() for name in
                 ("omarchy-plugin-add", "omarchy-plugin-update", "omarchy-plugin-remove", "omarchy-plugin-validate")))


@unittest.skipUnless(AVAILABLE, "requires Omarchy plugin scripts and the release checkout's 1.16.1 base ref")
class OmarchyPluginLifecycle(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="screens-omarchy-lifecycle-")
        self.root = Path(self.tmp.name)
        self.home = self.root / "home"
        self.home.mkdir()
        self.omarchy = self.root / "omarchy"
        (self.omarchy / "shell/plugins").mkdir(parents=True)
        self.bin = self.root / "bin"
        self.bin.mkdir()
        shell = self.bin / "omarchy-shell"
        shell.write_text("#!/bin/sh\nif [ \"$1 $2\" = 'shell listPlugins' ]; then echo '[]'; else echo ok; fi\n", encoding="utf-8")
        shell.chmod(0o755)
        self.env = os.environ.copy()
        self.env.update({
            "HOME": str(self.home),
            "OMARCHY_PATH": str(self.omarchy),
            "PATH": str(self.bin) + ":/usr/share/omarchy/bin:/usr/bin:/bin",
        })
        self.remote = self.root / "screens.git"
        subprocess.run(["git", "init", "--bare", "-q", str(self.remote)], check=True)
        self.git("-C", str(ROOT), "push", str(self.remote),
                 "refs/remotes/origin/main:refs/heads/main")
        self.git("-C", str(ROOT), "push", str(self.remote),
                 "HEAD:refs/heads/candidate/1.17.1")  # the revision under test, not a named branch
        subprocess.run(["git", "--git-dir", str(self.remote), "symbolic-ref", "HEAD",
                        "refs/heads/candidate/1.17.1"], check=True)
        self.plugin = self.home / ".config/omarchy/plugins/im0001gt.screens"
        self.candidate = self.git("--git-dir", str(self.remote), "rev-parse",
                                  "refs/heads/candidate/1.17.1").stdout.strip()
        self.base = SOURCE_BASE.stdout.strip()

    def tearDown(self):
        self.tmp.cleanup()

    def git(self, *args, check=True):
        return subprocess.run(["git", *args], text=True, capture_output=True, check=check)

    def manager(self, command, *args, env=None):
        return subprocess.run([str(OMARCHY_BIN / ("omarchy-plugin-" + command)), *map(str, args)],
                              env=env or self.env, text=True, capture_output=True, check=False)

    def test_add_duplicate_ff_update_failed_update_rollback_remove_reinstall(self):
        validator = self.bin / "omarchy-plugin-validate"
        validator.write_text("#!/bin/sh\nexit 1\n", encoding="utf-8")
        validator.chmod(0o755)
        failed_add = self.manager("add", self.remote, "--yes")
        self.assertNotEqual(failed_add.returncode, 0)
        self.assertFalse(self.plugin.exists())
        self.assertEqual(list(self.plugin.parent.glob(".add.tmp.*")), [])
        validator.unlink()

        added = self.manager("add", self.remote, "--yes")
        self.assertEqual(added.returncode, 0, added.stderr)
        self.assertEqual(self.git("-C", str(self.plugin), "rev-parse", "HEAD").stdout.strip(), self.candidate)
        self.assertEqual(self.manager("validate", self.plugin).returncode, 0)

        duplicate = self.manager("add", self.remote, "--yes")
        self.assertNotEqual(duplicate.returncode, 0)
        self.assertEqual(self.git("-C", str(self.plugin), "rev-parse", "HEAD").stdout.strip(), self.candidate)
        self.assertEqual(list(self.plugin.parent.glob(".add.tmp.*")), [])

        self.git("-C", str(self.plugin), "fetch", "origin", "main")
        self.git("-C", str(self.plugin), "reset", "--hard", "FETCH_HEAD")
        self.assertEqual(self.git("-C", str(self.plugin), "rev-parse", "HEAD").stdout.strip(), self.base)
        local = self.plugin / "local-notes.txt"
        local.write_text("untracked user data\n", encoding="utf-8")
        updated = self.manager("update", "im0001gt.screens", "--yes")
        self.assertEqual(updated.returncode, 0, updated.stderr)
        self.assertEqual(self.git("-C", str(self.plugin), "rev-parse", "HEAD").stdout.strip(), self.candidate)
        self.assertEqual(local.read_text(encoding="utf-8"), "untracked user data\n")
        local.unlink()

        # Prepare a newer bad remote in this HOME and inject validator failure;
        # Omarchy's updater must restore ORIG_HEAD and retain the installed tree.
        bad_remote = self.root / "bad.git"
        subprocess.run(["git", "init", "--bare", "-q", str(bad_remote)], check=True)
        work = self.root / "bad-work"
        self.git("clone", "-q", str(self.remote), str(work))
        self.git("-C", str(work), "config", "user.name", "Screens isolated test")
        self.git("-C", str(work), "config", "user.email", "screens-test@example.invalid")
        with open(work / "README.md", "a", encoding="utf-8") as fh:
            fh.write("\nisolated update marker\n")
        self.git("-C", str(work), "add", "README.md")
        self.git("-C", str(work), "commit", "-qm", "test newer candidate")
        self.git("-C", str(work), "push", str(bad_remote), "HEAD:refs/heads/candidate/1.17.1")
        subprocess.run(["git", "--git-dir", str(bad_remote), "symbolic-ref", "HEAD",
                        "refs/heads/candidate/1.17.1"], check=True)
        self.git("-C", str(self.plugin), "remote", "set-url", "origin", str(bad_remote))
        validator.write_text("#!/bin/sh\nexit 1\n", encoding="utf-8")
        validator.chmod(0o755)
        old_head = self.git("-C", str(self.plugin), "rev-parse", "HEAD").stdout.strip()
        failed = self.manager("update", "im0001gt.screens", "--yes")
        self.assertNotEqual(failed.returncode, 0)
        self.assertEqual(self.git("-C", str(self.plugin), "rev-parse", "HEAD").stdout.strip(), old_head)
        self.assertEqual(self.git("-C", str(self.plugin), "status", "--porcelain").stdout, "")
        validator.unlink()

        removed = self.manager("remove", "im0001gt.screens", "--yes")
        self.assertEqual(removed.returncode, 0, removed.stderr)
        self.assertFalse(self.plugin.exists())
        reinstalled = self.manager("add", self.remote, "--yes")
        self.assertEqual(reinstalled.returncode, 0, reinstalled.stderr)
        self.assertEqual(self.manager("validate", self.plugin).returncode, 0)
        removed_again = self.manager("remove", "im0001gt.screens", "--yes")
        self.assertEqual(removed_again.returncode, 0, removed_again.stderr)
        self.assertFalse(self.plugin.exists())


if __name__ == "__main__":
    unittest.main()
