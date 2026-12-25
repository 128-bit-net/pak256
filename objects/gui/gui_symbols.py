"""画面の記号・枠・矢印の絵（#943）。MIT License。draw_gui.py から使う。

ツールバーのアイコン（gui_icons.py・icon_parts.py）と同じ作風: 左上から右下への地のグラデーション、1px の暗い縁、
左上が明るく右下が暗い 2 段の面、右下の影。アイコンを縮めるのでなく、実際の大きさで画素を決める。

- 11〜16px の記号は点の絵（rows）。文字は PAL の色、"." は透明、"_" は地の色、"x" は縁の色。影は picture() が落とす（顔には落とさない）。
- 32px・64px の記号は、画面の 1px を単位にした座標で 768px の下地に描いて縮める（picture_px）。
- システムのフォントは使わない（どの環境でも同じ絵になるように）。
- makeobj の特別な色は、書き出す draw_gui.safe が避ける（色の設定の印だけは、会社の色をそのまま使う）。

大きさの上限は本体の置き方から決まる:
- 状態の行の印は 14px 間隔で、行の高さ 15px の中に置く（simwin.cc）。13px 四方にして、隣と 1px 空ける。
- 地図の駅の種類の印は 12px 間隔の升に重ねて置く（minimap.cc）。11px まで。
"""
from PIL import Image, ImageChops, ImageDraw

import icon_parts as ip

PAL = {     # 大文字は同じ色の陰
    "w": ip.W, "W": ip.W2, "k": ip.INK, "K": ip.INK2, "d": (84, 112, 148), "y": ip.YEL, "Y": ip.YEL2, "r": ip.RED, "R": ip.RED2,
    "b": ip.BLU, "B": ip.BLU2, "n": ip.BRN, "N": ip.BRN2, "g": ip.GRN, "G": ip.GRN2, "s": ip.STN, "S": ip.STN2, "A": ip.GRY2,
    "o": ip.ORG, "O": ip.ORG2, "t": (222, 178, 124), "T": ip.TXT, "q": (74, 140, 222), "Q": (44, 96, 172),
    "p": (250, 176, 204), "P": (224, 122, 164), "i": (196, 220, 240),
}
SHADE = 0.72        # 縁と影の濃さ（地の色に掛ける。icon_parts.compose と同じ）


def around(col, up=1.22, down=0.8):
    """色 col の、地のグラデーション（左上, 右下）。"""
    return tuple(tuple(min(255, int(v * k)) for v in col) for k in (up, down))


def framed(rows):
    """縁の内側の絵 rows に、1px の縁を足す。"." は地の色になる。"""
    n = len(rows[0])
    return ["x" * (n + 2)] + ["x" + r.replace(".", "_") + "x" for r in rows] + ["x" * (n + 2)]


def picture(rows, bg, size=16, shadow=True):
    """点の絵 rows を size 四方の左上に置く。bg = 地の色（左上, 右下）。shadow は、絵の右下の地に落とす 1px の影。"""
    h, w = len(rows), len(rows[0])
    assert all(len(r) == w for r in rows), rows
    im = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    edge = tuple(int(v * SHADE) for v in bg[1])
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            if ch == ".":
                continue
            if ch == "x":
                col = edge
            elif ch == "_":
                col = ip.mix(bg[0], bg[1], (x + y) / (w + h - 2))
                if shadow and x and y and rows[y - 1][x - 1] not in "._x":
                    col = tuple(v * SHADE for v in col)
            else:
                col = PAL[ch]
            im.putpixel((x, y), (*(int(round(v)) for v in col), 255))
    return im


# ---------------------------------------------------------------- 積み荷と街（16px。縁の内側の 14 × 14）

