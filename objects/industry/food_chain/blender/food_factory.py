"""食品工場（3x3 タイル、1 辺 79.2m。#1605）の Blender モデル。MIT License。

1870 年からの煉瓦の工場。奥に円い煉瓦のサイロ 4 本と運搬の廊下、緑の屋根の昇降機の塔、手前に切妻の缶詰の棟と荷台、
左に煙突のあるボイラー室と事務所、右の奥に穀物の荷受けの上屋。看板は麦の穂と缶の印だけ（文字・会社の名前は入れない）。
座標は敷地の北の角が原点（x = 画面の右下、y = 画面の左下、z = 上。m）。
変種は夏の 4 向き（summer・summer_1〜summer_3）。配置 1〜3 では、手前に来る裏の面（back_*）も作り込む。

精細化の案: 変種の名前に「-観点番号」を足すと、その案に替わる（例 summer-grain1-silo2_3）。足さなければ土台のまま。観点は OPTIONS。
"""
import math
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import parts_food as D  # noqa: E402
from parts_food import B, F, O, S, T, Z0, bmat, site  # noqa: E402

from parts_industry import split_layout, turn_site, turned_variants  # noqa: E402

OPTIONS = ("grain", "silo", "tone", "props", "yard", "sign", "soot")   # どれも案は 1 と 2


class Names(tuple):
    """変種の名前の並び。精細化の案を足した名前も、ある物として受ける（tools/blender/run.py が in で見る）"""
    def __contains__(self, name):
        head, *picks = split_layout(name)[0].split("-")
        return tuple.__contains__(self, head) and all(re.fullmatch(f"({'|'.join(OPTIONS)})[12]", p) for p in picks)


CELL = 768
ORIGIN_Y = 320
VARIANTS = Names(turned_variants(("summer",)))   # 配置 1〜3 は末尾に _1〜_3
TILES = (S / 2, S / 2, 3, 3)
STACK = (10.5, 34.5, 28.0)      # 煙突の中心と口の高さ（煙を出す所）
LANES = (("x", 60.0, 14.0, S + 2), ("y", 74.6, 18.0, 62.0))
SILO_R, SILO_H, SILO_Y = 4.6, 17.0, 12.5
SILO_X = tuple(12.0 + 9.5 * i for i in range(4))
HALL = (26.0, 68.0, 30.0, 47.0, 9.6, 5.2)
OFFICE = (7.0, 21.0, 55.0, 66.0, 7.0)
BOILER = (13.0, 21.0, 28.0, 41.0, 6.4)
INTAKE = (54.4, 74.6, 7.0, 18.6, 5.6)
TOWER = (45.6, 52.6, 8.8, 16.2, 23.0)


class Kit(D.Kit):
    """back = True（配置 1〜3）なら、木箱の枠を裏の 2 面にも付ける（F.crate は表の 2 面だけ）"""
    back = False

    def box(self, mt, x0, x1, y0, y1, z0, z1):
        super().box(mt, x0, x1, y0, y1, z0, z1)
        if self.back and mt == "crate":
            t = 0.2
            for side, p, a0, a1 in (("-y", y0, x0, x1), ("-x", x0, y0, y1)):
                for b in (z0, z1 - t):
                    self.wall("crate_hi", side, p, a0, a1, 0, 0.05, b, b + t)
                for a in (a0, a1 - t) if a1 - a0 < 2 else (a0, (a0 + a1 - t) / 2, a1 - t):
                    self.wall("crate_hi", side, p, a, a + t, 0, 0.04, z0 + t, z1 - t)


def build(variant):
    name, layout = split_layout(variant)
    o = dict.fromkeys(OPTIONS, 0)
    o.update({p[:-1]: int(p[-1]) for p in name.split("-")[1:]})
    P = site("food_factory", S / 2, S / 2)
    m = D.food_mats(P, LANES)
    materials(P, m, o)
    k = Kit(P, m, "fa")
    k.back = layout > 0
    D.ground(k, ((4, 76, 6, 3), (3, 5, 4, 5), (22, 77, 12, 1.8), (76, 3, 3, 3)))
    silos(k, o)
    tower(k, o)
    intake(k, P, m, o)
    hall(k, o)
    boiler(k, o)
    office(k, P, m)
    yard(k, P, m, o)
    if layout:
        back_silos(k)
        back_intake(k)
        back_hall(k, o, layout)
        back_boiler(k)
        back_office(k)
        back_yard(k, P, m)
    k.flush()
    turn_site(P, layout)
    return P


def silos(k, o):
    r, h, y = SILO_R, SILO_H, SILO_Y
    k.box("concrete", 6.6, 46.4, 7.2, 17.8, Z0, Z0 + 0.5)
    for i, x in enumerate(SILO_X):
        k.lathe("stone", (x, y, 0), ((r + 0.25, Z0 + 0.4), (r + 0.25, Z0 + 1.5), (r, Z0 + 1.6)), n=44)
        k.lathe("silo", (x, y, 0), ((r, Z0 + 1.5), (r, Z0 + h - 1.2)), n=44)
        SILO_SKIN[o["silo"]](k, x, y, i)
        k.lathe("silo_hi", (x, y, 0), ((r, Z0 + h - 1.3), (r + 0.22, Z0 + h - 1.0), (r + 0.22, Z0 + h - 0.4)), n=44)
        k.lathe("stone", (x, y, 0), ((r + 0.22, Z0 + h - 0.4), (r + 0.4, Z0 + h - 0.35), (r + 0.4, Z0 + h)), n=44)
        k.lathe("slate", (x, y, 0), ((r + 0.4, Z0 + h), (2.0, Z0 + h + 1.6), (0, Z0 + h + 1.7)), n=44)
        k.box("door", x - 0.8, x + 0.8, y + r - 0.3, y + r + 0.35, Z0 + 0.5, Z0 + 2.8)
    # サイロの上を渡る運搬の廊下
    z = Z0 + h + 0.7
    k.box("render", 8.5, 46.0, y - 1.9, y + 1.9, z, z + 3.0)
    k.box("frame", 8.4, 46.0, y - 2.0, y + 2.0, z - 0.05, z + 0.3)
    for i in range(12):
        F.window(k, "+y", y + 1.9, 10.4 + 3.05 * i, z + 0.95, 1.5, 1.3, 2, 1, frame="joinery", sill=None)
    T.gable_wall(k, "render", "x", 8.5, 0.3, y - 1.9, y + 1.9, z + 2.99, z + 4.3)
    B.gable_roof(k, "x", 8.5, 45.6, y - 1.9, y + 1.9, z + 3.0, z + 4.3, "slate", over=0.45, end=0.35)


