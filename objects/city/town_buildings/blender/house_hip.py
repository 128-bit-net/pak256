"""寄棟の大きな家（pak256_house_hip。1900〜1949 年に建つ）の Blender モデル。MIT License。#1475。

変種は summer・winter と、向きの番号を付けた summer_<n>・winter_<n>（n = 0〜7。回し方は turns.py）。敷地は site_house_prewar.py。
- やや大きな戸建て（house_wide）の仲間: 壁 11.4m × 8.8m の 2 階建て、棟 約 9m。淡い黄の壁に灰茶の瓦、深い緑の鎧戸。
- 違い: 寄棟の屋根に、寄棟の屋根窓と 2 本の煙突。表は左右対称で、中央に 2 本の柱の玄関（平らな屋根）。右の脇にガラスの張り出し。
- 番号 4〜7 は、角を 45° に落とした四角い家。落とした面に玄関、屋根は 5 つの面が 1 点に集まる形で、2 本の道の側に屋根窓。
- 屋根窓は、その面が画面に見える番号だけに付ける（裏に回ると、屋根の上に先だけが棚のように出る）。
"""
import turns
from common import box
from parts import bmat, wbox
from parts_facade import back_door, garden_tree, panes, turned
from parts_house_prewar import (F1, F2, H, Rooms, chimney, door_on_deck, dormer, drain, lean_roof, materials, pyramid, shrubs, walls)
from parts_corner import outset, poly, ring
from parts_roof_planes import hip, root, snow_of, winter, winter_touch

CELL = 256
ORIGIN_Y = 192
VARIANTS = turns.variants(("summer", "winter"))

X0, X1, Y0, Y1 = -6.3, 5.1, -4.6, 4.2     # 壁
EAVE, K = 0.6, 0.66
CX = (X0 + X1) / 2                        # 玄関の中心
BD, BY0, BY1 = 1.6, -2.5, 2.1             # ガラスの張り出し（出・奥・手前）
TREE = (-8.8, -9.0, 3.9, 1.6, 35)         # 庭の木（番号 1〜7。番号 0 は敷地の側）

# 角の形（番号 4 の向き）: 裏の壁・道の側の壁・45° に落とす辺
CO, CE, CT = -5.2, 5.0, 2.7
CPLAN = [(CO, CO), (CE, CO), (CE, CE - CT), (CE - CT, CE), (CO, CE)]
CFP = (2 * CE - CT) / 2 ** 0.5            # 45° の面（升の中心から）
CEN = (CO + CE) / 2
CK = 0.56
CTREE = (-8.0, -8.0, 2.9, 1.3, 35)        # これより高い・奥だと、番号 4 で屋根の先の上に葉が出る


def build(variant):
    season, n = turns.split(variant)
    P = root("house_hip")
    m = materials(P, (0.88, 0.80, 0.50), (0.200, 0.172, 0.142), (0.070, 0.060, 0.050), (0.055, 0.105, 0.075))
    m["shut"] = bmat("shutter", (0.060, 0.115, 0.085), P, rough=0.6)
    if season == "winter":
        winter(P)
    (corner if turns.is_corner(n) else straight)(P, m, n)
    if n:
        garden_tree(P, *(CTREE if turns.is_corner(n) else TREE))
    if season == "winter":
        winter_touch(P)
    return turns.turn(P, n)


