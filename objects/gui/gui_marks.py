"""駅の評価の顔・状態の行の印・地図の駅の種類の印・方位の印（#568）。MIT License。draw_gui.py から使う。

どれも本体が「無くても起動する」GUI の絵（simskin.cc の fakultative_objekte）。
大きさの上限は本体の置き方から決まる:
- 状態の行の印は 14px 間隔で、行の高さ 15px の中に置く（simwin.cc）。14px まで。
- 地図の駅の種類の印は 12px 間隔の升に重ねて置く（minimap.cc）。11px まで。
"""
import math

from PIL import Image, ImageDraw

import gui_art
from gui_art import PAL

# ---------------------------------------------------------------- 点の絵（地は透明）


def dots(rows, size=16, bg=None):
    """rows の点の絵を size 四方の左上に置く。"." は bg（None は透明）。"""
    im = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    px = im.load()
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            if ch != ".":
                px[x, y] = (*PAL[ch], 255)
            elif bg:
                px[x, y] = (*bg, 255)
    return im


# 駅の窓の「旅客の評価」の 3 つの顔（満足・不満・経路なし）
FACES = {
    "Happy": [
        "...kkkkkk...",
        ".kkggggggkk.",
        ".kggggggggk.",
        "kggkkggkkggk",
        "kggkkggkkggk",
        "kggggggggggk",
        "kgkggggggkgk",
        "kggkggggkggk",
        ".kggkkkkggk.",
        ".kkggggggkk.",
        "...kkkkkk...",
    ],
    "Unhappy": [
        "...kkkkkk...",
        ".kkooooookk.",
        ".kooooooook.",
        "kookkookkook",
        "kookkookkook",
        "kooooooooook",
        "kooooooooook",
        "koookkkkoook",
        ".kokooookok.",
        ".kkooooookk.",
        "...kkkkkk...",
    ],
    "NoRoute": [
        "...kkkkkk...",
        ".kkrrrrrrkk.",
        ".krrrrrrrrk.",
        "krrrrrrrrrrk",
        "krwwwwwwwwrk",
        "krwwwwwwwwrk",
        "krrrrrrrrrrk",
        "krrrrrrrrrrk",
        ".krrrrrrrrk.",
        ".kkrrrrrrkk.",
        "...kkkkkk...",
    ],
}

# 状態の行の印（年代・通信中・一時停止・早送り）
STATUS = {
    "timelinesym": [
        "..kkkkkkkkk..",
        "..kyyyyyyyk..",
        "...kwwwwwk...",
        "...kwyyywk...",
        "....kyyyk....",
        ".....kyk.....",
        ".....kwk.....",
        "....kwywk....",
        "...kwyyywk...",
        "...kyyyyyk...",
        "..kyyyyyyyk..",
        "..kkkkkkkkk..",
    ],
    "networksym": [
        "kkkkkk.......",
        "kbbbbk.......",
        "kbbbbk.......",
        "kkkkkk.......",
        "..ksk........",
        "..kkkkkkk....",
        "........ksk..",
        ".....kkkkkkkk",
        ".....kbbbbbbk",
        ".....kbbbbbbk",
        ".....kbbbbbbk",
        ".....kkkkkkkk",
    ],
    "pausesym": [
        ".kkkk...kkkk.",
        ".koook..koook",
        ".koook..koook",
        ".koook..koook",
        ".koook..koook",
        ".koook..koook",
        ".koook..koook",
        ".koook..koook",
        ".koook..koook",
        ".koook..koook",
        ".kkkkk..kkkkk",
    ],
    "fastforwardsym": [
        "kk.....kk....",
        "kgk....kgk...",
        "kggk...kggk..",
        "kgggk..kgggk.",
        "kggggk.kggggk",
        "kggggk.kggggk",
        "kgggk..kgggk.",
        "kggk...kggk..",
        "kgk....kgk...",
        "kk.....kk....",
    ],
}

