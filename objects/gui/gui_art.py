"""記号・カーソルの中身・地面の模様の絵（#552）。MIT License。draw_gui.py から使う。

システムのフォントは使わない（どの環境でも同じ絵になるように、図形と点の絵だけで描く）。
makeobj の特別な色は、書き出す draw_gui が draw_ground.rgba で避ける（色の設定の印だけはプレイヤーの色をそのまま使う）。
"""
import math
import random

from PIL import Image, ImageDraw, ImageFilter

import icon_parts as ip

T = 256

# 32px・64px の記号の下地（128 の座標。512px に描いて縮める）と色
ICON = 128
S = 4
W = (255, 255, 255)
YEL = (255, 214, 64)
RED = (232, 84, 72)
GRN = (96, 200, 110)
BLU = (130, 195, 255)
GRY = (205, 205, 212)
DRK = (40, 44, 52)


class Cv:
    """128 の座標で描く。xf で位置と倍率を変えると、小さな飾りを同じ関数で描ける。"""

    def __init__(self, bg):
        self.bg = bg
        self.im = Image.new("RGBA", (ICON * S, ICON * S), (0, 0, 0, 0))
        self.d = ImageDraw.Draw(self.im)
        self.ox = self.oy = 64
        self.k = 1.0
        dark = tuple(int(v * 0.65) for v in bg)
        self.d.rounded_rectangle((0, 0, ICON * S - 1, ICON * S - 1), 18 * S, fill=bg, outline=dark, width=4 * S)

    def xf(self, ox=64, oy=64, k=1.0):
        self.ox, self.oy, self.k = ox, oy, k
        return self

    def P(self, p):
        return ((self.ox + (p[0] - 64) * self.k) * S, (self.oy + (p[1] - 64) * self.k) * S)

    def line(self, pts, w=8, col=W):
        q = [self.P(p) for p in pts]
        ww = w * self.k * S
        self.d.line(q, fill=col, width=int(ww), joint="curve")
        r = ww / 2
        for x, y in (q[0], q[-1]):
            self.d.ellipse((x - r, y - r, x + r, y + r), fill=col)

    def poly(self, pts, col, outline=None, w=3):
        q = [self.P(p) for p in pts]
        self.d.polygon(q, fill=col)
        if outline:
            self.d.line(q + [q[0]], fill=outline, width=int(w * self.k * S), joint="curve")

    def rect(self, x0, y0, x1, y1, col, r=0, outline=None, w=0):
        a, b = self.P((x0, y0)), self.P((x1, y1))
        self.d.rounded_rectangle((a[0], a[1], b[0], b[1]), radius=r * self.k * S, fill=col, outline=outline,
                                 width=int(w * self.k * S))

    def ell(self, x0, y0, x1, y1, col=None, outline=None, w=0):
        a, b = self.P((x0, y0)), self.P((x1, y1))
        self.d.ellipse((a[0], a[1], b[0], b[1]), fill=col, outline=outline, width=int(w * self.k * S))

    def arc(self, x0, y0, x1, y1, a0, a1, w=8, col=W):
        a, b = self.P((x0, y0)), self.P((x1, y1))
        self.d.arc((a[0], a[1], b[0], b[1]), a0, a1, fill=col, width=int(w * self.k * S))


def rot(p, c, ang):
    a = math.radians(ang)
    dx, dy = p[0] - c[0], p[1] - c[1]
    return (c[0] + dx * math.cos(a) - dy * math.sin(a), c[1] + dx * math.sin(a) + dy * math.cos(a))


def shrink(cv, size):
    """Cv（512px）を size px へ 1 回で縮め、半透明の縁を切る。"""
    im = cv.im.convert("RGBa").resize((size, size), Image.BOX).convert("RGBA")
    im.putalpha(im.getchannel("A").point(lambda v: 255 if v >= 128 else 0))
    return im


# ---------------------------------------------------------------- 道具のカーソルの中身（部品と座標は icon_parts。画面の 48px の座標）

