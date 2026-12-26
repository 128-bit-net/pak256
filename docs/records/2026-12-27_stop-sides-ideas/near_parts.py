"""手前の待合室の案（#1315）の、Blender のモデルが共有する部品。MIT License。bpy の中だけで読み込む。

今の停留所の部品（objects/station/blender/parts_station.py）をそのまま使い、待合室を道の手前の側（c > 0）に置く。座標は今の部品と同じ
（a = 道に沿う向き、c = 直交する向き。升の中心からの m。+c が画面の手前）。
手前の待合室はカメラに背を向ける。道の側（-c）が開き、見えるのは屋根と、道と反対の側の面。
歩道より高い物は、どれも縁石の線（c = 9.0）の外・升の中（c = 13.2 まで）に収める（check_space が見る。はみ出すと描かずに止まる）。
"""
import math
import os
import sys

import bmesh
import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "..", "objects", "station", "blender"))
import parts_station as PS  # noqa: E402
from common import G, mat  # noqa: E402
from parts import bmat, mesh_obj  # noqa: E402

SN = PS.SN
T, WZ = PS.T, PS.WZ
KERB, EDGE = 9.0, 13.2                     # 縁石の線と、升の手前の端
BUS_HALF = 5.3                             # バス停の屋根の沿う向きの半長（今の物と同じ）
TRAM_ROOFS = ((-9.504, -2.904), (2.904, 9.504))   # 路面電車の停留所の屋根 2 つ（今の物と同じ）
SIGN_C = 11.9                              # 標識の柱の c。丸板の上の端（高さ 3.85m）が、画面で手前の車線の車両に掛からない所
FRONTS = tuple(f"f{i}" for i in range(8))
BACKS = tuple(f"b{i}" for i in range(8))


def clear_glass(name, color, alpha):
    """透けるガラス。後ろのベンチと歩道が見える（後ろは必ず歩道なので、縮めた絵に半透明は残らない）。"""
    m = mat(name, color, rough=0.12, spec=0.5)
    b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    b.inputs["Alpha"].default_value = alpha
    return m


