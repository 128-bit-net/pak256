"""本社の案 B「敷地ごと大きくなる」（#906）の Blender モデル。MIT License。

変種 1・2・3 が段（hq_level 0・1・2）で、敷地が 1x1・2x2・3x3 タイルと大きくなる（段ごとに建て直す）。
鉄道の会社らしい、駅前の時計台のある作り。3 段とも、黄土色の煉瓦・白い石の帯・半円の窓・腰の折れたスレート屋根・四角い時計台・
会社の色の大きな庇・動輪の記念碑を引き継ぐ。
- 1: 2 階建ての事務所の角に、小さな時計台。
- 2: 3 階建ての社屋と左の翼、時計台、丸い花壇のある前庭。
- 3: 4 階建ての本社と左の翼・右の角の棟、36m の時計台、広場。
敷地の大きさが段で違うので、描くスクリプトは SITE と setup(variant) で CELL・ORIGIN_Y・TILES を切り替える（run.py は変種ごとに大きさを変えられないため、
hq_b1.py・hq_b2.py・hq_b3.py がこのモデルを読む）。
座標は敷地の北の角が原点（x = 画面の右下、y = 画面の左下、z = 上。m）。正面は +y。
"""
import math
import os
import sys

from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import parts_hq as H  # noqa: E402
from parts_furniture import bmat, car, ground, hedge, tree, window  # noqa: E402
from parts_hq import Kit, Z0, arch_window, band, bed, flag, grow, hvac, lamp, slates, spread, steps  # noqa: E402
from parts_industry import site  # noqa: E402
from parts_town_c import clock  # noqa: E402

TILE = 26.4


def frame(n):
    """敷地 n x n タイルの (CELL, ORIGIN_Y, TILES)"""
    c = n * TILE / 2
    return {1: 256, 2: 512, 3: 768}[n], {1: 192, 2: 320, 3: 448}[n], (c, c, n, n)


def build(variant):
    n = int(variant)
    P = site("hq_b", n * TILE / 2, n * TILE / 2)
    m = H.materials(P)
    m["ochre"] = bmat("hb_ochre", (0.445, 0.300, 0.155), P, rough=0.92, spec=0.12, noise=(2.2, 0.07), noise2=(0.5, 0.05, 0.35, 0.65), bump=(70, 0.25),
                      streak=(1.4, 0.08, True), grime=(0.18, 0.3, 1.8))
    m["wstone"] = bmat("hb_wstone", (0.66, 0.63, 0.55), P, rough=0.8, spec=0.2, noise=(2.5, 0.05), streak=(0.9, 0.10, True))
    m["paving"] = ground("hb_paving", (0.375, 0.345, 0.295), P, panel=(1.65, 1.65), var=0.06, joint=0.80)
    m["walk"] = ground("hb_walk", (0.50, 0.455, 0.375), P, panel=(0.825, 0.825), var=0.05, joint=0.86)
    m["wheel"] = bmat("hb_wheel", (0.30, 0.050, 0.038), P, rough=0.5, spec=0.35)   # 蒸気機関車の動輪と同じ赤
    k = Kit(P, m, "hq_b")
    {1: stage1, 2: stage2, 3: stage3}[n](k, P, m)
    k.flush()
    return P


