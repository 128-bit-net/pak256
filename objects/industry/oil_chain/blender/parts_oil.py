"""石油の産業の案（#1073）の Blender モデルが共有する部品: 首を振るポンプ・タンク・球形タンク・蒸留塔・加熱炉・配管・冷却塔・給油機・小さなタンクローリー。MIT License。

oil_field.py・refinery.py・gas_station.py が読む（bpy が要る）。本番の部品 objects/industry/wood_chain/blender/parts_furniture.py
（まとめて 1 つのメッシュにする Kit・窓・木・車・地面・雪）を読むだけで、変えない。
座標は「ゲームの座標」（x = 東 = 画面の右下、y = 南 = 画面の左下、z = 上。m）。敷地の北の角が (0, 0)、地面の上面は Z0。
材質は手続きだけ（写真・質感の画像は使わない）。会社・商標の印は入れない（看板はしずくの形だけ）。
"""
import math
import os
import sys

from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
for p in (("objects", "industry", "wood_chain", "blender"), ("objects", "industry", "blender")):
    sys.path.insert(0, os.path.join(ROOT, *p))
import parts_furniture as F  # noqa: E402
from parts_industry import bmat, light_mat, mat  # noqa: E402
from parts import mesh_obj  # noqa: E402

Z0 = F.Z0
TAU = 2 * math.pi


def rad(a):
    return math.radians(a)


class Kit(F.Kit):
    """parts_furniture の Kit に、丸い物（回転体・曲がる管）と、任意の向きの箱を足した物。flush で、角の浅い面だけをなめらかにする。"""

    def flush(self):
        for mt, b in self.b.items():
            o = mesh_obj(f"{self.name}_{mt}", b.v, b.f, self.m[mt], self.P)
            o.data.shade_smooth()
            o.data.set_sharp_from_angle(angle=rad(38))
        self.b = {}

    def _raw(self, mt, pts, faces):
        b = self.b.setdefault(mt, F.Batch())
        base = len(b.v)
        b.v += [F.G(*p) for p in pts]
        b.f += [tuple(base + i for i in f) for f in faces]

    def lathe(self, mt, c, prof, axis="z", n=32, a0=0.0, a1=TAU):
        """回転体。prof = ((半径, 軸に沿った位置), ...) を下（手前）から順に。c は軸の原点。a0〜a1 で一部だけ（樋・覆い）"""
        full = abs(a1 - a0 - TAU) < 1e-6
        m = n if full else n + 1

        def at(r, t, a):
            u, v = r * math.cos(a), r * math.sin(a)
            return {"z": (c[0] + u, c[1] + v, c[2] + t), "x": (c[0] + t, c[1] + u, c[2] + v), "y": (c[0] + u, c[1] + t, c[2] + v)}[axis]
        pts = [at(r, t, a0 + (a1 - a0) * j / n) for r, t in prof for j in range(m)]
        faces = []
        for i in range(len(prof) - 1):
            (r0, t0), (r1, t1) = prof[i], prof[i + 1]
            for j in range(n):
                k = (j + 1) % m if full else j + 1
                f = [i * m + j, i * m + k, (i + 1) * m + k, (i + 1) * m + j]
                if r0 < 1e-6:
                    f = [f[0], f[2], f[3]]
                elif r1 < 1e-6:
                    f = f[:3]
                a = a0 + (a1 - a0) * (j + 0.5) / n
                out = Vector(F.G(*at(t1 - t0, r0 - r1, a))) - Vector(F.G(*c))       # 断面の外向き
                q = [Vector(F.G(*pts[h])) for h in f]
                if (q[1] - q[0]).cross(q[2] - q[1]).dot(out) < 0:
                    f.reverse()
                faces.append(tuple(f))
        self._raw(mt, pts, faces)

    def drum(self, mt, x, y, z0, z1, r, n=36, top=None):
        """縦の円筒（上面だけふたをする）。top = 上面の材質"""
        self.lathe(mt, (x, y, 0), ((r, z0), (r, z1)), n=n)
        self.lathe(top or mt, (x, y, 0), ((r, z1), (0.0, z1)), n=n)

    def tube(self, mt, pts, r, n=10, bend=None):
        """折れ線の管。角は bend（既定 2.4r）の丸みで曲げる"""
        P = [Vector(p) for p in pts]
        bend = 2.4 * r if bend is None else bend
        path = [P[0]]
        for a, b, c in zip(P, P[1:], P[2:]):
            d0, d1 = (b - a).normalized(), (c - b).normalized()
            if d0.dot(d1) > 0.999:
                continue
            cut = min(bend, (b - a).length * 0.49, (c - b).length * 0.49)
            s, e = b - d0 * cut, b + d1 * cut
            for i in range(5):
                t = i / 4
                path.append(s * (1 - t) ** 2 + b * 2 * t * (1 - t) + e * t * t)
        path.append(P[-1])
        side = None
        rings = []
        for i, p in enumerate(path):
            d = (path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)]).normalized()
            if side is None:
                side = d.cross(Vector((0, 0, 1)) if abs(d.z) < 0.9 else Vector((1, 0, 0)))
            side = (side - d * side.dot(d)).normalized()
            up = side.cross(d)
            rings.append([p + side * (r * math.cos(TAU * j / n)) + up * (r * math.sin(TAU * j / n)) for j in range(n)])
        faces = []
        for i in range(len(rings) - 1):
            for j in range(n):
                k = (j + 1) % n
                faces.append((i * n + j, i * n + k, (i + 1) * n + k, (i + 1) * n + j))
        self._raw(mt, [p for ring in rings for p in ring], faces)
        for ring, q in ((rings[0], path[1]), (rings[-1], path[-2])):      # 端のふた
            self.convex(mt, [tuple(p) for p in ring] + [tuple(q)], [tuple(range(n))])

    def rbox(self, mt, cx, cy, ang, r0, r1, a0, a1, z0, z1):
        """中心 (cx, cy) から角度 ang（度。x から y へ）の向きに r0〜r1、横に a0〜a1 の箱"""
        c, s = math.cos(rad(ang)), math.sin(rad(ang))
        self.convex(mt, [(cx + c * r - s * a, cy + s * r + c * a, z) for z in (z0, z1) for r, a in ((r0, a0), (r1, a0), (r1, a1), (r0, a1))], F.QUADS)

    def arc(self, mt, cx, cy, r0, r1, z0, z1, a0, a1, step=15):
        """輪の一部の板（角度は度）"""
        n = max(1, round(abs(a1 - a0) / step))
        for i in range(n):
            q = [rad(a0 + (a1 - a0) * (i + j) / n) for j in (0, 1)]
            pts = [(cx + r * math.cos(a), cy + r * math.sin(a), z) for z in (z0, z1) for r, a in ((r0, q[0]), (r1, q[0]), (r1, q[1]), (r0, q[1]))]
            self.convex(mt, pts, F.QUADS)

    def plate(self, mt, pts, o0, o1):
        """平らな凸の多角形 pts（3 次元の点）を、o0 と o1（ずらす量のベクトル）の間の板にする"""
        n = len(pts)
        out = [tuple(Vector(p) + Vector(o)) for o in (o0, o1) for p in pts]
        self.convex(mt, out, [tuple(range(n)), tuple(range(n, 2 * n))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)])


# ---------- 材質 ----------
def oil_mats(P):
    """家具工場・家具店の材質（木・窓・車・煉瓦など）に、石油の設備の材質を足した辞書"""
    m = F.common_mats(P)

    def add(key, color, **kw):
        m[key] = bmat("oil_" + key, color, P, **kw)
    # タンク・塔。日なたと日陰の差が読めるよう、白すぎない色にする。縦の雨だれは縦の面だけ
    add("tank", (0.60, 0.60, 0.56), rough=0.55, spec=0.3, noise=(0.8, 0.04), streak=(1.1, 0.12, True), grime=(0.16, 0.2, 1.6))
    add("tank_roof", (0.52, 0.52, 0.49), rough=0.6, spec=0.3, noise=(0.7, 0.05), noise2=(0.35, 0.05, 0.35, 0.65))
    add("tank_seam", (0.40, 0.40, 0.375), rough=0.6, spec=0.3)
    add("rust", (0.335, 0.185, 0.115), rough=0.8, spec=0.2, noise=(1.6, 0.14), streak=(1.0, 0.18, True))
    add("clad", (0.45, 0.47, 0.48), rough=0.42, metal=0.25, spec=0.5, noise=(1.1, 0.04), streak=(1.3, 0.08, True))
    add("clad_seam", (0.29, 0.305, 0.315), rough=0.5, metal=0.2, spec=0.4)
    add("ball", (0.70, 0.70, 0.67), rough=0.45, spec=0.35, noise=(0.6, 0.03), streak=(0.9, 0.08, True))
    add("deck", (0.20, 0.215, 0.22), rough=0.7, metal=0.1, spec=0.3)
    add("guard", (0.60, 0.42, 0.085), rough=0.6, spec=0.3)
    add("frame", (0.225, 0.245, 0.255), rough=0.6, metal=0.15, spec=0.35, noise=(1.8, 0.05))
    add("pipe", (0.42, 0.435, 0.44), rough=0.42, metal=0.25, spec=0.5, noise=(1.5, 0.05))
    add("pipe_r", (0.40, 0.105, 0.065), rough=0.5, spec=0.35)
    add("pipe_g", (0.115, 0.255, 0.170), rough=0.5, spec=0.35)
    add("pipe_y", (0.57, 0.40, 0.10), rough=0.5, spec=0.35)
    add("valve", (0.44, 0.075, 0.050), rough=0.5, spec=0.35)
    add("fire", (0.36, 0.245, 0.165), rough=0.75, spec=0.2, noise=(1.2, 0.08), streak=(1.2, 0.16, True), grime=(0.2, 0.3, 2.0))
    add("stack_w", (0.62, 0.61, 0.58), rough=0.7, spec=0.2, noise=(1.0, 0.04), streak=(1.4, 0.10, True))
    add("stack_r", (0.46, 0.095, 0.065), rough=0.7, spec=0.2, noise=(1.0, 0.05), streak=(1.4, 0.10, True))
    # ポンプ
    add("pump", (0.070, 0.190, 0.165), rough=0.5, spec=0.35, noise=(1.5, 0.08))
    add("pump_hi", (0.62, 0.385, 0.070), rough=0.5, spec=0.35, noise=(1.5, 0.05))
    add("weight", (0.42, 0.085, 0.055), rough=0.55, spec=0.3, noise=(1.5, 0.06))
    add("wire", (0.075, 0.078, 0.082), rough=0.6, spec=0.3)
    m["oilsoak"] = mat("oil_soak", (0.022, 0.019, 0.017), rough=0.35, spec=0.5)
    # 建物・舗装
    add("wall_c", (0.62, 0.585, 0.495), rough=0.85, spec=0.18, noise=(1.5, 0.04), streak=(1.2, 0.06, True), grime=(0.12, 0.3, 1.4))
    add("line", (0.60, 0.59, 0.55), rough=0.9, spec=0.12, noise=(2.5, 0.10))
    add("grass", (0.105, 0.150, 0.048), rough=0.95, spec=0.1, noise=(1.8, 0.16), noise2=(0.35, 0.10, 0.35, 0.65), bump=(9, 0.4))
    add("lorry", (0.42, 0.075, 0.050), rough=0.38, spec=0.45)
    add("lorry2", (0.075, 0.170, 0.255), rough=0.38, spec=0.45)
    add("lorry_t", (0.62, 0.62, 0.59), rough=0.35, spec=0.5, noise=(1.0, 0.03))
    return m


