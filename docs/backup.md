# Backup

What you need to restore the dashboard: the **database** and **`secret.key`** (without it, the stored API keys and
passwords cannot be decrypted).

## Debian installation

- **Every night at 03:30** (`homepage-backup`): a dump of the database in `/var/backups/homepage`, without the log
  lines. The 5 newest are kept.
- **Every 1st of the month at 04:15** (`homepage-backuptest`): the newest dump is restored into a temporary database
  and checked. Test now: `systemctl start homepage-backuptest`. The result is under *Infrastructure → Health*.
- **A copy outside the container**: mount a NAS share, PBS storage or USB disk at `/mnt/homepage-backup` and the
  worker copies the newest dumps there every hour, with `secret.key` encrypted with a passphrase you choose. For a
  Proxmox container:

  ```sh
  pct set <id> -mp0 /mnt/nas/homepage,mp=/mnt/homepage-backup   # on the Proxmox node
  chown homepage: /mnt/homepage-backup                            # in the container
  systemctl restart homepage-worker
  ```

  How to restore is in `LEESMIJ.txt` in that folder.
- **Before every update** the installer makes an extra dump (`voor-update-*.dump`); `homepage-terugzetten` puts back
  the previous version together with that dump.

## Docker

The worker does the same as the timers on Debian, in the `backups` volume (`/var/backups/homepage` in the containers):

- **Every night at 03:30** (time zone `TZ` in `.env`): a dump of the database without the log lines. The 5 newest are
  kept. If the worker was not running at 03:30, the dump runs as soon as it starts; a new installation gets its first
  dump within a minute.
- **Every 1st of the month at 04:15**: the newest dump is restored into a temporary database and checked. The result
  is under *Infrastructure → Health*.
- **Before every update** that changes the database, the `api` container makes a full copy
  (`voor-update-*.dump`, the previous one is kept too) before it migrates. If that copy fails, it does not migrate
  and stops with the reason in `docker compose logs api`. To skip the copy once (for example when the disk is full
  and you have your own copy): `HOMEPAGE_MIGRATIE_ZONDER_KOPIE=1` in `.env`, and remove it afterwards.

By hand, in the folder of `compose.yaml` (`/opt/homepage`; Windows: `$env:USERPROFILE\homepage`):

```bash
docker compose exec worker python -m app.health.dockerbackup back-up   # a dump now
docker compose exec worker python -m app.health.dockerbackup test      # restore test now
docker compose exec worker ls -l /var/backups/homepage
```

The volume lives on the same disk as Docker. Keep a copy elsewhere, together with `secret.key` (once is enough; it
only changes if you delete the `config` volume):

```bash
docker compose cp worker:/var/backups/homepage/homepage-2026-12-01.dump .
docker compose cp api:/etc/homepage/secret.key ./secret.key
```

### Restore

Into the same stack, or a fresh one with the same `.env`. The first two commands put your copies back in the volumes;
skip them if the dump and `secret.key` are still there (not with `docker compose cp`: the files would belong to root,
and the dashboard runs as user `homepage`):

```bash
F=homepage-2026-12-01.dump
docker compose run --rm --no-deps -T --entrypoint sh api -c "umask 027; cat > /var/backups/homepage/$F" < $F
docker compose run --rm --no-deps -T --entrypoint sh api -c "umask 077; cat > /etc/homepage/secret.key" < secret.key
docker compose stop api worker syslog
docker compose exec db dropdb -U homepage --force homepage
docker compose exec db createdb -U homepage -T template0 homepage
# Only if the dump uses TimescaleDB (homepage-dumpinfo prints "timescaledb"); otherwise skip this and the last psql:
docker compose run --rm --no-deps --entrypoint homepage-dumpinfo api /var/backups/homepage/$F
docker compose exec db psql -U homepage -d homepage -c "CREATE EXTENSION timescaledb" -c "SELECT timescaledb_pre_restore()"
docker compose run --rm --no-deps -T --entrypoint cat api /var/backups/homepage/$F \
  | docker compose exec -T db pg_restore -U homepage -d homepage
docker compose exec db psql -U homepage -d homepage -c "SELECT timescaledb_post_restore()"
docker compose up -d
```

`CREATE EXTENSION timescaledb` takes the version of the database image. The dump needs the version it was made with:
the same image as when the dump was made, or `CREATE EXTENSION timescaledb VERSION '2.32.1'`. For a
`voor-update-*.dump` the version is in the `.versie` file next to it. The `api` container migrates the restored
database to its own version at start-up.

## Your other systems

The dashboard does not back up your VMs and containers itself; it checks that Proxmox and Proxmox Backup Server do:
which guest is in which job, on how many PBS servers, how old the newest backup is, and once a month a real restore
test of a container. See *Infrastructure → Hardware → Backups*.
