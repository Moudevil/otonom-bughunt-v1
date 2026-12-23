# From a discovered program to a (maybe) hunted engagement

Discovery ends at a **human decision**. This is the bridge from a catalog entry to
the autonomous hunting spine — taken only when the user chooses it.

## The three choices (per fresh program)

1. **Hunt now** → onboard into `bb_state.py`, then (with user's OK) launch the
   `autonomous-runner`.
2. **Queue** → `discovery.py set --id N --status queued` — keep for later, don't
   onboard.
3. **Skip** → `discovery.py set --id N --status skipped --note "why"` — e.g.
   policy prohibits testing, out of interest, or platform-hosted.

## Onboard (only after the user picks "hunt now")

```
python3 ${HERMES_SKILL_DIR}/scripts/discovery.py onboard --id <N> --run
```
This runs, against the one state engine:
```
bb_state.py init --target <slug> --goal "VDP/bounty intake: <name> (<kind>)"
bb_state.py add-scope --target <slug> --kind allow --value <base-domain>
bb_state.py add-fact  --target <slug> --summary "policy/contact/auth ..." --tag PROGRAM_CONFIG
```
and marks the catalog entry `onboarded`.

### MANDATORY scope refinement
`onboard` sets the **base domain only** as allow. Before any hunting, open the
program's policy and add the real scope:
```
bb_state.py add-scope --target <slug> --kind allow --value "*.<domain>"      # if wildcard in scope
bb_state.py add-scope --target <slug> --kind deny  --value "<out-of-scope host>"
```
Default-deny still applies: anything not explicitly allowed is skipped by workers.

## Authorization gate (non-negotiable)

Only onboard a program whose **own policy clearly authorizes security testing**
(safe-harbor / "we authorize" / good-faith language). If the policy is missing,
ambiguous, or prohibitive, **skip** it — do not onboard, do not hunt. Discovery's
`authorized_hint` is a hint, not consent.

## Then hunting is autonomous (handed to the spine)

Once a program is onboarded *and the user approves starting*, launch the
never-stop engine as usual:
```
hermes cron create "every 10m" "Advance engagement <slug> per the autonomous-runner skill. ORIENT from bb_state.py. Never ask; safe in-scope defaults only." --skill autonomous-runner --name bb-<slug>
```
From here the normal fusion applies (IKONA playbooks → SuperElit depth →
bb-verifier → bb-reporter). Discovery's job is done.
