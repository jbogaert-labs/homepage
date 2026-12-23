# Notifications

The dashboard reports things in three ways. You can use them separately or together.

| | Where | When | Setup |
|---|---|---|---|
| 🔔 | **Notification centre**, the bell in the title bar | everything, always | nothing: always on |
| 📱 | **Web push** on your phone or browser | right away, from the level you choose per device | Settings → Notifications on your phone |
| ✉ | **ntfy** (your own ntfy server or ntfy.sh, plugin) | only LabBeacon's own alerts, as problems with an ID | Settings → Notifications (ntfy) |

What is wrong **now** is not in the notifications but under **! Attention**. The notifications are what happened.
The **timeline** is the archive.

---

## The notification centre

- The same outage or the same alert is listed once, with ×3 if it came three times.
- A click opens what belongs to it: the tile, Webhooks, Clean up tiles, ... That marks the whole group as read.
- *clear read* does not clear what still has to go to your phone. That way someone with a stolen session cannot clear
  "Login from new IP" before you see it.

---

## Per check

For every check (**✎ edit → Monitoring**) you choose how it reports, like per monitor in Uptime Kuma:

- **Alert**: here and on your phone, only here (🔔), or no (only the timeline).
- **Webhook**: your own address that receives every alert about the tile as JSON (Discord, Slack, Home Assistant,
  n8n), with a **test** button. `id` is the number of the alert: after an outage of the database one alert can arrive
  twice, with the same `id`. More in [Checks](checks.md#when-is-it-down-and-what-does-it-report).

---

## Web push (phone or browser)

Without Telegram, mail or an outside service: the dashboard encrypts the messages itself (Web Push with VAPID).

1. Open the dashboard on your phone (installed as an app: Share → Add to Home Screen).
2. **Settings → Notifications on your phone → Let this device receive notifications**.
3. Choose per device from which level: only outages (*err*), also warnings (*warn*), or everything (*info*).

The **quiet hours** from the ntfy settings apply here too: then only red (and its recovery) and the weekly report
come through. The rest stays in the notification centre.

What always comes, whatever the level:

- **Sign-ins and security** (e.g. a login from a new IP, something that silences alerts), from *warn*.
- **The weekly report**.
- **Recovery** ("NAS reachable again") comes to a device that also got the outage. On a phone the newest message
  about the same outage replaces the previous one.

---

## ntfy

Plugin **Notifications (ntfy)** (on/off under Settings → Branding). You fill in your own ntfy server or ntfy.sh in
the window; with ClusterForge, ClusterForge sets server, topic and token itself.

**Via ClusterForge.** ClusterForge sets these in the environment of `cf-homepage-api` and `cf-homepage-worker`:

| Variable | Default | |
|---|---|---|
| `NTFY_URL` | empty | the address of your ntfy server; preferably an internal address, so alerts still work when the proxy is down |
| `NTFY_TOKEN` | empty | the token of user `app-homepage` (write-only on `homepage` and `homepage-*`); empty = alerts off |
| `NTFY_TOPIC` | `homepage` | |

When `NTFY_TOKEN` is set, these take precedence over the window; server, topic and token cannot be changed there,
and the token never ends up in the database, the browser or the logs. Turning alerts off in the window still works.

### What goes to ntfy and what does not

One notification system for all your apps, with ntfy as transport and one topic per application. The rules:

1. **Nothing twice.** Tiles that are down or slow (also "critical" tiles) and LabBeacon's own health (disk,
   PostgreSQL, worker) do **not** go to ntfy: they are in the notification centre and come via web push. With
   ClusterForge, ClusterForge reports the infrastructure (services up/down, disks, backups, updates) to the channel of
   each app.
2. **Problems, not a stream of messages.** Every alert has a fixed **problem ID** (e.g. `wan:poort:8080`,
   `certdomein:example.com:123`, `sleutels:quotum:abuseipdb`). It is sent as `sequence_id` (the ntfy app then updates
   the same message) and shown at the bottom as *Problem ID: ...*. A message **Resolved: ...** with the same ID closes
   it. If an open problem comes back it is bundled: nothing new unless it gets worse; after 24 hours one reminder
   "(still open)" with how often it was seen.
3. **Priorities**: 5 = service down/data loss, 4 = degraded/backup failed, 3 = warning, 2 = info, 1 = success/noise.
   LabBeacon does not use 5: red = 4, orange = 3, info and Resolved = 2, the quiet day = 1.

What LabBeacon does send to ntfy:

