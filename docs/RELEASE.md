# 1.17.1 local candidate

This directory is a local review candidate based on the normal `origin/main`
history at 1.16.1. The source and manifest version are 1.17.1. The candidate
has not been pushed, installed, or published.

## Verification status

- Python/JavaScript regression suite: 252 tests passed on 2026-11-30.
- `qmllint` 6.12.0 with the installed Omarchy QML module path: 0 errors and
  110 warnings, compared with 134 on the 1.16.1 base. The component-binding
  pragma removed 25 unqualified-access warnings in Screens.qml; one new
  warning is a theme type-information diagnostic on the new Night Light error
  label. Remaining warnings are inherited unqualified accesses or incomplete
  type metadata from Omarchy's dynamic `Style` object. No warning suppression
  was added.
- The archive was built twice from the same commit; both SHA-256 values
  matched. The extracted package passed the same 251-test suite.
- A temporary checkout at 1.16.1 advanced to the candidate with
  `git merge --ff-only`; a divergent history was rejected without moving its
  HEAD or changing its local data.
- `tests/test_omarchy_lifecycle.py` used the installed Omarchy plugin scripts
  with a disposable HOME and a stubbed `omarchy-shell`. It covered rejected
  install validation and stage cleanup, install, duplicate-install refusal,
  fast-forward update, update validation failure and rollback, remove, and
  reinstall/remove. It did not use the real shell session or plugin directory.
- Hyprland 0.56.2 source semantics were separately tested with the Lua rules
  model. Launching this installed Hyprland binary with an isolated HOME,
  runtime directory, config, and `AQ_BACKEND=headless` aborted because it
  could not create a backend. Quickshell runtime and observable QML interaction
  therefore remain unverified.
- Physical display modesets and laptop recovery were not run.

## Installation and rollback rehearsal

The candidate should be applied to a disposable clone using the same
fast-forward-only update strategy Omarchy uses:

```sh
git fetch candidate
git merge --ff-only candidate/1.17.1
```

Before an actual install, preserve the existing plugin directory and its
commit. On failure, restore that preserved tree as one unit and restart the
shell once. Do not copy individual files over a live installation: helpers,
manifest, QML and Python code must all come from the same commit.

The lifecycle exercise was run against this host's Omarchy CLI scripts in a
disposable HOME. It is not a test across multiple Omarchy versions or a live
shell activation. The isolated Quickshell runtime remains unverified and is a
release blocker in this candidate state. The archive test run discovers the
same 252 tests; the lifecycle test is skipped there because a source archive
does not contain Git history.

## Hardware follow-up

In a later authorized hardware session, test preview and Keep/Revert; shell
termination and Hyprland reload during preview; monitor hotplug; DPMS and
resume; internal-panel recovery with clamshell open and closed; non-supported
modes; VRR/HDR; and plugin update plus rollback. Do not treat one machine as
proof of broad compatibility.
