# The public status page

A page without login at `/status`, like the status page of Uptime Kuma. You choose which tiles are on it and under
which name. Visitors only see whether things work, the uptime and the outages. They see nothing about how your
network is put together.

The page is off by default. While it is off, `/status`, the badges and the feed return a 404.

---

## Turning it on

1. **Settings → Public status page**.
2. Tick *status page on*. Give it a title and, if you like, an explanation at the top.
3. Tick the tiles that should be on it. Per tile you can give a **name on the page**, e.g. "Movies" instead of
   "plex-lxc-104". Leave it empty and the name of the tile is used.
4. *Save*. Open `/status` in a private window to see what a visitor sees.

Per tile you can also give a **section**, e.g. "Media" or "Home": tiles with the same section are listed together
under that heading, like the groups on an Uptime Kuma status page. Give no tile a section and it is one list.

A tile you delete later disappears from the page by itself. The tiles are in the same order as on the dashboard.

---

## What is on it

- **At the top** the overall state: *All systems working*, *Outage* (with the number) or *Maintenance in progress*.
- **Per tile**:
    - up, down, maintenance or `?` (no check yet, or the check is paused);
    - the uptime over 24 hours, 7 days and 30 days;
    - a bar of 30 days, one stripe per day (UTC);
    - in maintenance: until when.
- **Outages of the last 7 days**: which tile, from when to when, and how long. Ongoing outages come first. At most
  20 are shown.
- **Explanation of an outage** (optional): the bottom of the window lists the outages of the week. Add a short text
  ("disk replaced, works again") and it shows under the outage and in the feed. Clearing it removes it.
- **Planned maintenance**: what starts in the next 7 days, from **Manage → Planned maintenance**, for the tiles on
  the page (a window on a group counts for the chosen tiles in that group). It shows from when to when and the names
  on the page, not the name of the window. At most 20.
- **Tiles by tag**: the filter above the list also takes `#tag`, and *choose all with that tag* ticks every tile with
  that tag at once; *untick* removes them again in one go (then still Save). The tags themselves never appear on the
  page.
- **Message at the top** (optional): e.g. "Saturday 9:00-10:00 planned maintenance on the NAS". You choose the kind
  *info*, *maintenance* or *outage*, which sets the colour. Leave it empty for no message.

The page follows the visitor's system theme: light or dark.

During an outage it is also in the title of the browser tab (*(1 outage) Home*), during maintenance
*(maintenance) Home*: you see it in a pinned tab without looking at it.

An open page refreshes every minute. The server computes it at most every 30 seconds, however many visitors there
are.

---

## Response time

With *show the average response time over 24 hours* each tile shows how fast it answered on average (outside
maintenance) next to its uptime, like an Uptime Kuma status page. Off by default. On a phone it is hidden, like the
uptime.

---

## Search engines

By default the dashboard asks search engines not to index `/status`, the badges and the feed (`noindex`). A badge in
a README or wiki stays visible. If you want `/status` to be found, tick *may appear in search engines*. The badges,
the feed and the rest of the dashboard (login page, API) always stay `noindex`.

---

## What never appears on it

- Addresses, IPs, ports or URLs of tiles.
- Error messages (e.g. `ConnectError 192.0.2.50`), notes, groups and pages.
- Tiles you did not tick, also not in the outages.
- Response times (except on the ping badge, if you place it somewhere yourself).

A test (`test_statuspagina.py`) checks this on every change.

---

## Badges

Every tile on the page has four badges (SVG), like in Uptime Kuma, e.g. for a README or wiki:

| Badge | Address | Colour |
|---|---|---|
| status | `/api/openbaar/badge/<id>.svg` | green up, red down, orange maintenance, grey `?` |
| uptime (24 hours) | `/api/openbaar/badge/<id>/uptime.svg` | green from 99%, orange from 95%, otherwise red |
| ping (average, last hour) | `/api/openbaar/badge/<id>/ping.svg` | green under 500 ms, orange under 2 s, otherwise red |
| certificate (days valid) | `/api/openbaar/badge/<id>/certificaat.svg` | green from 14 days, orange from 3, otherwise red; grey `—` without a certificate |

Parameters:

- `?label=My text`: your own text on the left of the badge (at most 40 characters), instead of the name of the tile.
- `uptime.svg?dagen=7` or `?dagen=30`: the uptime over 7 or 30 days (24 hours by default).
- `ping.svg?uur=24`: the average response time over 24 hours (the last hour by default).

The certificate badge shows what the check saw: an HTTPS check, or a TCP or protocol check with TLS.

You find the markdown in the window: tick the tile, *Save*, then click **badge** next to the tile. The badge shows
the name you chose for the page.

---

## The feed

The outages and the message at the top are also in an Atom feed at `/api/openbaar/status.atom`, like the
subscriptions of Statuspage. Paste that address into a feed reader (e.g. FreshRSS, Miniflux or Thunderbird). The
bottom of `/status` also has a link *follow (feed)*.

- You get an item when an outage starts, and a new item when it is over, with how long it lasted.
- The message at the top is an item too. Change the text and it becomes a new item.
- The feed follows the same rules as the page: only the chosen tiles, with their name on the page.

---

## From outside

Visitors from outside only reach `/status` if your reverse proxy (or tunnel) lets them through. If Authentik sits in
front of the dashboard as forward auth, add an exception without login in Nginx Proxy Manager (Advanced), as in
[Authentik, B step 4](https://github.com/jbogaert-labs/labbeacon/blob/main/docs/authentik.md#b-forward-auth-via-npm)
(in Dutch):

```nginx
location ~ ^/(status$|api/openbaar/|assets/|favicon\.svg$|manifest\.webmanifest$) {
    proxy_pass $forward_scheme://$server:$port;
}
```

- `/status` is the page itself, `/api/openbaar/` the data, the badges and the feed.
- `/assets/`, the icon and the manifest are the files of the page. They contain no data.

Everything else stays behind Authentik. The routes under `/api/openbaar/` answer at most 120 times a minute per IP.
Anyone asking more often gets a 429 (*try again shortly*).

Only want the page at home? Then leave the exception out of the proxy.

---

## Problems

- **"There is no status page here."**: the page is off. Turn it on in Settings → Public status page.
- **From outside you land on the Authentik login, or the page stays empty**: the exception in the proxy is missing or
  incomplete (see above; without `/assets/` the page does not load).
- **A tile shows `?`**: that tile has no check, or the check is paused. Give it a check in the dashboard.
- **A badge returns 404**: the tile is not (or no longer) on the page, or the page is off.
- **The uptime shows `—`**: there are no checks in that period yet, e.g. right after adding the tile.
