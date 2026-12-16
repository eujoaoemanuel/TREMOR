"""Japanese epicentre names -> readable English or Portuguese.

JMA names follow a regular pattern, ``[prefecture][modifier]`` (石川県能登地方,
福島県沖, 長野県南部), a Hokkaido-style sub-region (十勝地方南部) or a named sea
area (日向灘, 三陸沖). Known pieces are translated; anything else falls back to
the original Japanese, so nothing breaks.

The dashboard carries the same tables (``web/index.html``). Keep them in sync —
``tests/test_places.py`` fails if they drift apart.
"""

from __future__ import annotations

PREF = {
    "北海道": "Hokkaido", "青森県": "Aomori", "岩手県": "Iwate", "宮城県": "Miyagi",
    "秋田県": "Akita", "山形県": "Yamagata", "福島県": "Fukushima", "茨城県": "Ibaraki",
    "栃木県": "Tochigi", "群馬県": "Gunma", "埼玉県": "Saitama", "千葉県": "Chiba",
    "東京都": "Tokyo", "神奈川県": "Kanagawa", "新潟県": "Niigata", "富山県": "Toyama",
    "石川県": "Ishikawa", "福井県": "Fukui", "山梨県": "Yamanashi", "長野県": "Nagano",
    "岐阜県": "Gifu", "静岡県": "Shizuoka", "愛知県": "Aichi", "三重県": "Mie",
    "滋賀県": "Shiga", "京都府": "Kyoto", "大阪府": "Osaka", "兵庫県": "Hyogo",
    "奈良県": "Nara", "和歌山県": "Wakayama", "鳥取県": "Tottori", "島根県": "Shimane",
    "岡山県": "Okayama", "広島県": "Hiroshima", "山口県": "Yamaguchi", "徳島県": "Tokushima",
    "香川県": "Kagawa", "愛媛県": "Ehime", "高知県": "Kochi", "福岡県": "Fukuoka",
    "佐賀県": "Saga", "長崎県": "Nagasaki", "熊本県": "Kumamoto", "大分県": "Oita",
    "宮崎県": "Miyazaki", "鹿児島県": "Kagoshima", "沖縄県": "Okinawa",
}

DIRECTION = {"北部": "Northern", "南部": "Southern", "東部": "Eastern", "西部": "Western",
             "中部": "Central"}
DIRECTION_PT = {"北部": "Norte de {p}", "南部": "Sul de {p}", "東部": "Leste de {p}",
                "西部": "Oeste de {p}", "中部": "Centro de {p}"}

MODIFIER = {
    "沖": "Off {p}", "内陸": "Inland {p}", "沿岸": "{p} coast",
    "西方沖": "Off the west of {p}", "東方沖": "Off the east of {p}",
    "南方沖": "Off the south of {p}", "北方沖": "Off the north of {p}",
    "北西沖": "Off the northwest of {p}", "北東沖": "Off the northeast of {p}",
    "南東沖": "Off the southeast of {p}", "南西沖": "Off the southwest of {p}",
    "近海": "Waters near {p}",
}
MODIFIER_PT = {
    "沖": "Mar de {p}", "内陸": "Interior de {p}", "沿岸": "Litoral de {p}",
    "西方沖": "Mar a oeste de {p}", "東方沖": "Mar a leste de {p}",
    "南方沖": "Mar ao sul de {p}", "北方沖": "Mar ao norte de {p}",
    "北西沖": "Mar a noroeste de {p}", "北東沖": "Mar a nordeste de {p}",
    "南東沖": "Mar a sudeste de {p}", "南西沖": "Mar a sudoeste de {p}",
    "近海": "Águas próximas de {p}",
}

SUBREGION = {
    "能登地方": "Noto region", "加賀地方": "Kaga region", "薩摩地方": "Satsuma region",
    "大隅地方": "Ōsumi region", "十勝地方": "Tokachi region", "釧路地方": "Kushiro region",
    "根室地方": "Nemuro region", "胆振地方": "Iburi region", "石狩地方": "Ishikari region",
    "渡島地方": "Oshima region", "檜山地方": "Hiyama region", "上川地方": "Kamikawa region",
    "空知地方": "Sorachi region", "飛騨地方": "Hida region", "中越": "Chūetsu",
    "上越": "Jōetsu", "下越": "Kaetsu", "佐渡": "Sado", "会津": "Aizu",
    "中通り": "Nakadōri", "浜通り": "Hamadōri",
}
SUBREGION_PT = {
    "能登地方": "Região de Noto", "加賀地方": "Região de Kaga", "薩摩地方": "Região de Satsuma",
    "大隅地方": "Região de Ōsumi", "十勝地方": "Região de Tokachi", "釧路地方": "Região de Kushiro",
    "根室地方": "Região de Nemuro", "胆振地方": "Região de Iburi", "石狩地方": "Região de Ishikari",
    "渡島地方": "Região de Oshima", "檜山地方": "Região de Hiyama", "上川地方": "Região de Kamikawa",
    "空知地方": "Região de Sorachi", "飛騨地方": "Região de Hida", "中越": "Chūetsu",
    "上越": "Jōetsu", "下越": "Kaetsu", "佐渡": "Sado", "会津": "Aizu",
    "中通り": "Nakadōri", "浜通り": "Hamadōri",
}

