"""Lukken de achtergrondtaken van TimescaleDB nog (databaseonderzoek DB-11)? Met TimescaleDB laat het dashboard het
wissen en comprimeren van checks, metingen en logregels volledig aan die taken over. Vallen ze stil, dan groeit de
database door tot de schijf vol is. De zelfcontrole kijkt elk uur."""

from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession

# Alleen de taken op onze eigen tabellen: die van TimescaleDB zelf (zoals telemetrie) mogen mislukken.
# gestopt: mislukt en al een dag niet meer gelukt (nooit gelukt telt ook), of had al twee dagen geleden moeten lopen.
# Eén mislukte keer (een slot op de tabel) lost TimescaleDB zelf op met een nieuwe poging.
QUERY = text("""
SELECT j.hypertable_name AS tabel, j.proc_name AS taak, s.last_run_status AS status,
       CASE WHEN isfinite(s.last_successful_finish) THEN s.last_successful_finish END AS gelukt,
       NOT j.scheduled AS uit
  FROM timescaledb_information.jobs j LEFT JOIN timescaledb_information.job_stats s USING (job_id)
 WHERE j.hypertable_schema = 'public' AND (
       NOT j.scheduled
       OR (s.last_run_status = 'Failed' AND s.last_successful_finish < now() - interval '1 day')
       OR (isfinite(s.next_start) AND s.next_start < now() - interval '2 days')
       OR (isfinite(s.last_successful_finish)
           AND s.last_successful_finish < now() - greatest(interval '2 days', 2 * j.schedule_interval)))
 ORDER BY 1, 2
""")


async def problems(db: AsyncSession) -> list[dict]:
    """De taken die stilvielen of mislukken: [{table, job, last_ok, failed, off}]. Leeg zonder TimescaleDB."""
    if db.bind.dialect.name != "postgresql":
        return []
    try:
        async with db.begin_nested():
            if not (await db.execute(text("SELECT 1 FROM pg_extension WHERE extname = 'timescaledb'"))).scalar():
                return []
            rows = (await db.execute(QUERY)).mappings().all()
    except SQLAlchemyError:  # een versie met andere weergaven, of geen rechten: niets zeggen
        return []
    return [{"table": r["tabel"], "job": "opruimen" if r["taak"] == "policy_retention" else "comprimeren",
             "last_ok": r["gelukt"].isoformat() if r["gelukt"] else None, "failed": r["status"] == "Failed",
             "off": bool(r["uit"])} for r in rows]


def describe(found: list[dict]) -> str:
    return ", ".join(f"{p['table']} ({p['job']})" for p in found)