def hoops(k, x, y, i):
    """土台: 鉄の締め輪 4 本"""
    r = SILO_R
    for j in range(4):
        z = Z0 + 4.0 + 3.1 * j
        k.lathe("shell_dk", (x, y, 0), ((r, z - 0.13), (r + 0.09, z - 0.11), (r + 0.09, z + 0.11), (r, z + 0.13)), n=44)


def ribs(k, x, y, i):
    """案 1: 縦の付け柱 14 本と、上の歯飾り・中ほどの帯"""
    r, n = SILO_R, 14
    top = Z0 + SILO_H - 2.6
    for j in range(n):
        a = 360.0 * (j + 0.5) / n
        k.rbox("silo_hi", x, y, a, r - 0.15, r + 0.24, -0.36, 0.36, Z0 + 1.5, top + 0.1)
    k.lathe("silo_hi", (x, y, 0), ((r, top), (r + 0.26, top + 0.12), (r + 0.26, top + 0.62), (r, top + 0.7)), n=44)
    for j in range(2 * n):
        k.rbox("silo_hi", x, y, 180.0 * j / n, r - 0.15, r + 0.2, -0.24, 0.24, top + 0.6, Z0 + SILO_H - 1.1)


def courses(k, x, y, i):
    """案 2: 焼き色の違う煉瓦の段（材質）・明るい煉瓦の帯 3 本・はしごと点検口"""
    r = SILO_R
    for j in range(3):
        z = Z0 + 4.4 + 3.5 * j
        k.lathe("silo_band", (x, y, 0), ((r, z - 0.3), (r + 0.1, z - 0.27), (r + 0.1, z + 0.27), (r, z + 0.3)), n=44)
    if i % 2 == 0:
        O.ladder(k, x, y, 62, r + 0.06, Z0 + 0.6, Z0 + SILO_H, mt="iron", w=0.75)
    else:
        for z in (Z0 + 6.0, Z0 + 9.5):
            k.rbox("stone", x, y, 62, r - 0.1, r + 0.12, -0.62, 0.62, z - 0.75, z + 0.75)
            k.rbox("joinery", x, y, 62, r - 0.1, r + 0.17, -0.42, 0.42, z - 0.55, z + 0.55)


SILO_SKIN = (hoops, ribs, courses)


def tower(k, o):
    """昇降機の塔"""
    x0, x1, y0, y1, H = TOWER
    D.walls(k, x0, x1, y0, y1, H, (5.6, 11.2, 16.8), mt="render" if o["tone"] == 2 else "brick")
    for side, p, a in (("+y", y1, (x0 + x1) / 2), ("+x", x1, (y0 + y1) / 2)):
        tower_face(k, side, p, a)
    D.pyramid(k, x0, x1, y0, y1, Z0 + H, 4.0, tip=0.6)      # 飾りの先は、配置 1 で 256 のセルに収まる高さ


def tower_face(k, side, p, a, zs=(7.0, 12.6)):
    x0, x1, y0, y1, H = TOWER
    for z in zs:
        D.arch(k, side, p, a, Z0 + z, 1.9, 2.4)
    D.piers(k, side, p, *((x0, x1) if side[1] == "y" else (y0, y1)), 1, Z0 + 0.8, Z0 + H - 0.8, w=0.9)
    for s in (-1.15, 1.15):
        D.arch(k, side, p, a + s, Z0 + 18.4, 1.35, 2.0, 2, 2)


def intake(k, P, m, o):
    """荷受けの上屋: 穀物を下ろす"""
    x0, x1, y0, y1, h = INTAKE
    k.box("concrete", x0, x1, y0, y1, Z0, Z0 + 0.12)
    k.box("brick", x0, x1, y0, y0 + 0.4, Z0, Z0 + h)
    for i in range(4):
        x = x0 + 0.5 + (x1 - x0 - 1.0) * i / 3
        k.box("stone", x - 0.5, x + 0.5, y1 - 0.9, y1 + 0.1, Z0, Z0 + 0.7)
        k.box("wood", x - 0.24, x + 0.24, y1 - 0.64, y1 - 0.16, Z0 + 0.6, Z0 + h)
        for s in (-1, 1):
            if x0 < x + s * 1.5 < x1:
                k.bar("wood", (x, y1 - 0.4, Z0 + h - 1.6), (x + s * 1.5, y1 - 0.4, Z0 + h - 0.1), 0.24)
    k.box("wood", x1 - 0.74, x1 - 0.26, y0 + 3.76, y0 + 4.24, Z0, Z0 + h)
    k.box("wood", x0, x1, y1 - 0.6, y1 - 0.2, Z0 + h - 0.35, Z0 + h + 0.05)
    k.box("wood", x1 - 0.7, x1 - 0.3, y0, y1, Z0 + h - 0.35, Z0 + h + 0.05)
    T.gable_wall(k, "wood_hi", "x", x1 - 0.5, 0.25, y0, y1, Z0 + h, Z0 + h + 3.4)
    B.gable_roof(k, "x", x0, x1, y0, y1, Z0 + h + 0.05, Z0 + h + 3.4, "slate", over=0.8, end=0.5)
    if o["grain"] == 2:
        bins(k)
    else:
        D.heap(k, 60.0, 18.4, 4.6, 3.3, Z0 + 0.1, 0.95, 1)
        D.heap(k, 69.4, 18.6, 4.0, 2.8, Z0 + 0.1, 0.95, 2)
    if o["props"] == 0:
        D.wagon(k, P, m, 69.0, 26.2, "x")
        D.wagon(k, P, m, 60.6, 26.0, "x", "sack", "weight")
    elif o["props"] == 1:
        cart(k, P, m, 69.0, 26.2, "sack")
        D.sacks(k, 58.6, 25.0, 3, 2, 3, seed=11)
    else:
        pallet(k, 60.6, 26.0, "sack", 12)
        pallet(k, 69.0, 26.2, "crate", 13)


