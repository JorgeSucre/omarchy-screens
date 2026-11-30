# Changelog

## 1.17.1 candidate

- Harden file replacement with opened-directory-relative staging, expected
  snapshots, inode checks, atomic exchange, and conflict refusal.
- Protect `monitors.lua`, `bindings.lua`, and `shell.json` with content and
  identity checks before replacement.
- Verify captured original hashes and current state before restore; prepare
  rollback copies, verify them, and roll back completed file operations when a
  later operation fails.
- Refuse to authenticate old hashless backups during migration.
- Coalesce internal-display recovery events and report process failures.
- Read Night Light state back after a requested change.
- Remove the unused brightness wrapper and omit the old hardware-specific
  screenshot from the candidate.
- Never delete the file displaced by an atomic exchange unless it is proven
  to be the one Screens read; swap it back or keep it on any doubt.
- A restore whose files are written and verified is kept when Hyprland cannot
  be reloaded (for example from a TTY); Ctrl-C during a restore rolls back.
- Internal-panel recovery sends `disabled = false`, so a merged earlier rule
  cannot keep the laptop panel off.
- Night Light only counts this user's `hyprsunset` and waits briefly for a
  freshly started one to accept IPC.
- After Keep the panel no longer stays busy (Apply disabled, no refresh)
  until the shell restarts; the Night Light error sits in its own section.
- Add an isolated Quickshell runtime test (`tests/qml-runtime/`).
- Add deterministic tests for file conflicts, restore rollback and failure
  injection, transactions, mode validation, watchdog behavior, and panel model
  flows.

This is a local candidate. No public release has been made.
