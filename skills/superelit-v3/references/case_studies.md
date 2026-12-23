---
name: case-studies
description: >-
  High historical hit-rate patterns (CS-xx) consulted by P3.PATTERN LIBRARY PASS. Distilled from real engagements (Banxa/OSL-style). Run applicable patterns FIRST. Append new ones only via experience.md promotions.
tags: [patterns, case-studies, methodology]
---

# 🗂️ CASE STUDY PATTERN LIBRARY (P3.PATTERN LIBRARY PASS)

Rules: patterns here are **starters with proven hit-rate** — still subject to full Bible methodology + P6 verification. Never report a pattern-match without exploitation + evidence.

**CS-13 — Internal API via actuator/Swagger.** JS leaks `prod-*-api.*` or `*.internal` hosts → direct hit `/actuator/health`, `/actuator/prometheus`, `/v3/api-docs`, `/swagger-ui.html` → undocumented admin/export endpoints, looser auth, no WAF. → Bibles 11/17/01/33.

**CS-14 — GitHub leak → sandbox pivot.** Target's GitHub org ships SDK/examples with test creds → sandbox APIs mirror prod workflows, near-real data, weaker controls → learn flows on sandbox, replay against prod-shaped endpoints (cross-env binding tests). → Bibles 22/23/30.

**CS-15 — Password-recovery OTP without auth.** `POST */password/recovery/otp` unauthenticated, no rate limit → brute OTP (concurrency, ≤ safety cap) → reset → ATO → doc endpoints expose KYC metadata. → Bibles 02/22/23 → 01. Evidence: trap at FIRST success (trigger + verify + first authed call).

**CS-16 — ErrorId-based user enumeration + internal brute.** Sign-in returns `errorId` per request → batch 30+ usernames → unique errorId = user exists → pair with internal passcode API (no WAF/RL) → fast concurrent brute → ATO chain. → Bibles 02/22/23.

**CS-22 — GitHub history → production API keys.** `.env` removed in HEAD but alive in history → gitleaks/trufflehog + commit-by-commit recovery → keys still valid on PROD → massive KYC dump. → Bibles 34 → 26 → 27 → 01.

**CS-Bucket — `dev-/stg-/test-/backup-/uploads-*` buckets.** Name-mutation bucket fuzzing from JS/CI strings → list permissions on “non-prod” buckets often reveal REAL prod KYC/PII docs. → Bible 01. Quantify users + doc types.

**CS-Partner — partner-key leaks.** Partner/reseller API keys in docs/SDK/JS → key scopes poorly bound → cross-tenant reads. → Bibles 26/31/17.

**CS-postMessage — PAN/CVV/token via postMessage.** Checkout/onramp widgets accept `*` origin or weak origin checks → side-channel capture of card data/session. → Bibles 02/21/35. PoC: own page hosts widget + captures message.

**CS-Bind — race/order in multi-step flows.** Confirm-before-quote / approve-before-verify / webhook replay flips state (B04/B25/B35). Historical: small amount → big payout via transition reorder.

**CS-Debug — debug/MCP/config leaks.** `/debug`, `/__debug__`, MCP-style config endpoints, feature-flag dumps → keys/flags → privileged paths. → Bibles 26/33.

**CS-WeakAdmin — weak admin credentials on forgotten panels.** Shodan/CT panels (Jenkins/Sonar/MinIO/Kibana) with default/weak creds → code/creds/data pivot. → Bibles 17/27/34 (verify-only, no persistence).

**CS-Init — init_JSON leaks (Firebase multi-layer).** `init.json` → `storageBucket` + `projectId` → Firestore/RTDB/Storage rules open → full listing → 01 with counts.

> New entries: draft in `references/experience.md`; promote here only after the pattern hits on ≥2 engagements.
