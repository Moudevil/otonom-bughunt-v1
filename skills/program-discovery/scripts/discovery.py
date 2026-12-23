#!/usr/bin/env python3
"""
discovery.py — self-hosted VDP / bug-bounty PROGRAM discovery (not per-target hunting).

Finds self-managed VDP/bounty programs (and self-hosted bounty portals), detects
FRESH/new ones vs a local catalog, parses their policy/scope, and presents them so
a human can choose: hunt now / queue / skip. It NEVER auto-hunts.

stdlib-only. Network is best-effort and fail-soft: a source that errors or lacks an
API key is skipped and logged; other sources continue (never-stop for discovery).

Catalog: SQLite at  $BB_DISCOVERY_DIR  or  ~/.hermes/bb-discovery/catalog.db
Optional API keys (env): SHODAN_API_KEY ; CENSYS_API_ID + CENSYS_API_SECRET ;
                         FOFA_EMAIL + FOFA_KEY ; GITHUB_TOKEN
"""
import argparse, json, os, re, sqlite3, sys, time, hashlib, urllib.request, urllib.error, urllib.parse
from datetime import datetime, timezone

UA = "otonom-bughunt-discovery/1.0 (+security-research; contact in security.txt)"

# Known managed platforms — a program whose policy/securitytxt lives here is NOT
# self-hosted, so it is marked platform_hosted and excluded from "self-host" lists.
PLATFORM_DOMAINS = {
    "hackerone.com", "bugcrowd.com", "intigriti.com", "yeswehack.com",
    "hackenproof.com", "immunefi.com", "openbugbounty.org", "huntr.com",
    "huntr.dev", "yogosha.com", "synack.com", "cobalt.io", "zerocopter.com",
    "bugbounty.jp", "safehats.com", "federacy.com", "hackerone.net",
}
DISCLOSE_DIODB = "https://raw.githubusercontent.com/disclose/diodb/master/program-list.json"

# ----------------------------------------------------------------------------- utils
def now_iso():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

def log(msg):
    sys.stderr.write(f"[discovery {now_iso()}] {msg}\n"); sys.stderr.flush()

def norm_host(value):
    if not value:
        return ""
    v = value.strip().lower()
    v = re.sub(r"^[a-z]+://", "", v)          # scheme
    v = v.split("/")[0].split("?")[0]          # path/query
    v = v.split("@")[-1]                        # userinfo
    v = v.split(":")[0]                         # port
    if v.startswith("www."):
        v = v[4:]
    return v.strip(". ")

def reg_domain(host):
    """crude eTLD+1 (good enough for dedup/classification; not a PSL)."""
    host = norm_host(host)
    parts = host.split(".")
    if len(parts) <= 2:
        return host
    # handle common 2-label TLDs
    two = {"co.uk","com.au","co.jp","com.br","co.id","or.id","go.id","ac.id",
           "com.sg","com.my","co.za","com.tr","co.in","com.mx","gov.uk","org.uk"}
    if ".".join(parts[-2:]) in two and len(parts) >= 3:
        return ".".join(parts[-3:])
    return ".".join(parts[-2:])

def is_platform(url):
    return reg_domain(norm_host(url)) in PLATFORM_DOMAINS

def slug_for(domain):
    return re.sub(r"[^a-z0-9]+", "-", reg_domain(domain)).strip("-") or "program"

def http_get(url, timeout=15, headers=None):
    h = {"User-Agent": UA, "Accept": "*/*"}
    if headers:
        h.update(headers)
    req = urllib.request.Request(url, headers=h)
    with urllib.request.urlopen(req, timeout=timeout) as r:   # respects *_proxy env
        data = r.read()
        ctype = r.headers.get("Content-Type", "")
        return r.status, ctype, data
    return None, None, None

# ----------------------------------------------------------------------------- db
def db_path(args):
    base = args.base_dir or os.environ.get("BB_DISCOVERY_DIR") or os.path.expanduser("~/.hermes/bb-discovery")
    os.makedirs(base, exist_ok=True)
    return os.path.join(base, "catalog.db")

