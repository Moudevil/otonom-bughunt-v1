#!/bin/bash
# Launcher for paramspider — runs under the paramspider venv (PEP 668 safe).
# Override the venv location with VHS_PARAMSPIDER_HOME.
# V3.2: auto-bootstraps the venv on first use. Upstream projectdiscovery/paramspider
# was removed (404), so bootstrap tries it first, then falls back to the original
# author's repo (devanshbatham/ParamSpider). If both are unreachable it exits with
# a clear N/A note (param discovery stays covered by arjun+gf+katana+waymore).
set -euo pipefail
S="${VHS_PARAMSPIDER_HOME:-${HOME}/tools/paramspider}"
BIN="${S}/bin/paramspider"

bootstrap() {
    echo "[paramspider] venv binary not found — bootstrapping ${S} ..." >&2
    mkdir -p "$(dirname "$S")"
    python3 -m venv "$S" >&2
    if ! "${S}/bin/pip" install --quiet "git+https://github.com/projectdiscovery/paramspider" >&2 2>/dev/null; then
        echo "[paramspider] upstream projectdiscovery/paramspider unreachable (repo removed)" >&2
        echo "[paramspider] falling back to devanshbatham/ParamSpider (original author)" >&2
        "${S}/bin/pip" install --quiet "git+https://github.com/devanshbatham/ParamSpider" >&2 2>/dev/null || return 1
    fi
}

if [ ! -x "$BIN" ]; then
    bootstrap || {
        echo "N/A: paramspider unavailable (both upstream repos unreachable)." >&2
        echo "     Param discovery is still covered by arjun + gf + katana + waymore." >&2
        echo "     Override venv location with VHS_PARAMSPIDER_HOME if you have a mirror." >&2
        exit 3
    }
fi

exec env -u PYTHONPATH "$BIN" "$@"
