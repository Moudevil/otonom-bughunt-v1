---
name: auth-wall-breaker
description: >-
  Complete battery for the P3.AUTH-WALL gate and pivot rung 4. When everything returns 401/403/login-wall, run this verbatim before marking anything BLOCKED. Every attempt must be logged to recon/wall_log.md.
tags:
  - auth-wall
  - 401
  - 403
  - methodology
  - anti-blocked
---

# 🧱 AUTH-WALL BREAKER (FULL BATTERY — no “blocked” until this is DONE)

**Signal:** multiple endpoints return the same 401/403/login-wall pattern (“Timed out, please log in again”, “Missing authorization”, SSO redirects).

**Law:** You are **forbidden** to mark ≥3 targets as “blocked by auth” until every rung below is fully executed and logged in `recon/wall_log.md`. Log format per attempt:

```
[YYYY-MM-DD HH:MM UTC] host=<h> rung=<n> technique=<t> result=<status/observation> next=<hypothesis>
```

---

## W1 — Whitelist & route-exists discovery
- Fuzz for anything OPEN on the same host: `/health`, `/status`, `/version`, `/docs`, `/swagger`, `/openapi.json`, `/actuator`, `/api/public*`, `/.well-known/*`, `/error`, `/favicon.ico`, static assets.
- Vary method (`GET/POST/OPTIONS/HEAD`), host header (internal vhosts), and path prefixes from `map/endpoints_full.txt`.
- Goal: find the ONE route whose response leaks framework/auth details or a token-issuing endpoint.

## W2 — Interceptor/middleware bypass matrix
Try each against a 401/403 endpoint:
- **Path tricks:** trailing slash, `//`, `/.;/`, `/%2e/`, `/%252e/`, `..;/`, `/api/x/../x`, case flip (`/API/`), unicode normalization, null byte `%00`, query-on-path `x?` variants.
- **Method tricks:** `POST→GET`, `PUT→PATCH→OPTIONS`, non-standard verbs (`DEBUG`, `PROPFIND` where applicable), `X-HTTP-Method-Override`.
- **Header tricks:** `X-Original-URL`, `X-Rewrite-URL`, `X-Forwarded-Host`, `X-Forwarded-For: 127.0.0.1`, `X-Client-IP`, `Referer` spoof from allowed origin, missing vs empty `Authorization`, lowercase `authorization`.
- **Content tricks:** switch content-type; wrap body; HPP; absolute-URI requests.
- **Framework quirks:** Next.js middleware bypass headers (`x-middleware-*`), Spring `;jsessionid`, Rails `/x.json`, Laravel debug modes, ASP.NET `%2f` normalization.

## W3 — Client-flow replay (steal the flow, not the password)
- De-obfuscate JS bundles (`recon/js_bundles/`) to reconstruct the exact login sequence.
- Hook `fetch`/XHR or replay from `recon/traffic_auth_requests.jsonl` — including OAuth dance, CSRF cookies, PKCE params.
- Register your own account (inbox/throwaway) if self-registration exists; never credential-stuff real users.
- Capture whatever the wall sheds: SSO error codes, `state`, `nonce`, `aud`, device-binding params.

## W4 — Secondary & forgotten surfaces
- Mobile app endpoints (`references/mobile-apk-exploit-protocol.md` M1/M2) — mobile APIs commonly share backend with weaker auth.
- Widgets/checkout/onramp/KYC subdomains; partner portals; old `app-*`/`legacy-*`/`beta-*` hosts.
- Status/docs blogs that embed live API calls; error pages leaking stack/hostnames.
- Shodan P1.1b outputs: internal panels reachable only by IP (no CDN/WAF).

## W5 — Framework & known-CVE auth bypasses
- Use `map/framework_notes.md` + tech fingerprint: known middleware/auth bugs for that stack & version (search feed: nginx alias/merge_slashes, Envoy/Traefik route misconfig, Spring authorization filter order, Next.js middleware CVEs).
- Match version from banners/shodan/host headers; test ONLY the bypass (no exploitation beyond proof).

## W6 — Cross-environment & token-reuse abuse
- Staging/dev tokens accepted on prod? Same JWT secret? Same cookie domain? Test.
- Sandbox credentials from GitHub/SDK docs replayed against prod-shaped flows.
- Refresh-token flows reachable while access-token wall blocks everything else.

## W7 — Recon revisit with wall-knowledge
- Re-run P1 with: vhost fuzzing on discovered IPs, new wordlists from error strings, CT-log mining for auth-adjacent hosts (`auth*, sso*, id*, oauth*, accounts*`).
- Update `state/recon_index.json` and re-run W1–W6 once on the new surface (recursion rule).

## W8 — Honest BLOCKED (only now)
- If W1–W7 are all executed and logged with no session: mark as BLOCKED with:
  - which rungs were run, their file paths in wall_log,
  - 3 hypotheses why the wall holds,
  - what would change your mind (creds? new host? framework CVE?).
- Marking BLOCKED without W1–W7 logs = protocol violation (P3 NOT DONE).

---

## ⚡ Rapid 15-minute triage order (auth wall, high pressure)
1. W1 whitelist fuzz (2 min).
2. W2 matrix on top-3 endpoints (5 min).
3. W3 replay one captured login (3 min).
4. W4 hit sibling hosts from `state/recon_index.json` + Shodan panels (3 min).
5. W7 vhost fuzz on origin IPs (2 min).
If nothing: escalate to full W1–W7; you are NOT blocked yet.

> **Mantra:** A login wall is a *routing decision*, not a law of physics. Find which component made the decision, and make it decide differently.
