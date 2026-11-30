# 1.17.1 local candidate

This directory is a local review candidate based on the normal `origin/main`
history at 1.16.1. The source and manifest version are 1.17.1. The candidate
has not been pushed, installed, or published.

## Verification status

- Python/JavaScript regression suite: 259 tests passed from the worktree,
  including the Omarchy lifecycle test; from the extracted archive 258 passed
  and the lifecycle test is skipped because a source archive has no Git history.
- `qmllint` 6.12.0 with the installed Omarchy module path: 0 errors and 106
  warnings (134 on the 1.16.1 base). 50 are members of Omarchy's
  `QtObject`-typed `Style`/`Color` groups that exist in its source; 4 are the
  bar host API (`bar.run`) and a `Loader.item` size in Workspaces.qml; 52 are
  unqualified accesses in delegates of files unchanged since 1.16.1. No
  suppression was added.
- The archive was built twice from the same commit with identical SHA-256.
- A checkout at 1.16.1 advanced to this revision with Omarchy's own
  `omarchy-plugin-update` (`git merge --ff-only`); untracked files survived;
  a failing update was rolled back; add, duplicate add, remove and reinstall
  passed in a disposable HOME with a stubbed `omarchy-shell`.
- Quickshell runtime was NOT verified. Hyprland 0.56.2 cannot start headless
  here (aquamarine has no allocator without a DRM device or a parent Wayland
  compositor), Quickshell has no PanelWindow backend on the offscreen
  platform, and no other compositor is installed. This blocks publication.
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
release blocker.

## Hardware follow-up

In a later authorized hardware session, test preview and Keep/Revert; shell
termination and Hyprland reload during preview; monitor hotplug; DPMS and
resume; internal-panel recovery with clamshell open and closed; non-supported
modes; VRR/HDR; and plugin update plus rollback. Do not treat one machine as
proof of broad compatibility.
