"""Discord embeds, laid out like a seismic bulletin rather than a chat message.

Every alert answers the same questions in the same place: how strong, where,
when, how deep, is there a tsunami. Numbers go in a fixed-width readout so they
line up; place names are given in English and in the original Japanese.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

import discord

from . import places
from .constants import ISSUE_TYPES, SCALE, TSUNAMI_GRADES, domestic_tsunami, shindo
from .models import EarlyWarning, Quake, TsunamiForecast, depth_text

JST = timezone(timedelta(hours=9))
SOURCE = "P2P地震情報 · 気象庁 JMA"


def parse_jst(text: str) -> datetime | None:
    """'2024/01/01 16:10:00' (JST) -> aware datetime."""
    for fmt in ("%Y/%m/%d %H:%M:%S.%f", "%Y/%m/%d %H:%M:%S", "%Y/%m/%d %H:%M"):
        try:
            return datetime.strptime(text.strip(), fmt).replace(tzinfo=JST)
        except (ValueError, AttributeError):
            continue
    return None


def scale_ladder(code: int) -> str:
    """The whole JMA scale with the observed level marked: 1 2 3 4 5- 5+ 6- 6+ [7]."""
    return " ".join(f"[{s.label}]" if s.code == code else s.label for s in SCALE.values())


def _coords(lat: float | None, lon: float | None) -> str:
    if lat is None or lon is None:
        return "—"
    ns, ew = ("N" if lat >= 0 else "S"), ("E" if lon >= 0 else "W")
    return f"{abs(lat):.1f}°{ns} {abs(lon):.1f}°{ew}"


def _readout(rows: list[tuple[str, str]]) -> str:
    width = max(len(k) for k, _ in rows)
    return "```\n" + "\n".join(f"{k.ljust(width)}  {v}" for k, v in rows) + "\n```"


def _mag(m: float | None) -> str:
    return f"M{m:.1f}" if m is not None else "M —"


def quake_embed(q: Quake) -> discord.Embed:
    s = shindo(q.max_scale)
    where = places.english(q.place) if q.place else "Epicentre not yet determined"
    kind = ISSUE_TYPES.get(q.issue_type, "Report")

    embed = discord.Embed(
        title=f"{s.jp}　{_mag(q.magnitude)} · {where}",
        description=scale_ladder(q.max_scale),
        colour=s.colour,
        timestamp=parse_jst(q.time),
    )
    embed.set_author(name=f"地震情報 · Earthquake report — {kind}")

    origin = parse_jst(q.time)
    embed.add_field(
        name="Readout",
        value=_readout([
            ("ORIGIN", origin.strftime("%Y-%m-%d %H:%M JST") if origin else (q.time or "—")),
            ("EPICENTRE", _coords(q.latitude, q.longitude)),
            ("DEPTH", depth_text(q.depth)),
            ("MAGNITUDE", _mag(q.magnitude)),
            ("MAX SHINDO", f"{s.label}  ({s.en})"),
        ]),
        inline=False,
    )
    if q.place and places.english(q.place) != q.place:
        embed.add_field(name="震源", value=q.place, inline=True)

    strongest = q.strongest_areas()
    if strongest:
        embed.add_field(
            name="Strongest shaking",
            value="\n".join(f"`{shindo(c).label:>2}`  {places.prefecture(p)}（{p}）" for c, p in strongest),
            inline=True,
        )

    en, jp, alert = domestic_tsunami(q.tsunami)
    embed.add_field(
        name="Tsunami",
        value=f"**{jp} — {en}**" if alert else f"{jp} — {en}",
        inline=False,
    )
    embed.set_footer(text=f"{SOURCE} · updates in place as JMA refines the report")
    return embed


def tsunami_embed(f: TsunamiForecast) -> discord.Embed:
    if f.cancelled:
        return discord.Embed(
            title="津波予報 解除 · Tsunami forecasts lifted",
            description="All tsunami warnings and advisories for Japan have been cancelled.",
            colour=0x4A7C59,
            timestamp=parse_jst(f.time),
        ).set_footer(text=SOURCE)

    grade = f.highest_grade or "Unknown"
    en, jp, hex_ = TSUNAMI_GRADES[grade]
    embed = discord.Embed(
        title=f"{jp} · {en}",
        description="Move away from the coast and follow local instructions."
        if grade in ("Warning", "MajorWarning") else
        "Stay out of the water and away from the shoreline.",
        colour=int(hex_.lstrip("#"), 16),
        timestamp=parse_jst(f.time),
    )
    embed.set_author(name="津波予報 · Tsunami forecast")
    for g in reversed(list(TSUNAMI_GRADES)):
        names = f.areas_by_grade().get(g)
        if not names:
            continue
        g_en, g_jp, _ = TSUNAMI_GRADES[g]
        shown = "、".join(names[:20]) + (f" ほか{len(names) - 20}区域" if len(names) > 20 else "")
        embed.add_field(name=f"{g_jp} · {g_en} ({len(names)})", value=shown[:1024], inline=False)
    embed.set_footer(text=f"{SOURCE} · （直ちに）= arrival expected immediately")
    return embed


def eew_embed(w: EarlyWarning) -> discord.Embed:
    if w.cancelled:
        return discord.Embed(
            title="緊急地震速報 取消 · Early warning cancelled",
            description="The previous early warning for this event was withdrawn.",
            colour=0x8A8478,
        ).set_footer(text=SOURCE)

    s = shindo(w.max_forecast)
    where = places.english(w.place) if w.place else "Location being estimated"
    embed = discord.Embed(
        title=f"緊急地震速報 · Strong shaking expected — {where}",
        description=f"**Forecast {s.jp}** or stronger. Take cover now; don't wait for it to start.",
        colour=0xFF2800,
        timestamp=parse_jst(w.origin_time),
    )
    embed.set_author(name=f"Earthquake Early Warning · issue #{w.serial or '?'}")
    embed.add_field(
        name="Estimate",
        value=_readout([
            ("EPICENTRE", _coords(w.latitude, w.longitude)),
            ("DEPTH", depth_text(w.depth)),
            ("MAGNITUDE", _mag(w.magnitude)),
        ]),
        inline=False,
    )
    regions = w.regions()
    if regions:
        embed.add_field(name="Areas", value="、".join(regions), inline=False)
    embed.set_footer(text=f"{SOURCE} · estimates change within seconds; not an official alert")
    return embed


def status_embed(*, threshold: int, eew: bool, connected: bool, last_message: str | None,
                 dashboard_url: str, sandbox: bool) -> discord.Embed:
    s = shindo(threshold)
    rows = [
        ("FEED", ("sandbox · " if sandbox else "") + ("connected" if connected else "reconnecting…")),
        ("LAST DATA", last_message or "nothing received yet"),
        ("ALERTS FROM", f"{s.label} ({s.jp})"),
        ("EARLY WARNINGS", "relayed" if eew else "off"),
    ]
    embed = discord.Embed(title="Tremor · station status", description=_readout(rows), colour=0x1B1A17)
    if dashboard_url:
        embed.add_field(name="Live map", value=dashboard_url, inline=False)
    return embed