# 冬に、上を向く面へ雪を混ぜる材質（板の雪を載せない、細い物・丸い物）
SNOWED = tuple((k, a) for k, a in (("pipe", 0.85), ("pipe_r", 0.75), ("pipe_g", 0.75), ("pipe_y", 0.75), ("deck", 0.9), ("frame", 0.85), ("guard", 0.6), ("pump", 0.85), ("pump_hi", 0.8),
                                   ("weight", 0.7), ("fire", 0.85), ("ball", 0.92), ("clad", 0.9), ("lorry", 0.9), ("lorry2", 0.9), ("lorry_t", 0.92), ("carglass", 0.5), ("grass", 0.97),
                                   *((f"car{i}", 0.96) for i in range(6))))


def winter(P, m, ground):
    F.winter(P, m, ground, SNOWED)


def lamp(k, x, y, z, s=0.09):
    """作業灯（parts_industry.work_lamp と同じ色と大きさ。昼は暗い灰、夜だけ暖色）"""
    if "worklamp" not in k.m:
        k.m["worklamp"] = light_mat(mat("oil_worklamp", (0.074, 0.074, 0.074), rough=0.5), "worklamp")
    k.box("worklamp", x - s, x + s, y - s, y + s, z - s, z + s)


def _pool_mat(k, ground):
    """地面に落ちる光の材質: 舗装の材質の写し（昼は舗装と同じ見た目）に、floor の灯りの印。雪を混ぜた後に呼ぶ"""
    key = f"pool_{ground}"
    if key not in k.m:
        k.m[key] = light_mat(k.m[ground], "floor")
    return key


def pool(k, ground, x, y, r, z):
    """灯りの下の丸い光。z は舗装の上の面（自分の舗装の上だけに置く）"""
    k.lathe(_pool_mat(k, ground), (x, y, z), ((r, 0.0), (r, 0.006), (0.0, 0.006)), n=28)


def pool_rect(k, ground, x0, x1, y0, y1, z):
    """屋根の下や店先の帯の光。z は舗装の上の面"""
    k.box(_pool_mat(k, ground), x0, x1, y0, y1, z, z + 0.006)


def beacon(k, x, y, z, s=0.15):
    """煙突・塔の赤い灯（発電所と同じ tail）"""
    if "beacon" not in k.m:
        k.m["beacon"] = light_mat(mat("oil_beacon", (0.75, 0.02, 0.015), rough=0.4), "tail")
    k.box("beacon", x - s, x + s, y - s, y + s, z - 0.13, z + 0.13)


# ---------- 手すり・はしご・階段 ----------
def rail(k, pts, h=1.05, gap=2.4, t=0.13, mt="guard"):
    """床の縁の手すり（上の横材と柱だけ。中の横材は 1px 未満になるので省く）。pts は床の高さの点"""
    for s, (a, b) in enumerate(zip(pts, pts[1:])):
        A, B = Vector(a), Vector(b)
        n = max(1, round((B - A).length / gap))
        k.bar(mt, A + Vector((0, 0, h)), B + Vector((0, 0, h)), t)
        for i in range(1 if s else 0, n + 1):      # 角の柱は 1 本だけ（2 本重ねると、同じ面の重なりで黒くなった）
            p = A.lerp(B, i / n)
            k.bar(mt, p, p + Vector((0, 0, h - t / 2)), t * 0.9)


def ladder(k, cx, cy, ang, r, z0, z1, mt="guard", w=0.62):
    """円筒・壁の外の、かご無しのはしご（縦 2 本と 1.0m ごとの段）"""
    for s in (-1, 1):
        k.rbox(mt, cx, cy, ang, r + 0.12, r + 0.26, s * w / 2 - 0.065, s * w / 2 + 0.065, z0, z1)
    z = z0 + 0.5
    while z < z1 - 0.2:
        k.rbox(mt, cx, cy, ang, r + 0.14, r + 0.24, -w / 2, w / 2, z - 0.06, z + 0.06)
        z += 1.0


def ring_stair(k, cx, cy, r, z0, z1, a0, a1, w=0.95):
    """タンクの胴に沿って上るらせんの階段（段と、外の手すり・側板）"""
    n = max(4, round((z1 - z0) / 0.36))
    for i in range(n):
        q = a0 + (a1 - a0) * (i + 0.5) / n
        z = z0 + (z1 - z0) * (i + 1) / n
        half = abs(rad(a1 - a0)) * (r + w) / n * 0.80
        k.rbox("deck", cx, cy, q, r + 0.03, r + w, -half, half, z - 0.16, z)

    def helix(rr, dz):
        return [(cx + rr * math.cos(rad(a0 + (a1 - a0) * i / 14)), cy + rr * math.sin(rad(a0 + (a1 - a0) * i / 14)), z0 + (z1 - z0) * i / 14 + dz) for i in range(15)]
    lo, hi = helix(r + w, -0.05), helix(r + w, 1.05)
    for i in range(14):
        k.bar("frame", lo[i], lo[i + 1], 0.12, 0.26)
        k.bar("guard", hi[i], hi[i + 1], 0.13)
        if i % 3 == 0:
            k.bar("guard", lo[i], hi[i], 0.12)


# ---------- タンク ----------
def cone_tank(k, x, y, r, h, body="tank", stair=(150, 40), rings=2, hatch=True, stain=True):
    """円すい屋根の貯蔵タンク。胴の継ぎ目の帯・屋根の縁・屋根の手すりと計量口・らせんの階段"""
    z1 = Z0 + h
    k.lathe("coping", (x, y, 0), ((r + 0.35, Z0), (r + 0.35, Z0 + 0.18), (r, Z0 + 0.18)))
    k.lathe(body, (x, y, 0), ((r, Z0 + 0.1), (r, z1)), n=48)
    for i in range(1, rings + 1):
        z = Z0 + h * i / (rings + 1)
        k.lathe("tank_seam", (x, y, 0), ((r + 0.01, z - 0.09), (r + 0.05, z - 0.07), (r + 0.05, z + 0.07), (r + 0.01, z + 0.09)), n=48)
    rise = r * 0.2
    k.lathe("tank_roof", (x, y, 0), ((r + 0.02, z1 - 0.16), (r + 0.14, z1 - 0.14), (r + 0.14, z1 + 0.02), (0.5, z1 + rise), (0.0, z1 + rise + 0.03)), n=48)
    if "snow" in k.m:
        k.lathe("snow", (x, y, 0), ((r + 0.02, z1 + 0.03), (r - 0.10, z1 + 0.19), (0.5, z1 + rise + 0.17), (0.0, z1 + rise + 0.2)), n=48)
    if hatch:
        k.drum("clad", x, y, z1 + rise - 0.1, z1 + rise + 0.6, 0.34, n=14)                    # 真ん中の通気口
        k.lathe("deck", (x, y, 0), ((0.52, z1 + rise + 0.6), (0.52, z1 + rise + 0.76), (0.0, z1 + rise + 0.84)), n=14)
    if stair:
        a0, a1 = stair
        ring_stair(k, x, y, r, Z0 + 0.1, z1 - 0.1, a0, a1)
        q = a1 + (12 if a1 > a0 else -12)
        k.arc("deck", x, y, r - 0.2, r + 0.95, z1 - 0.12, z1 + 0.02, a1, a1 + 2 * (q - a1))
        pts = [(x + (r + 0.92) * math.cos(rad(a)), y + (r + 0.92) * math.sin(rad(a)), z1) for a in (a1, q, a1 + 2 * (q - a1))]
        rail(k, pts + [(x + (r - 0.1) * math.cos(rad(a1 + 2 * (q - a1))), y + (r - 0.1) * math.sin(rad(a1 + 2 * (q - a1))), z1)])
    # 胴の下の人の入る穴と、出口の弁
    k.rbox("tank_seam", x, y, 78, r - 0.1, r + 0.14, -0.5, 0.5, Z0 + 0.45, Z0 + 1.45)


