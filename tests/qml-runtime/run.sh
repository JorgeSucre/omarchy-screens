#!/bin/bash
# run.sh PKG RUNDIR DRIVER SECONDS
# Isolation: read-only /, tmpfs /home /run /tmp, no /dev/dri, no network/IPC namespaces
# shared with the host, cleared environment, own XDG_RUNTIME_DIR. Software rendering only.
set -eu
PKG=$(realpath "$1"); RUN=$(realpath "$2"); DRV=$(realpath "$3"); SECS=${4:-120}
TOOLS=$(cd "$(dirname "$0")" && pwd); PREFIX=$(realpath "${QML_PREFIX:?set QML_PREFIX to the sway/wlroots/vptr prefix, see README.md}")
python3 -I "$TOOLS/prepare.py" "$PKG" "$RUN"
printf 'output DP-2 mode --custom 1920x1080@60Hz position 2560 0\nexec /tmp/drv\n' > "$RUN/sway.conf"
timeout -s TERM -k 10 "$SECS" bwrap --ro-bind / / --dev /dev --proc /proc --tmpfs /tmp --tmpfs /run --tmpfs /home \
  --bind "$RUN" /tmp/work --ro-bind "$PKG" /tmp/pkg --ro-bind "$TOOLS" /tmp/tools --ro-bind "$PREFIX" /tmp/prefix \
  --ro-bind "$DRV" /tmp/drv --chdir /tmp/work --unshare-all --die-with-parent --new-session --clearenv \
  --setenv HOME /tmp/work/home --setenv PATH /tmp/prefix/bin:/usr/share/omarchy/bin:/usr/bin --setenv LANG C.UTF-8 \
  --setenv XDG_RUNTIME_DIR /tmp/xdg --setenv LD_LIBRARY_PATH /tmp/prefix/lib --setenv OMARCHY_PATH /usr/share/omarchy \
  --setenv WLR_BACKENDS headless --setenv WLR_RENDERER pixman --setenv WLR_LIBINPUT_NO_DEVICES 1 \
  --setenv HYPRLAND_INSTANCE_SIGNATURE screens-test --setenv FAKE_HYPR_STATE /tmp/work/hypr-state.json \
  --setenv FAKE_HYPR_LOG /tmp/work/out/hypr-ipc.log --setenv FAKE_HYPR_EVENTS /tmp/work/events \
  sh -c 'mkdir -m700 -p /tmp/xdg; /tmp/prefix/bin/sway -c /tmp/work/sway.conf > /tmp/work/out/sway.log 2>&1; echo "sway exit $?" >> /tmp/work/out/steps.log'
