#!/usr/bin/env python3
"""prepare.py PKG RUNDIR: build a disposable HOME with PKG installed as the plugin."""
import json, os, shutil, sys
pkg, run = sys.argv[1], sys.argv[2]
sys.path.insert(0, os.path.join(pkg, "tests"))
import display_fixtures as fx
home = os.path.join(run, "home")
plug = os.path.join(home, ".config/omarchy/plugins/im0001gt.screens")
shutil.copytree(pkg, plug, symlinks=True)
os.makedirs(os.path.join(home, ".config/hypr"))
with open(os.path.join(home, ".config/hypr/monitors.lua"), "w") as fh:
    fh.write(fx.USER_MONITORS_LUA)
with open(os.path.join(home, ".config/omarchy/shell.json"), "w") as fh:
    json.dump({"version": 1, "bar": {"layout": {"left": [{"id": "omarchy.workspaces"}],
                                  "right": [{"id": "im0001gt.screens"}]}},
               "disabledPlugins": ["omarchy.monitor"]}, fh, indent=2)
mons = []
for i, m in enumerate([fx.live_panel_beta(), fx.live_panel_alpha()]):
    m.update({"id": i, "focused": i == 0, "make": "Example", "model": "Panel", "serial": "",
              "activeWorkspace": {"id": i + 1, "name": str(i + 1)},
              "specialWorkspace": {"id": 0, "name": ""}, "reserved": [0, 0, 0, 0],
              "dpmsStatus": True, "mirrorOf": "none", "activelyTearing": False, "solitary": "0"})
    mons.append(m)
with open(os.path.join(run, "hypr-state.json"), "w") as fh:
    json.dump({"monitors": mons}, fh)
open(os.path.join(run, "events"), "w").close()
os.makedirs(os.path.join(run, "out"), exist_ok=True)
