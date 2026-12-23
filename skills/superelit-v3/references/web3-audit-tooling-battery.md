---
name: web3-audit-tooling-battery
description: >-
  Web3/DeFi roll-out-of-every-tool battery: run the full static+dynamic+formal tool matrix on any Solidity target before declaring a finding set. Ported and hardened from superagent v7 (run-all-tools / 30-ITEM MATRIX). Enforces "NEVER ABANDON" — every tool runs, timeout → retry with different config.
tags:
  - web3
  - defi
  - tooling
  - slither
  - foundry
  - aderyn
  - mythril
  - static-analysis
  - methodology
---

# 🔧 WEB3 AUDIT TOOLING BATTERY (RUN-ALL-TOOLS — NEITHER SKIP NOR ABANDON)

**Placement:** Run during P3 (Cluster C / on-chain) and again in DEEPEN SWEEP. This battery is the hard rule behind "use every tool before claiming done." Mirrors the superagent v7 30-ITEM TOOL MATRIX: **every tool runs; a timeout is a RETRY trigger, never a skip reason.**

> Non-negotiable rule: **"NEVER ABANDON."** If a tool fails → retry with a different config (higher timeout, another solver, `--solc` pin, separate standalone project). Only log it BLOCKED after ≥5 attempts and a written reason.

---

## T-0 ENV LOCK (first)

- Solc version pinned to the target's (`foundry.toml`/`hardhat config`; read `pragma`).
- Fresh **fork** of mainnet state for all dynamic tests (Anvil/Hardhat `vm.createSelectFork`).
- `setup-web3-tools.sh` run once on the VPS (see `scripts/`); verify `forge --version`, `slither --version`, `aderyn`, `myth --version`, `halmos --version`, `python3 -c "import z3"`.

---

## T-1 STATIC ANALYSIS (run ALL, in parallel — Tier 1)

```bash
# Slither — default + targeted
slither . --print human-summary
slither . --print contract-summary
slither . --print vars-and-auth
slither . --print entry-points
slither . --print call-graph
slither . --print cfg
slither . --print slithir
slither . --detect reentrancy-eth,reentrancy-no-eth,unchecked-transfer,weak-prng,controlled-delegatecall,suicidal,missing-zero-check

# Custom Slither plugin (entry-point analyzer) — see superagent pattern:
#   pip install -e . --plugin slither_analyzer.plugin --solc-solcs-select solc:0.8.28
#   slither . --analyzer-plugin ... (forces ENTRY-POINT field per function + WIKI_* metadata)

# Semgrep — custom defi-logic rules + default
semgrep --config=defi-logic-rules.yaml --config=p/security-audit .
semgrep --config=p/owasp-top-ten .

# Aderyn — 80+ detectors
aderyn --src .
aderyn --report --statistics .   # FP-triage: suppress transient-storage-guard + ERC721-transfer-override FPs

# Mythril — with state merging (significantly more findings)
myth analyze src/Contract.sol --solc-json settings.json --solv 0.8.28 \
  --enable-state-merging --parallel-solving --strategy weighted-random

# CodeQL (JS/Python/Java only — NOT Solidity; use for any off-chain repo in scope)
codeql database create db --language=javascript; codeql database analyze db --format=sarif-latest
```

**Rule:** every detected issue gets a row in `state/web3_findings_draft.json` with the tool + confidence. Do NOT triage yet — Triage is a separate phase (T-5).

---

## T-2 DYNAMIC / FUZZ (run ALL)

```bash
# Foundry — build, test, fuzz
forge build
forge test --match-test testX -vvvv
FOUNDRY_FUZZ_RUNS=10000 forge test --match-contract InvariantTest

# Fork tests (the default way to prove anything)
forge test --fork-url $RPC_MAINNET --fork-block-number <BLOCK>

# Echidna — 50k calls, assertion+property mode
echidna-test src/Harness.sol --contract Harness --test-mode assertion --test-limit 50000 --corpus-dir corpus

# Medusa — 50k calls, flat fuzzing config
medusa fuzz --config fuzzing.json      # fuzzing.targetContracts exact-match required

# Foundry invariant w/ handler (state-machine)
# forge test --match-contract InvariantTest -vv
```

**Echidna harness notes (from superagent):** `bound()` is NOT available — clamp inputs manually; property functions must be zero-arg; feed inputs via setter functions.
**Medusa notes:** needs class constructor with NO args; `echidna_` prefix works AND assertion-mode auto-detect.

---

## T-3 FORMAL VERIFICATION (run ALL where solvers exist)