def bins(k):
    """案: 板の仕切りの升 2 つに、低くならした穀物"""
    y0, y1 = 13.6, 22.6
    for i, (x0, x1) in enumerate(((55.4, 64.4), (64.7, 73.7))):
        k.box("grain", x0 + 0.2, x1 - 0.2, y0 + 0.2, y1 - 0.2, Z0, Z0 + 0.95)
        D.heap(k, (x0 + x1) / 2, (y0 + y1) / 2 - 0.3, 3.9, 1.5 - 0.3 * i, Z0 + 0.93, 0.95, 5 + i)
        for q in ((x0, x0 + 0.2, y0, y1, 1.6), (x1 - 0.2, x1, y0, y1, 1.6), (x0, x1, y0, y0 + 0.2, 1.6), (x0, x1, y1 - 0.2, y1, 1.15)):
            k.box("wood_hi", *q[:4], Z0, Z0 + q[4])
        for j in range(4):
            a = x0 + 0.2 + (x1 - x0 - 0.4) * j / 3
            k.box("wood", a - 0.17, a + 0.17, y1 - 0.02, y1 + 0.18, Z0, Z0 + 1.35)
            b = y0 + 0.2 + (y1 - y0 - 0.4) * j / 3
            k.box("wood", x1 - 0.02, x1 + 0.16, b - 0.17, b + 0.17, Z0, Z0 + 1.8)


def cart(k, P, m, x, y, load):
    """手で引く 2 輪の荷車（家具工場・建材店と同じ物）に、袋か木箱"""
    F.handcart(k, P, m, x, y, load=False)
    if load == "sack":
        D.sacks(k, x - 1.3, y - 0.46, 2, 1, 2, Z0 + 1.01, 4)
    else:
        F.crate(k, x - 0.3, y, 1.7, 1.2, 1.1, Z0 + 1.01)


def barrel(k, x, y):
    k.rod("wood_hi", x, y, Z0, Z0 + 1.15, 0.46, n=14)
    for z in (0.18, 0.82):
        k.rod("iron", x, y, Z0 + z, Z0 + z + 0.14, 0.49, n=14)


def pallet(k, x, y, load, seed):
    """低い木の台に積んだ袋か木箱・樽"""
    k.box("wood", x - 2.3, x + 2.3, y - 1.3, y + 1.3, Z0 + 0.12, Z0 + 0.3)
    for u in (-2.1, -0.1, 1.9):
        k.box("wood", x + u, x + u + 0.2, y - 1.3, y + 1.3, Z0, Z0 + 0.12)
    if load == "sack":
        D.sacks(k, x - 2.1, y - 0.95, 3, 2, 3, Z0 + 0.3, seed)
    else:
        F.crate(k, x - 1.2, y, 1.9, 1.9, 1.6, Z0 + 0.3)
        F.crate(k, x + 1.0, y, 1.8, 1.8, 1.1, Z0 + 0.3)


def hall(k, o):
    """缶詰の棟（2 階建て・切妻・蒸気の抜ける越屋根）と荷台"""
    x0, x1, y0, y1, h, rise = HALL
    D.gabled(k, "x", x0, x1, y0, y1, h, rise, (4.7,))
    D.rows(k, "+y", y1, x0, x1, 11, (1.7, 5.7), 2.1, 2.0, skip={(0, i) for i in range(3, 10)}, top=Z0 + h - 0.8)
    D.rows(k, "+x", x1, y0, y1, 4, (1.7, 5.7), 2.3, 2.0, top=Z0 + h - 0.8)
    ym = (y0 + y1) / 2
    disc(k, "stone", "+x", x1, ym, Z0 + h + 1.95, 1.95, 0.12)
    disc(k, "cream", "+x", x1, ym, Z0 + h + 1.95, 1.65, 0.17)
    D.ear(k, "wood", "+x", x1, ym, Z0 + h + 0.6, 2.6, 0.17, 0.24)
    # 越屋根（よろい戸）
    zr = Z0 + h + rise
    k.box("joinery", 33.0, 61.0, ym - 1.7, ym + 1.7, zr - 1.4, zr + 1.3)
    louvres(k, "+y", ym + 1.7, zr)
    T.gable_wall(k, "joinery", "x", 60.7, 0.3, ym - 1.7, ym + 1.7, zr + 1.29, zr + 2.4)
    B.gable_roof(k, "x", 33.0, 61.0, ym - 1.7, ym + 1.7, zr + 1.3, zr + 2.4, "slate", over=0.5, end=0.4)
    # 荷台
    z = D.dock(k, 37.0, 65.0, y1 + 0.3, y1 + 5.2)
    for x in (40.0, 47.4, 54.6, 61.8):
        F.shutter(k, "+y", y1 + 0.05, x, z, 3.3, 2.7, slat="joinery_hi", slat2="joinery", rail="frame")
    D.canopy(k, 37.0, 65.0, y1 + 0.02, y1 + 3.6, Z0 + 5.4, posts=5)
    for x, n in ((43.6, 2), (51.0, 2), (58.2, 3)):
        D.cans(k, x, y1 + 4.0, n, 2, z)
    D.sacks(k, 62.0, y1 + 3.2, 2, 2, 3, z, 5)
    SIGNS[o["sign"]](k, y1)


