"""Discord embeds, laid out like a seismic bulletin rather than a chat message.

Every alert answers the same questions in the same place: how strong, where,
when, how deep, is there a tsunami, and what does that strength feel like.
Numbers go in a fixed-width readout so they line up; place names are given in
the alert language and in the original Japanese.

Alerts can be written in English or Portuguese (``ALERT_LANG``). Portuguese
exists for the ~200 000 Brazilians who live in Japan and don't all read Japanese.
"""

from __future__ import annotations

from datetime import timedelta, timezone

import discord

from . import places
from .constants import FEEL, SCALE, TSUNAMI_GRADES, Shindo, domestic_tsunami, shindo
from .models import EarlyWarning, Quake, TsunamiForecast, parse_jst

JST = timezone(timedelta(hours=9))
SOURCE = "P2P地震情報 · 気象庁 JMA"

T: dict[str, dict[str, str]] = {
    "en": {
        "report": "地震情報 · Earthquake report — {kind}", "readout": "Readout",
        "origin": "ORIGIN", "epicentre": "EPICENTRE", "depth": "DEPTH", "magnitude": "MAGNITUDE",
        "max": "MAX SHINDO", "pending": "Epicentre not yet determined", "strongest": "Strongest shaking",
        "feel": "What {s} feels like", "tsunami": "Tsunami", "footer": "updates in place as JMA refines the report",
        "unknown": "unknown", "shallow": "very shallow",
        "lifted_t": "津波予報 解除 · Tsunami forecasts lifted",
        "lifted_d": "All tsunami warnings and advisories for Japan have been cancelled.",
        "move": "Move away from the coast and follow local instructions.",
        "stay": "Stay out of the water and away from the shoreline.",
        "forecast": "津波予報 · Tsunami forecast", "immediate": "（直ちに）= arrival expected immediately",
        "eew_cancel_t": "緊急地震速報 取消 · Early warning cancelled",
        "eew_cancel_d": "The previous early warning for this event was withdrawn.",
        "eew_t": "緊急地震速報 · Strong shaking expected — {where}",
        "eew_d": "**Forecast {s}** or stronger. Take cover now; don't wait for it to start.",
        "eew_a": "Earthquake Early Warning · issue #{n}", "estimate": "Estimate", "areas": "Areas",
        "eew_f": "estimates change within seconds; not an official alert", "locating": "Location being estimated",
        "kinds": {"ScalePrompt": "Intensity flash", "Destination": "Epicentre report",
                  "ScaleAndDestination": "Epicentre & intensity", "DetailScale": "Detailed intensities",
                  "Foreign": "Overseas earthquake", "Other": "Report"},
        "status": "Tremor · station status", "feed": "FEED", "last": "LAST DATA", "from": "ALERTS FROM",
        "eews": "EARLY WARNINGS", "relayed": "relayed", "off": "off", "connected": "connected",
        "reconnecting": "reconnecting…", "nothing": "nothing received yet", "map": "Live map",
        "delay": "RECEIVED", "delay_v": "{s} after the quake",
    },
    "pt": {
        "report": "地震情報 · Boletim de terremoto — {kind}", "readout": "Leitura",
        "origin": "ORIGEM", "epicentre": "EPICENTRO", "depth": "PROFUND.", "magnitude": "MAGNITUDE",
        "max": "SHINDO MÁX.", "pending": "Epicentro ainda não determinado", "strongest": "Onde tremeu mais",
        "feel": "Como é um {s}", "tsunami": "Tsunami", "footer": "esta mensagem é atualizada conforme o JMA detalha",
        "unknown": "desconhecida", "shallow": "muito rasa",
        "lifted_t": "津波予報 解除 · Avisos de tsunami encerrados",
        "lifted_d": "Todos os alertas e avisos de tsunami no Japão foram cancelados.",
        "move": "Afaste-se do litoral e siga as orientações locais.",
        "stay": "Saia da água e fique longe da orla.",
        "forecast": "津波予報 · Previsão de tsunami", "immediate": "（直ちに）= chegada esperada imediatamente",
        "eew_cancel_t": "緊急地震速報 取消 · Alerta antecipado cancelado",
        "eew_cancel_d": "O alerta antecipado anterior para este evento foi retirado.",
        "eew_t": "緊急地震速報 · Tremor forte a caminho — {where}",
        "eew_d": "**Previsão: {s}** ou mais. Proteja-se agora; não espere começar.",
        "eew_a": "Alerta antecipado de terremoto · emissão nº {n}", "estimate": "Estimativa", "areas": "Áreas",
        "eew_f": "a estimativa muda em segundos; não é um alerta oficial", "locating": "Localização em estimativa",
        "kinds": {"ScalePrompt": "Boletim rápido de intensidade", "Destination": "Boletim do epicentro",
                  "ScaleAndDestination": "Epicentro e intensidade", "DetailScale": "Intensidades detalhadas",
                  "Foreign": "Terremoto no exterior", "Other": "Boletim"},
        "status": "Tremor · estado da estação", "feed": "FONTE", "last": "ÚLTIMO DADO", "from": "ALERTA A PARTIR DE",
        "eews": "ALERTA ANTECIPADO", "relayed": "repassado", "off": "desligado", "connected": "conectada",
        "reconnecting": "reconectando…", "nothing": "nada recebido ainda", "map": "Mapa ao vivo",
        "delay": "RECEBIDO", "delay_v": "{s} depois do tremor",
    },
}

