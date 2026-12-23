# 🪪 WEB3 / FINANCE KYC·KYB·LIMIT·AML-SANCTION BATTERY
# K-0..K-10 — KYC/KYB bypass, limit bypass, AML/sanction evasion, onboarding abuse
# Consolidates webapp + DeFi/off-chain KYC surfaces (ceDeFi, exchanges, on/off-ramp)

---

## WHY THIS FILE
KYC/KYB/limit bypass is a top-payout finance bug (can empty withdrawal limits, onboard sanctioned/sybil actors, circumvent AML). SuperElit must OWN it — with working bypasses + real business impact.

---

## K-0 — KYC/KYB SURFACE MAP
- **Document KYC:** ID card, passport, selfie, liveness.
- **Address KYC (KYB):** business registration, utility bill, bank statement.
- **Face liveness:** 3D/2D liveness check, blink challenge.
- **Chain analytics:** wallet risk score (AML), sanctioned-address screening, chain-hop trace.
- **Limits:** tier-based (unverified / basic / full KYC), daily/weekly/monthly withdrawal caps.
- **On/off-ramp:** fiat↔crypto conversion, deposit/withdraw limits.

---

## K-1 — KYC SUBMISSION BYPASS (the easy wins)
Hunt each step — many KYC flows are only "verified" on one response:
- [ ] Submit a **placeholder/invalid ID** (e.g. `data:image/svg+xml;base64,...`, 1x1 png, empty file) → does backend actually verify image content or just file presence/extension?
- [ ] **Reuse another user's KYC document** (ID of a leaked/sample doc) → accepted?
- [ ] **Client-side-only check** — flip `kycVerified=true` / `isVerified=1` field in request (mass assignment, see webapp mass-assignment).
- [ ] **Skip the endpoints** — call the "verified" tier endpoints directly without completing KYC (BFLA, see webapp BFLA).
- [ ] **Race the callback** — KYC provider webhook/callback has no state guard → submit twice, or withdraw before callback marks you (TOCTOU).
- [ ] **Tier confusion** — KYC req for tier 2, but you're granted tier 3 (check the tier-assignment logic).

---

## K-2 — KYC PROVIDER / ORACLE BYPASS
- Provider is 3rd party (e.g. SumSub, Persona, Onfido, Jumio). Attack the integration, not the provider:
- [ ] **Provider webhook spoofing** — craft a fake `verified=true` callback to your user ID (if webhook not authenticated / no HMAC).
- [ ] **Replay a valid webhook** from another user.
- [ ] **Call the internal "mark verified" endpoint** directly.
- [ ] **Provider result not re-verified** — tamper the `resultJson` / `status` field on the client.

---

## K-3 — LIMIT BYPASS (withdrawal/deposit/trading)
- [ ] **Race condition** — fire N withdrawal txs in parallel; if the "daily limit" check is not atomic → exceed it (TOCTOU / race, see webapp race-condition).
- [ ] **Mass assignment** — override `withdrawLimitDaily` / `tier` / `kycLevel` in request body.
- [ ] **Idempotency bypass** — same withdrawal idempotency key reused to withdraw multiple times (see webapp idempotency).
- [ ] **Cross-account aggregation** — create multiple accounts to exceed per-account limits (sybil).
- [ ] **Currency/amount confusion** — submit `amount=1000000000000000000` wei vs `1.0` ETH → unit confusion exceeds limit.
- [ ] **Reversal bypass** — deposit then cancel → limit counter not decremented on cancel → refund + withdraw > limit.
- [ ] **Batch bypass** — batch endpoints that sum under per-item limit but exceed daily total.

---

## K-4 — SYBIL / MULTI-ACCOUNT ABUSE
- [ ] Create N accounts, each under limit → aggregate exceeds anti-money-laundering / tier purpose.
- [ ] KYC doc **reused across accounts** (no uniqueness check) → one KYC, many accounts.
- [ ] **Device/browser fingerprint** not tracked → create unlimited accounts.
- [ ] **Referral bonus abuse** — refer yourself N times.

---

## K-5 — AML / SANCTION USING MIXERS
- [ ] Wallet risk score bypassed: no screening, or screening only on direct deposit (not chain-hop).
- [ ] **Chain-hop laundering** — deposit from a mixer (Tornado) but screening only checks immediate sender → pass.
- [ ] **[REDACTED] sanctioned-address bypass** — address accepted if no AML integration.

---

## K-6 — KYC REQUIRED-ACTION BYPASS (verification state machine)
- [ ] KYC status enum: `NOT_STARTED → SUBMITTED → VERIFIED → REJECTED`. Hunt transitions:
  - `REJECTED` → can resubmit and be auto-approved.
  - `SUBMITTED` (pending) → forced to `VERIFIED` via mass-assignment or endpoint.
  - Downgrade `VERIFIED` → replay states.
- [ ] **Re-verification bypass** — after being marked for re-KYC (risk flag), the old privileged state remains.

---

## K-7 — THE TOOL MATRIX (use on the API)
- **Burp/OWASP ZAP** — fuzz KYC endpoints, mass-assignment on tier/limit/verified fields.
- **Rate-limit bypass** — for OTP/limit brute (see webapp auth-wall, MFA OTP).
- **Intercept webhook** — catch the KYC provider callback and replay/modify it.
- **Race-condition tool** — Turbo Intruder / custom parallel script for limit bypass.

---

## K-8 — VERIFY (P6) — real impact
- PoC: exceed a limit (N parallel withdrawals) → screenshot of balances with cumulative > limit.
- PoC: mark self verified with fake KYC doc / field flip → access tier-3 features.
- PoC: replay provider webhook → verify without legitimate KYC.

---

## K-9 — ACCEPTANCE-RATE CALIBRATION (from web3-acceptance-rate-data)
- Limit bypass / mass-assignment on tier = HIGH acceptance (real financial impact).
- KYC doc bypass = MEDIUM-HIGH (regulatory exposure).
- Sybil = MEDIUM (often accepted as design issue — calibrate vs scope).

---

## K-10 — QUICK CHECKLIST (paste into state/defi_map.md per platform)
```
[ ] KYC provider webhook authenticated? replayable?
[ ] Submit fake/invalid/1x1 ID accepted without content verification?
[ ] kycVerified/tier/limit fields mass-assignable?
[ ] Verification state machine transitions forced?
[ ] Tier-3 endpoints reachable without full KYC (BFLA)?
[ ] Provider callback raced (withdraw before verified)?
[ ] Withdrawal limit raceable (parallel)?
[ ] Limit counter decremented on cancel/reversal?
[ ] Idempotency key reused for multiple withdrawals?
[ ] KYC doc uniqueness across accounts?
[ ] Chain-hop / mixer screening bypass?
[ ] Unit confusion (wei vs token) exceeds limit?
```
