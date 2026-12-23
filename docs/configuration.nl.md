# Configuratie

Bijna alles stel je in vanuit de browser: tegels, checks, integraties, meldingen, gebruikers, weergave en taal. Die
instellingen staan in de database en zitten dus in de [back-up](backup.md).

## Taal

*Instellingen → Weergave → Taal*: je eigen taal, en (voor een beheerder) de standaardtaal van de installatie, die ook
het loginscherm gebruikt. Een nieuwe installatie start in het Engels (`HOMEPAGE_TAAL`).

## Instellingen in een bestand

Een paar instellingen worden bij het starten uit de omgeving gelezen: `/etc/homepage/homepage.env` op Debian, `.env`
(doorgegeven in `compose.yaml`) bij Docker. Herstart de diensten na een wijziging (`systemctl restart
homepage-api homepage-worker homepage-syslog`, of `docker compose up -d`).

| Variabele | Standaard | Betekenis |
|---|---|---|
| `HOMEPAGE_TAAL` | `en` | standaardtaal van de installatie |
| `HOMEPAGE_TIMEZONE` | `Europe/Brussels` (Docker: `TZ` uit `.env`, anders `UTC`) | tijdzone voor planningen en rapporten |
| `HOMEPAGE_NPM_IP` | (leeg) | Adres van je reverse proxy, of een lijst van adressen en netwerken gescheiden door komma's (een proxy op meerdere nodes) |
| `HOMEPAGE_TRUSTED_PROXIES` | (leeg) | meer proxy's waarvan `X-Forwarded-For` telt (IP's of netwerken, met komma's) |
| `HOMEPAGE_ALLEEN_VIA_PROXY` | `0` | `1`: de API antwoordt rechtstreeks alleen op `/api/healthz`, `/api/ping`, push en webhooks; de rest alleen via de proxy's hierboven (voor een API die zelf op het netwerk luistert, bv. ClusterForge; de nginx van de Debian-installer doet dit al) |
| `HOMEPAGE_SECURITY_CONTACT` | (leeg) | `Contact` in `/.well-known/security.txt` (`mailto:` of `https://`); leeg = het formulier voor een private melding op de repository |
| `HOMEPAGE_PUBLIC_URL` | (leeg) | het adres waarop je het dashboard opent (voor de redirect-URI van Authentik, en voor terminals en live vensters achter een proxy op een andere poort) |
| `HOMEPAGE_LAN_OPEN` | `0` | `1`: het hele LAN mag het dashboard rechtstreeks openen |
| `HOMEPAGE_LAN_NETS` | (leeg) | extra netwerken die als LAN tellen |
| `HOMEPAGE_COOKIE_SECURE` | `auto` | veilige cookies: `auto`, `true` of `false` |
| `HOMEPAGE_SESSION_DAYS` | `14` | hoe lang een login geldt |
| `HOMEPAGE_REAUTH_MINUTES` | `15` | hoe lang een 2FA-bevestiging geldt voor gevoelige acties |
| `HOMEPAGE_SYSLOG_ALLOW` | private netwerken | wie syslog mag sturen |
| `HOMEPAGE_SYSLOG_KEEP_DAYS` | `30` | hoe lang logregels blijven zonder TimescaleDB; met TimescaleDB (het Docker-image) geldt zijn eigen beleid van 30 dagen |
| `HOMEPAGE_PUBLIC_IP_CHECK` | `true` | het publieke IP opzoeken (`false` = nooit) |
| `HOMEPAGE_EXPERIMENTAL_PLUGINS` | `0` | `1`: de experimentele plugins (externe feeds en opzoekingen) staan standaard aan, zie [Uitgaande verbindingen](#uitgaande-verbindingen) |
| `HOMEPAGE_RELEASE_REPO` | de origin van de code (Docker: de repository waaruit het image gebouwd is) | waar *Over & updates* releases zoekt |
| `HOMEPAGE_DOCS_URL` | deze site | documentatielink in *Over & updates* |
| `HOMEPAGE_KOFFIE_URL` | de pagina van het project | knop "Buy me a coffee" in *Over & updates* (leeg = geen knop) |
| `HOMEPAGE_SPONSOR_URL` | de pagina van het project | knop "Sponsor on GitHub" in *Over & updates* (leeg = geen knop) |
| `HOMEPAGE_DB_POOL_API` / `_WORKER` / `_SYSLOG` | `20` / `40` / `5` | databaseverbindingen per dienst |

## Geheimen

API-sleutels en wachtwoorden van integraties staan versleuteld in de database, met `secret.key` (in `/etc/homepage`,
of het volume `config` bij Docker). Zonder dat bestand zijn ze niet te lezen: bewaar een kopie buiten het dashboard,
zie [Back-up](backup.md).

## Uitgaande verbindingen

Er is geen telemetrie: er gaat niets naar de ontwikkelaar. Naast de diensten die je als tegel of integratie toevoegt,
maakt het dashboard verbinding met de adressen hieronder. Wie zijn DNS-log bekijkt (Pi-hole, AdGuard, OPNsense), ziet
precies deze.

**Op een nieuwe installatie, zonder iets in te stellen**

| Adres | Waarvoor | Wanneer | Uitzetten |
|---|---|---|---|
| `1.1.1.1` (`/cdn-cgi/trace`), `api.ipify.org` als reserve | je publieke IP, voor *Netwerk* en een melding als het verandert | elke 5 minuten | `HOMEPAGE_PUBLIC_IP_CHECK=false` |
| `api.github.com` | nieuwe releases in *Beheer → Over & updates* | als je dat venster opent | plugin *Over & updates* (*Instellingen → Huisstijl*) |
| `cdn.jsdelivr.net` (vanuit je browser) | pictogrammen van tegels (dashboard-icons, selfh.st, Material Design, Simple Icons) | als een tegel met zo'n pictogram getoond wordt | een eigen adres als pictogram op de tegel |

**Alleen als je een experimentele plugin aanzet** (*Instellingen → Huisstijl*; uit op een nieuwe installatie)

| Plugin | Adressen | Wanneer |
|---|---|---|
| Blootstelling WAN | `internetdb.shodan.io` (met je publieke IP) | één keer per dag |
| CVE-radar | `www.cisa.gov` (KEV-catalogus), `api.first.org` (EPSS) | twee keer per dag |
| Dreigingsfeeds | `www.spamhaus.org`, `check.torproject.org`, `threatfox.abuse.ch`, `urlhaus-api.abuse.ch`, `feodotracker.abuse.ch` | elke 6 uur per feed |
| Certificaten en domein | `crt.sh`, de RDAP-server van de registry van je domein | elke 6 uur |
| API-sleutels en verbruik | `api.github.com`, `auth.docker.io` en `registry-1.docker.io` (limieten), plus de diensten waarvoor je een sleutel invulde | elk half uur, elk met een eigen cache |
| IP-reputatie | `cti.api.crowdsec.net`, `api.abuseipdb.com`, `api.greynoise.io` | alleen als je een IP opzoekt, met je eigen sleutels |
| Zoeken | de zoekmachine die je kiest (DuckDuckGo, Brave, Bing, Mojeek, SearXNG, Google) | alleen als je zoekt |
| Cloud-apps | `api.cloudflare.com`, `api.brevo.com`, CrowdSec | alleen voor de bronnen die je instelt |

`HOMEPAGE_EXPERIMENTAL_PLUGINS=1` zet deze plugins standaard aan (zoals in 0.12 en vroeger). Een installatie die al een account
had, houdt ze na de update aan.

**Alleen als je iets instelt**: het weer (`api.open-meteo.com`, `geocoding-api.open-meteo.com` voor een plaatsnaam),
een agenda (je ICS-adres), meldingen (je ntfy-server; voor web push de pushdienst van je browser, bv.
`fcm.googleapis.com` of `updates.push.services.mozilla.com`), de vervaldatum van domeinen onder *Gezondheid →
Domeinen* (RDAP), de publieke DNS-controle van *Blootstelling* (`1.1.1.1` DNS over HTTPS) en *Over & updates* →
bijwerken (je Git-origin).