def disc(k, mt, side, p, a, z, r, d):
    k.prism(mt, side, p, D.bow(a, z, r, r, 16) + D.bow(a, z, -r, -r, 16)[1:-1], -0.05, d)


def louvres(k, side, p, zr):
    for i in range(14):
        k.wall("frame", side, p, 33.2 + 2.0 * i, 33.45 + 2.0 * i, 0, 0.1, zr - 1.1, zr + 1.3)
    k.wall("frame", side, p, 33.0, 61.0, 0, 0.08, zr + 0.15, zr + 0.4)


def stays(k, y1, xs):
    for x in xs:
        k.bar("steel", (x, y1 + 3.75, Z0 + 7.6), (x, y1 + 1.0, Z0 + 5.4), 0.16)


def sign_base(k, y1):
    D.board(k, "+y", y1 + 3.75, 51.0, Z0 + 5.15, 10.5, 3.1)
    stays(k, y1, (46.4, 55.6))


def sign_drawn(k, y1):
    """案 1: 同じ板に、濃い縁取り・楕円のふた・細い緑の帯の缶"""
    p, z, w, h = y1 + 3.75, Z0 + 5.15, 10.5, 3.1
    k.wall("wood", "+y", p, 51.0 - w / 2, 51.0 + w / 2, 0, 0.24, z, z + h)
    k.wall("cream", "+y", p, 51.0 - w / 2 + 0.25, 51.0 + w / 2 - 0.25, 0, 0.3, z + 0.25, z + h - 0.25)
    D.ear(k, "wood", "+y", p, 51.0 - w * 0.25, z + 0.33, (h - 0.7) * 0.96, 0.3, 0.38)
    a, t = 53.4, z + 2.2                                               # 缶 1 つ（幅 2.4m・高さ 2.3m）
    for mt, lid, g, d in (("iron", "iron", 0.0, 0.34), ("tin_hi", "tin", 0.17, 0.38)):
        r, b = 1.2 - g, z + 0.4 + g
        k.prism(mt, "+y", p, [(a - r, t), (a - r, b + 0.15), (a - r * 0.5, b), (a + r * 0.5, b), (a + r, b + 0.15), (a + r, t)], 0.3, d)
        k.prism(lid, "+y", p, D.bow(a, t, r, 0.45 - g, 10) + D.bow(a, t, -r, g - 0.45, 10)[1:-1], 0.3, d + 0.02)
    k.wall("joinery_hi", "+y", p, a - 1.03, a + 1.03, 0.3, 0.40, z + 0.9, z + 1.65)
    stays(k, y1, (46.4, 55.6))


def sign_solid(k, y1):
    """案 2: 麦の穂だけの板と、ひさしの上に立つ大きな缶の飾り"""
    p, z = y1 + 3.75, Z0 + 5.15
    k.wall("wood", "+y", p, 45.6, 51.0, 0, 0.24, z, z + 3.1)
    k.wall("cream", "+y", p, 45.85, 50.75, 0, 0.3, z + 0.25, z + 2.85)
    D.ear(k, "wood", "+y", p, 48.3, z + 0.33, 2.3, 0.3, 0.38)
    stays(k, y1, (46.4, 50.2))
    D.big_can(k, 54.0, y1 + 2.5, Z0 + 5.6, 1.4, 3.1)


SIGNS = (sign_base, sign_drawn, sign_solid)


def boiler(k, o):
    x0, x1, y0, y1, h = BOILER
    x, y, z1 = STACK
    D.walls(k, x0, x1, y0, y1, h)
    k.box("roof", x0 + 0.1, x1 - 0.1, y0 + 0.1, y1 - 0.1, Z0 + h, Z0 + h + 0.12)
    k.box("trim", 15.4, 18.6, 31.6, 37.4, Z0 + h, Z0 + h + 1.2)
    k.frustum("sky", (15.5, 18.5, 31.7, 37.3), Z0 + h + 1.2, (16.8, 17.2, 32.2, 36.8), Z0 + h + 2.1)
    D.rows(k, "+x", x1, y0, y1, 3, (1.5,), 2.3, 2.6, top=Z0 + h - 0.8)
    D.rows(k, "+y", y1, x0, x1, 2, (1.5,), 2.3, 2.6, top=Z0 + h - 0.8)
    k.box("brick", x - 2.3, x + 2.3, y - 2.3, y + 2.3, Z0, Z0 + 4.6)
    k.box("stone", x - 2.5, x + 2.5, y - 2.5, y + 2.5, Z0 + 4.6, Z0 + 5.0)
    if o["soot"]:
        chimney(k, x, y, z1, 1.75, 1.2, Z0 + 5.0, o["soot"])
    else:
        T.chimney(k, x, y, z1, 1.75, 1.2, z0=Z0 + 5.0)


