"""Discord side of Tremor: relays the feed and answers slash commands.

JMA publishes several reports for one earthquake — an intensity flash within
about a minute, then the epicentre, then the detailed intensities. Tremor posts
**one** message per event and edits it as each report arrives, instead of
flooding the channel with three alerts for the same shake. Early warnings work
the same way: every new issue of an EEW edits the original post.

Commands
--------
/latest [min_shindo]  the most recent earthquake (optionally at or above a level)
/map                  link to the live dashboard
/status               feed health and the alert settings in use
"""

from __future__ import annotations

import io
import logging
from collections import OrderedDict

import aiohttp
import discord
from discord import app_commands

from . import embeds, listener, mapgen
from .config import SANDBOX_WS, Config
from .constants import CODE_EEW, CODE_QUAKE, CODE_TSUNAMI, SCALE, domestic_tsunami, shindo
from .models import EarlyWarning, Quake, TsunamiForecast

log = logging.getLogger("tremor.bot")

HISTORY_URL = "https://api.p2pquake.net/v2/history"
MAP_NAME = "epicentre.png"


class Tremor(discord.Client):
    def __init__(self, config: Config) -> None:
        super().__init__(intents=discord.Intents.default())
        self.config = config
        self.tree = app_commands.CommandTree(self)
        self.feed = listener.FeedStatus()
        self._http: aiohttp.ClientSession | None = None
        # event key -> the message we posted for it, so later reports can edit it
        self._posted: OrderedDict[str, discord.Message] = OrderedDict()

    # ------------------------------------------------------------------ lifecycle
    async def setup_hook(self) -> None:
        self._http = aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=10))
        register_commands(self)
        await self.tree.sync()
        self.loop.create_task(self.relay())

    async def close(self) -> None:
        if self._http:
            await self._http.close()
        await super().close()

    async def on_ready(self) -> None:
        log.info("online as %s · alerts from %s", self.user, shindo(self.config.min_scale).jp)
        await self.change_presence(activity=discord.Activity(
            type=discord.ActivityType.watching, name="地震情報 · JMA feed"))

    async def alert_channel(self) -> discord.abc.Messageable | None:
        cid = self.config.alert_channel_id
        channel = self.get_channel(cid)
        if channel is None:
            try:
                channel = await self.fetch_channel(cid)
            except discord.DiscordException:
                log.error("can't reach channel %s — is the bot in that server, with "
                          "Send Messages / Embed Links / Attach Files?", cid)
                return None
        return channel  # type: ignore[return-value]

    # ------------------------------------------------------------------ relay loop
    async def relay(self) -> None:
        await self.wait_until_ready()
        channel = await self.alert_channel()
        if channel is None:
            return
        async for msg in listener.stream(self.config.ws_url, self.feed):
            code = msg.get("code")
            try:
                if code == CODE_QUAKE:
                    await self.on_quake(channel, Quake.from_payload(msg))
                elif code == CODE_TSUNAMI:
                    await self.on_tsunami(channel, TsunamiForecast.from_payload(msg))
                elif code == CODE_EEW and self.config.relay_eew:
                    await self.on_eew(channel, EarlyWarning.from_payload(msg))
            except Exception:
                log.exception("failed to relay message code=%s id=%s", code, msg.get("id"))

    def should_alert(self, quake: Quake) -> bool:
        if quake.issue_type == "Foreign":
            return False
        _, _, tsunami_alert = domestic_tsunami(quake.tsunami)
        return quake.max_scale >= self.config.min_scale or tsunami_alert

    async def on_quake(self, channel: discord.abc.Messageable, quake: Quake) -> None:
        key = quake.event_key
        if key not in self._posted and not self.should_alert(quake):
            return
        embed = embeds.quake_embed(quake, self.config.lang)
        png = await mapgen.render_quake_async(quake)
        files = []
        if png:
            embed.set_image(url=f"attachment://{MAP_NAME}")
            files = [discord.File(io.BytesIO(png), filename=MAP_NAME)]
        await self._post_or_edit(channel, key, embed, files)

    async def on_tsunami(self, channel: discord.abc.Messageable, forecast: TsunamiForecast) -> None:
        if not forecast.cancelled and forecast.highest_grade in (None, "Unknown"):
            return
        await channel.send(embed=embeds.tsunami_embed(forecast, self.config.lang))

    async def on_eew(self, channel: discord.abc.Messageable, warning: EarlyWarning) -> None:
        if warning.test and self.config.ws_url != SANDBOX_WS:
            log.info("ignoring EEW test message %s", warning.event_id)
            return
        if warning.cancelled and warning.event_key not in self._posted:
            return  # nothing of ours to withdraw
        await self._post_or_edit(channel, warning.event_key, embeds.eew_embed(warning, self.config.lang), [])

    async def _post_or_edit(self, channel: discord.abc.Messageable, key: str,
                            embed: discord.Embed, files: list[discord.File]) -> None:
        previous = self._posted.get(key)
        if previous is not None:
            try:
                await previous.edit(embed=embed, attachments=files)
                self._posted.move_to_end(key)
                return
            except discord.NotFound:
                pass  # someone deleted it; post a fresh one
        message = await channel.send(embed=embed, files=files)
        self._posted[key] = message
        while len(self._posted) > 64:
            self._posted.popitem(last=False)

    # ------------------------------------------------------------------ queries
    async def latest_quake(self, min_scale: int = 10) -> Quake | None:
        assert self._http is not None
        params = {"codes": str(CODE_QUAKE), "limit": "60"}
        async with self._http.get(HISTORY_URL, params=params) as resp:
            resp.raise_for_status()
            data = await resp.json()
        reports = [Quake.from_payload(item) for item in data]
        # newest report per event, skipping overseas quakes and bare intensity flashes
        for q in reports:
            if q.issue_type == "Foreign" or q.max_scale < min_scale:
                continue
            if q.has_location:
                return q
        return next((q for q in reports if q.max_scale >= min_scale), None)


