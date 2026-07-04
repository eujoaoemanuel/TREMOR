"""Seismic constants: JMA intensity (shindo) scale, colours and tsunami grades.

The colour palette mirrors the web dashboard so alerts and the map stay visually
consistent. Values are the ``maxScale`` codes used by the P2PQuake API.
"""

from __future__ import annotations

# maxScale code -> (short label, Japanese label, hex colour, int colour for Discord)
SHINDO: dict[int, tuple[str, str, str, int]] = {
    10: ("1", "震度1", "#6ee7ff", 0x6EE7FF),
    20: ("2", "震度2", "#4ade80", 0x4ADE80),
    30: ("3", "震度3", "#a3e635", 0xA3E635),
    40: ("4", "震度4", "#facc15", 0xFACC15),
    45: ("5-", "震度5弱", "#fb923c", 0xFB923C),
    50: ("5+", "震度5強", "#f97316", 0xF97316),
    55: ("6-", "震度6弱", "#ef4444", 0xEF4444),
    60: ("6+", "震度6強", "#dc2626", 0xDC2626),
    70: ("7", "震度7", "#c026d3", 0xC026D3),
}
UNKNOWN_SHINDO = ("?", "震度不明", "#8b98a5", 0x8B98A5)


def shindo(code: int) -> tuple[str, str, str, int]:
    """Return (label, jp_label, hex, int_colour) for a maxScale code."""
    return SHINDO.get(code, UNKNOWN_SHINDO)


# domesticTsunami field -> human readable, plus whether it warrants an alert.
TSUNAMI: dict[str, tuple[str, bool]] = {
    "None": ("No tsunami expected", False),
    "Unknown": ("Tsunami status unknown", False),
    "Checking": ("Checking for tsunami risk", False),
    "NonEffective": ("Minor sea-level change, no damage expected", False),
    "Watch": ("Tsunami advisory (津波注意報)", True),
    "Warning": ("Tsunami WARNING (津波警報)", True),
    "MajorWarning": ("MAJOR tsunami warning (大津波警報)", True),
}


def tsunami(grade: str | None) -> tuple[str, bool]:
    return TSUNAMI.get(grade or "None", ("Tsunami status unknown", False))


# P2PQuake message codes
CODE_EEW = 556          # Earthquake Early Warning (緊急地震速報)
CODE_QUAKE = 551        # Earthquake information (地震情報)
CODE_TSUNAMI = 552      # Tsunami forecast (津波予報)

# Geographic bounds used to keep the static map focused on Japan
JAPAN_BBOX = (122.0, 24.0, 154.0, 46.0)  # (min_lon, min_lat, max_lon, max_lat)
