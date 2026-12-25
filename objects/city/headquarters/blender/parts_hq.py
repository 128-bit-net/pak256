"""本社 3 段（#920。#906 の案 B）の Blender モデルが共有する部品: 会社の色の面・窓・屋根・雪・時計台・旗・庭・裏の設備・材質。MIT License。

headquarters.py が読む（bpy が要る）。座標は「ゲームの座標」（x = 東 = 画面の右下、y = 南 = 画面の左下、z = 上。m）で、
敷地の北の角が (0, 0)、正面が +y（配置 0 = 南向き）。ほかの向きは、できあがった敷地を place() で回して作る。地面の上面は Z0。
箱をまとめる Kit・窓・木・車・舗装・雪の混ぜ方は、家具店・家具工場の部品（parts_furniture）を変えずに読む。
"""
import math
import os
import sys

from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "objects", "industry", "wood_chain", "blender"))
import parts_furniture as F  # noqa: E402
from common import G, PLAYER_UNDER, glow_point, light_mat, mat, player_mat  # noqa: E402
from parts_furniture import QUADS, Z0, Batch, Kit as _Kit, bmat, car, ground, hedge, tree, window  # noqa: E402,F401
from parts_town_c import clock  # noqa: E402

# 会社の色の段。画面の左下を向く面（日なた）・右下を向く面（日陰。日なたの約 0.78 の明るさ）・上の面・見えない面
STEP_LEFT, STEP_RIGHT, STEP_TOP, STEP_BACK = 4, 2, 5, 1
SIDES = ("+y", "+x", "-y", "-x")


def place(P, c, layout):
    """敷地（中心 (c, c)）を配置 layout の向きに回して、中心をカメラの原点に置く。正面は 0 = 南（+y）・1 = 東（+x）・2 = 北・3 = 西"""
    t = math.pi / 2 * layout
    P.rotation_euler = (0, 0, t)
    x, y, _ = G(-c, -c, 0)
    P.location = (round(math.cos(t)) * x - round(math.sin(t)) * y, round(math.sin(t)) * x + round(math.cos(t)) * y, 0)


def turned(x, y, layout):
    """敷地の向き (x, y) を、配置 layout に回した後のゲームの座標の向き"""
    return ((x, y), (y, -x), (-x, -y), (-y, x))[layout]


class Kit(_Kit):
    """会社の色の面を足した Kit。材質 "c1"（色1）・"c2"（色2）を渡すと、回した後の面の向きごとに、段の違う材質に分ける。
    "c1-1" のように書くと、全部の段を 1 つ下げる。"""

    def __init__(self, P, m, name, layout, phase=0):
        super().__init__(P, m, name)
        self.layout = layout
        self.phase = phase                                # 旗のコマの番号（None は旗の布を作らない）
        self.snowy = "snow" in m

    def convex(self, mt, pts, faces):
        if mt[:2] not in ("c1", "c2"):
            super().convex(mt, pts, faces)
            return
        off = int(mt[2:] or 0)
        q = [Vector(G(*p)) for p in pts]
        c = sum(q, Vector()) / len(q)
        for f in faces:
            n = (q[f[1]] - q[f[0]]).cross(q[f[2]] - q[f[1]])
            fc = sum((q[i] for i in f), Vector()) / len(f)
            if n.dot(fc - c) < 0:
                f, n = tuple(reversed(f)), -n
            n.normalize()
            x, y = turned(n.x, -n.y, self.layout)
            step = STEP_TOP if n.z > 0.6 else STEP_BACK if n.z < -0.6 or max(x, y) < 0.05 else STEP_LEFT if y >= x else STEP_RIGHT
            b = self.b.setdefault(company(self.m, mt[:2], max(0, min(7, step + off))), Batch())
            base = len(b.v)
            b.v += [tuple(q[i]) for i in f]
            b.f.append(tuple(range(base, base + len(f))))

    def flush(self):
        """まとめた物を作り、その並びを返す"""
        out = [F.mesh_obj(f"{self.name}_{mt}", b.v, b.f, self.m[mt], self.P) for mt, b in self.b.items()]
        self.b = {}
        return out


def company(m, c, step):
    """会社の色の材質（下の色は灰）を m に作って、その名前を返す"""
    key = f"{c}_{step}"
    if key not in m:
        m[key] = player_mat(mat("hq_" + key, PLAYER_UNDER, rough=0.5, spec=0.4), step, sub=c == "c2")
    return key