# ---------- 引き継ぐ意匠 ----------
def block(k, r, zf, floors, bays, seed, skip=()):
    """煉瓦の棟。floors は階の高さの並び（1 階は半円の窓、上は四角い窓）。bays = (+y の柱間の数, +x の柱間の数)。
    skip: 窓を置かない範囲 (面, a0, a1, 階の上限)。壁の上端の高さを返す"""
    x0, x1, y0, y1 = r
    zt = zf + sum(floors)
    k.box("stone_d", *grow(r, 0.16), 0, zf)
    k.box("ochre", *r, zf - 0.02, zt)
    for side, p, a0, a1, nb in (("+y", y1, x0, x1, bays[0]), ("+x", x1, y0, y1, bays[1])):
        z = zf
        for f, h in enumerate(floors):
            for i, a in enumerate(spread(a0 + 0.5, a1 - 0.5, nb)):
                if any(s == side and lo < a < hi and f < top for s, lo, hi, top in skip):
                    continue
                if f == 0:
                    arch_window(k, side, p, a, z + 0.75, 1.75, h - 1.45, 2, 3, frame="sash_w", ring="wstone", sill="wstone", bar=0.10)
                else:
                    window(k, side, p, a, z + 0.85, 1.40, h - 1.75, 2, 2, frame="sash_w", sill="wstone", lintel="wstone", fw=0.14, bar=0.10)
                    H.curtained(k, side, p, a, z + 0.85, 1.40, h - 1.75, seed + i * 5 + f * 3 + (side == "+x") * 11)
            z += h
    z = zf
    for f, h in enumerate(floors[:-1]):                  # 白い石の帯: 階の境
        z += h
        band(k, "wstone", *r, z - 0.05, z + 0.32, 0.15)
    band(k, "wstone", *r, zt - 0.42, zt, 0.17)
    for x in (x0, x1):                                   # 角の石（段違いに積む）
        for y in (y0, y1):
            n = int((zt - zf - 0.45) / 0.9)
            for i in range(n):
                w = 0.75 if i % 2 else 0.48
                k.box("wstone", x - w * (x == x1) - 0.08 * (x == x0), x + w * (x == x0) + 0.08 * (x == x1),
                      y - w * (y == y1) - 0.08 * (y == y0), y + w * (y == y0) + 0.08 * (y == y1), zf + i * 0.9 + 0.02, zf + i * 0.9 + 0.72)
    return zt


def mansard(k, r, z, rise, inset, n, dormers=(), h_eave=0.60):
    """腰の折れた屋根: 石の蛇腹・会社の色の縁・スレートの急な面・上の平らな面（銅の縁）と、屋根窓 (面, 位置)"""
    e = grow(r, 0.62)
    H.eaves(k, e, z, h_eave, trim="wstone")
    lo, hi, zb, zt = grow(r, 0.42), grow(r, 0.42 - inset), z + h_eave, z + rise
    slates(k, lo, zb, hi, zt, n)
    k.box("trim", *grow(hi, 0.10), zt - 0.05, zt + 0.22)
    k.box("deck", *grow(hi, -0.30), zt, zt + 0.25)
    for side, a in dormers:
        p = (r[3] if side == "+y" else r[1]) + 0.42
        zs = zb + 0.35
        d = inset * 0.92
        k.wall("wstone", side, p, a - 0.95, a + 0.95, -d - 0.5, -0.31, zs, zs + 2.05)
        k.wall("glass_lo", side, p, a - 0.55, a + 0.55, -0.5, -0.24, zs + 0.45, zs + 1.75)
        k.wall("sash_w", side, p, a - 0.06, a + 0.06, -0.5, -0.19, zs + 0.45, zs + 1.75)
        k.wall("sash_w", side, p, a - 0.55, a + 0.55, -0.5, -0.20, zs + 1.12, zs + 1.24)
        k.prism("slate", side, p, [(a - 1.2, zs + 2.05), (a + 1.2, zs + 2.05), (a, zs + 2.95)], -d - 0.9, -0.12)
    return zt + 0.25


