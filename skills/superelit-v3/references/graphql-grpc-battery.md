---
name: graphql-grpc-battery
description: >-
  Full battery for GraphQL and gRPC surfaces: introspection abuse, field suggestion mining, batching/alias abuse, persisted-query bypass, resolver-level authorization (BOPLA/BFLA), file upload, subscription authZ; gRPC reflection, proto recovery, method fuzzing, metadata/auth header abuse. Feeds P3 Clusters + Bibles 03/16/17/20/31.
tags:
  - graphql
  - grpc
  - api
  - methodology
---

# 🕸️ GRAPHQL & gRPC BATTERY

**When to run:** `map/tech.json` or JS shows `/graphql`, `graphql-*`, `__schema`, Apollo/Hasura/Relay artifacts, or gRPC/HTTP2 services (Shodan `services.tsv`, web bundles). Findings join Bibles 03 (IDOR), 16/20 (mass assignment), 17 (BFLA), 31 (cross-tenant), 01 (PII), 25/14 (batch/race).

---

## G-1 GraphQL discovery & schema recovery
- Endpoints to probe: `/graphql`, `/api/graphql`, `/v1/graphql`, `/graphql/console`, `/playground`, `/graphiql`, `/.well-known/graphql`.
- **Introspection on?** submit minimal `{__schema{queryType{name}}}`; full introspection → export schema to `map/openapi_specs/graphql_schema.json`.
- **Introspection off?** use field suggestions + fuzzing:
  - send wrong field → collect `Did you mean ...?` strings (enumerate type names/fields),
  - wordlists: common types (`User, Order, Kyc, Document, Invoice, Payment, Tenant, Role, AuditLog`),
  - mining JS bundles for fragments/mutations used by the frontend.
- Recover operation shapes from client JS (queries/mutations/subscriptions, persisted query hashes).

## G-2 Authorization at the resolver (the money zone)
- Same query, different roles: anon vs user vs admin. Any field that *exists* but should not → BFLA (17) / BOPLA (20).
- Object-level: swap IDs in arguments (`user(id: ...)`, `document(id: ...)`, Relay global IDs decode → base64 `User:123`) → IDOR Bible 03 with GraphQL dialect.
- Multi-tenant: `tenant`/`org` arguments, headers `x-tenant`, JWT claims mismatches (B31).
- Sensitive fields sweep regardless of role: `passwordHash, otp, ssn, kyc, documents, balance, limits, audit, internal, debug`.

## G-3 Abuse mechanics unique to GraphQL
- **Batching/aliasing brute:** alias `a:login(...) b:login(...)` or array-of-ops `[]` → credential-fuzz/OTP-guess under one request (chain B02/B22, respect RPS cap).
- **Query depth/complexity:** nested expansions (`user{friends{user{...}}}`) → resource spend (B32 minimal proof only, no DoS).
- **Persisted queries:** hash-only clients → try sending full query with same hash; some servers accept and bypass allowlists (W5-adjacent).
- **File upload spec (graphql-multipart):** upload paths → B11 traversal / stored XSS / malware pipeline.
- **Subscriptions:** WS authZ at subscribe-time only; channel/tenant swaps (pair with injection-battery I-7).
- **Errors as oracle:** validation errors enumerate fields/argument types (feed high-value-trap MPR-1, step 3).

## G-4 Tooling quick hits
- `graphql-path-enum`, `clairvoyance`-style schema recovery, `graphw00f` fingerprint, `inQL` (burp) — verify every scanner result manually; scanners only enumerate, they don't prove impact.

---

## R-1 gRPC discovery & proto recovery
- Detection: HTTP/2 cleartext/TLS services in Shodan/infra output; JS/mobile bundles referencing `grpc-web` (`*.proto` names, `connectrpc` endpoints): try `/grpc.reflection.v1alpha.ServerReflection/ServerReflectionInfo`.
- **Reflection on:** `grpcurl <host> list` → services → `describe` → full protos (auth == schema leak; treat as recon gold).
- **Reflection off/mobile-only:** extract protos/strings from APK (`libgrpc`, `*.proto` bundles), web bundles (`descriptor` base64), then `protoc --decode_raw` or reconstruct by trial messages.

## R-2 AuthZ & abuse
- Metadata (`-H "authorization: Bearer $TOK"`, `x-tenant-id`, `x-user-id`) — try omitting/spoofing per-method; unary vs stream auth differences.
- Method-level: map to Bibles (find `GetUser`, `ExportKyc`, `ListDocuments`, `AdminX`, `Refund`, `MarkPaid`) → run Bibles 01/03/17/33 with grpcurl.
- Enum/oneof confusion and required-field traps → gRPC 400s are **traps**: MPR applies (recover proto shape).
- Message-level: negative amounts, duplicate message_ids (idempotency B25), replay across tenants.
- Streaming: long-lived streams w/o per-message authZ → subscribe/dump other-tenant events (B31).

## R-3 Proof standards
- Save `grpcurl` requests/responses verbatim into `evidence/F-XX/stepN_*_RAW.txt`, protos into `map/openapi_specs/grpc/`, update manifest. Relay-style global IDs, timestamps, and ids are IDOR seeds for B03.

---

## Deliverables (both batteries)
- Schema files under `map/openapi_specs/`, operation inventory in `map/endpoints_full.txt` (methods+args).
- Hits recorded with mandatory labels + evidence; traps into `state/trap_index.json`; progress into `state/bible_progress.json`.

> **Mantra:** GraphQL/gRPC ship their schema if you ask nicely — and their auth flaws if you ask rudely with roles.
