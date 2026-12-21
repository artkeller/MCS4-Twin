#!/bin/sh
# MCS4-Twin - control the service: start, stop, restart, status, log, install, uninstall
# Version: P1V3R67 | Magic: MCS4TWIN-P1V3R67-20261220 | ID: P=MCS4TWIN O=SECON-TC U=<login at runtime>
# (C) 2026 Thomas Walloschke, secon trust consult
#
# Without installation the twin runs in the background (process ID in run/twin.pid,
# output in run/twin.log). "install" sets up a systemd user service that starts by
# itself after login; no sudo needed. Port and address:
#   MCS4_PORT=4004 MCS4_BIND=127.0.0.1 ./service.sh start
#
# One port, one twin: "restart" (as build.sh calls it) and "stop" end any twin on the
# port, including one from another folder or an older release.
# Politely via POST /shutdown first (since P1V1R11), otherwise via the process list.
set -u
cd "$(dirname "$0")"
DIR=$(pwd)
PORT=${MCS4_PORT:-4004}
BIND=${MCS4_BIND:-127.0.0.1}
RUN="$DIR/run"
PIDF="$RUN/twin.pid"
LOG="$RUN/twin.log"
UNIT=mcs4-twin.service
UNITDIR="${XDG_CONFIG_HOME:-$HOME/.config}/systemd/user"
PY=$(command -v python3 || command -v python || true)
[ -n "$PY" ] || { echo "Python 3 not found."; exit 1; }
VERSION=$("$PY" -c "import sys; sys.path.insert(0, 'py'); import mcs4; print(mcs4.VERSION)" 2>/dev/null || echo "?")

probe() {   # 0 if a twin answers on the port
    "$PY" -c "import urllib.request,sys
try:
    urllib.request.urlopen('http://127.0.0.1:$PORT/state', timeout=1); sys.exit(0)
except Exception:
    sys.exit(1)" 2>/dev/null
}
running_info() {   # version and folder of the twin on the port, if it reports them
    "$PY" -c "import urllib.request,json
try:
    s = json.load(urllib.request.urlopen('http://127.0.0.1:$PORT/state', timeout=1))
    print('%s from %s' % (s.get('version', 'older than P1V1R11'), s.get('dir', 'unknown folder')))
except Exception:
    print('')" 2>/dev/null
}
own_pid() { [ -f "$PIDF" ] && kill -0 "$(cat "$PIDF")" 2>/dev/null && cat "$PIDF"; }
has_unit() { command -v systemctl >/dev/null 2>&1 && [ -f "$UNITDIR/$UNIT" ]; }
unit_here() { has_unit && grep -q "^WorkingDirectory=$DIR\$" "$UNITDIR/$UNIT"; }
urls() {
    echo "Twin:   http://127.0.0.1:$PORT/   (start page with the boards)"
    echo "Boards: http://127.0.0.1:$PORT/b/calc8  calc8s  calc7  calc10e  141pf"
}
wait_gone() { i=0; while probe && [ $i -lt 40 ]; do sleep 0.1; i=$((i + 1)); done; ! probe; }

port_pids() {   # processes "twin_calc8.py --serve" on this port (4004 if no port is given)
    ps -eo pid=,args= 2>/dev/null | while read -r pid args; do
        case "$args" in *twin_calc8.py*--serve*) ;; *) continue ;; esac
        # Python processes only, not e.g. a shell whose command line contains the text
        prog=${args%% *}; prog=${prog##*/}
        case "$prog" in python*|Python*) ;; *) continue ;; esac
        p=$(printf '%s\n' "$args" | sed -n 's/.*--serve[ =]\([0-9][0-9]*\).*/\1/p')
        [ -n "$p" ] || p=4004
        [ "$p" = "$PORT" ] && echo "$pid"
    done
}

stop_any() {    # end any twin on the port; 0 if the port is free afterwards
    probe || { rm -f "$PIDF"; return 0; }
    info=$(running_info)
    "$PY" -c "import urllib.request
try:
    urllib.request.urlopen(urllib.request.Request('http://127.0.0.1:$PORT/shutdown', data=b'{}', method='POST'), timeout=2)
except Exception:
    pass" 2>/dev/null
    if ! wait_gone; then
        for pid in $(port_pids); do kill "$pid" 2>/dev/null; done
        wait_gone || for pid in $(port_pids); do kill -9 "$pid" 2>/dev/null; done
    fi
    rm -f "$PIDF"
    if probe; then
        echo "The twin on port $PORT ($info) cannot be stopped. Please stop it by hand."
        return 1
    fi
    [ -n "$info" ] && echo "Twin stopped: $info"
    return 0
}