| Source | Problem ID | Prio | Resolved when |
|---|---|---|---|
| WAN exposure: new open port / CVE | `wan:poort:<port>`, `wan:cve:<CVE>` | 3 | Shodan no longer sees it |
| Threat feeds: your IP on a list | `dreiging:<feed>` | 4 | your IP is off the list |
| Certificates: unknown issuer | `certdomein:<domain>:<crt.sh id>` | 4 | the issuer is among the known ones or the certificate has expired |
| API keys: key refused | `sleutels:geweigerd:<service>` | 4 | the key works again |
| API keys: quota ≥ 80 % | `sleutels:quotum:<service>` | 3 | the quota is free again (new day or month) |
| Tokens in API management: expiring / expired | `token:<api>:<token>` | 3 / 4 | there is a new token |
| CVE radar: new actively exploited vulnerability | `cveradar:<CVE>` | 3 | (an event, no Resolved) |
| Network › public: name open from outside | `pub:<name>` | 4 | the name is closed |
| Sign-ins, something shut down (with tick box) | `auth:<hash of the title>` | 3 | (an event) |

Setup:

1. **Settings → Notifications (ntfy)**: without ClusterForge you fill in server, topic and token here. The token is
   stored encrypted and never goes back to the browser. **Send test alert** shows right away whether it arrives.
2. **To ntfy (priority)**: from 3 (default), from 2 (also info), or only 4. The Resolved always comes if the problem
   itself was sent.
3. **Quiet hours** (e.g. 23:00 to 7:00, local time): then only priority 4 comes right away; the rest comes after the
   night.
4. **Daily summary**: **off** by default. Open problems are already in ntfy until their Resolved comes, so a daily
   summary adds little. Turn it on and one message (priority 2) comes at the chosen hour with only the dashboard's
   own problems of the past day ("IP on list 14:02, resolved 14:20").

Further:

- The window shows the **open problems** (sent via ntfy, no Resolved yet).
- Every alert has a **link** to the dashboard (the alert itself or the notification centre): your own link, or the
  address on which you opened the dashboard when you chose Save or Send test alert. Titles start with "LabBeacon:".
- ntfy down or no token: LabBeacon keeps working. The worker waits at most 5 seconds and tries again later (30 s,
  2 min, 10 min, 30 min); nothing is lost. An alert that could not be delivered for 12 hours is no longer sent on its
  own (a Resolved still is).
- An older ntfy that does not know `sequence_id`: LabBeacon then sends without it; the ID is still in the text.
- "Critical" on a tile and *Alert: also right away via ntfy* still exist (ClusterForge management, Kuma import), but
  no longer send anything to ntfy: up/down goes via web push.
- Firewall: LabBeacon must be able to reach your ntfy server. Subscribe to the topic in the ntfy app (`homepage` by
  default).

---

## Fewer notifications

Per tile, under **edit → check → Alert**:

- *here and on your phone* (default);
- *only here (🔔)*: in the notification centre, not as a push;
- *no (only the timeline)*: no alert, but on the timeline.

Also:

- **Maintenance** on a tile or a group switches its alerts off, and also those of everything that depends on it. The
  dashboard takes over maintenance of a node from ClusterForge.
- **Planned maintenance** (Manage → Planned maintenance): windows in advance, on chosen weekdays (e.g. Sunday
  03:00-04:00 for updates).
- **Dependencies**: if a CT or VM depends on its node (set on the tile), a node that is down gives one alert about
  the node, not one more per CT or VM on it.
- **Remind while down** (per tile): no reminder by default. You can ask for a reminder every so many hours while the
  outage lasts.

Turning on maintenance, pausing a check, muting a cron job or switching off a webhook needs a recent 2FA. You get an
alert about it yourself, also on your phone: it is the first thing someone with a stolen session would do.

---

## What goes where

| What | 🔔 | 📱 | ✉ ntfy |
|---|---|---|---|
| Tile down or reachable again | yes (except *no*) | by the level of the device (not with *only here*) | no |
| Login from a new IP, something shut down | yes | yes, always | with the tick box *also sign-ins and something that was shut down* |
| First login via an Authentik group | yes | yes, always | with the tick box *also sign-ins and something that was shut down* |
| Webhooks (Proxmox, PBS, Home Assistant, ...) | yes | by the level | no |
| Log lines (alert rules) | yes | by the level | no |
| Weekly report | yes | yes, always | no |
| Security, API keys and tokens (table above) | yes | by the level | yes, as a problem with an ID |

---

## Problems

- **No push on the phone**: Settings → Notifications on your phone shows the last error per device, and *test* sends
  a test message. If the push service no longer knows the device (unsubscribed, app removed), turn it on again on
  that device.
- **ntfy sends nothing**: *Send test alert* in the window shows the error. "ConnectError": the container cannot reach
  the ntfy server (firewall).
- **Too many alerts from one tile**: set that tile to *only here*, or give it a dependency on its node.