# 地図の駅の種類の印。番号 = 駅の種類のビット（0 荷扱い場・1 鉄道・2 港・3 バス・4 空港・5 モノレール・6 路面電車・7 リニア・8 軽便鉄道）
_STATION_GLYPHS = [
    ("CarStop", [  # 荷扱い場（トラック）
        ".........",
        "wwwww....",
        "wwwwwyy..",
        "wwwwwyby.",
        "wwwwwyyyy",
        ".kk...kk.",
    ]),
    ("TrainStop", [
        "..wwwww..",
        ".wbbwbbw.",
        ".wbbwbbw.",
        ".wwwwwww.",
        ".wywwwyw.",
        "..k...k..",
        ".k.....k.",
    ]),
    ("ShipStop", [
        "....w....",
        "...www...",
        "..wwwww..",
        "rrrrrrrrr",
        ".rrrrrrr.",
        "bb.bbb.bb",
    ]),
    ("BusStop", [
        ".wwwwwww.",
        "wbbwbbwbw",
        "wbbwbbwbw",
        "wwwwwwwww",
        "wwwwwwwwy",
        ".kk...kk.",
    ]),
    ("AirStop", [
        "....w....",
        "....w....",
        "..wwwww..",
        "wwwwwwwww",
        "....w....",
        "..wwwww..",
    ]),
    ("MonorailStop", [
        "..wwwww..",
        ".wbbwbbw.",
        ".wwwwwww.",
        ".w.sss.w.",
        "....s....",
        "...sss...",
    ]),
    ("TramStop", [
        "..kkkkk..",
        "....k....",
        ".wwwwwww.",
        ".wbwbwbw.",
        ".wwwwwww.",
        "..k...k..",
    ]),
    ("MaglevStop", [
        "......www",
        "...wwwwbw",
        ".wwwwwwww",
        "wwwwwwwww",
        "rrrrrrrrr",
        ".y..y..y.",
    ]),
    ("NarrowgaugeStop", [
        ".kk......",
        "..k..wwww",
        ".www.wbbw",
        "wwwwwwwww",
        "rrrrrrrrr",
        ".k.k..kk.",
    ]),
]
# 地図で印を出す駅の種類（ほかは "-"。鉄道・バス・荷扱い場は数が多いので、pak128 と同じく出さない）
STATION_SHOWN = (2, 4, 5, 6, 7, 8)


def station_type(i):
    """番号 i の 11×11 の印（角を落とした地の色の四角に白い絵）。16px の左上に置く。"""
    name, rows = _STATION_GLYPHS[i]
    bg = gui_art.STOPS[name][0]
    im = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rectangle((0, 1, 10, 9), fill=(*bg, 255))
    d.rectangle((1, 0, 9, 10), fill=(*bg, 255))
    glyph = dots(rows, 16)
    im.paste(glyph, (1, 1 + (9 - len(rows)) // 2), glyph)
    return im


# ---------------------------------------------------------------- 方位の印

_SS = 8     # 超標本化の倍率

# 地面の上の北の向き（回転 0〜3。rotate90 は北を時計回りに回す。x は右・y は下の地図の向き）
_NORTH = ((0, -1), (1, 0), (0, 1), (-1, 0))


def _letter_n(d, cx, cy, h, col, outline, s):
    """中心 (cx, cy)、高さ h の N。"""
    w = h * 0.8
    pts = [(cx - w / 2, cy + h / 2), (cx - w / 2, cy - h / 2), (cx + w / 2, cy + h / 2), (cx + w / 2, cy - h / 2)]
    d.line(pts, fill=outline, width=int(s * 4.2), joint="curve")
    d.line(pts, fill=col, width=int(s * 2.0), joint="curve")


def compass(size, rotation, iso):
    """size px の方位の印。丸い台（斜め表示は楕円）に、北が赤い針と N。"""
    s = size / 64.0 * _SS
    big = Image.new("RGBA", (size * _SS, size * _SS), (0, 0, 0, 0))
    d = ImageDraw.Draw(big)
    c = size * _SS / 2
    ry = 0.5 if iso else 1.0
    rad = 29 * s
    d.ellipse((c - rad, c - rad * ry, c + rad, c + rad * ry), fill=(40, 46, 60, 255), outline=(235, 235, 225, 255),
              width=int(2.6 * s))
    nx, ny = _NORTH[rotation]

    def on(r, ang):
        """北の向きから ang 度ずれた、中心から地面の上で r の点。斜め表示は投影する（2:1）。"""
        a = math.radians(ang)
        gx = nx * math.cos(a) - ny * math.sin(a)
        gy = nx * math.sin(a) + ny * math.cos(a)
        if iso:
            gx, gy = (gx - gy) * 0.707, (gx + gy) * 0.707 * ry
        return (c + gx * r, c + gy * r)

    for ang in (90, 180, 270):
        d.line([on(19 * s, ang), on(27 * s, ang)], fill=(235, 235, 225, 255), width=int(2.4 * s))
    d.polygon([on(20 * s, 0), on(8 * s, 90), on(8 * s, -90)], fill=(228, 62, 52, 255), outline=(90, 20, 20, 255))
    d.polygon([on(20 * s, 180), on(8 * s, 90), on(8 * s, -90)], fill=(236, 236, 228, 255), outline=(110, 110, 110, 255))
    tip = on(23.5 * s, 0)
    _letter_n(d, tip[0], tip[1], 13 * s, (255, 224, 90, 255), (20, 20, 20, 255), s)
    im = big.convert("RGBa").resize((size, size), Image.BOX).convert("RGBA")
    im.putalpha(im.getchannel("A").point(lambda v: 255 if v >= 128 else 0))
    return im

