# Back-up

Wat je nodig hebt om het dashboard terug te zetten: de **database** en **`secret.key`** (zonder die sleutel zijn de
bewaarde API-sleutels en wachtwoorden niet te ontcijferen).

## Debian-installatie

- **Elke nacht om 03:30** (`homepage-backup`): een dump van de database in `/var/backups/homepage`, zonder de
  logregels. De 5 nieuwste blijven.
- **Elke 1e van de maand om 04:15** (`homepage-backuptest`): de nieuwste dump wordt teruggezet in een tijdelijke
  database en nagekeken. Meteen testen: `systemctl start homepage-backuptest`. Het resultaat staat onder
  *Infrastructuur → Gezondheid*.
- **Een kopie buiten de container**: koppel een NAS-share, PBS-opslag of USB-schijf aan `/mnt/homepage-backup`, en de
  worker zet er elk uur de nieuwste dumps neer, met `secret.key` versleuteld met een wachtzin die je zelf kiest. Voor
  een Proxmox-container:

  ```sh
  pct set <id> -mp0 /mnt/nas/homepage,mp=/mnt/homepage-backup   # op de Proxmox-node
  chown homepage: /mnt/homepage-backup                            # in de container
  systemctl restart homepage-worker
  ```

  Hoe je terugzet, staat in `LEESMIJ.txt` in die map.
- **Voor elke update** maakt de installer een extra dump (`voor-update-*.dump`); `homepage-terugzetten` zet de vorige
  versie terug samen met die dump.

## Docker

De worker doet hetzelfde als de timers op Debian, in het volume `backups` (`/var/backups/homepage` in de containers):

- **Elke nacht om 03:30** (tijdzone `TZ` in `.env`): een dump van de database zonder de logregels. De 5 nieuwste
  blijven. Draaide de worker om 03:30 niet, dan volgt de dump zodra hij start; een nieuwe installatie heeft binnen
  een minuut haar eerste dump.
- **Elke 1e van de maand om 04:15**: de nieuwste dump wordt teruggezet in een tijdelijke database en nagekeken. Het
  resultaat staat onder *Infrastructuur → Gezondheid*.
- **Voor elke update** die de database verandert, maakt de container `api` eerst een volledige kopie
  (`voor-update-*.dump`, de vorige blijft ook staan) en migreert pas daarna. Mislukt de kopie, dan migreert hij niet
  en stopt hij, met de reden in `docker compose logs api`. Eenmalig zonder kopie (bv. als de schijf vol is en je zelf
  een kopie hebt): `HOMEPAGE_MIGRATIE_ZONDER_KOPIE=1` in `.env`, en daarna weer weghalen.

Met de hand, in de map van `compose.yaml` (`/opt/homepage`; Windows: `$env:USERPROFILE\homepage`):

```bash
docker compose exec worker python -m app.health.dockerbackup back-up   # nu een dump
docker compose exec worker python -m app.health.dockerbackup test      # nu de test van het terugzetten
docker compose exec worker ls -l /var/backups/homepage
```

Het volume staat op dezelfde schijf als Docker. Bewaar een kopie ergens anders, samen met `secret.key` (één keer is
genoeg; die verandert alleen als je het volume `config` weggooit):

```bash
docker compose cp worker:/var/backups/homepage/homepage-2026-12-01.dump .
docker compose cp api:/etc/homepage/secret.key ./secret.key
```

### Terugzetten

In dezelfde stack, of in een nieuwe met dezelfde `.env`. De eerste twee opdrachten zetten je kopieën terug in de
volumes; sla ze over als de dump en `secret.key` er nog staan (niet met `docker compose cp`: dan zijn de bestanden van
root, en het dashboard draait als gebruiker `homepage`):

```bash
F=homepage-2026-12-01.dump
docker compose run --rm --no-deps -T --entrypoint sh api -c "umask 027; cat > /var/backups/homepage/$F" < $F
docker compose run --rm --no-deps -T --entrypoint sh api -c "umask 077; cat > /etc/homepage/secret.key" < secret.key
docker compose stop api worker syslog
docker compose exec db dropdb -U homepage --force homepage
docker compose exec db createdb -U homepage -T template0 homepage
# Alleen als de dump TimescaleDB gebruikt (homepage-dumpinfo schrijft "timescaledb"); anders dit en de laatste psql overslaan:
docker compose run --rm --no-deps --entrypoint homepage-dumpinfo api /var/backups/homepage/$F
docker compose exec db psql -U homepage -d homepage -c "CREATE EXTENSION timescaledb" -c "SELECT timescaledb_pre_restore()"
docker compose run --rm --no-deps -T --entrypoint cat api /var/backups/homepage/$F \
  | docker compose exec -T db pg_restore -U homepage -d homepage
docker compose exec db psql -U homepage -d homepage -c "SELECT timescaledb_post_restore()"
docker compose up -d
```

`CREATE EXTENSION timescaledb` neemt de versie van het image van de database. De dump heeft de versie nodig waarmee hij
gemaakt is: hetzelfde image als toen, of `CREATE EXTENSION timescaledb VERSION '2.32.1'`. Bij een `voor-update-*.dump`
staat de versie in het bestand `.versie` ernaast. De container `api` brengt de teruggezette database bij het starten
op zijn eigen versie.

## Je andere systemen

Het dashboard maakt zelf geen back-ups van je VM's en containers; het kijkt na of Proxmox en Proxmox Backup Server dat
doen: welke gast in welke job zit, op hoeveel PBS'en, hoe oud de nieuwste back-up is, en één keer per maand een echte
hersteltest van een container. Zie *Infrastructuur → Hardware → Back-ups* en de
[uitgebreide uitleg](https://github.com/jbogaert-labs/homepage/blob/main/docs/backups.md).
