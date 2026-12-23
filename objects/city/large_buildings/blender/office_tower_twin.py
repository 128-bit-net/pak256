"""高層の事務所（`pak256_office_tower_twin`。#1052 の案 B。1988 年〜）の Blender モデル。MIT License。

赤い石の低層部（1 階は店先、上に 1 階）の上に、段々に細る高さの違う 2 つの塔（銅の四角錐の屋根）。前の角は面取りで、大きなガラスの吹き抜けが正面の入口になる。
ほかの 4 つの面にも、それぞれ庇の付いた入口と店先がある。高い塔の頂は 48.6m（512 のセルに入る高さ）。
夜は、店先と入口、弱い灯りの吹き抜け、階ごとにまばらな窓。変種は「<配置>_<季節>」（parts_large の先頭の説明）。
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import parts_large as B  # noqa: E402
from parts_large import H, S, Z0  # noqa: E402

VARIANTS, CELL, ORIGIN_Y, TILES = B.VARIANTS, B.FRAME, B.ORIGIN_Y, B.TILES
LO, HI, CUT = 4.0, 48.8, 30.0       # 低層部の外の面と、面取りの始まり
ZF, ZG, ZP = 0.4, 5.9, 11.2         # 1 階の床・2 階の窓の始まり・低層部の上端
FH = 3.6
# 塔: (低層部の上の矩形, ((階の数, 内へ入る量), ...), 種)
TOWERS = (((5.0, 23.0, 21.0, 42.0), ((4, 0.0), (2, 1.5), (1, 1.5)), 50), ((22.0, 43.0, 5.0, 23.0), ((2, 0.0), (2, 1.5), (1, 1.5)), 70))
DOORS = ((2, 3), (2, 3), (4, 5), (4, 5))   # 1 階の入口にする柱間（正面・右・裏・左）


def build(variant):
    k = B.start("office_tower_twin", variant)
    k.add("rgran", (0.335, 0.170, 0.125), rough=0.6, spec=0.25, noise=(3, 0.05), streak=(1.0, 0.06, True), grime=(0.12, 0.3, 2.0))
    k.add("pale", (0.62, 0.55, 0.46), rough=0.7, spec=0.2, noise=(2.5, 0.04), streak=(0.9, 0.07, True))
    for i, c in enumerate(((0.20, 0.34, 0.36), (0.16, 0.285, 0.305), (0.235, 0.385, 0.405), (0.27, 0.43, 0.45))):
        k.add(f"atr{i}", c, snow=0.85, lo=0.80, hi=0.97, rough=0.25, spec=0.4)
    k.add("frame", (0.52, 0.56, 0.54), snow=0.0, rough=0.5)
    k.add("copper_d", (0.115, 0.265, 0.21), snow=0.6, lo=0.36, hi=0.62, rough=0.7)
    B.ground(k)
    podium(k)
    atrium(k)
    for r, steps, seed in TOWERS:
        tower(k, r, steps, seed)
    plaza(k)
    k.flush()
    return k.P


def outline(d):
    """低層部の外形（前の角を面取りした四角）を、内へ d 縮めた点の並び"""
    e = d * (math.sqrt(2) - 1)
    return [(LO + d, LO + d), (HI - d, LO + d), (HI - d, CUT - e), (CUT - e, HI - d), (LO + d, HI - d)]


def podium(k):
    B.poly(k, "dark", outline(1.6), 0, ZP - 1.0)
    faces = [B.Line(k, (LO, HI), (CUT, HI), (0, 1), (True, False)), B.Line(k, (HI, LO), (HI, CUT), (1, 0)),
             B.Line(k, (LO, LO), (HI, LO), (0, -1)), B.Line(k, (LO, LO), (LO, HI), (-1, 0))]
    for i, f in enumerate(faces):
        nb = 6 if i < 2 else 10
        B.shops(k, f, ZF, ZG - 0.65 - ZF, nb, (1.3, 0.1, "rgran"), 30 + i, T=1.0, doors=DOORS[i], awnings=(("teal", "canvas"), 1.1, 4.3))
        f.box("pale", 0, f.L, -1.1, 0.35, ZG - 0.65, ZG)
        B.canopy(k, f, "pale", "brass", (DOORS[i][0] + 1) * f.L / nb, 2 * f.L / nb - 0.5, 1.7, 4.3, 0.65)
        B.grid(k, f, ZG, 1, 3.8, nb, (1.3, 0.1, "rgran"), (0.7, 0.0, "rgran"), T=0.6, seed=40 + i, end=1.5, shade=0.1, mull=(0.3, -0.3, "frame"),
               head=(1.5, "rgran"), light=night(1, nb, 140 + i, 1.0))
        f.box("pale", 0, f.L, -0.5, 0.45, ZP - 0.5, ZP + 0.6)
    z = ZP - 0.1
    B.poly(k, "rooft", outline(0.3), z - 0.5, z)
    H.hvac(k, 7.0, 13.0, 7.5, 11.5, z, z + 2.1, 3)
    k.cap(7.0, 13.0, 7.5, 11.5, z + 2.1, 0.12)
    B.cooling(k, 8.6, 16.0, z)
    B.penthouse(k, (15.0, 19.6, 8.0, 14.0), z, 3.0, "rgran", "pale")


def atrium(k):
    """面取りの面の、ガラスの吹き抜け（前は垂直、屋根は奥へ上る）と、正面の入口"""
    r2 = math.sqrt(0.5)
    f = B.Line(k, (CUT, HI), (HI, CUT), (r2, r2))
    L, a0, a1 = f.L, 1.6, f.L - 1.6
    z1, z2, deep, nb = ZP + 4.3, ZP + 7.6, -16.0, 9   # 奥の端が、低い塔の 1 段目の石の帯（ZP + 8.1）より下
    bw, rise = (a1 - a0) / nb, (z2 - z1 - 0.1) / 4
    f.box("atr0", a0, a1, -5.0, 0.1, ZF, z1)
    f.box("atr0", a0, a1, deep, -4.5, ZP - 0.5, z1)
    k.convex("atr0", [f.pt(a, d, z1) for a, d in ((a0, deep), (a1, deep), (a1, 0.1), (a0, 0.1))]
             + [f.pt(a, d, z) for a, d, z in ((a0, deep, z2), (a1, deep, z2), (a1, 0.05, z1 + 0.1), (a0, 0.05, z1 + 0.1))], B.QUADS)
    rnd = random.Random(4)
    rows = (0.7, 5.0, 8.6, 12.2, z1)
    for z, ze in zip(rows, rows[1:]):                     # ガラスの 1 枚ごとの色の差と、夜の弱い灯り
        for j in range(nb):
            a, g = a0 + bw * j, f"atr{rnd.randrange(4)}"
            f.box(g, a, a + bw, 0.05, 0.14, z, ze)
            if z > 4:
                f.box(B.lit(k, g, "glow"), a + 0.3, a + bw - 0.3, 0.1, 0.14 + B.LIT_D, z + 0.5, ze - 0.15)
    if not k.snowy:                                       # 屋根の面の灯り。冬は雪が載るので灯さない
        def roof_pt(a, d, up):
            return f.pt(a, d, z1 + 0.1 + (z2 - z1 - 0.1) * d / deep + up)
        for i in range(4):
            for j in range(nb):
                a, d0, d1 = a0 + bw * j, -4.0 * i - 0.3, -4.0 * i - 3.8
                q = ((a + 0.3, d1), (a + bw - 0.3, d1), (a + bw - 0.3, d0), (a + 0.3, d0))
                k.convex(B.lit(k, "atr0", "glow"), [roof_pt(*v, -0.05) for v in q] + [roof_pt(*v, 0.02) for v in q], B.QUADS)
    for j in range(nb + 1):
        a = a0 + bw * j
        f.box("frame", a - 0.18, a + 0.18, 0.0, 0.4, ZF, z1 + 0.2)
        k.bar("frame", f.pt(a, 0.2, z1 + 0.2), f.pt(a, deep, z2 + 0.1), 0.36, 0.3)
    for z in (4.6, 8.2, 11.8, 15.4):
        f.box("frame", a0, a1, 0.0, 0.42, z, z + 0.4)
    for j in range(1, 4):
        k.bar("frame", f.pt(a0, -4 * j, z1 + 0.2 + rise * j), f.pt(a1, -4 * j, z1 + 0.2 + rise * j), 0.36, 0.3)
    for b0, b1 in ((0, a0), (a1, L)):
        f.box("rgran", b0, b1, -4.0, 0.3, 0, ZP - 0.4)
        f.box("pale", b0, b1, -4.0, 0.55, ZP - 0.5, ZP + 0.6)
        f.box("pale", b0, b1, -1.1, 0.45, ZG - 0.65, ZG)
    f.box("stone_s", L / 2 - 6.4, L / 2 + 6.4, 0.0, 1.2, 0, ZF)
    B.glass_doors(k, f, L / 2, 10.0, ZF, 3.4, 0.45, 6)
    B.canopy(k, f, "pale", "brass", L / 2, 12.8, 4.2, 4.5, 0.7)
    for e in (-5.6, 5.6):
        f.box("pale", L / 2 + e - 0.45, L / 2 + e + 0.45, 3.0, 3.9, 0, 4.5)


def night(floors, nb, seed, rate=0.55, skip=()):
    """塔の 1 つの面で夜に点く窓 {(階, 柱間): 灯りの名前}。階の rate ほどに、続いた 1〜3 間を 1 か所。skip は点けない柱間"""
    rnd = random.Random(seed)
    out = {}
    for fl in range(floors):
        n, i, on = rnd.choice((1, 2, 2, 3)), rnd.randrange(nb), rnd.random() < rate
        for j in range(i, min(nb, i + n)) if on else ():
            if j not in skip:
                out[(fl, j)] = rnd.choice(("warm_dim", "warm"))
    return out


def tower(k, r, steps, seed):
    """段々に細る塔。steps = ((階の数, 内へ入る量), ...)。一番下の段は、4 つの面の真ん中に縦のガラスの帯"""
    z = ZP
    for si, (n, ins) in enumerate(steps):
        r = H.grow(r, -ins)
        top = z + n * FH
        B.core(k, "g0", r, z - 0.5, top, 0.6)
        for i, f in enumerate(B.rect_faces(k, r).values()):
            nb, a = max(3, round(f.L / 3.1)), f.L / 2
            bw = f.L / nb
            skip = [j for j in range(nb) if si == 0 and (j + 1) * bw > a - 2.0 and j * bw < a + 2.0]
            B.grid(k, f, z, n, FH, nb, (1.05, 0.15, "rgran"), (1.35, 0.0, "rgran"), T=0.5, seed=seed + si * 5 + i, end=1.9, shade=0.14,
                   mull=(0.3, -0.25, "frame"), head=(1.5, "rgran"), light=night(n, nb, 7 * seed + si * 5 + i, skip=skip))
            if si == 0:
                f.box("atr0", a - 2.0, a + 2.0, 0.0, 0.7, z, top - 1.0)
                for j in range(3):
                    f.box("frame", a - 2.0 + 1.85 * j, a - 1.7 + 1.85 * j, 0.6, 0.86, z, top - 1.0)
                for fl in range(n):
                    f.box("frame", a - 2.0, a + 2.0, 0.6, 0.82, z + fl * FH, z + fl * FH + 0.45)
            f.box("pale", 0, f.L, -0.3, 0.4, top + 0.9, top + 1.6)
        k.box("rooft", *H.grow(r, -0.3), top, top + 1.2)
        z = top + 1.2
    k.box("pale", *H.grow(r, 0.35), z, z + 0.6)
    x, y = (r[0] + r[1]) / 2, (r[2] + r[3]) / 2
    b = H.grow(r, 0.1)
    k.frustum("copper", b, z + 0.6, (x - 0.5, x + 0.5, y - 0.5, y + 0.5), z + 7.6)
    cs = [(b[0], b[2]), (b[1], b[2]), (b[1], b[3]), (b[0], b[3])]
    for (ax, ay), (bx, by) in zip(cs, cs[1:] + cs[:1]):   # 隅の棟と、板の段の線
        k.bar("pale", (ax, ay, z + 0.7), (x, y, z + 7.6), 0.4, 0.3)
        for t in (0.28, 0.54, 0.78):
            k.bar("copper_d", (ax + (x - ax) * t, ay + (y - ay) * t, z + 0.62 + 7 * t), (bx + (x - bx) * t, by + (y - by) * t, z + 0.62 + 7 * t), 0.3, 0.26)
    k.rod("pale", x, y, z + 7.4, z + 8.6, 0.55, 0.3, 8)


def plaza(k):
    a, b, e = 2.2, S - 2.2, 0.03
    for q in ((a, b, a, LO + 0.1), (a, 31.0, HI - 0.1, b), (a, LO + 0.1, LO + 0.1, HI - 0.1), (HI - 0.1, b, LO + 0.1, 31.0)):
        B.walkway(k, *q, h=0.025)
    for q in ((12.4, 21.6, HI, S - e), (HI, S - e, 12.4, 21.6), (21.6, 31.2, e, LO), (e, LO, 21.6, 31.2)):   # 入口から道まで
        B.walkway(k, *q, "path", 0.053)
    B.poly(k, "path", [(CUT + 1.0, HI), (HI, CUT + 1.0), (S - e, CUT + 1.0), (S - e, S - e), (CUT + 1.0, S - e)], 0, Z0 + 0.053)   # 角の広場
    B.streetside(k, {"+y": (((3.6, 11.0), (23.0, 29.6)), ()), "+x": (((3.6, 11.0), (23.0, 29.6)), ()),
                     "-y": (((3.6, 16.6), (36.2, 48.0)), (19.4, 33.6)), "-x": (((3.6, 16.6), (36.2, 48.0)), (19.4, 33.6))}, 220)
    B.street_trees(k, ((36.6, 50.6), (50.6, 36.6), (43.6, 50.6), (50.6, 43.6)), 60, 5.6, 1.7)