# ---------- 材質 ----------
def materials(P, winter):
    m = F.common_mats(P)

    def add(key, color, **kw):
        m[key] = bmat("hq_" + key, color, P, **kw)
    add("ochre", (0.445, 0.300, 0.155), rough=0.92, spec=0.12, noise=(2.2, 0.07), noise2=(0.5, 0.05, 0.35, 0.65), bump=(70, 0.25), streak=(1.4, 0.08, True), grime=(0.18, 0.3, 1.8))
    add("wstone", (0.66, 0.63, 0.55), rough=0.8, spec=0.2, noise=(2.5, 0.05), streak=(0.9, 0.10, True))
    add("stone", (0.56, 0.53, 0.46), rough=0.8, spec=0.2, noise=(2.5, 0.05), streak=(0.9, 0.10, True))
    add("stone_d", (0.30, 0.285, 0.26), rough=0.85, spec=0.2, noise=(3, 0.07), bump=(60, 0.2))
    add("slate", (0.088, 0.094, 0.104), rough=0.62, spec=0.32, noise=(1.6, 0.12), noise2=(0.5, 0.08, 0.35, 0.65))
    add("slate_d", (0.040, 0.043, 0.050), rough=0.8, spec=0.15)
    add("flash", (0.040, 0.043, 0.050), rough=0.8, spec=0.15)        # 屋根の縁の上の面（冬に雪を混ぜるので、瓦の段の影と名前を分ける）
    add("deck", (0.165, 0.160, 0.148), rough=0.88, spec=0.15, noise=(0.8, 0.09), noise2=(0.35, 0.12, 0.44, 0.56), bump=(40, 0.15))
    add("unit", (0.44, 0.44, 0.42), rough=0.65, spec=0.25, noise=(2, 0.05))
    add("unit_d", (0.10, 0.105, 0.11), rough=0.7, spec=0.2)
    add("white", (0.78, 0.77, 0.73), rough=0.6, spec=0.3)
    add("lawn", (0.090, 0.160, 0.042), rough=0.95, spec=0.08, noise=(2.6, 0.12), noise2=(0.25, 0.09, 0.4, 0.6), bump=(18, 0.4))
    add("line", (0.62, 0.61, 0.57), rough=0.8, spec=0.2)
    add("flower", (0.60, 0.115, 0.115), rough=0.9, spec=0.1, noise=(5, 0.25), bump=(7, 0.6))
    add("flower2", (0.72, 0.62, 0.42), rough=0.9, spec=0.1, noise=(5, 0.20), bump=(7, 0.6))
    add("iron", (0.035, 0.038, 0.042), rough=0.45, spec=0.45, noise=(3, 0.10))
    add("pipe", (0.215, 0.205, 0.180), rough=0.6, spec=0.3)
    add("brass", (0.46, 0.33, 0.13), rough=0.4, spec=0.5)
    add("pole", (0.60, 0.61, 0.61), rough=0.4, spec=0.45)
    add("asphalt", (0.092, 0.094, 0.098), rough=0.95, spec=0.1, noise=(3.0, 0.08), noise2=(0.18, 0.09, 0.35, 0.65))
    add("dial", (0.80, 0.78, 0.70), rough=0.5, spec=0.3)
    add("wheel", (0.30, 0.050, 0.038), rough=0.5, spec=0.35)         # 蒸気機関車の動輪と同じ赤
    add("bin", (0.060, 0.115, 0.080), rough=0.55, spec=0.3)
    m["blind"] = mat("hq_blind", (0.46, 0.46, 0.43), rough=0.8)
    m["paving"] = ground("hq_paving", (0.375, 0.345, 0.295), P, panel=(1.65, 1.65), var=0.06, joint=0.80)
    m["walk"] = ground("hq_walk", (0.50, 0.455, 0.375), P, panel=(0.825, 0.825), var=0.05, joint=0.86)
    add("stone_s", (0.56, 0.53, 0.46), rough=0.8, spec=0.2, noise=(2.5, 0.05))   # 入口の段（冬も雪を払ってある）
    add("wood_d", (0.250, 0.115, 0.048), rough=0.6, spec=0.3, noise=(2.2, 0.08))  # 入口の戸
    add("tyre_s", (0.32, 0.33, 0.335), rough=0.5, spec=0.4)                       # 動輪の磨いたタイヤ
    m["path"], m["porch"] = m["walk"], m["paving"]
    if winter:
        F.winter(P, m, ("paving", "walk", "lawn", "asphalt"),
                 (("wstone", 0.92), ("stone", 0.92), ("stone_d", 0.92), ("flash", 0.95), ("unit", 0.92), ("pole", 0.7), ("wheel", 0.85), ("brass", 0.6), ("bin", 0.95),
                  ("wood", 0.9), ("iron", 0.8), ("white", 0.9), *((f"car{i}", 0.96) for i in range(6)), ("carglass", 0.55)))
    return m


# ---------- 壁・窓 ----------
def spread(a0, a1, n):
    return [a0 + (a1 - a0) * (i + 0.5) / n for i in range(n)]


def grow(r, d):
    return (r[0] - d, r[1] + d, r[2] - d, r[3] + d)


def lerp_rect(a, b, t):
    return tuple(a[i] + (b[i] - a[i]) * t for i in range(4))


def face(r, side):
    """矩形 r = (x0, x1, y0, y1) の面 side の位置と、面に沿った範囲"""
    return {"+y": (r[3], r[0], r[1]), "-y": (r[2], r[0], r[1]), "+x": (r[1], r[2], r[3]), "-x": (r[0], r[2], r[3])}[side]


def band(k, mt, r, z0, z1, d):
    """建物の周りを巻く帯（1 つの箱。壁から d m 出る）"""
    k.box(mt, *grow(r, d), z0, z1)


def curtained(k, side, p, a, z, w, h, seed):
    """窓のガラスの前のブラインド（種で選ぶ。約 3 割の窓）。付けたら True"""
    r = (seed * 7919 + 13) % 10
    if r < 3:
        k.wall("blind", side, p, a - w / 2, a + w / 2, 0.0, 0.03, z + h * (0.62 - 0.1 * r), z + h)
    return r < 3


