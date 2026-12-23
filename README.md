# otonom-bughunt — Autonomous Bug-Bounty Stack for Hermes

A fused **Hermes Agent** stack that runs bug-bounty engagements **100% autonomously**
— recon → hunt → verify → report — for hours or days, **without ever stopping to
ask you questions**. It is model-agnostic (any model Hermes is pointed at) and it
merges three frameworks into one non-duplicated system:

| Layer | What it is |
|---|---|
| **Spine (execution)** | **Bijibyte** — `bb-orchestrator` → `bb-worker` → `bb-verifier` → `bb-reporter`, multi-agent via `delegate_task`, with **`bb_state.py`** (SQLite knowledge-graph) as the single source of truth, plus spine-side audit modules (web2 / web3 / protocol / mobile / crypto / toolchain). |
| **Technique library (breadth)** | **IKONA** (`skills/ikona/`) — ~200 technique skills: 83 `hunt-*` bounty playbooks + 102 HACKSKILLS technique references + a 72-category payload bank + exploit-script templates + wordlists. **One invokable door** (the `ikona` skill); the ~200 sub-skills are `disable-model-invocation` reference-only, opened by path so the router sees one IKONA entry, not 201. Navigator: `skills/ikona/INDEX.md`. |
| **Attack-brain + deep-audit (depth)** | **SuperElit V3.2** — the VHS P0–P6 evidence-first pipeline + 37 bibles, 10 batteries, toolchain and web3 PoCs. Used when IKONA isn't deep enough, and as a full *deep-audit pipeline* for source code / smart contracts / mature fintech. |
| **Doctrine + web3 labs** | **SUPERAGENT IRONCLAW** (`skills/superagent/`) — your own agent framework, merged as a **library** (V10's 158 skills, V7's Foundry audit labs + study corpus, a 14-tool toolkit). Its *engine is not run* — one engine only (see below). Navigator: `skills/superagent/INDEX.md`. |
| **Autonomy** | **`autonomous-runner`** — the never-stop loop + Hermes `cron`/`goal` launch recipes + approvals config that make the whole thing run unattended for days. |
| **Program discovery** | **`program-discovery`** (`scripts/discovery.py`) — finds *fresh self-hosted* VDP/bounty programs (not platform-hosted), parses policy/scope, then **asks you** per program: hunt now / queue / skip. The one deliberately human-in-the-loop skill; never auto-hunts. |
| **Tools** | `tools/` — standalone helpers, e.g. `tools/turnstile/` (Cloudflare Turnstile solver). |

> **One engine only.** SUPERAGENT is itself a full autonomous agent; to avoid
> duplicate loops/scope-gates/reporters it is merged as a *library*, and its
> engine/autopilot is **not** started alongside `autonomous-runner` +
> `bb-orchestrator`. Autonomy, state, verify and report stay with the spine.

The four layers sit at **different altitudes** (orchestration → worker module →
hunting playbook → technique reference → payload → deep-audit), so a topic like
SQLi can appear in several without being a duplicate. See
`skills/autonomous-runner/references/fusion-map.md`.

> **Who-does-what, so nothing is duplicated:**
> `skills/autonomous-runner/references/fusion-map.md`.

## Why it doesn't stop

Hermes keeps an agent working via **Persistent Goals** (`/goal`, a judge
auto-continues each turn), **`/loop … --forever`**, and **Cron** (a fresh session
per tick). All of them pause the instant the agent turns to the user. So the
`autonomous-runner` is built around one contract:

> **Never end a turn with a question or a menu.** Pick the safest in-scope
> default, log it (`bb_state.py add-fact … --tag DECISION`), and keep going. A
> blocker blocks *one work item*, never the mission.

Durability comes from keeping **all state on disk** in `bb_state.py`
(`~/.hermes/bb-workspaces/<target>/state.db`): scope, goals, assets, intents,
facts, findings. A fresh cron session — even after a reboot — re-orients from
disk and continues exactly where the last one stopped.

## Layout

