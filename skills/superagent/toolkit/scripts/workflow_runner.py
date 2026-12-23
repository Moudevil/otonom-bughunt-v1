#!/usr/bin/env python3
"""
workflow_runner.py — Multi-skill workflow runner (Hermes-adapted from SUPERAGENT V10)

Workflows are named recipes that chain multiple skills into a repeatable pipeline
(e.g. "bounty-hunt", "web3-contract-hunt", "finding-to-draft"). This runner lists
them, prints a step-by-step plan, and VALIDATES that every skill a workflow
references actually exists in the local Hermes skill library — so a recipe can
never point at a missing skill.

It plans; it does not execute. The agent executes each step.

Zero external deps (stdlib). Usage:
    python workflow_runner.py list
    python workflow_runner.py show bounty-hunt
    python workflow_runner.py validate
    python workflow_runner.py plan bounty-hunt --json
"""
from __future__ import annotations

import argparse
import json
import os
import pathlib
import sys

ROOT = pathlib.Path(os.path.expandvars(r"%LOCALAPPDATA%\hermes"))
WF_DIR = ROOT / "workflows"
WF_FILES = [WF_DIR / "workflows-hermes.json", WF_DIR / "workflows.json"]
SKILLS = ROOT / "skills"


class WorkflowError(Exception):
    pass


def _wf_files():
    return [p for p in WF_FILES if p.is_file()]


def load():
    """Merge every workflow file present, later files win on name collision."""
    files = _wf_files()
    if not files:
        raise WorkflowError(f"no workflow file found in {WF_DIR}")
    merged = {}
    for p in files:
        try:
            data = json.loads(p.read_text(encoding="utf-8"))
        except json.JSONDecodeError as e:
            raise WorkflowError(f"{p.name} is invalid JSON: {e}")
        if "workflows" not in data:
            raise WorkflowError(f"{p.name} missing top-level 'workflows' key")
        merged.update(data["workflows"])
    return merged


def skill_path(skill: str):
    """Resolve a skill name to its SKILL.md under the Hermes skill library.

    Accepts 'name' or 'category/name'. Security-namespaced skills also accept
    the V10 'sec:web/idor' form, which maps to skills/security/<name>.
    """
    if skill.startswith("sec:"):
        sub = skill[4:]
        cand = SKILLS / "security" / sub.replace("/", "-")
        if cand.with_suffix(".md").is_file():
            return cand.with_suffix(".md")
        for p in SKILLS.rglob("SKILL.md"):
            if p.parent.name == sub.split("/")[-1]:
                return p
        return SKILLS / "security" / sub / "SKILL.md"
    name = skill.split("/")[-1]
    direct = SKILLS / skill / "SKILL.md"
    if direct.is_file():
        return direct
    for p in SKILLS.rglob("SKILL.md"):
        if p.parent.name == name:
            return p
    return SKILLS / "__missing__" / name / "SKILL.md"


def validate_all():
    wfs = load()
    problems = []
    for name, wf in wfs.items():
        for step in wf.get("steps", []):
            p = skill_path(step.get("skill", ""))
            if not p.is_file():
                problems.append(f"{name}: missing skill '{step.get('skill')}'")
    return problems


def plan(name):
    wfs = load()
    if name not in wfs:
        raise KeyError(name)
    wf = wfs[name]
    steps = []
    for i, step in enumerate(wf.get("steps", []), 1):
        p = skill_path(step.get("skill", ""))
        try:
            rel = str(p.relative_to(ROOT))
        except ValueError:
            rel = str(p)
        steps.append({
            "n": i, "skill": step.get("skill"), "do": step.get("do"),
            "path": rel if p.is_file() else None,
            "exists": p.is_file(),
        })
    return {"name": name, "title": wf.get("title", ""),
            "description": wf.get("description", ""),
            "steps": steps, "all_resolve": all(s["exists"] for s in steps)}


def main(argv):
    ap = argparse.ArgumentParser(description="Run (plan) multi-skill workflows.")
    ap.add_argument("cmd", choices=["list", "show", "plan", "validate"])
    ap.add_argument("name", nargs="?")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv[1:])

    try:
        wfs = load()
    except WorkflowError as e:
        print(f"x {e}")
        return 1

    if args.cmd == "list":
        if args.json:
            print(json.dumps({k: v.get("title", "") for k, v in wfs.items()}, indent=2))
            return 0
        print("Available workflows:")
        for k, v in wfs.items():
            print(f"  {k:<22} {v.get('title','')}  ({len(v.get('steps', []))} steps)")
        print("\nRun: python workflow_runner.py show <name>")
        return 0

    if args.cmd == "validate":
        problems = validate_all()
        if args.json:
            print(json.dumps({"ok": not problems, "problems": problems}, indent=2))
        elif problems:
            print("x problems:")
            for p in problems:
                print("  -", p)
        else:
            print(f"ok - all {len(wfs)} workflows resolve, every skill exists.")
        return 0 if not problems else 1

    if args.cmd in ("show", "plan"):
        if not args.name:
            print("name required")
            return 1
        try:
            pl = plan(args.name)
        except KeyError:
            print(f"unknown workflow: {args.name}")
            return 1
        if args.json:
            print(json.dumps(pl, indent=2))
            return 0
        print(f"{pl['title']}  ({args.name})")
        print(f"   {pl['description']}\n")
        for s in pl["steps"]:
            mark = "ok" if s["exists"] else "MISSING"
            print(f"   {s['n']}. [{mark}] {s['skill']:<26} - {s['do']}")
        print(f"\n   all steps resolve: {'yes' if pl['all_resolve'] else 'NO'}")
        print("   (the agent executes each step in order; this is the plan)")
        return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
