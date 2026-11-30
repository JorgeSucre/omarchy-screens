#!/bin/bash
# Scripted UI flow with assertions. Runs inside the isolated sway started by run.sh.
# Real pointer input through a test-only wlr virtual pointer (vptr); the
# compositor state behind Hyprland IPC is tests/fake_hyprctl.py.
O=/tmp/work/out; H=/tmp/work/home; ST=/tmp/work/hypr-state.json
LOG=$H/.local/state/im0001gt.screens/ctl.log; LUA=$H/.config/hypr/monitors.lua
pass=0; fail=0
note() { echo "== $(date +%T) $*" >> $O/steps.log; }
check() { if eval "$2"; then echo "PASS $1" >> $O/results.txt; pass=$((pass+1)); else echo "FAIL $1   [$2]" >> $O/results.txt; fail=$((fail+1)); fi; }
click() { vptr "$1" "$2" click; sleep "${3:-1.5}"; }
shot() { grim -g "2050,20 500x1060" "$O/$1.png"; }
ipc() { timeout 10 qs ipc -p /usr/share/omarchy/shell call "$@" 2>&1; }
dp2() { python3 -c 'import json,sys;print([m for m in json.load(open(sys.argv[1]))["monitors"] if m["name"]=="DP-2"][0]["refreshRate"])' $ST; }
count() { python3 -c 'import json,sys;print(json.load(open(sys.argv[1])).get(sys.argv[2],0))' $ST "$1"; }
logged() { grep -c "\"cmd\":\"$1\"" $LOG 2>/dev/null || echo 0; }

python3 -I /tmp/tools/fake_hypr_ipc.py /tmp/pkg/tests/fake_hyprctl.py 2>> $O/hypr-ipc.err &
sleep 1
swaymsg -q create_output; swaymsg -q 'output DP-3 mode --custom 2560x1080@60Hz position 0 0'
(setsid vptr hold > $O/vptr-hold.log 2>&1 &)
cp $LUA /tmp/original.lua
note start quickshell
QT_QPA_PLATFORM=wayland QT_QUICK_BACKEND=software quickshell -p /usr/share/omarchy/shell > $O/quickshell.log 2>&1 &
QS=$!
sleep 12
check "quickshell running" "kill -0 $QS"
STATE=$(ipc omarchy.monitor state); echo "$STATE" >> $O/steps.log
check "plugin model has both displays" "echo '$STATE' | grep -q '\"DP-2\"' && echo '$STATE' | grep -q '\"DP-3\"'"
check "loading the plugin wrote nothing" "cmp -s /tmp/original.lua $LUA && [ ! -e $H/.config/hypr/bindings.lua ]"

note open; ipc im0001gt.screens open >> $O/steps.log; sleep 3; shot u01-open
note select DP-2; click 2433 218; shot u02-dp2

note cycle1 180Hz consent preview keep
click 2428 379; click 2352 411 2; click 2201 887 3; shot u03-consent
check "first Apply asks for consent" "grep -q consent_required $LOG"
check "no write before consent" "cmp -s /tmp/original.lua $LUA"
click 2200 993 3; shot u04-preview
check "preview applied live (DP-2 ~180 Hz)" "python3 -c 'import sys;sys.exit(abs($(dp2)-180)>0.1)'"
check "preview left monitors.lua untouched" "cmp -s /tmp/original.lua $LUA"
click 2200 887 4; shot u05-kept
check "Keep wrote the managed block" "grep -q 'BEGIN im0001gt.screens' $LUA && grep -q '1920x1080@180.00' $LUA"
check "Keep kept the file mode 0644" "[ \$(stat -c %a $LUA) = 644 ]"
check "Keep reloaded once" "[ \$(count reloads) = 1 ]"
cp $LUA /tmp/kept.lua

note cycle2 165Hz preview revert
click 2428 379; click 2352 443 2; click 2201 887 3; shot u06-preview2
check "second Apply after Keep previews (panel not stuck)" "python3 -c 'import sys;sys.exit(abs($(dp2)-165)>0.1)'"
click 2428 887 4; shot u07-reverted
check "Revert restored DP-2 from the file (~180 Hz)" "python3 -c 'import sys;sys.exit(abs($(dp2)-180)>0.1)'"
check "Revert did not write the file" "cmp -s /tmp/kept.lua $LUA"

