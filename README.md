<div align="center">

<img src="docs/banner.svg" alt="Tremor" width="820">

**Real-time earthquake & tsunami monitor for Japan — on Discord.**

**TREMOR** — *Tsunami & Real-time Earthquake Monitoring, Observation & Relay.*
It watches the [P2P地震情報 (P2PQuake)][p2pquake] feed and turns it into instant Discord
alerts plus a live, interactive dashboard.

[![Python](https://img.shields.io/badge/python-3.11%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![discord.py](https://img.shields.io/badge/discord.py-2.4-5865F2?logo=discord&logoColor=white)](https://discordpy.readthedocs.io/)
[![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)
[![Data: P2PQuake](https://img.shields.io/badge/data-P2PQuake%20%2F%20JMA-6ee7ff.svg)][p2pquake]

</div>

---

> ⚠️ **Not an official disaster-prevention service.** Tremor relays a community
> data source and is meant for hobby/community use. For life-safety decisions,
> follow the [Japan Meteorological Agency (JMA)][jma] and local authorities.

## What it does

- **Instant alerts.** A WebSocket listener receives earthquake reports, tsunami
  forecasts, and Earthquake Early Warnings (緊急地震速報) the moment they're
  published, and posts a rich embed to your channel.
- **Intensity-aware.** Alerts are coloured and thresholded by the JMA **shindo**
  scale (震度1–7), so you only get pinged for what matters to you.
- **Epicentre maps.** Each alert ships with a dark-themed static map pinpointing
  the epicentre, generated on the fly.
- **Live dashboard.** A standalone web page (`web/index.html`) renders recent
  activity as glowing, pulsing epicentres on an interactive map — light & dark
  mode, an **English / 日本語 toggle**, shindo legend/filter, and a
  seismograph-style readout panel.
- **Slash commands.** `/ultimo`, `/mapa`, `/status`.

## Screenshots

The interactive dashboard, in dark and light mode (English by default, with a 日本語 toggle):

<p align="center">
  <img src="docs/dashboard-dark.svg" alt="Tremor dashboard — dark mode" width="49%">
  <img src="docs/dashboard-light.svg" alt="Tremor dashboard — light mode" width="49%">
</p>

A Discord alert embed, posted automatically when an event crosses your intensity threshold:

<p align="center">
  <img src="docs/alert.svg" alt="Discord earthquake alert embed" width="60%">
</p>

<sub>Images are UI previews rendered to scale; live colours and data come from the P2PQuake feed.</sub>

## How it works

<p align="center">
  <img src="docs/architecture.svg" alt="Tremor architecture" width="90%">
</p>

The listener pushes; the slash commands pull. The web dashboard is fully
self-contained and talks to the API directly from the browser, falling back to
bundled sample data if the network or CORS blocks the request — so it always
looks alive.

## Installation

### 1. Prerequisites

You need **Python 3.11+** and **git**.

<details>
<summary><b>Windows</b></summary>

1. Download Python from [python.org/downloads](https://www.python.org/downloads/).
2. Run the installer and **check “Add python.exe to PATH”** before clicking Install.
3. Install git from [git-scm.com](https://git-scm.com/download/win) (default options are fine).
4. Verify in a new *Command Prompt*: `python --version` and `git --version`.
</details>

<details>
<summary><b>macOS</b></summary>

```bash
# with Homebrew (https://brew.sh)
brew install python git
python3 --version && git --version
```
</details>

<details>
<summary><b>Linux (Debian/Ubuntu)</b></summary>

```bash
sudo apt update
sudo apt install -y python3 python3-venv python3-pip git
python3 --version && git --version
```
</details>

### 2. Get the code

```bash
git clone https://github.com/<you>/tremor.git
cd tremor
```

### 3. Create the Discord bot

<!-- This is the part people get stuck on, so it's spelled out step by step. -->

1. Go to the **[Discord Developer Portal](https://discord.com/developers/applications)** and sign in.
2. Click **New Application**, name it `Tremor`, accept the terms, and **Create**.
3. In the left sidebar open **Bot**. Click **Add Bot** → **Yes, do it!**
4. Under **Privileged Gateway Intents**, you can leave them **off** — Tremor only needs default intents.
5. Click **Reset Token** → **Copy**. This is your `DISCORD_TOKEN`.
   > 🔒 Treat it like a password. If it ever leaks, come back here and reset it.
6. In the sidebar open **OAuth2 → URL Generator**:
   - **Scopes:** check `bot` **and** `applications.commands`.
   - **Bot Permissions:** check `Send Messages`, `Embed Links`, and `Attach Files`.
7. Copy the generated URL at the bottom, open it in your browser, and **invite the bot** to your server.
8. Get your channel ID: in Discord, enable **Settings → Advanced → Developer Mode**, then
   right-click the channel where alerts should appear → **Copy Channel ID**.

Keep the **token** and **channel ID** handy for the next step.

### 4. Run it — plug and play

A single launcher handles everything. The **first** run installs dependencies; every
run **after** that starts the bot automatically.

| OS | How |
|---|---|
| **Windows** | Double-click **`run.bat`** (or run it in a terminal). |
| **macOS / Linux** | `chmod +x run.sh` once, then `./run.sh`. |

What happens:

1. **First run** → creates an isolated `.venv`, installs the dependencies, then creates a
   `.env` file and asks you to fill it in.
2. **Open `.env`** in any text editor and paste your `DISCORD_TOKEN` and `ALERT_CHANNEL_ID`
   (and adjust `MIN_SCALE` if you like).
3. **Run the launcher again** → it detects the finished setup and **starts the bot**.

That's it — leave it running and it will post alerts to your channel.

<details>
<summary>Prefer to do it manually?</summary>

```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env               # then edit it
PYTHONPATH=src python -m tremor    # Windows: set PYTHONPATH=src && python -m tremor
```
</details>

### 5. The dashboard

Just open **`web/index.html`** in any browser — no build step. To make `/mapa` link to it,
host the file (GitHub Pages / Netlify / Cloudflare Pages) and set `DASHBOARD_URL` in
`src/tremor/bot.py`.

### Language (English / 日本語)

The dashboard defaults to **English**. The button in the top bar (**日本語 / EN**)
switches the whole interface between English and Japanese, and your choice is
remembered for next time.

Place names arrive from the API in Japanese (e.g. `石川県能登地方`). In English mode
Tremor translates them on the fly — prefectures, seas, bays, peninsulas and common
sub-regions — so `石川県能登地方` becomes **“Noto region, Ishikawa”** and `日向灘`
becomes **“Hyūganada Sea”**. Anything not in the translation tables falls back to the
original Japanese, so nothing ever breaks.

To add or fix a translation, edit the `PREF`, `REGION` and `SUBREGION` tables near the
top of the script in `web/index.html`. To change the default language, set
`LANG.current` (or clear the saved `tremor-lang` value in your browser).

## Configuration

All configuration is via environment variables (see [`.env.example`](.env.example)):

| Variable | Default | Description |
|---|---|---|
| `DISCORD_TOKEN` | — | Bot token (required). |
| `ALERT_CHANNEL_ID` | — | Channel where alerts are posted (required). |
| `MIN_SCALE` | `30` | Minimum shindo code to alert on (`30` = 震度3). |
| `RELAY_EEW` | `true` | Relay Earthquake Early Warnings. |

Shindo codes: `10`=1, `20`=2, `30`=3, `40`=4, `45`=5弱, `50`=5強, `55`=6弱, `60`=6強, `70`=7.

## Commands

| Command | What it does |
|---|---|
| `/ultimo` | Most recent earthquake, with a generated epicentre map. |
| `/mapa` | Link to the live interactive dashboard. |
| `/status` | Current alert threshold and feed status. |

## Deployment

Tremor needs to stay online to catch alerts. Any always-on host works:

- **Raspberry Pi / home server** — cheap and always on.
- **A small VPS** or a free tier (Fly.io, Railway) — run `python -m tremor`.
- **systemd** on Linux — a sample unit lives in [`docs/tremor.service`](docs/tremor.service).

Host the dashboard as static files anywhere (GitHub Pages, Netlify, Cloudflare
Pages), then set `DASHBOARD_URL` in `src/tremor/bot.py` so `/mapa` points to it.

## Project structure

```
tremor/
├── src/tremor/
│   ├── __main__.py      # entry point (python -m tremor)
│   ├── bot.py           # Discord client, slash commands, alert loop
│   ├── listener.py      # P2PQuake WebSocket + reconnect/dedupe
│   ├── models.py        # defensive parsing into typed objects
│   ├── mapgen.py        # dark epicentre map → PNG
│   ├── constants.py     # shindo scale, colours, tsunami grades
│   └── config.py        # env-based configuration
├── web/index.html       # live interactive dashboard (standalone)
├── docs/                # screenshots, systemd unit
├── run.sh / run.bat     # plug-and-play installer + launcher
├── requirements.txt
└── .env.example
```

## Data source & credits

Seismic data from [P2P地震情報 (P2PQuake)][p2pquake], which relays information
published by the [Japan Meteorological Agency][jma]. Free for commercial and
non-commercial use under its [secondary-use terms](https://www.p2pquake.net/secondary_use/).
Map tiles © [OpenStreetMap](https://www.openstreetmap.org/copyright) contributors,
styled by © [CARTO](https://carto.com/attributions).

## Roadmap

- [ ] Per-guild configuration (threshold & channel via slash command)
- [ ] Region subscriptions ("only alert me for Kansai")
- [ ] Historical `/mapa <date>` snapshots
- [ ] WebSocket relay of tsunami areas onto the dashboard in real time

## License

[MIT](LICENSE) © 2026

[p2pquake]: https://www.p2pquake.net/develop/
[jma]: https://www.jma.go.jp/
