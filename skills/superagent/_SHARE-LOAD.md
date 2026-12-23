# LOAD ORDER - SUPERAGENT SHARE BUNDLE

Read this first. This bundle is the SUPERAGENT stack (V7 pack + V10 toolchain +
Hermes-adapted skills) **scrubbed of every credential, operator identity and
machine-specific path**, packaged for another agent on another machine.

## 1. Install (one command)

```bash
unzip SUPERAGENT-SHARE-v1.zip
cd SUPERAGENT-SHARE-v1
bash load_bundle.sh          # installs skills + toolkit, then runs the self-test
```

Override targets:

```bash
SKILLS_DIR=/path/to/skills SCRIPTS_DIR=/path/to/scripts bash load_bundle.sh
```

`load_bundle.sh` **never overwrites**: a skill or script that already exists is
reported as `[~]` and left alone.

Self-test only: `bash verify.sh` (exit 0 = healthy on this machine).

## 2. Load order

| # | File | What it gives you |
|---|------|-------------------|
| 1 | `skills/superagent/SKILL.md` | Hermes-adapted engine: scripts + references, boot sequence |
| 2 | `skills/superagent-v7/SKILL.md` | V7 IRONCLAW skill entry point + `references/m*.md`, `sk*.md` playbooks |
| 3 | `skills/superagent-v7/pack/AGENTS.md` | The V7 brain: router, keyword weights, team hierarchy, autonomous triggers |
| 4 | `skills/superagent-v7/pack/SOUL.md` | Execution doctrine |
| 5 | `skills/superagent-v10/SKILL.md` | V10 delta: scope gate, payload gen, report builder, orchestrator |
| 6 | `toolkit/scripts/` | 14 runnable V10 tools (see table below) |
| 7 | `toolkit/workflows/` | Named multi-skill recipes (`workflows-hermes.json` etc.) |
| 8 | `toolkit/payloads/` | Payload sets used by `payload_gen.py` |
| 9 | `MANIFEST.md` | What was included, what was excluded and why, scrub evidence |
| 10 | `INDEX.md` | Every file in the archive with its size |

## 3. Golden rules (non-negotiable)

1. **Scope first.** `bounty_gate.py` / `scope_parser.py` are the legal wall.
   Ambiguity means `HUMAN_CONFIRM`, never "proceed". Never bypass the gate.
2. **One brain.** Drive the pipeline from the router (`AGENTS.md`), not from
   individual scripts, except when debugging.
3. **Tools, not curl.** Every attack step runs through the toolchain and writes
   evidence to disk. `curl` is the last resort, not the tool.
4. **No overclaim.** A finding is a candidate until it is reproducible and the
   impact is demonstrated with real data. Lead != finding.
5. **Preserve the record.** Write findings, evidence and verdicts to disk as
   you go; the reports are the deliverable.

## 4. Toolchain (toolkit/scripts)

| Tool | Use |
|---|---|
| `scope_parser.py` | deterministic host -> IN / OUT / UNKNOWN against wildcard scope lists |
| `bounty_gate.py` | the authorization gate (PASS / HUMAN_CONFIRM / FAIL) |
| `bounty_discovery.py` | passive bug-bounty program discovery + scoring |
| `hunt_orchestrator.py` | discover -> qualify -> gate -> plan |
| `autopilot.py` | one budget-capped tick of the autonomous loop |
| `payload_gen.py` | payload sets + encoders (url, double-url, base64, html-entity, unicode) |
| `recon_engine.py` | phased recon plan (passive -> active -> content) |
| `report_builder.py` | CWE + CVSS 3.1 vector + report skeleton per class |
| `cve_mapper.py` | fingerprinted tech -> curated CVEs worth verifying |
| `cost_estimator.py` | token / USD estimate before a long run |
| `skill_router.py` | deterministic request -> skill routing |
| `workflow_runner.py` | named multi-skill recipes, validates every step resolves |
| `selfcheck.py` | health check of the installed stack |
| `skill_scaffold.py` | create a new skill and refresh the router index |

## 5. Layout

```
SUPERAGENT-SHARE-v1/
  LOAD.md              <- you are here
  MANIFEST.md          <- inventory + exclusions + scrub evidence
  INDEX.md             <- generated file map
  EVIDENCE.md          <- raw command output of the build + self-test
  load_bundle.sh       <- installer (non-destructive)
  verify.sh            <- self-test
  _gen_index.py        <- regenerates INDEX.md and the live counts
  skills/
    superagent/        <- Hermes-adapted engine (SKILL.md + references + scripts)
    superagent-v7/     <- V7 skill (SKILL.md + references) + pack/ (AGENTS.md, tools, drills)
    superagent-v10/    <- V10 skill (SKILL.md + docs + references + tests)
  toolkit/
    scripts/           <- 14 runnable V10 tools
    payloads/          <- payload sets
    workflows/         <- workflow recipes + router keyword index
```

Counts in this file are generated - see `<!--COUNT:indexed_files-->5785<!--/COUNT-->`.
Run `python _gen_index.py` after editing anything, and `python _gen_index.py --check`
to assert the docs still match disk.

## 6. What was removed (and why)

See `MANIFEST.md` for the full list with reasons. Short version: credentials,
tokens, private keys, operator identity, machine-specific paths, session
databases, browser profiles, engagement findings and build artifacts
(`out/`, `cache/`, `__pycache__/`) are **not** in this bundle.
