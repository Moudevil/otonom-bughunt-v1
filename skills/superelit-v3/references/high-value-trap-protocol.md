---
name: high-value-trap-protocol
description: >-
  Zero-skip protocol. Any structural rejection or validation signal (400/415/417/422, "INVALID FORMAT", "MISSING TOKEN", enum/type errors, redirects) is a HIGH-VALUE TRAP, not a dead end. It means the server has a schema - your job is to recover it and exploit the endpoint. Skipping a trap without a logged reason is a workflow failure.
tags:
  - critical-thinking
  - validation-errors
  - schema-recovery
  - anti-skip
  - methodology
---

# 🪤 HIGH-VALUE TRAP PROTOCOL (NEVER SKIP A 400 INVALID FORMAT)

**Core rule:** A structured error is the server admitting *“you touched something real — you just don’t know the format yet.”*
This is **attack-surface recon disguised as an error message**.

The skip that loses Critical findings:
- Agent A: `400 INVALID FORMAT` → skip → finds nothing.
- Agent B: *“What format is it expecting?”* → recovers schema → exploits backend → Critical PII dump.

From now on: **every trap below triggers a Mandatory Pivot Run (MPR).**
If you skip one without writing a reason in `state/trap_skip_log.md`, it is a protocol violation that must be surfaced at the phase gate.

---

## 🚩 TRAP SIGNALS (auto-flag — MPR is mandatory before continuing)

| Signal | Class | Why it's gold |
|---|---|---|
| `400` + body/text: `invalid format`, `bad request`, `unexpected type`, `is required`, `must be`, `not a valid`, `schema`, `validation`, `unknown field`, `expected [`, enum dumps | STRUCTURAL 400 | Server parses structured input; a schema exists and is recoverable. |
| `415 Unsupported Media Type` | CONTENT-TYPE TRAP | There IS an accepted content type; wrong CT hides whole backend logic branches (XML, multipart, protobuf, JSON:API, GraphQL). |
| `417` / auth-adjacent: `missing token`, `invalid token`, `missing signature`, `job_id required` | TOKEN/FORMAT TRAP | Hidden internal APIs often gate on a parameter whose format you can infer or obtain elsewhere. |
| `422 Unprocessable Entity` with field paths/messages | STRUCTURAL 422 | Input was PARSED and rejected on semantics → perfect map for mass assignment & IDOR. |
| `301/302` to `/v2/`, `/internal/`, `/admin/`, or new host; `errorId` / `correlationId` in responses | MIGRATION TRAP | Endpoint moved; old vulns often survive on the new path (retest everything). |
| `500/502/503` revealing stack traces or internal names | VERBOSITY TRAP | Leaks internal IDs, job names, S3 keys, SQL columns, queue topics — feed into recon indexes. |

Detection rule: while hunting, grep every response for the pattern set above. Any match → register the endpoint in `state/trap_index.json`:

```json
{"endpoint": "POST /api/v1/jobs/{id}/export", "signal": "400 invalid format: job_id", "ptr_raw": "evidence/traps/export_step1_RAW.txt", "schema_recovered": false, "exploit_result": null}
```

---

## 🛠️ MPR — MANDATORY PIVOT RUN (per trapped endpoint)

Run in order. Log every step in `state/trap_log.md`.

### MPR-1 — RECOVER THE SCHEMA (turn 400 into a valid request)

1. **Read the FULL response, not the status code.**
   - Save raw request+response to `evidence/traps/<endpoint-slug>_step1_RAW.txt`.
   - Look for: `error.fields`, `errors[].path`, `"missing property X"`, `required:[...]`, `expected type`, `pattern`, `enum:[...]`. These are the schema leaking.
2. **Build up from minimal input.**
   - Start `{}` → note the first required field → add it → repeat. One field at a time.
   - Try camelCase AND snake_case for the same concept (`userId` vs `user_id`).