def tower(k, P, m, cx, cy, w, z0, z_shaft, z_clock, z_peak, r_clock, n_roof, win_z=()):
    """時計台: 煉瓦の胴・角の石・会社の色の帯・白い石の時計の階・四角錐のスレート屋根。胴の上端 z_shaft、時計の階の上端 z_clock"""
    h = w / 2
    r = (cx - h, cx + h, cy - h, cy + h)
    k.box("stone_d", *grow(r, 0.22), 0, z0)
    k.box("ochre", *r, z0 - 0.02, z_shaft)
    q = 0.13 * w
    for sx in (-1, 1):                                   # 通しの角の柱
        for sy in (-1, 1):
            x, y = cx + sx * (h - q / 2 + 0.12), cy + sy * (h - q / 2 + 0.12)
            k.box("wstone", x - q / 2, x + q / 2, y - q / 2, y + q / 2, z0, z_shaft)
    for z, ww, hh in win_z:                              # 胴の縦長の窓
        for side, p, a in (("+y", r[3], cx), ("+x", r[1], cy)):
            arch_window(k, side, p, a, z, ww, hh, 2, 3, frame="sash_w", ring="wstone", sill="wstone", bar=0.10)
    k.box("wstone", *grow(r, 0.34), z_shaft, z_shaft + 0.35)
    k.box("c1", *grow(r, 0.26), z_shaft + 0.35, z_shaft + 1.05)
    k.box("wstone", *grow(r, 0.40), z_shaft + 1.05, z_shaft + 1.35)
    k.box("wstone", *grow(r, 0.06), z_shaft + 1.35, z_clock)
    zc = (z_shaft + 1.35 + z_clock) / 2
    for side, p, a in (("+y", r[3] + 0.06, cx), ("+x", r[1] + 0.06, cy)):
        for s in (-1, 1):
            k.wall("ochre", side, p, a + s * (h - 0.42) - 0.26, a + s * (h - 0.42) + 0.26, -0.05, 0.10, z_shaft + 1.36, z_clock)
        hands = clock(P, side, p, a, zc, r_clock, m["iron"], m["dial"], m["iron"], hands=((305, 0.55), (60, 0.82)), hand_w=0.22 if r_clock > 1.2 else 0.18, ring=0.20)
        hands[-1].location += Vector(H.G(0, 0.02, 0) if side == "+y" else H.G(0.02, 0, 0))    # 2 本の針の面をそろえない
    e = grow(r, 0.62)
    H.eaves(k, e, z_clock + 0.38, 0.50, trim="wstone")
    slates(k, grow(e, -0.14), z_clock + 0.88, (cx - 0.12, cx + 0.12, cy - 0.12, cy + 0.12), z_peak, n_roof, lip=0.09)
    k.rod("brass", cx, cy, z_peak - 0.25, z_peak + 0.45, 0.24, 0.10, 8)


def canopy(k, x0, x1, y0, y1, z, posts, t=0.5):
    """駅の車寄せのような庇: 会社の色の板・白い縁の下端・石の台の柱"""
    k.box("c1", x0, x1, y0, y1, z, z + t)
    k.box("white", x0 + 0.12, x1 - 0.12, y0, y1 - 0.12, z - 0.24, z)
    for x in posts:
        k.box("stone", x - 0.36, x + 0.36, y1 - 1.0, y1 - 0.28, 0, Z0 + 0.8)
        k.rod("white", x, y1 - 0.64, Z0 + 0.8, z - 0.2, 0.2, n=12)


def wheel(k, x, y, z, d, face=0.42):
    """動輪の記念碑（軸は y の向き。+y から見て円）: 明るいタイヤ・赤い輪心・スポーク・つり合いおもり・真鍮のボス"""
    r = d / 2
    zc = z + r
    n = 32

    def pt(rr, t):
        return x + rr * math.sin(t), zc - rr * math.cos(t)
    for i in range(n):
        t0, t1 = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
        k.prism("trim", "+y", y, [pt(r, t0), pt(r, t1), pt(r * 0.90, t1), pt(r * 0.90, t0)], -face / 2, face / 2)
        k.prism("wheel", "+y", y, [pt(r * 0.905, t0), pt(r * 0.905, t1), pt(r * 0.76, t1), pt(r * 0.76, t0)], -face * 0.36, face * 0.40)
    ns = 10
    for i in range(ns):
        t = 2 * math.pi * (i + 0.5) / ns
        c, s, hw = math.cos(t), math.sin(t), 0.045 * d
        a, b = pt(r * 0.15, t), pt(r * 0.80, t)
        k.prism("wheel", "+y", y, [(a[0] + c * hw, a[1] + s * hw), (a[0] - c * hw, a[1] - s * hw), (b[0] - c * hw, b[1] - s * hw), (b[0] + c * hw, b[1] + s * hw)],
                -face * 0.25, face * 0.26)
    w = [pt(r * 0.80, math.pi + math.radians(v)) for v in (-42, -21, 0, 21, 42)]
    k.prism("wheel", "+y", y, w, -face * 0.30, face * 0.34)
    k.prism("wheel", "+y", y, [pt(r * 0.24, 2 * math.pi * i / 16) for i in range(16)], -face * 0.6, face * 0.55)
    k.prism("brass", "+y", y, [pt(r * 0.13, 2 * math.pi * i / 16) for i in range(16)], 0.0, face * 0.72)
    cp = pt(r * 0.44, 0.0)
    k.prism("brass", "+y", y, [(cp[0] + 0.07 * d * math.cos(v), cp[1] + 0.07 * d * math.sin(v)) for v in [2 * math.pi * i / 12 for i in range(12)]], 0.0, face * 0.66)


