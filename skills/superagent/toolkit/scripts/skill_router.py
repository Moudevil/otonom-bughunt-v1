#!/usr/bin/env python3
"""
skill_router.py — deterministic skill router over the local Hermes skill library
(adapted from SUPERAGENT V10's keyword-weighted router)

Scores every installed skill against an operator request and returns the PRIMARY
match plus SUPPORTING skills. Ties are reported, never silently resolved.

Ranking, in priority order:
  1. A hit on the skill's own NAME beats a hit that only exists in its description.
     Without this, "signature" routes `jwt alg none` to the Permit2 skill and
     "audit" routes everything to audit-*.
  2. Hitting the name's HEAD token (`jwt` in hunt-jwt-crypto) beats hitting a
     secondary token (`signature` in hunt-permit2-signature).
  3. Matching several distinct name tokens beats matching one name token.
  4. Longer / multi-word terms are more informative than short ones.
  5. Description hits add a little, enough to break near-ties only.

Table source: %LOCALAPPDATA%/hermes/workflows/skill-keywords.json, generated from
every SKILL.md with --build. Falls back to an AGENTS.md keyword table if a
V10-style pack is installed.

Zero external deps (stdlib).

Usage:
    python skill_router.py "idor cross tenant api"
    python skill_router.py --json "race condition coupon redeem"
    python skill_router.py --build
"""
from __future__ import annotations

import json
import os
import pathlib
import re
import sys
from dataclasses import dataclass, field
from typing import List

HERMES = pathlib.Path(os.path.expandvars(r"%LOCALAPPDATA%\hermes"))
TABLE_JSON = HERMES / "workflows" / "skill-keywords.json"
SKILLS = HERMES / "skills"
AGENTS = HERMES / "AGENTS.md"

PRIMARY_PHRASE = 9.0    # whole skill name appears in the query
NAME_TOKEN = 3.0        # one token of the skill name appears
HEAD_BONUS = 4.0        # ...and that token leads the name
ALIAS_BONUS = 12.0      # an explicit alias phrase matched
CORE_BONUS = 3.0        # the skill's core name (minus generic prefix) matched
DESC_PHRASE = 1.2       # multi-word description phrase appears
DESC_WORD = 0.4         # single description word appears

GENERIC = {"api", "app", "apps", "audit", "audits", "test", "tests", "tool",
           "tools", "data", "code", "file", "files", "user", "users", "list",
           "get", "set", "run", "bug", "bugs", "hunt", "hunts", "security",
           "report", "reports", "write", "build", "create", "make", "new",
           "add", "fix", "check", "scan", "skill", "skills", "and", "the",
           "for", "with", "when", "use", "uses", "used", "using", "can",
           "not", "that", "this", "from", "into", "your", "you", "are",
           "also", "any", "all", "one", "two", "each", "every", "plus", "via",
           # too generic to identify a skill on its own; they recur across domains
           "control", "access", "level", "service", "support", "simple", "basic",
           "general", "common", "full", "auto", "multi", "advanced"}

STOP = GENERIC | {"should", "must", "will", "has", "have", "its", "but",
                  "need", "needs", "want", "wants", "then", "than", "them",
                  "they", "there", "here", "which", "what", "how", "why",
                  "against", "about", "over", "under", "between", "using"}


@dataclass
class SkillKeywords:
    skill: str
    name_phrase: str = ""
    head: str = ""
    name_tokens: List[str] = field(default_factory=list)
    desc_phrases: List[str] = field(default_factory=list)
    desc_words: List[str] = field(default_factory=list)
    path: str = ""
    aliases: List[str] = field(default_factory=list)
    core: str = ""



