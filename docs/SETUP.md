# Setup — autonomous bug-bounty stack on a Hermes VPS

From "Hermes installed" to "running 100% autonomously for days".

## 0. Prerequisites
- Hermes Agent installed, with a model configured (`hermes model`). The stack is
  model-agnostic — any provider Hermes supports works.
- `python3` on PATH (`bb_state.py` is stdlib-only).
- Docker on the VPS for the recommended sandbox (strongly advised).
- Node/npx for the browser MCP (SPA/login/DOM-XSS audits).
- For SuperElit deep-audits: its web3/APK toolchain (`skills/superelit-v3/scripts/setup-vps.sh`).

## 1. Install
```bash
git clone <this-repo> otonom-bughunt && cd otonom-bughunt
./install.sh
```
This copies every skill into `~/.hermes/skills/` and `bb_state.py` into
`~/.hermes/bb-tools/`. Confirm Hermes sees them:
```bash
hermes skills list | grep -E 'autonomous-runner|bb-orchestrator|superelit-v3'
# or: hermes skills check
```

## 2. Configure for unattended operation (the important part)
By default Hermes **stops** in unattended contexts (cron/unattended/one-shot
approvals all default to `deny`). Merge the keys from
`config/hermes-autonomous.config.yaml` into `~/.hermes/config.yaml`:

- `approvals.cron_mode: approve`
- `approvals.unattended_mode: approve`
- `approvals.single_query_mode: approve`
- `terminal.backend: docker` (sandbox — dangerous-cmd checks are contained)
- keep `approvals.deny`, the hardline blocklist, and
  `security.allow_private_urls: false` as your always-on safety floor.

Also merge the `mcp_servers:` block from `config/config.mcp.example.yaml`
(Playwright browser MCP) for SPA/login/DOM audits.

Two postures:
- **Recommended:** `approvals.mode: smart` + Docker backend + the three gates =
  `approve`. Unattended, but still contained.
- **Max autonomy:** also set `approvals.mode: off` (full yolo). Only on a
  disposable sandbox you don't care about.

Validate a representative command:
```bash
hermes approvals test --tool terminal --args '{"command":"curl -s https://api.example.com"}'
```

## 3. Secrets (recon API keys, etc.)
Put API keys in `~/.hermes/.env` (chmod 600), **never** in config.yaml or scope.
Reference them from skills via `required_environment_variables`. `bb_state.py`
itself needs no secrets.

## 4. Create an engagement (via the spine's state engine)
```bash
BB="python3 ~/.hermes/bb-tools/bb_state.py"
$BB init --target acme --goal "Account takeover on any acme.com property"
# Fill scope from the program policy page (default-deny; add every allow + deny):
$BB add-scope --target acme --kind allow --value "*.acme.com"
$BB add-scope --target acme --kind deny  --value "admin.acme.com"
$BB add-goal  --target acme --text "IDOR / privilege escalation in billing"
$BB overview  --target acme          # verify
```
> Don't guess scope — take it from the program. If policy can't be obtained, do
> not launch against that target.

The simplest path is to let the agent do steps 4+ for you: launch
`autonomous-runner` (step 6) and it runs `init` / `add-scope` / `add-goal` from
the program policy during its first tick, per the `bb-orchestrator` init
section.

## 5. Browser & toolchain (optional, per target class)
- SPA / OAuth / DOM-XSS → the Playwright MCP from step 2 is enough.
- web3 / smart-contract / APK deep-audit → run SuperElit's installer once:
  `bash ~/.hermes/skills/superelit-v3/scripts/setup-vps.sh` (installs Foundry,
  Slither, Mythril, jadx/apktool, etc.).

## 6. Launch — see `RUNBOOK.md`
- **Cron** (best for days-long, survives reboots) — §Runbook A.
- **Goal** (`/goal`, intensive within-session burst) — §Runbook B.
- **Loop** (`/loop … --forever`) — §Runbook C.

## 7. Keep the daemon alive
```bash
hermes gateway install              # user service
# or on a server:  sudo hermes gateway install --system
```
Jobs live in `~/.hermes/cron/jobs.json` and survive restarts and `hermes update`.

## Safety checklist (do not skip)
- [ ] `terminal.backend: docker` (or another sandbox).
- [ ] `security.allow_private_urls: false`.
- [ ] Gateway not running as root; `~/.hermes/.env` is chmod 600.
- [ ] Scope filled and verified with `bb_state.py overview` BEFORE launch.
- [ ] You are authorised on every program you load. Out of scope = never touch.
- [ ] IKONA ships live payloads and exploit scripts (`skills/ikona/IKONA_PAYLOADS`,
      `IKONA_EXPLOIT_SCRIPTS`) — offensive material. Run only against in-scope
      targets you are permitted to test, non-destructively.