def monument(k, x, y, d, bed_r, z=0.0):
    """動輪の記念碑の台と、まわりの丸い花壇"""
    if bed_r:
        H.round_bed(k, x, y, bed_r, "flower2", 0.32, "wstone")
        k.rod("lawn", x, y, 0, Z0 + 0.36, bed_r - 1.0, n=32)
    w = d * 0.62
    k.box("wstone", x - w, x + w, y - w * 0.62, y + w * 0.62, 0, Z0 + 0.62)
    k.box("stone_d", x - w * 0.82, x + w * 0.82, y - w * 0.42, y + w * 0.42, Z0 + 0.6, Z0 + 1.25)
    k.wall("c1", "+y", y + w * 0.42, x - w * 0.6, x + w * 0.6, -0.05, 0.06, Z0 + 0.74, Z0 + 1.12)
    wheel(k, x, y, Z0 + 1.20, d, 0.30 + 0.05 * d)


def door(k, x, y, zf, w, h):
    """半円の頭の大きな入口（白い石の枠・ガラスの戸）"""
    arch_window(k, "+y", y, x, zf + 0.05, w, h, 4, 3, frame="sash_w", ring="wstone", sill="wstone", bar=0.12)
    k.wall("wood", "+y", y, x - w * 0.36, x + w * 0.36, 0.0, 0.17, zf, zf + min(2.7, h * 0.55))
    for s in (-1, 1):
        lo, hi = sorted((x + s * 0.08, x + s * w * 0.33))
        k.wall("glass_hi", "+y", y, lo + 0.12, hi - 0.12, 0.0, 0.20, zf + 0.9, zf + min(2.7, h * 0.55) - 0.2)


def chimney(k, x, y, z0, z1):
    k.box("ochre", x - 0.55, x + 0.55, y - 0.75, y + 0.75, z0, z1)
    k.box("wstone", x - 0.70, x + 0.70, y - 0.90, y + 0.90, z1, z1 + 0.3)
    k.box("dark", x - 0.28, x + 0.28, y - 0.45, y + 0.45, z1 + 0.3, z1 + 0.42)