SCHEMA = """
CREATE TABLE IF NOT EXISTS programs(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  domain TEXT UNIQUE NOT NULL,       -- registrable domain (dedup key)
  name TEXT, url TEXT, policy_url TEXT, securitytxt_url TEXT, contact TEXT,
  kind TEXT,                          -- vdp | bounty | unknown
  platform_hosted INTEGER DEFAULT 0,  -- 1 = managed platform (excluded from self-host)
  self_hosted_portal INTEGER DEFAULT 0,
  authorized_hint TEXT,               -- safe-harbor / authorization signal
  source TEXT,
  first_seen TEXT, last_seen TEXT,
  content_hash TEXT,
  status TEXT DEFAULT 'new',          -- new | queued | onboarded | skipped | changed
  note TEXT
);
"""

def connect(args):
    con = sqlite3.connect(db_path(args))
    con.row_factory = sqlite3.Row
    con.executescript(SCHEMA)
    return con

def upsert(con, prog, source):
    """Insert a candidate; return (status, is_fresh). Fresh = new domain, or
    an existing one whose content_hash changed (e.g. added a bounty)."""
    dom = reg_domain(prog.get("domain") or prog.get("url") or prog.get("policy_url") or "")
    if not dom:
        return ("skip", False)
    blob = json.dumps({k: prog.get(k) for k in
                       ("name","policy_url","kind","authorized_hint","contact")}, sort_keys=True)
    chash = hashlib.sha256(blob.encode()).hexdigest()[:16]
    row = con.execute("SELECT id, content_hash, status FROM programs WHERE domain=?", (dom,)).fetchone()
    ts = now_iso()
    if row is None:
        con.execute("""INSERT INTO programs(domain,name,url,policy_url,securitytxt_url,contact,
                       kind,platform_hosted,self_hosted_portal,authorized_hint,source,
                       first_seen,last_seen,content_hash,status)
                       VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,'new')""",
                    (dom, prog.get("name"), prog.get("url"), prog.get("policy_url"),
                     prog.get("securitytxt_url"), prog.get("contact"), prog.get("kind","unknown"),
                     1 if prog.get("platform_hosted") else 0,
                     1 if prog.get("self_hosted_portal") else 0,
                     prog.get("authorized_hint"), source, ts, ts, chash))
        con.commit()
        return ("new", True)
    # existing
    if row["content_hash"] != chash:
        new_status = "changed" if row["status"] in ("onboarded","skipped","queued") else "new"
        con.execute("""UPDATE programs SET name=?,url=?,policy_url=?,securitytxt_url=?,contact=?,
                       kind=?,platform_hosted=?,self_hosted_portal=?,authorized_hint=?,
                       last_seen=?,content_hash=?,status=? WHERE id=?""",
                    (prog.get("name"), prog.get("url"), prog.get("policy_url"),
                     prog.get("securitytxt_url"), prog.get("contact"), prog.get("kind","unknown"),
                     1 if prog.get("platform_hosted") else 0,
                     1 if prog.get("self_hosted_portal") else 0,
                     prog.get("authorized_hint"), ts, chash, new_status, row["id"]))
        con.commit()
        return ("changed", True)
    con.execute("UPDATE programs SET last_seen=? WHERE id=?", (ts, row["id"]))
    con.commit()
    return ("seen", False)

# ----------------------------------------------------------------------------- parsing
SECTXT_FIELDS = ("contact","policy","expires","encryption","acknowledgments",
                 "preferred-languages","canonical","hiring","csaf")

def parse_security_txt(text):
    out = {}
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith("#") or ":" not in line:
            continue
        k, _, v = line.partition(":")
        k = k.strip().lower(); v = v.strip()
        if k in SECTXT_FIELDS:
            out.setdefault(k, []).append(v)
    return out

