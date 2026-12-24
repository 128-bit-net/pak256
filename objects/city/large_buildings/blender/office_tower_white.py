"""高層の事務所（`pak256_office_tower_white`。#1052 の案 A。1970 年〜）の Blender モデル。MIT License。

2 階建ての低層部（屋上は庭）の上に、白い縦の柱の 9 階の塔。正面（+y）は深い庇と池の広場、右（+x）は脇の入口、左（−x）は店先、裏（−y）は庇のある通用の入口。
敷地の真ん中（どの向きでも、どれかの升の奥の角）の上の屋上は 43m まで。512 のセルに入る上限（(320 − 64)px ÷ 5.94px/m）。
夜は、1 階のロビーと店先と、階ごとにまばらな窓。変種は「<配置>_<季節>」（parts_large の先頭の説明）。
"""
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import parts_large as B  # noqa: E402
from parts_large import H, S, Z0  # noqa: E402

VARIANTS, CELL, ORIGIN_Y, TILES = B.VARIANTS, B.FRAME, B.ORIGIN_Y, B.TILES
LOW = (4.0, 48.8, 4.0, 33.0)        # 低層部
TOWER = (8.0, 33.2, 6.6, 29.8)      # 塔
DOORS = {"+y": (2, 3, 4), "+x": (2, 3), "-y": (3, 4), "-x": (4,)}   # 1 階の、入口にする柱間（面ごと。10 間と 6 間）
ZF, ZP = 0.5, 8.0                   # 1 階の床と、低層部の屋上
Z1, FH, FLOORS = 9.4, 3.5, 9        # 塔の窓の始まり・階高・階の数
ZT = Z1 + FLOORS * FH
ZR = ZT + 1.9                       # 塔の屋上


def night(nb, seed):
    """塔の 1 つの面で夜に点く窓 {(階, 柱間): 灯りの名前}。階の 6 割ほどに、続いた 2〜4 間を 1 か所（全部の窓の 2 割弱）"""
    rnd = random.Random(seed)
    out = {}
    for fl in range(FLOORS):
        if rnd.random() < 0.6:
            n = rnd.choice((2, 3, 3, 4))
            i = rnd.randrange(nb - n + 1)
            out.update({(fl, j): rnd.choice(("warm_dim", "warm")) if 0 < j < nb - 1 else "warm_dim" for j in range(i, i + n)})
    return out


def build(variant):
    k = B.start("office_tower", variant)
    k.add("pc", (0.62, 0.605, 0.555), rough=0.75, spec=0.2, noise=(1.8, 0.03), streak=(0.9, 0.08, True), grime=(0.12, 0.3, 2.5))
    k.add("brz", (0.105, 0.088, 0.070), rough=0.45, spec=0.35, noise=(1.8, 0.05))
    k.add("gran", (0.27, 0.235, 0.215), rough=0.7, spec=0.25, noise=(4, 0.06))
    B.ground(k)
    podium(k)
    tower(k)
    plaza(k)
    k.flush()
    return k.P


def podium(k):
    B.core(k, "dark", LOW, 0, ZP - 1.6, 1.6)
    h = ZP - 2.4
    faces = B.rect_faces(k, LOW)
    for i, (s, f) in enumerate(faces.items()):
        nb = 10 if s[1] == "y" else 6
        B.grid(k, f, ZF, 1, h, nb, (0.9, 0.1, "pc"), (0.35, 0.0, "gran"), T=1.4, seed=10 + i, shade=0, pal=(1, 2, 3, 3), mull=(0.3, -1.2, "brz"),
               light={(0, j): "warm_dim" for j in range(nb) if j not in DOORS[s]}, doors=DOORS[s])
        for j in DOORS[s]:                                # 入口: 柱の間のガラスの戸と、道の高さまでの段
            a, w = (j + 0.5) * f.L / nb, f.L / nb - 1.1
            f.box("stone_s", a - w / 2 - 0.1, a + w / 2 + 0.1, -1.45, 0.3, 0, ZF)
            B.glass_doors(k, f, a, w, ZF, 3.2, -1.0, 3, "alu")
        f.box("brz", 1.6, f.L - 1.6, -1.45, -1.1, 3.9, 4.5)
        f.box("pc", 0, f.L, -1.6, 0.6, ZP - 2.0, ZP)
    B.roof(k, LOW, ZP + 0.06, 0.8, "pc", t=0.82, out=0.66)
    # 入口: 正面は深い庇（柱つき）、裏・右・左は壁から出た庇
    k.box("pc", 12.0, 29.0, 33.4, 39.4, 5.0, 5.8)
    k.box("brz", 11.9, 29.1, 33.4, 39.5, 5.25, 5.55)
    k.cap(12.0, 29.0, 33.7, 39.4, 5.8)
    for x in (13.4, 20.5, 27.6):
        k.box("pc", x - 0.5, x + 0.5, 37.6, 38.6, 0, 5.0)
    for s, a, w in (("-y", 17.92, 8.0), ("+x", 14.5, 8.8), ("-x", 21.75, 3.8)):
        f = faces[s]
        f.box("pc", a - w / 2 - 0.9, a + w / 2 + 0.9, -0.5, 2.6, 4.5, 5.1)
        f.box("brz", a - w / 2 - 1.0, a + w / 2 + 1.0, -0.5, 2.7, 4.68, 4.92)
        f.cap(a - w / 2 - 0.9, a + w / 2 + 0.9, 0.7, 2.6, 5.1)
    bw = faces["-x"].L / 6                                # 左の面の店先（3 間）
    B.shops(k, faces["-x"], ZF, h, 3, (0.94, 0.12, "pc"), 31, bw, 4 * bw, (("teal", "orange"), 1.1, 4.4))
    # 屋上の庭
    B.lawn(k, 36.2, 46.6, 7.0, 16.0, ZP)
    B.lawn(k, 36.2, 46.6, 19.0, 30.4, ZP)
    for i, (x, y) in enumerate(((38.4, 9.5), (43.8, 10.4), (40.6, 13.6), (38.6, 21.8), (44.0, 23.0), (39.2, 27.6), (43.6, 28.0))):
        B.bush(k, x, y, ZP + 0.3, 1.45, 2.1, i)


