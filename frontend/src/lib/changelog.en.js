// English texts of changelog.js, by nr: the title, the items and the setup steps (instellen), in the same order and
// number as the Dutch entry. A new entry in changelog.js needs its English here too (test_changelog.py checks it).
export const CHANGELOG_EN = {
  301: {
    titel: 'Light mode and more branding',
    items: [
      'Choose dark, light or follow the system: Settings → Mode. Every user chooses for themselves, read-only accounts too (◐ at the top). Without a choice it stays dark, as before.',
      'A custom accent colour now also colours the buttons; the text on them turns near-black or white by itself. Links and borders are adjusted per mode so they stay readable.',
      'Branding now also shows the background: switch it on or off without losing the image, choose another or go back to the default. With a background the content sits on a panel so everything stays readable.',
      'Logo up to 1 MB and background up to 5 MB, as PNG, JPEG or WebP (another image is converted first).',
    ],
  },
  300: {
    titel: 'A calmer start and better on phones',
    items: [
      'The welcome screen starts with Add a tile (a page and group are made for you) and an import, and shows the command for the demo data. ClusterForge comes first only when ClusterForge manages this installation or there is already a ClusterForge API.',
      'Without ClusterForge you no longer see screens that assume it: API keys and usage opens on Details, and ntfy and Appearance no longer refer to other apps.',
      "Settings checklist: only notifications on your phone, a copy of secret.key, an off-site backup, the lock and 2FA are still red. The rest is optional and has an I don't have this button.",
      'Capacity and Restore test appear in the menu once there is a Proxmox or PBS tile (always via Ctrl+K).',
      'A fresh installation no longer shows false warnings about the emergency plan or a missing backup. An API that refuses (HTTP 403) now says why.',
      'First account: choose your language, and see where the setup code is. The 2FA step says how to get back in without your phone.',
      'Phone: wide tables scroll sideways, the audit log no longer breaks letter by letter, the cron schedule hours no longer overlap and large windows show their name.',
      'The guides Checks, Integrations, Notifications and Status page are now also in English on the docs site. ntfy messages start with "LabBeacon:".',
    ],
  },
  299: {
    titel: 'New name: LabBeacon',
    items: [
      'The dashboard is now called LabBeacon: in the interface, the tab title, the installed app and for a new pairing in your authenticator app. Only the name you see changes: addresses, paths, settings (HOMEPAGE_…), services and existing 2FA codes stay as they are. Your own title from Branding stays.',
    ],
  },
  298: {
    titel: 'Security update: view-only without sign-in, and stricter scanners',
    items: [
      'Without sign-in (at home or everywhere) you can now only view the dashboard: tiles, status, history, timeline, health and notifications. Everything else (secrets, export, audit log, SSH, cron jobs, logs, scans, settings and every change) asks for your password and 2FA code; the sign-in window appears by itself.',
      'The cron and update scanners no longer trust a machine\'s output as structure: a container or a user can no longer make the scanner read arbitrary files as root or forge results. Script contents are no longer stored. Following a cron log live needs a fresh 2FA code.',
      'Fetching a background, logo, theme, calendar, search or webhook only goes to a checked address, also after a redirect. Exports and version differences no longer show keys in addresses. Viewers and API tokens no longer see error details in a tile\'s history.',
      'Sign-in via Authentik is stricter (algorithms, issuer, redirect URI) and Attention warns when certificate verification is off. Failed sign-ins count across all nodes and after a restart. Docker trusts forwarded addresses only from its own network, and the setup code is replaced after use.',
      'Fixed: an import with a very long description or an invalid type failed on PostgreSQL; log rules with nested repetition could stall the syslog receiver.',
    ],
  },
  297: {
    titel: "Dangerous functions always ask for a sign-in, and a faster widget row",
    items: [
      "Without sign-in (at home or everywhere) you can still view the dashboard, but dangerous functions now need a real sign-in with password and 2FA code, at home too: the terminal, runbooks, SSH keys and hosts, APIs and API tokens, settings, users, backups and the factory reset. The confirmation window asks for the password and code in place and then carries out the action. After that it asks nothing for 15 minutes. Making sign-in stricter or switching a function off from outside still works without signing in.",
      "The widget row no longer waits for a slow source (weather, calendar or ClusterForge): after 2.5 seconds that card shows \"Fetching…\" and the row loads again shortly after.",
      "Fixed: \"There is a new version\" appeared on a cluster without an update (every node built a different service worker); a runbook running on another node became \"interrupted\" as soon as you opened the list; a very large number or a NUL character in an address or form gave a server error.",
    ],
  },
  296: {
    titel: "Crash log, live update log, backups in Docker and stricter home/outside rules",
    items: [
      "New: Manage → Crash log. Every error with a traceback from the API, the worker and the syslog receiver in one place, masked. Export as JSON (the secrets the dashboard knows are removed too), clear, switch on/off and choose how many to keep. Report a bug on GitHub in one click: version, installation and the kind of error are filled in; you add the export yourself.",
      "About & updates shows the installed and the latest version side by side, the update log live while the self-update runs (with \"follow\"), a clear warning for ClusterForge (never install.sh, bootstrap.sh, the self-update or docker compose on a cluster node) and a button to the crash log.",
      "Docker: every night the worker makes a backup of the database in the backups volume (the 5 newest are kept), with the same script as on Debian. The worker has a healthcheck on its heartbeat. About & updates now finds the releases in Docker too.",
      "The installers fetch compose.yaml from the same release as the images (the version in .env, else the latest) instead of main, and keep the previous one as compose.yaml.previous.",
      "Home or outside: Docker's gateway address (IPv6 to a container without IPv6, or Docker Desktop) and a trusted proxy that sends no X-Forwarded-For now count as outside. \"Your own public IP counts as home\" is off by default; existing installations keep their setting.",
      "Names, addresses and paths in translated texts with markup are escaped (tHtml), and a test keeps it that way.",
      "Fixed: a webhook with an unusual JSON body gave an error and the notification was lost; \"Can't log in?\" showed a command in Docker that does not exist; \"What's new\" pointed to homepage-terugzetten in Docker; the own certificate of the Docker installer is now valid for 825 days (iPhone and Mac refuse longer) and is renewed automatically; a few texts were not translated yet.",
    ],
  },
  295: {
    titel: "Sponsor and coffee in About & updates, Experimental label on plugins",
    items: [
      "Manage → About & updates has two buttons to support the project: Sponsor on GitHub and Buy me a coffee. You can change or clear both addresses in the settings of that window.",
      "Plugins that are not stable yet (Cloud apps, Search and the security plugins) carry the Experimental label in Branding.",
    ],
  },
  294: {
    titel: "Fresh installation: login on by default, no default NPM IP",
    items: [
      "A new installation always asks for a login with 2FA by default, on the LAN too. No login (at home or everywhere) is a deliberate choice in Security → from outside. An existing installation that never chose keeps \"no login at home\".",
      "If you give no IP of your reverse proxy during installation, HOMEPAGE_NPM_IP stays empty and the dashboard trusts no proxy (there used to be a default address).",
      "The install command now fetches main; the old branch \"nieuwste\" is no longer updated.",
    ],
  },
  293: {
    titel: "HSTS via the proxy, login screen in English, documentation in docs/",
    items: [
      "The dashboard no longer sets HSTS itself: the reverse proxy (NPM or ClusterForge) does that for all apps, so the header is never there twice.",
      "The login screen (also the first account, setting up 2FA and recovering access), the confirmation questions, the 2FA prompt and the close buttons are now in English too.",
      "The documentation now lives in docs/ (page.md + page.nl.md) with a new Security page; mkdocs.yml in the root, published centrally.",
    ],
    instellen: [
      "Turn on HSTS in NPM (or ClusterForge). If the proxy host has its own location / under Advanced, put add_header Strict-Transport-Security \"max-age=31536000\" always; there, because then NPM's HSTS switch does not apply.",
      "After the update, on each node the new homepage-headers.conf and homepage-map.conf (the ClusterForge template or install.sh puts them in place), then nginx -t and reload.",
    ],
  },
  292: {
    titel: "Web check: error messages, shared storage, cluster nodes and update notice",
    items: [
      "Proxmox API: a token with a space or newline at the end gave \"LocalProtocolError\". That whitespace is now removed, and an invalid header gives a clear message.",
      "Health: one odd output from a disk no longer breaks the whole node (\"AttributeError\"); the error is shown at that disk. Proxmox nodes whose host key is not confirmed yet are listed with \"still to set up\" and a button to the terminal.",
      "Capacity: shared storage (PBS, NFS, ...) is listed once, with the nodes that share it, instead of once per node.",
      "ClusterForge: an app tile without a cluster reference takes the nodes of the cluster with the same name (\"1/1\" on a cluster of 3).",
      "After an update: a \"new version, reload\" notice (also when a window of the old version no longer loads). The app's cache now carries the version in its name.",
    ],
  },
  291: {
    titel: "HSTS from the dashboard itself",
    items: [
      "The dashboard now sets Strict-Transport-Security itself (one year), only when you open it over https. An own location / in NPM dropped NPM's HSTS.",
    ],
    instellen: [
      "Turn off HSTS in NPM (SSL tab of the proxy host), otherwise the header is there twice.",
      "After the update, on each node: the new homepage-map.conf and homepage-headers.conf (install.sh or the ClusterForge template puts them in place), then nginx -t and reload.",
    ],
  },
  290: {
    titel: "Security after the pentest, and two rollout bugs",
    items: [
      "If the worker waits more than 2 minutes for the lock of the checks (ClusterForge), Attention says who holds it and /api/healthz reports \"worker waiting for lock\". If an idle session holds the lock while no worker is alive, the dashboard releases it itself (HOMEPAGE_WORKER_SLOT_VRIJGEVEN=0 to only report it).",
      "Attention reports it when NPM does not pass on the visitor's address (an own location / under Advanced without X-Forwarded-For). HOMEPAGE_NPM_IP can now be a list, for an NPM pair with failover.",
      "Attention reports it when someone opens the dashboard directly over plain http (without TLS, not via NPM). With HOMEPAGE_ALLEEN_VIA_PROXY=1 the API answers direct requests only on /api/healthz, /api/ping, push and webhooks.",
      "New: /.well-known/security.txt, with the form for a private report on the repository (or HOMEPAGE_SECURITY_CONTACT).",
      "Syslog over TCP: a sender that is not in HOMEPAGE_SYSLOG_ALLOW gets a closed connection right away instead of an open connection that was ignored.",
    ],
    instellen: [
      "On ClusterForge: HOMEPAGE_ALLEEN_VIA_PROXY=1 and HOMEPAGE_NPM_IP in the specification, or open the VIP's port in the firewall only for NPM.",
      "After the update, on each node with the nginx of install.sh: install.sh adds the new location for security.txt itself.",
    ],
  },
  289: {
    titel: "Bug fixes after the test round of 13 December",
    items: [
      "Authentik: the redirect URI stays https behind NPM, also when ClusterForge passes the request on without its own nginx. New field Base URL at ⚿ → Authentik (or HOMEPAGE_PUBLIC_URL).",
      "Sessions and the audit log show the visitor's real IP instead of NPM's, when NPM is configured (HOMEPAGE_NPM_IP or HOMEPAGE_TRUSTED_PROXIES). Attention reports it when an unknown proxy forwards requests.",
      "The daily check of the client secret retries once and no longer gives a false alarm without a known redirect URI.",
      "ClusterForge: tiles share their requests, remember the answer for 10 s, ask at most 3 at a time and wait on HTTP 429 (too many requests). App tiles take the node count of their cluster and leave out a version like local.",
      "A tile that is down while the app's API says healthy now shows both, each with its source.",
      "What's new no longer comes back after a reload or another language.",
      "More translated: tiles, the line under the greeting, the connection messages and this window.",
      "On every node the version comes from the code itself, also without /etc/homepage/versie.",
      "Security headers: Cross-Origin-Opener-Policy added, no version in the Server header any more. Don't set them again in NPM.",
      "CSRF: a request started by another website never goes through any more (Sec-Fetch-Site), on top of the existing header.",
    ],
    instellen: [
      "After the update, on each node: sudo cp /opt/homepage/deploy/nginx-headers.conf /etc/nginx/snippets/homepage-headers.conf && sudo nginx -t && sudo systemctl reload nginx (install.sh does this itself).",
      "In NPM, at the dashboard's proxy host: no add_header lines under Advanced.",
      "Set HOMEPAGE_NPM_IP to NPM's IP (under ClusterForge in the specification), otherwise NPM's IP stays in sessions and audit.",
    ],
  },
  288: {
    titel: "Demo data and translated start screen",
    items: [
      "Demo data to look around first: python -m app.demo creates two pages with made-up services, a week of checks and one tile that is down on an empty installation. The screenshots and the tour in the README were made with it too.",
      "The start screen now follows your language too: greeting, date, the status line, the search field, Notifications and the tiles and only problems buttons.",
    ],
  },
  287: {
    titel: "Installing with Docker",
    items: [
      "New: install with Docker Compose, with images on GHCR (amd64 and arm64) and a one-line install script that creates a .env with a random database password.",
      "About & updates recognises a Docker installation and shows the command docker compose pull && docker compose up -d there instead of the button.",
    ],
  },
  286: {
    titel: "No own addresses in the code any more",
    items: [
      "Preparing the public release: examples use example.com and generic IP addresses, and the terminal title is named after the address you open the dashboard on (root@homepage).",
      "No fixed defaults for your own network any more: the ntfy server (in the window or NTFY_URL from ClusterForge), the ICS address of the calendar in the widget row, and the domain for Certificates and domain (without a setting: the domain of most https tiles).",
    ],
    instellen: [
      "If the calendar card was empty after the update: fill in the ICS address under Settings → Widgets. On ClusterForge ntfy comes from the environment, nothing changes there.",
    ],
  },
  285: {
    titel: "Multilingual: English and Dutch",
    items: [
      "The dashboard now speaks English or Dutch, from translation files (one more language = one more file). Display → Language: your own language, and for the admin the default language of the installation (also for the login screen). A new installation starts in English.",
      "Translated in this first step: the title bar, all menus and About & updates. The other windows follow; until then they are in Dutch.",
    ],
    instellen: [
      "After the update the default language is English. Prefer Dutch: Settings → Display → Language → Default language of this installation = Dutch (or only for yourself at Your language).",
    ],
  },
  284: {
    titel: "About & updates (plugin)",
    items: [
      "Manage → About & updates shows which version is running (version, commit, channel, when built) and the new releases from GitHub with their release notes. You set the repository, the documentation and a Buy me a coffee link there yourself.",
      "Update with one button on a regular installation: first a copy of /etc/homepage and of the database, then the update, and if the homepage is not healthy afterwards, everything goes back to the previous version automatically. On a ClusterForge cluster it says \"Managed by ClusterForge\" and updating keeps happening there.",
    ],
    instellen: [
      "Nothing on ClusterForge. On a regular installation the button appears after updating once with the bootstrap command.",
    ],
  },
  283: {
    titel: "Cloud services per app (API keys and usage plugin)",
    items: [
      "API keys and usage now shows every external service per app (inventory from ClusterForge) and measures eight more: OpenSubtitles (via media), the GitHub limit, Brevo credits, the Docker Hub pull limit, the expiry dates of the certificates, the CrowdSec quota shared with AI-verslag, TMDB and the Anthropic costs. Without a key it says not configured.",
    ],
    instellen: [
      "Later in the key round: Brevo, TMDB and the Anthropic admin key, and the status address of media. Firewall: see the network block in docs/beveiliging.md.",
    ],
  },
  282: {
    titel: "Notifications (ntfy) following the central notification system",
    items: [
      "ntfy only gets the homepage's own notifications now: a new open port or CVE, your IP on a threat list, a certificate from an unknown issuer, an API key that is refused or a quota that is almost used up, a token that expires. ClusterForge reports services that are down, so nothing is doubled any more.",
      "Each notification is a problem with a fixed ID and gets a \"Resolved\" with the same ID. Repeats are bundled (one reminder a day), worse comes right away. Priorities as in the whole homelab: red 4, warning 3, info and Resolved 2.",
      "The daily digest is off by default and, if you turn it on, only contains the own notifications. The window shows the open problems.",
    ],
    instellen: [
      "Nothing: the settings stay. If you still want a daily digest, turn it on in Settings → Notifications (ntfy).",
    ],
  },
  281: {
    titel: "API keys and usage (plugin)",
    items: [
      "New plugin API keys and usage (Infra): per service the key (only the last 4 characters), whether it is valid, usage today and this month against the quota, and the expiry date of the tokens in API management (like Cloudflare). A refused key, an almost used-up quota or a token that is about to expire shows up in the Security card.",
    ],
    instellen: [
      "Nothing: the plugin reads what the other plugins and the token check already keep track of.",
    ],
  },
  280: {
    titel: "Active bans (plugin)",
    items: [
      "Infra → Active bans: how many IP addresses CrowdSec blocks right now, per origin (own detection, community, lists) and scenario, with the newest own bans. Via the local API with a bouncer key: read-only.",
    ],
    instellen: [
      "On your CrowdSec machine create a key with cscli bouncers add homepage-dashboard and fill in the LAPI address and the key at Active bans.",
    ],
  },
  279: {
    titel: "Certificates and domain (plugin)",
    items: [
      "Infra → Certificates and domain: all valid certificates for your domain from the public CT logs (crt.sh), per issuer, with a red notification (also via ntfy) when there is a certificate from an issuer you don't know. The domain's expiry date comes from Health → Domains (RDAP).",
    ],
    instellen: [
      "Check the known issuers in the window. Firewall: crt.sh (443).",
    ],
  },
  278: {
    titel: "Threat feeds (plugin)",
    items: [
      "Infra → Threat feeds: counters from abuse.ch (ThreatFox, URLhaus, Feodo), Spamhaus DROP and the Tor exit list, every 6 hours. If your own public IP is on Feodo, DROP or the Tor list, you get a red notification (also via ntfy).",
    ],
    instellen: [
      "Paste your free Auth-Key from abuse.ch in the Threat feeds window. Firewall: threatfox.abuse.ch, urlhaus-api.abuse.ch, feodotracker.abuse.ch, www.spamhaus.org, check.torproject.org (443).",
    ],
  },
  277: {
    titel: "CVE radar (plugin)",
    items: [
      "Infra → CVE radar: vulnerabilities that are being actively exploited right now (CISA KEV) for the brands you use, with the chance of exploitation (EPSS) and a link to NVD. Twice a day; a new vulnerability for your brands gives a notification, also via ntfy.",
    ],
    instellen: [
      "Choose your brands in the CVE radar window. Firewall: www.cisa.gov and api.first.org (443).",
    ],
  },
  276: {
    titel: "IP reputation (plugin)",
    items: [
      "Type a public IP address in the search field (or open Infra → IP reputation): CrowdSec CTI, AbuseIPDB and GreyNoise say how trustworthy it is, with details and the remaining quota. Each source on or off separately; answers are kept for 24 hours. When a quota is used up, the homepage stops asking that source.",
    ],
    instellen: [
      "⚙ in the IP reputation window: paste your free keys from CrowdSec CTI and AbuseIPDB (GreyNoise optional). Firewall: cti.api.crowdsec.net, api.abuseipdb.com, api.greynoise.io (443).",
    ],
  },
  275: {
    titel: "WAN exposure (plugin)",
    items: [
      "New window Infra → WAN exposure: what Shodan InternetDB knows about your public IP (open ports, CVEs with a link to NVD, tags). Once a day. A new port or CVE gives a notification, also via ntfy. If InternetDB fails, you see the last value marked outdated. New Security card in the widget row.",
    ],
    instellen: [
      "Firewall: allow the homepage nodes to internetdb.shodan.io (443).",
    ],
  },
  274: {
    titel: "Notifications via the central ntfy (plugin)",
    items: [
      "The ntfy notifications now go to the homelab's central ntfy by default (ClusterForge, cluster Mailrelay, topic homepage). ClusterForge can set server, topic and token itself (NTFY_URL, NTFY_TOKEN, NTFY_TOPIC); the token stays hidden. New: minimum priority for single notifications, the same problem at most once an hour, a resolved message, always a link to the dashboard, and the Send test notification button. On/off as the Notifications (ntfy) plugin.",
    ],
    instellen: [
      "ClusterForge sets NTFY_TOKEN for the homepage as soon as the per-app token exists. Until then: Settings → Notifications (ntfy). Subscribe to topic homepage in the ntfy app.",
    ],
  },
  273: {
    titel: "Search: also works when DuckDuckGo refuses the server",
    items: [
      "If DuckDuckGo answers with a bot check, the homepage tries DuckDuckGo Lite and then falls back to Bing and Mojeek automatically (no key). The search window now says that the search engine refuses the server, instead of asking about the firewall.",
    ],
    instellen: [
      "Firewall: also allow the homepage nodes to lite.duckduckgo.com, www.bing.com and www.mojeek.com.",
    ],
  },
  272: {
    titel: "Search via the homepage, like Whoogle (plugin)",
    items: [
      "New plugin Search: the web search bar and ?question search via the homepage itself, with the results in their own window: no tracking, ads or cookies, links without referrer and without utm parameters. Sources (⚙ in the window): DuckDuckGo (default), Brave Search with your own key (encrypted), your SearXNG, and optionally Google. Explained in docs/zoeken.md.",
    ],
    instellen: [
      "Firewall: the homepage nodes to html.duckduckgo.com (and api.search.brave.com if you use Brave).",
    ],
  },
  271: {
    titel: "Cloudflare: CrowdSec worker, routes, Turnstile and DNS",
    items: [
      "The Cloudflare template now also shows the CrowdSec worker: the number of blocked IPs (keys in its KV namespace) on the tile, and in the mini dashboard the blocked IPs with their expiry date, the requests per worker (also the decisions sync worker), the worker routes, your workers, your Turnstile widgets and the number of DNS records. A call that fails, e.g. because kv_namespace is not set yet, is orange and does not show up in Attention as a quota.",
    ],
    instellen: [
      "API management → new API → Cloudflare template (category Cloud), token with the permissions from docs/cloudapps.md; config account, zone_id and kv_namespace.",
    ],
  },
  270: {
    titel: "Monitoring cloud apps: Cloudflare, Brevo, CrowdSec and own sources (plugin)",
    items: [
      "New plugin Cloud apps: templates for Cloudflare (traffic, threats, Workers and KV quotas, per worker also the CrowdSec worker), Brevo (sent, bounces, mails left today) and the CrowdSec Console. A Cloud card in the widget row and an item in Attention as soon as a quota or threshold is reached. Own sources: every API in the Cloud category counts; new are an interval per API (minutes), GraphQL queries on the tile and dates like {today} in a call. Explained in docs/cloudapps.md.",
    ],
    instellen: [
      "API management → new API → Cloudflare, Brevo or CrowdSec template (category Cloud), with a read-only key; link them to a tile.",
    ],
  },
  269: {
    titel: "Install as an app on phone and PC (plugin)",
    items: [
      "New plugin Install app: Settings → Install app puts the dashboard on your phone or PC as an app (own icon, no address bar). If your browser offers it, there is also an app button at the top. On iPhone the window explains how to do it via Safari; it cannot work via http://IP, only via https (your address behind NPM).",
    ],
    instellen: [],
  },
  268: {
    titel: "Guessing icons for new and existing tiles (plugin)",
    items: [
      "New plugin Guess icons: a new tile from NPM gets the icon that matches its name (pve2 → Proxmox, plex-01 → Plex, ...), a ClusterForge cluster tile the icon of what runs in it (e.g. PostgreSQL). In Clean up tiles → guess icons you give all tiles without an icon one in one go (with a version, can be undone).",
    ],
    instellen: [
      "Turn on new tiles from NPM in Clean up tiles → automatically; the cluster tiles already come from ClusterForge by themselves.",
    ],
  },
  267: {
    titel: "Different tiles per Authentik group (plugin)",
    items: [
      "New plugin Tiles per group: in ⚿ Security → users you choose tags per read-only account (tags button). That account, and every Authentik group you map to that account in ⚿ → authentik, then only sees the tiles with one of those tags, on the pages you chose. Status, history and favourites follow. Admins always see everything.",
    ],
    instellen: [
      "Give your tiles tags (e.g. #family), create a read-only account per group, link the Authentik group to it (⚿ → authentik) and choose the tags there.",
    ],
  },
  266: {
    titel: "Web search bar (plugin)",
    items: [
      "New plugin Web search: next to the search field (which searches all your apps, notes, cron jobs and more with Ctrl+K or /) there is a separate search bar for the web. Enter opens your search engine in a new tab; you choose which one (DuckDuckGo, Google, Startpage or your own SearXNG) in Settings → Display. ?question in the regular search field keeps working too.",
    ],
    instellen: [],
  },
  265: {
    titel: "Live status per tile via Zabbix and ClusterForge (plugin)",
    items: [
      "New plugin Live status: Zabbix (the hosts behind a tile) and ClusterForge (the status of a cluster, node or app) colour the tile green or red, also when the tile has no check of its own. If your own check says up but Zabbix or ClusterForge says red, the tile turns red with \"via Zabbix\" or \"via ClusterForge\"; your own down stays down. On/off under Settings → Branding.",
    ],
    instellen: [],
  },
  264: {
    titel: "Widgets: tasks, alarms, backups, NAS, weather and calendar (plugin)",
    items: [
      "New plugin Widgets: a row of cards at the top with running ClusterForge tasks and incidents, open Zabbix alarms, the backup coverage, your NAS disk usage, the weather and your calendar (ICS). Click a card for details; what is not set up yet stays hidden; choose via Settings → Widgets, on/off under Branding.",
    ],
    instellen: [
      "Settings → Widgets: check the calendar address (default http://192.168.40.172:5269/ics) and at NAS put part of the name of the storage in Proxmox.",
    ],
  },
  263: {
    titel: "Branding: logo, name and accent colour (plugins)",
    items: [
      "Settings → Branding: pick an accent colour from the palette, with the colour picker or as R, G and B, with a live preview; set a logo (upload or address) and a name. With the Login screen plugin they appear on the login screen too. Your own login and Log in with Authentik always work, with or without the plugin.",
    ],
    instellen: [
      "After the update: migration 0039 runs automatically.",
    ],
  },
  262: {
    titel: "Cron and daylight saving time",
    items: [
      "A cron job in the hour that is skipped when daylight saving time starts (e.g. 02:30 at the end of March) is expected right after the change, as cron runs it: no more false missed alerts.",
    ],
    instellen: [],
  },
  261: {
    titel: "Attention no longer crashes on the nodes",
    items: [
      "If a node was behind in version, clock or disk, Attention (and the diagnosis) gave an error. Now that item is under homepage. If one check of Attention or one part of the diagnosis fails, the rest still works.",
    ],
    instellen: [],
  },
  260: {
    titel: "2FA code refused because of the clock",
    items: [
      "A refused 2FA code on a node with a wrong clock now says that the clock may be the cause. Ctrl+K → dashboard nodes.",
    ],
    instellen: [],
  },
  259: {
    titel: "Clock, disk and VIP per node",
    items: [
      "Health → homepage itself → nodes shows per node how far the clock is off, the free disk, the load and which node holds the VIP. Attention when a clock is off by more than 30 s or a disk is almost full.",
    ],
    instellen: [
      "Wrong clock on a node: turn on NTP (see docs/clusterforge.md).",
    ],
  },
  258: {
    titel: "Authentik: last check and node",
    items: [
      "⚿ → authentik shows the last daily check of the client secret. A failed login via Authentik names the node on a cluster.",
    ],
    instellen: [
      "Adding or replacing a node: see the runbooks in the README (the same secret.key on every node).",
    ],
  },
  257: {
    titel: "Audit log: node and retention",
    items: [
      "The audit log remembers on which node each request ran (column node on a cluster, also in the CSV), and you choose how long it is kept (30 days to 10 years).",
    ],
    instellen: [],
  },
  256: {
    titel: "Nodes: worker and forget",
    items: [
      "Health → homepage itself → nodes now also shows the worker of each node, and you remove a node that left the cluster with forget.",
    ],
    instellen: [],
  },
  255: {
    titel: "Clearing recent searches",
    items: [
      "The row with recent searches has a clear button.",
    ],
    instellen: [],
  },
  254: {
    titel: "Audit log by date",
    items: [
      "Security → audit log: filter from and to (both included), also in the CSV.",
    ],
    instellen: [],
  },
  253: {
    titel: "Checking the client secret every day",
    items: [
      "Every day the worker asks Authentik whether the client secret is still correct; if not, it shows red in ! Attention. A login with a redirect URI over http shows orange in Attention.",
    ],
    instellen: [],
  },
  252: {
    titel: "Nodes: same version and key",
    items: [
      "Health → homepage itself shows the dashboard's nodes: code, started, secret.key, client secret. A node that was not restarted after an update shows up in ! Attention. Also in the diagnosis file.",
    ],
    instellen: [],
  },
  251: {
    titel: "Client secret on every node",
    items: [
      "Every dashboard node reports at startup which secret.key it has (a fingerprint) and whether it can read the Authentik client secret. Test Authentik now shows the nodes; a difference shows up in ! Attention.",
    ],
    instellen: [],
  },
  250: {
    titel: "Authentik redirect URI always https behind NPM",
    items: [
      "The redirect URI follows X-Forwarded-Proto from NPM, also when the API runs without --proxy-headers (e.g. on a ClusterForge node). If it is http anyway, Test Authentik now warns.",
    ],
    instellen: [],
  },
  249: {
    titel: "Test Authentik now checks the client secret",
    items: [
      "⚿ → authentik → Test Authentik now also asks Authentik whether the client ID and the client secret are correct (without logging in), and says so when the secret is wrong or cannot be read on this node.",
    ],
    instellen: [],
  },
  248: {
    titel: "Attention: ClusterForge sync silent",
    items: [
      "If the ClusterForge sync has not tried anything for two hours (worker silent), it shows up at ! Attention, with a button to health.",
    ],
    instellen: [],
  },
  247: {
    titel: "Copy the address in the tile details",
    items: [
      "Next to a tile's address there is now a copy button.",
    ],
    instellen: [],
  },
  246: {
    titel: "Recent searches",
    items: [
      "With an empty search field you see your last five searches (confirmed with Enter), to click on.",
    ],
    instellen: [],
  },
  245: {
    titel: "Searching and downloading the audit log",
    items: [
      "Security → audit log: filter on IP and user, a who column, click an IP or name to filter on it, and a CSV download with the same filters.",
    ],
    instellen: [],
  },
  244: {
    titel: "Examples for scripts and extensions",
    items: [
      "docs/api.md has a shell script and a piece of JavaScript for a browser extension that reads the state of your tiles.",
    ],
    instellen: [],
  },
  243: {
    titel: "API tokens: rate limit and ETag",
    items: [
      "At most 120 requests per minute per token. A script that asks for the state when nothing changed gets 304 (ETag). Attention reports a token that has not been used for 90 days.",
    ],
    instellen: [],
  },
  242: {
    titel: "Restricting and renewing API tokens",
    items: [
      "An API token can be limited to a few pages, and never sees more than the account itself. Renewing gives a new secret with the same name and lifetime; the old one stops working right away. A name can only be used once per account.",
    ],
    instellen: [],
  },
  241: {
    titel: "Unlinking Authentik really unlinks",
    items: [
      "Whoever unlinks their Authentik account in ⚿ → authentik also logs out the sessions that came in via that account. Your own session with password and 2FA stays.",
    ],
    instellen: [],
  },
  240: {
    titel: "What a token may read",
    items: [
      "docs/api.md lists which addresses an API token may read; a test tries them all. /api/version gave an error with a token, not any more.",
    ],
    instellen: [],
  },
  239: {
    titel: "Everyone's API tokens",
    items: [
      "In ⚿ → API tokens an admin also sees the tokens of other accounts, and can revoke them there too. A new token comes with a curl example to try it right away.",
    ],
    instellen: [],
  },
  238: {
    titel: "API tokens: expiry date and new IP",
    items: [
      "Attention warns a week before an API token expires. A token that comes from another IP gives a notification, like a login from a new IP.",
    ],
    instellen: [],
  },
  237: {
    titel: "Authentik down? Then your own login right away",
    items: [
      "If Authentik does not answer, the login screen no longer sends you to an error page from outside: it says that Authentik is not responding and shows your password and 2FA right away. Attention turns red when no admin can log in without Authentik any more.",
    ],
    instellen: [],
  },
  236: {
    titel: "Quiet hours visible and keyboard shortcuts",
    items: [
      "The notification centre says when quiet hours apply. The keyboard shortcut overview (?) knows the arrows in Ctrl+K, -#tag, is:down and skip to content.",
    ],
    instellen: [],
  },
  235: {
    titel: "Certificate threshold everywhere",
    items: [
      "The certificate badge of the status page, the details and the tile turn orange from the threshold you chose per check.",
    ],
    instellen: [],
  },
  234: {
    titel: "Authentik group to an admin",
    items: [
      "Attention warns when a group in Authentik points to an admin account: everyone in that group then gets in as that admin.",
    ],
    instellen: [],
  },
  233: {
    titel: "API tokens for extensions and scripts",
    items: [
      "In ⚿ → API tokens you create a token for a browser extension or script: without Authentik and without a 2FA app. A token can only read what a viewer sees, and expires on account recovery.",
    ],
    instellen: [],
  },
  232: {
    titel: "Keyboard and screen reader",
    items: [
      "Arrows in Ctrl+K (↓ to the results, Escape back), a \"skip to content\" link on the first Tab, and a screen reader hears which tile goes down or recovers.",
    ],
    instellen: [],
  },
  231: {
    titel: "Authentik is an addition",
    items: [
      "Forward auth via NPM no longer links an Authentik name to an account with the same name by itself: only what you link. You link a refused name in ⚿ → forward auth with one button. Your own password with 2FA always keeps working; on the login screen it is no longer an emergency route.",
    ],
    instellen: [
      "If you already came in via forward auth with the same name, that link was recorded during the update. Check ⚿ → forward auth.",
    ],
  },
  230: {
    titel: "Certificate threshold per tile",
    items: [
      "Per check you choose how many days before the certificate expires you get a notification (4 to 90, default 14).",
    ],
    instellen: [],
  },
  229: {
    titel: "Quiet hours",
    items: [
      "At ntfy you choose hours in which only red comes right away (an outage and its recovery); orange waits for the summary. Notifications on your phone (Web Push) follow the same hours.",
    ],
    instellen: [
      "Settings → ntfy → quiet hours (off by default).",
    ],
  },
  228: {
    titel: "ClusterForge and the status page",
    items: [
      "ClusterForge node tiles get #restart or #updates when ClusterForge reports it. During an outage it also shows in the title of the /status tab.",
    ],
    instellen: [],
  },
  227: {
    titel: "Authentik: tokens that never expire",
    items: [
      "The Authentik mini dashboard shows API tokens and app passwords without an expiry date.",
    ],
    instellen: [
      "The token needs the view_token permission.",
    ],
  },
  226: {
    titel: "homepage.dev bookmarks and Dashy export",
    items: [
      "Import now also knows homepage.dev's bookmarks.yaml. In edit mode you export everything as Dashy's conf.yml.",
    ],
    instellen: [],
  },
  225: {
    titel: "Searching by state",
    items: [
      "In Ctrl+K, is:down, is:up, is:onderhoud, is:pauze and is:zondercheck find the tiles in that state (maintenance, paused, without check), also combined with #tag. Type help for all search tips.",
    ],
    instellen: [],
  },
  224: {
    titel: "ClusterForge role and the status page",
    items: [
      "ClusterForge node tiles get their role as a tag (e.g. #primary), which moves along after a failover. In the status page settings you can also untick the tiles of a tag in one go.",
    ],
    instellen: [],
  },
  223: {
    titel: "Authentik: apps open to everyone",
    items: [
      "The Authentik mini dashboard shows applications without a policy, group or user bound to them: every user may enter those.",
    ],
    instellen: [
      "The token needs the view_policybinding permission (see docs/authentik.md).",
    ],
  },
  222: {
    titel: "Homer as a source",
    items: [
      "Import now also knows Homer's config.yml: groups, tiles, subtitle, tag and Ping cards as a check.",
    ],
    instellen: [],
  },
  221: {
    titel: "Managing tags",
    items: [
      "Search for exactly one #tag (Ctrl+K) and rename the tag, remove it or export only those tiles, for all tiles in one go. With -#tag you exclude a tag: #media -#test.",
    ],
    instellen: [],
  },
  220: {
    titel: "ClusterForge environment and Authentik providers",
    items: [
      "ClusterForge tiles also get their cluster's environment as a tag (e.g. #prod). The Authentik mini dashboard shows providers that are not attached to any application.",
    ],
    instellen: [],
  },
  219: {
    titel: "Glance and the status page per tag",
    items: [
      "Import now also knows Glance's glance.yml (monitor and bookmarks widgets). In the status page settings you choose all tiles with a tag in one go.",
    ],
    instellen: [],
  },
  218: {
    titel: "Restore with an overview",
    items: [
      "The question when restoring a version now shows what changes compared to now: tiles that come back, disappear or get another name.",
    ],
    instellen: [],
  },
  217: {
    titel: "Maintenance per tag",
    items: [
      "Search for exactly one #tag and put all those tiles in maintenance in one go (30 min to 1 day, or stop). Type a tag with a space as #media_server.",
    ],
    instellen: [],
  },
  216: {
    titel: "Case-sensitive keyword, Authentik blueprints",
    items: [
      "An HTTP check with a keyword can now be case-sensitive (like Uptime Kuma; the Kuma import turns it on). The Authentik mini dashboard shows blueprints with an error.",
    ],
    instellen: [],
  },
  215: {
    titel: "Moving from Homarr",
    items: [
      "Import now also knows the config of a Homarr board (JSON): every category becomes a group, with link, icon and status check. A tile from an old export is no longer silently managed by ClusterForge.",
    ],
    instellen: [],
  },
  214: {
    titel: "All tags at a glance",
    items: [
      "Type just # in the search field: all tags with their number of tiles; click one to search for it. Clicking a tag in the details also searches for it right away. ClusterForge tiles also get the tags their node has in ClusterForge.",
    ],
    instellen: [],
  },
  213: {
    titel: "What changed?",
    items: [
      "In Versions (edit mode), what? at each version shows what changed compared to the previous one: tiles added, removed, renamed or moved, another URL, check or tags.",
    ],
    instellen: [],
  },
  212: {
    titel: "Authentik: logging in as someone else",
    items: [
      "The Authentik mini dashboard now also shows who logged in as someone else and errors in a policy or property mapping, under suspicious and errors (24 hours).",
    ],
    instellen: [],
  },
  211: {
    titel: "Ping with larger packets",
    items: [
      "A ping check can send larger packets (Packet size, like ping -s), to spot an MTU problem on a VPN or tunnel. The Kuma import takes over the packet size, the number of pings and the port of a DNS monitor.",
    ],
    instellen: [],
  },
  210: {
    titel: "Tags from Kuma, Dashy and ClusterForge",
    items: [
      "An import from Uptime Kuma or Dashy brings the tags along (see the preview). ClusterForge tiles get the tags clusterforge and those of their cluster: #clusterforge shows them all.",
    ],
    instellen: [],
  },
  209: {
    titel: "Tags on tiles",
    items: [
      "Give a tile tags (media, critical, basement) in the form and search for them with #media in the search field or with Ctrl+K. The tags show in the details, come along when duplicating, exporting and importing, and never go to the status page.",
    ],
    instellen: [],
  },
  208: {
    titel: "Authentik: suspicious requests",
    items: [
      "The mini dashboard of the Authentik tile shows suspicious requests, configuration errors and exceptions of the last 24 hours, in orange.",
    ],
    instellen: [],
  },
  207: {
    titel: "Bypass the cache",
    items: [
      "A checkbox at an HTTP check: a random ?_cb= after the address, so Cloudflare or a proxy does not serve an old page while the app is down.",
    ],
    instellen: [],
  },
  206: {
    titel: "More from an Uptime Kuma backup",
    items: [
      "From an HTTP monitor, body, headers, timeout, do not follow redirects, retry faster when in doubt and reminders now come along too. What does not come along (authentication, headers with a secret) shows in orange in the preview.",
    ],
    instellen: [],
  },
  205: {
    titel: "Every HTTP method",
    items: [
      "An HTTP check can now also do PUT, PATCH, DELETE and OPTIONS, with a body for POST, PUT, PATCH and DELETE.",
    ],
    instellen: [],
  },
  204: {
    titel: "JSON path like Uptime Kuma",
    items: [
      "The JSON field of an HTTP check can now also be written like Uptime Kuma and Gatus: $.status.health, items[0].name. A json-query monitor from Kuma brings the path and the expected value along.",
    ],
    instellen: [],
  },
  203: {
    titel: "Check types in groups",
    items: [
      "The list of check types in the form is now grouped: web, network, databases, messaging, games and devices, other.",
    ],
    instellen: [],
  },
  202: {
    titel: "Kuma import: game servers",
    items: [
      "A GameDig monitor from Kuma for a Source game (Counter-Strike, TF2, Rust, Valheim, ...) becomes a game server check.",
    ],
    instellen: [],
  },
  201: {
    titel: "SNMP v1",
    items: [
      "The SNMP check can also speak v1, for old printers and UPSes.",
    ],
    instellen: [],
  },
  200: {
    titel: "Badges like Uptime Kuma",
    items: [
      "A new badge with the number of days a tile's certificate is still valid. Uptime badges also over 7 or 30 days (?dagen=), the ping badge over 24 hours (?uur=24), and an own text on every badge (?label=).",
    ],
    instellen: [],
  },
  199: {
    titel: "Explained per protocol",
    items: [
      "Below the check type it now says per protocol what the dashboard asks and when the tile is healthy. Also in docs/checks.md, under Per protocol.",
    ],
    instellen: [],
  },
  198: {
    titel: "Kuma import: more types",
    items: [
      "SQL Server, RabbitMQ, Kafka, SNMP (with community and OID), SMTP and Steam game servers now come along from a Kuma backup as checks too.",
    ],
    instellen: [],
  },
  197: {
    titel: "Game server and SNMP",
    items: [
      "Two checks over UDP: a Steam/Source game server (players and map on the tile) and SNMP v2c (the uptime, or an own OID with an expected value). The SNMP community does not go into an export.",
    ],
    instellen: [],
  },
  196: {
    titel: "Kafka check",
    items: [
      "New check type kafka: the broker answers ApiVersions.",
    ],
    instellen: [],
  },
  195: {
    titel: "SQL Server check",
    items: [
      "New check type sqlserver: the server answers PRELOGIN, and the version (e.g. SQL Server 2022) shows on the tile.",
    ],
    instellen: [],
  },
  194: {
    titel: "RabbitMQ check",
    items: [
      "New check type rabbitmq: the broker answers AMQP, and product and version show on the tile.",
    ],
    instellen: [],
  },
  193: {
    titel: "DNS: SRV, CAA, PTR and SOA",
    items: [
      "The DNS check now also knows SRV (e.g. _sip._tcp), CAA (who may issue certificates), PTR (an IP back to a name) and SOA.",
    ],
    instellen: [],
  },
  192: {
    titel: "Response time on the status page",
    items: [
      "Turn on 'show response time' in the status page settings, and every tile gets the average response time of the last 24 hours.",
    ],
    instellen: [
      "Status page settings: show response time (optional)",
    ],
  },
  191: {
    titel: "Clear certificate errors",
    items: [
      "Redis, MQTT and wss:// with TLS show a clear error for an invalid or self-signed certificate instead of a technical message.",
    ],
    instellen: [],
  },
  190: {
    titel: "Kuma import: notifications per monitor",
    items: [
      "When importing from Uptime Kuma the notifications per monitor come along: ntfy becomes notify via ntfy, a webhook becomes the check's webhook.",
    ],
    instellen: [],
  },
  189: {
    titel: "MongoDB check",
    items: [
      "New check type mongodb: asks the server hello and shows the role (primary or secondary) for a replica set. A server that asks for a login counts as reachable.",
    ],
    instellen: [],
  },
  188: {
    titel: "Webhooks per check: safer and visible",
    items: [
      "If a tile's webhook fails, you see the error in the tile's details and after an hour in Attention. A webhook to link-local or to the dashboard itself is refused, also when the name points there. A slow webhook no longer holds up the other tiles.",
    ],
    instellen: [],
  },
  187: {
    titel: "Inverted check and configuration errors",
    items: [
      "An inverted check (up = down) no longer turns a configuration error, like a missing target or a wrong port, green: it stays red.",
    ],
    instellen: [],
  },
  186: {
    titel: "Icons in the preview",
    items: [
      "The preview of an import shows the icon of each tile, so you see right away whether it is right.",
    ],
    instellen: [],
  },
  185: {
    titel: "Searching in the preview of an import",
    items: [
      "For an import with more than 15 tiles there is a search field above the preview (by name, check or group). What you untick stays unticked when you clear the search.",
    ],
    instellen: [],
  },
  184: {
    titel: "Every export in the audit log",
    items: [
      "Every export (everything, one page or homepage.dev) is now in the audit log (⚿ → audit log, filter exports): who, when and from which IP.",
    ],
    instellen: [],
  },
  183: {
    titel: "Exporting for homepage.dev",
    items: [
      "In edit mode, export homepage.dev converts all pages to a homepage.dev services.yaml, to share tiles. An HTTP check becomes siteMonitor, a ping check ping; integrations and secrets do not come along.",
    ],
    instellen: [],
  },
  182: {
    titel: "ClusterForge: open incidents in Attention",
    items: [
      "If a cluster in ClusterForge has an open incident of level high or critical, it shows in red in ! Attention, with the count. A click opens the cluster tile.",
    ],
    instellen: [],
  },
  181: {
    titel: "Authentik: accounts without a second factor",
    items: [
      "The Authentik mini dashboard shows which active accounts have no second factor (TOTP, passkey, Duo, SMS or email), admins first. Red when an admin has none.",
    ],
    instellen: [
      "The token of the Authentik tile must be allowed to see the authenticators (view_totpdevice, view_webauthndevice, ...): see docs/authentik.md.",
    ],
  },
  180: {
    titel: "Checks like Uptime Kuma: databases, MQTT, websocket, Minecraft",
    items: [
      "New check types: Redis, PostgreSQL, MySQL/MariaDB, MQTT, a websocket and a Minecraft server (with the number of players on the tile). Without a password: a server that asks for a login is running.",
      "Inverted: a check that is healthy when it fails, e.g. a port that must stay closed.",
      "Next to each uptime percentage in a tile's details there is now also the average response time.",
      "Notifications per check: \"also via ntfy right away\", and an own webhook (Discord, Slack, Home Assistant) with a test button.",
      "An Uptime Kuma backup now brings those types along too, and \"upside down\" becomes inverted.",
    ],
    instellen: [
      "A check on a database or broker on another VLAN: allow the container to that port in OPNsense (net → firewall shows the rule).",
    ],
  },
  179: {
    titel: "ClusterForge: unprotected nodes in Attention",
    items: [
      "If ClusterForge's security overview (SOC) reports nodes without protection (no CrowdSec or firewall), it shows in ! Attention, with how many are protected.",
    ],
    instellen: [],
  },
  178: {
    titel: "Authentik: the mini dashboard opens faster",
    items: [
      "The mini dashboard of the Authentik tile now asks Authentik its questions at the same time (at most 4), instead of about ten one after another. The window opens a lot faster.",
    ],
    instellen: [],
  },
  177: {
    titel: "Authentik: admins and forgotten accounts",
    items: [
      "The mini dashboard of the Authentik tile shows who is an admin (with the last login), and which active accounts have not logged in for 90 days or never. A forgotten account is a risk: disable it in Authentik. Service accounts don't count.",
    ],
    instellen: [],
  },
  176: {
    titel: "To the new page after importing",
    items: [
      "After an import the dashboard jumps to the page where the tiles went, so you see right away what was added.",
    ],
    instellen: [],
  },
  175: {
    titel: "Importing without duplicates",
    items: [
      "The preview of the import window marks tiles that are already on the dashboard (same address or check target) with \"already exists\" and unticks them. That way a second import makes no duplicates.",
    ],
    instellen: [],
  },
  174: {
    titel: "Importing bookmarks",
    items: [
      "The import window also reads the bookmarks HTML file that Firefox, Chrome and Edge export: every folder becomes a group (with its path, e.g. Bookmarks bar / Homelab), every bookmark a tile. Only http and https addresses.",
    ],
    instellen: [],
  },
  173: {
    titel: "Importing: untick a whole group",
    items: [
      "The preview of the import window also has a checkbox at each group: it turns all its tiles off or on in one go. If only some are on, the checkbox shows it.",
    ],
    instellen: [],
  },
  172: {
    titel: "ClusterForge: notification when security changes",
    items: [
      "If ClusterForge's security level (SOC) rises to elevated or critical, or drops again, you get a notification with the reason. Critical, and back from critical, also comes to your phone.",
    ],
    instellen: [],
  },
  171: {
    titel: "Authentik: failed tasks",
    items: [
      "The mini dashboard of the Authentik tile shows the system tasks that failed (an LDAP sync, an outpost update, the cleanup, ...), in orange, with when and the last message. For new and older versions of Authentik.",
    ],
    instellen: [],
  },
  170: {
    titel: "Exporting one page",
    items: [
      "In edit mode, next to export there is an export page button: only the page that is open, as YAML. Importing puts it back as a new page, also on another dashboard. Secrets do not come along.",
    ],
    instellen: [],
  },
  169: {
    titel: "Importing from Dashy",
    items: [
      "The import window also reads Dashy's conf.yml: every section becomes a group, every item a tile (subItems too). If statusCheck is on, the tile gets an HTTP check (with statusCheckUrl, own certificate and extra status codes). Icons hl-, si-, mdi- and sh- come along.",
    ],
    instellen: [],
  },
  168: {
    titel: "Importing: choose what comes along",
    items: [
      "The preview of the import window has a checkbox at each tile. What you untick does not come along; neither does a group that becomes empty because of it. Handy with an Uptime Kuma backup with monitors you no longer need here.",
    ],
    instellen: [],
  },
  167: {
    titel: "Uptime Kuma: JSON query and browser too",
    items: [
      "Uptime Kuma monitors of the type HTTP(s) - Json Query or Browser Engine become a regular HTTP check on the same address when importing, instead of a tile without a check. A test now runs every Kuma type through the import.",
    ],
    instellen: [],
  },
  166: {
    titel: "Authentik: which permissions the token needs",
    items: [
      "docs/authentik.md has a table: which permission the API token needs for which part of the tile. If the token may not see the outposts, only that part drops out; the whole tile used to turn red.",
    ],
    instellen: [],
  },
  165: {
    titel: "Importing: a limit",
    items: [
      "One import may have at most 2000 tiles, 300 groups and 50 pages. If the file is larger, the import window says so right away; split it then. YAML with aliases that repeat themselves or thousands of times also stops right away.",
    ],
    instellen: [],
  },
  164: {
    titel: "Importing: drop the file in",
    items: [
      "In the import window you can drop a file (services.yaml, an export or the Uptime Kuma backup) on the text box, instead of choosing a file first.",
    ],
    instellen: [],
  },
  163: {
    titel: "ClusterForge: security in Attention",
    items: [
      "If ClusterForge's security overview (SOC) is at elevated or critical, you see it in ! Attention, with the reason. Watchful stays quiet. The ClusterForge tile the dashboard manages must be allowed to see the SOC.",
    ],
    instellen: [],
  },
  162: {
    titel: "Authentik: failed logins per IP",
    items: [
      "The mini dashboard of the Authentik tile counts the failed logins of the last 24 hours per IP (the 5 largest), with the names that were tried. So you see whether it is one address that keeps trying.",
    ],
    instellen: [],
  },
  161: {
    titel: "Authentik: who came in last",
    items: [
      "The mini dashboard of the Authentik tile also shows the last 10 successful logins: who, when and from which IP. A login at an odd hour or from an odd address stands out.",
    ],
    instellen: [],
  },
  160: {
    titel: "Importing: a preview first",
    items: [
      "When importing (Manage → Edit dashboard → import), Preview first shows which tiles will come, with which check, and which monitors come along without a check and why. Nothing is saved yet. Handy with an Uptime Kuma backup.",
    ],
    instellen: [],
  },
  159: {
    titel: "Authentik: the apps behind the login",
    items: [
      "The mini dashboard of the Authentik tile shows the applications in Authentik: name (click to open them), the provider type and its name. An application without a provider shows in orange.",
    ],
    instellen: [
      "The API token must be allowed to see the applications (view_application permission). An admin already can.",
    ],
  },
  158: {
    titel: "ClusterForge: the nodes of a cluster",
    items: [
      "The mini dashboard of a cluster tile now also shows the nodes of that cluster: online, status, role, updates and whether a restart is needed, with a link to the node in ClusterForge.",
    ],
    instellen: [],
  },
  157: {
    titel: "Authentik: certificates that expire",
    items: [
      "The certificates in Authentik (outposts, SAML, OIDC) are now in Token expiry too: if one expires within 30 days, it comes to Attention. The mini dashboard of the Authentik tile shows the certificate that expires first.",
    ],
    instellen: [
      "The API token must be allowed to see the certificates (view_certificatekeypair permission). An admin already can.",
    ],
  },
  156: {
    titel: "Authentik: the last failed logins",
    items: [
      "The mini dashboard of the Authentik tile shows the last 10 failed logins: when, which name was typed and from which IP. So you see whether a red tile is an attack or someone who forgot their password.",
    ],
    instellen: [],
  },
  155: {
    titel: "Authentik: threshold for failed logins",
    items: [
      "The Authentik tile turns red from 25 failed logins in 24 hours, because that can be an attack. The check (API of the tile) turns red too, so you get a notification. Below that it stays orange. You set the threshold with failed_err at the API.",
    ],
    instellen: [],
  },
  154: {
    titel: "ClusterForge: a VIP that keeps switching",
    items: [
      "If a cluster's VIP switches node 3 times or more in 24 hours, it shows in Attention, with the nodes involved. A single failover stays a regular notification.",
    ],
    instellen: [],
  },
  153: {
    titel: "History as CSV",
    items: [
      "In a tile's details there is a CSV link next to the period. It downloads the individual checks of that period (up to 30 days) with time, status, ms, HTTP code, maintenance and error, to open in a spreadsheet.",
    ],
    instellen: [],
  },
  152: {
    titel: "Check: an expected header",
    items: [
      "An HTTP check can now also verify that a header in the response contains a value, for example server contains nginx. Without a value the header just has to be there. You find it at edit → Monitoring.",
    ],
    instellen: [],
  },
  151: {
    titel: "Permissions-Policy",
    items: [
      "nginx now also sends a Permissions-Policy: no script on the dashboard can ask for your camera, microphone, location or USB any more. The dashboard does not use them itself.",
    ],
    instellen: [
      "After the update: sudo cp deploy/nginx-headers.conf /etc/nginx/snippets/homepage-headers.conf && sudo nginx -t && sudo systemctl reload nginx.",
    ],
  },
  150: {
    titel: "Importing Uptime Kuma",
    items: [
      "The import window (Manage → Edit dashboard → import) now also accepts the Uptime Kuma backup (JSON). Every monitor becomes a tile with the same check: http, keyword, port, ping, DNS and push. Groups from Kuma become groups, on a new page \"Uptime Kuma\". A push check gets a new address, which you find in the tile's details. Types that don't exist here become plain links.",
    ],
    instellen: [
      "In Uptime Kuma: Settings → Backup → Export (JSON). After importing: replace Kuma's push addresses in your scripts with the ones from the tiles' details.",
    ],
  },
  149: {
    titel: "Templates: Speedtest Tracker, Gitea/Forgejo, Vaultwarden",
    items: [
      "Three new templates in API management (and at ⚡ recognise tiles). Speedtest Tracker shows the last download, upload and ping (orange from 50 ms, red from 150 ms). Gitea and Forgejo show your repos and open issues, with the version in the mini dashboard. Vaultwarden shows whether /alive answers, without a key, with the version.",
    ],
    instellen: [
      "Speedtest Tracker: create an API token with read permissions (Settings → API Tokens). Gitea/Forgejo: an access token with read:repository.",
    ],
  },
  148: {
    titel: "ClusterForge: last failovers",
    items: [
      "The mini dashboard of a cluster tile shows the last 10 failovers: when, which VIP, and from which node to which.",
    ],
    instellen: [],
  },
  147: {
    titel: "Authentik in Token expiry",
    items: [
      "The Authentik API token is now in Token expiry too: Attention shows it 30 days before it expires, and you get a notification 14 days ahead.",
    ],
    instellen: [
      "At your Authentik API in API management, fill in the setting token_identifier: the Identifier of the token (Directory → Tokens and App passwords).",
    ],
  },
  146: {
    titel: "Duplicating a tile",
    items: [
      "A tile's details have ⧉ duplicate. It makes a copy in the same group, with the same check, API and settings and \"(copy)\" after the name. The push address, the history and the notes do not come along, and a copy of a ClusterForge tile is a regular tile.",
    ],
    instellen: [],
  },
  145: {
    titel: "Ping with packet loss",
    items: [
      "A ping check now sends 3 packets (adjustable from 1 to 10). The tile shows the average, and from 50 % loss (adjustable) the orange label \"loss\". It is only down when not a single answer comes back.",
    ],
    instellen: [],
  },
  144: {
    titel: "Integrations guide",
    items: [
      "New guide docs/integraties.md: per tile type (Proxmox, NPM, Authentik, ClusterForge, calendar, ...) what it shows, which template in API management goes with it and which settings and keys it needs.",
    ],
    instellen: [],
  },
  143: {
    titel: "Keyboard shortcuts with ?",
    items: [
      "Press ? (not in a text field) for an overview of the dashboard's keyboard shortcuts.",
    ],
    instellen: [],
  },
  142: {
    titel: "ClusterForge: failover reported",
    items: [
      "If a cluster's VIP moves to another node, ClusterForge management reports it (orange, with the previous and the new node) and it shows on the timeline.",
    ],
    instellen: [],
  },
  141: {
    titel: "Check: slow",
    items: [
      "At a check (HTTP, TCP, ping or DNS) you can now set a threshold in ms. If the check is slower, the tile gets the orange label slow, without going down and without a notification.",
    ],
    instellen: [
      "Optional: ✎ edit → Monitoring → Slow above (ms).",
    ],
  },
  140: {
    titel: "DNS check: CNAME, MX, TXT and NS",
    items: [
      "A DNS check can now also check CNAME, MX, TXT and NS records, with an expected answer: e.g. whether your SPF record (TXT contains v=spf1) or your mail server (MX) is still there, like Uptime Kuma's DNS monitor.",
    ],
    instellen: [],
  },
  139: {
    titel: "Authentik on a tile",
    items: [
      "New integration authentik: the version (orange if there is a newer one), active users and the logins and failed logins of the last 24 hours. The mini dashboard also shows the workers and per outpost whether it is connected. The check turns red when an outpost drops out or no worker is running.",
    ],
    instellen: [
      "In Authentik: Directory → Tokens and App passwords → Create, type API Token. Here: api → + API → Authentik template, with Authentik's address and that token. Make a tile with it and set the check to API of the tile.",
    ],
  },
  138: {
    titel: "Calendar: several feeds in one tile",
    items: [
      "A calendar tile (ICS) can now show more than one feed, e.g. your own calendar and Sonarr's or Radarr's, together in one list. The mini dashboard gets a calendar column with its own colour per feed. If an extra feed fails, the rest stays with an orange warning.",
    ],
    instellen: [
      "Optional, at the calendar tile: feeds = extra addresses, one per line as name = url (the key in the url, e.g. ?apikey=...), and name = the name of the first feed.",
    ],
  },
  137: {
    titel: "Checks guide",
    items: [
      "New guide docs/checks.md: which check to choose, the options of HTTP, TCP with TLS and STARTTLS, certificates, when a tile goes down, push checks, checks without DNS and replacing Uptime Kuma.",
    ],
    instellen: [],
  },
  136: {
    titel: "Status page: uptime over 30 days",
    items: [
      "The public status page now also shows the uptime over 30 days per tile, next to 24 hours and 7 days.",
    ],
    instellen: [],
  },
  135: {
    titel: "ClusterForge: which tiles were added or removed",
    items: [
      "The notification after a round of ClusterForge management and the management window itself now name the tiles that were added and removed, not just how many.",
    ],
    instellen: [],
  },
  134: {
    titel: "Test a check now",
    items: [
      "At edit → Monitoring there is now \"test now\": the check (HTTP, TCP, ping or DNS) runs once with what is filled in, without saving, and says right away whether it works, how fast, and why not.",
    ],
    instellen: [],
  },
  133: {
    titel: "Check: STARTTLS for mail",
    items: [
      "A TCP check with TLS can now do STARTTLS first: SMTP (587), IMAP (143) or POP3 (110). That way you also check a mail server that only starts TLS after the greeting, with the expiry date of its certificate.",
    ],
    instellen: [],
  },
  132: {
    titel: "The dashboard loads faster",
    items: [
      "The dashboard's first load is a third smaller (66 instead of 92 kB compressed): the text of \"what's new\" only loads when there is something new to show.",
    ],
    instellen: [],
  },
  131: {
    titel: "Backups guide",
    items: [
      "New guide docs/backups.md: is every VM and CT covered, do the backups succeed, a second PBS with sync, the restore test, and the backup of the dashboard itself, with what to do when there are problems.",
    ],
    instellen: [],
  },
  130: {
    titel: "Check: TCP with TLS",
    items: [
      "A TCP check can now do TLS too: for LDAPS, SMTPS, IMAPS and the like it checks whether the handshake succeeds, whether the certificate is valid (or not, if you ignore certificate errors) and how long it is still valid. As with HTTPS you get a notification when it is about to expire. Checking by IP? Then fill in the name on the certificate.",
    ],
    instellen: [],
  },
  129: {
    titel: "ClusterForge: clusters right away via ntfy",
    items: [
      "In ClusterForge management you choose at \"right away via ntfy\" whether outages of a cluster (or of a node too) come via ntfy right away instead of only in the daily summary. What you called critical yourself in Settings → ntfy stays.",
    ],
    instellen: [],
  },
  128: {
    titel: "Status page in light too",
    items: [
      "The public status page follows the visitor's system theme: whoever has a light theme gets a light page. The dashboard itself stays dark.",
    ],
    instellen: [],
  },
  127: {
    titel: "Viewers: only chosen pages",
    items: [
      "Under ⚿ → users you choose with the pages button which pages a read-only account sees, also an account for an Authentik group. Nothing ticked is all pages. Status, history and favourites follow.",
      "A viewer no longer gets an error message or note from a tile's status (they could contain addresses).",
    ],
    instellen: [],
  },
  126: {
    titel: "ClusterForge: which tiles would go away",
    items: [
      "If the safety brake of ClusterForge management holds tiles back (more than half would go away at once), management and the notification now show which tiles they are. So you know what \"sync now\" removes.",
    ],
    instellen: [],
  },
  125: {
    titel: "Status page: planned maintenance ahead",
    items: [
      "The public status page now shows the planned maintenance of the coming 7 days (from Manage → Planned maintenance) for the tiles on it, from when to when. The name of the window is not shown.",
    ],
    instellen: [],
  },
  124: {
    titel: "The dashboard not in search engines",
    items: [
      "The login page, the dashboard and the whole API now ask search engines not to index anything (noindex), not only the public status page. /status still follows the setting \"may appear in search engines\".",
    ],
    instellen: [],
  },
  123: {
    titel: "Search field: search the web when nothing is found",
    items: [
      "If the search field finds nothing in the dashboard, there is a button to search the web with your search engine right away, and the tip that ?question does that too.",
    ],
    instellen: [],
  },
  122: {
    titel: "Display opens faster",
    items: [
      "The Display window now loads the background, the theme, clock and weather and the search engine at the same time instead of one after another.",
    ],
    instellen: [],
  },
  121: {
    titel: "Status page: explanation for an outage",
    items: [
      "In the window of the public status page you can now add a short explanation to an outage of the last week (\"disk replaced, working again\"). It shows on /status under the outage and in the feed, like Uptime Kuma's incidents.",
    ],
    instellen: [],
  },
  120: {
    titel: "ClusterForge: test the token in API management",
    items: [
      "In API management, \"test connection\" at an API of type ClusterForge now says which clusters the token sees and how many nodes, like \"test token\" in management. Also when management is off.",
    ],
    instellen: [],
  },
  119: {
    titel: "Session via a group: how long",
    items: [
      "Under ⚿ → authentik you choose how long a session lasts for someone who comes in via an Authentik group without an own account: like any session, or 1, 7 or 30 days. After that the person has to go through Authentik again. Making it shorter also applies to whoever is already in.",
    ],
    instellen: [],
  },
  118: {
    titel: "Fix: maintenance from ClusterForge without a shifting end time",
    items: [
      "A tile that ClusterForge puts in maintenance now shows \"maintenance (ClusterForge)\" instead of an end time that moved every 5 minutes, and the status page shows no end time for it.",
    ],
    instellen: [],
  },
  117: {
    titel: "Notifications guide",
    items: [
      "New guide docs/meldingen.md: the notification centre, web push on your phone, ntfy, how to get fewer notifications, and a table of what ends up where.",
    ],
    instellen: [],
  },
  116: {
    titel: "Smaller over the wire",
    items: [
      "nginx now also compresses behind NPM (gzip_proxied), and the status page feed too. API answers are smaller that way, especially on the phone.",
    ],
    instellen: [],
  },
  115: {
    titel: "Status page not in search engines",
    items: [
      "The public status page, the badges and the feed now ask search engines not to index them. If you do want /status to be findable, tick \"may appear in search engines\" at Settings → Public status page.",
    ],
    instellen: [],
  },
  114: {
    titel: "Status page: sections",
    items: [
      "On the public status page you can now put the tiles in sections (e.g. Media, Home), with a heading above them, like the groups in Uptime Kuma. Settings → Public status page → section next to the name.",
    ],
    instellen: [],
  },
  113: {
    titel: "Choosing a search engine",
    items: [
      "At Settings → Display you now choose which search engine ?question in the search field uses: DuckDuckGo (default), Google, Startpage, or your own SearXNG.",
    ],
    instellen: [],
  },
  112: {
    titel: "Weather: search a place by name",
    items: [
      "At Settings → Display → Clock and weather you now search the place by name (e.g. Ghent) instead of looking up the coordinates. Only that name goes to Open-Meteo, and only when you press search.",
    ],
    instellen: [
      "If OPNsense limits the container's outgoing traffic: also allow geocoding-api.open-meteo.com:443.",
    ],
  },
  111: {
    titel: "Who already came in via a group",
    items: [
      "Under ⚿ → authentik it now shows who came in via an Authentik group without an own account: name, group, account, when and from which IP. With \"forget\" you get a notification again at that name's next login.",
    ],
    instellen: [],
  },
  110: {
    titel: "Maintenance from ClusterForge on the tile",
    items: [
      "If a node is in maintenance in ClusterForge, its tile in the dashboard is in maintenance too: no alarm, and orange on the status page. When the maintenance stops in ClusterForge, it stops on the tile too. Maintenance you set on that tile yourself stays yours.",
    ],
    instellen: [],
  },
  109: {
    titel: "Status page guide",
    items: [
      "New guide docs/statuspagina.md: turning it on, tiles and names, the message, the badges, the feed, what never appears on it and the exception in NPM. The status page window now also mentions /assets/ for that exception: without it the page does not load from outside.",
    ],
    instellen: [
      "If Authentik is the forward auth for the dashboard and /status must work from outside: check whether /assets/ is in the exception in NPM (see the guide).",
    ],
  },
  108: {
    titel: "Main screen measured",
    items: [
      "The dashboard now measures how long each part of the main screen takes (status, tiles, updates, ...). The diagnosis (! → diagnosis ↓) shows the last, average and highest duration per part, slowest first; a part that takes longer than 2 seconds goes to the log.",
    ],
    instellen: [],
  },
  107: {
    titel: "ClusterForge: test the token",
    items: [
      "In management by ClusterForge (mini dashboard of the ClusterForge tile), \"test token\" says which clusters the token sees and whether the nodes work. Nothing changes, not in ClusterForge either.",
    ],
    instellen: [],
  },
  106: {
    titel: "Weather: today's min/max and chance of rain",
    items: [
      "The weather at the top now also shows today's lowest and highest temperature and the chance of rain, from the same request to Open-Meteo.",
    ],
    instellen: [],
  },
  105: {
    titel: "Searching the web from the search field",
    items: [
      "If you start your search in the search field with a question mark (?homelab dashboard), Enter opens DuckDuckGo with the rest in a new tab. Until you press Enter, nothing goes out.",
    ],
    instellen: [],
  },
  104: {
    titel: "Status page as a feed",
    items: [
      "The outages of the public status page (and the message at the top) are now also in an Atom feed at /api/openbaar/status.atom, to follow in a feed reader. Same rules as the page: only the chosen tiles, with their name there.",
    ],
    instellen: [
      "If you open /status in NPM without Authentik, the feed falls under the same exception (/api/openbaar/).",
    ],
  },
  103: {
    titel: "Groups from another claim",
    items: [
      "At ⚿ → authentik you now choose which claim the groups come from: groups by default (Authentik), or e.g. roles. With a dot you go deeper, like realm_access.roles for Keycloak.",
    ],
    instellen: [],
  },
  102: {
    titel: "Notification on a first login via a group",
    items: [
      "When someone comes in via an Authentik group for the first time (via the login with Authentik or via NPM), you get a notification with the name in Authentik, the group, the account and the IP. Once per group and name, like for a new device.",
    ],
    instellen: [],
  },
  101: {
    titel: "Fix: viewers via an Authentik group really get in",
    items: [
      "Whoever came in as a viewer via a group in Authentik (without 2FA in the dashboard) saw \"2FA required\" instead of the tiles. Now such a person sees the dashboard and their own sessions, without the new password screen. With that account's password 2FA is still required.",
    ],
    instellen: [],
  },
  100: {
    titel: "Attention measured",
    items: [
      "The dashboard now measures how long each source of ! Attention takes. A source that takes longer than a second goes to the log, and the diagnosis (! → diagnosis ↓) shows the times, slowest first.",
    ],
    instellen: [],
  },
  99: {
    titel: "Clock and weather at the top",
    items: [
      "Like homepage.dev's info widgets: at the top of the dashboard the time and the date, and the current weather (temperature, weather and wind) from Open-Meteo, without a key. Both off until you turn them on. The weather is remembered for 15 minutes.",
    ],
    instellen: [
      "Settings → Display → Clock and weather: tick them, and for the weather fill in the place and the coordinates. The container must be able to reach api.open-meteo.com (OPNsense).",
    ],
  },
  98: {
    titel: "Log in with Authentik: last login and a test",
    items: [
      "⚿ → authentik now shows who came in via Authentik (OIDC) last: the name in Authentik, the account here and possibly the group. The \"Test Authentik now\" button fetches Authentik's discovery and keys and says what is wrong (e.g. no signing key at the provider).",
    ],
    instellen: [],
  },
  97: {
    titel: "ClusterForge nodes in Attention",
    items: [
      "ClusterForge nodes with security updates or a needed restart now show in ! Attention, one item per cluster, with which nodes they are. Comes from the management sync (every 5 minutes), without extra requests. Nodes in maintenance don't count.",
    ],
    instellen: [],
  },
  96: {
    titel: "Docker labels: container gone",
    items: [
      "If a container with homepage labels disappears from Portainer, its tile shows in Clean up tiles as \"container gone\". Nothing is deleted automatically, and if the container comes back, the label disappears again. If an environment in Portainer is offline, the dashboard waits.",
    ],
    instellen: [],
  },
  95: {
    titel: "Status page: outages of the week",
    items: [
      "Below the tiles on /status it now shows which outages there were in the last 7 days: which tile, from when to when and how long. An outage that is still going on is at the top. Without error messages or addresses, with the name you chose on the page.",
    ],
    instellen: [],
  },
  94: {
    titel: "Badge with the response time",
    items: [
      "Next to the status and uptime badge there is now also /api/openbaar/badge/<id>/ping.svg: the average response time of the last hour (green, orange above 500 ms, red above 2 s), like in Uptime Kuma. Only for tiles on the public status page.",
    ],
    instellen: [],
  },
  93: {
    titel: "Group removed in Authentik = logged out right away",
    items: [
      "If you remove a group under ⚿ → authentik (for login with Authentik or for forward auth), or point it to another account, the sessions that came in via that group are logged out right away. ⚿ → sessions shows via which group a session came in.",
    ],
    instellen: [],
  },
  92: {
    titel: "Less traffic when refreshing",
    items: [
      "The layout (/api/layout) now has an ETag: if nothing changes, the server sends 304 without the whole layout again. Helps especially on the phone.",
    ],
    instellen: [],
  },
  91: {
    titel: "ClusterForge tiles: failed sync in Attention",
    items: [
      "If syncing the ClusterForge tiles (management) has failed for an hour, it shows in ! Attention, with the last error and when it last succeeded. The management window shows it too. The tiles stay as they were in the meantime.",
    ],
    instellen: [],
  },
  90: {
    titel: "Tiles from Docker labels",
    items: [
      "Like homepage.dev: a container in Portainer with the label homepage.name becomes a tile automatically, with homepage.group (the group), homepage.href (the address, with an http check), homepage.icon and homepage.description. Once per container: if you remove the tile, it does not come back. An address that already has a tile does not get a second one.",
    ],
    instellen: [
      "Clean up tiles → automatically: tick \"a container in Portainer with the label homepage.name\". Put the labels in your docker-compose.",
    ],
  },
  89: {
    titel: "Transmission",
    items: [
      "New template in API management: Transmission, with speed, active torrents and errors on the tile and the list of torrents in the mini dashboard. The dashboard does Transmission's session handshake (409) itself.",
    ],
    instellen: [
      "API management → new → Transmission, address e.g. http://192.168.40.50:9091. Put the homepage's IP in Transmission's rpc-whitelist.",
    ],
  },
  88: {
    titel: "Log in with Authentik: groups → account",
    items: [
      "With \"Log in with Authentik\" (OIDC) you can also link a group in Authentik to an account here, like with forward auth. Whoever has no own linked account but is in that group comes in on that account (e.g. read-only).",
    ],
    instellen: [
      "⚿ Security → authentik: at \"Group in Authentik = account here\" fill in e.g. homepage-kijkers=housemate.",
    ],
  },
  87: {
    titel: "Status page: 30 days per tile and a message",
    items: [
      "On /status each tile has a bar with the last 30 days (green, orange below 99.9 %, red below 95 %), like in Uptime Kuma. In Settings → Public status page you also set a message at the top, e.g. planned maintenance.",
    ],
    instellen: [],
  },
  86: {
    titel: "Notifications open the right window",
    items: [
      "A click on \"N tiles to the archive\" opens Clean up tiles, where you restore them or really remove them. A notification from a webhook without a tile opens Webhooks.",
    ],
    instellen: [],
  },
  85: {
    titel: "Status page and badges rate-limited",
    items: [
      "The public status page and the badges (without login) answer at most 120 times per minute per IP; after that briefly \"too many requests\". A regular visitor or README does not notice.",
    ],
    instellen: [],
  },
  84: {
    titel: "Two bugs found by new tests",
    items: [
      "Manage → Clean up tiles opened the \"new service → clean up\" window instead of Clean up tiles. Fixed.",
      "A click on a notification without a window (e.g. a webhook without a tile) now also marks it as read, with its whole group (×3). That click used to do nothing.",
    ],
    instellen: [],
  },
  83: {
    titel: "Hiding one ClusterForge tile",
    items: [
      "The details of a tile from ClusterForge now have \"hide\": the tile goes away and the sync does not create it again, even though ClusterForge still knows it. Like Clean up tiles, but for one tile.",
      "API management shows under \"⟳ arrange ClusterForge tiles\" which tiles are hidden, with restore.",
    ],
    instellen: [],
  },
  82: {
    titel: "Logging out also logs you out of Authentik",
    items: [
      "If you came in via Authentik (log in with Authentik, or forward auth via NPM), logging out now also sends you through Authentik to log out there. Otherwise you were right back in via Authentik.",
      "Nothing changes with your own password.",
    ],
    instellen: [],
  },
  81: {
    titel: "Sessions show how you logged in",
    items: [
      "⚿ → sessions: every session now shows whether it logged in with a password, via Authentik or via forward auth (NPM). A session with a method you don't use stands out. Sessions from before this update show nothing.",
    ],
    instellen: [],
  },
  80: {
    titel: "Authentik groups decide who you are",
    items: [
      "⚿ → Authentik → forward auth via NPM: link a group in Authentik to an account here (e.g. homepage-kijkers=housemate). Someone without an own account in that group comes in on that account; if it is a read-only account, as a viewer, without 2FA (a viewer cannot do anything dangerous).",
      "An own account (name or link) always goes before the group. Whoever is in no linked group just has to log in.",
    ],
    instellen: [
      "Create a new secret and put the snippet in NPM again, or add this line yourself: proxy_set_header X-authentik-groups $authentik_groups;",
    ],
  },
  79: {
    titel: "Status badges for a README or wiki",
    items: [
      "Every tile on the public status page now also has badges, like in Uptime Kuma: /api/openbaar/badge/<id>.svg (up/down) and /api/openbaar/badge/<id>/uptime.svg (uptime 24 hours). In Settings → Public status page → badge you copy the Markdown.",
      "Only for tiles on the status page, and only when it is on.",
    ],
    instellen: [],
  },
  78: {
    titel: "Public status page at /status",
    items: [
      "Settings → Public status page: choose tiles (with an own name if you want) and turn the page on. At /status everyone sees, without login, per tile working/outage/maintenance and the uptime over 24 hours and 7 days. No addresses, errors or notes. Like Uptime Kuma's status page.",
    ],
    instellen: [
      "If Authentik is the forward auth for the dashboard in NPM and /status must work without login: create an exception in NPM for /status, /assets/ and /api/openbaar/.",
    ],
  },
  77: {
    titel: "Compact list for the phone, shortcuts in the app icon",
    items: [
      "Next to \"only problems\" there is a ▦ tiles / ☰ list button: one line per tile with name, status or ms and the chips, without a chart. On the phone the list is on by default; your choice is remembered on that device. Collapse groups with ▾.",
      "Long press on the app icon (installed PWA): Attention, Notifications and Search are now at the top of the shortcuts.",
    ],
    instellen: [
      "Already installed as an app? The new shortcuts appear after the browser's next update of the app (sometimes only after a day).",
    ],
  },
  76: {
    titel: "Tiles from NPM automatically, dead tiles to the archive automatically",
    items: [
      "Clean up tiles → automatically: a new proxy host in NPM becomes a tile with a check right away, in the group New. Hosts that are disabled in NPM only get a notification, as before.",
      "And: a tile that has been down for N days (default 14) goes to the collapsed archive automatically, with a paused check. In Clean up tiles you restore it or really remove it. Proxmox and PBS nodes always stay.",
      "Both are off until you turn them on. Each time a notification and a version (Versions), so it can be undone.",
    ],
    instellen: [
      "Clean up tiles → automatically: tick what you want.",
    ],
  },
  75: {
    titel: "Last backup on every tile, and download clients",
    items: [
      "Every tile of a CT or VM shows ⛁ with the age of its last backup in PBS (from Backup coverage), also without its own integration. Orange after 2 days or when the coverage sees a problem. The tile is recognised by vmid in its settings, by its name or by the first part of its address.",
      "New templates in API integrations: qBittorrent (speed, active downloads, list), NZBGet (speed, queue, paused) and pyLoad.",
      "Open alarms from Zabbix per tile already existed (the zbx chip).",
    ],
    instellen: [
      "qBittorrent: in Options → Web UI turn on \"Bypass authentication for clients in whitelisted IP subnets\" with the homepage's IP.",
    ],
  },
  74: {
    titel: "Favourites at the top of every page",
    items: [
      "Hover over a tile and click ☆ (or in the details: ☆ favourite): the tile goes into a ★ row at the top of every page, in the order you chose them. Saved per user, also for a read-only account.",
      "Searching across all pages was already possible: the search field at the top (Ctrl+K or /), Enter opens the first one.",
    ],
    instellen: [],
  },
  73: {
    titel: "A slow tile no longer holds up the others",
    items: [
      "If the API of one tile did not answer (e.g. a node that is off), all mini dashboards waited for it. Now the dashboard waits at most 6 s per tile: the slow one shows its previous state (or \"too slow\") and joins at the next round, the rest comes right away.",
    ],
    instellen: [],
  },
  72: {
    titel: "Logging in at home too, via Authentik and forward auth in NPM",
    items: [
      "If ⚿ → from outside → login is set to \"always with 2FA\" and Authentik is on, the login screen sends you to Authentik right away at home too. Your own password and 2FA stay the emergency route (?lokaal).",
      "⚿ → authentik → forward auth via NPM: if Authentik is the forward auth for the dashboard in NPM, the dashboard logs you in right away with your Authentik name, without a second login. It only trusts that name with a secret that NPM sends along; on the IP (without NPM) you just log in.",
    ],
    instellen: [
      "In NPM, the dashboard's proxy host → Advanced: Authentik's nginx block (forward auth, single application) and below it the two lines that ⚿ → authentik → forward auth shows after Save.",
      "⚿ → from outside → login: always with 2FA, if you also want to log in at home.",
    ],
  },
  71: {
    titel: "Notifications grouped and cleaned up automatically",
    items: [
      "The counter on the bell counts groups: the same outage (Readarr down, up again, down ...) or the same notification with only a different number counts once. The list shows the newest with ×N; clicking it marks the whole group as read.",
      "Read automatically: older notifications about an outage that already has newer news, info and recovery after 3 days, warnings and errors after 14 days. Read notifications go away after 30 days as before. What is wrong now stays under Attention.",
    ],
    instellen: [],
  },
  70: {
    titel: "No more \"2.2 ms\" and \"Status Down\" on one tile",
    items: [
      "If an integration (e.g. ClusterForge) says \"Status: Down\" while the homepage's own check (ping, tcp, http) gets an answer, that field now shows orange as \"ClusterForge Down\", with an explanation on hover. The own check decides whether the tile is down.",
    ],
    instellen: [],
  },
  69: {
    titel: "Proxmox tile: a running node no longer as 0/1",
    items: [
      "If a node in Proxmox's cluster overview is not called \"online\" (e.g. \"unknown\" when pvestatd briefly reported nothing), the tile asks that node directly once more. If it answers, it shows online with its own CPU and RAM; if guests run on it, those too. Only a node that is really gone still shows \"nodes 0/1\".",
    ],
    instellen: [],
  },
  68: {
    titel: "No more duplicate groups or links",
    items: [
      "ClusterForge: a group the sync created next to a group of the same kind (Media and Media platform, AI and AI apps) is merged; the tiles move to your group. Groups you created yourself stay.",
      "Clean up tiles also shows tiles with the same link as another one (e.g. Llm api pointing to filebrowser next to Filebrowser), with which tile stays. Proxmox nodes on the same cluster address don't count.",
    ],
    instellen: [],
  },
  67: {
    titel: "Cleaning up tiles in bulk",
    items: [
      "Manage → Clean up tiles: everything in the archive (gone in ClusterForge) and tiles that have been down for days (default 7, without maintenance or pause) in one list. Tick what may go (or the whole archive), confirm once, gone.",
      "A ClusterForge tile that still exists there (e.g. Readarr) is not created again by the sync afterwards. At the bottom is what is hidden; restoring lets the next sync create it again.",
      "Via Versions you can restore the layout from before the cleanup.",
    ],
    instellen: [],
  },
  66: {
    titel: "Runbooks: looking back at earlier runs and duplicating",
    items: [
      "Manage → Runbooks: next to the run there is a list of the saved runs (the last 20), with when, how it ended and how many steps failed. Choose one to see the output per step again.",
      "duplicate makes a copy as a new runbook with the same steps, e.g. to do the same for another node.",
    ],
    instellen: [],
  },
  65: {
    titel: "A new token: see right away when it expires",
    items: [
      "API management: if you save a new token for Proxmox, PBS, Cloudflare, Home Assistant or GitHub, the dashboard checks right away when it expires. The item under Attention also disappears right away, not only at the next round (twice a day).",
      "Under the name of such an API there is now ⟳ check now, also when nothing has been checked yet.",
    ],
    instellen: [],
  },
  64: {
    titel: "Enough database connections",
    items: [
      "The self-check verifies whether PostgreSQL allows enough connections for what API, worker and syslog can open (65 by default, plus a 10 margin for psql and backups). If max_connections is too tight, Attention says how high it must be; also when almost none are free right now.",
    ],
    instellen: [],
  },
  63: {
    titel: "Runbooks: a series of commands across your machines with one button",
    items: [
      "Manage → Runbooks: save a series of steps, each a command on an SSH host from the terminal (e.g. first stop the CTs cleanly, then shut down the nodes). Per step a timeout and whether the run stops or continues on an error.",
      "dry run shows what would run and whether each host is known, without executing anything. ▶ run asks for your 2FA code and shows the exit code and the output per step while it runs; you can stop halfway.",
      "From outside only if \"terminal\" is allowed there (⚿ → from outside). Every run is in the audit log; per runbook the last 20 runs are kept.",
    ],
    instellen: [],
  },
  62: {
    titel: "Read-only accounts for housemates",
    items: [
      "Settings → Security → users: create a read-only account. You get a temporary password once to pass on; at the first login the housemate chooses their own password and sets up 2FA.",
      "A read-only account sees the pages, the tiles and their status, and can open a tile. No actions, terminal, notifications, Attention or settings: the server refuses everything that is not on the list of allowed things, also what is added later.",
      "If login at home is off, everyone on your LAN is still an admin: a read-only account then only helps from outside (with login or via Authentik).",
    ],
    instellen: [],
  },
  61: {
    titel: "Expiry date of your API tokens",
    items: [
      "Twice a day the dashboard checks when the tokens of Proxmox (read and action token), PBS, Cloudflare (also the Workers token), Home Assistant and GitHub expire. API management shows it per API, with ⏳ in the list if it is within 30 days.",
      "Attention shows a token that expires within 30 days (red from 7 days). You get one notification 14 days ahead and one when it has expired.",
      "NPM, OPNsense, Zabbix, AdGuard and the other APIs use a user or key without an expiry date: they are not listed.",
    ],
    instellen: [],
  },
  60: {
    titel: "Real APIs and background tasks: what was right in the simulation but not for real",
    items: [
      "Proxmox permissions as the real API returns them: a permission with \"propagate 0\" now counts on that path. The security check says so when the action token has no VM.PowerMgmt on /vms (self-healing and the buttons on the tile don't work then).",
      "Self-healing of a CT or VM first looks up which node it is on now: after a migration the restart goes to the right node.",
      "New service via the tunnel: no more Access rules copied from another name, Let's Encrypt only when the tunnel points to http on port 80, and the DNS record gets the same orange or grey cloud as your other names.",
      "Check from outside: a tile is only recovered after 2 good rounds (no more flapping), and you get a notification when the rounds stop for 10 minutes.",
      "Cron jobs: the wrapper (hp-cron) uses its own temporary directory per run and only sends the last 400 bytes to syslog; an old wrapper is updated at the next scan. Times are in the time zone of the setting (Europe/Brussels by default), in the worker too.",
      "A deleted tile takes its state (tunnel, gateway, PBS problems) along, so no old notifications keep coming for it.",
    ],
    instellen: [],
  },
  59: {
    titel: "Interface: more honest when something fails",
    items: [
      "If fetching the status fails 2 times in a row, the tiles turn grey (\"status unknown\") with a bar at the top, instead of their last colour. \"updated\" shows when the status last succeeded.",
      "Tapping a push message no longer reloads the open dashboard: your SSH tabs and half-filled forms stay, the notification opens in the window that was already open.",
      "Shutting down, restarting or stopping a CT or VM from the Proxmox tile now names which one (e.g. \"restart: CT 105 plex on pve50?\"). The buttons are bigger, \"force stop\" is separate.",
      "\"API not reachable\" at startup retries by itself (with a button), and says that the Access or Authentik login may have expired.",
      "A window no longer closes when you select text and release the mouse outside it, and asks first whether your changes may be discarded.",
      "Opening and closing an item from Attention brings you back to Attention. Tab stays in the window, and / no longer jumps to the search bar behind it.",
    ],
    instellen: [],
  },
  58: {
    titel: "Security: four holes from the improvement plan closed",
    items: [
      "Logging in via Authentik no longer counts as your 2FA code: the first dangerous action (terminal, actions, updates) still asks for your own code. A stolen Authentik session is not enough.",
      "API management → Try it out no longer shows secrets: tokens, passwords and e.g. the Cloudflare token that NPM keeps for wildcard certificates become ***.",
      "Network › public: a Cloudflare Access \"Bypass\" rule for a whole country (e.g. Belgium) now counts as open, no longer as a login.",
      "New service \"home only\" asks for an access list when OPNsense forwards port 443 to NPM for everyone, also when the name is nowhere in DNS.",
      "Pinning SSH only puts the dashboard container's own IPs in from=, not what a machine reports about itself.",
    ],
    instellen: [],
  },
  57: {
    titel: "Notifications bundled in one daily ntfy summary",
    items: [
      "Settings → ntfy summary: every day at the hour you choose one message in the ntfy app with everything since the previous summary, summarised per outage (\"NAS down (14:02, 2×), recovered 14:20\"), open outages at the top. Choose whether only outages, also warnings or everything goes in, and whether there is a message on a quiet day too.",
      "Critical services (tick them in the same window): an outage and the recovery come to ntfy right away, with high priority. Security notifications can come right away too. A flood becomes at most five messages.",
      "By default your own ntfy server (http://192.168.40.172:8093, topic alerts), like the rest of the homelab; another server works too, with a token (tk_…) or user:password. If sending fails, the homepage tries again later and you see the error in the window. The notification centre and web push on your phone stay as they are.",
    ],
    instellen: [
      "Settings → ntfy summary: server and topic are already filled in (add a token if needed), tick use ntfy, Save, then Test message. Subscribe to the same topic in the ntfy app.",
    ],
  },
  56: {
    titel: "Theme from cssthema: the same style as your other apps",
    items: [
      "Settings → Display → Theme from cssthema: the dashboard takes over the colours, borders, shapes and font of a theme that cssthema publishes (a colour variant like Nord or Dracula, alg-kern, or /host/<name>.css to follow what you link on the Hosts page). The floating dots get the theme's accent too.",
      "The container fetches the theme and checks again every hour, so a new version in cssthema comes through by itself. If cssthema is briefly gone, the last colours stay. Your own background and the effects keep working as before.",
    ],
    instellen: [
      "Settings → Display → fill in the theme's address (e.g. https://css.example.com/alg-var-nord.css) and click Turn on.",
    ],
  },
  55: {
    titel: "Project status of your GitHub repos",
    items: [
      "New tile type \"Project status (GitHub)\": per repo the latest release (or the latest merge), the number of open pull requests and the latest deployment, with a green, orange or red status.",
      "Latest deployment = the latest deployment on GitHub, else the latest Actions run on the main branch. With the setting workflow (e.g. deploy.yml) only that workflow counts.",
      "The mini dashboard shows all open pull requests (draft or ready for review), the deployment per repo and how many requests your token has left this hour. The check turns red when the token no longer works or a deployment failed.",
    ],
    instellen: [
      "On GitHub: Settings → Developer settings → Fine-grained tokens → Generate new token, choose your repos and give only Read-only on Metadata, Contents, Pull requests, Deployments and Actions.",
      "Here: api → + API → Project status (GitHub) template, setting repos = e.g. acme/homepage, acme/vaultx, secret token = the new token. Make a tile with it and set the check to api.",
    ],
  },
  54: {
    titel: "Logging in from outside via Authentik, your own login as the emergency route",
    items: [
      "Login is set to \"none at home\" by default: no login at home, a login from outside. A setting you chose yourself (e.g. none anywhere) stays.",
      "From outside the login screen sends you to Authentik right away when login via Authentik is on. Not after an Authentik error and not after logging out: then you see the button.",
      "Authentik not working? Below the button is the emergency route: your own password and 2FA. That always works, but you get a notification about it.",
      "Linking your Authentik account at home without login: ⚿ → authentik → Link now gives the \"log in to link\" button.",
    ],
    instellen: [
      "⚿ → authentik: turn on login via Authentik, save and link your account. ⚿ → from outside → Login to \"none at home\".",
    ],
  },
  53: {
    titel: "Your calendar on the dashboard (ICS feed)",
    items: [
      "New tile type \"Calendar (ICS)\", like homepage.dev's calendar: the tile shows what is going on now, your next appointment and how many there are today and this week; the mini dashboard the upcoming appointments with when, what and where.",
      "Works with your own calendar (agenda.example.com/ics) and with any iCal link (Nextcloud, Google, Outlook). Recurrences, exceptions, moved and cancelled appointments count.",
      "The feed is fetched every 15 minutes, not at every refresh. If it is briefly gone, the previous copy stays with an orange warning.",
    ],
    instellen: [
      "New tile → type ics (or API management → Calendar (ICS) template) with the url of your ICS feed as the address.",
    ],
  },
  52: {
    titel: "ClusterForge respects your own layout, archive for vanished tiles",
    items: [
      "Your own groups and names stay: a tile from ClusterForge that you moved or renamed is no longer put back by the homepage. New tiles go into your existing group that fits (Tools for downloads, Smart home for home automation, ...), no longer into a new \"Downloads\" or \"Other\".",
      "If an app disappears from ClusterForge, the tile goes to the collapsed group \"Archive (gone in ClusterForge)\" with the check paused: it no longer counts as down. If the app comes back, the tile returns to its old group.",
      "Two tiles with the same ClusterForge key become one (the oldest stays, with your notes).",
      "New version built but the API or worker still runs the old code? Then there is a red notification under ! with the restart command.",
    ],
    instellen: [],
  },
  51: {
    titel: "Rearranging ClusterForge tiles, no more NPM/Docker duplicates",
    items: [
      "API management → ⟳ arrange ClusterForge tiles: applies the rules (name, duplicates, group, check, Proxmox per node) right away to all tiles from ClusterForge, also the existing ones. The worker also does that by itself after an update; with the button you don't have to wait and you see what changed.",
      "One tile per app: the same app via NPM and via Docker (Readarr and \"Readarr (Docker)\", Gokapi, Semaphore, ...) becomes one tile, the one on the public name. If the key changes in ClusterForge (readarr@npm → readarr@docker), it stays the same tile with your notes and icon. Apps that ClusterForge marks as gone get no tile. Two real instances with their own address, and Proxmox and PBS nodes, each keep their tile.",
    ],
    instellen: [],
  },
  50: {
    titel: "After a factory reset: back faster, with more honest tiles",
    items: [
      "A tile of a dead target is now red with \"target does not answer\", even when ClusterForge thinks the app is healthy: the homepage looks at the tile's link itself. What ClusterForge thinks of it, you still see in the numbers.",
      "No more names like \"302 Found\": then it becomes the name from the address. \"Authentik (Authentik)\" is just called Authentik, and two tiles with the same address (via the cluster and via NPM) become one tile.",
      "Tiles without a group no longer end up in \"other\": Jellyfin goes to Media, Gitea to Infrastructure, and so on. Only what fits nowhere stays in Other.",
      "Proxmox: if you have a Proxmox API, every Proxmox tile hangs from it by itself, with the numbers of its own node. Without a Proxmox API the cluster numbers are on one tile only. Empty fields like \"Nodes 0/0\" are gone.",
      "After a factory reset: the empty dashboard starts with \"Get everything from ClusterForge\" (address and one token, and all tiles are there right away), and API management → ↺ from backup restores all your APIs with their keys from a backup made before the reset.",
      "Calmer: CTs and VMs without a backup job are together in one item under Attention, the notification about the dashboard's backup is one sentence with the \"set up copy\" button (and disappears when the container itself is already on a PBS), the header says \"on the LAN without login · from outside: off\", and API management shows how many tiles and groups are on your start page.",
    ],
    instellen: [],
  },
  49: {
    titel: "Own background and factory reset",
    items: [
      "Settings → Display: your own photo or image as the background, uploaded (a large photo is shrunk first) or fetched once from an address, also on your LAN. Choose whether the aiverslag effects go on top (radial glow, scan lines, floating dots) or not, and how much the photo is dimmed and blurred. Applies on every device; Effects on/off in the menu stays per device.",
      "Settings → Factory reset: wipe the whole dashboard (tiles, pages, APIs and secrets, SSH, history, notifications, settings, the background and your account) and start again as after the installation. First you can download a full backup (pg_dump, like the daily one) or only the tiles as YAML; then you type WIS ALLES. Only at home, never from outside. Afterwards you create an account with 2FA again (the setup code is already filled in) and the empty dashboard shows the first steps.",
      "Locked out (2FA app lost, password forgotten)? As root in the container: homepage-beheer 2fa-reset, homepage-beheer wachtwoord or homepage-beheer fabrieksreset.",
    ],
    instellen: [],
  },
  48: {
    titel: "ClusterForge manages your dashboard",
    items: [
      "ClusterForge can now keep part of the dashboard up to date itself: a group per cluster, with a tile for the cluster and a tile per node (status, online, IP, role, updates, restart). Nodes without a cluster go into \"Standalone nodes\". Every 5 minutes: what is new in ClusterForge is added, what was renamed or moved is updated, what is gone goes away.",
      "The check of a node tile turns red when the node is offline or down (not in maintenance), that of a cluster tile as long as the cluster is not OK. If ClusterForge itself fails, it stays one notification.",
      "Your own tiles always stay, also in those groups, and from a managed tile ClusterForge only takes name, link, description and group: your icon, position and check stay. If more than half disappears at once, it waits and you get a notification. Every round is a revision you can restore.",
    ],
    instellen: [
      "Open the mini dashboard of your ClusterForge tile (the overview, without a cluster) and at \"let ClusterForge manage the dashboard\" choose a page and turn it on with this tile. For the tiles per node ClusterForge must know /api/dashboard/v1/nodes: update ClusterForge if the mini dashboard says it is not there yet.",
    ],
  },
  47: {
    titel: "VaultX on the dashboard",
    items: [
      "New integration vaultx: your VaultX password vault on a tile (vault items, devices, sessions, logins of the last 24 hours, apps from the catalogue). The mini dashboard shows the vault per type, devices per type, users, the app catalogue with NPM links, notes and links. Counts only: VaultX never passes on passwords or names.",
      "The check of the VaultX tile turns red when VaultX's database is gone, the API key has expired or been revoked, or an NPM sync in VaultX fails; you then get a notification like for any check.",
    ],
    instellen: [
      "In VaultX: click your name at the top right → API keys for your dashboard → Create key (vxk_…, preferably as admin for the numbers of all of VaultX). Here: api → + API → VaultX, address http://<IP of VaultX> (by IP; port 80 on the Debian container, 8080 with Docker), token = the vxk_ key. Make a tile of type vaultx with that API and set the check to api. Allow the container (192.168.40.156) to VaultX on that port in OPNsense.",
    ],
  },
  46: {
    titel: "ClusterForge on the dashboard",
    items: [
      "New integration clusterforge: your HA clusters from ClusterForge on a tile (healthy clusters, nodes, incidents, updates, SOC level). The mini dashboard shows per cluster status, health score, nodes, which node has the VIP, databases, incidents, updates, restarts, CrowdSec and firewall, plus what is wrong and the security overview. Click a name and ClusterForge opens on that cluster.",
      "Tiles per cluster: in the mini dashboard of the ClusterForge tile you create a tile for each cluster in one go. Their check turns red as long as the cluster is not OK (with the reason), so you get a notification like for any check. If ClusterForge itself fails, it stays one notification.",
      "A tile with soc = true shows ClusterForge's security overview (level, score, attacks, bans) and turns red from \"elevated\".",
    ],
    instellen: [
      "In ClusterForge: Settings → Dashboard API (homepage) → Create token (nothing ticked = all clusters). Here: api → + API → ClusterForge, address http://<IP of ClusterForge>:8080 (by IP, without /api), token = the cfa_ token. Make a tile of type clusterforge with that API and open its mini dashboard for the tiles per cluster. Allow the container (192.168.40.156) to ClusterForge on port 8080 in OPNsense.",
    ],
  },
  45: {
    titel: "Files next to the terminal, like WinSCP",
    items: [
      "In the terminal every host has 📁 next to it: the files on that machine, with the same login and host key as the terminal. Browse, sort, filter, type a path, show hidden files. Also from a terminal tab (📁 files) and in a service's mini dashboard.",
      "Upload: drag files or whole folders from your PC into the window (or onto a folder), or choose them with ⇪. You see the progress and the speed. If a file already exists, it asks: overwrite, skip, or all. The old file stays until the new one is completely there.",
      "Download: a file as it is, a folder or several files as a zip. Also: new folder or file, rename or move, delete, set permissions and edit text files up to 1 MB (Ctrl+S). Right-click gives a menu; Enter, Delete, F2, F5 and Backspace work like in a file explorer.",
      "Opening asks what a terminal asks, from outside it is closed like the terminal, and what you do goes into the audit log.",
    ],
    instellen: [],
  },
  44: {
    titel: "Own certificate for https, valid for 9999 days",
    items: [
      "The installer uses openssl to create an own certificate that is valid for 9999 days (over 27 years), and nginx in the container also listens on https (port 443) with it, with the same rules as on http. It covers the container's name, localhost and the container's IPv4 addresses.",
      "An own CA signs it. That CA may only sign for the container (its addresses, and its name with the names below it), and its key is gone right away: nobody can use it to create a certificate for another site. Import homepage-ca.crt as a trusted root CA and your browser or Zabbix no longer warns on https://<IP>. You download it at home via NPM at /homepage-ca.crt (not via Cloudflare); the fingerprint is at the end of the installer and in homepage-diagnose (also the SHA-1 that Windows shows). iPhone and iPad, and Safari on a Mac, do not accept a certificate that is valid this long.",
      "A new certificate only comes when the container's IP or name changes, with a new CA that you then import again (the installer says so right away). homepage-diagnose shows which names it covers, until when, and whether https answers.",
    ],
    instellen: [
      "Nothing needed. If you also want to encrypt the part between NPM and the container: in NPM, at the dashboard's host, set the scheme to https and the port to 443, and allow 443 from NPM if the container has a firewall. If you later go back to a version from before 20 October 2026 (homepage-terugzetten), first set NPM back to http and port 80.",
    ],
  },
  43: {
    titel: "No more login and no more 2FA",
    items: [
      "The dashboard no longer asks for a password or a 2FA code, at home and from outside, until Authentik is in front of it. You are then your own account; at the top it says \"without login\". If you are still logged in from before, that session keeps working (also without a 2FA code) and you can still log it out; otherwise Log out is no longer shown.",
      "From outside, terminal, updates, actions and downloads always stay closed without login, even if they were set to \"always\", and they cannot be turned on then either. With a real login they work from outside as before: turning them on and using them asks for your 2FA code, so a stolen cookie is not enough. Setting up or linking Authentik and changing your password also only work from outside with a real login and your 2FA code. At home everything works without login, except linking an Authentik account: for that, briefly set ⚿ → from outside → Login to always with 2FA, log in, link, and set it back afterwards (your session keeps working).",
      "Without login works on an IP address and on every name you have logged in on before (e.g. homepage.example.com). On a new name it asks for your login once, then no more. That way a strange website you open at home cannot control the dashboard. The dashboard's own checks and APIs never count as a visitor: a check can no longer send your browser's headers along (X-Requested-With, Sec-Fetch-…).",
      "Turning it back on: ⚿ → from outside → Login (always with 2FA, none at home, or none anywhere). Loosening is only possible at home, tightening everywhere (from outside e.g. back to always with 2FA). Every change goes into the notifications and the audit log.",
    ],
    instellen: [],
  },
  42: {
    titel: "Terminal: says why connecting fails",
    items: [
      "At the first connection to a host it now says that the dashboard fetches the server's fingerprint, even before logging in: that is not a login key. Then you see what it logs in with, for example \"password from ⚙ default\" or \"key of this host\".",
      "If a host did not answer, it only said \"Connecting failed:\" after 10 s. Now you see which IP and port, and whether no answer came (machine off or firewall), the connection was refused, there is no route, the name is unknown, or the server answers but logging in takes too long. If the login is refused, it says what to check (password, key in authorized_keys, or root with password in sshd). The same everywhere the dashboard works via SSH (cron, updates, diff, hw, backups, setting up syslog).",
      "Typing or enlarging the window while the question \"Is this host key correct?\" is open no longer counts as Refuse and no longer closes the connection.",
    ],
    instellen: [],
  },
  41: {
    titel: "Devices from Proxmox: faster and clearer",
    items: [
      "⟳ pve in the terminal now asks each Proxmox once, and all at the same time. If one does not answer (for example an old address after a new cluster), you see after 8 s which address and what you can check, instead of waiting half a minute and \"add a Proxmox tile first\". Tiles of type proxmox without a token are listed separately on one line.",
    ],
    instellen: [],
  },
  40: {
    titel: "Safety nets that really work",
    items: [
      "homepage-terugzetten now checks everything first while the dashboard is still running (the copy readable, the right TimescaleDB version, enough free disk space) and otherwise refuses without changing anything. With a large database it used to go wrong after the live database was already gone. If something goes wrong anyway, it says exactly where you are and how to get back.",
      "Nightly updates and \"update everything\" skip the dashboard's own container: the machine gets the label \"the dashboard itself\" in Manage → Updates. If refreshing or downloading the packages fails (mirror or DNS gone), nothing is installed and nothing is rolled back any more.",
      "New service is in dry-run mode by default. Creating, cleaning up and undoing only work when you turn on \"really execute\" at the top of the window (with your 2FA code).",
      "Every installation or update writes a log in /var/log/homepage, checks whether the API, the worker and the syslog receiver are really running, and raises PostgreSQL's max_connections when needed. New command homepage-diagnose: one text file with what is wrong, also when the dashboard itself does not start.",
      "The recovery steps next to the backups and in the disaster plan now work on a new container: without sudo, with the right TimescaleDB version and with the database migration.",
      "The diagnosis (! → diagnosis ↓) now also contains the last runs of New service, the state of the disaster plan, the last dry runs and the errors from your browser.",
    ],
    instellen: [
      "Check in Manage → Updates whether exactly one machine is called \"the dashboard itself\", and whether it is the right one. From now on, update that container with the install command, or from the Proxmox console.",
      "After a first dry run of New service on your real systems: turn on \"really execute\" if everything is right.",
    ],
  },
  39: {
    titel: "Disaster plan",
    items: [
      "Infrastructure → Disaster plan: one document to print or save as a PDF, with per node every VM and CT (ID, IP, MAC, storage, autostart) and which disks are not in the backup, where the backups are, a command per VM and CT to restore it, where the copies of OPNsense and NPM are, which keys you need and where they are, how to restore the dashboard itself, and the addresses of Proxmox, PBS and OPNsense by IP. It contains no passwords or keys.",
      "It is updated automatically every Monday morning, or with \"update now\". If the copy outside the container is on, noodplan.html and noodplan.md are also in /mnt/homepage-backup, for when the dashboard itself is down. Showing and downloading asks for your 2FA code. If a Proxmox or PBS has failed for two weeks, or the disaster plan is too old, it shows under !.",
    ],
    instellen: [
      "Nothing needed. If you also want it outside the container: Health › homepage itself → copy outside the container on, with a passphrase. Then open noodplan.html once from your PC via the share, and check whether every VM and CT has an IP and MAC.",
    ],
  },
  38: {
    titel: "New service in one go",
    items: [
      "Manage → New service: one form with name, IP and port creates the proxy host in NPM (with the wildcard certificate or an own Let's Encrypt certificate), the record in Cloudflare or a rule in the tunnel, the name in AdGuard, a tile with a check (and the link with Zabbix), and puts the CT/VM in a PBS backup job. Choose \"home only\" or public; \"home only\" needs an NPM access list that only allows your LAN and VPN.",
      "A dry run first: it says per system what would happen and what is missing, and executes nothing. If you change something afterwards, the dry run has to be repeated. Executing asks for your 2FA and goes into the audit log; you see step by step what succeeds.",
      "If a run stops halfway (or the homepage restarts in the meantime), \"undo\" removes what it already created, again after a dry run. Such a half run shows under ! until you undo it (a stopped cleanup run: until cleaning up that name succeeds). If you still have to do something yourself after a successful run, like the hostname in config.yml of a locally managed tunnel, the window says so instead of \"works\".",
      "The cleanup tab (or \"clean up…\" at a tile on your domain) does the reverse: DNS first, then AdGuard, NPM, possibly the backup and the tile last. It only touches records and rewrites that point to NPM or that the dashboard created itself; the dry run says what stays. Records of the dashboard whose host is gone in NPM are listed below to clean up.",
      "The history tab shows every run with its steps. The Settings checklist has a row \"New service in one go\" that says what is still missing.",
      "From outside this belongs to ⚿ → from outside → actions.",
    ],
    instellen: [
      "NPM: a second user \"dashboard-acties\" with a real email address, no Administrator, Item Visibility All Items and Proxy Hosts and Certificates on Manage. Fill it in as action_username and action_password at the NPM API (README → New service in one go).",
      "Cloudflare: a token with Zone Read and DNS Edit on example.com (plus Cloudflare Tunnel Edit if your names go via the tunnel), as a new API of type Cloudflare DNS with zone = example.com.",
      "Proxmox, for the backup: preferably a backup job on a pool and Pool.Allocate on that pool for homepage-acties@pve; or, for a job with a list of VMIDs, Sys.Modify on / and Datastore.Allocate on the job's storage (the README says what else those permissions allow).",
      "For \"home only\": an access list in NPM with only your LAN and VPN (e.g. allow 192.168.0.0/16), satisfy all, that also allows the dashboard.",
    ],
  },
  37: {
    titel: "Check from outside",
    items: [
      "Network → check from outside: a free Cloudflare Worker looks at your public tiles every 5 minutes from outside, like a visitor. If something works at home but not from outside (tunnel, NPM, DNS, certificate), the tile says \"home ok · outside down\" and you get a notification; if several tiles fail for the same reason, one notification for all of them.",
      "A small dot on a tile says that it is also checked from outside.",
    ],
    instellen: [
      "In Cloudflare an API token with Account → Workers Scripts → Edit. Put it in API management at your Cloudflare API as the secret workers_token. Then in Network → check from outside: dry run and Put in Cloudflare, and remove the token afterwards. Pasting it yourself works too.",
    ],
  },
  36: {
    titel: "What is public",
    items: [
      "Network has a public tab: per name under example.com whether someone on the internet can reach it, and whether there is a login in front of it (Cloudflare Access, Authentik or an access list in NPM). Red = reachable from outside without a login in front. The tab shows the number of red names.",
      "The dashboard follows every way in: the tunnel, the orange and the grey cloud, and directly via your home IP if port 443 there goes to NPM for everyone. Then Cloudflare Access can be bypassed, and it says so. An IP list that allows your LAN does not count via the tunnel: cloudflared itself comes from your LAN.",
      "Also records someone can take over (to a former home IP, or to a name that no longer exists), records NPM does nothing with and wildcards. If an app has its own login, or you use a record for your VPN, mark it as deliberate (with your 2FA code and a reason).",
      "Checked every hour. A name that is newly open gives a notification, and ! shows the red names. The dashboard only reads: it changes nothing in Cloudflare, NPM or OPNsense. You see which calls it makes with \"which calls?\".",
    ],
    instellen: [
      "Cloudflare → My Profile → API Tokens → the API management token (or the one of the Cloudflare Tunnel tile) → Edit: add Zone → Zone → Read, Zone → DNS → Read and Account → Access: Apps and Policies → Read, with your zone example.com at Zone Resources. Optionally also Zone → Zone Settings → Read. If you get a new token, put it in API management.",
      "NPM → Users → the dashboard's user → Permissions: Item visibility All Items, and View on Proxy Hosts, Redirection Hosts, 404 Hosts, Access Lists and SSL Certificates. If cloudflared reaches NPM with a Docker name (e.g. http://npm:80), put that name in npm_names at the NPM API.",
      "Turn on the nightly copy of OPNsense (Manage → Configuration changes): that way the dashboard knows whether port 443 of your home IP is open to everyone.",
      "Open Infrastructure → Network → public and click refresh. First read \"how it comes in\", then work through the red names, clean up records that can be taken over and decide about the wildcard.",
    ],
  },
  35: {
    titel: "Simpler",
    items: [
      "The title bar has five buttons left: ! Attention (everything that is wrong now, the only number that counts), 🔔 Notifications (events) and the Infrastructure, Manage and Settings menus with readable names. The old short names (hw, df, net, apt, diff, ...) are still next to them and also work in Ctrl+K. On the phone the three menus are together behind ☰.",
      "The back button of your phone or browser closes the top window, menu or question, instead of leaving the dashboard. Questions like \"Delete?\" are own windows in the dashboard's style, also in an Android app.",
      "If the dashboard has not fetched anything for a while, a red bar says since when, with \"try again\". At the top it says when it was last updated (orange if that was more than a minute ago).",
      "A tab and a group with a problem have a red or orange dot. Click \"x down\" or \"only problems\" to see only the tiles with a problem, from all pages. Collapse groups with a click on their name; each device remembers that separately.",
      "Effects (Settings → Effects) now really turn everything off: background, glow, scan lines, glass and animations. On a touchscreen they are off by default.",
      "The dashboard fetches everything with two requests per 30 seconds instead of nine separate ones: the tiles separately, so an integration that does not answer does not hold up the status and the notifications. A part that fails is retried the next time, and after a changed tile it recalculates the tiles right away.",
      "Small text and read notifications are easier to read, and the ▤ button for the mini dashboard on a tile is bigger, on the phone a bit more.",
    ],
    instellen: [
      "Nothing. Looking for an old button: Ctrl+K with the old name (e.g. hw or df) opens the same window.",
    ],
  },
  34: {
    titel: "Reliability",
    items: [
      "The chart and the uptime over 7 days, 30 days and a year load much faster: the worker adds up the checks per hour. Single checks stay 90 days, the hourly totals 400 days, so the yearly chart stays complete and the database and every backup become much smaller. The weekly report calculates the same way, and the mini dashboard no longer reloads those charts every 30 seconds (the current status it does).",
      "If the worker has not added up the checks per hour for a day, ! says so (with how long until checks disappear for good), and it shows in Health › homepage.",
      "Searching the logs stops after 20 seconds with a clear message instead of a timeout, and keeps a processor core free for the checks. When the log viewer opens from the search bar, ! or a notification, it starts at the last 24 hours, and the found lines stay when only the chart is too slow. With a new filter the chart of the previous one disappears right away, and if the list of machines is too slow, it says so instead of \"No logs received yet\". Live view shows each line once and also works when the list is still empty.",
      "The syslog receiver no longer throws away log lines when the database is briefly gone: it holds up to 50,000 and writes them as soon as it is back, also on a restart or update. If lines are lost anyway or it is not running, it shows under ! and in Health › homepage, also when it restarted while the database was gone. If its queue is full, only new lines via UDP are dropped; what machines already delivered via TCP stays. Lines that rsyslog held back (the receiver restarted or its queue was full) get their own time instead of the moment they finally came in; a machine whose clock is more than an hour behind still gets the receive time.",
      "Self-healing sends only one message per outage to your phone (plus one when a restart first succeeds and then fails, and one when the rule pauses), also if you clear the notifications in 🔔 in between, and follows the tile's \"Notify\". Every attempt is on the timeline, and in 🔔 unless Notify is set to \"no\". A rule fires at most 5 times an hour.",
      "Net → devices recognises private addresses of phones and laptops: if a named device takes a new address with the same host name on the same interface, it keeps its name. If the old address is still in the ARP table (OPNsense keeps it there up to 20 minutes after the last answer), the new one waits half an hour: if the old one disappears in that time, it gets the name after all; if both are still there then, it is another device and you get a regular notification with that name as a hint. Several new devices come in one notification. Unknown devices and the old addresses of such a device disappear after 30 days; what has a name, note or \"follow\", or what you set to \"known\", stays. With \"forget\" you remove one yourself.",
      "A phone or browser where no notification has arrived for 30 days and that keeps failing gets no more notifications, with one notification; turn it on again in 🔔 → phone.",
      "Every 1st of the month the homepage really restores the newest nightly backup into a test database and shows the result with the tables under Health › homepage. If it fails, it shows under ! and you get a notification. If the test database stays because the container went down, the next night's backup cleans it up.",
      "If the dashboard's backup is only in the container, ! suggests a copy outside it. If secret.key changes after you set the passphrase, the self-check says the key in that copy is outdated. LEESMIJ.txt next to the copy names the PostgreSQL and TimescaleDB versions to restore.",
      "homepage-terugzetten rejects a restore when a table's data could not be restored, and \"The last backup is unreadable\" under ! now says why.",
      "With TimescaleDB 2.29 or newer the nightly backup did not leave out the compressed log lines (TimescaleDB names those parts differently since 2.29). Now it looks them up by their exact name, also the parts with an old name from before a TimescaleDB update, so the backup becomes small again.",
      "An error from a proxy without explanation now shows e.g. \"Failed (error 504)\" instead of nothing. All actions in the audit log now have a readable name.",
    ],
    instellen: [
      "Nothing required. If you want to see the backup test right away instead of on the 1st: run systemctl start homepage-backuptest once in the container.",
      "Optional: roll out rsyslog again on the machines you set up before (logs → add machines, the same SSH host). Then lines that rsyslog held back keep their own time.",
    ],
  },
  33: {
    titel: "Security",
    items: [
      "Confirming a dangerous action is only possible with your 2FA code, no longer with your password. Changing your password also asks for your 2FA code and gives a notification.",
      "Devices on which you already logged in with 2FA are remembered: if someone fills up the limit on your user name with wrong passwords, you just log in there, and you get one notification \"Login closed for new devices\". The notification about a login from a new IP says whether it is a known device.",
      "Passwords are checked next to the main loop, so a series of login attempts does not slow down the dashboard and the terminal. Simultaneous requests no longer bypass the limits, the same 2FA code only works once, and the user name is no longer case-sensitive.",
      "Logging in via Authentik recognises your account by its fixed ID in Authentik (sub) and no longer by the name: another Authentik account with the same name no longer gets in.",
      "From outside, setting up an API, trying out a call or giving a tile with an integration another address falls under actions, and that asks for your 2FA code. Viewing tiles just works.",
      "Starting or extending maintenance, turning on planned maintenance, muting a cron job, turning off a webhook or log rule and ignoring a security item now ask for your 2FA code and give a notification on your phone, just like pausing a check. That also applies to dragging a tile with a running check to a group with planned maintenance, even if that only starts later (the notification says when), and to moving a tile without a check or hanging it under something when a tile with a running check hangs below it. A recurring maintenance window lasts at most 12 hours at a time; an older window that was saved longer also only runs 12 hours and you can just turn it off, edit or delete it. Turning off or deleting a window only stops the maintenance it set itself: what you extended by hand stays.",
      "\"Clear read\" leaves notifications that have not been sent to your phone yet. In ! you see maintenance that was set by hand and runs for more than a day, or for many services at once. Every action is on the timeline only once; maintenance, deleted log rules and password changes from before the update stay there.",
      "Directly on http://IP nginx only leaves the dashboard open from the container itself, and from the LAN only push monitors, webhooks and /api/healthz. After this update the whole LAN does stay open until you set HOMEPAGE_LAN_OPEN=0 yourself; ! → settings → \"Dashboard only via NPM\" says how. A device with a public IPv6 address in the container's network counts as LAN, other networks go in HOMEPAGE_LAN_NETS. The 403 page says which address the request came from.",
      "Pinning an SSH key only puts single IP addresses in from=, and a from= with a pattern or network counts as \"any IP\". A link in a note can no longer get its own attributes.",
    ],
    instellen: [
      "After the update, open the dashboard via its name in NPM. If that works, set HOMEPAGE_LAN_OPEN=0 in /etc/homepage/homepage.env in the container and run bash /opt/homepage/deploy/install.sh. If you then get a 403 via NPM, HOMEPAGE_NPM_IP is wrong there: set the right IP and run it again.",
      "Do you log in via Authentik? Link your account once under ⚿ → authentik → Link Authentik account, and in Authentik set Subject mode at the provider to \"Based on the User's hashed ID\". Until then only password with 2FA works.",
      "Open the dashboard once on every device on which you are already logged in: then it is a known device.",
    ],
  },
  32: {
    titel: "Dry-run mode and diagnosis",
    items: [
      "Next to installing and rolling back updates, self-healing, the PBS sync, the restore test and deleting snapshots there is a dry run button. It shows which machine, via SSH or which API, as whom and with which command, without executing anything.",
      "Dry run only: the nightly updates, the cleanup of their snapshots, a self-healing rule and the monthly restore test then run as always, but only put on the timeline what they would do, without a notification.",
      "Under !, \"diagnosis ↓\" makes one file for a bug report: versions, the settings checklist, the errors per integration, what dry-run mode would do and the last 200 log lines of API, worker and syslog. Passwords, tokens and keys are masked; IP addresses and names are still in it.",
      "Self-healing no longer intervenes during maintenance. \"test now\" is now called \"test now (for real)\", because it really restarts.",
      "The PBS sync refuses what cannot be done up front, before anything changes on the first PBS, and only replaces a token if it already exists.",
      "Fixed: turning on the restore test after this month's moment started a real test within the minute. An update snapshot that you delete in hw → snapshots no longer offers a rollback.",
    ],
    instellen: [
      "For the test round on your real nodes: try the dry run buttons first and set the automatic functions to \"dry run only\" until the dry run is right (README → dry-run mode).",
    ],
  },
  31: {
    titel: "Safer and lighter on the disk",
    items: [
      "A forged Cloudflare header no longer counts as home: the dashboard only believes it when NPM got the request from Cloudflare or from your tunnel. An attempt gives a notification.",
      "Log lines are compressed after 1 day. From 75 % disk you get a notification and the dashboard cleans up the oldest log lines; the last 3 days stay.",
      "The nightly backup leaves out the log lines and keeps the 5 newest.",
      "An update briefly stops the dashboard during the copy and the migration. If either fails, or you abort the update, the previous version keeps running. Restoring also restores the libraries of that time.",
      "Slow SSH tasks (cron, updates, disks) no longer keep a database connection open. A log search that takes too long stops with a clear message.",
    ],
    instellen: [
      "Container logs from Portainer are now off by default. If you want to keep them, set logs = true on your Portainer tile (✎ edit → Integration and API).",
      "If you come in via a Cloudflare Tunnel, let cloudflared point to NPM and not directly to the dashboard.",
    ],
  },
  30: {
    titel: "Checks without DNS",
    items: [
      "Checks on a name that NPM knows no longer ask DNS: they go directly to the server behind NPM, or to NPM itself with the name added. A click on the tile still opens the name.",
      "The mini dashboard says where the check goes and why.",
    ],
    instellen: [
      "In OPNsense allow the dashboard to the servers and ports under NPM tile → direct, and click \"refresh now\" there.",
      "Give the NPM tile its own http check.",
    ],
  },
  29: {
    titel: "The dashboard replaces Uptime Kuma",
    items: [
      "New checks: push (a script or cron job reports to its own address, as in Kuma), Docker container via Portainer, and the API of the tile with its own keys.",
      "Per check: down after 1 to 10 failures, look again faster when in doubt, reminders while it is down, notify on your phone, only here or not, and pause.",
      "HTTP checks: status codes, method, body, headers, timeout, redirects. The tile notices when a check ends up on Authentik's login page.",
      "Notifications on your phone with web push, without an app or service in between.",
      "The dashboard monitors itself: worker and API keep an eye on each other, stuck checks turn grey, and /api/healthz is there for Zabbix.",
      "Uptime over 24 h, 7 d, 30 d and 1 year in the mini dashboard.",
    ],
    instellen: [
      "Turn on notifications on your phone: 🔔 → phone.",
      "Set up a web scenario in Zabbix on http://<IP of the container>/api/healthz (README → replacing Uptime Kuma).",
      "Recreate your push monitors here and adjust host and token in your scripts.",
      "Check ! → settings → Checks on your tiles, and only then turn Kuma off.",
    ],
  },
  28: {
    titel: "A node off at night",
    items: [
      "df → one node off at night: which node can be emptied, which VMs and CTs move where (with the commands), what it saves and a cron line that turns it off in the evening and on again in the morning.",
    ],
    instellen: [
      "Look in df → calculate proposal which HP can be off at night.",
    ],
  },
  27: {
    titel: "Backups twice and a stronger cluster",
    items: [
      "hw → backups: per VM/CT which backup job it is in, on how many PBSes there is a copy, how old the newest is and when it was restore-tested. Red if it is in no job at all or has no copy anywhere, orange if it is on only one PBS.",
      "PBS sync: the dashboard suggests which PBS fetches a copy from the other every night, at which hour, and whether it fits. Commands to paste, or one button that sets it up via SSH itself.",
      "Infrastructure → Health → cluster shows the Proxmox version per node and warns when they differ.",
      "An even number of votes without a QDevice: the cluster tab explains why that is risky and how to put a QDevice on the PBS Pi in three commands.",
    ],
    instellen: [
      "Open hw → backups and fix what is red.",
      "Take over the suggested PBS sync (commands or the button; for the button both PBSes must be SSH hosts in the terminal).",
      "Optional: a QDevice on the PBS Pi (Infrastructure → Health → cluster).",
    ],
  },
  26: {
    titel: "Attention and settings in one place",
    items: [
      "New ! button in the title bar: everything that needs your attention now, from all windows together and sorted by severity. Services down, failed backups and cron jobs, disks, cluster, storage filling up, WAN and tunnels, Zabbix, updates, certificates, domains, new devices, APIs that give an error.",
      "The red and orange items are right at the top of the dashboard; click one and you get to the window where you fix it. ✕ hides the strip until something changes.",
      "\"ignore\" hides one item until it changes or is resolved.",
      "Settings tab: per function whether it works, is half set up (with what is missing) or not yet. It also checks which permissions your Proxmox tokens are missing.",
    ],
    instellen: [
      "Open ! → settings and finish what is red or orange.",
    ],
  },
  25: {
    titel: "Safer from outside",
    items: [
      "From outside (via Cloudflare or a public IP) the terminal, installing updates, actions (VMs on/off, Wake-on-LAN, self-healing, snapshots, restore test) and downloading configurations are off by default. Looking always works. At the top it then says \"outside\".",
      "Need something on the road: turn it on for one hour with your 2FA code (you get a notification). Turning it on permanently is only possible at home: ⚿ → from outside.",
      "Proxmox can now use two tokens: a read-only token for monitoring and a separate action token for actions, snapshots, updates and the restore test.",
      "Terminal → keys → pin: the dashboard's SSH key then only works from the dashboard (from= in authorized_keys). The dashboard checks whether it can still get in and otherwise puts it back.",
      "net → firewall: which IPs and ports the dashboard really uses, with a proposal for aliases and rules in OPNsense, and whether Cloudflare Access or Authentik is in front of the dashboard.",
      "hw → security: a security check of 2FA, secret.key, the copy outside the container, sessions from outside, the tokens, the SSH key and what is allowed from outside.",
    ],
    instellen: [
      "Proxmox: create a second token for actions (README, \"Two tokens\") and put it at your Proxmox API as action_username and action_password. Then make the first token read-only.",
      "Check hw → security and follow what is orange.",
    ],
  },
  24: {
    titel: "Fixed versions and rolling back an update",
    items: [
      "The install script asks once which version you want: \"stable\" (the latest release, recommended) or \"newest\" (to test new features), and remembers it. Switch with KANAAL=stabiel or KANAAL=nieuwste before the command.",
      "If something does not work after an update: homepage-terugzetten in the container restores the previous version, with the database from just before that update.",
      "This window: after an update you see once what is new. Find it again later via Ctrl+K → \"what's new\".",
      "A fresh installation got stuck on a container without an earlier configuration; fixed.",
    ],
    instellen: [],
  },
  23: {
    titel: "Zabbix at every tile",
    items: [
      "Every tile gets a \"zbx\" dot: red when a Zabbix host behind it is unreachable or has a problem of severity \"average\" or higher.",
      "In the mini dashboard: CPU, RAM, disk, uptime and ping with a 24-hour chart, and the open problems.",
      "If a link is wrong: edit → Monitoring → Zabbix hosts.",
    ],
    instellen: [
      "In Zabbix: Users → API tokens, a token for a user that may read all hosts.",
      "A tile or API of type \"zabbix\" with the url of the web interface and the token as the secret \"token\".",
    ],
  },
  22: {
    titel: "API management",
    items: [
      "\"api\" button in the title bar: all your APIs per category, with own calls and which tile uses which API.",
      "\"⚡ recognise tiles\" creates working calls right away for 25 known apps (Radarr, Sonarr, Jellyfin, Plex, Immich, ...).",
    ],
    instellen: [
      "Per recognised app, fill in the API key in the api window.",
    ],
  },
  21: {
    titel: "Notifications, maintenance, search, map and restore test",
    items: [
      "Webhooks from Proxmox, PBS and Home Assistant come into your notifications; plan maintenance ahead; notes during an outage.",
      "Ctrl+K searches everywhere, also by IP or MAC. Container logs from Portainer in the log viewer.",
      "net → map: see what else fails when a node stops. Monthly restore test of a backup from PBS (off by default).",
    ],
    instellen: [
      "Webhooks: create one per tool via Ctrl+K → \"webhooks\"; the window shows what to fill in on the other side.",
      "Restore test: link PBS as storage in Proxmox and turn it on in the mini dashboard of the PBS tile.",
    ],
  },
}