class Near(PS.Scene):
    """1 つの変種の場面。手前の側の歩道に物を置く。"""

    def __init__(self, variant):
        super().__init__(variant)
        self.M.update(
            post=mat("n_post", (0.13, 0.14, 0.155), rough=0.5, spec=0.4),
            bench=mat("n_bench", (0.46, 0.25, 0.10), rough=0.7),
            pane=clear_glass("n_pane", (0.34, 0.47, 0.56), 0.30),
            coping=mat("n_coping", (0.52, 0.51, 0.46), rough=0.9, spec=0.15),
            soil=mat("n_soil", (0.12, 0.085, 0.055), rough=0.95),
            leaf0=bmat("n_leaf0", (0.095, 0.185, 0.050), self.P, rough=0.9, spec=0.12, noise=(1.6, 0.22), bump=(5, 0.6)),
            leaf1=bmat("n_leaf1", (0.13, 0.24, 0.062), self.P, rough=0.9, spec=0.12, noise=(1.6, 0.22), bump=(5, 0.6)),
            flower_r=mat("n_flower_r", (0.58, 0.09, 0.09), rough=0.9),
            flower_y=mat("n_flower_y", (0.72, 0.55, 0.16), rough=0.9),
            map_blue=mat("n_map_blue", (0.10, 0.24, 0.42), rough=0.6),
            map_green=mat("n_map_green", (0.16, 0.34, 0.12), rough=0.6),
        )
        self._n = 0

    # ---- 歩道 ----
    def low_walk(self, far=False, bank=1.6):
        """低い歩道。今の停留所の手前の歩道（端の縁 0.05m）と同じ。far なら奥の側に置く。bank は寄せた雪の幅。"""
        c0, c1 = (-EDGE, -KERB) if far else (KERB, EDGE)
        a0, a1 = self.walk(c0, c1, WZ, "hi" if far else "lo", 0.05, "walk_low")
        PS.joints(self, *((c0, c1 - 0.3) if far else (c0 + 0.3, c1)), WZ, a0, a1)
        PS.walk_snow(self, a0, a1, c0, c1, WZ, 0.05, -1 if far else 1, bank)

    # ---- 待合室の部品 ----
    def posts(self, aa, cc, top, r=0.09):
        for a in aa:
            for c in cc:
                self.B(a - r, a + r, c - r, c + r, WZ, top, self.M["post"], name="post")
                self.B(a - r - 0.07, a + r + 0.07, c - r - 0.07, c + r + 0.07, WZ, WZ + 0.06, self.M["steel_lt"], name="base")

    def seat(self, a, c, half=1.3):
        """道を向いたベンチ。背もたれ（板 2 枚）がカメラの側に来る。"""
        M = self.M
        self.B(a - half, a + half, c - 0.30, c + 0.24, WZ + 0.42, WZ + 0.52, M["bench"], name="seat")
        for z0, z1 in ((0.60, 0.80), (0.88, 1.10)):
            self.B(a - half, a + half, c + 0.26, c + 0.36, WZ + z0, WZ + z1, M["bench"], name="slat")
        for d in (-half + 0.25, half - 0.25):
            self.B(a + d - 0.07, a + d + 0.07, c - 0.22, c + 0.25, WZ, WZ + 0.42, M["steel"], name="leg")
            self.B(a + d - 0.05, a + d + 0.05, c + 0.22, c + 0.27, WZ + 0.42, WZ + 1.05, M["steel"], name="arm")

    def map_board(self, a, c, z0, z1, half, legs=True):
        """案内の板。カメラの側の面に、淡い地と、地図の色の面（字は無い）。"""
        M = self.M
        if legs:
            for d in (-half + 0.1, half - 0.1):
                self.B(a + d - 0.08, a + d + 0.08, c - 0.08, c + 0.08, WZ, z1, M["post"], name="mapleg")
        self.B(a - half, a + half, c - 0.10, c + 0.10, z0, z1, M["post"], name="mapframe")
        self.B(a - half + 0.12, a + half - 0.12, c + 0.10, c + 0.12, z0 + 0.11, z1 - 0.11, M["white"], name="mapface")
        self.B(a - half + 0.26, a - 0.02, c + 0.12, c + 0.135, z0 + 0.24, z1 - 0.24, M["map_green"], name="mapland")
        self.B(a + 0.16, a + half - 0.26, c + 0.12, c + 0.135, z0 + 0.24, z0 + 0.24 + (z1 - z0 - 0.48) * 0.55, M["map_blue"], name="mapsea")

    def glass_wall(self, a0, a1, c, z0, z1, panes):
        """道と反対の側のガラスの壁（腰板・枠・方立）。"""
        M = self.M
        self.B(a0, a1, c - 0.07, c + 0.07, WZ, z0, M["steel_lt"], name="kick")
        self.B(a0, a1, c - 0.03, c + 0.03, z0, z1, M["pane"], name="pane")
        self.B(a0, a1, c - 0.07, c + 0.07, z1, z1 + 0.12, M["post"], name="rail")
        for k in range(1, panes):
            a = a0 + (a1 - a0) * k / panes
            self.B(a - 0.06, a + 0.06, c - 0.06, c + 0.06, z0, z1, M["post"], name="mullion")

    def glass_end(self, a, c0, c1, z0, z1):
        M = self.M
        self.B(a - 0.05, a + 0.05, c0, c1, WZ, z0, M["steel_lt"], name="kick_end")
        self.B(a - 0.03, a + 0.03, c0, c1, z0, z1, M["pane"], name="pane_end")

    def leaf(self, a, c, z, r, h):
        """葉のかたまり（駅の植え込みの株 = objects/station/rail_stops/blender/parts_variants.py と同じ形）。"""
        self._n += 1
        k = self._n
        o = mesh_obj("leaf", [], [], self.M[f"leaf{k % 2}"], self.P)
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=3, radius=1.0)
        for v in bm.verts:
            q = 1 + 0.10 * math.sin(5 * v.co.x + k) * math.sin(6 * v.co.y + 2 * k) + 0.07 * math.sin(9 * v.co.z + 3 * k)
            v.co = (v.co.x * r * q, v.co.y * r * q, v.co.z * h / 2 * q)
        bm.to_mesh(o.data)
        bm.free()
        x, y = self.spot(a, c)
        o.location = G(x, y, z + h * 0.42)
        for p in o.data.polygons:
            p.use_smooth = True
        if self.snow:
            for i in range(2):
                m = self.M[f"leaf{i}"]
                if "snowed" not in m:
                    m["snowed"] = 1
                    SN.dust(m, self.P, ((-20.0, 0.62), (20.0, 0.62)))

    def planter(self, a0, a1, c0=12.0, c1=13.0):
        """縁のある植え込み（低い株と、カメラの側の花）。"""
        M = self.M
        self.B(a0, a1, c0, c1, WZ, WZ + 0.42, M["coping"], bevel=0.04, name="planter")
        self.B(a0 + 0.16, a1 - 0.16, c0 + 0.16, c1 - 0.16, WZ + 0.42, WZ + 0.46, M["soil"], name="soil")
        n = max(2, round((a1 - a0) / 0.8))
        if not self.snow:                      # 花は 3px より大きいかたまりにする（1px の点を散らさない）
            m = max(1, round((a1 - a0) / 1.7))
            for k in range(m):
                a = a0 + (a1 - a0) * (k + 0.5) / m
                self.B(a - 0.42, a + 0.42, c1 - 0.42, c1 - 0.10, WZ + 0.44, WZ + 0.84, M["flower_y" if k % 2 else "flower_r"], bevel=0.12, name="flower")
        for k in range(n):
            a = a0 + 0.1 + (a1 - a0 - 0.2) * (k + 0.5) / n
            self.leaf(a, (c0 + c1) / 2 - 0.14, WZ + 0.40, 0.46, 0.80)

    def bin(self, a, c):
        self.B(a - 0.26, a + 0.26, c - 0.24, c + 0.24, WZ, WZ + 0.9, self.M["steel_lt"], bevel=0.04, name="bin")
        self.B(a - 0.30, a + 0.30, c - 0.28, c + 0.28, WZ + 0.9, WZ + 1.0, self.M["dark"], name="binlid")
        self.cap(a - 0.30, a + 0.30, c - 0.28, c + 0.28, WZ + 1.0)

    def sign(self, a, tram=False):
        """停留所の標識（今の物と同じ部品。バスは赤、路面電車は緑）。"""
        PS.sign_post(self, a, SIGN_C, WZ, self.M["green" if tram else "red"], self.M["white"])

    # ---- 確かめ ----
    def finish(self):
        """歩道の上の物が、縁石の線の内側と升の外へ出ていれば、描かずに止める。"""
        bpy.context.view_layer.update()
        bad = set()
        for o in bpy.data.objects:
            if o.type != "MESH" or not o.data.vertices:
                continue
            co = [o.matrix_world @ v.co for v in o.data.vertices]
            c = [v.x if self.axis == "NS" else -v.y for v in co]
            a = [-v.y if self.axis == "NS" else v.x for v in co]
            lo, hi = (min(c), max(c)) if max(c) > 0 else (-max(c), -min(c))
            if lo < KERB - 1e-4 or hi > EDGE + 1e-4 or min(a) < -T - 1e-4 or max(a) > T + self.lap + 1e-4:
                bad.add(o.name.split(".")[0])
        if bad:
            raise RuntimeError(f"縁石の線の内側か升の外へ出る物がある（向き {self.i}）: {sorted(bad)}")
        return self.P


