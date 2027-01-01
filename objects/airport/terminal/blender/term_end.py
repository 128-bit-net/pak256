"""空港のターミナルの車寄せの端の部品（1×1。建物は無い。#1692）: 歩道・車道・植え込みを丸く閉じ、棟の並びの端で車寄せが途切れないようにする。MIT License。bpy の中だけで読み込む。
sg = 端の向き（モデルの x。+1 = 左端、-1 = 右端。左右は道の側から建物を見たときの向き）。u = 棟の側の辺からの距離（0〜26.4）。
"""
import math

import bpy

from common import G
from parts import _make_consistent
import parts_term as P

T = P.T
W0, L0, L1 = P.WALK0, P.LANE0, P.LANE1


def arc(cx, cy, r, a0, a1, n=28):
    return [(cx + r * math.cos(math.radians(a0 + (a1 - a0) * i / n)), cy + r * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]

def seam_mat(winter):
    name = "t_seam_snow" if winter else "t_seam"
    m = bpy.data.materials.get(name)
    if m is None:
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        nt = m.node_tree
        nt.nodes.clear()
        em = nt.nodes.new("ShaderNodeEmission")
        em.inputs["Color"].default_value = (0.70, 0.72, 0.75, 1.0) if winter else (0.41, 0.40, 0.37, 1.0)
        nt.links.new(em.outputs["Emission"], nt.nodes.new("ShaderNodeOutputMaterial").inputs["Surface"])
    return m


class End:
    """左右の部品は x の符号だけが違う。"""
    def __init__(self, s, sg):
        self.s, self.sg = s, sg
    def xy(self, pts):
        pts = [(self.sg * (u - T), y) for u, y in pts]
        return pts if self.sg > 0 else pts[::-1]
    def slab(self, pts, z0, z1, m, name):
        pts = self.xy(pts); n = len(pts)
        v = [G(x, y, z) for z in (z0, z1) for x, y in pts]
        f = [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
        o = P.mesh_obj(name, v, f, self.s.m[m], self.s.P); _make_consistent(o)
        # ウイングの側の辺の側面は隣の升の上に 1 画素はみ出て、影で暗い点線になる。舗装の色を自分で出す面にする
        o.data.materials.append(seam_mat(self.s.winter))
        seam = self.x(0.0)
        for i in range(n):
            if abs(pts[i][0] - seam) < 1e-6 and abs(pts[(i + 1) % n][0] - seam) < 1e-6:
                o.data.polygons[2 + i].material_index = len(o.data.materials) - 1
        return o
    def sheet(self, pts, z, m):
        o = P.mesh_obj("gnd_" + m, [G(x, y, z) for x, y in self.xy(pts)], [tuple(range(len(pts)))], self.s.m[m], self.s.P)
        if o.data.polygons[0].normal.z < 0:
            o.data.flip_normals()
        return o
    def box(self, u0, u1, y0, y1, z0, z1, m, **k):
        a, b = sorted((self.sg * (u0 - T), self.sg * (u1 - T)))
        return self.s.b(a, b, y0, y1, z0, z1, m, **k)
    def x(self, u):
        return self.sg * (u - T)
    def span(self, u0, u1):
        return sorted((self.x(u0), self.x(u1)))

def offset(line, d):
    """折れ線を左へ d ずらす。"""
    out = []
    for i, (x, y) in enumerate(line):
        a, b = line[max(0, i - 1)], line[min(len(line) - 1, i + 1)]
        dx, dy = b[0] - a[0], b[1] - a[1]; L = math.hypot(dx, dy)
        out.append((x - dy / L * d, y + dx / L * d))
    return out

def band(e, line, d0, d1, z0, z1, m, name):
    """折れ線に沿う帯（d0〜d1 だけ左へ）。z1 が None なら面だけ。"""
    a, b = offset(line, d0), offset(line, d1)
    for i in range(len(line) - 1):
        q = [a[i], a[i + 1], b[i + 1], b[i]]
        if z1 is None: e.sheet(q, z0, m)
        else: e.slab(q, z0, z1, m, name)

E26 = 2 * T


def piece(variant, sg):
    s = P.Term("r2" if variant == "icon" else variant, T)
    e = End(s, sg)
    s.flat(-T, T, -T, T, 0.0, "tpave")
    uc, yc, r, fr = 11.5, L1 + 4.3, 4.3, 2.6              # 回す所（半径 4.3m）。外の縁石はまっすぐ続き、歩道の側へふくらむ
    cy = L0 + fr
    du = math.sqrt((r + fr) ** 2 - (cy - yc) ** 2); uf = uc - du
    t = math.degrees(math.atan2(cy - yc, uf - uc))
    edge = [(0, L1), (uc * 0.5, L1)] + arc(uc, yc, r, -90, t, 60) + arc(uf, cy, fr, t - 180 + 360, 270, 14)[1:] + [(uf * 0.5, L0), (0, L0)]
    e.sheet(edge, 0.02, "lane")
    path = edge[::-1]                                     # 進む向きの左が車道の外
    out = offset(path, 0.3)
    # 高い舗装（歩道と広場）: 車道の外の全部
    top = [p for p in out if p[1] >= L1 - 0.29]
    e.slab([(E26, T), (0, T)] + top + [(uc, L1 - 0.3), (E26, L1 - 0.3)], 0.0, 0.16, "tpave", "walk")
    e.slab([(uc + 7.0, 0.2), (0, 0.2)] + [q for q in top if q[0] <= uc + 9] + [(uc, L1 - 0.3), (uc + 7.0, L1 - 0.3)], 0.0, 0.165, "twalk", "walk")
    band(e, path, 0.0, 0.3, 0.0, 0.18, "tkerb", "kerb")
    band(e, path, -0.55, 0.0, 0.03, None, "gutter", "gutter")
    e.slab([(uc, L1 - 0.3), (E26, L1 - 0.3), (E26, L1), (uc, L1)], 0.0, 0.18, "tkerb", "kerb")
    walkline = [p for p in path if p[1] > L1 + 1.2]
    band(e, walkline, 0.35, 1.05, 0.172, None, "walkband", "wb")

    if not s.winter:
        yc_ = (L0 + L1) / 2
        e.sheet([(3.6, yc_ - 0.18), (6.0, yc_ - 0.18), (6.0, yc_ + 0.18), (3.6, yc_ + 0.18)], 0.036, "stripe")
        e.sheet([(6.0, yc_ - 0.62), (7.4, yc_), (6.0, yc_ + 0.62)], 0.036, "stripe")
        # 停める所の枠は、ウイングから 1 台分だけ続けて終わる
        e.sheet([(0, L0 - 2.7), (3.3, L0 - 2.7), (3.3, L0 - 2.46), (0, L0 - 2.46)], 0.034, "stripe")
        e.sheet([(3.18, L0 - 2.7), (3.42, L0 - 2.7), (3.42, L0 - 0.55), (3.18, L0 - 0.55)], 0.034, "stripe")
    # 道の側の植え込み・木・柵
    for u0, u1, seed in ((0.8, 6.6, 3), (19.6, 25.6, 8)):
        s.g_bed(*e.span(u0, u1), seed)
    s.g_tree(e.x(18.0), 4.8, 1.45, 34)
    s.g_fence(*e.span(7.4, 16.6))
    # 外の側の植え込み（低い株と木 1 本）
    s.planter(*e.span(19.4, 25.4), -9.6, -3.2, 0.0, z=0.45, seed=7)
    s.tree(e.x(22.6), -5.8, 5.2, 1.6, 34)
    # 棟の妻の脇の植え込みの庭と、駐機場の側の柵
    s.planter(*e.span(1.6, 12.4), 3.6, 11.4, 0.0, z=0.45, seed=5)
    for u, y, h, r, seed in ((4.4, 8.6, 6.4, 2.0, 12), (9.8, 6.4, 5.4, 1.7, 27)):
        s.tree(e.x(u), y, h, r, seed)
    s.planter(*e.span(15.4, 25.4), 5.6, 11.4, 0.0, z=0.45, seed=9)
    for u, y, h, r, seed in ((18.0, 9.0, 5.6, 1.75, 41), (23.2, 8.0, 6.2, 1.9, 52)):
        s.tree(e.x(u), y, h, r, seed)
    for u in (17.6, 22.6):
        s.g_bench(e.x(u), 4.2)
    s.lamp(e.x(13.9), 2.0, z=0.16, h=4.2, arms=((0, -1),))
    s.g_fence(*e.span(0.2, 26.2), y=12.7)
    # 隣のウイングの影（写らない箱。ウイングの側の辺の外）
    for y0, y1, z0, z1 in ((P.FY, P.BY, 0.0, P.HW), (P.FY - 5.0, P.FY, 4.0, 4.5)):
        o = e.box(-2 * T, -0.05, y0, y1, z0, z1, "dark", name="ghost")
        o.visible_camera = o.visible_diffuse = o.visible_glossy = False
    # 端の妻の物が 1 つも無いと、妻のための 2 つ目の太陽（parts_term の finish）が全部を照らして、地面がウイングより明るくなる。地面の下の、写らない箱を妻の物にする
    def dummy():
        o = s.b(0.0, 0.1, 0.0, 0.1, -5.0, -4.9, "dark", name="enddummy")
        o.visible_camera = o.visible_diffuse = o.visible_glossy = o.visible_shadow = False
    s.end(dummy)
    return s.finish()