def float_tank(k, x, y, r, h, stair=(150, 35), body="tank"):
    """浮き屋根のタンク: 上が開いていて、屋根の円板が胴の中に沈んでいる。上の縁の補強の輪（通路）"""
    z1 = Z0 + h
    drop = h * 0.26
    k.lathe("coping", (x, y, 0), ((r + 0.4, Z0), (r + 0.4, Z0 + 0.18), (r, Z0 + 0.18)), n=56)
    k.lathe(body, (x, y, 0), ((r, Z0 + 0.1), (r, z1), (r - 0.16, z1), (r - 0.16, z1 - drop)), n=56)
    k.lathe("tank_roof", (x, y, 0), ((r - 0.16, z1 - drop), (r - 0.75, z1 - drop), (r - 0.80, z1 - drop - 0.12), (r * 0.36, z1 - drop - 0.12), (r * 0.34, z1 - drop), (0.0, z1 - drop)), n=56)
    k.lathe("tank_seam", (x, y, 0), ((r - 0.18, z1 - drop + 0.01), (r - 0.46, z1 - drop + 0.05)), n=56)
    k.lathe("deck", (x, y, 0), ((r + 0.02, z1 - 0.72), (r + 0.62, z1 - 0.66), (r + 0.62, z1 - 0.54), (r + 0.02, z1 - 0.52)), n=56)     # 補強の輪
    for z in (Z0 + h * 0.3, Z0 + h * 0.6):
        k.lathe("tank_seam", (x, y, 0), ((r + 0.01, z - 0.09), (r + 0.05, z - 0.07), (r + 0.05, z + 0.07), (r + 0.01, z + 0.09)), n=56)
    n = 10
    arc = [(x + (r + 0.58) * math.cos(rad(-50 + 190 * i / n)), y + (r + 0.58) * math.sin(rad(-50 + 190 * i / n)), z1 - 0.54) for i in range(n + 1)]
    rail(k, arc, h=1.0, gap=9)
    a, b = (x - (r - 0.3) * 0.94, y + (r - 0.3) * 0.34, z1 - 0.1), (x - r * 0.12, y + r * 0.04, z1 - drop + 0.12)     # 中へ下りる、動くはしご
    k.bar("deck", a, b, 0.75, 0.16)
    rail(k, [a, b], h=0.8, gap=2.2)
    if "snow" in k.m:
        k.lathe("snow", (x, y, 0), ((r - 0.24, z1 - drop + 0.02), (r - 0.5, z1 - drop + 0.14), (0.0, z1 - drop + 0.16)), n=56)
    ring_stair(k, x, y, r, Z0 + 0.1, z1 - 0.6, *stair)


def sphere_tank(k, x, y, r, zc, legs=8):
    """球形のタンク（ガス）: 赤道の少し下から下ろす脚・赤道の通路・頂の台・下の継ぎ手"""
    prof = [(r * math.sin(math.pi * i / 20), -r * math.cos(math.pi * i / 20)) for i in range(21)]
    prof[0], prof[-1] = (0.0, -r), (0.0, r)
    k.lathe("ball", (x, y, zc), prof, n=48)
    for z in (-0.02,):
        q = r + 0.03
        k.lathe("tank_seam", (x, y, zc + z), ((r - 0.02, -0.11), (q + 0.03, -0.09), (q + 0.03, 0.09), (r - 0.02, 0.11)), n=48)
    for i in range(legs):
        a = 22.5 + 360 * i / legs
        lx, ly = x + (r - 0.12) * math.cos(rad(a)), y + (r - 0.12) * math.sin(rad(a))
        k.rod("clad", lx, ly, Z0 + 0.3, zc - 0.1, 0.27, n=12)
        k.box("coping", lx - 0.5, lx + 0.5, ly - 0.5, ly + 0.5, Z0, Z0 + 0.35)
        b = a + 360 / legs
        nx, ny = x + (r - 0.12) * math.cos(rad(b)), y + (r - 0.12) * math.sin(rad(b))
        k.bar("frame", (lx, ly, Z0 + 0.7), (nx, ny, zc - 1.6), 0.13)
    top = zc + r
    k.lathe("deck", (x, y, 0), ((0.0, top + 0.1), (1.35, top + 0.1), (1.35, top + 0.24), (0.0, top + 0.24)), n=16)
    k.arc("guard", x, y, 1.24, 1.38, top + 1.1, top + 1.24, 0, 360, 30)
    for i in range(6):
        k.rbox("guard", x, y, 60 * i, 1.24, 1.36, -0.06, 0.06, top + 0.2, top + 1.2)
    k.rod("clad", x, y, top + 0.2, top + 1.0, 0.24, n=10)
    # 階段: 前の側を、地面から赤道、赤道から頂へ、球に沿って上る
    pts = []
    for i in range(19):
        t = i / 18
        el = (math.pi / 2 - 0.30) * max(0.0, (t - 0.45) / 0.55)
        rr = (r + 0.62) * math.cos(max(0.0, el))
        z = Z0 + (zc + 0.05 - Z0) * (t / 0.45) if t < 0.45 else zc + (r + 0.35) * math.sin(max(0.0, el))
        a = 196 - 156 * t
        pts.append(Vector((x + rr * math.cos(rad(a)), y + rr * math.sin(rad(a)), z)))
    for a, b in zip(pts, pts[1:]):
        k.bar("deck", a, b, 0.8, 0.16)
    for a, b in zip(pts[::1], pts[1::1]):
        out = Vector((a.x - x, a.y - y, 0)).normalized() * 0.36
        out2 = Vector((b.x - x, b.y - y, 0)).normalized() * 0.36
        k.bar("guard", a + out + Vector((0, 0, 1.0)), b + out2 + Vector((0, 0, 1.0)), 0.13)
    for a in pts[::3]:
        out = Vector((a.x - x, a.y - y, 0)).normalized() * 0.36
        k.bar("guard", a + out, a + out + Vector((0, 0, 1.0)), 0.12)
    k.rod("pipe", x, y, Z0, zc - r + 0.2, 0.3, n=12)


# ---------- 塔・炉 ----------
def column(k, x, y, r, h, plats=(), skirt=2.2, seams=2.6, lad=62, over=None, waist=None, body="clad", lamps=True):
    """蒸留塔: 裾・保温の外板の継ぎ目・皿形の頭・足場（輪の一部）・はしご。
    plats = ((高さ, 始めの角度, 終わりの角度), ...)。waist = (高さ, 上の半径)で上を細くする"""
    z1 = Z0 + h
    prof = [(r + 0.12, Z0), (r + 0.12, Z0 + skirt), (r, Z0 + skirt + 0.02)]
    rt = r
    if waist:
        prof += [(r, Z0 + waist[0]), (waist[1], Z0 + waist[0] + 1.2)]
        rt = waist[1]
    prof += [(rt, z1 - rt * 0.45), (rt * 0.88, z1 - rt * 0.22), (rt * 0.55, z1 - rt * 0.05), (0.0, z1)]
    k.box("coping", x - r - 0.8, x + r + 0.8, y - r - 0.8, y + r + 0.8, Z0, Z0 + 0.45)
    k.lathe(body, (x, y, 0), prof, n=32)

    def rad_at(z):
        if not waist or z < Z0 + waist[0]:
            return r
        return waist[1] + (r - waist[1]) * max(0.0, 1 - (z - Z0 - waist[0]) / 1.2)
    z = Z0 + skirt + seams
    while z < z1 - rt * 0.5 - 0.5:
        q = rad_at(z)
        k.lathe("clad_seam", (x, y, 0), ((q + 0.0, z - 0.08), (q + 0.04, z - 0.06), (q + 0.04, z + 0.06), (q + 0.0, z + 0.08)), n=32)
        z += seams
    low = Z0 + 0.4
    for i, (pz, a0, a1) in enumerate(plats):
        pz += Z0
        q = rad_at(pz)
        ro = q + 1.25
        k.arc("deck", x, y, q - 0.02, ro, pz - 0.18, pz, a0, a1)
        n = max(2, round((a1 - a0) / 30))
        pts = [(x + (ro - 0.05) * math.cos(rad(a0 + (a1 - a0) * j / n)), y + (ro - 0.05) * math.sin(rad(a0 + (a1 - a0) * j / n)), pz) for j in range(n + 1)]
        rail(k, [(x + q * math.cos(rad(a0)), y + q * math.sin(rad(a0)), pz)] + pts + [(x + q * math.cos(rad(a1)), y + q * math.sin(rad(a1)), pz)], gap=1.5)
        a = lad + (18 if i % 2 else -18)
        ladder(k, x, y, a, rad_at((low + pz) / 2), low, pz + 0.9)
        low = pz
        if lamps:
            am = (a0 + a1) / 2 + (25 if i % 2 else -20)
            lamp(k, x + (ro + 0.02) * math.cos(rad(am)), y + (ro + 0.02) * math.sin(rad(am)), pz - 0.3)
    return z1


