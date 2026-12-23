# MANIFEST - SUPERAGENT SHARE BUNDLE

Built by `build_superagent_bundle.py` from the live Hermes install.
Everything here is **scrubbed**: no credentials, no operator identity, no
machine-specific absolute paths, no engagement data.

- indexed files: <!--COUNT:indexed_files-->5785<!--/COUNT-->
- skill dirs: <!--COUNT:skill_dirs-->3<!--/COUNT-->
- total bytes: see `INDEX.md` (informational; the byte total changes when the
  number itself is written into a file, so it is not stamped into prose)

## 1. What is inside

| Component | Source | Purpose |
|---|---|---|
| `skills/superagent/` | `skills/superagent/superagent` | Hermes-adapted engine: `SKILL.md`, `references/`, `scripts/` (router, triage, secret_tripwire, swarm, team routing, ...) |
| `skills/superagent-v7/` | `skills/autonomous-ai-agents/superagent-v7` + `skills/superagent-v7` | V7 IRONCLAW: skill entry point, `references/m*.md` + `sk*.md` playbooks, and `pack/` (AGENTS.md router, SOUL.md, tools, drills, formal-verification labs, bug-report study corpus) |
| `skills/superagent-v10/` | `skills/superagent-v10` | V10 delta: SKILL.md, 7 references, 9 docs, pack tests |
| `toolkit/scripts/` | `AppData/Local/hermes/scripts` | 14 runnable V10 tools (scope gate, payload gen, report builder, orchestrator, ...) |
| `toolkit/payloads/` | `scripts/sa10_payloads` | payload sets consumed by `payload_gen.py` |
| `toolkit/workflows/` | `AppData/Local/hermes/workflows` | workflow recipes + generated router keyword index |

## 2. Credential scrub

Method: **shape + context**, not a remembered-literal grep. Every text file in
the staged tree was rewritten before zipping. Rules applied:

- PEM private-key blocks (whole block, BEGIN..END) -> replaced
- provider token shapes: GitHub (`ghp_`/`gho_`/... and `github_pat_`), AWS access
  key ids, Slack, OpenAI, Anthropic, Google API keys, Telegram bot tokens,
  Discord webhooks, JWTs
- 64-hex EVM private keys
- env-style assignments whose **variable name** contains a secret word
  (KEY/TOKEN/SECRET/PASS/PWD/AUTH/CRED/PRIVATE/SESSION/COOKIE/WEBHOOK/
  SIGNATURE/MNEMONIC/SEED) and whose value is not a placeholder
- every email address -> `[email-redacted]`
- operator identity strings -> `Operator` / `operator@example.invalid`
- machine-specific absolute paths (`C:\Users\...`, `D:\data hermes\...`) ->
  `[USER_HOME]/`, `[DATA_DIR]/`

Scrub hits by rule (this build):

| rule | hits |
|---|---|
| aws-access-key | 4 |
| email | 21 |
| env-assign | 10 |
| evm-nonkey-kept | 410 |
| evm-private-key | 5 |
| identity | 195 |
| jwt | 3 |
| py-literal | 2 |
| wslpath | 4 |

## 3. Post-scrub verification scan

The shipped tree was re-scanned with the same detectors after scrubbing.

| verdict | value |
|---|---|
| files scanned | 5758 |
| residual secret hits | **0** |

none - 0 hits

## 4. Deliberately excluded

| Excluded | Reason |
|---|---|
| `.env`, `credentials.json`, `google_token.json`, `treasury.jsonl` | live credentials / account state |
| `audit/out/`, `tools/out/`, `*/cache/`, `__pycache__/` | build artifacts, not source |
| `*.zip`, `*.7z`, `*.tar.gz`, binaries, media | archives and non-text payloads |
| `reports/`, `memory/`, `logs/` (pack runtime dirs) | engagement findings and session state |
| `arcadia-donate-inflation/` | a real engagement's PoC + report |
| `SKILLS.lock` | SHA manifest of the source tree; stale after scrubbing |
| `USER.md` | shipped as a **blank template** instead of the operator profile |
| `hermes/scripts/` (all pipeline scripts) | they point at this machine's paths and state; the V10 toolkit is the portable subset |

## 5. Known limitations (honest)

- `skills/superagent-v7/pack/tools/` keeps its `lib/forge-std` copies (needed for
  the foundry drills) but the vendored `.git` metadata is stripped.
- The `bug-report-study` corpus (public disclosed reports) is large; it is
  reference material only, and every email in it was redacted.
- `selfcheck.py` checks the *source* Hermes layout (19 pipeline scripts). On a
  machine that installed only this bundle it will report missing scripts; that
  is expected, and `verify.sh` is the portable check.
- `workflow_runner.py` resolves skill names against the **installed** skills
  tree, so recipes that name skills outside this bundle resolve only if the
  receiving agent already has them.

## 6. Re-verify

```bash
unzip -q SUPERAGENT-SHARE-v1.zip -d /tmp/x && cd /tmp/x/SUPERAGENT-SHARE-v1
bash verify.sh
python _gen_index.py --check
```

Both must exit 0 on the receiving machine.
