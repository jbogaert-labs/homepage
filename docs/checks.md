# Checks

A check looks every minute (or as often as you choose) whether a tile works. That gives the colour of the tile, the
uptime, the alerts and the public status page. This way the dashboard replaces Uptime Kuma.

Setup: **✎ edit → Monitoring** on a tile. With **test now** the check runs once with what is filled in, without
saving.

---

## Which check do you choose?

| Kind | For | Target (empty = from the tile's URL) |
|---|---|---|
| **HTTP(S)** | a website or web app | `https://plex.example.com` |
| **TCP** | a port that must be open (SSH, a database) | `192.0.2.10:22` |
| **TCP with TLS** | LDAPS, SMTPS, IMAPS (636, 465, 993), or mail with STARTTLS (587, 143, 110) | `192.0.2.12:636` |
| **ping** | a device without a service (switch, printer) | `192.0.2.2` |
| **DNS** | does your DNS server (AdGuard) give the right answer? A, AAAA, CNAME, MX, TXT, NS, SRV, CAA, PTR or SOA | `nas.example.com` |
| **push** | a script or backup reports in by itself | (a push address) |
| **Docker container** | is a container running, and not *unhealthy*? | (via your Portainer tile) |
| **Tile API** | an app behind a login, with the keys of the integration | a path and a JSON field |
| **Redis** | does Redis answer `PING`? | `192.0.2.30` (port 6379) |
| **PostgreSQL** | does the database answer? | `192.0.2.31` (port 5432) |
| **MySQL / MariaDB** | does the database send its greeting? | `192.0.2.32` (port 3306) |
| **MongoDB** | does the database answer `hello`? For a replica set the tile shows primary or secondary | `192.0.2.35` (port 27017) |
| **RabbitMQ** | does the broker answer the AMQP header with Connection.Start? Product and version show on the tile | `192.0.2.36` (port 5672) |
| **SQL Server** | does the server answer PRELOGIN? The version (e.g. SQL Server 2022) shows on the tile | `192.0.2.37` (port 1433) |
| **Kafka** | does the broker answer ApiVersions? | `192.0.2.38` (port 9092) |
| **Game server** | does a Steam/Source server answer A2S_INFO (UDP)? Players and map show on the tile | `192.0.2.39` (port 27015) |
| **SNMP** | does the device answer an SNMP v2c GET? sysUpTime by default (the uptime shows on the tile), or your own OID with an expected value | `192.0.2.2` (port 161) |
| **MQTT** | does the broker (Mosquitto) accept a connection? | `192.0.2.33` (port 1883, with TLS 8883) |
| **Minecraft server** | does the server answer, and how many players are there? | `192.0.2.34` (port 25565) |
| **websocket** | does the server upgrade a connection to a websocket (Home Assistant, a chat)? | `wss://ha.example.com/api/websocket` |

In doubt: HTTP for everything with a web page, TCP for the rest.

---

## HTTP

- **Good status codes**: everything below 400 by default; e.g. `200-299,401` if a 401 is normal.
- **Word on the page**: down when the word is missing, or with *must not be there* when it is there.
- **JSON field**: e.g. `status.health` = `ok`. Also the way Uptime Kuma and Gatus write it: `$.status.health`,
  `items[0].name` or `$["a name"]`.
- **Header**: a header in the response that must contain a value, e.g. `server` contains `nginx` (case does not
  matter). Without a value the header just has to be there.
- **A redirect to another host** (usually the Authentik login page) is **down**: the check then sees the login, not
  the app. Tick *redirect to another host is healthy* if that is expected, or use the *Tile API* check.
- **Self-signed**: an https address on a private IP (Proxmox on `:8006`) with its own certificate is healthy, with
  the label *self-signed*. On a name a bad certificate stays down; *ignore certificate errors* switches that off.
- **Method**: GET (default), HEAD, POST, PUT, PATCH, DELETE or OPTIONS, as in Uptime Kuma. A body (JSON, form or
  text) is sent with POST, PUT, PATCH and DELETE.
- **Bypass the cache**: a random `?_cb=` after the address on every check, so Cloudflare or a proxy does not serve a
  stored page while the app itself is down (Kuma 2.0: *cache buster*).
- No passwords in the headers: that is what the *Tile API* check is for, with encrypted keys.

---

## DNS

Choose the **record** and, if you like, the **expected answer**: an IP for A and AAAA, a name for CNAME and NS, the
mail server for MX (with or without priority: `mail.example.com` or `10 mail.example.com`), and for TXT a piece of
text that must be in it (e.g. `v=spf1`). If the name exists but has no such record, the check is down.

Also as in Uptime Kuma: **SRV** (target `_sip._tcp.example.com`; expect the name, `5060 pbx.example.com` or the whole
line `10 5 5060 pbx.example.com`), **CAA** (expect what must be in it, e.g. `letsencrypt.org`), **PTR** (the target
may be an IP, e.g. `192.0.2.245`; expect the name) and **SOA** (expect the name server or the serial number).

---

## TCP with TLS

Tick **TLS** on a TCP check. It then also checks:

- whether the TLS handshake succeeds ("does this port speak TLS?" if it is not TLS);
- whether the certificate is valid, unless you tick *ignore certificate errors*;
- how long the certificate is still valid.

If you check by IP, fill in the **name on the certificate** (e.g. `ldap.example.com`). For mail that only starts TLS
after the greeting, choose **STARTTLS first**: SMTP (587, 25), IMAP (143) or POP3 (110).

---

## Protocols (as in Uptime Kuma)

Redis, PostgreSQL, MySQL/MariaDB, MongoDB, RabbitMQ, SQL Server, Kafka, MQTT, Minecraft, a game server and SNMP open
a connection and say the minimum needed to get an answer. **No password** is sent: if the server asks for a login
(Redis with `requirepass`, Mosquitto without anonymous access), or MySQL refuses the dashboard's IP, it is running.
The tile is then healthy with a note (*asks for a login (is running)*). The target is a host, or host:port if it is
not the default port.

- **Redis** and **MQTT** can also use **TLS** (MQTTS on 8883), with the same certificate check as TCP.
- **Minecraft** (Java edition): the tile shows the number of players and the version, e.g. *3/20 players, 1.21.1*.
- **websocket**: healthy on `101 Switching Protocols` with the right answer from the server. Empty target = the tile's
  URL as `ws://` or `wss://`.

### Per protocol

What the dashboard asks, and when the tile is healthy. No protocol sends a password (except the community for SNMP,
which you fill in yourself).

| Kind | Port | What it asks | Healthy when | On the tile |
|---|---|---|---|---|
| `redis` | 6379 (TCP) | `PING` | `+PONG`, or a login request | *asks for a login* |
| `postgres` | 5432 (TCP) | SSLRequest | `S` or `N` (TLS yes or no) | |
| `mysql` | 3306 (TCP) | nothing: the server starts | the greeting, or *host is not allowed to connect* | *refuses this dashboard (1130)* |
| `mongodb` | 27017 (TCP) | `hello` (OP_MSG) | `ok: 1`, or a login request | *rs0: primary* or *secondary* |
| `rabbitmq` | 5672 (TCP) | the AMQP 0-9-1 header | Connection.Start | *RabbitMQ 3.13.1* |
| `sqlserver` | 1433 (TCP) | PRELOGIN (TDS) | the PRELOGIN response | *SQL Server 2022 (16.0.4135)* |
| `kafka` | 9092 (TCP) | ApiVersions v0 | an answer without an error (also *unsupported version*) | |
| `mqtt` | 1883, with TLS 8883 (TCP) | CONNECT without a user | CONNACK, also with *not authorised* | *asks for a login* |
| `minecraft` | 25565 (TCP) | Server List Ping | a status in JSON | *3/20 players, 1.21.1* |
| `steam` | 27015 (UDP) | A2S_INFO (with the challenge) | an info response | *3/16 players, de_dust2* |
| `snmp` | 161 (UDP) | v2c (or v1) GET of sysUpTime or your OID | an answer without an error, with the expected value | *uptime 3 d 5 h* |
| `websocket` | that of the URL (TCP) | an HTTP upgrade | `101` with the right Sec-WebSocket-Accept | |

Over UDP (game server, SNMP) there is no connection: a server that does not answer is a time-out. For SNMP that is
usually a wrong community: an agent then stays silent.

## Inverted

With *inverted* the check is healthy when it does **not** succeed: a port that must stay closed (telnet, an old
management port), or a server that must be off. If it does succeed, the tile goes down with *Reachable, but this
check is inverted*. Works for HTTP, TCP, ping, DNS and the protocols. A configuration error (no target, a wrong
target) stays red, also inverted.

---

## Certificates

For HTTPS, TCP with TLS, wss:// and Redis or MQTT with TLS the dashboard remembers how long the certificate is still
valid. You get an alert 14 days and again 3 days before it expires. Switch it off per tile: *alert when the
certificate is about to expire*; there you also choose how many days in advance (4 to 90, 14 by default), e.g. for a
wildcard you renew yourself and want to see earlier.

---

## When is it down, and what does it report

- **Slow**: with *slow above (ms)* a healthy tile gets the orange label *slow: 812 ms* when the check is slower than
  the threshold (HTTP, TCP, ping, DNS and the protocols). The tile does not go down and there is no alert.
- **Packet loss** (ping): a ping check sends 3 packets (*packets per ping*, 1 to 10) and the response time is the
  average. From *loss from (%)* (50 by default) the tile gets the orange label *loss: 67 %*; it is only down when not
  a single answer comes back.
- **Down** after 1 to 10 failed checks in a row (3 by default, 1 for push). In between the tile is orange with
  *in doubt (1/3)*; with *when in doubt, again after* it checks faster.
- **Alert**: here and on your phone, only here (🔔), or no (only the timeline). While it is down: no reminder, or
  every hour, every 4 hours or every day. See [Notifications](meldingen.md).
- **Webhook**: every alert about the tile (down, still down, reachable again, the certificate) also goes as JSON to
  your own address: Discord reads `content`, Slack and Mattermost `text`, and Home Assistant or n8n pick from
  `status` (`down` or `up`), `title`, `body`, `level`, `time` and `service`. **test** sends a test message right away.
  The address is not included in an export (Discord puts the key in the address). If the webhook fails, the tile's
  details say so; after an hour also **! Attention**. Tiles are sent in parallel, so a slow webhook does not hold up
  the others. An address to the dashboard itself (localhost) or link-local (169.254.x.x) is refused.
- **Response time**: the tile's details show the average response time next to each uptime percentage (24 hours, 7
  and 30 days, a year), outside maintenance.
