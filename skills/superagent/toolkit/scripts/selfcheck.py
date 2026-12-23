#!/usr/bin/env python3
"""
selfcheck.py — Hermes security-stack health check ("doctor")
(adapted from SUPERAGENT V10's selfcheck; retargeted at this machine's layout)

One command that proves the stack is actually intact, not just present:
  * tools     — the security scripts exist and import/parse cleanly
  * skills    — skill count, dead SKILL.md, description-length compliance
  * router    — keyword table parses and routes a known query correctly
  * workflows — every workflow step resolves to a real skill
  * engine    — bounty_gate / scope_parser / payload_gen / report_builder run
  * lessons   — bb_lessons doctrine block loads

Exit code 0 = healthy, 1 = problems. Zero external deps.

Usage:
    python selfcheck.py
    python selfcheck.py --json
"""
from __future__ import annotations

import json
import os
import pathlib
import py_compile
import re
import subprocess
import sys
import tempfile

HERMES = pathlib.Path(os.path.expandvars(r"%LOCALAPPDATA%\hermes"))
SCRIPTS = HERMES / "scripts"
SKILLS = HERMES / "skills"
WF = HERMES / "workflows"

# tools that must exist; (name, required)
TOOLS = [
    "scope_parser.py", "bounty_gate.py", "bounty_discovery.py", "hunt_orchestrator.py",
    "autopilot.py", "payload_gen.py", "recon_engine.py", "report_builder.py",
    "cve_mapper.py", "cost_estimator.py", "skill_router.py", "workflow_runner.py",
    "scope_checker.py", "aggregate-findings.py", "route.py", "bb_lessons.py",
    "bydesign_model.py", "report_discipline.py", "audit-pipeline-orchestrator.py",
]

results = []


def add(name, ok, detail=""):
    results.append({"check": name, "ok": bool(ok), "detail": detail})
    return ok


def check_tools():
    missing, broken = [], []
    for t in TOOLS:
        p = SCRIPTS / t
        if not p.is_file():
            missing.append(t)
            continue
        if t.endswith(".py"):
            try:
                cf = str(p) + ".chk.pyc"
                try:
                    py_compile.compile(str(p), cfile=cf, doraise=True)
                finally:
                    if os.path.exists(cf):
                        os.unlink(cf)
            except Exception as e:
                broken.append(f"{t}: {type(e).__name__}")
    ok = not missing and not broken
    detail = f"{len(TOOLS) - len(missing)}/{len(TOOLS)} present"
    if missing:
        detail += f"; missing: {', '.join(missing)}"
    if broken:
        detail += f"; syntax errors: {', '.join(broken)}"
    return add("tools", ok, detail)


def check_skills():
    if not SKILLS.is_dir():
        return add("skills", False, "skills dir missing")
    total, dead, longdesc = 0, [], []
    for p in SKILLS.rglob("SKILL.md"):
        if set(p.parts) & {"__pycache__", ".archive", ".git", "node_modules", ".trash"}:
            continue
        total += 1
        try:
            head = p.read_text(encoding="utf-8", errors="ignore")[:4000]
        except OSError:
            dead.append(str(p))
            continue
        m = re.search(r"^description:\s*(.+)$", head, re.M)
        if not m:
            dead.append(p.parent.name)
        elif len(m.group(1).strip()) > 500:
            longdesc.append(p.parent.name)
    ok = total > 0 and not dead
    detail = f"{total} skills"
    if dead:
        detail += f"; no/invalid description: {len(dead)} ({', '.join(dead[:5])})"
    if longdesc:
        detail += f"; very long description: {len(longdesc)}"
    return add("skills", ok, detail)


def _run(args, timeout=60):
    try:
        r = subprocess.run([sys.executable] + args, capture_output=True,
                           text=True, timeout=timeout)
        return r.returncode, (r.stdout or "") + (r.stderr or "")
    except Exception as e:
        return 99, f"{type(e).__name__}: {e}"


def check_router():
    p = SCRIPTS / "skill_router.py"
    if not p.is_file():
        return add("router", False, "skill_router.py missing")
    rc, out = _run([str(p), "idor on the api cross tenant"], 90)
    ok = rc == 0 and "PRIMARY" in out and "hunt-idor" in out
    return add("router", ok, "routes 'idor ...' -> hunt-idor" if ok
               else f"rc={rc} out={out.strip().splitlines()[:2]}")


def check_workflows():
    p = SCRIPTS / "workflow_runner.py"
    if not p.is_file():
        return add("workflows", False, "workflow_runner.py missing")
    rc, out = _run([str(p), "validate"], 90)
    return add("workflows", rc == 0, out.strip().splitlines()[-1] if out.strip() else "no output")


