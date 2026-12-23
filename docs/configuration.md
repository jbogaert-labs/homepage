# Configuration

Almost everything is set in the browser: tiles, checks, integrations, alerts, users, appearance and language. Settings
are stored in the database, so they are part of the [backup](backup.md).

## Language

*Settings → Appearance → Language*: your own language, and (for an administrator) the default language of the
installation, which the login screen uses too. A new installation starts in English (`HOMEPAGE_TAAL`).

## Settings in a file

A few settings are read at start-up from the environment: `/etc/homepage/homepage.env` on Debian, `.env` (passed on
in `compose.yaml`) for Docker. Restart the services after a change (`systemctl restart homepage-api
homepage-worker homepage-syslog`, or `docker compose up -d`).

| Variable | Default | Meaning |
|---|---|---|
| `HOMEPAGE_TAAL` | `en` | default language of the installation |
| `HOMEPAGE_TIMEZONE` | `Europe/Brussels` (Docker: `TZ` from `.env`, else `UTC`) | time zone for schedules and reports |
| `HOMEPAGE_NPM_IP` | (empty) | Address of your reverse proxy, or a comma-separated list of addresses and networks (a proxy on several nodes) |
| `HOMEPAGE_TRUSTED_PROXIES` | (empty) | more proxies whose `X-Forwarded-For` counts (IPs or networks, comma-separated) |
| `HOMEPAGE_ALLEEN_VIA_PROXY` | `0` | `1`: the API answers directly only on `/api/healthz`, `/api/ping`, push and webhooks; everything else only via the proxies above (for an API that listens on the network itself, e.g. ClusterForge; the Debian installer's nginx already does this) |
| `HOMEPAGE_SECURITY_CONTACT` | (empty) | `Contact` in `/.well-known/security.txt` (`mailto:` or `https://`); empty = the repository's private advisory form |
| `HOMEPAGE_PUBLIC_URL` | (empty) | the address you open the dashboard on (for the Authentik redirect URI, and for terminals and live views behind a proxy on another port) |
| `HOMEPAGE_LAN_OPEN` | `0` | `1`: the whole LAN may open the dashboard directly |
| `HOMEPAGE_LAN_NETS` | (empty) | extra networks that count as LAN |
| `HOMEPAGE_COOKIE_SECURE` | `auto` | secure cookies: `auto`, `true` or `false` |
| `HOMEPAGE_SESSION_DAYS` | `14` | how long a login lasts |
| `HOMEPAGE_REAUTH_MINUTES` | `15` | how long a 2FA confirmation counts for sensitive actions |
| `HOMEPAGE_SYSLOG_ALLOW` | private ranges | who may send syslog |
| `HOMEPAGE_SYSLOG_KEEP_DAYS` | `30` | how long log lines are kept without TimescaleDB; with TimescaleDB (the Docker image) its own policy of 30 days applies |
| `HOMEPAGE_PUBLIC_IP_CHECK` | `true` | look up the public IP (`false` = never) |
| `HOMEPAGE_EXPERIMENTAL_PLUGINS` | `0` | `1`: the experimental plugins (external feeds and lookups) are on by default, see [Outgoing connections](#outgoing-connections) |
| `HOMEPAGE_RELEASE_REPO` | the code's origin (Docker: the repository the image was built from) | where *About & updates* looks for releases |
| `HOMEPAGE_DOCS_URL` | this site | documentation link in *About & updates* |
| `HOMEPAGE_KOFFIE_URL` | the project's page | "Buy me a coffee" button in *About & updates* (empty = no button) |
| `HOMEPAGE_SPONSOR_URL` | the project's page | "Sponsor on GitHub" button in *About & updates* (empty = no button) |
| `HOMEPAGE_DB_POOL_API` / `_WORKER` / `_SYSLOG` | `20` / `40` / `5` | database connections per service |

## Secrets

API keys and passwords of integrations are encrypted in the database with `secret.key` (in `/etc/homepage`, or the
`config` volume for Docker). Without that file they cannot be read: keep a copy outside the dashboard, see
[Backup](backup.md).

## Outgoing connections

There is no telemetry: nothing is sent to the developer. Apart from the services you add as tiles or integrations,
the dashboard connects to the addresses below. If you watch your DNS log (Pi-hole, AdGuard, OPNsense), this is what you
will see.

**On a new installation, without any setup**

| Address | Why | When | How to switch it off |
|---|---|---|---|
| `1.1.1.1` (`/cdn-cgi/trace`), `api.ipify.org` as fallback | your public IP, for *Network* and a notification when it changes | every 5 minutes | `HOMEPAGE_PUBLIC_IP_CHECK=false` |
| `api.github.com` | new releases in *Manage → About & updates* | when you open that window | plugin *About & updates* (*Settings → Branding*) |
| `cdn.jsdelivr.net` (from your browser) | tile icons (dashboard-icons, selfh.st, Material Design, Simple Icons) | when a tile with such an icon is shown | use your own icon URL on the tile |

**Only when you turn on an experimental plugin** (*Settings → Branding*; off on a new installation)

| Plugin | Addresses | When |
|---|---|---|
| WAN exposure | `internetdb.shodan.io` (with your public IP) | once a day |
| CVE radar | `www.cisa.gov` (KEV catalog), `api.first.org` (EPSS) | twice a day |
| Threat feeds | `www.spamhaus.org`, `check.torproject.org`, `threatfox.abuse.ch`, `urlhaus-api.abuse.ch`, `feodotracker.abuse.ch` | every 6 hours per feed |
| Certificates and domain | `crt.sh`, the RDAP server of your domain's registry | every 6 hours |
| API keys and usage | `api.github.com`, `auth.docker.io` and `registry-1.docker.io` (rate limits), plus the services you entered a key for | every 30 minutes, each with its own cache |
| IP reputation | `cti.api.crowdsec.net`, `api.abuseipdb.com`, `api.greynoise.io` | only when you look up an IP, with your own keys |
| Search | the search engine you choose (DuckDuckGo, Brave, Bing, Mojeek, SearXNG, Google) | only when you search |
| Cloud apps | `api.cloudflare.com`, `api.brevo.com`, CrowdSec | only for the sources you set up |

`HOMEPAGE_EXPERIMENTAL_PLUGINS=1` turns these plugins on by default (as in 0.12 and earlier). An installation that already had
an account keeps them on after the update.

**Only after you set something up**: weather (`api.open-meteo.com`, `geocoding-api.open-meteo.com` for a place name),
a calendar (your ICS address), notifications (your ntfy server; for web push the push service of your browser, e.g.
`fcm.googleapis.com` or `updates.push.services.mozilla.com`), domain expiry under *Health → Domains* (RDAP), the
public DNS check of *Exposure* (`1.1.1.1` DNS over HTTPS) and *About & updates* → update (your Git origin).
