#!/usr/bin/env bash
# human_assist_stop.sh — kill browser stack + close port 6080. MANDATORY after every assist.
set -uo pipefail
HA_DIR="state/human_assist"; mkdir -p "$HA_DIR"
LOG="$HA_DIR/log.md"
ts(){ date -u +%Y-%m-%dT%H:%M:%SZ; }

for p in camoufox firefox websockify x11vnc Xvfb; do pkill -f "$p" 2>/dev/null || true; done
for f in xvfb x11vnc websockify; do [[ -f "$HA_DIR/$f.pid" ]] && kill "$(cat "$HA_DIR/$f.pid")" 2>/dev/null || true; rm -f "$HA_DIR/$f.pid"; done
sleep 1
# belt & braces
pkill -f websockify 2>/dev/null || true; pkill x11vnc 2>/dev/null || true; pkill Xvfb 2>/dev/null || true

if ss -ltn 2>/dev/null | grep -q ':6080 '; then
  echo "[human_assist] WARNING: port 6080 STILL open after kill attempts" >&2
  echo "[$(ts)] CLOSE-FAILED port still open" >> "$LOG"
  exit 1
fi
echo "$(ts)" > "$HA_DIR/session_closed_utc"
echo "[$(ts)] CLOSED all processes killed, port 6080 verified closed" >> "$LOG"
echo "[human_assist] closed. port 6080 verified free."
