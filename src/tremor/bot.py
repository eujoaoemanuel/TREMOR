"""Discord bot: relays P2PQuake alerts and answers slash commands.

Commands
--------
/ultimo  — the most recent earthquake, with a generated epicentre map
/status  — how the bot is doing and what it's watching
/mapa    — a link to the live interactive dashboard

The alert loop consumes the WebSocket stream and posts an embed whenever an
earthquake meets the configured intensity threshold (or an EEW arrives).
"""

from __future__ import annotations

import logging

import aiohttp
import discord
from discord import app_commands

from . import listener, mapgen
from .config import Config
from .constants import (
    CODE_EEW,
    CODE_QUAKE,
    CODE_TSUNAMI,
    shindo,
    tsunami,
)
from .models import Quake, TsunamiForecast

log = logging.getLogger("tremor.bot")

HISTORY_URL = "https://api.p2pquake.net/v2/history"
# Set this to your deployed dashboard URL (see web/index.html).
DASHBOARD_URL = "https://your-tremor-dashboard.example"


class Tremor(discord.Client):
    def __init__(self, config: Config) -> None:
        super().__init__(intents=discord.Intents.default())
        self.config = config
        self.tree = app_commands.CommandTree(self)
        self._session: aiohttp.ClientSession | None = None

    async def setup_hook(self) -> None:
        self._session = aiohttp.ClientSession()
        register_commands(self)
        await self.tree.sync()
        self.loop.create_task(self.alert_loop())

    async def close(self) -> None:
        if self._session:
            await self._session.close()
        await super().close()

    async def fetch_latest_quake(self) -> Quake | None:
        assert self._session is not None
        params = {"codes": str(CODE_QUAKE), "limit": "1"}
        async with self._session.get(HISTORY_URL, params=params) as resp:
            data = await resp.json()
        return Quake.from_payload(data[0]) if data else None

    async def on_ready(self) -> None:
        log.info("logged in as %s (watching min_scale=%s)", self.user, self.config.min_scale)
        await self.change_presence(
            activity=discord.Activity(type=discord.ActivityType.watching, name="Japan · 地震")
        )

    async def alert_loop(self) -> None:
        await self.wait_until_ready()
        channel = self.get_channel(self.config.alert_channel_id)
        if channel is None:
            log.error("alert channel %s not found", self.config.alert_channel_id)
            return

        async for msg in listener.stream():
            code = msg.get("code")
            try:
                if code == CODE_QUAKE:
                    await self._handle_quake(channel, msg)
                elif code == CODE_TSUNAMI:
                    await self._handle_tsunami(channel, msg)
                elif code == CODE_EEW and self.config.relay_eew:
                    await self._handle_eew(channel, msg)
            except Exception:  # noqa: BLE001 - never let one bad message kill the loop
                log.exception("failed to handle message code=%s", code)

    async def _handle_quake(self, channel: discord.abc.Messageable, msg: dict) -> None:
        quake = Quake.from_payload(msg)
        if quake.max_scale < self.config.min_scale:
            return
        embed = quake_embed(quake)
        png = mapgen.render_quake(quake)
        if png:
            file = discord.File(_bytes_io(png), filename="epicenter.png")
            embed.set_image(url="attachment://epicenter.png")
            await channel.send(embed=embed, file=file)
        else:
            await channel.send(embed=embed)

    async def _handle_tsunami(self, channel: discord.abc.Messageable, msg: dict) -> None:
        forecast = TsunamiForecast.from_payload(msg)
        grade = forecast.highest_grade
        if grade == "None" and not forecast.cancelled:
            return
        await channel.send(embed=tsunami_embed(forecast))

    async def _handle_eew(self, channel: discord.abc.Messageable, msg: dict) -> None:
        eq = msg.get("earthquake", {}) or {}
        h = eq.get("hypocenter", {}) or {}
        embed = discord.Embed(
            title="⚡ Earthquake Early Warning · 緊急地震速報",
            description=f"**{h.get('name', 'Unknown region')}** — strong shaking may be imminent.",
            colour=0xF97316,
        )
        if h.get("magnitude") not in (None, "", "-1"):
            embed.add_field(name="Estimated magnitude", value=f"M {h['magnitude']}")
        embed.set_footer(text="Source: P2PQuake / JMA · take cover if you feel shaking")
        await channel.send(embed=embed)


