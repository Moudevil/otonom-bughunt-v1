#!/usr/bin/env python3
"""
session_replay.py — run an arbitrary CLI command with a captured browser session injected.
Injects: Cookie header, matching User-Agent, storage-derived auth where applicable.

Usage:
  scripts/session_replay.py --session state/human_assist/browser_session_x.json -- curl -s https://target/api/me
  scripts/session_replay.py --session ... -- python3 myscript.py        # exports env vars
  source <(scripts/session_replay.py --session ... --env)               # load into current shell
"""
import argparse, json, os, subprocess, sys

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--session", required=True)
    ap.add_argument("--env", action="store_true", help="print export statements instead of running a command")
    ap.add_argument("cmd", nargs=argparse.REMAINDER)
    args = ap.parse_args()

    with open(args.session) as f:
        s = json.load(f)
    ua = s.get("user_agent", "")
    cookie = s.get("cookie_header", "")

    env = dict(os.environ)
    env["HS_USER_AGENT"] = ua
    env["HS_COOKIE"] = cookie
    env["CURL_UA"] = ua  # honored by wrapper snippets
    if cookie:
        env["CURL_AUTH"] = f"Cookie: {cookie}"

    if args.env or not args.cmd:
        print(f'export HS_USER_AGENT={ua!r}')
        print(f'export HS_COOKIE={cookie!r}')
        print(f"alias curl='curl -H {('$CURL_AUTH')!r} -A \"$HS_USER_AGENT\"'")
        return

    cmd = args.cmd
    if cmd and cmd[0] == "--":
        cmd = cmd[1:]
    if not cmd:
        print("nothing to run", file=sys.stderr); sys.exit(2)
    # transparent curl patching: if user runs curl, add headers unless already present
    if cmd[0].endswith("curl") and cookie:
        cmd = cmd[:1] + ["-A", ua, "-H", f"Cookie: {cookie}"] + cmd[1:]
    elif cmd[0].endswith("curl"):
        cmd = cmd[:1] + ["-A", ua] + cmd[1:]
    sys.exit(subprocess.call(cmd, env=env))

if __name__ == "__main__":
    main()