def _query(c):
    ip.magnifier(c, lambda k, x, y: ip.question(k, x, y, ip.W))


def _remove(c):
    for col, o in ((ip.RED2, 0.8), (ip.RED, 0)):
        c.line([(12 + o, 12 + o), (36 + o, 36 + o)], 8, col)
        c.line([(36 + o, 12 + o), (12 + o, 36 + o)], 8, col)


def _raise(c):
    ip.hill(c, 7.5)
    ip.arrow(c, 24, 13.5, 0, 22, under=(40, 92, 62))


def _lower(c):
    ip.hill(c, -6)
    ip.arrow(c, 24, 18, 180, 30, under=(40, 92, 62))


def _slope(c):
    """坂: 段のある地面と、上下の矢印（ツールバーの地形の入口と同じ）。"""
    ip.cliff(c)
    ip.arrow(c, 10.5, 9.8, 0, 13, 4.6, 6.6, 7.2, ip.YEL)
    ip.arrow(c, 10.5, 21.4, 180, 13, 4.6, 6.6, 7.2, ip.YEL)


def _tree(c):
    ip.tree(c, 1, -1, 1.08)


def _build(c):
    ip.house(c, 1.5, 0.5, 0.94)


def _climate(c):
    """気候: 太陽と雪の結晶。"""
    for i in range(8):
        c.line([ip.rot((17, 2), (17, 17), i * 45), ip.rot((17, 5.4), (17, 17), i * 45)], 3, ip.YEL)
    c.sell(17, 17, 7.8, ip.YEL, ip.YEL2, 1.4)
    ip.snowflake(c.at(18.6, 18.6, 0.6))


def _stop(c, x, y):
    c.ell(x, y, 6, ip.W)
    c.ell(x, y, 4.2, ip.ORG)


def _schedule_add(c):
    """ダイヤの編集の「駅を追加」: 経路の先に +。"""
    c.sline([(9, 38), (21, 16)], 4.4, ip.W, ip.W2)
    _stop(c, 9, 38)
    _stop(c, 21, 16)
    ip.badge(c, "plus")


def _schedule_insert(c):
    """ダイヤの編集の「駅を挿入」: 2 つの駅の間へ下りる矢印。"""
    c.sline([(9, 37), (39, 37)], 4.4, ip.W, ip.W2)
    _stop(c, 9, 37)
    _stop(c, 39, 37)
    ip.arrow(c, 24, 17, 180, 28, 7, 10, 10.5, (92, 196, 100), (48, 132, 62))


def _buy(c):
    ip.house(c, 1, 1, 0.8)
    ip.coin(c, 34.6, 34.6, 0.62)


# カーソルの番号（menuconf.tab の general_tool の 2 つめ）→ 中身。ここに無い番号は枠だけ
CURSORS = {0: _query, 1: _remove, 2: _raise, 3: _lower, 4: _slope, 5: ip.flag, 7: ip.padlock, 8: _build, 9: _tree,
           11: _climate, 12: _schedule_add, 13: _buy, 14: _schedule_insert}
CURSOR_SIZE = 84    # 中身の一辺（px）


