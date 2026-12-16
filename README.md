<p align="center"><img src="docs/banner.png" alt="TREMOR — Tsunami & Real-time Earthquake Monitoring, Observation & Relay" width="900"></p>

Tremor watches Japan's earthquake feed and relays it the way a monitoring
console would: in a Discord channel the moment JMA publishes, and on a live
web page built like a seismic operations screen.

The data is JMA's, relayed by [P2P地震情報 (P2PQuake)][p2pquake]. Tremor is a
community project, **not an official warning service** — for decisions that
matter, follow the [Japan Meteorological Agency][jma] and local authorities.

---

## The dashboard

<p align="center"><img src="docs/dashboard-dark.png" alt="Tremor dashboard, dark theme" width="100%"></p>

One HTML file, no build step. What's on the screen:

- **The map is drawn, not tiled.** The coastline ships inside the page (Natural
  Earth 1:10m), so it loads instantly, works offline and never shows a
  half-loaded grid. Each earthquake is a circle in its **JMA intensity colour**
  — the same palette JMA prints on its own maps — sized by magnitude.
- **The selected event** gets JMA's red **×**, a crosshair, range rings at 50,
  100 and 200 km and a readout with coordinates, depth, magnitude and origin
  time. The newest one sends out sonar rings — faster when it was strong.
- **The side panel** shows the latest felt earthquake in plain words — including
  **what that intensity feels like** — your prefecture's observed shaking, and
  everything felt in the last 24 hours. JMA sends up to three reports per event
  (intensity flash → epicentre → detailed intensities); the page merges them
  instead of listing the same shake three times.
- **The intensity ladder** (bottom left) filters the map and the list to "from
  this level up".
- **Tsunami status** comes from the actual tsunami forecasts (code 552), not
  guessed from earthquake reports.
- **Português / English / 日本語**, **dark and light** themes, JST and UTC
  clocks. Language and theme are remembered.
- **Every panel explains itself.** The small (?) next to each title says what
  it shows — shindo vs. magnitude, what a tsunami advisory means, how late the
  reports are — and the ? in the header opens a guide to the intensity scale.

<p align="center">
  <img src="docs/dashboard-light.png" alt="Light theme in Portuguese" width="68%">
  <img src="docs/dashboard-mobile.png" alt="On a phone" width="22%">
</p>

<sub>Screenshots are the real page, rendered with a replayed set of events so
they don't depend on what happened today.</sub>

If the feed can't be reached the page says so in the header and shows a
labelled sample, so it never sits on a blank screen.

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

## Hosting the dashboard

`web/index.html` is self-contained: put it on GitHub Pages, Cloudflare Pages or
Netlify, or just open it from disk. Then set `DASHBOARD_URL` so `/map` points to it.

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
  P2P -- history API --> W[web/index.html]
```

```
src/tremor/
  __main__.py    entry point (python -m tremor)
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
tests/           pytest suite with real-shaped P2PQuake payloads
tools/           sync_coast.py — copies the coastline into the dashboard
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
coastline. After editing `src/tremor/assets/coast.json`, run
`python tools/sync_coast.py`.

## Data and credits

- Earthquake, tsunami and EEW data: [P2P地震情報][p2pquake], relaying the
  [Japan Meteorological Agency][jma], under its
  [secondary-use terms](https://www.p2pquake.net/secondary_use/).
- Coastline: [Natural Earth](https://www.naturalearthdata.com/) (public domain),
  via [world-atlas](https://github.com/topojson/world-atlas).
- Typeface: [IBM Plex](https://github.com/IBM/plex) (SIL Open Font License,
  `src/tremor/assets/OFL-IBM-Plex.txt`).

## Not yet

- Per-server settings (threshold and channel by slash command).
- Subscriptions by region ("only Kansai").
- Tsunami forecast areas drawn on the dashboard map.

## License

[MIT](LICENSE)

[p2pquake]: https://www.p2pquake.net/develop/
[jma]: https://www.jma.go.jp/