def stack(k, x, y, z0, z1, r0, r1, bands=4, zband=0.5):
    """赤と白に塗り分けた鋼の煙突。下は灰、上の zband だけ塗り分ける。口は暗く、縁に煤"""
    zb = z0 + (z1 - z0) * (1 - zband)

    def rr(z):
        return r0 + (r1 - r0) * (z - z0) / (z1 - z0)
    k.lathe("clad", (x, y, 0), ((rr(z0), z0), (rr(zb), zb)), n=28)
    for i in range(bands):
        a, b = zb + (z1 - zb) * i / bands, zb + (z1 - zb) * (i + 1) / bands
        k.lathe("stack_r" if (bands - i) % 2 else "stack_w", (x, y, 0), ((rr(a), a), (rr(b), b)), n=28)
    k.lathe("deck", (x, y, 0), ((rr(z1), z1 - 0.3), (r1 + 0.14, z1 - 0.28), (r1 + 0.14, z1), (r1 - 0.24, z1), (r1 - 0.24, z1 - 0.5)), n=28)
    k.lathe("dark", (x, y, 0), ((r1 - 0.24, z1 - 0.45), (0.0, z1 - 0.45)), n=20)
    k.lathe("clad_seam", (x, y, 0), ((rr(zb) + 0.0, zb - 0.16), (rr(zb) + 0.1, zb - 0.14), (rr(zb) + 0.1, zb + 0.1), (rr(zb), zb + 0.12)), n=28)


def heater(k, x0, x1, y0, y1, h, top, sx=None, r=0.95):
    """加熱炉: 脚の上の箱（耐火の外板と縦横の補強）、肩のすぼまり、対流部の箱、煙突"""
    zf = Z0 + 1.7
    ze = Z0 + h
    xm, ym = (x0 + x1) / 2 if sx is None else sx, (y0 + y1) / 2
    k.box("concrete", x0 - 0.5, x1 + 0.5, y0 - 0.5, y1 + 0.5, Z0, Z0 + 0.3)
    n = max(2, round((x1 - x0) / 2.6))
    for i in range(n + 1):
        a = x0 + (x1 - x0) * i / n
        for y in (y0 + 0.15, y1 - 0.15):
            k.box("frame", a - 0.2, a + 0.2, y - 0.2, y + 0.2, Z0 + 0.2, zf)
    k.box("dark", x0 + 0.6, x1 - 0.6, y0 + 0.6, y1 - 0.6, Z0 + 0.3, zf)
    k.box("fire", x0, x1, y0, y1, zf, ze)
    for i in range(n + 1):
        a = x0 + (x1 - x0) * i / n
        k.box("frame", a - 0.16, a + 0.16, y1, y1 + 0.2, zf - 0.02, ze)
    ny = max(2, round((y1 - y0) / 2.6))
    for i in range(ny + 1):
        a = y0 + (y1 - y0) * i / ny
        k.box("frame", x1, x1 + 0.2, a - 0.16, a + 0.16, zf - 0.02, ze)
    for z in (zf, (zf + ze) / 2, ze - 0.22):
        k.box("frame", x0 - 0.02, x1 + 0.26, y1, y1 + 0.26, z, z + 0.24)
        k.box("frame", x1, x1 + 0.26, y0 - 0.02, y1 + 0.001, z, z + 0.24)
    cw, cd = (x1 - x0) * 0.32, (y1 - y0) * 0.22
    k.frustum("fire", (x0, x1, y0, y1), ze, (xm - cw, xm + cw, ym - cd, ym + cd), ze + 1.7)
    zc = ze + 4.0
    k.box("clad", xm - cw, xm + cw, ym - cd, ym + cd, ze + 1.7, zc)
    for z in (ze + 2.4, ze + 3.2):
        k.box("clad_seam", xm - cw - 0.04, xm + cw + 0.06, ym - cd - 0.04, ym + cd + 0.06, z, z + 0.14)
    k.frustum("clad_seam", (xm - cw, xm + cw, ym - cd, ym + cd), zc, (xm - r, xm + r, ym - r, ym + r), zc + 1.0)
    k.cap(xm - cw, xm + cw, ym - cd, ym + cd, zc, 0.1)
    stack(k, xm, ym, zc + 0.8, top, r, r * 0.82, zband=0.62)
    k.box("deck", x1 + 0.26, x1 + 1.3, y0, y1, zf + 1.6, zf + 1.76)              # のぞき窓の足場
    rail(k, [(x1 + 1.24, y0 + 0.05, zf + 1.76), (x1 + 1.24, y1 - 0.05, zf + 1.76)])
    for y in (y0 + 0.2, y1 - 0.2):
        k.bar("frame", (x1 + 1.15, y, Z0), (x1 + 1.15, y, zf + 1.6), 0.2)
    for i in range(ny):
        a = y0 + (y1 - y0) * (i + 0.5) / ny
        k.box("dark", x1 + 0.0, x1 + 0.06, a - 0.4, a + 0.4, zf + 2.2, zf + 2.9)
    return zc


def exchanger(k, x0, x1, y, z, r, mt="clad", axis="x"):
    """横置きの熱交換器・受け槽: 皿形の端・つばの帯・台"""
    L = x1 - x0
    prof = ((0.0, 0.0), (r * 0.6, 0.1 * r), (r * 0.92, 0.35 * r), (r, 0.6 * r), (r, L - 0.6 * r), (r * 0.92, L - 0.35 * r), (r * 0.6, L - 0.1 * r), (0.0, L))
    c = (x0, y, z) if axis == "x" else (y, x0, z)
    k.lathe(mt, c, prof, axis=axis, n=24)
    for t in (0.2, 0.8):
        a = x0 + L * t
        if axis == "x":
            k.box("coping", a - 0.3, a + 0.3, y - r * 0.75, y + r * 0.75, Z0, z - r * 0.55)
        else:
            k.box("coping", y - r * 0.75, y + r * 0.75, a - 0.3, a + 0.3, Z0, z - r * 0.55)
    for t in (0.12, 0.88):
        a = L * t
        k.lathe("clad_seam", c, ((r - 0.01, a - 0.12), (r + 0.09, a - 0.1), (r + 0.09, a + 0.1), (r - 0.01, a + 0.12)), axis=axis, n=24)


def cooling_tower(k, x0, x1, y0, y1, h, cells=3, mt="post"):
    """木の冷却塔: 横のよろい板、上の床と手すり、セルごとの送風筒"""
    z1 = Z0 + h
    k.box("concrete", x0 - 0.5, x1 + 0.5, y0 - 0.5, y1 + 0.5, Z0, Z0 + 0.7)
    k.box("dark", x0 + 0.25, x1 - 0.25, y0 + 0.25, y1 - 0.25, Z0 + 0.6, z1 - 0.2)
    n = round((h - 1.0) / 0.8)
    for i in range(n):
        z = Z0 + 0.95 + i * 0.8
        if z > z1 - 0.7:
            break
        k.convex(mt, [(x0 + 0.1, y1 - 0.3, z + 0.52), (x1 - 0.1, y1 - 0.3, z + 0.52), (x1 - 0.1, y1 + 0.18, z), (x0 + 0.1, y1 + 0.18, z),
                      (x0 + 0.1, y1 - 0.3, z + 0.64), (x1 - 0.1, y1 - 0.3, z + 0.64), (x1 - 0.1, y1 + 0.18, z + 0.12), (x0 + 0.1, y1 + 0.18, z + 0.12)], F.QUADS)
    k.box(mt, x1 - 0.3, x1, y0, y1, Z0 + 0.7, z1)                     # 端の壁
    for y in (y0 + 0.15, (y0 + y1) / 2, y1 - 0.15):
        k.box("trunk", x1, x1 + 0.14, y - 0.15, y + 0.15, Z0 + 0.7, z1)
    for i in range(cells + 1):
        a = x0 + (x1 - x0) * i / cells
        k.box("trunk", a - 0.18, a + 0.18, y1 + 0.02, y1 + 0.3, Z0 + 0.7, z1)
    k.box(mt, x0 - 0.2, x1 + 0.2, y0 - 0.2, y1 + 0.32, z1, z1 + 0.25)
    k.cap(x0 - 0.2, x1 + 0.2, y0 - 0.2, y1 + 0.32, z1 + 0.25, 0.12)
    rail(k, [(x0 - 0.1, y1 + 0.22, z1 + 0.25), (x1 + 0.1, y1 + 0.22, z1 + 0.25), (x1 + 0.1, y0 - 0.1, z1 + 0.25)], gap=2.8)
    w = (x1 - x0) / cells
    ym = (y0 + y1) / 2
    r = min(w, y1 - y0) * 0.36
    for i in range(cells):
        a = x0 + w * (i + 0.5)
        zt = z1 + 0.2
        k.lathe("clad", (a, ym, zt), ((r + 0.22, 0.0), (r, 0.6), (r - 0.02, 1.2), (r + 0.14, 1.75), (r, 1.75), (r - 0.14, 1.2), (r - 0.12, 0.8)), n=28)
        k.lathe("dark", (a, ym, zt), ((r - 0.1, 0.85), (0.0, 0.85)), n=20)
        for q in range(4):
            k.rbox("clad_seam", a, ym, 25 + 90 * q, 0.0, r - 0.16, -0.17, 0.17, zt + 1.0, zt + 1.08)
        k.rod("frame", a, ym, zt + 0.8, zt + 1.25, 0.26, n=10)


