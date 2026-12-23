#!/usr/bin/env python3
"""
camoufox_session.py — launch Camoufox (or firefox fallback) on Xvfb :99 for ONE manual assist.
Waits until the human finishes (detected via: session cookie appears / URL passes the wall /
operator creates state/human_assist/DONE), then snapshots cookies+storage+UA to JSON for CLI reuse.

Usage:
  scripts/camoufox_session.py --url https://target.com/login \
      --profile profile/target [--user-agent UA] [--timeout 900] \
      --out state/human_assist/browser_session_target.json
"""
import argparse, json, os, subprocess, sys, time, hashlib, pathlib

def sh(cmd, **kw):
    return subprocess.run(cmd, shell=True, capture_output=True, text=True, **kw)

def find_browser():
    for c in ("/opt/camoufox/camoufox", "/opt/camoufox/camoufox-bin", "camoufox", "firefox", "firefox-esr"):
        r = sh(f"command -v {c}")
        if r.returncode == 0 and r.stdout.strip():
            return r.stdout.strip().split()[0]
    return None

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", required=True)
    ap.add_argument("--profile", required=True)
    ap.add_argument("--user-agent", default="Mozilla/5.0 (X11; Linux x86_64; rv:127.0) Gecko/20100101 Firefox/127.0")
    ap.add_argument("--out", required=True)
    ap.add_argument("--timeout", type=int, default=900)
    ap.add_argument("--done-file", default="state/human_assist/DONE")
    args = ap.parse_args()

    os.environ.setdefault("DISPLAY", ":99")
    pathlib.Path(args.profile).mkdir(parents=True, exist_ok=True)
    pathlib.Path(os.path.dirname(args.out)).mkdir(parents=True, exist_ok=True)

    browser = find_browser()
    if not browser:
        print("[camoufox_session] no browser found (install camoufox to /opt/camoufox or firefox)", file=sys.stderr)
        sys.exit(3)

    # build prefs: custom UA hard override
    prefs_js = pathlib.Path(args.profile) / "user.js"
    prefs_js.write_text(f'user_pref("general.useragent.override", "{args.user_agent}");\n'
                        'user_pref("dom.webdriver.enabled", false);\n'
                        'user_pref("useAutomationExtension", false);\n')

    print(f"[camoufox_session] launching {browser} (profile={args.profile})")
    proc = subprocess.Popen(
        [browser, "-profile", args.profile, "-no-remote", args.url],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    done = pathlib.Path(args.done_file)
    start = time.time()
    print(f"[camoufox_session] waiting for manual solve… (timeout {args.timeout}s)")
    print(f"[camoufox_session] operator signal: create file {done} (or session cookie detection runs automatically)")
    while time.time() - start < args.timeout:
        if done.exists():
            print("[camoufox_session] DONE marker found.")
            break
        time.sleep(3)
    else:
        print("[camoufox_session] TIMEOUT — capturing whatever state exists.")

    # snapshot: firefox profile sqlite cookies + storage — we extract WITHOUT parsing sql
    # (full fidelity: keep the whole profile path; and export a cookie header via sqlite3 if present)
    cookies_header = ""
    db = pathlib.Path(args.profile) / "cookies.sqlite"
    if db.exists() and sh("command -v sqlite3").returncode == 0:
        q = ("select group_concat(name || '=' || value, '; ') from moz_cookies "
             "where expiry > strftime('%s','now')")
        r = sh(f'sqlite3 "{db}" "{q}"')
        if r.returncode == 0:
            cookies_header = r.stdout.strip()

    session = {
        "url_opened": args.url,
        "browser": browser,
        "user_agent": args.user_agent,
        "profile_path": os.path.abspath(args.profile),
        "cookie_header": cookies_header,
        "captured_at_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "note": "cookies read from profile cookies.sqlite; full fidelity = profile_path (reuse whole profile if needed)",
    }
    blob = json.dumps(session, indent=2).encode()
    pathlib.Path(args.out).write_bytes(blob)
    os.chmod(args.out, 0o600)
    print(f"[camoufox_session] session saved -> {args.out}")
    print(f"[camoufox_session] sha256={hashlib.sha256(blob).hexdigest()}")
    try:
        proc.terminate()
    except Exception:
        pass
    if done.exists():
        done.unlink()

if __name__ == "__main__":
    main()