# Ambiguous skills need explicit alias phrases. Without these, a query like
# "account takeover" routes to hunt-ns-mx-takeover on the shared word "takeover".
SKILL_ALIASES = {
    "hunt-ato": ["account takeover", "ato", "akun diambil alih"],
    "hunt-k8s": ["kubernetes", "k8s", "kubelet", "container escape"],
    "hunt-ssti": ["ssti", "server side template injection", "template injection"],
    "hunt-csrf": ["csrf", "cross site request forgery"],
    "hunt-xss": ["xss", "cross site scripting"],
    "hunt-dom": ["dom clobbering", "dom xss", "postmessage hijack",
                 "client side dom"],
    "hunt-ssrf": ["ssrf", "server side request forgery"],
    "hunt-rce": ["rce", "remote code execution", "command injection"],
    "hunt-sqli": ["sqli", "sql injection"],
    "hunt-lfi": ["lfi", "path traversal", "local file inclusion"],
    "hunt-xxe": ["xxe", "xml external entity"],
    "hunt-idor": ["idor", "bola", "broken object level authorization",
                  "insecure direct object reference"],
    "hunt-api-misconfig": ["mass assignment", "bopla", "prototype pollution",
                           "api misconfiguration"],
    "hunt-mfa-bypass": ["mfa bypass", "2fa bypass", "otp bypass"],
    "hunt-oauth": ["oauth", "oidc", "redirect uri"],
    "hunt-saml": ["saml", "xsw", "xml signature wrapping"],
    "hunt-deserialization": ["deserialization", "insecure deserialization"],
    "hunt-jwt-crypto": ["jwt", "alg none", "kid injection"],
    "hunt-graphql": ["graphql", "introspection"],
    "graphql-audit": ["graphql", "introspection"],
    "hunt-cache-poison": ["cache poisoning", "web cache poisoning"],
    "hunt-race-condition": ["race condition", "toctou", "double spend"],
    "hunt-file-upload": ["file upload", "webshell upload"],
    "hunt-business-logic": ["business logic", "price tampering"],
    "hunt-open-redirect": ["open redirect"],
    "hunt-subdomain": ["subdomain takeover", "dangling cname"],
    "hunt-vault-inflation": ["vault inflation", "share price manipulation"],
    "smart-contract-audit": ["smart contract", "solidity audit"],
}

# generic prefixes stripped when computing a skill's core name
GENERIC_PREFIX = {"hunt", "cyber", "test", "check"}

# ---------- table building ---------------------------------------------------

def _read_desc(p: pathlib.Path) -> str:
    try:
        head = p.read_text(encoding="utf-8", errors="ignore")[:8000]
    except OSError:
        return ""
    m = re.search(r"^description:\s*[>|][-+]?\s*$", head, re.M)
    if m:
        lines = []
        for ln in head[m.end():].splitlines():
            if not ln.strip():
                if lines:
                    break
                continue
            if not ln.startswith((" ", "\t")):
                break
            lines.append(ln.strip())
        if lines:
            return " ".join(lines)
    m = re.search(r"^description:\s*(.+)$", head, re.M)
    return m.group(1).strip().strip("\"'") if m else ""


def _desc_terms(desc: str):
    low = desc.lower()
    phrases = [p.strip(" .") for p in re.findall(r'"([^"]{4,60})"', low)]
    phrases += [c.strip(" .") for c in re.split(r"[,;()]", low)
                if 2 <= len(c.split()) <= 6]
    phrases = [p for p in dict.fromkeys(phrases)
               if p and p not in STOP and len(p) > 4][:12]
    words = [w for w in re.findall(r"[a-z][a-z0-9+#./-]{3,}", low)]
    words = [w for w in dict.fromkeys(words)
             if w not in STOP and w not in phrases][:45]
    return phrases, words


def build_table(out: pathlib.Path = TABLE_JSON) -> List[dict]:
    rows, seen = [], set()
    for p in SKILLS.rglob("SKILL.md"):
        if set(p.parts) & {"__pycache__", ".archive", ".git", "node_modules", ".trash"}:
            continue
        name = p.parent.name
        if name in seen:
            continue
        seen.add(name)
        rows.append({"skill": name, "desc": _read_desc(p),
                     "path": str(p.relative_to(SKILLS)).replace("\\", "/")})
    rows.sort(key=lambda r: r["skill"])
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(rows, indent=1, ensure_ascii=False), encoding="utf-8")
    return rows


def _make_row(name: str, desc: str, path: str = "") -> SkillKeywords:
    raw_tokens = [x for x in re.split(r"[-_\s]+", name.lower()) if x]
    name_tokens = [x for x in raw_tokens if len(x) > 2 and x not in GENERIC]
    phrases, words = _desc_terms(desc)
    return SkillKeywords(
        skill=name,
        name_phrase=name.replace("-", " ").lower(),
        head=name_tokens[0] if name_tokens else (raw_tokens[0] if raw_tokens else name.lower()),
        name_tokens=name_tokens,
        desc_phrases=phrases,
        desc_words=words,
        path=path,
        aliases=SKILL_ALIASES.get(name, []),
        core="-".join(t for t in name_tokens if t not in GENERIC_PREFIX),
    )


def load_table(path: pathlib.Path = TABLE_JSON) -> List[SkillKeywords]:
    if path.is_file():
        data = json.loads(path.read_text(encoding="utf-8"))
        return [_make_row(d.get("skill", ""), d.get("desc", ""), d.get("path", ""))
                for d in data]
    if AGENTS.is_file():
        return parse_agents_table(AGENTS)
    return []