CARGO = {   # Name → (地の色, 絵)。旅客は青、郵便は赤、貨物は緑
    "Passagiere": (((84, 146, 222), (40, 88, 164)), [
        ".....wwww.....",
        "....wwwwwW....",
        "....wwwwwW....",
        "....wwwwwW....",
        "....wwwwWW....",
        ".....WWWW.....",
        "..............",
        "...wwwwwwww...",
        "..wwwwwwwwwW..",
        ".wwwwwwwwwwwW.",
        ".wwwwwwwwwwwW.",
        ".wwwwwwwwwwwW.",
        ".wwwwwwwwwwWW.",
        "..............",
    ]),
    "Post": (((222, 92, 78), (158, 46, 42)), [
        "..............",
        "..............",
        "..............",
        ".wwwwwwwwwwww.",
        ".wTwwwwwwwwTW.",
        ".wwTwwwwwwTwW.",
        ".wwwTwwwwTwwW.",
        ".wwwwTwwTwwwW.",
        ".wwwwwTTwwwwW.",
        ".wwwwwwwwwwwW.",
        ".wwwwwwwwwwwW.",
        ".WWWWWWWWWWWW.",
        "..............",
        "..............",
    ]),
    "Waren": (((104, 168, 96), (52, 108, 58)), [
        "..............",
        "..............",
        "...ttttwwttt..",
        "..ttttwwtttN..",
        ".ttttwwtttNN..",
        ".nnnnwwnnnNN..",
        ".nnnnwwnnnNN..",
        ".nnnnWWnnnNN..",
        ".nnnnnnnnnNN..",
        ".nnnnnnnnnNN..",
        ".nnnnnnnnnN...",
        ".nnnnnnnnn....",
        "..............",
        "..............",
    ]),
    "Electricity": (((84, 92, 116), (42, 46, 62)), [
        "........yyyY..",
        ".......yyyY...",
        "......yyyY....",
        ".....yyyY.....",
        "....yyyyyyyY..",
        "...yyyyyyyY...",
        ".......yyY....",
        "......yyY.....",
        "......yY......",
        ".....yyY......",
        ".....yY.......",
        "....yY........",
        "....Y.........",
        "..............",
    ]),
    "InTown": (((150, 206, 244), (88, 152, 210)), [
        "..............",
        ".......wwwwwW.",
        ".......wKwKwW.",
        "...rr..wwwwwW.",
        "..rrrr.wKwKwW.",
        ".rrrrrrwwwwwW.",
        "rrrrrrrRKwKwW.",
        "RRRRRRRRwwwwW.",
        ".wwwwwwWKwKwW.",
        ".wBwnnwWwwwwW.",
        ".wwwnnwWKwKwW.",
        ".wwwnnwWwwwwW.",
        "gggggggggggggg",
        "GGGGGGGGGGGGGG",
    ]),
}

# ---------------------------------------------------------------- 駅の種類（16px）

# 地の色。道のアイコン（tools/icons_config.json）と同じ色相。バスとトラックは同じ道路の青で、明るさを変える
WAY_COLOR = {"TrainStop": (0, 140, 70), "BusStop": (72, 108, 188), "CarStop": (42, 64, 116), "ShipStop": (0, 130, 150), "AirStop": (90, 100, 120),
             "MonorailStop": (130, 50, 160), "MaglevStop": (160, 36, 36), "NarrowgaugeStop": (130, 90, 50), "TramStop": (184, 134, 0)}

