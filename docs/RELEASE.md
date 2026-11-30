# 1.17.1 local candidate

This directory is a local review candidate based on the normal `origin/main`
history at 1.16.1. The source and manifest version are 1.17.1. The candidate
has not been pushed, installed, or published.

## Verification status

- Python/JavaScript regression suite: 261 tests passed from the worktree,
  including the Omarchy lifecycle test; from the extracted archive 260 passed
  and the lifecycle test is skipped because a source archive has no Git history.
- `qmllint` 6.12.0 with the installed Omarchy module path: 0 errors and 107
  warnings (134 on the 1.16.1 base). 51 are members of Omarchy's
  `QtObject`-typed `Style`/`Color` groups that exist in its source; 4 are the
  bar host API (`bar.run`) and a `Loader.item` size in Workspaces.qml; 52 are
  unqualified accesses in delegates of files unchanged since 1.16.1. No
  suppression was added.
- The archive was built twice from the same commit with identical SHA-256.
- A checkout at 1.16.1 advanced to this revision with Omarchy's own
  `omarchy-plugin-update` (`git merge --ff-only`); untracked files survived;
  a failing update was rolled back; add, duplicate add, remove and reinstall
  passed in a disposable HOME with a stubbed `omarchy-shell`.
- Quickshell runtime: Omarchy's shell with this plugin ran in a headless
  sway 1.11 / wlroots 0.19.2 built locally, isolated with `bwrap` (no GPU, no
  session sockets, disposable HOME) and driven with real pointer input; see
  `tests/qml-runtime/`. Hyprland itself was simulated behind its IPC sockets
  (Hyprland 0.56.2 cannot start headless without a DRM device). 27 checks
  passed: plugin load without writes, consent, preview, Keep (file block, mode
  0644, one reload), a second and third Apply after Keep, Revert, the 20 s
  deadline, the watchdog revert after SIGKILL of the shell, restart with no
  pending preview, Night Light error reporting, a 10-event hotplug burst
  coalesced into one `recover-internal`, clean exit, no plugin QML errors and
  no orphan helpers. This run found and fixed two QML defects (busy state
  after Keep; Night Light error drawn over the PROFILE label).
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
shell activation. The isolated Quickshell run above is not a test on real Hyprland or on
physical displays.

## Hardware follow-up

In a later authorized hardware session, test preview and Keep/Revert; shell
termination and Hyprland reload during preview; monitor hotplug; DPMS and
resume; internal-panel recovery with clamshell open and closed; non-supported
modes; VRR/HDR; and plugin update plus rollback. Do not treat one machine as
proof of broad compatibility.
