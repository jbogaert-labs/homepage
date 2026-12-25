# Installation

Two ways: Docker Compose on any host, or the installer for an empty Debian container or VM. Both end with a **setup
code** for the first account (user name, password and two-factor authentication).

## One line (Docker)

Linux, as a user with sudo or as root. Installs Docker with get.docker.com first if it is missing (it asks; set
`NONINTERACTIVE=1` to skip the question):

```bash
curl -fsSL https://docs.jbogaert.be/labbeacon/install.sh | bash
```

On a minimal Debian: `apt install curl` first; as root, leave out sudo.

Windows 10/11 with Docker Desktop (PowerShell; offers `winget install -e --id Docker.DockerDesktop` if it is missing):

```powershell
irm https://docs.jbogaert.be/labbeacon/install.ps1 | iex
```

The installer (v2):

1. shows this machine next to the minimum and recommended requirements (CPU, memory, disk) and stops below the
   minimum (`HOMEPAGE_SKIP_CHECKS=1` to continue anyway);
2. offers to install Docker with get.docker.com when it is missing, and checks Docker Compose v2;
3. on a new install checks that the ports of the web interface (8080) and syslog (514, udp and tcp) are free, and
   lets you choose others when they are not;
4. asks the default language of the installation (English or Dutch; everyone can still choose their own);
5. offers **HTTPS with a self-signed certificate** made with openssl (the browser warns once);
6. puts `compose.yaml` and a `.env` with random secrets (only readable by root) in `/opt/homepage`, pulls the images
   and starts them;
7. prints the address and the **setup code**. An account that cannot sign in (forgotten password, lost phone):
   run the command again with `bash -s -- --reset-admin` for a temporary password with 2FA off.

**Run the same command again to update**: an existing `.env` is never overwritten. Options go after `bash -s --`:

```bash
curl -fsSL https://docs.jbogaert.be/labbeacon/install.sh | bash -s -- --https
```

| Option | Meaning |
|---|---|
| `--https` | set up HTTPS (also on an existing install), without asking |
| `--no-https` | no HTTPS and no question |
| `--renew-cert` | a new self-signed certificate (e.g. after a new IP address) |
| `--reset-admin` | only restore an account that cannot sign in |
| `--yes` | take every default (same as `NONINTERACTIVE=1`) |

Environment variables, set before `bash`:

| Variable | Default | Meaning |
|---|---|---|
| `HOMEPAGE_DIR` | `/opt/homepage` | where the files go |
| `HTTP_PORT` | `8080` | port of the web interface (new install) |
| `HTTPS_PORT` | `8443` | port of https, when HTTPS is set up |
| `SYSLOG_PORT` | `514` | port of the syslog receiver, udp and tcp (new install) |
| `HOMEPAGE_TAAL` | ask, else `en` | default language, `en` or `nl` (new install) |
| `HOMEPAGE_HTTPS` | ask | `1`: set up HTTPS; `0`: don't |
| `HOMEPAGE_TLS_NAMES` | | extra names or IPs in the certificate, comma separated |
| `NONINTERACTIVE` | | `1`: no questions (installs Docker, takes the next free port) |

With HTTPS the certificate is in `/opt/homepage/tls` (replace `homepage.crt` and `homepage.key` with your own and the
installer keeps them) and `compose.override.yaml` publishes port 443 of the `web` container. Behind Nginx Proxy
Manager you don't need it: let NPM do TLS and set `HOMEPAGE_NPM_IP` in `.env`.

### Requirements

Measured with 150 tiles: the API uses about 150 MB RAM, the worker 110 MB and the syslog receiver 60 MB. The database
comes on top: with Docker about 400 to 500 MB (it is tuned for 1 GB, `DB_MEMORY` in `.env`), on Debian from 50 MB
with a small history. Disk: about 1.8 GB after installing, plus the history (90 days of checks and 30 days of logs of
15 machines took 1.2 GB after compression).

Docker installations made before this setting tuned the database to the memory of the whole host. To limit one:
`docker compose exec db timescaledb-tune --memory=1GB --cpus=2 --max-conns=100 --yes --quiet`, then
`docker compose restart db`.

**Without optional components** (tiles, checks, alerts, a few integrations; plugins off):

| | Minimum | Recommended |
|---|---|---|
| CPU | 1 core, amd64 or arm64 | 2 cores |
| RAM | 1 GB | 2 GB |
| Free disk | 5 GB | 10 GB |
| Software | Linux with Docker Engine and Compose v2, or Windows 10/11 with Docker Desktop (WSL 2) | Current Docker version |

**With everything** (all plugins, central syslog from many machines, SSH terminals, months of check and metric
history):

| | Minimum | Recommended |
|---|---|---|
| CPU | 2 cores | 4 cores |
| RAM | 2 GB | 4 GB |
| Free disk | 10 GB | 20 GB |

