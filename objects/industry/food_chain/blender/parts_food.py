"""食品工場（#1605）の Blender モデルの案が共有する部品: 煉瓦の棟・アーチの窓・穀物の印と缶の印・袋・缶の木箱・穀物の荷車。MIT License。

石油・鉄鋼・家具の産業の部品（parts_oil・parts_steel・parts_furniture・parts_old_store）を読むだけで、変えない。
座標は敷地の北の角が (0, 0)（x = 画面の右下、y = 画面の左下、z = 上。m）。看板は印の絵だけで、文字と会社の名前は入れない。
"""
import math
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
IND = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(IND, "wood_chain", "blender"))
sys.path.insert(0, os.path.join(IND, "steel_chain", "blender"))
sys.path.insert(0, os.path.join(IND, "oil_chain", "blender"))
sys.path.insert(0, os.path.join(IND, "blender"))
import parts_old_store as B  # noqa: E402
import parts_steel as T  # noqa: E402
from parts_steel import F, O, Z0, bmat, site  # noqa: E402,F401
from parts_town_a import ventilator  # noqa: E402

Kit = T.Kit
S = 79.2


def food_mats(P, lanes=()):
    m = B.mats(P, "fo_")

    def add(key, color, **kw):
        m[key] = bmat("fo_" + key, color, P, **kw)
    add("slate", (0.128, 0.142, 0.165), rough=0.7, spec=0.25, noise=(1.2, 0.06))
    B.shingle(m["slate"], P, 0.62, moss=0.18)
    add("tile_ridge", (0.27, 0.275, 0.28), rough=0.7, spec=0.25)
    add("copper", (0.155, 0.330, 0.270), rough=0.6, spec=0.3, noise=(1.1, 0.10), streak=(1.2, 0.15, True))
    add("grain", (0.690, 0.430, 0.105), rough=0.95, spec=0.08, noise=(1.6, 0.10), bump=(16, 0.7))
    add("sack", (0.560, 0.450, 0.280), rough=0.95, spec=0.08, noise=(2.0, 0.10))
    add("sack_hi", (0.660, 0.550, 0.365), rough=0.95, spec=0.08, noise=(2.0, 0.08))
    for key in ("sack", "sack_hi"):
        m[key + "_dry"] = m[key].copy()
    add("tin", (0.560, 0.580, 0.590), rough=0.35, metal=0.3, spec=0.5)
    add("tin_hi", (0.700, 0.715, 0.720), rough=0.35, metal=0.2, spec=0.5)
    add("label", (0.500, 0.075, 0.045), rough=0.55, spec=0.3)
    add("silo", (0.430, 0.185, 0.120), rough=0.9, spec=0.12, noise=(1.6, 0.06), noise2=(0.4, 0.05, 0.35, 0.65), streak=(1.1, 0.14, True), grime=(0.2, 0.3, 2.4))
    T.worn_brick(m["silo"], P, 0.06)
    m["yard"] = F.ground("fo_yard", (0.345, 0.318, 0.272), P, panel=(2.2, 2.2), var=0.05, joint=0.82, dirt=(0.17, 0.145, 0.115), noise_=(2.2, 0.06))
    T.worn_paving(m["yard"], P, (2.2, 2.2), var=0.07, crack=0.0, oil=0.22, oil_color=(0.12, 0.10, 0.08), dust=0.25, dust_color=(0.43, 0.36, 0.24), lines=lanes)
    m["dock"] = m["coping"].copy()                                     # 荷台の上面（ひさしの下は冬も雪が無いので、名前を分ける）
    return m


# ---------- 棟 ----------
def walls(k, x0, x1, y0, y1, h, bands=(), mt="brick", z0=Z0):
    """煉瓦の箱: 石の腰・階の間の帯・軒の歯飾りと蛇腹"""
    k.box(mt, x0, x1, y0, y1, z0, z0 + h)
    k.box("stone", x0 - 0.14, x1 + 0.14, y0 - 0.14, y1 + 0.14, z0, z0 + 0.8)
    for z in bands:
        k.box("stone", x0 - 0.12, x1 + 0.12, y0 - 0.12, y1 + 0.12, z0 + z, z0 + z + 0.3)
    k.box("brick_hi", x0 - 0.18, x1 + 0.18, y0 - 0.18, y1 + 0.18, z0 + h - 0.75, z0 + h - 0.3)
    k.box("stone", x0 - 0.32, x1 + 0.32, y0 - 0.32, y1 + 0.32, z0 + h - 0.3, z0 + h)