# 夜に点く窓（docs/player-color.md の「夜と灯りの色」）。ガラスのすぐ前に、同じ材質の薄い板を灯りの材質で重ねる（形と昼の見た目は変わらない）。
# 板はガラスの縁から約 1px 内側に収め、窓枠に灯りを掛けない（横 1m = 4.85px、縦 1m = 5.94px）
LIT_A, LIT_Z = 0.20, 0.17
LIT_D = (-0.01, 0.002)


def lit_glass(k, glass, name):
    """ガラスの材質 glass に灯り name（tools/lights.py）の印を付けた材質を k.m に作って、その名前を返す"""
    key = f"{glass}_{name}"
    if key not in k.m:
        k.m[key] = light_mat(k.m[glass], name)
    return key


def light_arch(k, side, p, a, z, w, h, name):
    """arch_window の窓を点ける"""
    zs = z + h - w / 2
    k.wall(lit_glass(k, "glass_lo", name), side, p, a - w / 2 + LIT_A, a + w / 2 - LIT_A, 0.09 + LIT_D[0], 0.09 + LIT_D[1], z + LIT_Z, zs)
    k.prism(lit_glass(k, "glass_hi", name), side, p, arch_pts(a, zs, w, w / 2, -LIT_A)[2:], 0.1 + LIT_D[0], 0.1 + LIT_D[1])


def light_square(k, side, p, a, z, w, h, name):
    """四角い窓（parts_furniture.window）を点ける。下 6 割は濃いガラス、上は明るいガラス"""
    for glass, z0, z1 in (("glass_lo", z + LIT_Z, z + h * 0.6), ("glass_hi", z + h * 0.6, z + h - LIT_Z)):
        k.wall(lit_glass(k, glass, name), side, p, a - w / 2 + LIT_A, a + w / 2 - LIT_A, 0.012 + LIT_D[0], 0.012 + LIT_D[1], z0, z1)


def arch_pts(a, z, w, h, g=0.0, n=10):
    """半円の頭を持つ窓の外形。h は頂までの高さ、g は外へ広げる量"""
    r = w / 2 + g
    zc = z + h - w / 2
    return [(a - r, z - g), (a + r, z - g)] + [(a + r * math.cos(math.pi * i / n), zc + r * math.sin(math.pi * i / n)) for i in range(n + 1)]


def arch_window(k, side, p, a, z, w, h, nx, ny, bar=0.1):
    """半円の頭の窓。外側から、白い石の迫り・枠・ガラス・桟（前ほど外へ出す）"""
    k.prism("wstone", side, p, arch_pts(a, z, w, h, 0.36), -0.1, 0.05)
    k.prism("sash_w", side, p, arch_pts(a, z, w, h, 0.13), -0.08, 0.075)
    k.prism("glass_lo", side, p, arch_pts(a, z, w, h), -0.06, 0.09)
    zs = z + h - w / 2
    k.prism("glass_hi", side, p, arch_pts(a, zs, w, w / 2)[2:], 0.0, 0.1)
    for i in range(1, nx):
        c = a - w / 2 + i * w / nx
        k.wall("sash_w", side, p, c - bar / 2, c + bar / 2, 0.0, 0.13, z, zs + math.sqrt(max(0.0, (w / 2) ** 2 - (c - a) ** 2)) - 0.02)
    for i in range(1, ny):
        c = z + i * (zs - z) / (ny - 1)
        k.wall("sash_w", side, p, a - w / 2, a + w / 2, 0.0, 0.12, c - bar / 2, c + bar / 2)
    k.wall("wstone", side, p, a - w / 2 - 0.3, a + w / 2 + 0.3, -0.02, 0.2, z - 0.32, z - 0.1)


def block(k, r, zf, floors, bays, seed, skip=(), lit=None):
    """煉瓦の棟。r = (x0, x1, y0, y1)、zf: 1 階の床の高さ、floors: 階ごとの高さ、bays = (y の面・x の面の窓の数)。4 つの面とも窓を並べる。
    skip: 窓を置かない所 (面, 下限, 上限, 階の数)。lit: 夜に点く窓 {(面, 階, 並びの番号): 灯りの名前}（番号は skip の窓も数える。0 から）。
    1 階の窓は全部点く（lit に無い窓は warm_dim。#1028）。
    壁の上端の高さを返す"""
    lit = dict(lit or {})
    x0, x1, y0, y1 = r
    zt = zf + sum(floors)
    k.box("stone_d", *grow(r, 0.18), 0, zf)
    k.box("ochre", *r, zf - 0.02, zt)
    for side in SIDES:
        p, a0, a1 = face(r, side)
        nb = bays[0] if side[1] == "y" else bays[1]
        z = zf
        for f, h in enumerate(floors):
            for i, a in enumerate(spread(a0 + 0.5, a1 - 0.5, nb)):
                if any(s == side and lo < a < hi and f < top for s, lo, hi, top in skip):
                    continue
                light = lit.pop((side, f, i), None) or ("warm_dim" if f == 0 else None)
                if f == 0:
                    arch_window(k, side, p, a, z + 0.75, 1.75, h - 1.45, 2, 3)
                    if light:
                        light_arch(k, side, p, a, z + 0.75, 1.75, h - 1.45, light)
                else:
                    window(k, side, p, a, z + 0.85, 1.40, h - 1.75, 2, 2, frame="sash_w", sill="wstone", lintel="wstone", fw=0.14, bar=0.10)
                    blind = curtained(k, side, p, a, z + 0.85, 1.40, h - 1.75, seed + i * 5 + f * 3 + SIDES.index(side) * 11)
                    if light and blind:      # 明るいブラインドに灯りを重ねると、昼の縮小で青緑に寄る（#962）
                        raise ValueError(f"ブラインドのある窓は点けない: {(side, f, i)}")
                    if light:
                        light_square(k, side, p, a, z + 0.85, 1.40, h - 1.75, light)
            z += h
    if lit:
        raise ValueError(f"点ける窓が無い: {sorted(lit)}")
    z = zf
    for h in floors[:-1]:                                # 白い石の帯: 階の境
        z += h
        band(k, "wstone", r, z - 0.05, z + 0.32, 0.15)
    band(k, "wstone", r, zt - 0.42, zt, 0.17)
    n = int((zt - zf - 0.45) / 0.9)
    for x in (x0, x1):                                   # 角の石（段違いに積む）
        for y in (y0, y1):
            for i in range(n):
                w = 0.75 if i % 2 else 0.48
                k.box("wstone", x - w * (x == x1) - 0.08 * (x == x0), x + w * (x == x0) + 0.08 * (x == x1),
                      y - w * (y == y1) - 0.08 * (y == y0), y + w * (y == y0) + 0.08 * (y == y1), zf + i * 0.9 + 0.02, zf + i * 0.9 + 0.72)
    return zt


