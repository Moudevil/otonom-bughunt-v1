---
name: ikona
description: "IKONA — primary web/app technique & payload library, loaded on demand. The SINGLE entry point for hunting a vulnerability class (XSS, SQLi, SSRF, IDOR/BOLA, auth/session, business-logic, file upload, SSTI, deserialization, XXE, SAML/SSO, host-header, request smuggling, prototype pollution, GraphQL, JWT, CORS, cache poisoning, race conditions, and more): read skills/ikona/INDEX.md, then load the ONE matching hunt playbook, technique reference, payload set, or wordlist by path. The ~200 sub-skills are reference-only (not auto-invoked); enter here."
---

# IKONA — one door to the technique & payload library

This is the **single entry point** for IKONA. The ~200 IKONA sub-skills
(`IKONA_BUGHUNTER/hunt-*`, `IKONA_HACKSKILLS/*`, single-topic packs) are marked
`disable-model-invocation: true` so the router isn't flooded with choices — they
are **reference files you open by path**, routed from here.

## How to use (per intent)

1. **Open the map:** read `skills/ikona/INDEX.md` — it lists every hunting
   playbook, technique reference, payload category, and wordlist with its path.
2. **Pick the lowest-altitude file that answers the intent:**
   - Hunting a class blackbox → `IKONA_BUGHUNTER/hunt-<class>/` (playbook).
   - Need technique depth → `IKONA_HACKSKILLS/<technique>/`.
   - Need payloads → `IKONA_PAYLOADS/<category>/`; wordlists → `wordlists/`.
   - Stack/topic pack (Laravel, Next.js, Supabase, API gateway, BaaS, Turnstile,
     business-logic) → the matching `IKONA_*` folder.
3. **Load ONE playbook + at most one technique reference per intent.** Don't
   preload the library — that's what keeps each autonomous tick cheap.
4. Everything IKONA suggests is a **hypothesis**, not a finding, until it passes
   `bb-verifier` / SuperElit P4.

## Boundaries

- Authorized, in-scope targets only; respect the program's scope (`allow`/`deny`)
  and rate limits; **non-destructive** (no DoS, no data destruction/exfiltration
  beyond a minimal PoC).
- IKONA is breadth. For code/smart-contract/formal depth, hand off to
  `superelit-v3` (and record findings in `bb_state.py`).

Navigator: **`skills/ikona/INDEX.md`**. Altitude/ownership: see
`../autonomous-runner/references/fusion-map.md`.
