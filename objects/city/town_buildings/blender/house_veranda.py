"""ベランダの大きな家（pak256_house_veranda。1900〜1949 年に建つ）の Blender モデル。MIT License。#1475。

変種は summer・winter と、向きの番号を付けた summer_<n>・winter_<n>（n = 0〜7。回し方は turns.py）。敷地は site_house_prewar.py。
- やや大きな戸建て（house_wide）の仲間: 幅 12m、2 階建て、棟 約 8.8m。薄い灰緑の壁に暗い橙の瓦。
- 違い: 棟が x の向きの主屋の左に、妻を表へ向けた張り出し。その脇に、2 階の床が広いベランダになる 2 層の縁側（白い柱と手すり）。煙突は棟の右の端。
- 番号 4〜7 は、入り隅が角の土地を向く L 字。入り隅を 2 層のベランダが埋めて、段が 2 本の道にある。
"""
import turns
from common import box
from parts import wbox
from parts_facade import back_door, garden_tree
from parts_house import gable_vent
from parts_house_prewar import (F1, F2, H, Rooms, chimney, door_on_deck, drain, gable_wall, materials, post, rail, shrubs, walls)
from parts_roof_planes import gable, gable_l, root, snow_of, winter, winter_touch

CELL = 256
ORIGIN_Y = 192
VARIANTS = turns.variants(("summer", "winter"))

X0, X1, Y0, Y1 = -6.0, 6.0, -4.6, 1.8     # 主屋
YM, HALF, EAVE, K = (Y0 + Y1) / 2, (Y1 - Y0) / 2, 0.45, 0.88
WX0, WX1, WY = -5.4, -1.0, 4.4            # 妻を表へ向けた張り出し
WM, WHALF = (WX0 + WX1) / 2, (WX1 - WX0) / 2
VD, ZF, ZS = 1.9, 0.42, 3.05              # ベランダの奥行き・1 階の床・2 階の床
DX = 0.35                                 # 玄関
TREE = (-8.8, -8.8, 4.0, 1.6, 31)         # 庭の木（番号 1〜7。番号 0 は敷地の側）

# 角の形（番号 4 の向き）: 外の壁・入り隅の壁・翼の端（x と y で同じ）・ベランダの一辺
CO, CI, CF, CV = -6.6, 0.0, 6.0, 3.7
CHALF = (CI - CO) / 2
CDX = 1.5
CPLAN = [(CO, CO), (CF, CO), (CF, CI), (CI, CI), (CI, CF), (CO, CF)]


def build(variant):
    season, n = turns.split(variant)
    P = root("house_veranda")
    m = materials(P, (0.54, 0.60, 0.46), (0.335, 0.138, 0.044), (0.115, 0.046, 0.017), (0.20, 0.10, 0.05))
    if season == "winter":
        winter(P)
    (corner if turns.is_corner(n) else straight)(P, m, n)
    if n:
        garden_tree(P, *TREE)
    if season == "winter":
        winter_touch(P)
    return turns.turn(P, n)


def floors(P, m, x0, x1, y0, y1):
    """1 階の床と、2 階の床（木の床に白い縁）"""
    box("deckbase", x0 + 0.02, x1 - 0.05, y0 + 0.02, y1 - 0.05, 0.0, ZF - 0.12, m["stone"], parent=P)
    box("deck", x0 + 0.01, x1, y0 + 0.01, y1, ZF - 0.12, ZF, m["wood"], parent=P)
    box("vslab", x0 + 0.01, x1, y0 + 0.01, y1, ZS - 0.26, ZS - 0.03, m["trim"], parent=P)
    box("vfloor", x0 + 0.02, x1 - 0.12, y0 + 0.02, y1 - 0.12, ZS - 0.04, ZS, m["wood"], parent=P)
    if snow_of(P):
        box("snowFloor", x0 + 0.35, x1 - 0.2, y0 + 0.55, y1 - 0.2, ZS - 0.01, ZS + 0.12, snow_of(P), parent=P)


