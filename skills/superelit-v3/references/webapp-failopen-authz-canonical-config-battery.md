# 🧊 WEBAPP FAIL-OPEN · INCORRECT/MISSING AUTHORIZATION · PATH CANONICALIZATION · CONFIG INJECTION BATTERY
# FO-A-0..FO-A-16 — 4 under-covered classes that routinely cause fines (missed bug)
# Closes benchmark GAP: Fail Open, Incorrect Authz, Path Canonicalization, Config Injection

---

## WHY THIS FILE
These 4 classes are the classic "silent killers" — apps that WORK but are WRONG. They're rarely auto-found (no SQLi blob, no obvious 403). On Security-Pass QC, missing one = fined. SuperElit must OWN them.

---

# PART 1 — FAIL OPEN / FAIL-CLOSED (FO-0..FO-4)

## FO-0 — THE CONCEPT
**Fail-open** = a security control that becomes *permissive* when it errors, times out, or hits an unexpected state. **Fail-closed** = becomes *restrictive*. Apps ship fail-open everywhere:
- Auth middleware: if the token-check function throws/times out → some frameworks catch and let request through.
- Authorization check: `if (user.role != 'admin') { allow() }` typo, or `try { check() } catch { /* deny */ }` inverted.
- Rate-limit / MFA / WAF: on timeout or cache-miss → bypasses.
- Feature flags: default flag = `true` = feature enabled (auth bypassed) when flag service is down.

## FO-1 — HUNT (find the fail-open)
- [ ] **Auth middleware wrapping** — `try { return auth(req) } catch (err) { next() }` → exception = pass.
- [ ] **Empty/null credential** — `if (req.user) { allow } ` → unauthenticated request has `user=null` → falsely "allowed" if non-null check is wrong.
- [ ] **Timeout defaults** — external auth (OAuth token introspection, IdP, SSRF callback) timeout → treat as valid.
- [ ] **Default-allow ACL** — new endpoints not added to deny list → accessible by default.
- [ ] **Catch-all route** — `app.use('*', handler)` without auth → unauthed passthrough.
- [ ] **Boolean inversion** — `if (user.admin != true) allow()` / `if (!user.banned)` vs `if (user.banned == false)`.
- [ ] **Tier default** — new user defaults to `tier=full` or `plan=enterprise` instead of `basic`.
- [ ] **Role default** — newly created session defaults to `role=admin` (mass-assignment/admin-default).
- [ ] **KYC/MFA default** — if provider offline → treat as verified (fail-open on compliance).
- [ ] **Payment authz fail-open** — if gateway check errors → approve (pos) the order.

## FO-2 — VERIFY (P6)
- PoC: cause the auth/check to fail (drop header, malformed token, provider timeout) → observe if functionality stays open.
- Screenshot: unauthenticated/unauthorized action succeeded despite error state.

## FO-3 — FAIL-OPEN × OTHER
- Fail-open auth → access admin endpoint (chains to Incorrect Authorization / Missing Authorization).
- Fail-open KYC → KYC bypass (see web3-kyc-limit K-*).
- Fail-open rate-limit → OTP/limit brute (see auth-wall, MFA battery).

---

# PART 2 — INCORRECT / MISSING / BROKEN AUTHORIZATION (FO-A-4..FO-A-9)

## FO-A-4 — THE CONCEPT
Authorization ≠ authentication. AuthN proves WHO, authZ proves WHAT you can do. Bugs:
- **Missing authz** — endpoint checks authN but not authZ (any logged-in user reaches admin).
- **Incorrect authz** — checks the wrong role / wrong resource / wrong field.
- **Broken access control** — role checks present but bypassable (IDOR, param tamper, JWT craft).

## FO-A-5 — HUNT (pattern library)
- [ ] **AuthN-only endpoints** — `@Login` but no `@Admin` → any user → admin data.
- [ ] **Wrong-role check** — checks `user.isStaff` when it should check `isAdmin`; or `companyId` from body not session.
- [ ] **Client-side authz** — role check done in JS/frontend only; API trusts it.
- [ ] **IDOR-based authz** — action on resource X, ownership checked on resource Y (mismatch).
- [ ] **Method/verb confusion** — `DELETE` unrestricted while `GET`/`POST` protected; or `PUT` vs `PATCH`.
- [ ] **Bulk/collection authz** — single-item endpoints authz'd, but collection/batch endpoints leak all.
- [ ] **Missing authz on actions** — state-changing (transfer, refund, role-change, KYC-approve, order-settle) not authz'd.
- [ ] **Role hierarchy bug** — `admin >= user` check wrong → user with role=1 seen as >= admin role=0.
- [ ] **Tenant authz** — cross-tenant access (see IDOR multi-tenant).
- [ ] **Server-Side Request authz** — SSRF to internal admin endpoint that trusts the inbound network (no authz on loopback).

