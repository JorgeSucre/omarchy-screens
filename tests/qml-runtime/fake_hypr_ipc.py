#!/usr/bin/env python3
"""A stand-in Hyprland IPC for the isolated QML runtime test only.

Listens on $XDG_RUNTIME_DIR/hypr/$HYPRLAND_INSTANCE_SIGNATURE/.socket.sock and
.socket2.sock inside the sandbox. Requests are answered from the same state the
project's tests/fake_hyprctl.py keeps, so the real hyprctl binary, Quickshell's
Hyprland module and display-ctl all see one simulated compositor. Lines
appended to $FAKE_HYPR_EVENTS are broadcast on .socket2.sock. Every request is
logged to $FAKE_HYPR_LOG. It never talks to a real compositor.
"""

import json
import os
import socket
import subprocess
import sys
import threading
import time

FAKE = sys.argv[1]  # path to tests/fake_hyprctl.py
STATE = os.environ["FAKE_HYPR_STATE"]
LOG = os.environ["FAKE_HYPR_LOG"]
EVENTS = os.environ["FAKE_HYPR_EVENTS"]
BASE = os.path.join(os.environ["XDG_RUNTIME_DIR"], "hypr", os.environ["HYPRLAND_INSTANCE_SIGNATURE"])
log_lock = threading.Lock()
listeners = []


def log(line):
    with log_lock, open(LOG, "a", encoding="utf-8") as fh:
        fh.write("%.3f %s\n" % (time.time(), line))


def monitors():
    with open(STATE, encoding="utf-8") as fh:
        return json.load(fh)["monitors"]


def workspaces():
    out = []
    for i, mon in enumerate(m for m in monitors() if not m.get("disabled")):
        out.append({"id": i + 1, "name": str(i + 1), "monitor": mon["name"], "monitorID": mon["id"],
                    "windows": 0, "hasfullscreen": False, "lastwindow": "0x0", "lastwindowtitle": "",
                    "ispersistent": False})
    return out


def answer(request):
    flags, _, rest = request.partition("/") if "/" in request.split(" ", 1)[0] else ("", "", request)
    cmd, _, arg = rest.strip().partition(" ")
    if cmd == "workspaces":
        return json.dumps(workspaces())
    if cmd == "activeworkspace":
        return json.dumps(workspaces()[0])
    if cmd in ("clients", "layers", "workspacerules", "binds"):
        return "[]" if cmd != "layers" else "{}"
    if cmd == "devices":
        return json.dumps({"mice": [], "keyboards": [], "tablets": [], "touch": [], "switches": []})
    if cmd in ("activewindow", "cursorpos", "getoption", "version", "splash"):
        return "{}" if "j" in flags else "ok"
    args = [cmd] + ([arg] if arg else [])
    out = subprocess.run([sys.executable, FAKE, *args], capture_output=True, text=True,
                         env=dict(os.environ))
    return out.stdout


def serve_requests(sock):
    while True:
        conn, _ = sock.accept()
        with conn:
            data = b""
            conn.settimeout(2)
            try:
                while True:
                    chunk = conn.recv(65536)
                    if not chunk:
                        break
                    data += chunk
                    if len(chunk) < 65536:
                        break
            except socket.timeout:
                pass
            request = data.decode("utf-8", "replace")
            log("REQ " + request.replace("\n", "\\n")[:400])
            try:
                reply = answer(request)
            except Exception as exc:  # report, keep serving
                log("ERR %r" % exc)
                reply = "error"
            conn.sendall(reply.encode("utf-8"))


def serve_events(sock):
    while True:
        conn, _ = sock.accept()
        listeners.append(conn)
        log("EVT listener connected")


def pump_events():
    pos = 0
    while True:
        try:
            with open(EVENTS, encoding="utf-8") as fh:
                fh.seek(pos)
                lines = fh.read()
                pos = fh.tell()
        except FileNotFoundError:
            lines = ""
        for line in lines.splitlines():
            log("EVT " + line)
            for conn in list(listeners):
                try:
                    conn.sendall((line + "\n").encode("utf-8"))
                except OSError:
                    listeners.remove(conn)
        time.sleep(0.1)


def main():
    os.makedirs(BASE, exist_ok=True)
    socks = []
    for name in (".socket.sock", ".socket2.sock"):
        s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        s.bind(os.path.join(BASE, name))
        s.listen(16)
        socks.append(s)
    threading.Thread(target=serve_requests, args=(socks[0],), daemon=True).start()
    threading.Thread(target=serve_events, args=(socks[1],), daemon=True).start()
    threading.Thread(target=pump_events, daemon=True).start()
    log("ready " + BASE)
    while True:
        time.sleep(3600)


if __name__ == "__main__":
    main()
