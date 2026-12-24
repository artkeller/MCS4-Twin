#!/bin/sh
# MCS4-Twin - build and test: stop the twin running on the port (also one from another folder
# or an older release), assemble, distribute the ROM images, draw the schematics, test,
# write the SBOM and its report and the static page for GitHub Pages, then start the twin of this folder.
# Version: P1V3R70 | Magic: MCS4TWIN-P1V3R70-20261220 | ID: P=MCS4TWIN O=SECON-TC U=<login at runtime>
# (C) 2026 Thomas Walloschke, secon trust consult
#
# Options:  --no-start     neither stop nor start the twin (e.g. in CI)
#           --no-report    write the SBOM, but no HTML report
#           --offline      report only from the local cache of the web libraries
#           --relock       download the web libraries of the report again and rewrite the lock
#           --docker       build and test as usual, then run the twin in Docker instead of on the host
#           --docker-only  no build, no tests: only (re)build the images and (re)start the containers
#           --docker-down  stop and remove the containers
# Needs python3; the twin comparison also needs a C++ compiler for this PC (g++ or clang++).
# Writes only into this folder (with Docker also images and containers). Asks for elevated rights only
# for Docker, and only if the user may not use Docker directly (not in the group "docker").
#
# Docker (meant for the ATOM server): two containers, published by default on 127.0.0.1 only, so that
# a gateway on the same host (e.g. a WireGuard gateway forwarding to 127.0.0.1:PORT) is the only way in
# and its per-device approval stays in force. Docker-published ports also bypass the host firewall.
#   mcs4-twin    the twin of this folder (python:3.12-slim, standard library only), port 4004
#   mcs40-twin   placeholder of the MCS40-Twin: says hello and that it is not finished, port 4040
# Instance data come from the environment, not from the code:
#   MCS4_PORT=4004 MCS40_PORT=4040    published ports on the host
#   MCS4_PUBLISH=127.0.0.1            host address the twin is published on; 0.0.0.0 = all interfaces
#                                     (then reachable past any gateway - only if that is wanted)
#   MCS40_PUBLISH=<MCS4_PUBLISH>      the same for the MCS40 placeholder
# A port already taken on that address (e.g. by the gateway itself) is reported with its owner if
# visible; the other container still starts.
#   MCS4_AI_PROVIDER, MCS4_AI_BASE_URL, MCS4_AI_MODEL are passed on if set (never API keys); inside the
#   container the host is host.docker.internal (e.g. MCS4_AI_BASE_URL=http://host.docker.internal:11434/v1)
# Both run as an unprivileged user without capabilities and restart with the Docker service.
set -e
cd "$(dirname "$0")"
NOSTART=0; NOREPORT=0; REPORTOPT=""; DOCKER=""
for a in "$@"; do
    case "$a" in
        --no-start) NOSTART=1 ;;
        --no-report) NOREPORT=1 ;;
        --offline) REPORTOPT="$REPORTOPT --offline" ;;
        --relock) REPORTOPT="$REPORTOPT --relock" ;;
        --docker) DOCKER=up ;;
        --docker-only) DOCKER=only ;;
        --docker-down) DOCKER=down ;;
        *) echo "Unknown option: $a (known: --no-start --no-report --offline --relock --docker --docker-only --docker-down)"
           exit 2 ;;
    esac
done

