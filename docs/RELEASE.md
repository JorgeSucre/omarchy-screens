# 1.17.1 local candidate

This directory is a local review candidate based on the normal `origin/main`
history at 1.16.1. The source and manifest version are 1.17.1. The candidate
has not been pushed, installed, or published.

## Verification status

- Python/JavaScript regression suite: 251 tests passed on 2026-11-30.
- `qmllint` 6.12.0 with the installed Omarchy QML module path: 0 errors and
  110 warnings, compared with 134 on the 1.16.1 base. The component-binding
  pragma removed 25 unqualified-access warnings in Screens.qml; one new
  warning is a theme type-information diagnostic on the new Night Light error
  label. Remaining warnings are inherited unqualified accesses or incomplete
  type metadata from Omarchy's dynamic `Style` object. No warning suppression
  was added.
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

This document is not a claim that the full isolated install/update/uninstall
cycle has passed. That cycle, reproducible package hashes, and an isolated
Quickshell runtime are release blockers in this candidate state.

## Hardware follow-up

In a later authorized hardware session, test preview and Keep/Revert; shell
termination and Hyprland reload during preview; monitor hotplug; DPMS and
resume; internal-panel recovery with clamshell open and closed; non-supported
modes; VRR/HDR; and plugin update plus rollback. Do not treat one machine as
proof of broad compatibility.
