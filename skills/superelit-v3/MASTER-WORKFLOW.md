---
name: superelit-v3-master-workflow
description: >-
  SuperElit V3.0 orchestrator. Primary execution spine = VulnHunter-Superworkflow (VHS) P0–P6
  evidence-first pipeline. Backing layer = SuperElit V2.2 doctrine + 37 bibles + 10 batteries + toolchain.
  Fuses "hunt like V2.2, prove like VHS."
tags: [orchestrator, methodology, vhs, superelit, strict-sequence, evidence-first]
---

# 🎯 SUPERELLIT V3.0 MASTER WORKFLOW — VHS PRIMARY · V2.2 BACKING

**Rule of law:** P0 → P1 → P2 → P3 → P4 → P5 → P6 → (Deepen Sweep) → END.
A phase is **NOT DONE** until its gate passes (`scripts/gate_check.py --phase Pn --advance`)
and the checkpoint is logged. A scanner match is a **hypothesis** until P4 demonstrates impact.

**Core mindset:** Think like the most ruthless blackhat (V2.2 doctrine) in your head, but prove
with paranoid engineering discipline (VHS evidence gate) in your hands. Never accept "mentok" —
climb the pivot ladder and think harder, then validate before you claim.

---

## TWO-LAYER ARCHITECTURE

### Layer 1 — Execution spine (PRIMARY): VHS P0–P6
Evidence-first, scope-guarded, resumable. Owns the phase order, the gates, and the "prove it" bar.

### Layer 2 — Attack brain (BACKING): SuperElit V2.2
Max-capability hunting instinct: 37 bibles, 10 batteries, toolchain, doctrine. Feeds hypotheses into
Layer 1; does **not** bypass the evidence gate.

**Fusion contract:** hunt like V2.2 (no angle skipped, no refusal of a hypothesis worth testing),
verify like VHS (no finding claimed without baseline/mutation/negative-control + demonstrated impact).
This is what kills false positives.

---

## 📚 SKILL REGISTRY

### PRIMARY (references-vhs/ — READ-ONLY)

| File | Called at |
|---|---|
| `references-vhs/p0-authorization.md` | P0 (auto-pass) |
| `references-vhs/p1-modeling.md` | P1 |
| `references-vhs/p2-recon.md` | P2 |
| `references-vhs/p3-test-design.md` | P3 |
| `references-vhs/p4-validation.md` | P4 |
| `references-vhs/p5-triage.md` | P5 |
| `references-vhs/p6-report-retest.md` | P6 |
| `references-vhs/taxonomy-rating.md` | P1→P5 (severity baseline; source `vulnerability-rating-taxonomy.json`) |
| `references-vhs/evidence-standard.md` | P4/P5 |
| `references-vhs/reporting-templates.md` | P5/P6 |
| `references-vhs/non-qualifying.md` | before any disclosure |
| `references-vhs/operating-contract.md` | always (evidence discipline) |
| `references-vhs/bountyforge-judging.md` | P5 (4-gate finding eval) |
| `references-vhs/bountyforge-cvss.md` | P5 (CVSS 3.1 scoring) |
| `references-vhs/officecli-reporting.md` | P6 (docx/xlsx deliverables) |
| `references-vhs/oidc-session-refresh.md` | P3/P4 (Keycloak/OIDC) |
| `references-vhs/module-web-api-identity.md` | web/API target |
| `references-vhs/module-cloud-ai-supply-chain.md` | cloud/AI/supply-chain target |
| `references-vhs/module-web3-fintech.md` | wallet/signing/contract/bridge/fintech |
| `references-vhs/module-business-logic.md` | MODE:CRITICAL always |
| `references-vhs/module-ai-mcp.md` | MCP/CLI/AI plugin target |
| `references-vhs/module-android-apk.md` | Android APK target |

### FINTECH MODULE (fintech-recon/ — V3.1, load FIRST on mature-fintech targets)

| File | Called at |
|---|---|
| `fintech-recon/SKILL.md` | P0 (mature/unicorn fintech, neobank, crypto-payments target) |
| `fintech-recon/scripts/cfemail_decode.py` | Phase 0 (Cloudflare email deobfuscation) |
| `fintech-recon/scripts/bulk_bounty_program_scan.py` | Phase 0 (security.txt + program-path discovery) |

Adds **Phase -1** (session_search before recon) and **Phase 0** (bounty-program +
payout intel — NOT a gate) ahead of the VHS spine.

### BACKING (references/ — SuperElit V2.2 knowledge brain)

