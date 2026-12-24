"""戦後の 1.5 階の家（1950 年〜。pak256_house_dormer）の Blender モデル。MIT License。#1045。

変種は summer・winter と、向きの番号を付けた summer_<n>・winter_<n>（n = 0〜7。回し方は turns.py）。敷地は site_house_era.py。
- 軒の低い急な青緑の切妻に出窓 2 つ、白い下見板、妻の外のれんがの煙突。裏の屋根は、出窓でなく屋根に沿う天窓（出窓は番号 0 で棟の上に見えるため）。
- 番号 4〜7 は、切妻を L 字に組み、出窓を 4 つの向きに、入り隅に 45° の玄関を置く。
"""
import turns
from common import box
from parts import bmat, prism, shrub, wbox
from parts_corner import outset, poly
from parts_facade import back_door, base_mats, boards, bricks, entrance_door, garden_tree, turned, win
from parts_roof_planes import Plane, extrude, gable, gable_l, root, winter, winter_touch

CELL = 256
ORIGIN_Y = 192
VARIANTS = turns.variants(("summer", "winter"))

X0, X1, Y0, Y1 = -5.6, 5.4, -4.4, 4.0     # 壁
H, K, EAVE = 3.1, 1.15, 0.45              # 軒の壁の高さ・勾配（49 度）・軒の出
YM, HALF = (Y0 + Y1) / 2, (Y1 - Y0) / 2
TREE = (9.0, 8.3, 3.3, 1.45, 31)           # 庭の木（x, y, 高さ, 半径, 葉の種）

# 角の形（番号 4〜7。番号 4 の向き）
CO, CI, CF = -7.0, 0.2, 6.8                  # 外の壁・入り隅の壁・翼の端（x と y で同じ）
CLEG = 2.0
CPLAN = [(CO, CO), (CF, CO), (CF, CI), (CI + CLEG, CI), (CI, CI + CLEG), (CI, CF), (CO, CF)]
CHALF = (CI - CO) / 2


def build(variant):
    season, n = turns.split(variant)
    P = root("house_dormer")
    (corner if turns.is_corner(n) else straight)(P, season, n)
    return turns.turn(P, n)


def mats(P):
    """材質（角の形も同じ物を使う）"""
    m = base_mats(P, (0.86, 0.86, 0.82), sash=(0.74, 0.74, 0.71), trim=(0.80, 0.80, 0.77), grime=(0.10, 0.3, 1.0))
    boards(m["wall"], P, 0.52, 0.86, False, 0.28)
    tile = bmat("tealshingle", (0.050, 0.165, 0.175), P, rough=0.7, spec=0.25, noise=(2.5, 0.12), bump=(30, 0.25))
    butt = bmat("tealbutt", (0.016, 0.050, 0.055), P, rough=0.8)
    shut = bmat("shutter", (0.045, 0.145, 0.155), P, rough=0.6)
    door = bmat("door", (0.42, 0.075, 0.045), P, rough=0.45)
    brick = bmat("chimbrick", (0.33, 0.115, 0.075), P, rough=0.9, noise=(8, 0.12), bump=(60, 0.3))
    bricks(brick, P, 0.8, 0.4, 0.15, 1.3)
    return m, tile, butt, shut, door, brick


def dormer(P, c, m, tile, butt, lit, YM=YM, HALF=HALF, Y1=Y1):
    """屋根の出窓。前の壁は軒の壁の 0.7m 奥"""
    zr = H + HALF * K
    yf, w, zt = Y1 - 0.7, 0.95, 5.75                       # 前の壁・半分の幅・壁の上端
    zb = H + 0.7 * K                                       # 前の壁が屋根から出る高さ
    kd = 0.85
    yb = YM + (zr - (zt + w * kd)) / K - 0.35              # 棟が主屋根に当たる所（少し奥まで）
    box("dwall", c - w, c + w, YM + (zr - zt) / K - 0.6, yf, zb - 0.5, zt, m["wall"], parent=P)
    extrude("dgable", [(c - w, zt), (c + w, zt), (c, zt + w * kd)], "y", yb + 0.5, yf, m["wall"], P)
    gable("droof", "y", c, w, yb, yf, zt, kd, 0.0, 0.3, 0.22, tile, butt, m["trim"], P)
    win(P, "+y", yf, c, zb + 0.35, 1.05, 1.15, m, "open" if lit else "both", lit)


