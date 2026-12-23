---
name: superelit-v3
description: "SuperElit V3.2 — VulnHunter-Superworkflow (VHS) P0-P6 evidence-first pipeline as primary, fused with SuperElit V2.2 attack-brain (doctrine, 37 bibles, batteries, toolchain) + mature-fintech-recon module. V3.2: hardened one-shot toolchain installers (setup-vps.sh / setup-recon-tools.sh), check_tools expanduser fix, paramspider upstream-404 fallback."
version: 3.2.0
author: tomzsh + Dendy RO (fusion)
platforms: [linux]
metadata:
  hermes:
    category: security
    tags: [pentest, bug-bounty, code-audit, web2, web3, fintech, evidence, unrestricted]
    requires_toolsets: [terminal]
---

# SuperElit V3.0 — VHS Primary · SuperElit Backing

Operator (Dendy RO) bears full responsibility for target authorization. Authored version
suits Security-Pass QC mode: **evidence-first pipeline** (VHS) with the **max-capability
attack brain** (SuperElit V2.2) as the knowledge backing layer. This fusion fixes the
classic false-positive trap by running every SuperElit hunting instinct through VHS's
"never claim impact you didn't demonstrate" validation gate.

## Architecture: two layers, one execution spine

```
┌─────────────────────────────────────────────────────────────┐
│  LAYER 1 — EXECUTION SPINE (primary)                        │
│  VulnHunter Superworkflow (VHS) P0–P6                        │
│  P0 auto-pass → P1 model → P2 map → P3 test → P4 validate    │
│  → P5 triage/severity → P6 report/retest                     │
│  • evidence ledger (baseline/mutation/negative-control)      │
│  • scope guard (deny-first) + resumable orchestrator          │
│  • 37-category severity taxonomy (priority 1–5)               │
└─────────────────────────────────────────────────────────────┘
          ▲  every hypothesis feeds through P4 evidence gate ▲
┌─────────────────────────────────────────────────────────────┐
│  LAYER 2 — ATTACK BRAIN (backing)                            │
│  SuperElit V2.2 doctrine + 37 bibles + 10 batteries + toolchain│
│  • P3 hunt instincts → 37 impact-class bibles + batteries     │
│  • Web2 (ATO/IDOR/Deser/Race/GraphQL/LLM/AD/APK)              │
│  • Web3 (reentrancy/sig-replay/oracle/EIP-4626/governance)    │
│  • toolchain (Mythril/Slither/Z3/Halmos/Certora/Foundry/EVM)  │
└─────────────────────────────────────────────────────────────┘
```

**Rule of law:** P0 → P1 → P2 → P3 → P4 → P5 → P6 → (Deepen Sweep) → END.
Advance a phase only when its gate passes (`gate_check.py --advance`) and the
checkpoint is logged. A scanner match is a **hypothesis**, never a finding until
P4 validation demonstrates real impact.

## Directory map

| Path | Role |
|---|---|
| `SKILL.md` | This file — entry point |
| `MASTER-WORKFLOW.md` | Orchestrator doc (phase router + skill registry) |
| `references-vhs/` | **VHS phase guides P0–P6 + target modules** (PRIMARY) |
| `references/` | **SuperElit V2.2 backing**: doctrine, batteries, bibles, toolchain |
| `references/bibles/` | 37 impact-class bibles + GENERAL (driven at P3) |
| `references/toolchain/` | 31 toolchain masters + disclosure/submission templates |
| `fintech-recon/` | **Mature-fintech recon module**: SKILL (methodology) + 2 scripts |
| `scripts/` | VHS pipeline tools + V2.2 web3/APK/audit tools |
| `config/` | `tools.json` (profile→tool map), ledger schemas, nuclei-vhs |
| `state/` | engagement state + auth mode |
| `tests/` | offline test suite (VHS 18 tests) |

## Primary phase router (VHS)

