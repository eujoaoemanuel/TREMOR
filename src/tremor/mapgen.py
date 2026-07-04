"""Render a static, dark-themed epicentre map as PNG bytes for Discord embeds.

Uses the lightweight ``staticmap`` package (tile fetch + Pillow drawing) so we
avoid the heavy cartopy/GEOS stack. The look mirrors the web dashboard: a dark
CARTO basemap with a glowing marker coloured by intensity.
"""

from __future__ import annotations

import io
import logging

from staticmap import CircleMarker, StaticMap

from .constants import shindo
from .models import Quake

log = logging.getLogger("tremor.mapgen")

# CARTO dark tiles (no API key). {r} retina placeholder is omitted for staticmap.
DARK_TILES = "https://a.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}.png"
ATTRIBUTION = "© OpenStreetMap © CARTO"


def render_quake(quake: Quake, width: int = 800, height: int = 500) -> bytes | None:
    """Return PNG bytes centred on the epicentre, or ``None`` if no location."""
    if not quake.has_location:
        return None

    _, _, hex_colour, _ = shindo(quake.max_scale)
    smap = StaticMap(width, height, url_template=DARK_TILES, tile_size=256)

    # Layered circles fake a glow: large translucent halo + solid core.
    halo = _with_alpha(hex_colour, 70)
    smap.add_marker(CircleMarker((quake.longitude, quake.latitude), halo, 34))
    smap.add_marker(CircleMarker((quake.longitude, quake.latitude), halo, 22))
    smap.add_marker(CircleMarker((quake.longitude, quake.latitude), hex_colour, 12))
    smap.add_marker(CircleMarker((quake.longitude, quake.latitude), "#ffffff", 4))

    zoom = 7 if quake.max_scale >= 40 else 6
    try:
        image = smap.render(zoom=zoom)
    except Exception:  # noqa: BLE001 - network/tile errors shouldn't crash alerts
        log.exception("map render failed for %s", quake.id)
        return None

    buf = io.BytesIO()
    image.save(buf, format="PNG")
    return buf.getvalue()


def _with_alpha(hex_colour: str, alpha: int) -> str:
    """Convert ``#rrggbb`` to an ``#rrggbbaa`` string staticmap/Pillow accepts."""
    return f"{hex_colour}{alpha:02x}"
