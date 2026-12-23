# 🎯 WEBAPP ATO · IDOR · BUSINESS-LOGIC DEEP BATTERY
# A-0..A-14 — the 3 classes where SuperElit must be unbeatable
# Deepened from SuperAgent v7 track record + SuperElit core — ATO, IDOR, business-logic

---

## WHY THIS FILE
ATO, IDOR, and business-logic are the top-3 webapp money bugs (account takeover = highest payout; IDOR = most common; biz-logic = hardest to auto-find). SuperElit must OWN all three with real-impact PoCs.

---

## A-0 — THE ATO KILL-CHAIN (Account Takeover)
ATO = any path from attacker to a victim's account. Hunt ALL entry points:
1. **Credential-based:** password reset, password change, credential stuffing, default creds.
2. **Session-based:** session fixation, session hijack (XSS→cookie), JWT theft.
3. **Token-based:** reset token, OTP, magic link, remember-me token.
4. **Logic-based:** email change without re-auth, phone change, OAuth account-linking.
5. **Privilege-based:** IDOR to reset another user, mass-assignment to flip email/role.

**The ATO matrix (test each):**
| Vector | Test |
|---|---|
| Password reset token | Predictable? Reusable? Leaked in URL/response? Not invalidated after use? |
| OTP | Brute-forceable? Rate-limited? Returned in response? Shared across accounts? |
| Email change | Requires current password? Old email notified? Reversible? |
| Phone change | Requires OTP to old phone? |
| Session | Fixation (accept attacker-set session)? Not rotated on login? |
| JWT | Algorithm confusion? No expiry? Weak secret? |
| OAuth linking | Add attacker email to victim account without re-auth? |
| Mass assignment | Flip `email`/`role`/`isAdmin` on update? |

---

## A-1 — PASSWORD-RESET DEEP (the #1 ATO vector)
- [ ] **Token in URL** → leaked via Referer/logs/history → predictable.
- [ ] **Token not invalidated** after use → reuse.
- [ ] **Token not tied to user** → swap user ID, use same token.
- [ ] **Brute-forceable** reset token (6-digit, no rate limit) → OTP brute.
- [ ] **Response reveals** whether email exists (enumeration) → then target.
- [ ] **Reset password without old password** → change victim's password.
- [ ] **Host header injection** in reset link → send reset link to attacker domain (password reset poisoning).
- [ ] **Race** — reset token issued, but old session not killed → attacker with old session persists.

**PoC:** request reset for victim → intercept token → reuse / swap user → change password → login as victim.

---

## A-2 — OTP / MFA BYPASS (see also MFA battery)
- [ ] OTP returned in **API response** (debug) → read it.
- [ ] OTP **not rate-limited** → brute 000000-999999.
- [ ] OTP **shared across sessions** → one OTP, many logins.
- [ ] OTP **not invalidated** after use → replay.
- [ ] **Backup codes** not invalidated / predictable.
- [ ] **MFA optional** — can you disable MFA without OTP?
- [ ] **MFA bypass via API** — call "login" endpoint directly without MFA step.
- [ ] **Timing** — OTP comparison not constant-time → timing attack.

---

## A-3 — IDOR DEEP (Insecure Direct Object Reference)
IDOR = access object by ID without ownership/role check. Hunt EVERY resource:
- [ ] **Sequential IDs** — `user/1`, `order/100`, `file/abc` → enumerate.
- [ ] **UUIDs** — still IDOR if leaked elsewhere (order ID in email, receipt).
- [ ] **Nested IDs** — `api/v2/users/1/orders/2` → swap parent/child.
- [ ] **Batch endpoints** — `GET /users?ids=1,2,3` → returns others' data.
- [ ] **POST/PUT/DELETE** — IDOR isn't just GET; can you modify/delete others' resources?
- [ ] **Referenced objects** — file download by ID, invoice by ID, attachment by ID.
- [ ] **Multi-tenant** — `tenant=other` in request → cross-tenant data.
- [ ] **GraphQL** — query `user(id: X)` directly (see graphql-grpc-battery).