By hand: download `compose.yaml` and `deploy/docker/env.example` (as `.env`) from the repository, set
`POSTGRES_PASSWORD`, then `docker compose up -d`. The setup code is in `docker compose logs api`.

The stack: TimescaleDB (PostgreSQL 17), `api`, `worker` (checks, alerts, scheduled jobs), `syslog` (port 514 udp/tcp)
and `web` (nginx, port 8080). Data lives in the volumes `db`, `config` and `backups`.

### Uninstall

First remove the containers, the volumes with all data and the images, and only then the directory. **All data is
gone after this** (tiles, history, accounts, backups in the `backups` volume): download a backup first if you want
to keep anything.

```bash
cd /opt/homepage && docker compose down -v --rmi all
cd / && rm -rf /opt/homepage
```

Without root, put `sudo` before both `docker` and `rm`.

### "outside" in the title bar

Docker does not always pass on who the visitor is: under Docker Desktop (Windows) for every device, and on Linux for a
browser on the Docker host itself. LabBeacon then treats the visit as *outside*: viewing and editing tiles works, but the
terminal, updates, actions and downloads are off. Turn them on for one hour with your 2FA code when you need them. On
Linux, open the dashboard from another device on your network and this does not apply. See [Security](security.md).

## Debian container or VM

Requirements: an empty Debian 12 or 13, for example a Proxmox LXC (unprivileged, `nesting=1`), 2 cores, 5 GB disk, and
2 GB RAM free during the first installation (it builds the app; afterwards about 400 MB with the database). As root:

```bash
apt update && apt install -y curl && bash <(curl -fsSL https://raw.githubusercontent.com/jbogaert-labs/labbeacon/main/deploy/bootstrap.sh)
```

The installer sets up PostgreSQL with TimescaleDB, nginx, the app (in `/opt/homepage`, settings in `/etc/homepage`)
and the nightly backup. It asks which channel you want: `stabiel` (the latest release, recommended) or `nieuwste`
(the newest build). Run the same command again to update.

Useful options: `NPM_IP=<ip>` (the address of your reverse proxy), `CHANNEL=stable` or `CHANNEL=latest` (the Dutch `KANAAL=stabiel|nieuwste` works too).

## Behind a reverse proxy

Put the dashboard behind your reverse proxy (for example Nginx Proxy Manager) with websockets on, and open it by its
name. Tell the dashboard the proxy's address (`NPM_IP` for the Debian installer, `HOMEPAGE_NPM_IP` in `.env` for
Docker): then only the proxy and your LAN can reach it directly, and it knows which requests come from outside.
From outside, the terminal, updates, actions and downloads stay closed without a full login.

- **Security headers only in the dashboard.** The dashboard's own nginx sets `Content-Security-Policy`,
  `X-Frame-Options`, `Referrer-Policy`, `Permissions-Policy`, `Cross-Origin-Opener-Policy` and
  `X-Content-Type-Options`. Don't add them again on the proxy host (in NPM: no `add_header` for these under
  *Advanced*): two values give the browser `DENY, SAMEORIGIN` or two CSPs. HSTS is the exception: the dashboard does
  not send it, so switch it on in the proxy (see [Security](security.md)). To hide NPM's own
  `Server: openresty`, put `more_clear_headers Server;` under *Advanced*.
- **Sign-in with Authentik.** Fill *Base URL* in *Security → Authentik* with the address you open
  (`https://homepage.example.com`), or set `HOMEPAGE_PUBLIC_URL`; then the redirect URI is always https.
- **Your own `location /` in NPM.** A custom `location /` under *Advanced* replaces NPM's own proxy headers. Add
  `proxy_set_header X-Real-IP $remote_addr; proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
  proxy_set_header X-Forwarded-Proto $scheme;` to it, or every session shows NPM's address (*Attention* warns).
- **A proxy on several nodes** (an NPM pair or cluster that fails over): list every node in `HOMEPAGE_NPM_IP`,
  separated by commas, as addresses or networks (`192.0.2.5,192.0.2.6` or `192.0.2.5,192.0.2.8/30`). Only a sender
  in that list may pass on the visitor's address, so after a failover the dashboard still sees the real visitor.
  A single address keeps working as before; an empty value trusts no proxy. A part that is not a valid address or
  network (or is wider than /16, or /64 for IPv6) is skipped with a warning in the installer, the container log and
  *Attention*; it never widens access.
- **Several proxies** (a load balancer, a second NPM): list them in `HOMEPAGE_TRUSTED_PROXIES`
  (comma-separated IPs or networks) so sessions and the audit log show the visitor's address, not the proxy's.

## First steps

1. Open the address, enter the setup code, choose a user name and password and scan the QR code with an
   authenticator app.
2. Add services: *Manage → Edit dashboard → import* (homepage.dev `services.yaml`, Dashy, Homer, Homarr, Glance, Uptime Kuma), or
   the **+** in edit mode.
3. Optional: try the [demo data](faq.md#can-i-try-it-with-demo-data) first.
