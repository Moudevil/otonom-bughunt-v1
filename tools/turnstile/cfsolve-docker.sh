#!/usr/bin/env bash
# Pembungkus: jalankan binary challenge di container (glibc 2.38+), antarmuka
# sama dengan astrox_ts_cfsolve.sh -> "solve <url> [sitekey] [opsi...]".
# Token dicetak ke stdout sebagai baris terakhir; progres ke stderr.
set -euo pipefail
BIN_HOST="$(cd "$(dirname "$0")/.." && pwd)/bin/challenge"
PROF_HOST="$(cd "$(dirname "$0")/.." && pwd)/profiles"
# Sitekey tokenharbor (dibaca dari bundle JS 2026-11-22; yang lama sudah basi).
SITEKEY_BAWAAN="0x4AAAAAADBuC8Knz1EJZx9-"
case "${1:-}" in
solve)
url=${2:?butuh URL}
key=""; shift 2
if [ $# -gt 0 ] && [ "${1#--}" = "$1" ]; then key=$1; shift; fi
[ -n "$key" ] || key="$SITEKEY_BAWAAN"
# --- Semaphore: maks N solve paralel (cegah OOM pada VPS 2c/2GB) ---
MAX_SOLVE="${CFSOLVE_MAX:-8}"
LOCKDIR=/tmp/cfsolve.lock
exec 9>"$LOCKDIR"
while ! flock -n 9; do
  # hitung slot: kalau ada slot kosong, coba ambil
  slots=$(find /tmp/cfsolve.slot.* -maxdepth 0 2>/dev/null | wc -l)
  if [ "$slots" -lt "$MAX_SOLVE" ]; then
    slot=$(mktemp /tmp/cfsolve.slot.XXXXXX) && break
  fi
  sleep 0.5
done
[ -n "${slot:-}" ] || { slot=$(mktemp /tmp/cfsolve.slot.XXXXXX); }
trap 'rm -f "${slot:-}"; ' EXIT
out=$(mktemp -d /tmp/cfsout.XXXXXX)
  args=(/b/challenge --page "$url" /solve-out --solve)
  args+=(--sitekey "$key")
  args+=(--fingerprint /profiles/safari-26-ios.json)
  # TZ WAJIB: tanpa ini solver gagal di probe "date_parsing_offsets" dengan
  # "reading the host IANA time zone — No such file or directory", walau
  # /usr/share/zoneinfo sudah di-mount. Solver membaca TZ, lalu /etc/localtime.
  docker run --rm --network host \
    -e TZ="${TZ:-Asia/Jakarta}" \
    -v "$BIN_HOST":/b/challenge:ro \
    -v "$PROF_HOST":/profiles:ro \
    -v /usr/share/zoneinfo:/usr/share/zoneinfo:ro \
    -v /etc/timezone:/etc/timezone:ro \
    -v /etc/localtime:/etc/localtime:ro \
    ubuntu:24.04 "${args[@]}" "$@" 2>"$out.err"
  echo "--- log: $(tail -2 "$out.err" | tr '\n' ' ')" >&2
  ;;
*) echo "pakai: $0 solve <url> [sitekey] [--action A] [--proxy URL]" >&2; exit 1 ;;
esac
