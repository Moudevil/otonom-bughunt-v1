#!/usr/bin/env python3
"""Zero-dependency SQLite knowledge-graph & state tracker for Hermes Bug Bounty workflows."""

import argparse
import os
import sqlite3
import sys
from datetime import datetime, timezone
from pathlib import Path

SEVERITY_ORDER = {"critical": 1, "high": 2, "medium": 3, "low": 4}


def now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def resolve_db_path(target: str, base_dir: str | None) -> Path:
    safe_target = "".join(c if c.isalnum() or c in "-_." else "_" for c in target.strip())
    if not safe_target:
        raise ValueError("Target slug cannot be empty")
    root = (
        Path(base_dir).expanduser()
        if base_dir
        else Path(os.environ.get("BB_WORKSPACE_DIR", "~/.hermes/bb-workspaces")).expanduser()
    )
    ws = root / safe_target
    ws.mkdir(parents=True, exist_ok=True)
    return ws / "state.db"


def get_conn(db_path: Path) -> sqlite3.Connection:
    conn = sqlite3.connect(str(db_path), timeout=15.0)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL;")
    conn.execute("PRAGMA busy_timeout=10000;")
    ensure_schema(conn)
    return conn


def ensure_schema(conn: sqlite3.Connection) -> None:
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS meta (
            key TEXT PRIMARY KEY,
            value TEXT
        );
        CREATE TABLE IF NOT EXISTS scopes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            kind TEXT NOT NULL CHECK (kind IN ('allow', 'deny')),
            value TEXT NOT NULL,
            note TEXT DEFAULT '',
            created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS goals (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            text TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'open',
            evidence_finding_id INTEGER,
            created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS assets (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            kind TEXT NOT NULL,
            value TEXT NOT NULL UNIQUE,
            tested INTEGER NOT NULL DEFAULT 0,
            note TEXT DEFAULT '',
            created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS intents (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            parent_id INTEGER,
            summary TEXT NOT NULL,
            state TEXT NOT NULL DEFAULT 'open' CHECK (state IN ('open','running','done','exhausted','blocked')),
            worker_notes TEXT DEFAULT '',
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS facts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            intent_id INTEGER,
            tag TEXT DEFAULT '',
            confidence TEXT NOT NULL DEFAULT 'observed' CHECK (confidence IN ('observed','inferred')),
            summary TEXT NOT NULL,
            created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS findings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            intent_id INTEGER,
            severity TEXT NOT NULL CHECK (severity IN ('low','medium','high','critical')),
            adjusted_severity TEXT,
            vulnclass TEXT NOT NULL,
            title TEXT NOT NULL,
            target_url TEXT NOT NULL,
            poc TEXT NOT NULL,
            evidence TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'pending' CHECK (status IN ('pending','confirmed','false_positive','duplicate','inconclusive')),
            verification_notes TEXT DEFAULT '',
            duplicate_of_id INTEGER,
            created_at TEXT NOT NULL,
            verified_at TEXT
        );
        """
    )
    conn.commit()


def cmd_init(args: argparse.Namespace) -> None:
    db_path = resolve_db_path(args.target, args.base_dir)
    with get_conn(db_path) as conn:
        ts = now_iso()
        conn.execute("INSERT OR REPLACE INTO meta(key, value) VALUES ('target', ?)", (args.target,))
        conn.execute("INSERT OR REPLACE INTO meta(key, value) VALUES ('goal', ?)", (args.goal,))
        conn.execute("INSERT OR IGNORE INTO meta(key, value) VALUES ('created_at', ?)", (ts,))
        conn.commit()
    print(f"Initialized workspace: {db_path}")


def cmd_add_scope(args: argparse.Namespace) -> None:
    db_path = resolve_db_path(args.target, args.base_dir)
    with get_conn(db_path) as conn:
        cur = conn.execute(
            "INSERT INTO scopes(kind, value, note, created_at) VALUES (?, ?, ?, ?)",
            (args.kind, args.value, args.note or "", now_iso()),
        )
        conn.commit()
        print(f"scope_id={cur.lastrowid}")


def cmd_add_goal(args: argparse.Namespace) -> None:
    db_path = resolve_db_path(args.target, args.base_dir)
    with get_conn(db_path) as conn:
        cur = conn.execute(
            "INSERT INTO goals(text, status, created_at) VALUES (?, 'open', ?)",
            (args.text, now_iso()),
        )
        conn.commit()
        print(f"goal_id={cur.lastrowid}")


def cmd_prove_goal(args: argparse.Namespace) -> None:
    db_path = resolve_db_path(args.target, args.base_dir)
    with get_conn(db_path) as conn:
        cur = conn.execute(
            "UPDATE goals SET status = 'proved', evidence_finding_id = ? WHERE id = ?",
            (args.finding_id, args.id),
        )
        conn.commit()
        if cur.rowcount == 0:
            raise SystemExit(f"Goal #{args.id} not found")
        print(f"goal_id={args.id} status=proved finding_id={args.finding_id}")


def cmd_add_asset(args: argparse.Namespace) -> None:
    db_path = resolve_db_path(args.target, args.base_dir)
    with get_conn(db_path) as conn:
        conn.execute(
            "INSERT OR IGNORE INTO assets(kind, value, tested, note, created_at) VALUES (?, ?, 0, ?, ?)",
            (args.kind, args.value, args.note or "", now_iso()),
        )
        row = conn.execute("SELECT id, tested FROM assets WHERE value = ?", (args.value,)).fetchone()
        conn.commit()
        print(f"asset_id={row['id']} tested={row['tested']}")


def cmd_mark_tested(args: argparse.Namespace) -> None:
    db_path = resolve_db_path(args.target, args.base_dir)
    with get_conn(db_path) as conn:
        cur = conn.execute("UPDATE assets SET tested = 1 WHERE value = ?", (args.value,))
        conn.commit()
        print(f"updated={cur.rowcount}")


def cmd_list_untested(args: argparse.Namespace) -> None:
    db_path = resolve_db_path(args.target, args.base_dir)
    with get_conn(db_path) as conn:
        rows = conn.execute(
            "SELECT id, kind, value, note FROM assets WHERE tested = 0 ORDER BY id ASC LIMIT ?",
            (args.limit,),
        ).fetchall()
        if not rows:
            print("(no untested assets)")
            return
        for r in rows:
            note = f" | {r['note']}" if r["note"] else ""
            print(f"#{r['id']} [{r['kind']}] {r['value']}{note}")


def cmd_add_intent(args: argparse.Namespace) -> None:
    db_path = resolve_db_path(args.target, args.base_dir)
    ts = now_iso()
    with get_conn(db_path) as conn:
        cur = conn.execute(
            "INSERT INTO intents(parent_id, summary, state, created_at, updated_at) VALUES (?, ?, 'open', ?, ?)",
            (args.parent_id, args.summary, ts, ts),
        )
        conn.commit()
        print(f"intent_id={cur.lastrowid}")


def cmd_update_intent(args: argparse.Namespace) -> None:
    db_path = resolve_db_path(args.target, args.base_dir)
    with get_conn(db_path) as conn:
        if args.notes is not None:
            cur = conn.execute(
                "UPDATE intents SET state = ?, worker_notes = ?, updated_at = ? WHERE id = ?",
                (args.state, args.notes, now_iso(), args.id),
            )
        else:
            cur = conn.execute(
                "UPDATE intents SET state = ?, updated_at = ? WHERE id = ?",
                (args.state, now_iso(), args.id),
            )
        conn.commit()
        if cur.rowcount == 0:
            raise SystemExit(f"Intent #{args.id} not found")
        print(f"intent_id={args.id} state={args.state}")


def cmd_add_fact(args: argparse.Namespace) -> None:
    db_path = resolve_db_path(args.target, args.base_dir)
    with get_conn(db_path) as conn:
        cur = conn.execute(
            "INSERT INTO facts(intent_id, tag, confidence, summary, created_at) VALUES (?, ?, ?, ?, ?)",
            (args.intent_id, args.tag or "", args.confidence, args.summary, now_iso()),
        )
        conn.commit()
        print(f"fact_id={cur.lastrowid}")


def cmd_add_finding(args: argparse.Namespace) -> None:
    db_path = resolve_db_path(args.target, args.base_dir)
    with get_conn(db_path) as conn:
        cur = conn.execute(
            """
            INSERT INTO findings(intent_id, severity, vulnclass, title, target_url, poc, evidence, status, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, 'pending', ?)
            """,
            (
                args.intent_id,
                args.severity.lower(),
                args.vulnclass,
                args.title,
                args.target_url,
                args.poc,
                args.evidence,
                now_iso(),
            ),
        )
        conn.commit()
        print(f"finding_id={cur.lastrowid}")


def cmd_verify_finding(args: argparse.Namespace) -> None:
    db_path = resolve_db_path(args.target, args.base_dir)
    with get_conn(db_path) as conn:
        cur = conn.execute(
            """
            UPDATE findings
               SET status = ?,
                   adjusted_severity = COALESCE(?, adjusted_severity),
                   duplicate_of_id = COALESCE(?, duplicate_of_id),
                   verification_notes = ?,
                   verified_at = ?
             WHERE id = ?
            """,
            (
                args.verdict,
                args.adjusted_severity.lower() if args.adjusted_severity else None,
                args.duplicate_of,
                args.notes,
                now_iso(),
                args.id,
            ),
        )
        conn.commit()
        if cur.rowcount == 0:
            raise SystemExit(f"Finding #{args.id} not found")
        print(f"finding_id={args.id} verdict={args.verdict}")


def cmd_list_findings(args: argparse.Namespace) -> None:
    db_path = resolve_db_path(args.target, args.base_dir)
    with get_conn(db_path) as conn:
        if args.status:
            rows = conn.execute(
                "SELECT * FROM findings WHERE status = ? ORDER BY id DESC", (args.status,)
            ).fetchall()
        else:
            rows = conn.execute("SELECT * FROM findings ORDER BY id DESC").fetchall()
        if not rows:
            print("(no findings)")
            return
        for r in rows:
            eff_sev = r["adjusted_severity"] or r["severity"]
            print(
                f"#{r['id']} [{eff_sev.upper()} | {r['status']}] {r['title']} ({r['vulnclass']}) -> {r['target_url']}"
            )
            if args.verbose:
                print(f"  PoC: {r['poc']}")
                print(f"  Evidence: {r['evidence']}")
                if r["verification_notes"]:
                    print(f"  Verifier: {r['verification_notes']}")


def cmd_overview(args: argparse.Namespace) -> None:
    db_path = resolve_db_path(args.target, args.base_dir)
    with get_conn(db_path) as conn:
        meta = {r["key"]: r["value"] for r in conn.execute("SELECT key, value FROM meta").fetchall()}
        print(f"# Graph Overview: {meta.get('target', args.target)}")
        print(f"Goal: {meta.get('goal', '(unset)')}\n")

        scopes = conn.execute("SELECT kind, value, note FROM scopes ORDER BY kind, id").fetchall()
        print("## Scopes")
        if not scopes:
            print("- (none)")
        else:
            for s in scopes:
                note = f" ({s['note']})" if s["note"] else ""
                print(f"- [{s['kind'].upper()}] {s['value']}{note}")

        goals = conn.execute("SELECT id, text, status, evidence_finding_id FROM goals ORDER BY id").fetchall()
        print("\n## Goals")
        if not goals:
            print("- (none)")
        else:
            for g in goals:
                ev = f" (finding #{g['evidence_finding_id']})" if g["evidence_finding_id"] else ""
                print(f"- #{g['id']} [{g['status']}] {g['text']}{ev}")

        a_tot = conn.execute("SELECT COUNT(*) FROM assets").fetchone()[0]
        a_tested = conn.execute("SELECT COUNT(*) FROM assets WHERE tested = 1").fetchone()[0]
        print(f"\n## Assets: {a_tested}/{a_tot} tested")

        st_rows = conn.execute(
            "SELECT state, COUNT(*) AS cnt FROM intents GROUP BY state"
        ).fetchall()
        st_str = ", ".join(f"{r['state']}={r['cnt']}" for r in st_rows) or "none"
        print(f"## Intents ({st_str})")
        active_intents = conn.execute(
            "SELECT id, parent_id, state, summary FROM intents WHERE state IN ('open','running','exhausted','blocked') ORDER BY id DESC LIMIT 15"
        ).fetchall()
        for it in active_intents:
            par = f" (parent #{it['parent_id']})" if it["parent_id"] else ""
            print(f"- #{it['id']} [{it['state']}]{par}: {it['summary']}")

        facts = conn.execute(
            "SELECT id, intent_id, tag, confidence, summary FROM facts ORDER BY id DESC LIMIT 15"
        ).fetchall()
        print("\n## Recent Facts (latest 15)")
        if not facts:
            print("- (none)")
        else:
            for f in facts:
                tag = f"[{f['tag']}] " if f["tag"] else ""
                src = f" (i#{f['intent_id']})" if f["intent_id"] else ""
                print(f"- #{f['id']} ({f['confidence']}){src}: {tag}{f['summary']}")

        findings = conn.execute(
            "SELECT id, severity, adjusted_severity, status, title, target_url FROM findings ORDER BY id DESC"
        ).fetchall()
        print("\n## Findings")
        if not findings:
            print("- (none)")
        else:
            for fd in findings:
                sev = (fd["adjusted_severity"] or fd["severity"]).upper()
                print(f"- #{fd['id']} [{sev} | {fd['status']}] {fd['title']} -> {fd['target_url']}")


def cmd_export_report(args: argparse.Namespace) -> None:
    db_path = resolve_db_path(args.target, args.base_dir)
    with get_conn(db_path) as conn:
        meta = {r["key"]: r["value"] for r in conn.execute("SELECT key, value FROM meta").fetchall()}
        rows = conn.execute(
            "SELECT * FROM findings WHERE status = 'confirmed' ORDER BY id ASC"
        ).fetchall()
        rows_sorted = sorted(
            rows,
            key=lambda r: (SEVERITY_ORDER.get((r["adjusted_severity"] or r["severity"]).lower(), 9), r["id"]),
        )
        lines = [
            f"# Security Assessment Report: {meta.get('target', args.target)}",
            f"Generated: {now_iso()}",
            f"Goal: {meta.get('goal', '')}",
            f"Confirmed Findings: {len(rows_sorted)}",
            "",
        ]
        for idx, r in enumerate(rows_sorted, 1):
            sev = (r["adjusted_severity"] or r["severity"]).upper()
            lines.extend(
                [
                    f"## {idx}. [{sev}] {r['title']}",
                    f"- **Finding ID:** #{r['id']}",
                    f"- **Vuln Class:** `{r['vulnclass']}`",
                    f"- **Target URL:** `{r['target_url']}`",
                    f"- **PoC / Reproduction:**\n\n{r['poc']}\n",
                    f"- **Evidence:**\n\n{r['evidence']}\n",
                    f"- **Verification Notes:** {r['verification_notes'] or 'Verified independently.'}",
                    "",
                ]
            )
        report = "\n".join(lines)
        if args.out:
            Path(args.out).write_text(report, encoding="utf-8")
            print(f"Report written to {args.out}")
        else:
            print(report)


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="Hermes Bug Bounty SQLite State CLI")
    sub = p.add_subparsers(dest="cmd", required=True)

    def add_common(sp: argparse.ArgumentParser) -> None:
        sp.add_argument("--target", required=True, help="Target slug (e.g. kraken, doit)")
        sp.add_argument("--base-dir", default=None, help="Override workspace root dir")

    sp = sub.add_parser("init", help="Initialize target workspace")
    add_common(sp)
    sp.add_argument("--goal", required=True)
    sp.set_defaults(func=cmd_init)

    sp = sub.add_parser("add-scope", help="Add allow or deny scope rule")
    add_common(sp)
    sp.add_argument("--kind", required=True, choices=["allow", "deny"])
    sp.add_argument("--value", required=True)
    sp.add_argument("--note", default="")
    sp.set_defaults(func=cmd_add_scope)

    sp = sub.add_parser("add-goal", help="Add sub-goal")
    add_common(sp)
    sp.add_argument("--text", required=True)
    sp.set_defaults(func=cmd_add_goal)

    sp = sub.add_parser("prove-goal", help="Mark sub-goal proved by confirmed finding")
    add_common(sp)
    sp.add_argument("--id", type=int, required=True)
    sp.add_argument("--finding-id", type=int, required=True)
    sp.set_defaults(func=cmd_prove_goal)

    sp = sub.add_parser("add-asset", help="Insert in-scope asset")
    add_common(sp)
    sp.add_argument("--kind", required=True)
    sp.add_argument("--value", required=True)
    sp.add_argument("--note", default="")
    sp.set_defaults(func=cmd_add_asset)

    sp = sub.add_parser("mark-tested", help="Mark asset as tested")
    add_common(sp)
    sp.add_argument("--value", required=True)
    sp.set_defaults(func=cmd_mark_tested)

    sp = sub.add_parser("list-untested", help="List untested assets")
    add_common(sp)
    sp.add_argument("--limit", type=int, default=50)
    sp.set_defaults(func=cmd_list_untested)

    sp = sub.add_parser("add-intent", help="Create worker intent")
    add_common(sp)
    sp.add_argument("--summary", required=True)
    sp.add_argument("--parent-id", type=int, default=None)
    sp.set_defaults(func=cmd_add_intent)

    sp = sub.add_parser("update-intent", help="Update intent state")
    add_common(sp)
    sp.add_argument("--id", type=int, required=True)
    sp.add_argument("--state", required=True, choices=["open", "running", "done", "exhausted", "blocked"])
    sp.add_argument("--notes", default=None)
    sp.set_defaults(func=cmd_update_intent)

    sp = sub.add_parser("add-fact", help="Record observation or building block")
    add_common(sp)
    sp.add_argument("--summary", required=True)
    sp.add_argument("--intent-id", type=int, default=None)
    sp.add_argument("--confidence", default="observed", choices=["observed", "inferred"])
    sp.add_argument("--tag", default="")
    sp.set_defaults(func=cmd_add_fact)

    sp = sub.add_parser("add-finding", help="Submit candidate finding")
    add_common(sp)
    sp.add_argument("--severity", required=True, choices=["low", "medium", "high", "critical"])
    sp.add_argument("--vulnclass", required=True)
    sp.add_argument("--title", required=True)
    sp.add_argument("--target-url", required=True)
    sp.add_argument("--poc", required=True)
    sp.add_argument("--evidence", required=True)
    sp.add_argument("--intent-id", type=int, default=None)
    sp.set_defaults(func=cmd_add_finding)

    sp = sub.add_parser("verify-finding", help="Record verifier verdict")
    add_common(sp)
    sp.add_argument("--id", type=int, required=True)
    sp.add_argument("--verdict", required=True, choices=["confirmed", "false_positive", "duplicate", "inconclusive"])
    sp.add_argument("--adjusted-severity", default=None, choices=["low", "medium", "high", "critical"])
    sp.add_argument("--duplicate-of", type=int, default=None)
    sp.add_argument("--notes", required=True)
    sp.set_defaults(func=cmd_verify_finding)

    sp = sub.add_parser("list-findings", help="List findings")
    add_common(sp)
    sp.add_argument("--status", default=None, choices=["pending", "confirmed", "false_positive", "duplicate", "inconclusive"])
    sp.add_argument("--verbose", action="store_true")
    sp.set_defaults(func=cmd_list_findings)

    sp = sub.add_parser("overview", help="Show full graph overview")
    add_common(sp)
    sp.set_defaults(func=cmd_overview)

    sp = sub.add_parser("export-report", help="Export confirmed findings to Markdown")
    add_common(sp)
    sp.add_argument("--out", default=None)
    sp.set_defaults(func=cmd_export_report)

    return p


if __name__ == "__main__":
    parser = build_parser()
    ns = parser.parse_args()
    ns.func(ns)
