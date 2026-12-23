#!/bin/bash
# ============================================================
# setup-vps.sh — SuperElit V3.2 one-shot full toolchain setup
# Runs BOTH installers + the kit health check:
#   1. scripts/setup-web3-tools.sh   (forge/cast, slither, semgrep, mythril,
#                                     halmos, z3, web3, solc, echidna, medusa, aderyn, node)
#   2. scripts/setup-recon-tools.sh  (subfinder..nuclei, katana, gau, waymore,
#                                     ffuf/gobuster/feroxbuster, arjun/gf/uro,
#                                     sqlmap/nikto/wafw00f, scrapling/crawl4ai,
#                                     theHarvester, rustscan, paramspider, mobile stack)
#   3. scripts/check_tools.py        (kit health matrix)
# Usage: sudo bash scripts/setup-vps.sh
# Tested: Ubuntu 24.04 (py3.12), Debian 12
# ============================================================
set -uo pipefail
SCRIPT_DIR="$(CDPATH= cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"

echo "============================================================"
echo "  SUPERELIT V3.2 — FULL VPS TOOLCHAIN SETUP"
echo "============================================================"

FAILS=0
for s in setup-web3-tools.sh setup-recon-tools.sh; do
    echo
    echo ">>> running $s ..."
    echo "------------------------------------------------------------"
    bash "$SCRIPT_DIR/$s" || FAILS=$((FAILS+1))
done

echo
echo "============================================================"
if [ "$FAILS" -eq 0 ]; then
    echo "  FULL TOOLCHAIN SETUP COMPLETE"
else
    echo "  SETUP FINISHED WITH $FAILS INSTALLER ERROR(S) — see output above"
fi
echo "  Health matrix: python3 $SCRIPT_DIR/check_tools.py"
echo "============================================================"