def cursor_symbol(n, center):
    """番号 n の中身に濃い縁取りを付けた TILE 四方の絵。center は中身の中心。"""
    im = Image.new("RGBA", (T, T), (0, 0, 0, 0))
    if n not in CURSORS:
        return im
    cv = ip.Cv()
    CURSORS[n](cv)
    sym = ip.shrink(cv.im, CURSOR_SIZE)
    a = sym.getchannel("A")
    pos = (center[0] - CURSOR_SIZE // 2, center[1] - CURSOR_SIZE // 2)
    mask = Image.new("L", (T, T), 0)
    mask.paste(a, pos)
    im.paste((24, 24, 24, 255), mask=mask.filter(ImageFilter.MaxFilter(7)))
    im.paste(sym, pos, a)
    return im


def corner_marks(thick, keep):
    """枠の太い輪郭 thick から 4 隅のかぎだけを残し、濃い縁取りを付ける（縁取りは菱形の外へ 2px 出る）。

    keep（菱形の外の端の細い枠）には縁取りを重ねない。
    """
    corners = Image.new("L", (T, T), 0)
    d = ImageDraw.Draw(corners)
    for cx, cy, rx, ry in ((0, 192, 54, 34), (255, 192, 54, 34), (128, 128, 50, 34), (128, 255, 50, 34)):
        d.rectangle((cx - rx, cy - ry, cx + rx, cy + ry), fill=255)
    empty = Image.new("L", (T, T), 0)
    a = Image.composite(thick.getchannel("A"), empty, corners)
    edge = Image.composite(empty, a.filter(ImageFilter.MaxFilter(5)), keep.getchannel("A"))
    out = Image.new("RGBA", (T, T), (0, 0, 0, 0))
    out.paste((24, 24, 24, 255), mask=edge)
    out.paste(thick, mask=a)
    return out


# ---------------------------------------------------------------- 16px の記号（点の絵）

PAL = {"w": (250, 250, 250), "k": (24, 24, 24), "y": (255, 214, 64), "r": (220, 60, 50), "g": (80, 180, 80),
       "b": (120, 190, 255), "n": (140, 90, 50), "s": (160, 164, 172), "o": (240, 140, 40), "d": (60, 90, 160),
       "c": (250, 236, 190), "p": (240, 130, 170)}


def pixels(bg, rows):
    """16×16 の点の絵。"." は地の色 bg。"""
    im = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    px = im.load()
    assert len(rows) == 16 and all(len(r) == 16 for r in rows), rows
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            px[x, y] = (*(bg if ch == "." else PAL[ch]), 255)
    return im


_RAIL, _ROAD, _TRAM, _SHIP = (0, 140, 70), (60, 90, 160), (184, 134, 0), (0, 130, 150)
_AIR, _MONO, _NARROW, _MAG = (90, 100, 120), (130, 50, 160), (130, 90, 50), (40, 60, 90)
E = "................"

STOPS = {   # 駅の種類の記号（simskin.cc の Name → 地の色と点の絵）
    "TrainStop": (_RAIL, [E, "....wwwwwwww....", "...wwwwwwwwww...", "...wbbbwwbbbw...", "...wbbbwwbbbw...",
                          "...wbbbwwbbbw...", "...wwwwwwwwww...", "...wywwwwwwyw...", "...wwwwwwwwww...",
                          "....wwwwwwww....", ".....k....k.....", "....ssssssss....", "...s........s...",
                          "..ssssssssssss..", "..s..........s..", E]),
    "BusStop": (_ROAD, [E, E, "..wwwwwwwwwwww..", ".wwwwwwwwwwwwww.", ".wbbwbbwbbwbbww.", ".wbbwbbwbbwbbww.",
                        ".wbbwbbwbbwbbww.", ".wwwwwwwwwwwwww.", ".wwwwwwwwwwwwwy.", ".wwwwwwwwwwwwww.",
                        "..kkkwwwwwkkkw..", "..kkk.....kkk...", "...k.......k....", E, E, E]),
    "CarStop": (_ROAD, [E, E, ".wwwwwwwww......", ".wwwwwwwww......", ".wwwwwwwwwyyyy..", ".wwwwwwwwwybby..",
                        ".wwwwwwwwwybbyy.", ".wwwwwwwwwyyyyy.", ".wwwwwwwwwyyyyy.", ".sssssssssssssy.",
                        "..kkk.....kkk...", "..kkk.....kkk...", "...k.......k....", E, E, E]),
    "ShipStop": (_SHIP, [E, ".......k........", "......kwk.......", ".....wwwww......", ".....wbwbw......",
                         "....wwwwwwww....", "....wbwbwbww....", "..rrrrrrrrrrrr..", "..rrrrrrrrrrrr..",
                         "...rrrrrrrrrr...", "....rrrrrrrr....", "bb....bb....bb..", "..bbbb..bbbb..bb", E, E, E]),
    "AirStop": (_AIR, [".......ww.......", "......wwww......", "......wwww......", "......wwww......",
                       ".....wwwwww.....", "...wwwwwwwwww...", ".wwwwwwwwwwwwww.", "wwwww.wwww.wwwww",
                       "ww....wwww....ww", "......wwww......", "......wwww......", ".....wwwwww.....",
                       "...wwwwwwwwww...", "...ww..ww..ww...", E, E]),
    "TramStop": (_TRAM, ["....kkkkkkkk....", "......k..k......", ".......kk.......", "...wwwwwwwwww...",
                         "..wwyyyyyyyyww..", "..wbbbwbbwbbbw..", "..wbbbwbbwbbbw..", "..wbbbwbbwbbbw..",
                         "..wwwwwwwwwwww..", "..wrwwwwwwwwrw..", "..wwwwwwwwwwww..", "...kk......kk...",
                         "..ssssssssssss..", E, E, E]),
    "MonorailStop": (_MONO, [E, ".....wwwwww.....", "...wwwwwwwwww...", "..wbbbbwwbbbbw..", "..wbbbbwwbbbbw..",
                             "..wwwwwwwwwwww..", "..wwwwwwwwwwww..", "..wywwwwwwwwyw..", "..www.ssss.www..",
                             "..ww..ssss..ww..", "......ssss......", "......ssss......", "......ssss......",
                             "....ssssssss....", E, E]),
    "MaglevStop": (_MAG, [E, E, ".......wwwwww...", ".....wwwwwwwww..", "...wwwwbbbbwww..", "..wwwwwbbbbwww..",
                          ".wwwwwwwwwwwww..", "wwwwwwwwwwwwww..", "rrrrrrrrrrrrrr..", ".wwwwwwwwwwwww..", E,
                          "..y...y...y.....", "ssssssssssssssss", "ssssssssssssssss", E, E]),
    "NarrowgaugeStop": (_NARROW, [E, "..kkk...........", "...k......wwwww.", "...k......wbbbw.",
                                  "..www.....wbbbw.", "..wwwwwwwwwwwww.", "..wwwwwwwwwwwww.", "..wwwwwwwwwwwww.",
                                  "..rrrrrrrrrrrrr.", "...kk..kk..kkk..", "..kkkkkkkk.kkk..", "...kk..kk...k...",
                                  "ssssssssssssssss", E, E, E]),
}

SEASONS = [   # 番号 = 本体の season（0 夏・1 秋・2 冬・3 春）
    ((70, 130, 200), [E, ".......y........", "..y....y....y...", "...y...y...y....", "....y.....y.....",
                      ".....yyyyy......", ".....yyyyy......", ".yyy.yyyyy.yyy..", ".....yyyyy......",
                      ".....yyyyy......", "....y.....y.....", "...y...y...y....", "..y....y....y...",
                      ".......y........", E, E]),
    ((90, 110, 80), [E, ".......o........", "......ooo.......", "..o...ooo...o...", "..oo.ooooo.oo...",
                     "..ooooooooooo...", "...ooornroooo...", ".ooooornrooooo..", "..oooornroooo...",
                     "...oooonooooo...", "....ooonooo.....", ".......n........", ".......n........",
                     "......n.........", E, E]),
    ((40, 70, 130), [".......w........", ".....w.w.w......", "......www.......", ".w.....w.....w..",
                     "..w.w..w..w.w...", "...ww..w..ww....", "..www..w..www...", "wwwwwwwwwwwwwww.",
                     "..www..w..www...", "...ww..w..ww....", "..w.w..w..w.w...", ".w.....w.....w..",
                     "......www.......", ".....w.w.w......", ".......w........", E]),
    ((90, 160, 90), [E, "......ppp.......", ".....ppppp......", ".....ppppp......", "..ppp.ppp.ppp...",
                     ".ppppp.y.ppppp..", ".pppppyyyppppp..", ".ppppp.y.ppppp..", "..ppp.ppp.ppp...",
                     ".....ppppp......", ".....ppppp......", "......ppp.......", ".......g........",
                     ".....gggg.......", E, E]),
]

SMALL = {   # 駅の窓などの 16px の記号（Name → 地の色と点の絵）
    "Passagiere": ((222, 226, 232), [E, "......ccc.......", ".....ccccc......", ".....ccccc......",
                                     "......ccc.......", ".......k........", "....ddddddd.....",
                                     "...ddddddddd....", "..ddddddddddd...", "..dd.ddddd.dd...",
                                     "..dd.ddddd.dd...", ".....ddddd......", ".....dd.dd......",
                                     ".....dd.dd......", ".....kk.kk......", E]),
    "Post": ((110, 130, 170), [E, E, E, "kkkkkkkkkkkkkkk.", "kcrcccccccccrck.", "kccrcccccccrcck.",
                               "kcccrcccccrccck.", "kccccrcccrcccck.", "kcccccrcrccccck.", "kccccccrcccccck.",
                               "kcccccccccccyck.", "kccccccccccccck.", "kkkkkkkkkkkkkkk.", E, E, E]),
    "Waren": ((222, 226, 232), [E, ".....nnnnnnnn...", "....ncccccccnn..", "...ncccccccnon..", "..nnnnnnnnnoon..",
                                "..nyyyynyynoon..", "..nyyyynyynoon..", "..nnnnnnnnnoon..", "..nyynyyyynoon..",
                                "..nyynyyyynoon..", "..nyynyyyynon...", "..nnnnnnnnnn....", E, E, E, E]),
    "Electricity": ((40, 40, 48), [E, "........yyyyy...", ".......yyyyy....", "......yyyyy.....", ".....yyyyy......",
                                   "....yyyyy.......", "...yyyyyyyyyy...", "...yyyyyyyyy....", "........yyy.....",
                                   ".......yyy......", "......yyy.......", ".....yy.........", "....yy..........",
                                   "....y...........", E, E]),
    "InTown": ((120, 180, 240), [E, "........ww......", ".....r..wwww....", "....rrr.wbww....", "...rrrrrwwww....",
                                 "..rrrrrrrwbw....", ".rrrrrrrrrww....", "..ccccccc.bw....", "..cbbcbbcwww....",
                                 "..cbbcbbcwbw....", "..cccccccwww....", "..ccnnnccwbw....", "..ccnnnccwww....",
                                 "gggggggggggggggg", E, E]),
}


def player_colors(primary, secondary):
    """色の設定の窓の印（16px）。本体がプレイヤーの色に塗り替えるので、primary・secondary はプレイヤーの色を渡す。"""
    im = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, 15, 15), fill=(24, 24, 24, 255))
    d.polygon([(1, 1), (14, 1), (1, 14)], fill=(*primary, 255))
    d.polygon([(14, 2), (14, 14), (2, 14)], fill=(*secondary, 255))
    return im


