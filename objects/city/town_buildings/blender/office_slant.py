"""斜め屋根のオフィス（pak256_office_slant。#1052）の Blender モデル。MIT License。

斜めのガラス屋根の塔: 明るい砂色の石の格子と青緑のガラス。前は 5 階の低い棟で、屋上は庭。頂 36.1m。
共通の部品・変種・セルは parts_office_tall.py。
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import parts_office_tall as Q  # noqa: E402
from parts_office_tall import B, H  # noqa: E402

CELL, ORIGIN_Y, VARIANTS = Q.CELL, Q.ORIGIN_Y, Q.VARIANTS
X, YB, YM, YF, FL = 7.7, -7.9, 0.6, 7.6, 3.3
ZF, Z2 = 0.35, 5.0
NF, NT = 4, 7                          # 前の棟・塔の、2 階から上の階の数


def build(variant):
    k = Q.start("office_slant", variant)
    k.add("sand", (0.66, 0.565, 0.43), rough=0.75, spec=0.2, noise=(1.4, 0.04), streak=(1.0, 0.10, True), grime=(0.12, 0.3, 2.0))
    k.add("teal_s", (0.040, 0.125, 0.120), rough=0.4, spec=0.35)
    k.add("frame", (0.50, 0.55, 0.53), rough=0.5, snow=0.3)
    for i, c in enumerate(((0.055, 0.175, 0.185), (0.070, 0.205, 0.215), (0.088, 0.240, 0.245), (0.108, 0.275, 0.278))):
        k.add(f"tg{i}", c, snow=0.8, lo=0.55, hi=0.8, rough=0.6, spec=0.12)
    Q.glass(k, "y2", ((0.060, 0.150, 0.165), (0.080, 0.190, 0.205), (0.105, 0.235, 0.245), (0.140, 0.290, 0.295)))
    zf, zt = Z2 + NF * FL, Z2 + NT * FL
    zp = zt + 8.0                      # 斜めの屋根の一番上
    front, back = (-X, X, YM, YF), (-X, X, YB, YM)
    whole = (-X, X, YB, YF)
    cut = 3.2 if k.corner else 0.0
    Q.ground_core(k, whole, cut, Z2)
    B.core(k, "dark", whole, Z2 - 0.4, zf, 1.2)
    B.core(k, "dark", back, Z2 - 0.4, zt, 1.0)
    if cut:
        Q.corner_door(k, whole, cut, ZF, 2.75, Z2 - 0.8, "sand", "frame", "teal_s", "sand")
    k.box("stone_d", *H.grow(whole, 0.2), 0, ZF)
    # 1 階
    for i, f in enumerate(B.rect_faces(k, whole).values()):
        near = cut and i < 2
        nb, ga = (4, f.L - cut) if near else (5, f.L)
        B.shops(k, f, ZF, Z2 - 0.8 - ZF, nb, (0.8, 0.12, "sand"), 5 + i, T=0.9, doors=() if near else (2,) if i else (1, 2, 3), light="warm", a1=ga)
        f.box("sand", 0, f.L, -1.1, 0.12, Z2 - 0.8, Z2)
        bw = f.L / nb
        if near:
            continue
        B.canopy(k, f, "teal_s", "frame", f.L / 2, (3 if i == 0 else 1) * bw - 0.2, 2.1 if i == 0 else 1.3, 3.5, 0.5)
    pier, span, mull = (0.75, 0.3, "sand"), (0.95, -0.1, "teal_s"), None

    def walls(f, z, n, nb, seed, head=1.0, **kw):
        B.grid(k, f, z, n, FL, nb, pier, span, T=0.45, seed=seed, end=0.95, shade=0.10, mull=mull, light=Q.night(n, nb, seed * 3 + 1, 0.9), **kw)
        for fl in range(0, n, 2):          # 2 階ごとの石の横の帯
            f.box("sand", 0, f.L, -0.4, 0.22, z + fl * FL - 0.1, z + fl * FL + 0.5)
        f.box("sand", 0, f.L, -0.5, 0.37, z + n * FL - 0.1, z + n * FL + head)
    ff, fb = B.rect_faces(k, front), B.rect_faces(k, back)
    walls(ff["+y"], Z2, NF, 5, 21)
    walls(ff["+x"], Z2, NF, 2, 22)
    walls(ff["-x"], Z2, NF, 2, 23)
    walls(fb["+x"], Z2, NT, 3, 24, 0.55)
    walls(fb["-x"], Z2, NT, 3, 25, 0.55)
    walls(fb["-y"], Z2, NT + 2, 5, 26, 1.3)
    walls(fb["+y"], zf + 0.1, NT - NF, 5, 27, 0.3)
    # 斜めの屋根: 石の妻と、間のガラスの斜面
    for i, side in enumerate(("+x", "-x")):
        f = fb[side]
        tri = [(0.0, zt + 0.3), (f.L, zt + 0.3), (f.L, zt + 0.9), (0.9, zp), (0.0, zp)]
        f.prism("sand", tri, -0.7, 0.2 + 0.01 * i)
        g = [(1.2, zt + 1.5), (f.L - 2.4, zt + 1.5), (1.2, zp - 2.2)]
        f.prism("tg1", g, 0.1, 0.24)
        for t in (0.36, 0.68):
            a = 1.2 + (f.L - 3.6) * t
            f.box("sand", a - 0.2, a + 0.2, 0.1, 0.32, zt + 1.4, zt + 1.5 + (zp - zt - 3.7) * (1 - t))
    bwall = fb["-y"]                    # 裏: 真ん中に、階段室の青緑のガラスの帯
    c = bwall.L / 2
    bwall.box("tg1", c - 1.25, c + 1.25, -0.2, 0.62, Z2 + 0.3, zp - 1.6)
    for a in (c - 1.35, c + 1.35):
        bwall.box("sand", a - 0.24, a + 0.24, -0.2, 0.85, Z2, zp - 1.2)
    bwall.box("sand", c - 1.6, c + 1.6, -0.2, 0.86, zp - 1.65, zp - 1.05)
    bwall.box("sand", c - 1.6, c + 1.6, -0.2, 0.86, Z2 - 0.1, Z2 + 0.35)
    for fl in range(1, NT + 2):
        bwall.box("frame", c - 1.2, c + 1.2, 0.0, 0.76, Z2 + fl * FL - 0.2, Z2 + fl * FL + 0.15)
        if fl % 2:
            bwall.box(B.lit(k, "tg1", "warm_dim"), c - 0.8, c + 0.8, 0.5, 0.632, Z2 + fl * FL + 0.45, Z2 + (fl + 1) * FL - 0.5)
    bwall.box("sand", 0, bwall.L, -0.9, 0.15, zt + 2 * FL, zp)
    glass_slope(k, zt + 0.9, zp)
    # 前の棟の屋上の庭
    z = zf + 0.1
    k.box("rooft", -X + 0.3, X - 0.3, YM, YF - 0.3, z - 0.4, z)
    k.box("paving", -X + 0.6, X - 0.6, YM + 0.3, YF - 0.6, z - 0.1, z + 0.06)
    k.box("sand", -X - 0.42, X + 0.42, YF - 0.25, YF + 0.42, z + 0.3, z + 1.05)
    for x0, x1 in ((-X - 0.42, -X + 0.25), (X - 0.25, X + 0.42)):
        k.box("sand", x0, x1, YM + 0.45, YF - 0.25, z + 0.3, z + 1.05)
    B.planter(k, -X + 0.8, X - 0.8, YF - 2.4, YF - 0.7, z, 0.45, 1.2, 5)
    B.planter(k, -X + 0.8, -X + 2.4, YM + 0.8, YF - 2.8, z, 0.45, 1.2, 6)
    B.tree(k, X - 2.2, YM + 3.4, 3.4, 1.35, 8, z)
    for x in (-2.6, 1.4):
        k.rod("canvas", x, YM + 2.6, z + 1.9, z + 2.5, 1.25, 0.15, 12)
        k.rod("iron", x, YM + 2.6, z, z + 2.0, 0.12, n=8)
        k.rod("wood", x, YM + 2.6, z + 0.6, z + 0.75, 0.75, n=12)
    k.flush()
    return k.P


def glass_slope(k, z0, z1):
    """塔の上の、前へ傾いたガラスの面"""
    y0, y1, x0, x1 = YM - 0.1, YB + 0.9, -X + 0.7, X - 0.7
    def pt(x, t, up):
        n = math.hypot(y1 - y0, z1 - z0)
        return (x, y0 + (y1 - y0) * t + (z1 - z0) / n * up, z0 + (z1 - z0) * t + (y0 - y1) / n * up)
    def pane(mt, xa, xb, ta, tb, u0, u1):
        k.convex(mt, [pt(x, t, u) for u in (u0, u1) for x, t in ((xa, ta), (xb, ta), (xb, tb), (xa, tb))], B.QUADS)
    pane("dark", x0, x1, 0.0, 1.0, -0.6, -0.1)
    rnd = random.Random(12)
    nx, nt = 5, 5
    bw = (x1 - x0) / nx
    for j in range(nt):
        for i in range(nx):
            g = f"tg{rnd.randrange(4)}"
            pane(g, x0 + i * bw, x0 + (i + 1) * bw, j / nt, (j + 1) / nt, -0.15, 0.0)
            if not k.snowy and j < 3:
                pane(B.lit(k, g, "glow"), x0 + i * bw + 0.4, x0 + (i + 1) * bw - 0.4, j / nt + 0.03, (j + 1) / nt - 0.035, -0.05, 0.012)
    for i in range(nx + 1):
        c = x0 + i * bw
        pane("frame", c - 0.17, c + 0.17, 0.0, 1.0, -0.1, 0.22)
    for j in range(nt + 1):
        t = j / nt
        pane("frame", x0, x1, max(0, t - 0.014), min(1, t + 0.014), -0.1, 0.2)