def tower(k):
    B.core(k, "g0", TOWER, ZP, ZT, 0.5)
    B.core(k, "dark", TOWER, ZP - 0.2, Z1, 1.4)
    for i, (s, f) in enumerate(B.rect_faces(k, TOWER).items()):
        nb = 10 if s[1] == "y" else 9
        B.grid(k, f, Z1, FLOORS, FH, nb, (0.8, 0.35, "pc"), (1.25, -0.22, "brz"), T=0.4, seed=20 + i, shade=0.16, end=1.3, pal=(0, 1, 1, 2),
               head=(2.6, "pc"), light=night(nb, 40 + i))
        f.box("pc", 0, f.L, -0.7, 0.55, Z1 - 0.6, Z1 + 0.1)
        for a in H.spread(0, f.L, nb):                    # 一番上の機械の階のよろい戸
            f.box("brz", a - 0.8, a + 0.8, 0.35, 0.48, ZT + 0.5, ZT + 1.9)
    B.roof(k, TOWER, ZR, 0.8, "pc", t=0.75, out=0.55)
    room = (11.5, 22.0, 10.0, 18.5)                       # 機械室
    B.penthouse(k, room, ZR, 3.4, "mech", "pc", False)
    for s in H.SIDES:
        p, a0, a1 = H.face(room, s)
        for a in H.spread(a0 + 0.4, a1 - 0.4, 4 if s[1] == "y" else 3):
            k.wall("dark", s, p, a - 0.85, a + 0.85, -0.05, 0.06, ZR + 0.9, ZR + 2.7)
    for y in (10.4, 15.4):
        B.cooling(k, 29.0, y, ZR, 1.9, 2.4)
    H.hvac(k, 12.0, 20.0, 22.6, 26.0, ZR, ZR + 1.8, 4)
    k.cap(12.0, 20.0, 22.6, 26.0, ZR + 1.8, 0.12)


def plaza(k):
    B.walkway(k, 11.0, 30.0, 33.0, S - 0.03, "path", 0.05)
    B.walkway(k, 30.0, 48.8, 33.0, 36.4)
    B.walkway(k, 48.7, S - 0.03, 13.6, 23.4, "path", 0.05)
    B.walkway(k, 17.2, 26.6, 0.03, 4.1, "path", 0.05)
    k.box("path", 0.03, 4.1, 8.4, 31.0, 0, Z0 + 0.05)
    x, y = 39.6, 42.8                                     # 池と抽象の彫刻
    k.rod("kerb", x, y, 0, Z0 + 0.6, 6.0, n=48)
    k.rod("water", x, y, 0, Z0 + 0.68, 5.4, n=48)
    k.rod("gran", x, y, 0, Z0 + 1.3, 1.6, n=24)
    for dx, h in ((-0.7, 5.2), (0.15, 7.0), (0.95, 4.4)):
        k.box("orange", x + dx - 0.35, x + dx + 0.35, y - 0.5, y + 0.5, Z0 + 1.2, Z0 + h)
        k.cap(x + dx - 0.35, x + dx + 0.35, y - 0.5, y + 0.5, Z0 + h, 0.12, 0.02)
    B.planter(k, 1.4, 9.6, 42.0, 51.2, h=0.5, hh=0.8, seed=5)
    for i, (x, y) in enumerate(((3.6, 44.4), (7.4, 45.0), (4.0, 48.8), (7.6, 49.2))):
        B.tree(k, x, y, 6.6 + 0.4 * (i % 3), 2.1, 20 + i, Z0 + 0.4)
    B.streetside(k, {"+y": ((), (34.0,)), "+x": ((), (33.4, 40.8)), "-y": (((3.6, 15.4), (31.6, 42.0)), (29.0,)), "-x": ((), (36.6,))}, 190)
    B.street_trees(k, ((33.0, 50.4), (47.0, 50.4), (50.4, 44.4), (50.4, 37.6), (50.4, 29.0), (50.4, 7.0), (45.0, 2.2), (2.2, 5.0), (2.2, 34.0)), 40)