REGION = {
    "日向灘": "Hyūganada Sea", "豊後水道": "Bungo Channel", "紀伊水道": "Kii Channel",
    "能登半島沖": "Off the Noto Peninsula", "能登半島": "Noto Peninsula",
    "鳥島近海": "Near Torishima", "三陸沖": "Off Sanriku",
    "房総半島南方沖": "Off the south of the Bōsō Peninsula", "房総半島": "Bōsō Peninsula",
    "伊豆諸島": "Izu Islands", "伊豆大島近海": "Near Izu Ōshima",
    "新島・神津島近海": "Near Niijima & Kōzushima",
    "小笠原諸島西方沖": "Off the west of the Ogasawara Islands",
    "小笠原諸島": "Ogasawara Islands", "父島近海": "Near Chichijima",
    "硫黄島近海": "Near Iwo Jima", "奄美大島近海": "Near Amami Ōshima",
    "沖縄本島近海": "Near Okinawa Main Island", "種子島近海": "Near Tanegashima",
    "相模湾": "Sagami Bay", "東京湾": "Tokyo Bay", "駿河湾": "Suruga Bay", "伊勢湾": "Ise Bay",
    "三河湾": "Mikawa Bay", "大阪湾": "Osaka Bay", "若狭湾": "Wakasa Bay",
    "日本海": "Sea of Japan", "日本海中部": "Central Sea of Japan",
    "日本海北部": "Northern Sea of Japan", "東シナ海": "East China Sea",
    "太平洋": "Pacific Ocean", "択捉島南東沖": "Off the southeast of Etorofu",
    "国後島付近": "Near Kunashiri", "根室半島南東沖": "Off the southeast of the Nemuro Peninsula",
    "浦河沖": "Off Urakawa", "十勝沖": "Off Tokachi", "釧路沖": "Off Kushiro",
}
REGION_PT = {
    "日向灘": "Mar de Hyūga", "豊後水道": "Canal de Bungo", "紀伊水道": "Canal de Kii",
    "能登半島沖": "Mar da Península de Noto", "能登半島": "Península de Noto",
    "鳥島近海": "Perto de Torishima", "三陸沖": "Mar de Sanriku",
    "房総半島南方沖": "Mar ao sul da Península de Bōsō", "房総半島": "Península de Bōsō",
    "伊豆諸島": "Ilhas Izu", "伊豆大島近海": "Perto de Izu Ōshima",
    "新島・神津島近海": "Perto de Niijima e Kōzushima",
    "小笠原諸島西方沖": "Mar a oeste das Ilhas Ogasawara",
    "小笠原諸島": "Ilhas Ogasawara", "父島近海": "Perto de Chichijima",
    "硫黄島近海": "Perto de Iwo Jima", "奄美大島近海": "Perto de Amami Ōshima",
    "沖縄本島近海": "Perto da ilha principal de Okinawa", "種子島近海": "Perto de Tanegashima",
    "相模湾": "Baía de Sagami", "東京湾": "Baía de Tóquio", "駿河湾": "Baía de Suruga",
    "伊勢湾": "Baía de Ise", "三河湾": "Baía de Mikawa", "大阪湾": "Baía de Osaka",
    "若狭湾": "Baía de Wakasa", "日本海": "Mar do Japão", "日本海中部": "Centro do Mar do Japão",
    "日本海北部": "Norte do Mar do Japão", "東シナ海": "Mar da China Oriental",
    "太平洋": "Oceano Pacífico", "択捉島南東沖": "Mar a sudeste de Etorofu",
    "国後島付近": "Perto de Kunashiri", "根室半島南東沖": "Mar a sudeste da Península de Nemuro",
    "浦河沖": "Mar de Urakawa", "十勝沖": "Mar de Tokachi", "釧路沖": "Mar de Kushiro",
}

PT_DIRECTION_SUB = {"北部": "Norte da {s}", "南部": "Sul da {s}", "東部": "Leste da {s}",
                    "西部": "Oeste da {s}", "中部": "Centro da {s}"}


def _compose_en(pref: str, rest: str) -> str:
    if rest == "":
        return pref
    if rest in DIRECTION:
        return f"{DIRECTION[rest]} {pref}"
    if rest in MODIFIER:
        return MODIFIER[rest].format(p=pref)
    if rest in SUBREGION:
        return f"{SUBREGION[rest]}, {pref}"
    return f"{pref} · {rest}"


def _compose_pt(pref: str, rest: str) -> str:
    if rest == "":
        return pref
    if rest in DIRECTION_PT:
        return DIRECTION_PT[rest].format(p=pref)
    if rest in MODIFIER_PT:
        return MODIFIER_PT[rest].format(p=pref)
    if rest in SUBREGION_PT:
        return f"{SUBREGION_PT[rest]}, {pref}"
    return f"{pref} · {rest}"


def translate(jp: str | None, lang: str = "en") -> str | None:
    """Best-effort translation of a JMA place name; the Japanese itself if unknown."""
    if not jp or lang == "ja":
        return jp
    pt = lang == "pt"
    region, sub = (REGION_PT, SUBREGION_PT) if pt else (REGION, SUBREGION)
    if jp in region:
        return region[jp]
    for k, name in sub.items():                     # Hokkaido-style names: 十勝地方南部
        if jp.startswith(k):
            rest = jp[len(k):]
            if rest == "":
                return name
            if pt and rest in PT_DIRECTION_SUB:
                return PT_DIRECTION_SUB[rest].format(s=name.replace("Região", "região"))
            if not pt and rest in DIRECTION:
                return f"{DIRECTION[rest]} {name}"
    for k, en in PREF.items():
        if jp.startswith(k):
            return (_compose_pt if pt else _compose_en)(en, jp[len(k):])
    return jp


def english(jp: str | None) -> str | None:
    return translate(jp, "en")


def bilingual(jp: str | None, lang: str = "en", unknown: str = "Epicentre not yet determined") -> str:
    """'Noto region, Ishikawa（石川県能登地方）' — or just the Japanese if there is no translation."""
    if not jp:
        return unknown
    tr = translate(jp, lang)
    return jp if tr == jp else f"{tr}（{jp}）"


def prefecture(jp: str) -> str:
    return PREF.get(jp, jp)
