# Isolated Quickshell runtime test

Runs Omarchy's real shell (`quickshell -p /usr/share/omarchy/shell`) with this
plugin installed in a disposable HOME, inside a headless sway, and drives the
Screens panel with real pointer input. Not part of the unittest suite.

What is real: Quickshell, Omarchy's shell and every QML file of the plugin,
`display-ctl`, `nightlight-ctl`, the `hyprctl` binary, Wayland surfaces and
input. What is simulated: Hyprland. `fake_hypr_ipc.py` serves Hyprland's IPC
sockets from `tests/fake_hyprctl.py`, which resolves monitor rules with
`tests/hypr_rules_model.lua`. No modeset or physical display is involved.

Isolation (`run.sh`): `bwrap` with read-only `/`, tmpfs `/home`, `/run` and
`/tmp`, no `/dev/dri`, all namespaces unshared, cleared environment, its own
`XDG_RUNTIME_DIR`, pixman software rendering. It cannot reach the session's
Hyprland, Quickshell or displays.

## Build the compositor (once, no root)

```sh
P=$PWD/prefix
git clone --depth 1 --branch 0.19.2 https://gitlab.freedesktop.org/wlroots/wlroots.git
git clone --depth 1 --branch 1.11 https://github.com/swaywm/sway.git
(cd wlroots && meson setup build --prefix=$P -Dwerror=false -Dbackends= -Dxwayland=disabled \
  -Drenderers=gles2 -Dallocators=gbm -Dsession=disabled -Dexamples=false \
  -Dcolor-management=disabled -Dxcb-errors=disabled && ninja -C build install)
# Screens treats HEADLESS-* as Hyprland placeholders; name sway's outputs like the fixtures.
sed -i 's/"HEADLESS-%u", ++last_headless_num/"DP-%u", ++last_headless_num + 1/' sway/sway/desktop/output.c
(cd sway && PKG_CONFIG_PATH=$P/lib/pkgconfig meson setup build --prefix=$P -Dwerror=false \
  -Dtray=disabled -Dgdk-pixbuf=disabled -Dman-pages=disabled -Dswaybar=false -Dswaynag=false \
  -Ddefault-wallpaper=false -Dfish-completions=false -Dzsh-completions=false \
  -Dbash-completions=false && ninja -C build install)
X=wlroots/protocol/wlr-virtual-pointer-unstable-v1.xml
wayland-scanner client-header $X vp.h && wayland-scanner private-code $X vp.c
gcc -O1 -o $P/bin/vptr tests/qml-runtime/vptr.c vp.c -I. $(pkg-config --cflags --libs wayland-client)
```

## Run

```sh
QML_PREFIX=$PWD/prefix tests/qml-runtime/run.sh PLUGIN_DIR RUN_DIR tests/qml-runtime/drive-ui.sh 360
cat RUN_DIR/out/results.txt   # PASS/FAIL per check; screenshots and logs in RUN_DIR/out
```

Click coordinates in `drive-ui.sh` assume Omarchy's default theme at the time
of writing; a layout change in the panel needs them updated.
