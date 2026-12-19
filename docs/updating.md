# Updating

Versions follow [semantic versioning](https://semver.org). What changed is in the
[changelog](https://github.com/jbogaert-labs/homepage/blob/main/CHANGELOG.md) and in the release notes, which the
dashboard also shows under *Manage → About & updates*.

## One click (Debian installation)

*Manage → About & updates → Update to vX.Y.Z*. The update:

1. backs up `/etc/homepage` and the database;
2. fetches the release from the repository the code came from and installs it;
3. waits up to three minutes for the health check (`/api/healthz`);
4. if the new version is not healthy, puts the previous version, its database and the configuration back by itself.

The button appears after the first update with the installer (`KANAAL=stabiel bash /opt/homepage/deploy/bootstrap.sh`),
which installs the update service.

## Command line (Debian installation)

Run the install command again, or `bash /opt/homepage/deploy/bootstrap.sh`. `homepage-terugzetten` goes back to the
previous version with the database from just before that update.

## Docker

```bash
cd /opt/homepage    # Windows: cd $env:USERPROFILE\homepage (or your HOMEPAGE_DIR)
docker compose pull && docker compose up -d
```

The database migrates at start-up. When the new version changes the database, the `api` container first makes a full
copy in the `backups` volume (`voor-update-*.dump`); if that fails, it does not migrate. To stay on a version, set
`HOMEPAGE_VERSION=v0.10.1` in `.env` (with or without the `v`). The dashboard shows this command instead of the
button.

**Back to the previous version**: set `HOMEPAGE_VERSION` to that version in `.env`, then restore the newest
`voor-update-*.dump` as described under [Backup → Restore](backup.md#restore) (the TimescaleDB version is in the
`.versie` file next to it).

### A newer TimescaleDB or PostgreSQL

The database image is in `compose.yaml`, which every update overwrites. Pick another one with `HOMEPAGE_DB_IMAGE` in
`.env`. Check first that the new image still has the TimescaleDB version of your database
(`docker compose exec db psql -U homepage -d homepage -Atc "SELECT extversion FROM pg_extension WHERE extname = 'timescaledb'"`).

**Newer TimescaleDB, same PostgreSQL** (for example `2.32.1-pg17` to a later `-pg17`): the data stays, the
extension is updated in place.

```bash
docker compose stop api worker syslog
echo 'HOMEPAGE_DB_IMAGE=timescale/timescaledb:<version>-pg17' >> .env
docker compose up -d db
docker compose exec db psql -X -U homepage -d homepage -c "ALTER EXTENSION timescaledb UPDATE"
docker compose up -d
```

**Newer PostgreSQL** (for example 17 to 18): the data directory of one major version does not work with the next, so
it goes through a dump. Take the TimescaleDB version you have now with the new PostgreSQL (for example
`2.32.1-pg18`), so the dump restores, and update TimescaleDB afterwards as above. The old volume is kept as
`<project>_db_pg17` (the project is the folder name, usually `homepage`: see `docker volume ls`).

```bash
docker compose stop api worker syslog
docker compose exec -T db pg_dump -U homepage -Fc homepage > homepage-pg17.dump
docker compose stop db
docker volume create homepage_db_pg17
docker run --rm -v homepage_db:/van -v homepage_db_pg17:/naar alpine cp -a /van/. /naar/
docker run --rm -v homepage_db:/v alpine find /v -mindepth 1 -delete
# PostgreSQL 18 and newer keep their data in /var/lib/postgresql (a subfolder per version):
printf 'HOMEPAGE_DB_IMAGE=timescale/timescaledb:2.32.1-pg18\nHOMEPAGE_DB_DATA=/var/lib/postgresql\n' >> .env
docker compose up -d db
docker compose exec db dropdb -U homepage --force homepage
docker compose exec db createdb -U homepage -T template0 homepage
docker compose exec db psql -U homepage -d homepage -c "CREATE EXTENSION timescaledb" -c "SELECT timescaledb_pre_restore()"
docker compose exec -T db pg_restore -U homepage -d homepage < homepage-pg17.dump
docker compose exec db psql -U homepage -d homepage -c "SELECT timescaledb_post_restore()"
docker compose up -d
```

Back to the old one: `docker compose stop db`, remove both lines from `.env`, empty `homepage_db` with the same
`find` command, copy `homepage_db_pg17` back with the `cp` command (with the two volumes swapped), and
`docker compose up -d`. When everything works, `docker volume rm homepage_db_pg17`.

## Managed by ClusterForge

When the dashboard runs as a ClusterForge cluster, do **not** update from the dashboard or with the installer. In
ClusterForge: the homepage cluster → **Specification** → **Change…** → **Homepage version** (a tag such as `v0.9.0`)
→ **Apply**. Afterwards restart `cf-homepage-api cf-homepage-worker` on each node. *About & updates* shows these
steps with the newest tag filled in.
