"""Typed models for the three P2PQuake payloads Tremor relays.

The API is loosely typed and uses sentinels instead of nulls:

* latitude / longitude are ``-200`` when the epicentre is not known yet,
* ``depth`` is ``-1`` when unknown and ``0`` when JMA reports "very shallow" (ごく浅い),
* ``magnitude`` and ``maxScale`` are ``-1`` when not determined.

All of that is untangled here, once, so the rest of the bot can trust these objects.
Reference: https://www.p2pquake.net/develop/json_api_v2/
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from typing import Any

from .constants import GRADE_ORDER

JST = timezone(timedelta(hours=9))


def parse_jst(text: str | None) -> datetime | None:
    """'2024/01/01 16:10:00(.123)' (JST) -> aware datetime, or None."""
    for fmt in ("%Y/%m/%d %H:%M:%S.%f", "%Y/%m/%d %H:%M:%S", "%Y/%m/%d %H:%M"):
        try:
            return datetime.strptime((text or "").strip(), fmt).replace(tzinfo=JST)
        except ValueError:
            continue
    return None


def _coord(value: Any) -> float | None:
    """Latitude/longitude as a float, or ``None`` for the API's "unknown" sentinels."""
    if isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        n = float(value)
    elif isinstance(value, str):
        # Older payloads sent strings like "N35.8" / "E139.7".
        digits = "".join(c for c in value if c.isdigit() or c in ".-")
        try:
            n = float(digits)
        except ValueError:
            return None
    else:
        return None
    return None if n <= -180 else n


def _magnitude(value: Any) -> float | None:
    try:
        m = float(value)
    except (TypeError, ValueError):
        return None
    return None if m < 0 else m


def _depth(value: Any) -> int | None:
    """Depth in km. ``0`` is a real answer ("very shallow"); ``None`` means unknown."""
    try:
        d = int(float(value))
    except (TypeError, ValueError):
        if isinstance(value, str) and "ごく浅い" in value:
            return 0
        return None
    return None if d < 0 else d


def _scale(value: Any) -> int:
    return value if isinstance(value, int) and not isinstance(value, bool) and value > 0 else -1


def depth_text(depth: int | None) -> str:
    if depth is None:
        return "unknown"
    if depth == 0:
        return "very shallow"
    return f"{depth} km"


@dataclass(slots=True)
class Quake:
    """One earthquake report (code 551). JMA sends several per event, each more complete."""

    id: str
    issue_type: str
    time: str                 # origin time, "2024/01/01 16:10:00" (JST)
    place: str | None         # epicentre name in Japanese, e.g. 石川県能登地方
    latitude: float | None
    longitude: float | None
    magnitude: float | None
    depth: int | None
    max_scale: int
    tsunami: str
    points: list[dict[str, Any]] = field(default_factory=list)
    received: str = ""        # when P2PQuake relayed this report (JST)

    @property
    def delay_seconds(self) -> int | None:
        """How long after the earthquake this report reached us. Honest about 'real time'."""
        a, b = parse_jst(self.time), parse_jst(self.received)
        if not a or not b or b < a:
            return None
        return int((b - a).total_seconds())

    @property
    def has_location(self) -> bool:
        return self.latitude is not None and self.longitude is not None

    @property
    def event_key(self) -> str:
        """Stable across the flash, the epicentre report and the detailed report."""
        return f"quake:{self.time}"

    def strongest_areas(self, limit: int = 4) -> list[tuple[int, str]]:
        """Top observed intensities by prefecture, e.g. [(70, "石川県"), (55, "新潟県")]."""
        best: dict[str, int] = {}
        for p in self.points:
            pref, scale = p.get("pref"), p.get("scale")
            if not pref or not isinstance(scale, int):
                continue
            scale = 45 if scale == 46 else scale   # 46 = "5弱以上と推定"
            best[pref] = max(best.get(pref, 0), scale)
        ranked = sorted(best.items(), key=lambda kv: kv[1], reverse=True)
        return [(s, pref) for pref, s in ranked[:limit]]

    @classmethod
    def from_payload(cls, item: dict[str, Any]) -> Quake:
        eq = item.get("earthquake") or {}
        h = eq.get("hypocenter") or {}
        lat, lon = _coord(h.get("latitude")), _coord(h.get("longitude"))
        return cls(
            id=str(item.get("id") or item.get("_id") or item.get("time") or ""),
            issue_type=(item.get("issue") or {}).get("type") or "Other",
            time=eq.get("time") or item.get("time") or "",
            place=h.get("name") or None,
            latitude=lat if lon is not None else None,
            longitude=lon if lat is not None else None,
            magnitude=_magnitude(h.get("magnitude")),
            depth=_depth(h.get("depth")),
            max_scale=_scale(eq.get("maxScale")),
            tsunami=eq.get("domesticTsunami") or "Unknown",
            points=list(item.get("points") or []),
            received=item.get("time") or "",
        )


