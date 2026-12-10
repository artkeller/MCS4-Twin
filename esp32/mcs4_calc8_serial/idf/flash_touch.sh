#!/usr/bin/env bash
# MCS4-Twin - flashes the touch firmware onto the ESP32-S3-Touch-LCD-2.8B (Linux, macOS)
# Version: P1V1R42 | Magic: MCS4TWIN-P1V1R42-20261210 | ID: P=MCS4TWIN O=SECON-TC U=<login at runtime>
# (C) 2026 Thomas Walloschke, secon trust consult
#
# Finds the board by itself: the port of the Espressif USB device (vendor ID 303a), whatever name it got
# this time - /dev/ttyACM0 can become ttyACM1 after the board slept. No other serial device is touched.
# Checks the image against its .sha256 file before writing. Asks for sudo only if the port needs it.
#
#   esp32/idf/flash_touch.sh                        newest mcs4_touch_28b_*.bin here, next to the script
#                                                   or in ~/Downloads
#   esp32/idf/flash_touch.sh mcs4_touch_28b_P1V1R42.bin
#   esp32/idf/flash_touch.sh --backup [image]       first read the whole flash into a dated file
#   esp32/idf/flash_touch.sh --port /dev/ttyACM1 [image]
set -euo pipefail

BIN="" PORT="" BACKUP=0
while [ $# -gt 0 ]; do
    case "$1" in
        --backup) BACKUP=1 ;;
        --port) PORT="${2:-}"; shift ;;
        -h|--help) sed -n '2,14p' "$0"; exit 0 ;;
        *) BIN="$1" ;;
    esac
    shift
done
fail() { echo "ERROR: $*" >&2; exit 1; }
HERE="$(cd "$(dirname "$0")" && pwd)"

# ---- the image ---------------------------------------------------------------------------------
if [ -z "$BIN" ]; then
    BIN="$(ls -t "$PWD"/mcs4_touch_28b_*.bin "$HERE"/mcs4_touch_28b_*.bin "$HERE"/dist/mcs4_touch_28b_*.bin \
           "$HOME"/Downloads/mcs4_touch_28b_*.bin 2>/dev/null | head -1 || true)"
    [ -n "$BIN" ] || fail "no mcs4_touch_28b_*.bin found here, next to the script or in ~/Downloads"
fi
[ -f "$BIN" ] || fail "image not found: $BIN"
echo "Image: $BIN"
ACTUAL="$( (sha256sum "$BIN" 2>/dev/null || shasum -a 256 "$BIN") | cut -d' ' -f1)"
if [ -f "$BIN.sha256" ]; then
    EXPECTED="$(head -1 "$BIN.sha256" | cut -d' ' -f1 | tr 'A-F' 'a-f')"
    [ "$ACTUAL" = "$EXPECTED" ] || fail "SHA-256 does not match: is $ACTUAL, expected $EXPECTED"
    echo "SHA-256 OK  $ACTUAL"
else
    echo "No $BIN.sha256 - SHA-256 is $ACTUAL, not checked"
fi

# ---- esptool -----------------------------------------------------------------------------------
if [ -x "$HOME/venv-esp/bin/esptool" ]; then ESPTOOL=("$HOME/venv-esp/bin/esptool")
elif command -v esptool >/dev/null 2>&1; then ESPTOOL=(esptool)
elif command -v esptool.py >/dev/null 2>&1; then ESPTOOL=(esptool.py)
elif python3 -m esptool version >/dev/null 2>&1; then ESPTOOL=(python3 -m esptool)
else fail "esptool not found. Install it once: python3 -m venv ~/venv-esp && ~/venv-esp/bin/pip install esptool"
fi

# ---- the board's port --------------------------------------------------------------------------
find_ports() {
    local p
    if [ "$(uname)" = "Darwin" ]; then
        ls /dev/cu.usbmodem* 2>/dev/null || true
        return
    fi
    for p in /dev/serial/by-id/*Espressif* /dev/serial/by-id/*303a*; do
        [ -e "$p" ] && readlink -f "$p"
    done
    for p in /dev/ttyACM* /dev/ttyUSB*; do
        [ -e "$p" ] || continue
        if udevadm info -q property -n "$p" 2>/dev/null | grep -qi '^ID_VENDOR_ID=303a'; then echo "$p"; fi
    done
}
if [ -z "$PORT" ]; then
    PORTS=()
    for try in 1 2 3 4 5 6 7 8 9 10; do
        PORTS=()
        while IFS= read -r line; do [ -n "$line" ] && PORTS+=("$line"); done < <(find_ports | sort -u)
        [ ${#PORTS[@]} -gt 0 ] && break
        [ "$try" = 1 ] && echo "Looking for the board (Espressif USB, vendor 303a) ..."
        sleep 0.5
    done
    [ ${#PORTS[@]} -gt 0 ] || fail "no Espressif USB device found. Touch the screen if the board sleeps, check that the cable carries data, or hold BOOT, press RESET, release BOOT and run the script again."
    if [ ${#PORTS[@]} -gt 1 ]; then
        echo "More than one Espressif device:"
        for i in "${!PORTS[@]}"; do echo "  [$i] ${PORTS[$i]}"; done
        read -r -p "Number of the board: " PICK
        [[ "$PICK" =~ ^[0-9]+$ ]] && [ "$PICK" -lt ${#PORTS[@]} ] || fail "no valid choice"
        PORT="${PORTS[$PICK]}"
    else
        PORT="${PORTS[0]}"
    fi
fi
echo "Port: $PORT"

# ---- access to the port: the dialout group, sudo only when needed ---------------------------------
RUN=()
if [ ! -w "$PORT" ]; then
    GROUP="$(stat -c %G "$PORT" 2>/dev/null || echo dialout)"
    if id -nG | tr ' ' '\n' | grep -qx "$GROUP"; then
        : # already in the group in this session
    elif getent group "$GROUP" | grep -qw "$USER"; then
        RUN=(sg "$GROUP" -c)                    # in the group, but not yet in this login session
    else
        echo "$PORT belongs to group $GROUP; adding $USER to it (once, needs sudo) ..."
        sudo usermod -aG "$GROUP" "$USER"
        RUN=(sg "$GROUP" -c)
    fi
fi
esptool_run() {
    if [ ${#RUN[@]} -gt 0 ]; then "${RUN[@]}" "$(printf '%q ' "${ESPTOOL[@]}" "$@")"; else "${ESPTOOL[@]}" "$@"; fi
}

# ---- backup, flash -----------------------------------------------------------------------------
if [ "$BACKUP" = 1 ]; then
    B="$(dirname "$BIN")/ESP32-S3-Touch-LCD-2.8B_backup_$(date +%Y%m%d_%H%M%S).bin"
    esptool_run --chip esp32s3 -p "$PORT" -b 921600 read-flash 0 0x1000000 "$B" || fail "backup failed"
    (cd "$(dirname "$B")" && (sha256sum "$(basename "$B")" 2>/dev/null || shasum -a 256 "$(basename "$B")") > "$B.sha256")
    echo "Backup: $B"
fi
esptool_run --chip esp32s3 -p "$PORT" -b 921600 write-flash 0x0 "$BIN" || fail "flashing failed (port $PORT)"
echo "Done: $(basename "$BIN") on $PORT. The board restarts."
echo "(C) 2026 Thomas Walloschke, secon trust consult"