# ---------------------------------------------------------------- 待合室の 3 案（a0〜a1 は屋根の沿う向きの範囲）

def shelter_a(s, a0, a1, inset=0.6):
    """案 A（今と対の形）: 屋根は今の物と同じ高さ 2.9m・奥行き 3.0m。道と反対の側と両端がガラスの壁。"""
    c0, c1 = 9.7, 12.7
    p0, p1, back, front = a0 + inset, a1 - inset, c1 - 0.4, c0 + 0.4
    s.posts((p0, p1), (front, back), PS.RZ0)
    PS.player_roof(s, a0, a1, c0, c1, PS.RZ0, PS.RZ1)
    s.glass_wall(p0, p1, back, WZ + 0.5, PS.RZ0 - 0.32, 5 if a1 - a0 > 8 else 3)
    for a in (p0, p1):
        s.glass_end(a, front, back, WZ + 0.5, PS.RZ0 - 0.2)
    mid, wide = (p0 + p1) / 2, a1 - a0 > 8
    for a in ((mid - 2.4, mid + 1.6) if wide else (mid - 0.9,)):
        s.seat(a, back - 0.9)
    s.map_board(p1 - (1.25 if wide else 1.0), back + 0.02, WZ + 0.75, WZ + 1.9, 0.75 if wide else 0.7, legs=False)


