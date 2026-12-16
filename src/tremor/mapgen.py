"""Epicentre map for alerts, drawn like a printed seismic bulletin.

No map tiles: the coastline ships with Tremor (Natural Earth 1:10m, cut to the
area around Japan), so a map is drawn even when tile servers are slow or down,
and it looks exactly like the dashboard. The event is plotted the way JMA plots
it: a red × on the epicentre, distance rings at 50 / 100 / 200 km and a stamp
with the numbers. Everything is drawn at 2× and scaled down for crisp lines.
"""

from __future__ import annotations

import asyncio
import io
import json
import logging
import math
from functools import lru_cache
from importlib import resources

from PIL import Image, ImageDraw, ImageFont

from .constants import shindo
from .embeds import parse_jst
from .models import Quake

log = logging.getLogger("tremor.mapgen")

# Same palette as the dashboard's dark theme: a console screen, not a paper chart.
SEA = (5, 8, 12)
LAND = (13, 20, 29)
COAST = (64, 86, 110)
GRID = (21, 31, 43)
PANEL = (9, 14, 20)
LINE = (38, 52, 68)
INK = (227, 233, 239)
MUTED = (107, 122, 139)
ACCENT = (91, 195, 220)
EPICENTRE_RED = (224, 32, 32)
RINGS_KM = (50, 100, 200)
SS = 2  # supersampling factor
CREDIT = "coastline: Natural Earth"


@lru_cache(maxsize=8)
def _font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    name = "IBMPlexMono-SemiBold.ttf" if bold else "IBMPlexMono-Medium.ttf"
    try:
        with resources.as_file(resources.files("tremor.assets") / name) as path:
            return ImageFont.truetype(str(path), size)
    except (OSError, ModuleNotFoundError, FileNotFoundError):
        return ImageFont.load_default(size)


@lru_cache(maxsize=1)
def coastline() -> list[list[list[list[float]]]]:
    """Polygons → rings → [lon, lat]. Loaded once."""
    raw = (resources.files("tremor.assets") / "coast.json").read_text(encoding="utf-8")
    return json.loads(raw)


class Projection:
    """Web Mercator at a fractional zoom, centred on a point."""

    def __init__(self, lon: float, lat: float, zoom: float, width: int, height: int) -> None:
        self.size = 256 * 2 ** zoom
        self.w, self.h = width, height
        self.cx, self.cy = self._world(lon, lat)

    def _world(self, lon: float, lat: float) -> tuple[float, float]:
        s = math.sin(math.radians(max(min(lat, 85.0), -85.0)))
        x = (lon + 180) / 360 * self.size
        y = (0.5 - math.log((1 + s) / (1 - s)) / (4 * math.pi)) * self.size
        return x, y

    def __call__(self, lon: float, lat: float) -> tuple[float, float]:
        x, y = self._world(lon, lat)
        return x - self.cx + self.w / 2, y - self.cy + self.h / 2

    def inverse(self, px: float, py: float) -> tuple[float, float]:
        x, y = px - self.w / 2 + self.cx, py - self.h / 2 + self.cy
        lon = x / self.size * 360 - 180
        lat = math.degrees(math.atan(math.sinh(math.pi - 2 * math.pi * y / self.size)))
        return lon, lat

    def metres_per_px(self, lat: float) -> float:
        return 40075016.686 * math.cos(math.radians(lat)) / self.size


def zoom_for(magnitude: float | None) -> float:
    """Bigger quakes get a wider view so the 200 km ring and the coast both fit."""
    m = magnitude or 0
    return 6.4 if m >= 6.5 else 6.9 if m >= 5 else 7.4


def _draw_land(img: Image.Image, proj: Projection) -> None:
    draw = ImageDraw.Draw(img)
    mask = Image.new("L", img.size, 0)
    mdraw = ImageDraw.Draw(mask)
    margin = 50 * SS
    shown: list[list[tuple[float, float]]] = []
    for polygon in coastline():
        rings = [[proj(lon, lat) for lon, lat in ring] for ring in polygon]
        xs = [x for x, _ in rings[0]]
        ys = [y for _, y in rings[0]]
        if (max(xs) < -margin or min(xs) > img.width + margin
                or max(ys) < -margin or min(ys) > img.height + margin):
            continue
        mdraw.polygon(rings[0], fill=255)
        for hole in rings[1:]:
            mdraw.polygon(hole, fill=0)
        shown.extend(rings)
    img.paste(Image.new("RGB", img.size, LAND), mask=mask)
    for ring in shown:
        draw.line(ring + [ring[0]], fill=COAST, width=int(1.2 * SS), joint="curve")


def _graticule(img: Image.Image, proj: Projection) -> None:
    draw = ImageDraw.Draw(img)
    font = _font(10 * SS)
    west, north = proj.inverse(0, 0)
    east, south = proj.inverse(img.width, img.height)
    for lon in range(math.ceil(west), math.floor(east) + 1):
        x, _ = proj(lon, 0)
        draw.line((x, 0, x, img.height), fill=GRID, width=SS)
        draw.text((x + 4 * SS, 6 * SS), f"{lon}°E", font=font, fill=MUTED)
    for lat in range(math.ceil(south), math.floor(north) + 1):
        _, y = proj(0, lat)
        draw.line((0, y, img.width, y), fill=GRID, width=SS)
        label = f"{lat}°N"
        tw = draw.textbbox((0, 0), label, font=font)[2]
        draw.text((img.width - tw - 8 * SS, y + 3 * SS), label, font=font, fill=MUTED)


