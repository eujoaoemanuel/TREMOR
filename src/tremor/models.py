"""Typed models for the P2PQuake payloads Tremor cares about.

The API is generous but loosely typed (coordinates arrive as ``-200`` when
unknown, magnitude as the string ``"-1"``, etc.), so all the defensive parsing
lives here and the rest of the app can trust these objects.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


def _coord(value: Any) -> float | None:
    """Parse a latitude/longitude that may be a number, ``"N35.8"`` or unknown."""
    if isinstance(value, (int, float)):
        return None if value <= -180 or value == -200 else float(value)
    if isinstance(value, str):
        digits = "".join(c for c in value if c.isdigit() or c in ".-")
        try:
            n = float(digits)
        except ValueError:
            return None
        return None if n <= -180 else n
    return None


def _magnitude(value: Any) -> float | None:
    try:
        m = float(value)
    except (TypeError, ValueError):
        return None
    return m if m > -1 else None


@dataclass(slots=True)
class Quake:
    """A single earthquake report (code 551)."""

    id: str
    time: str
    place: str
    latitude: float | None
    longitude: float | None
    magnitude: float | None
    depth: str
    max_scale: int
    tsunami: str

    @property
    def has_location(self) -> bool:
        return self.latitude is not None and self.longitude is not None

    @classmethod
    def from_payload(cls, item: dict[str, Any]) -> "Quake":
        eq = item.get("earthquake", {}) or {}
        h = eq.get("hypocenter", {}) or {}
        return cls(
            id=str(item.get("id") or item.get("time") or ""),
            time=eq.get("time") or item.get("time") or "",
            place=h.get("name") or "Unknown region",
            latitude=_coord(h.get("latitude")),
            longitude=_coord(h.get("longitude")),
            magnitude=_magnitude(h.get("magnitude")),
            depth=str(h.get("depth") or "unknown"),
            max_scale=eq.get("maxScale") if isinstance(eq.get("maxScale"), int) else -1,
            tsunami=eq.get("domesticTsunami") or "None",
        )


@dataclass(slots=True)
class TsunamiForecast:
    """A tsunami forecast report (code 552)."""

    id: str
    time: str
    cancelled: bool
    areas: list[dict[str, Any]] = field(default_factory=list)

    @property
    def highest_grade(self) -> str:
        order = ["Watch", "Warning", "MajorWarning"]
        best = "None"
        for a in self.areas:
            g = a.get("grade", "None")
            if g in order and (best == "None" or order.index(g) > order.index(best)):
                best = g
        return best

    @classmethod
    def from_payload(cls, item: dict[str, Any]) -> "TsunamiForecast":
        return cls(
            id=str(item.get("id") or item.get("time") or ""),
            time=item.get("time") or "",
            cancelled=bool(item.get("cancelled", False)),
            areas=item.get("areas", []) or [],
        )
