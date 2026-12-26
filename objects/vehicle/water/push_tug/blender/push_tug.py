"""押し船（pak256_push_tug。はしけを船首で押す動力船。#1277）の Blender モデル。MIT License。

tools/blender/run.py が読む（docs/blender-art.md の「モデルの決まり」）。変種は向きの名前（V.DIRECTIONS の 8 つ）。
描く長さ 9 単位 = 14.85m・幅 6m。**胴の中心は基準点でない**: 船首が基準点より前 7 単位（+11.55m）、船尾が −3.3m。喫水線が z = 0。
割合で書く定数（HOUSE など）は、船首の先（FRONT_X）からの割合。上端は運河のトンネルの口（高さ 8.0m）に収める。
船首の垂直の押し板とゴムの防舷、高い操舵室、左右 2 本の煙突（FUNNEL は 1 本の大きさで、±FUNNEL_Y に置く）で、旅客船・貨物船と見分ける。
"""
import math
import os
import sys

from common import G, box, pivot

import vehicles as V

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "blender"))
import litwin  # noqa: E402
import parts_ship as S  # noqa: E402

CELL = 512
ORIGIN_Y = 320
VARIANTS = ("s", "w", "sw", "se", "n", "e", "ne", "nw")   # V.DIRECTIONS（dat の emptyimage の順）

LENGTH_UNITS = 9
L = LENGTH_UNITS * V.M_PER_UNIT          # 描く長さ（14.85m）
FRONT_X = 7 * V.M_PER_UNIT               # 船首の先（基準点より前 11.55m）
HALF = 3.0                   # width_m 6.0 の半分
HULL_Z = 1.7
HOUSE = (0.27, 0.80, 0.74, 1.7, 3.8)      # 下の船室（船首からの始め・終わりの割合、幅の割合、下、上）
BRIDGE = (0.30, 0.53, 0.60, 3.8, 7.1)     # 操舵室（下は台、上が窓の階）
FUNNEL = (0.61, 0.73, 0.22, 3.8, 6.2)     # 煙突 1 本
FUNNEL_Y = 1.25              # 煙突の横の位置（左右 2 本）
WING_Z = 5.25                # 操舵室の階の床
BOOT_Z = 0.45
PUSH = 0.45                  # 押し板の厚み（船体の前の端は、船首の先からこれだけ後ろ）


class TugHull(S.Hull):
    """前の端の平らな、船尾の丸い船体。b は船体の前の端からの距離"""

    def __init__(self, x_front, length, half, bow_w, corner, **kw):
        super().__init__(length, half, corner, stern=1.0, **kw)
        self.x_front, self.bow_w = x_front, bow_w

    def X(self, b):
        return self.x_front - b

    def hw(self, b):
        return self.bow_w + (self.h - self.bow_w) * math.sin(math.pi / 2 * min(1.0, b / self.bow))

    def plan(self):
        end = self.L - self.r
        pts = [(self.bow * i / 6, self.hw(self.bow * i / 6)) for i in range(7)]
        pts += [(self.bow + (end - self.bow) * i / self.n_side, self.h) for i in range(1, self.n_side + 1)]
        for j in range(1, 9):
            th = math.pi / 2 * j / 8
            pts.append((end + self.r * math.sin(th), self.h - self.r + self.r * math.cos(th)))
        return pts

    def inside(self, c):
        return (max(self.X(self.L) + 3.0, min(self.X(0) - 3.0, c[0])), 0.0, self.deck_z * 0.5)