STOPS = {   # 本体の Name → 絵。MaglevStop は、この pak では広軌の鉄道の駅に出る
    "TrainStop": [
        "...wwwwwwwW...",
        "..wwwwwwwwwW..",
        "..wdkkwwdkkW..",
        "..wkkkwwkkkW..",
        "..wkkkwwkkkW..",
        "..wwwwwwwwwW..",
        "..rrrrrrrrrR..",
        "..wywwwwwwyW..",
        "..WWWWWWWWWW..",
        "....k....k....",
        "...s......s...",
        "..NNNNNNNNNN..",
        "..s........s..",
        ".NNNNNNNNNNNN.",
    ],
    "BusStop": [
        "..............",
        "..............",
        ".yyyyyyyyyyyY.",
        "yyyyyyyyyyyyyY",
        "ykkykkykkybbbY",
        "ykkykkykkybbbY",
        "ykkykkykkybbbY",
        "yyyyyyyyyybbbY",
        "wwwwwwwwwwwwwW",
        "yyyyyyyyyyyyyY",
        "YYkkkYYYYkkkYY",
        "..ksk....ksk..",
        "..kkk....kkk..",
        "..............",
    ],
    "CarStop": [
        "..............",
        "wwwwwwwwW.....",
        "wwwwwwwwW.....",
        "wwwwwwwwW.oooO",
        "wwwwwwwwW.obbO",
        "wwwwwwwwW.obbO",
        "wwwwwwwwW.oooO",
        "wwwwwwwwW.oooO",
        "WWWWWWWWW.oooy",
        "SSSSSSSSSSSSSS",
        ".kkk.....kkk..",
        ".ksk.....ksk..",
        ".kkk.....kkk..",
        "..............",
    ],
    "ShipStop": [
        ".......rR.....",
        ".......wW.....",
        ".......rR.....",
        "....wwwwwW....",
        "....wkwkwW....",
        "..wwwwwwwwwW..",
        "..wkwkwkwkwW..",
        "rrrrrrrrrrrrrR",
        "wwwwwwwwwwwwwW",
        ".wwwwwwwwwwwW.",
        "..wwwwwwwwwW..",
        "bb..bbb..bbb..",
        "..bb...bb...bb",
        "..............",
    ],
    "AirStop": [
        "......wW......",
        ".....wwWW.....",
        ".....wwWW.....",
        ".....wwWW.....",
        "....wwwWWW....",
        "..wwwwwWWWWW..",
        "wwwwwwwWWWWWWW",
        "wwww.wwWW.WWWW",
        "w....wwWW....W",
        ".....wwWW.....",
        ".....wwWW.....",
        "....wwwWWW....",
        "...wwwwWWWW...",
        "...w..wW..W...",
    ],
    "MonorailStop": [
        "...wwwwwwwW...",
        ".wwwwwwwwwwwW.",
        ".wddkkkkkkkkW.",
        ".wdkkkkkkkkkW.",
        ".wkkkkkkkkkkW.",
        ".wwwwwwwwwwwW.",
        ".qqqqqqqqqqqQ.",
        ".wywwwwwwwwyW.",
        ".www.sssS.wwW.",
        ".www.sssS.wwW.",
        ".WWW.sssS.WWW.",
        ".....sssS.....",
        ".....sssS.....",
        ".....sssS.....",
    ],
    "MaglevStop": [
        "..............",
        ".wwwwwwwwwwwW.",
        "wwwwwwwwwwwwwW",
        "wddkkkwwddkkkW",
        "wdkkkkwwdkkkkW",
        "wkkkkkwwkkkkkW",
        "wwwwwwwwwwwwwW",
        "rrrrrrrrrrrrrR",
        "woowwwwwwwwooW",
        "WWWWWWWWWWWWWW",
        ".kk........kk.",
        "nnnnnnnnnnnnnn",
        ".ss........ss.",
        "nnnnnnnnnnnnnn",
    ],
    "NarrowgaugeStop": [
        ".ww...........",
        "ww............",
        "..kk...rrrrrrR",
        "..kk....gbbbG.",
        "..kk.yY.gbbbG.",
        ".gggggggGbbbG.",
        ".gggygggggggG.",
        ".gggygggggggG.",
        ".GGGYGGGGGGGG.",
        "kkkkkkkkkkkkkk",
        ".kkk.kkk.kkk..",
        ".ksk.ksk.ksk..",
        ".kkk.kkk.kkk..",
        "ssssssssssssss",
    ],
    "TramStop": [
        "...wwwwwwww...",
        ".....w..w.....",
        "......ww......",
        "...wwwwwwwW...",
        "..wddkkkkkkW..",
        "..wdkkkkkkkW..",
        "..wkkkkkkkkW..",
        "..wwwwwwwwwW..",
        "..rrrrrrrrrR..",
        "..ryrrrrrryR..",
        "..rrrrrrrrrR..",
        "...RRRRRRRR...",
        "...k......k...",
        "ssssssssssssss",
    ],
}

# 地図の駅の種類の印（11px。縁の内側の 9 × 9）。番号 = 駅の種類のビット。上の STOPS と同じ形を縮めた絵
STATION_TYPES = [
    ("CarStop", [
        ".........",
        "wwwwwW...",
        "wwwwwW...",
        "wwwwwWooO",
        "wwwwwWobO",
        "WWWWWWooO",
        "SSSSSSSSS",
        ".kk...kk.",
        ".........",
    ]),
    ("TrainStop", [
        "..wwwwW..",
        ".wkkwkkW.",
        ".wkkwkkW.",
        ".wwwwwwW.",
        ".rrrrrrR.",
        ".wywwwyW.",
        ".WWWWWWW.",
        "..s...s..",
        ".NNNNNNN.",
    ]),
    ("ShipStop", [
        "....rR...",
        "....rR...",
        "..wwwwW..",
        "..wkwkW..",
        "rrrrrrrrR",
        "wwwwwwwwW",
        ".wwwwwwW.",
        "bb.bbb.bb",
        ".........",
    ]),
    ("BusStop", [
        ".........",
        ".yyyyyyY.",
        "ykykykbbY",
        "ykykykbbY",
        "yyyyyybbY",
        "wwwwwwwwW",
        "yyyyyyyyY",
        ".kk...kk.",
        ".........",
    ]),
    ("AirStop", [
        "....w....",
        "...wwW...",
        "...wwW...",
        "..wwwWW..",
        "wwwwwWWWW",
        "ww.wwW.WW",
        "...wwW...",
        "..wwwWW..",
        "..w.w.W..",
    ]),
    ("MonorailStop", [
        ".wwwwwwW.",
        "wdkkkkkkW",
        "wkkkkkkkW",
        "wwwwwwwwW",
        "qqqqqqqqQ",
        "ww.sssSwW",
        "WW.ssS.WW",
        "...ssS...",
        "...ssS...",
    ]),
    ("TramStop", [
        "..wwwww..",
        "....w....",
        "..wwwwW..",
        ".wdkkkkW.",
        ".wkkkkkW.",
        ".wwwwwwW.",
        ".ryrrryR.",
        ".RRRRRRR.",
        "sssssssss",
    ]),
    ("MaglevStop", [
        ".wwwwwwW.",
        "wwwwwwwwW",
        "wkkkwkkkW",
        "wkkkwkkkW",
        "rrrrrrrrR",
        "wowwwwwoW",
        "WWWWWWWWW",
        ".s.....s.",
        "nnnnnnnnn",
    ]),
    ("NarrowgaugeStop", [
        "www......",
        ".kk.rrrrR",
        ".kk..bbbG",
        ".kk..bbbG",
        "ggggggggG",
        "gggggggGG",
        "kkkkkkkkk",
        ".kk.kk.kk",
        "sssssssss",
    ]),
]
# 地図で印を出す駅の種類（ほかは "-"。鉄道・バス・荷扱い場は数が多いので、pak128 と同じく出さない）
STATION_SHOWN = (2, 4, 5, 6, 7, 8)


