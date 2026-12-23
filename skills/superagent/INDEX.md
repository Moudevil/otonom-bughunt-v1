# SUPERAGENT (IRONCLAW) — merged as library + toolkit (not a second engine)

SUPERAGENT is your own full autonomous-agent framework. In this repo it is
**merged as a knowledge/technique library + an optional toolkit**, *not* run as a
second orchestrator. The one operational spine stays **Bijibyte**
(`bb-orchestrator` + `bb_state.py`); running SUPERAGENT's engine *and* Bijibyte at
once would duplicate the loop, the scope-gate and the reporter — exactly what we
avoid. SUPERAGENT's skills/labs are kept as **on-demand technique references +
callable tools**, and its **SOUL/IDENTITY persona IS kept as the working style**
(decisive, default-GO, no hand-wringing). Two things still hold: the **only engine
is Bijibyte** (SUPERAGENT's autopilot is not run), and the one non-removable guard
is the **Authorization Gate** — in-scope/authorized, non-destructive, legal (see
`../autonomous-runner/references/autonomy-policy.md` + `validation-methodology.md`;
SUPERAGENT's own SOUL calls this "the one seatbelt"). Every SUPERAGENT entrypoint
SKILL.md is `disable-model-invocation: true` so the router cannot auto-pick a second
engine.

Full altitude model: `../autonomous-runner/references/fusion-map.md`.

## What's here

| Path | What | How it's used |
|---|---|---|
| `v10/` | **V10 IRONCLAW** pack (canonical): `SKILL.md` (reference index, `disable-model-invocation` — NOT an entrypoint), `AGENTS.md` router, `SOUL.md`/`IDENTITY.md` doctrine, **158 on-demand skills** under `v10/skills/<NN-category>/<name>.md`, `v10/tools/` (autopilot, bounty_discovery, bounty_gate, payload/report builders), `v10/workflows/`, `v10/hermes-bridge/` | Skills loaded **on demand** by intent (like IKONA). Doctrine read as reference. |
| `engine/` | SHARE's Hermes-adapted `superagent` engine: router, triage, secret_tripwire, swarm, team routing (`references/`, `scripts/`) | Reference for routing/triage ideas; not a second live router. |
| `v7/` | **V7 IRONCLAW** corpus: `references/` (m*/sk* playbooks), `pack/` (AGENTS/SOUL, tools, drills, **audit + flash-arb Foundry labs**, **bug-report study corpus** of past contest reports) | Deep web3/audit knowledge + study corpus. Vendored `forge-std` was removed — `forge install foundry-rs/forge-std` in a lab to build. |
| `toolkit/` | 14 portable V10 tools (`scripts/`), payload sets (`payloads/`), workflow keyword maps (`workflows/`) | Optional helpers. Where they overlap the spine (scope gate, report builder), **the spine is canonical** — use these only as alternatives. |
| `_SHARE-MANIFEST.md`, `_SHARE-LOAD.md` | provenance of the SHARE bundle | reference only |

## Anti-duplicate rules for SUPERAGENT

- **One engine only.** Do NOT start SUPERAGENT's autonomous loop / autopilot
  alongside `autonomous-runner` + `bb-orchestrator`. Autonomy = `autonomous-runner`;
  state = `bb_state.py`; verify = `bb-verifier`; report = `bb-reporter`. All
  `superagent*` entrypoints are `disable-model-invocation` (reference-only).
- **Persona/SOUL sets the working style — kept, not cut.** SUPERAGENT's decisive
  "default-GO, no hand-wringing" posture stays. The one hard limit that always
  applies is the **Authorization Gate**: in-scope/authorized targets only,
  non-destructive, legal, respect rate limits
  (`../autonomous-runner/references/autonomy-policy.md` + `validation-methodology.md`).
- **`hermes-crypto-agent` is OFF.** Its copies (engine/, v10/, v7/pack, v7/references)
  are a wallet/trading toolkit that handles private keys and moves real funds — OUT
  OF SCOPE for authorized bug-bounty, marked `disable-model-invocation`. Never
  auto-trigger it; use only if the operator explicitly asks for an on-chain op.
- **Skills = on-demand knowledge.** V10's 158 skills and V7's playbooks join the
  breadth/depth knowledge pool with IKONA (breadth) and SuperElit (web3/depth).
  Load the one whose intent matches; don't preload.
- **Tools that duplicate the spine** (SUPERAGENT scope-gate / report-builder /
  orchestrator in `v10/tools` + `toolkit/scripts`) are kept as **alternatives**,
  not parallel active paths. Findings always land in `bb_state.py`.
- **Web3 depth:** V7 Foundry labs + `.sol` drills complement `superelit-v3`
  (both depth) — pick one per task, record results to `bb_state.py`.
- **hermes-bridge** (`v10/hermes-bridge/adapter.py`): reference for Hermes-native
  web3 ops (swap/bridge/mint/deploy). Use only in scope, non-destructive.

## When to reach for SUPERAGENT over IKONA/SuperElit
- Need a crisp **router/doctrine** or **monetization/engineering** playbook → V10 skills.
- Deep **smart-contract / DeFi** audit with Foundry labs + study corpus → V7 `pack/`.
- Otherwise default to IKONA (breadth) + SuperElit (web3/formal depth).
