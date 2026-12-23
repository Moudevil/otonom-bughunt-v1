---
name: mature-fintech-recon
description: Recon pipeline for well-secured fintech/Web3 targets (methodology only).
version: 1.0.0
---

# Mature Fintech Recon Pipeline

## Triggers
- Target is a unicorn/mature fintech, neobank, crypto-payments, or heavily secured platform
- **Re-scanning a target you (or a past session) already worked on** -> `session_search` FIRST.
  A previous session may already hold the crown-jewel finding; re-running recon from scratch
  and re-concluding "well-hardened" is the #1 failure mode.
- Production APIs return "Not authorized" for everything
- Cloudflare WAF blocking aggressive scanning
- Target acquired other companies (separate, weaker infra)

## Role
On hardened targets, do not chase PII directly. Map the full infrastructure, find
dev/staging gaps, analyze CSP headers, and hunt acquired/subsidiary products with
weaker security posture.

---

## Phase -1: Check your own prior work FIRST
`session_search(query=<brand>)` before ANY recon. Re-read old reports and recover
evidence from the permanent vault. Never trust `/tmp` or a compacted memory to hold
a prior CRITICAL.

## Phase 0: Program + policy intel (map for reward, not a gate)
- Read `security.txt` at app./api./www./apex (read the body, not just the status code).
- Locate the program page (H1 / Bugcrowd / Intigriti / YesWeHack / VDP page).
- Read the **automated-testing policy** and exclusions BEFORE active scanning.
- Identify the legal entity + disclosure mailbox from Play Store "About the developer",
  site footer, and WHOIS/MX.

## Phase 0.5: Infra + stack fingerprinting
- Host-header fingerprints: Alibaba WAF (`Server: ESA`, `acw_tc` cookie), Kong
  (`x-tencent`, `X-Kong-*`), istio-envoy mesh, AWS API Gateway (`Missing Authentication
  Token`), Google IAP (`GCP_IAP_XSRF_NONCE` + `x-goog-iap-generated-response`) vs
  Cloudflare Access, App Insights (`request-context: appId=cid-v1:...`).
- `.AspNetCore.*` cookies = ASP.NET Core; `_ah` / `GCP_` = GCP App Engine.
- DeveloperExceptionPage stack-trace leaks = architecture treasure map; trigger with
  malformed input, read namespaces + internal hostnames.

## Phase 1: Client-side surface (the richest gap)
- Grep every public JS bundle for `Authorization`, `Authorization-Token`, `apiKey`,
  `client_secret`, hardcoded basic-auth headers, and internal base URLs.
- SPA source maps (`.map`) -> full original source tree; grep for endpoints + secrets.
- Inline bootstrap scripts (`loadSignupIndexJs()` patterns) often embed prod creds.
- CSP `report-uri` / `report-to` endpoints frequently carry third-party ingestion keys
  in query params (Datadog/Sentry style). Note them; never reuse.
- Wayback + `imgs-*.` / `*-test.` / `*-dev.` host patterns for shadow environments.

## Phase 2: Unauthenticated oracles
- Status-code account-existence oracle: POST a body identical to the real flow with a
  known-good vs unknown identifier; compare codes/body-diff. Body-diff oracle beats
  timing oracle. Quantify the leak, do not weaponize it.
- Enumeration surfaces: sequential slugs, numeric IDs, UUIDv1, autoincrement order IDs.
- Signature headers (HMAC / `X-Signature` / `x-bk-sign` / SNAP-style): can the client
  secret be recovered from the APK, or is the check trivially bypassable by omitting it?
- Device attestation (Play Integrity / App Attest): native-only or enforced server-side?

## Phase 3: Mobile
- Decompile the APK (jadx) and grep the bundle + `strings` for keys, base URLs, internal
  hosts and test credentials. `X-Android-Cert` / `X-AppVersion` headers are usually just
  fingerprint gates.

## Phase 4: Identity / KYC / Web3 adjacency
- KYC provider boundary (Sumsub/Onfido-class): whose webhook, whose allowlist, whose
  replay window.
- Acquired-product boundary: check every subsidiary and every merged brand for the
  weaker auth model.

## Reporting discipline (unchanged)
- Evidence-first: baseline / mutation / negative-control. No claimed impact without a demo.
- Redact per `references-vhs/evidence-standard.md`; sign external artifacts `Dendy RO`.
- Escalation: VDP-style contact when there is no bounty, and say so up front.
