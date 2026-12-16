"""Seismic constants: the JMA intensity (shindo) scale, its colours and tsunami grades.

Colours follow the palette the Japan Meteorological Agency uses on its own
intensity maps, so a 震度5強 in a Tremor alert looks like a 震度5強 on the
evening news. The dashboard (``web/index.html``) uses the same table.

Codes are the ``maxScale`` / ``scale`` values used by the P2PQuake API.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Shindo:
    code: int
    label: str      # "5-", "6+" … short, ASCII-safe
    jp: str         # "震度5弱"
    en: str         # "Shindo 5 Lower"
    hex: str        # JMA colour
    ink: str        # text colour that reads on top of ``hex``

    @property
    def colour(self) -> int:
        """Colour as the int Discord embeds expect."""
        return int(self.hex.lstrip("#"), 16)


SCALE: dict[int, Shindo] = {
    s.code: s
    for s in (
        Shindo(10, "1", "震度1", "Shindo 1", "#F2F2FF", "#1B1A17"),
        Shindo(20, "2", "震度2", "Shindo 2", "#00AAFF", "#1B1A17"),
        Shindo(30, "3", "震度3", "Shindo 3", "#0041FF", "#FFFFFF"),
        Shindo(40, "4", "震度4", "Shindo 4", "#FAE696", "#1B1A17"),
        Shindo(45, "5-", "震度5弱", "Shindo 5 Lower", "#FFE600", "#1B1A17"),
        Shindo(50, "5+", "震度5強", "Shindo 5 Upper", "#FF9900", "#1B1A17"),
        Shindo(55, "6-", "震度6弱", "Shindo 6 Lower", "#FF2800", "#FFFFFF"),
        Shindo(60, "6+", "震度6強", "Shindo 6 Upper", "#A50021", "#FFFFFF"),
        Shindo(70, "7", "震度7", "Shindo 7", "#B40068", "#FFFFFF"),
    )
}
UNKNOWN = Shindo(-1, "?", "震度不明", "Intensity unknown", "#8A8478", "#FFFFFF")


def shindo(code: int | None) -> Shindo:
    """Look up a ``maxScale`` code; anything unknown maps to :data:`UNKNOWN`."""
    return SCALE.get(code if isinstance(code, int) else -1, UNKNOWN)


def scale_from_label(text: str) -> int | None:
    """Accept what a person would type ("3", "5-", "5弱", "6+", "7") and return the code."""
    t = text.strip().replace("震度", "").replace("弱", "-").replace("強", "+")
    t = t.replace("lower", "-").replace("upper", "+").replace(" ", "").lower()
    for s in SCALE.values():
        if s.label == t:
            return s.code
    return None


# ``domesticTsunami`` on an earthquake report (code 551).
# value -> (English, Japanese, worth an alert?)
DOMESTIC_TSUNAMI: dict[str, tuple[str, str, bool]] = {
    "None": ("No tsunami expected", "津波の心配なし", False),
    "Unknown": ("Tsunami status unknown", "津波不明", False),
    "Checking": ("Tsunami risk under review", "津波調査中", False),
    "NonEffective": ("Slight sea-level change, no damage expected", "若干の海面変動", False),
    "Watch": ("Tsunami advisory", "津波注意報", True),
    "Warning": ("Tsunami warning", "津波警報", True),
}


def domestic_tsunami(value: str | None) -> tuple[str, str, bool]:
    return DOMESTIC_TSUNAMI.get(value or "None", DOMESTIC_TSUNAMI["Unknown"])


# ``grade`` on a tsunami forecast area (code 552), from mildest to worst.
TSUNAMI_GRADES: dict[str, tuple[str, str, str]] = {
    "Unknown": ("Unknown", "不明", "#8A8478"),
    "Watch": ("Tsunami advisory", "津波注意報", "#FAE696"),
    "Warning": ("Tsunami warning", "津波警報", "#FF2800"),
    "MajorWarning": ("Major tsunami warning", "大津波警報", "#C800FF"),
}
GRADE_ORDER = ["Unknown", "Watch", "Warning", "MajorWarning"]


# P2PQuake message codes
CODE_QUAKE = 551        # 地震情報  earthquake information
CODE_TSUNAMI = 552      # 津波予報  tsunami forecast
CODE_EEW = 556          # 緊急地震速報（警報） earthquake early warning

# Report types on a 551, in the order JMA normally publishes them for one event.
ISSUE_TYPES: dict[str, str] = {
    "ScalePrompt": "Intensity flash",          # 震度速報: intensities only, no epicentre yet
    "Destination": "Epicentre report",         # 震源に関する情報
    "ScaleAndDestination": "Epicentre & intensity",
    "DetailScale": "Detailed intensities",     # 各地の震度に関する情報
    "Foreign": "Overseas earthquake",
    "Other": "Other report",
}
