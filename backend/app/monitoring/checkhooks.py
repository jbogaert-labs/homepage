"""Een webhook per check (ronde 17, zoals Uptime Kuma): elke melding over de tegel (down, nog down, weer bereikbaar,
certificaat) gaat als JSON naar het adres bij de check. Discord leest "content", Slack en Mattermost "text"; de rest
(Home Assistant, n8n, een eigen script) kiest uit de velden.

De worker roept run_hooks elke tick op. Een cursor in app_state onthoudt tot welke melding alles verstuurd is. Lukt
een adres niet, dan staat de fout bij die tegel (hooks_state) en gaat het verder: geen herhaling, het meldingencentrum
heeft het al.
"""

import asyncio
import logging
from datetime import datetime, timezone
from urllib.parse import urlsplit

import httpx
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from .. import inlinesecrets
from ..db import ensure_state, job_lock
from ..models import AppState, Notification, Service
from ..schemas import blocked_webhook_host, blocked_webhook_ip
from ..uitgaand import checked_transport

log = logging.getLogger("homepage.checkhooks")

STATE_KEY = "check_webhooks"
TIMEOUT = 10.0
# Zoveel meldingen per ronde; de rest in de volgende tick.
BATCH = 100
# Zoveel tegels tegelijk.
PARALLEL = 5
LOCK = "checkhooks"
STATUS = {"err": "down", "warn": "down", "ok": "up", "info": "info"}


def _hook(service: Service) -> str | None:
    """Het webhook-adres van de check: versleuteld bewaard (HP-08, inlinesecrets), of nog in de check (oude rij)."""
    from .. import inlinesecrets
    from ..security import decrypt_json
    try:
        secrets = decrypt_json(service.secrets) if service.secrets else {}
    except Exception:  # noqa: BLE001 - onleesbaar (andere sleutel): dan geen webhook
        secrets = {}
    return inlinesecrets.webhook_of(service.check, secrets)


def payload(n: Notification, service: Service) -> dict:
    status = STATUS.get(n.level, "info")
    line = f"{n.title}: {n.body}" if n.body else n.title
    # id: het nummer van de melding. Komt er na een storing toch een dubbel bericht, dan is het daaraan te herkennen.
    return {"id": n.id, "content": line[:1900], "text": line[:3000], "title": n.title, "body": n.body, "level": n.level,
            "status": status, "time": (n.ts if n.ts.tzinfo else n.ts.replace(tzinfo=timezone.utc)).isoformat(),
            "service": {"id": service.id, "name": service.name, "url": service.url}}


async def _blocked(url: str) -> str | None:
    """Ronde 17 nr. 10: ook een naam die naar link-local of het dashboard zelf wijst, niet."""
    host = urlsplit(url).hostname or ""
    if blocked_webhook_host(host):
        return "Webhook naar het dashboard zelf of link-local: geweigerd"
    try:
        infos = await asyncio.get_running_loop().getaddrinfo(host, None)
    except OSError:
        return None  # dan faalt het versturen zelf, met een duidelijkere fout
    if any(blocked_webhook_ip(str(i[4][0])) for i in infos):
        return f"Webhook: {host} wijst naar het dashboard zelf of link-local: geweigerd"
    return None


def hook_client() -> httpx.AsyncClient:
    """Security review 20/12 (HP-05): _blocked zocht de naam op, en httpx zocht ze daarna opnieuw op om te verbinden.
    Een naam die tussen die twee een ander antwoord geeft (DNS-rebinding), kwam zo toch bij link-local of de container
    uit. Deze client verbindt alleen met het adres dat hij zelf opzocht en controleerde (uitgaand.py)."""
    return httpx.AsyncClient(transport=checked_transport(), timeout=TIMEOUT)


async def send(client: httpx.AsyncClient, url: str, body: dict) -> str | None:
    """Eén bericht; de fout, of None als het aankwam."""
    if why := await _blocked(url):
        return why
    try:
        r = await client.post(url, json=body, timeout=TIMEOUT, follow_redirects=False)
    except httpx.HTTPError as e:
        # Het adres zelf is een geheim (HP-08): nooit in de fouttekst, die in het venster en de status komt.
        text = str(e).replace(url, inlinesecrets.masked_webhook(url))
        return (f"{type(e).__name__}: {text}"[:300]) or type(e).__name__
    if r.status_code >= 300:
        return f"HTTP {r.status_code}"
    return None


