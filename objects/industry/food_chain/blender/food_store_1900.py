"""食料品店（1959 年まで。2x2 タイル。#1606）の Blender モデル「市場の館」。MIT License。

高い身廊の両脇に低い側廊の付く、れんがの市場の建物。正面に大きな半円の窓とりんごの印、棟に沿ってガラスの越屋根。右の側廊のアーチの前に果物と野菜の台、
右の広場に布の屋根の屋台、手前の歩道に石の噴水、裏に石の荷台とひさし。
看板は食べ物の形の印だけ（文字・会社の名前は入れない）。座標は敷地の北の角が原点（x = 画面の右下、y = 画面の左下、z = 上。m）。

変種は夏（summer）と雪（winter）の 4 向き（_1〜_3）。描くのは render_food_store_1900.py。
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import parts_food_store as D  # noqa: E402
from parts_food_store import B, F, N, Q, T, S, Z0  # noqa: E402

CELL, ORIGIN_Y = 512, 288
VARIANTS = D.turned_variants(("summer", "winter"))   # 配置 1〜3 は末尾に _1〜_3
TILES = (S / 2, S / 2, 2, 2)
X0, XA, XB, X1, Y0, Y1 = 2.6, 9.4, 24.6, 31.4, 5.0, 40.0    # 側廊・身廊・側廊
XM = (XA + XB) / 2
HA, HB, H, RISE = 4.7, 6.7, 9.0, 4.2
LANES = (("y", 44.4, 3.0, S),)


def build(variant):
    season, layout = D.split_layout(variant)
    P = D.site("food_store_1900", S / 2, S / 2)
    m = D.mats(P, "fo_", (0.045, 0.075, 0.125))
    D.slates(m, P, "slate", (0.158, 0.178, 0.198))
    D.ground(m, P, "setts", (0.300, 0.265, 0.220), (1.1, 1.1), LANES, 0.22)
    if season == "winter":
        D.seed_winter(P, m, ("setts", "flag"))
        T.trodden_snow(m, "setts", P, (("y", 44.4, 3.0, S), ("y", 35.6, 3.0, 44.0)))
        T.trodden_snow(m, "flag", P, (("x", 48.6, -2.0, S + 2),))
    k = D.Kit(P, m, "fo")
    e = D.KERB_IN
    k.box("setts", e, S - e, e, 44.4, 0, Z0)
    k.box("flag", e, S - e, 44.4, S - 0.55, 0, Z0 + 0.06)
    D.kerb(k)
    hall(k)
    roof_monitor(k)
    aisles(k)
    front_arch(k)
    rear_dock(k)
    market_stalls(k, P, m)
    plaza_fountain(k, P, m)
    k.flush()
    D.turn_site(P, layout)
    return P


def hall(k):
    """身廊と側廊の壁・屋根・高窓"""
    k.box("brick", X0, X1, Y0, Y1, Z0, HA)
    k.box("stone", X0 - 0.1, X1 + 0.1, Y0 - 0.1, Y1 + 0.1, Z0, 0.8)
    k.box("brick", XA, XB, Y0, Y1, Z0, H)
    for y in (Y0, Y1 - 0.4):
        T.gable_wall(k, "brick", "y", y, 0.4, XA, XB, H - 0.01, H + RISE)
        for lo, hi in ((X0, XA), (X1, XB)):                                    # 側廊の妻の三角
            k.convex("brick", [(x, yy, z) for yy in (y, y + 0.4) for x, z in ((lo, HA), (hi, HA), (hi, HB))], [(0, 1, 2), (3, 4, 5), (0, 1, 4, 3), (1, 2, 5, 4), (2, 0, 3, 5)])
    Q.gable_roof(k, "y", Y0, Y1, XA, XB, H, H + RISE, "slate", over=0.7, end=0.45, trim="stone", ridge="slate_ridge")
    for bE, bR in ((X0 - 0.7, XA), (X1 + 0.7, XB)):
        Q.courses(k, "y", Y0 - 0.4, Y1 + 0.4, bE, HA - 0.15, bR, HB, "slate")
        for y in (Y0 - 0.38, Y1 + 0.2):
            k.convex("stone", [(b, yy, z) for yy in (y, y + 0.2) for b, z in ((bE, HA - 0.55), (bE, HA + 0.08), (bR, HB + 0.25), (bR, HB - 0.4))], F.QUADS)
        w = sorted((bE, bE + (0.14 if bE < bR else -0.14)))
        k.box("frame", *w, Y0 - 0.3, Y1 + 0.3, HA - 0.45, HA - 0.02)
    for sd, p in (("+x", XB), ("-x", XA)):
        k.wall("slate_ridge", sd, p, Y0, Y1, 0, 0.16, HB - 0.05, HB + 0.16)      # 側廊の屋根が壁に当たる所の鉛の水切り
        for i in range(7):                                                     # 高窓の列
            y = Y0 + (Y1 - Y0) * (i + 0.5) / 7
            F.window(k, sd, p, y, HB + 0.40, 3.4, 1.30, 4, 1, frame="frame", sill=None)
            if i in (1, 2, 5):                                                 # 高窓の灯りは、1 階より弱く
                T.light_window(k, sd, p, y, HB + 0.40, 3.4, 1.30, 1, "floor", frame="frame", nx=4)


# ---------- 棟の越屋根 ----------


def roof_monitor(k):
    """棟に沿って長く続く、ガラスの越屋根（夜は点けない）"""
    z, w, y0, y1 = H + RISE, 2.4, 8.6, 36.4
    k.box("render", XM - w, XM + w, y0, y1, z - 1.5, z + 0.9)
    T.gable_wall(k, "render", "y", y1 - 0.3, 0.3, XM - w, XM + w, z + 0.88, z + 2.1)
    T.gable_wall(k, "render", "y", y0, 0.3, XM - w, XM + w, z + 0.88, z + 2.1)
    n = 8
    for i in range(n):
        y = y0 + (y1 - y0) * (i + 0.5) / n
        for sd, p in (("+x", XM + w), ("-x", XM - w)):
            F.window(k, sd, p, y, z - 0.75, 2.7, 1.30, 3, 1, frame="frame", sill=None, lo="glass_hi")
    for sd, p in (("+y", y1), ("-y", y0)):
        F.window(k, sd, p, XM, z - 0.1, 2.4, 1.1, 3, 1, frame="frame", sill=None, lo="glass_hi")
    Q.gable_roof(k, "y", y0, y1, XM - w, XM + w, z + 0.9, z + 2.2, "slate", over=0.45, end=0.35, step=0.55, trim="frame", ridge="slate_ridge")


# ---------- 正面 ----------
def piers(k, y=Y1):
    for a in (XA, XB - 0.7):
        k.wall("brick_hi", "+y", y, a, a + 0.7, 0, 0.3, Z0, H + 0.3)
        k.wall("stone", "+y", y, a - 0.1, a + 0.8, 0, 0.42, H + 0.3, H + 0.65)


def entrances(k):
    """1 階の 3 つのアーチ: 真ん中が入口、両脇が台"""
    k.wall("stone", "+y", Y1, XA + 0.7, XB - 0.7, 0, 0.16, 4.42, 4.68)
    for q in (-4.7, 0.0, 4.7):
        D.arch(k, "stone", "+y", Y1, XM + q, Z0, 3.9, 4.0, 0, 0.14)
        D.arch(k, "interior", "+y", Y1, XM + q, Z0, 3.2, 3.55, 0, 0.17)
        if q:
            D.arch_light(k, "interior", "warm_dim", "+y", Y1, XM + q, Z0, 3.2, 3.55, 0.17)
    D.doors(k, "+y", Y1 + 0.05, XM, 2.8, 2.5, "joinery_hi")
    for q in (-4.7, 4.7):
        D.stand(k, XM + q, Y1 + 0.1, 3.7, 0, D.MIX if q < 0 else D.FRUIT, 3, open_air=True)


def aisles(k):
    """側廊: 正面のアーチ・日よけ・台と、左右の壁のアーチ"""
    for x0, x1, kd in ((X0, XA, D.VEG), (XB, X1, D.MIX)):
        c = (x0 + x1) / 2
        D.arch(k, "stone", "+y", Y1, c, Z0, 5.2, 4.2, 0, 0.14)
        D.arch(k, "interior", "+y", Y1, c, Z0, 4.5, 3.8, 0, 0.17)
        D.awning(k, "+y", Y1 + 0.15, c - 2.9, c + 2.9, 3.95, 2.4, 0.9, "aw_blue")
        D.stand(k, c, Y1 + 0.2, 5.2, 0, kd, 3)
    n = 6
    for i in range(n):
        y = Y0 + (Y1 - Y0) * (i + 0.5) / n
        for sd, p in (("+x", X1), ("-x", X0)):
            D.arch(k, "stone", sd, p, y, Z0, 4.7, 4.05, 0, 0.12)
            D.arch(k, "interior", sd, p, y, Z0, 4.0, 3.65, 0, 0.15)
            if sd == "+x" or i % 2:
                D.arch_light(k, "interior", "warm_dim", sd, p, y, Z0, 4.0, 3.65, 0.15)
        D.stand(k, X1 + 0.2, y, 4.2, 1, (D.FRUIT, D.VEG, D.BAKED)[i % 3], 2, z0=0.6, open_air=True)
        if i % 2:
            D.stand(k, X0 - 0.2, y, 4.0, 3, (D.VEG, D.MIX)[i % 4 // 2], 2, z0=0.6, deep=0.7, open_air=True)
        else:
            k.wall("joinery", "-x", X0, y - 1.9, y + 1.9, 0, 0.18, Z0, 2.3)
            for q in (-0.95, 0.95):
                k.wall("joinery_hi", "-x", X0, y + q - 0.8, y + q + 0.8, 0, 0.22, 0.55, 0.75)
                k.wall("joinery_hi", "-x", X0, y + q - 0.8, y + q + 0.8, 0, 0.22, 1.85, 2.05)
    for i in range(n + 1):
        y = Y0 + (Y1 - Y0) * i / n
        for sd, p in (("+x", X1), ("-x", X0)):
            k.wall("brick_hi", sd, p, max(Y0, y - 0.35), min(Y1, y + 0.35), 0, 0.22, Z0, HA - 0.4)


def fan(k, side, p, a, z, w, h, bars, rows, surround="stone", rim=0.45):
    """大きな半円の頭の窓: 石の枠・ガラス・縦横の桟（夜は桟の間のガラスが点く）"""
    r, zc = w / 2, z + h - w / 2
    D.arch(k, surround, side, p, a, z - 0.25, w + 2 * rim, h + 0.25 + rim, 0, 0.16, 20)
    D.arch(k, "glass_hi", side, p, a, z, w, h, 0, 0.20, 20)
    qs = [w * (i / (bars + 1) - 0.5) for i in range(bars + 2)]
    for q in qs[1:-1]:
        k.wall("frame", side, p, a + q - 0.09, a + q + 0.09, 0, 0.28, z, zc + (r * r - q * q) ** 0.5)
    zs = [z, *rows, z + h]
    for q0, q1 in zip(qs, qs[1:]):
        for z0, z1 in zip(zs, zs[1:]):
            e = max(abs(q0), abs(q1))
            top = min(z1, zc + max(0.0, r * r - e * e) ** 0.5)
            if top - z0 > 0.7:
                k.wall(F.lit(k, "glass_hi", "warm_dim"), side, p, a + q0 + 0.2, a + q1 - 0.2, 0, 0.215, z0 + 0.2, top - 0.2)
    for v in rows:
        e = (r * r - max(0.0, v - zc) ** 2) ** 0.5
        k.wall("frame", side, p, a - e, a + e, 0, 0.26, v - 0.08, v + 0.08)


# ---------- 正面の大窓と印 ----------
def front_arch(k):
    """大きな半円の窓の真ん中に、りんごの丸い看板"""
    piers(k)
    entrances(k)
    fan(k, "+y", Y1, XM, 5.15, 9.7, 5.2, 5, (6.7, 8.3))
    D.roundel(k, "apple", "+y", Y1 + 0.25, XM, 8.0, 1.75, "joinery")


# ---------- 裏の面 ----------


def rear_dock(k):
    """石の荷台と、木の柱のスレートのひさし。荷台に木箱・牛乳の缶・袋"""
    z, a0, a1 = 1.15, 6.4, 27.6
    # ひさしは身廊の幅で、低く浅くする（広く高いと、向き 0・1 で館の角の後ろに端と柱だけがのぞく）
    c0, c1 = XA, XB
    fan(k, "-y", Y0, XM, 6.25, 7.5, 3.6, 4, (7.4,))
    k.box("stone", a0, a1, 1.5, Y0, 0.1, z - 0.14)
    k.box("concrete", a0 - 0.1, a1 + 0.1, 1.4, Y0, z - 0.14, z)
    k.cap(a0, a1, 1.4, 2.0, z, 0.10, 0.02)
    for q, aj in ((-5.6, 0), (0, 1), (5.6, 0)):
        Q.barn_door(k, "-y", Y0 - 0.1, XM + q, z, 3.0, 2.8, ajar=aj)
    Q.courses(k, "x", c0, c1, 2.4, 3.45, Y0, 4.45, "slate")
    k.box("wood", c0, c1, 2.55, 2.79, 3.2, 3.44)
    for i in range(5):
        x = c0 + 0.25 + (c1 - c0 - 0.5) * i / 4
        k.box("wood_hi", x - 0.13, x + 0.13, 2.54, 2.80, z - 0.02, 3.25)
        for s in (-1, 1):
            if c0 < x + s < c1:
                k.bar("wood", (x, 2.67, 2.55), (x + s * 0.75, 2.67, 3.25), 0.16)
    for x, w, h in ((8.4, 1.5, 1.2), (14.2, 1.4, 1.1), (23.4, 1.5, 1.25)):
        N.crate4(k, x, 3.0, w, 1.4, h, z, snow=False)
    for i in range(4):
        D.churn(k, 18.6 + 0.75 * (i % 3), 2.5 + 0.7 * (i // 3), z)
    for i in range(3):                                                         # 荷台へ上がる石段
        k.box("stone", a1, a1 + 0.45 * (3 - i), 2.6, 4.7, 0.1, Z0 + 0.32 * (i + 1))
    for c in ((X0 + XA) / 2 - 0.6, (XB + X1) / 2 + 0.6):
        B.back_window(k, "-y", Y0, c, 1.9, 1.6, 1.8, "warm", 2, 2)


# ---------- 右の広場の売り場 ----------
def market_stalls(k, P, m):
    """布の屋根の屋台 6 台。縞は 3 台だけで、あとは無地の生成り。並びは少し不ぞろい。屋根の無い荷車と木箱には、冬に雪が薄く載る"""
    for x, y, w, a, b, kd in ((39.4, 8.6, 5.0, "aw_red", "aw_w", D.VEG), (40.1, 16.6, 4.4, "aw_canvas", "aw_canvas", D.FRUIT), (39.2, 26.6, 5.2, "aw_leaf", "aw_w", D.MIX),
                              (40.0, 34.6, 4.4, "aw_ecru", "aw_ecru", D.BAKED), (48.6, 12.4, 4.6, "aw_ecru", "aw_ecru", D.BAKED), (48.0, 22.4, 5.0, "aw_blue", "aw_w", D.FRUIT)):
        D.stall(k, x, y, w, 1, a, kd, b=b)
    D.farm_wagon(k, P, m, 47.8, 32.6, 0)
    D.handcart(k, P, m, 43.8, 4.0, ("apple", "cabbage"))
    D.crates(k, 48.6, 5.4, 3)
    D.barrel(k, 44.2, 13.6, "apple")
    D.barrel(k, 44.4, 14.7, "potato")
    D.sacks(k, 38.6, 21.2, 3, 7)
    D.low_bins(k, 39.6, 30.4, 2, ("cabbage", "potato"), 1)


# ---------- 手前の歩道の広場 ----------


def plaza_fountain(k, P, m):
    """街路樹・街灯・ベンチと、右の角に石の丸い噴水・桶の植木"""
    D.street(k, P, m, ((3.6, 5.2, 1.5), (30.6, 5.2, 1.5)), (12.0, 35.4), (7.6,))
    x, y = 44.6, 46.9
    k.rod("flag", x, y, 0.1, Z0 + 0.10, 4.6, n=40)
    k.lathe("stone", (x, y, Z0), ((2.75, 0.05), (2.75, 0.55), (2.9, 0.58), (2.9, 0.78), (2.35, 0.78), (2.35, 0.3)), n=36)
    k.rod("snow" if "snow" in k.m else "water", x, y, Z0, Z0 + 0.60, 2.4, n=36)
    k.lathe("stone", (x, y, Z0), ((0.55, 0.5), (0.42, 0.9), (0.30, 1.7), (0.45, 1.9), (1.25, 2.15), (1.30, 2.35), (1.05, 2.35), (0.2, 2.2), (0.18, 3.0), (0.32, 3.15), (0.0, 3.5)), n=24)
    if "snow" not in k.m:
        k.rod("water", x, y, Z0 + 2.2, Z0 + 2.30, 1.08, n=24)
    k.disc(x, y, Z0 + 2.3, 1.2, 0.14)
    if "snow" in k.m:                                                          # 水盤の縁の雪
        k.lathe("snow", (x, y, Z0), ((2.86, 0.76), (2.80, 0.90), (2.45, 0.90), (2.39, 0.76)), n=36)
    for a in (35, 145, 215, 325):
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
        Q.tub(k, P, m, x + 4.1 * c, y + 4.1 * s, 80 + a, 0.55)
    Q.bench(k, x - 4.6, y + 3.6)
    Q.bench(k, x + 3.6, y + 4.0)
    D.low_bins(k, 17.0, 47.2, 4, ("cabbage", "orange", "potato", "apple"))
    D.sacks(k, 24.0, 46.8, 3, 5)