GRADES_PT = {"Unknown": "Desconhecido", "Watch": "Aviso de tsunami", "Warning": "Alerta de tsunami",
             "MajorWarning": "Alerta de grande tsunami"}
DOMESTIC_PT = {"None": "Sem risco de tsunami", "Unknown": "Situação de tsunami desconhecida",
               "Checking": "Risco de tsunami em análise", "NonEffective": "Leve variação do mar, sem danos esperados",
               "Watch": "Aviso de tsunami", "Warning": "Alerta de tsunami"}


def _t(lang: str) -> dict:
    return T.get(lang, T["en"])


def _level(s: Shindo, lang: str) -> str:
    return s.pt if lang == "pt" else s.en


def elapsed(seconds: int) -> str:
    return f"{seconds} s" if seconds < 120 else f"{seconds // 60} min {seconds % 60:02d} s"


def scale_ladder(code: int) -> str:
    """The whole JMA scale with the observed level marked: 1 2 3 4 5- 5+ 6- 6+ [7]."""
    return " ".join(f"[{s.label}]" if s.code == code else s.label for s in SCALE.values())


def _coords(lat: float | None, lon: float | None) -> str:
    if lat is None or lon is None:
        return "—"
    ns, ew = ("N" if lat >= 0 else "S"), ("E" if lon >= 0 else "W")
    return f"{abs(lat):.1f}°{ns} {abs(lon):.1f}°{ew}"


def _depth(depth: int | None, lang: str) -> str:
    t = _t(lang)
    return t["unknown"] if depth is None else t["shallow"] if depth == 0 else f"{depth} km"


def _readout(rows: list[tuple[str, str]]) -> str:
    width = max(len(k) for k, _ in rows)
    return "```\n" + "\n".join(f"{k.ljust(width)}  {v}" for k, v in rows) + "\n```"


def _mag(m: float | None) -> str:
    return f"M{m:.1f}" if m is not None else "M —"


def quake_embed(q: Quake, lang: str = "en") -> discord.Embed:
    t = _t(lang)
    s = shindo(q.max_scale)
    where = places.translate(q.place, lang) if q.place else t["pending"]

    embed = discord.Embed(
        title=f"{s.jp}　{_mag(q.magnitude)} · {where}",
        description=scale_ladder(q.max_scale),
        colour=s.colour,
        timestamp=parse_jst(q.time),
    )
    embed.set_author(name=t["report"].format(kind=t["kinds"].get(q.issue_type, t["kinds"]["Other"])))

    origin = parse_jst(q.time)
    rows = [
        (t["origin"], origin.strftime("%Y-%m-%d %H:%M JST") if origin else (q.time or "—")),
        (t["epicentre"], _coords(q.latitude, q.longitude)),
        (t["depth"], _depth(q.depth, lang)),
        (t["magnitude"], _mag(q.magnitude)),
        (t["max"], f"{s.label}  ({_level(s, lang)})"),
    ]
    if q.delay_seconds is not None:
        rows.append((t["delay"], t["delay_v"].format(s=elapsed(q.delay_seconds))))
    embed.add_field(name=t["readout"], value=_readout(rows), inline=False)
    if q.place and places.translate(q.place, lang) != q.place:
        embed.add_field(name="震源", value=q.place, inline=True)

    strongest = q.strongest_areas()
    if strongest:
        embed.add_field(
            name=t["strongest"],
            value="\n".join(f"`{shindo(c).label:>2}`  {places.prefecture(p)}（{p}）" for c, p in strongest),
            inline=True,
        )
    if s.code in FEEL:
        embed.add_field(name=t["feel"].format(s=s.jp), value=FEEL[s.code][lang if lang in ("en", "pt") else "en"],
                        inline=False)

    en, jp, alert = domestic_tsunami(q.tsunami)
    label = DOMESTIC_PT.get(q.tsunami, en) if lang == "pt" else en
    embed.add_field(name=t["tsunami"], value=f"**{jp} — {label}**" if alert else f"{jp} — {label}", inline=False)
    embed.set_footer(text=f"{SOURCE} · {t['footer']}")
    return embed