def cut_corners(rows):
    """角の 1px を透明にした rows（地が透明な場所に置く印）。"""
    return ["." + rows[0][1:-1] + "."] + rows[1:-1] + ["." + rows[-1][1:-1] + "."]


def cargo(name):
    bg, rows = CARGO[name]
    return picture(framed(rows), bg)


def stop(name):
    return picture(framed(STOPS[name]), around(WAY_COLOR[name]))


def station_type(i):
    """番号 i の 11×11 の印。16px の左上に置く。"""
    name, rows = STATION_TYPES[i]
    return picture(cut_corners(framed(rows)), around(WAY_COLOR[name]))


# ---------------------------------------------------------------- 状態

# 駅の窓の「旅客の評価」の 3 つの印（満足・不満・経路なし。12 × 11 の丸。周りは透明）
_FACE_COLOR = {"Happy": ((138, 214, 104), (64, 150, 66)), "Unhappy": ((255, 184, 84), (222, 118, 30)), "NoRoute": ((240, 98, 84), (190, 48, 44))}
FACES = {
    "Happy": [
        "...xxxxxx...",
        ".xx______xx.",
        ".x________x.",
        "x__kk__kk__x",
        "x__kk__kk__x",
        "x__________x",
        "x_k______k_x",
        "x_kk____kk_x",
        ".x_kkkkkk_x.",
        ".xx______xx.",
        "...xxxxxx...",
    ],
    "Unhappy": [
        "...xxxxxx...",
        ".xx______xx.",
        ".x________x.",
        "x__kk__kk__x",
        "x__kk__kk__x",
        "x__________x",
        "x___kkkk___x",
        "x__kk__kk__x",
        ".x_k____k_x.",
        ".xx______xx.",
        "...xxxxxx...",
    ],
    "NoRoute": [
        "...xxxxxx...",
        ".xx______xx.",
        ".x________x.",
        "x__________x",
        "x_wwwwwwww_x",
        "x_wwwwwwww_x",
        "x_WWWWWWWW_x",
        "x__________x",
        ".x________x.",
        ".xx______xx.",
        "...xxxxxx...",
    ],
}

# 状態の行の印（年代・通信中・一時停止・早送り。13px 四方。縁の内側の 11 × 11）。一時停止と早送りは、道具のアイコンと同じ形
STATUS = {
    "timelinesym": (((168, 112, 206), (104, 60, 142)), [
        ".yyyyyyyyY.",
        "..wwwwwwW..",
        "..wwwwwwW..",
        "..wyyyyyW..",
        "...wyyyW...",
        "....wyW....",
        "...wwywW...",
        "..wwwywwW..",
        "..wwyyywW..",
        "..wyyyyyW..",
        ".yyyyyyyyY.",
    ]),
    "networksym": (((84, 146, 222), (40, 88, 164)), [
        "wwwwwW.....",
        "wkkkkW.....",
        "wkkkkW.....",
        "wwwwwW.....",
        "..yy.......",
        "..yyyyyy...",
        ".......y...",
        ".....wwwwwW",
        ".....wkkkkW",
        ".....wkkkkW",
        ".....wwwwwW",
    ]),
    "pausesym": (((240, 154, 58), (184, 100, 22)), [
        "...........",
        ".wwW...wwW.",
        ".wwW...wwW.",
        ".wwW...wwW.",
        ".wwW...wwW.",
        ".wwW...wwW.",
        ".wwW...wwW.",
        ".wwW...wwW.",
        ".wwW...wwW.",
        ".WWW...WWW.",
        "...........",
    ]),
    "fastforwardsym": (((96, 190, 108), (40, 122, 60)), [
        "...........",
        ".w....w....",
        ".ww...ww...",
        ".www..www..",
        ".wwww.wwww.",
        ".wwwwwwwwww",
        ".wwwW.wwwW.",
        ".wwW..wwW..",
        ".wW...wW...",
        ".W....W....",
        "...........",
    ]),
}