def chimney(k, x, y, z1, r0, r1, z0, how):
    """煙突（T.chimney と同じ外形）。黒い帯の代わりに、材質 shaft の煤のぼかし（1）か、煉瓦の飾り帯（2）"""
    def rr(z):
        return r0 + (r1 - r0) * (z - z0) / (z1 - z0)

    def ring(mt, z, out, hh):
        k.lathe(mt, (x, y, 0), ((rr(z), z - hh), (rr(z) + out, z - hh + 0.03), (rr(z) + out, z + hh - 0.03), (rr(z), z + hh)), n=28)
    top = "shaft" if how == 1 else "brick_hi"
    k.lathe("shaft", (x, y, 0), ((r0 + 0.35, z0), (r0 + 0.35, z0 + 1.6), (rr(z0 + 1.6), z0 + 1.9), (rr(z1 - 1.0), z1 - 1.0)), n=28)
    k.lathe(top, (x, y, 0), ((rr(z1), z1 - 1.0), (r1 + 0.22, z1 - 0.8), (r1 + 0.22, z1), (r1 - 0.28, z1), (r1 - 0.28, z1 - 0.5)), n=28)
    k.lathe("dark", (x, y, 0), ((r1 - 0.28, z1 - 0.4), (0, z1 - 0.4)), n=20)
    z = z0 + 5
    while z < z1 - 3.8:
        ring("shell_dk", z, 0.06, 0.1)
        z += 4.2
    if how == 2:
        ring("stone", z1 - 3.5, 0.14, 0.2)
        ring("stone", z1 - 1.5, 0.14, 0.2)
        for j in range(12):                                            # 2 本の石の帯の間の、縦の煉瓦の歯
            k.rbox("brick_hi", x, y, 30.0 * j, rr(z1 - 2.5) - 0.1, rr(z1 - 2.5) + 0.12, -0.17, 0.17, z1 - 3.35, z1 - 1.65)


def office(k, P, m):
    x0, x1, y0, y1, h = OFFICE
    D.walls(k, x0, x1, y0, y1, h, (3.5,))
    B.hip(k, x0, x1, y0, y1, Z0 + h, 3.6, "slate")
    D.rows(k, "+y", y1, x0, x1, 5, (1.3, 4.3), 1.45, 1.5, skip={(0, 2)}, pier=False, ny=2)
    D.rows(k, "+x", x1, y0, y1, 4, (1.3, 4.3), 1.45, 1.5, pier=False, ny=2)
    F.plank_door(k, "+y", y1 + 0.12, 14.0, Z0 + 0.4, 1.7, 2.3, "joinery", "stone", "glass_hi")
    k.box("stone", 12.4, 15.6, y1, y1 + 1.4, Z0 + 3.2, Z0 + 3.45)
    k.box("stone", 12.4, 15.6, y1 + 0.1, y1 + 1.5, Z0, Z0 + 0.35)
    B.stack(k, 8.6, 10.0, 57.4, 58.6, Z0 + h, Z0 + h + 4.2)
    F.hedge(P, m, 7.0, 12.0, y1 + 0.7, y1 + 1.8, 1.0, 3)
    F.hedge(P, m, 16.0, 21.0, y1 + 0.7, y1 + 1.8, 1.0, 4)


def yard(k, P, m, o):
    D.crates(k, ((30.5, 53.5, 2.4, 2.2, 2.2), (33.2, 53.8, 2.0, 2.0, 1.5), (30.8, 56.6, 2.2, 2.0, 1.4)))
    D.cans(k, 40.0, 68.0, 3, 2)
    D.cans(k, 44.0, 68.2, 3, 2)
    D.cans(k, 40.4, 71.2, 3, 2)
    D.crates(k, ((48.6, 68.4, 2.6, 2.4, 2.2), (51.8, 68.2, 2.4, 2.4, 2.2), (50.0, 71.6, 2.4, 2.2, 1.5)))
    dy = 1.6 if o["yard"] == 2 else 0.0                                # 上屋を掛ける案では、軒の下から見えるように手前へ寄せる
    D.sacks(k, 58.0, 67.4 + dy, 4, 3, 4, seed=7)
    D.sacks(k, 65.4, 67.8 + dy, 3, 3, 3, seed=8)
    if o["props"] == 0:
        D.wagon(k, P, m, 32.0, 63.6, "x", "crate", "weight")
        D.wagon(k, P, m, 73.6, 42.0, "y")
    elif o["props"] == 1:
        cart(k, P, m, 32.0, 63.6, "crate")
        for x, y in ((73.0, 41.0), (74.1, 41.2), (73.4, 42.2), (74.5, 42.4)):
            barrel(k, x, y)
    else:
        pallet(k, 32.0, 63.6, "crate", 14)
        D.crates(k, ((73.8, 40.4, 1.9, 1.9, 1.6), (73.8, 42.8, 1.8, 1.8, 1.1)))
    D.cans(k, 36.6, 71.4, 3, 2)
    if o["yard"] == 1:
        garden(k, P, m)
    elif o["yard"] == 2:
        stores(k)
    D.fence(k, "x", 0.6, 46.0, 78.4)
    D.fence(k, "x", 58.0, 78.7, 78.4)
    D.fence(k, "y", 0.6, 52.0, 78.4)
    D.fence(k, "y", 64.0, 78.0, 78.4)
    D.fence(k, "x", 0.6, 77.9, 0.9)                                    # 奥の 2 辺（回すと手前に来る）
    D.fence(k, "y", 1.6, 77.9, 0.9)
    for x in (46.6, 57.4):
        D.gate(k, "x", x, 78.2)
    for y in (52.6, 63.4):
        D.gate(k, "y", y, 78.2)
    D.trees(k, P, m, ((3.6, 72.0, 7.4, 2.3), (27.0, 74.6, 6.6, 2.0), (3.4, 48.0, 7.0, 2.1), (75.0, 74.6, 6.4, 2.0), (3.6, 22.0, 6.6, 2.0)))