# ---------------------------------------------------------------- 32px・64px の記号

def message_option(i):
    """通知の窓の 3 つの列の印（32px）。0 ティッカー・1 自動で閉じる窓・2 窓。"""
    cv = Cv([(60, 130, 80), (176, 100, 28), (52, 96, 170)][i])
    if i == 0:
        cv.rect(12, 30, 116, 98, GRY, r=4)
        cv.rect(18, 72, 110, 92, DRK)
        for x in (26, 50, 74):
            cv.rect(x, 78, x + 18, 86, YEL)
    else:
        cv.rect(16, 24, 104, 96, W, r=6)
        cv.rect(16, 24, 104, 44, BLU)
        for y in (56, 70, 84):
            cv.line([(28, y), (90, y)], 6, DRK)
        if i == 1:      # 時計 = 自動で閉じる
            cv.ell(66, 66, 118, 118, YEL, outline=DRK, w=5)
            cv.line([(92, 76), (92, 93), (104, 93)], 7, DRK)
    return shrink(cv, 32)


def language():
    """言語を選ぶ窓の絵（32px）: A と あ の 2 つの吹き出し。"""
    cv = Cv((52, 96, 170))
    cv.rect(10, 14, 82, 70, W, r=12)
    cv.poly([(24, 66), (22, 88), (44, 68)], W)
    cv.line([(30, 58), (46, 26), (62, 58)], 8, DRK)
    cv.line([(37, 47), (55, 47)], 6, DRK)
    cv.rect(52, 56, 118, 108, YEL, r=12)
    cv.poly([(100, 104), (108, 120), (84, 106)], YEL)
    # あ: 横の棒・縦の棒・丸まる払い
    cv.line([(70, 72), (100, 69)], 6, DRK)
    cv.line([(83, 62), (81, 82), (84, 100)], 6, DRK)
    cv.line([(96, 76), (90, 88), (80, 97), (70, 99), (66, 93), (70, 85), (82, 81), (96, 82), (104, 88), (103, 97),
             (93, 102)], 5, DRK)
    return shrink(cv, 32)