def classify_from_policy(name, policy_url, text=""):
    """Decide kind (bounty/vdp), platform_hosted, authorization hint."""
    hay = f"{name or ''} {policy_url or ''} {text or ''}".lower()
    platform = is_platform(policy_url) or any(p in hay for p in PLATFORM_DOMAINS)
    bounty = any(w in hay for w in ("bounty","reward","payout","bounties","monetary","$","idr","usd"))
    vdp = any(w in hay for w in ("vulnerability disclosure","vdp","responsible disclosure",
                                 "security.txt","report a vulnerability","coordinated disclosure"))
    kind = "bounty" if bounty else ("vdp" if vdp else "unknown")
    auth = None
    if any(w in hay for w in ("safe harbor","safe-harbor","authorize","authorized","we will not pursue",
                              "good faith","does not pursue legal")):
        auth = "safe-harbor/authorization language present"
    elif any(w in hay for w in ("do not test","prohibited","no testing","not permitted")):
        auth = "WARNING: restrictive/prohibitive language present"
    return kind, platform, auth

# ----------------------------------------------------------------------------- sources
def source_disclose(con, limit):
    """disclose.io diodb — curated VDP/bounty directory; backbone passive source."""
    added = fresh = 0
    try:
        st, ctype, data = http_get(DISCLOSE_DIODB, timeout=30)
        entries = json.loads(data.decode("utf-8", "replace"))
    except Exception as e:
        log(f"disclose.io source skipped: {e}")
        return (0, 0)
    for e in entries:
        if limit and added >= limit:
            break
        policy = e.get("policy_url") or ""
        company = e.get("url") or ""
        name = e.get("program_name") or e.get("name") or ""
        contact = e.get("contact_email") or e.get("preferred_contact") or ""
        dom = reg_domain(norm_host(company or policy))
        if not dom:
            continue
        platform = is_platform(policy)
        bounty = bool(e.get("offers_bounty"))
        kind = "bounty" if bounty else "vdp"
        auth = None
        sh = (e.get("safe_harbor") or "").lower()
        if sh in ("full","partial","yes","true"):
            auth = f"safe_harbor={sh}"
        prog = {"domain": dom, "name": name, "url": company, "policy_url": policy,
                "securitytxt_url": e.get("securitytxt_url"), "contact": contact,
                "kind": kind, "platform_hosted": platform, "authorized_hint": auth}
        status, isf = upsert(con, prog, "disclose.io")
        if status != "skip":
            added += 1
        if isf:
            fresh += 1
    return (added, fresh)

def source_securitytxt(con, domains):
    """Probe /.well-known/security.txt (+ /security.txt) on given domains."""
    added = fresh = 0
    for d in domains:
        d = norm_host(d)
        if not d:
            continue
        txt = None; found_url = None
        for path in ("/.well-known/security.txt", "/security.txt"):
            url = f"https://{d}{path}"
            try:
                st, ctype, data = http_get(url, timeout=12)
                if st == 200 and data:
                    body = data.decode("utf-8", "replace")
                    if "contact" in body.lower():
                        txt = body; found_url = url; break
            except Exception as e:
                log(f"security.txt {url} skipped: {e}")
        if not txt:
            continue
        fields = parse_security_txt(txt)
        policy = (fields.get("policy") or [""])[0]
        contact = ", ".join(fields.get("contact", []))[:300]
        kind, platform, auth = classify_from_policy(d, policy, txt)
        prog = {"domain": reg_domain(d), "name": d, "url": f"https://{d}",
                "policy_url": policy, "securitytxt_url": found_url, "contact": contact,
                "kind": kind, "platform_hosted": platform, "authorized_hint": auth}
        status, isf = upsert(con, prog, "security.txt")
        if status != "skip":
            added += 1
        if isf:
            fresh += 1
    return (added, fresh)