def tsunami_embed(f: TsunamiForecast, lang: str = "en") -> discord.Embed:
    t = _t(lang)
    if f.cancelled:
        return discord.Embed(title=t["lifted_t"], description=t["lifted_d"], colour=0x4A7C59,
                             timestamp=parse_jst(f.time)).set_footer(text=SOURCE)

    grade = f.highest_grade or "Unknown"
    en, jp, hex_ = TSUNAMI_GRADES[grade]
    name = GRADES_PT[grade] if lang == "pt" else en
    embed = discord.Embed(
        title=f"{jp} · {name}",
        description=t["move"] if grade in ("Warning", "MajorWarning") else t["stay"],
        colour=int(hex_.lstrip("#"), 16),
        timestamp=parse_jst(f.time),
    )
    embed.set_author(name=t["forecast"])
    groups = f.areas_by_grade()
    for g in reversed(list(TSUNAMI_GRADES)):
        names = groups.get(g)
        if not names:
            continue
        g_en, g_jp, _ = TSUNAMI_GRADES[g]
        shown = "、".join(names[:20]) + (f" ほか{len(names) - 20}区域" if len(names) > 20 else "")
        embed.add_field(name=f"{g_jp} · {GRADES_PT[g] if lang == 'pt' else g_en} ({len(names)})",
                        value=shown[:1024], inline=False)
    embed.set_footer(text=f"{SOURCE} · {t['immediate']}")
    return embed


def eew_embed(w: EarlyWarning, lang: str = "en") -> discord.Embed:
    t = _t(lang)
    if w.cancelled:
        return discord.Embed(title=t["eew_cancel_t"], description=t["eew_cancel_d"],
                             colour=0x8A8478).set_footer(text=SOURCE)
    s = shindo(w.max_forecast)
    where = places.translate(w.place, lang) if w.place else t["locating"]
    embed = discord.Embed(title=t["eew_t"].format(where=where), description=t["eew_d"].format(s=s.jp),
                          colour=0xFF2800, timestamp=parse_jst(w.origin_time))
    embed.set_author(name=t["eew_a"].format(n=w.serial or "?"))
    embed.add_field(name=t["estimate"], value=_readout([
        (t["epicentre"], _coords(w.latitude, w.longitude)),
        (t["depth"], _depth(w.depth, lang)),
        (t["magnitude"], _mag(w.magnitude)),
    ]), inline=False)
    regions = w.regions()
    if regions:
        embed.add_field(name=t["areas"], value="、".join(regions), inline=False)
    embed.set_footer(text=f"{SOURCE} · {t['eew_f']}")
    return embed


def status_embed(*, threshold: int, eew: bool, connected: bool, last_message: str | None,
                 dashboard_url: str, sandbox: bool, lang: str = "en") -> discord.Embed:
    t = _t(lang)
    s = shindo(threshold)
    rows = [
        (t["feed"], ("sandbox · " if sandbox else "") + (t["connected"] if connected else t["reconnecting"])),
        (t["last"], last_message or t["nothing"]),
        (t["from"], f"{s.label} ({s.jp})"),
        (t["eews"], t["relayed"] if eew else t["off"]),
    ]
    embed = discord.Embed(title=t["status"], description=_readout(rows), colour=0x1B1A17)
    if dashboard_url:
        embed.add_field(name=t["map"], value=dashboard_url, inline=False)
    return embed