# ---------- 屋根 ----------
def slates(k, lo, z0, hi, z1, n, lip=0.10):
    """四角い屋根（マンサード・塔）。下の矩形 lo から上の矩形 hi まで、n 段の瓦（段の下に暗い線）。
    冬は、段ごとの雪の塊（下端が厚い）をかぶせ、段の線を浅く残す"""
    for i in range(n):
        r0, r1 = grow(lerp_rect(lo, hi, i / n), lip), lerp_rect(lo, hi, (i + 1) / n)
        za, zb = z0 + (z1 - z0) * i / n, z0 + (z1 - z0) * (i + 1) / n
        k.box("slate_d", *r0, za - 0.02, za + 0.10)
        k.frustum("slate", grow(r0, 0.015), za + 0.10, r1, zb + (0.0 if i == n - 1 else 0.02))
        if k.snowy:
            k.frustum("snow", grow(r0, 0.13), za + (0.13 if i else 0.02), grow(r1, 0.05), zb + (0.05 if i == n - 1 else 0.10))


def eaves(k, r, z, h, trim="wstone"):
    """屋根の縁: 石の蛇腹の上に、会社の色の帯"""
    k.box(trim, *grow(r, -0.10), z - 0.55, z)
    k.box("c1", *r, z, z + h)
    k.box("flash", *grow(r, -0.006), z + h - 0.03, z + h + 0.025)     # 上の面を覆う（1px に満たない明るい段が、点々に見えるため）


def dormer(k, side, p, a, zs, z_top, slope):
    """屋根窓: 白い石の箱・窓・切妻の小屋根。p は軒の面。棟が屋根の上の面（z_top）より 0.5m 下に収まるように、低い屋根では高さを縮める。
    slope(z) は高さ z で斜面に届くまでの奥行き。後ろの端は斜面の中で止める（裏の向きで、屋根の上に三角が出ないように）"""
    f = min(1.0, (z_top - 0.50 - zs) / 2.95)
    h = 2.05 * f                                         # 軒の高さ
    d = slope(zs + h) + 0.15
    k.wall("wstone", side, p, a - 0.95, a + 0.95, -d, -0.31, zs, zs + h)
    k.wall("glass_lo", side, p, a - 0.55, a + 0.55, -0.5, -0.24, zs + 0.42 * f, zs + 1.75 * f)
    k.wall("sash_w", side, p, a - 0.06, a + 0.06, -0.5, -0.19, zs + 0.42 * f, zs + 1.75 * f)
    k.wall("sash_w", side, p, a - 0.55, a + 0.55, -0.5, -0.20, zs + 1.10 * f, zs + 1.10 * f + 0.12)
    d = slope(zs + 2.95 * f) + 0.05
    k.prism("slate", side, p, [(a - 1.2, zs + h), (a + 1.2, zs + h), (a, zs + 2.95 * f)], -d, -0.12)
    if k.snowy:
        for s in (-1, 1):
            k.prism("snow", side, p, [(a + s * 1.26, zs + h - 0.02), (a + s * 1.26, zs + h + 0.17), (a, zs + 2.95 * f + 0.20), (a, zs + 2.95 * f - 0.02)], -d, -0.07 - 0.01 * s)


def mansard(k, r, z, rise, inset, n, dormers=(), h_eave=0.60):
    """腰の折れた屋根: 石の蛇腹・会社の色の縁・スレートの急な面・上の平らな面と、屋根窓 (面, 位置)。上の平らな面の高さを返す"""
    eaves(k, grow(r, 0.62), z, h_eave)
    lo, hi, zb, zt = grow(r, 0.42), grow(r, 0.42 - inset), z + h_eave, z + rise
    slates(k, lo, zb, hi, zt, n)
    k.box("trim", *grow(hi, 0.10), zt - 0.05, zt + 0.22)
    k.box("deck", *grow(hi, -0.30), zt, zt + 0.25)
    k.cap(*grow(hi, 0.10), zt + 0.25, 0.14, 0.0)
    for side, a in dormers:
        p = face(r, side)[0]
        dormer(k, side, p + 0.42 * (1 if side[0] == "+" else -1), a, zb + 0.10, zt + 0.25, lambda q: inset * min(1.0, (q - zb) / (zt - zb)))
    return zt + 0.25


