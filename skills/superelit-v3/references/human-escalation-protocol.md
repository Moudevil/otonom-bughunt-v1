---
name: human-escalation-protocol
description: >-
  LAST-RESORT protocol (pivot rung 18): when automation is definitively stuck on Cloudflare/Turnstile/captcha/2FA/manual confirmation, open a VNC browser session (Camoufox + custom UA) so the human operator can solve it, snapshot the resulting browser session for CLI reuse, then CLOSE the port. Strict rules: pivot ladder must be exhausted first, human approval before opening, port must be closed after.
tags:
  - human-in-the-loop
  - captcha
  - turnstile
  - vnc
  - last-resort
  - methodology
---

# 🙋 HUMAN ESCALATION PROTOCOL (LAST RESORT — rung 18)

**Purpose:** Some walls (Cloudflare Turnstile, captcha, 2FA email/SMS links, payment confirmations) cannot be automated — by design. This protocol lets the human operator solve them ONCE via a real browser, then the agent continues all testing from CLI using the captured session.

**This is NOT a shortcut.** It is the final rung, and it has hard rules.

---

## 🚪 WHEN ALLOWED (all must be true)

1. Pivot Ladder rungs relevant to the blockage are **honestly exhausted and logged** in `recon/wall_log.md` (typically: W1–W8 auth-wall battery, rung 1 payload mutation, rung 9 infra pivot, rung 10 recon revisit).
2. Blockage type is automatable-proof: interactive captcha/Turnstile, device attestation, 2FA delivery to human-held channel, or a deliberate manual action (confirm payment, click email link).
3. `state/critical_thinking_log.md` contains the entry: *what was tried, why automation fails, exactly what the human must do* ("press the checkbox on https://x.com/login").
4. **Notify the operator**: the agent tells the operator when a port is opened; no silent openings (but no approval needed to proceed).

Forbidden uses:
- ❌ Skipping earlier rungs "because captcha exists" — ladder first, always.
- ❌ Leaving the VNC port open after the task.
- ❌ Using it for anything outside engagement scope.

---

## 🦊 STACK (Camoufox + Xvfb + x11vnc + noVNC)

- **Browser:** Camoufox (Firefox-based, anti-detect fingerprint patches) + **custom User-Agent** per engagement.
- **Display:** headless `Xvfb :99` — no visible GUI on host.
- **Remote view:** `x11vnc` bound to localhost only; `websockify + noVNC` serves browser view on port 6080.
- **Access:** SSH tunnel only (`ssh -L 6080:localhost:6080 host`). Never expose 6080 to public interfaces.

## ▶️ START (agent runs after approval)

```bash
scripts/human_assist_start.sh
# → installs deps if missing, starts Xvfb+x11vnc+noVNC on 127.0.0.1
# → prints: "READY: ssh -L 6080:127.0.0.1:6080 <host> then open http://127.0.0.1:6080/vnc.html"
# → writes state/human_assist/session_started_utc + port info
```

Then the agent launches the browser detached:

```bash
scripts/camoufox_session.py --url https://target.com/login \
  --profile profile/<target-slug> \
  --user-agent "Mozilla/5.0 (X11; Linux x86_64; rv:127.0) Gecko/20100101 Firefox/127.0" \
  --out state/human_assist/browser_session_<target-slug>.json
```

The script:
- waits for the human to finish (watches for target-state signals: session cookie present, URL changed past login wall, or a marker file `state/human_assist/DONE` the operator creates),
- snapshots **cookies, localStorage, IndexedDB, sessionStorage, UA, fingerprint params** into the `--out` JSON,
- keeps the browser open until DONE or timeout (default 15 min).

## ⏹️ STOP (mandatory after capture)

```bash
scripts/human_assist_stop.sh
# → kills camoufox, websockify, x11vnc, Xvfb; verifies port 6080 is closed
# → logs state/human_assist/session_closed_utc
```

**Hard rule:** `human_assist_stop.sh` MUST run after every session. If the agent ends a phase with port 6080 listening and no justification → protocol violation.

---

## 🔁 CLI SESSION REUSE (the whole point)

After capture, all batteries run from CLI — the browser stays closed:

```bash
# Replay a captured session into curl/python (implemented in scripts/session_replay.py)
scripts/session_replay.py --session state/human_assist/browser_session_target.json \
  -- curl -s https://target.com/api/v1/me
```

- `session_replay.py` builds: `Cookie:` header, `User-Agent` (exact match), storage-derived headers (CSRF tokens), and optional proxy env.
- All subsequent phases (P2 traffic walk logged-in, P3 bibles, P4 exploitation) use this session file as the auth source — referenced in findings as `auth_source: state/human_assist/browser_session_<slug>.json (+sha256)`.
- Session files are **secrets**: chmod 600, excluded from customer deliverables; sha256 recorded in `state/recon_index.json` for provenance.

---

## 🛡️ SECURITY DISCIPLINE

| Rule | Enforcement |
|---|---|
| VNC binds localhost only | scripts check `ss -ltn` after start; fail if 0.0.0.0 |
| SSH tunnel access only | printed in start output; no passwordless public VNC |
| Port closed after use | stop script + MASTER DO-NOT list |
| Session = credential | 600 perms, hashed to index, never shipped to customer repo |
| Timeout | 15 min default; browser killed + port closed even if no DONE |

---

## 📋 LOG FORMAT (append `state/human_assist/log.md`)

```
[UTC] OPEN  host=<h> port=6080 reason="turnstile on login" approved_by=<user> ladder_refs=recon/wall_log.md#L12-L40
[UTC] DONE  signal=session-cookie session=state/human_assist/browser_session_x.json sha256=<...>
[UTC] CLsed all processes killed, port 6080 verified closed
```

---

## 🔗 WORKFLOW WIRING

- **Pivot ladder rung 18** = this protocol (see `pivot-ladder-and-deepen-sweep.md`).
- **P3.AUTH-WALL GATE:** after W1–W8 logged with no session, escalation to human is a VALID completion path for the wall — record as `BLOCKED→HUMAN_ASSISTED` with session path.
- **Phase gates:** a phase may not close with port 6080 open (check in MASTER gate: `ss -ltn | grep 6080` must be empty).

> **Mantra:** Automate everything; borrow the human's hands exactly once; close the door behind you.
