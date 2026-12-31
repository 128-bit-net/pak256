"""穀物の農場（grain_farm.py）の部品: 材質・轍・穀物の山・麻袋・躯体・風抜き・荷積み台・木（#1604）。MIT License。

座標は敷地の中心が原点の「ゲームの座標」（x = 画面の右下、y = 画面の左下、z = 上。m）。古い農家と納屋の部品（parts_old.py）を読む（bpy が要る）。
"""
import math
import os
import random
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "objects", "scenery", "decor"))
sys.path.insert(0, os.path.join(ROOT, "objects", "industry", "wood_chain", "blender"))
sys.path.insert(0, os.path.join(ROOT, "objects", "city", "town_buildings", "blender"))
sys.path.insert(0, os.path.join(ROOT, "objects", "industry", "blender"))
from mathutils import Vector, noise  # noqa: E402
import parts_old as O  # noqa: E402
from common import G, box  # noqa: E402
from palette import EARTH, EARTH_DARK, GRASS  # noqa: E402
from parts import _make_consistent, bmat, mesh_obj  # noqa: E402
from parts_corner import poly  # noqa: E402
from parts_ground import Site  # noqa: E402
from parts_old import Kit  # noqa: E402
from parts_roof_planes import extrude  # noqa: E402

RK = {"pitch": 0.62, "col": 1.25, "lip": 0.10, "strip": 0.10, "snow_pitch": 0.62}   # 石板の屋根の割り


def mix(a, b, t):
    return tuple(x + (y - x) * t for x, y in zip(a, b))


def mats(P):
    m = O.base_mats(P, 2.2)
    m["grain"] = bmat("g_grain", (0.62, 0.415, 0.150), P, rough=0.95, spec=0.05, noise=(2.2, 0.10), bump=(16, 0.5))
    m["straw"] = O.shades("g_straw", (0.66, 0.50, 0.215), P, (1.0, 0.84, 1.12), rough=0.95, spec=0.05, noise=(6, 0.18), bump=(14, 0.8))
    m["strawb"] = bmat("g_strawb", (0.60, 0.45, 0.19), P, rough=0.95, spec=0.05, noise=(6, 0.18), bump=(14, 0.8))
    m["sack"] = O.shades("g_sack", (0.56, 0.455, 0.30), P, (1.0, 0.86, 1.12), rough=0.95, spec=0.05, noise=(5, 0.08))
    m["stone"] = O.stone("g_stone", (0.325, 0.298, 0.250), P)
    m["flag"] = O.shades("g_flag", (0.40, 0.365, 0.300), P, (1.0, 0.92, 1.07, 0.97), rough=0.95, spec=0.1, noise=(2.5, 0.07))
    m["deck"] = O.shades("g_deck", (0.40, 0.315, 0.215), P, (1.0, 0.88, 1.1), rough=0.9, spec=0.1, noise=(3, 0.1))
    m["joint"] = bmat("g_joint", (0.27, 0.205, 0.135), P, rough=0.98, spec=0.05)
    m["door"] = O.wood("g_door", (0.150, 0.200, 0.175), P, 0.12, k=1.25)      # 緑がかった灰の戸（差し色）
    m["turf"] = bmat("g_turf", tuple(1.4 * c for c in O.albedo(GRASS)), P, rough=0.95, spec=0.05, noise=(2.2, 0.16), bump=(12, 0.6))
    m["rut"] = bmat("g_rut", O.albedo(mix(EARTH_DARK, EARTH, 0.75)), P, rough=0.97, spec=0.05, noise=(1.6, 0.12), bump=(14, 0.4))
    m["leafsite"] = Site.__new__(Site)
    t = m["leafsite"]
    t.P, t.n = P, 0
    t.m = {"trunk": bmat("s_trunk", (0.15, 0.10, 0.062), P, rough=0.95),
           "leaf0": bmat("leaf_t0", (0.095, 0.185, 0.050), P, rough=0.9, spec=0.12, noise=(1.6, 0.22), bump=(5, 0.6)),
           "leaf1": bmat("leaf_t1", (0.125, 0.225, 0.062), P, rough=0.9, spec=0.12, noise=(1.6, 0.22), bump=(5, 0.6))}
    return m


