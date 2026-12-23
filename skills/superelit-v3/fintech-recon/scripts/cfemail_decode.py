#!/usr/bin/env python3
"""Decode Cloudflare email-protection obfuscated emails (data-cfemail).

Usage:
    python3 cfemail_decode.py '<hexstring>'         # decode one value
    python3 cfemail_decode.py                        # read data-cfemail="..." from stdin HTML
    curl -s https://target.com/contact-us | python3 cfemail_decode.py

Cloudflare wraps contact emails as data-cfemail="<hex>" where the first byte
is the XOR key and each subsequent byte XORs with it to recover the ASCII email.
"""
import re
import sys


def decode(enc: str) -> str:
    enc = enc.strip().strip('"')
    if len(enc) < 4 or len(enc) % 2 != 0:
        return ""
    key = int(enc[:2], 16)
    out = []
    for i in range(2, len(enc), 2):
        out.append(chr(int(enc[i:i + 2], 16) ^ key))
    return "".join(out)


def main() -> None:
    args = [a for a in sys.argv[1:] if not a.startswith("-")]
    if args:
        for a in args:
            print(decode(a))
        return
    html = sys.stdin.read()
    seen = set()
    for m in re.finditer(r'data-cfemail="([a-f0-9]+)"', html, re.I):
        em = decode(m.group(1))
        if em and em not in seen:
            seen.add(em)
            print(em)
    if not seen:
        sys.exit(1)


if __name__ == "__main__":
    main()