def source_crtsh_expand(keyword, limit=200):
    """Use crt.sh to expand a keyword/org into candidate domains to probe."""
    doms = set()
    try:
        url = "https://crt.sh/?q=" + urllib.parse.quote(f"%.{keyword}") + "&output=json"
        st, ctype, data = http_get(url, timeout=30)
        for row in json.loads(data.decode("utf-8", "replace")):
            for nm in (row.get("name_value") or "").splitlines():
                nm = norm_host(nm.replace("*.", ""))
                if nm:
                    doms.add(reg_domain(nm))
            if len(doms) >= limit:
                break
    except Exception as e:
        log(f"crt.sh expand skipped: {e}")
    return sorted(doms)

def _key_gated(con, name, env_keys, runner):
    missing = [k for k in env_keys if not os.environ.get(k)]
    if missing:
        log(f"{name} source skipped: missing env {', '.join(missing)} (set on VPS ~/.hermes/.env)")
        return (0, 0)
    try:
        return runner(con)
    except Exception as e:
        log(f"{name} source error (skipped): {e}")
        return (0, 0)

def source_shodan(con, limit):
    def run(con):
        key = os.environ["SHODAN_API_KEY"]
        # security.txt-bearing hosts; self-managed signal
        q = urllib.parse.quote('http.component:"security.txt" -http.title:"HackerOne"')
        url = f"https://api.shodan.io/shodan/host/search?key={key}&query={q}&limit={limit or 50}"
        st, ct, data = http_get(url, timeout=30)
        js = json.loads(data.decode("utf-8", "replace"))
        a = f = 0
        for m in js.get("matches", [])[: (limit or 50)]:
            host = norm_host(m.get("hostnames", [None])[0] or m.get("ip_str", ""))
            if not host:
                continue
            prog = {"domain": reg_domain(host), "name": host, "url": f"https://{host}",
                    "policy_url": "", "contact": "", "kind": "unknown",
                    "platform_hosted": False}
            s, isf = upsert(con, prog, "shodan")
            if s != "skip": a += 1
            if isf: f += 1
        return (a, f)
    return _key_gated(con, "shodan", ["SHODAN_API_KEY"], run)

def source_censys(con, limit):
    def run(con):
        import base64
        uid = os.environ["CENSYS_API_ID"]; sec = os.environ["CENSYS_API_SECRET"]
        auth = base64.b64encode(f"{uid}:{sec}".encode()).decode()
        body = json.dumps({"q": 'services.http.response.body: "security.txt"',
                           "per_page": limit or 50}).encode()
        req = urllib.request.Request("https://search.censys.io/api/v2/hosts/search",
                                     data=body, method="POST",
                                     headers={"Authorization": f"Basic {auth}",
                                              "Content-Type": "application/json", "User-Agent": UA})
        with urllib.request.urlopen(req, timeout=30) as r:
            js = json.loads(r.read().decode("utf-8", "replace"))
        a = f = 0
        for h in js.get("result", {}).get("hits", []):
            names = h.get("dns", {}).get("names") or []
            host = norm_host(names[0]) if names else norm_host(h.get("ip", ""))
            if not host:
                continue
            prog = {"domain": reg_domain(host), "name": host, "url": f"https://{host}",
                    "kind": "unknown", "platform_hosted": False}
            s, isf = upsert(con, prog, "censys")
            if s != "skip": a += 1
            if isf: f += 1
        return (a, f)
    return _key_gated(con, "censys", ["CENSYS_API_ID", "CENSYS_API_SECRET"], run)

def source_fofa(con, limit):
    def run(con):
        import base64
        email = os.environ["FOFA_EMAIL"]; key = os.environ["FOFA_KEY"]
        qb = base64.b64encode(b'body="security.txt" && body="Contact:"').decode()
        url = (f"https://fofa.info/api/v1/search/all?email={urllib.parse.quote(email)}"
               f"&key={key}&qbase64={urllib.parse.quote(qb)}&size={limit or 50}&fields=host,domain")
        st, ct, data = http_get(url, timeout=30)
        js = json.loads(data.decode("utf-8", "replace"))
        a = f = 0
        for row in js.get("results", []):
            host = norm_host(row[0] if isinstance(row, list) else row)
            if not host:
                continue
            prog = {"domain": reg_domain(host), "name": host, "url": f"https://{host}",
                    "kind": "unknown", "platform_hosted": False}
            s, isf = upsert(con, prog, "fofa")
            if s != "skip": a += 1
            if isf: f += 1
        return (a, f)
    return _key_gated(con, "fofa", ["FOFA_EMAIL", "FOFA_KEY"], run)