def parse_agents_table(agents_path: pathlib.Path) -> List[SkillKeywords]:
    text = agents_path.read_text(encoding="utf-8", errors="ignore")
    rows: List[SkillKeywords] = []
    in_table = False
    for line in text.splitlines():
        if line.startswith("SKILL") and "HIGH WEIGHT" in line:
            in_table = True
            continue
        if not in_table:
            continue
        if line.startswith("```") or not line.strip():
            if rows:
                break
            continue
        if set(line.strip()) <= {"-", "|", " "}:
            continue
        cells = [c.strip() for c in line.split("|")]
        if len(cells) < 2 or not re.match(r"^[A-Za-z0-9_:/-]+$", cells[0]):
            continue
        sk = _make_row(cells[0], ",".join(cells[1:4]))
        sk.name_tokens += [t.strip() for t in cells[1].split(",")
                           if t.strip() and t.strip() not in GENERIC]
        rows.append(sk)
    return rows


# ---------- scoring ----------------------------------------------------------

def _count(term: str, text: str) -> int:
    if not term:
        return 0
    if " " in term:
        return text.count(term)
    return len(re.findall(rf"(?<![a-z0-9]){re.escape(term)}(?![a-z0-9])", text))


def _specificity(term: str) -> float:
    words = term.split()
    return (1.0 + 0.7 * (len(words) - 1)) * (1.0 + min(len(term), 20) / 60.0)


# operator shorthand -> canonical vocabulary used in skill names/descriptions
SYNONYMS = {
    "bola": "idor object level authorization",
    "bopla": "mass assignment api misconfig endpoint",
    "bac": "access control idor",
    "a-to": "account takeover",
    "ato": "account takeover",
    "ssrf": "ssrf server side request forgery",
    "rce": "rce command injection code execution",
    "xss": "xss cross site scripting",
    "csrf": "csrf cross site request forgery",
    "lfi": "lfi path traversal file inclusion",
    "ssti": "ssti template injection",
    "xxe": "xxe xml external entity",
    "sqli": "sqli sql injection",
    "jwt": "jwt token crypto",
    "2fa": "mfa bypass otp",
    "mfa": "mfa bypass otp",
    "hpp": "http parameter pollution",
    "cors": "cors origin",
    "race": "race condition",
    "toctou": "race condition",
    "deser": "deserialization",
    "graphql": "graphql introspection",
    "k8s": "kubernetes",
    "cloud": "cloud misconfiguration",
    "bounty": "bug bounty",
    "laporan": "report writing",
    # Indonesian operator vocabulary
    "konten": "content",
    "analisa": "analytics",
    "analisis": "analytics",
    "performa": "analytics",
    "jualan": "monetization pricing",
    "jual": "monetization pricing",
    "cuan": "monetization revenue",
    "omzet": "revenue",
    "naskah": "copywriting script",
    "iklan": "copywriting",
    "artikel": "content writing",
    "thread": "content thread",
    "carousel": "content carousel",
    "video": "video pipeline",
    "suara": "voice",
    "briefing": "briefing daily",
    "riset": "research",
    "debug": "systematic debugging",
    "perbaiki": "debugging fix",
    "otomatis": "automation",
    "jadwal": "cron schedule",
    "klien": "client revenue",
    "proposal": "client revenue product spec",
    "harga": "pricing monetization",
    "mass assignment": "mass assignment api misconfig",
    "prototype pollution": "prototype pollution api misconfig",
    "bopla": "mass assignment api misconfig endpoint",
    "draft": "report writing gmail draft",
}


def expand(query: str) -> str:
    q = query.lower()
    extra = [v for k, v in SYNONYMS.items()
             if re.search(rf"(?<![a-z0-9]){re.escape(k)}(?![a-z0-9])", q)]
    return q + (" " + " ".join(extra) if extra else "")


