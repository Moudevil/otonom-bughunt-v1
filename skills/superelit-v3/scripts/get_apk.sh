#!/usr/bin/env bash
# get_apk.sh — acquire an APK from the best reliable source, verify it, unpack splits, and prep M0.
# Sources (in order): 1) apkeep (Play Store anonymous, when it works)  2) APKPure / APKCombo scrape
# 3) adb pull from a connected rooted device.
# Always: sha256 -> state/recon_index.json, XAPK/split unpack -> merged dir, aapt/jadx/apktool prep.
#
# Usage:
#   scripts/get_apk.sh <package.name> [--version VER] [--out apk/<pkg>] [--source apkeep|apkpure|apkcombo|adb] [--device SERIAL]
# Exit codes: 0 ok, 2 no source succeeded, 3 apk present but tools failed.
set -euo pipefail

PKG="${1:?usage: get_apk.sh <package.name> [--version VER] [--out DIR] [--source SRC] [--device SERIAL]}"
shift || true
VER=""; OUT=""; SRC="auto"; SERIAL=""
while [[ $# -gt 0 ]]; do
  case "$1" in
    --version) VER="$2"; shift 2;;
    --out) OUT="$2"; shift 2;;
    --source) SRC="$2"; shift 2;;
    --device) SERIAL="$2"; shift 2;;
    *) echo "unknown arg: $1" >&2; exit 64;;
  esac
done
OUT="${OUT:-apk/$PKG}"
STATE_DIR="state"; mkdir -p "$OUT" "$STATE_DIR" evidence
INDEX="$STATE_DIR/recon_index.json"; touch "$INDEX"
[[ -s "$INDEX" ]] || echo '[]' > "$INDEX"

log(){ echo "[get_apk] $*"; }
have(){ command -v "$1" >/dev/null 2>&1; }

record_index(){
  local path="$1" kind="$2" src="$3"
  local sum; sum=$(sha256sum "$path" | awk '{print $1}')
  local tmp; tmp=$(mktemp)
  jq --arg ptr "$path" --arg sha "$sum" --arg pkg "$PKG" --arg kind "$kind" --arg src "$src" \
     '. + [{"type":"apk","package":$pkg,"kind":$kind,"source":$src,"ptr":$ptr,"sha256":$sha}]' \
     "$INDEX" > "$tmp" && mv "$tmp" "$INDEX"
  log "index + $path (sha256:${sum:0:12}…, src=$src)"
}