def piers(k, side, p, a0, a1, n, z0, z1, w=0.7, d=0.26):
    for i in range(n + 1):
        a = a0 + w / 2 + (a1 - a0 - w) * i / n
        k.wall("brick", side, p, a - w / 2, a + w / 2, -0.05, d, z0, z1)


def bow(a, z, r, rise, n=10):
    return [(a + r * math.cos(math.pi * i / n), z + rise * math.sin(math.pi * i / n)) for i in range(n + 1)]


def arch(k, side, p, a, z, w, h, nx=2, ny=3, rise=None, frame="sash_w", light=None):
    """上が弧の窓（z から弧の始まりまで h）。弧の上は明るい煉瓦の迫り石。light は夜の灯りの名前（tools/lights.py）"""
    rise = w * 0.22 if rise is None else rise
    t = z + h
    k.prism("brick_hi", side, p, bow(a, t, w / 2 + 0.36, rise + 0.36), -0.05, 0.075)
    k.prism(frame, side, p, bow(a, t, w / 2 + 0.13, rise + 0.13), -0.05, 0.10)
    k.prism("glass_hi", side, p, bow(a, t, w / 2 - 0.02, rise - 0.02), -0.05, 0.12)
    F.window(k, side, p, a, z, w, h, nx, ny, frame=frame, sill="stone")
    if rise > 0.9:
        for i in range(1, nx):
            c = a - w / 2 + w * i / nx
            top = t + rise * math.sqrt(max(0, 1 - ((c - a) / (w / 2)) ** 2)) - 0.05
            k.wall(frame, side, p, c - 0.06, c + 0.06, 0, 0.14, t, top)
    if light:
        F.light_window(k, side, p, a, z, w, h, ny, light, frame, nx=nx)
        k.wall(F.lit(k, "glass_hi", light), side, p, a - w / 2 + 0.18, a + w / 2 - 0.18, 0.0, 0.014, t - 0.2, t)      # 弧との間（空けると黒い点が並ぶ）
        k.prism(F.lit(k, "glass_hi", light), side, p, bow(a, t, w / 2 - 0.2, rise - 0.1), -0.05, 0.135)


def rows(k, side, p, a0, a1, n, zs, w, h, skip=(), pier=True, top=None, nx=2, ny=3, light=None):
    """窓の列。zs は階ごとの窓の下端。skip は (階, 番号)。light は {(階, 番号): 夜の灯りの名前}"""
    for j, z in enumerate(zs):
        for i in range(n):
            if (j, i) not in skip:
                arch(k, side, p, a0 + (a1 - a0) * (i + 0.5) / n, Z0 + z, w, h, nx, ny, light=(light or {}).get((j, i)))
    if pier:
        piers(k, side, p, a0, a1, n, Z0 + 0.8, top)


def gabled(k, axis, a0, a1, b0, b1, h, rise, bands=(), roof="slate"):
    """切妻の煉瓦の棟。妻の壁・段ぶきの屋根・破風"""
    x = (a0, a1, b0, b1) if axis == "x" else (b0, b1, a0, a1)
    walls(k, *x, h, bands)
    for a in (a0, a1 - 0.3):
        T.gable_wall(k, "brick", axis, a, 0.3, b0, b1, Z0 + h - 0.01, Z0 + h + rise)
    B.gable_roof(k, axis, a0, a1, b0, b1, Z0 + h + 0.05, Z0 + h + rise, roof, over=0.7, end=0.5)


def pyramid(k, x0, x1, y0, y1, z, rise, mt="copper", o=0.5, tip=1.3):
    """四角すいの屋根（縦の押さえと、上の飾り）"""
    xm, ym = (x0 + x1) / 2, (y0 + y1) / 2
    q = (x0 - o, x1 + o, y0 - o, y1 + o)
    k.box("frame", q[0], q[1], q[2], q[3], z, z + 0.3)
    k.frustum(mt, q, z + 0.3, (xm - 0.12, xm + 0.12, ym - 0.12, ym + 0.12), z + rise)
    for x in q[:2]:
        for y in q[2:]:
            k.bar("tile_ridge", (x, y, z + 0.36), (xm, ym, z + rise), 0.24, 0.2)
    k.rod("tile_ridge", xm, ym, z + rise - 0.2, z + rise + tip, 0.16, 0.08, 8)


def vents(k, P, m, pts, r=0.62, h=1.5):
    for x, y, z in pts:
        ventilator(P, x, y, z, m["trim"], m["coping"], m["dark"], r=r, h=h)