# ---------- 配管 ----------
def pipe_rack(k, axis, a0, a1, b0, b1, z=5.2, tiers=2, bay=6.0, pipes=None, dz=1.7, down=(True, True)):
    """配管の棚: 門形の柱と 2 段の横げた、並ぶ管（両の端で地面へ下ろす。down）。axis は管の向き。pipes = 段ごとの ((幅の中の位置 0〜1, 半径, 材質), ...)"""
    pipes = pipes or ((((0.13, 0.24, "pipe"), (0.31, 0.30, "pipe"), (0.50, 0.18, "pipe_r"), (0.66, 0.24, "pipe"), (0.86, 0.20, "pipe_g"))),
                      ((0.18, 0.30, "pipe"), (0.44, 0.20, "pipe_y"), (0.62, 0.24, "pipe"), (0.84, 0.30, "pipe")))
    n = max(1, round((a1 - a0) / bay))

    def at(a, b, z_):
        return (a, b, z_) if axis == "x" else (b, a, z_)

    def bx(mt, p0, p1, q0, q1, z0, z1):
        k.box(mt, *((p0, p1, q0, q1) if axis == "x" else (q0, q1, p0, p1)), z0, z1)
    top = z + dz * (tiers - 1)
    for i in range(n + 1):
        a = a0 + 0.3 + (a1 - a0 - 0.6) * i / n
        for b in (b0, b1):
            bx("frame", a - 0.2, a + 0.2, b - 0.2, b + 0.2, Z0, Z0 + top)
            bx("coping", a - 0.42, a + 0.42, b - 0.42, b + 0.42, Z0, Z0 + 0.3)
        for t in range(tiers):
            bx("frame", a - 0.17, a + 0.17, b0 + 0.2, b1 - 0.2, Z0 + z + dz * t - 0.36, Z0 + z + dz * t)
    for t in range(tiers):
        for b in (b0, b1):
            bx("frame", a0 + 0.5, a1 - 0.5, b - 0.12, b + 0.12, Z0 + z + dz * t - 0.32, Z0 + z + dz * t - 0.04)
        for f, r, mt in pipes[t % len(pipes)]:
            b = b0 + 0.25 + (b1 - b0 - 0.5) * f
            zz, e = Z0 + z + dz * t + r, 0.55 + 0.75 * t
            path = [at(a0 - e, b, zz), at(a1 + e, b, zz)]
            if down[0]:      # 端は、段ごとにずらして地面へ下ろす（宙で切らない）
                path.insert(0, at(a0 - e, b, Z0))
            if down[1]:
                path.append(at(a1 + e, b, Z0))
            k.tube(mt, path, r)


def sleeper_pipes(k, pts, r=0.2, mt="pipe", z=0.55, gap=4.0):
    """地面の低い台に載せた管（折れ線 (x, y)）。台は 4m ごと"""
    k.tube(mt, [(x, y, Z0 + z) for x, y in pts], r)
    for (ax, ay), (bx, by) in zip(pts, pts[1:]):
        L = math.hypot(bx - ax, by - ay)
        for i in range(1, max(1, int(L / gap)) + 1):
            t = (i - 0.5) / max(1, int(L / gap))
            x, y = ax + (bx - ax) * t, ay + (by - ay) * t
            w, d = (0.18, 0.5) if abs(bx - ax) > abs(by - ay) else (0.5, 0.18)
            k.box("coping", x - w, x + w, y - d, y + d, Z0, Z0 + z - r + 0.03)


def valve(k, x, y, z, r=0.2, wheel=0.42):
    """弁: つばの箱と、赤い丸い取っ手"""
    k.box("frame", x - r - 0.14, x + r + 0.14, y - r - 0.14, y + r + 0.14, z - r - 0.1, z + r + 0.12)
    k.rod("frame", x, y, z + r, z + r + 0.5, 0.08, n=8)
    k.lathe("valve", (x, y, z + r + 0.5), ((0.0, 0.0), (wheel, 0.0), (wheel, 0.14), (0.0, 0.14)), n=16)


# ---------- 首を振るポンプ ----------
FRAMES = 8          # 首振りのコマ数の案（2 秒で 1 往復なら 1 コマ 250ms）


def pumpjack(k, x, y, rot=0, phase=0.0, s=1.0, pump="pump", head="pump_hi", soak=True, mk=None):
    """首を振るポンプ 1 基。(x, y) は支柱の足元、rot 0 = 頭が +x、1 = +y（度でも渡せる: 'deg'）。phase は 0〜1 で 1 往復。
    前の端（井戸）まで +4.3m、後ろの端（電動機）まで −6.4m（s = 1）。1 タイルに収める（コマ送りの部品はタイルをまたげない）。
    動く部品（クランク・重り・ビーム・頭・連接棒・索・磨き棒）は mk の Kit に置く（省くと k）"""
    a = rot * math.pi / 2
    hx, hy = math.cos(a), math.sin(a)

    def T(u, v, z):
        return (x + s * (u * hx - v * hy), y + s * (u * hy + v * hx), Z0 + s * z)

    def bx(mt, u0, u1, v0, v1, z0, z1):
        k.convex(mt, [T(u, v, z) for z in (z0, z1) for u, v in ((u0, v0), (u1, v0), (u1, v1), (u0, v1))], F.QUADS)

    def bar(mt, p, q, w, h=None):
        k.bar(mt, T(*p), T(*q), w * s, (h or w) * s)

    def flat(mt, pts, v0, v1):
        """u-z の面の凸の多角形を、v0〜v1 の板にする"""
        n = len(pts)
        k.convex(mt, [T(u, v, z) for v in (v0, v1) for u, z in pts],
                 [tuple(range(n)), tuple(range(n, 2 * n))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)])
    if soak:
        k.lathe("oilsoak", T(4.3, 0, 0.012)[:2] + (Z0 + 0.012,), ((1.35 * s, 0.0), (0.0, 0.004)), n=18)
    # 基礎と台枠
    bx("concrete", -6.7, 1.9, -1.35, 1.35, 0.0, 0.42)
    for v in (-0.85, 0.85):
        bx(pump, -6.4, 1.6, v - 0.2, v + 0.2, 0.42, 0.78)
    zp, R = 6.1, 4.3                      # 支点の高さと、頭の円弧の半径（井戸までの距離）
    # 支柱（4 本の脚と横材）
    for v in (-1, 1):
        for u in (-1.55, 1.35):
            bar(pump, (u, v * 1.02, 0.7), (u * 0.12, v * 0.34, zp - 0.3), 0.34)
        bar(pump, (-0.95, v * 0.78, 2.75), (0.83, v * 0.78, 2.75), 0.24)
    bar(pump, (-0.80, -0.7, 2.75), (-0.80, 0.7, 2.75), 0.22)
    bar(pump, (0.72, -0.7, 2.75), (0.72, 0.7, 2.75), 0.22)
    bx("frame", -0.45, 0.45, -0.62, 0.62, zp - 0.42, zp - 0.02)
    # 減速機・クランク・重り
    us, zs, rc = -3.75, 2.75, 1.05        # クランクの軸と、ピンまでの半径
    ph = TAU * phase
    th = math.asin(rc * math.sin(ph) / 3.75)          # 尾の上下 = ピンの上下。頭は逆へ動く
    bx(pump, us - 1.0, us + 1.0, -0.75, 0.75, 0.78, 1.5)
    flat("frame", [(us - 0.85, 1.5), (us + 0.85, 1.5), (us + 0.85, 2.9), (us + 0.45, 3.4), (us - 0.45, 3.4), (us - 0.85, 2.9)], -0.48, 0.48)
    cu, cz = math.cos(ph), math.sin(ph)
    pin = (us + rc * cu, zs + rc * cz)
    static, k = k, mk or k                 # ここから「井戸の口」の手前までが動く部品
    for v in (-1, 1):
        w0, w1 = sorted((v * 0.62, v * 0.86))
        e = [(-0.55, -0.26), (rc + 0.3, -0.24), (rc + 0.3, 0.24), (-0.55, 0.26)]
        flat("wire", [(us + p * cu - q * cz, zs + p * cz + q * cu) for p, q in e], w0, w1)
        # 重り: ピンの反対の側の、角の丸い厚い板
        w = [(-0.55, -0.95), (-1.35, -0.88), (-1.85, -0.45), (-1.85, 0.45), (-1.35, 0.88), (-0.55, 0.95)]
        w0, w1 = sorted((v * 0.60, v * 1.08))
        flat("weight", [(us + p * cu - q * cz, zs + p * cz + q * cu) for p, q in w], w0, w1)
    # ビーム（支点で傾く）・頭・尾の横げた・連接棒
    c, sn = math.cos(-th), math.sin(-th)

    def B(u, z):
        return (u * c - z * sn, zp + u * sn + z * c)
    flat(pump, [B(-3.95, 0.06), B(3.3, 0.06), B(3.3, 0.74), B(-3.95, 0.74)], -0.21, 0.21)
    flat(head, [B(-4.0, 0.72), B(3.2, 0.72), B(3.2, 0.86), B(-4.0, 0.86)], -0.33, 0.33)      # 上のつば
    tail = B(-3.75, 0.0)
    bx("frame", tail[0] - 0.22, tail[0] + 0.22, -1.05, 1.05, tail[1] - 0.2, tail[1] + 0.2)
    for v in (-0.98, 0.98):
        bar("frame", (pin[0], v, pin[1]), (tail[0], v, tail[1]), 0.24)
    top, bot = rad(17), rad(-31)
    arc = [B(R * math.cos(q), R * math.sin(q)) for q in (bot + (top - bot) * i / 9 for i in range(10))]
    flat(head, arc + [B(3.02, 0.98), B(2.92, -0.32)], -0.36, 0.36)
    # つり索・つりばり・磨き棒（頭の円弧から真下へ）。頭が下がるほど短い
    lift = -R * th * 0.98
    zc = 2.35 + lift
    for v in (-0.2, 0.2):
        bar("wire", (R + 0.02, v, zc), (R + 0.02, v, zp - 0.1), 0.12)
    bx("frame", R - 0.3, R + 0.34, -0.42, 0.42, zc - 0.16, zc + 0.12)
    bar("clad", (R + 0.02, 0, 1.0), (R + 0.02, 0, zc), 0.15)
    k = static
    # 井戸の口（つば・弁・横の管）
    c0 = T(R, 0, 0)
    k.lathe("wire", (c0[0], c0[1], Z0), ((0.52 * s, 0.0), (0.52 * s, 0.3 * s), (0.3 * s, 0.32 * s), (0.3 * s, 0.75 * s), (0.44 * s, 0.77 * s), (0.44 * s, 0.98 * s), (0.2 * s, 1.0 * s), (0.2 * s, 1.35 * s), (0.0, 1.36 * s)), n=16)
    # 電動機とベルトの覆い
    bx("frame", -6.25, -5.15, -0.55, 0.45, 0.78, 1.65)
    k.lathe("weight", T(-5.7, 0, 1.55), ((0.0, -0.75 * s), (0.42 * s, -0.72 * s), (0.42 * s, 0.5 * s), (0.0, 0.54 * s)), axis="y" if abs(hx) > 0.5 else "x", n=16)
    flat(head, [(-6.05, 1.15), (-5.4, 1.05), (us + 0.15, 2.35), (us + 0.05, 3.05), (us - 0.55, 3.1), (-6.05, 1.95)], 0.50, 0.60)


