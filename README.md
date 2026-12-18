<p align="center"><img src="docs/banner.png" alt="TREMOR — Tsunami & Real-time Earthquake Monitoring, Observation & Relay" width="900"></p>

Tremor relays Japan's earthquake information to people who don't read
Japanese — in **Portuguese, English and 日本語** — through a Discord bot and a
web page. It was written with the Brazilian community in Japan in mind (about
212 thousand people), but it works the same for anyone.

The data is JMA's, relayed by [P2P地震情報 (P2PQuake)][p2pquake]. Tremor is a
community project, **not an official warning service** — for decisions that
matter, follow the [Japan Meteorological Agency][jma] and local authorities.

**Three ways to use it — only one needs Discord:**

| | |
|---|---|
| **In the browser** | open **[eujoaoemanuel.github.io/TREMOR](https://eujoaoemanuel.github.io/TREMOR/)** — nothing to install |
| **On your computer** | double-click `run-web.bat` (or `./run-web.sh`): the same page at `http://127.0.0.1:8780`, no token, no account |
| **In a Discord server** | the bot posts each felt earthquake as it's reported — see [The Discord alerts](#the-discord-alerts) |

> **How fast is it?** Tremor is as fast as the reports it relays. JMA's
> intensity flash usually appears 1–2 minutes after the shaking; the detailed
> report a few minutes later. Every alert says how long after the earthquake it
> was received. For seconds-ahead warnings, keep your phone's official
> 緊急地震速報 alerts on — Tremor doesn't replace them.

---

## The page: two views of the same data

### Monitor — for everyone

<p align="center"><img src="docs/dashboard-public.png" alt="Monitor view, dark theme, in Portuguese" width="100%"></p>

- **The latest felt earthquake, in plain words.** Its shindo in JMA's own
  colour, where it was, how long ago, and **what that level feels like**
  ("É difícil ficar em pé…") — the number alone means little to most people.
- **A map built like an operations screen**: the selected event gets JMA's red
  **×**, a crosshair, range rings and a readout of coordinates, depth and
  magnitude; the newest one sends out sonar rings, faster when it was strong.
- **Every panel explains itself**: a (?) next to each title, and a guide to the
  intensity scale behind the ? in the header.
- **"Where are you?"** Pick your prefecture once (remembered on that device)
  and the page tells you what was observed there, for this and every recent
  earthquake.
- **Tsunami status** across the top, from the actual tsunami forecasts
  (code 552), not guessed from earthquake reports.
- **What to do if the ground shakes**, short and general, pointing to the
  official instructions.

### Analyst — for people who read catalogues

<p align="center"><img src="docs/dashboard-analyst.png" alt="Analyst view" width="100%"></p>

- **Catalogue** of the last 24 h, 7 or 30 days: sortable, filterable by region
  or intensity, with each event's **report chain** (intensity flash → epicentre
  → detailed intensities, and how long after origin each arrived) and observed
  intensity by prefecture. JMA's several reports per earthquake are merged into
  one row.
- **Charts** drawn on a plain canvas, following the theme:
  magnitude × time, cumulative count, **Gutenberg–Richter** with an Aki
  maximum-likelihood b-value above the completeness magnitude, **depth
  sections** (W–E and S–N, where the subducting plates show up) and a
  **3D hypocentre view** you can rotate, zoom and exaggerate in depth.
- **Export** what you're looking at as **CSV** or **GeoJSON** (with depth as
  the third coordinate), ready for QGIS or a notebook.
- The b-value comes with its caveat printed under the chart: the feed only
  carries *felt* earthquakes, so the catalogue is incomplete at small magnitudes.

<p align="center">
  <img src="docs/dashboard-3d-ja.png" alt="3D hypocentres, light theme, Japanese" width="68%">
  <img src="docs/dashboard-mobile.png" alt="Monitor view on a phone" width="22%">
</p>

Both views share the same map: the coastline is **bundled in the page**
(Natural Earth 1:10m), so it loads instantly and never shows a half-loaded tile
grid. Earthquakes are circles in their **JMA intensity colour**, sized by
magnitude; the selected one gets JMA's red **×** and rings at 50/100/200 km.
Dark and light themes, PT/EN/日本語, JST and UTC clocks, chosen from your
browser and remembered.

<sub>Screenshots are the real page, rendered with a replayed set of events so
they don't depend on what happened today.</sub>

If the feed can't be reached the header says so and the page shows a labelled
sample, so it never sits on a blank screen.

## The Discord alerts

