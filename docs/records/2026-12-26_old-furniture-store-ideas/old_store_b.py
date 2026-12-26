"""古い家具店の見本 案 B「木の店と作業場」（#1330。2x2 タイル）の Blender モデル。MIT License。

横張りの板の壁の大きな切妻の店。手前の妻が正面で、1 階に陳列窓、前に家具を並べた縁台（木の床）と浅い庇。
右に低い木の倉（荷台・引き戸・荷上げの戸）、手前の庭の真ん中に大きな椅子の飾り、箱馬車、歩道と生け垣。
変種は summer・winter。描くのは render_ideas.py。
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import parts_old as Q  # noqa: E402
from parts_old import F, N, O, T, S, Z0, Kit, site  # noqa: E402

CELL = 512
ORIGIN_Y = 288
VARIANTS = ("summer", "winter")
TILES = (S / 2, S / 2, 2, 2)
LANES = (("y", 45.4, 26.0, S + 2),)
X0, X1, Y0, Y1, H, R = 4.0, 25.0, 8.0, 32.6, 7.6, 6.7      # 店（棟は y の向き）
WX, WY0, WY1, WH, WR = 48.6, 7.4, 21.4, 5.2, 4.6            # 倉（棟は x の向き。x は X1 から）
KERB = 46.2
DECK = 0.62


def build(variant):
    P = site("old_store_b", S / 2, S / 2)
    m = Q.mats(P, "ob_")
    m["earth"] = F.ground("ob_earth", (0.345, 0.285, 0.205), P, var=0.05, dirt=(0.215, 0.165, 0.110), noise_=(2.4, 0.09), blobs=[(44, 28, 7, 6, 0.5), (45, 42, 4, 7, 0.4)])
    T.worn_paving(m["earth"], P, None, var=0.0, crack=0.0, oil=0.20, oil_color=(0.200, 0.155, 0.105), dust=0.35, dust_color=(0.43, 0.37, 0.28), lines=LANES)
    m["lawn"] = Q.bmat("ob_lawn", (0.105, 0.165, 0.055), P, rough=0.95, spec=0.08, noise=(1.6, 0.16), noise2=(0.4, 0.10, 0.35, 0.65))
    m["board"] = Q.boards_wall(Q.bmat("ob_board", (0.415, 0.235, 0.110), P, rough=0.8, spec=0.18, noise=(1.4, 0.07)), P)
    m["barn"] = Q.boards_wall(Q.bmat("ob_barn", (0.285, 0.165, 0.092), P, rough=0.85, spec=0.15, noise=(1.4, 0.08)), P)
    m["slate"] = Q.shingle(Q.bmat("ob_slate", (0.170, 0.190, 0.180), P, rough=0.75, spec=0.2, noise=(1.2, 0.07)), P, 0.42, moss=0.5)
    m["roof_w"] = Q.shingle(Q.bmat("ob_roofw", (0.235, 0.200, 0.165), P, rough=0.85, spec=0.15, noise=(1.2, 0.08)), P, 0.36, var=0.08, moss=0.4)
    m["tile_ridge"] = Q.bmat("ob_ridge", (0.265, 0.275, 0.260), P, rough=0.7, spec=0.2, noise=(1.2, 0.06))
    m["deck"] = Q.bmat("ob_deck", (0.420, 0.285, 0.160), P, rough=0.85, spec=0.15, noise=(1.8, 0.08))
    w = T.Wear(m["deck"], P)                                   # 床板の継ぎ目
    w.mul(w.ramp(w.cell(w.x, w.y, 0.42, 9.0, 3.0), 0.0, 1.0, 0.88, 1.10))
    w.mul(w.ramp(w.edge(w.x, 0.42), 0.02, 0.09, 0.66, 1.0))
    w.done()
    m["dry"] = m["deck"].copy()
    if variant == "winter":
        T.winter(P, m, ("earth", "flag", "lawn"))
        T.trodden_snow(m, "earth", P, LANES)
        T.trodden_snow(m, "flag", P, (("x", 49.6, -2.0, S + 2),))
        F.snowy(m["deck"], P, 0.55)
    k = Kit(P, m, "ob")
    k.box("earth", 0, S, 0, KERB, 0, Z0)
    k.box("flag", 0, S, KERB, S - 0.55, 0, Z0 + 0.06)
    k.box("concrete", 0, S, S - 0.55, S, 0, Z0 + 0.08)
    shop(k, P, m)
    front(k, P, m)
    side(k)
    barn(k, P, m)
    garden(k, P, m)
    k.flush()
    return P


def shop(k, P, m):
    dep, ze, zr = 1.6, Z0 + H, Z0 + H + R
    k.box("stone", X0 - 0.12, X1 + 0.12, Y0 - 0.12, Y1 - dep, Z0 - 0.05, Z0 + 0.75)
    k.box("board", X0, X1, Y0, Y1 - dep, Z0, ze)
    # 正面: 1 階の陳列窓 3 つと戸、2 階の陳列窓、屋根裏の窓
    U = (X1 - X0) / 4
    z0, z1 = 1.10, 3.75
    Q.facade_shop(k, X0, Y1, U, 4, z0, z1, dep, ("living", None, "dining", "bed"), (0, None, 2, 3), "joinery", "joinery", skip=(1,), panes=2, m0=0.42)
    a = X0 + 1.5 * U                                           # 入口
    k.box("joinery", a - U / 2 + 0.40, a + U / 2 - 0.40, Y1 - dep, Y1 - 0.40, Z0, z1 + 0.3)
    for s in (-1, 1):
        lo, hi = sorted((a + s * 0.06, a + s * 1.55))
        for g, b0, b1 in (("glass_lo", 1.35, 2.75), ("glass_hi", 2.95, 3.6)):
            k.wall(g, "+y", Y1 - 0.40, lo + 0.12, hi - 0.12, 0, 0.03, b0, b1)
            k.wall(F.lit(k, g, "entrance"), "+y", Y1 - 0.40, lo + 0.24, hi - 0.24, 0, 0.045, b0 + 0.1, b1 - 0.1)
    k.box("frame", X0 - 0.05, X1 + 0.05, Y1 - dep, Y1 + 0.10, z1 + 0.5, z1 + 0.85)
    k.box("board", X0, X1, Y1 - dep, Y1, z1 + 0.85, ze)
    T.gable_wall(k, "board", "y", Y1 - 0.3, 0.3, X0, X1, ze - 0.01, zr)
    T.gable_wall(k, "board", "y", Y0, 0.3, X0, X1, ze - 0.01, zr)
    c = (X0 + X1) / 2
    for i, q in enumerate((X0 + 2.9, X0 + 6.6, X1 - 6.6, X1 - 2.9)):
        Q.tall_window(k, "+y", Y1, q, 5.55, 1.6, 2.15, "warm" if i in (1, 2) else None)
    k.wall("frame", "+y", Y1, X0 + 1.2, X1 - 1.2, 0.0, 0.12, ze + 0.30, ze + 0.60)
    # 破風の印の板（クリームの板に、濃い緑のソファ）
    k.wall("joinery", "+y", Y1, c - 3.75, c + 3.75, 0.0, 0.10, ze + 0.85, ze + 3.15)
    k.wall("render", "+y", Y1, c - 3.5, c + 3.5, 0.0, 0.14, ze + 1.05, ze + 2.95)
    F.icon(k, "joinery", "sofa", "+y", Y1 + 0.14, c, ze + 1.22, 4.0, 1.55, 0.0, 0.06)
    F.window(k, "+y", Y1, c, ze + 3.70, 1.3, 1.2, 2, 1, frame="frame", sill="frame")
    for x in (X0 + 0.02, X1 - 0.02):                            # 角の板
        k.box("frame", x - 0.22, x + 0.22, Y1 - 0.20, Y1 + 0.10, z1 + 0.85, ze - 0.05)
    k.box("frame", X1 - 0.2, X1 + 0.09, Y1 - 0.45, Y1 - 0.21, 0.95, ze - 0.05)
    Q.gable_roof(k, "y", Y0, Y1, X0, X1, ze, zr, "slate", over=1.0, end=0.85, step=0.66)
    Q.stack(k, c + 3.4, c + 4.6, 13.6, 15.6, ze + 3.4, zr + 1.5, 2)
    for y in (17.4, 25.2):                                      # 右の斜面の屋根窓
        dormer(k, y, ze, zr)


def dormer(k, y, ze, zr):
    c = (X0 + X1) / 2
    xf, w = X1 - 1.6, 1.3
    zb = ze + (zr - ze) * (X1 - xf) / (X1 - c)
    k.box("board", xf - 4.0, xf, y - w, y + w, zb - 0.4, zb + 1.9)
    F.window(k, "+x", xf, y, zb + 0.40, 1.45, 1.25, 2, 1, frame="frame", sill="frame")
    T.light_window(k, "+x", xf, y, zb + 0.40, 1.45, 1.25, 1, "warm", frame="frame", nx=2)
    T.gable_wall(k, "board", "x", xf - 0.3, 0.3, y - w, y + w, zb + 1.88, zb + 3.0)
    Q.gable_roof(k, "x", xf - 5.0, xf, y - w, y + w, zb + 1.9, zb + 3.05, "slate", over=0.3, end=0.3, step=0.55)


def front(k, P, m):
    """縁台: 木の床・段・浅い庇、並べた家具（庇の外の家具は、冬に雪がのる）"""
    y1 = Y1 + 5.0
    zd = Z0 + DECK
    k.box("stone", X0 - 0.4, X1 + 0.6, Y1 + 0.12, y1 - 0.12, 0.05, zd - 0.18)
    k.box("deck", X0 - 0.6, X1 + 0.8, Y1 + 0.02, y1, zd - 0.18, zd)
    a = X0 + 1.5 * (X1 - X0) / 4
    k.box("deck", a - 2.0, a + 2.0, y1, y1 + 0.55, 0.05, Z0 + 0.40)
    k.box("deck", a - 2.0, a + 2.0, y1 + 0.55, y1 + 1.1, 0.05, Z0 + 0.20)
    # 庇（柱 6 本）
    yp, zt = Y1 + 1.25, 4.32
    Q.courses(k, "x", X0 - 0.6, X1 + 0.6, yp + 0.35, zt, Y1 + 0.04, 4.95, "slate", 0.6)
    k.box("frame", X0 - 0.5, X1 + 0.5, yp - 0.02, yp + 0.24, zt - 0.36, zt - 0.02)
    for i in range(5):
        x = X0 - 0.3 + (X1 - X0 + 0.6) * i / 4
        k.box("frame", x - 0.15, x + 0.15, yp - 0.02, yp + 0.22, zd, zt - 0.3)
    # 家具: 左から 食卓と椅子・洋服だんす | 入口 | 揺り椅子 2 つ・ソファ・引き出し・ベッド
    y = Y1 + 3.4
    F.table(k, 6.3, y, zd, 0, 1.35, "wood", "wood_hi", 1.7)
    F.chair(k, 4.5, y, zd, 1, 1.5, "wood", "fabric2")
    F.chair(k, 8.1, y, zd, 3, 1.5, "wood", "fabric2")
    Q.rocking_chair(k, 14.4, y, zd, 1.55, "wood_hi", "fabric2")
    F.sofa(k, 17.2, y, zd, 0, 1.35)
    F.wardrobe(k, 19.9, y - 0.4, zd, 0, 1.25)
    Q.rocking_chair(k, 21.9, y, zd, 1.55, "wood", "fabric")
    F.drawers(k, 24.1, y, zd, 0, 1.4)
    k.cap(6.3 - 1.12, 6.3 + 1.12, y - 0.62, y + 0.62, zd + 1.35 * 0.77, 0.11, 0.02)
    for x in (14.4, 21.9):
        Q.seat_snow(k, x, y, zd + 0.1, 1.55)
    Q.seat_snow(k, 17.2, y, zd, 1.35, 1.6)
    k.cap(19.0, 20.8, y - 0.8, y + 0.05, zd + 1.25 * 2.05, 0.13, 0.02)
    k.cap(24.1 - 0.75, 24.1 + 0.75, y - 0.37, y + 0.35, zd + 1.4 * 0.95, 0.12, 0.02)


def side(k):
    """店の右の壁（倉より手前の所）の窓"""
    for b in (24.6, 28.6):
        F.window(k, "+x", X1, b, 1.7, 2.3, 2.3, 3, 2, frame="frame", sill="frame", lintel="frame")
    T.light_window(k, "+x", X1, 28.6, 1.7, 2.3, 2.3, 2, "warm", frame="frame", nx=3)


def barn(k, P, m):
    ze, zr = Z0 + WH, Z0 + WH + WR
    x0, ym = X1 + 0.02, (WY0 + WY1) / 2
    k.box("stone", x0, WX + 0.12, WY0 - 0.12, WY1 + 0.12, Z0 - 0.05, Z0 + 0.7)
    k.box("barn", x0, WX, WY0, WY1, Z0, ze)
    T.gable_wall(k, "barn", "x", WX - 0.3, 0.3, WY0, WY1, ze - 0.01, zr)
    Q.gable_roof(k, "x", x0 + 0.5, WX, WY0, WY1, ze, zr, "roof_w", over=0.8, end=0.7, step=0.62)
    for y in (WY0 + 0.05, WY1 - 0.05):
        k.box("frame", WX - 0.2, WX + 0.1, y - 0.2, y + 0.2, Z0 + 0.7, ze - 0.1)
    for b in (WY0 + 3.0, WY1 - 3.0):
        F.window(k, "+x", WX, b, 2.0, 1.8, 1.7, 2, 2, frame="frame", sill="frame", lintel="frame")
    T.light_window(k, "+x", WX, WY1 - 3.0, 2.0, 1.8, 1.7, 2, "warm", frame="frame", nx=2)
    Q.barn_door(k, "+x", WX, ym, 5.0, 2.4, 2.5, frame="frame")
    k.box("wood", WX - 0.3, WX + 1.7, ym - 0.17, ym + 0.17, 8.05, 8.4)
    k.bar("iron", (WX + 1.45, ym, 6.0), (WX + 1.45, ym, 8.1), 0.11)
    # 荷台と引き戸・庇
    dz = 1.2
    k.box("stone", x0 + 2.6, WX - 0.1, WY1 + 0.13, WY1 + 3.4, 0.1, dz - 0.2)
    k.box("dry", x0 + 2.5, WX, WY1 + 0.13, WY1 + 3.5, dz - 0.2, dz)
    k.cap(x0 + 2.5, WX, WY1 + 3.05, WY1 + 3.5, dz, 0.09, 0.02)
    Q.barn_door(k, "+y", WY1, 32.6, dz, 3.6, 3.0, frame="frame", ajar=1)
    Q.barn_door(k, "+y", WY1, 42.6, dz, 3.6, 3.0, frame="frame")
    F.window(k, "+y", WY1, 37.6, 2.5, 2.2, 1.4, 3, 1, frame="frame", sill="frame")
    T.light_window(k, "+y", WY1, 37.6, 2.5, 2.2, 1.4, 1, "warm", frame="frame", nx=3)
    Q.courses(k, "x", x0 + 2.4, WX - 0.1, WY1 + 2.6, 4.35, WY1 + 0.04, 5.05, "roof_w", 0.6)
    for x in (x0 + 3.0, 37.6 - 2.4, 37.6 + 2.4, WX - 0.6):
        k.bar("wood", (x, WY1 + 2.35, 4.30), (x, WY1 + 0.05, 3.2), 0.18)
    for x in (32.6, 42.6):
        k.bar("iron", (x, WY1 + 2.3, 4.36), (x, WY1 + 2.74, 4.22), 0.09)
        O.lamp(k, x, WY1 + 2.74, 4.12, 0.12)
    y = WY1 + 2.3
    F.wardrobe(k, 35.4, y, dz, 0, 1.2)
    F.sofa(k, 38.0, y, dz, 0, 1.25, "fabric2", "fabric2_hi")
    F.crate(k, 40.6, y, 1.6, 1.5, 1.5, dz, snow=False)
    F.bed(k, 46.4, y + 0.1, dz, 3, 1.1, "wood", "linen", "fabric", 1.3)
    k.box("tile_ridge", 30.0, 30.9, ym - 0.45, ym + 0.45, zr - 0.3, zr + 1.0)      # 棟の換気の箱
    k.box("tile_ridge", 42.0, 42.9, ym - 0.45, ym + 0.45, zr - 0.3, zr + 1.0)
    for x in (30.45, 42.45):
        k.frustum("slate", (x - 0.75, x + 0.75, ym - 0.75, ym + 0.75), zr + 1.0, (x - 0.08, x + 0.08, ym - 0.08, ym + 0.08), zr + 1.6)
        k.cap(x - 0.7, x + 0.7, ym - 0.7, ym + 0.7, zr + 1.05, 0.5, 0.0)


def garden(k, P, m):
    """手前の庭: 椅子の飾り・箱馬車・荷・生け垣・歩道の街灯と木"""
    cx, cy = 34.0, 39.6
    k.rod("stone", cx, cy, 0.05, Z0 + 0.45, 3.7, n=36)
    k.rod("lawn", cx, cy, 0.05, Z0 + 0.52, 3.3, n=36)
    k.disc(cx, cy, Z0 + 0.50, 3.3, 0.12)
    for i in range(10):
        t = math.tau * i / 10
        if "snow" not in m:
            k.rod("bloom", cx + 2.75 * math.cos(t), cy + 2.75 * math.sin(t), Z0 + 0.45, Z0 + 0.85, 0.52, 0.34, 9)
    k.box("stone", cx - 2.0, cx + 2.0, cy - 1.9, cy + 1.8, 0.05, Z0 + 0.8)
    F.giant_chair(k, cx, cy, Z0 + 0.78, 5.6)
    Q.furniture_wagon(k, P, m, 45.8, 34.6, (0, 1), icon="chair")
    F.handcart(k, P, m, 31.0, 28.4)
    F.crate(k, 37.4, 27.2, 2.1, 1.9, 1.7)
    F.crate(k, 39.8, 27.0, 1.6, 1.6, 1.1)
    # 生け垣（歩道との境。入口と車の口を空ける）
    a = X0 + 1.5 * (X1 - X0) / 4
    for i, (x0, x1) in enumerate(((1.0, a - 2.6), (a + 2.6, 28.4))):
        k.box("lawn", x0, x1, 39.6, 45.6, 0.05, Z0 + 0.05)
        F.hedge(P, m, x0, x1, 44.4, 45.8, 1.0, 61 + i)
    k.box("flag", a - 1.9, a + 1.9, Y1 + 6.1, KERB, 0.05, Z0 + 0.055)
    F.hedge(P, m, 51.0, 52.3, 26.0, 45.6, 1.0, 64)
    for i, (x, y, h, r) in enumerate(((2.8, 42.4, 6.2, 1.9), (24.6, 42.2, 5.4, 1.6), (2.2, 4.4, 6.2, 1.5), (50.6, 24.0, 5.6, 1.5))):
        F.tree(k, P, m, x, y, h, r, 70 + i)
    for x in (6.0, 28.8, 50.6):
        Q.street_lamp(k, x, 50.9)
    for x in (18.6, 37.6):
        Q.bench(k, x, 50.6)
    for i, x in enumerate((a - 2.6, a + 2.6)):
        Q.tub(k, P, m, x, 47.2, 81 + i)
