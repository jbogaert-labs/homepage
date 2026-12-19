# Bijwerken

Versies volgen [semantic versioning](https://semver.org). Wat er veranderde, staat in de
[changelog](https://github.com/jbogaert-labs/homepage/blob/main/CHANGELOG.md) en in de releasenotes, die het dashboard
ook toont onder *Beheer → Over & updates*.

## Met één klik (Debian-installatie)

*Beheer → Over & updates → Bijwerken naar vX.Y.Z*. De update:

1. maakt een back-up van `/etc/homepage` en de database;
2. haalt de release op uit de repository waar de code vandaan kwam en installeert ze;
3. wacht tot drie minuten op de healthcheck (`/api/healthz`);
4. zet de vorige versie, haar database en de instellingen vanzelf terug als de nieuwe versie niet gezond is.

De knop verschijnt na de eerste update met de installer (`KANAAL=stabiel bash /opt/homepage/deploy/bootstrap.sh`),
die de updatedienst installeert.

## Opdrachtregel (Debian-installatie)

Voer het installatiecommando opnieuw uit, of `bash /opt/homepage/deploy/bootstrap.sh`. `homepage-terugzetten` gaat
terug naar de vorige versie, met de database van vlak voor die update.

## Docker

```bash
cd /opt/homepage    # Windows: cd $env:USERPROFILE\homepage (of je HOMEPAGE_DIR)
docker compose pull && docker compose up -d
```

De database migreert bij het starten. Verandert de nieuwe versie de database, dan maakt de container `api` eerst een
volledige kopie in het volume `backups` (`voor-update-*.dump`); mislukt die, dan migreert hij niet. Op een vaste versie
blijven: zet `HOMEPAGE_VERSION=v0.10.1` in `.env` (met of zonder `v`). Het dashboard toont dit commando in plaats van
de knop.

**Terug naar de vorige versie**: zet `HOMEPAGE_VERSION` in `.env` op die versie en zet de nieuwste
`voor-update-*.dump` terug zoals onder [Back-up → Terugzetten](backup.md#terugzetten) (de versie van TimescaleDB staat
in het bestand `.versie` ernaast).

### Een nieuwere TimescaleDB of PostgreSQL

Het image van de database staat in `compose.yaml`, en dat wordt bij elke update overschreven. Kies een ander met
`HOMEPAGE_DB_IMAGE` in `.env`. Kijk eerst na of het nieuwe image de versie van TimescaleDB van je database nog heeft
(`docker compose exec db psql -U homepage -d homepage -Atc "SELECT extversion FROM pg_extension WHERE extname = 'timescaledb'"`).

**Nieuwere TimescaleDB, zelfde PostgreSQL** (bv. `2.32.1-pg17` naar een latere `-pg17`): de gegevens blijven staan, de
extensie wordt ter plaatse bijgewerkt.

```bash
docker compose stop api worker syslog
echo 'HOMEPAGE_DB_IMAGE=timescale/timescaledb:<versie>-pg17' >> .env
docker compose up -d db
docker compose exec db psql -X -U homepage -d homepage -c "ALTER EXTENSION timescaledb UPDATE"
docker compose up -d
```

**Nieuwere PostgreSQL** (bv. 17 naar 18): de datamap van de ene hoofdversie werkt niet met de volgende, dus het gaat
via een dump. Neem de versie van TimescaleDB die je nu hebt met de nieuwe PostgreSQL (bv. `2.32.1-pg18`), zodat de
dump terug te zetten is, en werk TimescaleDB daarna bij zoals hierboven. Het oude volume blijft bewaard als
`<project>_db_pg17` (het project is de naam van de map, meestal `homepage`: zie `docker volume ls`).

```bash
docker compose stop api worker syslog
docker compose exec -T db pg_dump -U homepage -Fc homepage > homepage-pg17.dump
docker compose stop db
docker volume create homepage_db_pg17
docker run --rm -v homepage_db:/van -v homepage_db_pg17:/naar alpine cp -a /van/. /naar/
docker run --rm -v homepage_db:/v alpine find /v -mindepth 1 -delete
# PostgreSQL 18 en nieuwer bewaren hun gegevens in /var/lib/postgresql (een submap per versie):
printf 'HOMEPAGE_DB_IMAGE=timescale/timescaledb:2.32.1-pg18\nHOMEPAGE_DB_DATA=/var/lib/postgresql\n' >> .env
docker compose up -d db
docker compose exec db dropdb -U homepage --force homepage
docker compose exec db createdb -U homepage -T template0 homepage
docker compose exec db psql -U homepage -d homepage -c "CREATE EXTENSION timescaledb" -c "SELECT timescaledb_pre_restore()"
docker compose exec -T db pg_restore -U homepage -d homepage < homepage-pg17.dump
docker compose exec db psql -U homepage -d homepage -c "SELECT timescaledb_post_restore()"
docker compose up -d
```

Terug naar de oude: `docker compose stop db`, haal beide regels uit `.env`, maak `homepage_db` leeg met dezelfde
opdracht met `find`, kopieer `homepage_db_pg17` terug met de opdracht met `cp` (met de twee volumes omgewisseld), en
`docker compose up -d`. Werkt alles, dan `docker volume rm homepage_db_pg17`.

## Beheerd door ClusterForge

Draait het dashboard als cluster in ClusterForge, werk dan **niet** bij vanuit het dashboard of met de installer. In
ClusterForge: het homepage-cluster → **Specificatie** → **Wijzigen…** → **Versie van de homepage** (een tag zoals
`v0.9.0`) → **Toepassen**. Herstart daarna op elke node `cf-homepage-api cf-homepage-worker`. *Over & updates* toont
deze stappen met de nieuwste tag ingevuld.
