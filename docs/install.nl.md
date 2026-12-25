# Installatie

Twee manieren: Docker Compose op elke host, of de installer voor een lege Debian-container of -VM. Allebei eindigen
ze met een **setup-code** voor het eerste account (gebruikersnaam, wachtwoord en tweestapsverificatie).

## In één regel (Docker)

Linux, als gebruiker met sudo of als root. Installeert eerst Docker met get.docker.com als het ontbreekt (het vraagt
het; `NONINTERACTIVE=1` slaat de vraag over):

```bash
curl -fsSL https://docs.jbogaert.be/labbeacon/install.sh | bash
```

Op een minimale Debian: eerst `apt install curl`; als root laat je sudo weg.

Windows 10/11 met Docker Desktop (PowerShell; biedt `winget install -e --id Docker.DockerDesktop` aan als het
ontbreekt):

```powershell
irm https://docs.jbogaert.be/labbeacon/install.ps1 | iex
```

Het script controleert CPU, RAM en vrije schijfruimte, zet `compose.yaml` en een `.env` met willekeurige geheimen
(alleen voor jou leesbaar) in `/opt/homepage` (Windows: `%USERPROFILE%\homepage`), haalt de images op, start ze en
toont het adres, de **setup-code** en deze documentatie. **Hetzelfde commando opnieuw = bijwerken**: een bestaande
`.env` wordt nooit overschreven. Opties, vóór het commando:

| Variabele | Standaard | Betekenis |
|---|---|---|
| `HOMEPAGE_DIR` | `/opt/homepage` | waar de bestanden komen |
| `HTTP_PORT` | `8080` | poort van de webinterface (alleen bij een nieuwe `.env`) |
| `HOMEPAGE_TAAL` | `en` | standaardtaal, `en` of `nl` (alleen bij een nieuwe `.env`) |
| `NONINTERACTIVE` | | `1`: Docker installeren zonder te vragen |

Kan een account niet meer inloggen (wachtwoord vergeten, gsm kwijt)? Draai het commando opnieuw met
`bash -s -- --reset-admin` voor een tijdelijk wachtwoord met 2FA uit.

### Vereisten

Gemeten met 150 tegels: de API gebruikt ongeveer 150 MB RAM, de worker 110 MB en de syslog-ontvanger 60 MB. De
database komt erbij: met Docker ongeveer 400 tot 500 MB (afgesteld op 1 GB, `DB_MEMORY` in `.env`), op Debian vanaf
50 MB met weinig geschiedenis. Schijf: ongeveer 1,8 GB na de installatie, plus de geschiedenis (90 dagen checks en 30
dagen logs van 15 machines namen na compressie 1,2 GB in).

Docker-installaties van vóór deze instelling stemden de database af op het geheugen van de hele machine. Zo beperk je er een:
`docker compose exec db timescaledb-tune --memory=1GB --cpus=2 --max-conns=100 --yes --quiet`, daarna
`docker compose restart db`.

**Zonder optionele onderdelen** (tegels, checks, meldingen, een paar integraties; plugins uit):

| | Minimum | Aanbevolen |
|---|---|---|
| CPU | 1 kern, amd64 of arm64 | 2 kernen |
| RAM | 1 GB | 2 GB |
| Vrije schijf | 5 GB | 10 GB |
| Software | Linux met Docker Engine en Compose v2, of Windows 10/11 met Docker Desktop (WSL 2) | Recente Docker-versie |

**Met alles** (alle plugins, centrale syslog van veel machines, SSH-terminals, maanden geschiedenis van checks en
metingen):

| | Minimum | Aanbevolen |
|---|---|---|
| CPU | 2 kernen | 4 kernen |
| RAM | 2 GB | 4 GB |
| Vrije schijf | 10 GB | 20 GB |

Met de hand: download `compose.yaml` en `deploy/docker/env.example` (als `.env`) uit de repository, vul
`POSTGRES_PASSWORD` in en dan `docker compose up -d`. De setup-code staat in `docker compose logs api`.

De stack: TimescaleDB (PostgreSQL 17), `api`, `worker` (checks, meldingen, geplande taken), `syslog` (poort 514
udp/tcp) en `web` (nginx, poort 8080). De gegevens staan in de volumes `db`, `config` en `backups`.

### Verwijderen

Verwijder eerst de containers, de volumes met alle gegevens en de images, en pas daarna de map. **Daarna zijn alle
gegevens weg** (tegels, geschiedenis, accounts, back-ups in het volume `backups`): download eerst een back-up als je
iets wilt houden.

```bash
cd /opt/homepage && docker compose down -v --rmi all
cd / && rm -rf /opt/homepage
```

Zonder root zet je `sudo` voor `docker` en `rm`.

### "buiten" in de titelbalk