def bed(k, P, m, x0, x1, y0, y1, seed, flowers=True):
    """石の縁の植え込み（芝・奥の生け垣・手前の花）"""
    k.box("stone", x0, x1, y0, y1, Z0, Z0 + 0.22)
    k.box("grass", x0 + 0.35, x1 - 0.35, y0 + 0.35, y1 - 0.35, Z0, Z0 + 0.28)
    F.hedge(P, m, x0 + 0.6, x1 - 0.6, y0 + 0.5, y0 + 1.6, 1.0, seed)
    if flowers:
        n = int((x1 - x0 - 1.6) / 0.8)
        for i in range(n):
            a = x0 + 1.0 + 0.8 * i
            k.rod("bloom" if i % 3 else "frame", a, y1 - 0.95, Z0 + 0.25, Z0 + 0.62, 0.3, 0.2, 8)


def garden(k, P, m):
    """案 1: 門の両脇と事務所の前を植え込みで区切る"""
    bed(k, P, m, 23.0, 35.0, 67.6, 72.4, 31)
    bed(k, P, m, 23.0, 45.4, 74.4, 77.4, 32, False)
    bed(k, P, m, 58.8, 73.0, 73.4, 77.4, 33)
    bed(k, P, m, 73.4, 77.4, 65.4, 70.4, 34)
    D.trees(k, P, m, ((38.0, 76.0, 6.2, 1.9),))


