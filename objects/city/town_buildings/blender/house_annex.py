"""下屋のある家（pak256_house_annex。1900〜1949 年に建つ）の Blender モデル。MIT License。#1475。

変種は summer・winter と、向きの番号を付けた summer_<n>・winter_<n>（n = 0〜7。回し方は turns.py）。敷地は site_house_prewar.py。
- 小さな戸建て（house_small）の仲間: 2 階建て、棟 8.6m。黄土の壁に灰緑の瓦。
- 違い: 表が妻（棟が y の向き）の細い主屋の脇（+x）に、縦の板張りの平屋の下屋が付いて、屋根が 2 段になる。玄関は妻の左で、小さな切妻の屋根。煙突は棟の奥。
- 番号 4〜7 は、主屋の妻が +y の道、低い切妻の離れの妻が +x の道を向く。玄関は 2 つの間のくぼんだ所。
"""
import turns
from parts import bmat, wbox
from parts_facade import back_door, boards, garden_tree, panes
from parts_house import gable_vent
from parts_house_prewar import (F1, F2, H, Rooms, chimney, door_on_deck, drain, front_gable, gable_wall, lean_roof, materials, post,
                                shrubs, walls)
from parts_corner import outset, poly
from parts_roof_planes import gable, root, shed_walls, winter, winter_touch

CELL = 256
ORIGIN_Y = 192
VARIANTS = turns.variants(("summer", "winter"))

X0, X1, Y0, Y1 = -5.0, 1.2, -4.0, 4.0     # 主屋
XM, HALF, EAVE = (X0 + X1) / 2, (X1 - X0) / 2, 0.45
K = 2.6 / HALF
AX, AY0, AY1 = 4.8, -3.3, 2.7             # 下屋の先・奥・手前
AHI, ALO = 4.05, 2.75                     # 下屋の屋根（主屋の壁の所・先の壁の所）
DX = X0 + 1.5                             # 玄関
TREE = (-8.4, -8.8, 4.0, 1.5, 27)         # 庭の木（番号 1〜7。番号 0 は敷地の側）

# 角の形（番号 4 の向き）: 主屋（棟は y の向き）と、+x へ出る離れ（棟は x の向き）
CX0, CX1, CY0, CY1 = -6.2, 0.2, -5.0, 3.8
CXM, CHALF = (CX0 + CX1) / 2, (CX1 - CX0) / 2
CK = 2.6 / CHALF
BX, BY0, BY1, BH, BK = 5.6, -3.7, 1.5, 2.95, 0.72
BYM, BHALF = (BY0 + BY1) / 2, (BY1 - BY0) / 2
CDX = 1.75                                # 玄関（離れの +y の壁）


def build(variant):
    season, n = turns.split(variant)
    P = root("house_annex")
    m = materials(P, (0.76, 0.60, 0.36), (0.105, 0.150, 0.110), (0.035, 0.050, 0.037), (0.055, 0.12, 0.085))
    m["board"] = boards(bmat("annexboard", (0.36, 0.225, 0.115), P, rough=0.85, noise=(3, 0.10), grime=(0.2, 0.3, 1.2)), P, 0.62, 0.72, True, 0.26)
    if season == "winter":
        winter(P)
    (corner if turns.is_corner(n) else straight)(P, m, n)
    if n:
        garden_tree(P, *TREE)
    if season == "winter":
        winter_touch(P)
    return turns.turn(P, n)


def entry(P, m, side, p, a):
    """玄関: 段・戸・切妻の小さな屋根と 2 本の柱"""
    wbox(P, side, p, a - 0.95, a + 0.95, 0.0, 1.45, 0.0, 0.22, m["stone"], name="step")
    wbox(P, side, p, a - 1.05, a + 1.05, 0.0, 1.05, 0.2, 0.42, m["stone"], name="step")
    door_on_deck(P, m, side, p, a, 0.42)
    front_gable(P, m, side, p, a, 1.0, 1.0, 2.88, 0.75)
    for s in (-0.9, 0.9):
        x, y = (a + s, p + 0.88) if side == "+y" else (p + 0.88, a + s)
        post(P, m, x, y, 0.42, 2.88, 0.08)