```
skills/
  autonomous-runner/        # never-stop loop + cron/goal launch + fusion glue
    references/ (autonomy-policy, fusion-map, validation-methodology, reporting-methodology)
  program-discovery/        # find fresh self-hosted VDP/bounty programs, then ask (hunt/queue/skip)
    scripts/discovery.py    # catalog + sources (disclose.io, security.txt, crt.sh, shodan/censys/fofa/github)
  bb-orchestrator/ bb-worker/ bb-verifier/ bb-reporter/   # Bijibyte spine
  web2-* web3-* protocol-* mobile-* crypto-* flagship-toolchain   # Bijibyte audit modules
  ikona/                    # IKONA library — one door (ikona/SKILL.md) + ~200 reference skills + payloads + wordlists
    INDEX.md                # navigator for the library
  superelit-v3/             # SuperElit V3.2 (VHS pipeline + bibles + batteries + toolchain)
  superagent/               # SUPERAGENT IRONCLAW (v10 + engine + v7 labs + toolkit), as a library
    INDEX.md                # navigator + one-engine rule
tools/
  bb_state.py               # the one state engine → installs to ~/.hermes/bb-tools/
  turnstile/                # Cloudflare Turnstile solver (cfsolve) — scripts + profile + binary
config/
  hermes-autonomous.config.yaml   # approvals + sandbox + never-stop keys
  config.mcp.example.yaml         # Playwright/browser MCP
docs/
  SETUP.md   RUNBOOK.md
install.sh
```

## The engagement pipeline

```
bb-orchestrator  plan + delegate            (auth-first, breadth then depth, escalate)
   → bb-worker    execute one intent         (Bijibyte domain skills + SuperElit bibles)
   → bb-verifier  independent A/B repro       (confirm / false-positive / duplicate / inconclusive)
   → bb-reporter  submit-ready report         (only CONFIRMED findings)
```

Validation and reporting depth come from the merged **Ray** methodology
(`autonomous-runner/references/validation-methodology.md` &
`reporting-methodology.md`) plus SuperElit's P4 evidence standard and P5/P6
triage — all feeding the one operational verifier/reporter, never a second
parallel path.

## Quick start

```bash
./install.sh                              # skills → ~/.hermes/skills, bb_state.py → ~/.hermes/bb-tools
# merge config/hermes-autonomous.config.yaml + config/config.mcp.example.yaml into ~/.hermes/config.yaml
hermes gateway install
hermes cron create "every 10m" \
  "Advance the autonomous bug-bounty engagement for program acme by one step per the autonomous-runner skill. ORIENT from bb_state.py first. Never ask questions; safe in-scope defaults only; log and keep going." \
  --skill autonomous-runner --name bb-acme
```
Full instructions: **docs/SETUP.md** and **docs/RUNBOOK.md**.

## The state engine (`bb_state.py`)

Per-target SQLite knowledge-graph at `~/.hermes/bb-workspaces/<target>/state.db`.
Commands: `init`, `add-scope`, `add-goal`, `prove-goal`, `add-asset`,
`mark-tested`, `list-untested`, `add-intent`, `update-intent`, `add-fact`,
`add-finding`, `verify-finding`, `list-findings`, `overview`, `export-report`.
Scope is `allow`/`deny` (default-deny); the agents never eyeball scope, they ask
`bb_state.py`.

## Safety & authorisation

For **authorised** testing only (programs you are permitted to test). Enforced by
design: default-deny scope; non-destructive only (no DoS/stress, no data
destruction/exfiltration beyond minimal PoC); program rate limits; a Docker
sandbox and `security.allow_private_urls: false` (anti-SSRF / metadata). You are
responsible for only loading programs you are authorised to test.

## Requirements

- Hermes Agent (any configured model) on a VPS.
- `python3` (bb_state.py is stdlib-only). Docker recommended for the sandbox.
- Node/npx for the browser MCP (SPA/login/DOM-XSS audits).
- Target toolchains as needed by SuperElit (its `setup-vps.sh` installs web3/APK
  tooling); not required for basic web2 hunting.

## Adding your own skills later

Drop a new technique skill at `skills/<name>/` (flat, Bijibyte convention) and
tell the worker to load it for the matching target class. Don't add a second
orchestrator/state/verifier/reporter — extend the canonical ones or add
knowledge references. See `fusion-map.md` → "Menambah skill baru".

---

Bijibyte and SuperElit are kept **verbatim**; the fusion is done entirely in
`autonomous-runner` + docs, so each framework stays independently usable.
