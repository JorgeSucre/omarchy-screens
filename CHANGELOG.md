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
- Add deterministic tests for file conflicts, restore rollback and failure
  injection, transactions, mode validation, watchdog behavior, and panel model
  flows.

This is a local candidate. No public release has been made.