def tower(k, P, m, cx, cy, w, z0, z_shaft, z_clock, z_peak, r_clock, n_roof, win_z=()):
    """時計台: 煉瓦の胴・角の石・会社の色の帯・白い石の時計の階（4 面）・四角錐のスレート屋根。胴の上端 z_shaft、時計の階の上端 z_clock。
    win_z: 胴の縦長の窓 (下端, 幅, 高さ, 面の並び)。下端が 1 階の高さ（3m 未満）の窓は点く（#1028）"""
    h = w / 2
    r = (cx - h, cx + h, cy - h, cy + h)
    k.box("stone_d", *grow(r, 0.22), 0, z0)
    k.box("ochre", *r, z0 - 0.02, z_shaft)
    q = 0.13 * w
    for sx in (-1, 1):                                   # 通しの角の柱
        for sy in (-1, 1):
            x, y = cx + sx * (h - q / 2 + 0.12), cy + sy * (h - q / 2 + 0.12)
            k.box("wstone", x - q / 2, x + q / 2, y - q / 2, y + q / 2, z0, z_shaft)
    for z, ww, hh, sides in win_z:
        for side in sides:
            arch_window(k, side, face(r, side)[0], cx if side[1] == "y" else cy, z, ww, hh, 2, 3)
            if z < 3.0:
                light_arch(k, side, face(r, side)[0], cx if side[1] == "y" else cy, z, ww, hh, "warm_dim")
    k.box("wstone", *grow(r, 0.34), z_shaft, z_shaft + 0.35)
    k.box("c1", *grow(r, 0.26), z_shaft + 0.35, z_shaft + 1.05)
    k.box("wstone", *grow(r, 0.40), z_shaft + 1.05, z_shaft + 1.35)
    k.box("wstone", *grow(r, 0.06), z_shaft + 1.35, z_clock)
    zc = (z_shaft + 1.35 + z_clock) / 2
    for side in SIDES:
        p, a = face(grow(r, 0.06), side)[0], cx if side[1] == "y" else cy
        for s in (-1, 1):
            c = a + s * (h - 0.42)
            k.wall("ochre", side, p, c - 0.26, c + 0.26, -0.05, 0.10, z_shaft + 1.36, z_clock)
        hands = clock(P, side, p, a, zc, r_clock, m["iron"], k.m[lit_glass(k, "dial", "dial")], m["iron"], hands=((305, 0.55), (60, 0.82)), hand_w=0.22 if r_clock > 1.2 else 0.18, ring=0.20)
        d = 0.02 if side[0] == "+" else -0.02
        hands[-1].location += Vector(G(0, d, 0) if side[1] == "y" else G(d, 0, 0))    # 2 本の針の面をそろえない
    e = grow(r, 0.62)
    eaves(k, e, z_clock + 0.38, 0.50)
    slates(k, grow(e, -0.14), z_clock + 0.88, (cx - 0.12, cx + 0.12, cy - 0.12, cy + 0.12), z_peak, n_roof, lip=0.09)
    k.rod("brass", cx, cy, z_peak - 0.25, z_peak + 0.45, 0.24, 0.10, 8)


def chimney(k, x, y, z0, z1):
    k.box("ochre", x - 0.55, x + 0.55, y - 0.75, y + 0.75, z0, z1)
    k.box("wstone", x - 0.70, x + 0.70, y - 0.90, y + 0.90, z1, z1 + 0.3)
    k.box("dark", x - 0.28, x + 0.28, y - 0.45, y + 0.45, z1 + 0.3, z1 + 0.42)


def hvac(k, x0, x1, y0, y1, z0, z1, fans):
    """空調の機械（箱・4 面のよろい戸・上の扇の口）"""
    k.box("unit_d", x0 + 0.1, x1 - 0.1, y0 + 0.1, y1 - 0.1, z0 - 0.05, z0 + 0.22)
    k.box("unit", x0, x1, y0, y1, z0 + 0.22, z1 - 0.07)
    for side in SIDES:
        p, a0, a1 = face((x0, x1, y0, y1), side)
        for a in spread(a0, a1, max(1, round((a1 - a0) / 1.7))):
            k.wall("unit_d", side, p, a - 0.55, a + 0.55, -0.05, 0.04, z0 + 0.45, z1 - 0.3)
    r = min(0.85, (y1 - y0) * 0.30, (x1 - x0) / fans / 2 - 0.15)
    for a in spread(x0, x1, fans):
        k.rod("unit", a, (y0 + y1) / 2, z1 - 0.1, z1, r + 0.14, n=20)
        k.rod("dark", a, (y0 + y1) / 2, z1 - 0.1, z1 + 0.015, r, n=20)


