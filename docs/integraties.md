# Integrations

A tile with an integration shows more than up or down: figures on the tile and a mini dashboard when you open it.
Choose the kind under **✎ edit → Type**, or first create an API under **API management → + API** (with a template)
and choose that API on the tile: then address and keys are in one place and several tiles can share them.

- **Settings** go in the settings of the tile or the API (`url` is the address of the app).
- **Keys** are stored encrypted and never go to the browser, the export or the versions.
- Set the tile's check to **Tile API** ([Checks](checks.md)): then it turns red when the app does not answer or
  reports a problem itself.

---

| Kind | Name | Template in API management |
|---|---|---|
| [`proxmox`](#proxmox) | Proxmox VE | Proxmox VE |
| [`proxmoxbackupserver`](#proxmoxbackupserver) | Proxmox Backup Server | Proxmox Backup Server |
| [`adguard`](#adguard) | AdGuard Home | AdGuard Home |
| [`npm`](#npm) | Nginx Proxy Manager | Nginx Proxy Manager |
| [`portainer`](#portainer) | Portainer | Portainer |
| [`opnsense`](#opnsense) | OPNsense | OPNsense |
| [`cloudflared`](#cloudflared) | Cloudflare Tunnel | Cloudflare Tunnel |
| [`cloudflare`](#cloudflare) | Cloudflare DNS | Cloudflare DNS |
| [`homeassistant`](#homeassistant) | Home Assistant (power) | Home Assistant |
| [`zabbix`](#zabbix) | Zabbix | Zabbix |
| [`clusterforge`](#clusterforge) | ClusterForge | ClusterForge |
| [`vaultx`](#vaultx) | Vault-X | Vault-X |
| [`projectstatus`](#projectstatus) | Project status (GitHub) | Project status (GitHub) |
| [`ics`](#ics) | Calendar (ICS) | Calendar (ICS) |
| [`transmission`](#transmission) | Transmission | Transmission |
| [`authentik`](#authentik) | Authentik | Authentik |
| [`rest`](#rest) | Custom API | — |
| [`json`](#json) | Custom JSON API | — |
| [`customapi`](#customapi) | Custom API (homepage.dev) | — |

## proxmox

**Proxmox VE.** Proxmox VE: nodes, VMs, containers and storage via the API with an API token.

Settings:

- `url`: https://pve50.example.com (or https://192.0.2.50:8006)
- `node`: optional: only show this node
- `insecure`: true for a self-signed certificate

Keys:

- `username`: token ID for reading, e.g. homepage@pve!dashboard (role PVEAuditor)
- `password`: secret of that token
- `action_username`: optional, token ID for actions, snapshots, updates and the restore test, e.g. homepage-acties@pve!acties
- `action_password`: secret of the action token


## proxmoxbackupserver

**Proxmox Backup Server.** Proxmox Backup Server: storage per datastore, the last backup per VM/CT and failed tasks.

Settings:

- `url`: https://pbs.example.com (or https://192.0.2.60:8007)
- `datastore`: optional: only this datastore
- `insecure`: true for a self-signed certificate

Keys:

- `username`: token ID, e.g. homepage@pbs!dashboard (permissions: Datastore.Audit, Sys.Audit)
- `password`: secret of the token


## adguard

**AdGuard Home.** AdGuard Home: DNS queries, blocks and protection on/off.

Settings:

- `url`: https://adguard.example.com

Keys:

- `username`: user name
- `password`: password


## npm

**Nginx Proxy Manager.** Nginx Proxy Manager: proxy hosts, certificates (expiry date) and importing hosts as tiles.

Settings:

- `url`: http://192.0.2.245:81 (the admin port of NPM)
- `npm_names`: optional: other names of NPM as cloudflared uses them (e.g. npm, nginx-proxy-manager)
- `npm_ipv6`: optional: public IPv6 addresses of NPM (for AAAA records)

Keys:

- `username`: email address of the NPM user (all items visible; View on proxy, redirection and 404 hosts, access lists and certificates)
- `password`: password
- `action_username`: optional: email of a second NPM user to create and delete proxy hosts (guide)
- `action_password`: password of that user


## portainer

**Portainer.** Portainer: environments, containers and stacks; start, stop and restart containers.

Settings:

- `url`: https://portainer.example.com
- `env`: optional: ID of one environment (endpoint), otherwise all
- `insecure`: true for a self-signed certificate
- `logs`: true to fetch the container logs into the log viewer (off by default: they take a lot of disk)

Keys:

- `key`: API key (My account → Access tokens)


## opnsense

**OPNsense.** OPNsense: status of the gateways (WAN online, latency, loss) and firmware updates.

Settings:

- `url`: https://192.0.2.1 (or https://opnsense.example.com)
- `gateway`: optional: name of the WAN gateway for the tile (otherwise the first)
- `insecure`: true for a self-signed certificate

Keys:

- `key`: API key (System → Access → Users → API keys)
- `secret`: API secret


## cloudflared

**Cloudflare Tunnel.** Cloudflare: the status of your tunnels (cloudflared) via the Cloudflare API, and DNS records and tunnel rules for a new service. With a separate token (`workers_token`) it also deploys the Worker for the check from outside.

Settings:

- `account`: account ID (32 characters, on the right of the overview page of your domain in Cloudflare)
- `tunnel`: optional: name of one tunnel, otherwise all
- `zones`: optional: only these zones for Network › public (e.g. example.com), otherwise all

Keys:

- `token`: API token with Account → Cloudflare Tunnel → Read; for Network › public also Zone → Zone → Read, Zone → DNS → Read and Account → Access: Apps and Policies → Read
- `workers_token`: optional: API token with Account → Workers Scripts → Edit, for the outside check (Network → outside check). Separate from the token above; only needed to deploy the Worker.


## cloudflare

**Cloudflare DNS.** DNS records of one zone, and the rules of a tunnel that Cloudflare manages itself. Only for *New service*: with a dry run and the audit log.

Settings:

- `zone`: your domain, e.g. example.com
- `account`: optional: account ID (32 characters), only needed if your names run through a Cloudflare Tunnel

Keys:

- `token`: API token: Zone → Zone → Read and Zone → DNS → Edit for this domain, plus Account → Cloudflare Tunnel → Edit for a tunnel (guide)


## homeassistant

**Home Assistant (power).** Home Assistant: power use per node from smart plugs or energy meters.

Settings:

- `url`: http://192.0.2.30:8123
- `nodes`: {"pve50": {"power": "sensor.pve50_power", "energy": "sensor.pve50_energy"}, ...}; energy is optional
- `price`: price per kWh in euro, e.g. 0.30
- `insecure`: true for a self-signed certificate

Keys:

- `token`: long-lived access token (profile → Security, at the bottom)


## zabbix

**Zabbix.** Zabbix: hosts, availability, open problems and the main values (CPU, RAM, disk, uptime, ping).

Settings:

- `url`: https://zabbix.example.com (the web interface, without /api_jsonrpc.php)

Keys:

- `token`: API token (Users → API tokens, with a user that may read all hosts)


## clusterforge

**ClusterForge.** ClusterForge: the HA clusters of ClusterForge (status, nodes, VIP, databases, incidents, updates, CrowdSec, firewall) and the security overview (SOC), via the read-only dashboard API of ClusterForge.

Settings:

- `url`: http://<IP of ClusterForge>:8080 (directly on IP, without /api)
- `cluster`: optional: slug, name or ID of one cluster; empty = all clusters
- `soc`: true for the security overview (SOC) instead of the clusters
- `node`: optional: ID or hostname of one node (sets the managed sync itself)
- `app`: optional: one app from ClusterForge (slug, e.g. plex; sets the app sync itself)
- `sync`: on an API of type ClusterForge: false to not let it manage app tiles (on by default)
- `link`: optional: address with which you open ClusterForge in the browser (e.g. https://clusterforge.example.com); by default the address of the API
- `insecure`: true for https with a self-signed certificate

Keys:

- `token`: API token cfa_… (ClusterForge: Settings → Dashboard API (homepage) → Create token)


## vaultx

**Vault-X.** Vault-X: the password vault, notes, links and app catalogue of Vault-X, via its read API for dashboards.

Settings:

- `url`: http://<IP of Vault-X> (directly on IP: port 80 on the Debian container, 8080 with Docker; without /api)
- `link`: optional: address with which you open Vault-X in the browser (e.g. https://vaultx.example.com); by default the address of the API
- `insecure`: true for https with the self-signed certificate of Vault-X

Keys:

- `token`: API key vxk_… (Vault-X: your account → API keys for your dashboard → Create key)


## projectstatus

**Project status (GitHub).** Project status: per GitHub repository the latest release or merge, the open pull requests and the latest deployment.

Settings:

- `url`: https://api.github.com (or https://github.com/<owner>; GitHub Enterprise: https://<server>/api/v3)
- `repos`: repos as owner/name, separated by commas (e.g. acme/homepage, acme/vaultx)
- `owner`: optional, without repos: the most recently updated repos of this user or organisation (at most 20)
- `workflow`: optional: only this workflow counts as a deployment (e.g. deploy.yml); by default GitHub's deployments, otherwise the last Actions run on the default branch
- `refresh`: how often to ask GitHub again, in minutes (10 by default)
- `alert_failed`: true (default): the check turns red if the last deployment failed

Keys:

- `token`: read-only token from GitHub (fine-grained github_pat_… with only read permissions, or ghp_…)


## ics

**Calendar (ICS).** Calendar from an ICS feed (iCalendar), such as Nextcloud, Google Calendar or your own calendar app.

Settings:

- `url`: https://agenda.example.com/ics (also webcal:// or with ?token=... in the url)
- `days`: how many days ahead (14 by default)
- `refresh`: how often to fetch the feed again, in minutes (15 by default)
- `tz`: time zone for appointments without a time zone (Europe/Brussels by default)
- `insecure`: true for a self-signed certificate
- `name`: optional: name of the first feed, if there is more than one (default: calendar)
- `feeds`: optional: extra feeds, one per line or as a list, each as name = url (e.g. Sonarr = https://sonarr.../Sonarr.ics?apikey=...)

Keys:

- `token`: optional: Bearer token
- `username`: optional: basic auth
- `password`: optional: basic auth


## transmission

**Transmission.** Transmission: speed, active torrents and the list, via the RPC of Transmission.

Settings:

- `url`: http://192.0.2.50:9091
- `rpc_path`: /transmission/rpc (only if you changed it)

Keys:

- `username`: user (only with rpc-authentication-required)
- `password`: password


## authentik

**Authentik.** Authentik: the login for your apps (SSO), via its API v3 with an API token. What the tile and the mini
dashboard show (logins, outposts, certificates, applications, tasks, administrators) and which permissions the token
needs for that: [Authentik](https://github.com/jbogaert-labs/labbeacon/blob/main/docs/authentik.md#welke-rechten-het-token-nodig-heeft)
(in Dutch).

Settings:

- `url`: https://auth.example.com (the address of Authentik, without /api; or directly http://<IP>:9000)
- `insecure`: true for https with a self-signed certificate (e.g. https://<IP>:9443)
- `failed_err`: red from this many failed logins in 24 hours (default 25; a possible attack)
- `token_identifier`: the Identifier of the API token in Authentik (for token expiry; empty = the only API token this account sees)

Keys:

- `token`: API token (Authentik: Directory → Tokens and App passwords → Create, type API Token)


## rest

**Custom API.** Custom API (REST) from API management: address, authentication and keys on the API, the rest are your own calls.

Settings:

- `auth`: {"type": "header", "name": "X-Api-Key"} (none, bearer, header, query or basic)
- `headers`: {"Accept": "application/json"} (not secret)

Keys:

- `token`: API key or token
- `username`: for basic
- `password`: for basic


## json

**Custom JSON API.** Custom JSON API: choose which fields appear on the tile.

Settings:

- `url`: https://api.example.com/status
- `fields`: [{"label": "temp", "path": "sensors.0.value", "suffix": " °C"}] (format: number, percent, bytes)
- `headers`: {"Accept": "application/json"} (not secret)

Keys:

- `token`: optional: Bearer token
- `username`: optional: basic auth
- `password`: optional: basic auth


## customapi

**Custom API (homepage.dev).** Custom JSON API: choose which fields appear on the tile.

Settings:

- `url`: https://api.example.com/status
- `fields`: [{"label": "temp", "path": "sensors.0.value", "suffix": " °C"}] (format: number, percent, bytes)
- `headers`: {"Accept": "application/json"} (not secret)

Keys:

- `token`: optional: Bearer token
- `username`: optional: basic auth
- `password`: optional: basic auth
