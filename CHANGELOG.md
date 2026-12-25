# Changelog

All notable changes to this project are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and versions follow
[Semantic Versioning](https://semver.org/spec/v2.0.0.html):

- **MAJOR** for changes that need manual action or break compatibility (configuration, API),
- **MINOR** for new features and plugins,
- **PATCH** for fixes.

Each release is published by hand in the GitHub web interface with `docs/releases/vX.Y.Z.md` (or else its section in
this file) as notes; `.github/workflows/release.yml` checks them when the release is published. The dashboard shows them under
*Manage → About & updates*. A detailed per-feature history is shown in the app under *What's new*, in English and Dutch.

## [Unreleased]

## [0.13.1] - 2026-12-25

Upgrade notes: nothing to configure and no migrations.

### Changed
- The repository is now `jbogaert-labs/labbeacon` and the documentation is at https://docs.jbogaert.be/labbeacon/. The
  README, the documentation, both installers, `bootstrap.sh` and the emergency plan use the new addresses. The old ones
  forward, so an existing installation keeps updating without changes. Image names, paths on the server, service names
  and environment variables stay the same.
- `install.ps1` takes both the owner and the repository name from `HOMEPAGE_REPO`, like `install.sh`.

## [0.13.0] - 2026-12-24

Upgrade notes: migration 0044 keeps the experimental plugins switched on for an installation that already has an
account; 0045 adds six indexes. Nothing to configure. Docker: the database is now tuned for 1 GB at its first start;
for an existing installation see *Installation → Requirements*. Forward auth with a name header other than
`X-authentik-username`: choose *new secret* under ⚿ → authentik → forward auth via NPM and replace the dashboard's
snippet in NPM (proxy host → Advanced) with the new one. Until then forward auth signs nobody in (*Attention* shows
it); signing in with your password and 2FA keeps working.

### Added
- Light mode: every user chooses dark, light or the system setting (Settings → Mode, or ◐ for read-only
  accounts). Without a choice the dashboard stays dark. All windows meet 4.5:1 text contrast in both modes.
- Branding: a custom accent colour also colours the buttons, with near-black or white text chosen by WCAG luminance;
  links and borders are adjusted per mode to keep 4.5:1. The selection colour is 22 % accent mixed with the card.
- Branding: the background can be switched off without losing the image; with a background the content sits on a
  90 % panel with 12 px blur and the top bar is 82 % opaque.

### Changed
- Web server: faster loading (better compression, no English texts for complete languages, reused TLS sessions), TLS
  1.2 only with forward secrecy, and API answers are not stored by caches.
- Logo uploads accept PNG, JPEG and WebP up to 1 MB, backgrounds up to 5 MB (was 0.5 MB and 3.9 MB); GIF and
  AVIF are converted in the browser first. nginx accepts request bodies up to 6 MB (was 4 MB).
- `HOMEPAGE_NPM_IP` takes a comma-separated list of addresses and networks everywhere it is used (the nginx of the
  app and of the Docker web image, both installers, the app itself and the docs), for a reverse proxy on several
  nodes that fail over. Only a sender in the list may pass on the visitor's address. A single address works as
  before and an empty value still trusts no proxy. A part that is not a valid address or network, or is wider than
  /16 (/64 for IPv6), is skipped with a warning and shown under *Attention*; it never widens access.
- README: the *Questions & ideas* link goes to this repository's issues.
- Docs: the guides *Checks*, *Integrations*, *Notifications* and *Status page* are now in English as well, on the
  docs site under *Guides*. The notifications guide no longer contradicts itself about what goes to ntfy.
- First start: the welcome card starts with *Add a tile* (a page and group are made for you) and an import, then shows
  the command that loads demo data. Connecting ClusterForge comes first only on an installation that ClusterForge
  manages or that already has a ClusterForge API; otherwise it is the last step.
- Without ClusterForge, screens that assume it are hidden or neutral: *API keys and usage* opens on *Details* and
  hides *Per app* and the Brevo, TMDB, Anthropic and OpenSubtitles settings (they stay once one of them is set), and
  the ntfy window no longer says that ClusterForge reports outages. *Appearance* no longer names another app.
- *Settings checklist*: only notifications on your phone, a copy of `secret.key`, an off-site backup, the lock and 2FA
  count as missing. Every other row is optional and has *I don't have this*, which moves it to the bottom and stops
  counting it. On phones the buttons sit below the explanation.
- *Capacity* and *Restore test* appear in the menu once there is a Proxmox (or PBS) tile; before that they are empty.
  Ctrl+K still finds them.
- `homepage-beheer` also takes English command names: `users`, `recover`, `password` and `factory-reset` (with
  `--hours` and `--yes`). The Debian installer takes `CHANNEL=stable|latest` next to `KANAAL=stabiel|nieuwste`.
- Example addresses in the app use the documentation range `192.0.2.x`; the ntfy guide no longer lists internal
  addresses.
- An API tile that gets HTTP 403 shows the reason the API gives instead of always "the token has too few
  permissions". For `proxy_required` (an app that only accepts requests through its own reverse proxy, such as
  LookForge) it says to add the dashboard's IP to that app's `TRUSTED_PROXIES` or to use the address via the proxy.
- First-account page: a language choice, and the path of the setup code for this kind of installation. The 2FA step
  explains how to get back in without your phone (`homepage-beheer 2fa-reset` as root).
- Leftovers of the old names: the ClusterForge field is called *LabBeacon version* (*Versie van LabBeacon*), the CrowdSec
  setting names LabSentry, installer messages say LabBeacon, and a window title on a bare IP address reads
  `root@labbeacon`. README screenshots and the demo animation are new.