SEASONS = [   # 番号 = 本体の season（0 夏・1 秋・2 冬・3 春）。青・黄土・紺・緑の地
    (((92, 188, 244), (36, 124, 204)), [
        "......yy......",
        ".y....yy....y.",
        "..y........y..",
        ".....yyyy.....",
        "....yyyyyY....",
        "...yyyyyyyY...",
        "yy.yyyyyyyY.yy",
        "yy.yyyyyyyY.yy",
        "...yyyyyyyY...",
        "....yyyyYY....",
        ".....YYYY.....",
        "..y........y..",
        ".y....yy....y.",
        "......yy......",
    ]),
    (((238, 196, 96), (190, 134, 44)), [
        "......r.......",
        ".....rrr......",
        "..r..rrr..r...",
        ".rrr.ryr.rrr..",
        "rrrrrryrrrrrR.",
        ".ryrrryrrryR..",
        ".rryrryrryrR..",
        "..rryryryrR...",
        "...rryyyrR....",
        "..rrrryrrrR...",
        "..RRRryRRRR...",
        "......y.......",
        "......y.......",
        ".....y........",
    ]),
    (((82, 104, 172), (38, 54, 112)), [
        "......w.......",
        "....w.w.w.....",
        "..w..www..w...",
        "www...w...www.",
        "..ww..w..ww...",
        "ww..wwwww..ww.",
        ".....www......",
        "ww..wwwww..ww.",
        "..ww..w..ww...",
        "www...w...www.",
        "..w..www..w...",
        "....w.w.w.....",
        "......w.......",
        "..............",
    ]),
    (((132, 200, 108), (62, 136, 72)), [
        ".....ppp......",
        "....ppppP.....",
        "....ppppP.....",
        ".pppppppPppp..",
        "ppppppppppppP.",
        "pppppyypppppP.",
        "ppppyyyyppppP.",
        ".PppyyyyppPP..",
        "...ppyypppP...",
        "..ppppppppP...",
        ".ppppPPppppP..",
        ".pppP..ppppP..",
        "..PP....PPP...",
        "..............",
    ]),
]


def face(name):
    return picture(FACES[name], _FACE_COLOR[name], shadow=False)


def status(name):
    bg, rows = STATUS[name]
    return picture(cut_corners(framed(rows)), bg)


def season(i):
    bg, rows = SEASONS[i]
    return picture(framed(rows), bg)


# ---------------------------------------------------------------- 32px・64px の記号（座標は、出る大きさの 1px）

NAVY = (32, 44, 72)
WINDOW_BG = ((66, 118, 196), (38, 76, 146))     # 窓を開く道具のアイコンと同じ青