async def _new_rows(db: AsyncSession, value: dict) -> list[Notification]:
    return list((await db.execute(select(Notification).where(Notification.id > value["cursor"],
                                                             Notification.service_id.is_not(None))
                                  .order_by(Notification.id).limit(BATCH))).scalars())


async def run_hooks(db: AsyncSession, client: httpx.AsyncClient, now: datetime | None = None) -> int:
    """Nieuwe meldingen naar de webhook van hun check. Geeft terug hoeveel er verstuurd werden. Commit zelf."""
    st = await ensure_state(db, STATE_KEY, {})
    value = dict(st.value or {})
    if "cursor" not in value:
        # De eerste keer: niet alle oude meldingen nog eens versturen.
        value["cursor"] = int((await db.execute(select(func.max(Notification.id)))).scalar() or 0)
        st.value = value
        await db.commit()
        return 0
    rows = await _new_rows(db, value)
    await db.commit()
    if not rows:
        return 0
    async with job_lock(db, LOCK) as got:
        return await _send_new(db, client, now) if got else 0


async def _send_new(db: AsyncSession, client: httpx.AsyncClient, now: datetime | None) -> int:
    """Versturen, met het slot. Databaseonderzoek DB-12: na elk bericht staat in de database tot waar die tegel zit
    ("klaar"). Valt de verbinding weg, dan gaat de volgende ronde daar verder in plaats van alles nog eens te sturen.
    Tijdens het versturen staat er geen transactie open."""
    st = await db.get(AppState, STATE_KEY, populate_existing=True)
    value = dict(st.value or {})
    rows = await _new_rows(db, value)
    ids = {n.service_id for n in rows}
    services = {s.id: s for s in (await db.execute(select(Service).where(Service.id.in_(ids)))).scalars()}
    done: dict[str, int] = dict(value.get("klaar") or {})
    # Ronde 17 nr. 4: per tegel in volgorde (down vóór weer bereikbaar), de tegels tegelijk: één trage webhook houdt
    # de andere niet op.
    per: dict[int, list[tuple[int, dict]]] = {}
    targets: dict[int, tuple[str, str]] = {}
    for n in rows:
        service = services.get(n.service_id)
        if service is None or n.id <= done.get(str(service.id), 0):
            continue
        if url := _hook(service):
            targets[service.id] = (service.name, url)
            per.setdefault(service.id, []).append((n.id, payload(n, service)))
    last = rows[-1].id if rows else value["cursor"]
    await db.commit()
    errors = dict(value.get("fouten") or {})
    when = (now or datetime.now(timezone.utc)).isoformat()
    gate, saving = asyncio.Semaphore(PARALLEL), asyncio.Lock()
    broken = False

    async def save(**new) -> None:
        async with saving:
            st.value = {**value, "fouten": dict(errors), **new}
            await db.commit()

    async def one(sid: int) -> int:
        nonlocal broken
        (name, url), ok = targets[sid], 0
        async with gate:
            for nid, body in per[sid]:
                if broken:  # de database is weg: niets meer sturen wat we niet kunnen onthouden
                    break
                error = await send(client, url, body)
                if error:
                    log.warning("webhook van %s mislukt (zie de status van de webhook)", name)
                    old = errors.get(str(sid)) or {}
                    errors[str(sid)] = {"fout": error, "op": when, "sinds": old.get("sinds") or when}
                else:
                    ok += 1
                    errors.pop(str(sid), None)
                done[str(sid)] = nid
                try:
                    await save(klaar=dict(done))
                except BaseException:
                    broken = True
                    raise
        return ok
    results = await asyncio.gather(*(one(sid) for sid in per), return_exceptions=True)
    for r in results:
        if isinstance(r, BaseException):
            raise r
    await save(cursor=last, klaar={})
    return sum(results)
