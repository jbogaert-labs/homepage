#!/usr/bin/env python3
"""Leak scan for this public repository: no internal addresses, own host names or secrets in tracked files.

Runs in CI (ci.yml, job "leakscan") and in the backend tests (tests/test_leakscan.py). Every line of every tracked
text file is checked against BLOCK; a hit only passes when a pattern in .github/leak-allow.txt matches
"<path>:<line>:<text>". Test files (TEST_PATHS) may also use the made-up test networks in TEST_NETS.

Usage: python3 .github/leakscan.py   (exit code 1 and a list of hits when something leaks)
"""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ALLOW_FILE = ROOT / ".github" / "leak-allow.txt"

# Private IPv4 (RFC 1918 and CGNAT/Tailscale), the owner's domain and accounts, and things that look like secrets.
BLOCK = re.compile(
    r"(^|[^0-9.])(10\.[0-9]{1,3}|192\.168|172\.(1[6-9]|2[0-9]|3[01])|100\.(6[4-9]|[7-9][0-9]|1[01][0-9]|12[0-7]))"
    r"\.[0-9]{1,3}\.[0-9]{1,3}(?![0-9])"
    r"|jbogaert\.be|pikaosz4|Jonasz1996"
    r"|\bgh[pousr]_[A-Za-z0-9]{36}\b|\bgithub_pat_[A-Za-z0-9_]{40,}"
    r"|\bAKIA[0-9A-Z]{16}\b|\bxox[baprs]-[A-Za-z0-9-]{10,}"
)
# Test data uses made-up LAN addresses; these networks are reserved for that and are never real ones.
TEST_PATHS = ("backend/tests/", "e2e/")
TEST_NETS = re.compile(
    r"^(10\.[0-9]{1,3}|172\.(1[6-9]|2[0-9]|3[01])|192\.168\.(1|5|20|30|40|50|61|62|63)|100\.(6[4-9]|[7-9][0-9]|1[01][0-9]|12[0-7]))\."
)
# A real private key: the PEM header followed by a full line of key material (examples and placeholders have none).
PRIVATE_KEY = re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----\r?\n[A-Za-z0-9+/=]{60,}\r?\n")
ADDRESS = re.compile(r"(?<![0-9.])((?:[0-9]{1,3}\.){3}[0-9]{1,3})(?![0-9])")


def allow_patterns() -> list[re.Pattern[str]]:
    return [re.compile(r) for r in ALLOW_FILE.read_text().splitlines() if r.strip() and not r.startswith("#")]


def tracked_files() -> list[str]:
    out = subprocess.run(["git", "ls-files", "-z"], cwd=ROOT, capture_output=True, check=True).stdout
    return [f for f in out.decode().split("\0") if f]


def _test_line_ok(line: str) -> bool:
    """In test files: a hit is fine when every private address on the line is in a test network and the line has no
    other blocked text."""
    rest = line
    for m in ADDRESS.finditer(line):
        if TEST_NETS.match(m.group(1)):
            rest = rest.replace(m.group(1), "", 1)
    return not BLOCK.search(rest)


def scan(files: list[str] | None = None) -> list[str]:
    allowed = allow_patterns()
    hits = []
    for f in tracked_files() if files is None else files:
        p = ROOT / f
        if not p.is_file() or f == ".github/leak-allow.txt" or f == ".github/leakscan.py":
            continue
        data = p.read_bytes()
        if b"\0" in data[:8000]:
            continue  # binary
        text = data.decode("utf-8", "replace")
        for m in PRIVATE_KEY.finditer(text):
            hits.append(f"{f}:{text.count(chr(10), 0, m.start()) + 1}:private key")
        is_test = f.startswith(TEST_PATHS)
        for n, line in enumerate(text.splitlines(), 1):
            if not BLOCK.search(line):
                continue
            hit = f"{f}:{n}:{line}"
            if any(a.search(hit) for a in allowed) or (is_test and _test_line_ok(line)):
                continue
            hits.append(hit[:220])
    return hits


def main() -> int:
    hits = scan()
    for h in hits:
        print(f"::error::possible leak: {h}")
    print(f"leak scan: {len(hits)} hit(s)")
    return 1 if hits else 0


if __name__ == "__main__":
    sys.exit(main())