- Pull requests run the shared repository checks (language and links) from `jbogaert-labs/.github`.
- **New name: LabBeacon** ("LabBeacon: a dashboard for your homelab"). Only the display name changes: the interface,
  the browser tab and installed web app, the authenticator app entry for new 2FA pairings, installer output, README
  and docs. The repository, images, containers, paths, `HOMEPAGE_*` settings, services, API and existing 2FA codes
  stay the same, and a title you set yourself under *Branding* is kept. Other apps are shown with their new names:
  HomeCloud-X (was media), LabSentry (was AI-verslag), LookForge (was cssthema) and Vault-X.
- The nine experimental plugins (WAN exposure, CVE radar, threat feeds, certificates and domain, active bans, API keys
  and usage, IP reputation, search, cloud apps) are off on a new installation, so a fresh install no longer contacts
  Shodan, CISA, FIRST, Spamhaus, Tor, abuse.ch, crt.sh or Docker Hub on its own. Turn them on under *Settings →
  Branding*, or set `HOMEPAGE_EXPERIMENTAL_PLUGINS=1`.
- Docs: *Configuration → Outgoing connections* lists every address the dashboard contacts, why, how often and how to
  switch it off.
- README: new screenshots from the English demo with tile icons, and the demo animation at the top. The demo script
  (`e2e/demo/run.sh`) now runs the worker too and can load icons from GitHub (`ICONS_VIA_GITHUB=1`).
- README and FAQ: this project is not gethomepage/homepage (homepage.dev), and how to import from it.
- Logs: a search word over 7 or 30 days runs on Enter instead of on every typing pause, searches back one day at a
  time and shows what it found after a few seconds ("searched back to …", *search further back*). The chart follows
  once the whole period has been searched. Before, a search over 30 days often ended in "Searching took too long".
- Search bar (Ctrl+K): tiles, windows and the rest come first; log lines follow in a second request, and an older
  request is cancelled when you keep typing.
- The moving background stops after 30 seconds without mouse or keyboard, or when the window loses focus, and starts
  again on the first movement. The widget row no longer refreshes while the tab is hidden.
- Docker: the database is tuned for 1 GB of memory, 2 CPUs and 100 connections at its first start (`DB_MEMORY`,
  `DB_CPUS`, `DB_MAX_CONNECTIONS` in `.env`) instead of a quarter of the host's memory. Measured with 150 tiles and
  19.5 million checks: the dashboard is just as fast, the database uses 0.4-0.5 GB instead of 1.2 GB.
- Requirements: measured memory per component in the docs; the minimum is now 1 GB RAM (recommended 2 GB), also in
  the installers. The README asks for Docker Engine with Compose v2, as the installer checks.
- Six foreign keys without an index got one (migration 0045).
- The CSV export of a tile is sent in blocks of 1,000 rows: 30 days took about 10 seconds.
- A new tile with an http(s) address is monitored by default: an HTTP(S) check on its URL every 60 seconds, with a
  *Monitor this address* box right under the URL to switch it off. Existing tiles are not changed.
- The dashboard search box has a shorter placeholder that fits; the full hint is in its tooltip.
- A long tile name may use two lines instead of being cut off ("Nginx Proxy Ma…").
- *About & updates* explains a failed update check in a plain sentence (certificate, timeout, unreachable, rate
  limit); the raw error is under *Technical details*.
- `/status` without a public status page now says how to turn it on and links to the dashboard.
- The 2FA step of the first account no longer claims the dashboard can be reached from outside.
- Log rules: a pattern that repeats a choice with overlapping parts, such as `(a|aa)+`, is refused when you save it, like
  nested repetition already was. An existing rule with such a pattern is skipped, and the log says so.
- Pinning the dashboard's SSH key: the rest of `authorized_keys` now stays exactly as it was, byte for byte. The file is
  read back after writing, and the old one is restored if it differs. A file with control characters (Windows line
  endings, for example) is left alone, with a message.
- Docker installer: the minimum free disk is 5 GB (recommended 10 GB), the same in the installers, README and docs.
  An update no longer asks to restore an account; use `bash -s -- --reset-admin` for that.
- Install docs and README: a line for minimal Debian (`apt install curl` first; as root, leave out sudo) and a new
  *Uninstall* section (`docker compose down -v --rmi all` before removing the directory, with a warning that all
  data is gone).
- API keys and usage: "quota shared with …" for CrowdSec CTI is off by default; switch it on in the settings tab when
  you use the same key elsewhere.
- SECURITY.md says that no human third party has audited the project yet; the 0.12.0 release notes call the review
  "a separate AI-assisted security review".
- Docker: every container now starts with a read-only file system, `no-new-privileges` and only the capabilities it
  needs. The database image and the base images are pinned by digest; Dependabot proposes the updates. Restoring
  `secret.key` by hand needs three extra options, see *Backup and restore*.
- Docker: the API accepts `X-Forwarded-For` and `X-Forwarded-Proto` only from the web container, no longer from the
  whole compose network. With a compose file of your own without a `web` service nothing changes;
  `HOMEPAGE_FORWARDED_ALLOW_IPS` still overrides it.
- CI: a run that has started on `main` is never cancelled; only a pending one is replaced by the run of the newest
  merge. The documentation deploy uses a per-attempt artifact name and retries once after 30 seconds.

### Fixed
- Docker: after an update from 0.12 *Attention* no longer reports for hours that not every node runs the new version; the
  old container ids are forgotten.
- Docker: opening the dashboard on the Docker host itself, or with Docker Desktop, no longer counts as a visit from
  outside without a lock in *Settings checklist*. The *from outside* window and badge name the real reason, and the
  installation page explains it.
- Docker: the first-account page, *Settings checklist*, the page for a refused address and the *worker is not running*
  notice give Docker instructions instead of the Debian ones.
- English: messages about cluster nodes, and errors with the name of a tile in front, were still in Dutch. The notes in
  *New service* follow the language of the user.
