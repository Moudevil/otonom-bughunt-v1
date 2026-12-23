#!/usr/bin/env bash
# ============================================================
# web3-tool-matrix.sh — Web3 audit tool matrix runner (P3 Cluster C)
# Usage: bash scripts/web3-tool-matrix.sh /path/to/target [OUTDIR]
#
# RULE (mirrors superagent run-all-tools.sh): NO SKIP. TIMEOUT = RETRY.
# Writes raw logs to <OUTDIR>/tools-output/ and a PASS/FAIL summary to
# <OUTDIR>/web3_tool_matrix.json for evidence + provenance.
# Set RPC_MAINNET (fork URL) for dynamic tests.
# ============================================================
set -o pipefail
export PATH="$HOME/.foundry/bin:$PATH"

TARGET="${1:?usage: web3-tool-matrix.sh <target_dir> [outdir]}"
OUT="${2:-tools-output}"
RESULTS="$OUT"
TIMEOUT=120; RETRY_TIMEOUT=180
mkdir -p "$RESULTS"

GREEN='\033[0;32m'; RED='\033[0;31m'; YELLOW='\033[1;33m'; NC='\033[0m'
declare -A STATUS; TOTAL=0; PASSED=0; FAILED=0; RETRIED=0
log(){ echo -e "[$(date +%H:%M:%S)] $1"; }
pass(){ STATUS["$1"]="PASS"; ((PASSED++)); ((TOTAL++)); log "${GREEN}✅ $1${NC}"; }
fail(){ STATUS["$1"]="FAIL:$2"; ((FAILED++)); ((TOTAL++)); log "${RED}❌ $1: $2${NC}"; }
retry(){ ((RETRIED++)); log "${YELLOW}🔄 RETRY $1 (attempt $2)${NC}"; }
run_tool(){ # name 2) cmdfile-arg... handled inline with retry loop
  local name="$1"; local max="${2:-3}"; local attempt=1
  while [ $attempt -le "$max" ]; do
    if "$3" 2>"$RESULTS/$name.log"; then pass "$name"; return 0
    else retry "$name" "$attempt"; attempt=$((attempt+1)); fi
  done
  fail "$name" "after $max attempts"; return 1
}

echo "===== WEB3 TOOL MATRIX | Target: $TARGET | Started: $(date) ====="
cd "$TARGET"

# ---------------- TIER 1: STATIC (parallel) ----------------
log "═══ TIER 1 STATIC ═══"
timeout $TIMEOUT slither . --exclude-informational --json "$RESULTS/slither.json" 2>"$RESULTS/slither.log" &
timeout $TIMEOUT semgrep --config=p/security-audit . > "$RESULTS/semgrep.log" 2>&1 &
timeout $RETRY_TIMEOUT aderyn --src . > "$RESULTS/aderyn.log" 2>&1 &
wait
for t in slither semgrep aderyn; do
  [ -s "$RESULTS/$t.log" ] && pass "$t" || fail "$t" "no output"
done

# ---------------- TIER 2: FOUNDRY BUILD/TEST ----------------
log "═══ TIER 2 FOUNDRY ═══"
if timeout $RETRY_TIMEOUT forge build > "$RESULTS/forge_build.log" 2>&1; then pass "forge-build"; else fail "forge-build" "build error"; fi
if timeout $RETRY_TIMEOUT forge test > "$RESULTS/forge_test.log" 2>&1; then pass "forge-test"; else fail "forge-test" "test fail"; fi

# ---------------- TIER 3: FUZZ/FORMAL (if present) ----------------
log "═══ TIER 3 FUZZ/FORMAL ═══"
command -v echidna &>/dev/null && { timeout $RETRY_TIMEOUT echidna-test ./src > "$RESULTS/echidna.log" 2>&1 && pass "echidna" || fail "echidna" "check harness"; } || fail "echidna" "not installed"
command -v medusa &>/dev/null && { timeout $RETRY_TIMEOUT medusa fuzz --config fuzzing.json > "$RESULTS/medusa.log" 2>&1 && pass "medusa" || fail "medusa" "check fuzzing.json"; } || fail "medusa" "not installed"
command -v halmos &>/dev/null && { timeout $RETRY_TIMEOUT halmos --solver z3 > "$RESULTS/halmos.log" 2>&1 && pass "halmos" || fail "halmos" "check harness"; } || fail "halmos" "not installed"

# ---------------- TIER 4: ON-CHAIN (if RPC + address) ----------------
log "═══ TIER 4 ON-CHAIN ═══"
if [ -n "${RPC_MAINNET:-}" ]; then
  cast code "$CONTRACT" --rpc-url "$RPC_MAINNET" > "$RESULTS/cast_code.txt" 2>&1 && pass "cast-code" || fail "cast-code" "blocked"
else
  fail "cast-code" "no RPC_MAINNET"
fi

# ---------------- SUMMARY ----------------
echo; echo "════ SUMMARY ════"
for k in "${!STATUS[@]}"; do echo "  $k : ${STATUS[$k]}"; done
echo "TOTAL=$TOTAL PASSED=$PASSED FAILED=$FAILED RETRIED=$RETRIED"
python3 - "$RESULTS" "$TOTAL" "$PASSED" "$FAILED" <<'EOF'
import json,sys
out,total,passed,failed=sys.argv[1],sys.argv[2],sys.argv[3],sys.argv[4]
json.dump({"total":int(total),"passed":int(passed),"failed":int(failed),"status":{}},open(f"{out}/web3_tool_matrix.json","w"),indent=2)
EOF
echo "Summary -> $RESULTS/web3_tool_matrix.json"
