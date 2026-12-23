#!/usr/bin/env bash
# ============================================================
# setup-web3-tools.sh — SuperElit V3.2 one-command Web3 audit toolchain
# Usage: sudo bash scripts/setup-web3-tools.sh
# Tested: Ubuntu 24.04 (py3.12 PEP 668), Debian 12. Mirrors setup-recon-tools.sh.
# Installs: Foundry(forge/cast/anvil/chisel), Slither, Semgrep, Mythril, Halmos,
#           Z3, web3.py, solc-select, Echidna, Medusa, Aderyn, Node+ethers.
# Hardened:
#   - PEP 668 (py3.12): --break-system-packages everywhere
#   - Debian-managed packages that fail uninstall ("RECORD file not found")
#     are auto-retried with --ignore-installed --force-reinstall
#   - Old apt websockets/urllib3/requests/chardet shadow pip versions and break
#     `import web3` -> force-reinstalled LAST
#   - Release tarballs with subdir layouts (aderyn) -> extract + find binary
#   - Binaries symlinked to /usr/local/bin so clean non-login shells find them
# ============================================================
set -uo pipefail

GREEN='\033[0;32m'; RED='\033[0;31m'; YEL='\033[0;33m'; NC='\033[0m'
ok()   { echo -e "  ${GREEN}[OK] $1${NC}"; }
fail() { echo -e "  ${RED}[NO] $1${NC}"; }
warn() { echo -e "  ${YEL}[..] $1${NC}"; }

if [ "$(id -u)" -ne 0 ]; then
    echo "Run as root (sudo)."; exit 1
fi

PIP_PKG="pip3 install --break-system-packages --quiet"
pip_safe() {
    $PIP_PKG "$@" 2>/dev/null && return 0
    warn "retrying with --ignore-installed: $*"
    $PIP_PKG --ignore-installed --force-reinstall "$@" 2>/dev/null
}

install_tar_binary() {
    local url="$1" name="$2" tmp bin
    tmp=$(mktemp -d)
    case "$url" in
        *.tar.gz|*.tgz) wget -q "$url" -O "$tmp/a.tar.gz" && tar -xzf "$tmp/a.tar.gz" -C "$tmp" 2>/dev/null ;;
        *.tar.xz)       wget -q "$url" -O "$tmp/a.tar.xz" && tar -xJf "$tmp/a.tar.xz" -C "$tmp" 2>/dev/null ;;
        *) rm -rf "$tmp"; return 1 ;;
    esac
    bin=$(find "$tmp" -type f -name "$name" -perm /111 2>/dev/null | head -1)
    [ -z "$bin" ] && bin=$(find "$tmp" -type f -name "$name" 2>/dev/null | head -1)
    if [ -n "$bin" ]; then
        install -m 755 "$bin" "/usr/local/bin/$name"
        rm -rf "$tmp"; return 0
    fi
    rm -rf "$tmp"; return 1
}

gh_latest() { curl -s "https://api.github.com/repos/$1/releases/latest" | jq -r '.tag_name' 2>/dev/null; }

echo "============================================================"
echo "  SUPERELIT V3.2 — WEB3 AUDIT TOOLCHAIN SETUP"
echo "============================================================"

# 1. SYSTEM DEPS
echo "[1/8] System dependencies..."
apt-get update -qq > /dev/null 2>&1 || true
apt-get install -y -qq \
    python3 python3-pip python3-venv git curl wget unzip jq \
    build-essential pkg-config libssl-dev \
    > /dev/null 2>&1 || true
ok "System deps"

# 2. FOUNDRY
echo "[2/8] Foundry (forge/cast/anvil/chisel)..."
if ! command -v forge > /dev/null 2>&1; then
    curl -L https://foundry.paradigm.xyz 2>/dev/null | bash > /dev/null 2>&1
    export PATH="$HOME/.foundry/bin:$PATH"
    foundryup > /dev/null 2>&1
    grep -q 'foundry/bin' /etc/profile.d/superelit-tools.sh 2>/dev/null || \
        echo 'export PATH=/usr/local/go/bin:$HOME/go/bin:$HOME/.foundry/bin:$PATH' > /etc/profile.d/superelit-tools.sh
fi
export PATH="$HOME/.foundry/bin:$PATH"
ln -sf "$HOME/.foundry/bin/"{forge,cast,anvil,chisel} /usr/local/bin/ 2>/dev/null
forge --version > /dev/null 2>&1 && ok "Foundry $(forge --version 2>&1 | head -1)" || fail "Foundry"