- A tile name over two lines no longer pushes the description into the latency chart.
- Terminals and live cron views open when the dashboard runs on a custom port (`http://address:8080`). Behind a proxy
  on another port, set `HOMEPAGE_PUBLIC_URL` to the address in the browser.
- *APIs → Restore*: an uploaded database dump may be up to 2 GB; it was cut off at 6 MB. Your 2FA code is asked before
  the upload starts. Other requests over 6 MB get a clear message.
- The public status page is readable again for visitors with a light system theme.
- A server or connection that hangs is now reported (*No connection*) instead of waiting forever, gateway errors are
  explained, and a page whose texts could not be loaded says so and offers a reload.
- Double-clicking a button sends the change once, and automatic refreshes no longer pile up on a slow connection.
- A terminal or live view that you close during the 2FA question no longer connects in the background.
- The last Dutch texts and labels in the English interface; date fields in light mode; labels for screen readers on
  tabs, groups and the notification bell.
- One secret that a node cannot decrypt (a different `secret.key`, or a dump restored on a new installation) no
  longer breaks the dashboard with HTTP 500. The tile shows "secret unreadable" and the secrets can be entered again;
  integrations, SSH scans and self-healing report a clear error; signing in with 2FA explains how to recover.
- The main screen and *Attention* read their background state in two queries instead of about 65, which matters when the
  database runs on another machine.
- Cluster: an API that starts no longer marks manual updates and new-service runs of another node as interrupted
  (migration 0048). A run of another node only counts as interrupted once that node is gone.
- When the database server disappears (power or network loss), the API, the worker and the syslog receiver no longer
  wait forever: they give up on their side after a time limit and reconnect once it is back. After a failover, a
  connection to a server that only allows reading is replaced.
- The installer no longer stops when `HOMEPAGE_NPM_IP` contains a network such as `192.0.2.4/30`.
- The ClusterForge safety brake notifies once (again when the list changes, or after a day) instead of every five
  minutes.
- Cluster: "the worker still runs the old version" no longer appears on nodes that built the same code at another
  moment; the heartbeat now carries the node and a content fingerprint.
- Without TimescaleDB, a disk above 75% full no longer makes the dashboard delete all log lines but the last three days:
  PostgreSQL does not give that space back to the disk. It now deletes at most one day of lines every 24 hours, and
  only from 90%.
- Docker: no more warning about a monthly restore test that does not exist there, and one fixed node name for all
  containers (`HOMEPAGE_NODE_NAME`, default `docker`) so updates no longer leave ghost nodes behind.
- Docker: *About & updates* and the docs now say to update with the installer, which also refreshes `compose.yaml`. With
  only `docker compose pull` the fixed node name was missing and the ghost nodes stayed.
- Docker: a long database migration no longer makes the API count as unhealthy, which kept the worker, syslog and web
  containers from starting. `HOMEPAGE_RESOLVER` can be set in `.env` (for Podman).
- Docker: the web container looks up the API through Docker's DNS on every request, so restarting only the API no
  longer gives 502 errors.
- No certificate notification during maintenance; the expiry date is still kept.
- A secret that a node cannot decrypt, continued. Webhooks, push addresses and configuration versions explain it
  instead of giving a server error, and a manual update on such a host ends with a clear reason and the usual
  notification. Changing the address of such a tile or API asks for the same confirmation as always, and moving the
  tile to API management is refused, so its stored keys stay intact.
- Nightly updates: an unexpected error while rolling back no longer stops the other runs of the night; with the hour
  set to 2 the updates also run in the night of the change to summer time.
- A manual update that can no longer run now sends the usual notification.
- Docker: an update that changes the database first makes a dump (`voor-update-*.dump`); without a dump the update stops
  and the previous version still works. The monthly restore test now runs in Docker too, and the hourly copy to a NAS
  share or another disk works with `BACKUP_COPY_DIR` in `.env`.
- Rolling back and cleaning up update snapshots look up the current node of a VM or container after a migration.
- The off-site copy keeps the time of each dump, so Health shows the newest dump as newest.
- ntfy: a failure halfway through a round no longer sends the first messages again; messages bundled into "N more"
  get no separate "resolved" message later. A "resolved" inside such a bundle closes the problem, so you hear about it
  again as soon as it returns.
- Cluster: nodes that start at the same time no longer overwrite each other's report; only one node sends "the
  worker is not running".
- Cluster: nodes that migrate the database at the same time wait for each other instead of one of them failing. A
  migration that needs a table that is in use lets go after a few seconds and tries again, so signing in keeps working
  meanwhile.
- An invalid `HOMEPAGE_TIMEZONE` uses the same fallback everywhere, with a line in the log.
- Cluster: the self-check looks at the newest backup of all nodes instead of only the node that runs the worker, and
  remembers when and where the last one succeeded. The check on database connections counts every node. The cluster
  guide explains who makes the backup, how to restore it and which `max_connections` to use.
- Self-update: a request made while an update runs waits for its turn instead of disappearing; a local tag with the
  same name and another commit no longer makes the update fail.
- Backups: the nightly dump is now read from beginning to end instead of only its table of contents, so a truncated
  dump is noticed. Each dump gets a checksum; the copy outside the container is read back after copying and once a day,
  and made again when it differs. Nothing is copied when no share or disk is mounted (it reported success before). The
  copy also holds your settings from `homepage.env`, without passwords.
- ClusterForge: a short failure to fetch the security overview no longer repeats the critical notification;
  cluster messages no longer say "same Proxmox version" when only the patch level differs, or "back in order" when
  a Proxmox tile was removed.
- Cleaning up old data: each table is a step of its own and is deleted in parts, so one step that fails no longer keeps
  all others from running. Health and *Attention* report TimescaleDB jobs that fail or stopped running. The remains of
  deleted NPM, Docker and PBS tiles are removed.
- English interface: the remaining fixed Dutch texts are translated (capacity, API manager, tile form, maintenance
  question, confirmation buttons, slow and loss notes); a test keeps new ones out.