# ---- Docker ------------------------------------------------------------------------------------
MCS4_PORT=${MCS4_PORT:-4004}
MCS40_PORT=${MCS40_PORT:-4040}
MCS4_PUBLISH=${MCS4_PUBLISH:-127.0.0.1}
MCS40_PUBLISH=${MCS40_PUBLISH:-$MCS4_PUBLISH}
DK=""
docker_cmd() {      # "docker", or "sudo docker" if the user may not talk to the Docker service
    command -v docker >/dev/null 2>&1 || { echo "Docker is not installed (docker not found)."; exit 1; }
    if docker info >/dev/null 2>&1; then
        DK="docker"
    elif command -v sudo >/dev/null 2>&1 && sudo docker info >/dev/null 2>&1; then
        DK="sudo docker"
        echo "Docker needs sudo here (to change once: sudo usermod -aG docker \$USER, then log in again)"
    else
        echo "The Docker service does not answer (docker info)."; exit 1
    fi
}
docker_down() {
    for c in mcs4-twin mcs40-twin; do
        if [ -n "$($DK ps -aq -f "name=^${c}\$" 2>/dev/null)" ]; then
            $DK rm -f "$c" >/dev/null && echo "container $c removed"
        fi
    done
}
port_free() {       # address port: 0 if a listener could bind there now
    python3 -c "import socket,sys
s = socket.socket(socket.AF_INET6 if ':' in sys.argv[1] else socket.AF_INET)
s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
try: s.bind((sys.argv[1], int(sys.argv[2])))
except OSError: sys.exit(1)" "$1" "$2"
}
port_owner() {      # port: listeners on it, with the process if visible to this user
    if command -v ss >/dev/null 2>&1; then
        ss -ltnpH 2>/dev/null | awk -v p=":$1" '$4 ~ p"$" {print "    " $4 "  " $6}'
    else
        echo "    (ss not available to name the owner)"
    fi
}
start_one() {       # name publish port inner image url extra...: start one container, then wait for it
    n=$1; pub=$2; port=$3; inner=$4; img=$5; url=$6; shift 6
    if ! port_free "$pub" "$port"; then
        echo "FAIL: $n not started - port $port on $pub is already taken:"
        port_owner "$port"
        echo "    choose another port (e.g. MCS4_PORT/MCS40_PORT) or another address (MCS4_PUBLISH/MCS40_PUBLISH)"
        return 1
    fi
    $DK run -d --name "$n" $SAFE "$@" -p "$pub:$port:$inner" "$img" >/dev/null || return 1
    chk=$pub; [ "$pub" = "0.0.0.0" ] && chk=127.0.0.1
    if wait_http "http://$chk:$port$url"; then echo "$n answers on $pub:$port"; return 0; fi
    echo "FAIL: $n does not answer"; $DK logs --tail 30 "$n"; return 1
}
wait_http() {       # url: 0 as soon as it answers, 1 after 30 s
    i=0
    while [ $i -lt 30 ]; do
        python3 -c "import urllib.request,sys; urllib.request.urlopen(sys.argv[1], timeout=2)" "$1" 2>/dev/null && return 0
        i=$((i + 1)); sleep 1
    done
    return 1
}
write_mcs40() {     # the placeholder of the MCS40-Twin (standard library only)
    cat > "$1" <<'PYEOF'
# MCS40-Twin placeholder - says hello, so that the access through the gateway can be tested.
# Written by build.sh of MCS4-Twin. ID: P=MCS4TWIN O=SECON-TC
# (C) 2026 Thomas Walloschke, secon trust consult
import datetime
import html
import json
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

VERSION = os.environ.get("MCS4_VERSION", "?")
MAGIC = os.environ.get("MCS4_MAGIC", "?")
STARTED = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
PAGE = """<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>MCS40-Twin - here, not finished</title>
<style>body{margin:0;min-height:100vh;display:flex;flex-direction:column;background:#0f1418;color:#e8e2d0;
font:16px/1.5 system-ui,sans-serif}main{flex:1;max-width:720px;margin:0 auto;padding:48px 24px}
h1{font-size:28px;margin:0 0 12px}h1 b{color:#e8a33a}.dim{color:#8f9aa3}code{color:#e8a33a}
footer{padding:12px 16px;font-size:12px;color:#8f9aa3;text-align:left}</style></head>
<body><main><h1>Hello from the <b>MCS40-Twin</b>.</h1>
<p>I am here, but I am not finished: the twin of the Intel 4040 is the next act of the project and is not
built yet. This placeholder only shows that the service and the access through the gateway work.</p>
<p lang="de" class="dim">Hallo vom MCS40-Twin. Ich bin da, aber noch nicht fertig: Der Zwilling des Intel 4040
ist der n&auml;chste Akt des Projekts und noch nicht gebaut. Dieser Platzhalter zeigt nur, dass Dienst und
Zugang &uuml;ber das Gateway funktionieren.</p>
<p class="dim">Placeholder from MCS4-Twin %s &middot; Magic %s &middot; started %s &middot; your address %s<br>
health: <code>/health</code> &middot; state: <code>/state</code></p></main>
<footer>(C) 2026 Thomas Walloschke, secon trust consult &middot; Intel is a trademark of Intel Corporation
or its subsidiaries.</footer>
</body></html>"""


class Hello(BaseHTTPRequestHandler):
    def _send(self, code, ctype, body):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        path = self.path.split("?")[0]
        if path == "/health":
            self._send(200, "text/plain; charset=utf-8", b"ok\n")
        elif path == "/state":
            self._send(200, "application/json", json.dumps({
                "service": "mcs40-twin", "status": "placeholder", "finished": False,
                "message": "Hello - I am here, but not finished.",
                "from": "MCS4-Twin " + VERSION, "magic": MAGIC, "started": STARTED}).encode())
        else:
            body = PAGE % (html.escape(VERSION), html.escape(MAGIC), STARTED,
                           html.escape(self.client_address[0]))
            self._send(200, "text/html; charset=utf-8", body.encode("utf-8"))

    def log_message(self, fmt, *args):
        print("%s %s" % (self.client_address[0], fmt % args), flush=True)


if __name__ == "__main__":
    print("MCS40-Twin placeholder on port 4040", flush=True)
    ThreadingHTTPServer(("0.0.0.0", 4040), Hello).serve_forever()
PYEOF
}
docker_up() {
    VERSION=$(python3 -c "import sys; sys.path.insert(0, 'py'); import mcs4; print(mcs4.VERSION)")
    MAGIC=$(python3 -c "import sys; sys.path.insert(0, 'py'); import mcs4; print(mcs4.MAGIC)")
    TAG=$(echo "$VERSION" | tr 'A-Z' 'a-z')
    bash service.sh stop >/dev/null 2>&1 || true          # a twin on the host would hold the port
    CTX=build/docker
    rm -rf "$CTX"
    mkdir -p "$CTX/twin" "$CTX/mcs40"
    # the twin: only what it needs at run time
    for d in py asm boards rom web docs assets; do
        if [ -d "$d" ]; then cp -R "$d" "$CTX/twin/"; fi
    done
    for f in *.md LICENSE*; do
        if [ -f "$f" ]; then cp "$f" "$CTX/twin/"; fi
    done
    find "$CTX/twin" -name __pycache__ -type d -prune -exec rm -rf {} +
    {
        echo "# MCS4-Twin in Docker - written by build.sh"
        echo "# Version: $VERSION | Magic: $MAGIC | ID: P=MCS4TWIN O=SECON-TC U=<login at runtime>"
        echo "FROM python:3.12-slim"
        echo "LABEL org.opencontainers.image.title=\"MCS4-Twin\" org.opencontainers.image.version=\"$VERSION\" \\"
        echo "      org.opencontainers.image.vendor=\"secon trust consult\""
        echo "ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 HOME=/tmp"
        echo "WORKDIR /opt/mcs4-twin"
        echo "COPY . ."
        echo "USER 10004:10004"
        echo "EXPOSE 4004"
        echo "HEALTHCHECK --interval=30s --timeout=5s CMD python3 -c \"import urllib.request; urllib.request.urlopen('http://127.0.0.1:4004/state', timeout=4)\""
        echo 'CMD ["python3", "py/twin_calc8.py", "--serve", "4004", "--bind", "0.0.0.0"]'
    } > "$CTX/twin/Dockerfile"
    write_mcs40 "$CTX/mcs40/hello.py"
    {
        echo "# MCS40-Twin placeholder in Docker - written by build.sh of MCS4-Twin"
        echo "# Version: $VERSION | Magic: $MAGIC | ID: P=MCS4TWIN O=SECON-TC U=<login at runtime>"
        echo "FROM python:3.12-slim"
        echo "LABEL org.opencontainers.image.title=\"MCS40-Twin placeholder\" org.opencontainers.image.version=\"$VERSION\""
        echo "ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 MCS4_VERSION=$VERSION MCS4_MAGIC=$MAGIC"
        echo "COPY hello.py /opt/mcs40/hello.py"
        echo "USER 10040:10040"
        echo "EXPOSE 4040"
        echo "HEALTHCHECK --interval=30s --timeout=5s CMD python3 -c \"import urllib.request; urllib.request.urlopen('http://127.0.0.1:4040/health', timeout=4)\""
        echo 'CMD ["python3", "/opt/mcs40/hello.py"]'
    } > "$CTX/mcs40/Dockerfile"
    echo "== Docker: images ($TAG)"
    $DK build -q -t "mcs4-twin:$TAG" -t mcs4-twin:latest "$CTX/twin" >/dev/null
    $DK build -q -t "mcs40-twin-hello:$TAG" -t mcs40-twin-hello:latest "$CTX/mcs40" >/dev/null
    docker_down
    echo "== Docker: containers"
    AIENV=""
    for v in MCS4_AI_PROVIDER MCS4_AI_BASE_URL MCS4_AI_MODEL; do
        eval "val=\${$v:-}"
        if [ -n "$val" ]; then AIENV="$AIENV -e $v"; fi
    done
    SAFE="--restart unless-stopped --cap-drop ALL --security-opt no-new-privileges"
    SAFE="$SAFE --add-host host.docker.internal:host-gateway"
    RC=0
    start_one mcs4-twin "$MCS4_PUBLISH" "$MCS4_PORT" 4004 "mcs4-twin:$TAG" /state $AIENV || RC=1
    start_one mcs40-twin "$MCS40_PUBLISH" "$MCS40_PORT" 4040 "mcs40-twin-hello:$TAG" /health --read-only || RC=1
    for pair in "$MCS4_PUBLISH $MCS4_PORT / /141pf" "$MCS40_PUBLISH $MCS40_PORT /"; do
        set -- $pair; pub=$1; port=$2; shift 2
        if [ "$pub" = "0.0.0.0" ]; then
            ADDRS=$(hostname -I 2>/dev/null || true)
            echo "  port $port on ALL interfaces (past any gateway):"
        else
            ADDRS=$pub
        fi
        for a in $ADDRS; do
            case "$a" in *:*) continue ;; esac      # IPv4 only in this list
            for u in "$@"; do printf '  http://%s:%s%s' "$a" "$port" "$u"; done; echo
        done
    done
    case "$MCS4_PUBLISH$MCS40_PUBLISH" in
        *127.0.0.1*) echo "On 127.0.0.1: from outside through the gateway (rule port -> 127.0.0.1:same port)." ;;
    esac
    echo "The containers restart with the Docker service. Stop: ./build.sh --docker-down"
    return $RC
}
case "$DOCKER" in
    only) docker_cmd; docker_up; exit $? ;;
    down) docker_cmd; docker_down; exit 0 ;;
    up) docker_cmd; NOSTART=1 ;;                     # build and test first; no twin on the host