def stores(k):
    """案 2: 袋の山に木の柱の上屋を掛け、左に木箱と樽の置き場"""
    x0, x1, y0, y1, h = 56.6, 71.0, 66.6, 72.4, 4.7
    k.box("concrete", x0 - 0.3, x1 + 0.3, y0 - 0.3, y1 + 0.3, Z0, Z0 + 0.1)
    for i in range(4):
        x = x0 + 0.3 + (x1 - x0 - 0.6) * i / 3
        for y in (y0 + 0.3, y1 - 0.3):
            k.box("wood", x - 0.19, x + 0.19, y - 0.19, y + 0.19, Z0, Z0 + h)
        for s in (-1, 1):
            if x0 < x + s * 1.1 < x1:
                k.bar("wood", (x, y1 - 0.3, Z0 + h - 1.2), (x + s * 1.1, y1 - 0.3, Z0 + h - 0.1), 0.2)
    for y in (y0 + 0.3, y1 - 0.3):
        k.box("wood", x0, x1, y - 0.16, y + 0.16, Z0 + h - 0.3, Z0 + h)
    T.gable_wall(k, "wood_hi", "x", x1 - 0.4, 0.2, y0, y1, Z0 + h, Z0 + h + 1.6)
    T.gable_wall(k, "wood_hi", "x", x0 + 0.2, 0.2, y0, y1, Z0 + h, Z0 + h + 1.6)
    B.gable_roof(k, "x", x0, x1, y0, y1, Z0 + h + 0.05, Z0 + h + 1.6, "slate", over=0.6, end=0.4)
    D.crates(k, ((24.2, 68.2, 2.2, 2.2, 2.0), (26.7, 68.2, 2.2, 2.2, 2.0), (29.2, 68.2, 2.2, 2.2, 1.3), (24.2, 70.8, 2.2, 2.2, 1.3), (26.7, 70.8, 2.2, 2.2, 1.3)))
    D.crates(k, ((25.4, 68.2, 2.1, 2.1, 1.5),), Z0 + 2.0)
    for i in range(6):
        barrel(k, 31.8 + 1.1 * (i % 3), 68.0 + 1.1 * (i // 3))


# ---------- 材質 ----------
def materials(P, m, o):
    def add(key, color, **kw):
        m[key] = bmat("fo_" + key, color, P, **kw)
    if o["tone"] == 1:                                                 # サイロだけ黄土の煉瓦
        add("silo_b", (0.470, 0.325, 0.190), rough=0.9, spec=0.12, noise=(1.6, 0.06), noise2=(0.4, 0.05, 0.35, 0.65), streak=(1.1, 0.14, True), grime=(0.2, 0.3, 2.4))
        add("silo_hi", (0.560, 0.410, 0.255), rough=0.92, spec=0.12, noise=(2.2, 0.06))
        m["silo"] = T.worn_brick(m["silo_b"], P, 0.06)
        add("silo_band", (0.620, 0.480, 0.320), rough=0.92, spec=0.12, noise=(2.2, 0.06))
    else:
        m["silo_hi"] = m["brick_hi"]
    if o["silo"] == 2 and o["tone"] != 1:
        add("silo_band", (0.590, 0.330, 0.225), rough=0.92, spec=0.12, noise=(2.2, 0.06))
    if o["silo"] == 2:                                                 # 筒に沿った煉瓦の段: 幅 1.3m・高さ 0.55m（約 3px）の焼き色の違い
        w = T.Wear(m["silo"], P)
        u = w.op("SUBTRACT", w.op("MODULO", w.op("SUBTRACT", w.x, SILO_X[0] - 4.75), 9.5), 4.75)
        a = w.op("MULTIPLY", w.op("ARCTAN2", w.op("SUBTRACT", w.y, SILO_Y), u), SILO_R)
        w.mul(w.ramp(w.cell(w.op("ADD", a, 40.0), w.z, 1.3, 0.55, 7.0, 0.5), 0.0, 1.0, 0.78, 1.18))
        w.mul(w.ramp(w.edge(w.z, 1.1), 0.05, 0.16, 0.84, 1.0))
        w.done()
    if o["grain"]:                                                     # 落ち着いた麦の色。2px ほどの粒の塊と、斜面を流れた筋
        add("grain_b", (0.530, 0.368, 0.165), rough=0.95, spec=0.08, noise=(1.6, 0.08), bump=(16, 0.7))
        w = T.Wear(m["grain_b"], P)
        w.mul(w.ramp(w.noise(3.2, 3.2, detail=2, seed=3.0), 0.36, 0.64, 0.80, 1.14))
        w.mul(w.ramp(w.noise(0.6, 0.6, detail=3, seed=9.0), 0.38, 0.62, 0.90, 1.06))
        w.done()
        m["grain"] = m["grain_b"]
    if o["soot"]:
        m["shaft"] = m["stackbrick"].copy()
        w = T.Wear(m["shaft"], P)
        z1 = STACK[2]
        lo, amt = (z1 - 7.0, 0.72) if o["soot"] == 1 else (z1 - 3.0, 0.30)
        f = w.op("ADD", w.z, w.op("MULTIPLY", w.op("SUBTRACT", w.noise(1.3, 0.12, w.op("ADD", w.x, w.y), w.z, 3, 4.0), 0.5), 7.0))
        w.blend((0.062, 0.050, 0.046), w.ramp(f, lo, z1 + 1.0, 0.0, amt))
        w.done()


# ---------- 回した向き（配置 1〜3）で手前に来る裏の面。配置 0 では作らない ----------
def hood(k, side, p, a, w, z, out=1.4, drop=0.35):
    """戸口の上の小さなひさし（石板の色の板・鼻隠し・腕木）"""
    s = 1 if side[0] == "+" else -1

    def at(u, d, h):
        return (u, p + s * d, h) if side[1] == "y" else (p + s * d, u, h)
    k.convex("slate_dk", [at(u, d, h) for u in (a - w / 2, a + w / 2) for d, h in ((0.0, z), (out, z - drop), (out, z - drop + 0.2), (0.0, z + 0.2))], F.QUADS)
    k.wall("frame", side, p, a - w / 2 - 0.05, a + w / 2 + 0.05, out + 0.005, out + 0.15, z - drop - 0.12, z - drop + 0.28)
    for u in (a - w / 2 + 0.25, a + w / 2 - 0.25):
        k.bar("iron", at(u, out - 0.2, z - drop), at(u, 0.05, z - drop - 0.95), 0.15)


def pipes(k, side, p, xs, z1):
    for a in xs:
        k.wall("iron", side, p, a - 0.11, a + 0.11, 0.1, 0.34, Z0, z1)


def back_silos(k):
    r, y = SILO_R, SILO_Y
    for i, x in enumerate(SILO_X):
        k.box("stone", x - 1.05, x + 1.05, y - r - 0.32, y - r + 0.3, Z0 + 0.5, Z0 + 3.1)
        k.box("door", x - 0.8, x + 0.8, y - r - 0.4, y - r + 0.3, Z0 + 0.5, Z0 + 2.8)
        if i % 2 == 0:
            O.ladder(k, x, y, 292, r + 0.05, Z0 + 0.6, Z0 + SILO_H, mt="iron", w=0.75)
        for z in (Z0 + 6.9, Z0 + 10.0):                                # 中を見る小窓（石の枠）
            k.rbox("stone", x, y, 262, r - 0.1, r + 0.13, -0.6, 0.6, z - 0.75, z + 0.75)
            k.rbox("joinery", x, y, 262, r - 0.1, r + 0.18, -0.4, 0.4, z - 0.55, z + 0.55)
    # 運搬の廊下
    z = Z0 + SILO_H + 0.7
    for i in range(12):
        F.window(k, "-y", y - 1.9, 10.4 + 3.05 * i, z + 0.95, 1.5, 1.3, 2, 1, frame="joinery", sill=None)
    F.window(k, "-x", 8.5, y, z + 0.95, 1.7, 1.5, 2, 1, frame="joinery", sill=None)
    # 塔: 裏の面にも同じ窓と、下の戸
    x0, x1, y0, y1, H = TOWER
    a = (x0 + x1) / 2
    tower_face(k, "-y", y0, a)
    F.plank_door(k, "-y", y0 - 0.14, a, Z0 + 0.1, 2.4, 3.0, "joinery", "stone", "glass_hi")
    hood(k, "-y", y0, a, 3.6, Z0 + 4.2)
    D.piers(k, "-x", x0, y0, y1, 1, Z0 + 0.8, Z0 + H - 0.8, w=0.9)
    for z in (3.0, 7.6, 12.6):                                         # サイロの脇に見える細い壁の窓
        D.arch(k, "-x", x0, 14.2, Z0 + z, 1.4, 2.0, 2, 2)


def back_intake(k):
    x0, x1, y0, y1, h = INTAKE
    k.wall("stone", "-y", y0, x0 - 0.1, x1 + 0.1, 0.0, 0.14, Z0, Z0 + 0.8)
    k.wall("brick_hi", "-y", y0, x0, x1, 0.0, 0.18, Z0 + h - 0.6, Z0 + h - 0.15)
    D.piers(k, "-y", y0, x0, x1, 4, Z0 + 0.8, Z0 + h - 0.6)
    w = (x1 - x0) / 4
    for i in (0, 2, 3):
        D.arch(k, "-y", y0, x0 + w * (i + 0.5), Z0 + 1.7, 2.3, 2.0)
    F.plank_door(k, "-y", y0 - 0.1, x0 + 1.5 * w, Z0 + 0.1, 3.2, 3.3, "joinery", "stone", "glass_hi")
    hood(k, "-y", y0, x0 + 1.5 * w, 4.4, Z0 + 4.7)
    # 開いた端（-x）: 妻の板・柱・梁
    T.gable_wall(k, "wood_hi", "x", x0 + 0.25, 0.25, y0, y1, Z0 + h, Z0 + h + 3.4)
    k.box("wood", x0 + 0.3, x0 + 0.7, y0, y1, Z0 + h - 0.35, Z0 + h + 0.05)
    k.box("wood", x0 + 0.26, x0 + 0.74, y0 + 3.76, y0 + 4.24, Z0, Z0 + h)


def back_hall(k, o, layout):
    x0, x1, y0, y1, h, rise = HALL
    n, w = 11, (x1 - x0) / 11
    doors = (2, 5, 8)
    D.rows(k, "-y", y0, x0, x1, n, (1.7, 5.7), 2.1, 2.0, skip={(0, i) for i in doors}, top=Z0 + h - 0.8)
    for i in doors:
        a = x0 + w * (i + 0.5)
        F.plank_door(k, "-y", y0 - 0.14, a, Z0 + 0.1, 2.5, 3.0, "joinery", "stone", "glass_hi")
        hood(k, "-y", y0, a, 3.6, Z0 + 4.3)
    pipes(k, "-y", y0 - 0.2, (x0 + 0.35, x0 + 4 * w, x0 + 7 * w, x1 - 0.35), Z0 + h - 0.3)
    D.rows(k, "-x", x0, y0, y1, 4, (1.7, 5.7), 2.3, 2.0, top=Z0 + h - 0.8)
    ym = (y0 + y1) / 2
    for mt, r, d in (("brick_hi", 1.75, 0.09), ("sash_w", 1.45, 0.12), ("glass_hi", 1.25, 0.14)):
        disc(k, mt, "-x", x0, ym, Z0 + h + 1.95, r, d)
    k.wall("sash_w", "-x", x0, ym - 0.07, ym + 0.07, 0.0, 0.18, Z0 + h + 0.7, Z0 + h + 3.2)
    k.wall("sash_w", "-x", x0, ym - 1.25, ym + 1.25, 0.0, 0.18, Z0 + h + 1.88, Z0 + h + 2.02)
    zr = Z0 + h + rise
    louvres(k, "-y", ym - 1.7, zr)
    T.gable_wall(k, "joinery", "x", 33.0, 0.3, ym - 1.7, ym + 1.7, zr + 1.29, zr + 2.4)
    if layout >= 2:                                                    # 軒の上にのぞく看板の背: 屋根と同じ色で覆う（木の色だと、線が浮いて見える）
        a0, a1 = (45.6, 51.0) if o["sign"] == 2 else (45.75, 56.25)
        k.box("slate_dk", a0 - 0.05, a1 + 0.05, y1 + 3.68, y1 + 4.05, Z0 + 5.1, Z0 + 8.33)


def back_boiler(k):
    x0, x1, y0, y1, h = BOILER
    D.rows(k, "-x", x0, y0, y1, 3, (1.5,), 2.3, 2.6, skip={(0, 1)}, top=Z0 + h - 0.8)
    D.rows(k, "-y", y0, x0, x1, 2, (1.5,), 2.3, 2.6, skip={(0, 1)}, top=Z0 + h - 0.8)
    F.plank_door(k, "-y", y0 - 0.14, 19.0, Z0 + 0.1, 2.3, 3.0, "joinery", "stone", "glass_hi")
    hood(k, "-y", y0, 19.0, 3.4, Z0 + 4.4)
    x, y, _ = STACK
    k.wall("stone", "-x", x - 2.3, y - 0.85, y + 0.85, 0.0, 0.12, Z0, Z0 + 2.2)      # 煙突の掃除口
    k.wall("iron", "-x", x - 2.3, y - 0.6, y + 0.6, 0.0, 0.18, Z0 + 0.3, Z0 + 1.9)


def back_office(k):
    x0, x1, y0, y1, h = OFFICE
    D.rows(k, "-x", x0, y0, y1, 4, (1.3, 4.3), 1.45, 1.5, pier=False, ny=2)
    D.rows(k, "-y", y0, x0, x1, 5, (1.3, 4.3), 1.45, 1.5, skip={(0, 3)}, pier=False, ny=2)
    a = x0 + (x1 - x0) * 0.7
    F.plank_door(k, "-y", y0 - 0.12, a, Z0 + 0.2, 1.5, 2.3, "joinery", "stone", "glass_hi")
    k.box("stone", a - 1.1, a + 1.1, y0 - 1.2, y0 - 0.1, Z0, Z0 + 0.2)
    hood(k, "-y", y0, a, 2.6, Z0 + 3.3, 1.1)
    pipes(k, "-y", y0, (x0 + 0.3,), Z0 + h - 0.3)
    pipes(k, "-x", x0, (y0 + 0.3, y1 - 0.3), Z0 + h - 0.3)


def back_yard(k, P, m):
    """奥の建物の裏の通路（配置 0 では建物に隠れる所だけに置く）"""
    for i, (x, rx) in enumerate(((14.0, 6.0), (31.0, 8.0), (62.0, 7.0))):
        O.patch(k, "grass", x, 2.2, rx, 1.3, 20 + i, z=0.026 + 0.003 * i, S=S)
    F.hedge(P, m, 20.0, 29.0, 2.0, 3.1, 1.0, 41)
    F.hedge(P, m, 64.0, 72.0, 2.0, 3.1, 1.0, 42)
    D.crates(k, ((40.6, 4.2, 2.2, 2.0, 1.9), (43.0, 4.4, 1.9, 1.9, 1.3), (57.0, 3.8, 2.0, 2.0, 1.6)))
    for x, y in ((37.4, 4.0), (38.5, 4.2), (37.9, 5.1), (53.6, 4.2), (54.6, 3.6)):
        barrel(k, x, y)
    D.sacks(k, 24.0, 4.4, 3, 2, 3, seed=9)