def portico(P, m, side, p, a):
    """玄関: 段・戸・2 本の柱・平らな屋根（白い縁に鉛の面）"""
    wbox(P, side, p, a - 1.2, a + 1.2, 0.0, 1.75, 0.0, 0.22, m["stone"], name="step")
    wbox(P, side, p, a - 1.4, a + 1.4, 0.0, 1.35, 0.2, 0.42, m["stone"], name="step")
    door_on_deck(P, m, side, p, a, 0.42, 1.2)
    wbox(P, side, p, a - 1.42, a + 1.42, -0.02, 1.3, 2.86, 3.2, m["trim"], name="portico")
    wbox(P, side, p, a - 1.54, a + 1.54, -0.02, 1.42, 3.2, 3.34, m["trim"], name="porticocap")
    wbox(P, side, p, a - 1.36, a + 1.36, 0.02, 1.24, 3.33, 3.39, m["lead"], name="porticotop")
    if snow_of(P):
        wbox(P, side, p, a - 1.44, a + 1.44, 0.04, 1.33, 3.34, 3.5, snow_of(P), name="snowPortico")
    for s in (-1.2, 1.2):                     # 45° に置く面でも回せるよう、壁の箱で作る
        for r, z0, z1 in ((0.13, 0.42, 2.88), (0.19, 0.42, 0.62), (0.19, 2.7, 2.87)):
            wbox(P, side, p, a + s - r, a + s + r, 1.05 - r, 1.05 + r, z0, z1, m["trim"], name="column")


def belt(P, m, plan):
    """1 階と 2 階の間の白い帯と、軒の下の帯"""
    ring("belt", plan, 0.05, 0.07, 3.0, 3.2, m["trim"], P)
    ring("frieze", plan, 0.05, 0.06, H - 0.42, H - 0.02, m["trim"], P)


def straight(P, m, n):
    """番号 0〜3 の形（正面 +y）"""
    plan = [(X0, Y0), (X1, Y0), (X1, Y1), (X0, Y1)]
    walls(P, m, plan)
    belt(P, m, plan)
    zr = hip("roof", X0, X1, Y0, Y1, H, K, EAVE, m["tile"], m["butt"], m["fas"], P)
    if "+y" in turns.seen(n):
        dormer(P, m, CX, Y1, H, K, w=1.1, up=1.35, kd=0.6, hipped=True, back=0.6)
    for x in (CX - 3.1, CX + 3.1):
        chimney(P, m, x, -1.2, H + 0.8, zr + 0.75, 0.85, 1.1)
    for a in (X0 + 0.2, X1 - 0.2):
        drain(P, m, "-y", Y0, a, H - EAVE * K, EAVE)

    portico(P, m, "+y", Y1, CX)
    # 右の脇のガラスの張り出し
    bx = X1 + BD
    bay = [(X1 - 0.02, BY0), (bx, BY0), (bx, BY1), (X1 - 0.02, BY1)]
    poly("plinth", outset(bay, 0.04), 0, 0.43, m["stone"], P)
    poly("bay", bay, 0.4, 2.8, m["trim"], P)
    lean_roof(P, m, "+x", X1, BY0, BY1, BD, 3.55, 2.85, ov=(0.2, 0.2))
    panes(P, "+x", bx, BY0 + 0.35, BY1 - 0.35, 0.95, 2.5, 4, m, lit=(1,), curtains=(3,))
    panes(P, "+y", BY1, X1 + 0.3, bx - 0.28, 0.95, 2.5, 1, m)
    panes(P, "-y", BY0, X1 + 0.3, bx - 0.28, 0.95, 2.5, 1, m)

    r = Rooms(P, m, m["shut"])
    for i, a in enumerate((CX - 3.9, CX + 3.9)):
        r("+y", Y1, a, F1, 1.3, 1.6, "warm" if i == 0 else None)
    for i, a in enumerate((CX - 3.9, CX, CX + 3.9)):
        r("+y", Y1, a, F2, 1.3, 1.5, "warm" if i == 2 else None)
    for i, a in enumerate((-2.7, 2.3)):
        r("+x", X1, a, F2, 1.2, 1.5, "warm_dim" if i == 0 else None)
    for fl, z in enumerate((F1, F2)):
        for i, a in enumerate((-2.7, 2.3)):
            r("-x", X0, a, z, 1.3, 1.5, {(0, 1): "warm", (1, 0): "warm"}.get((fl, i)))
        for i, a in enumerate((CX - 3.9, CX, CX + 3.9)):
            if fl or i != 1:
                r("-y", Y0, a, z, 1.3, 1.5, {(0, 2): "warm", (1, 0): "warm_dim", (1, 2): "warm"}.get((fl, i)))
    back_door(P, "-y", Y0, CX, m, m["door"], canopy=m["trim"])
    r.finish((("-x", X0, -0.2, 1.2, 2.4, 0.5), ("-y", Y0, CX + 1.9, 1.3, 2.4, 0.4), ("+y", Y1, CX - 2.1, 1.2, 2.3, 0.3)))
    shrubs(P, m, [(CX + s * a, Y1 + 0.65) for s in (-1, 1) for a in (2.3, 3.4, 4.5)] + [(bx + 0.6, y) for y in (-1.9, -0.8, 0.4, 1.5)]
           + [(X0 - 0.6, y) for y in (-3.3, -2.1, 1.7, 2.9)] + [(x, Y0 - 0.6) for x in (-5.2, -4.0, 2.7, 3.9)])


