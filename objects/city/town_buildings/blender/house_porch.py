"""玄関ポーチの家（pak256_house_porch。1900〜1949 年に建つ）の Blender モデル。MIT License。#1475。

変種は summer・winter と、向きの番号を付けた summer_<n>・winter_<n>（n = 0〜7。回し方は turns.py）。敷地は site_house_prewar.py。
- 小さな戸建て（house_small）の仲間: 壁 9m × 7m の 2 階建て、棟 8.6m。青灰の壁に焦げ茶の瓦。
- 違い: 表の幅いっぱいのポーチ（低い瓦屋根・白い柱と手すり・戸の上の小さな切妻）、表の屋根の屋根窓 1 つ、+x の妻の外に付くれんがの煙突。
- 番号 4〜7 は、入り隅が角の土地を向く L 字。ポーチが入り隅の 2 面に回り込み、戸と段が 2 本の道にある。屋根窓は付けない（裏の屋根に付けると、番号 4 で棟の上に先だけが出る）。番号 2・3 も、表の屋根が裏に回るので同じ理由で付けない。
"""
import turns
from common import box
from parts import wbox
from parts_facade import back_door, garden_tree
from parts_house import gable_vent
from parts_house_prewar import (F1, H, Rooms, chimney, deck, door_on_deck, dormer, drain, front_gable, gable_wall, lean_roof,
                                materials, post, rail, shrubs, spot, walls)
from parts_roof_planes import beam, gable, gable_l, root, tiled, winter, winter_touch

CELL = 256
ORIGIN_Y = 192
VARIANTS = turns.variants(("summer", "winter"))

X0, X1, Y0, Y1 = -4.5, 4.5, -4.2, 2.8     # 壁
YM, HALF, EAVE = (Y0 + Y1) / 2, (Y1 - Y0) / 2, 0.5
K = 2.6 / HALF
DX, PD = -2.95, 1.5                       # 玄関の中心・ポーチの奥行き
PHI, PLO, ZF = 3.5, 2.92, 0.42            # ポーチの屋根（壁の所・柱の所）と床
Z2 = 4.0                                  # 2 階の窓の下端（ポーチの屋根の上）
TREE = (-8.6, -8.6, 3.9, 1.5, 22)         # 庭の木（番号 1〜7。番号 0 は敷地の側）

# 角の形（番号 4 の向き）: 外の壁・入り隅の壁・翼の端（x と y で同じ）
CO, CI, CF = -6.2, -0.4, 4.4
CHALF = (CI - CO) / 2
CK = 2.6 / CHALF
CDX = 3.1                                 # 入り隅の 2 面の戸
CPLAN = [(CO, CO), (CF, CO), (CF, CI), (CI, CI), (CI, CF), (CO, CF)]


def build(variant):
    season, n = turns.split(variant)
    P = root("house_porch")
    m = materials(P, (0.50, 0.56, 0.575), (0.125, 0.082, 0.058), (0.045, 0.028, 0.02), (0.34, 0.075, 0.045))
    if season == "winter":
        winter(P)
    (corner if turns.is_corner(n) else straight)(P, m, n)
    if n:
        garden_tree(P, *TREE)
    if season == "winter":
        winter_touch(P)
    return turns.turn(P, n)


def outer_chimney(P, m, x, y, zr):
    """妻の外の煙突: 下は広く、2 階から上は細い"""
    box("chimfoot", x - 0.05, x + 0.72, y - 0.85, y + 0.85, 0.0, 3.0, m["brick"], parent=P)
    box("chimsh", x - 0.05, x + 0.76, y - 0.89, y + 0.89, 2.95, 3.12, m["stone"], parent=P)
    chimney(P, m, x + 0.31, y, 3.0, zr + 1.0, w=0.72, d=1.0)


def entry(P, m, side, p, a):
    """ポーチの戸の前: 戸・段・屋根の上の小さな切妻"""
    door_on_deck(P, m, side, p, a, ZF)
    wbox(P, side, p, a - 1.0, a + 1.0, PD + 0.0, PD + 0.42, 0.0, 0.22, m["stone"], name="step")
    front_gable(P, m, side, p, a, 1.15, PD + 0.22, PLO - 0.02, 0.62)