def ruts(P, m, pts, gauge=1.9, w=0.42, seed=1):
    """轍。pts の折れ線をなめらかにつないだ 2 本の帯"""
    V = [Vector(p) for p in pts]
    c = []
    for i in range(len(V) - 1):
        a, b, d, e = V[max(0, i - 1)], V[i], V[i + 1], V[min(len(V) - 1, i + 2)]
        for j in range(10):
            t = j / 10
            c.append(0.5 * (2 * b + (d - a) * t + (2 * a - 5 * b + 4 * d - e) * t * t + (3 * b - a - 3 * d + e) * t ** 3))
    c.append(V[-1])
    rnd = random.Random(seed)
    for s in (-1, 1):
        L, R = [], []
        for i, p in enumerate(c):
            d = (c[min(i + 1, len(c) - 1)] - c[max(i - 1, 0)]).normalized()
            n = Vector((-d.y, d.x))
            ww = w / 2 * min(1, (len(c) - 1 - i) / 6 + 0.1)      # 奥の端は細く消える
            q = p + n * s * gauge / 2
            L.append(tuple(q + n * (ww + rnd.uniform(-.05, .05))))
            R.append(tuple(q - n * (ww + rnd.uniform(-.05, .05))))
        poly("rut", [(x, min(y, 26.36)) for x, y in L + R[::-1]], 0.0, 0.066 + 0.003 * seed, m["rut"], P)


def mound(P, m, x, y, rx, ry, h, seed, z=0.05, power=1.15):
    """穀粒の山（安息角の、裾の広いなめらかな円すい）"""
    nr, na, v, f = 10, 40, [G(x, y, z + h)], []
    for i in range(1, nr + 1):
        t = i / nr
        for j in range(na):
            u = 6.2832 * j / na
            q = noise.noise(Vector((math.cos(u) * 1.3 + seed * 5.1, math.sin(u) * 1.3, t * 1.5)))
            r = t * (1 + 0.16 * q)
            v.append(G(x + rx * r * math.cos(u), y + ry * r * math.sin(u), z + h * max(0, (1 - t)) ** power * (1 + 0.10 * q) - (0.06 if i == nr else 0)))
    for j in range(na):
        f.append((0, 1 + (j + 1) % na, 1 + j))
        for i in range(nr - 1):
            a, b = 1 + i * na + j, 1 + i * na + (j + 1) % na
            f.append((a, b, b + na, a + na))
    o = mesh_obj("mound", v, f, m, P)
    _make_consistent(o)
    for p in o.data.polygons:
        p.use_smooth = True


def sacks(P, m, x, y, nx, ny, rows, seed, z=0.0, axis="x"):
    """積んだ麻袋。上の段ほど数を減らす"""
    rnd = random.Random(seed)
    w, d, h = (1.12, 0.74, 0.50) if axis == "x" else (0.74, 1.12, 0.50)
    for r in range(rows):
        cx = nx - r if axis == "x" else nx
        cy = ny if axis == "x" else ny - r
        for i in range(max(1, cx)):
            for j in range(max(1, cy)):
                a = x + (i - (max(1, cx) - 1) / 2) * w + rnd.uniform(-.05, .05)
                b = y + (j - (max(1, cy) - 1) / 2) * d + rnd.uniform(-.04, .04)
                box("sack", a - w / 2 + .02, a + w / 2 - .02, b - d / 2 + .02, b + d / 2 - .02, z + r * h * .92, z + r * h * .92 + h, rnd.choice(m["sack"]), bevel=0.17, parent=P, seg=3)


