# Updating

Versions follow [semantic versioning](https://semver.org). What changed is in the
[changelog](https://github.com/jbogaert-labs/labbeacon/blob/main/CHANGELOG.md) and in the release notes, which the
dashboard also shows under *Manage → About & updates*.

## One click (Debian installation)

*Manage → About & updates → Update to vX.Y.Z*. The update:

1. backs up `/etc/homepage` and the database;
2. fetches the release from the repository the code came from and installs it;
3. waits up to three minutes for the health check (`/api/healthz`);
4. if the new version is not healthy, puts the previous version, its database and the configuration back by itself.

The button appears after the first update with the installer (`KANAAL=stabiel bash /opt/homepage/deploy/bootstrap.sh`),
which installs the update service.

## Command line (Debian installation)

Run the install command again, or `bash /opt/homepage/deploy/bootstrap.sh`. `homepage-terugzetten` goes back to the
previous version with the database from just before that update.

## Docker

Run the installer again on the Docker host. It refreshes `compose.yaml` and the images, and keeps your `.env` (the
previous file stays next to it as `compose.yaml.previous`):

```bash
curl -fsSL https://docs.jbogaert.be/labbeacon/install.sh | bash
```

On Windows, in PowerShell: `irm https://docs.jbogaert.be/labbeacon/install.ps1 | iex`. Did you install in another folder, set `HOMEPAGE_DIR` first.

Only `docker compose pull && docker compose up -d` in the folder with `compose.yaml` also works, but keeps your old
`compose.yaml`. New settings in that file are then missing. One of them is the fixed node name: without it, *Attention*
reports after every update that not every node runs the same version. If you maintain `compose.yaml` yourself, compare
it with the one of the new release.

The database migrates at start-up. To stay on a version, set `HOMEPAGE_VERSION=v0.10.1` in `.env` (with or without the `v`). The dashboard shows
this command instead of the button.

When an update changes the database, the `api` container first makes a dump: `voor-update-*.dump` in the `backups`
volume. If that fails, for example because the disk is full, the container stops with the reason in
`docker compose logs api` and the database stays as it was, so the previous version still starts. To update without
that dump: `HOMEPAGE_SKIP_UPDATE_BACKUP=1` in `.env`. Restoring: see [Backup](backup.md).

## Managed by ClusterForge

When the dashboard runs as a ClusterForge cluster, do **not** update from the dashboard or with the installer. In
ClusterForge: the LabBeacon cluster → **Specification** → **Change…** → **LabBeacon version** (a tag such as `v0.9.0`)
→ **Apply**. Afterwards restart `cf-homepage-api cf-homepage-worker` on each node. *About & updates* shows these
steps with the newest tag filled in.