## FO-A-6 — HUNT systematic
1. Enumerate ALL endpoints/functions (ffuf, OpenAPI, GraphQL schema, route list).
2. For each: what role does it REQUIRE? What role does it CHECK?
3. Test with: no-auth, low-role, wrong-tenant, wrong-resource, wrong-method.
4. Map the authz matrix (resource x role) — find cells that should be blocked but aren't.

## FO-A-7 — VERIFY
- PoC: call admin/role-gated endpoint with a low-role session → success = missing/incorrect authz.
- Screenshot: privileged action/data with unauthorized session.

---

# PART 3 — PATH CANONICALIZATION / NORMALIZATION (FO-A-10..FO-A-12)

## FO-A-10 — THE CONCEPT
Web servers normalize paths inconsistently. Canonicalization bugs = authz/path checks bypassed via alternate path forms:
- `%2e%2e%2f` (../ URL-encoded), `.` and `..` traversal, `%00` null byte.
- **Double-encoding** `%252e%252e%252f` — decoded once by proxy, once by app.
- Backslash `\` on Windows-backed servers, `//` collapsed or not.
- **Unicode overlong** encoding bypass.
- **Path confusion** — `/admin/../admin`, `/admin/.`, `/ADMIN`, `/admin%00`, `/admin //`.

## FO-A-11 — HUNT
- [ ] Enumerate protected paths (`/admin`, `/internal`, `/users/me`, `/config`).
- [ ] Fuzz alternate encodings: `..%2f%2e%2e`, `%2e%2e/`, `..%5c`, `%252e`, `%%32%65`.
- [ ] Case variants, trailing dot/slash, null-byte, unicode.
- [ ] **Canonicalization bypass of authz** — WAF/route-block checks the canonical path, app resolves a different one → reach protected resource via non-canonical form.
- [ ] File access via canonicalization → path traversal (LFI).

## FO-A-12 — VERIFY
- PoC: access protected path via non-canonical form → 200 with protected content.
- Screenshot: response body of a path that SHOULD be blocked.

---

# PART 4 — CONFIG INJECTION (FO-A-13..FO-A-16)

## FO-A-13 — THE CONCEPT
Attacker influences app *configuration* → reconfigures behavior:
- **Spring Actuator** (`/actuator`, `/env`, `/health`, `/dump`, `/configprops`) — read/write config, refresh env, modify logger levels, sometimes RCE.
- **Config/env injection** — user-controlled headers/params honored as config (`X-Forwarded-*` influencing host/base-url/protocol).
- **Feature-flag tamper** — user-controlled flag → enable debug/admin/kill-switch.
- **CSV/ODS injection** — formula injection in exported reports.
- **Template config** — SSTI via config templates.

## FO-A-14 — HUNT
- [ ] Exposed **Actuator** endpoints (`/actuator/env`, `/actuator/refresh`, `/actuator/gateway`, `/jolokia`, `/console`).
- [ ] **Env exposure** — `.env`, `/.git/config`, `/config`, `/appsettings.json`, `/web.config`, `/.npmrc`, `/.dockerignore`, `/Procfile`.
- [ ] **Config-refresh RCE** — Spring Cloud `@RefreshScope` + env injection → property → RCE.
- [ ] **Header→config** — `X-Forwarded-Host/Proto/For` influencing SSRF host, redirect base, password-reset link.
- [ ] **Feature flags** from client — toggle admin/debug/kyc-skip.
- [ ] **CSV injection** — formula `=cmd|` in exported CSV/ODS.

## FO-A-15 — VERIFY
- PoC: hit `/actuator/env` → dump env (keys/secrets). Or set a feature flag → unlock admin.
- PoC: `X-Forwarded-Host: evil.com` → password-reset link points to evil domain (host-confusion/config-injection).

## FO-A-16 — QUICK CHECKLIST
```
[ ] Fail-open: auth middleware catch→next? timeout→pass? default-allow ACL?
[ ] Fail-open: tier/role/KYC default permissive? boolean inversion?
[ ] Missing authz: authN-only endpoints? collection/batch leaks?
[ ] Incorrect authz: wrong role/field/resource/method check?
[ ] Authz matrix mapped (resource x role) bug cells?
[ ] Path canonicalization: double-encode/backslash/unicode/case/null bypass?
[ ] Actuator / env / config endpoints exposed?
[ ] Header→config (X-Forwarded-*) influencing SSRF/redirect/reset-link?
[ ] Feature-flag / config-refresh RCE?
[ ] Every finding = PoC with real impact at P6
```

---

## LINK
- Missing/Incorrect Authz ↔ `webapp-ato-idor-bizlogic-battery` (A-kill-chain), `webapp-deser-race-privesc` (D-9..D-11 privesc), IDOR battery.
- Host Confusion / header-to-config ↔ `webapp-host-confusion-fileupload-battery` (HC-*).
- Fail-open KYC ↔ `web3-kyc-limit-battery`.
- Path canonicalization → LFI ↔ `injection-battery`, Path Traversal.
- Config injection / Actuator → RCE ↔ `webapp-deser-race-privesc` (RCE), `injection-battery`.