note cycle3 143.98Hz preview, let the deadline expire
click 2428 379; click 2352 475 2; click 2201 887 3
check "third preview applied (~144 Hz)" "python3 -c 'import sys;sys.exit(abs($(dp2)-143.98)>0.1)'"
sleep 26; shot u08-expired
check "deadline reverted to the file (~180 Hz)" "python3 -c 'import sys;sys.exit(abs($(dp2)-180)>0.1)'"
check "deadline revert did not write the file" "cmp -s /tmp/kept.lua $LUA"

note night light toggle
click 2511 545 4; shot u09-nightlight
check "Night Light failure reported by the panel (no hyprsunset here)" "grep -q 'Screens could not change Night Light' $O/quickshell.log"

note hotplug burst
( for i in $(seq 400); do pgrep -f 'display-ctl recover-internal'; sleep 0.02; done ) > /tmp/recover-pids &
SAMPLER=$!
cp $ST /tmp/full-state.json
python3 -c 'import json,sys;s=json.load(open(sys.argv[1]));s["monitors"]=[m for m in s["monitors"] if m["name"]!="DP-2"];json.dump(s,open(sys.argv[2],"w"))' $ST /tmp/unplugged.json
for i in 1 2 3 4 5; do
  cp /tmp/unplugged.json $ST; echo "monitorremoved>>DP-2" >> /tmp/work/events; sleep 0.15
  cp /tmp/full-state.json $ST; echo "monitoradded>>DP-2" >> /tmp/work/events; sleep 0.15
done
wait $SAMPLER
RUNS=$(sort -u /tmp/recover-pids | grep -c .)
echo "recover-internal processes during a 10-event hotplug burst: $RUNS" >> $O/steps.log
check "hotplug burst ran recover-internal and coalesced it (1..3 runs)" "[ $RUNS -ge 1 ] && [ $RUNS -le 3 ]"
check "recovery on a desktop wrote nothing" "cmp -s /tmp/kept.lua $LUA"

note close
ipc im0001gt.screens close >> $O/steps.log; sleep 2; shot u10-closed

note cycle4 shell killed during a preview
ipc im0001gt.screens open >> $O/steps.log; sleep 3; click 2433 218 2
click 2428 379; click 2352 507 2; click 2201 907 3; shot u11-preview-before-kill
check "fourth preview applied (~119.93 Hz)" "python3 -c 'import sys;sys.exit(abs($(dp2)-119.93)>0.1)'"
kill -KILL $QS; wait $QS 2>/dev/null
sleep 26
check "watchdog reverted after the shell was killed (~180 Hz)" "python3 -c 'import sys;sys.exit(abs($(dp2)-180)>0.1)'"
check "watchdog revert did not write the file" "cmp -s /tmp/kept.lua $LUA"
QT_QPA_PLATFORM=wayland QT_QUICK_BACKEND=software quickshell -p /usr/share/omarchy/shell > $O/quickshell-2.log 2>&1 &
QS=$!
sleep 12
STATE2=$(ipc omarchy.monitor state); echo "$STATE2" >> $O/steps.log
check "restarted shell loads the plugin with the reverted state" "echo '$STATE2' | grep -q '\"DP-2\"'"
check "no preview left pending after restart" "! grep -q '\"pendingConfirm\": *true' $H/.local/state/im0001gt.screens/panel.json"
cat $O/quickshell-2.log >> $O/quickshell.log

note quit
timeout 10 qs kill -p /usr/share/omarchy/shell >> $O/steps.log 2>&1
for i in $(seq 30); do kill -0 $QS 2>/dev/null || break; sleep 0.5; done
check "quickshell exited on request" "! kill -0 $QS 2>/dev/null"
wait $QS; echo "quickshell exit=$?" >> $O/steps.log
check "no QML errors from the plugin" "! grep -E 'im0001gt' $O/quickshell.log | grep -qE 'ERROR|TypeError|ReferenceError|is not a function|unavailable'"
check "no orphan display-ctl processes" "! pgrep -f 'display-ctl' >/dev/null"
echo "TOTAL pass=$pass fail=$fail" >> $O/results.txt
swaymsg exit