def news():
    cv = Cv((90, 96, 110))
    cv.rect(18, 18, 110, 110, (244, 240, 220), r=4)
    cv.rect(28, 26, 100, 42, DRK)
    cv.rect(28, 52, 62, 80, BLU)
    for y in (54, 64, 74):
        cv.line([(70, y), (98, y)], 4, DRK)
    for y in (90, 100):
        cv.line([(30, y), (98, y)], 4, DRK)
    return shrink(cv, 64)


def world():
    cv = Cv((20, 40, 90))
    cv.ell(14, 14, 114, 114, (60, 130, 200))
    cv.poly([(36, 30), (62, 24), (70, 44), (54, 58), (56, 74), (42, 86), (28, 62)], GRN)
    cv.poly([(80, 52), (102, 48), (108, 68), (92, 96), (82, 80)], GRN)
    cv.ell(14, 14, 114, 114, outline=W, w=4)
    return shrink(cv, 64)


def new_year():
    cv = Cv((30, 30, 80))
    for cx, cy, col, r in ((44, 44, YEL, 30), (90, 56, RED, 24), (62, 92, GRN, 22)):
        for i in range(12):
            cv.line([rot((cx, cy - r * 0.45), (cx, cy), i * 30), rot((cx, cy - r), (cx, cy), i * 30)], 5, col)
    return shrink(cv, 64)


