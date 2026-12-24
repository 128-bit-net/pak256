"""1×1 の高い事務所（office_campanile.py・office_slant.py。#1052）の共通の部品。MIT License。

座標は升の中心が原点で、正面が +y。壁の面・窓の格子・飾り窓・夜の灯り・雪は、2×2 の建物の parts_large を読む。
高さが 256 のセルに入らないので、セルは 512。向き（番号 0〜7）は turns.py で回し、変種の名前は <季節>_<番号>。
"""
import math
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "objects", "city", "large_buildings", "blender"))
import parts_large as B  # noqa: E402
import turns  # noqa: E402
from parts_large import H  # noqa: E402
from common import mat  # noqa: E402

CELL, ORIGIN_Y = 512, 320
VARIANTS = turns.variants(("summer", "winter"))


def start(name, variant):
    season, n = turns.split(variant)
    k = B.start(name, f"{n}_{season}")
    k.P.location = (0, 0, 0)             # 2×2 の敷地の置き方を外して、升の中心で回す
    k.P.rotation_euler = (0, 0, 0)
    turns.turn(k.P, n)
    k.corner = turns.is_corner(n)        # 4〜7: 1 階の +y と +x の角を落として、入口を角へ向ける
    return k


def sq(h):
    return (-h, h, -h, h)


def glass(k, name, cols):
    for i, c in enumerate(cols):
        k.m[f"g{i}"] = mat(f"{name}_g{i}", c, rough=0.15, spec=0.4)


def night(floors, nb, seed, rate=0.8, skip=(), runs=(2, 2, 3)):
    rnd, out = random.Random(seed), {}
    for fl in range(floors):
        n, i, on = rnd.choice(runs), rnd.randrange(nb), rnd.random() < rate
        for j in range(i, min(nb, i + n)) if on else ():
            if (fl, j) not in skip:
                out[(fl, j)] = rnd.choice(("warm_dim", "warm", "warm"))
    return out


def arch(k, f, mt, a, w, half, zs, z1, d0, d1, n=8):
    """幅 w の半円を抜いた壁（a を中心に ±half、zs〜z1）"""
    r = w / 2
    for s in (-1, 1):
        lo, hi = sorted((a + s * r, a + s * half))
        if hi - lo > 0.01:
            f.box(mt, lo, hi, d0, d1, zs, z1)
    for i in range(n):
        t0, t1 = math.pi * i / n, math.pi * (i + 1) / n
        p = [(a + r * math.cos(t), zs + r * math.sin(t)) for t in (t0, t1)]
        f.prism(mt, [p[0], p[1], (p[1][0], z1 + f.dz), (p[0][0], z1 + f.dz)], d0, d1)


def arch_glass(k, f, g, a, w, z0, zs, d, light=None):
    """半円の頭のガラス（夜は内側だけ灯る）"""
    def pts(q):
        return [(a - w / 2 + q, z0 + q), (a + w / 2 - q, z0 + q)] + [(a + (w / 2 - q) * math.cos(math.pi * i / 10), zs + (w / 2 - q) * math.sin(math.pi * i / 10)) for i in range(11)]
    f.prism(g, pts(-0.05), d - 0.1, d)
    if light:
        f.prism(B.lit(k, g, light), pts(0.24), d - 0.02, d + 0.012)


def courses(k, mt, dk, lo, z0, hi, z1, n, lip=0.12):
    """瓦の段のある四角い屋根"""
    for i in range(n):
        a, b = H.grow(H.lerp_rect(lo, hi, i / n), lip), H.lerp_rect(lo, hi, (i + 1) / n)
        za, zb = z0 + (z1 - z0) * i / n, z0 + (z1 - z0) * (i + 1) / n
        k.box(dk, *a, za - 0.02, za + 0.1)
        k.frustum(mt, H.grow(a, 0.015), za + 0.1, b, zb + 0.02)


def ground_core(k, r, cut, z1, d=1.4):
    """1 階の暗い芯。cut > 0 なら +x・+y の角を落とす"""
    x0, x1, y0, y1 = H.grow(r, -d)
    c = max(0.01, cut)
    B.poly(k, "dark", [(x0, y0), (x1, y0), (x1, y1 - c), (x1 - c, y1), (x0, y1)], 0, z1)


def corner_door(k, r, cut, zf, zh, z1, wall, trim, hood, col):
    """角の入口: 斜めの面のガラスの戸と欄間・庇と、上の階を受ける角の柱"""
    x, y, q = r[1], r[3], math.sqrt(0.5)
    f = B.Line(k, (x - cut, y), (x, y - cut), (q, q), (False, False))
    L = f.L
    f.box(wall, 0.0, 0.45, -0.7, 0.02, zf, z1)
    f.box(wall, L - 0.45, L, -0.7, 0.02, zf, z1)
    B.glass_doors(k, f, L / 2, L - 1.1, zf, zh, -0.2, 2)
    f.box("g2", 0.45, L - 0.45, -0.5, -0.3, zf + zh + 0.2, z1)
    f.box(hood, 0.3, L - 0.3, -0.3, cut * q + 0.35, zf + zh + 0.2, zf + zh + 0.65)
    f.box(trim, 0.2, L - 0.2, -0.3, cut * q + 0.45, zf + zh + 0.32, zf + zh + 0.5)
    k.rod(col, x - 0.5, y - 0.5, zf, z1, 0.42, n=16)
    k.box(trim, x - 1.02, x + 0.02, y - 1.02, y + 0.02, z1 - 0.35, z1)
    k.box("stone_s", x - 0.98, x - 0.02, y - 0.98, y - 0.02, zf - 0.05, zf + 0.35)