def _dashed_circle(draw: ImageDraw.ImageDraw, cx: float, cy: float, r: float, width: int) -> None:
    box = (cx - r, cy - r, cx + r, cy + r)
    step = max(1.5, 14 * SS * 180 / (math.pi * max(r, 1)))   # ~14 px dashes on every ring
    a = 0.0
    while a < 360:
        draw.arc(box, a, min(a + step, 360), fill=ACCENT, width=width)
        a += step * 1.7


def _stamp(draw: ImageDraw.ImageDraw, quake: Quake, x: int, y: int) -> None:
    s = shindo(quake.max_scale)
    origin = parse_jst(quake.time)
    mag = f"M{quake.magnitude:.1f}" if quake.magnitude is not None else "M —"
    depth = ("very shallow" if quake.depth == 0 else
             f"depth {quake.depth} km" if quake.depth is not None else "depth unknown")
    lat, lon = quake.latitude or 0.0, quake.longitude or 0.0
    lines = [
        (f"{mag}  SHINDO {s.label}", _font(21 * SS, bold=True)),
        (f"{abs(lat):.2f}°{'N' if lat >= 0 else 'S'} {abs(lon):.2f}°{'E' if lon >= 0 else 'W'} · {depth}",
         _font(12 * SS)),
        (origin.strftime("%Y-%m-%d %H:%M JST") if origin else quake.time, _font(12 * SS)),
    ]
    pad, gap, swatch = 12 * SS, 6 * SS, 12 * SS
    boxes = [draw.textbbox((0, 0), t, font=f) for t, f in lines]
    w = max(b[2] for b in boxes) + pad * 2 + swatch
    h = sum(b[3] for b in boxes) + gap * (len(lines) - 1) + pad * 2
    draw.rectangle((x, y - h, x + w, y), fill=PANEL, outline=LINE, width=SS)
    draw.rectangle((x, y - h, x + swatch // 2, y), fill=s.hex)
    c = 9 * SS                                     # console-style corner brackets
    draw.line((x - SS, y - h - SS, x + c, y - h - SS), fill=ACCENT, width=SS)
    draw.line((x - SS, y - h - SS, x - SS, y - h + c), fill=ACCENT, width=SS)
    draw.line((x + w + SS, y + SS, x + w - c, y + SS), fill=ACCENT, width=SS)
    draw.line((x + w + SS, y + SS, x + w + SS, y - c), fill=ACCENT, width=SS)
    ty = y - h + pad
    for (text, font), b in zip(lines, boxes, strict=True):
        draw.text((x + swatch + pad, ty), text, font=font, fill=INK)
        ty += b[3] + gap


def render_quake(quake: Quake, width: int = 800, height: int = 480) -> bytes | None:
    """PNG bytes centred on the epicentre, or ``None`` if there is no location yet."""
    if not quake.has_location:
        return None
    lat, lon = quake.latitude, quake.longitude
    W, H = width * SS, height * SS
    proj = Projection(lon, lat, zoom_for(quake.magnitude) + math.log2(SS), W, H)

    img = Image.new("RGB", (W, H), SEA)
    try:
        _draw_land(img, proj)
    except Exception:
        log.exception("coastline unavailable; drawing without it")
    _graticule(img, proj)

    draw = ImageDraw.Draw(img)
    cx, cy = proj(lon, lat)
    mpp = proj.metres_per_px(lat)
    for i in range(0, max(W, H), 10 * SS):        # crosshair through the epicentre
        draw.line((i, cy, i + 3 * SS, cy), fill=LINE, width=SS)
        draw.line((cx, i, cx, i + 3 * SS), fill=LINE, width=SS)
    label_font = _font(11 * SS)
    for km in RINGS_KM:
        r = km * 1000 / mpp
        if r > max(W, H):
            continue
        _dashed_circle(draw, cx, cy, r, width=int(1.3 * SS))
        label = f"{km} km"
        tw, th = draw.textbbox((0, 0), label, font=label_font)[2:]
        lx, ly = cx + r * 0.7071 + 2 * SS, cy - r * 0.7071
        draw.rectangle((lx - 4 * SS, ly - th / 2 - 3 * SS, lx + tw + 4 * SS, ly + th / 2 + 2 * SS), fill=SEA)
        draw.text((lx, ly - th / 2 - 1 * SS), label, font=label_font, fill=ACCENT)

    # the epicentre: JMA marks it with a red ×, haloed so it reads on land and sea alike
    arm = 13 * SS
    for width_, colour in ((11 * SS, SEA), (5 * SS, EPICENTRE_RED)):
        for d in (1, -1):
            draw.line((cx - arm, cy - d * arm, cx + arm, cy + d * arm), fill=colour, width=width_)

    _stamp(draw, quake, 16 * SS, H - 18 * SS)
    small = _font(9 * SS)
    tw, th = draw.textbbox((0, 0), CREDIT, font=small)[2:]
    draw.text((W - tw - 10 * SS, H - th - 8 * SS), CREDIT, font=small, fill=MUTED)
    draw.rectangle((0, 0, W - 1, H - 1), outline=LINE, width=SS)

    out = img.resize((width, height), Image.LANCZOS)
    buf = io.BytesIO()
    out.save(buf, format="PNG", optimize=True)
    return buf.getvalue()


async def render_quake_async(quake: Quake) -> bytes | None:
    """Same as :func:`render_quake`, off the event loop."""
    return await asyncio.to_thread(render_quake, quake)
