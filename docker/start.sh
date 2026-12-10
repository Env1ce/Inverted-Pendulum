#!/bin/sh
set -eu
Xvfb "$DISPLAY" -screen 0 1920x1200x24 -nolisten tcp +extension GLX &
xvfb_pid=$!
cleanup() { kill "$xvfb_pid" ${wm_pid:-} ${vnc_pid:-} ${web_pid:-} ${app_pid:-} 2>/dev/null || true; }
trap cleanup EXIT
trap 'exit 0' INT TERM
for i in $(seq 1 50); do
    if xdpyinfo -display "$DISPLAY" >/dev/null 2>&1; then break; fi
    sleep 0.2
done
xdpyinfo -display "$DISPLAY" >/dev/null
openbox &
wm_pid=$!
x11vnc -display "$DISPLAY" -localhost -rfbport 5900 -nopw -forever -shared &
vnc_pid=$!
websockify --web /usr/share/novnc 0.0.0.0:6080 localhost:5900 &
web_pid=$!
echo "Open http://localhost:6080/vnc.html?autoconnect=1&resize=scale"
xterm -T "Simulation console" -geometry 120x10+20+1010 -e bash -o pipefail -c 'python -u main.py 2>&1 | tee /tmp/pendulum.log' &
app_pid=$!
wait "$app_pid"