<p align="center"><img src="docs/epicentre-example.png" alt="Epicentre map attached to an alert" width="640"></p>

Every alert carries the same things in the same place:

```
震度7　M7.6 · Noto region, Ishikawa
1 2 3 4 5- 5+ 6- 6+ [7]

ORIGIN      2024-01-01 16:10 JST
EPICENTRE   37.5°N 137.2°E
DEPTH       16 km
MAGNITUDE   M7.6
MAX SHINDO  7  (Shindo 7)

Strongest shaking   7  Ishikawa（石川県）
                    6- Niigata（新潟県）
Tsunami             津波警報 — Tsunami warning
```

…plus the map above, drawn by the bot itself (same coastline and colours as the
page's dark theme, no tile servers involved).

What makes it pleasant to live with:

- **One message per earthquake.** The intensity flash is posted within about a
  minute; when the epicentre and the detailed report arrive, Tremor **edits that
  same message** instead of posting two more.
- **Early warnings** (緊急地震速報) are posted the same way: each new issue
  updates the original, and a cancellation turns it into "取消 · cancelled".
  P2PQuake's **test** warnings are dropped.
- **Your threshold, written the JMA way.** `MIN_SCALE=5-` means 震度5弱 and up.
  Tsunami advisories always get through.
- **Portuguese or English** (`ALERT_LANG`), place names translated with the
  original kept: `Região de Noto, Ishikawa（石川県能登地方）`.
- **"What this feels like"** under the intensity, and **how long after the
  earthquake** the report arrived.

## Install

You need **Python 3.11+**. On Windows, tick *Add python.exe to PATH* in the
installer.

**1. Create the bot.** In the [Discord Developer Portal](https://discord.com/developers/applications):
*New Application* → *Bot* → *Reset Token* → copy it (treat it like a password).
Under *OAuth2 → URL Generator* tick `bot` and `applications.commands`, then the
permissions **Send Messages**, **Embed Links** and **Attach Files**; open the
generated URL and add the bot to your server. No privileged intents needed.

**2. Get the channel ID.** Discord → *Settings → Advanced → Developer Mode* on,
then right-click the alerts channel → *Copy Channel ID*.

**3. Run it.**

| | |
|---|---|
| Windows | double-click `run.bat` |
| macOS / Linux | `./run.sh` |

The first run creates `.venv`, installs what's needed and writes a `.env` for
you. Paste the token and channel ID into it and run the launcher again. When
`requirements.txt` changes after an update, the launcher reinstalls by itself.

<details>
<summary>Without the launcher</summary>

```bash
python -m venv .venv && source .venv/bin/activate    # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env                                   # then edit it
PYTHONPATH=src python -m tremor                         # Windows: set PYTHONPATH=src && python -m tremor
```
</details>

## Configuration

All in `.env` (see [`.env.example`](.env.example)):

| Variable | Default | |
|---|---|---|
| `DISCORD_TOKEN` | — | Bot token. Required. |
| `ALERT_CHANNEL_ID` | — | Channel for alerts. Required. |
| `MIN_SCALE` | `3` | Lowest intensity that alerts: `1 2 3 4 5- 5+ 6- 6+ 7` (`5弱`, `6強`… and JMA codes like `45` also work). |
| `ALERT_LANG` | `en` | Language of the alerts: `en` or `pt`. |
| `RELAY_EEW` | `true` | Post earthquake early warnings. |
| `DASHBOARD_URL` | empty | Where your hosted `web/index.html` lives; `/map` links to it. |
| `TREMOR_SANDBOX` | `false` | Use P2PQuake's sandbox feed to rehearse with fake events. |

If something is wrong, Tremor says what and stops — e.g. *"MIN_SCALE='8' isn't
a shindo level…"* — instead of printing a stack trace.

## Commands

| | |
|---|---|
| `/latest [min_shindo]` | The most recent earthquake (optionally at or above a level), with its map. |
| `/map` | Link to your dashboard. |
| `/status` | Is the feed connected, when did data last arrive, which threshold is in use. |

## The page without Discord

The dashboard doesn't depend on the bot: it's one HTML file that reads
P2PQuake's history API itself. Three ways to open it:

**Online.** [`.github/workflows/pages.yml`](.github/workflows/pages.yml) publishes
`web/` to GitHub Pages on every push that touches it (one-time setup:
*Settings → Pages → Source: GitHub Actions*). Cloudflare Pages or Netlify work
the same way: it's a static file.

**On your computer, with `tremor web`.** `run-web.bat` / `./run-web.sh` (or
`PYTHONPATH=src python -m tremor web`) serves the page at
`http://127.0.0.1:8780` and opens the browser. It uses the bot's `.venv` but
none of its settings — no token, no `.env`. The page then talks to a small
relay in [`web.py`](src/tremor/web.py) instead of calling P2PQuake directly:

- **one cache for every tab** — answers are kept for 10 s, so several open tabs
  refreshing cost P2PQuake one request;
- **only what the page needs goes out** — `codes`, `limit` and `offset` are
  whitelisted and clamped, so it can't be used as an open proxy;
- **nothing is exposed** — it listens on `127.0.0.1` only and refuses requests
  whose `Host` isn't `127.0.0.1`/`localhost`.

Options: `--port 9000`, `--no-browser`.

**As a file.** Opening `web/index.html` from disk also works; it calls
P2PQuake directly, like the hosted version.

If you run the bot too, set `DASHBOARD_URL` so `/map` points to whichever copy
you use.

## Keeping it running

Any always-on machine works (a Raspberry Pi is plenty). On Linux there's a
systemd unit in [`docs/tremor.service`](docs/tremor.service):

```bash
sudo cp docs/tremor.service /etc/systemd/system/
sudo systemctl daemon-reload && sudo systemctl enable --now tremor
```

The WebSocket listener reconnects on its own with backoff; `/status` shows how
it's doing.

## How it fits together

```mermaid
flowchart LR
  JMA[気象庁 JMA] --> P2P[P2PQuake]
  P2P -- WebSocket --> L[listener.py<br>reconnects · drops duplicates]
  L --> B[bot.py<br>threshold · one message per event]
  B --> E[embeds.py] --> D[(Discord)]
  B --> M[mapgen.py<br>bundled coastline] --> D
  P2P -- history API --> W[web/index.html<br>GitHub Pages · file]
  P2P -- history API --> R[web.py<br>tremor web · cache · 127.0.0.1] --> W2[web/index.html<br>on your computer]
```

```
src/tremor/
  __main__.py    entry point (python -m tremor = bot, python -m tremor web = page)
  web.py         local server for the page + cached relay to P2PQuake
  bot.py         relay loop, post-then-edit, slash commands
  listener.py    WebSocket client with backoff and de-duplication
  models.py      the API's sentinels (-200, -1, 0) turned into honest values
  embeds.py      the bulletin layout
  mapgen.py      epicentre map from the bundled coastline
  places.py      Japanese place names → English / Portuguese
  constants.py   JMA intensity scale and colours, tsunami grades
  config.py      .env parsing with readable errors
  assets/        coastline (Natural Earth) and IBM Plex Mono for map labels
web/index.html   the dashboard
run-web.*        open the dashboard on this computer (no Discord)
.github/         pages.yml — publishes web/ to GitHub Pages
tests/           pytest suite with real-shaped P2PQuake payloads
tools/           sync_dashboard.py — copies coastline and place names into the page
```

## Development

```bash
pip install -r requirements.txt pytest
python -m pytest
```

The tests cover the API's odd corners (unknown coordinates are `-200`, depth
`0` means "very shallow", not "unknown"), the merge of an event's reports into
one message, test early warnings being dropped, the map rendering offline, and
that the dashboard and the bot still agree on colours, place names and
coastline, place names and the "feels like" texts. After editing `places.py`,
`constants.py` or `assets/coast.json`, run `python tools/sync_dashboard.py`.

## Data and credits

- Earthquake, tsunami and EEW data: [P2P地震情報][p2pquake], relaying the
  [Japan Meteorological Agency][jma], under its
  [secondary-use terms](https://www.p2pquake.net/secondary_use/).
- Coastline: [Natural Earth](https://www.naturalearthdata.com/) (public domain),
  via [world-atlas](https://github.com/topojson/world-atlas).
- Typeface: [IBM Plex](https://github.com/IBM/plex) (SIL Open Font License,
  `src/tremor/assets/OFL-IBM-Plex.txt`).

## Not yet

- Per-server settings (threshold, channel and language by slash command).
- Slash-command replies in Portuguese (alerts already are).
- Subscriptions by region ("only Kansai").
- Tsunami forecast areas drawn on the dashboard map.
- JMA's own XML feed as a second source, to cross-check P2PQuake.

## License

[MIT](LICENSE)

[p2pquake]: https://www.p2pquake.net/develop/
[jma]: https://www.jma.go.jp/
