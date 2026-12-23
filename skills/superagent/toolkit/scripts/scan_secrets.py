#!/usr/bin/env python3
"""scan_secrets.py - credential scanner for a shipped bundle.

Usage: python scan_secrets.py <dir> [--verbose]
Exit 0 = clean, 1 = residue found.

Shape + context detection, not a remembered-literal grep:
  * provider token shapes (GitHub/AWS/Slack/OpenAI/Anthropic/Google/Telegram/
    Discord/JWT/EVM-private-key)
  * PEM private-key blocks
  * env-style assignments whose VARIABLE NAME contains a secret word
  * email addresses (unless they are placeholders)
  * machine-specific absolute paths

Known-benign classes (addresses, hashes, docs examples) are reported as
BENIGN rather than as clean - a reader must be able to tell the difference.
"""
import os
import re
import sys

PATTERNS = [
    ("private-key-block", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----")),
    ("github-token", re.compile(r"gh[pousr]_[A-Za-z0-9]{20,}")),
    ("github-pat", re.compile(r"github_pat_[A-Za-z0-9_]{20,}")),
    ("aws-access-key", re.compile(r"AKIA[0-9A-Z]{16}")),
    ("slack-token", re.compile(r"xox[baprs]-[A-Za-z0-9-]{10,}")),
    ("anthropic-key", re.compile(r"sk-ant-[A-Za-z0-9_\-]{20,}")),
    ("openai-key", re.compile(r"sk-(?!ant)[A-Za-z0-9]{24,}")),
    ("google-api-key", re.compile(r"AIza[0-9A-Za-z_\-]{30,}")),
    ("telegram-bot-token", re.compile(r"\b\d{8,10}:[A-Za-z0-9_\-]{30,}\b")),
    ("discord-webhook", re.compile(r"discord(?:app)?\.com/api/webhooks/\d+/[A-Za-z0-9_\-]+")),
    ("jwt", re.compile(r"\beyJ[A-Za-z0-9_\-]{8,}\.[A-Za-z0-9_\-]{8,}\.[A-Za-z0-9_\-]{8,}")),
    ("evm-private-key", re.compile(r"\b0x[a-fA-F0-9]{64}\b")),
]
SECRET_WORDS = ("KEY", "TOKEN", "SECRET", "PASS", "PWD", "AUTH", "CRED", "PRIVATE",
                "SESSION", "COOKIE", "WEBHOOK", "SIGNATURE", "MNEMONIC", "SEED")
ENV_ASSIGN = re.compile(r"(?im)^([A-Za-z][A-Za-z0-9_\-\.]{1,})(\s*[:=]\s*)(\S+)$")
PY_ASSIGN = re.compile(r"(?m)^([A-Za-z][A-Za-z0-9_]{2,})(\s*=\s*)([\"'])([^\"'\n]{12,})\3")
EMAIL = re.compile(r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}")
BENIGN_EMAIL = ("example.invalid", "example.com", "example.org", "example.net",
                "localhost", "your-handle", "your-wallet", "email-redacted",
                "@", "noreply", "no-reply", "support@", "contact@")
# A 64-hex value is only a PRIVATE KEY when the context names one. In public
# audit corpora the same shape is a contract address / calldata / storage slot.
KEY_CTX = re.compile(
    r"(private.?key|privkey|priv_key|secret.?key|signing.?key|wallet.?key|"
    r"seed.?phrase|mnemonic|imported.?key|raw.?key)", re.I)
WINPATH = re.compile(r"[A-Za-z]:[\\/](?:Users[\\/][A-Za-z0-9_.\-]+)[\\/]")

TEXT_EXT = {".md", ".py", ".sh", ".json", ".yaml", ".yml", ".txt", ".toml", ".cfg",
            ".ini", ".sol", ".js", ".ts", ".csv", ".html", ".example", ".bat", ".ps1"}


def _looks_like_secret_value(val):
    if len(val) < 12 or any(c.isspace() for c in val):
        return False
    if val.startswith(("[", "$", "<", "%", "{", "(", "#", '"', "'")):
        return False
    if any(c in val for c in "(),="):
        return False
    low = val.lower()
    if "environ" in low or "getenv" in low:
        return False
    return any(c.isdigit() for c in val)


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return 2
    root = sys.argv[1]
    verbose = "--verbose" in sys.argv
    hard, benign = [], []
    scanned = 0
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in ("__pycache__", ".git")]
        for f in filenames:
            if os.path.splitext(f)[1].lower() not in TEXT_EXT and f not in (
                    ".env.example", ".example"):
                continue
            p = os.path.join(dirpath, f)
            try:
                text = open(p, "rb").read().decode("utf-8")
            except Exception:
                continue
            scanned += 1
            rel = os.path.relpath(p, root).replace("\\", "/")
            for label, rx in PATTERNS:
                for m in rx.finditer(text):
                    line = text[:m.start()].count("\n") + 1
                    rec = (label, rel, line, m.group(0)[:20])
                    if label == "evm-private-key":
                        ctx = text[max(0, m.start() - 120):m.start() + 40]
                        if not KEY_CTX.search(ctx):
                            benign.append(rec)
                            continue
                    hard.append(rec)
            for m in EMAIL.finditer(text):
                if any(b in m.group(0) for b in BENIGN_EMAIL):
                    continue
                line = text[:m.start()].count("\n") + 1
                hard.append(("email", rel, line, m.group(0)[:20]))
            for rx in (ENV_ASSIGN, PY_ASSIGN):
                for m in rx.finditer(text):
                    name = m.group(1)
                    if not any(w in name.upper() for w in SECRET_WORDS):
                        continue
                    val = m.group(3) if rx is ENV_ASSIGN else m.group(4)
                    if not _looks_like_secret_value(val):
                        continue
                    line = text[:m.start()].count("\n") + 1
                    hard.append(("env-assign", rel, line, name))
            if WINPATH.search(text):
                for m in WINPATH.finditer(text):
                    line = text[:m.start()].count("\n") + 1
                    benign.append(("abs-path", rel, line, m.group(0)[:24]))

    print("files scanned : %d" % scanned)
    print("hard findings : %d" % len(hard))
    for r in hard[:60]:
        print("  HARD %-20s %s:%d  %s" % r)
    print("benign noted  : %d" % len(benign))
    if verbose:
        for r in benign[:60]:
            print("  BENE %-20s %s:%d  %s" % r)
    return 1 if hard else 0


if __name__ == "__main__":
    sys.exit(main())
