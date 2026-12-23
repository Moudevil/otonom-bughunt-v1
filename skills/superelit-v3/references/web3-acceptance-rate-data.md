---
name: web3-acceptance-rate-data
description: >-
  Quantitative acceptance-rate data for DeFi/smart-contract bug reports, distilled from 4,611 findings across 20 contests (Code4rena 503 + Sherlock 4,108) + superagent v7 audit track record. Used to PRIORITIZE hunting effort by P(accepted) per pattern, and to calibrate severity honestly. The "skip unless killer PoC <30%" rule.
tags:
  - web3
  - acceptance-rate
  - prioritization
  - severity
  - methodology
  - data
---

# 📊 WEB3 ACCEPTANCE-RATE DATA (PRIORITIZE BY P(ACCEPTED))

**Placement:** P3 Cluster C (on-chain) — read BEFORE allocating hunting time. Also used in P7 severity calibration and P8 report framing.

Source: 4,611 findings across 20 contests (Code4rena 503 + Sherlock 4,108) + superagent v7's own 7-audit track record (2 PAID, 1 PENDING, 1 CRITICAL-submitted, 1 N/A, 1 DUPLICATE).

---

## 1. PER-PATTERN ACCEPTANCE RATE (higher = hunt FIRST)

| Pattern | Acceptance | Effort guidance |
|---|---|---|
| Missing refund / overpayment non-refund | **75%** | Hunt first — easy PoC, high win |
| Overflow / storage corruption | 53% | High — needs BitVec proof |
| Rounding / precision loss | 48% | High — fuzz + Z3 |
| Flash loan attack | 43% | Medium — needs fork PoC |
| Access control | 38% | Medium — matrix + role diff |
| Oracle manipulation | 37% | Medium — TWAP vs spot |
| Front-running / MEV | 35% | Medium — needs mempool realism |
| Missing slippage protection | 33% | Medium |
| Reentrancy | 30% | Medium — common, so triagers skeptical |
| DoS / griefing | 24% | Low — skip unless killer |
| Interest / reward math | 23% | Low — skip unless killer |
| Liquidation | 14% | Very low — only with exact cascade PoC |

**Rule:** below ~30% → only pursue with a killer fork PoC + quantified profit. Above ~50% → pursue even if the PoC is simple.

---

## 2. CONTEST-LEVEL CALIBRATION (acceptance varies wildly)

- Basin (Immunefi): **1/53 HIGH accepted = 1.9%** — the winning pattern was `balanceOf()`-based accounting desync (entry-point→side-effect mapping), NOT the obvious reentrancy.
- Loopfi: 24–67% | Nibiru: 86% | Reserve: 81% | Panoptic: 92% | Size: 18%.

**Lesson:** a contest's acceptance rate is set by its triagers' tolerance. Read the specific contest's prior accepted reports before spending hours.

---

## 3. WINNING PATTERN — ENTRY-POINT → SIDE-EFFECT MAPPING (Basin H-01)

The #1 pattern that converts (1.9% contest → PAID HIGH):
1. For EVERY external function, map entry point → all state writes + external calls.
2. Ask: "which accounting variable is updated by a DIFFERENT code path than the one that consumes it?"
3. `totalX -= (amount - fee)` vs `individual -= amount` → drift. `strategyBalance` updated on harvest but consumed on withdraw → desync.
4. Cross-check with acceptance data: accounting-drift patterns land in the 48-75% band.

This is the **manual-review-engine** core (see `web3-manual-review-engine.md`).

---

## 4. SEVERITY CALIBRATION (honest, per platform)

- Never submit LOW/INFO (UACatsDivision lesson — a rejected LOW damaged reputation; "min MEDIUM — NEVER submit LOW").
- Never submit "user error", "design choice", or "centralization risk" as findings.
- Minimum bar: **MEDIUM with an external attacker path** + fork PoC.
- Severity map per platform (HackenProof = Impact × Likelihood grid; Cantina = parent asset + severity; Sherlock = own definitions — re-read before writing).
- **ZeroShares revert case:** a revert that converts fund loss into DoS must be calibrated DOWN (severity-calibration case study) — don't overclaim.

---

## 5. SUBMIT-OR-SKIP DECISION TREE (per candidate)

```
SPECIFIC (single root cause, not a class)
+ EXPLOITABLE (fork PoC PASS, profit > gas)
+ NOT_BY_DESIGN (not documented behavior)
+ NOT_MEV (not a general MEV/centralization complaint)
+ NOVEL (not already reported / not in prior audits)
+ PoC (assertGt profit, both attack+fix tests)
→ SUBMIT
else → skip or downgrade, with written reason
```

---

## 6. TRACK-RECORD LOGGING (build YOUR OWN data)

Append every submission outcome to `state/web3_acceptance_log.md`:
`date | contest | pattern | severity | status (PAID/PENDING/NA/DUPLICATE) | acceptance-rate-bucket | lesson`.
This converts SuperElit from "methodology kit" into a self-calibrating system like superagent v7.

---

## 7. EV / TIMEBOX MATH

- `EV = P(accepted) × P(severity) × payout`. If EV < ~$500/1h of work → pivot elsewhere.
- Timebox per pattern by acceptance band: ≥50% → 30-60 min; 30-50% → 20 min; <30% → 10 min + killer-PoC gate.
