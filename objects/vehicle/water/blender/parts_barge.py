"""Blender で描くはしけ（動力なし。押し船が押す）が共有する船体と部品（#1277）。MIT License。

`blender -b -P tools/blender/run.py -- ...` の中だけで読み込む（bpy が要る）。形を変えると、はしけ全部の絵が変わる。
どのはしけも同じ船体（長さ 14 単位 = 23.1m・幅 7.5m）と端の甲板（係船柱・手すり・巻き上げ機・物入れ）で、真ん中だけが違う。
胴の真ん中が基準点で水路の中心。z はモデルの座標で、空の絵の喫水線が 0。積んだ絵は親ごと SINK だけ沈め、赤い船底の帯の見える幅が
空の 3.7px から 1.9px に減る（帯の上の端 BOOT_Z は船体に描いた線なので、一緒に下がる）。
部品: 船の始まり start・甲板の穴 deck_with_hole・倉の縁 coaming・倉の内 hold_box・手すり rail。
"""
import math
import os
import sys

import bpy
from common import box, pivot

import vehicles as V
from road_vehicle_parts import split_variant

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import parts_ship as S  # noqa: E402

REAL_LENGTH_M = 23.1
L = V.length_units(REAL_LENGTH_M) * V.M_PER_UNIT   # 描く長さ（14 単位 = 23.1m）
END_GAP = 0.15               # 前と後ろの端を引く量（隣の船と面が重ならない）
HALF = 3.75                  # width_m 7.5 の半分
HULL_Z = 1.4
BOOT_Z = 0.62                # 喫水線の帯（赤い船底）の上の端
SINK = 0.3                   # 積んだ絵で船体を沈める量（1.8px）
# 上から見た角の落とし: (前の端の幅の半分, 前の角の長さ, 後ろの端の幅の半分, 後ろの角の長さ)。draw_ships.py の BARGE_PLAN と同じ
PLAN = (2.15, 2.5, 3.0, 0.8)


class BluntHull(S.Draft, S.Hull):
    """端の平らな船体。前の端の幅の半分 bow_w から corner[0] で幅いっぱいになり、後ろの端は corner[1] で stern_w まで狭まる（角の面取り）。
    喫水線では、前の端が rake[0]・後ろの端が rake[1] だけ内へ引く（端の板の傾き。長さ rake_len の所から始まる）"""

    def __init__(self, x_front, length, half, bow_w, stern_w, corner, rake, rake_len, deck_z, sheer):
        super().__init__(length, half, corner[0], deck_z=deck_z, sheer=sheer)
        self.x_front, self.rakes, self.rake_len = x_front, rake, rake_len
        self.outline = [(0.0, bow_w), (corner[0], half), (length - corner[1], half), (length, stern_w)]

    def X(self, b):
        return self.x_front - b

    def hw(self, b):
        for (b0, y0), (b1, y1) in zip(self.outline, self.outline[1:]):
            if b <= b1:
                return y0 + (y1 - y0) * max(0.0, b - b0) / (b1 - b0)
        return self.outline[-1][1]

    def stations(self):
        n = 24
        bs = {round(self.L * i / n, 4) for i in range(n + 1)} | {round(b, 4) for b, _ in self.outline}
        return sorted(bs)

    def plan(self):
        return [(b, self.hw(b)) for b in self.stations()]

    def point(self, b, y, t):
        s = 1 - t
        fb = max(0.0, 1 - b / self.rake_len[0])
        fs = max(0.0, 1 - (self.L - b) / self.rake_len[1])
        return (self.X(b + self.rakes[0] * s * fb - self.rakes[1] * s * fs), y * (1 - 0.03 * s), t * self.zd(b))

    def inside(self, c):
        return (max(self.X(self.L) + 4.0, min(self.X(0) - 4.0, c[0])), 0.0, self.deck_z * 0.5)


