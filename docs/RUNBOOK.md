# Runbook — launching, watching, stopping

`BB` below = `python3 ~/.hermes/bb-tools/bb_state.py`

The autonomy entry point is the **`autonomous-runner`** skill. It drives the
Bijibyte spine (`bb-orchestrator` → worker → verifier → reporter) and pulls in
SuperElit knowledge; `bb_state.py` holds all state.

## A. Cron-driven campaign (recommended — runs for days, survives reboots)

Each tick is a fresh Hermes session that loads state from disk, does one bounded
step, writes state back, and exits. Chained together they form a multi-day
campaign with no giant context and no turn-budget wall.

```bash
hermes gateway install      # once; keeps the scheduler alive across reboots

hermes cron create "every 10m" \
  "Advance the autonomous bug-bounty engagement for program acme by one step per the autonomous-runner skill. ORIENT from bb_state.py first. Never ask questions; pick safe in-scope defaults, log them, and keep going." \
  --skill autonomous-runner --name "bb-acme"
```
- Interval guidance: `every 10m` is a sane default; tighter = faster + costlier.
- Requires `approvals.cron_mode: approve` (SETUP §2), else every tick stalls.
- The runner delegates to `bb-orchestrator`/workers itself, so you only attach
  `autonomous-runner`. (You *may* also `--skill superelit-v3` to bias toward
  deep-audit on code/web3 targets.)

Manage:
```bash
hermes cron list
hermes cron run   bb-acme      # run a tick now
hermes cron pause bb-acme
hermes cron resume bb-acme
hermes cron remove bb-acme     # stop the campaign for good
```

## B. Goal-driven burst (intensive, within one session, hours)

The judge auto-continues after every turn until the goal is done.

```bash
tmux new -s bb        # survive SSH disconnect
hermes chat
```
In the chat:
```
/goal Run the full autonomous bug-bounty workflow for program acme using the autonomous-runner skill until the engagement is complete. ORIENT from bb_state.py each turn. Never ask me questions; pick safe in-scope defaults and log them.
verify: bb_state.py overview shows every goal proven and every finding verified+reported
boundaries: only act within the target's allow/deny scope; respect rate limits; non-destructive only
stop when: all goals are proven (or exhausted) and all confirmed findings are reported
```
- Budget: default 1000 turns (`goals.max_turns`); auto-pauses when hit —
  `/goal resume` renews. `/goal status`, `/goal pause`, `/goal clear` to manage.
- Detach tmux with `Ctrl-b d`; reattach `tmux attach -t bb`.

## C. Loop-driven (simple heartbeat)
```
/loop 15m Advance program acme one step per the autonomous-runner skill; ORIENT from bb_state.py; never ask questions. --forever
```
Stops on `LOOP_COMPLETE`, `/loop stop`, or when cleared. In the classic CLI a
loop only fires while the CLI is open — for unattended, prefer cron (A).

## D. Deep-audit a codebase / contract (SuperElit VHS)
When the target is source code, a smart contract, or a mature fintech, run the
VHS pipeline instead of blackbox hunting:
```
/goal Deep-audit <target> with the superelit-v3 skill following its MASTER-WORKFLOW (P0-P6). Register every confirmed finding into bb_state.py for program <target>. Never ask questions.
```
Findings still land in `bb_state.py`, keeping one source of truth.

## Watching progress (read-only, anytime)
```bash
BB overview      --target acme
BB list-untested --target acme --limit 30
BB list-findings --target acme
BB list-findings --target acme --status confirmed
hermes cron list && ls ~/.hermes/cron/output/        # per-tick output
ls /tmp/bb-acme-*                                     # worker scratch (ephemeral!)
```

## Pausing / stopping
```bash
hermes cron pause  bb-acme          # stop firing (keep the job)
hermes cron remove bb-acme          # stop the campaign entirely
hermes pause                        # GLOBAL emergency stop (all jobs)
hermes resume
```

## If a tick dies mid-item
On the next tick the runner ORIENTs from `bb_state.py`; an intent left
`running` is re-planned. To force one back to open:
```bash
BB update-intent --target acme --id <intent_id> --state open --notes "retry after crash"
```
(valid states: `open` `running` `done` `exhausted` `blocked`)

## Recovering disk space (long runs)
Worker evidence under `/tmp/bb-<slug>-*` is ephemeral and can be pruned between
ticks. The durable keepers are `~/.hermes/bb-workspaces/<target>/state.db` and
any evidence vault you configured — never store the only copy of a confirmed
PoC in `/tmp`.
```bash
du -sh /tmp/bb-acme-* 2>/dev/null
# prune scratch dirs for intents already recorded in bb_state.py
```