def straight(P, m, n):
    """番号 0〜3 の形（正面 +y）"""
    walls(P, m, [(X0, Y0), (X1, Y0), (X1, Y1), (WX1, Y1), (WX1, WY), (WX0, WY), (WX0, Y1), (X0, Y1)])
    gable_wall(P, m, "x", YM, HALF, X0, X1, H, K)
    gable_wall(P, m, "y", WM, WHALF, YM + 1.0, WY, H, K)
    zr = gable("roof", "x", YM, HALF, X0, X1, H, K, 0.45, 0.45, EAVE, m["tile"], m["butt"], m["fas"], P)
    gable("wing", "y", WM, WHALF, YM + 0.6, WY, H, K, 0.0, 0.45, 0.4, m["tile"], m["butt"], m["fas"], P)
    chimney(P, m, 4.3, YM - 0.5, H + 1.0, zr + 1.15, 1.5, 0.9, pots=2)
    ze = H - EAVE * K
    for a in (X0 + 0.25, X1 - 0.25):
        drain(P, m, "-y", Y0, a, ze, EAVE)
    drain(P, m, "+y", Y1, X1 - 0.25, ze, EAVE)

    # 2 層のベランダ
    floors(P, m, WX1, X1, Y1, Y1 + VD)
    y = Y1 + VD - 0.14
    xs = (WX1 + 0.18, DX + 1.25, 3.85, X1 - 0.16)
    for x in xs:
        post(P, m, x, y, ZF, ZS - 0.25)
        box("newel", x - 0.1, x + 0.1, y - 0.1, y + 0.1, ZS - 0.03, ZS + 1.05, m["trim"], parent=P)
    rail(P, m, (WX1 + 0.05, y), (X1 - 0.1, y), ZS, 0.95)
    rail(P, m, (X1 - 0.16, Y1 + 0.02), (X1 - 0.16, y - 0.1), ZS, 0.95)
    door_on_deck(P, m, "+y", Y1, DX, ZF, 1.1)
    wbox(P, "+y", Y1, DX - 1.05, DX + 1.05, VD, VD + 0.42, 0.0, 0.22, m["stone"], name="step")

    pale = dict(m, g_lo=m["g_hi"])            # ベランダの奥の窓は明るいガラスだけ（日陰で黒い穴に見えないように）
    r, v = Rooms(P, m), Rooms(P, pale, seed=5)
    for a in (2.6, 4.9):
        v("+y", Y1, a, 0.62, 1.4, 2.0, stain=False)
    for a, lit in ((0.4, None), (2.6, "warm"), (4.8, None)):
        v("+y", Y1, a, ZS + 0.12, 1.3, 2.05, lit, stain=False)
    for z, lit in ((F1, "warm"), (F2, None)):
        for a in (WM - 1.05, WM + 1.05):
            r("+y", WY, a, z, 1.2, 1.6, lit if a < WM else None)
    gable_vent(P, "+y", WY, WM, H + 0.6, m["trim"], m["dark"])
    for fl, z in enumerate((F1, F2)):
        for i, a in enumerate((YM - 1.7, YM + 1.7)):
            r("+x", X1, a, z, 1.3, 1.5, {(0, 0): "warm_dim", (1, 1): "warm"}.get((fl, i)))
            r("-x", X0, a, z, 1.3, 1.5, {(0, 1): "warm", (1, 0): "warm_dim"}.get((fl, i)))
        for i, a in enumerate((-4.4, -1.5, 1.5, 4.4)):
            if fl or i != 1:
                r("-y", Y0, a, z, 1.3, 1.5, {(0, 3): "warm", (1, 0): "warm", (1, 2): "warm_dim"}.get((fl, i)))
    r("-x", WX0, 3.1, F1, 1.2, 1.5)
    back_door(P, "-y", Y0, -1.5, m, m["door"], canopy=m["trim"])
    for side, p in (("+x", X1), ("-x", X0)):
        gable_vent(P, side, p, YM, H + 0.95, m["trim"], m["dark"])
    r.finish((("+y", WY, WM, 2.7, 3.6, 0.5), ("+x", X1, YM, 2.6, 3.7, 0.5), ("-x", X0, YM, 2.6, 3.7, 0.5), ("-y", Y0, 3.0, 2.6, 3.6, 0.4)))
    shrubs(P, m, [(x, WY + 0.6) for x in (-4.8, -3.7, -2.7, -1.6)] + [(x, Y1 + VD + 0.6) for x in (2.3, 3.4, 4.6, 5.6)]
           + [(X1 + 0.6, y) for y in (-4.0, -2.9, -0.4, 0.7)] + [(X0 - 0.6, y) for y in (-3.6, -2.4, 0.2)] + [(x, Y0 - 0.6) for x in (-5.0, -3.8, 1.0, 2.2, 4.0, 5.1)])