def materials():
    m = {}
    m["hull"] = S.hull_paint("b_hull", S.UNDER, S.target((150, 52, 42)), BOOT_Z, streak=0.08)   # 喫水線の帯は錆止めの赤
    S.company_hull(m["hull"], BOOT_Z)
    S.hull_seams(m["hull"], BOOT_Z, [L / 2 - b for b in (5.2, 9.5, 13.8, 18.1)], width=0.26)
    m["rim"] = S.paint("b_rim", S.UNDER, rough=0.6, noise=(4.0, 0.06))   # 甲板の縁の低い縁材は船体の続きで会社の色1
    S.company_hull(m["rim"], -99.0)
    m["deck"] = S.paint("b_deck", S.target((126, 116, 104), S.TOP), rough=0.8, noise=(1.6, 0.12), spec=0.15)   # 鉄の甲板
    m["coaming"] = S.paint("b_coaming", S.srgb((190, 182, 160)), rough=0.6, noise=(4.0, 0.05))
    m["rail"] = S.paint("b_rail", S.srgb((204, 200, 184)), rough=0.5)
    m.update(S.fittings("b"))
    return m


def hold_materials(key, wall, rib, floor):
    """倉の内の色（どれも sRGB）。はしけごとに変えて、空の絵を見分ける"""
    return {"wall": S.paint(f"b_{key}_wall", S.srgb(wall), rough=0.85, noise=(2.5, 0.12), spec=0.15),
            "rib": S.paint(f"b_{key}_rib", S.srgb(rib), rough=0.85, spec=0.15),
            "floor": S.paint(f"b_{key}_floor", S.target(floor, S.TOP), rough=0.85, noise=(1.2, 0.2), spec=0.15)}


def X(b):
    """船首から b の x"""
    return L / 2 - b


def hold_rect(hold):
    """倉の (後ろの x, 前の x, 幅の半分)。hold は draw_ships.py の表と同じ割合"""
    return X(hold[1] * L), X(hold[0] * L), hold[2] * HALF


def start(variant, key, hold=None):
    """はしけの船体と端の甲板を作り、(行, 向き, 親, 材質, 船体) を返す。空でない行は SINK だけ沈める。hold を渡すと、その範囲の甲板を開ける"""
    row, d = split_variant(variant)
    sink = 0.0 if row == "empty" else SINK
    P = pivot(key, (0.0, 0.0, -sink), V.HEADING[d])
    m = materials()
    bow_w, bow_c, stern_w, stern_c = PLAN
    hull = BluntHull(L / 2 - END_GAP, L - 2 * END_GAP, HALF, bow_w=bow_w, stern_w=stern_w, corner=(bow_c, stern_c), rake=(1.9, 0.8),
                     rake_len=(4.0, 2.0), deck_z=HULL_Z, sheer=(0.35, 0.12))
    hull.sink = sink
    side, deck = hull.build("hull", m["hull"], m["deck"], P)
    side.data.set_sharp_from_angle(angle=math.radians(24))   # 面取りの角を立てる
    if hold:
        bpy.data.objects.remove(deck, do_unlink=True)   # 甲板は倉の穴のある物に替える
        x0, x1, hw = hold_rect(hold)
        deck_with_hole(hull, x0 + 0.1, x1 - 0.1, hw - 0.1, m["deck"], P)
    S.bulwark("rim", hull.edge(), 0.26, 0.2, m["rim"], P)
    # 端の甲板: 係船柱・手すり・船首の巻き上げ機・船尾の物入れ
    for s in (-1, 1):
        S.bollards(f"bf{s}", X(1.9), s * 1.95, HULL_Z + 0.25, m["iron"], P, r=0.19, h=0.5, gap=0.7, base=(1.2, 0.5))
        S.bollards(f"ba{s}", X(21.8), s * 2.0, HULL_Z + 0.06, m["iron"], P, r=0.19, h=0.5, gap=0.7, base=(1.2, 0.5))
        rail(f"rf{s}", X(3.0), X(1.8), s * 2.85, HULL_Z + 0.22, m["rail"], P)
        rail(f"ra{s}", X(22.2), X(20.7), s * 3.3, HULL_Z + 0.05, m["rail"], P)
    S.winch("winch", X(1.75), 0.0, HULL_Z + 0.27, m["iron"], m["fit"], m["rope"], P, r=0.3, width=1.4)
    S.hatch("locker", X(22.3), X(21.3), -0.8, 0.8, HULL_Z + 0.05, 0.5, m["vent"], m["iron"], P, rim=0.12, parts=1)
    return row, d, P, m, hull