def beams(P, m, side, p, a0, a1):
    """柱の上の横木"""
    wbox(P, side, p, a0, a1, PD - 0.26, PD - 0.02, PLO - 0.28, PLO - 0.09, m["trim"], name="porchbeam")


def straight(P, m, n):
    """番号 0〜3 の形（正面 +y）"""
    walls(P, m, [(X0, Y0), (X1, Y0), (X1, Y1), (X0, Y1)])
    gable_wall(P, m, "x", YM, HALF, X0, X1, H, K)
    zr = gable("roof", "x", YM, HALF, X0, X1, H, K, 0.45, 0.45, EAVE, m["tile"], m["butt"], m["fas"], P)
    if "+y" in turns.seen(n):
        dormer(P, m, 0.9, Y1, H, K, w=0.95, up=1.15, back=0.7)
    outer_chimney(P, m, X1, YM - 0.3, zr)
    ze = H - EAVE * K
    drain(P, m, "-y", Y0, X0 + 0.25, ze, EAVE)
    drain(P, m, "-y", Y0, X1 - 0.25, ze, EAVE)

    # ポーチ
    deck(P, m, "+y", Y1, X0, X1, PD)
    lean_roof(P, m, "+y", Y1, X0, X1, PD, PHI, PLO)
    beams(P, m, "+y", Y1, X0 + 0.1, X1 - 0.1)
    y = Y1 + PD - 0.14
    xs = (X0 + 0.2, DX + 1.2, 1.3, X1 - 0.2)
    for x in xs:
        post(P, m, x, y, ZF, PLO - 0.25)
    for a, b in ((xs[1], xs[2]), (xs[2], xs[3])):
        rail(P, m, (a + 0.1, y), (b - 0.1, y), ZF)
    for x in (xs[0], xs[3]):
        rail(P, m, (x, Y1 + 0.02), (x, y - 0.1), ZF)
    entry(P, m, "+y", Y1, DX)

    r = Rooms(P, m)
    for a in (0.15, 2.95):
        r("+y", Y1, a, F1, stain=False)
    for i, a in enumerate((-2.95, 0.0, 2.95)):
        r("+y", Y1, a, Z2, h=1.35, lit="warm" if i == 0 else None)
    for fl, z in enumerate((F1, Z2)):
        for i, a in enumerate((YM - 2.2, YM + 1.95)):
            r("+x", X1, a, z, 1.1, 1.4, ("warm", None, None, "warm_dim")[2 * fl + i])
        for i, a in enumerate((YM - 1.8, YM + 1.8)):
            r("-x", X0, a, z, 1.2, 1.4, (None, "warm_dim", "warm", None)[2 * fl + i])
        for i, a in enumerate((-2.9, 0.0, 2.9)):
            if fl or i != 1:
                r("-y", Y0, a, z, 1.2, 1.4, {(0, 0): "warm_dim", (1, 2): "warm"}.get((fl, i)))
    back_door(P, "-y", Y0, 0.0, m, m["door"], canopy=m["trim"])
    gable_vent(P, "-x", X0, YM, H + 0.7, m["trim"], m["dark"])
    r.finish((("+x", X1, YM + 2.9, 2.6, 3.6, 0.35), ("-x", X0, YM, 2.8, 3.9, 0.5), ("-y", Y0, -1.5, 2.6, 3.6, 0.4)))
    shrubs(P, m, [(x, Y1 + PD + 0.6) for x in (-0.6, 0.5, 2.2, 3.4)] + [(X1 + 0.6, y) for y in (-3.6, -2.5, 1.0, 2.1)]
           + [(X0 - 0.6, y) for y in (-3.0, -1.8, 0.8)] + [(x, Y0 - 0.6) for x in (-3.6, -2.4, 2.3, 3.5)])


