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
    pt: str         # "Shindo 5 inferior"
    hex: str        # JMA colour
    ink: str        # text colour that reads on top of ``hex``

    @property
    def colour(self) -> int:
        """Colour as the int Discord embeds expect."""
        return int(self.hex.lstrip("#"), 16)


SCALE: dict[int, Shindo] = {
    s.code: s
    for s in (
        Shindo(10, "1", "震度1", "Shindo 1", "Shindo 1", "#F2F2FF", "#1B1A17"),
        Shindo(20, "2", "震度2", "Shindo 2", "Shindo 2", "#00AAFF", "#1B1A17"),
        Shindo(30, "3", "震度3", "Shindo 3", "Shindo 3", "#0041FF", "#FFFFFF"),
        Shindo(40, "4", "震度4", "Shindo 4", "Shindo 4", "#FAE696", "#1B1A17"),
        Shindo(45, "5-", "震度5弱", "Shindo 5 Lower", "Shindo 5 inferior", "#FFE600", "#1B1A17"),
        Shindo(50, "5+", "震度5強", "Shindo 5 Upper", "Shindo 5 superior", "#FF9900", "#1B1A17"),
        Shindo(55, "6-", "震度6弱", "Shindo 6 Lower", "Shindo 6 inferior", "#FF2800", "#FFFFFF"),
        Shindo(60, "6+", "震度6強", "Shindo 6 Upper", "Shindo 6 superior", "#A50021", "#FFFFFF"),
        Shindo(70, "7", "震度7", "Shindo 7", "Shindo 7", "#B40068", "#FFFFFF"),
    )
}
UNKNOWN = Shindo(-1, "?", "震度不明", "Intensity unknown", "Intensidade desconhecida", "#8A8478", "#FFFFFF")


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


# What people feel at each level, in plain words (paraphrasing JMA's own explanation table).
FEEL: dict[int, dict[str, str]] = {
    10: {"en": "Felt only by some people at rest indoors.",
         "pt": "Só algumas pessoas paradas dentro de casa percebem.",
         "ja": "屋内で静かにしている人の中には、揺れをわずかに感じる人がいる。"},
    20: {"en": "Felt by many people at rest indoors; hanging lamps sway slightly.",
         "pt": "Muitas pessoas paradas dentro de casa sentem; luminárias balançam de leve.",
         "ja": "屋内で静かにしている人の大半が揺れを感じる。電灯などがわずかに揺れる。"},
    30: {"en": "Felt by nearly everyone indoors; dishes may rattle.",
         "pt": "Quase todos dentro de casa sentem; a louça pode tilintar.",
         "ja": "屋内にいる人のほとんどが揺れを感じる。食器が音を立てることがある。"},
    40: {"en": "Most people are startled; hanging objects swing, unstable items may fall.",
         "pt": "A maioria se assusta; objetos pendurados balançam e coisas instáveis podem cair.",
         "ja": "ほとんどの人が驚く。つり下げ物は大きく揺れ、不安定な置物が倒れることがある。"},
    45: {"en": "Many people are frightened and hold on; dishes and books may fall.",
         "pt": "Muitos sentem medo e se seguram; louça e livros podem cair das prateleiras.",
         "ja": "大半の人が恐怖を覚え、物につかまりたいと感じる。棚の食器類や本が落ちることがある。"},
    50: {"en": "Hard to walk without support; unsecured furniture may topple.",
         "pt": "É difícil andar sem se apoiar; móveis soltos podem tombar.",
         "ja": "物につかまらないと歩くことが難しい。固定していない家具が倒れることがある。"},
    55: {"en": "Hard to stay standing; doors may jam, tiles and plaster may fall.",
         "pt": "É difícil ficar em pé; portas podem emperrar e reboco ou azulejos podem cair.",
         "ja": "立っていることが困難になる。ドアが開かなくなることがある。壁のタイルが落ちることがある。"},
    60: {"en": "Impossible to stand — people can only crawl; weaker houses may collapse.",
         "pt": "Não dá para ficar em pé, só rastejando; casas menos resistentes podem desabar.",
         "ja": "はわないと動くことができない。耐震性の低い木造建物は倒れるものがある。"},
    70: {"en": "Many weaker buildings collapse; large cracks and landslides are possible.",
         "pt": "Muitas construções menos resistentes desabam; podem ocorrer grandes rachaduras e deslizamentos.",
         "ja": "耐震性の低い建物は倒れるものが多くなる。大きな地割れや山崩れが発生することがある。"},
}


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