def straight(P, m, n):
    """番号 0〜3 の形（正面 +y）"""
    walls(P, m, [(X0, Y0), (X1, Y0), (X1, Y1), (X0, Y1)])
    gable_wall(P, m, "y", XM, HALF, Y0, Y1, H, K)
    zr = gable("roof", "y", XM, HALF, Y0, Y1, H, K, 0.45, 0.45, EAVE, m["tile"], m["butt"], m["fas"], P)
    chimney(P, m, XM + 0.75, -2.3, H + 1.0, zr + 1.2, 0.9, 0.9)
    ze = H - EAVE * K
    for a in (Y0 + 0.25, Y1 - 0.25):
        drain(P, m, "-x", X0, a, ze, EAVE)

    # 下屋
    poly("plinth", outset([(X1, AY0), (AX, AY0), (AX, AY1), (X1, AY1)], 0.04), 0, 0.43, m["stone"], P)
    shed_walls("annex", "y", X1 - 0.02, AX, AY0, AY1, 0.4, AHI - 0.12, ALO - 0.12, m["board"], P)
    lean_roof(P, m, "+x", X1, AY0, AY1, AX - X1, AHI, ALO, eave=0.35)

    entry(P, m, "+y", Y1, DX)
    r = Rooms(P, m)
    r("+y", Y1, -0.35, F1, 1.4, 1.5, "warm")
    for a, lit in ((DX, None), (-0.35, None)):
        r("+y", Y1, a, F2, 1.2, 1.5, lit)
    gable_vent(P, "+y", Y1, XM, H + 0.95, m["trim"], m["dark"])
    r("+y", AY1, 3.0, F1, 1.4, 1.3, stain=False)
    panes(P, "+x", AX, -2.6, 0.4, 1.0, 2.3, 3, m, lit=(1,), curtains=(2,))
    r("+x", AX, 1.65, 1.0, 1.0, 1.25, stain=False)
    for a, lit in ((-1.7, None), (1.6, "warm_dim")):   # 下屋の屋根の上の、低い窓
        r("+x", X1, a, 4.42, 1.2, 0.85, lit, stain=False)
    for fl, z in enumerate((F1, F2)):
        for i, a in enumerate((-2.5, 0.0, 2.5)):
            if fl or i != 1:
                r("-x", X0, a, z, lit={(0, 2): "warm", (1, 0): "warm_dim"}.get((fl, i)))
        for i, a in enumerate((XM - 1.6, XM + 1.6)):
            r("-y", Y0, a, z, lit={(0, 0): "warm", (1, 1): "warm"}.get((fl, i)))
    r("-x", X0, 0.0, 1.9, 0.6, 0.6)
    back_door(P, "-y", AY0, 2.3, m, m["door"])
    r("-y", AY0, 3.8, 1.3, 0.7, 0.9, stain=False)
    gable_vent(P, "-y", Y0, XM, H + 0.95, m["trim"], m["dark"])
    r.finish((("+y", Y1, XM, 2.7, 3.5, 0.5), ("-x", X0, 1.2, 2.7, 3.7, 0.4), ("-y", Y0, XM, 2.6, 3.7, 0.4)))
    shrubs(P, m, [(-0.9, Y1 + 0.6), (0.3, Y1 + 0.6), (2.5, AY1 + 0.6), (3.6, AY1 + 0.6)] + [(AX + 0.6, y) for y in (-2.5, -1.3, 0.1, 1.4)]
           + [(X0 - 0.6, y) for y in (-2.9, -1.8, 2.0, 3.1)] + [(x, Y0 - 0.6) for x in (-4.1, -2.9, -0.8, 0.3)])