# ---------------------------------------------------------------------- commands
LEVELS = [app_commands.Choice(name=f"{s.jp} · {s.en}", value=s.code) for s in SCALE.values()]


def register_commands(bot: Tremor) -> None:
    @bot.tree.command(name="latest", description="The most recent earthquake in Japan, with a map")
    @app_commands.describe(min_shindo="Only consider earthquakes at least this strong")
    @app_commands.choices(min_shindo=LEVELS)
    async def latest(interaction: discord.Interaction,
                     min_shindo: app_commands.Choice[int] | None = None) -> None:
        await interaction.response.defer(thinking=True)
        floor = min_shindo.value if min_shindo else 10
        try:
            quake = await bot.latest_quake(floor)
        except (aiohttp.ClientError, TimeoutError):
            await interaction.followup.send("The P2PQuake history API didn't answer. Try again in a minute.")
            return
        if quake is None:
            await interaction.followup.send("No earthquake at that level in the recent history.")
            return
        embed = embeds.quake_embed(quake, bot.config.lang)
        png = await mapgen.render_quake_async(quake)
        if png:
            embed.set_image(url=f"attachment://{MAP_NAME}")
            await interaction.followup.send(embed=embed, file=discord.File(io.BytesIO(png), MAP_NAME))
        else:
            await interaction.followup.send(embed=embed)

    @bot.tree.command(name="map", description="Open the live seismic dashboard")
    async def map_(interaction: discord.Interaction) -> None:
        url = bot.config.dashboard_url
        if not url:
            await interaction.response.send_message(
                "No dashboard configured. Host `web/index.html` and set `DASHBOARD_URL` in `.env`.",
                ephemeral=True)
            return
        await interaction.response.send_message(f"**Tremor live map** — {url}")

    @bot.tree.command(name="status", description="Feed health and the alert settings in use")
    async def status(interaction: discord.Interaction) -> None:
        last = bot.feed.last_message_at
        ago = None
        if last:
            secs = int((discord.utils.utcnow() - last).total_seconds())
            ago = (f"{secs} s ago" if secs < 120 else
                   f"{secs // 60} min ago" if secs < 7200 else f"{secs // 3600} h ago")
        embed = embeds.status_embed(
            threshold=bot.config.min_scale,
            eew=bot.config.relay_eew,
            connected=bot.feed.connected,
            last_message=ago,
            dashboard_url=bot.config.dashboard_url,
            sandbox=bot.config.ws_url == SANDBOX_WS,
            lang=bot.config.lang,
        )
        await interaction.response.send_message(embed=embed, ephemeral=True)


def run(config: Config) -> None:
    Tremor(config).run(config.token, log_handler=None)
