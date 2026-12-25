# Bijwerken

Versies volgen [semantic versioning](https://semver.org). Wat er veranderde, staat in de
[changelog](https://github.com/jbogaert-labs/labbeacon/blob/main/CHANGELOG.md) en in de releasenotes, die het dashboard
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

Voer het installatiescript opnieuw uit op de Docker-host. Het ververst `compose.yaml` en de images, en laat je `.env`
staan (het vorige bestand blijft ernaast staan als `compose.yaml.previous`):

```bash
curl -fsSL https://docs.jbogaert.be/labbeacon/install.sh | bash
```

Op Windows, in PowerShell: `irm https://docs.jbogaert.be/labbeacon/install.ps1 | iex`. Installeerde je in een andere map, zet dan eerst `HOMEPAGE_DIR`.

Alleen `docker compose pull && docker compose up -d` in de map met `compose.yaml` kan ook, maar houdt je oude
`compose.yaml`. Nieuwe instellingen in dat bestand ontbreken dan. Eén daarvan is de vaste nodenaam: zonder die meldt
*Aandacht* na elke update dat niet elke node dezelfde versie draait. Beheer je `compose.yaml` zelf, vergelijk het dan
met dat van de nieuwe versie.

De database migreert bij het starten. Op een vaste versie blijven: zet `HOMEPAGE_VERSION=v0.10.1` in `.env` (met of zonder `v`). Het
dashboard toont dit commando in plaats van de knop.

Verandert een update de database, dan maakt de container `api` eerst een dump: `voor-update-*.dump` in het volume
`backups`. Mislukt dat, bijvoorbeeld omdat de schijf vol is, dan stopt de container met de reden in
`docker compose logs api` en blijft de database zoals ze was; de vorige versie start dus nog. Toch bijwerken zonder die
dump: `HOMEPAGE_SKIP_UPDATE_BACKUP=1` in `.env`. Terugzetten: zie [Back-up](backup.nl.md).

## Beheerd door ClusterForge

Draait het dashboard als cluster in ClusterForge, werk dan **niet** bij vanuit het dashboard of met de installer. In
ClusterForge: het LabBeacon-cluster → **Specificatie** → **Wijzigen…** → **Versie van LabBeacon** (een tag zoals
`v0.9.0`) → **Toepassen**. Herstart daarna op elke node `cf-homepage-api cf-homepage-worker`. *Over & updates* toont
deze stappen met de nieuwste tag ingevuld.