signcheck(){
  # best-effort: print signing info; never fail the pipeline on this
  if have apksigner; then apksigner verify --print-certs "$1" 2>/dev/null | head -20 || true
  elif have keytool && have unzip; then
    tmpc=$(mktemp -d); unzip -qq "$1" "META-INF/*.RSA" -d "$tmpc" 2>/dev/null \
      && keytool -printcert -file "$tmpc"/META-INF/*.RSA 2>/dev/null | head -20 || true
    rm -rf "$tmpc"
  fi
}

unpack_split(){
  # handle .xapk/.apkm/zip of splits: extract into $OUT/splits, ensure base.apk exists
  local f="$1"
  mkdir -p "$OUT/splits"
  case "$f" in
    *.xapk|*.apkm|*.zip)
      log "split bundle detected: $f"
      unzip -qq -o "$f" -d "$OUT/splits"
      if [[ -f "$OUT/splits/base.apk" ]]; then cp "$OUT/splits/base.apk" "$OUT/base.apk"; fi
      record_index "$f" "split-bundle" "$SRC"
      ;;
    *.apk)
      cp "$f" "$OUT/base.apk"
      record_index "$OUT/base.apk" "base.apk" "$SRC"
      ;;
  esac
}

m0_prep(){
  local base="$OUT/base.apk"
  [[ -f "$base" ]] || { log "no base.apk after unpack"; return 3; }
  have aapt   && aapt dump badging "$base" > "$OUT/badging.txt" 2>/dev/null || true
  have aapt   && aapt dump permissions "$base" > "$OUT/permissions.txt" 2>/dev/null || true
  have jadx   && { [[ -d "$OUT/jadx-src" ]] || jadx -d "$OUT/jadx-src" "$base" >/dev/null 2>&1 || true; }
  have apktool && { [[ -d "$OUT/apktool" ]] || apktool d "$base" -o "$OUT/apktool" >/dev/null 2>&1 || true; }
  log "M0 prep done (badging/permissions/jadx/apktool where tools exist)"
}

dl(){ curl -fL --retry 2 --connect-timeout 15 -A "Mozilla/5.0 (X11; Linux x86_64) get_apk/1.0" "$1" -o "$2"; }

try_apkeep(){
  [[ "$SRC" == "auto" || "$SRC" == "apkeep" ]] || return 1
  have apkeep || { log "apkeep not installed (cargo install apkeep) — skipping"; return 1; }
  log "trying apkeep…"
  local target="$PKG${VER:+@$VER}"
  if apkeep -a "$target" "$OUT/original.apk" >/dev/null 2>&1 && [[ -s "$OUT/original.apk" ]]; then
    unpack_split "$OUT/original.apk"; return 0
  fi
  if apkeep -a "$target" "$OUT/original.xapk" >/dev/null 2>&1 && [[ -s "$OUT/original.xapk" ]]; then
    unpack_split "$OUT/original.xapk"; return 0
  fi
  log "apkeep failed (common: anonymous token blocked)"; return 1
}

valid_apk(){
  # a file is a candidate only if it starts with ZIP magic (PK\x03\x04)
  [[ -f "$1" ]] && [[ "$(head -c 2 "$1" 2>/dev/null)" == "PK" ]]
}

extract_urls(){
  # robustly pull candidate URLs (quoted attributes, escaped slashes, protocol-relative)
  # $1=html, prints one candidate per line, deduped
  printf '%s' "$1" \
    | tr '>' '\n' \
    | grep -oE '(https?:)?//[A-Za-z0-9./_~:%?&=+,$;*()!'\''-]+\.(apk|xapk|apkm)([?][A-Za-z0-9./_~:%?&=+,$;*()!'\''-]*)?' \
    | sed 's#^//#https://#' \
    | sort -u
}

slugify(){
  # androidapksfree pattern: /gmail/com-google-android-gm/  (package dots -> dash, slug unknown -> try bare pkg path after /download/)
  printf '%s' "$1" | tr . -
}

try_androidapksfree(){
  [[ "$SRC" == "auto" || "$SRC" == "androidapksfree" ]] || return 1
  local UA="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36"
  local dashes; dashes=$(slugify "$PKG")
  log "trying androidapksfree (bare /pkg-dashes/)…"
  # PROVEN: https://androidapksfree.com/<pkg-dashes>/ → contains https://androidapks.com/<slug>/<pkg-dashes>/download/
  local page dl_url dpage apk
  page=$(curl -fsSL -A "$UA" --connect-timeout 12 "https://androidapksfree.com/$dashes/" 2>/dev/null || true)
  [[ -z "$page" ]] && { log "androidapksfree: bare fetch failed (404/blocked)"; return 1; }
  dl_url=$(printf '%s' "$page" | grep -oE "https?://androidapks\.com/[a-z0-9-]+/$dashes/download/?" | head -1 || true)
  [[ -z "$dl_url" ]] && { log "androidapksfree: no download link on page"; return 1; }
  dpage=$(curl -fsSL -A "$UA" --connect-timeout 12 "$dl_url" 2>/dev/null || true)
  apk=$(printf '%s' "$dpage" | grep -oE 'https://[A-Za-z0-9./_-]+\.apk' | grep -viE 'wp-content|/uploads/' | head -1 || true)
  [[ -z "$apk" ]] && { log "androidapksfree: no direct .apk href on download page"; return 1; }
  log "found APK: $apk"
  if dl "$apk" "$OUT/original.apk" && valid_apk "$OUT/original.apk"; then
    unpack_split "$OUT/original.apk"; return 0
  fi
  log "androidapksfree: download failed ZIP magic check"; return 1
}

try_apkpure(){
  [[ "$SRC" == "auto" || "$SRC" == "apkpure" ]] || return 1
  log "trying APKPure (app page anchors; download page is CF-gated)…"
  local UA="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36"
  local page; page=$(curl -fsL -A "$UA" --connect-timeout 12 "https://apkpure.com/app/$PKG" 2>/dev/null || true)
  [[ -z "$page" ]] && page=$(curl -fsL -A "$UA" --connect-timeout 12 "https://apkpure.com/search?q=$PKG" 2>/dev/null || true)
  [[ -z "$page" ]] && { log "APKPure: page fetch blocked"; return 1; }
  # valid absolute apk/xapk/CDN links only (skip SVG/static-2)
  local cand=""
  cand=$(printf '%s' "$page" | grep -oE 'https://[a-z0-9./_-]+\.(apk|xapk)' | grep -vE 'static-2|\.svg' | head -1 || true)
  [[ -z "$cand" ]] && { log "APKPure: no usable direct link (needs JS/CF)"; return 1; }
  log "APKPure url: $cand"
  if dl "$cand" "$OUT/original.bin" && valid_apk "$OUT/original.bin"; then
    case "$cand" in *.xapk) mv "$OUT/original.bin" "$OUT/original.xapk"; unpack_split "$OUT/original.xapk" && return 0;; esac
    mv "$OUT/original.bin" "$OUT/original.apk"; unpack_split "$OUT/original.apk" && return 0
  fi
  log "APKPure: downloaded content failed ZIP check"; return 1
}

try_apkcombo(){
  [[ "$SRC" == "auto" || "$SRC" == "apkcombo" ]] || return 1
  log "trying APKCombo scrape…"
  local page apk_url
  page=$(curl -fsL -A "Mozilla/5.0" --connect-timeout 15 "https://apkcombo.com/app/$PKG" 2>/dev/null || true)
  apk_url=$(printf '%s' "$page" | grep -oE 'https?://[^"]+\.apk(\?[^"]*)?' | head -1 || true)
  [[ -z "$apk_url" ]] && { log "APKCombo: no direct apk url parsed"; return 1; }
  log "APKCombo url: $apk_url"
  dl "$apk_url" "$OUT/original.apk" && unpack_split "$OUT/original.apk" && return 0
  return 1
}

try_adb(){
  [[ "$SRC" == "auto" || "$SRC" == "adb" ]] || return 1
  have adb || { log "adb not installed — skipping"; return 1; }
  local ser=(); [[ -n "$SERIAL" ]] && ser=(-s "$SERIAL")
  adb "${ser[@]}" get-state >/dev/null 2>&1 || { log "no adb device connected"; return 1; }
  log "trying adb pull from device…"
  local paths; paths=$(adb "${ser[@]}" shell "pm path $PKG" 2>/dev/null | tr -d '\r' | sed 's/^package://' || true)
  [[ -z "$paths" ]] && { log "package not installed on device"; return 1; }
  local n=0 first=""
  while read -r p; do
    [[ -z "$p" ]] && continue
    adb "${ser[@]}" pull "$p" "$OUT/adb_split_$n.apk" >/dev/null 2>&1 || continue
    [[ -z "$first" && "$p" == *base.apk ]] && first="$OUT/adb_split_$n.apk"
    n=$((n+1))
  done <<< "$paths"
  [[ -z "$first" ]] && first="$OUT/adb_split_0.apk"
  [[ -f "$first" ]] || { log "adb pull failed"; return 1; }
  cp "$first" "$OUT/base.apk"; record_index "$OUT/base.apk" "base.apk" "adb"
  return 0
}

main(){
  log "pkg=$PKG ver=${VER:-latest} out=$OUT src=$SRC"
  for t in try_androidapksfree try_apkpure try_apkeep try_apkcombo try_adb; do
    if "$t"; then
      signcheck "$OUT/base.apk" || true
      m0_prep || exit 3
      log "SUCCESS -> $OUT/base.apk"
      exit 0
    fi
  done
  log "ALL SOURCES FAILED (no apk acquired)" >&2
  exit 2
}
main "$@"