esac

[ $NOSTART -eq 1 ] || bash service.sh stop

echo "== assemble the firmwares"
(cd py && python3 -m mcs4.asm ../asm/calc8.asm -o ../build --board ../boards/calc8.board.json)
(cd py && python3 -m mcs4.asm ../asm/calc8s.asm -o ../build --board ../boards/calc8s.board.json)
(cd py && python3 -m mcs4.asm ../asm/calc7.asm -o ../build --board ../boards/calc7.board.json)
(cd py && python3 -m mcs4.asm ../asm/calc10e.asm -o ../build --board ../boards/calc10e.board.json)
(cd py && python3 -m mcs4.asm ../asm/calc10e_s.asm -o ../build --board ../boards/calc10e.board.json)   # CALC7-10E/S: the same board
(cd py && python3 -m mcs4.asm ../asm/calc10e_sp.asm -o ../build --board ../boards/calc10e.board.json)  # CALC7-10E/S+: the same board
python3 packaging/make_sc_asm.py                                                                     # CALC7-10SC: its source from /S+ with SCI = 1
(cd py && python3 -m mcs4.asm ../asm/calc10sc.asm -o ../build --board ../boards/calc10sc.board.json)
(cd py && python3 -m mcs4.asm ../asm/busicom141pf.asm -o ../build --board ../boards/busicom141pf.board.json)
cmp build/busicom141pf.bin rom/busicom141pf.bin    # our source is the original program, byte for byte
cp build/calc8_rom.h build/calc8s_rom.h build/calc7_rom.h build/calc10e_rom.h build/calc10e_s_rom.h build/calc10e_sp_rom.h build/calc10sc_rom.h build/busicom141pf_rom.h cpp/
cp build/calc8_rom.h cpp/mcs4.hpp cpp/calc8_board.hpp esp32/mcs4_calc8_serial/
cp build/calc8_rom.h build/calc8s_rom.h build/calc7_rom.h cpp/mcs4.hpp cpp/calc8_board.hpp cpp/calc7_board.hpp \
   esp32/mcs4_twin_serial/