# --------------------------------------------------------------------------- #
# Embeds
# --------------------------------------------------------------------------- #
def quake_embed(q: Quake) -> discord.Embed:
    label, jp, _hex, colour = shindo(q.max_scale)
    tsu_text, tsu_alert = tsunami(q.tsunami)
    embed = discord.Embed(
        title=f"🌊 Earthquake · {q.place}",
        description=f"Maximum intensity **{jp}** (shindo {label})",
        colour=colour,
    )
    embed.add_field(name="Magnitude", value=f"M {q.magnitude if q.magnitude is not None else '–'}")
    embed.add_field(name="Depth", value=q.depth)
    embed.add_field(name="Time (JST)", value=q.time or "unknown")
    if tsu_alert:
        embed.add_field(name="⚠️ Tsunami", value=tsu_text, inline=False)
    embed.set_footer(text="Source: P2P地震情報 (P2PQuake) · JMA")
    return embed


def tsunami_embed(f: TsunamiForecast) -> discord.Embed:
    grade = f.highest_grade
    text, _ = tsunami(grade)
    if f.cancelled:
        return discord.Embed(
            title="✅ Tsunami advisory lifted",
            description="Previously issued tsunami forecasts have been cancelled.",
            colour=0x22C55E,
        )
    embed = discord.Embed(title="🌊 Tsunami forecast", description=text, colour=0xA855F7)
    named = [a.get("name", "?") for a in f.areas][:12]
    if named:
        embed.add_field(name="Affected areas", value="、".join(named), inline=False)
    embed.set_footer(text="Source: P2P地震情報 (P2PQuake) · JMA")
    return embed


# --------------------------------------------------------------------------- #
# Slash commands
# --------------------------------------------------------------------------- #
def register_commands(bot: "Tremor") -> None:
    @bot.tree.command(name="ultimo", description="Show the most recent earthquake in Japan")
    async def ultimo(interaction: discord.Interaction) -> None:
        await interaction.response.defer(thinking=True)
        quake = await bot.fetch_latest_quake()
        if quake is None:
            await interaction.followup.send("No recent earthquake data available.")
            return
        embed = quake_embed(quake)
        png = mapgen.render_quake(quake)
        if png:
            file = discord.File(_bytes_io(png), filename="epicenter.png")
            embed.set_image(url="attachment://epicenter.png")
            await interaction.followup.send(embed=embed, file=file)
        else:
            await interaction.followup.send(embed=embed)

    @bot.tree.command(name="mapa", description="Open the live interactive seismic map")
    async def mapa(interaction: discord.Interaction) -> None:
        embed = discord.Embed(
            title="🗺️ Tremor live map",
            description=f"Interactive real-time dashboard for Japan:\n{DASHBOARD_URL}",
            colour=0x6EE7FF,
        )
        await interaction.response.send_message(embed=embed)

    @bot.tree.command(name="status", description="Show what Tremor is currently watching")
    async def status(interaction: discord.Interaction) -> None:
        _, jp, _hex, _c = shindo(bot.config.min_scale)
        embed = discord.Embed(title="🐟 Tremor status", colour=0x6EE7FF)
        embed.add_field(name="Alert threshold", value=f"{jp} and above")
        embed.add_field(name="EEW relay", value="on" if bot.config.relay_eew else "off")
        embed.add_field(name="Feed", value="P2PQuake WebSocket")
        await interaction.response.send_message(embed=embed, ephemeral=True)


# --------------------------------------------------------------------------- #
def _bytes_io(data: bytes):
    import io

    return io.BytesIO(data)


def run(config: Config) -> None:
    bot = Tremor(config)
    bot.run(config.token, log_handler=None)