def _route_on(q: str, q_ctx: str, table: List[SkillKeywords]) -> dict:
    """Score the table against an already-normalised query pair."""
    scored = []

    for sk in table:
        hits, matched = [], set()
        name_score = 0.0

        n = _count(sk.name_phrase, q)
        if n:
            name_score += PRIMARY_PHRASE * _specificity(sk.name_phrase) * min(n, 2)
            hits.append(sk.name_phrase)
            matched.update(sk.name_tokens)

        for tok in sk.name_tokens:
            n = _count(tok, q)
            if not n:
                continue
            name_score += NAME_TOKEN * _specificity(tok) * min(n, 2)
            if tok == sk.head:
                name_score += HEAD_BONUS
            matched.add(tok)
            hits.append(tok)

        # explicit aliases: the phrase an operator actually types for this skill
        for al in sk.aliases:
            n = _count(al, q)
            if not n:
                continue
            name_score += ALIAS_BONUS * _specificity(al) * min(n, 2)
            matched.add(al)
            hits.append(al)

        # core name (name minus generic prefix) matched inside a longer phrase:
        # "account takeover password reset" must still favour hunt-ato over a
        # skill that merely shares one token.
        if sk.core and " " not in sk.core:
            n = _count(sk.core, q)
            if n and sk.core not in matched:
                name_score += CORE_BONUS
                matched.add(sk.core)
                hits.append(sk.core)

        desc_score = 0.0
        for ph in sk.desc_phrases:
            if len(ph) > 4 and _count(ph, q_ctx):
                desc_score += DESC_PHRASE * _specificity(ph)
                hits.append(ph)
        for w in sk.desc_words:
            if _count(w, q_ctx):
                desc_score += DESC_WORD * _specificity(w)

        if not name_score and desc_score < DESC_PHRASE * 2:
            continue

        coverage = 1.0 + 0.6 * max(0, len(matched) - 1)
        total_name = name_score * coverage
        scored.append({
            "skill": sk.skill,
            "score": round(total_name + desc_score, 2),
            "name_score": round(total_name, 2),
            "desc_score": round(desc_score, 2),
            "hits": sorted(set(hits))[:8],
            "path": sk.path,
        })

    scored.sort(key=lambda x: (-x["name_score"], -x["desc_score"], x["skill"]))
    if not scored:
        return {"primary": None, "supporting": [], "tie": False,
                "tie_with": [], "table_size": len(table)}

    top = scored[0]
    tied = [x for x in scored
            if abs(x["name_score"] - top["name_score"]) < 0.01
            and abs(x["desc_score"] - top["desc_score"]) < 0.01]
    supporting = [x for x in scored[1:]
                  if x["name_score"] >= top["name_score"] * 0.55][:5]
    return {"primary": top, "supporting": supporting,
            "tie": len(tied) > 1,
            "tie_with": [x["skill"] for x in tied[1:]] if len(tied) > 1 else [],
            "table_size": len(table)}



def route(query: str, table: List[SkillKeywords] | None = None) -> dict:
    """Route a request to a skill.

    Two passes, in this order:

      1. Score against the RAW query. Operator vocabulary is usually already the
         skill's own vocabulary ("repurpose", "jwt", "idor"), and trusting it
         first stops an injected synonym from stealing the match.
      2. Only if pass 1 produced no name-level match at all, retry with the
         synonym-expanded query. That is what makes shorthand work: "bola" ->
         "idor object level authorization", "analisa performa konten" ->
         "content analytics".

    The returned dict records which pass won, so a surprising route is debuggable.
    """
    table = table if table is not None else load_table()
    raw = query.lower()
    res = _route_on(raw, expand(query), table)
    if res.get("primary") and res["primary"].get("name_score", 0) > 0:
        res["pass"] = "raw"
        return res

    expanded = expand(query)
    if expanded != raw:
        res2 = _route_on(expanded, expanded, table)
        if res2.get("primary") and res2["primary"].get("name_score", 0) > 0:
            res2["pass"] = "expanded"
            res2["expanded_query"] = expanded
            return res2

    res["pass"] = "raw"
    return res


# ---------- CLI --------------------------------------------------------------

def main(argv: List[str]) -> int:
    args = argv[1:]
    as_json = "--json" in args
    do_build = "--build" in args
    words = [a for a in args if not a.startswith("--")]

    if do_build:
        rows = build_table()
        print(f"table built: {len(rows)} skills -> {TABLE_JSON}")

    query = " ".join(words).strip()
    if not query:
        if do_build:
            return 0
        if not sys.stdin.isatty():
            query = sys.stdin.read().strip()
    if not query:
        print('usage: skill_router.py [--json] [--build] "<request>"', file=sys.stderr)
        return 1

    res = route(query)
    if as_json:
        print(json.dumps({"query": query, **res}, indent=2, ensure_ascii=False))
        return 0
    if not res["primary"]:
        print(f"no match for: {query}")
        return 1
    p = res["primary"]
    print(f'query: "{query}"')
    print(f"  PRIMARY   {p['skill']:<34} {p['score']:>7}  hits: {', '.join(p['hits'][:6])}")
    for s in res["supporting"]:
        print(f"  support   {s['skill']:<34} {s['score']:>7}  hits: {', '.join(s['hits'][:4])}")
    if res["tie"]:
        print(f"  TIE with: {', '.join(res['tie_with'])} - disambiguate the request")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
