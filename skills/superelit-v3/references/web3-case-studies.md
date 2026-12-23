---
name: web3-case-studies
description: >-
  Proven DeFi/smart-contract case studies ported from superagent v7's PAID/PENDING track record + pattern library: Basin H-01 (donation/sync → PAID HIGH), Flying Tulip $7.7M (L3-4 layered depth → PAID MEDIUM), Metric OMM (permissionless register() blacklist-bypass), ERC-4626 inflation attack, Arcadia (DUPLICATE → prediction discipline), Coinbase (100% vesting-pool drain). Each is a reusable pattern + a lesson.
tags:
  - web3
  - case-studies
  - defi
  - methodology
  - lessons
---

# 🗂️ WEB3 CASE STUDIES (PROVEN PATTERNS + LESSONS)

**Placement:** P3.PATTERN LIBRARY PASS — run applicable proven patterns FIRST (same rule as `case_studies.md` for webapp).

---

## CS-W1 — BASIN H-01: `balanceOf()` accounting desync → PAID HIGH (Immunefi)
**The pattern:** protocol read `totalAssets`/vault balance via `balanceOf(address(vault))` instead of tracking internal `sum(deposits - withdrawals)`. A donation (or sync) desyncs the token balance from the accounting → withdraw more than entitled / inflate share price.
**How found:** entry-point→side-effect mapping (not reentrancy). Ask which accounting var is consumed but updated by a different path.
**Acceptance lesson:** Basin was 1/53 HIGH = 1.9%. The non-obvious pattern won; the obvious scans lost.
**Actionable:** whenever a contract uses `Token.balanceOf(this)` as an accounting source, suspect donation/inflation/desync.

## CS-W2 — FLYING TULIP: real bug only at L3-L4, $7.7M shortfall → PAID MEDIUM (Sherlock #248)
**The pattern:** code was clean at Layer 1 (reentrancy) and Layer 2 (fork tests). The bug lived at Layer 3 (docs-vs-onchain divergence: strategy contracts silently swapped Aave→Spark) / Layer 4 (external dependency) / Layer 7 (withdrawal limits: `maxWithdraw < convertToShares`).
**The lesson that built a framework:** stopping at L1-2 misses the real bug. SuperElit's `pivot-ladder-and-deepen-sweep.md` DEEPEN SWEEP encodes this.
**Actionable:** SAST+fuzz-clean ≠ safe. Always run the layered deep-audit (see defi audit depth, web3-audit-tooling T-0..T-6).

## CS-W3 — METRIC OMM: permissionless `register()` clears the blacklist → PENDING MEDIUM (Sherlock #1279)
**The pattern:** oracle blacklist bypass via a permissionless function that re-registers an oracle, wiping the security list.
**Lesson:** every "setter/rescue/config" function is an access-control surface; test the CALLER (who can clear protections?) not just the value.
**Actionable:** run access-control matrix over ALL state-modifying functions (web3-manual-review-engine phase 12).

## CS-W4 — ERC-4626 FIRST-DEPOSITOR / INFLATION ATTACK (classic, high acceptance)
**The pattern:** attacker deposits 1 wei → donates large amount directly (`transfer`, not `deposit`) → 1 wei share now worth huge → next depositor receives 0 shares (rounding) and loses funds.
**PoC:** donate-then-deposit; assert victim's `shares == 0` and funds stuck.
**Mitigation audit:** OpenZeppelin virtual shares/assets offset. **Critical nuance from superagent: `+1` is INSUFFICIENT; verified the offset must be `+1e6` for real safety.** Always check the offset magnitude, not its existence.
**Actionable:** check every ERC-4626 for virtual-offset magnitude.

## CS-W5 — ARCADIA V2 DONATE-INFLATION: DUPLICATE — the discipline of prediction
**The pattern:** a genuinely-correct finding that landed DUPLICATE (predicted 40-50% dup risk).
**Lesson:** before sinking hours, estimate duplicate probability (mature protocol + obvious pattern = high dup). If >50% predicted, hunt for the SECOND-ORDER angle first.
**Actionable:** always ask "if I found this, why wouldn't 50 other hunters?" → differentiate or pivot.

## CS-W6 — COINBASE CASHBACK VESTING-POOL DRAIN (CRITICAL, PoC 4/4 PASS)
**The pattern:** `allocate()+send()` pair bypasses the per-operation capped `MaxRewardBps` twice (2× cap) → 100% of vesting pool drainable; separate LinearUnlocker `recoverTokens()` path.
**Actionable:** cross-operation cap consistency — a cap enforced per-call is bypassable via N calls / combined functions.

## CS-W7 — SEVERITY CALIBRATION (ZeroShares revert)
**The pattern:** an overclaim trap — a revert that turns fund-loss into DoS must be calibrated DOWN, not reported as Critical.
**Lesson:** calibration honesty protects your reputation (mirrors webapp P7 7Q gate: only report what survives scrutiny).

## CS-W8 — REPUTATION & SUBMISSION DOCTRINE
- Never submit LOW/INFO; min MEDIUM with external attacker path + fork PoC.
- Never submit "centralization risk", "user error", "design choice".
- Layer-1 drying up → escalate to layered depth (W2), not restart.
- Acceptance-rate table wins: pursue ≥50% patterns first (web3-acceptance-rate-data).
- Both attack + fix PoC, `assertGt(balanceAfter, balanceBefore, "No profit")`.

---

## PATTERN → BIBLE/BATTERY MAP (reuse)
| Case | Reuse via |
|---|---|
| W1 balanceOf-desync | manual-review-engine phase 3 (stale state) |
| W2 layered depth | deepen-sweep D0-D16 + pivot ladder |
| W3 register-bypass | access-control matrix (phase 12) |
| W4 inflation | web3-defi-advanced D-5 + acceptance-rate pattern 48% |
| W5 dup discipline | acceptance-rate section 5 decision tree |
| W6 cap-bypass | manual-review-engine phase 6 + 20-pattern row 18 |
| W7 calibration | P7 7Q severity + severity-calibration |