def source_github(con, limit):
    """GitHub code search for security.txt Policy lines (fresh program signal).
    Works unauthenticated at a low rate; GITHUB_TOKEN raises the limit."""
    added = fresh = 0
    try:
        q = urllib.parse.quote('filename:security.txt "Policy:"')
        url = f"https://api.github.com/search/code?q={q}&per_page={min(limit or 30,50)}"
        hdr = {"Accept": "application/vnd.github+json"}
        tok = os.environ.get("GITHUB_TOKEN")
        if tok:
            hdr["Authorization"] = f"Bearer {tok}"
        st, ct, data = http_get(url, timeout=30, headers=hdr)
        js = json.loads(data.decode("utf-8", "replace"))
        for it in js.get("items", []):
            repo = (it.get("repository") or {}).get("full_name", "")
            hp = (it.get("repository") or {}).get("homepage") or ""
            dom = reg_domain(norm_host(hp)) if hp else ""
            if not dom:
                continue
            prog = {"domain": dom, "name": repo, "url": hp, "policy_url": "",
                    "kind": "unknown", "platform_hosted": is_platform(hp)}
            s, isf = upsert(con, prog, "github")
            if s != "skip": added += 1
            if isf: fresh += 1
    except Exception as e:
        log(f"github source skipped: {e}")
    return (added, fresh)

# ----------------------------------------------------------------------------- commands
def cmd_init(args):
    con = connect(args)
    print(f"catalog: {db_path(args)}")
    con.close()

def cmd_scan(args):
    con = connect(args)
    want = set(args.source or ["passive"])
    if "all" in want:
        want = {"passive", "shodan", "censys", "fofa", "github"}
    totals = {}
    seeds = []
    if args.seed and os.path.exists(args.seed):
        seeds = [l.strip() for l in open(args.seed) if l.strip() and not l.startswith("#")]
    if args.expand:
        seeds += source_crtsh_expand(args.expand, args.limit or 200)
    if "passive" in want:
        totals["disclose.io"] = source_disclose(con, args.limit)
        if seeds:
            totals["security.txt"] = source_securitytxt(con, seeds)
    if "github" in want:
        totals["github"] = source_github(con, args.limit)
    if "shodan" in want:
        totals["shodan"] = source_shodan(con, args.limit)
    if "censys" in want:
        totals["censys"] = source_censys(con, args.limit)
    if "fofa" in want:
        totals["fofa"] = source_fofa(con, args.limit)
    a = sum(t[0] for t in totals.values()); f = sum(t[1] for t in totals.values())
    for s, (ca, cf) in totals.items():
        print(f"  {s:14s} candidates={ca:-4d} fresh={cf}")
    print(f"TOTAL candidates={a} fresh={f}")
    newc = con.execute("SELECT COUNT(*) FROM programs WHERE status IN ('new','changed') AND platform_hosted=0").fetchone()[0]
    print(f"self-hosted awaiting your decision (status new/changed): {newc}  -> discovery.py list --new")
    con.close()

def _fmt(row):
    flag = "PLATFORM" if row["platform_hosted"] else "self-host"
    auth = row["authorized_hint"] or "-"
    return (f"#{row['id']:<4} [{row['status']:<9}] {flag:<9} {row['kind']:<7} "
            f"{row['domain']:<28} {(row['name'] or '')[:28]:<28} auth:{auth}")

