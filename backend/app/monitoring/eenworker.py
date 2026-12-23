"""Hoogstens één worker tegelijk op dezelfde database (databaseonderzoek DB-03).

Op een cluster bewaakt een los script dat, met een slot in een eigen databasesessie. Valt die sessie weg (herstart of
overname van de database), dan merkt de worker dat niet, en kan er op een andere node een tweede bij komen: elke
herstelactie en elke melding dan dubbel. Daarom houdt de worker zelf ook een slot, op zijn eigen verbinding:

- niet vrij bij de start: wachten tot het vrijkomt;
- verbinding kwijt: geen nieuwe taken tot het slot terug is;
- intussen genomen door een andere worker: stoppen. systemd of Docker start het proces opnieuw, en dan wacht het.

Alleen PostgreSQL; op SQLite is er één proces."""

import asyncio
import logging
import time

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncEngine

log = logging.getLogger("homepage.worker")

# Eigen sleutel: die van het script op een cluster (config.worker_slot_key) kan intussen door dat script bezet zijn.
KEY = 7316224
EVERY = 5
TIMEOUT = 10
WAIT_LOG = 60
# Valt deze machine weg, dan merkt PostgreSQL dat na een halve minuut en komt het slot vrij (standaard pas na 2 uur).
KEEPALIVE = ("SET tcp_keepalives_idle = 15", "SET tcp_keepalives_interval = 5", "SET tcp_keepalives_count = 3")


class Taken(Exception):
    """Een andere worker nam het slot over."""


class Lock:
    def __init__(self, engine: AsyncEngine) -> None:
        self.engine = engine
        self.conn: AsyncConnection | None = None
        self.error = ""
        self.held = engine.dialect.name != "postgresql"

    async def _drop(self) -> None:
        conn, self.conn, self.held = self.conn, None, False
        if conn is not None:
            try:
                # Weggooien, niet terug naar de pool: het slot hoort bij deze verbinding.
                await asyncio.wait_for(conn.invalidate(), TIMEOUT)
                await conn.close()
            except Exception:
                log.debug("verbinding van het slot sluiten mislukt", exc_info=True)

    async def _try(self) -> bool:
        """Het slot nemen of nakijken. False: een andere worker heeft het. Gooit als de database niet antwoordt."""
        if self.conn is None:
            self.conn = await self.engine.connect()
            await self.conn.execution_options(isolation_level="AUTOCOMMIT")
            for s in KEEPALIVE:
                await self.conn.execute(text(s))
        # Een server die alleen kopie is, kent de sloten van de echte niet.
        if (await self.conn.execute(text("SELECT pg_is_in_recovery()"))).scalar():
            raise ConnectionError("de database is alleen-lezen (een kopie)")
        if not self.held:
            self.held = bool((await self.conn.execute(text("SELECT pg_try_advisory_lock(:k)"), {"k": KEY})).scalar())
        return self.held

    async def check(self) -> bool | None:
        """True: we hebben het. False: een andere worker heeft het. None: niet na te gaan (database weg)."""
        if self.engine.dialect.name != "postgresql":
            return True
        try:
            return await asyncio.wait_for(self._try(), TIMEOUT)
        except Exception as e:
            log.debug("slot van de worker niet na te gaan", exc_info=True)
            self.error = f"{type(e).__name__}: {str(e).splitlines()[0][:200] if str(e) else ''}"
            if self.held:
                log.warning("slot van de worker kwijt (verbinding met de database weg): geen nieuwe taken tot het terug is")
            await self._drop()
            return None

    async def acquire(self) -> None:
        said = 0.0
        while not (got := await self.check()):
            if time.monotonic() - said > WAIT_LOG or not said:
                said = time.monotonic()
                log.warning("wachten: %s", "er draait al een andere worker op deze database" if got is False
                            else f"geen verbinding met de database ({self.error})")
            await asyncio.sleep(EVERY)

    async def keep(self) -> None:
        """Loopt zolang de worker loopt; gooit Taken als een andere worker het slot nam."""
        while True:
            await asyncio.sleep(EVERY)
            if await self.check() is False:
                raise Taken

    async def release(self) -> None:
        if self.conn is not None:
            await self._drop()


async def run(engine: AsyncEngine, worker) -> None:
    """worker.run() draaien zolang we het slot hebben. Gooit Taken als een andere worker het overnam."""
    lock = Lock(engine)
    try:
        await lock.acquire()
        worker.may_run = lambda: lock.held
        jobs = {asyncio.create_task(worker.run()), asyncio.create_task(lock.keep())}
        try:
            done, _ = await asyncio.wait(jobs, return_when=asyncio.FIRST_COMPLETED)
            for t in done:
                t.result()
        finally:
            for t in jobs:
                t.cancel()
            await asyncio.gather(*jobs, return_exceptions=True)
    finally:
        await lock.release()