def canopy(k, x0, x1, y0, y1, z, posts=5, drop=0.6, mt="slate_dk"):
    """荷さばきのひさし（y1 が手前。鉄の柱と持ち送り）"""
    k.convex("copper" if mt == "copper" else mt, [(x, y, zz) for x in (x0, x1) for y, zz in ((y0, z), (y1, z - drop), (y1, z - drop + 0.22), (y0, z + 0.22))], F.QUADS)
    k.box("frame", x0 - 0.05, x1 + 0.05, y1 + 0.005, y1 + 0.18, z - drop - 0.22, z - drop + 0.34)
    k.box("frame", x1 + 0.005, x1 + 0.16, y0, y1, z - drop - 0.1, z - drop + 0.16)
    if "snow" in k.m:
        k.convex("snow", [(x, y, zz) for x in (x0 + 0.03, x1 - 0.03) for y, zz in ((y0, z + 0.18), (y1 + 0.12, z - drop + 0.17), (y1 + 0.04, z - drop + 0.42), (y0, z + 0.42))], F.QUADS)
    n = round((x1 - x0) / 2.6)
    for i in range(1, n):
        x = x0 + (x1 - x0) * i / n
        k.bar("trim", (x, y0, z + 0.25), (x, y1, z - drop + 0.25), 0.15, 0.1)
    for i in range(posts):
        x = x0 + 0.4 + (x1 - x0 - 0.8) * i / (posts - 1)
        k.box("steel", x - 0.15, x + 0.15, y1 - 0.5, y1 - 0.2, Z0, z - drop + 0.05)


def dock(k, x0, x1, y0, y1, h=1.1):
    k.box("concrete", x0, x1, y0, y1, Z0, Z0 + h - 0.16)
    k.box("dock", x0 - 0.1, x1 + 0.1, y0, y1 + 0.12, Z0 + h - 0.16, Z0 + h)
    return Z0 + h


# ---------- 印 ----------
def ear(k, mt, side, p, a, z, h, d0=0.0, d1=0.08):
    """麦の穂の印（茎と、左右に開く粒）"""
    u = h / 10
    k.prism(mt, side, p, [(a - 0.45 * u, z), (a + 0.45 * u, z), (a + 0.45 * u, z + 8 * u), (a - 0.45 * u, z + 8 * u)], d0, d1 - 0.01)
    for i in range(4):
        b = z + (2.6 + 1.6 * i) * u
        for s in (-1, 1):
            k.prism(mt, side, p, [(a + s * x * u, b + y * u) for x, y in ((0.4, -0.2), (2.4, 0.7), (3.3, 2.6), (1.2, 1.35))], d0, d1)
    k.prism(mt, side, p, [(a, z + 7.9 * u), (a + 1.15 * u, z + 9.0 * u), (a, z + 10.6 * u), (a - 1.15 * u, z + 9.0 * u)], d0, d1)


def can_mark(k, side, p, a, z, w, h, d0=0.0, d1=0.08):
    """缶の印（銀の胴・赤い帯・上下の縁）"""
    k.wall("tin_hi", side, p, a - w / 2, a + w / 2, d0, d1, z, z + h)
    k.wall("label", side, p, a - w / 2, a + w / 2, d0, d1 + 0.03, z + h * 0.24, z + h * 0.76)
    for q in (z, z + h * 0.9):
        k.wall("tin", side, p, a - w / 2 - 0.1, a + w / 2 + 0.1, d0, d1 + 0.05, q, q + h * 0.1)


def board(k, side, p, a, z, w, h, d=0.0):
    """看板: 木の枠・クリームの地・麦の穂と缶"""
    k.wall("wood", side, p, a - w / 2, a + w / 2, d, d + 0.24, z, z + h)
    k.wall("cream", side, p, a - w / 2 + 0.25, a + w / 2 - 0.25, d, d + 0.3, z + 0.25, z + h - 0.25)
    e = h - 0.7
    ear(k, "wood", side, p, a - w * 0.25, z + 0.33, e * 0.96, d + 0.3, d + 0.38)
    can_mark(k, side, p, a + w * 0.2, z + 0.42, e * 0.95, e * 0.96, d + 0.3, d + 0.36)