- Webhook per check: when the database drops while alerts are being sent, the next round continues where it stopped
  instead of sending everything again. The JSON now has the `id` of the alert.
- ntfy messages started with "Homepage:" instead of the new name; they now start with "LabBeacon:".
- A fresh installation no longer shows "Emergency plan outdated: something looked like a secret" (the default
  database password and the default ntfy topic counted as secrets) or "No recent backup" during its first day.
- Phone: wide tables in a window (audit log, health, API keys) scroll sideways instead of widening the window; the
  audit log no longer breaks words letter by letter; the cron schedule hour labels no longer overlap; full-screen
  windows show their name again.
- Cluster: every node keeps its own syslog receiver status and recent log lines. *Attention*, *Health* and the diagnostics
  file show them per node, so a receiver that stopped or lost lines on one node is no longer hidden by the others.
- English interface: Dutch text left on several screens. *Attention* now says "· for 2 days" for a tile that is
  down; the widget row, *Widgets → Cards* and the *Settings checklist* show English titles; the edit-mode buttons
  (+ page, + group, ✎ page), "nothing" under *Depends on*, the "home network" reason under *Security*, the key column
  in *API keys and usage*, example placeholders and two window titles are translated. The factory reset asks for
  ERASE EVERYTHING in English (WIS ALLES keeps working). The CSV export of a tile has English column names, and the
  search bar also takes `is:maintenance`, `is:paused` and `is:nocheck`.
- The `?` shortcut stopped working after the Logs, Terminal or Cron window had been opened once.
- Phone: the dashboard no longer scrolls sideways in list view, and the ▤ button of a tile no longer covers the end
  of its description.
- iPhone no longer zooms in on number, time, date and email fields (16 px on small screens), and those fields are
  dark like the others instead of white boxes.
- *Attention* no longer misses its "dashboard" part during the first 30 seconds after the machine starts.
- Background tasks no longer keep a database transaction open while they wait for Proxmox, PBS, NPM, Portainer,
  OPNsense, Cloudflare, Home Assistant, ClusterForge or a feed. A slow API no longer holds up the cleanup in PostgreSQL.
- Touch screens: small buttons are at least 36 px.
- `--reset-admin` in the Docker one-liner (`curl … | bash -s -- --reset-admin`) stopped with "stdin is not a
  terminal"; it now runs the account restore without a terminal for Docker.
- English interface: the plugin descriptions under *Branding*, the threat feed descriptions, the usage texts in *API
  keys and usage*, the domain reason in *New service*, the emergency plan warning in *Attention* and the 403 page for
  direct access (Debian install, now English and Dutch) were still Dutch.
- Backend translation: short templates such as "{0} uur" are now used when the value is a number, so durations like
  "3 uur" become "3 h" instead of staying Dutch.
- Demo data: `python -m app.demo` no longer crashes on a fresh installation once the worker has run its first
  minute. On the Debian install, `homepage-beheer demo` now runs it with the service's settings (the FAQ used `sudo`,
  which a minimal Debian container does not have).
- Cron scan: output that is not valid text, a number, a date or JSON no longer stops the scan. That one job is skipped
  and the rest is read as usual. A host whose output cannot be read at all now says so.
- Cluster: two workers on the same database (after a failover of the database) no longer run the same self-healing action
  or the nightly updates twice. The worker now holds its own lock: a second one waits, and a worker that loses the lock
  to another one stops.
- Running commands over SSH no longer fails on output with characters that are not UTF-8.
- A command over SSH whose connection drops before it finishes now counts as failed everywhere (updates, PBS sync,
  runbooks, self-healing, cron, log rollout). Before, some of these showed it as succeeded.
- Rolling back and cleaning up update snapshots: the dashboard now asks Proxmox afterwards whether the machine is on the
  snapshot and running, or whether the snapshot is gone. Only then it counts as done.
- Debian: the installer creates the database in UTF-8 whatever the locale of the container. Without a locale (`LANG=C`)
  PostgreSQL chose SQL_ASCII and refused settings with a letter such as é; with a locale that is not installed the
  installer stopped without a database cluster. Restoring a dump and the monthly restore test do the same.
- Phone: a wide table in a window can also be scrolled with a keyboard in Safari.
- Debian: the setup code is now replaced after the first account and after a factory reset, as Docker already did.

### Security
- Viewing without signing in: the responses now follow the same rules as a read-only account. Editing a tile, its notes
  or an incident note signs you in first and then loads the full data.
- Cron scan: Proxmox and Backup Server jobs are only read from the SSH host itself, not from the containers on it. If a
  Backup Server runs in a container, add that container as an SSH host.
- Webhook addresses, SNMP communities and secret values inside configuration (such as `?apikey=` in a calendar
  feed) now live in the encrypted secrets field and are shown masked; they are never sent back to the browser.
  Migration 0047 moves existing values, including those in saved revisions. Existing checks and calendars keep
  working; type a new value to change one.
- Outgoing requests to user-configured addresses also refuse private addresses hidden in NAT64, 6to4, Teredo and
  IPv4-compatible IPv6 forms, and try every checked address of a host in turn.
- Failed sign-in, two-factor and re-authentication attempts per account are now counted in the database, so the
  limit holds across processes and cluster nodes (migration 0046). API tokens, push keys and forward-auth use long
  random secrets and keep a local limit.
- Python dependencies are installed with `--require-hashes` from hash-pinned lock files.
- The self-update checks the signature of the new release tag before it runs anything as root, as soon as a release
  ships a publisher key in `deploy/allowed_signers`. Until then tags are not checked.
- Signing in via Authentik: switching off OIDC or forward auth, creating a new forward-auth secret, or removing a
  name from the forward-auth list now signs out the sessions that came in that way, as unlinking an account and
  removing a group already did. The session that makes the change stays.
