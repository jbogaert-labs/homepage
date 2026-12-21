"""Hulp voor de start van de Docker-container (deploy/docker/app-entrypoint.sh). Security review 20/12 (HP-10).

python -m app.dockerstart netten
    De netwerken waaraan deze container rechtstreeks hangt (uit /proc/net/route), komma-gescheiden. Dat is het
    netwerk van het compose-project: alleen daarvandaan (de web-container) mag uvicorn X-Forwarded-For geloven. Was
    '*': dan kon elke container die de API rechtstreeks bereikt, een adres van thuis voorwenden.

python -m app.dockerstart setupcode
    Toont de setup-code alleen zolang er nog geen account bestaat. Was: bij elke start, ook lang na de installatie,
    in de log van de container.
"""

import asyncio
import ipaddress
import sys
from pathlib import Path

ROUTE = Path("/proc/net/route")
RTF_GATEWAY = 0x2


def _ip(hex_le: str) -> ipaddress.IPv4Address:
    return ipaddress.IPv4Address(bytes.fromhex(hex_le)[::-1])


def networks(text: str) -> list[str]:
    """Rechtstreeks verbonden IPv4-netwerken (geen standaardroute, geen route via een gateway)."""
    out: list[str] = []
    for line in text.splitlines()[1:]:
        f = line.split()
        if len(f) < 8 or f[0] == "lo":
            continue
        try:
            dest, flags, mask = _ip(f[1]), int(f[3], 16), _ip(f[7])
        except ValueError:
            continue
        if int(mask) == 0 or flags & RTF_GATEWAY:
            continue
        net = str(ipaddress.IPv4Network(f"{dest}/{mask}", strict=False))
        if net not in out:
            out.append(net)
    return out


async def _accounts() -> int:
    from sqlalchemy import func, select

    from .db import get_maker
    from .models import User

    async with get_maker()() as db:
        return (await db.execute(select(func.count()).select_from(User))).scalar_one()


def main(argv: list[str]) -> int:
    what = argv[0] if argv else ""
    if what == "netten":
        try:
            nets = networks(ROUTE.read_text())
        except OSError:
            nets = []
        print(",".join(nets) or "127.0.0.1")
        return 0
    if what == "setupcode":
        from .config import get_settings

        if asyncio.run(_accounts()) == 0:
            code = get_settings().setup_token_file.read_text().strip()
            print(f"Setup-code voor het eerste account (setup code for the first account): {code}")
        return 0
    print("gebruik: python -m app.dockerstart netten|setupcode", file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
