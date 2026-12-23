#!/usr/bin/env bash
# human_assist_start.sh — open a localhost-only VNC browser view for ONE manual assist.
# After: ssh -L 6080:127.0.0.1:6080 <host> → http://127.0.0.1:6080/vnc.html
set -euo pipefail
HA_DIR="state/human_assist"; mkdir -p "$HA_DIR" profile
LOG="$HA_DIR/log.md"; touch "$LOG"
ts(){ date -u +%Y-%m-%dT%H:%M:%SZ; }

if ss -ltn 2>/dev/null | grep -q ':6080 '; then
  echo "[human_assist] port 6080 already in use — aborting (close it first: scripts/human_assist_stop.sh)"; exit 1
fi

echo "[$(ts)] OPEN requested" >> "$LOG"
echo "[human_assist] checking dependencies…"
NEED=()
for b in Xvfb x11vnc websockify python3 curl; do command -v "$b" >/dev/null 2>&1 || NEED+=("$b"); done
if [[ ${#NEED[@]} -gt 0 ]]; then
  echo "[human_assist] missing: ${NEED[*]}"
  echo "[human_assist] install on debian/ubuntu:"
  echo "  apt-get update && apt-get install -y xvfb x11vnc novnc websockify python3 curl"
  exit 3
fi
[[ -d /usr/share/novnc ]] || { echo "[human_assist] noVNC web root missing (apt-get install novnc)"; exit 3; }

# Camoufox presence check (agent downloads once into /opt/camoufox)
if [[ ! -x /opt/camoufox/camoufox && ! -x /opt/camoufox/camoufox-bin ]]; then
  echo "[human_assist] Camoufox not found at /opt/camoufox — get it from the camoufox releases page and extract there."
  echo "[human_assist] (fallback: plain firefox will be attempted by camoufox_session.py if available)"
fi

export DISPLAY=:99
Xvfb :99 -screen 0 1440x900x24 >/dev/null 2>&1 &
echo $! > "$HA_DIR/xvfb.pid"
sleep 1
x11vnc -display :99 -listen 127.0.0.1 -rfbport 5900 -localhost -nopw -forever -shared >/dev/null 2>&1 &
echo $! > "$HA_DIR/x11vnc.pid"
sleep 1
websockify --web /usr/share/novnc 127.0.0.1:6080 127.0.0.1:5900 >/dev/null 2>&1 &
echo $! > "$HA_DIR/websockify.pid"
sleep 1

if ss -ltn | grep ':6080 ' | grep -q '0.0.0.0'; then
  echo "[human_assist] FATAL: 6080 bound to public interface — aborting"; scripts/human_assist_stop.sh || true; exit 4
fi

echo "$(ts)" > "$HA_DIR/session_started_utc"
echo "[$(ts)] OPEN port=127.0.0.1:6080" >> "$LOG"
cat <<EOF
[human_assist] READY.
  1) From your machine:  ssh -L 6080:127.0.0.1:6080 <this-host>
  2) Open:               http://127.0.0.1:6080/vnc.html
  3) Do the manual step (captcha/2FA/etc.)
  4) Agent will snapshot the session, then run: scripts/human_assist_stop.sh
EOF