def corner(P, m, n):
    """番号 4 の向き（+y と +x が道）で作る"""
    walls(P, m, CPLAN)
    c, zr = gable_l(P, CO, CI, CF, H, CK, EAVE, 0.45, m["tile"], m["butt"], m["fas"], m["wall"])
    chimney(P, m, c - 0.2, c - 1.0, H + 1.0, zr + 1.1, 1.0, 1.0)

    # 入り隅の 2 面を回るポーチ。屋根は谷で合わせる
    d, k = PD + 0.25, (PHI - PLO) / PD
    ze = PHI - d * k
    for side in ("+y", "+x"):
        def pt(a, q, z, side=side):
            return spot(side, CI, a, q, z)
        e1 = CF + 0.25
        tiled("lean" + side[1], [pt(CI + d, d, ze), pt(e1, d, ze), pt(e1, 0.0, PHI), pt(CI, 0.0, PHI)], m["tile"], m["butt"], P)
        beam("lean_gut", pt(CI + d + 0.08, d + 0.08, ze - 0.08), pt(e1, d + 0.08, ze - 0.08), 0.18, 0.2, m["fas"], P)
        beam("lean_verge", pt(e1 + 0.03, d + 0.02, ze - 0.02), pt(e1 + 0.03, 0.0, PHI), 0.12, 0.3, m["fas"], P)
        deck(P, m, side, CI, CI + (PD - 0.02 if side == "+x" else 0.0), CF, PD)
        beams(P, m, side, CI, CI + PD - 0.26, CF - 0.1)
        entry(P, m, side, CI, CDX)
        post(P, m, *pt(CF - 0.2, PD - 0.14, 0)[:2], ZF, PLO - 0.25)
        post(P, m, *pt(CDX - 1.2, PD - 0.14, 0)[:2], ZF, PLO - 0.25)
    beam("lean_valley", (CI + d, CI + d, ze), (CI, CI, PHI), 0.3, 0.10, m["butt"], P, 0.13)

    r = Rooms(P, m)
    for side, lits in (("+y", ("warm", None)), ("+x", (None, "warm"))):
        for a, lit in zip((0.95, 3.1), lits):
            r(side, CI, a, Z2, 1.1, 1.35, lit)
        for fl, z in enumerate((F1, Z2)):         # 翼の妻（道の側）
            for i, a in enumerate((c - 1.45, c + 1.45)):
                r(side, CF, a, z, 1.2, 1.4, {("+y", 0, 0): "warm_dim", ("+x", 0, 1): "warm", ("+x", 1, 0): "warm_dim"}.get((side, fl, i)))
        gable_vent(P, side, CF, c, H + 0.75, m["trim"], m["dark"])
    for side, lit in (("-y", {(0, 0): "warm", (1, 2): "warm_dim"}), ("-x", {(1, 0): "warm", (0, 2): "warm_dim", (1, 2): "warm"})):
        for fl, z in enumerate((F1, Z2)):
            for i, a in enumerate((-4.4, -0.9, 2.6)):
                if fl or i != 1:
                    r(side, CO, a, z, 1.2, 1.4, lit.get((fl, i)))
        back_door(P, side, CO, -0.9, m, m["door"], canopy=m["trim"])
        drain(P, m, side, CO, CF - 0.25, H - EAVE * CK, EAVE)
    r.finish((("+y", CF, c, 2.6, 3.7, 0.5), ("+x", CF, c, 2.8, 3.8, 0.4), ("-y", CO, 0.9, 2.6, 3.6, 0.4), ("-x", CO, -2.7, 2.7, 3.8, 0.4)))
    shrubs(P, m, [(x, CF + 0.6) for x in (-5.4, -4.3, -2.6, -1.4)] + [(CF + 0.6, y) for y in (-5.4, -4.3, -2.6, -1.4)]
           + [(x, CO - 0.6) for x in (-4.9, -3.7, 1.6, 2.8)] + [(CO - 0.6, y) for y in (-4.9, -3.7, 1.6, 2.8)])
