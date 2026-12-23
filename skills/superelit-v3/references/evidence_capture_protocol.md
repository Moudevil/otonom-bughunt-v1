---
name: evidence-capture-protocol
description: >-
  Mandatory evidence standard: RAW capture at moment of success, UTC timestamped, full headers/bodies, SHA256 manifest, layout, and internal-vs-customer redaction rules. No evidence = non-reportable.
tags:
  - evidence
  - sha256
  - methodology
  - p4
  - p6
---

# 📸 EVIDENCE CAPTURE PROTOCOL (MANDATORY)

**Law:** A finding without raw evidence is **non-reportable** until re-tested and captured correctly. Redaction is for customer copies only — internal evidence stays uncensored and untruncated.

**LEGAL AUTHORITY GATE (v2.0):** Evidence-collection ceilings below are governed by `state/engagement_auth.json`.
- If `mode: redteam_full_authority` + signed ROE exists → you may raise sampling limits as high as the contract permits (this file is the ceiling floor, not the holy-wall) — record what the contract allows in each finding.
- If no auth file → use the conservative defaults below (they already produce report-winning evidence).
- Always prefer **counting + mapping** over **bulk storing** of real data (see §6 quantification). Volume of PROOF ≠ volume of data stored.

---

## 1. Capture rules (at exploit time, not later)
- Capture **at the moment of first success** (not clean replay):
  - full request: method, URL, headers, body
  - full response: status, headers, body (NO `head -c` truncation)
- Every file starts with two lines:
  ```
  # UTC: 2026-08-07T12:34:56Z
  # Note: <one line: what this step proves>
  ```
- Include “before” and “after” state for state-changing findings (role/balance/data visibility).

## 2. Directory layout
```
evidence/
  F-<bible>-<nn>_<short_name>/           # e.g., F-01-02_kyc_bucket_dump
    step1_<action>_RAW.txt
    step2_<action>_RAW.txt
    ...
    screenshots/ (optional)
  traps/<endpoint-slug>_step1_RAW.txt
  mobile/                                # from APK protocol
  SHA256_MANIFEST.json
```
File naming: `stepN_<action>_RAW.txt` — action verbs like `otp_trigger`, `otp_verify`, `export_job_status`, `rows_dumped`.

## 3. Manifest (integrity)
- Maintain `evidence/SHA256_MANIFEST.json`:
  ```json
  {"evidence/F-01-02/step1_bucket_list_RAW.txt": "9f2c…", "evidence/F-01-02/step2_docs_RAW.txt": "4aa1…"}
  ```
- Update on EVERY new file. One-liner:
  ```bash
  cd evidence && find . -type f ! -name SHA256_MANIFEST.json -print0 \
    | xargs -0 sha256sum | jq -Rn '[inputs|split("  ")|{(.[1]|sub("^\\./";"")): .[0]}]|add' > SHA256_MANIFEST.json
  ```
- P6 verifies hashes before report; P8 ships manifest in repo.

## 4. Redaction policy + sampling ceilings (huge-evidence, judge-proof)
- **Internal:** uncensored bodies, full tokens, full PII samples. Sampling ceiling depends on `state/engagement_auth.json`:
  - **default (no auth):** 1–2 sample rows per category (conservative but report-winning).
  - **redteam_full_authority:** raise as high as the contract allows (`max_sample_rows` in auth file; e.g., 100+ rows, multiple categories). Record the clause number per finding.
- **Customer-facing:** masks (`j***@example.com`, token prefixes + lengths), SAME evidence order/steps — never change the actual evidence, only the copy.
- Never edit RAW files after hashing; produce redacted COPIES under `findings/<id>/redacted/`.
- **RULE: volume of stored data ≠ volume of proof.** For a huge-impact report you still want to store mostly:
  - full raw request/response (the capability proof),
  - **counts/computations** (total accessible records per endpoint),
  - **mapping** (how to reach N more records — pagination/offset/ID-range),
  - a bounded sample (N rows per the ceiling above).
  This yields a *massive, un-dismissable* impact claim without parking hundreds of thousands of strangers' PII on your disk and inheriting liability for it.

## 5. Minimum evidence per class
| Class | Must include |
|---|---|
| PII dump (B01) | listing proof + sample row(s) + count/computation of totals |
| ATO (B02) | pre-auth state + exploit request/response + authenticated state |
| Business logic (B04/B35) | flow baseline + abused request + ledger/state delta |
| IDOR/BFLA (B03/B17) | A-context object + B-context access proof, same role |
| RCE/SSRF/IAM (B07/B09/B27) | command output marker + pivot step evidence |
| Web3 (B05/B28/B29) | tx hash(es), pre/post balances, event logs |

## 6. Receipt block (paste into every finding file)
```
evidence_paths: [evidence/F-XX/step1_..., evidence/F-XX/step2_...]
evidence_sha256_manifest: updated? yes/no
captured_at_utc: <ts>
environment: prod|staging|fork
reproducible_since_utc: verified in P6 on <ts>
```

> **Mantra:** Display lies, disk doesn't. Hash it, store it, ship it.
