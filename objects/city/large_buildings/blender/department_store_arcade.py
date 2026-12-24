"""百貨店（`pak256_department_store_arcade`。#1052 の案 C。1936 年〜）の Blender モデル。MIT License。

れんがの 4 棟（1 階は飾り窓と縞の庇、上に 3 階、銅の腰折れ屋根）を、十字のガラスのアーケードがつなぐ。4 つの面とも、真ん中に大きなアーチの入口がある。
夜は、飾り窓・入口の戸と、弱い灯りのガラスの屋根。変種は「<配置>_<季節>」（parts_large の先頭の説明）。
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import parts_large as B  # noqa: E402
from parts_large import H, S, Z0  # noqa: E402

VARIANTS, CELL, ORIGIN_Y, TILES = B.VARIANTS, B.FRAME, B.ORIGIN_Y, B.TILES
PI = math.pi
LO, HI, W = 3.8, 49.0, 9.0          # 建物の外の面と、アーケードの幅
C = S / 2
A0, A1 = C - W / 2, C + W / 2
ZF, H1, FH, FLOORS = 0.45, 5.6, 3.9, 3
Z2 = ZF + H1
ZT = Z2 + FLOORS * FH
ZS, R = ZT + 1.2, W / 2 + 0.35      # かまぼこ屋根の立ち上がりと半径


def build(variant):
    k = B.start("department_store", variant)
    k.add("brick", (0.275, 0.140, 0.088), rough=0.92, spec=0.12, noise=(2.0, 0.08), noise2=(0.5, 0.05, 0.35, 0.65), streak=(1.3, 0.10, True), grime=(0.18, 0.3, 2.0))
    k.add("cream2", (0.66, 0.59, 0.455), rough=0.8, spec=0.2, noise=(2.2, 0.04), streak=(0.9, 0.09, True))
    k.add("vault", (0.27, 0.40, 0.42), snow=0.85, lo=0.80, hi=0.97, rough=0.3, spec=0.4, noise=(0.7, 0.07))
    k.add("spire", (0.17, 0.36, 0.29), rough=0.7, noise=(1.4, 0.08), streak=(1.0, 0.10, True), snow=0.88, lo=0.16, hi=0.40)   # 小さな塔の屋根。copper は急な面に雪が載らないので、雪の載る傾きだけを変えた物
    k.add("rib", (0.60, 0.63, 0.58), snow=0.0, rough=0.6)
    B.ground(k)
    for q in ((2.2, S - 2.2, 2.2, LO + 0.1), (2.2, S - 2.2, HI - 0.1, S - 2.2), (2.2, LO + 0.1, LO, HI), (HI - 0.1, S - 2.2, LO, HI)):
        B.walkway(k, *q, h=0.03)
    B.walkway(k, A0, A1, 0.03, S - 0.03, "path", 0.09)
    B.walkway(k, 0.03, S - 0.03, A0, A1, "path", 0.10)
    beds = (((4.0, 17.4), (35.4, 48.6)), (19.4, 33.4))
    B.streetside(k, {s: beds for s in H.SIDES}, 160)
    for i, r in enumerate(((LO, A0, LO, A0), (A1, HI, LO, A0), (LO, A0, A1, HI), (A1, HI, A1, HI))):
        wing(k, i, r)
    arcade(k)
    for s in H.SIDES:
        gate(k, s)
    dome(k)
    k.flush()
    return k.P


def wing(k, i, r):
    """4 棟の 1 つ。外を向く 2 面に飾り窓・窓・屋根窓、屋上に物を 1 つ"""
    B.core(k, "dark", r, 0, Z2, 1.2)
    B.core(k, "g0", r, Z2, ZT, 0.6)
    faces = B.rect_faces(k, r)
    for j, (s, f) in enumerate(faces.items()):
        if abs(H.face(r, s)[0] - C) < 10:                 # アーケードの中の面（見えない）
            f.box("cream2", 0, f.L, -1.3, 0, 0, ZT)
            continue
        first = (r[0] if s[1] == "y" else r[2]) < C - 5   # 入口の門が、この面の終わりの側にある
        a0, a1 = (0.0, f.L - 1.7) if first else (1.7, f.L)
        f.box("cream2", *((f.L - 1.7, f.L) if first else (0, 1.7)), -1.0, 0.05, 0, ZT)
        B.shops(k, f, ZF, H1 - 0.8, 4, (1.2, 0.1, "cream2"), 70 + i * 4 + j, a0, a1, (("teal", "canvas"), 1.1, 4.3))
        f.box("cream2", 0, f.L, -1.0, 0.3, Z2 - 0.8, Z2 + 0.1)
        B.grid(k, f, Z2, FLOORS, FH, 4, (1.7, 0.2, "brick"), (1.5, 0.05, "brick"), T=0.55, seed=80 + i * 4 + j, end=2.0,
               mull=(0.3, -0.3, "cream2"), shade=0.1, sill=0.16, a0=a0, a1=a1)
        f.box("brick", 0, f.L, -0.65, 0.2, ZT, ZT + 0.9)
        f.box("cream2", 0, f.L, -0.4, 0.75, ZT + 0.7, ZT + 1.3)
        f.box("cream2", 0, f.L, -0.4, 0.28, Z2 + FH * 2, Z2 + FH * 2 + 0.35)
        for q in H.spread(2.0, f.L - 2.0, 4):             # 屋根窓（角で隣の面の窓と重ならず、裏の面の窓が屋上の縁の上に出ない高さ）
            f.box("cream2", q - 1.0, q + 1.0, -2.2, -0.15, ZT + 1.3, ZT + 3.6)
            f.box("g1", q - 0.62, q + 0.62, -0.3, -0.1, ZT + 1.7, ZT + 3.25)
            f.box("copper", q - 1.2, q + 1.2, -2.4, 0.05, ZT + 3.6, ZT + 3.9)
            f.cap(q - 1.2, q + 1.2, -1.6, 0.05, ZT + 3.9, 0.16)
    # 腰折れの屋根（1 階ぶん）
    B.frust(k, "copper", H.grow(r, 0.3), ZT + 1.25, ZT + 5.0, 2.2)
    top = H.grow(r, -2.0)
    B.ring(k, "cream2", top, ZT + 4.9, ZT + 5.5, 0.1, 0.45)
    z = ZT + 5.15
    k.box("rooft", *H.grow(top, -0.2), z - 0.25, z)
    x, y = (r[0] + r[1]) / 2, (r[2] + r[3]) / 2
    if i == 0:
        H.hvac(k, x - 3, x + 3, y - 2, y + 2, z, z + 2.0, 3)
        k.cap(x - 3, x + 3, y - 2, y + 2, z + 2.0, 0.12)
    elif i < 3:
        B.penthouse(k, (x - 2.6, x + 2.4, y - 2.5, y + 2.1), z, 2.8, "cream2", "cream2")
    else:                                                 # 屋上の庭
        B.lawn(k, x - 5, x + 5, y - 5, y + 5, z)
        for j, (dx, dy) in enumerate(((-3, -3), (3, -2.6), (-2.8, 3), (2.8, 3), (0, 0))):
            B.bush(k, x + dx, y + dy, z + 0.3, 1.2, 1.7, j)


def arcade(k):
    """十字のかまぼこ屋根（ガラスと鉄の肋）。冬は、上の雪の載る板を灯さない"""
    n = 10
    q = [(C + rr * math.cos(PI * i / n), ZS + rr * math.sin(PI * i / n) * 1.15) for rr in (R, R - 0.4, R + 0.08) for i in range(n + 1)]
    outer, inner, line = q[:n + 1], q[n + 1:2 * n + 2], q[2 * n + 2:]
    for axis in "yx":
        def at(p, e):
            return (p[0], e, p[1]) if axis == "y" else (e, p[0], p[1])
        for e0, e1 in ((LO + 1.2, C - 5.5), (C + 5.5, HI - 1.2)):
            for i in range(n):
                mt = "vault" if k.snowy and 3 <= i < 7 else B.lit(k, "vault", "glow_dim")
                k.convex(mt, [at(v[j], e) for e in (e0, e1) for v, j in ((outer, i), (outer, i + 1), (inner, i + 1), (inner, i))], B.QUADS)
            m = round((e1 - e0) / 2.6)
            for j in range(m + 1):
                e = e0 + (e1 - e0) * j / m
                for i in range(n):
                    k.bar("rib", at(line[i], e), at(line[i + 1], e), 0.36, 0.36)
            top = (C, ZS + R * 1.15 + 0.1)
            k.bar("rib", at(top, e0), at(top, e1), 0.5, 0.4)


def gate(k, s):
    """面 s の真ん中の、大きなアーチの入口と、両脇の小さな塔"""
    r = (A0 - 1.2, A1 + 1.2, LO, HI) if s[1] == "y" else (LO, HI, A0 - 1.2, A1 + 1.2)
    f = B.rect_faces(k, r)[s]
    L, ac = f.L, f.L / 2
    ra, top = W / 2 - 0.9, ZS + 0.6

    def arch(g, z0=ZF, n=16):
        return [(ac - ra - g, z0), (ac + ra + g, z0)] + [(ac + (ra + g) * math.cos(PI * i / n), top + (ra + g) * math.sin(PI * i / n)) for i in range(n + 1)]
    f.prism("cream2", [(0, 0), (L, 0), (L, ZS + 2.2), (L - 1.4, ZS + 3.6), (ac + 2.2, ZS + 6.6), (ac - 2.2, ZS + 6.6), (1.4, ZS + 3.6), (0, ZS + 2.2)], -1.6, 0.9)
    f.prism("wstone", arch(0.55), 0.5, 1.15)
    f.prism("vault", arch(0.0), 0.5, 1.25)
    f.prism(B.lit(k, "vault", "glow_dim"), arch(-0.2, 4.9), 1.2, 1.25 + B.LIT_D)
    for j in range(1, 6):
        u = -ra + 2 * ra * j / 6
        f.box("rib", ac + u - 0.15, ac + u + 0.15, 1.0, 1.36, ZF, top + math.sqrt(ra ** 2 - u ** 2) - 0.05)
    for z in (8.6, 12.6, top):
        f.box("rib", ac - ra, ac + ra, 1.0, 1.4, z, z + 0.32)
    B.glass_doors(k, f, ac, 2 * ra - 0.2, ZF, 3.4, 1.45, 5)
    f.box("teal", ac - ra - 0.8, ac + ra + 0.8, 1.0, 3.1, 4.3, 4.75)
    f.box("brass", ac - ra - 0.9, ac + ra + 0.9, 1.0, 3.2, 4.42, 4.62)
    f.cap(ac - ra - 0.8, ac + ra + 0.8, 1.2, 3.1, 4.75)
    for e in (0.7, L - 0.7):
        f.box("cream2", e - 1.1, e + 1.1, -1.8, 1.4, 0, ZS + 4.0)
        f.box("wstone", e - 1.3, e + 1.3, -2.0, 1.6, ZS + 4.0, ZS + 4.4)
        k.convex("spire", [f.pt(e + a, d, ZS + 4.4) for a, d in ((-1.2, -1.9), (1.2, -1.9), (1.2, 1.5), (-1.2, 1.5))]
                 + [f.pt(e + a, d - 0.2, ZS + 7.2) for a, d in ((-.12, -.12), (.12, -.12), (.12, .12), (-.12, .12))], B.QUADS)


def dome(k):
    """真ん中の塔とガラスの丸屋根"""
    n = 16

    def ring(rr, z, shift=0.5):
        return [(C + rr * math.cos(2 * PI * (i + shift) / n), C + rr * math.sin(2 * PI * (i + shift) / n), z) for i in range(n + 1)]

    def drum(mt, rr, z0, z1):
        B.poly(k, mt, [p[:2] for p in ring(rr, 0)[:-1]], z0, z1)
    drum("cream2", 8.2, ZT, ZS + 6.0)
    drum(B.lit(k, "vault", "glow_dim"), 7.9, ZS + 6.0, ZS + 7.8)
    for x, y, _ in ring(8.0, 0)[:-1]:
        k.rod("cream2", x, y, ZS + 6.0, ZS + 7.8, 0.32, n=8)
    drum("wstone", 8.6, ZS + 5.7, ZS + 6.1)
    drum("wstone", 8.6, ZS + 7.8, ZS + 8.3)
    prof = [(8.0 * math.cos(PI / 2 * j / 8), ZS + 8.3 + 7.0 * math.sin(PI / 2 * j / 8)) for j in range(8)] + [(1.3, ZS + 15.2)]
    for j, ((r0, za), (r1, zb)) in enumerate(zip(prof, prof[1:])):
        mt = "vault" if k.snowy and j >= 4 else B.lit(k, "vault", "glow_dim")
        o0, o1, i0, i1 = ring(r0, za), ring(r1, zb), ring(r0 * 0.9, za - 0.3), ring(r1 * 0.9, zb - 0.3)
        b0, b1 = ring(r0 + 0.05, za), ring(r1 + 0.05, zb + 0.05)
        for i in range(n):
            k.convex(mt, [o0[i], o0[i + 1], o1[i + 1], o1[i], i0[i], i0[i + 1], i1[i + 1], i1[i]], B.QUADS)
            k.bar("rib", b0[i], b1[i], 0.36, 0.3)
    k.rod("cream2", C, C, ZS + 14.9, ZS + 17.0, 1.3, n=12)
    k.rod("copper", C, C, ZS + 17.0, ZS + 19.0, 1.6, 0.15, n=12)
