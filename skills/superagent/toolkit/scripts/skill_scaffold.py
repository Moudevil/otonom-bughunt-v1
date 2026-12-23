#!/usr/bin/env python3
"""
skill_scaffold.py — scaffold a new Hermes skill, fully wired
(rewritten from SUPERAGENT V10's skill_scaffold; the pack version wrote
 `skills/<NN-category>/<name>.md` with V10 frontmatter, which this install
 does not use)

What it does: create `~/AppData/Local/hermes/skills/<name>/SKILL.md` with valid
Hermes frontmatter, enforce the description rules this library follows, refresh
the router keyword table so `skill_router.py` can route to it immediately, and
refuse to clobber an existing skill.

Frontmatter it writes:
    ---
    name: <slug>
    description: Use when <trigger>. <one-line behaviour>.
    metadata:
      hermes:
        tags: [a, b]
    ---

Description rules enforced (they exist because violations caused real failures
in this library — descriptions over ~60 chars lose the trigger when truncated,
and a description that does not start with a trigger phrase never routes):
    * must be present
    * must start with "Use when" / "Use for" / "Use at" / "Use during"
    * single line, no newlines
    * <= 300 chars (soft cap 60 for the trigger clause, reported as a warning)

Zero external deps (stdlib). Dry-run by default.

Usage:
    python skill_scaffold.py --name seo-audit \
        --description "Use when auditing SEO for a site. Prioritise crawl, index, intent." \
        --tags seo,content --category content

    # actually create it
    python skill_scaffold.py --name seo-audit --description "..." --apply

    # recreate/overwrite an existing one
    python skill_scaffold.py --name seo-audit --description "..." --apply --force
"""
from __future__ import annotations

import argparse
import os
import pathlib
import re
import subprocess
import sys

HERMES = pathlib.Path(os.path.expandvars(r"%LOCALAPPDATA%\hermes"))
SKILLS = HERMES / "skills"
ROUTER = HERMES / "scripts" / "skill_router.py"

TRIGGER_PREFIXES = ("use when", "use for", "use at", "use during", "use before",
                    "use after", "use if", "use to")
NAME_RE = re.compile(r"^[a-z][a-z0-9-]{1,63}$")
TRIGGER_SOFT_CAP = 60
DESC_HARD_CAP = 300

TEMPLATE = '''---
name: {name}
description: {description}
metadata:
  hermes:
    tags: [{tags}]
---

# {title}

## When to use

{when}

## Steps

1. TODO — first concrete action with the exact command or tool.
2. TODO — what to look at / what to record.
3. TODO — how to verify the result.

## Pitfalls

- TODO — the failure mode this skill exists to prevent.

## Verification

- TODO — the check that proves it worked (command output, file, HTTP code).
'''


def slugify(raw: str) -> str:
    s = raw.strip().lower().replace("_", "-").replace(" ", "-")
    s = re.sub(r"[^a-z0-9-]", "", s)
    s = re.sub(r"-{2,}", "-", s).strip("-")
    return s


def validate_description(desc: str) -> list:
    """Return a list of problems; empty means valid."""
    problems = []
    d = (desc or "").strip()
    if not d:
        return ["description is empty"]
    if "\n" in d:
        problems.append("description must be a single line (no newlines)")
    if not d.lower().startswith(TRIGGER_PREFIXES):
        problems.append(
            "description must start with a trigger: "
            + " / ".join(TRIGGER_PREFIXES[:3]))
    if len(d) > DESC_HARD_CAP:
        problems.append(f"description is {len(d)} chars (hard cap {DESC_HARD_CAP})")
    return problems


def build(name: str, description: str, tags: list, when: str = ""):
    slug = slugify(name)
    if not NAME_RE.match(slug):
        raise ValueError(
            f"invalid skill name after slugging: {slug!r} "
            "(lowercase letters, digits and dashes; 2-64 chars; must start with a letter)")

    desc = description.strip()
    problems = validate_description(desc)
    if problems:
        raise ValueError("; ".join(problems))

    target_dir = SKILLS / slug
    target = target_dir / "SKILL.md"
    body_when = when.strip() or f"- {desc}"
    content = TEMPLATE.format(
        name=slug,
        description=desc,
        tags=", ".join(t.strip() for t in tags if t.strip()),
        title=slug.replace("-", " ").title(),
        when=body_when,
    )
    return slug, target_dir, target, content, desc


def refresh_router() -> str:
    if not ROUTER.is_file():
        return "skipped (skill_router.py not found)"
    r = subprocess.run([sys.executable, str(ROUTER), "--build"],
                       capture_output=True, text=True)
    line = (r.stdout or r.stderr or "").strip().splitlines()
    return line[-1] if line else f"exit {r.returncode}"


def main(argv):
    ap = argparse.ArgumentParser(
        description="Scaffold a new Hermes skill (dry-run unless --apply).")
    ap.add_argument("--name", required=True, help="skill name / slug, e.g. seo-audit")
    ap.add_argument("--description", required=True,
                    help='trigger-first one line, e.g. "Use when X. Then do Y."')
    ap.add_argument("--tags", default="", help="comma-separated tags")
    ap.add_argument("--when", default="", help="override the 'When to use' body block")
    ap.add_argument("--apply", action="store_true", help="write the file for real")
    ap.add_argument("--force", action="store_true", help="overwrite an existing skill")
    args = ap.parse_args(argv[1:])

    tags = [t.strip() for t in args.tags.split(",") if t.strip()]

    try:
        slug, target_dir, target, content, desc = build(
            args.name, args.description, tags, args.when)
    except ValueError as e:
        print(f"x {e}")
        return 1

    exists = target.is_file()
    if exists and not args.force:
        print(f"x skill already exists: {slug}")
        print(f"  path: {target}")
        print("  patch it in place, or re-run with --force to overwrite.")
        return 1

    try:
        rel = target.relative_to(HERMES)
    except ValueError:
        rel = target

    trigger = re.split(r"\.\s", desc, maxsplit=1)[0]
    warn = ""
    if len(trigger) > TRIGGER_SOFT_CAP:
        warn = (f"  (warning: trigger clause is {len(trigger)} chars; "
                f"keep it under ~{TRIGGER_SOFT_CAP} so it survives truncation)")

    print(f"skill:       {slug}")
    print(f"path:        {rel}")
    print(f"description: {desc}")
    print(f"             {len(desc)} chars{warn}")
    print(f"tags:        {', '.join(tags) or '-'}")
    print(f"status:      {'OVERWRITE' if exists else 'new'}")

    if not args.apply:
        print("\n(dry-run) re-run with --apply to write it.")
        print("\n--- preview ---")
        print(content)
        return 0

    target_dir.mkdir(parents=True, exist_ok=True)
    target.write_text(content, encoding="utf-8", newline="\n")
    print(f"\nwritten: {rel}")
    print(f"router:  {refresh_router()}")
    print('\nnext: fill in Steps / Pitfalls / Verification, then confirm routing with')
    print(f'      python "{ROUTER}" "<the phrase a user would actually type>"')
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