- Choosing an account's first own password and setting up 2FA require a sign-in with that account's password.
- Forward auth: the snippet for NPM sets the name header from Authentik's auth response for every header, and choosing
  another header gives a new secret with the matching snippet. With a header other than `X-authentik-username` and a
  secret from an earlier version, forward auth signs nobody in until you create a new secret and put the new snippet
  in NPM; signing in with your password and 2FA keeps working. A name header that arrives with two different values
  is refused.
- The request guard for API tokens and read-only accounts ignores a session that has expired, like the session lookup
  already did.
- Upgrading from a version before 0.12.0: replace any secret that was in a monitored cron script and delete database
  dumps made before 0.12.0 (see the security guide).

## [0.12.0] - 2026-12-21

Upgrade notes: with sign-in switched off (*home without login* or *everywhere without login*), a device without a real
session can now only view the dashboard; everything else asks for password and 2FA code. Migration 0043 runs on
start. Nothing to configure.

### Changed
- *What's new* in the app is now bilingual: every entry has its English text, so the English interface no longer
  shows the per-update notes in Dutch.
- This repository is now where development happens: the backend and browser tests, the backlog and a leak scan
  (`.github/leakscan.py`) moved here, and CI runs the full test suite on PostgreSQL, TimescaleDB and SQLite.
- Syslog: the cooldown for unknown senders is kept per IP and host name, with at most 5 host names per IP.
- Dependencies: FastAPI 0.168, Starlette 1.11, SQLAlchemy 2.1.10, cryptography 51, httpx 0.29, uvicorn 0.58 and the
  other pinned Python libraries; svelte 5.61; the Docker web image on nginx 1.31.
- Dutch interface: the save confirmation says "Opgeslagen." everywhere (it was "Bewaard." in some windows).

### Fixed
- Import of the own YAML format: tiles now get the same limits as tiles you create yourself. A very long description
  is cut to 255 characters; a tile with an invalid type or name is skipped and listed after the import, instead of the
  whole import failing on PostgreSQL with a server error.
- Cron jobs → run now: a WebSocket message that was not a JSON object stopped the running job.
- Runbooks on a cluster: a run is executed by the API of one node, but every other node saw it as "not running in this
  process" and marked it *interrupted* as soon as you opened the runbook list through that node, while it kept running.
  Runs now record their node (migration 0042). Other nodes leave a running run alone until it has run longer than its
  steps can take, count it when you start the same runbook again, and can stop it: the node that runs it stops after
  the current step.
- "There is a new version, reload" appeared although nothing was updated, on installations with several nodes. Every
  node builds the frontend itself, and the service worker's cache name held the build time, so each node served a
  different `sw.js`. The name now holds a hash of the built files, which is the same on every node.
- Dashboard widget row: a slow weather, calendar (ICS) or ClusterForge source made the whole row wait for every source
  in turn, up to half a minute, while it held a database connection. Each source now gets at most 2.5 seconds; a slower
  one shows "Fetching…" and keeps loading in the background, and the row reloads once shortly after. Two requests at the
  same time share one download.
- Runbooks: a run that finished at the moment its status was read could be stored as "interrupted" instead of its
  real result. Interrupted runs are now marked with one database update that still requires "running".
- API: an id larger than a 32-bit integer in the address (for example `/api/services/9999999999`) gave a server
  error on PostgreSQL. Such ids now answer 404.
- API: a NUL character in the address, the query or a JSON or form body gave a server error on PostgreSQL (which
  cannot store it). Such requests now answer 422. Webhooks and push checks keep working: they remove NUL characters
  from the message themselves.

### Security
- Cron jobs: the scanner no longer stores the content of the scripts that jobs call (it read up to 20,000 characters
  as root, often with passwords and tokens in them, and returned it in the job details). It only keeps the path and
  finds the targets in memory; migration 0043 removes the stored content from existing jobs.
- Cron jobs → live log: needs a real sign-in with a fresh 2FA code like the terminal, only follows machines from the
  last scan, at most 2 at a time per user and 10 in total, for at most one hour.
- rsyslog rollout: the script was written to the fixed path `/tmp/hp-rsyslog.sh` and then run as root, on a Proxmox
  node also in every container. Another user who created that file first had their own commands run as root. The
  script now stays in a shell variable; the manual command uses a private `mktemp -d` directory. The cron wrapper
  (`hp-cron` v3) no longer falls back to a predictable directory, and `homepage-terugzetten` writes its log to a
  `mktemp` file.
- Cron and update scanners: the output of a scanned machine could pose as the scanner's own structure. Root in a
  container could declare a second "host" part, and any user who could write a cron line could make the second round
  read an arbitrary file as root (for example `/var/lib/../../etc/shadow`). Every line a machine prints is now
  prefixed by the trusted shell and every relayed file, journal or JSON line inside the probe as well, so markers can
  only come from the scanner itself; only one host part and each container once are accepted. Scripts are read with
  the rights of the job's own user, never through `..`. A wrapper run in the journal only counts when it was logged
  by the job's user (journald `_UID`), so another local user can no longer forge a successful run.
- Sign-in switched off (*home without login* or *everywhere without login*): dangerous actions now need a real
  sign-in with password and 2FA code, also at home. This covers everything that already asked for a fresh 2FA code
  with sign-in on: the terminal, runbooks, SSH keys and hosts, APIs and API tokens, settings, users, backups and the
  factory reset. Viewing the dashboard stays possible without signing in; the confirmation window asks for the
  password and code in place and then retries the action. A real session asks for a fresh code after 15 minutes, at
  home too. Switching sign-in or an outside feature to a stricter setting still works without signing in.