- **Dependencies**: if a CT depends on its node, a node that is down gives one alert.
- **Pause** and **maintenance** switch the alerts off. They need a recent 2FA and send an alert themselves: it is the
  first thing someone with a stolen session would do.

---

## Push checks

A script reports in by itself, like Uptime Kuma's push monitors.

1. Choose *push* as the check, save.
2. The tile's mini dashboard → **create push address**.
3. Let the script call that address, e.g. `curl -fsS -m 10 "https://<dashboard>/api/push/<token>?status=up&msg=OK"`.

If the signal stays away longer than the interval plus some slack, or the script reports `status=down`, the tile goes
down. By default the address only works at home; for a VPS tick *also from outside* and add an exception for
`/api/push/*` in Authentik or Cloudflare Access. The address itself is the secret: *new address* makes the old one
invalid right away.

---

## Without DNS

A check on `https://jelly.example.com` would end up at your reverse proxy via DNS. With an NPM (Nginx Proxy Manager)
tile the dashboard sends HTTP checks straight to the server behind NPM (with the same headers), and otherwise to the
IP of NPM with the name attached. Clicking the tile still opens the name. Ping and TCP test the name (so NPM): fill in
the IP of the server as the target if you want the server itself.

---

## Replacing Uptime Kuma

1. **! → settings → Checks on your tiles**: every service from Kuma has a tile with a check.
2. Push monitors: create them here and change host and token in your scripts.
3. Turn on notifications on your phone (🔔 → phone) and send a test.
4. The status page and badges: [Status page](statuspagina.md).
5. Then stop Kuma; keep its data for a few weeks.