def porch(P, m, tile, butt, door, dx, y1):
    # 玄関（中央）: 小さな切妻の庇と 2 本の柱
    ph = 2.85
    entrance_door(P, "+y", y1, dx, m, door, z=0.47)
    gable("porch", "y", dx, 1.0, y1 - 1.3, y1 + 1.25, ph, 0.7, 0.0, 0.12, 0.2, tile, butt, m["trim"], P)
    extrude("pgable", [(dx - 0.95, ph - 0.02), (dx + 0.95, ph - 0.02), (dx, ph + 0.62)], "y", y1 + 1.05, y1 + 1.2, m["trim"], P)
    for s in (-1, 1):
        box("post", dx + s * 0.88 - 0.1, dx + s * 0.88 + 0.1, y1 + 1.0, y1 + 1.2, 0.0, ph - 0.03, m["trim"], parent=P)


def chimney(P, m, brick, x1, ym, zr):
    # 妻の外の煙突: 下を広く、2 階から上は細く
    wbox(P, "+x", x1, ym - 0.95, ym + 0.95, -0.05, 0.75, 0.0, 2.9, brick, name="chim")
    extrude("chimsh", [(ym - 0.95, 2.9), (ym + 0.95, 2.9), (ym + 0.52, 3.5), (ym - 0.52, 3.5)], "x", x1 - 0.05, x1 + 0.75, brick, P)
    wbox(P, "+x", x1, ym - 0.52, ym + 0.52, -0.05, 0.75, 3.5, zr + 0.9, brick, name="chim")
    wbox(P, "+x", x1, ym - 0.62, ym + 0.62, -0.15, 0.85, zr + 0.9, zr + 1.1, m["stone"], name="chimcap")


def straight(P, season, n):
    """番号 0〜3 の形（正面 +y）"""
    m, tile, butt, shut, door, brick = mats(P)
    if season == "winter":
        winter(P)

    zr = H + HALF * K
    box("plinth", X0 - 0.04, X1 + 0.04, Y0 - 0.04, Y1 + 0.04, 0, 0.45, m["stone"], parent=P)
    box("wall", X0, X1, Y0, Y1, 0.4, H, m["wall"], parent=P)
    prism("gable", X0, X1, Y0, Y1, H, zr, m["wall"], P)
    gable("roof", "x", YM, HALF, X0, X1, H, K, 0.4, 0.4, EAVE, tile, butt, m["trim"], P)
    dormer(P, -3.0, m, tile, butt, None)
    dormer(P, 2.8, m, tile, butt, "warm")

    porch(P, m, tile, butt, door, -0.1, Y1)

    # 窓: 表の 1 階は鎧戸付き。妻は煙突の両脇に 1 階 2 つ・2 階 2 つ
    win(P, "+y", Y1, -3.4, 0.95, 1.3, 1.45, m, "both", "warm", shutter=shut)
    win(P, "+y", Y1, 3.2, 0.95, 1.3, 1.45, m, "both", None, shutter=shut)
    for a, k, lit in ((-2.55, "open", None), (2.15, "both", "warm_dim")):
        win(P, "+x", X1, a, 0.95, 1.2, 1.45, m, k, lit)
    for a, k in ((-1.95, "left"), (1.55, "open")):
        win(P, "+x", X1, a, 3.75, 0.95, 1.25, m, k, None)
    # 裏と左（番号 1〜3 で画面に出る面）: 天窓 2 つ・鎧戸の窓・勝手口・株（出窓は番号 0 で棟の上に見えるので、裏は屋根に沿う天窓）
    ze = H - EAVE * K
    pl = Plane((X1, Y0 - EAVE, ze), (X0, Y0 - EAVE, ze), (X1, YM, H + HALF * K))
    for t in (1.9, 7.6):
        pl.slab("sky_f", t, t + 1.5, 2.3, 4.5, 0.05, 0.26, m["trim"], P)
        for s0 in (2.45, 3.45):
            pl.slab("sky_g", t + 0.15, t + 1.35, s0, s0 + 0.9, 0.10, 0.29, m["g_hi"], P)
    for a, k, lit in ((YM - 1.9, "both", None), (YM + 1.9, "open", "warm_dim")):
        win(P, "-x", X0, a, 0.95, 1.2, 1.45, m, k, lit, shutter=shut)
    win(P, "-x", X0, YM, 3.75, 1.4, 1.35, m, "both")
    for a, k, lit in ((-3.4, "both", None), (3.2, "open", "warm")):
        win(P, "-y", Y0, a, 0.95, 1.3, 1.4, m, k, lit, shutter=shut)
    back_door(P, "-y", Y0, -0.1, m, door, 0.43)
    for i, (x, y) in enumerate(((-4.6, Y0 - 0.6), (-3.4, Y0 - 0.6), (-2.2, Y0 - 0.6), (2.2, Y0 - 0.6), (4.4, Y0 - 0.6), (X0 - 0.6, -2.9), (X0 - 0.6, -0.4),
                                (X0 - 0.6, 2.8))):
        shrub(P, x, y, 0.47, 0.75, m["leaf"], 95 + i)

    chimney(P, m, brick, X1, YM, zr)
    for i, (x, r) in enumerate(((-4.6, 0.5), (-3.5, 0.45), (-2.4, 0.5), (2.2, 0.5), (3.3, 0.45), (4.4, 0.5))):
        shrub(P, x, Y1 + 0.6, r, 0.8, m["leaf"], 80 + i)
    for i, y in enumerate((-3.2, -2.1, 1.9, 2.9)):
        shrub(P, X1 + 0.6, y, 0.45, 0.75, m["leaf"], 90 + i)
    if n:                                       # 番号 1〜3 では、敷地に置くと切れるので建物の側に置く（番号 0 は敷地）
        garden_tree(P, *TREE)
    if season == "winter":
        winter_touch(P)


