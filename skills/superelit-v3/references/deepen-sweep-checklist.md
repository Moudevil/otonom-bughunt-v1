---
name: deepen-sweep-checklist
description: Checklist companion for the DEEPEN SWEEP (D0–D16). Second-pass coverage proof — tick every item, record verdicts even when zero new bugs.
tags: [deepen, methodology, checklist]
---

# 🔁 DEEPEN SWEEP CHECKLIST (post-report second pass)

Run only after main report (P8) or when user says "deeper". Goal: **missed surfaces**, not re-attack. Record per-item verdict in `chain/DEEPEN_SWEEP.md` — even "clean" verdicts count (D16).

| # | Item | Verdict fields |
|---|---|---|
| D0 | Re-read scope/VDP/docs — any explicitly-listed surface untouched? | surface, action taken |
| D1 | SPA lazy-chunks: all route-level JS chunks downloaded + grepped for endpoints? | chunks, new endpoints |
| D2 | Serverless 404 fingerprints: JSON-404 routers fuzzed for live functions? | hosts, functions found |
| D3 | LLM endpoints mini-red-team (extraction, prefill, off-topic, model ids; stop on 429)? | verdict per endpoint |
| D4 | Aux-service template reuse (fields from old products/reward/KYC leftovers)? | fields, surfaces |
| D5 | Unverified bytecode → selector mining → 4byte families (Web3)? | selectors, functions |
| D6 | Protocol-specific invariants (ERC-4626 decimals, donation, totalAssets under error)? | result |
| D7 | Anti-compaction: re-read sources fresh, contradictions with old summaries resolved? | conflicts fixed |
| D8 | Endpoint migrations: old vulns retested on new paths; old hosts' DNS/misconfigs? | retests |
| D9 | Backoffice JS chunks analyzed separately (treasury/payments/compliance APIs)? | new APIs |
| D10 | `dig TXT` stack fingerprinting (LLM providers, Mongo, KYC vendors, CRM)? | vendors found |
| D11 | CT-log infra mining (Jenkins, Sonar, GraphQL consoles, SOC panels)? | hosts, reachability |
| D12 | Framework deepen patterns (Spring internal routes, Next.js SPA fake-404 validation)? | findings |
| D13 | Public env/config endpoints (`/api/public-env-vars`, `/config.json`, `/env.json`) all envs? | leaks |
| D14 | OAuth-gated vault/agent integrations: full OAuth 2.1 chain, DCR, redirect_uri strictness? | verdict |
| D15 | `-dev`/`-staging`-named hosts that are actually production, weaker controls? | hosts |
| D16 | Sweep REPORTED: surfaces mapped, per-area verdicts, coverage statement — even with 0 new bugs? | report path |

Gate: sweep is DONE only when every row has a verdict + evidence pointer (or "not applicable — reason").