def corner(P, m, n):
    """番号 4 の向き（+y と +x が道）で作る"""
    walls(P, m, [(CX0, CY0), (CX1, CY0), (CX1, CY1), (CX0, CY1)])
    gable_wall(P, m, "y", CXM, CHALF, CY0, CY1, H, CK)
    zr = gable("roof", "y", CXM, CHALF, CY0, CY1, H, CK, 0.45, 0.45, EAVE, m["tile"], m["butt"], m["fas"], P)
    chimney(P, m, CXM + 0.75, -3.0, H + 1.0, zr + 1.2, 0.9, 0.9)
    for a in (CY0 + 0.25, CY1 - 0.25):
        drain(P, m, "-x", CX0, a, H - EAVE * CK, EAVE)
    # 離れ（板張りの平屋）
    block = [(CX1 - 0.02, BY0), (BX, BY0), (BX, BY1), (CX1 - 0.02, BY1)]
    poly("plinth", outset(block, 0.04), 0, 0.43, m["stone"], P)
    poly("annex", block, 0.4, BH, m["board"], P)
    gable_wall(P, dict(m, wall=m["board"]), "x", BYM, BHALF, CX1, BX, BH, BK)
    gable("low", "x", BYM, BHALF, CX1, BX, BH, BK, 0.0, 0.4, 0.4, m["tile"], m["butt"], m["fas"], P)

    entry(P, m, "+y", BY1, CDX)
    r = Rooms(P, m)
    for fl, z in enumerate((F1, F2)):
        for i, a in enumerate((CXM - 1.7, CXM + 1.7)):
            r("+y", CY1, a, z, 1.3, 1.5, {(0, 1): "warm", (1, 0): "warm"}.get((fl, i)))
        for i, a in enumerate((-3.2, -0.6, 2.0)):
            if fl or i != 1:
                r("-x", CX0, a, z, lit={(0, 0): "warm", (1, 2): "warm_dim"}.get((fl, i)))
        for i, a in enumerate((CXM - 1.7, CXM + 1.7)):
            r("-y", CY0, a, z, lit={(0, 0): "warm", (1, 1): "warm"}.get((fl, i)))
    r("-x", CX0, -0.6, 1.9, 0.6, 0.6)
    r("+y", BY1, 4.2, F1, 1.4, 1.3, "warm_dim", stain=False)
    r("+x", CX1, 2.7, F2, 0.9, 1.4)
    r("+x", CX1, -2.4, 4.85, 1.0, 0.6, stain=False)
    panes(P, "+x", BX, BYM - 1.5, BYM + 1.5, 0.95, 2.35, 3, m, lit=(0, 2), curtains=(1,))
    gable_vent(P, "+x", BX, BYM, BH + 0.55, m["trim"], m["dark"])
    back_door(P, "-y", BY0, 1.7, m, m["door"])
    r("-y", BY0, 3.9, 1.1, 1.2, 1.1, "warm_dim", stain=False)
    for side, p in (("+y", CY1), ("-y", CY0)):
        gable_vent(P, side, p, CXM, H + 0.95, m["trim"], m["dark"])
    r.finish((("+y", CY1, CXM, 2.6, 3.6, 0.5), ("-x", CX0, 0.7, 2.7, 3.7, 0.4), ("-y", CY0, CXM, 2.6, 3.7, 0.4)))
    shrubs(P, m, [(x, CY1 + 0.6) for x in (-5.5, -4.4, -2.0, -0.9)] + [(3.7, BY1 + 0.6), (4.8, BY1 + 0.6)]
           + [(BX + 0.6, y) for y in (-3.0, -1.9, -0.7, 0.5)] + [(CX0 - 0.6, y) for y in (-3.8, -2.6, 1.4, 2.6)]
           + [(x, CY0 - 0.6) for x in (-5.4, -4.2, -1.8)] + [(3.4, BY0 - 0.6), (4.5, BY0 - 0.6)])
