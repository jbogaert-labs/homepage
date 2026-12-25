<p align="center">
  <img src="docs/assets/logo.svg" alt="LabBeacon" width="96">
</p>

<h1 align="center">LabBeacon</h1>

<p align="center">
  <b>LabBeacon: een dashboard voor je homelab.</b> Live statustegels voor al je diensten, plus gezondheid, capaciteit, updates en beveiliging in één oogopslag.<br>
  <a href="README.md">English</a> · Nederlands
</p>

<p align="center">
  <a href="https://github.com/jbogaert-labs/labbeacon/releases"><img src="https://img.shields.io/github/v/release/jbogaert-labs/labbeacon?include_prereleases" alt="Release"></a>
  <a href="LICENSE"><img src="https://img.shields.io/github/license/jbogaert-labs/labbeacon" alt="Licentie"></a>
  <!-- Aan na de beveiligingstestronde:
  <a href="https://scorecard.dev/viewer/?uri=github.com/jbogaert-labs/labbeacon"><img src="https://api.scorecard.dev/projects/github.com/jbogaert-labs/labbeacon/badge" alt="OpenSSF Scorecard"></a>
  <a href="https://github.com/jbogaert-labs/labbeacon/actions/workflows/codeql.yml"><img src="https://github.com/jbogaert-labs/labbeacon/actions/workflows/codeql.yml/badge.svg" alt="CodeQL"></a>
  <a href="https://www.bestpractices.dev/projects/PROJECT_ID"><img src="https://www.bestpractices.dev/projects/PROJECT_ID/badge" alt="OpenSSF Best Practices"></a>
  -->
</p>

<p align="center">
  <a href="https://docs.jbogaert.be/labbeacon/nl/"><b>📖 Documentatie</b></a> ·
  <a href="https://github.com/jbogaert-labs/labbeacon/issues">💬 Vragen &amp; ideeën</a> ·
  <a href="https://github.com/sponsors/Jonasz1996">💖 Sponsor</a> ·
  <a href="https://buymeacoffee.com/jbogaertlabs">☕ Koop me een koffie</a>
</p>

<p align="center">
  <img src="docs/assets/screenshots/demo.gif" alt="LabBeacon-dashboard" width="900">
</p>

<details>
<summary>Meer screenshots</summary>

| | |
|---|---|
| ![Dashboard](docs/assets/screenshots/dashboard.png) | |
| ![Aandacht](docs/assets/screenshots/attention.png) | ![Schijfgezondheid](docs/assets/screenshots/disk-health.png) |
| ![Tijdlijn](docs/assets/screenshots/timeline.png) | ![CVE-radar](docs/assets/screenshots/cve-radar.png) |

</details>

> [!NOTE]
> **Niet [gethomepage/homepage](https://github.com/gethomepage/homepage).** Dit is een apart project, van nul geschreven, geen fork van homepage.dev. Alleen deze repository heet nog homepage. Het deelt het idee van een startpagina, voegt bewaking, meldingen en servertools toe, en kan je `services.yaml` en `bookmarks.yaml` van homepage.dev importeren.

> [!WARNING]
> **Vroeg stadium.** LabBeacon is elke dag mijn eigen startpagina, maar het is jonge software. Sommige integraties en plugins zijn **experimenteel**. Reken op ingrijpende wijzigingen voor v1.0.

## Belangrijkste functies

- **Live tegels** voor je diensten en servers, met status, versie en kerncijfers uit hun API's.
- **Aandacht**: één lijst met wat down is, verouderd of bijna vol.
- **Gezondheid en capaciteit**: schijfgezondheid (SMART), opslag- en verbruikstrends.
- **Tijdlijn** van updates, storingen en wijzigingen, en een **CVE-radar** voor de software die je draait.
- **Webterminal** en cron-overzicht voor je hosts (optioneel, alleen voor beheerders).
- **Plugins en huisstijl**: thema's, je eigen logo, extra integraties.
- **Installeerbare webapp** met pushmeldingen. Lokaal inloggen met MFA, SSO (OIDC) als optionele extra.
- Engelse en Nederlandse interface, ingebouwd **Over & updates**.

## Snel starten

**Linux** (Debian, Ubuntu, Proxmox LXC, … met of zonder Docker):
```bash
curl -fsSL https://docs.jbogaert.be/labbeacon/install.sh | bash
```
Op een minimale Debian: eerst `apt install curl`; als root laat je sudo weg.

**Windows** (PowerShell, Docker Desktop):
```powershell
irm https://docs.jbogaert.be/labbeacon/install.ps1 | iex
```

Het script controleert je systeem, biedt aan Docker te installeren, maakt een `.env` met willekeurige geheimen en start LabBeacon.
Hetzelfde commando opnieuw draaien werkt het bij; je `.env` wordt nooit overschreven.
Open daarna de URL die het toont en maak het eerste beheerdersaccount aan met de setupcode die het toont.

## Vereisten

| | Minimum | Aanbevolen |
|---|---|---|
| CPU | 1 kern (amd64 of arm64) | 2 kernen |
| RAM | 1 GB | 2 GB |
| Schijf | 5 GB | 10 GB |
| Software | Docker Engine met Compose v2 | Recente Docker-versie |

## Andere manieren om te installeren

- **Docker Compose met de hand**: download [`compose.yaml`](compose.yaml) en [`deploy/docker/env.example`](deploy/docker/env.example) (bewaar als `.env`), vul de geheimen in, `docker compose up -d`. Zie [Installatie](https://docs.jbogaert.be/labbeacon/nl/install/).
- **Hoge beschikbaarheid met ClusterForge**: installeer LabBeacon als app op een ClusterForge-cluster van 3 nodes. Zie [ClusterForge](https://github.com/jbogaert-labs/clusterforge).

## Documentatie

[Installatie](https://docs.jbogaert.be/labbeacon/nl/install/) ·
[Configuratie](https://docs.jbogaert.be/labbeacon/nl/configuration/) ·
[Back-up](https://docs.jbogaert.be/labbeacon/nl/backup/) ·
[Bijwerken](https://docs.jbogaert.be/labbeacon/nl/updating/) ·
[Beveiliging](https://docs.jbogaert.be/labbeacon/nl/security/)

## Beveiliging

Een kwetsbaarheid gevonden? Open er **geen** publieke issue voor. Meld ze privé zoals beschreven in [SECURITY.md](SECURITY.md).

## Steun het project

LabBeacon is gratis. Heb je er iets aan, dan kun je me [💖 sponsoren op GitHub](https://github.com/sponsors/Jonasz1996) of [☕ een koffie trakteren](https://buymeacoffee.com/jbogaertlabs). Zo blijven de updates komen.

## Over dit project

Gebouwd door een sysadmin als homelabhobby, ontwikkeld met hulp van AI (Claude) en dagelijks getest op een Proxmox-cluster met meerdere nodes.
De code is grotendeels "vibe-coded" met Claude: ik ontwerp, test en draai het, de AI schrijft de meeste code. Bekijk het zoals je elk jong project zou bekijken voor je het belangrijke gegevens toevertrouwt.

## Licentie

[GNU AGPL-3.0](LICENSE). Je mag het gebruiken, aanpassen en delen; bied je een aangepaste versie aan als dienst, dan moet je je wijzigingen ook delen.