- Sign-in switched off: a device at home without a real session may now only *view* the dashboard (tiles, status,
  history, timeline, health, notifications). Everything else needs a real sign-in: webhook tokens, the layout export,
  the audit log, sessions, SSH hosts, cron jobs, logs, configuration files, search, API test calls, scans, settings and
  every change. The allowed routes are an explicit list (`app/zonderlogin_lezen.py`), so a new route stays closed until
  it is added on purpose, and a test makes every read route choose. The dashboard opens the sign-in window by itself
  when an action needs it. Changing the language, dismissing *What's new* and making sign-in stricter still work
  without signing in; real sessions and API tokens are unaffected.
- Read-only accounts and API tokens: a tile's history no longer includes the error message, note, redirect target,
  check route, errors of the last checks or the last webhook error, the same as the dashboard overview already did.
  The check that should have hidden the webhook error did the opposite for every viewer without a page selection.
- Fetching a background, logo, cssthema theme, ICS calendar or search results, and sending check webhooks, now
  resolves the address once, checks every address the name resolves to, and connects to exactly that checked address
  (also for each redirect). Before, the check looked at how the address was written, so `127.1`, `2130706433` or a
  DNS name pointing at the container itself or at a link-local address got through, and webhooks resolved the name a
  second time to connect (DNS rebinding). The host name is still used for TLS and the `Host` header. These fetches no
  longer use a proxy from the environment.
- Layout export and version history: a key in a tile address, a check target or a tile's settings (for example an
  ICS feed with `?apikey=`, or a value under a name such as `password`) is now shown as `***` in every export format
  (own YAML, homepage.dev, Dashy) and in the changes between versions. The tile itself keeps the value.
