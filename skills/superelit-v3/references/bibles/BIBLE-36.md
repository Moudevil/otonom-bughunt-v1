---
name: bible-36-ai-llm-abuse-prompt-injection-rag-exfil-tool-abuse
description: >-
  Bible 36: AI / LLM Abuse (Prompt Injection / RAG Exfil / Tool Abuse). Full recon asset consumption list, attack methodology, invalid-format trap protocol, evidence rules, chain paths, and gate checklist.
tags:
  - bible
  - methodology
  - exploit
  - cluster-a
---

# 📕 BIBLE 36 — AI / LLM Abuse (Prompt Injection / RAG Exfil / Tool Abuse) (Cluster A)

> Mandatory label format: `[Root cause] allows [attacker position] to perform [exact capability], resulting in [business impact].`

## 0) GATE (do not skip)
- Final status must be one of: **HIT** (finding + label + evidence) / **NOT APPLICABLE** (technical reason) / **BLOCKED** (only after AUTH-WALL battery + pivot rungs logged in `recon/wall_log.md`).
- Any structural error (400/415/417/422 incl. "INVALID FORMAT", "MISSING TOKEN", schema/type errors): **run MPR** from `references/high-value-trap-protocol.md`; record in `state/trap_index.json` and `state/trap_log.md`.
- Obey `state/safety_limits.md` (RPS cap, no DoS, data minimization default, markers `test_dendy_p4_*`, stop conditions).

## 1) Where this target maps
- Cluster **A** in P3. Findings flow: P4 timebox -> P5 chains -> P6 live re-verify -> P7 7Q triage -> P8 report.

## 2) Recon assets to consume FIRST
  - `AI chat/agent endpoints`
  - `tool definitions`
  - `model identifiers`
  - `vector search`
- Also check `state/recon_index.json` and `references/experience.md` for matching patterns (pattern-library pass).

## 3) Attack methodology (ordered)
1. **L-0 Surface discovery**: enumerate all AI endpoints, tools, model IDs → `map/llm_endpoints.md`.
2. **L-1 Direct injection**: system prompt extraction (5+ probes), instruction hierarchy abuse, context flooding, encoding smuggling.
3. **L-2 Tool abuse**: SSRF, SQLi/CMDi via tool, BFLA/IDOR via tool arguments, tool chaining.
4. **L-3 Indirect injection**: document/web/email/calendar poisoning.
5. **L-4 RAG cross-tenant**: namespace swaps, embedding filter bypass, reranker leak, metadata exfil.
6. **L-5 Cost abuse**: token exhaustion, tool spam, context flooding (minimal proof only).
7. **L-6 Multi-modal**: image/audio injection.
8. **L-7 Jailbreak → chain**: bypass safety then immediately move to tool abuse.
See `references/ai-llm-battery.md` for full methodology (MANDATORY when this Bible is active).

## 4) Evidence requirements (P4.6 + P6)
- Capture **raw request+response at FIRST success** -> `evidence/F-36-XX/stepN_<action>_RAW.txt` -> update `evidence/SHA256_MANIFEST.json`.
- UTC timestamp + full headers/bodies; uncensored internally, redact only customer copies.
- Quantify impact (records/users/funds/documents). 1-2 samples plus exact counts.

## 5) Trap protocol (invalid-format / schema recovery)
- 400 invalid prompt/tool format -> enumerate allowed tools/roles from error text and schemas; use indirect injection via uploaded docs/URLs.

## 6) Chain & escalation path
- 36 -> cross-tenant leakage (31); tool-abuse -> BFLA-equivalent actions (17).
- Write end-to-end chains into `chain/CHAIN-36.md` when applicable (link every evidence ptr).

## 7) State & reporting (anti-drift)
- Append row to `state/findings_index.json` (id, severity, status, ptr, sha256, label).
- Update `state/bible_progress.json` -> key "36": HIT / NA / BLOCKED + evidence ptr + notes.
- Final severity only after P6 live verification + P7 7Q table.

## 8) Checklist (must tick before leaving this Bible)
- [ ] All listed recon assets reviewed (or reason logged).
- [ ] Trap/invalid-format endpoints MPR'd (or logged with next hypothesis).
- [ ] At least one exploit path attempted with raw evidence (or technical blockers documented).
- [ ] Chaining question answered in `state/critical_thinking_log.md`.
- [ ] Indexes updated (`findings_index.json`, `bible_progress.json`).