def big_can(k, x, y, z, r, h):
    """屋上の大きな缶の形の水槽（銀の胴・赤い帯・麦の穂の代わりの金の輪）"""
    for sx in (-1, 1):
        for sy in (-1, 1):
            k.box("steel", x + sx * r * 0.6 - 0.2, x + sx * r * 0.6 + 0.2, y + sy * r * 0.6 - 0.2, y + sy * r * 0.6 + 0.2, z - 1.2, z)
    k.lathe("tin", (x, y, 0), ((0, z), (r + 0.16, z), (r + 0.16, z + 0.35), (r, z + 0.45), (r, z + h - 0.45), (r + 0.16, z + h - 0.35), (r + 0.16, z + h)), n=44)
    k.lathe("tin_hi", (x, y, 0), ((r + 0.16, z + h), (r - 0.2, z + h), (r - 0.2, z + h - 0.18), (r * 0.62, z + h - 0.18), (r * 0.6, z + h - 0.05), (0, z + h - 0.05)), n=44)
    k.disc(x, y, z + h - 0.02, r + 0.05, 0.14)
    k.lathe("label", (x, y, 0), ((r, z + h * 0.2), (r + 0.06, z + h * 0.2), (r + 0.06, z + h * 0.8), (r, z + h * 0.8)), n=44)
    for q in (0.24, 0.70):
        k.lathe("cream", (x, y, 0), ((r + 0.06, z + h * q), (r + 0.1, z + h * q), (r + 0.1, z + h * (q + 0.06)), (r + 0.06, z + h * (q + 0.06))), n=44)


# ---------- 荷 ----------
def sacks(k, x, y, nx, ny, tiers, z=Z0, seed=1, dry=False):
    """穀物の袋の山（1 袋 1.3 × 0.85 × 0.5m）。上の段ほど少し引く。dry: 屋根の下（冬も雪が載らない）"""
    tail = "_dry" if dry else ""
    r = random.Random(seed)
    for t in range(tiers):
        for i in range(nx - (t > 1)):
            for j in range(ny - (t > 2)):
                a = x + (i + 0.5 * (t > 1)) * 1.36 + r.uniform(-0.06, 0.06)
                b = y + (j + 0.5 * (t > 2)) * 0.92 + r.uniform(-0.05, 0.05)
                h = z + 0.5 * t
                mt = ("sack_hi" if r.random() < 0.5 else "sack") + tail
                q = (a + 0.03, a + 1.27, b + 0.03, b + 0.85)
                s = (a + 0.16, a + 1.14, b + 0.17, b + 0.71)
                k.frustum(mt, s, h, q, h + 0.2)
                k.frustum(mt, q, h + 0.2, s, h + 0.52)
                if t == tiers - 1 and not dry:
                    k.cap(*s, h + 0.5, 0.12, -0.05)


def cans(k, x, y, nx, ny, z=Z0, h=1.0, r=0.36):
    """上の開いた木箱に入った缶（読めるように大きくした缶）"""
    w, d = nx * 0.8 + 0.2, ny * 0.8 + 0.2
    F.crate(k, x, y, w, d, h, z)
    for i in range(nx):
        for j in range(ny):
            a, b = x - w / 2 + 0.5 + 0.8 * i, y - d / 2 + 0.5 + 0.8 * j
            k.drum("label", a, b, z + h - 0.05, z + h + 0.36, r, n=14)
            k.drum("tin_hi", a, b, z + h + 0.36, z + h + 0.48, r + 0.02, n=14)


def crates(k, spec, z=Z0):
    for x, y, w, d, h in spec:
        F.crate(k, x, y, w, d, h, z)


def heap(k, x, y, r, h, z=Z0, sy=1.0, seed=0):
    """穀物の山（裾の少し崩れた円すい）"""
    n, prof = 28, ((1.0, 0.0), (0.82, 0.16), (0.55, 0.5), (0.28, 0.82), (0.1, 0.97))
    pts = []
    for q, t in prof:
        for i in range(n):
            a = 2 * math.pi * i / n
            w = 1 + 0.07 * math.sin(3 * a + seed) + 0.04 * math.sin(7 * a + 2 * seed)
            pts.append((x + r * q * w * math.cos(a), y + r * sy * q * w * math.sin(a), z + h * t))
    fs = [(j * n + i, (j + 1) * n + i, (j + 1) * n + (i + 1) % n, j * n + (i + 1) % n) for j in range(len(prof) - 1) for i in range(n)]
    top = (len(prof) - 1) * n
    k._raw("grain", pts, fs + [tuple(top + i for i in reversed(range(n)))])