- Sign-in via Authentik (OIDC): an ID token is only accepted with an algorithm the provider announces in its
  discovery document; HS256/384/512 (signed with the client secret) only when announced and never with certificate
  verification switched off. A discovery document that reports another issuer than the configured one (other than its
  base on the same server, Authentik's "global" issuer mode) is refused. *Attention* warns as long as certificate
  verification is off. The unauthenticated start of a sign-in no longer records the redirect URI from an unknown
  `Host` header, so a forged header cannot raise a false warning or change the daily client secret check.
- Docker: the API accepted `X-Forwarded-For` and `X-Forwarded-Proto` from any sender (`--forwarded-allow-ips '*'`),
  so another container that could reach it directly could pose as a visitor at home. It now trusts only the compose
  network it is attached to (override with `HOMEPAGE_FORWARDED_ALLOW_IPS`). The setup code is printed in the container
  log only while no account exists, and it is replaced by a new one after the first account is created and after a
  factory reset (the reset shows the new code as before).
- `/api/healthz` (no sign-in needed at home) no longer names the nodes that hold or wait for the check lock, and no
  longer ends an orphaned lock holder's database session itself: the API's own watchdog does that every minute.
- An API token sent together with a cookie that is not a valid session is now held to the same read-only rule as
  without a cookie.
- Resetting a password from the command line (`homepage-beheer wachtwoord`) also revokes that account's API tokens,
  as account recovery and the 2FA reset already did.
- Log rules: a regular expression with a repeated repetition (such as `(a+)+`) is refused when saved, and an existing
  one is skipped by the syslog receiver. A crafted log line could otherwise stall the receiver.
- Checks cannot send proxy headers (`X-Forwarded-*`, `Forwarded`, `X-Real-IP`, `CF-Connecting-IP`, `X-Homepage-*`),
  and stored checks no longer send them.
- Links that a remote API supplies (a commit status, a release, a cluster) are only shown as links when they are plain
  `http://` or `https://` addresses, checked on the server and in the mini dashboard.
- Failed sign-ins are now also counted across nodes and restarts: besides the counter in each API process, a sign-in
  is refused when the shared audit log already holds the maximum number of failures from that address within the
  window (since its last successful sign-in). With several nodes behind one address, an attacker no longer gets the
  limit once per node, or again after a restart.
- certifi, dnspython and opentelemetry-api updated for known vulnerabilities; vite (development server) to 6.4.6.
- Cron jobs → live log: the WebSocket now counts as part of the *terminal* feature for visits from outside. Before,
  with sign-in switched off, an anonymous visitor from the internet could open the live cron log, which runs over SSH
  with the stored login.
- Fetching a background, logo, cssthema theme, ICS calendar or SearXNG results from a URL now checks every redirect.
  A server could otherwise redirect the request to the container itself (localhost) or to a link-local address such
  as a cloud metadata service. `localhost` names and IPv4-mapped IPv6 addresses are refused as well.
- Docker images: the app image no longer ships pip (only needed to install), which removes its vendored urllib3 and
  msgpack with known CVEs; the web image installs the latest Alpine security fixes on top of the nginx base. CI now
  scans both built images with Trivy and fails on HIGH or CRITICAL vulnerabilities that have a fix.
- Status page Atom feed: its links now use `HOMEPAGE_PUBLIC_URL` when it is set, instead of the visitor's `Host`
  header. With a public `Cache-Control`, a shared cache could otherwise keep a feed with links chosen by someone else.
- Import from Homarr: a very long icon value could keep the API busy for half a minute (regular expression
  backtracking). The value is now cut to 500 characters before it is matched.
- GitHub workflows: every action is pinned to a full commit SHA (Dependabot updates the pins), and new CodeQL and
  OpenSSF Scorecard workflows report to *Security → Code scanning*.

## [0.11.0] - 2026-12-19

Release notes: [docs/releases/v0.11.0.md](docs/releases/v0.11.0.md).

### Added
- *Manage → Crash log*: every error with a traceback from the API, the worker and the syslog receiver in one place,
  masked. Export as JSON (the secrets the dashboard knows are removed too), clear, switch off and choose how many to
  keep. One click opens a bug report on GitHub with the version, the installation and the kind of error filled in.
- *About & updates*: installed and latest version side by side, a live update log while the self-update runs, a clear
  warning for ClusterForge clusters and a link to the crash log.
- Docker: a nightly backup of the database in the `backups` volume (the 5 newest are kept), made by the worker with
  the same script as on Debian, and a healthcheck for the worker on its heartbeat.
- A CI workflow on every push and pull request (ruff, frontend tests, svelte-check, build, docs, scripts, images) and
  Dependabot.

### Changed
- The installers download `compose.yaml` of the release that matches the images (the version pinned in `.env`, else
  the latest release) instead of `main`, and keep the previous file as `compose.yaml.previous`.
- "Your own public IP counts as home" is off by default; existing installations keep their setting.
- The self-signed certificate of the Docker installer is valid 825 days (Apple devices refuse longer ones) and is
  renewed by the installer when it is about to expire.
- Docker images know their own repository, so *About & updates* finds the releases.
- Without `TZ` in `.env`, compose uses UTC instead of Europe/Brussels.

### Fixed
- A webhook with an unexpected JSON body (a `heartbeat` or `monitor` that is not an object) gave an error and the
  alert was lost.
- *Can't sign in?* showed a command that does not exist in Docker; it now shows `docker compose exec api python -m
  app.beheer`.
- *What's new* pointed Docker users to `homepage-terugzetten`.
- The Docker restore steps in *Backup* were incomplete (the `api` container did not exist yet, and `secret.key` ended up
  owned by root).
- A few texts were still Dutch only.
- The self-update, bootstrap and rollback scripts no longer add a `safe.directory` line to root's `.gitconfig` on every
  run.

### Security
- A request whose real source is unknown counts as outside: the Docker gateway address (an IPv6 connection to a
  container without IPv6, or Docker Desktop) and a trusted reverse proxy that did not pass on `X-Forwarded-For`.
- Names, addresses and paths in translated texts with markup are escaped (`tHtml`); a test keeps it that way.
- The release check also refuses Tailscale/CGNAT addresses, IPv6 ULA and internal host names in release notes.

## [0.10.2] - 2026-12-19

Release notes: [docs/releases/v0.10.2.md](docs/releases/v0.10.2.md).

### Fixed
- Very long alert texts (from a webhook, a syslog line or a service's error message) could keep the API and the worker
  busy for seconds to minutes on installations that are not in Dutch. Translation of backend text is now bounded, and
  alerts from webhooks and syslog are shown as they were received.
- Docker images are now also tagged with the release tag including the `v` (`v0.10.2` next to `0.10.2`), as the docs,
  `.env` and *About & updates* already told you to pin.
- Badges and the Atom feed of the status page follow the language (`?taal=` or the default language) instead of being
  Dutch only.
- The notifications panel and the "Reconnect" button of the file editor were still Dutch only.
- Docs: the Docker commands in *Updating* and *Backup* use `/opt/homepage` (the installer's directory), the FAQ no
  longer says that not every window is translated, and two links that only worked for the maintainer are gone.

### Security
- Turning ntfy off, sending it to another server or topic, raising its threshold, turning security alerts off or
  changing the quiet hours now asks for a fresh 2FA code and leaves an alert, like turning a webhook off. The same
  goes for turning WAN alerts off or pointing them at another IP.
- The cooldown of a log rule now counts per sender IP instead of per host name in the message, so a sender cannot
  bypass it by changing names. When a host name arrives from a different IP than before, the alert shows that IP.

### Changed
- A release now requires `ruff check` to pass. The backend passes it again.
- The ntfy plugin description no longer assumes ClusterForge.
- New `CONTRIBUTING.md` with the development setup, the checks and the language conventions.

## [0.10.1] - 2026-12-17

Release notes: [docs/releases/v0.10.1.md](docs/releases/v0.10.1.md).

### Changed
- The whole interface is now bilingual (English and Dutch), including the welcome screen after installation or a
  factory reset, the terminal and file browser, updates, health, security and audit log, API management, the tile
  editor, the search bar, exposure, the check from outside, logs, timeline and weekly report, appearance and the
  remaining settings windows. The note "not every window is translated yet" is gone.
- The SSH terminal opens its websocket with the page language, so its messages follow the chosen language.

### Fixed
- Self-healing marked a failed attempt red only when the server answered in Dutch.
- Cancelling the 2FA confirmation was not recognised in the emergency plan and cron job windows when the page was in
  English.
- The status page settings used a local variable that hid the translation function.

## [0.10.0] - 2026-12-16

Release notes: [docs/releases/v0.10.0.md](docs/releases/v0.10.0.md).

### Added
- Installer v2 (`curl -fsSL https://docs.jbogaert.be/labbeacon/install.sh | bash`): requirements table, port checks for
  the web interface and syslog, a choice of default language, optional HTTPS with a self-signed certificate
  (`--https`, `--renew-cert`), and restoring an account that cannot sign in (`--reset-admin`).
- The `web` image serves https on port 443 when a certificate is mounted in `/etc/homepage-tls`.
- Backend translations: error messages, Attention, the setup check, exposure, the emergency plan, terminal messages,
  `homepage-beheer` and alerts to ntfy and web push follow the language of the page (or the default language).
  Catalogue in `backend/app/vertalingen/en.json`; `backend/scripts/i18n_backend.py` lists missing texts.

### Changed
- Dates and times follow the chosen language instead of always Belgian Dutch.
- About 70 more windows of the web interface are translated (English and Dutch). The remaining ones follow in the
  next release.

## [0.9.0] - 2026-12-14

First public release. Release notes: [docs/releases/v0.9.0.md](docs/releases/v0.9.0.md). Everything built before
this version (dashboard, monitoring, integrations, operations, alerts, security; see the README) is part of it; the
lists below are what changed while preparing the public release.

### Added
- About & updates plugin: running version, GitHub releases with notes, one-click self-update with backup, health
  check and automatic rollback; ClusterForge installations get exact update steps instead.
- Multilingual interface (English and Dutch) with translation files, a language per user and a default per
  installation.
- Public README, Dutch README, SECURITY.md, issue templates and this changelog.
- License: GNU AGPL v3.0 (`LICENSE`).
- Sponsor and Buy me a coffee buttons under *Manage → About & updates*; an "Experimental" label on plugins that
  are not stable yet.
- Publication to jbogaert-labs/homepage as one clean release commit (`.github/workflows/publiceer.yml`, dry run by
  default), with `.publicignore`, `.release-allow` and the public `release.yml` (images to GHCR, docs to Pages).
- New README landing page (English and Dutch) with screenshots from demo data in `docs/assets/screenshots/`.
- Docker Compose installation with images on GHCR (`homepage` and `homepage-web`, amd64 and arm64), a one-line
  installers for Linux and Windows (`curl -fsSL https://docs.jbogaert.be/labbeacon/install.sh | bash`,
  `irm https://docs.jbogaert.be/labbeacon/install.ps1 | iex`) that check the requirements, create `.env` with random
  secrets and update when run again, and a workflow that publishes images for `main` and every `v*` tag. About &
  updates shows the `docker compose pull` command on Docker installations.
- Demo data (`python -m app.demo`) and `e2e/demo/run.sh`, which makes the README screenshots and the demo GIF from it.
- The start screen (greeting, date, status line, search, notifications, page buttons) is translated.
- Documentation site in English and Dutch (`docs/`, MkDocs, `page.md` + `page.nl.md`): installation, configuration,
  backup, updating, security and FAQ; published centrally, no Pages workflow in this repository.

### Changed
- No personal domains, IP addresses or homelab defaults in the code; examples use `example.com`. The ntfy server, the
  calendar (ICS) address and the certificate-monitoring domain are now configuration.
- The full Dutch manual moved from README.md to docs/handleiding.md.

### Fixed
- Fresh installations require sign-in with 2FA by default, also on the LAN; existing installations that never chose
  keep "no login at home".
- The installer no longer writes a default reverse-proxy address: `HOMEPAGE_NPM_IP` stays empty unless you give one.
- The Debian install command fetches `main` instead of the stale `nieuwste` branch.
- The dashboard no longer sends `Strict-Transport-Security` itself: the reverse proxy sets it for all apps, so the
  header is never sent twice.
- Sign-in screen (first account, 2FA enrolment, account recovery), confirmation and 2FA prompts and close buttons are
  translated.
- Proxmox API tokens with trailing whitespace no longer fail with `LocalProtocolError`; invalid headers get a clear
  message.
- Health: one malformed disk report no longer hides the whole node; nodes without a confirmed SSH host key are listed.
- Capacity: shared storage (PBS, NFS, ...) is listed once instead of once per node.
- ClusterForge app tiles without a cluster reference take the node count from the cluster with the same name.
- After an update the dashboard offers to reload; the service-worker cache name carries the app version.
- Authentik redirect URI stays https behind a reverse proxy on the LAN (also without the bundled nginx); new
  *Base URL* field and `HOMEPAGE_PUBLIC_URL`.
- Sessions and the audit log show the visitor's address instead of the proxy's (`HOMEPAGE_NPM_IP`,
  `HOMEPAGE_TRUSTED_PROXIES`); *Attention* warns when an unknown proxy forwards requests.
- Daily Authentik client-secret check retries once and no longer alarms without a known redirect URI.
- ClusterForge: requests are shared, cached for 10 s, limited to 3 at a time and back off on HTTP 429; app tiles take
  the node count from their cluster and hide placeholder versions such as `local`.
- A tile that is down while its API reports healthy shows both, each with its source.
- *What's new* no longer comes back after a reload or a language switch.
- More of the dashboard follows the language (tiles, greeting line, connection banners, *What's new*).
- A worker slot held by an idle database session with no worker alive is released (ClusterForge); *Attention* and
  `/api/healthz` say when the worker waits for it.
- *Attention* warns when the reverse proxy does not pass the visitor's address; `HOMEPAGE_NPM_IP` accepts a list.
- The running version comes from the code on every node, also without `/etc/homepage/versie`.

### Security
- `Cross-Origin-Opener-Policy: same-origin`; no version in the `Server` header (nginx and uvicorn). Security headers
  are set only by the dashboard: don't add them again on the reverse proxy.
- The API can refuse direct (non-proxy) access over plain http (`HOMEPAGE_ALLEEN_VIA_PROXY=1`); *Attention* warns
  when the dashboard is opened directly without TLS while a proxy is configured.
- `/.well-known/security.txt` (RFC 9116) with the repository's private advisory form or `HOMEPAGE_SECURITY_CONTACT`.
- Syslog over TCP closes connections from senders outside `HOMEPAGE_SYSLOG_ALLOW` immediately (they used to stay
  open), and accepts at most 512 at a time.
- Unsafe API requests that a browser marks as `Sec-Fetch-Site: cross-site` are refused, on top of the existing
  custom-header check.

[Unreleased]: https://github.com/jbogaert-labs/labbeacon/compare/v0.13.1...HEAD
[0.13.1]: https://github.com/jbogaert-labs/labbeacon/compare/v0.13.0...v0.13.1
[0.13.0]: https://github.com/jbogaert-labs/labbeacon/compare/v0.12.0...v0.13.0
[0.12.0]: https://github.com/jbogaert-labs/labbeacon/compare/v0.11.0...v0.12.0
[0.11.0]: https://github.com/jbogaert-labs/labbeacon/compare/v0.10.2...v0.11.0
[0.10.2]: https://github.com/jbogaert-labs/labbeacon/compare/v0.10.1...v0.10.2
[0.10.1]: https://github.com/jbogaert-labs/labbeacon/compare/v0.10.0...v0.10.1
[0.10.0]: https://github.com/jbogaert-labs/labbeacon/compare/v0.9.0...v0.10.0
[0.9.0]: https://github.com/jbogaert-labs/labbeacon/releases/tag/v0.9.0