# 3. PYTHON AUDIT TOOLS
echo "[3/8] Python audit tools..."
pip_safe slither-analyzer semgrep mythril halmos z3-solver solc-select crytic-compile
slither --version > /dev/null 2>&1 && ok "Slither $(slither --version 2>&1 | head -1)" || fail "Slither"
semgrep --version > /dev/null 2>&1 && ok "Semgrep" || fail "Semgrep"
python3 -m mythril version > /dev/null 2>&1 && ok "Mythril" || fail "Mythril"
halmos --version > /dev/null 2>&1 && ok "Halmos" || fail "Halmos"
python3 -c "import z3; print('    z3', z3.get_version_string())" > /dev/null 2>&1 && ok "Z3" || fail "Z3"

# 4. SOLC VERSIONS
echo "[4/8] Solc versions..."
for v in 0.8.29 0.8.26 0.8.23; do
    solc-select install "$v" > /dev/null 2>&1 || true
    python3 -c "import solcx; solcx.install_solc('$v')" > /dev/null 2>&1 || true
done
solc-select use 0.8.29 > /dev/null 2>&1 || true
ln -sf "$(command -v solc 2>/dev/null)" /usr/local/bin/solc 2>/dev/null || true
solc --version > /dev/null 2>&1 && ok "solc $(solc --version 2>&1 | tail -1 | awk '{print $NF}')" || fail "solc"

# 5. ECHIDNA
echo "[5/8] Echidna..."
if ! command -v echidna > /dev/null 2>&1; then
    VER=$(gh_latest "crytic/echidna"); VER=${VER:-v2.2.6}
    install_tar_binary "https://github.com/crytic/echidna/releases/download/${VER}/echidna-${VER}-linux-x86_64.tar.gz" echidna || true
fi
echidna --version > /dev/null 2>&1 && ok "Echidna $(echidna --version 2>&1 | head -1)" || fail "Echidna"

# 6. MEDUSA
echo "[6/8] Medusa..."
if ! command -v medusa > /dev/null 2>&1; then
    VER=$(gh_latest "crytic/medusa"); VER=${VER:-v1.5.1}
    install_tar_binary "https://github.com/crytic/medusa/releases/download/${VER}/medusa-linux-x64.tar.gz" medusa || true
fi
medusa --version > /dev/null 2>&1 && ok "Medusa $(medusa --version 2>&1 | head -1)" || fail "Medusa"

# 7. ADERYN
echo "[7/8] Aderyn..."
if ! command -v aderyn > /dev/null 2>&1; then
    VER=$(gh_latest "Cyfrin/aderyn"); VER=${VER:-v0.6.8}
    install_tar_binary "https://github.com/Cyfrin/aderyn/releases/download/${VER}/aderyn-x86_64-unknown-linux-gnu.tar.gz" aderyn || true
    if ! command -v aderyn > /dev/null 2>&1; then
        command -v cargo > /dev/null 2>&1 || { curl --proto '=https' --tlsv1.2 -sSf https://sh.rustup.rs | sh -s -- -y > /dev/null 2>&1; }
        source "$HOME/.cargo/env" 2>/dev/null; cargo install aderyn --quiet 2>/dev/null || true
        ln -sf "$HOME/.cargo/bin/aderyn" /usr/local/bin/aderyn 2>/dev/null || true
    fi
fi
aderyn --version > /dev/null 2>&1 && ok "Aderyn $(aderyn --version 2>&1 | head -1)" || fail "Aderyn"

# 8. NODE + ETHERS + web3.py LAST (shadow repair)
echo "[8/8] Node.js + ethers + web3 import repair..."
if ! command -v node > /dev/null 2>&1; then
    curl -fsSL https://deb.nodesource.com/setup_22.x | bash - > /dev/null 2>&1
    apt-get install -y -qq nodejs > /dev/null 2>&1 || true
fi
node --version > /dev/null 2>&1 && ok "Node $(node --version)" || fail "Node.js"
# web3.py LAST so its deps (websockets/urllib3/requests/charset_normalizer)
# overwrite old Debian copies that shadow /usr/local and break the import.
pip_safe web3
pip_safe requests urllib3 charset_normalizer websockets
python3 -c "import web3; print('    web3 import OK:', web3.__version__)" 2>/dev/null && ok "web3.py" || fail "web3.py"

# VERIFY
SCRIPT_DIR="$(CDPATH= cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
echo; echo "============================================================"
if [ -f "$SCRIPT_DIR/check_tools.py" ]; then
    echo "  KIT HEALTH CHECK (check_tools.py)"; echo "============================================================"
    python3 "$SCRIPT_DIR/check_tools.py" 2>&1 || true
fi
echo
echo "  Done. Binaries symlinked to /usr/local/bin; PATH via /etc/profile.d/superelit-tools.sh"
echo "============================================================"