@dataclass(slots=True)
class TsunamiForecast:
    """A tsunami forecast (code 552). ``cancelled`` means everything was lifted."""

    id: str
    time: str
    cancelled: bool
    areas: list[dict[str, Any]] = field(default_factory=list)

    @property
    def highest_grade(self) -> str | None:
        grades = [a.get("grade") for a in self.areas if a.get("grade") in GRADE_ORDER]
        return max(grades, key=GRADE_ORDER.index) if grades else None

    def areas_by_grade(self) -> dict[str, list[str]]:
        out: dict[str, list[str]] = {}
        for a in self.areas:
            name = a.get("name")
            if not name:
                continue
            mark = "（直ちに）" if a.get("immediate") else ""
            out.setdefault(a.get("grade") or "Unknown", []).append(name + mark)
        return out

    @classmethod
    def from_payload(cls, item: dict[str, Any]) -> TsunamiForecast:
        return cls(
            id=str(item.get("id") or item.get("time") or ""),
            time=(item.get("issue") or {}).get("time") or item.get("time") or "",
            cancelled=bool(item.get("cancelled", False)),
            areas=list(item.get("areas") or []),
        )


@dataclass(slots=True)
class EarlyWarning:
    """An Earthquake Early Warning (code 556). Each event is re-issued with a rising serial."""

    id: str
    event_id: str
    serial: str
    test: bool
    cancelled: bool
    origin_time: str
    place: str | None
    latitude: float | None
    longitude: float | None
    magnitude: float | None
    depth: int | None
    areas: list[dict[str, Any]] = field(default_factory=list)

    @property
    def event_key(self) -> str:
        return f"eew:{self.event_id}"

    @property
    def max_forecast(self) -> int:
        """Highest forecast intensity across all areas (lower bound of the range)."""
        return max((a.get("scaleFrom", -1) for a in self.areas if isinstance(a.get("scaleFrom"), int)),
                   default=-1)

    def regions(self, limit: int = 8) -> list[str]:
        seen: list[str] = []
        ordered = sorted(self.areas, key=lambda a: a.get("scaleFrom", -1), reverse=True)
        for a in ordered:
            pref = a.get("pref")
            if pref and pref not in seen:
                seen.append(pref)
        return seen[:limit]

    @classmethod
    def from_payload(cls, item: dict[str, Any]) -> EarlyWarning:
        issue = item.get("issue") or {}
        eq = item.get("earthquake") or {}
        h = eq.get("hypocenter") or {}
        return cls(
            id=str(item.get("id") or item.get("time") or ""),
            event_id=str(issue.get("eventId") or item.get("id") or ""),
            serial=str(issue.get("serial") or ""),
            test=bool(item.get("test", False)),
            cancelled=bool(item.get("cancelled", False)),
            origin_time=eq.get("originTime") or "",
            place=h.get("name") or None,
            latitude=_coord(h.get("latitude")),
            longitude=_coord(h.get("longitude")),
            magnitude=_magnitude(h.get("magnitude")),
            depth=_depth(h.get("depth")),
            areas=list(item.get("areas") or []),
        )
