"""古い形（1939 年まで）の家具店の見本（#1330）の 2 案が共有する部品: 材質・段のある屋根・布の庇・家具の箱馬車・街灯・歩道。MIT License。

本番の部品（steel_chain の parts_steel.py、wood_chain の parts_furniture.py・furniture_store.py）を読むだけで、変えない。
座標は「ゲームの座標」（x = 画面の右下、y = 画面の左下、z = 上。m）。敷地の北の角が (0, 0)、地面の上面は Z0。
材質は手続きだけ（写真・質感の画像は使わない）。文字・商標は入れず、看板は家具の形の印だけ。
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
for q in ("steel_chain", "wood_chain"):
    sys.path.insert(0, os.path.join(ROOT, "objects", "industry", q, "blender"))
import furniture_store as N  # noqa: E402  今の家具店（陳列窓 display と、窓の中の部屋 room を使う）
import parts_steel as T  # noqa: E402
from parts_steel import F, O, Z0, bmat, site  # noqa: E402,F401
from common import glow_point, light_mat  # noqa: E402

S = 52.8
Kit = T.Kit


# ---------- 材質 ----------
def shingle(m, P, course, var=0.13, moss=0.35):
    """段ぶきの屋根（スレート・木の板）: 1 枚ごとの色の違いと苔・煤。段は形で作る（courses・hip）ので、線は描かない"""
    w = T.Wear(m, P)
    u = w.op("ADD", w.x, w.y)
    w.mul(w.ramp(w.cell(u, w.z, 0.75, course, 3.0, 0.5), 0.0, 1.0, 1 - var, 1 + var))
    w.mul(w.ramp(w.noise(0.30, 0.30, detail=4, seed=5.0), 0.38, 0.66, 1.08, 0.84))
    w.blend((0.120, 0.125, 0.075), w.ramp(w.noise(0.20, 0.20, detail=5, seed=15.0), 0.56, 0.72, 0.0, moss))
    w.done()
    return m


def boards_wall(m, P, h=0.62, var=0.09):
    """横張りの板の壁: 1 枚ごとの色・板の下の影の線・雨の筋"""
    w = T.Wear(m, P)
    u = w.op("ADD", w.x, w.y)
    w.mul(w.ramp(w.cell(w.z, u, h, 5.2, 3.0, 0.37), 0.0, 1.0, 1 - var, 1 + var))
    w.mul(w.ramp(w.op("MODULO", w.z, h), 0.0, 0.17, 0.60, 1.0))
    w.mul(w.ramp(w.noise(0.8, 0.10, u, w.z, 3, 5.0), 0.46, 0.70, 1.04, 0.86))
    w.done()
    return m


def mats(P, prefix):
    m = T.steel_mats(P)

    def add(key, color, **kw):
        m[key] = bmat(prefix + key, color, P, **kw)
    m["pane"] = F.pane_mat()
    add("stone", (0.600, 0.545, 0.430), rough=0.85, spec=0.18, noise=(1.8, 0.05), noise2=(0.4, 0.05, 0.35, 0.65), streak=(1.2, 0.10, True))
    add("render", (0.720, 0.650, 0.490), rough=0.88, spec=0.15, noise=(1.4, 0.04), noise2=(0.4, 0.04, 0.35, 0.65), streak=(1.2, 0.09, True))
    add("joinery", (0.042, 0.128, 0.098), rough=0.45, spec=0.4, noise=(1.0, 0.05))
    add("joinery_hi", (0.080, 0.200, 0.155), rough=0.45, spec=0.4, noise=(1.0, 0.05))
    add("frame", (0.700, 0.650, 0.530), rough=0.6, spec=0.3, noise=(1.5, 0.03))
    add("iron", (0.040, 0.046, 0.046), rough=0.5, spec=0.4)
    add("lampglass", (0.55, 0.52, 0.42), rough=0.3, spec=0.4)
    add("aw_a", (0.050, 0.200, 0.150), rough=0.85, spec=0.12)
    add("aw_b", (0.740, 0.680, 0.540), rough=0.85, spec=0.12)
    add("van", (0.055, 0.150, 0.125), rough=0.45, spec=0.4, noise=(1.0, 0.04))
    add("van_hi", (0.560, 0.390, 0.130), rough=0.5, spec=0.35)
    add("bloom", (0.560, 0.100, 0.075), rough=0.9, spec=0.1, noise=(5.0, 0.3))
    add("slate_dk", (0.075, 0.084, 0.098), rough=0.7, spec=0.2)
    add("interior", (0.105, 0.070, 0.045), rough=0.9, spec=0.1)
    for i, c in enumerate(((0.80, 0.68, 0.44), (0.50, 0.62, 0.50), (0.80, 0.56, 0.38), (0.52, 0.58, 0.62), (0.84, 0.77, 0.64))):
        add(f"paper{i}", c, rough=0.9, spec=0.1)
        F.lit_paper(m[f"paper{i}"], 0.55)
    m["flag"] = F.ground(prefix + "flag", (0.400, 0.368, 0.315), P, panel=(1.65, 1.65), var=0.06, joint=0.76)
    T.worn_paving(m["flag"], P, (1.65, 1.65), var=0.09, crack=0.0, oil=0.15, mottle=0.06)
    return m


# ---------- 屋根 ----------
def courses(k, axis, a0, a1, bE, zE, bR, zR, mt, step=0.62, snow=True):
    """段ぶきの斜面 1 枚。軒 (bE, zE) から棟 (bR, zR) へ、下の端が厚い板を重ねる（段の影は形で出る）。axis = 棟の向き"""
    L = math.hypot(bR - bE, zR - zE)
    ub, uz = (bR - bE) / L, (zR - zE) / L
    nb, nz = (-uz, ub) if ub > 0 else (uz, -ub)
    n = max(3, round(L / step))
    white = snow and "snow" in k.m
    for i in range(n):
        t0, t1 = L * i / n, min(L, L * (i + 1) / n + 0.08)
        for name, lo0, hi0, lo1, hi1, e in ((mt, 0.0, 0.20, 0.0, 0.08, 0.0),) + ((("snow", 0.17, 0.34, 0.05, 0.24, 0.06),) if white else ()):
            c = [(bE + ub * t + nb * d, zE + uz * t + nz * d) for t, d in ((t0 + (e if i == 0 else 0), lo0), (t0 + (e if i == 0 else 0), hi0), (t1, hi1), (t1, lo1))]
            pts = [((a, b, z) if axis == "x" else (b, a, z)) for a in (a0 + e, a1 - e) for b, z in c]
            k.convex(name, pts, F.QUADS)


def gable_roof(k, axis, a0, a1, b0, b1, ze, zr, mt, over=0.8, end=0.6, step=0.62, trim="frame", ridge="tile_ridge"):
    """切妻の段ぶきの屋根: 斜面 2 枚・妻の破風の板・軒の鼻隠し・棟"""
    bm = (b0 + b1) / 2
    sl = (zr - ze) / (bm - b0)
    A0, A1 = a0 - end, a1 + end
    for bE in (b0 - over, b1 + over):
        z = ze - sl * over
        courses(k, axis, A0, A1, bE, z, bm, zr, mt, step)
        s = 1 if bE > bm else -1
        for a in (A0 + 0.02, A1 - 0.02):                               # 破風
            p = [((aa, b, zz) if axis == "x" else (b, aa, zz)) for aa in (a - 0.09, a + 0.09) for b, zz in ((bE, z - 0.42), (bE, z + 0.12), (bm, zr + 0.12), (bm, zr - 0.42))]
            k.convex(trim, p, F.QUADS)
        q = (A0 + 0.1, A1 - 0.1)
        w = sorted((bE + s * 0.02, bE - s * 0.14))
        k.box(trim, *(q + tuple(w) if axis == "x" else tuple(w) + q), z - 0.34, z + 0.10)
    q, w = (A0 - 0.02, A1 + 0.02), (bm - 0.24, bm + 0.24)
    if "snow" in k.m:
        k.box("snow", *(q + w if axis == "x" else w + q), zr + 0.10, zr + 0.42)
    else:
        k.box(ridge, *(q + w if axis == "x" else w + q), zr + 0.02, zr + 0.34)


def hip(k, x0, x1, y0, y1, z, rise, mt, o=0.7, step=0.72, ridge="tile_ridge"):
    """寄棟の段ぶきの屋根（棟は x の向き）。少しずつ小さい台を重ねて段を出す"""
    x0, x1, y0, y1 = x0 - o, x1 + o, y0 - o, y1 + o
    half = (y1 - y0) / 2
    n = round(half / step)
    for i in range(n):
        a, b = half * i / n, half * (i + 1) / n
        za, zb = z + rise * i / n, z + rise * (i + 1) / n
        e = 0.0 if i == 0 else 0.09
        yb = min(b, half - 0.03)
        q = (x0 + a - e, x1 - a + e, y0 + a - e, y1 - a + e)
        top = (x0 + b, x1 - b, y0 + yb, y1 - yb)
        k.box("slate_dk", *q, za - 0.05, za + 0.10)                            # 段の下の端（暗い小口）
        k.frustum(mt, (q[0] - 0.02, q[1] + 0.02, q[2] - 0.02, q[3] + 0.02), za + 0.10, top, zb + 0.02)
        if "snow" in k.m:
            r = 0.05 if i == 0 else -0.03
            k.frustum("snow", (q[0] + r, q[1] - r, q[2] + r, q[3] - r), za + 0.16, top, zb + 0.22)
    ym = (y0 + y1) / 2
    if "snow" in k.m:
        k.box("snow", x0 + half - 0.2, x1 - half + 0.2, ym - 0.26, ym + 0.26, z + rise + 0.1, z + rise + 0.45)
        return
    k.box(ridge, x0 + half - 0.2, x1 - half + 0.2, ym - 0.22, ym + 0.22, z + rise + 0.02, z + rise + 0.36)
    for xa, xb in ((x0, x0 + half), (x1, x1 - half)):                    # 隅棟
        for ya in (y0, y1):
            k.bar(ridge, (xa, ya, z + 0.16), (xb, ym, z + rise + 0.18), 0.36, 0.22)


def stack(k, x0, x1, y0, y1, z0, z1, pots=2):
    """煉瓦の煙突（笠石と素焼きの口）"""
    k.box("brick", x0, x1, y0, y1, z0, z1)
    k.box("stone", x0 - 0.14, x1 + 0.14, y0 - 0.14, y1 + 0.14, z1, z1 + 0.28)
    k.cap(x0 - 0.14, x1 + 0.14, y0 - 0.14, y1 + 0.14, z1 + 0.28, 0.12)
    for i in range(pots):
        k.rod("tile_ridge", x0 + (x1 - x0) * (i + 0.5) / pots, (y0 + y1) / 2, z1 + 0.26, z1 + 0.95, 0.24, 0.19, 10)


# ---------- 店先 ----------
def awning(k, side, p, a0, a1, z, out=1.35, drop=0.62, a="aw_a", b="aw_b", stripe=0.95, val=0.30):
    """縞の布の庇。side は "+y" か "+x" """
    n = max(3, round((a1 - a0) / stripe))
    n += 1 - n % 2

    def at(q, d, z):
        return (q, p + d, z) if side == "+y" else (p + d, q, z)
    for i in range(n):
        q0, q1 = a0 + (a1 - a0) * i / n, a0 + (a1 - a0) * (i + 1) / n
        mt = a if i % 2 == 0 else b
        k.convex(mt, [at(q, d, h) for q in (q0, q1) for d, h in ((0.0, z - 0.12), (0.0, z), (out, z - drop), (out, z - drop - 0.10))], F.QUADS)
        k.wall(mt, side, p, q0, q1, out - 0.05, out + 0.04, z - drop - val - (0.08 if i % 2 == 0 else 0.0), z - drop - 0.01)


def tall_window(k, side, p, a, z, w, h, light=None, curtain=True):
    """石のまぐさと窓台の付いた、縦長の上げ下げ窓"""
    F.window(k, side, p, a, z, w, h, 2, 2, frame="frame", sill="stone", lintel="stone")
    if light:
        T.light_window(k, side, p, a, z, w, h, 2, light, frame="frame", nx=2)
    elif curtain:
        for s in (-1, 1):
            lo, hi = sorted((a + s * (w / 2 - 0.02), a + s * (w / 2 - 0.36)))
            k.wall("linen", side, p, lo, hi, 0.0, 0.03, z + 0.12, z + h)
    k.cap(*((a - w / 2 - 0.2, a + w / 2 + 0.2, p + 0.02, p + 0.18) if side == "+y" else (p + 0.02, p + 0.18, a - w / 2 - 0.2, a + w / 2 + 0.2)), z - 0.12, 0.09, 0.0)


def facade_shop(k, x0, y1, U, bays, z0, z1, dep, rooms, papers, wall_lo, wall, skip=(), panes=3, light="warm_dim", m0=0.55):
    """+y の面の陳列窓の列（今の家具店と同じ、奥行きのある窓に家具を並べた作り）。窓の間の壁も作る"""
    for u in range(bays):
        if u in skip:
            continue
        a, b = x0 + U * u + m0, x0 + U * (u + 1) - m0
        N.display(k, y1, a, b, z0, z1, f"paper{papers[u]}", dep, panes, frame="joinery_hi", rug="linen" if u % 2 else None, light=light)
        N.room(k, rooms[u], (a + b) / 2, y1 - 0.85, z0 + 0.1, b - a)
    for u in range(bays + 1):
        a = x0 + U * u
        k.box(wall_lo, max(x0, a - m0 + 0.02), min(x0 + U * bays, a + m0 - 0.02), y1 - dep, y1, z0 - 0.2, z1 + 0.2)
    k.box(wall_lo, x0, x0 + U * bays, y1 - dep, y1, Z0, z0 - 0.2)
    k.box(wall, x0, x0 + U * bays, y1 - dep, y1, z1 + 0.2, z1 + 0.5)


# ---------- 外の物 ----------
def street_lamp(k, x, y, h=4.0):
    """古い街灯（鉄の柱と、丸いガラスの頭。形の大きさは本社の街灯に合わせた）。足元の歩道に淡い光"""
    if "lamphead" not in k.m:
        k.m["lamphead"] = light_mat(k.m["lampglass"], "lamp_head")
    glow_point(x, y, Z0, k.P, paved=("flag",))
    k.rod("iron", x, y, Z0 - 0.02, Z0 + 0.55, 0.27, 0.19, 8)
    k.rod("iron", x, y, Z0 + 0.5, Z0 + h, 0.105, n=8)
    k.rod("lamphead", x, y, Z0 + h, Z0 + h + 0.74, 0.31, 0.37, 12)
    k.rod("iron", x, y, Z0 + h + 0.74, Z0 + h + 0.98, 0.38, 0.10, 12)


def street_tree(k, P, m, x, y, h, r, seed):
    k.box("iron", x - 0.85, x + 0.85, y - 0.85, y + 0.85, 0.05, Z0 + 0.04)
    k.box("soil", x - 0.68, x + 0.68, y - 0.68, y + 0.68, 0.05, Z0 + 0.07)
    F.tree(k, P, m, x, y, h, r, seed)


def bench(k, x, y, w=2.2):
    k.box("wood_hi", x - w / 2, x + w / 2, y - 0.3, y + 0.3, Z0 + 0.42, Z0 + 0.56)
    k.box("wood_hi", x - w / 2, x + w / 2, y - 0.40, y - 0.28, Z0 + 0.72, Z0 + 1.05)
    for s in (-1, 1):
        c = x + s * w * 0.36
        k.box("iron", c - 0.07, c + 0.07, y - 0.38, y + 0.26, Z0 - 0.02, Z0 + 0.43)
        k.box("iron", c - 0.06, c + 0.06, y - 0.36, y - 0.29, Z0 + 0.4, Z0 + 0.95)
    k.cap(x - w / 2, x + w / 2, y - 0.27, y + 0.3, Z0 + 0.56, 0.12, 0.02)


def tub(k, P, m, x, y, seed, r=0.55):
    """木の桶の植木"""
    k.rod("wood", x, y, Z0 - 0.02, Z0 + 0.72, r * 0.82, r, 14)
    k.rod("iron", x, y, Z0 + 0.36, Z0 + 0.46, r * 0.93, r * 0.95, 14)
    F.foliage(P, m[f"leaf{seed % 2}"], x, y, Z0 + 1.15, r * 1.25, seed)


def wood_wheel(k, P, m, x, y, r, axis, w=0.16):
    """木の車輪（輻は太い 3 本の棒で見せる）"""
    F.wheel(P, m, x, y, r, w, axis, "iron", "post")
    s = 1.0
    d = w / 2 + 0.03
    for i in range(3):
        a = math.pi * i / 3 + 0.3
        c, q = r * 0.84 * math.cos(a), r * 0.84 * math.sin(a)
        for e in (-1, 1):
            if axis == "x":
                k.bar("van_hi", (x + e * d * s, y - c, Z0 + r - q), (x + e * d * s, y + c, Z0 + r + q), 0.07, 0.11)
            else:
                k.bar("van_hi", (x - c, y + e * d * s, Z0 + r - q), (x + c, y + e * d * s, Z0 + r + q), 0.07, 0.11)


def furniture_wagon(k, P, m, x, y, d=(0, 1), icon="chair", open_rear=False):
    """家具を運ぶ箱馬車（馬は外してある。箱 4.7 × 2.2 × 2.5m、低い床、丸みのある屋根、前に御者の台と、地面に下ろした梶棒）。前は d の向き"""
    def b(mt, u0, u1, v0, v1, z0, z1):
        if d[0] == 0:
            ys = sorted((y + d[1] * v0, y + d[1] * v1))
            k.box(mt, x + u0, x + u1, *ys, Z0 + z0, Z0 + z1)
        else:
            xs = sorted((x + d[0] * v0, x + d[0] * v1))
            k.box(mt, *xs, y + u0, y + u1, Z0 + z0, Z0 + z1)

    def at(u, v):
        return (x + u, y + d[1] * v) if d[0] == 0 else (x + d[0] * v, y + u)
    b("iron", -0.75, 0.75, -2.3, 2.96, 0.50, 0.72)
    b("van", -1.08, 1.08, -2.5, 2.2, 0.70, 3.05)
    for z0, z1 in ((0.78, 0.94), (2.86, 3.0)):
        b("van_hi", -1.12, 1.12, -2.54, 2.24, z0, z1)
    b("aw_b", -1.20, 1.20, -2.64, 2.75, 3.05, 3.19)                         # 屋根（前へ延びて御者の台の上まで）
    b("aw_b", -0.78, 0.78, -2.5, 2.6, 3.19, 3.33)
    b("wood", -0.95, 0.95, 2.2, 2.95, 1.25, 1.42)                            # 御者の台
    b("van", -0.95, 0.95, 2.85, 2.98, 0.75, 1.25)
    (sx0, sx1), (sy0, sy1) = (sorted((at(-1.2, 0)[0], at(1.2, 0)[0])), sorted((at(0, -2.64)[1], at(0, 2.75)[1]))) if d[0] == 0 else (sorted((at(0, -2.64)[0], at(0, 2.75)[0])), (y - 1.2, y + 1.2))
    k.cap(sx0, sx1, sy0, sy1, Z0 + 3.20, 0.28, 0.02)
    side, p, a = ("+x", x + 1.08, y - d[1] * 0.15) if d[0] == 0 else ("+y", y + 1.08, x - d[0] * 0.15)
    k.wall("aw_b", side, p, a - 1.75, a + 1.75, 0.0, 0.05, Z0 + 1.12, Z0 + 2.72)
    F.icon(k, "van", icon, side, p + 0.05, a, Z0 + 1.24, 1.5 if icon == "chair" else 2.6, 1.36, 0.0, 0.05)
    for s in (-1, 1):                                                          # 梶棒
        q0, q1 = at(s * 0.45, 2.9), at(s * 0.40, 5.3)
        k.bar("wood", (*q0, Z0 + 0.62), (*q1, Z0 + 0.10), 0.12)
    ax = "x" if d[0] == 0 else "y"
    for v, r in ((-1.55, 0.62), (1.75, 0.50)):
        for s in (-1, 1):
            wood_wheel(k, P, m, *at(s * 1.14, v), r, ax)


def seat_snow(k, x, y, z, s, w=0.54):
    """外に出した椅子（w = 0.54）・ソファ（w = 1.6 ほど）の座の雪（前が +y）"""
    k.cap(x - w / 2 * s, x + w / 2 * s, y - 0.13 * s, y + 0.27 * s, z + 0.53 * s, 0.09, 0.01)


def dining_set(k, x, y, z=Z0, s=1.3, snow=True):
    """店先に出した食卓と椅子 2 つ"""
    F.table(k, x, y, z, 0, s, "wood", "wood_hi", 1.7)
    F.chair(k, x - 1.75, y + 0.05, z, 1, s * 1.1, "wood", "fabric2")
    F.chair(k, x + 1.75, y + 0.05, z, 3, s * 1.1, "wood", "fabric2")
    if snow:
        k.cap(x - 0.85 * s, x + 0.85 * s, y - 0.47 * s, y + 0.47 * s, z + 0.77 * s, 0.10, 0.02)


def rocking_chair(k, x, y, z, s=1.4, wood="wood_hi", seat="fabric"):
    """揺り椅子（前が +y）"""
    F.chair(k, x, y, z + 0.10, 0, s, wood, seat)
    for u in (-0.2, 0.2):
        k.bar(wood, (x + u * s, y - 0.55 * s, z + 0.12), (x + u * s, y + 0.45 * s, z + 0.07), 0.12)


def low_wall(k, x0, x1, y0, y1, h=1.4, mt="brick"):
    k.box(mt, x0, x1, y0, y1, Z0 - 0.05, Z0 + h)
    k.box("stone", x0 - 0.1, x1 + 0.1, y0 - 0.1, y1 + 0.1, Z0 + h, Z0 + h + 0.2)
    k.cap(x0 - 0.1, x1 + 0.1, y0 - 0.1, y1 + 0.1, Z0 + h + 0.2, 0.11, 0.0)


def pier(k, x, y, h=2.7, w=0.95, mt="brick"):
    k.box(mt, x - w / 2, x + w / 2, y - w / 2, y + w / 2, Z0 - 0.05, Z0 + h)
    k.box("stone", x - w / 2 - 0.13, x + w / 2 + 0.13, y - w / 2 - 0.13, y + w / 2 + 0.13, Z0 + h, Z0 + h + 0.26)
    k.frustum("stone", (x - w / 2, x + w / 2, y - w / 2, y + w / 2), Z0 + h + 0.25, (x - 0.12, x + 0.12, y - 0.12, y + 0.12), Z0 + h + 0.62)
    k.cap(x - w / 2 - 0.1, x + w / 2 + 0.1, y - w / 2 - 0.1, y + w / 2 + 0.1, Z0 + h + 0.36, 0.2)


def barn_door(k, side, p, a, z, w, h, leaf="joinery", frame="stone", ajar=0.0):
    """両開きの板戸。ajar > 0 なら右の戸を横へ開けて、暗い中を見せる"""
    k.wall(frame, side, p, a - w / 2 - 0.22, a + w / 2 + 0.22, -0.05, 0.08, z, z + h + 0.24)
    if ajar:
        k.wall("interior", side, p, a - w / 2, a + w / 2, 0.0, 0.10, z + 0.02, z + h)
    for s in (-1, 1):
        if ajar and s > 0:
            continue
        lo, hi = sorted((a + s * 0.03, a + s * w / 2))
        k.wall(leaf, side, p, lo, hi, 0.0, 0.15, z + 0.03, z + h)
        for q in (0.10, 0.52, 0.90):
            k.wall("joinery_hi", side, p, lo + 0.08, hi - 0.08, 0.0, 0.20, z + h * q - 0.08, z + h * q + 0.08)
