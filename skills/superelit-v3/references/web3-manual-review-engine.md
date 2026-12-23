---
name: web3-manual-review-engine
description: >-
  Web3 manual review engine: the 16-phase hypothesis-first manual review (money-flow map → find the lie → stale state → composition → attacker model → patterns → cross-contract → multi-tx → oracle → governance → ERC-4626 → proxy → cross-chain → interest → rounding → tool cross-ref) adapted from superagent v7. The human/LLM brain that turns tool noise into real findings.
tags:
  - web3
  - manual-review
  - hypothesis
  - methodology
  - defi
  - findings
---

# 🧠 WEB3 MANUAL REVIEW ENGINE (16-PHASE, HYPOTHESIS-FIRST)

**Placement:** P3/P4 after the tool matrix (T-5). Tools find *candidate* bugs; this engine finds the *intersection* bugs tools miss. Uses the acceptance-rate data to prioritize.

> Mindset (from superagent training): amateur says "no reentrancy → safe". Expert says "strategyBalance goes UP after harvest, but harvest SENDS tokens... so strategy should go DOWN... but strategyBalance goes UP → DOUBLE COUNT." Hypothesis first, not checklist.

---

## ENGINE PHASES (run in order; log each to `state/web3_model.md` / critical_thinking_log)

1. **Money-flow map.** Draw every token path: who can pull, push, mint, burn, and reprice what. Mark entry points + money sinks.
2. **Find the LIE.** Every doc / function-name / comment is a claim. Which claim is contradicted by another code path? ("withdraw only blocks X-denomination" but a rescue fn pulls FT tokens.)
3. **Stale state.** Which accounting var is consumed but NOT updated on some path? (`update/accrue/settle` skipped, `totalX` desync). ← highest-yield cluster.
4. **Composition.** Chains: deposit→withdraw, mint→burn→reprice, harvest→rebalance. What two-step sequence breaks an invariant?
5. **Attacker model.** Cheapest path to biggest impact. Who's the opponent (external, lender, depositor, governance, relayer)?
6. **Pattern sweep.** Hit the acceptance-rate table's top patterns (missing-refund 75%, overflow 53%, rounding 48%...) against THIS contract's shapes.
7. **Cross-contract.** A→B→A cycles; hook/extension state writes during simulate-and-revert; callbacks leaking internals.
8. **Multi-tx.** TOCTOU: state changes between validation and execution; 2-tx buy→sell rounding extraction.
9. **Oracle.** TWAP vs spot; staleness (`updatedAt`), `answeredInRound`, `answer>0`, single-source, L2 sequencer-downtime window, permissionless register() clearing a blacklist.
10. **Governance.** Flash-loan vote→unstake one-tx; voting-power change between vote & execute; low totalLocked takeover; timelock bypass.
11. **ERC-4626.** First-depositor inflation; virtual-offset adequacy (`+1` insufficient, `+1e6` verified); `maxWithdraw < convertToAssets` rate-limit.
12. **Proxy/upgrade.** `_authorizeUpgrade` gating; uninitialized impl; storage-layout compat; V1→V2 regression (guards removed).
13. **Cross-chain.** Message replay (missing nonce/executed); unvalidated source chain; chain whitelist; signature replay across domains (Bible-29).
14. **Interest/rounding.** precision loss; division-before-multiplication; rounding-direction exploitation (RoundUp vs Floor).
15. **Slither/tool cross-ref.** Every tool TP becomes a hypothesis to MANUALLY confirm or kill.
16. **Document + verdict.** Every hypothesis → tested → HIT / N/A (technical reason) / BLOCKED.

---

## TOP-20 PATTERN TABLE (quick hypothesis sparks)

1. accounting desync (totalX vs sum)
2. CEI violation (bytecode-verify: SSTORE-offset < CALL-offset)
3. donation/inflation (ERC-4626 first depositor)
4. rounding extraction (deposit/withdraw free-wei)
5. stale state (skip update/accrue)
6. oracle staleness / single-source
7. missing refund / overpayment
8. unguarded callback / reentrancy
9. proxy uninitialized / upgrade-gap (withdrawalDelayBlocks=0 after M2)
10. cross-chain replay
11. flash-loan governance capture
12. token compatibility (fee-on-transfer / rebase)
13. approval-not-revoked / stale approval reclaim
14. dynamic EIP-712 domain (mutable name() kills permits)
15. liquidation mechanism failure (minDebt < liquidation cost)
16. AMM k-invariant not updated
17. pause bypass via configurator/exempt role
18. multicall + nonReentrant interaction
19. permit griefing (ERC-2612), queue griefing (ERC-7540)
20. NAV stale (ERC-7540 maxNavAge), trusted-role valuation manipulation

---

## OUTPUT

For each phase, append to `state/web3_model.md`:
- Hypothesis (plain English).
- Test (tool + command + result).
- Verdict (HIT/NA/BLOCKED + KP pointer to `state/web3_findings_draft.json`).

Final: any strong hypothesis with no manual kill → author Forge PoC (F-7) → submit-decision tree (acceptance-rate section 5).