def deck_with_hole(hull, x0, x1, hw, m, P):
    """倉の所（x0..x1・幅の半分 hw）を開けた甲板"""
    h0, h1 = hull.x_front - x1, hull.x_front - x0   # 船首からの距離
    bs = sorted(set(hull.stations()) | {h0, h1})
    verts, faces = [], []
    for a, b in zip(bs, bs[1:]):
        mid = (a + b) / 2
        inner = hw if h0 < mid < h1 else None
        spans = ((-1, inner), (1, inner)) if inner else ((0, None),)
        for s, y in spans:
            k = len(verts)
            for q in (a, b):
                e = hull.hw(q)
                lo, hi = (-e, e) if not s else ((s * y, s * e))
                verts += [hull.point(q, lo, 1.0), hull.point(q, hi, 1.0)]
            faces.append((k, k + 1, k + 3, k + 2))
    S.solid("deck", verts, faces, m, P, lambda c: (c[0], c[1], c[2] - 1.0))


def coaming(x0, x1, hw, top, m, P, stays=8):
    """倉の縁（高さ top まで）と、外の補強"""
    S._band("coaming", S.rect_loop(x0, x1, hw), [HULL_Z - 0.05] * 4, [top] * 4, 0.26, m["coaming"], P)
    for i in range(stays):
        x = x0 + (x1 - x0) * (i + 0.5) / stays
        for s in (-1, 1):
            y0, y1 = sorted((s * (hw - 0.05), s * (hw + 0.26)))
            box(f"stay{i}{s}", x - 0.15, x + 0.15, y0, y1, HULL_Z - 0.05, top - 0.1, m["coaming"], parent=P)


def hold_box(x0, x1, hw, floor_z, top, mh, P, ribs=True, n=7):
    """倉の内: 縦の壁・底・壁の補強の柱（積み荷が柱の頭を隠しきらない船は、空の行だけ ribs を渡す）。mh は hold_materials"""
    cx = (x0 + x1) / 2
    v = [(x, y, z) for z in (floor_z, top) for x, y in S.rect_loop(x0, x1, hw)]
    S.solid("hold_wall", v, [(i, (i + 1) % 4, (i + 1) % 4 + 4, i + 4) for i in range(4)], mh["wall"], P,
            lambda c: (2 * c[0] - cx, 2 * c[1], c[2]))
    S.solid("hold_floor", v[:4], [(0, 1, 2, 3)], mh["floor"], P, lambda c: (c[0], c[1], c[2] - 1.0))
    if not ribs:
        return
    for i in range(1, n):
        x = x0 + (x1 - x0) * i / n
        for s in (-1, 1):
            y0, y1 = sorted((s * (hw + 0.02), s * (hw - 0.22)))
            box(f"hrib{i}{s}", x - 0.18, x + 0.18, y0, y1, floor_z - 0.05, top - 0.1, mh["rib"], parent=P)
        if i % 2 == 0:   # 底の横の桁
            box(f"beam{i}", x - 0.16, x + 0.16, -hw + 0.2, hw - 0.2, floor_z - 0.05, floor_z + 0.14, mh["rib"], parent=P)


def rail(name, xa, xb, y, z, m, P, h=0.75, t=0.18, n=2):
    """前後に走る短い手すり（柱 n + 1 本と上の横棒。輪郭で点線にならない太さ）"""
    box(f"{name}_t", xa, xb, y - t / 2, y + t / 2, z + h - 0.18, z + h, m, parent=P)
    for i in range(n + 1):
        x = xa + t / 2 + (xb - xa - t) * i / n
        box(f"{name}_p{i}", x - t / 2 + 0.015, x + t / 2 - 0.015, y - t / 2 + 0.015, y + t / 2 - 0.015, z - 0.05, z + h - 0.1, m, parent=P)


def lighten_top(m, z0, z1, color, amount):
    """山の材質 m を、高さ z0 から z1 へ向けて color（線形）に amount まで寄せる（山の頂を明るくして、谷と分ける）"""
    nt = m.node_tree
    N, K = nt.nodes, nt.links
    base = next(n for n in N if n.type == "BSDF_PRINCIPLED").inputs["Base Color"]
    src = base.links[0].from_socket
    step = S._step_z(N, K, N.new("ShaderNodeTexCoord").outputs["Object"], (z0 + z1) / 2, soft=z1 - z0)
    K.new(S._mix(N, K, S._calc(N, K, "MULTIPLY", step, amount), src, S._rgb(N, color)), base)
    return m
