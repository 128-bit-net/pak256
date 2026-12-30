"""食料品店（1959 年まで。2x2 タイル。#1606）の Blender モデル「市場の館」。MIT License。

高い身廊の両脇に低い側廊の付く、れんがの市場の建物。正面に大きな半円の窓、棟に換気の小塔。右の側廊のアーチの前に果物と野菜の台、右の広場に布の屋根の屋台。
看板は食べ物の形の印だけ（文字・会社の名前は入れない）。座標は敷地の北の角が原点（x = 画面の右下、y = 画面の左下、z = 上。m）。

変種は夏（summer）と雪（winter）の 4 向き（_1〜_3）。精細化の案は、土台との差分を ASPECTS の観点ごとに持ち、
"summer-o_roof1-o_back2_2" のような名前で組み合わせて描く（parts_food_store.py の Variants・split）。
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import parts_food_store as D  # noqa: E402
from parts_food_store import B, F, N, Q, T, S, Z0  # noqa: E402

CELL, ORIGIN_Y = 512, 288
ASPECTS = ("o_roof", "o_front", "o_stall", "o_plaza", "o_back")
VARIANTS = D.Variants(ASPECTS)
TILES = (S / 2, S / 2, 2, 2)
X0, XA, XB, X1, Y0, Y1 = 2.6, 9.4, 24.6, 31.4, 5.0, 40.0    # 側廊・身廊・側廊
XM = (XA + XB) / 2
HA, HB, H, RISE = 4.7, 6.7, 9.0, 4.2
LANES = (("y", 44.4, 3.0, S),)


def build(variant):
    season, layout, pick = D.split(variant)
    P = D.site("food_store_1900", S / 2, S / 2)
    m = D.mats(P, "fo_", (0.045, 0.075, 0.125))
    D.slates(m, P, "slate", (0.158, 0.178, 0.198))
    m["tile"] = T.bmat("fo_tile", (0.310, 0.128, 0.082), P, rough=0.8, spec=0.2, noise=(1.2, 0.06), noise2=(0.3, 0.03, 0.35, 0.65))
    Q.shingle(m["tile"], P, 0.28, var=0.12, moss=0.35)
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
    (roof_tower, roof_monitor, roof_dormers)[pick.get("o_roof", 0)](k)
    aisles(k)
    (front_arch, front_three, front_steps)[pick.get("o_front", 0)](k)
    (rear_plain, rear_dock, rear_annex)[pick.get("o_back", 0)](k)
    (market_stalls, market_shed, market_parasols)[pick.get("o_stall", 0)](k, P, m)
    (plaza_street, plaza_fountain, plaza_flowers)[pick.get("o_plaza", 0)](k, P, m)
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
            if i in (1, 2, 5):
                T.light_window(k, sd, p, y, HB + 0.40, 3.4, 1.30, 1, "warm_dim", frame="frame", nx=4)


# ---------- 観点 o_roof: 屋根の形 ----------
def roof_tower(k):
    """土台: 棟の真ん中に、換気の小塔 1 つ"""
    z = H + RISE
    k.box("render", XM - 1.5, XM + 1.5, 20.6, 23.6, z - 1.0, z + 1.9)
    k.box("stone", XM - 1.6, XM + 1.6, 20.5, 23.7, z + 1.68, z + 1.9)
    for sd, p, a in (("+y", 23.6, XM), ("-y", 20.6, XM), ("+x", XM + 1.5, 22.1), ("-x", XM - 1.5, 22.1)):
        for q in (-0.7, 0.7):
            D.arch(k, "interior", sd, p, a + q, z + 0.35, 0.9, 1.25, 0, 0.05)
    Q.hip(k, XM - 1.5, XM + 1.5, 20.55, 23.65, z + 1.9, 1.7, "slate", o=0.45, step=0.45, ridge="slate_ridge")
    k.rod("iron", XM, 22.1, z + 3.6, z + 4.8, 0.09, n=8)


def roof_monitor(k):
    """案 1: 棟に沿って長く続く、ガラスの越屋根"""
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


def roof_dormers(k):
    """案 2: 斜面に、三角の破風の明かり窓を 3 つずつ（家具店の屋根裏の窓と同じ作りで大きい）。棟には小塔"""
    roof_tower(k)
    w, zb, zt = 1.75, H + 0.75, H + 2.55
    for y in (11.5, 22.5, 33.5):
        for sd, s in (("+x", 1), ("-x", -1)):
            p = XM + s * 5.7
            k.box("render", *sorted((p, p - s * 3.6)), y - w, y + w, zb, zt)
            F.window(k, sd, p, y, zb + 0.45, 2.2, 1.15, 3, 1, frame="frame", sill="stone")
            T.gable_wall(k, "render", "x", p - (0.3 if s > 0 else 0.0), 0.3, y - w, y + w, zt - 0.01, zt + 1.2)
            Q.gable_roof(k, "x", *sorted((p, XM + s * 0.6)), y - w, y + w, zt, zt + 1.3, "slate", over=0.35, end=0.3, step=0.5, trim="frame", ridge="slate_ridge")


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
        D.stand(k, XM + q, Y1 + 0.1, 3.7, 0, D.MIX if q < 0 else D.FRUIT, 3)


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
        D.stand(k, X1 + 0.2, y, 4.2, 1, (D.FRUIT, D.VEG, D.BAKED)[i % 3], 2, z0=0.6)
        if i % 2:
            D.stand(k, X0 - 0.2, y, 4.0, 3, (D.VEG, D.MIX)[i % 4 // 2], 2, z0=0.6, deep=0.7)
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


# ---------- 観点 o_front: 正面の大窓と印 ----------
def front_arch(k):
    """土台: 大きな半円の窓の真ん中に、りんごの丸い看板"""
    piers(k)
    entrances(k)
    fan(k, "+y", Y1, XM, 5.15, 9.7, 5.2, 5, (6.7, 8.3))
    D.roundel(k, "apple", "+y", Y1 + 0.25, XM, 8.0, 1.75, "joinery")


def front_three(k):
    """案 1: 丸い頭の縦長の窓 3 つ（真ん中が高い）と、破風の上の丸い看板"""
    piers(k)
    entrances(k)
    for q, h in ((-4.35, 3.7), (0.0, 4.6), (4.35, 3.7)):
        fan(k, "+y", Y1, XM + q, 5.15, 2.9, h, 2, (6.8,), rim=0.4)
    for q in (-2.18, 2.18):
        k.wall("brick_hi", "+y", Y1, XM + q - 0.22, XM + q + 0.22, 0, 0.18, 4.7, H + 0.4)
    D.roundel(k, "apple", "+y", Y1, XM, 11.35, 1.15, "stone")


def front_steps(k):
    """案 2: 屋根より高い、明るい壁の階段の形の破風。大窓に印を重ねず、印は破風の上"""
    y = Y1 + 0.62                                                              # 屋根の端（Y1 + 0.45）より前
    steps = ((7.9, 10.1), (5.9, 11.7), (3.9, 13.3), (1.9, 14.7))
    z = 4.55
    for w, top in steps:
        k.box("render", XM - w, XM + w, Y1 - 0.25, y, z - 0.02, top)
        z = top
    inner = [w for w, _ in steps[1:]] + [0.0]
    for (w, top), i in zip(steps, inner):
        for a0, a1 in ((XM - w - 0.12, XM - i), (XM + i, XM + w + 0.12)):
            k.box("stone", a0, a1, Y1 - 0.4, y + 0.14, top, top + 0.26)
            k.cap(a0, a1, Y1 - 0.4, y + 0.14, top + 0.26, 0.14)
    for a in (XM - 7.9, XM + 7.2):
        k.wall("brick_hi", "+y", Y1, a, a + 0.7, 0, 0.62, Z0, 4.55)
    entrances(k)
    k.wall("stone", "+y", y, XM - 7.9, XM + 7.9, 0, 0.12, 4.60, 4.85)
    fan(k, "+y", y, XM, 5.2, 9.2, 5.3, 5, (6.7, 8.2), surround="stone")
    D.roundel(k, "apple", "+y", y, XM, 12.55, 1.3, "joinery")


# ---------- 観点 o_back: 裏の面 ----------
def rear_wall(k, doors):
    fan(k, "-y", Y0, XM, 5.15, 7.5, 4.2, 4, (6.7,))
    for q, aj in doors:
        Q.barn_door(k, "-y", Y0 - 0.1, XM + q, Z0, 3.0, 3.1, ajar=aj)


def rear_plain(k):
    """土台: 板戸 3 つの上に、縞の日よけ"""
    rear_wall(k, ((-4.6, 0), (0, 1), (4.6, 0)))
    D.awning(k, "-y", Y0 - 0.1, XM - 6.6, XM + 6.6, 4.5, 1.7, 0.7, "aw_blue")
    for c in ((X0 + XA) / 2, (XB + X1) / 2):
        B.back_window(k, "-y", Y0, c, 1.5, 2.6, 2.0, "warm", 3, 2)
    D.crates(k, 9.0, 2.2, 1)
    D.crates(k, 20.8, 2.2, 2)
    D.sacks(k, 14.6, 2.3, 3)
    D.barrel(k, 4.4, 3.0)
    D.barrel(k, 5.5, 3.0)


def rear_dock(k):
    """案 1: 石の荷台と、木の柱のスレートのひさし。荷台に木箱・牛乳の缶・袋"""
    z, a0, a1 = 1.15, 6.4, 27.6
    fan(k, "-y", Y0, XM, 6.25, 7.5, 3.6, 4, (7.4,))
    k.box("stone", a0, a1, 1.5, Y0, 0.1, z - 0.14)
    k.box("concrete", a0 - 0.1, a1 + 0.1, 1.4, Y0, z - 0.14, z)
    k.cap(a0, a1, 1.4, 2.0, z, 0.10, 0.02)
    for q, aj in ((-5.6, 0), (0, 1), (5.6, 0)):
        Q.barn_door(k, "-y", Y0 - 0.1, XM + q, z, 3.0, 2.8, ajar=aj)
    Q.courses(k, "x", a0 - 0.2, a1 + 0.2, 0.9, 4.45, Y0, 5.75, "slate")
    k.box("wood", a0, a1, 1.55, 1.79, 4.15, 4.42)
    for i in range(5):
        x = a0 + 0.3 + (a1 - a0 - 0.6) * i / 4
        k.box("wood_hi", x - 0.13, x + 0.13, 1.54, 1.80, z - 0.02, 4.2)
        for s in (-1, 1):
            if a0 < x + s < a1:
                k.bar("wood", (x, 1.67, 3.35), (x + s * 0.95, 1.67, 4.2), 0.16)
    for x, w, h in ((8.4, 1.5, 1.2), (14.2, 1.4, 1.1), (25.6, 1.5, 1.25)):
        N.crate4(k, x, 3.0, w, 1.4, h, z, snow=False)
    for i in range(4):
        D.churn(k, 18.6 + 0.75 * (i % 3), 2.5 + 0.7 * (i // 3), z)
    for i in range(3):                                                         # 荷台へ上がる石段
        k.box("stone", a1, a1 + 0.45 * (3 - i), 2.6, 4.7, 0.1, Z0 + 0.32 * (i + 1))
    for c in ((X0 + XA) / 2 - 0.6, (XB + X1) / 2 + 0.6):
        B.back_window(k, "-y", Y0, c, 1.9, 1.6, 1.8, "warm", 2, 2)


def rear_annex(k):
    """案 2: 半分に、れんがの下屋（下ごしらえの部屋）と煙突。残りは荷の戸口と木箱"""
    rear_wall(k, ((-5.2, 1), (-1.2, 0)))
    a0, a1, b = 19.2, 31.0, 1.5
    k.box("brick", a0, a1, b, Y0, Z0, 3.0)
    k.box("stone", a0 - 0.08, a1 + 0.08, b - 0.08, Y0, Z0, 0.7)
    for x in (a0, a1 - 0.3):
        k.convex("brick", [(xx, y, z) for xx in (x, x + 0.3) for y, z in ((b, 2.99), (Y0, 2.99), (Y0, 4.4))], [(0, 1, 2), (3, 4, 5), (0, 1, 4, 3), (1, 2, 5, 4), (2, 0, 3, 5)])
    Q.courses(k, "x", a0 - 0.35, a1 + 0.3, b - 0.55, 2.95, Y0, 4.65, "slate")
    for c, light in ((21.4, "warm"), (24.6, "warm")):
        B.back_window(k, "-y", b, c, 1.15, 1.9, 1.35, light, 2, 2)
    B.shop_door(k, "-y", b, 28.2, 1.5, 2.2)
    B.back_window(k, "-x", a0, 3.3, 1.2, 1.4, 1.3, "warm_dim", 2, 2)
    Q.stack(k, 29.0, 30.6, 3.3, 4.5, 3.0, 8.6, 2)
    B.back_window(k, "-y", Y0, (X0 + XA) / 2, 1.5, 2.6, 2.0, "warm", 3, 2)
    D.awning(k, "-y", Y0 - 0.1, XM - 7.2, XM + 0.7, 4.5, 1.7, 0.7, "aw_blue")
    D.crates(k, 13.9, 2.2, 1)
    for x in (4.2, 5.3):
        D.barrel(k, x, 3.0)
    D.sacks(k, 8.0, 1.9, 3)


# ---------- 観点 o_stall: 右の広場の売り場 ----------
def market_stalls(k, P, m):
    """土台: 布の屋根の屋台 6 台。縞は 3 台だけで、あとは無地の生成り。並びは少し不ぞろい"""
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


def market_shed(k, P, m):
    """案 1: 屋台の代わりに、木の柱と瓦屋根の長い上屋 1 つ。下に台の列"""
    x0, x1, y0, y1, ze, zr = 38.8, 48.4, 7.0, 34.0, 3.6, 6.3
    xm = (x0 + x1) / 2
    k.box("flag", x0 - 0.2, x1 + 0.2, y0, y1, 0.1, Z0 + 0.12)
    n = 5
    for i in range(n + 1):
        y = y0 + 0.4 + (y1 - y0 - 0.8) * i / n
        for x in (x0 + 0.3, x1 - 0.3):
            k.box("stone", x - 0.28, x + 0.28, y - 0.28, y + 0.28, Z0, 0.7)
            k.box("wood_hi", x - 0.15, x + 0.15, y - 0.15, y + 0.15, 0.6, ze + 0.1)
            for s in (-1, 1):
                if y0 < y + s < y1:
                    k.bar("wood_hi", (x, y, ze - 0.95), (x, y + s * 0.95, ze - 0.05), 0.16)
    for x in (x0 + 0.3, x1 - 0.3):
        k.box("wood", x - 0.14, x + 0.14, y0, y1, ze - 0.12, ze + 0.16)
    for y in (y0 + 0.4, y1 - 0.4):
        k.box("wood", x0 + 0.2, x1 - 0.2, y - 0.14, y + 0.14, ze - 0.12, ze + 0.16)
        k.box("wood", xm - 0.14, xm + 0.14, y - 0.12, y + 0.12, ze, zr - 0.1)
        for s in (-1, 1):
            k.bar("wood", (xm + s * 2.4, y, ze + 0.1), (xm, y, zr - 0.6), 0.16)
    Q.gable_roof(k, "y", y0, y1, x0, x1, ze + 0.1, zr, "tile", over=0.7, end=0.5, step=0.62, trim="frame")
    for i in range(n):
        y = y0 + 0.4 + (y1 - y0 - 0.8) * (i + 0.5) / n
        D.stand(k, x1 - 1.9, y, 4.2, 1, (D.FRUIT, D.VEG, D.BAKED, D.MIX, D.VEG)[i], 2, z0=0.7)
        D.stand(k, x0 + 1.9, y, 4.2, 3, (D.VEG, D.MIX, D.FRUIT, D.BAKED, D.MIX)[i], 2, z0=0.7)
    D.stand(k, xm, y1 - 1.6, 5.0, 0, D.FRUIT, 3)
    D.farm_wagon(k, P, m, 45.0, 40.6, 3)
    D.handcart(k, P, m, 43.8, 3.6, ("apple", "cabbage"))
    D.crates(k, 49.2, 4.2, 3)


def market_parasols(k, P, m):
    """案 2: 屋台の代わりに、丸い日傘と低い台の露店 7 つと、荷車の売り場"""
    for i, (x, y, a, kd) in enumerate(((38.6, 8.0, "aw_canvas", D.VEG), (46.6, 10.6, "aw_red", D.FRUIT), (39.6, 15.6, "aw_leaf", D.BAKED), (47.4, 19.0, "aw_ecru", D.MIX),
                                       (38.8, 23.4, "aw_blue", D.FRUIT), (46.4, 27.6, "aw_canvas", D.VEG), (39.4, 32.2, "aw_red", D.MIX))):
        plain = a in ("aw_canvas", "aw_ecru")
        D.parasol(k, x, y, 2.35, 2.45, 0.95, a, a if plain else "aw_w")
        if "snow" in k.m:
            k.rod("snow", x, y, Z0 + 2.95, Z0 + 3.55, 1.35, 0.05, 16)
        D.stand(k, x + 0.5, y, 4.0, 1, kd, 2, z0=0.6)
        D.stand(k, x, y + 2.1, 2.4, 0, kd[1:] + kd[:1], 1, z0=0.6)
    D.handcart(k, P, m, 46.4, 33.6, ("orange", "lettuce"))
    D.handcart(k, P, m, 43.4, 4.0, ("apple", "cabbage"))
    D.farm_wagon(k, P, m, 45.4, 39.6, 3)
    D.crates(k, 48.6, 5.0, 3)


# ---------- 観点 o_plaza: 手前の歩道の広場 ----------
def plaza_street(k, P, m):
    """土台: 街路樹・街灯・ベンチと、地面に置いた大きな木箱"""
    D.street(k, P, m, ((3.6, 5.2, 1.5), (30.6, 5.2, 1.5), (50.0, 5.0, 1.4)), (12.0, 40.6), (7.6, 35.4))
    D.low_bins(k, 17.0, 47.2, 4, ("cabbage", "orange", "potato", "apple"))
    D.sacks(k, 24.0, 46.8, 3, 5)


def plaza_fountain(k, P, m):
    """案 1: 右の角に、石の丸い噴水と、囲むベンチ・桶の植木"""
    D.street(k, P, m, ((3.6, 5.2, 1.5), (30.6, 5.2, 1.5)), (12.0, 35.4), (7.6,))
    x, y = 44.6, 46.9
    k.rod("flag", x, y, 0.1, Z0 + 0.10, 4.6, n=40)
    k.lathe("stone", (x, y, Z0), ((2.75, 0.05), (2.75, 0.55), (2.9, 0.58), (2.9, 0.78), (2.35, 0.78), (2.35, 0.3)), n=36)
    k.rod("snow" if "snow" in k.m else "water", x, y, Z0, Z0 + 0.60, 2.4, n=36)
    k.lathe("stone", (x, y, Z0), ((0.55, 0.5), (0.42, 0.9), (0.30, 1.7), (0.45, 1.9), (1.25, 2.15), (1.30, 2.35), (1.05, 2.35), (0.2, 2.2), (0.18, 3.0), (0.32, 3.15), (0.0, 3.5)), n=24)
    if "snow" not in k.m:
        k.rod("water", x, y, Z0 + 2.2, Z0 + 2.30, 1.08, n=24)
    k.disc(x, y, Z0 + 2.3, 1.2, 0.14)
    for a in (35, 145, 215, 325):
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
        Q.tub(k, P, m, x + 4.1 * c, y + 4.1 * s, 80 + a, 0.55)
    Q.bench(k, x - 4.6, y + 3.6)
    Q.bench(k, x + 3.6, y + 4.0)
    D.low_bins(k, 17.0, 47.2, 4, ("cabbage", "orange", "potato", "apple"))
    D.sacks(k, 24.0, 46.8, 3, 5)


def plaza_flowers(k, P, m):
    """案 2: 花と苗の売り場。ひな壇の台 3 つと、桶の植木の列、花の荷車"""
    D.street(k, P, m, ((3.6, 5.2, 1.5), (50.0, 5.0, 1.4)), (9.0, 38.6), (46.0,))
    f = D.FLOWERS
    for i, x in enumerate((15.2, 21.4, 27.6)):
        D.stand(k, x, 46.4, 4.8, 0, f[i:] + f[:i], 3, z0=0.4, up=0.36, deep=0.85)
    for i in range(6):
        Q.tub(k, P, m, 13.6 + 3.0 * i, 50.3, 91 + i, 0.5)
    D.handcart(k, P, m, 33.6, 48.2, ("rose", "marigold"))
    for i in range(3):
        Q.tub(k, P, m, 41.6 + 1.5 * i, 46.2, 71 + i, 0.55)
