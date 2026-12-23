import asyncio
import logging
import time
from logging.config import fileConfig

from alembic import context
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError
from sqlalchemy.ext.asyncio import create_async_engine

from app.config import get_settings
from app.models import Base

config = context.config
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata
log = logging.getLogger("alembic.homepage")

# Eén migratie tegelijk per database (advisory lock): nodes die samen starten, wachten op elkaar, en wie na de eerste
# komt, vindt niets meer te doen.
MIGRATIE_SLOT = 7316223  # naast worker_slot_key in config.py
# Een kolom toevoegen vraagt even een slot op de hele tabel. Houdt een andere node die tabel vast, dan schuiven alle
# nieuwe vragen erachter aan zolang de migratie wacht (niemand kan nog aanmelden). Dus na een paar seconden loslaten,
# de anderen laten doorgaan en opnieuw proberen, na deze pauzes (s).
SLOT_WACHT = "4s"
PAUZES = (2, 4, 8, 15, 30, 30, 30)


def run_migrations_offline() -> None:
    context.configure(url=get_settings().database_url, target_metadata=target_metadata, literal_binds=True)
    with context.begin_transaction():
        context.run_migrations()


def _migrate(connection) -> None:
    context.configure(connection=connection, target_metadata=target_metadata)
    with context.begin_transaction():
        context.run_migrations()


def _run(connection) -> None:
    if connection.dialect.name != "postgresql":
        return _migrate(connection)
    # Op sessieniveau, dus ook tijdens de pauzes: het gaat vrij als deze verbinding sluit.
    connection.execute(text("SELECT pg_advisory_lock(:k)"), {"k": MIGRATIE_SLOT})
    connection.execute(text(f"SET lock_timeout = '{SLOT_WACHT}'"))
    connection.commit()
    for pauze in (*PAUZES, None):
        try:
            return _migrate(connection)
        except DBAPIError as e:
            # Alles loopt in één transactie: na de fout staat de database weer zoals ervoor.
            if pauze is None or getattr(e.orig, "sqlstate", None) != "55P03":  # lock_not_available
                raise
            connection.rollback()
            log.warning("een tabel is in gebruik, opnieuw proberen over %s s", pauze)
            time.sleep(pauze)


async def run_migrations_online() -> None:
    engine = create_async_engine(get_settings().database_url)
    async with engine.connect() as conn:
        await conn.run_sync(_run)
    await engine.dispose()


if context.is_offline_mode():
    run_migrations_offline()
else:
    asyncio.run(run_migrations_online())