def corner(P, m, n):
    """番号 4 の向き（+y と +x が道）で作る"""
    walls(P, m, CPLAN)
    belt(P, m, CPLAN)
    ze = H - EAVE * CK
    half = (CE - CO) / 2
    zr = H + half * CK
    pyramid(P, m, [(x, y, ze) for x, y in outset(CPLAN, EAVE)], (CEN, CEN, zr))
    box("finial", CEN - 0.28, CEN + 0.28, CEN - 0.28, CEN + 0.28, zr - 0.2, zr + 0.42, m["lead"], bevel=0.08, parent=P)
    for deg, lit in ((0, None), (90, "warm_dim")):
        if ("+x" if deg else "+y") not in turns.seen(n):
            continue
        at = (-1.6, CEN) if deg == 0 else (CEN, -1.6)
        turned(P, at, deg, lambda lit=lit: dormer(P, m, 0.0, half, H, CK, w=1.05, up=1.3, kd=0.6, lit=lit, hipped=True, back=0.6))
    chimney(P, m, -3.0, -0.3, H + 0.8, zr + 0.7, 0.85, 1.1)
    chimney(P, m, -0.3, -3.0, H + 0.8, zr + 0.7, 1.1, 0.85)
    for side in ("-x", "-y"):
        drain(P, m, side, CO, CE - 0.2, ze, EAVE)

    def face():
        portico(P, m, "+y", CFP, 0.0)
        Rooms(P, m)("+y", CFP, 0.0, F2, 1.4, 1.5, "warm", stain=False)
    turned(P, (0, 0), 45, face)

    r = Rooms(P, m, m["shut"])
    for side, lit in (("+y", {(0, 0): "warm", (1, 1): "warm"}), ("+x", {(0, 1): "warm", (1, 0): "warm"})):
        for fl, z in enumerate((F1, F2)):
            for i, a in enumerate((-3.4, 0.2)):
                r(side, CE, a, z, 1.3, 1.5, lit.get((fl, i)))
    for side, lit in (("-y", {(0, 0): "warm", (1, 2): "warm", (1, 0): "warm_dim"}), ("-x", {(0, 2): "warm", (1, 0): "warm", (1, 2): "warm_dim"})):
        for fl, z in enumerate((F1, F2)):
            for i, a in enumerate((-3.5, CEN, 3.3)):
                if fl or i != 1:
                    r(side, CO, a, z, 1.3, 1.5, lit.get((fl, i)))
        back_door(P, side, CO, CEN, m, m["door"], canopy=m["trim"])
    r.finish((("+y", CE, -1.6, 1.2, 2.3, 0.4), ("+x", CE, -1.6, 1.4, 2.5, 0.4), ("-y", CO, 1.6, 1.2, 2.4, 0.4), ("-x", CO, -1.7, 1.2, 2.4, 0.4)))
    shrubs(P, m, [(x, CE + 0.65) for x in (-4.5, -3.4, -2.3, -0.4, 0.7)] + [(CE + 0.65, y) for y in (-4.5, -3.4, -2.3, -0.4, 0.7)]
           + [(x, CO - 0.6) for x in (-4.3, -3.1, 2.4, 3.6)] + [(CO - 0.6, y) for y in (-4.3, -3.1, 2.4, 3.6)])