def materials():
    m = {}
    m["hull"] = S.hull_paint("t_hull", S.UNDER, S.target((40, 40, 44)), BOOT_Z, streak=0.08)
    S.company_hull(m["hull"], BOOT_Z)
    m["bulwark"] = S.paint("t_bulwark", S.UNDER, rough=0.6, noise=(4.0, 0.06))
    S.company_hull(m["bulwark"], -99.0)
    m["deck"] = S.paint("t_deck", S.target((122, 92, 78), S.TOP), rough=0.8, noise=(1.6, 0.1), spec=0.15)   # 錆止めの塗られた鉄の甲板
    m["white"] = S.paint("t_white", (0.98, 0.96, 0.88), rough=0.5)
    m["buff"] = S.paint("t_buff", S.srgb((226, 190, 128)), rough=0.5)      # 下の船室の淡い黄土
    m["roof"] = S.paint("t_roof", S.target((150, 154, 156), S.TOP), rough=0.7, noise=None, spec=0.2)
    m["top"] = S.paint("t_top", S.target((92, 122, 104), S.TOP), rough=0.6, noise=None, spec=0.2)   # 操舵室の屋根（緑。旅客船の赤と分ける）
    m["funnel"] = S.two_tone("t_funnel", S.UNDER, S.srgb((52, 52, 56)), FUNNEL[4] - 0.45, rough=0.6)
    S.company_funnel(m["funnel"], FUNNEL[4] - 0.45)
    m["glass"] = S.glass("t_glass", S.target((52, 68, 90)))
    m["frame"] = S.paint("t_frame", S.srgb((92, 94, 98)), rough=0.5)
    m["soot"] = S.paint("t_soot", S.srgb((26, 26, 28)), rough=0.9, spec=0.1)
    m["dark"] = S.paint("t_dark", S.srgb((46, 46, 50)), rough=0.6)
    m["rubber"] = S.paint("t_rubber", S.srgb((48, 48, 52)), rough=0.9, spec=0.1)
    m["steel"] = S.paint("t_steel", S.srgb((132, 134, 132)), rough=0.6, spec=0.2)
    m["ring"] = S.paint("t_ring", S.srgb((224, 104, 44)), rough=0.5)
    m.update(S.fittings("t"))
    return m


def push_plate(m, P):
    """船首の押し板: 船幅いっぱいの垂直の板と、甲板より高い 2 本の押し柱（前の面はゴムの防舷）、後ろの斜めの支え"""
    x = FRONT_X
    box("plate", x - 0.6, x - 0.16, -2.35, 2.35, 0.12, HULL_Z + 0.75, m["steel"], bevel=0.04, parent=P)
    for s in (-1, 1):
        yc = s * 1.45
        box(f"knee{s}", x - 0.75, x - 0.22, yc - 0.5, yc + 0.5, 0.08, 3.3, m["steel"], bevel=0.04, parent=P)
        box(f"rubber{s}", x - 0.25, x, yc - 0.42, yc + 0.42, 0.1, 3.18, m["rubber"], bevel=0.05, parent=P)
        prof = [(x - 0.7, 3.1), (x - 0.7, HULL_Z - 0.05), (x - 2.3, HULL_Z - 0.05), (x - 2.3, HULL_Z + 0.25)]
        verts = [(a, y, z) for y in (yc - 0.2, yc + 0.2) for a, z in prof]
        faces = [(0, 1, 2, 3), (4, 5, 6, 7)] + [(i, (i + 1) % 4, (i + 1) % 4 + 4, i + 4) for i in range(4)]
        S.solid(f"brace{s}", verts, faces, m["steel"], P, lambda c, yc=yc: (x - 1.2, yc, HULL_Z + 0.5))
    box("rubber_m", x - 0.18, x - 0.06, -0.85, 0.85, 0.75, 1.35, m["rubber"], bevel=0.03, parent=P)


