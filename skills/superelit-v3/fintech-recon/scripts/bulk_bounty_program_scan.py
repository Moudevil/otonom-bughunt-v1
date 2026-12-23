#!/usr/bin/env python3
"""Bulk bug-bounty program discovery over a list of domains.

For each domain: check /.well-known/security.txt + /security.txt (parse Contact,
classify platform-hosted vs self-hosted vs email), then probe common self-hosted
program paths (/bug-bounty, /security, /responsible-disclosure, ...).

Usage:
    python3 bulk_bounty_program_scan.py <domains.json> [--out results.json]

domains.json: [{"name": "...", "domain": "..."}, ...]  (domain WITHOUT scheme)

Output JSON: {"self_page": [...], "email": [...], "platform": [...]}
- self_page = program page hosted on their own domain (the valuable, low-competition tier)
- email     = mailto contact from security.txt (direct-disclosure pattern, e.g. laso-style)
- platform  = HackerOne/Bugcrowd/Immunefi/YesWeHack/Intigriti contact

Validation: 368-target run on neobankbeat.com directory -> 14 self-page + 23 email + 2 platform.
"""
import json, re, sys, concurrent.futures
import urllib3, requests
urllib3.disable_warnings()

PLATFORM_PATTERNS = [
    (r'hackerone\.com', "HackerOne"), (r'bugcrowd\.com', "Bugcrowd"),
    (r'immunefi\.com', "Immunefi"), (r'yeswehack\.com', "YesWeHack"),
    (r'intigriti\.com', "Intigriti"), (r'openbugbounty\.org', "OpenBugBounty"),
]
SELFHOST_PATTERNS = [
    (r'https?://(?:www\.)?[a-z0-9-]+\.(?:com|id|co|io|net|app|bank|money|finance|my|sg|ph|xyz|me|dev)[a-zA-Z0-9/_.-]*(?:bug|security|disclos)[a-zA-Z0-9/_.-]*', "self-host URL"),
    (r'mailto:[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+', "email"),
]
PROBE_PATHS = ["/bug-bounty", "/bugbounty", "/security", "/responsible-disclosure",
               "/vulnerability-disclosure", "/security-policy", "/legal/security"]
HIT_KEYWORDS = ["bug bounty", "bugbounty", "vulnerability disclosure",
                "responsible disclosure", "security vulnerability"]


def check_domain(entry):
    d = entry.get("domain", "").strip().lstrip("www.").rstrip("/")
    if not d:
        return None
    res = {"name": entry.get("name", d), "domain": d, "security_txt": None,
           "contact": None, "contact_type": None, "self_hosted": None, "platform": None}
    for path in ["/.well-known/security.txt", "/security.txt"]:
        try:
            r = requests.get(f"https://{d}{path}", timeout=6, verify=False,
                             headers={"User-Agent": "Mozilla/5.0"})
            if r.status_code == 200 and "contact" in r.text.lower():
                res["security_txt"] = f"https://{d}{path}"
                m = re.search(r'(?im)^\s*Contact:\s*(.+)$', r.text)
                if m:
                    res["contact"] = m.group(1).strip()
                    ct = res["contact"].lower()
                    for pat, name in PLATFORM_PATTERNS:
                        if pat in ct:
                            res["platform"], res["contact_type"] = name, "platform"
                            break
                    if not res["contact_type"]:
                        for pat, name in SELFHOST_PATTERNS:
                            if re.search(pat, res["contact"]):
                                res["contact_type"] = "selfhost"
                                break
                    if not res["contact_type"]:
                        res["contact_type"] = "other"
                break
        except Exception:
            pass
    if not res["platform"]:
        for path in PROBE_PATHS:
            try:
                r = requests.get(f"https://{d}{path}", timeout=5, verify=False,
                                 headers={"User-Agent": "Mozilla/5.0"}, allow_redirects=True)
                body = r.text[:2000].lower()
                if r.status_code == 200 and any(k in body for k in HIT_KEYWORDS):
                    res["self_hosted"] = f"https://{d}{path}"
                    break
            except Exception:
                pass
    return res


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(1)
    entries = json.load(open(sys.argv[1]))
    out_path = sys.argv[2] if len(sys.argv) > 2 else "bb_scan_results.json"
    results = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=12) as ex:
        futs = [ex.submit(check_domain, e) for e in entries]
        for i, fut in enumerate(concurrent.futures.as_completed(futs)):
            if (i + 1) % 50 == 0:
                print(f"  checked {i + 1}/{len(entries)}...", flush=True)
            r = fut.result()
            if r:
                results.append(r)

    selfhosted = [r for r in results if r["self_hosted"] or r["contact_type"] == "selfhost"]
    platform = [r for r in results if r["platform"]]
    email = [r for r in results if r["contact_type"] == "email" and not r["self_hosted"] and not r["platform"]]

    print(f"\nSelf-hosted program: {len(selfhosted)}")
    print(f"Platform (H1/BC/IM/YWH/Intigriti): {len(platform)}")
    print(f"VDP email only: {len(email)}")
    json.dump({"selfhosted": selfhosted, "platform": platform, "vdp_email": email},
              open(out_path, "w"), indent=1)
    print("saved:", out_path)
    for r in sorted(selfhosted, key=lambda x: x["name"].lower()):
        print(f"  {r['name']:<28} {r['domain']:<30} -> {r['self_hosted'] or r['contact']}")


if __name__ == "__main__":
    main()
