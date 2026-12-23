---
name: bible-07-rce-remote-code-execution
description: >-
  Bible 07: RCE (Remote Code Execution). Full recon asset consumption list, attack methodology, invalid-format trap protocol, evidence rules, chain paths, and gate checklist.
tags:
  - bible
  - methodology
  - exploit
  - cluster-c
---

# 📕 BIBLE 07 — RCE (Remote Code Execution) (Cluster C)

> Mandatory label format: `[Root cause] allows [attacker position] to perform [exact capability], resulting in [business impact].`

## 0) GATE (do not skip)
- Final status must be one of: **HIT** (finding + label + evidence) / **NOT APPLICABLE** (technical reason) / **BLOCKED** (only after AUTH-WALL battery + pivot rungs logged in `recon/wall_log.md`).
- Any structural error (400/415/417/422 incl. "INVALID FORMAT", "MISSING TOKEN", schema/type errors): **run MPR** from `references/high-value-trap-protocol.md`; record in `state/trap_index.json` and `state/trap_log.md`.
- Obey `state/safety_limits.md` (RPS cap, no DoS, data minimization default, markers `test_dendy_p4_*`, stop conditions).

## 1) Where this target maps
- Cluster **C** in P3. Findings flow: P4 timebox -> P5 chains -> P6 live re-verify -> P7 7Q triage -> P8 report.

## 2) Recon assets to consume FIRST
  - `map/endpoints_full.txt (uploads, parsers, admin)`
  - `map/framework_notes.md`
  - `leaked source`
- Also check `state/recon_index.json` and `references/experience.md` for matching patterns (pattern-library pass).

## 3) Attack methodology (ordered)
1. Command injection in params/templates; file upload polyglot -> exec; deserialization -> exec; SSTI -> exec.
2. Prove minimal: whoami/id/hostname + one file read (/etc/passwd or app config). Escalate only within scope.

## 4) Evidence requirements (P4.6 + P6)
- Capture **raw request+response at FIRST success** -> `evidence/F-07-XX/stepN_<action>_RAW.txt` -> update `evidence/SHA256_MANIFEST.json`.
- UTC timestamp + full headers/bodies; uncensored internally, redact only customer copies.
- Quantify impact (records/users/funds/documents). 1-2 samples plus exact counts.

## 5) Trap protocol (invalid-format / schema recovery)
- 400 'invalid format' in upload/parser endpoints -> recover expected delimiter/CT via MPR (matrix: json/form/multipart/xml) -> then inject.

## 6) Chain & escalation path
- RCE -> IAM (27) -> full DB (01) -> company-ending synthesis (P5).
- Write end-to-end chains into `chain/CHAIN-07.md` when applicable (link every evidence ptr).

## 7) State & reporting (anti-drift)
- Append row to `state/findings_index.json` (id, severity, status, ptr, sha256, label).
- Update `state/bible_progress.json` -> key "07": HIT / NA / BLOCKED + evidence ptr + notes.
- Final severity only after P6 live verification + P7 7Q table.

## 8) Checklist (must tick before leaving this Bible)
- [ ] All listed recon assets reviewed (or reason logged).
- [ ] Trap/invalid-format endpoints MPR'd (or logged with next hypothesis).
- [ ] At least one exploit path attempted with raw evidence (or technical blockers documented).
- [ ] Chaining question answered in `state/critical_thinking_log.md`.
- [ ] Indexes updated (`findings_index.json`, `bible_progress.json`).