def cmd_list(args):
    con = connect(args)
    where = ["1=1"]; params = []
    if args.new:
        where.append("status IN ('new','changed')")
    elif args.status:
        where.append("status=?"); params.append(args.status)
    if not args.include_platform:
        where.append("platform_hosted=0")
    if args.bounty:
        where.append("kind='bounty'")
    q = f"SELECT * FROM programs WHERE {' AND '.join(where)} ORDER BY first_seen DESC"
    if args.limit:
        q += f" LIMIT {int(args.limit)}"
    rows = con.execute(q, params).fetchall()
    for r in rows:
        print(_fmt(r))
    print(f"-- {len(rows)} program(s)")
    con.close()

def cmd_show(args):
    con = connect(args)
    r = con.execute("SELECT * FROM programs WHERE id=?", (args.id,)).fetchone()
    if not r:
        print("not found"); con.close(); sys.exit(1)
    for k in r.keys():
        print(f"  {k:18s}: {r[k]}")
    con.close()

def cmd_set(args):
    con = connect(args)
    con.execute("UPDATE programs SET status=?, note=COALESCE(?,note) WHERE id=?",
                (args.status, args.note, args.id))
    con.commit()
    print(f"#{args.id} -> {args.status}")
    con.close()

def cmd_onboard(args):
    """Emit the bb_state.py commands to turn a chosen program into an engagement.
    Does NOT hunt. Prints commands; with --run, executes them if bb_state.py exists."""
    con = connect(args)
    r = con.execute("SELECT * FROM programs WHERE id=?", (args.id,)).fetchone()
    if not r:
        print("not found"); con.close(); sys.exit(1)
    if r["platform_hosted"]:
        print(f"WARNING: #{args.id} is platform-hosted ({r['domain']}); self-host workflow expects self-managed.")
    slug = slug_for(r["domain"])
    bb = os.path.expanduser("~/.hermes/bb-tools/bb_state.py")
    goal = f"VDP/bounty intake: {r['name'] or r['domain']} ({r['kind']})"
    cmds = [
        f'python3 {bb} init --target {slug} --goal "{goal}"',
        f'python3 {bb} add-scope --target {slug} --kind allow --value {r["domain"]}',
        f'python3 {bb} add-fact --target {slug} --summary "policy: {r["policy_url"] or "n/a"} ; '
        f'contact: {r["contact"] or "n/a"} ; auth: {r["authorized_hint"] or "unknown"}" --tag PROGRAM_CONFIG',
    ]
    print("# Review the program POLICY first and confirm testing is authorized + the real scope.")
    print(f"# policy_url: {r['policy_url'] or '(none — check '+r['domain']+'/.well-known/security.txt)'}")
    for c in cmds:
        print(c)
    print(f'# then refine scope from the policy page, and (optional) launch hunting:')
    print(f'#   hermes cron create "every 10m" "Advance engagement {slug} per autonomous-runner. '
          f'ORIENT from bb_state.py. Never ask." --skill autonomous-runner --name bb-{slug}')
    if args.run and os.path.exists(bb):
        import subprocess
        for c in cmds:
            subprocess.run(c, shell=True, check=False)
        con.execute("UPDATE programs SET status='onboarded' WHERE id=?", (args.id,))
        con.commit()
        print(f"# onboarded #{args.id} -> engagement '{slug}' (scope = base domain only; REFINE from policy).")
    con.close()

def cmd_stats(args):
    con = connect(args)
    print("by status:")
    for row in con.execute("SELECT status, COUNT(*) c FROM programs GROUP BY status ORDER BY c DESC"):
        print(f"  {row['status']:<10} {row['c']}")
    sh = con.execute("SELECT COUNT(*) FROM programs WHERE platform_hosted=0").fetchone()[0]
    pf = con.execute("SELECT COUNT(*) FROM programs WHERE platform_hosted=1").fetchone()[0]
    bo = con.execute("SELECT COUNT(*) FROM programs WHERE kind='bounty' AND platform_hosted=0").fetchone()[0]
    print(f"self-hosted: {sh}  platform-hosted: {pf}  self-hosted-bounty: {bo}")
    con.close()