# ---------- 1 段目（1x1） ----------
def stage1(k, P, m):
    k.box("paving", *H.clip(TILE), 0, Z0)
    r = (3.8, 17.2, 5.4, 14.6)
    zf = 0.75
    zt = block(k, r, zf, (4.3, 3.5), (4, 3), 3, skip=(("+y", 7.4, 10.6, 1), ("+y", 15.0, 18, 9), ("+x", 10.4, 15, 9)))
    mansard(k, r, zt, 3.1, 1.9, 5, (("+y", 7.2), ("+y", 12.2)), 0.42)
    chimney(k, 6.4, 8.2, zt + 2.0, zt + 4.6)
    tower(k, P, m, 18.0, 13.6, 4.1, zf + 0.1, 10.6, 15.0, 19.0, 1.12, 6, ((1.6, 1.4, 3.0), (6.4, 1.2, 2.8)))
    xd = 9.0
    door(k, xd, r[3], zf, 2.1, 3.3)
    steps(k, "+y", r[3] + 0.2, xd, 3.4, 2, zf - Z0 - 0.03)
    canopy(k, xd - 3.3, xd + 3.3, r[3], r[3] + 3.3, 4.5, (xd - 2.7, xd + 2.7), 0.42)
    k.box("walk", xd - 2.0, xd + 2.0, 17.6, TILE - 0.05, 0, Z0 + 0.04)
    bed(k, 1.0, 6.6, 19.4, 25.4)
    bed(k, 13.2, 25.4, 19.4, 25.4)
    monument(k, 20.0, 22.4, 2.8, 0)
    flag(k, 5.6, 20.8, 8.2, 2.2, 1.5)
    tree(k, P, m, 3.4, 23.2, 6.0, 1.9, 8)
    tree(k, P, m, 23.8, 5.6, 6.4, 1.9, 9)
    hedge(P, m, 22.0, 23.0, 9.6, 16.6, 0.95, 31)
    lamp(k, 14.2, 25.0, 3.4)


# ---------- 2 段目（2x2） ----------
def stage2(k, P, m):
    s = 2 * TILE
    k.box("paving", *H.clip(s), 0, Z0)
    zf, cx = 0.9, 33.0
    r = (6.0, 48.6, 7.0, 19.6)
    zt = block(k, r, zf, (4.6, 3.8, 3.8), (12, 4), 5, skip=(("+y", cx - 3.4, cx + 3.4, 9), ("+y", 0, 16.4, 9)))
    mansard(k, r, zt, 4.0, 2.3, 6, [("+y", a) for a in (19.0, 22.6, 26.2, 39.8, 43.4, 47.0)] + [("+x", 10.4), ("+x", 15.6)])
    wing = (5.6, 16.0, 19.0, 33.6)                       # 左の翼（2 階建て）
    zw = block(k, wing, zf, (4.6, 3.8), (3, 4), 9)
    mansard(k, wing, zw, 3.4, 2.1, 5, (("+y", 8.6), ("+y", 13.0), ("+x", 23.6), ("+x", 29.0)))
    for x, y in ((21.0, 12.4), (44.6, 12.4)):
        chimney(k, x, y, zt + 3.4, zt + 5.8)
    hvac(k, 10.0, 14.0, 9.8, 12.2, zt + 4.22, zt + 5.6, 2)
    k.box("sky", 9.2, 12.2, 24.0, 28.4, zw + 3.6, zw + 3.95)
    tower(k, P, m, cx, 17.4, 5.8, zf + 0.1, 18.9, 24.2, 29.2, 1.6, 8, ((9.4, 1.7, 4.0), (14.6, 1.5, 3.2)))
    door(k, cx, 20.3, zf, 3.0, 4.6)
    steps(k, "+y", 20.5, cx, 5.4, 3, zf - Z0 - 0.03)
    canopy(k, cx - 7.6, cx + 7.6, 20.42, 25.0, 5.4, (cx - 6.8, cx - 2.6, cx + 2.6, cx + 6.8))
    # 前庭
    k.box("walk", cx - 3.0, cx + 3.0, 25.4, s - 0.05, 0, Z0 + 0.04)
    k.rod("walk", cx, 37.4, 0, Z0 + 0.055, 8.0, n=44)
    monument(k, cx, 37.4, 4.2, 5.0)
    bed(k, 18.4, 24.0, 30.4, 50.4)
    bed(k, 2.0, 15.6, 38.0, 50.4)
    bed(k, 42.4, 50.6, 40.6, 50.4)
    k.box("asphalt", 42.2, s - 0.05, 24.2, 38.4, 0, Z0 + 0.04)
    for i in range(5):
        k.box("line", 43.4 + 0.0, 48.2, 25.6 + i * 2.8, 25.8 + i * 2.8, 0, Z0 + 0.06)
    for y, c in ((27.1, 1), (32.7, 3), (35.5, 2)):
        car(P, m, 45.8, y, (1, 0), f"car{c}")
    for x in (26.4, 29.0, 37.0, 39.6):
        flag(k, x, 49.6, 9.4)
    for i, (x, y, h, q) in enumerate(((21.2, 33.6, 6.2, 2.1), (21.2, 40.2, 6.6, 2.2), (21.2, 46.8, 6.2, 2.1), (5.2, 42.0, 7.2, 2.5), (11.8, 46.6, 7.0, 2.4),
                                      (46.4, 44.0, 6.6, 2.2), (48.6, 48.2, 5.6, 1.7), (50.4, 12.0, 6.4, 1.7))):
        tree(k, P, m, x, y, h, q, 30 + i)
    hedge(P, m, 6.4, 15.2, 34.2, 35.3, 0.95, 50)
    hedge(P, m, 17.0, 18.0, 21.0, 30.0, 0.95, 51)
    for x, y in ((25.6, 28.6), (40.6, 28.6), (29.2, 45.6), (36.8, 45.6)):
        lamp(k, x, y)