def corner(P, m, n):
    """番号 4 の向き（+y と +x が道）で作る"""
    walls(P, m, CPLAN)
    c, zr = gable_l(P, CO, CI, CF, H, K, EAVE, 0.45, m["tile"], m["butt"], m["fas"], m["wall"])
    chimney(P, m, c - 0.3, c - 0.9, H + 1.0, zr + 1.1, 1.5, 0.9, pots=2)
    e = CI + CV
    floors(P, m, CI, e, CI, e)
    q = e - 0.14
    for x, y in ((q, q), (CI + 0.16, q), (q, CI + 0.16)):
        post(P, m, x, y, ZF, ZS - 0.25)
        box("newel", x - 0.1, x + 0.1, y - 0.1, y + 0.1, ZS - 0.03, ZS + 1.05, m["trim"], parent=P)
    rail(P, m, (CI + 0.05, q), (q - 0.1, q), ZS, 0.95)
    rail(P, m, (q, CI + 0.05), (q, q - 0.1), ZS, 0.95)
    door_on_deck(P, m, "+y", CI, CDX, ZF, 1.1)
    for side in ("+y", "+x"):                 # 2 本の道への段
        wbox(P, side, e, CDX - 1.05, CDX + 1.05, 0.0, 0.42, 0.0, 0.22, m["stone"], name="step")

    pale = dict(m, g_lo=m["g_hi"])
    r, v = Rooms(P, m), Rooms(P, pale, seed=5)
    v("+x", CI, 1.8, 0.62, 1.4, 2.0, stain=False)
    v("+y", CI, 1.8, ZS + 0.12, 1.4, 2.05, "warm", stain=False)
    v("+x", CI, 1.8, ZS + 0.12, 1.4, 2.05, stain=False)
    for side in ("+y", "+x"):
        r(side, CI, 4.85, F1, 1.2, 1.5)
        r(side, CI, 4.85, F2, 1.2, 1.5)
        for fl, z in enumerate((F1, F2)):     # 翼の妻（道の側）
            for i, a in enumerate((c - 1.65, c + 1.65)):
                r(side, CF, a, z, 1.3, 1.6, {("+y", 0, 0): "warm", ("+x", 0, 1): "warm", ("+x", 1, 0): "warm_dim"}.get((side, fl, i)))
        gable_vent(P, side, CF, c, H + 0.95, m["trim"], m["dark"])
    for side, lit in (("-y", {(0, 0): "warm", (1, 2): "warm", (1, 0): "warm_dim"}), ("-x", {(1, 0): "warm", (0, 2): "warm", (1, 3): "warm_dim"})):
        for fl, z in enumerate((F1, F2)):
            for i, a in enumerate((-5.0, -1.8, 1.4, 4.5)):
                if fl or i != 1:
                    r(side, CO, a, z, 1.3, 1.5, lit.get((fl, i)))
        back_door(P, side, CO, -1.8, m, m["door"], canopy=m["trim"])
        drain(P, m, side, CO, CF - 0.25, H - EAVE * K, EAVE)
    r.finish((("+y", CF, c, 2.7, 3.7, 0.5), ("+x", CF, c, 2.6, 3.6, 0.5), ("-y", CO, 0.0, 2.6, 3.6, 0.4), ("-x", CO, 2.9, 2.7, 3.8, 0.4)))
    shrubs(P, m, [(x, CF + 0.6) for x in (-5.8, -4.6, -2.2, -1.0)] + [(CF + 0.6, y) for y in (-5.8, -4.6, -2.2, -1.0)] + [(4.9, 0.65), (0.65, 4.9)]
           + [(x, CO - 0.6) for x in (-5.6, -4.4, 0.8, 2.0, 4.6)] + [(CO - 0.6, y) for y in (-5.6, -4.4, 0.8, 2.0, 4.6)])
