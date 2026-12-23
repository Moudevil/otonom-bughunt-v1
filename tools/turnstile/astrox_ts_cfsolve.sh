#!/usr/bin/env bash
# astrox_ts_cfsolve.sh — pembungkus solver Turnstile lokal (cfsolve, Rust, MIT).
#
#   bash astrox_ts_cfsolve.sh build                                  # sekali (~9 menit)
#   bash astrox_ts_cfsolve.sh solve <url> [sitekey] [--action A] [--proxy URL]
#
# Hasil: token Turnstile di baris terakhir stdout (~794 char untuk sitekey produksi).
# PENTING: token terbit != token diterima. Selalu uji ke endpoint target.
# Env: TH_CFSOLVE_ROOT (default ~/.cache/th-farm/cfsolve), TH_CFSOLVE_PROFILE (opsional).
set -euo pipefail
export PATH="$HOME/.cargo/bin:$PATH"
ROOT="${TH_CFSOLVE_ROOT:-$HOME/.cache/th-farm/cfsolve}"
BIN="$ROOT/target/release/challenge"
PACKBIN="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)/bin/challenge"
[ -x "$PACKBIN" ] && BIN="$PACKBIN"          # binary bawaan paket dipakai lebih dulu
PROF="${TH_CFSOLVE_PROFILE:-}"

case "${1:-}" in
build)
  if [ -x "$BIN" ]; then echo "sudah ada: $BIN"; exit 0; fi
  command -v cargo >/dev/null || { echo "butuh rust: curl -sSf https://sh.rustup.rs | sh -s -- -y --profile minimal" >&2; exit 2; }
  [ -d "$ROOT" ] || git clone -q --depth 1 https://github.com/chris124567/cfsolve "$ROOT"
  ( cd "$ROOT" && cargo build --release --bin challenge )
  echo "selesai: $BIN"
  ;;
solve)
  [ -x "$BIN" ] || { echo "belum dibangun — jalankan: $0 build" >&2; exit 2; }
  url=${2:?butuh URL halaman}
  key=${3:-}
  [ -n "$key" ] && shift 3 || shift 2
  out=$(mktemp -d "${TMPDIR:-/tmp}/cfsolve_XXXXXX")
  if [ -n "$key" ]; then
    "$BIN" --page "$url" "$out" --solve --sitekey "$key" ${PROF:+--fingerprint "$PROF"} "$@" 2>"$out.err"
  else
    "$BIN" --page "$url" "$out" --solve ${PROF:+--fingerprint "$PROF"} "$@" 2>"$out.err"
  fi
  echo "--- log: $(tail -2 "$out.err" | tr '\n' ' ')" >&2
  ;;
*)
  sed -n '2,10p' "$0"; exit 1 ;;
esac