Docker geeft niet altijd door wie de bezoeker is: onder Docker Desktop (Windows) voor elk toestel, en op Linux voor een
browser op de Docker-host zelf. LabBeacon behandelt het bezoek dan als *van buitenaf*: kijken en tegels bewerken werkt,
maar de terminal, updates, acties en downloads staan uit. Zet ze voor één uur aan met je 2FA-code als je ze nodig hebt.
Open je het dashboard op Linux vanaf een ander toestel in je netwerk, dan speelt dit niet. Zie
[Beveiliging](security.md).

## Debian-container of -VM

Nodig: een lege Debian 12 of 13, bv. een Proxmox-LXC (unprivileged, `nesting=1`), 2 cores, 5 GB schijf,
en 2 GB vrij RAM tijdens de eerste installatie (die bouwt de app; daarna ongeveer 400 MB met de database). Als root:

```bash
apt update && apt install -y curl && bash <(curl -fsSL https://raw.githubusercontent.com/jbogaert-labs/labbeacon/main/deploy/bootstrap.sh)
```

De installer zet PostgreSQL met TimescaleDB, nginx, de app (in `/opt/homepage`, instellingen in `/etc/homepage`) en de
nachtelijke back-up klaar. Hij vraagt welk kanaal je wil: `stabiel` (de laatste release, aanbevolen) of `nieuwste`
(wat net gebouwd is). Hetzelfde commando opnieuw = bijwerken.

Handige opties: `NPM_IP=<ip>` (het adres van je reverse proxy), `KANAAL=stabiel` of `KANAAL=nieuwste`.

## Achter een reverse proxy

Zet het dashboard achter je reverse proxy (bv. Nginx Proxy Manager) met websockets aan, en open het op zijn naam.
Geef het dashboard het adres van de proxy (`NPM_IP` bij de Debian-installer, `HOMEPAGE_NPM_IP` in `.env` bij Docker):
dan kunnen alleen de proxy en je LAN er rechtstreeks bij, en weet het welke verzoeken van buitenaf komen. Van
buitenaf blijven terminal, updates, acties en downloads dicht zonder volledige login.

- **Beveiligingsheaders alleen in het dashboard.** De nginx van het dashboard zet `Content-Security-Policy`,
  `X-Frame-Options`, `Referrer-Policy`, `Permissions-Policy`, `Cross-Origin-Opener-Policy` en
  `X-Content-Type-Options`. Zet ze niet nog eens op de proxy host (in NPM: geen `add_header` hiervoor onder
  *Advanced*): twee waarden geven de browser `DENY, SAMEORIGIN` of twee CSP's. HSTS is de uitzondering: het dashboard
  stuurt het niet, zet het dus aan in de proxy (zie [Beveiliging](security.md)). NPM's eigen
  `Server: openresty` verberg je met `more_clear_headers Server;` onder *Advanced*.
- **Aanmelden met Authentik.** Vul *Basis-URL* in bij *Beveiliging → Authentik* met het adres dat je opent
  (`https://homepage.example.com`), of zet `HOMEPAGE_PUBLIC_URL`; dan is de redirect-URI altijd https.
- **Een eigen `location /` in NPM.** Een eigen `location /` onder *Advanced* vervangt de proxy-headers van NPM. Zet
  er `proxy_set_header X-Real-IP $remote_addr; proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
  proxy_set_header X-Forwarded-Proto $scheme;` in, anders toont elke sessie het adres van NPM (Aandacht meldt het).
- **Een proxy op meerdere nodes** (een NPM-paar of -cluster met failover): zet elke node in `HOMEPAGE_NPM_IP`,
  gescheiden door komma's, als adres of netwerk (`192.0.2.5,192.0.2.6` of `192.0.2.5,192.0.2.8/30`). Alleen een
  afzender uit die lijst mag het adres van de bezoeker doorgeven, dus na een overname ziet het dashboard nog altijd
  de echte bezoeker. Eén adres werkt zoals vroeger; leeg vertrouwt geen proxy. Een deel dat geen geldig adres of
  netwerk is (of ruimer dan /16, of /64 voor IPv6), wordt overgeslagen met een waarschuwing in de installer, de log
  van de container en *Aandacht*; het maakt de toegang nooit ruimer.
- **Meer proxy's** (een load balancer, een tweede NPM): zet ze in `HOMEPAGE_TRUSTED_PROXIES` (IP's of netwerken,
  met komma's), zodat sessies en het auditlog het adres van de bezoeker tonen en niet dat van de proxy.

## Eerste stappen

1. Open het adres, vul de setup-code in, kies een gebruikersnaam en wachtwoord en scan de QR-code met een
   authenticator-app.
2. Voeg diensten toe: *Beheer → Dashboard bewerken → import* (homepage.dev `services.yaml`, Dashy, Homer, Homarr, Glance, Uptime
   Kuma), of de **+** in de bewerkmodus.
3. Eventueel eerst rondkijken met de [demodata](faq.md#kan-ik-het-uitproberen-met-demodata).