| File | Called at (feed into P3 hunt, then P4 verify) |
|---|---|
| `references/doctrine-soul.md` | P0 (hunting instinct: RULE ZERO/ONE/TWO) |
| `references/P0 Lock.md` … `P8.md` | deep-dive reference (carried over; not the primary spine) |
| `references/bibles/BIBLE-01..36` + `GENERAL-EXPLOIT-BIBLE.md` | P3 per-class hunt |
| `references/webapp-ato-idor-bizlogic-battery.md` | P3 ATO/IDOR/bizlogic |
| `references/webapp-deser-race-privesc-battery.md` | P3 deser/race/privesc |
| `references/webapp-failopen-authz-canonical-config-battery.md` | P3 fail-open/authz/canonical/config |
| `references/webapp-host-confusion-fileupload-battery.md` | P3 host-header/file-upload |
| `references/injection-battery.md` | P3 SQLi/NoSQLi/SSTI/CMDi/CSRF/WS/cache-deception |
| `references/graphql-grpc-battery.md` | P3 GraphQL/gRPC |
| `references/ai-llm-battery.md` | P3 AI/LLM (L-0..L-7) |
| `references/ad-windows-internal-battery.md` | post-P4 RCE → internal AD (W-0..W-9) |
| `references/mobile-apk-exploit-protocol.md` | P3 mobile (chains with references-vhs/module-android-apk.md) |
| `references/web3-defi-advanced-battery.md` | P3 DeFi (flash-loan/oracle/MEV/bridge/ERC-4626) |
| `references/web3-reentrancy-battery.md` | P3 reentrancy (R-0..R-12) |
| `references/web3-signature-replay-battery.md` | P3 sig-replay (S-0..S-11) |
| `references/web3-kyc-limit-battery.md` | P3 KYC/limit (K-0..K-10) |
| `references/web3-manual-review-engine.md` | P3 16-phase hypothesis engine |
| `references/web3-audit-tooling-battery.md` | P4 web3 run-all-tools |
| `references/web3-formal-verification-battery.md` | P4 formal (Halmos/Z3/Certora) |
| `references/web3-acceptance-rate-data.md` | P5 severity/decision tree |
| `references/onchain-contract-verification-battery.md` | P4 on-chain verification |
| `references/pivot-ladder-and-deepen-sweep.md` | blockage + post-report deepen |
| `references/high-value-trap-protocol.md` | structural error MPR |
| `references/auth_wall_breaker.md` | P3 auth-wall W1–W8 |
| `references/pii-business-ato-hunting.md` | P1/P2 focus |
| `references/evidence_capture_protocol.md` | P4/P6 SHA-256 manifest |
| `references/experience.md` | P3→P8 (append-only) |
| `references/case_studies.md` | P3 pattern library |
| `references/toolchain/*.md` | P4 web3 toolchain + disclosure/submission templates |

---

## PHASE ROUTER (VHS spine) + BACKING HOOKS

### P0 — Authorization (auto-pass)
- Read `references-vhs/p0-authorization.md`.
- Gate auto-passes; `new_engagement.py` defaults `authorization_status=confirmed`.
- **Backing hook:** load `doctrine-soul.md` for the hunting instinct. No refusal of a hypothesis worth testing.

### P1 — Scope & Threat Model
- Read `references-vhs/p1-modeling.md` + `taxonomy-rating.md`.
- Write falsifiable invariants (actor/object/action/policy/boundary).
- **Backing hook:** `pii-business-ato-hunting.md` to seed high-value invariant list.

### P1-research — Hacktivity (optional)
- `scripts/research_hacktivity.py` pulls disclosed writeups relevant to target stack.

### P2 — Attack-Surface Mapping
- Read `references-vhs/p2-recon.md`.
- Inventory surfaces with provenance + scope status; deny-first scope guard.
- **Backing hook:** cross-refer priority-1/2 hunting checklist from `taxonomy-rating.md`; load class batteries as surfaces emerge.

### P2-mobile — APK static (optional)
- `scripts/apk_recon.sh` + `references-vhs/module-android-apk.md` + `mobile-apk-exploit-protocol.md`.

### P3 — Systematic Test Design
- Read `references-vhs/p3-test-design.md`.
- Build risk-prioritized test matrix; each `TST-###` links to `HYP-###`.
- **Backing hook (the V2.2 brain does its best work here):** drive 37 bibles + batteries per target class. Every instinct becomes a *hypothesis*, not a finding.

### P4 — Controlled Validation (THE PROOF GATE)
- Read `references-vhs/p4-validation.md` + `evidence-standard.md`.
- baseline → mutation → negative control → reproduce → cleanup → `EV-###` + SHA-256.
- Evidence tiers E0–E4; stop before E4 by default. A scanner match cannot bypass P4.
- **Backing hook:** web3 run-all-tools + formal (Foundry `assertGt` fork PoC, Halmos/Z3/Certora) — "probably safe" is never accepted, PROVEN/REFUTED only.

### P5 — Root Cause, Severity & Chains
- Read `references-vhs/p5-triage.md` + `taxonomy-rating.md` + `bountyforge-judging.md` + `bountyforge-cvss.md`.
- Dedup by root cause; rank by demonstrated impact.
- Chain composite findings: `scripts/kill_chain_vhs.py`.
- **Backing hook:** `web3-acceptance-rate-data.md` decision tree for submit/skip.

### P6 — Report, Disclosure & Retest
- Read `references-vhs/p6-report-retest.md` + `reporting-templates.md`.
- Redact; sign "Dendy RO"; lead with worst-case impact; live re-test before sending.
- `scripts/make_deliverables.sh` for docx/xlsx.

### Deepen Sweep (post-P6)
- `pivot-ladder-and-deepen-sweep.md` + `deepen-sweep-checklist.md`.

---

## CHECKPOINT DISCIPLINE

After every state-changing phase (P2/P4/P5), refresh per-target memory:

```bash
python3 scripts/rollup_memory.py ./engagement --write
```

Resume state from disk, never chat history or global memory.

## VERIFICATION

```bash
python3 scripts/check_tools.py --profile scanner-safe --verify
python3 -m py_compile scripts/*.py
bash -n scripts/vulnhunter-tools.sh
python3 -m unittest discover -s tests -v
```

---

*Prepared by tomzsh (VHS) + Dendy RO (SuperElit V2.2 fusion).*