# ---------- 小さなタンクローリー（敷地に止める物。実物の大きさ） ----------
def lorry(k, P, m, x, y, d=(0, 1), cab="lorry", tank="lorry_t"):
    """1950 年代の形のタンクローリー（長さ 7.6m・幅 2.3m・高さ 2.9m）。前は d の向き。中心 (x, y)"""
    F._loft("lcab", P, m[cab], [(0.95, 0.98, 0.86, Z0 + 0.55, Z0 + 2.45), (1.15, 1.0, 0.90, Z0 + 0.55, Z0 + 2.55), (2.05, 1.0, 0.86, Z0 + 0.55, Z0 + 2.45), (2.35, 0.98, 0.80, Z0 + 0.55, Z0 + 1.62)], x, y, d, 0.08)
    F._loft("lhood", P, m[cab], [(2.2, 0.72, 0.62, Z0 + 0.6, Z0 + 1.62), (3.5, 0.62, 0.48, Z0 + 0.6, Z0 + 1.46), (3.72, 0.52, 0.40, Z0 + 0.7, Z0 + 1.28)], x, y, d, 0.08)
    F._loft("lfend", P, m[cab], [(1.95, 1.08, 0.98, Z0 + 0.5, Z0 + 0.8), (2.5, 1.12, 1.0, Z0 + 0.62, Z0 + 1.10), (3.1, 1.12, 1.0, Z0 + 0.62, Z0 + 1.08), (3.6, 1.04, 0.94, Z0 + 0.5, Z0 + 0.82)], x, y, d, 0.08)

    def b(mt, u0, u1, v0, v1, z0, z1):
        if d[0] == 0:
            ys = sorted((y + d[1] * v0, y + d[1] * v1))
            k.box(mt, x + u0, x + u1, ys[0], ys[1], Z0 + z0, Z0 + z1)
        else:
            xs = sorted((x + d[0] * v0, x + d[0] * v1))
            k.box(mt, xs[0], xs[1], y + u0, y + u1, Z0 + z0, Z0 + z1)
    b("carglass", -0.76, -0.06, 2.0, 2.24, 1.66, 2.2)
    b("carglass", 0.06, 0.76, 2.0, 2.24, 1.66, 2.2)
    for s in (-1, 1):
        lo, hi = sorted((s * 0.85, s * 0.97))
        b("carglass", lo, hi, 1.2, 1.9, 1.62, 2.2)
        lo, hi = sorted((s * 0.72, s * 1.02))
        b("carlamp", lo, hi, 3.5, 3.64, 0.86, 1.1)
        lo, hi = sorted((s * 0.6, s * 0.95))
        b("cartail", lo, hi, -3.84, -3.72, 0.7, 0.88)
    b("carlow", -0.42, 0.42, 3.66, 3.78, 0.68, 1.16)
    b("carlow", -1.05, 1.05, 3.72, 3.86, 0.42, 0.62)
    b("carlow", -0.8, 0.8, -3.75, 3.6, 0.42, 0.72)
    prof = ((0.0, 0.0), (0.62, 0.04), (0.98, 0.16), (1.08, 0.34), (1.08, 4.16), (0.98, 4.34), (0.62, 4.46), (0.0, 4.5))
    ax = "x" if d[0] else "y"
    org = (x - 3.7 if d[0] > 0 else x - 0.8, y, Z0 + 1.80) if d[0] else (x, y - 3.7 if d[1] > 0 else y - 0.8, Z0 + 1.80)
    k.lathe(tank, org, prof, axis=ax, n=28)
    for t in (1.25, 2.25, 3.25):
        k.lathe("clad_seam", org, ((1.07, t - 0.07), (1.11, t - 0.06), (1.11, t + 0.06), (1.07, t + 0.07)), axis=ax, n=28)
    for v in (-2.6, -1.45, -0.3):
        b("deck", -0.24, 0.24, v - 0.24, v + 0.24, 2.84, 3.02)
    b(cab, -1.12, 1.12, -3.5, 0.55, 0.86, 1.06)
    for v in (-2.45, 2.8):
        for s in (-1, 1):
            u = s * 0.92
            F.wheel(P, m, *((x + u, y + d[1] * v) if d[0] == 0 else (x + d[0] * v, y + u)), 0.48, 0.30, "x" if d[0] == 0 else "y")


def oldcar(k, P, m, x, y, d=(1, 0), paint="lorry2"):
    """1930 年代の形の乗用車（4.2 × 1.7 × 1.75m。立った客室・細い鼻・外に出た泥よけ）。前は d の向き"""
    z = Z0
    F._loft("ocab", P, m[paint], [(-1.55, 0.66, 0.62, z + 0.50, z + 1.15), (-1.35, 0.72, 0.66, z + 0.45, z + 1.50), (0.45, 0.72, 0.68, z + 0.45, z + 1.50), (0.62, 0.66, 0.60, z + 0.45, z + 1.06)], x, y, d, 0.05)
    F._loft("oroof", P, m["carlow"], [(-1.38, 0.64, 0.50, z + 1.66, z + 1.76), (0.42, 0.68, 0.54, z + 1.66, z + 1.76)], x, y, d, 0.03)
    F._loft("oglass", P, m["carglass"], [(-1.30, 0.70, 0.64, z + 1.14, z + 1.68), (0.44, 0.71, 0.66, z + 1.14, z + 1.68)], x, y, d)
    F._loft("ohood", P, m[paint], [(0.6, 0.52, 0.36, z + 0.45, z + 1.10), (1.75, 0.42, 0.28, z + 0.45, z + 1.04)], x, y, d, 0.05)
    F._loft("ofend", P, m["wire"], [(0.55, 0.84, 0.80, z + 0.34, z + 0.44), (0.95, 0.86, 0.80, z + 0.55, z + 0.76), (1.55, 0.86, 0.80, z + 0.55, z + 0.76), (1.95, 0.80, 0.74, z + 0.34, z + 0.48)], x, y, d, 0.05)
    F._loft("ofendr", P, m["wire"], [(-2.0, 0.80, 0.76, z + 0.34, z + 0.48), (-1.65, 0.86, 0.80, z + 0.55, z + 0.78), (-1.05, 0.86, 0.80, z + 0.55, z + 0.78), (-0.6, 0.84, 0.80, z + 0.34, z + 0.44)], x, y, d, 0.05)

    def b(mt, u0, u1, v0, v1, z0, z1):
        if d[0] == 0:
            ys = sorted((y + d[1] * v0, y + d[1] * v1))
            k.box(mt, x + u0, x + u1, ys[0], ys[1], z + z0, z + z1)
        else:
            xs = sorted((x + d[0] * v0, x + d[0] * v1))
            k.box(mt, xs[0], xs[1], y + u0, y + u1, z + z0, z + z1)
    b("wire", -0.84, 0.84, -0.7, 0.65, 0.34, 0.44)                # 踏み板
    b("carlow", -0.33, 0.33, 1.74, 1.82, 0.5, 1.0)
    for s in (-1, 1):
        lo, hi = sorted((s * 0.44, s * 0.70))
        b("carlamp", lo, hi, 1.66, 1.86, 0.78, 1.02)
        lo, hi = sorted((s * 0.64, s * 0.735))
        b(paint, lo, hi, -0.52, -0.40, 1.12, 1.69)
    for v in (-1.35, 1.25):
        for s in (-1, 1):
            u = s * 0.74
            F.wheel(P, m, *((x + u, y + d[1] * v) if d[0] == 0 else (x + d[0] * v, y + u)), 0.38, 0.2, "x" if d[0] == 0 else "y", hub="goods1" if "goods1" in m else "hub")


# ---------- 看板 ----------
def drop(k, mt, side, p, a, z, h, d0, d1):
    """油のしずくの印（どの会社の物でもない、ただの形）。z は下端、h は高さ"""
    r = h * 0.34
    pts = [(a + r * math.sin(rad(q)), z + r - r * math.cos(rad(q))) for q in range(-125, 126, 25)] + [(a, z + h)]
    k.prism(mt, side, p, pts, d0, d1)