---

## History as CSV

In a tile's details the chart has a **CSV** link: time, status, ms and error for the chosen period, to open in a
spreadsheet. A viewer does not see that link.

---

## All fields

This is what each setting is called in an export (`check:` on a tile) and in the API. Empty or missing = the default.

| Field | For | Meaning |
|---|---|---|
| `type` | all | `http`, `tcp`, `ping`, `dns`, `push`, `container`, `api`, `redis`, `postgres`, `mysql`, `mqtt`, `minecraft`, `websocket`, `mongodb`, `rabbitmq`, `sqlserver`, `kafka`, `steam` or `snmp` |
| `target` | all | the target; empty = from the tile's URL |
| `interval` | all | seconds between two checks (15 to 86400, 60 by default) |
| `down_after` | all | down after this many failed checks in a row (1 to 10) |
| `retry_interval` | all | when in doubt, check again faster, after this many seconds |
| `remind_hours` | all | while down: a reminder every this many hours (0 = never) |
| `slow_ms` | http, tcp, ping, dns, redis, postgres, mysql, mqtt, minecraft, websocket, mongodb, rabbitmq, sqlserver, kafka, steam, snmp | the *slow* label above this many ms |
| `ping_count` | ping | packets per ping (1 to 10, 3 by default) |
| `loss_pct` | ping | the *loss* label from this many % (50 by default) |
| `ping_size` | ping | bytes of data per packet, like `ping -s` (1 to 65500, 56 by default): larger to spot an MTU problem |
| `notify` | all | `push` (here and phone), `ntfy` (old: now the same as `push`), `centrum` (only here) or `uit` (off) |
| `webhook` | all | an address that receives every alert as JSON (not in an export) |
| `invert` | http, tcp, ping, dns, redis, postgres, mysql, mqtt, minecraft, websocket, mongodb, rabbitmq, sqlserver, kafka, steam, snmp | `true` = healthy when the check fails |
| `cert_notify` | http, tcp with TLS, redis, mqtt, websocket | `false` = no alert when the certificate is about to expire |
| `cert_days` | http, tcp with TLS, redis, mqtt, websocket | an alert and *Attention* from this many days before it expires (4–90, 14 by default) |
| `paused` | all | `true` = paused |
| `direct` | http, tcp, ping | `false` = check via the name (DNS and NPM), not directly |
| `insecure` | http, tcp with TLS, redis, mqtt, websocket | ignore certificate errors |
| `keyword` | http | a word that must be on the page |
| `keyword_absent` | http | `true` = the word must not be there |
| `keyword_case` | http | `true` = case matters for the word (not by default; as in Kuma) |
| `json_path` | http, api | a JSON field, e.g. `status.health` or `$.items[0].name` |
| `json_value` | http, api | the value that field must have |
| `accept` | http | good status codes, e.g. `200-299,401` |
| `follow_redirects` | http | follow redirects |
| `cache_bust` | http | `true`: a random `?_cb=` after the address, so a cache (Cloudflare, a proxy) does not serve an old page |
| `same_host` | http | old, no longer needed: a redirect to another host is always down |
| `redirect_ok` | http | `true` = a redirect to another host is healthy |
| `timeout` | all | seconds before the check gives up (1 to 60) |
| `method` | http | `GET` (default), `HEAD`, `POST`, `PUT`, `PATCH`, `DELETE` or `OPTIONS` |
| `body` | http | what is sent with POST, PUT, PATCH or DELETE |
| `body_type` | http | `json`, `form` or `text` |
| `headers` | http | extra headers, without passwords |
| `header_name` | http | a header that must be in the response |
| `header_value` | http | what that header must contain |
| `dns_server` | dns | the IP of the DNS server (e.g. AdGuard) |
| `dns_port` | dns | the port of that server (53 by default) |
| `community` | snmp | the community (v2c), `public` by default; not included in an export |
| `oid` | snmp | your own OID, e.g. `1.3.6.1.2.1.1.1.0`; sysUpTime by default |
| `snmp_version` | snmp | `1` for SNMP v1 (old printers and UPSes); v2c by default |
| `record` | dns | `A`, `AAAA`, `CNAME`, `MX`, `TXT`, `NS`, `SRV`, `CAA`, `PTR` or `SOA` |
| `expect` | dns, snmp | the expected answer, e.g. an IP for A; for snmp a piece of text that must be in the value |
| `tls` | tcp, redis, mqtt | also a TLS handshake |
| `tls_name` | tcp with TLS, redis, mqtt | the name on the certificate if the target is an IP |
| `starttls` | tcp with TLS | STARTTLS first: `smtp`, `imap` or `pop3` |
| `portainer_id` | container | the Portainer tile |
| `env` | container | the environment in Portainer |
| `container` | container | the name of the container |
| `path` | api | the path on the tile's API |

---

## Problems

- **All tiles down at once**: the container cannot reach its DNS or the network. One alert instead of a hundred,
  and **!** at the top. Check the container's DNS server.
- **"Redirected to ... (login page?)"**: Authentik sits in front of the app. See HTTP above.
- **"ConnectError"**: the container cannot reach the target, usually the firewall between the VLANs. **Network →
  firewall** gives the rule for OPNsense.
- **"Certificate not trusted"** for TCP with TLS on an IP: fill in the name on the certificate.
- **A tile is grey**: the check no longer gives a result (the worker is not running). Look under **!**.
