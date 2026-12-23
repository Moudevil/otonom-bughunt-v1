---
name: pii-business-ato-hunting
description: >-
  Deep-focus playbook for the three money classes: PII/Data Dump (B01), Business Logic Confusion (B04/B35/B33), and Account Takeover (B02/B22/B23). Micro-checklists, endpoint-shape dictionaries, decision trees, and combo chains so NO small angle is skipped.
tags:
  - pii
  - business-logic
  - ato
  - methodology
  - focus
---

# 🎯 PII / BUSINESS-LOGIC / ATO — DEEP-FOCUS HUNTING PLAYBOOK

**Use inside P3.** This is the *how*, per class. Every subsection ends with a **Never-Skip List** (small things that are most often forgotten). All hits: mandatory label + evidence protocol + indexes updated.

---

## 🅰️ PII / DATA DUMP (Bible 01)

### Endpoint shape dictionary (hunt these first)
- Listing/export: `/users`, `/customers`, `/members`, `/kyc*`, `/documents*`, `/files/{id}`, `/download*`, `/export*`, `/report*`, `/admin/*export*`, `/*/list`, `search?q=`.
- Job-based: `/export/jobs`, `/jobs/{id}`, `/exports/{id}/download` (job_id = trap-recoverable — MPR).
- Analytics/observability: `/metrics`, `/actuator/prometheus` (ids + emails), `/logs*`, `.well-known` storage, backup-ish paths: `/backup*`, `/dump*`, `/db*`, `/*.sql`, `/*.csv.zip`.
- Cloud: signed-URL generators that don't bind to object owner → mint other users' docs.
- Mobile-only extras: `/mobile/*/documents`, provider `content://` SQLi, `allowBackup=true` restore.

### Method (ordered)
1. Seed IDs from `map/idor_candidates.txt`, traffic, metrics, exports, mobile. Build id-space notes (uuid v4 vs sequential vs base64 `Type:123`).
2. For each listing endpoint matrix-test: anon / user / other-tenant / admin × (no filter, `limit`, `offset`, `page_size=10000`, `include=docs,kyc`, wildcard search).
3. Export features: request → poll status → download. If 400/417: MPR to learn required fields (`job_id/fields/type`), then complete the cycle.
4. Cloud: use perms from P1.5 → list → count → sample 1–2 files; prove REAL production data (timestamps, volume, patterns) without exfilting volume.
5. Quantify totals (records, unique users, fields, doc types) — numbers go into DISCLOSURE “Data at Risk”.

### Combo chains that win
- Error leak (internal ids) → export job (MPR) → PII dump.
- SSRF → metadata creds → S3 backups (B27) → PII dump.
- anon_auth_diff (auth-only field visible anon on variant route) → dump via variant.