def shelter_b(s, a0, a1, inset=0.6):
    """案 B（低く浅い形）: 屋根の上端 2.55m・奥行き 1.9m で、升の外の縁へ寄せる。柱は外の 1 列、腰の高さの板の壁。"""
    c0, c1, z0, z1 = 11.15, 13.05, 2.3, 2.55
    p0, p1, back = a0 + inset, a1 - inset, c1 - 0.35
    n = 3 if a1 - a0 > 8 else 2
    aa = [p0 + (p1 - p0) * k / (n - 1) for k in range(n)]
    s.posts(aa, (back,), z0)
    for a in aa:                               # 屋根を支える腕
        s.B(a - 0.07, a + 0.07, c0 + 0.35, back, z0 - 0.18, z0 - 0.02, s.M["post"], name="arm")
    PS.player_roof(s, a0, a1, c0, c1, z0, z1)
    s.B(p0, p1, back - 0.05, back + 0.05, WZ + 0.25, WZ + 1.0, s.M["bench"], name="board")      # 腰の高さの板の壁（細い板を並べると、縮めたときに市松の点になる）
    s.B(p0, p1, back - 0.08, back + 0.08, WZ + 1.0, WZ + 1.14, s.M["post"], name="board_rail")
    for k in range(n - 1):
        s.seat((aa[k] + aa[k + 1]) / 2, back - 0.75, 1.3)


def shelter_c(s, a0, a1, inset=0.75):
    """案 C（壁の無い形）: 屋根は今の物と同じ高さ・奥行き。壁を置かず、屋根の下のベンチと、案内の板が見える。"""
    c0, c1 = 9.7, 12.7
    p0, p1, front, back = a0 + inset, a1 - inset, c0 + 0.5, c1 - 0.55
    s.posts((p0, p1), (front, back), PS.RZ0, r=0.11)
    for a in (p0, p1):
        s.B(a - 0.08, a + 0.08, front, back, PS.RZ0 - 0.24, PS.RZ0 - 0.07, s.M["post"], name="beam")
    PS.player_roof(s, a0, a1, c0, c1, PS.RZ0, PS.RZ1)
    mid = (p0 + p1) / 2
    if a1 - a0 > 8:
        s.map_board(mid, back, WZ + 0.65, WZ + 1.95, 0.95)
        for a in (mid - 2.55, mid + 2.55):
            s.seat(a, back - 0.75, 1.15)
    else:
        s.seat(mid, back - 0.75, 1.5)


SHELTERS = {"a": shelter_a, "b": shelter_b, "c": shelter_c}


def bus_front(variant, kind):
    """バス停の手前の絵: 歩道・待合室・標識・ごみ箱・植え込み。標識は、奥の待合室の標識と点対称の側（a の大きい端の側）。"""
    s = Near(variant)
    s.low_walk(bank=0.95)
    SHELTERS[kind](s, -BUS_HALF, BUS_HALF)
    s.sign(8.7)
    s.bin(6.5, 12.3)
    s.planter(-10.2, -6.6)
    return s.finish()


def tram_front(variant, kind):
    """路面電車の停留所の手前の絵: 待合室 2 つと、間の緑の標識。沿う向きの範囲は今の物と同じで、架線の柱の列（a = -11.5）を空ける。"""
    s = Near(variant)
    s.low_walk(bank=0.95)
    for a0, a1 in TRAM_ROOFS:
        SHELTERS[kind](s, a0, a1)
    s.sign(1.0, tram=True)
    s.planter(-2.4, -0.2)
    return s.finish()


def far_low_back(variant):
    """待合室が手前のときの奥の絵: 今の手前と同じ低い歩道を、奥の側に置く。バス停と路面電車の停留所で同じ。"""
    s = Near(variant)
    s.low_walk(far=True)
    return s.finish()