echo "== documents"
python3 py/make_schematic.py docs
python3 -c "import sys; sys.path.insert(0, 'py'); from mcs4 import content as c, MAGIC, VERSION
for lang, name in (('en', 'DESIGN_STUDY.md'), ('de', 'DESIGN_STUDY.de.md'), ('ja', 'DESIGN_STUDY.ja.md')):
    open('docs/' + name, 'w', encoding='utf-8', newline='\n').write(c.design_markdown(VERSION + ' | Magic ' + MAGIC, lang))
print('written: docs/DESIGN_STUDY.md, .de.md, .ja.md')"
cp web/lab.gif assets/lab.gif          # pictures at the top of the README: the lab and the genome
cp web/dna.gif assets/dna.gif
python3 packaging/make_site.py        # static landing page for GitHub Pages: build/site/
if command -v rsvg-convert >/dev/null 2>&1; then
    for v in calc8 calc8s calc7 calc10e; do
        rsvg-convert docs/${v}_schematic.svg -o docs/${v}_schematic.png
    done
fi

echo "== tools: C++ compiler and Node.js (installed if missing; sudo only when needed)"
python3 py/mcs4/hosttools.py || echo "Some tools are still missing - the parts that need them are reported below."

echo "== tests"
# the boards in the order of their evolution: studies CALC8/CALC8S, the CALC7 line, the 141-PF
python3 tests/test_calc8.py
python3 tests/test_calc7.py
python3 tests/test_calc10e.py
python3 tests/test_141pf.py
python3 tests/test_demo141.py         # the 141-PF in the browser: JS 4004 and JS VM against Python
# the twin as a whole
python3 tests/test_twin_server.py
python3 tests/test_boards.py
python3 tests/test_designer.py
python3 tests/test_bench.py
python3 tests/test_load.py
python3 tests/test_fonts.py
python3 tests/test_disasm.py
python3 tests/test_intel_lst.py      # the listing after Intel's MCS-4 assembler, with the 1973 manual
python3 tests/test_soroban_asm.py
python3 tests/test_soroban.py
python3 tests/test_sbplus.py          # SOROBAN+ phase 1: the interpreter built in from the start
python3 tests/test_sc_core.py         # CALC7-10SC step 1: the core of ln and e^x on the 4004
python3 tests/test_sc_func.py         # CALC7-10SC step 2: ln and e^x as keys of /S+ against Decimal
python3 tests/test_sc_keys.py         # CALC7-10SC step 4: the keyboard with the gold shift f
python3 tests/test_sc_source.py       # CALC7-10SC: its own source agrees with /S+
python3 tests/test_141_dark.py        # 141-PF: the dark lab's log, page and way in
bash tests/touch_ui/run.sh                 # bash: the execute bit gets lost when committing from Windows
python3 packaging/touch_pictures.py         # the touch pictures of docs and project page show this release
python3 py/mcs4_analyze.py --all > build/boards_report.txt || { cat build/boards_report.txt; exit 1; }
echo "Board manifests: $(grep -c PASSED build/boards_report.txt) of $(ls boards/*.board.json | wc -l) pass the analyzer (build/boards_report.txt)"
# Python and C++ twins compared, ESP sketches run on the PC: needs a C++ compiler for this PC
# (py/mcs4/cxx.py finds g++, clang++, LLVM-MinGW or cl; the ESP-IDF compiler is a cross compiler)
if python3 py/mcs4/cxx.py; then
    python3 tests/test_twins.py
    python3 tests/test_sketch_host.py
    python3 tests/test_board_guard.py   # the touch firmware checks its board before it drives a pin
else
    echo "The twin comparison needs a C++ compiler and none could be installed - see above."
    exit 1
fi

echo "== SBOM"
python3 packaging/sbom.py
if [ $NOREPORT -eq 0 ]; then
    # the report is a convenience: if it cannot be made (e.g. no network), the build still passes
    python3 packaging/report.py $REPORTOPT || echo "SBOM report not written (see above); the SBOM itself is complete"
fi

# all passed: (re)start the twin so that http://127.0.0.1:4004/ shows this release
if [ "$DOCKER" = "up" ]; then
    docker_up
elif [ $NOSTART -eq 1 ]; then
    echo "Twin not started (--no-start). Start: ./service.sh start"
else
    bash service.sh restart
fi