start() {
    if unit_here; then
        systemctl --user start "$UNIT" && sleep 1
        probe && { echo "Service $UNIT running ($VERSION)."; urls; return 0; }
        echo "Service $UNIT does not answer. See: journalctl --user -u $UNIT"; return 1
    fi
    if probe; then
        echo "A twin is already running on port $PORT: $(running_info)"
        echo "Take over with: ./service.sh restart   or another port: MCS4_PORT=4005 ./service.sh start"
        urls; return 0
    fi
    mkdir -p "$RUN"
    nohup "$PY" "$DIR/py/twin_calc8.py" --serve "$PORT" --bind "$BIND" --pidfile "$PIDF" >"$LOG" 2>&1 &
    i=0
    while [ $i -lt 20 ]; do
        probe && { echo "Twin $VERSION started (PID $(cat "$PIDF" 2>/dev/null)), output in run/twin.log."; urls; return 0; }
        sleep 0.25; i=$((i + 1))
    done
    echo "Twin does not start. Last output:"; tail -n 20 "$LOG"; return 1
}

write_unit() {
    mkdir -p "$UNITDIR"
    cat >"$UNITDIR/$UNIT" <<UNITEOF
# MCS4-Twin $VERSION - user service, written by service.sh
[Unit]
Description=MCS4-Twin, digital twin of the Intel 4004 (port $PORT)
After=network.target

[Service]
WorkingDirectory=$DIR
ExecStart="$PY" "$DIR/py/twin_calc8.py" --serve $PORT --bind $BIND
Restart=on-failure

[Install]
WantedBy=default.target
UNITEOF
    systemctl --user daemon-reload
}

restart() {
    if has_unit; then
        systemctl --user stop "$UNIT" 2>/dev/null
        # service still points to another folder (older release): switch it to this one
        unit_here || { write_unit; echo "User service switched to this folder: $DIR"; }
    fi
    stop_any || return 1
    start
}

stop() {
    has_unit && systemctl --user stop "$UNIT" 2>/dev/null
    if probe; then stop_any; else rm -f "$PIDF"; echo "No twin active on port $PORT."; fi
}

status() {
    has_unit && systemctl --user --no-pager status "$UNIT" | head -n 5
    if probe; then echo "running on port $PORT: $(running_info)"; urls; else echo "not running (port $PORT)"; fi
}

install() {
    command -v systemctl >/dev/null 2>&1 && systemctl --user show-environment >/dev/null 2>&1 || {
        echo "No systemd user service available (e.g. macOS or a container)."
        echo "The twin still runs with: ./service.sh start"; return 1; }
    stop_any >/dev/null || return 1
    write_unit
    systemctl --user enable --now "$UNIT" && sleep 1
    if probe; then echo "User service $UNIT installed and started ($VERSION)."; urls
    else echo "User service $UNIT installed but not answering yet: journalctl --user -u $UNIT"; fi
    echo "It starts after every login. Without a login (e.g. after a server reboot) only if"
    echo "'loginctl enable-linger' is set for this user; that is the administrator's decision."
}

uninstall() {
    if command -v systemctl >/dev/null 2>&1 && [ -f "$UNITDIR/$UNIT" ]; then
        systemctl --user disable --now "$UNIT"
        rm -f "$UNITDIR/$UNIT"; systemctl --user daemon-reload
        echo "User service $UNIT removed."
    else
        echo "No user service installed."
    fi
}

case "${1:-status}" in
    start) start ;;
    stop) stop ;;
    restart) restart ;;
    status) status ;;
    log) if has_unit; then journalctl --user -u "$UNIT" -n 50 --no-pager; else tail -n 50 "$LOG"; fi ;;
    install) install ;;
    uninstall) uninstall ;;
    *) echo "Usage: ./service.sh start|stop|restart|status|log|install|uninstall"; exit 1 ;;
esac
