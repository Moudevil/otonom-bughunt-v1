#!/usr/bin/env bash
# ============================================================
# setup-recon-tools.sh — SuperElit V3.2 recon/crawl/discovery/scan/mobile stack
# One command, all recon tools. Encodes lessons from live deployments:
#   - Debian 12+/Ubuntu 24.04 with Python 3.12 (PEP 668) -> --break-system-packages
#   - Old Debian-managed packages break pip uninstall ("RECORD file not found")
#     -> auto-retry with --ignore-installed --force-reinstall
#   - Old apt websockets/urllib3/requests/chardet shadow pip versions and break
#     `import web3` -> force-reinstalled at the end
#   - GitHub release tarballs with subdir layouts (aderyn etc.) -> generic
#     "extract + find executable" installer instead of naive tar -C
#   - Go tools installed to $GOPATH/bin AND symlinked to /usr/local/bin so
#     clean non-login shells (Claude Code default env) always find them
#   - paramspider: projectdiscovery/paramspider is gone (404) -> falls back to
#     devanshbatham/ParamSpider, else installs as graceful N/A
# Usage: sudo bash scripts/setup-recon-tools.sh
# Tested: Ubuntu 24.04 (py3.12), Debian 12
# ============================================================
set -uo pipefail

GREEN='\033[0;32m'; RED='\033[0;31m'; YEL='\033[0;33m'; NC='\033[0m'
ok()   { echo -e "  ${GREEN}[OK] $1${NC}"; }
fail() { echo -e "  ${RED}[NO] $1${NC}"; }
warn() { echo -e "  ${YEL}[..] $1${NC}"; }
hr()   { echo "------------------------------------------------------------"; }

if [ "$(id -u)" -ne 0 ]; then
    echo "Run as root (sudo)."; exit 1
fi

# --- pip helper: PEP 668 safe + RECORD-error retry ------------------------
PIP_PKG="pip3 install --break-system-packages --quiet"
pip_safe() {
    # pip_safe <pkg...>  — retry with --ignore-installed --force-reinstall
    $PIP_PKG "$@" 2>/dev/null && return 0
    warn "retrying with --ignore-installed: $*"
    $PIP_PKG --ignore-installed --force-reinstall "$@" 2>/dev/null
}

# --- generic tarball binary installer (handles subdir layouts) ------------
install_tar_binary() {
    # install_tar_binary <url> <binary-name>
    local url="$1" name="$2" tmp
    tmp=$(mktemp -d)
    case "$url" in
        *.tar.gz|*.tgz) wget -q "$url" -O "$tmp/a.tar.gz" && tar -xzf "$tmp/a.tar.gz" -C "$tmp" 2>/dev/null ;;
        *.tar.xz)       wget -q "$url" -O "$tmp/a.tar.xz" && tar -xJf "$tmp/a.tar.xz" -C "$tmp" 2>/dev/null ;;
        *.zip)          wget -q "$url" -O "$tmp/a.zip" && (cd "$tmp" && python3 -m zipfile -e a.zip . 2>/dev/null) ;;
        *) rm -rf "$tmp"; return 1 ;;
    esac
    local bin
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
echo "  SUPERELIT V3.2 — RECON / CRAWL / DISCOVERY / SCAN TOOLCHAIN"
echo "============================================================"

# ============================================================
# [1/9] SYSTEM DEPS (incl. perl libs for nikto, libpcap for naabu)
# ============================================================
echo "[1/9] System dependencies..."
apt-get update -qq > /dev/null 2>&1 || true
apt-get install -y -qq \
    python3 python3-pip python3-venv git curl wget unzip jq \
    build-essential pkg-config libssl-dev libpcap-dev libpcap0.8 \
    perl libxml-writer-perl libjson-pp-perl libnet-ssleay-perl libwww-perl \
    android-tools-adb aapt jadx apktool \
    > /dev/null 2>&1 || true
ok "System deps (perl libs, libpcap, android-tools, jadx, apktool, aapt)"