```bash
# Halmos — multi-solver MANDATORY (Z3 timeout can mask a Yices hit)
halmos --solver z3 --contract ContractTest
halmos --solver yices --contract ContractTest
halmos --solver bitwuzla --contract ContractTest
# Notes: bound() ignored → use require(); split check_* per contract file (executor-shutdown bug);
# standalone minimal project for large repos; external calls need `this.` prefix.

# Z3 — pick solver per problem
python3 -c "
from z3 import *
# fee math / integer bounds: use Int() (<1s) NOT BitVec(256) (timeout)
# overflow + storage packing: BitVec(256)
s = Solver(); s.add(...); print(s.check()); print(s.model())
"
# Negate-to-prove: assert violation of the invariant; SAT = counterexample.

# Certora — needs CERTORA_KEY env (operator-provided); CVL specs
certoraRun src/Contract.sol spec.spec --verify Contract:spec
# CVL essentials: rule block, require/assert, ghost, usually<require> for fee reasoning.

# K-Framework — deep semantics (use when access available)
kompile Rule.k --backend haskell; kprove spec.k

# Coq (optional, advanced) — Nat.div lemmas, use lia; nia can't do Nat.div.
```

**Z3 golden rule (superagent, from real audits):** use `Int` for fee/economic math (solves in <1s), reserve `BitVec(256)` for overflow & storage-packing. Verify a FIX as three proofs: (1) stricter fix, (2) original bug still exists w/o fix, (3) no regression.

---

## T-4 ON-CHAIN / BYTECODE VERIFICATION (run ALL when source/bytecode is the only truth)

```bash
# Disassembly that SKIPS PUSH data (PUSH1-PUSH32 = 0x60-0x7f: skip 1+(op-0x5f) bytes)
# THIS prevents false-positive SELFDESTRUCT etc (proven vs FP=371 on Kiln raw scan).
cast disassemble <CONTRACT_ADDR>

# EIP-1967 storage slots
cast storage <CONTRACT> 0x360894e13ba1a3210667c828492db98dca3e2076cc3735a920a3ca505d382bbc  # impl
cast storage <CONTRACT> 0xb53127684a568b3173ae13b9f8a6016e243e63b6e8ee1178d6a717850b5dd3  # admin
cast storage <CONTRACT> 0xa3f0ad74e5423aebfd80d3ef4346578335a9a72aeaee59ff6cb3582b35133d50  # beacon

# Dynamic array unpacking
cast storage <CONTRACT> <SLOT_N>              # length
# element i at keccak256(abi.encode(slot))+i

# CEI verification via bytecode (SSTORE-before-CALL = violation)
cast disassemble <CONTRACT> | grep -nE "SSTORE|CALL"

# Deployed-vs-repo selector diff
cast selectors --interface IContract.sol; cast sig "<fn>(<types>)" 
# EIP-1167 minimal proxy: 45-byte pattern check
cast code <PROXY> | wc -c
```

**Source retrieval decision tree (superagent, current reality):** Blockscout API V2 FIRST (free, keyless — `https://eth.blockscout.com/api/v2/smart-contracts/$ADDR`) → GitHub raw → `cast code` + selector ID (bytecode-only fallback) → 15-min time-box then pivot. Sourcify V1 is on BROWNOUT until 2027; Etherscan V2 needs a key.

---

## T-5 TRIAGE (agent-brain step, 60-80% FP by design)

The tool output is **raw noise**. The LLM/operator IS the filter. For each row: TP / FP / EXPLAINABLE. Common-FP rules (from superagent):
- Arbitrary-send-eth on a plain wallet → often not a bug (unless drains something).
- weak-prng used only for a time/seed → not exploitable.
- Transient-storage guard (EIP-1153 slot `0x9b779b...`) → suppresses reentrancy FPs.
- Missing zero-address on a value set in constructor → cosmetic.
- ERC-721 transfer override → frequently a false positive.

Log TP vs FP counts per tool to `state/web3_acceptance_progress.json` — this builds YOUR OWN acceptance data.

---

## T-6 DELIVERABLES (per tool battery run)

1. `state/web3_findings_draft.json` — every tool row + confidence + TP/FP.
2. `tools-output/` — raw logs per tool (for evidence/provenance).
3. Verified (non-FP) items flow to `state/findings_index.json` as candidates.
4. Nothing is a final finding until it passes a FORK PoC (`assertGt(balanceAfter, balanceBefore, "No profit")`) + P6 live verify.

---

## ⚠️ PITFALLS (hard-learned — respect these)

- Z3-on-BitVec = timeout; Z3-on-Int = <1s. Pick per problem.
- Mythril default = fewer findings; `--enable-state-merging` = +86% more.
- Slither custom plugin needs `--solc-solcs-select` pinned; a missing plugin import (`Module`) is a known failure — check logs.
- Halmos with multiple contracts in one file → executor-shutdown bug; split per file.
- Echidna `bound()` not available → clamp in harness; FOUNDRY_ASSUME may help but check version.
- Medusa needs exact `targetContracts` names + no-arg constructor.
- Aderyn on large repos → use a standalone minimal project + `--include` filters.
- Multi-repo dependency hell → symlinks + stub interfaces + per-repo solc pinning + `git checkout` on lib submodules.
- **No raw tool log = no provenance.** Keep every output.