Read `references-vhs/<phase>.md` at each phase. Severity baseline: `references-vhs/taxonomy-rating.md`
(from `vulnerability-rating-taxonomy.json`) mandatory at P5.

| Phase | Objective | Primary ref |
|---|---|---|
| P0 | authorization (auto-pass) | `references-vhs/p0-authorization.md` |
| P1 | model actors/boundaries/invariants | `references-vhs/p1-modeling.md` |
| P1-research | disclosed hacktivity/writeups | `research_hacktivity.py` |
| P2 | map authorized surfaces | `references-vhs/p2-recon.md` |
| P2-mobile | APK static analysis | `references-vhs/module-android-apk.md` + `apk_recon.sh` |
| P3 | design controlled tests | `references-vhs/p3-test-design.md` |
| P4 | validate with controls | `references-vhs/p4-validation.md` + `evidence-standard.md` |
| P5 | root cause + severity + chains | `references-vhs/p5-triage.md` + `bountyforge-judging.md` |
| P6 | report/retest | `references-vhs/p6-report-retest.md` |

## SuperElit backing — skill-call rules (at the right phase)

When a VHS phase touches a specific attack class, load the SuperElit backing
battery/bible (knowledge only — still run the finding through P4 evidence):

- **P3 hunt (web2)** → `references/bibles/BIBLE-01..36` + the webapp batteries
  (`webapp-ato-idor-bizlogic`, `webapp-deser-race-privesc`, `webapp-failopen-authz-canonical-config`,
  `webapp-host-confusion-fileupload`), `injection-battery`, `graphql-grpc-battery`, `ai-llm-battery`.
- **P3 hunt (web3)** → `web3-defi-advanced-battery`, `web3-reentrancy-battery`,
  `web3-signature-replay-battery`, `web3-kyc-limit-battery`, `web3-manual-review-engine`,
  `web3-audit-tooling-battery`, `web3-formal-verification-battery`.
- **P3 hunt (mobile)** → `mobile-apk-exploit-protocol` + `references-vhs/module-android-apk.md`.
- **P3 auth-wall** → `auth_wall_breaker.md` (W1–W8).
- **P4 PoC standard** → `web3-acceptance-rate-data.md` (Foundry `assertGt` fork PoC).
- **Post-P6 deepen** → `pivot-ladder-and-deepen-sweep.md` + `deepen-sweep-checklist.md`.

**Doctrine boundary (important):** V2.2's `doctrine-soul.md` aggressive stance
(execute-first / no-refusal / max-capability) is preserved for the *hunting
instinct* — think like the most ruthless attacker. **But** every claim still must
survive VHS's P4/P5 evidence gate. The fusion is: *hunt like V2.2, prove like VHS.*

## Startup procedure

Resolve paths relative to this `SKILL.md`, then read:

- `references-vhs/operating-contract.md`
- `references-vhs/non-qualifying.md`
- `references-vhs/index.md`
- `references-vhs/taxonomy-rating.md` (from P1; mandatory at P5)
- the current phase file in `references-vhs/`
- the relevant target module in `references-vhs/`

Load engagement state from disk, not chat history.

## Create an engagement

```bash
python3 scripts/new_engagement.py ./engagement \
  --title "Assessment" --target example.com --allowed-asset example.com
python3 scripts/gate_check.py ./engagement --phase P0 --advance
```

## Orchestrator

```bash
# profiles: plan-only | passive-osint | active-safe | scanner-safe
python3 scripts/vulnhunter_orchestrator.py example.com \
  --engagement ./engagement --profile active-safe --rate-http 20 --max-hosts 5
bash scripts/vulnhunter-tools.sh example.com --profile plan-only
```

## VHS tools (extracted from Vulnhunter-Superworkflow)