def wagon(k, P, m, x, y, axis="x", load="grain", mt="joinery_hi"):
    """4 輪の荷車（馬は外してある。荷台 4.4 × 2.1m）。load は grain・sack・crate"""
    def b(q, u0, u1, v0, v1, z0, z1):
        k.box(q, *((x + u0, x + u1, y + v0, y + v1) if axis == "x" else (x + v0, x + v1, y + u0, y + u1)), Z0 + z0, Z0 + z1)
    b("wood", -2.2, 2.2, -1.02, 1.02, 0.95, 1.12)
    for v in (-1.05, 0.93):
        b(mt, -2.2, 2.2, v, v + 0.12, 1.12, 1.85)
    for u in (-2.2, 2.08):
        b(mt, u, u + 0.12, -0.93, 0.93, 1.12, 1.85)
    for u in (-1.5, 0.0, 1.5):
        b("wood", u - 0.09, u + 0.09, 1.04, 1.12, 0.95, 1.95)
    b("wood", 2.2, 4.3, -0.09, 0.09, 0.62, 0.78)
    if load == "grain":
        b("grain", -2.05, 2.05, -0.92, 0.92, 1.12, 1.75)
        q = (x - 2.05, x + 2.05, y - 0.92, y + 0.92) if axis == "x" else (x - 0.92, x + 0.92, y - 2.05, y + 2.05)
        i = (x - 1.0, x + 1.0, y - 0.2, y + 0.2) if axis == "x" else (x - 0.2, x + 0.2, y - 1.0, y + 1.0)
        k.frustum("grain", q, Z0 + 1.75, i, Z0 + 2.45)
    elif load == "sack":
        sacks(k, x - (2.05 if axis == "x" else 0.7), y - (0.92 if axis == "x" else 1.9), *((3, 2) if axis == "x" else (1, 4)), 3, Z0 + 1.12, 3)
    else:
        for u in (-1.2, 0.5):
            F.crate(k, *((x + u, y) if axis == "x" else (x, y + u)), 1.5, 1.5, 1.3, Z0 + 1.12)
    for u, r in ((-1.4, 0.62), (1.45, 0.52)):
        for s in (-1, 1):
            B.wood_wheel(k, P, m, *((x + u, y + s * 1.2) if axis == "x" else (x + s * 1.2, y + u)), r, "y" if axis == "x" else "x")


# ---------- 敷地 ----------
def gatehouse(k, x0, x1, y0, y1, h=3.6):
    """門の脇の小さな守衛所（寄棟）"""
    walls(k, x0, x1, y0, y1, h)
    B.hip(k, x0, x1, y0, y1, Z0 + h, 2.0, "slate", o=0.5)
    F.plank_door(k, "+y", y1 + 0.12, x0 + 1.6, Z0 + 0.1, 1.4, 2.2, "joinery", "stone", "glass_hi")
    arch(k, "+y", y1, x1 - 2.2, Z0 + 1.2, 1.7, 1.2, ny=2)
    arch(k, "+x", x1, (y0 + y1) / 2, Z0 + 1.2, 1.8, 1.2, ny=2)


def ground(k, lawns=()):
    k.box("yard", 0, S, 0, S, 0, Z0)
    for i, (x, y, rx, ry) in enumerate(lawns):
        O.patch(k, "grass", x, y, rx, ry, i + 3, z=0.010 + 0.003 * i, S=S)


def fence(k, axis, a0, a1, p, h=1.45):
    """敷地の低い煉瓦の塀と控え柱"""
    def b(mt, u0, u1, d, z0, z1):
        k.box(mt, *((u0, u1, p - d, p + d) if axis == "x" else (p - d, p + d, u0, u1)), z0, z1)
    b("brick", a0, a1, 0.2, Z0, Z0 + h)
    b("stone", a0, a1, 0.3, Z0 + h, Z0 + h + 0.2)

    def snow(u0, u1, d, z):
        k.cap(*((u0, u1, p - d, p + d) if axis == "x" else (p - d, p + d, u0, u1)), z)
    snow(a0, a1, 0.3, Z0 + h + 0.2)
    n = max(1, round((a1 - a0) / 6.6))
    for i in range(n + 1):
        c = a0 + 0.35 + (a1 - a0 - 0.7) * i / n
        b("brick", c - 0.34, c + 0.34, 0.34, Z0, Z0 + h + 0.35)
        b("stone", c - 0.44, c + 0.44, 0.44, Z0 + h + 0.35, Z0 + h + 0.58)
        snow(c - 0.44, c + 0.44, 0.44, Z0 + h + 0.58)


def gate(k, axis, a, p):
    B.pier(k, *((a, p) if axis == "x" else (p, a)), h=3.0, w=1.1)


def trees(k, P, m, pts):
    for i, (x, y, h, r) in enumerate(pts):
        F.tree(k, P, m, x, y, h, r, 60 + i)