def tiles(P, key, color, ks=(1.0, 1.05, 0.83, 1.17, (1.12, 0.98, 0.86), (0.88, 0.95, 1.02))):
    return O.shades(key, color, P, ks, rough=0.88, spec=0.15, noise=(2.5, 0.08), bump=(24, 0.25)), bmat(key + "_butt", tuple(c * 0.55 for c in color), P, rough=0.9)


def body(P, m, x0, x1, y0, y1, H, axis, k):
    """躯体（中身の暗い箱と妻の三角）。棟の高さを返す"""
    box("core", x0, x1, y0, y1, 0, H, m["gap"], parent=P)
    c, h = ((x0 + x1) / 2, (x1 - x0) / 2) if axis == "y" else ((y0 + y1) / 2, (y1 - y0) / 2)
    lo, hi, a0, a1 = (x0, x1, y0, y1) if axis == "y" else (y0, y1, x0, x1)
    extrude("gable", [(lo, H - .01), (hi, H - .01), (c, H + h * k - .02)], axis, a0, a1, m["gap"], P)
    return H + h * k


def louvre(k, m, side, p, a, z, w=1.1, h=0.9, fr="trim"):
    """風抜きの小窓（よろい板）"""
    k.wall(m[fr], side, p, a - w / 2 - .16, a + w / 2 + .16, 0, .15, z - .16, z + h + .16)
    k.wall(m["void"], side, p, a - w / 2, a + w / 2, 0, .17, z, z + h)
    n = max(2, round(h / .42))
    for i in range(n):
        q = z + h * (i + .3) / n
        k.wall(m["deck"][i % 2], side, p, a - w / 2, a + w / 2, 0, .22, q, q + .17)


def ridge_vent(P, m, x, y, z, tile, butt, w=1.0, l=1.3, h=1.5):
    """棟の上の換気の小屋根（棟が x の向きの屋根に載る）"""
    k = Kit(P, "vent")
    k.box(m["deck"][1], x - l, x + l, y - w, y + w, z - 1.2, z + h)
    for side, p, a in (("+y", y + w, x), ("+x", x + l, y)):
        louvre(k, m, side, p, a, z + .35, (l if side == "+y" else w) * 1.35, h - .65)
    k.done()
    O.gable("ventroof", "x", y, w, x - l, x + l, z + h, .7, .3, .3, tile, butt, tile[2], m["beam"], P, int(x * 10) + 900, pitch=.55, col=.9)


def platform(P, m, x0, x1, y0, y1, z, seed=1, face="+y", ends=True):
    """荷積み台（石の足と板の床）"""
    k = Kit(P, "platform")
    k.box(m["void"], x0 + .3, x1 - .3, y0, y1 - .35, 0, z - .2)
    rnd = random.Random(seed)
    n = round((x1 - x0) / .75)
    for i in range(n):
        a, b = x0 + (x1 - x0) * i / n, x0 + (x1 - x0) * (i + 1) / n
        k.box(rnd.choice(m["deck"]), a + .04, b - .04, y0, y1, z - .16, z + rnd.uniform(0, .02))
    k.box(m["trim"], x0 - .04, x1 + .04, y1 - .12, y1 + .08, z - .34, z - .10)
    k.box(m["trim"], x1 - .12, x1 + .08, y0, y1, z - .34, z - .10)
    q = max(1, round((x1 - x0) / 3.2))
    for i in range(q + 1):
        a = x0 + .4 + (x1 - x0 - .8) * i / q
        k.box(m["stone"][i % 4], a - .38, a + .38, y1 - .75, y1 - .05, 0, z - .3)
    k.box(m["stone"][1], x1 - .8, x1 - .05, y0 + .2, y0 + .9, 0, z - .3)
    k.done()


def tree(m, x, y, h, r, seed):
    m["leafsite"].tree(x, y, h, r, seed)


def bushes(m, pts):
    for x, y, r in pts:
        m["leafsite"].bush(x, y, r, r)