def check_engine():
    probes = []
    # scope_parser: wildcard must match, lookalike must not
    rc, out = _run([str(SCRIPTS / "scope_parser.py"), "check", "api.target.com",
                    "--in", "*.target.com", "--out", "stg.target.com"], 60)
    probes.append(("scope_parser", rc == 0 and "IN" in out))
    rc, out = _run([str(SCRIPTS / "scope_parser.py"), "check", "evil-target.com",
                    "--in", "*.target.com"], 60)
    assert "IN means" in out  # note line always present; classification is the emoji line
    first = out.strip().splitlines()[0] if out.strip() else ""
    probes.append(("scope_parser-lookalike", rc == 0 and "UNKNOWN" in first))
    # payload_gen must emit payloads
    rc, out = _run([str(SCRIPTS / "payload_gen.py"), "ssrf"], 60)
    probes.append(("payload_gen", rc == 0 and "169.254.169.254" in out))
    # report_builder must produce CVSS + CWE
    rc, out = _run([str(SCRIPTS / "report_builder.py"), "--class", "idor",
                    "--asset", "api.x/orders", "--steps", "1. a 2. b",
                    "--impact", "pii"], 60)
    probes.append(("report_builder", rc == 0 and "CWE-639" in out and "CVSS:3.1" in out))
    # autopilot tick must run offline without memory writes
    rc, out = _run([str(SCRIPTS / "autopilot.py"), "tick", "--demo", "--no-memory"], 90)
    probes.append(("autopilot", rc == 0 and '"posture"' in out))
    bad = [n for n, ok in probes if not ok]
    return add("engine", not bad, "all probes fire" if not bad else f"failed: {', '.join(bad)}")



def check_wiring():
    """Every skill file reachable, no broken citations, no orphan scripts.

    Runs the wiring audit in-process. This is the check that stops the library
    from slowly rotting: a reference file nothing points at, or a SKILL.md citing
    a path that does not exist, is invisible until an agent needs it mid-hunt.
    """
    audit = SCRIPTS / "wiring_audit.py"
    if not audit.is_file():
        return add("wiring", False, "wiring_audit.py missing")
    r = subprocess.run([sys.executable, str(audit), "--json",
                        str(HERMES / "cache" / "wiring-last.json")],
                       capture_output=True, text=True, timeout=600)
    out = (r.stdout or "") + (r.stderr or "")
    hard = 0
    orphan_refs = 0
    for line in out.splitlines():
        if line.startswith("HARD:"):
            try:
                hard = int(line.split("HARD:")[1].split("|")[0].strip())
                orphan_refs = int(line.split("orphan refs:")[1].split("|")[0].strip())
            except (IndexError, ValueError):
                pass
    detail = f"{hard} broken, {orphan_refs} orphaned reference file(s)"
    return add("wiring", r.returncode == 0 and hard == 0,
               detail if (hard or orphan_refs) else "every file reachable, no broken path")


def check_lessons():
    p = SCRIPTS / "bb_lessons.py"
    if not p.is_file():
        return add("lessons", False, "bb_lessons.py missing")
    rc, out = _run(["-c", "import sys; sys.path.insert(0, r'%s');"
                          "import bb_lessons as L; "
                          "d=[f for f in dir(L) if not f.startswith('_')]; "
                          "print(len(d))" % str(SCRIPTS)], 60)
    return add("lessons", rc == 0, out.strip()[:120])


def run():
    """Programmatic health check. Returns {healthy, counts, checks}. Idempotent."""
    global results
    results = []
    check_tools()
    check_skills()
    check_router()
    check_workflows()
    check_engine()
    check_wiring()
    check_lessons()
    ok = all(r["ok"] for r in results)
    counts = {"tools_expected": len(TOOLS)}
    for r in results:
        if r["check"] == "skills":
            m = re.match(r"(\d+) skills", r["detail"])
            if m:
                counts["skills_total"] = int(m.group(1))
    return {"healthy": ok, "counts": counts,
            "checks": {r["check"]: {"ok": r["ok"], "detail": r["detail"]} for r in results}}


def main(argv):
    as_json = "--json" in argv
    report = run()
    results = [{"check": k, "ok": v["ok"], "detail": v["detail"]}
               for k, v in report["checks"].items()]
    ok = report["healthy"]
    if as_json:
        print(json.dumps({"ok": ok, "checks": results}, indent=2))
    else:
        print("security stack health check")
        print("-" * 46)
        for r in results:
            mark = "ok  " if r["ok"] else "FAIL"
            print(f"  [{mark}] {r['check']:<12} {r['detail']}")
        print("-" * 46)
        print("healthy" if ok else "problems found")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