# ---------- 入口・裏口 ----------
def steps(k, side, p, a, w, n, h, tread=0.36, lit=True):
    """入口の前の段（上から下へ n 段。上の段が壁の側）。lit なら、夜は戸の前の 1 段だけに入口の光が当たる"""
    for i in range(n):
        k.wall(lit_glass(k, "stone_s", "floor") if lit and i == 0 else "stone_s", side, p, a - w / 2 - 0.16 * i, a + w / 2 + 0.16 * i, -0.05, tread * (i + 1) + 0.3, Z0 - 0.02, Z0 + h * (n - i) / n)


def door(k, side, p, a, zf, w, h):
    """半円の頭の大きな入口（白い石の枠・ガラスの戸）。戸の窓の灯り（上の半円と、戸板の両脇に残る所）は、1 段・2 段では庇に隠れて見えない。戸の手前の脇のガラスは点けない"""
    arch_window(k, side, p, a, zf + 0.05, w, h, 4, 3, bar=0.12)
    light_arch(k, side, p, a, zf + 0.05, w, h, "entrance")
    k.wall("wood_d", side, p, a - w * 0.36, a + w * 0.36, 0.0, 0.17, zf, zf + min(2.7, h * 0.55))
    for s in (-1, 1):
        lo, hi = sorted((a + s * 0.08, a + s * w * 0.33))
        k.wall("glass_hi", side, p, lo + 0.12, hi - 0.12, 0.0, 0.20, zf + 0.9, zf + min(2.7, h * 0.55) - 0.2)


def canopy(k, x0, x1, y0, y1, z, posts, t=0.5):
    """駅の車寄せのような庇（正面 +y）: 会社の色の板・白い縁の下端・石の台の柱"""
    k.box("c1", x0, x1, y0, y1, z, z + t)
    k.box("white", x0 + 0.12, x1 - 0.12, y0, y1 - 0.12, z - 0.24, z)
    k.cap(x0, x1, y0 - 0.35, y1, z + t, 0.16, 0.05)      # 奥の縁は壁の中まで（会社の色が壁ぎわに 1px の点線で残らないように）
    for x in posts:
        k.box("stone", x - 0.36, x + 0.36, y1 - 1.0, y1 - 0.28, 0, Z0 + 0.8)
        k.rod("white", x, y1 - 0.64, Z0 + 0.8, z - 0.2, 0.2, n=12)


def back_door(k, side, p, a, zf, w=1.7, h=2.5):
    """裏口: 板戸・段・会社の色の小さな庇と腕木"""
    F.plank_door(k, side, p, a, zf, w, h, leaf="door", frame="wstone", glass="glass_hi")
    steps(k, side, p + (0.18 if side[0] == "+" else -0.18), a, w + 0.7, 2, zf - Z0 - 0.03, lit=False)
    k.wall("c1", side, p, a - w / 2 - 0.75, a + w / 2 + 0.75, -0.05, 1.55, zf + h + 0.55, zf + h + 0.87)
    k.wall("white", side, p, a - w / 2 - 0.65, a + w / 2 + 0.65, -0.05, 1.45, zf + h + 0.40, zf + h + 0.55)
    x0, x1 = a - w / 2 - 0.75, a + w / 2 + 0.75
    d0, d1 = sorted((p + (0.2 if side[0] == "+" else -0.2), p + (1.55 if side[0] == "+" else -1.55)))
    k.cap(*((x0, x1, d0, d1) if side[1] == "y" else (d0, d1, x0, x1)), zf + h + 0.87, 0.13, 0.03)


def downpipe(k, side, p, a, z0, z1):
    """壁を下る雨どい（誇張して 0.26m 角 = 等倍で 1.3px）"""
    k.wall("pipe", side, p, a - 0.13, a + 0.13, 0.02, 0.27, z0, z1)
    k.wall("pipe", side, p, a - 0.24, a + 0.24, 0.0, 0.36, z1 - 0.5, z1)


def bins(k, x, y, n, axis="x"):
    """ごみ箱の並び（ふた付き。1 つ 1.3 × 1.0 × 1.25m）"""
    for i in range(n):
        u, v = (x + i * 1.55, y) if axis == "x" else (x, y + i * 1.55)
        k.box("bin", u - 0.62, u + 0.62, v - 0.5, v + 0.5, Z0 + 0.1, Z0 + 1.10)
        k.box("unit_d", u - 0.55, u + 0.55, v - 0.43, v + 0.43, Z0 - 0.02, Z0 + 0.12)
        k.box("bin", u - 0.68, u + 0.68, v - 0.56, v + 0.56, Z0 + 1.10, Z0 + 1.25)


# ---------- 会社の旗・庭 ----------
FLAG_PHASES = 4
FLAG_N = 12          # 布の板の数（1 枚が等倍で約 1px）
FLAG_WAVES = 1.35    # 布の長さに入る波の数
FLAG_Y = 0.20        # 波の横の振れ（先の側。m）
FLAG_Z = 0.14        # 波の上下の振れ（先の側。m）
FLAG_SIDE = 0.14     # 先が横（+y）へ流れる量（m）。4 つの向きで旗の見かけの大きさをならす
FLAG_TALL = 1.10     # 布の高さの倍率。波で布が縮んで見えるコマでも、折れ板の旗（影の布）より小さく見えないように


