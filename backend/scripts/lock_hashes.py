"""Zet de sha256 van elk bestand op PyPI achter elke vaste versie in requirements.lock en requirements-dev.lock
(security review, HP-15). pip controleert die dan bij het installeren (--require-hashes): een gewijzigd bestand onder
een bestaande versie (een gekaapte mirror of index) wordt geweigerd.

Alle bestanden van de versie: de wheels voor elke Python-versie en elk platform (x86_64, aarch64) en het sdist, zodat
dezelfde lock overal installeert. Na het opnieuw maken van de lock (zie de uitleg bovenaan requirements.lock), in de
map backend/:

    python3 scripts/lock_hashes.py

Haalt alleen https://pypi.org/pypi/<naam>/<versie>/json op. Opmerkingen en "-r requirements.lock" blijven staan.
"""

import json
import re
import sys
import urllib.request
from pathlib import Path

PIN = re.compile(r"^([A-Za-z0-9._-]+)==([A-Za-z0-9.!+_-]+)")
FILES = ("requirements.lock", "requirements-dev.lock")


def hashes(name: str, version: str) -> list[str]:
    with urllib.request.urlopen(f"https://pypi.org/pypi/{name}/{version}/json", timeout=30) as r:
        data = json.load(r)
    out = sorted({u["digests"]["sha256"] for u in data["urls"] if not u.get("yanked")})
    if not out:
        sys.exit(f"{name}=={version}: geen bestanden op PyPI")
    return out


def rewrite(path: Path) -> int:
    lines, pins = [], 0
    for line in path.read_text().splitlines():
        if line.startswith((" ", "\t")) and "--hash=" in line:
            continue  # de oude hashes: hieronder opnieuw
        m = PIN.match(line)
        if not m:
            lines.append(line)
            continue
        pins += 1
        name, version = m[1], m[2]
        lines.append(f"{name}=={version} \\")
        hs = hashes(name, version)
        lines += [f"    --hash=sha256:{h}" + (" \\" if i < len(hs) - 1 else "") for i, h in enumerate(hs)]
    path.write_text("\n".join(lines) + "\n")
    return pins


if __name__ == "__main__":
    here = Path(__file__).resolve().parents[1]
    for f in FILES:
        print(f"{f}: {rewrite(here / f)} versies met hashes")
