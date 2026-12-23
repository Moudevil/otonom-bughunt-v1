---
name: bible-27-over-permissive-iam-confused-deputy
description: >-
  Bible 27: Over-Permissive IAM / Confused Deputy. Full recon asset consumption list, attack methodology, invalid-format trap protocol, evidence rules, chain paths, and gate checklist.
tags:
  - bible
  - methodology
  - exploit
  - cluster-a
---

# 📕 BIBLE 27 — Over-Permissive IAM / Confused Deputy (Cluster A)

> Mandatory label format: `[Root cause] allows [attacker position] to perform [exact capability], resulting in [business impact].`

## 0) GATE (do not skip)
- Final status must be one of: **HIT** (finding + label + evidence) / **NOT APPLICABLE** (technical reason) / **BLOCKED** (only after AUTH-WALL battery + pivot rungs logged in `recon/wall_log.md`).
- Any structural error (400/415/417/422 incl. "INVALID FORMAT", "MISSING TOKEN", schema/type errors): **run MPR** from `references/high-value-trap-protocol.md`; record in `state/trap_index.json` and `state/trap_log.md`.
- Obey `state/safety_limits.md` (RPS cap, no DoS, data minimization default, markers `test_dendy_p4_*`, stop conditions).

## 1) Where this target maps
- Cluster **A** in P3. Findings flow: P4 timebox -> P5 chains -> P6 live re-verify -> P7 7Q triage -> P8 report.

## 2) Recon assets to consume FIRST
  - `recon/cloud_assets.txt`
  - `instance metadata via SSRF`
  - `IAM role hints in code/logs`
- Also check `state/recon_index.json` and `references/experience.md` for matching patterns (pattern-library pass).

## 3) Attack methodology (ordered)
1. With any cloud credential: list roles/policies/permissions; find confused-deputy paths (service acts on attacker's behalf).
2. Demonstrate blast radius: backups, KYC buckets, logs, queues - with counts, never full exfil.

## 4) Evidence requirements (P4.6 + P6)
- Capture **raw request+response at FIRST success** -> `evidence/F-27-XX/stepN_<action>_RAW.txt` -> update `evidence/SHA256_MANIFEST.json`.
- UTC timestamp + full headers/bodies; uncensored internally, redact only customer copies.
- Quantify impact (records/users/funds/documents). 1-2 samples plus exact counts.

## 5) Trap protocol (invalid-format / schema recovery)
- 400 'invalid role arn' -> enumerate ARN patterns from error text, JS, log lines; brute permutations within safety cap.

## 6) Chain & escalation path
- 27 -> SSRF pivot (09) -> full backup (01) -> synthesis (P5).
- Write end-to-end chains into `chain/CHAIN-27.md` when applicable (link every evidence ptr).

## 7) State & reporting (anti-drift)
- Append row to `state/findings_index.json` (id, severity, status, ptr, sha256, label).
- Update `state/bible_progress.json` -> key "27": HIT / NA / BLOCKED + evidence ptr + notes.
- Final severity only after P6 live verification + P7 7Q table.

## 8) Checklist (must tick before leaving this Bible)
- [ ] All listed recon assets reviewed (or reason logged).
- [ ] Trap/invalid-format endpoints MPR'd (or logged with next hypothesis).
- [ ] At least one exploit path attempted with raw evidence (or technical blockers documented).
- [ ] Chaining question answered in `state/critical_thinking_log.md`.
- [ ] Indexes updated (`findings_index.json`, `bible_progress.json`).