**PoC:** access `GET /api/user/2` with user-1's session → victim's PII/orders returned.

---

## A-4 — BUSINESS-LOGIC DEEP (the hardest, highest-value class)
Business-logic bugs = the app's rules are wrong, not the code. Hunt the MONEY and WORKFLOW:
- [ ] **Price/amount manipulation** — negative amounts, 0, decimals, unit confusion (wei vs ETH, cents vs dollars).
- [ ] **Discount abuse** — apply multiple coupons, negative quantity, self-referral.
- [ ] **Workflow bypass** — skip payment step, jump to success state, reorder steps.
- [ ] **State confusion** — order states (pending→paid→shipped→delivered) — force transitions.
- [ ] **Collusion / multi-party** — two users collude to profit (referral, split).
- [ ] **Idempotency abuse** — repeat a transaction with same key → double benefit.
- [ ] **Reversal abuse** — cancel/refund → money back but benefit retained.
- [ ] **Race** — double-spend a coupon, double-claim a reward (see race battery).
- [ ] **Trust boundary** — client-supplied price/quantity/total accepted.
- [ ] **Currency/unit** — price in one unit, charged in another.

**The money-flow walk (do for every flow):**
1. Draw the flow: who pays, who receives, what's the state machine.
2. For each transition: what can the attacker control? (amount, quantity, order, timing, identity)
3. Find the invariant that should hold ("total paid == total received") and break it.

---

## A-5 — ATO × IDOR × BIZ-LOGIC CHAIN (the kill-chain)
- IDOR to read victim's reset token → ATO.
- Biz-logic to create an order → IDOR to read others' orders → ATO via leaked data.
- Mass-assignment to flip email → password reset → ATO.
- Chain everything: every finding is a stepping stone, not the end.

---

## A-6 — TOOL MATRIX (run on target)
- **Burp Intruder** — IDOR enumeration (sequential IDs), OTP brute.
- **Turbo Intruder** — race conditions (limit bypass, double-spend).
- **Autorize/AuthMatrix** — BFLA/IDOR with different roles.
- **ffuf** — endpoint discovery for hidden IDOR surfaces.
- **jwt_tool / jwt-cracker** — JWT algorithm confusion, weak secret.
- **python-requests script** — mass-assignment field fuzz.

---

## A-7 — VERIFY (P6) — real impact
- ATO PoC: login as victim (test account) → screenshot dashboard with victim data.
- IDOR PoC: read/modify another user's resource → screenshot.
- Biz-logic PoC: negative-price order / double-discount → screenshot of order total.

---

## A-8 — ACCEPTANCE-RATE CALIBRATION (from web3-acceptance-rate-data philosophy)
- ATO = HIGH severity, HIGH acceptance (real account compromise).
- IDOR with PII = HIGH; IDOR with low-sensitivity = MEDIUM.
- Biz-logic = HIGH acceptance when money is involved (refund/discount abuse).

---

## A-9 — QUICK CHECKLIST (paste into state/defi_map.md per app)
```
[ ] Password reset: token predictable/reusable/leaked? old session killed?
[ ] OTP: rate-limited? returned in response? shared? reusable?
[ ] Email/phone change requires re-auth? old contact notified?
[ ] JWT: alg confusion? no expiry? weak secret?
[ ] OAuth account-linking: re-auth required?
[ ] Session: fixation? rotation on login?
[ ] IDOR: sequential IDs enumerated? nested? batch? GraphQL?
[ ] Mass-assignment: email/role/price/total flipable?
[ ] Biz-logic: negative/0/unit-confusion amounts? discount abuse? workflow skip?
[ ] Race: double-spend coupon/reward? limit bypass?
[ ] Chain: IDOR→ATO? biz-logic→IDOR→ATO?
```
