#!/usr/bin/env python3
# Build all Bible .md files from bible_dna.py
# Usage: python3 scripts/build_bibles.py   (run from /root/Project)
import pathlib, re, sys

sys.path.insert(0, str(pathlib.Path(__file__).parent))
from bible_dna import B, GENERAL

PROJECT = pathlib.Path(__file__).resolve().parent.parent
OUT = PROJECT / "references" / "bibles"
OUT.mkdir(parents=True, exist_ok=True)

FM_TAG_RE = re.compile(r"[^a-z0-9]+")

def slug(name):
    return FM_TAG_RE.sub("-", name.lower()).strip("-")

def render(t):
    tid, name, cluster, assets, method, trap, chain = t
    A = "\n".join(f"  - `{a}`" for a in assets)
    M = "\n".join(f"{i+1}. {step}" for i, step in enumerate(method))
    return f"""---
name: bible-{tid}-{slug(name)}
description: >-
  Bible {tid}: {name}. Full recon asset consumption list, attack methodology, invalid-format trap protocol, evidence rules, chain paths, and gate checklist.
tags:
  - bible
  - methodology
  - exploit
  - cluster-{cluster.lower()}
---

# 📕 BIBLE {tid} — {name} (Cluster {cluster})

> Mandatory label format: `[Root cause] allows [attacker position] to perform [exact capability], resulting in [business impact].`

## 0) GATE (do not skip)
- Final status must be one of: **HIT** (finding + label + evidence) / **NOT APPLICABLE** (technical reason) / **BLOCKED** (only after AUTH-WALL battery + pivot rungs logged in `recon/wall_log.md`).
- Any structural error (400/415/417/422 incl. "INVALID FORMAT", "MISSING TOKEN", schema/type errors): **run MPR** from `references/high-value-trap-protocol.md`; record in `state/trap_index.json` and `state/trap_log.md`.
- Obey `state/safety_limits.md` (RPS cap, no DoS, data minimization default, markers `test_dendy_p4_*`, stop conditions).

## 1) Where this target maps
- Cluster **{cluster}** in P3. Findings flow: P4 timebox -> P5 chains -> P6 live re-verify -> P7 7Q triage -> P8 report.

## 2) Recon assets to consume FIRST
{A}
- Also check `state/recon_index.json` and `references/experience.md` for matching patterns (pattern-library pass).

## 3) Attack methodology (ordered)
{M}

## 4) Evidence requirements (P4.6 + P6)
- Capture **raw request+response at FIRST success** -> `evidence/F-{tid}-XX/stepN_<action>_RAW.txt` -> update `evidence/SHA256_MANIFEST.json`.
- UTC timestamp + full headers/bodies; uncensored internally, redact only customer copies.
- Quantify impact (records/users/funds/documents). 1-2 samples plus exact counts.

## 5) Trap protocol (invalid-format / schema recovery)
- {trap}

## 6) Chain & escalation path
- {chain}
- Write end-to-end chains into `chain/CHAIN-{tid}.md` when applicable (link every evidence ptr).

## 7) State & reporting (anti-drift)
- Append row to `state/findings_index.json` (id, severity, status, ptr, sha256, label).
- Update `state/bible_progress.json` -> key "{tid}": HIT / NA / BLOCKED + evidence ptr + notes.
- Final severity only after P6 live verification + P7 7Q table.

## 8) Checklist (must tick before leaving this Bible)
- [ ] All listed recon assets reviewed (or reason logged).
- [ ] Trap/invalid-format endpoints MPR'd (or logged with next hypothesis).
- [ ] At least one exploit path attempted with raw evidence (or technical blockers documented).
- [ ] Chaining question answered in `state/critical_thinking_log.md`.
- [ ] Indexes updated (`findings_index.json`, `bible_progress.json`).
"""

count = 0
for t in B:
    (OUT / f"BIBLE-{t[0]}.md").write_text(render(t), encoding="utf-8")
    count += 1

gen_sections = "\n\n".join(f"{i+1}. {s}" for i, s in enumerate(GENERAL["sections"]))
(OUT / "GENERAL-EXPLOIT-BIBLE.md").write_text(f"""---
name: general-exploit-bible
description: Core anti-skip principles that apply to ALL targets. The glue across the 36 Bibles. Read at P0 and again before P3.
tags: [bible, core, methodology, anti-skip]
---

# 🧠 {GENERAL["name"]}

{gen_sections}

> If a top hunter reads only this page plus your `state/*.json`, they must be able to continue the engagement without asking you anything.

## How to use
1. P0: read this + `references/P0 Lock.md`; create `state/` indexes (empty JSON shells are fine).
2. P3: for each Bible 01-36, run it fully; update `state/bible_progress.json`.
3. Any blockage: `references/pivot-ladder-and-deepen-sweep.md` + `references/high-value-trap-protocol.md`.
4. New learnings: append to `references/experience.md`; never edit Bible core without rebuilding from `scripts/bible_dna.py`.
""", encoding="utf-8")

print(f"OK: wrote {count} Bible files + GENERAL-EXPLOIT-BIBLE.md -> {OUT.relative_to(PROJECT)}/")