# ---------- 3 段目（3x3） ----------
def stage3(k, P, m):
    s = 3 * TILE
    k.box("paving", *H.clip(s), 0, Z0)
    zf, cx = 1.0, 41.0
    r = (8.6, 61.5, 8.4, 24.6)
    zt = block(k, r, zf, (5.0, 3.9, 3.9, 3.9), (15, 5), 5, skip=(("+y", cx - 4.0, cx + 4.0, 9), ("+y", 0, 21.6, 9), ("+y", 59.6, 72, 9), ("+x", 0, 99, 9)))
    mansard(k, (r[0], 66.0, r[2], r[3]), zt, 4.4, 2.5, 7, [("+y", a) for a in (24.4, 27.8, 31.2, 34.6, 47.4, 50.8, 54.2, 57.6)])
    east = (60.0, 71.6, 7.8, 26.2)                       # 右の角の棟
    ze = block(k, east, zf, (5.0, 3.9, 3.9, 3.9), (3, 5), 6)
    mansard(k, east, ze, 5.6, 2.9, 9, (("+y", 63.4), ("+y", 68.2), ("+x", 12.4), ("+x", 17.0), ("+x", 21.6)))
    wing = (8.0, 21.2, 24.4, 50.4)                       # 左の翼（3 階建て）
    zw = block(k, wing, zf, (5.0, 3.9, 3.9), (4, 7), 9)
    mansard(k, wing, zw, 3.9, 2.4, 6, [("+y", 11.6), ("+y", 17.6)] + [("+x", a) for a in (29.4, 34.4, 39.4, 44.4)])
    for x, y in ((26.0, 15.0), (36.0, 14.0), (56.0, 15.0)):
        chimney(k, x, y, zt + 3.8, zt + 6.4)
    chimney(k, 14.6, 41.0, zw + 3.4, zw + 5.8)
    hvac(k, 48.0, 52.6, 13.4, 16.0, zt + 4.62, zt + 6.0, 2)
    hvac(k, 28.6, 32.0, 13.4, 16.0, zt + 4.62, zt + 6.0, 1)
    hvac(k, 12.6, 17.4, 12.0, 14.8, zt + 4.62, zt + 6.0, 2)
    k.box("wstone", 19.6, 23.0, 11.4, 14.6, zt + 4.6, zt + 7.0)
    k.wall("unit_d", "+y", 14.6, 20.8, 21.8, -0.05, 0.05, zt + 4.7, zt + 6.6)
    k.box("sky", 13.0, 16.4, 30.0, 36.0, zw + 4.1, zw + 4.45)
    tower(k, P, m, cx, 22.02, 7.0, zf + 0.1, 23.6, 30.0, 35.5, 2.0, 9, ((11.2, 2.2, 4.6), (17.4, 1.9, 4.4)))
    door(k, cx, 25.52, zf, 4.2, 6.2)
    steps(k, "+y", 25.7, cx, 7.0, 4, zf - Z0 - 0.03)
    canopy(k, cx - 9.6, cx + 9.6, 25.62, 30.6, 5.7, [cx + v for v in (-8.8, -3.2, 3.2, 8.8)], 0.56)
    k.box("c1", 21.2, 23.6, 31.0, 44.0, 5.2, 5.6)        # 左の翼の出入口の庇
    k.box("white", 21.2, 23.5, 31.1, 43.9, 5.0, 5.2)
    for y in (31.8, 37.5, 43.2):
        k.rod("white", 23.2, y, Z0, 5.1, 0.18, n=10)
    # 広場: 中央の道と、動輪の記念碑を囲む丸い広場
    k.box("walk", cx - 4.4, cx + 4.4, 32.4, s - 0.05, 0, Z0 + 0.04)
    k.rod("walk", cx, 53.0, 0, Z0 + 0.055, 12.0, n=56)
    monument(k, cx, 53.0, 5.8, 7.2)
    for x0, x1, y0, y1 in ((25.6, 33.6, 36.0, 42.4), (48.4, 58.0, 36.0, 42.4), (25.6, 34.6, 65.0, 75.4), (47.4, 57.4, 65.0, 75.4), (60.6, 76.8, 48.0, 75.4), (2.4, 22.0, 56.0, 75.4)):
        bed(k, x0, x1, y0, y1)
    for x0, x1, y0, y1 in ((26.6, 32.6, 38.4, 40.0), (49.4, 57.0, 38.4, 40.0), (26.6, 33.6, 73.0, 74.6), (48.4, 56.4, 73.0, 74.6)):
        k.box("flower" if y0 < 50 else "flower2", x0, x1, y0, y1, 0, Z0 + 0.42)
    k.box("asphalt", 60.6, s - 0.05, 29.4, 45.6, 0, Z0 + 0.04)
    for j, y in enumerate((30.2, 40.0)):
        for i in range(6):
            k.box("line", 62.0 + i * 2.8, 62.2 + i * 2.8, y, y + 4.8, 0, Z0 + 0.06)
    for x, y, c, d in ((63.5, 32.6, 3, 1), (69.1, 32.6, 1, 1), (71.9, 32.6, 2, 1), (66.3, 42.4, 5, -1), (74.7, 42.4, 3, -1), (69.1, 42.4, 0, -1)):
        car(P, m, x, y, (0, d), f"car{c}")
    for x in (27.6, 30.8, 34.0, 48.0, 51.2, 54.4):
        flag(k, x, 77.2, 10.4)
    spots = [(28.0, 68.2), (32.4, 70.6), (49.6, 68.2), (54.6, 70.6), (63.6, 52.0), (63.6, 59.4), (63.6, 66.8), (72.6, 52.0), (73.4, 59.4), (72.6, 66.8), (68.0, 72.4),
             (5.8, 60.0), (12.6, 60.8), (18.6, 60.2), (6.0, 67.4), (18.2, 68.0), (12.0, 72.4), (75.4, 12.0), (75.4, 19.6), (4.4, 30.0), (4.4, 38.0), (4.4, 46.0)]
    for i, (x, y) in enumerate(spots):
        tree(k, P, m, x, y, 6.4 + 0.5 * (i * 5 % 4), 2.1 + 0.15 * (i * 3 % 4), 30 + i)
    k.rod("walk", 12.2, 66.4, 0, Z0 + 0.26, 3.4, n=32)
    for i, q in enumerate(((22.0, 23.0, 45.6, 50.0), (8.6, 20.8, 51.2, 52.3), (60.6, 71.0, 27.4, 28.4))):
        hedge(P, m, *q, 0.95, 70 + i)
    for x, y in ((34.0, 34.2), (48.0, 34.2), (35.4, 62.8), (46.6, 62.8), (59.4, 47.0), (24.4, 54.0)):
        lamp(k, x, y, 4.6)
    for x, y in ((31.0, 45.4), (51.0, 45.4), (31.0, 61.0), (51.0, 61.0)):
        H.bench(k, x, y)