def build(variant):
    P = pivot("push_tug", (0.0, 0.0, 0.0), V.HEADING[variant])
    m = S.even_panes(S.night(materials()), "t_pane")
    X = lambda b: FRONT_X - b   # noqa: E731  船首の先から b の x
    hull = TugHull(FRONT_X - PUSH, L - PUSH, HALF, bow_w=2.4, corner=1.8, deck_z=HULL_Z, sheer=(0.12, 0.1), rake=0.5, counter=0.6,
                   flare=(0.04, 0.03), stern_r=1.7)
    side, _ = hull.build("hull", m["hull"], m["deck"], P)
    side.data.set_sharp_from_angle(angle=math.radians(35))
    S.bulwark("bulwark", hull.edge(), 0.6, 0.2, m["bulwark"], P)
    push_plate(m, P)
    # 舷側のゴムの防舷（片側 4。丸いタイヤは会社の色の境で欠けて見えたので、縦長の板にする）
    for s in (-1, 1):
        for i, b in enumerate((3.6, 6.2, 8.8, 11.4)):
            S.hull_patch(f"fender{s}{i}", hull, b, 1.15, s, [(-0.3, 0.42), (0.3, 0.42), (0.3, -0.55), (-0.3, -0.55)], m["rubber"], P, off=0.05)

    # 下の船室
    a, b, w, z0, z1 = HOUSE
    hx0, hx1, hhw = X(b * L), X(a * L), w * HALF
    S.deckhouse("house", hx0, hx1, hhw, z0 - 0.15, z1, m["buff"], m["roof"], P)
    mw = {"glass": m["glass"], "frame": m["frame"], "wall": m["buff"]}
    doors = [(f, hx0 + 0.5, hx0 + 1.4) for f in "sp"]
    S.windows("hw", hx0, hx1, hhw, 2.5, 3.3, "framed", dict(mw, glass=m["window"]), P, faces="sp", pitch=1.6, width=0.9, margin=0.5, skip=doors)
    S.windows("hf", hx0, hx1, hhw, 2.65, 3.4, "framed", mw, P, faces="fa", pitch=1.4, width=0.9, margin=0.5)
    for s in (-1, 1):
        S.door(f"door{s}", hx0 + 0.95, hhw, z0 + 0.12, z0 + 1.85, s, m["door"], m["glass"], P, width=0.7, pane=0.32)
    roof_z = z1 + 0.12
    S.bulwark("upper", S.rect_edge(hx0 - 0.14, hx1 + 0.14, hhw + 0.14, roof_z), 0.5, 0.14, m["white"], P, sink=0.04)

    # 操舵室: 台の階と、張り出した床の上の、窓をめぐらせた階
    a, b, w, z0, z1 = BRIDGE
    bx0, bx1, bhw = X(b * L), X(a * L), w * HALF
    S.deckhouse("bridge", bx0, bx1, bhw, z0, z1, m["white"], m["top"], P, eave=0.24, roof_t=0.14)
    box("wing", bx0 - 0.3, bx1 + 0.26, -bhw - 0.36, bhw + 0.36, WING_Z - 0.16, WING_Z, m["roof"], bevel=0.02, parent=P)
    mb = {"glass": m["glass"], "frame": m["frame"], "wall": m["white"]}
    S.windows("bw", bx0, bx1, bhw, WING_Z + 0.55, z1 - 0.3, "band", mb, P, pitch=1.15, margin=0.24, mullion=0.18)
    S.life_ring("ring_s", (bx0 + bx1) / 2, bhw + 0.03, 4.72, "y", m["ring"], P, r=0.3, tube=0.1)
    S.life_ring("ring_p", (bx0 + bx1) / 2, -bhw - 0.03, 4.72, "y", m["ring"], P, r=0.3, tube=0.1)
    top = z1 + 0.14
    S.bulwark("monkey", S.rect_edge(bx0 - 0.1, bx1 + 0.2, bhw + 0.18, top), 0.36, 0.14, m["white"], P, sink=0.04)
    S.radar("radar", (bx0 + bx1) / 2 - 0.3, 0.0, top, m["fit"], m["band"], P, h=0.4, bar=2.0, base=0.8)

    # 煙突 2 本
    a, b, w, z0, z1 = FUNNEL
    f = (X(b * L), X(a * L), w * HALF, roof_z - 0.1, z1)
    for s in (-1, 1):
        parts = list(S.funnel(f"funnel{s}", *f, m["funnel"], P, rake=0.2, n=2.2, m_hole=m["soot"]))
        parts.append(S.funnel_ring(f"fband{s}", *f, z1 - 0.95, z1 - 0.68, m["band"], P, rake=0.2, n=2.2))
        parts.append(S.funnel_ring(f"fbase{s}", *f, roof_z - 0.05, roof_z + 0.2, m["fit"], P, rake=0.2, n=2.2, out=0.12))
        for o in parts:
            o.location = G(0.0, s * FUNNEL_Y, 0.0)
    S.skylight("sky", X(10.0), 0.0, roof_z, 1.5, 0.9, 0.4, m["fit"], m["glass"], P)

    # 前と後ろの甲板
    for s in (-1, 1):
        S.bollards(f"bf{s}", X(3.2), s * 2.2, S.deck_at(hull, 2.75, 2.2), m["iron"], P, r=0.17, h=0.5, gap=0.65, base=(1.1, 0.45))
        S.bollards(f"ba{s}", X(12.9), s * 2.0, S.deck_at(hull, 12.4, 2.0), m["iron"], P, r=0.17, h=0.5, gap=0.65, base=(1.1, 0.45))
    S.winch("winch_f", X(2.9), 0.0, S.deck_at(hull, 2.4), m["iron"], m["fit"], m["rope"], P, r=0.3, width=1.5)
    S.winch("winch_a", X(13.0), 0.0, S.deck_at(hull, 12.5), m["iron"], m["fit"], m["rope"], P, r=0.32, width=1.6)

    # 夜の灯り: 前の灯は操舵室の屋根の前の低い壁、尾灯は船尾の壁の外の面。操舵室の窓は光らせない
    S.lamp("head", bx1 + 0.21, top + 0.16, 1, m["lamp"], m["dark"], P, h=0.36, rim=0.08)
    S.lamp("stern", FRONT_X - L + 0.01, hull.zd(hull.L) + 0.3, -1, m["tail"], m["dark"], P)
    litwin.align(P)
    return P