def picture_px(draw, bg, size, shadow=True):
    """draw(cv) の絵を、角の丸い地に重ねて size px に縮める。cv の座標は size px の画面の 1px。縁は 1px、影は size の 1/32（夜空の絵には落とさない）。"""
    u = ip.BIG // size
    dark = (*(int(v * SHADE) for v in bg[1]), 255)
    c = ip.Cv(k=48 / size)
    draw(c)
    pic = ip.ground_color(*bg).copy()
    if shadow:
        sh = Image.new("L", pic.size, 0)
        sh.paste(c.im.getchannel("A"), (ip.BIG // 32, ip.BIG // 32))
        pic.paste(dark, (0, 0), sh)
    pic.alpha_composite(c.im)
    im = Image.new("RGBA", pic.size, (0, 0, 0, 0))
    for m, src in ((0, dark), (u, pic)):
        shape = Image.new("L", pic.size, 0)
        ImageDraw.Draw(shape).rounded_rectangle((m, m, ip.BIG - 1 - m, ip.BIG - 1 - m), ip.BIG // 8 - m, fill=255)
        im.paste(src, (0, 0), shape)
    return ip.shrink(im, size)


def _ticker(c):
    """画面の下を流れる字の帯。"""
    c.srect(3, 5, 29, 27, ip.W, ip.W2, 1.5, 2)
    c.rect(5, 7, 27, 17, ip.BLU)
    c.poly([(5, 17), (5, 14), (11, 10), (17, 15), (21, 12), (27, 16), (27, 17)], ip.GRN2)
    c.rect(5, 18, 27, 25, ip.INK)
    for x, w in ((7, 5), (13, 3), (17, 6)):
        c.rect(x, 20, x + w, 23, ip.YEL)
    c.rect(24, 20, 27, 23, ip.YEL)


def _window(c, right=29):
    c.srect(3, 5, right, 27, ip.W, ip.W2, 1.5, 2)
    c.rect(5, 7, right - 2, 11, ip.INK2)
    c.rect(right - 5, 8, right - 3, 10, ip.RED)
    for y, x in ((14, right - 5), (18, right - 9), (22, right - 6)):
        c.rect(7, y, x, y + 2, ip.TXT)


def _closing_window(c):
    """時計 = しばらくすると自動で閉じる窓。"""
    _window(c, 27)
    c.ell(22, 22, 8.5, ip.INK)
    c.ell(22, 22, 7, ip.YEL)
    c.rect(21, 17, 23, 23, ip.INK)
    c.rect(21, 21, 26, 23, ip.INK)


def message_option(i):
    """知らせの設定の窓の 3 つの列の印（32px）。0 ティッカー・1 自動で閉じる窓・2 窓。"""
    return picture_px(*((_ticker, ((82, 164, 106), (36, 104, 62))), (_closing_window, ((224, 138, 48), (160, 86, 20))), (_window, WINDOW_BG))[i], 32)


def _language(c):
    """A と あ の 2 つの吹き出し。"""
    def talk(box, tail):
        def draw(k, col):
            k.rect(*box, col, 3)
            k.poly(tail, col)
        return draw
    c.solid(talk((3, 3, 20, 17), [(5, 15), (5, 22), (12, 16)]), ip.W, ip.W2, 1.5)
    c.line([(7.5, 14), (11.5, 5.5), (15.5, 14)], 2, ip.INK)
    c.line([(9, 11.4), (14, 11.4)], 1.8, ip.INK)
    c.poly([(12, 13), (29, 13), (29, 29), (12, 29)], NAVY, 3)
    c.solid(talk((13, 13, 30, 28), [(27, 26), (27, 31), (20, 27)]), ip.YEL, ip.YEL2, 1.5)
    c.line([(16, 17), (26, 16.4)], 1.7, ip.INK)
    c.line([(20.4, 14.6), (20, 20), (20.8, 25)], 1.7, ip.INK)
    c.line([(24.4, 18.6), (22.6, 22), (19.6, 24.8), (17, 25.2), (16, 23.4), (17.2, 21.2), (20.6, 19.8), (24.6, 20.2), (26.4, 22), (26, 24.2), (23.4, 25.6)],
           1.5, ip.INK)


def language():
    """言語を選ぶ窓の絵（32px）。"""
    return picture_px(_language, WINDOW_BG, 32)


def _news(c):
    c.poly([(14, 11), (56, 7), (58, 52), (17, 57)], ip.W2)      # 後ろの頁
    c.srect(8, 9, 52, 57, (252, 248, 236), (214, 206, 188), 1.5)
    c.rect(12, 13, 48, 20, ip.INK)
    for x, w in ((14, 6), (21, 9), (31, 5), (37, 9)):       # 題字
        c.rect(x, 15, x + w, 18, ip.W)
    c.rect(12, 23, 48, 24, ip.TXT)
    c.rect(12, 27, 31, 42, ip.BLU)
    c.poly([(12, 42), (12, 38), (19, 32), (24, 37), (27, 35), (31, 39), (31, 42)], ip.GRN2)
    c.rect(14, 35, 31, 40, ip.W)        # 写真の電車
    c.rect(14, 38, 31, 39, ip.RED)
    for x in (16, 20, 24, 28):
        c.rect(x, 36, x + 2, 38, ip.INK2)
    for i, y in enumerate((27, 31, 35, 39)):
        c.rect(34, y, 48 - i % 2 * 4, y + 2, ip.TXT)
    for i, y in enumerate((46, 50)):
        c.rect(12, y, 31 - i % 2 * 5, y + 2, ip.TXT)
        c.rect(34, y, 48 - i * 4, y + 2, ip.TXT)


def news():
    """知らせの窓の絵（64px）: 新聞。"""
    return picture_px(_news, ((108, 120, 146), (62, 70, 92)), 64)


def _world(c):
    for x, y, r in ((9, 12, 1.1), (14, 53, 1.1), (54, 9, 1.4), (56, 49, 1), (48, 57, 1.1), (7, 34, 0.9), (20, 7, 0.8)):
        c.ell(x, y, r, ip.W)
    c.ell(32, 32, 24, (40, 92, 164))

    def lands(k, col):
        k.poly([(15, 18), (22, 11), (31, 9), (34, 14), (30, 18), (31, 23), (25, 26), (24, 31), (18, 29), (13, 24)], col)
        k.poly([(24, 34), (31, 33), (36, 39), (33, 46), (28, 53), (25, 46), (22, 39)], col)
        k.poly([(40, 14), (48, 16), (56, 26), (55, 33), (49, 31), (46, 36), (41, 30), (43, 24), (38, 20)], col)
        k.poly([(43, 42), (50, 40), (51, 45), (45, 48)], col)

    def globe(k, col):
        k.ell(32, 32, 24, col)

    def inside(k):
        k.ell(29.6, 29.6, 23.2, (74, 148, 220))
        k.ell(25, 25, 14, (112, 182, 238))
        k.solid(lands, ip.GRN, ip.GRN2, 1.5)
    c.clip(globe, inside)


def world():
    """新しい地図の窓の絵（64px）: 地球。"""
    return picture_px(_world, ((54, 68, 124), (22, 30, 66)), 64, shadow=False)


def _new_year(c):
    for cx, cy, r, n, lit, dark in ((22, 21, 15, 12, ip.YEL, ip.YEL2), (47, 27, 11, 10, (255, 128, 112), ip.RED), (29, 43, 9, 8, (150, 226, 140), ip.GRN2)):
        c.ell(cx, cy, r * 0.16, ip.W)
        for i in range(n):
            a, b, e = (ip.rot((cx, cy - r * k), (cx, cy), i * 360 / n) for k in (0.36, 0.74, 1.0))
            c.line([a, b], 1.7, dark)
            c.line([ip.mix(a, b, 0.55), b], 1.9, lit)
            c.ell(*e, 1.5, lit)
    for x, w, h in ((0, 11, 8), (11, 7, 12), (18, 10, 6), (28, 8, 10), (36, 7, 15), (43, 10, 8), (53, 11, 11)):     # 街の影と窓の灯り
        c.rect(x, 62 - h, x + w, 64, NAVY)
        for y in range(62 - h + 2, 60, 4):
            for wx in range(x + 2, x + w - 2, 4):
                if (wx * 3 + y) % 5 < 3:
                    c.rect(wx, y, wx + 2, y + 2, ip.YEL2)


def new_year():
    """新しい年の知らせの絵（64px）: 街の上の花火。"""
    return picture_px(_new_year, ((62, 58, 128), (36, 32, 84)), 64, shadow=False)


def player_colors(primary, secondary):
    """色の設定の窓の印（16px）。本体が会社の色に塗り替えるので、primary・secondary はその元の色を渡す。2 色の境は白い線。"""
    im = Image.new("RGBA", (16, 16), (*(int(v * SHADE) for v in WINDOW_BG[1]), 255))
    for y in range(1, 15):
        for x in range(1, 15):
            im.putpixel((x, y), (*(primary if x + y < 15 else ip.W if x + y == 15 else secondary), 255))
    return im


# ---------------------------------------------------------------- 方位の印

# 地面の上の北の向き（回転 0〜3。rotate90 は北を時計回りに回す。x は右・y は下の地図の向き）
_NORTH = ((0, -1), (1, 0), (0, 1), (-1, 0))
DIAL = ((70, 84, 118), (28, 34, 52))
NEEDLE = (ip.RED, ip.RED2)      # 北の針（明るい面・暗い面）


def compass(size, rotation, iso):
    """size px の方位の印。丸い台（斜め表示は、厚みのある楕円の台）に、北が赤い針と N。座標は 64。"""
    c = ip.Cv(k=0.75)
    ry = 0.5 if iso else 1.0
    nx, ny = _NORTH[rotation]

    def disc(k, r, col, dy=0):
        k.ell(32, 32 + dy, r, col, ry=r * ry)

    def on(r, ang):
        """北の向きから ang 度ずれた、中心から地面の上で r の点。斜め表示は投影する（2:1）。"""
        gx, gy = ip.rot((nx * r, ny * r), (0, 0), ang)
        if iso:
            gx, gy = (gx - gy) * 0.707, (gx + gy) * 0.707 * ry
        return (32 + gx, 32 + gy)

    for dy in ((3, 2, 1, 0) if iso else (0,)):       # 台の厚みと外の縁
        disc(c, 30.6, ip.INK, dy)
    disc(c, 28.6, ip.W2)
    c.clip(lambda k, col: disc(k, 28.6, col), lambda k: disc(k, 28.6, ip.W, -1.2 * ry))
    c.im.paste(ip.ground_color(*DIAL), (0, 0), c.mask(lambda k, col: disc(k, 26, col)))
    for ang in (45, 135, 225, 315):
        c.ell(*on(21.5, ang), 1.2, ip.STN2, ry=1.2 * ry)
    for ang in (90, 180, 270):
        c.line([on(20, ang), on(24, ang)], 2.4, ip.W)
    for tip, (lit, dark) in ((180, (ip.W, ip.W2)), (0, NEEDLE)):
        for side in (90, -90):
            q = on(7.5, side)
            c.poly([on(20, tip), q, (32, 32)], lit if q[0] + q[1] < 64 else dark)      # 左上を向く面が明るい
    c.ell(32, 32, 1.8, ip.INK, ry=1.8 * ry)
    x, y = on(23, 0)
    n = [(x - 4.6, y + 6), (x - 4.6, y - 6), (x + 4.6, y + 6), (x + 4.6, y - 6)]
    c.line(n, 5.6, ip.INK)
    c.line(n, 2.7, ip.YEL)
    return ip.shrink(c.im, size)


# ---------------------------------------------------------------- タイルに重なる枠と矢印

# 枠の段（Builder）: (外の端からの行の数, 色)。外から順に重ねて、縁の内側に段を付ける。菱形の画素の形（draw_ground.edge_pixels）は変えない
BUILDER = (255, 160, 0)
BUILDER_FILL = (255, 160, 0, 60)
HOOK = ((14, (198, 98, 22)), (11, BUILDER), (6, (255, 206, 104)), (2, BUILDER))
ARROW_LIT, ARROW_DARK, ARROW_LINE = (255, 208, 0), (214, 146, 20), (24, 24, 24)


def ringed(outline, rings, fill=None):
    """outline(色, 幅, 塗り) の枠を、幅の広い方から順に重ねた絵。"""
    im = outline((*rings[0][1], 255), rings[0][0], fill)
    for width, col in rings[1:]:
        ring = outline((*col, 255), width)
        im.paste(ring, (0, 0), ring)
    return im

# 目印（Marked）の看板（#1226）。色は 8 の倍数（本体が切り捨てても変わらない）。赤は道具のアイコンの旗の赤
MARK_FOOT = (128, 194)        # 柱の足元（升の菱形の中心のすぐ下）
MARK_INK = (48, 56, 72)
MARK_POST = ((112, 120, 136), (248, 248, 248), (248, 248, 248), (216, 224, 232), (216, 224, 232),
             (168, 176, 192), (168, 176, 192), MARK_INK)    # 柱の列ごとの色（左が明るい）
MARK_RED = ((248, 120, 96), (232, 80, 64), (208, 64, 56), (168, 48, 40))    # 板: 左上の縁・面・面の右下・右下の縁と厚み


def marked_sign():
    """升の中央に立つ看板（影・柱・根元の台・赤い板に白い内側の縁）。256px のセル。"""
    white, pale, dim, grey = MARK_POST[1], MARK_POST[3], MARK_POST[0], MARK_POST[5]
    hi, face, face_low, lo = MARK_RED
    cx, foot = MARK_FOOT
    im = Image.new("RGBA", (256, 256), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.ellipse((cx - 11, foot - 5, cx + 21, foot + 6), fill=(0, 0, 0, 72))       # 光は左上。影は右下へ寄せる
    d.ellipse((cx - 9, foot - 4, cx + 13, foot + 4), fill=(0, 0, 0, 120))
    top = foot - 66
    for x, col in zip(range(cx - 4, cx + 4), MARK_POST):
        d.line((x, top + 1, x, foot), fill=col)
    d.line((cx - 3, top, cx + 2, top), fill=dim)
    d.rounded_rectangle((cx - 7, foot - 5, cx + 6, foot + 2), 2, fill=grey, outline=MARK_INK)
    d.line((cx - 5, foot - 4, cx + 4, foot - 4), fill=white)
    d.line((cx - 5, foot - 3, cx + 1, foot - 3), fill=pale)

    x0, y0, x1, y1 = cx - 31, foot - 62, cx + 30, foot - 33                      # 板の外形（62×30）
    d.rounded_rectangle((x0, y0, x1, y1), 4, fill=lo, outline=MARK_INK)
    x0, y0, x1, y1 = x0 + 1, y0 + 1, x1 - 2, y1 - 2                             # 面（右と下に 2px の厚みを残す）
    d.line((cx - 3, y1 + 3, cx + 2, y1 + 3), fill=dim)                          # 柱に落ちる板の影
    d.line((cx - 3, y1 + 4, cx + 2, y1 + 4), fill=grey)
    mask = Image.new("L", im.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle((x0, y0, x1, y1), 3, fill=255)
    inside, px = mask.load(), im.load()
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            if not inside[x, y]:
                continue
            col = face if (x - x0) / (x1 - x0) + (y - y0) / (y1 - y0) < 4 / 3 else face_low
            if not (inside[x - 1, y] and inside[x, y - 1]):
                col = hi
            elif not (inside[x + 1, y] and inside[x, y + 1] and inside[x + 1, y + 1]):
                col = lo
            px[x, y] = (*col, 255)
    d.rounded_rectangle((x0 + 3, y0 + 3, x1 - 3, y1 - 3), 2, outline=white, width=2)
    return im


def arrow_faces(mask, outline):
    """矢印の形 mask を、左上の明るい面・右下の 2px の暗い面・濃い縁取り outline で塗る。"""
    im = Image.new("RGBA", mask.size, (0, 0, 0, 0))
    up = Image.new("L", mask.size, 0)
    up.paste(mask, (-2, -2))
    for col, m in ((ARROW_LINE, outline), (ARROW_DARK, mask), (ARROW_LIT, ImageChops.darker(mask, up))):
        im.paste((*col, 255), mask=m)
    return im
