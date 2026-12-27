"""古い形の家具店（pak256_furniture_store_1900。2x2 タイル。#1332）の Blender モデル「れんがの通り店」（#1330 の見本の案 A）。MIT License。

街の通りに面した、れんがの 2 階建ての店。スレートの寄棟の屋根、1 階に家具を並べた 4 つの陳列窓と縞の庇、
真ん中の明るい壁の前のひさしに、大きな椅子の看板。奥に瓦屋根のれんがの倉、右が荷さばき場（荷台・箱馬車・荷車）、手前が敷石の歩道。
変種は summer・winter。描くのは render_furniture_store_b.py。
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import parts_old_store as Q  # noqa: E402
from parts_old_store import F, N, O, T, S, Z0, Kit, site  # noqa: E402

from parts_industry import split_layout, turn_site, turned_variants  # noqa: E402

CELL = 512
ORIGIN_Y = 288
VARIANTS = turned_variants(("summer", "winter"))   # 配置 1〜3 は末尾に _1〜_3
TILES = (S / 2, S / 2, 2, 2)
LANES = (("y", 45.6, 20.5, S + 2),)                 # 箱馬車の通り道（歩道から荷台の前へ）
X0, X1, Y0, Y1, U, H = 2.6, 35.4, 24.0, 42.4, 6.56, 8.9
KERB = 44.0


def build(variant):
    variant, layout = split_layout(variant)
    P = site("furniture_store_b", S / 2, S / 2)
    m = Q.mats(P, "oa_")
    m["setts"] = F.ground("oa_setts", (0.255, 0.232, 0.200), P, panel=(1.1, 1.1), var=0.08, joint=0.78, dirt=(0.150, 0.130, 0.105), noise_=(2.4, 0.07), blobs=[(45, 24, 7, 5, 0.45)])
    T.worn_paving(m["setts"], P, (1.1, 1.1), var=0.10, crack=0.0, oil=0.30, oil_color=(0.105, 0.090, 0.072), dust=0.22, dust_color=(0.34, 0.30, 0.23), lines=LANES)
    m["slate"] = Q.shingle(Q.bmat("oa_slate", (0.150, 0.168, 0.195), P, rough=0.6, spec=0.3, noise=(1.2, 0.06)), P, 0.30)
    m["tile_ridge"] = Q.bmat("oa_ridge", (0.235, 0.110, 0.075), P, rough=0.8, spec=0.2, noise=(1.2, 0.06))
    m["slate_ridge"] = Q.bmat("oa_sridge", (0.235, 0.250, 0.270), P, rough=0.6, spec=0.3, noise=(1.2, 0.06))
    m["tile"] = T.bmat("oa_tile", (0.310, 0.128, 0.082), P, rough=0.8, spec=0.2, noise=(1.2, 0.06), noise2=(0.3, 0.03, 0.35, 0.65))
    Q.shingle(m["tile"], P, 0.28, var=0.12, moss=0.35)
    m["dry"] = m["concrete"].copy()
    if variant == "winter":
        T.winter(P, m, ("setts", "flag"))
        T.trodden_snow(m, "setts", P, LANES)
        T.trodden_snow(m, "flag", P, (("x", 47.4, -2.0, S + 2),))
    k = Kit(P, m, "oa")
    k.box("setts", 0, S, 0, KERB, 0, Z0)
    k.box("flag", 0, S, KERB, S - 0.55, 0, Z0 + 0.06)
    k.box("concrete", 0, S, S - 0.55, S, 0, Z0 + 0.08)
    warehouse(k, P, m)
    shop(k, P, m)
    side_wall(k)
    street(k, P, m)
    yard(k, P, m)
    k.flush()
    turn_site(P, layout)
    return P


def shop(k, P, m):
    dep = 1.6
    k.box("brick", X0, X1, Y0, Y1 - dep, Z0, H)
    Q.facade_shop(k, X0, Y1, U, 5, 0.80, 3.70, dep, ("living", "bed", None, "dining", "storage"), (0, 3, None, 2, 1), "joinery", "joinery", skip=(2,))
    k.box("joinery", X0 - 0.06, X1 + 0.06, Y1 - dep, Y1 + 0.10, 4.12, 4.72)                    # 店の上の帯
    k.box("stone", X0 - 0.12, X1 + 0.12, Y1 - dep, Y1 + 0.22, 4.72, 4.95)
    k.cap(X0 - 0.1, X1 + 0.1, Y1 + 0.02, Y1 + 0.22, 4.95, 0.09, 0.0)
    k.box("brick", X0, X1, Y1 - dep, Y1, 4.95, H)
    c = X0 + 2.5 * U
    for u in range(6):                                                                        # 角と窓の間の、石の付け柱（1 階）とれんがの柱形（2 階）
        a = X0 + U * u
        lo, hi = max(X0 - 0.05, a - 0.33), min(X1 + 0.05, a + 0.33)
        k.wall("stone", "+y", Y1, lo, hi, -0.02, 0.17, Z0, 4.12)
        k.wall("brick_hi", "+y", Y1, lo, hi, -0.02, 0.16, 4.95, H - 0.45)
    for u in (0, 1, 3, 4):
        a, b = X0 + U * u, X0 + U * (u + 1)
        Q.awning(k, "+y", Y1 + 0.10, a + 0.42, b - 0.42, 4.55)
        for i, q in enumerate((0.31, 0.69)):
            lit = "warm" if (u, i) in ((1, 0), (1, 1), (4, 0)) else None
            Q.tall_window(k, "+y", Y1, a + U * q, 5.62, 1.55, 2.30, lit)
    # 軒の石の帯と屋根
    k.box("stone", X0 - 0.24, X1 + 0.24, Y0 - 0.24, Y1 + 0.24, H - 0.45, H)
    Q.hip(k, X0, X1, Y0, Y1, H, 5.3, "slate", o=0.75, ridge="slate_ridge")
    entrance(k, P, m, c)
    for x0, y0 in ((9.6, 30.2), (27.4, 30.2)):
        Q.stack(k, x0, x0 + 1.9, y0, y0 + 1.0, H + 2.4, H + 6.7, 3)
    for x in (8.6, 29.4):                                                                      # 屋根裏の小さな窓
        dormer(k, x)


def dormer(k, x):
    y1, w, zb = 40.2, 1.15, H + 1.35
    k.box("render", x - w, x + w, y1 - 3.6, y1, zb, zb + 1.75)
    F.window(k, "+y", y1, x, zb + 0.38, 1.25, 1.15, 2, 1, frame="frame", sill=None)
    Q.gable_roof(k, "y", y1 - 4.4, y1, x - w, x + w, zb + 1.75, zb + 2.75, "slate", over=0.22, end=0.22, step=0.5, ridge="slate_ridge")


def entrance(k, P, m, c):
    """真ん中の張り出し: 明るい壁と三角の破風、入口のガラス戸、ひさしの上の大きな椅子"""
    w, y = 3.55, Y1 + 0.55
    k.box("stone", c - w, c + w, Y1 - 1.6, y, Z0, 0.65)
    for s in (-1, 1):                                                                          # 入口の両脇の壁
        lo, hi = sorted((c + s * w, c + s * 2.45))
        k.box("render", lo, hi, Y1 - 1.6, y, 0.65, 4.3)
    k.box("joinery", c - 2.45, c + 2.45, Y1 - 1.6, Y1 - 0.35, Z0, 4.3)
    for i in range(4):
        a0 = c - 2.32 + 1.16 * i
        for z0, z1, g in ((0.55, 2.75, "glass_lo"), (2.95, 3.85, "glass_hi")):
            k.wall(g, "+y", Y1 - 0.35, a0 + 0.10, a0 + 1.06, 0, 0.03, z0, z1)
            k.wall(F.lit(k, g, "entrance"), "+y", Y1 - 0.35, a0 + 0.22, a0 + 0.94, 0, 0.045, z0 + 0.12, z1 - 0.12)
    k.box("render", c - w, c + w, Y1 - 1.6, y, 4.3, H + 0.3)
    T.gable_wall(k, "render", "y", y - 0.4, 0.4, c - w, c + w, H + 0.28, H + 3.75)
    Q.gable_roof(k, "y", Y1 - 7.4, y, c - w, c + w, H + 0.3, H + 3.85, "slate", over=0.3, end=0.35, step=0.58, trim="stone", ridge="slate_ridge")
    k.wall("stone", "+y", y, c - 3.05, c + 3.05, 0.0, 0.07, 4.85, 5.10)                            # 椅子の後ろは明るい壁のまま（椅子の輪郭を立てる）
    # ひさしと、鉄の柱 2 本
    d = 3.0
    k.box("joinery", c - w - 0.25, c + w + 0.25, y, y + d, 4.18, 4.50)
    k.box("frame", c - w - 0.38, c + w + 0.38, y, y + d + 0.13, 4.50, 4.68)
    k.cap(c - w - 0.36, c + w + 0.36, y + 0.08, y + d + 0.11, 4.68, 0.13)
    for x in (c - w + 0.1, c + w - 0.1):
        k.rod("iron", x, y + d - 0.35, Z0 + 0.02, 4.2, 0.13, n=10)
        k.rod("iron", x, y + d - 0.35, Z0 + 0.02, Z0 + 0.5, 0.24, 0.17, 10)
    k.box("wood", c - 1.95, c + 1.95, y + 0.25, y + 2.85, 4.66, 4.90)
    F.giant_chair(k, c, y + 1.75, 4.88, 5.2)


def side_wall(k):
    """店の右の壁: 角の陳列窓と庇、壁に描いた家具の印、2 階の窓"""
    k.box("stone", X0 - 0.08, X1 + 0.08, Y0 - 0.08, Y1 - 1.61, Z0 - 0.02, 0.75)
    a = 38.6
    F.window(k, "+x", X1, a, 0.95, 4.6, 2.6, 4, 1, frame="joinery_hi", sill="stone")
    T.light_window(k, "+x", X1, a, 0.95, 4.6, 2.6, 1, "warm_dim", frame="joinery_hi", nx=4)
    k.wall("joinery", "+x", X1, 35.9, Y1 + 0.1, 0.0, 0.10, 4.12, 4.72)
    Q.awning(k, "+x", X1 + 0.10, 36.0, 41.3, 4.55)
    for i, b in enumerate((39.9, 36.9)):
        Q.tall_window(k, "+x", X1, b, 5.62, 1.5, 2.30, "warm" if i == 0 else None)
    k.wall("stone", "+x", X1, 24.9, 34.9, 0.0, 0.06, 4.70, 8.00)
    k.wall("render", "+x", X1, 25.15, 34.65, 0.0, 0.09, 4.95, 7.75)
    for name, b, w in (("chair", 33.0, 1.7), ("table", 30.2, 2.5), ("bed", 26.9, 2.9)):
        F.icon(k, "joinery", name, "+x", X1 + 0.09, b, 5.32, w, 2.0, 0.0, 0.06)
    Q.barn_door(k, "+x", X1, 32.2, Z0, 2.3, 2.9)
    F.window(k, "+x", X1, 28.0, 1.5, 2.6, 1.6, 3, 2, frame="frame", sill="stone", lintel="stone")


def warehouse(k, P, m):
    x0, x1, y0, y1, h = 9.0, 50.0, 4.6, 16.8, 5.9
    k.box("stone", x0 - 0.1, x1 + 0.1, y0 - 0.1, y1 + 0.1, Z0, 1.0)
    k.box("brick", x0, x1, y0, y1, 0.9, Z0 + h)
    for a in (x0, x1 - 0.3):
        T.gable_wall(k, "brick", "x", a, 0.3, y0, y1, Z0 + h - 0.01, Z0 + h + 3.5)
    Q.gable_roof(k, "x", x0, x1, y0, y1, Z0 + h, Z0 + h + 3.5, "tile", over=0.7, end=0.5, step=0.62, trim="stone")
    k.box("brick_hi", x0 - 0.1, x1 + 0.1, y0 - 0.1, y1 + 0.1, Z0 + h - 0.45, Z0 + h - 0.12)
    # 右の妻: 窓と、上の荷上げの戸・腕木
    ym = (y0 + y1) / 2
    for b in (ym - 4.3, ym + 4.3):
        F.window(k, "+x", x1, b, 1.9, 1.7, 2.2, 2, 3, frame="frame", sill="stone", lintel="stone")
    T.light_window(k, "+x", x1, ym + 4.3, 1.9, 1.7, 2.2, 3, "warm", frame="frame", nx=2)
    Q.barn_door(k, "+x", x1, ym, 1.0, 2.6, 2.7)
    Q.barn_door(k, "+x", x1, ym, 5.1, 2.1, 2.1)
    k.box("wood", x1 - 0.3, x1 + 1.5, ym - 0.17, ym + 0.17, 7.75, 8.1)
    k.bar("iron", (x1 + 1.3, ym, 6.0), (x1 + 1.3, ym, 7.8), 0.11)
    roof_lights(k, x0, x1, ym, y1, Z0 + h, Z0 + h + 3.5)
    # 荷台・戸 2 つ・ひさし
    dz = 1.3
    k.box("stone", X1 + 0.6, x1 + 0.3, y1 + 0.1, 20.4, 0.1, dz - 0.16)
    k.box("dry", X1 + 0.5, x1 + 0.4, y1 + 0.1, 20.5, dz - 0.16, dz)
    k.cap(X1 + 0.5, x1 + 0.4, 20.1, 20.5, dz, 0.09, 0.02)
    Q.barn_door(k, "+y", y1, 39.4, dz, 3.4, 3.1, ajar=1)
    Q.barn_door(k, "+y", y1, 46.0, dz, 3.4, 3.1)
    Q.courses(k, "x", X1 + 0.4, x1 + 0.2, y1 + 2.3, 4.70, y1 - 0.02, 5.50, "tile", 0.6)
    for x in (36.6, 42.7, 49.4):
        k.bar("wood", (x, y1 + 2.1, 4.72), (x, y1 + 0.05, 3.7), 0.18)
        k.bar("wood", (x, y1 + 2.2, 4.78), (x, y1 + 0.05, 5.42), 0.16)
    for x in (39.4, 46.0):
        k.bar("iron", (x, y1 + 2.0, 4.72), (x, y1 + 2.44, 4.56), 0.09)
        O.lamp(k, x, y1 + 2.44, 4.46, 0.12)
    # 荷台の家具（ひさしの下）
    F.wardrobe(k, 42.3, 19.2, dz, 0, 1.2)
    F.sofa(k, 44.8, 19.3, dz, 0, 1.2, "fabric2", "fabric2_hi")
    F.drawers(k, 47.4, 19.2, dz, 0, 1.25)
    F.crate(k, 49.2, 19.0, 1.5, 1.5, 1.4, dz, snow=False)


def roof_lights(k, x0, x1, ym, y1, ze, zr):
    """倉の屋根の明かり取り（手前の斜面）と、棟の換気の小屋根"""
    sl = (zr - ze) / (y1 - ym)

    def at(x, y, up):
        return (x, y, zr - sl * (y - ym) + up)
    for x in (22.0, 29.5, 37.0, 44.5):
        ya, yb = ym + 1.5, ym + 3.9
        for mt, e, d0, d1 in (("frame", 0.0, 0.15, 0.42), ("sky", 0.16, 0.36, 0.46)):
            k.convex(mt, [at(px, py, d) for d in (d0, d1) for px, py in ((x - 1.1 + e, ya + e), (x + 1.1 - e, ya + e), (x + 1.1 - e, yb - e), (x - 1.1 + e, yb - e))], F.QUADS)
    for x in (16.0, 26.0, 41.0):
        k.box("render", x - 1.1, x + 1.1, ym - 0.75, ym + 0.75, zr - 0.5, zr + 0.95)
        for i in range(3):
            k.wall("interior", "+y", ym + 0.75, x - 0.9 + 0.62 * i, x - 0.4 + 0.62 * i, 0.0, 0.03, zr + 0.18, zr + 0.8)
        Q.gable_roof(k, "x", x - 1.1, x + 1.1, ym - 0.75, ym + 0.75, zr + 0.95, zr + 1.5, "slate", over=0.25, end=0.2, step=0.4, ridge="slate_ridge")


def street(k, P, m):
    """敷石の歩道: 街路樹・街灯・ベンチ・店先に出した家具"""
    for i, (x, h, r) in enumerate(((3.4, 5.2, 1.55), (27.6, 5.0, 1.45), (50.2, 5.4, 1.55))):
        Q.street_tree(k, P, m, x, 50.4, h, r, 31 + i)
    for x in (11.2, 35.6):
        Q.street_lamp(k, x, 50.6)
    Q.bench(k, 7.4, 50.4)
    Q.bench(k, 31.6, 50.4)
    z = Z0 + 0.06
    Q.dining_set(k, 5.9, 45.4, z)
    F.wardrobe(k, 10.6, 44.6, z, 0, 1.2)
    k.cap(9.75, 11.45, 44.2, 45.05, z + 1.2 * 2.05, 0.12, 0.02)
    Q.rocking_chair(k, 12.9, 45.2, z)
    F.sofa(k, 26.0, 45.2, z, 0, 1.25)
    F.drawers(k, 28.6, 44.9, z, 0, 1.3)
    k.cap(27.95, 29.25, 44.55, 45.2, z + 1.3 * 0.95, 0.12, 0.02)
    F.chair(k, 30.8, 45.2, z, 0, 1.5, "wood_hi", "fabric2")
    F.chair(k, 32.2, 45.2, z, 0, 1.5, "wood", "fabric")
    Q.seat_snow(k, 26.0, 45.2, z, 1.25, 1.6)
    Q.seat_snow(k, 12.9, 45.2, z + 0.1, 1.4)
    Q.seat_snow(k, 30.8, 45.2, z, 1.5)
    Q.seat_snow(k, 32.2, 45.2, z, 1.5)
    for i, x in enumerate((15.0, 23.0)):
        Q.tub(k, P, m, x, 45.0, 51 + i)


def yard(k, P, m):
    """荷さばき場: 箱馬車・荷車・木枠の荷、右の低い塀と門"""
    Q.furniture_wagon(k, P, m, 46.6, 30.6, (0, 1))
    Q.furniture_wagon(k, P, m, 41.4, 32.4, (0, -1), icon="bed")
    F.handcart(k, P, m, 38.6, 25.6)
    F.crate(k, 38.0, 22.6, 2.2, 1.9, 1.8)
    F.crate(k, 40.4, 22.4, 1.6, 1.6, 1.2)
    F.crate(k, 38.2, 38.8, 1.9, 1.9, 1.5)
    F.crate(k, 38.0, 41.0, 1.6, 1.5, 1.1)
    Q.low_wall(k, 51.8, 52.3, 2.6, 43.0)
    Q.pier(k, 52.0, 43.5)
    Q.pier(k, 40.2, 43.5)
    Q.low_wall(k, 35.6, 39.7, 43.25, 43.75)
    for i, (x, y, h, r) in enumerate(((1.7, 20.4, 5.8, 1.5), (1.6, 1.8, 5.0, 1.3))):
        F.tree(k, P, m, x, y, h, r, 40 + i)