# ---------------------------------------------------------------- 送電の印

def power_mark(frame, source):
    """稲妻の印。source は発電所（右下の三角が上向き）、違えば使う側（下向き）。frame 0 は止まっている（くすんだ色）。"""
    im = Image.new("RGBA", (T, T), (0, 0, 0, 0))
    col = (255, 214, 0) if source else (90, 200, 255)
    if not frame:
        col = tuple(v // 2 for v in col)
    mask = Image.new("L", (T, T), 0)
    ImageDraw.Draw(mask).polygon([(138, 158), (108, 198), (126, 198), (116, 232), (152, 186), (132, 186), (150, 158)],
                                 fill=255)
    im.paste((20, 20, 20, 255), mask=mask.filter(ImageFilter.MaxFilter(9)))
    im.paste((*col, 255), mask=mask)
    tri = [(168, 196), (180, 214), (156, 214)] if source else [(168, 214), (180, 196), (156, 196)]
    ImageDraw.Draw(im).polygon(tri, fill=(*col, 255), outline=(20, 20, 20, 255))
    return im


# ---------------------------------------------------------------- 地面の模様（平らなタイルの座標で描く）

def uv(u, v):
    """タイルの面の座標（0..1）→ 画面。"""
    return (128 + (u - v) * 128, 128 + (u + v) * 64)


def noise(im, seed, amp):
    """絵のある画素の明るさを少しずつ散らす（決まった乱数）。"""
    rnd = random.Random(seed)
    px = im.load()
    for y in range(T):
        for x in range(T):
            r, g, b, a = px[x, y]
            if a:
                n = rnd.randint(-amp, amp)
                px[x, y] = (max(0, min(255, r + n)), max(0, min(255, g + n)), max(0, min(255, b + n)), a)
    return im


def site_overlay():
    """建てた直後の地面に重ねる、土の塊と黄色い柵。"""
    lay = Image.new("RGBA", (T, T), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    rnd = random.Random(5)
    for _ in range(26):
        x, y = uv(rnd.uniform(.15, .85), rnd.uniform(.15, .85))
        r = rnd.randint(2, 5)
        d.ellipse((x - r, y - r / 2, x + r, y + r / 2), fill=(118, 86, 54, 255))
    pts = [uv(.08, .08), uv(.92, .08), uv(.92, .92), uv(.08, .92)]
    for a, b in zip(pts, pts[1:] + pts[:1]):
        d.line((a[0], a[1] - 9, b[0], b[1] - 9), fill=(240, 180, 30, 255), width=4)
        for k in range(5):
            x, y = a[0] + (b[0] - a[0]) * k / 4, a[1] + (b[1] - a[1]) * k / 4
            d.line((x, y - 9, x, y), fill=(60, 60, 60, 255), width=4)
    return lay


def grid_overlay(color, n=4):
    """面を n×n に分ける薄い線。"""
    lay = Image.new("RGBA", (T, T), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    for k in range(1, n):
        d.line((*uv(k / n, .06), *uv(k / n, .94)), fill=(*color, 255), width=2)
        d.line((*uv(.06, k / n), *uv(.94, k / n)), fill=(*color, 255), width=2)
    return lay


def paving_overlay(joint, n=10):
    """敷石の目地（段ごとに半分ずらす）。"""
    lay = Image.new("RGBA", (T, T), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    for k in range(n):
        d.line((*uv(k / n, 0), *uv(k / n, 1)), fill=(*joint, 255), width=2)
        for j in range(n):
            v = (j + (0.5 if k % 2 else 0)) / n
            d.line((*uv(k / n, v), *uv((k + 1) / n, v)), fill=(*joint, 255), width=2)
    return lay


def rock_overlay():
    """岩肌の石の散らばり。"""
    lay = Image.new("RGBA", (T, T), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    rnd = random.Random(7)
    for _ in range(90):
        x, y = uv(rnd.uniform(0, 1), rnd.uniform(0, 1))
        r = rnd.randint(4, 12)
        col = rnd.choice([(92, 80, 72), (66, 56, 52), (100, 90, 82), (58, 50, 46)])
        d.polygon([(x - r, y), (x - r // 3, y - r // 2), (x + r, y - r // 4), (x + r // 2, y + r // 2)],
                  fill=(*col, 255), outline=(46, 38, 34, 255))
    return lay


def on_slope(lay, flat, slope):
    """平らな面に描いた模様を、列ごとに坂の面（column_span の上端と下端）へ移す。"""
    out = Image.new("RGBA", (T, T), (0, 0, 0, 0))
    src, dst = lay.load(), out.load()
    for x, ((t0, b0), (t, b)) in enumerate(zip(flat, slope)):
        if b <= t:
            continue
        for y in range(max(0, int(t)), min(T, int(b) + 1)):
            v = int(t0 + (y - t) / (b - t) * (b0 - t0))
            if 0 <= v < T:
                dst[x, y] = src[x, v]
    return out


def clip_over(base, lay):
    """lay を base の絵のある所にだけ重ねる（地面の形は変えない）。"""
    a = Image.composite(lay.getchannel("A"), Image.new("L", (T, T), 0), base.getchannel("A"))
    lay = lay.copy()
    lay.putalpha(a)
    out = base.copy()
    out.alpha_composite(lay)
    return out