def cloth_mat(k, step):
    """旗の布の材質（色2 の段 step）。少し光らせて、縁の 1px が影の布の陰で黒い点にならないようにする（色の面は段の色に置き換わるので変わらない）"""
    key = f"flag_{step}"
    if key not in k.m:
        k.m[key] = player_mat(mat("hq_" + key, PLAYER_UNDER, rough=0.9, spec=0.0, emit=(PLAYER_UNDER, 0.8)), step, sub=True)
    return key


def flag_wave(u, w, phase):
    """布の竿からの割合 u（0〜1）の所の (横の振れ, 上下の振れ, 横の傾き)。竿の側は動かず、先ほど大きく振れ、波は竿から先へ進む。
    FLAG_PHASES コマで 1 周期。上下は横と 1/4 周期ずらす（そろえると、向きによって画面の上で打ち消し合って縁が動かない）"""
    a = 2 * math.pi * FLAG_WAVES
    t = a * u - 2 * math.pi * phase / FLAG_PHASES
    e = min(1.0, 1.6 * u)
    return FLAG_SIDE * u + FLAG_Y * e * math.sin(t), FLAG_Z * e * math.cos(t) - 0.20 * u * u, FLAG_Y / w * (a * e * math.cos(t) + (1.6 if e < 1 else 0.0) * math.sin(t))


def flag(k, x, y, h, w=2.6, fh=1.7, z=Z0, lag=0.0):
    """旗竿と、なびく旗（色2。波の傾きの向きで 2 つの段に分けて、ひだに見せる。ひだは波と一緒に竿から先へ流れる）。竿は径 0.26m（等倍で 1.5px）に太らせる。
    影と照り返しは、動かない布（カメラに映らない 3 枚の折れ板）が落とす。どのコマも、旗の無い絵（_base）も、旗のほかの画素がそろう（#1018）。
    lag は波の遅れ（コマの数。並ぶ旗が 1 枚の板のようにそろって動かないように、旗ごとに変える）"""
    k.rod("stone_d", x, y, z - 0.02, z + 0.25, 0.42, n=12)
    k.rod("pole", x, y, z + 0.25, z + h, 0.13, n=8)
    k.rod("brass", x, y, z + h, z + h + 0.28, 0.2, n=8)
    xs = [x + 0.13 + w * i / 3 for i in range(4)]
    ys = [y, y + 0.28, y - 0.05, y + 0.22]
    dz = [0.0, -0.10, -0.12, -0.26]
    top = z + h - 0.15
    still = Kit(k.P, k.m, f"{k.name}_flag_shadow", k.layout)   # ほかの部品と別の物にして、カメラと光への見え方を変える
    for i in range(3):
        pts = [(xs[j], ys[j] + t, top + dz[j] - v) for t in (-0.05, 0.05) for j, v in ((i, fh), (i + 1, fh), (i + 1, 0), (i, 0))]
        still.convex("c2" if i % 2 else "c2+1", pts, QUADS)
    for o in still.flush():
        o.visible_camera = False
    if k.phase is None:
        return
    moving = Kit(k.P, k.m, f"{k.name}_flag", k.layout)
    base = STEP_RIGHT if k.layout % 2 else STEP_LEFT      # 見える側の面の段。1 枚の板は、上や端の面も同じ段にする（分けると縁が 1px の点々に見える）
    tall = fh * FLAG_TALL
    us = [i / FLAG_N for i in range(FLAG_N + 1)]
    q = [(x + 0.10 + (w + 0.03) * u, *flag_wave(u, w, k.phase - lag)) for u in us]
    for i in range(FLAG_N):
        light = q[i][3] + q[i + 1][3] > 0                 # 画面の左（光の来る側）を向くひだ。4 つの向きとも同じ
        pts = [(q[j][0], y + q[j][1] + t, top + q[j][2] - v) for t in (-0.05, 0.05) for j, v in ((i, tall), (i + 1, tall), (i + 1, 0), (i, 0))]
        moving.convex(cloth_mat(k, base + light), pts, QUADS)
    for o in moving.flush():
        o.visible_shadow = o.visible_diffuse = o.visible_glossy = False


PAVED = ("paving", "walk", "path", "porch", "clearA", "clearB", "clearC", "clearD")   # 街灯の足元の光を置く舗装の材質（clear* は競技場）


def lamp(k, x, y, h=4.2, glow=False):
    """広場の街灯。夜は頭が灯る（駅の街灯と同じ色）。glow=True は、足元の舗装に淡い光を置く（町の建物は置かない）。"""
    if glow:
        glow_point(x, y, Z0, k.P, paved=PAVED)
    k.rod("iron", x, y, Z0 - 0.02, Z0 + 0.5, 0.26, 0.18, 8)
    k.rod("iron", x, y, Z0 + 0.5, Z0 + h, 0.10, n=8)
    k.rod(lit_glass(k, "white", "lamp_head"), x, y, Z0 + h, Z0 + h + 0.62, 0.30, 0.36, 10)
    k.rod("iron", x, y, Z0 + h + 0.62, Z0 + h + 0.82, 0.42, 0.12, 10)


def bench(k, x, y, w=2.0):
    k.box("wood", x - w / 2, x + w / 2, y - 0.28, y + 0.28, Z0 + 0.42, Z0 + 0.56)
    k.box("stone_d", x - w * 0.4, x + w * 0.4, y - 0.22, y + 0.22, Z0 - 0.02, Z0 + 0.42)