# ---------- 地面の斑・囲い ----------
def patch(k, mt, x, y, rx, ry, seed, z=0.012, S=1e9, n=30, S2=None):
    """縁の崩れた丸い斑（草・砂利・油の染み）を地面に敷く。敷地の中だけ"""
    from mathutils import noise
    S2 = S if S2 is None else S2
    pts = []
    for i in range(n):
        a = TAU * i / n
        q = 1 + 0.42 * noise.noise(Vector((math.cos(a) * 1.7 + seed * 5.3, math.sin(a) * 1.7, seed))) + 0.16 * noise.noise(Vector((math.cos(a) * 5 + seed, math.sin(a) * 5, 2.0)))
        pts.append((min(S - 0.02, max(0.02, x + rx * q * math.cos(a))), min(S2 - 0.02, max(0.02, y + ry * q * math.sin(a))), Z0 + z))
    k._raw(mt, [(x, y, Z0 + z)] + pts, [(0, (i + 1) % n + 1, i + 1) for i in range(n)])


def dike(k, x0, x1, y0, y1, h=0.9, t=0.45, mt="concrete"):
    """防油堤（低いコンクリートの囲い）"""
    for b in ((x0, x1, y0, y0 + t), (x0, x1, y1 - t, y1), (x0, x0 + t, y0 + t, y1 - t), (x1 - t, x1, y0 + t, y1 - t)):
        k.box(mt, *b, Z0, Z0 + h)


def fence(k, pts, h=1.9, gap=3.6, mt="frame"):
    """敷地の柵（上の横材と柱だけ。網は 1px 未満なので省く）"""
    rail(k, [(x, y, Z0) for x, y in pts], h=h, gap=gap, t=0.16, mt=mt)


def shed(k, x0, x1, y0, y1, h, rise, wall="wall_c", roof="roof", axis="x", snow=True):
    """切妻の小さな建物（壁と、軒の出る 2 枚の屋根）。棟は axis の向き"""
    k.box("concrete", x0 - 0.08, x1 + 0.08, y0 - 0.08, y1 + 0.08, Z0, Z0 + 0.3)
    k.box(wall, x0, x1, y0, y1, Z0 + 0.25, Z0 + h)
    o, t, z = 0.45, 0.2, Z0 + h
    if axis == "x":
        ym = (y0 + y1) / 2
        for x in (x0, x1 - 0.2):
            k.convex(wall, [(xx, yy, zz) for xx in (x, x + 0.2) for yy, zz in ((y0, z), (y1, z), (ym, z + rise))], [(0, 1, 2), (3, 4, 5), (0, 1, 4, 3), (1, 2, 5, 4), (2, 0, 3, 5)])
        lay = [(roof, 0.0, t, 0.0)] + ([("snow", t, t + 0.16, 0.07)] if snow and "snow" in k.m else [])
        for mt, n0, n1, e in lay:
            for yo, s in ((y0 - o, -1), (y1 + o, 1)):
                dz = rise * o / ((y1 - y0) / 2)
                q = [(yo - s * e, z - dz + n0 + (rise * e / ((y1 - y0) / 2))), (ym, z + rise + n0), (ym, z + rise + n1), (yo - s * e, z - dz + n1 + (rise * e / ((y1 - y0) / 2)))]
                k.convex(mt, [(xx, yy, zz) for xx in (x0 - o + e, x1 + o - e) for yy, zz in q], F.QUADS)
        if roof == "roof" and "snow" not in k.m:
            k.box("trim", x0 - o - 0.03, x1 + o + 0.03, ym - 0.2, ym + 0.2, z + rise + 0.1, z + rise + 0.28)
    else:
        xm = (x0 + x1) / 2
        for y in (y0, y1 - 0.2):
            k.convex(wall, [(xx, yy, zz) for yy in (y, y + 0.2) for xx, zz in ((x0, z), (x1, z), (xm, z + rise))], [(0, 1, 2), (3, 4, 5), (0, 1, 4, 3), (1, 2, 5, 4), (2, 0, 3, 5)])
        lay = [(roof, 0.0, t, 0.0)] + ([("snow", t, t + 0.16, 0.07)] if snow and "snow" in k.m else [])
        for mt, n0, n1, e in lay:
            for xo, s in ((x0 - o, -1), (x1 + o, 1)):
                dz = rise * o / ((x1 - x0) / 2)
                q = [(xo - s * e, z - dz + n0 + (rise * e / ((x1 - x0) / 2))), (xm, z + rise + n0), (xm, z + rise + n1), (xo - s * e, z - dz + n1 + (rise * e / ((x1 - x0) / 2)))]
                k.convex(mt, [(xx, yy, zz) for yy in (y0 - o + e, y1 + o - e) for xx, zz in q], F.QUADS)
        if roof == "roof" and "snow" not in k.m:
            k.box("trim", xm - 0.2, xm + 0.2, y0 - o - 0.03, y1 + o + 0.03, z + rise + 0.1, z + rise + 0.28)


# ---------- 掘削のやぐら・接触分解装置・貨車（案 B） ----------
def derrick(k, x, y, b=7.4, h=25.0, top=1.9, zf=2.2, mt="post"):
    """木の掘削やぐら: 4 本の脚・段ごとの横材と筋かい・頂の台・床の小屋の板・中に立てた管"""
    H = h - zf

    def leg(sx, sy, t):
        q = b / 2 + (top / 2 - b / 2) * t
        return (x + sx * q, y + sy * q, Z0 + zf + H * t)
    k.box("trunk", x - b / 2 - 1.1, x + b / 2 + 1.1, y - b / 2 - 1.1, y + b / 2 + 1.1, Z0 + zf - 0.4, Z0 + zf)
    for sx in (-1, 0, 1):
        for sy in (-1, 0, 1):
            k.box("trunk", x + sx * b / 2 - 0.25, x + sx * b / 2 + 0.25, y + sy * b / 2 - 0.25, y + sy * b / 2 + 0.25, Z0, Z0 + zf - 0.4)
    for sx in (-1, 1):
        for sy in (-1, 1):
            k.bar(mt, leg(sx, sy, 0), leg(sx, sy, 1), 0.46)
    # 段の高さは上ほど詰める
    ts, n = [0.0], 6
    for i in range(n):
        ts.append(ts[-1] + (1.24 - 0.08 * i))
    ts = [v / ts[-1] for v in ts]
    for i, t in enumerate(ts[1:], 1):
        t0 = ts[i - 1]
        for (a, c) in (((-1, 1), (1, 1)), ((1, 1), (1, -1)), ((1, -1), (-1, -1)), ((-1, -1), (-1, 1))):
            k.bar(mt, leg(*a, t), leg(*c, t), 0.30)
            k.bar("crate", leg(*a, t0), leg(*c, t), 0.19)
            k.bar("crate", leg(*c, t0), leg(*a, t), 0.19)
    z1 = Z0 + h
    q = top / 2 + 0.75
    k.box("trunk", x - q, x + q, y - q, y + q, z1, z1 + 0.24)
    k.cap(x - q, x + q, y - q, y + q, z1 + 0.24, 0.12)
    rail(k, [(x - q + 0.1, y + q - 0.1, z1 + 0.24), (x + q - 0.1, y + q - 0.1, z1 + 0.24), (x + q - 0.1, y - q + 0.1, z1 + 0.24)], h=1.0, gap=2, mt="crate")
    k.lathe("wire", (x, y - 0.12, z1 + 0.95), ((0.0, 0.0), (0.72, 0.0), (0.72, 0.24), (0.0, 0.24)), axis="y", n=20)       # 滑車
    k.box("frame", x - 0.16, x + 0.16, y - 0.4, y + 0.4, z1 + 0.2, z1 + 1.1)
    for i in range(5):                        # 立てた管の束
        k.bar("pipe", (x - 1.6 + 0.32 * i, y - 1.9, Z0 + zf), (x - 0.7 + 0.12 * i, y - 0.9, Z0 + zf + H * 0.58), 0.2)
    k.bar("wire", (x, y, Z0 + zf), (x, y, z1), 0.14)
    k.box("weight", x - 0.42, x + 0.42, y - 0.42, y + 0.42, Z0 + zf + H * 0.36, Z0 + zf + H * 0.36 + 1.5)          # つり下げた滑車の箱
    # 床の周りの、風よけの板（下の段だけ。前の 2 面）
    for side, p in (("+y", y + b / 2 + 0.28), ("+x", x + b / 2 + 0.28)):
        c = x if side == "+y" else y
        for i in range(10):
            a = c - b / 2 + b * i / 10
            k.wall("crate" if i % 2 else "post", side, p, a, a + b / 10 - 0.03, 0.0, 0.1, Z0 + zf, Z0 + zf + (2.5 if i not in (6, 7) else 0.0) + 0.05)