def cmd_selftest(args):
    """Offline sanity test of parsing/classification/catalog (no network)."""
    import tempfile
    d = tempfile.mkdtemp()
    args.base_dir = d
    con = connect(args)
    sample = ("Contact: mailto:security@acme.test\n"
              "Policy: https://acme.test/security-policy\n"
              "Expires: 2027-01-01T00:00:00Z\n")
    fields = parse_security_txt(sample)
    assert fields["contact"] == ["mailto:security@acme.test"], fields
    assert fields["policy"] == ["https://acme.test/security-policy"], fields
    k, plat, auth = classify_from_policy("Acme VDP", "https://acme.test/security-policy",
                                         "we offer a bounty reward with safe harbor")
    assert k == "bounty" and not plat and auth, (k, plat, auth)
    k2, plat2, _ = classify_from_policy("x", "https://hackerone.com/acme", "report")
    assert plat2, "hackerone must be platform"
    assert reg_domain("https://sub.acme.co.uk/path") == "acme.co.uk", reg_domain("https://sub.acme.co.uk/path")
    assert is_platform("https://bugcrowd.com/widget") is True
    # catalog fresh detection
    p = {"domain": "acme.test", "name": "Acme", "url": "https://acme.test",
         "policy_url": "https://acme.test/p", "kind": "bounty", "platform_hosted": False,
         "authorized_hint": "safe_harbor=full", "contact": "security@acme.test"}
    s1, f1 = upsert(con, p, "selftest"); assert s1 == "new" and f1
    s2, f2 = upsert(con, p, "selftest"); assert s2 == "seen" and not f2
    p["kind"] = "vdp"
    s3, f3 = upsert(con, p, "selftest"); assert s3 in ("new","changed") and f3
    con.close()
    print("selftest OK (parse, classify, reg_domain, platform, fresh-detection)")

def build_parser():
    p = argparse.ArgumentParser(description="Self-hosted VDP/bounty program discovery (discover-then-ask).")
    p.add_argument("--base-dir", default=None, help="override catalog dir (default ~/.hermes/bb-discovery)")
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("init").set_defaults(func=cmd_init)
    sp = sub.add_parser("scan"); sp.set_defaults(func=cmd_scan)
    sp.add_argument("--source", nargs="*", choices=["passive","shodan","censys","fofa","github","all"],
                    default=["passive"])
    sp.add_argument("--seed", help="file of domains to probe for security.txt")
    sp.add_argument("--expand", help="keyword/org to expand via crt.sh into seed domains")
    sp.add_argument("--limit", type=int, default=0)
    sp = sub.add_parser("list"); sp.set_defaults(func=cmd_list)
    sp.add_argument("--new", action="store_true", help="only status new/changed")
    sp.add_argument("--status", choices=["new","queued","onboarded","skipped","changed"])
    sp.add_argument("--bounty", action="store_true", help="only paid-bounty programs")
    sp.add_argument("--include-platform", action="store_true", help="also show platform-hosted")
    sp.add_argument("--limit", type=int, default=0)
    sp = sub.add_parser("show"); sp.add_argument("--id", type=int, required=True); sp.set_defaults(func=cmd_show)
    sp = sub.add_parser("set"); sp.set_defaults(func=cmd_set)
    sp.add_argument("--id", type=int, required=True)
    sp.add_argument("--status", required=True, choices=["new","queued","onboarded","skipped","changed"])
    sp.add_argument("--note", default=None)
    sp = sub.add_parser("onboard"); sp.set_defaults(func=cmd_onboard)
    sp.add_argument("--id", type=int, required=True)
    sp.add_argument("--run", action="store_true", help="actually run the bb_state.py commands")
    sub.add_parser("stats").set_defaults(func=cmd_stats)
    sub.add_parser("selftest").set_defaults(func=cmd_selftest)
    return p

def main(argv=None):
    args = build_parser().parse_args(argv)
    args.func(args)

if __name__ == "__main__":
    main()
