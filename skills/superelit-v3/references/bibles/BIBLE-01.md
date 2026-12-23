---
name: bible-01-dump-database-pii-extreme-sensitive-data-exposure
description: >-
  Bible 01: Dump Database / PII / Extreme Sensitive Data Exposure. Full recon asset consumption list, attack methodology, invalid-format trap protocol, evidence rules, chain paths, and gate checklist.
tags:
  - bible
  - methodology
  - exploit
  - cluster-a
---

# 📕 BIBLE 01 — Dump Database / PII / Extreme Sensitive Data Exposure (Cluster A)

> Mandatory label format: `[Root cause] allows [attacker position] to perform [exact capability], resulting in [business impact].`

## 0) GATE (do not skip)
- Final status must be one of: **HIT** (finding + label + evidence) / **NOT APPLICABLE** (technical reason) / **BLOCKED** (only after AUTH-WALL battery + pivot rungs logged in `recon/wall_log.md`).
- Any structural error (400/415/417/422 incl. "INVALID FORMAT", "MISSING TOKEN", schema/type errors): **run MPR** from `references/high-value-trap-protocol.md`; record in `state/trap_index.json` and `state/trap_log.md`.
- Obey `state/safety_limits.md` (RPS cap, no DoS, data minimization default, markers `test_dendy_p4_*`, stop conditions).

## 1) Where this target maps
- Cluster **A** in P3. Findings flow: P4 timebox -> P5 chains -> P6 live re-verify -> P7 7Q triage -> P8 report.

## 2) Recon assets to consume FIRST
  - `map/pii_touchpoints.txt`
  - `map/idor_candidates.txt`
  - `recon/cloud_assets.txt`
  - `recon/cloud_perms.txt`
  - `recon/secrets_curated.txt`
  - `map/3rdparty_integrations.txt`
  - `recon/metrics_*.txt`
- Also check `state/recon_index.json` and `references/experience.md` for matching patterns (pattern-library pass).

## 3) Attack methodology (ordered)
1. Enumerate export/list/download endpoints; test unauth listing, pagination abuse (offset/limit), filter/sort misuse, export-all features.
2. Buckets/Firebase/Supabase: test list->read->write; identify REAL production data; count files + unique users; sample 1-2 docs only as proof.
3. DB via leaked creds/SSRF->IAM: list databases/tables; count rows in core tables (users, accounts, transactions, kyc_*).
4. Quantify: #records, PII fields, unique users, production-real indicators. Capture raw sample in evidence (never full dump).

## 4) Evidence requirements (P4.6 + P6)
- Capture **raw request+response at FIRST success** -> `evidence/F-01-XX/stepN_<action>_RAW.txt` -> update `evidence/SHA256_MANIFEST.json`.
- UTC timestamp + full headers/bodies; uncensored internally, redact only customer copies.
- Quantify impact (records/users/funds/documents). 1-2 samples plus exact counts.

## 5) Trap protocol (invalid-format / schema recovery)
- 400/415/417/422 with 'job_id','fields','type','invalid format' often hides an export/schema API. Run MPR: recover schema -> turn 400 into valid request -> re-run dump battery.

## 6) Chain & escalation path
- PII -> creds -> ATO (02) -> admin (17) -> more data; SSRF+IAM (27) -> full backup.
- Write end-to-end chains into `chain/CHAIN-01.md` when applicable (link every evidence ptr).

## 7) State & reporting (anti-drift)
- Append row to `state/findings_index.json` (id, severity, status, ptr, sha256, label).
- Update `state/bible_progress.json` -> key "01": HIT / NA / BLOCKED + evidence ptr + notes.
- Final severity only after P6 live verification + P7 7Q table.

## 8) Checklist (must tick before leaving this Bible)
- [ ] All listed recon assets reviewed (or reason logged).
- [ ] Trap/invalid-format endpoints MPR'd (or logged with next hypothesis).
- [ ] At least one exploit path attempted with raw evidence (or technical blockers documented).
- [ ] Chaining question answered in `state/critical_thinking_log.md`.
- [ ] Indexes updated (`findings_index.json`, `bible_progress.json`).
