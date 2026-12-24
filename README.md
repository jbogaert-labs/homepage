<p align="center">
  <img src="docs/assets/logo.svg" alt="LabBeacon" width="96">
</p>

<h1 align="center">LabBeacon</h1>

<p align="center">
  <b>LabBeacon: a dashboard for your homelab.</b> Live status tiles for all your services, plus health, capacity, updates and security at a glance.<br>
  English · <a href="README.nl.md">Nederlands</a>
</p>

<p align="center">
  <a href="https://github.com/jbogaert-labs/labbeacon/releases"><img src="https://img.shields.io/github/v/release/jbogaert-labs/labbeacon?include_prereleases" alt="Release"></a>
  <a href="LICENSE"><img src="https://img.shields.io/github/license/jbogaert-labs/labbeacon" alt="License"></a>
  <!-- Activated after the security test round:
  <a href="https://scorecard.dev/viewer/?uri=github.com/jbogaert-labs/labbeacon"><img src="https://api.scorecard.dev/projects/github.com/jbogaert-labs/labbeacon/badge" alt="OpenSSF Scorecard"></a>
  <a href="https://github.com/jbogaert-labs/labbeacon/actions/workflows/codeql.yml"><img src="https://github.com/jbogaert-labs/labbeacon/actions/workflows/codeql.yml/badge.svg" alt="CodeQL"></a>
  <a href="https://www.bestpractices.dev/projects/PROJECT_ID"><img src="https://www.bestpractices.dev/projects/PROJECT_ID/badge" alt="OpenSSF Best Practices"></a>
  -->
</p>

<p align="center">
  <a href="https://docs.jbogaert.be/labbeacon/"><b>📖 Documentation</b></a> ·
  <a href="https://github.com/jbogaert-labs/labbeacon/issues">💬 Questions &amp; ideas</a> ·
  <a href="https://github.com/sponsors/Jonasz1996">💖 Sponsor</a> ·
  <a href="https://buymeacoffee.com/jbogaertlabs">☕ Buy me a coffee</a>
</p>

<p align="center">
  <img src="docs/assets/screenshots/demo.gif" alt="LabBeacon dashboard" width="900">
</p>

<details>
<summary>More screenshots</summary>

| | |
|---|---|
| ![Dashboard](docs/assets/screenshots/dashboard.png) | |
| ![Needs attention](docs/assets/screenshots/attention.png) | ![Disk health](docs/assets/screenshots/disk-health.png) |
| ![Timeline](docs/assets/screenshots/timeline.png) | ![CVE radar](docs/assets/screenshots/cve-radar.png) |

</details>

> [!NOTE]
> **Not [gethomepage/homepage](https://github.com/gethomepage/homepage).** This is a separate project written from scratch, not a fork of homepage.dev. Only this repository is still called homepage. It shares the idea of a start page, adds monitoring, alerts and server tools, and can import your homepage.dev `services.yaml` and `bookmarks.yaml`.

> [!WARNING]
> **Early stage.** LabBeacon is my own start page every day, but it is young software. Some integrations and plugins are **experimental**. Expect breaking changes before v1.0.

## Key features

- **Live tiles** for your services and servers, with status, version and key numbers from their APIs.
- **Needs attention**: one list of what is down, outdated or almost full.
- **Health and capacity**: disk health (SMART), storage and resource trends.
- **Timeline** of updates, incidents and changes, and a **CVE radar** for the software you run.
- **Web terminal** and cron overview for your hosts (optional, admin only).
- **Plugins and branding**: themes, your own logo, extra integrations.
- **Installable web app** with push notifications. Local login with MFA, SSO (OIDC) as an optional extra.
- English and Dutch interface, built-in **About & updates**.

## Quick start

**Linux** (Debian, Ubuntu, Proxmox LXC, … with or without Docker installed):
```bash
curl -fsSL https://docs.jbogaert.be/labbeacon/install.sh | bash
```
On a minimal Debian: `apt install curl` first; as root, leave out sudo.

**Windows** (PowerShell, Docker Desktop):
```powershell
irm https://docs.jbogaert.be/labbeacon/install.ps1 | iex
```

The script checks your system, offers to install Docker, creates a `.env` with random secrets and starts LabBeacon.
Running the same command again updates it; your `.env` is never overwritten.
Then open the URL it prints and create the first admin account with the setup code it shows.

## Requirements

| | Minimum | Recommended |
|---|---|---|
| CPU | 1 core (amd64 or arm64) | 2 cores |
| RAM | 1 GB | 2 GB |
| Disk | 5 GB | 10 GB |
| Software | Docker Engine with Compose v2 | Current Docker version |

## Other ways to install

- **Docker Compose by hand**: download [`compose.yaml`](compose.yaml) and [`deploy/docker/env.example`](deploy/docker/env.example) (save it as `.env`), fill in the secrets, `docker compose up -d`. See [Installation](https://docs.jbogaert.be/labbeacon/install/).
- **High availability with ClusterForge**: install LabBeacon as an app on a 3-node ClusterForge cluster. See [ClusterForge](https://github.com/jbogaert-labs/clusterforge).

## Documentation

[Installation](https://docs.jbogaert.be/labbeacon/install/) ·
[Configuration](https://docs.jbogaert.be/labbeacon/configuration/) ·
[Backup](https://docs.jbogaert.be/labbeacon/backup/) ·
[Updating](https://docs.jbogaert.be/labbeacon/updating/) ·
[Security](https://docs.jbogaert.be/labbeacon/security/)

## Security

Found a vulnerability? Please **do not** open a public issue. Report it privately as described in [SECURITY.md](SECURITY.md).

## Support the project

LabBeacon is free. If it helps you, you can [💖 sponsor me on GitHub](https://github.com/sponsors/Jonasz1996) or [☕ buy me a coffee](https://buymeacoffee.com/jbogaertlabs). It keeps the updates coming.

## About this project

Built by a sysadmin as a homelab hobby, developed with the help of AI (Claude) and tested daily on a multi-node Proxmox cluster.
The code is largely "vibe-coded" with Claude: I design, test and run it, the AI writes most of the code. Review it like you would any young project before trusting it with important data.

## License

[GNU AGPL-3.0](LICENSE). You may use, change and share it; if you offer a modified version as a service, you must share your changes too.