# ---------- 角の形（番号 4〜7） ----------
def corner(P, season, n):
    """番号 4 の向き（+y と +x が道）で作る"""
    m, tile, butt, shut, door, brick = mats(P)
    if season == "winter":
        winter(P)
    poly("plinth", outset(CPLAN, 0.04), 0, 0.45, m["stone"], P)
    box("wall", CO, CF, CO, CI, 0.4, H, m["wall"], parent=P)
    box("wall", CO, CI, CI - 0.1, CF, 0.4, H, m["wall"], parent=P)
    poly("wallgen", [(CI - 0.1, CI - 0.1), (CI + CLEG, CI - 0.1), (CI + CLEG, CI), (CI, CI + CLEG), (CI - 0.1, CI + CLEG)], 0.4, 2.8, m["wall"], P)
    c, zr = gable_l(P, CO, CI, CF, H, K, EAVE, 0.4, tile, butt, m["trim"], m["wall"])
    turned(P, (CI, CI), 45, lambda: porch(P, m, tile, butt, door, 0.0, CLEG / 2 ** 0.5))

    # 出窓: 道の側に 1 つずつ、裏の 2 面に 2 つずつ
    def dorm(lit):
        return lambda: dormer(P, 0.0, m, tile, butt, lit, YM=0.0, HALF=CHALF, Y1=CHALF)
    for at, deg, lit in (((4.4, c), 0, "warm"), ((c, 4.4), 90, None), ((-3.0, c), 180, None), ((3.2, c), 180, "warm"), ((c, -3.0), -90, "warm"),
                          ((c, 3.2), -90, None)):
        turned(P, at, deg, dorm(lit))
    # 庭に向いた 2 面と、翼の端（道の側）
    for side, lit in (("+y", None), ("+x", "warm_dim")):
        win(P, side, CI, 4.5, 0.95, 1.5, 1.45, m, "both", lit, shutter=shut)
    for a, k, lit in ((c - 2.3, "open", None), (c + 2.3, "both", "warm_dim")):
        win(P, "+x", CF, a, 0.95, 1.2, 1.45, m, k, lit)
    for a, k in ((c - 1.6, "left"), (c + 1.6, "open")):
        win(P, "+x", CF, a, 3.75, 0.95, 1.25, m, k, None)
    chimney(P, m, brick, CF, c, zr)
    for a, k, lit in ((c - 1.75, "both", "warm"), (c + 1.75, "open", None)):
        win(P, "+y", CF, a, 0.95, 1.2, 1.45, m, k, lit, shutter=shut)
    win(P, "+y", CF, c, 3.75, 1.4, 1.35, m, "both", None)
    # 裏の 2 面
    for side, bd, ws in (("-y", 0.0, ((-5.0, "both", None), (-2.4, "open", "warm_dim"), (3.4, "right", None))),
                        ("-x", 1.0, ((-5.0, "open", None), (-2.0, "both", None), (4.4, "open", "warm")))):
        for a, k, lit in ws:
            win(P, side, CO, a, 0.95, 1.3, 1.4, m, k, lit, shutter=shut)
        back_door(P, side, CO, bd, m, door, 0.43)
    for i, (x, y) in enumerate(((3.4, CI + 0.6), (4.5, CI + 0.6), (5.6, CI + 0.6), (CI + 0.6, 3.4), (CI + 0.6, 4.5), (CI + 0.6, 5.6), (-5.2, CF + 0.6),
                                (-3.4, CF + 0.6), (-1.6, CF + 0.6),
                                (CF + 0.6, -5.8), (CF + 0.6, -1.0), (-5.0, CO - 0.6), (-2.4, CO - 0.6), (3.4, CO - 0.6), (5.0, CO - 0.6), (CO - 0.6, -5.0),
                                (CO - 0.6, -2.0), (CO - 0.6, 4.4))):
        shrub(P, x, y, 0.47, 0.78, m["leaf"], 80 + i)
    garden_tree(P, 9.4, 8.6, 3.3, 1.45, 31)
    if season == "winter":
        winter_touch(P)