def stave_tank(k, x, y, r, h):
    """木の桶のタンク（縦の板と鉄のたが、平らな円すいの板屋根）"""
    z1 = Z0 + 0.5 + h
    k.box("trunk", x - r * 0.8, x + r * 0.8, y - r * 0.8, y + r * 0.8, Z0, Z0 + 0.5)
    n = 36
    for i in range(n):
        a = 360 * (i + 0.5) / n
        w = math.pi * r / n
        k.rbox(("crate", "post", "crate")[i % 3], x, y, a, r - 0.22, r + (0.02 if i % 2 else 0.0), -w, w, Z0 + 0.5, z1)
    for i in range(5):
        z = Z0 + 0.9 + (h - 0.8) * (i / 4) ** 1.25
        k.lathe("wire", (x, y, 0), ((r + 0.01, z - 0.08), (r + 0.08, z - 0.07), (r + 0.08, z + 0.07), (r + 0.01, z + 0.08)), n=36)
    k.lathe("post", (x, y, 0), ((r + 0.22, z1 - 0.05), (r + 0.22, z1 + 0.12), (0.4, z1 + r * 0.26), (0.0, z1 + r * 0.26)), n=18)
    if "snow" in k.m:
        k.lathe("snow", (x, y, 0), ((r + 0.12, z1 + 0.12), (r + 0.02, z1 + 0.28), (0.4, z1 + r * 0.26 + 0.17), (0.0, z1 + r * 0.26 + 0.18)), n=18)
    ladder(k, x, y, 62, r, Z0 + 0.4, z1 + 0.5, mt="crate")


def cracker(k, x, y, w=11.0, h=27.0):
    """接触分解装置: 鋼の骨組みの中の太い再生塔と細い反応塔、床と階段、2 本をつなぐ太い曲がり管。(x, y) は北の角"""
    k.box("concrete", x - 0.6, x + w + 0.6, y - 0.6, y + w + 0.6, Z0, Z0 + 0.35)
    lv = (6.0, 11.0, 16.0, 21.0)
    for px in (x + 0.3, x + w / 2, x + w - 0.3):
        for py in (y + 0.3, y + w - 0.3):
            k.box("frame", px - 0.24, px + 0.24, py - 0.24, py + 0.24, Z0 + 0.3, Z0 + (lv[-1] if px < x + w - 1 else lv[-2]))
    for i, z in enumerate(lv):
        x1 = x + w if i < 3 else x + w / 2 + 0.3
        for py in (y + 0.3, y + w - 0.3):
            k.box("frame", x, x1, py - 0.16, py + 0.16, Z0 + z - 0.42, Z0 + z - 0.1)
        for px in (x + 0.3, x + w / 2, x1 - 0.3):
            k.box("frame", px - 0.16, px + 0.16, y, y + w, Z0 + z - 0.42, Z0 + z - 0.1)
        k.box("deck", x - 0.3, x1 + 0.3, y + w - 2.2, y + w + 0.4, Z0 + z - 0.1, Z0 + z + 0.04)
        k.box("deck", x1 - 1.6, x1 + 0.3, y - 0.3, y + w - 2.2, Z0 + z - 0.1, Z0 + z + 0.04)
        rail(k, [(x - 0.25, y + w + 0.35, Z0 + z), (x1 + 0.25, y + w + 0.35, Z0 + z), (x1 + 0.25, y - 0.25, Z0 + z)], gap=2.7)
        lamp(k, x + 2.4 + 3.0 * (i % 2), y + w + 0.45, Z0 + z - 0.35)
    for z0, z1 in zip((0.0,) + lv, lv):          # 折り返しの階段（前の面）
        k.bar("deck", (x + 1.0, y + w + 0.9, Z0 + z0 + 0.1), (x + w / 2 - 0.6, y + w + 0.9, Z0 + z1 - 0.1), 0.9, 0.2)
        k.bar("guard", (x + 1.0, y + w + 1.32, Z0 + z0 + 1.15), (x + w / 2 - 0.6, y + w + 1.32, Z0 + z1 + 0.95), 0.13)
    # 再生塔（太い）と反応塔（細い）
    ax, ay = x + 3.4, y + 4.6
    k.lathe("clad", (ax, ay, Z0), ((0.8, 3.2), (2.7, 6.4), (2.7, 15.2), (3.0, 16.6), (3.0, 22.4), (2.6, 23.9), (1.5, 24.8), (0.0, 25.1)), n=34)
    for z in (8.8, 12.2, 16.9, 19.6, 22.2):
        q = 3.0 if z > 16 else 2.7
        k.lathe("clad_seam", (ax, ay, Z0 + z), ((q, -0.09), (q + 0.05, -0.07), (q + 0.05, 0.07), (q, 0.09)), n=34)
    bx_, by_ = x + 8.6, y + 5.0
    k.lathe("ball", (bx_, by_, Z0), ((0.5, 4.6), (1.5, 7.2), (1.5, 17.0), (1.2, 18.0), (0.6, 18.5), (0.0, 18.6)), n=26)
    for z in (9.6, 13.0, 16.4):
        k.lathe("clad_seam", (bx_, by_, Z0 + z), ((1.5, -0.08), (1.55, -0.06), (1.55, 0.06), (1.5, 0.08)), n=26)
    k.tube("clad", ((ax, ay, Z0 + 3.4), (ax, ay, Z0 + 1.6), (bx_, by_, Z0 + 1.9), (bx_, by_, Z0 + 4.8)), 0.55, 14, bend=1.3)
    k.tube("ball", ((bx_, by_, Z0 + 18.3), (bx_, by_, Z0 + 20.4), (ax + 1.5, ay + 0.2, Z0 + 20.4)), 0.5, 14, bend=1.2)
    k.tube("clad", ((ax, ay, Z0 + 24.8), (ax, ay, Z0 + h), (x - 1.2, ay, Z0 + h), (x - 1.2, ay, Z0 + 0.4)), 0.62, 14, bend=1.4)
    beacon(k, ax + 0.45, ay + 0.45, Z0 + h + 0.72)


def flare(k, x, y, h=30.0):
    """余ったガスを燃やす塔: 細い管と、三角の骨組み（炎は描かない。昼に目立つ点になるため）"""
    k.box("coping", x - 1.6, x + 1.6, y - 1.6, y + 1.6, Z0, Z0 + 0.4)
    legs = [(math.cos(rad(a)), math.sin(rad(a))) for a in (45, 165, 285)]
    for c, s in legs:
        k.bar("frame", (x + 1.4 * c, y + 1.4 * s, Z0 + 0.3), (x + 0.55 * c, y + 0.55 * s, Z0 + h * 0.86), 0.24)
    for i in range(7):
        t = i / 7
        q, z = 1.4 - 0.85 * t, Z0 + 0.6 + (h * 0.86 - 0.8) * t
        for a, b in zip(legs, legs[1:] + legs[:1]):
            k.bar("frame", (x + q * a[0], y + q * a[1], z), (x + q * b[0], y + q * b[1], z), 0.18)
    k.rod("clad", x, y, Z0 + 0.4, Z0 + h - 1.6, 0.42, n=16)
    k.lathe("deck", (x, y, Z0 + h - 1.7), ((0.44, 0.0), (0.62, 0.3), (0.62, 1.5), (0.44, 1.7), (0.3, 1.7), (0.3, 1.2), (0.0, 1.2)), n=18)
    beacon(k, x + 0.42, y + 0.42, Z0 + h * 0.6)


def track(k, x, y0, y1, gauge=1.5):
    """敷地の中の線路（y の向き）: 砂利の床・まくらぎ・レール"""
    k.frustum("gravel", (x - 1.9, x + 1.9, y0, y1), Z0, (x - 1.6, x + 1.6, y0, y1), Z0 + 0.16)
    n = round((y1 - y0) / 0.75)
    for i in range(n):
        y = y0 + (y1 - y0) * (i + 0.5) / n
        k.box("trunk", x - 1.25, x + 1.25, y - 0.14, y + 0.14, Z0 + 0.1, Z0 + 0.24)
    for s in (-1, 1):
        k.box("rust", x + s * gauge / 2 - 0.09, x + s * gauge / 2 + 0.09, y0, y1, Z0 + 0.24, Z0 + 0.38)


def wagon(k, x, y, mt="wire", L=11.6):
    """敷地に止めたタンク車（y の向き。実物の大きさ）"""
    z = Z0 + 0.38
    y0, y1 = y - L / 2, y + L / 2
    k.box("deck", x - 1.2, x + 1.2, y0, y1, z + 0.82, z + 1.1)
    for c in (y0 + 2.1, y1 - 2.1):
        k.box("wire", x - 1.0, x + 1.0, c - 1.35, c + 1.35, z + 0.42, z + 0.8)
        for d in (-0.85, 0.85):
            for s in (-1, 1):
                k.lathe("clad_seam", (x + s * 0.8 - 0.07, c + d, z + 0.42), ((0.0, 0.0), (0.42, 0.0), (0.42, 0.14), (0.0, 0.14)), axis="x", n=16)
    r, l0 = 1.12, y0 + 0.5
    Lt = L - 1.0
    k.lathe(mt, (x, l0, z + 2.2), ((0.0, 0.0), (0.7, 0.08), (1.0, 0.25), (r, 0.55), (r, Lt - 0.55), (1.0, Lt - 0.25), (0.7, Lt - 0.08), (0.0, Lt)), axis="y", n=26)
    for t in (0.75, Lt * 0.36, Lt * 0.64, Lt - 0.75):
        k.lathe("clad_seam", (x, l0, z + 2.2), ((r, t - 0.07), (r + 0.04, t - 0.06), (r + 0.04, t + 0.06), (r, t + 0.07)), axis="y", n=26)
    k.drum(mt, x, y, z + 3.1, z + 3.75, 0.62, n=20)
    k.box("deck", x - 0.95, x + 0.95, y - 1.4, y - 0.68, z + 3.0, z + 3.1)
    k.box("deck", x - 0.95, x + 0.95, y + 0.68, y + 1.4, z + 3.0, z + 3.1)
    if "snow" in k.m:
        k.lathe("snow", (x, y, z + 3.74), ((0.56, 0.0), (0.48, 0.12), (0.0, 0.14)), n=18)
