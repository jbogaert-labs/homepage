"""Hulp voor de start van de Docker-container (deploy/docker/app-entrypoint.sh). Security review 20/12 (HP-10).

python -m app.dockerstart netten
    De netwerken waaraan deze container rechtstreeks hangt (uit /proc/net/route), komma-gescheiden. X-Forwarded-For
    geldt alleen van de web-container (viaweb.py); is die er niet, dan van deze netwerken.

python -m app.dockerstart setupcode
    Toont de setup-code alleen zolang er nog geen account bestaat. Was: bij elke start, ook lang na de installatie,
    in de log van de container.

python -m app.dockerstart backup
    Databaseonderzoek DB-08: gaan de migraties hierna de database veranderen, dan eerst een dump, zoals de installer op
    Debian. Mislukt die, dan start de container niet: de database is dan nog die van de vorige versie, en die start dus
    nog gewoon. HOMEPAGE_SKIP_UPDATE_BACKUP=1 slaat de dump over.
"""

import asyncio
import ipaddress
import os
import sys
from pathlib import Path

ROUTE = Path("/proc/net/route")
RTF_GATEWAY = 0x2
ALEMBIC = Path(__file__).resolve().parents[1] / "alembic.ini"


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


def own_networks() -> list[str]:
    try:
        nets = networks(ROUTE.read_text())
    except OSError:
        nets = []
    return nets or ["127.0.0.1"]


async def _accounts() -> int:
    from sqlalchemy import func, select

    from .db import get_maker
    from .models import User

    async with get_maker()() as db:
        return (await db.execute(select(func.count()).select_from(User))).scalar_one()


async def _pending() -> str | None:
    """De versie van de database als de migraties ze gaan veranderen; None bij een lege database, als ze al bij is, of
    als deze code de versie niet kent (een nieuwere database: alembic zegt dat hierna zelf)."""
    from alembic.config import Config
    from alembic.script import ScriptDirectory
    from sqlalchemy import inspect, text

    from .db import make_engine

    scripts = ScriptDirectory.from_config(Config(str(ALEMBIC)))
    engine = make_engine()
    try:
        async with engine.connect() as conn:
            if not await conn.run_sync(lambda c: inspect(c).has_table("alembic_version")):
                return None
            current = (await conn.execute(text("SELECT version_num FROM alembic_version"))).scalar()
    finally:
        await engine.dispose()
    if not current or current in scripts.get_heads() or current not in {r.revision for r in scripts.walk_revisions()}:
        return None
    return current


async def _backup() -> str | None:
    from .health.dockerbackup import backup_before_update

    current = await _pending()
    return (await backup_before_update(current)).name if current else None


def main(argv: list[str]) -> int:
    what = argv[0] if argv else ""
    if what == "netten":
        print(",".join(own_networks()))
        return 0
    if what == "setupcode":
        from .config import get_settings

        if asyncio.run(_accounts()) == 0:
            code = get_settings().setup_token_file.read_text().strip()
            print(f"Setup-code voor het eerste account (setup code for the first account): {code}")
        return 0
    if what == "backup":
        if os.environ.get("HOMEPAGE_SKIP_UPDATE_BACKUP", "").strip() in ("1", "true", "yes"):
            print("Back-up voor de update overgeslagen (HOMEPAGE_SKIP_UPDATE_BACKUP).")
            return 0
        try:
            name = asyncio.run(_backup())
        except RuntimeError as e:
            print(f"{e}\nDe database is niet bijgewerkt: de vorige versie start nog (HOMEPAGE_VERSION in .env). Toch "
                  "zonder back-up bijwerken: HOMEPAGE_SKIP_UPDATE_BACKUP=1 in .env.\nThe backup before the update "
                  "failed, so the database was not changed: the previous version still starts (HOMEPAGE_VERSION in "
                  ".env). To update without a backup: HOMEPAGE_SKIP_UPDATE_BACKUP=1 in .env.", file=sys.stderr)
            return 1
        if name:
            print(f"Back-up van voor de update: {name}")
        return 0
    print("gebruik: python -m app.dockerstart netten|setupcode|backup", file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