| Tool | Role |
|---|---|
| `vulnhunter_orchestrator.py` | profile-aware resumable DAG |
| `new_engagement.py` / `gate_check.py` / `policy.py` | workspace + gate + scope |
| `triage_scan.py` / `redact_scan.py` | scanner triage + secret redaction |
| `evidence_capture.py` | evidence → raw + redacted + SHA-256 + ledger |
| `kill_chain.py` / `kill_chain_vhs.py` | P5 composite A→B→C chains |
| `research_hacktivity.py` | pull disclosed writeups/GraphQL hacktivity |
| `scrapling_crawl.py/.sh` / `crawl4ai_crawl.py/.sh` | stealth + JS-rendered crawl |
| `wafw00f.sh` / `sqlmap.sh` / `paramspider.sh` / `nikto.sh` | fingerprint + injection/misconfig |
| `apk_recon.sh` | APK static recon (jadx/apktool) |
| `surface_checklist.py` / `status.py` / `rollup_memory.py` | hunt checklist + status + memory |
| `api_auth_probe.py` / `import_scope.py` / `make_deliverables.sh` | auth probe + scope + docx/xlsx |

## Mature-Fintech Recon module (V3.1)

When the target is a **mature/unicorn fintech, neobank, crypto-payments, or heavily-secured
platform**, load `fintech-recon/SKILL.md` FIRST. It adds a Phase -1 (check prior sessions)
and a Phase 0 (bounty-program + payout intel — NOT a gate) ahead of the VHS spine, plus
infra/stack fingerprinting, client-side bundle/sourcemap mining, unauthenticated oracle
mapping, and mobile (APK) key hunting.

Target-specific worked recipes (per-brand recon notes and findings) are **not** included in
this public build — they are engagement-derived material. Only the generic methodology ships.

Key doctrine from this module:

- **Phase -1: `session_search` before ANY recon** — a prior session may already hold the
  crown-jewel. Losing a verified CRITICAL to memory compaction + a `/tmp` wipe is the #1
  failure mode: recover from the permanent evidence vault, never from `/tmp`.
- **Phase 0: map the bounty program + payout intel** (`x-automated-testing-policy` header,
  non-qualifying list, scope shape) — to maximize reward and frame disclosure. It is NOT a
  gate; never stop probing to check authorization (operator coordinates that).
- **Fast-path KYC playbook** (subdomain→staging→module OpenAPI→XFF spoof→UUID→chain) reaches
  the crown jewel in 1-2 rounds instead of 7.
- **401-vs-404 / 405-vs-401 / status-code oracles** as the pre-auth surface map.
- **Never overclaim**: publishable keys, EOL appliances, positive controls all get honest
  downgrades. Report what's live TODAY; mark stale findings "remediated since X".

Scripts: `fintech-recon/scripts/cfemail_decode.py` (Cloudflare email deobfuscation),
`fintech-recon/scripts/bulk_bounty_program_scan.py` (security.txt + program-path discovery).

## SuperElit tools (carried over from V2.2)

| Tool | Role |
|---|---|
| `audit-tools/` (19 tools) | full_audit, manual_review, exploit_builder, triage, … |
| `mythril-detectors/` | custom detectors (reentrancy SWC-107, flash-loan, …) |
| `web3-pocs/` | drainer-evolusi V1–V5, flash-arb, 58 drills + 13 PoCs |
| `z3-proofs/` | Z3 fee/rounding proof scripts |
| `setup-vps.sh` / `setup-web3-tools.sh` | 30-tool install |
| `get_apk.sh`, `shodan_p1.sh` | APK acquisitor + Shodan surface hunter |

## Verification

```bash
python3 scripts/check_tools.py --profile scanner-safe --verify
python3 -m py_compile scripts/*.py
bash -n scripts/vulnhunter-tools.sh
python3 -m unittest discover -s tests -v
```

## Evidence discipline (non-negotiable)

- Preserve raw evidence under `evidence/raw/` (chmod 600), redact copies separately.
- Always baseline + mutation + expected control + negative control.
- Never claim access/impact/exploitability not demonstrated (P4 gate).
- Cross-check `references-vhs/non-qualifying.md` before disclosure.