def bed(k, x0, x1, y0, y1, t=0.28):
    """縁石で囲んだ芝の区画。冬は、ふちの丸い厚い雪"""
    k.box("stone", x0, x1, y0, y1, 0.0, Z0 + 0.16)
    k.box("lawn", x0 + t, x1 - t, y0 + t, y1 - t, 0.0, Z0 + 0.22)
    k.cap(x0 + t, x1 - t, y0 + t, y1 - t, Z0 + 0.22, 0.14, 0.02)


def flowers(k, mt, x0, x1, y0, y1):
    """花の区画。冬は、雪のかぶった土の盛り上がり"""
    if k.snowy:
        k.cap(x0, x1, y0, y1, Z0 + 0.34, 0.22, 0.0)
    else:
        k.box(mt, x0, x1, y0, y1, 0, Z0 + 0.42)


def wheel(k, x, y, z, d, w):
    """動輪の記念碑（軸は y の向き）: 明るいタイヤ・赤い輪心・スポーク・つり合いおもり・真鍮のボス。両面とも同じ形"""
    r, zc, n = d / 2, z + d / 2, 32

    def pt(rr, t):
        return x + rr * math.sin(t), zc - rr * math.cos(t)

    def ring(mt, r1, r0, f):
        for i in range(n):
            t0, t1 = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
            k.prism(mt, "+y", y, [pt(r1, t0), pt(r1, t1), pt(r0, t1), pt(r0, t0)], -f, f)

    def disc(mt, cx, cz, rr, f, m=16):
        k.prism(mt, "+y", y, [(cx + rr * math.cos(2 * math.pi * i / m), cz + rr * math.sin(2 * math.pi * i / m)) for i in range(m)], -f, f)
    ring("tyre_s", r, r * 0.90, w * 0.50)
    ring("wheel", r * 0.905, r * 0.76, w * 0.40)
    for i in range(10):
        t = 2 * math.pi * (i + 0.5) / 10
        c, s, hw = math.cos(t), math.sin(t), 0.045 * d
        a, b = pt(r * 0.15, t), pt(r * 0.80, t)
        k.prism("wheel", "+y", y, [(a[0] + c * hw, a[1] + s * hw), (a[0] - c * hw, a[1] - s * hw), (b[0] - c * hw, b[1] - s * hw), (b[0] + c * hw, b[1] + s * hw)], -w * 0.26, w * 0.26)
    k.prism("wheel", "+y", y, [pt(r * 0.80, math.pi + math.radians(v)) for v in (-42, -21, 0, 21, 42)], -w * 0.33, w * 0.33)
    disc("wheel", x, zc, r * 0.24, w * 0.56)
    disc("brass", x, zc, r * 0.13, w * 0.72)
    disc("brass", *pt(r * 0.44, 0.0), 0.07 * d, w * 0.66, 12)
    if k.snowy:                                          # タイヤの上の雪（上から左右 48 度まで。先ほど薄い）
        a = [math.radians(-48 + 12 * i) for i in range(9)]
        for t0, t1 in zip(a, a[1:]):
            q = [(r - 0.02, t0), (r - 0.02, t1), (r + 0.20 * math.cos(t1) ** 3, t1), (r + 0.20 * math.cos(t0) ** 3, t0)]
            k.prism("snow", "+y", y, [(x + rr * math.sin(t), zc + rr * math.cos(t)) for rr, t in q], -w * 0.44, w * 0.44)


def monument(k, x, y, d, bed_r):
    """動輪の記念碑の台と、まわりの丸い花壇。台の前と後ろに会社の色の板"""
    if bed_r:
        k.rod("wstone", x, y, 0.0, Z0 + 0.24, bed_r, n=32)
        if k.snowy:
            k.disc(x, y, Z0 + 0.32, bed_r - 0.29, 0.14)
            k.rod("snow", x, y, 0.0, Z0 + 0.32, bed_r - 0.32, n=32)
        else:
            k.rod("flower2", x, y, 0.0, Z0 + 0.32, bed_r - 0.32, n=32)
            k.rod("lawn", x, y, 0, Z0 + 0.36, bed_r - 1.0, n=32)
    w = d * 0.62
    k.box("wstone", x - w, x + w, y - w * 0.62, y + w * 0.62, 0, Z0 + 0.62)
    k.cap(x - w, x + w, y - w * 0.62, y + w * 0.62, Z0 + 0.62, 0.17, 0.05)
    k.box("stone_d", x - w * 0.82, x + w * 0.82, y - w * 0.42, y + w * 0.42, Z0 + 0.6, Z0 + 1.25)
    k.cap(x - w * 0.82, x + w * 0.82, y - w * 0.42, y + w * 0.42, Z0 + 1.25, 0.15, 0.04)
    for side, p in (("+y", y + w * 0.42), ("-y", y - w * 0.42)):
        k.wall("c1", side, p, x - w * 0.6, x + w * 0.6, -0.05, 0.06, Z0 + 0.70, Z0 + 1.21)
    wheel(k, x, y, Z0 + 1.20, d, 0.30 + 0.05 * d)


def clip(site_m):
    """敷地の外の角（本体のタイルとの境）で、地面の箱の側面が目立たない範囲"""
    return (0.02, site_m - 0.02, 0.02, site_m - 0.02)
