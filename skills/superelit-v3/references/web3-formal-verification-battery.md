---
name: web3-formal-verification-battery
description: >-
  Web3 formal verification battery: Halmos (multi-solver), Z3 (Int-vs-BitVec discipline), Certora CVL, Echidna/Medusa property-based invariant testing, K-Framework, multi-solver cross-validation. Ported + hardened from superagent v7. Three-proof fix verification discipline. Turns "probably safe" into PROVEN/REFUTED.
tags:
  - web3
  - formal-verification
  - halmos
  - z3
  - certora
  - echidna
  - medusa
  - invariant
  - methodology
---

# 🧮 WEB3 FORMAL VERIFICATION BATTERY (Halmos / Z3 / Certora / Echidna / Medusa / K)

**Placement:** During P3/P4 for any High-value or money-moving contract, and MANDATORY in DEEPEN SWEEP for invariant-bearing protocols (lending, vaults, AMM, mints, rebasing tokens).

Philosophy: **"no reentrancy" ≠ safe.** A formal/invariant pass converts a *checklist* verdict into a *state-machine proof*. This is the single biggest gap-closer SuperElit gains from the smart-contract-tooling lineage.

---

## F-0 WHEN TO USE

Trigger when P1/P2 identifies ANY of:
- Invariants exist (`x*y=k`, `collateral ≥ borrow*LTV`, `shares/assets fair`, monotonic state, accounting totals = sum of parts).
- Money moves in multi-step flows (deposit→borrow→withdraw, mint→distribute).
- Rounding/interest/fee math (division-before-multiplication, precision loss).
- Cross-contract or cross-transaction state (stale `update/accrue/settle`).

If none apply → skip to manual (F-7) and note why.

---

## F-1 INVARIANT-LIST FIRST (before any tool)

Write the state-machine model in `state/web3_model.md`:
- Every external entry point + its state transitions.
- Every invariant (as a Solidity `require`-able assertion + a plain-English claim).
- Money/accounting relationships: `totalX == sum(X)`, `shares*price == assets`, monotonicity.

**Method (manual-review mindset, from superagent):** hypothesis-first, not checklist. "Why would strategyBalance go UP after harvest when harvest SENDS tokens? → DOUBLE COUNT." Write the hypothesis, then prove with a tool.

---

## F-2 HALMOS (symbolic, multi-solver — MANDATORY to cross-validate)

```bash
halmos --solver z3       --contract ContractTest
halmos --solver yices    --contract ContractTest
halmos --solver bitwuzla --contract ContractTest
```

- **Why multi-solver:** Z3 timeout ≠ safe. (Real case: Yices found the counterexample at 3.8s where Z3 timed out at 31.6s.)
- `bound()` is IGNORED by Halmos → use `require()` to constrain inputs.
- Split `check_*` functions per contract FILE (executor-shutdown bug on multi-file).
- Large repos → standalone minimal project (drop a 24k-line repo to <1s).
- `HALMOS_ALLOW_DOWNLOAD=1` for bitwuzla.
- via_ir + AST stripping incompatibility is documented — set flags together or none.
- External calls need `this.` prefix.

**Verdict semantics:** a counterexample = REFUTED (real bug to chase); exhaustion with no CEx = PROVEN for the checked paths.

---

## F-3 Z3 (economic / overflow decision-proof)

```python
from z3 import *
# Int() for fee/economic math  -> <1s
# BitVec(256) for overflow + storage packing only -> otherwise timeout.
# Negate-to-prove: assert the CLAIM; SAT means the negated-invariant holds => bug.
```

- Compare `Int` vs `BitVec(256)` selection explicitly per problem.
- Use `ULT/UGT` for unsigned comparisons (avoid signed-wrap false hits).
- **Three-proof fix verification:**
  - PROOF 1: stricter fix passes (claim holds with fix).
  - PROOF 2: original bug exists (claim fails without fix).
  - PROOF 3: no regression (other claims still hold).
- Log each proof to `state/web3_findings_draft.json` marked `z3-verified`.

---

## F-4 CERTORA (CVL — when CERTORA_KEY available; operator-provided)

```bash
certoraRun src/Contract.sol spec.spec --verify Contract:spec
```
- Rule block: `rule name { require ...; assert ...; }`.
- Use `ghost`/`sum` for accounting invariants across multiple functions.
- `currently`/`require`/`assert` timing for 2-transaction attacks (buy→sell).

**Proof-of-record:** superagent achieved 5/5 PROVEN on Liquity V2 with Certora. Log the spec + result.

---

## F-5 ECHIDNA / MEDUSA (property-based fuzz invariant)

```bash
# Echidna — assertion + property mode, 50k calls
echidna-test src/Harness.sol --contract Harness --test-mode assertion --test-limit 50000 --corpus-dir corpus

# Medusa — flat fuzzing json config, exact targetContracts, no-arg constructor
medusa fuzz --config fuzzing.json
```

- Multi-function invariants: each `echidna_` prop should be one atomic `require`-able assertion.
- Cross-contract Echidna (4+ contracts, ghost tracking) for composition bugs.
- **Harness pattern:** feed inputs via setter functions; clamp manually (`bound()` unavailable); zero-arg property functions.
- Fuzz deposit/withdraw amounts to hunt rounding/free-wei extraction (D-5.2).
- Fuzz two-tx sequences for TOCTOU / state-before-update bugs.

---

## F-6 K-FRAMEWORK / COQ (advanced, optional — when depth justifies)

- K: `kompile Rule.k --backend haskell` then `kprove spec.k` (reachability claims; `#Top` = PROVEN). Use K directly, not the Kontrol CLI (known pyk issues).
- Coq: `Nat.div` needs explicit lemmas (`Nat.div_le_mono`, `div_mul`, `div_small`); `lia` for linear arithmetic; `nia` cannot handle `Nat.div`. Avoid large literals.

---

## F-7 MANUAL VERIFICATION (never skip — tools back this, don't replace it)

Author a Foundry PoC for every formal counterexample AND every strong hypothesis:
```solidity
// Foundry fork PoC — the P4 web3 evidence standard
function testExploit() public {
    uint256 before = asset.balanceOf(attacker);
    // ... exploit steps on fork ...
    assertGt(asset.balanceOf(attacker), before, "No profit");
    emit log_named_uint("Profit", asset.balanceOf(attacker) - before);
}
```
- Proves profitability, not just revert-absence.
- Include BOTH attack test and fix test.
- Valid hex addresses `address(uint160(0x1234))` (do not use `0xA77ACKER`).

---

## F-8 VERDICT & LOGGING

- Update `state/bible_progress.json` cluster-C key: `modverification: PROVEN / REFUTED(finding X) / N/A(reason)`.
- Append rows to `state/web3_findings_draft.json` with tool, solver, verdict.
- Prefer quantified impact: "TWAP 0.37% vs spot 55% same capital", "profit after gas? if profit < gas → not exploitable", "EV = P(accepted) × severity × payout".