### NEVER-SKIP list (PII)
- [ ] Pagination beyond last page + negative limits + `limit=0` and `limit=10^9`.
- [ ] Sort/filter params (`sort=`, `search=`) = SQLi/NoSQLi oracles (pair with injection-battery I-1/I-2).
- [ ] “Deleted”/archived flags (`include_deleted=true`, `state=all`).
- [ ] Response includes OTHER users' ids (enable horizontal chaining).
- [ ] 404-looking but JSON catch-all (prove it's not SPA fake-404 before counting).
- [ ] Metrics/Prometheus leaks for email/uuid seeds.
- [ ] Old versions (`/v1/` vs `/v2/`), `..;/` normalization, and host variants (staging/prod).

---

## 🅱️ BUSINESS LOGIC CONFUSION (B04 (+33/+35 when flows touch money))

### Flow inventory (from P2.7) — attack each with 6 questions
For every flow F in `map/flows_matrix.md`:
1. **Order:** can steps be skipped/reordered (confirm before quote, approve before verify)?
2. **Actor:** can the flow start as user A and finish as B (invite, approval, co-signer)?
3. **Amounts:** negative/zero/huge, currency switch between quote/confirm, rounding/overflow, discount stacking.
4. **Timing:** race double-submit, replay confirmation, idempotency-key reuse across *different* payloads (B25).
5. **State:** half-completed states reused (draft→paid), id reuse, tombstoned entities accepted.
6. **Limits:** tier/KYC caps enforced client-side or on different service than execution (B30).

### Specific high-yield patterns
- **Quote ≠ Confirm split:** modify amount/currency between quote and confirm; reuse quote id for different cart (B35).
- **Refund asymmetry:** refund after cancel/partial, double refund via race, refund to different instrument.
- **Promo/referral:** self-referral loops, stacking, coupon on free tier, coupon reuse across tenants.
- **Subscription:** downgrade→refund→still premium; trial via repeated emails/cards; seat-count desync.
- **KYC-limit:** action allowed while KYC pending; limit checked at read-time not write-time; limits per-account instead of per-person (multi-account).
- **Approvals:** approve own request (maker == checker), role flips via invitation or org merge.

### Methods
- Baseline the flow with clean data (evidence step 0).
- Single-variable mutations — one thing changed per run; log delta table.
- Race tests with minimal concurrency (single-packet/last-byte sync), markers `test_dendy_p4_*`.
- Cross-service confusion: backend A validates, backend B executes → test trust between them.

### NEVER-SKIP list (business logic)
- [ ] GET-based state changes (Lax CSRF chain), and **idempotency on GET**.
- [ ] Soft-deleted/cancelled objects still payable/refundable.
- [ ] Currency/amount sent CLIENT-side on at least one leg.
- [ ] Feature-flagged “new” endpoints re-implementing old checks wrongly.
- [ ] Webhooks that flip state (replay, out-of-order, unsigned).
- [ ] Admin/support “comp/adjust” functions reachable via BFLA.

---

## 🅲️ ACCOUNT TAKEOVER (B02 (+22/+23))

### Decision tree (run top-down, stop at first ATO)
1. **Self-service edges:** register-verify emailantics (case/unicode dots), change-email without re-verify, phone/email collision across tenants.
2. **Recovery endpoints:** unauth trigger? predictable/reusable token? token bound to user? bound to session/IP? brute-able OTP (≤ safety cap)? token in URL/log/Referer?+.
3. **MFA:** skip via recovery; disable w/o factor; fallback channels weaker; race verify/resend; reuse code across users (B22).
4. **Session:** JWT miss-`exp`/`aud`/`iss`; alg confusion; cookie scope too broad; logout doesn’t revoke; refresh-token replay; cross-env signing keys.
5. **OAuth/SSO:** redirect_uri mismatches (`*.`, path append, backslash), state/nonce reuse, account auto-link by email, SAML wrapping/comment tricks (B12/B24).
6. **Stored-XSS→session theft** in admin/support viewers (B21 chain), postMessage sinks in widgets/onramp.
7. **Web3 login:** SIWE nonce reuse, missing domain/chain binding, replay across envs (B28/B29).

### Proof standard (ATO)
- Show: attacker unauth context → exploit request/response → authenticated state as victim (own test account) → sensitive action performed (e.g., read profile that contains PII).
- Capture all three RAW steps (+ manifest); screens of before/after in account UI.

### NEVER-SKIP list (ATO)
- [ ] Change-email/phone flows with **old contact not notified** or **no password required**.
- [ ] Login enumeration via errorId clustering (batch 30+), then targeted reset on valid accounts.
- [ ] OTP endpoints with **no rate limit via concurrency**, and code reuse after failed login.
- [ ] Tokens accepted cross-origin/widget hosts (CORS `Allow-Credentials` mistake).
- [ ] **Logout ≠ revoke** on mobile vs web tokens.
- [ ] Staging reset tokens valid on prod, and vice versa.

---

## 🔗 Mandatory triangulation before closing P3
- Every B01 hit answers: can this become B02 (creds/session seeds) or B04 (state manipulation) — and vice versa. Write the chain question + answer into `state/critical_thinking_log.md` and link chains in `chain/`.
- If one of the three classes is empty: re-run its NEVER-SKIP list with traffic diffs (`map/anon_auth_diff.txt`) before declaring NA.

> **Mantra:** PII pays when counted, logic pays when chained, ATO pays when proven with state — never leave a class on “seems clean” without the checklist.