3. **Use the API spec if one exists (P2).**
   - If the endpoint appears in any `openapi.json`/`swagger.json`, take field names and types EXACTLY from the spec. Never guess when the server published the answer.
4. **Mine the frontend (P1).**
   - Search `recon/js_bundles/` for the endpoint path or parameter name — the request serializer in JS usually shows the exact body shape.
5. **Mine captured traffic (P2.5).**
   - Search `recon/traffic_auth_requests.jsonl` for the same endpoint with a real body; replay with your session and mutate.
6. **Try structural dialects.**
   - JSON:API: `{ "data": { "type": "...", "id": "...", "attributes": {...} } }`
   - GraphQL: `{ "query": "...", "variables": {...} }`
   - RPC-ish: `{ "id": "<uuid>", "fields": ["..."] }`
   - If 415: matrix through `application/json`, `application/x-www-form-urlencoded`, `multipart/form-data`, `application/xml`.
7. **Use error text as a dictionary.**
   - Tokens like `job_id`, `type:"kyc_doc"`, `export_id` become candidate field names and cross-endpoint pivots (search for where these values are issued).

**Output:** a working request template (400 → 2xx or meaningful 4xx business error), recorded in `state/trap_log.md`, and `schema_recovered: true` in `state/trap_index.json`.

### MPR-2 — HUNT ON THE RECOVERED ENDPOINT

1. Immediately apply the relevant Bible(s) (`references/bibles/BIBLE-*.md`) per the endpoint's purpose:
   - Data/export → Bible 01/03/31. Auth/token → 02/22/23. Payment → 35/25/14. Admin action → 17/18/33.
2. If purpose is unclear: treat as data-leak candidate — list, filter, sort, export, pagination abuse.
3. Harvest new IDs/tokens the endpoint issues (`job_id`, `upload_id`) into `map/idor_candidates.txt` and `state/recon_index.json` → re-run relevant Bibles (recursion rule).

### MPR-3 — STILL STUCK → PIVOT LADDER

Only after MPR-1 + MPR-2 are exhausted, climb `references/pivot-ladder-and-deepen-sweep.md`:

- Rung 1: payload mutation (encoding, HPP, method switch, CT switch).
- Rung 2: variant endpoint (`/v1/x` → `/v2/x`, `/api/internal/x`, `x.json`, trailing slash).
- Rung 3: change class (NoSQL operators, prototype pollution, SSTI markers inside recovered fields).
- Rung 8: chain with existing findings (use leaked IDs/tokens to satisfy the required format).
- Rung 10: recon revisit (re-grep ALL JS/specs/WSDL for this host).

Log every attempt in `recon/wall_log.md`. Mark BLOCKED only after MPR + honest rungs.

---

## 📜 ZERO-SKIP ACCOUNTABILITY

- `state/trap_index.json` — machine-readable registry of every trap: endpoint, signal, ptr_raw, schema_recovered, exploit_result.
- `state/trap_log.md` — narrative of each MPR (steps tried, schema recovered, result).
- `state/trap_skip_log.md` — any trap you consciously bypass: endpoint, signal, reason, next hypothesis. **"Forgot" is a workflow failure and must be reported in the phase gate.**

Phase-gate integration (P3.CHECKPOINT addition):
> Every structural-error endpoint discovered in P1–P3 has an MPR entry in `state/trap_index.json`. Any skipped trap is justified in `state/trap_skip_log.md`. If not — HUNT IS NOT DONE.

---

## 🎯 WHY THIS WORKS (the exact case that motivated this skill)

- Target returns `400 INVALID FORMAT` on some endpoint.
- Lazy pass = skip. Nothing found.
- MPR pass = recover `{"job_id": "<uuid>", "fields": [...]}` → job_id obtained from metrics/listing endpoint → run export → **Critical PII dump**.
The skill difference isn't cleverness. It's a protocol that forbids walking past the server's confession.

> **Mantra:** A 400 is the server showing you the shape of a hidden API. Don't skip — extract the shape.