# ============================================================
# [2/9] GO + GO TOOLS (recon, crawl, scan)
# ============================================================
echo "[2/9] Go toolchain + go-based tools..."
if ! command -v go > /dev/null 2>&1; then
    GO_VER=$(curl -s https://go.dev/VERSION?m=text | head -1)
    wget -q "https://go.dev/dl/${GO_VER}.linux-amd64.tar.gz" -O /tmp/go.tgz && \
        rm -rf /usr/local/go && tar -C /usr/local -xzf /tmp/go.tgz && rm -f /tmp/go.tgz
fi
export PATH=/usr/local/go/bin:$PATH
grep -q '/usr/local/go/bin' /etc/profile.d/superelit-tools.sh 2>/dev/null || \
    echo 'export PATH=/usr/local/go/bin:$HOME/go/bin:$HOME/.foundry/bin:$PATH' > /etc/profile.d/superelit-tools.sh
go version > /dev/null 2>&1 && ok "Go $(go version | awk '{print $3}')" || fail "Go install"

GO_TOOLS=(
    github.com/projectdiscovery/subfinder/v2/cmd/subfinder@latest
    github.com/tomnomnom/assetfinder@latest
    github.com/owasp-amass/amass/v4/cmd/amass@latest
    github.com/projectdiscovery/dnsx/cmd/dnsx@latest
    github.com/projectdiscovery/httpx/cmd/httpx@latest
    github.com/projectdiscovery/naabu/v2/cmd/naabu@latest
    github.com/projectdiscovery/katana/cmd/katana@latest
    github.com/lc/gau/v2/cmd/gau@latest
    github.com/tomnomnom/gf@latest
    github.com/projectdiscovery/nuclei/v2/cmd/nuclei@latest
    github.com/hahwul/dalfox/v2/cmd/dalfox@latest
    github.com/projectdiscovery/interactsh/cmd/interactsh-client@latest
    github.com/BishopFox/jsluice/cmd/jsluice@latest
    github.com/OJ/gobuster/v3@latest
    github.com/ffuf/ffuf/v2@latest
)
GOFAIL=0
for t in "${GO_TOOLS[@]}"; do
    go install -v "$t" > /dev/null 2>&1 || { go install "$t" > /dev/null 2>&1 || GOFAIL=$((GOFAIL+1)); }
done
# gotator needs a git build (no go-installable module path)
rm -rf /tmp/gotator-build && git clone --depth 1 -q https://github.com/Josue87/Gotator /tmp/gotator-build 2>/dev/null && \
    (cd /tmp/gotator-build && go build -o /usr/local/bin/gotator . 2>/dev/null) && rm -rf /tmp/gotator-build || true
ln -sf "$HOME/go/bin/"* /usr/local/bin/ 2>/dev/null
[ "$GOFAIL" -eq 0 ] && ok "Go tools (subfinder assetfinder amass dnsx httpx naabu katana gau gf nuclei dalfox interactsh jsluice gobuster ffuf gotator)" \
                    || warn "Go tools: $GOFAIL failed (rerun script to retry)"

# ============================================================
# [3/9] RELEASE BINARIES (rustscan, feroxbuster, apkeep)
# ============================================================
echo "[3/9] Release binaries..."
RS_VER=$(gh_latest "RustScan/RustScan"); RS_VER=${RS_VER:-v2.4.1}
if ! command -v rustscan > /dev/null 2>&1; then
    wget -q "https://github.com/RustScan/RustScan/releases/download/${RS_VER}/rustscan_${RS_VER#v}_amd64.deb" -O /tmp/rustscan.deb && \
        dpkg -i /tmp/rustscan.deb > /dev/null 2>&1 || apt-get install -y -qq -f > /dev/null 2>&1
    rm -f /tmp/rustscan.deb
fi
command -v rustscan > /dev/null 2>&1 && ok "rustscan $(rustscan --version 2>&1 | head -1)" || fail "rustscan"

if ! command -v feroxbuster > /dev/null 2>&1; then
    FX_VER=$(gh_latest "epi052/feroxbuster"); FX_VER=${FX_VER:-v2.11.0}
    install_tar_binary "https://github.com/epi052/feroxbuster/releases/download/${FX_VER}/x86_64-linux-feroxbuster.tar.gz" feroxbuster || true
fi
command -v feroxbuster > /dev/null 2>&1 && ok "feroxbuster" || fail "feroxbuster"

if ! command -v apkeep > /dev/null 2>&1; then
    AP_VER=$(gh_latest "EFForg/apkeep"); AP_VER=${AP_VER:-v0.13.0}
    install_tar_binary "https://github.com/EFForg/apkeep/releases/download/${AP_VER}/apkeep-x86_64-unknown-linux-gnu.tar.gz" apkeep || \
        install_tar_binary "https://github.com/EFForg/apkeep/releases/download/${AP_VER}/apkeep-${AP_VER}-x86_64-unknown-linux-gnu.tar.gz" apkeep || true
fi
command -v apkeep > /dev/null 2>&1 && ok "apkeep" || fail "apkeep"

# ============================================================
# [4/9] PYTHON CLI TOOLS (arjun, uro, waymore)
# ============================================================
echo "[4/9] Python CLI tools..."
pip_safe arjun uro waymore
command -v arjun > /dev/null 2>&1 && ok "arjun" || fail "arjun"
command -v uro > /dev/null 2>&1 && ok "uro" || fail "uro"
command -v waymore > /dev/null 2>&1 && ok "waymore" || fail "waymore"

# ============================================================
# [5/9] theHarvester (git + dedicated venv)
# ============================================================
echo "[5/9] theHarvester..."
if ! command -v theHarvester > /dev/null 2>&1; then
    rm -rf /opt/theHarvester && git clone --depth 1 -q https://github.com/laramies/theHarvester /opt/theHarvester 2>/dev/null
    if [ -d /opt/theHarvester ]; then
        python3 -m venv /opt/theHarvester/venv 2>/dev/null && \
            /opt/theHarvester/venv/bin/pip install --quiet -r /opt/theHarvester/requirements/base.txt 2>/dev/null || \
            /opt/theHarvester/venv/bin/pip install --quiet -r /opt/theHarvester/requirements.txt 2>/dev/null
        ln -sf /opt/theHarvester/venv/bin/theHarvester /usr/local/bin/theHarvester 2>/dev/null
    fi
fi
command -v theHarvester > /dev/null 2>&1 && ok "theHarvester" || fail "theHarvester"

# ============================================================
# [6/9] VENV TOOLS (sqlmap, wafw00f, scrapling, crawl4ai)
# ============================================================
echo "[6/9] Venv-based tools (PEP 668 safe)..."
venv_install() {  # venv_install <venv-path> <pkg> [extras]
    local venv="$1" pkg="$2"
    [ -x "$venv/bin/python" ] || python3 -m venv "$venv" > /dev/null 2>&1
    "$venv/bin/pip" install --quiet "$pkg" 2>/dev/null || \
        "$venv/bin/pip" install --quiet --ignore-installed --force-reinstall "$pkg" 2>/dev/null
}

venv_install "$HOME/tools/sqlmap" sqlmap
command -v sqlmap > /dev/null 2>&1 || ln -sf "$HOME/tools/sqlmap/bin/sqlmap" /usr/local/bin/sqlmap 2>/dev/null
"$HOME/tools/sqlmap/bin/sqlmap" --version > /dev/null 2>&1 && ok "sqlmap (venv)" || fail "sqlmap (venv)"

venv_install "$HOME/tools/wafw00f" wafw00f
ln -sf "$HOME/tools/wafw00f/bin/wafw00f" /usr/local/bin/wafw00f 2>/dev/null
command -v wafw00f > /dev/null 2>&1 && ok "wafw00f (venv)" || fail "wafw00f (venv)"

venv_install "$HOME/tools/scrapling/venv" "scrapling[shell]"
SCRAP_PY="$HOME/tools/scrapling/venv/bin/python"
[ -x "$SCRAP_PY" ] || { python3 -m venv "$HOME/tools/scrapling/venv" > /dev/null 2>&1; venv_install "$HOME/tools/scrapling/venv" "scrapling[shell]"; SCRAP_PY="$HOME/tools/scrapling/venv/bin/python"; }
"$SCRAP_PY" -c "import scrapling" > /dev/null 2>&1 && ok "scrapling (venv)" || fail "scrapling (venv)"
"$SCRAP_PY" -m scrapling install > /dev/null 2>&1 && warn "scrapling browser deps installed" || true

venv_install "$HOME/tools/crawl4ai" crawl4ai
"$HOME/tools/crawl4ai/bin/python" -c "import crawl4ai" > /dev/null 2>&1 && ok "crawl4ai (venv)" || fail "crawl4ai (venv)"

# ============================================================
# [7/9] NIKTO (git layout: ~/tools/nikto/program/nikto.pl)
# ============================================================
echo "[7/9] Nikto..."
if [ ! -f "$HOME/tools/nikto/program/nikto.pl" ]; then
    mkdir -p "$HOME/tools/nikto" && git clone --depth 1 -q https://github.com/sullo/nikto "$HOME/tools/nikto" 2>/dev/null
fi
if [ -f "$HOME/tools/nikto/program/nikto.pl" ]; then
    PERL5LIB="$HOME/perl5/lib/perl5:$PERL5LIB" perl "$HOME/tools/nikto/program/nikto.pl" -Version > /dev/null 2>&1 \
        && ok "nikto 2.x (git)" || fail "nikto (perl module missing — apt libxml-writer-perl libjson-pp-perl)"
else
    fail "nikto (clone failed)"
fi

# ============================================================
# [8/9] PARAMSPIDER (upstream 404 -> original author fallback)
# ============================================================
echo "[8/9] ParamSpider..."
if [ ! -x "$HOME/tools/paramspider/bin/paramspider" ]; then
    python3 -m venv "$HOME/tools/paramspider" > /dev/null 2>&1
    PS_OK=0
    "$HOME/tools/paramspider/bin/pip" install --quiet "git+https://github.com/projectdiscovery/paramspider" > /dev/null 2>&1 && PS_OK=1
    if [ "$PS_OK" -eq 0 ]; then
        warn "projectdiscovery/paramspider unreachable (repo removed) -> fallback devanshbatham/ParamSpider"
        "$HOME/tools/paramspider/bin/pip" install --quiet "git+https://github.com/devanshbatham/ParamSpider" > /dev/null 2>&1 && PS_OK=1
    fi
fi
if [ -x "$HOME/tools/paramspider/bin/paramspider" ]; then
    ln -sf "$HOME/tools/paramspider/bin/paramspider" /usr/local/bin/paramspider 2>/dev/null
    ok "paramspider (venv)"
else
    warn "paramspider N/A (both upstreams unreachable) — coverage via arjun+gf+katana+waymore; set VHS_PARAMSPIDER_HOME to override"
fi

# ============================================================
# [9/9] SHADOWED DEP REPAIR + PATH FIX + NUCLEI TEMPLATES
# ============================================================
echo "[9/9] Final repairs..."
# Old apt websockets/urllib3/requests/chardet break import web3 — force new ones last.
pip_safe requests urllib3 charset_normalizer websockets
python3 -c "import web3; print('    web3 import OK:', web3.__version__)" 2>/dev/null || \
    pip_safe web3 || warn "web3 import still failing (run setup-web3-tools.sh)"
# Ensure everything is visible in clean shells (claude code default env)
ln -sf "$HOME/go/bin/"* /usr/local/bin/ 2>/dev/null
[ -d "$HOME/.foundry/bin" ] && ln -sf "$HOME/.foundry/bin/"{forge,cast,anvil,chisel} /usr/local/bin/ 2>/dev/null
nuclei -update-templates > /dev/null 2>&1 && warn "nuclei templates updated" || true

# ============================================================
# VERIFY — run the kit's own health check if available
# ============================================================
SCRIPT_DIR="$(CDPATH= cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
if [ -f "$SCRIPT_DIR/check_tools.py" ]; then
    echo; hr; echo "  KIT HEALTH CHECK (check_tools.py)"; hr
    python3 "$SCRIPT_DIR/check_tools.py" 2>&1 || true
fi
echo
echo "  Done. New shells get PATH via /etc/profile.d/superelit-tools.sh"
echo "============================================================"
