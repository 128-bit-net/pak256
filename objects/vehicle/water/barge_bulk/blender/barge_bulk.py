"""ばら積みはしけ（pak256_barge_bulk。動力なし。#1277）の Blender モデル。MIT License。

tools/blender/run.py が読む（docs/blender-art.md の「モデルの決まり」）。変種は "<行>_<向き>"（行 = empty・Kohle・Eisenerz、向きは V.DIRECTIONS）。
シートは 0 行 = 空（開いた倉の内の床）、1・2 行 = 積んだ絵（倉に盛った石炭・鉄鉱石の山。材質は tools/blender/bulk_loads.py）。
胴の真ん中が基準点で水路の中心、喫水線が z = 0。長さ 14 単位 = 23.1m（端は連結の隣と接するので END_GAP だけ引く）・幅 7.5m。
端の平らな船体なので、輪郭は parts_ship.Hull を継いだ BluntHull で作る（船首は長く、船尾は短く、喫水線へ向けて切れ上がる）。
倉は甲板に穴を開けて底まで見せる。灯り・煙は無い。
"""
import math
import os
import random
import sys

import bpy
from bulk_loads import bulk_mat
from common import box, pivot

import vehicles as V
from road_vehicle_parts import split_variant

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "blender"))
import parts_ship as S  # noqa: E402

CELL = 512
ORIGIN_Y = 320
ROWS = ("empty", "Kohle", "Eisenerz")
VARIANTS = tuple(f"{r}_{d}" for r in ROWS for d in V.DIRECTIONS)

REAL_LENGTH_M = 23.1
L = V.length_units(REAL_LENGTH_M) * V.M_PER_UNIT   # 描く長さ（14 単位 = 23.1m）
END_GAP = 0.15               # 前と後ろの端を引く量（隣の船と面が重ならない）
HALF = 3.75                  # width_m 7.5 の半分
HULL_Z = 1.4
HOLD = (0.13, 0.89, 0.78)    # 倉（船首からの始め・終わりの割合、幅の割合）
HOLD_TOP = HULL_Z + 0.65     # 倉の縁の上
FLOOR_Z = 0.35               # 倉の底
LOAD_TOP = HULL_Z + 1.8      # 積み荷の山の頂
BOOT_Z = 0.4                 # 喫水線の帯の上の端


class BluntHull(S.Hull):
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
    m["hull"] = S.hull_paint("b_hull", S.UNDER, S.target((62, 40, 36)), BOOT_Z, streak=0.1)   # 喫水線の帯は錆止めの暗い赤茶
    S.company_hull(m["hull"], BOOT_Z)
    S.hull_seams(m["hull"], BOOT_Z, [L / 2 - b for b in (5.2, 9.5, 13.8, 18.1)], width=0.26)
    m["rim"] = S.paint("b_rim", S.UNDER, rough=0.6, noise=(4.0, 0.06))   # 甲板の縁の低い縁材は船体の続きで会社の色1
    S.company_hull(m["rim"], -99.0)
    m["deck"] = S.paint("b_deck", S.target((126, 116, 104), S.TOP), rough=0.8, noise=(1.6, 0.12), spec=0.15)   # 鉄の甲板
    m["coaming"] = S.paint("b_coaming", S.srgb((190, 182, 160)), rough=0.6, noise=(4.0, 0.05))
    m["wall"] = S.paint("b_wall", S.srgb((122, 92, 74)), rough=0.85, noise=(2.5, 0.12), spec=0.15)
    m["rib"] = S.paint("b_rib", S.srgb((156, 122, 98)), rough=0.85, spec=0.15)
    m["floor"] = S.paint("b_floor", S.target((112, 92, 78), S.TOP), rough=0.85, noise=(1.2, 0.2), spec=0.15)
    m["rail"] = S.paint("b_rail", S.srgb((204, 200, 184)), rough=0.5)
    m.update(S.fittings("b"))
    return m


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


def hold_box(x0, x1, hw, m, P, ribs):
    """倉の内: 縦の壁・底・壁の補強の柱（柱は空の行だけ。積むと山の縁から頭が出る）"""
    cx = (x0 + x1) / 2
    top = HOLD_TOP - 0.05
    v = [(x, y, z) for z in (FLOOR_Z, top) for x, y in S.rect_loop(x0, x1, hw)]
    S.solid("hold_wall", v, [(i, (i + 1) % 4, (i + 1) % 4 + 4, i + 4) for i in range(4)], m["wall"], P,
            lambda c: (2 * c[0] - cx, 2 * c[1], c[2]))
    S.solid("hold_floor", v[:4], [(0, 1, 2, 3)], m["floor"], P, lambda c: (c[0], c[1], c[2] - 1.0))
    if not ribs:
        return
    n = 7
    for i in range(1, n):
        x = x0 + (x1 - x0) * i / n
        for s in (-1, 1):
            y0, y1 = sorted((s * (hw + 0.02), s * (hw - 0.22)))
            box(f"hrib{i}{s}", x - 0.18, x + 0.18, y0, y1, FLOOR_Z - 0.05, top - 0.1, m["rib"], parent=P)
        if i % 2 == 0:   # 底の横の桁
            box(f"beam{i}", x - 0.16, x + 0.16, -hw + 0.2, hw - 0.2, FLOOR_Z - 0.05, FLOOR_Z + 0.14, m["rib"], parent=P)


def heap(x0, x1, hw, m, P, piles=4, seed=1277):
    """積み荷の山: 樋で落とした piles 個の円錐がつながった形。縁は倉の縁の少し下。むらは固定の種"""
    rnd = random.Random(seed)
    nx, ny = 60, 22
    base = HOLD_TOP - 0.32
    r = (x1 - x0) / piles * 0.68
    tops = [(x0 + (x1 - x0) * (k + 0.5) / piles, q) for k, q in zip(range(piles), (0.94, 1.0, 0.92, 0.98))]

    def z(x, y):
        edge = min(1.0, (x - x0) / 0.5, (x1 - x) / 0.5, (hw - abs(y)) / 0.4)
        h = max(q * (1 - min(1.0, math.hypot((x - c) / r, y / (hw * 1.2)))) for c, q in tops)
        return base + (LOAD_TOP - base) * h * edge + (rnd.uniform(-0.07, 0.07) if edge > 1e-6 else 0.0)
    verts = [(x0 + (x1 - x0) * i / nx, -hw + 2 * hw * j / ny) for i in range(nx + 1) for j in range(ny + 1)]
    verts = [(x, y, z(x, y)) for x, y in verts]
    w = ny + 1
    faces = [(i * w + j, i * w + j + 1, (i + 1) * w + j + 1, (i + 1) * w + j) for i in range(nx) for j in range(ny)]
    S.solid("load", verts, faces, m, P, lambda c: (c[0], c[1], c[2] - 5.0))


def rail(name, xa, xb, y, z, m, P, h=0.75, t=0.18, n=2):
    """前後に走る短い手すり（柱 n + 1 本と上の横棒。輪郭で点線にならない太さ）"""
    box(f"{name}_t", xa, xb, y - t / 2, y + t / 2, z + h - 0.18, z + h, m, parent=P)
    for i in range(n + 1):
        x = xa + t / 2 + (xb - xa - t) * i / n
        box(f"{name}_p{i}", x - t / 2 + 0.005, x + t / 2 - 0.005, y - t / 2 + 0.005, y + t / 2 - 0.005, z - 0.05, z + h - 0.1, m, parent=P)


def build(variant):
    row, d = split_variant(variant)
    P = pivot("barge_bulk", (0.0, 0.0, 0.0), V.HEADING[d])
    m = materials()
    length = L - 2 * END_GAP
    hull = BluntHull(L / 2 - END_GAP, length, HALF, bow_w=2.55, stern_w=3.0, corner=(1.7, 0.8), rake=(1.9, 0.8), rake_len=(4.0, 2.0),
                     deck_z=HULL_Z, sheer=(0.35, 0.12))
    side, deck = hull.build("hull", m["hull"], m["deck"], P)
    bpy.data.objects.remove(deck, do_unlink=True)   # 甲板は倉の穴のある物に替える
    side.data.set_sharp_from_angle(angle=math.radians(24))   # 面取りの角を立てる
    x0, x1, hw = L / 2 - HOLD[1] * L, L / 2 - HOLD[0] * L, HOLD[2] * HALF
    deck_with_hole(hull, x0 + 0.1, x1 - 0.1, hw - 0.1, m["deck"], P)
    S.bulwark("rim", hull.edge(), 0.26, 0.2, m["rim"], P)

    # 倉の縁と、外の補強
    S._band("coaming", S.rect_loop(x0, x1, hw), [HULL_Z - 0.05] * 4, [HOLD_TOP] * 4, 0.26, m["coaming"], P)
    for i in range(8):
        x = x0 + (x1 - x0) * (i + 0.5) / 8
        for s in (-1, 1):
            y0, y1 = sorted((s * (hw - 0.05), s * (hw + 0.26)))
            box(f"stay{i}{s}", x - 0.15, x + 0.15, y0, y1, HULL_Z - 0.05, HOLD_TOP - 0.1, m["coaming"], parent=P)
    ix0, ix1, ihw = x0 + 0.28, x1 - 0.28, hw - 0.28
    hold_box(ix0, ix1, ihw, m, P, ribs=row == "empty")
    if row != "empty":
        heap(ix0 + 0.01, ix1 - 0.01, ihw - 0.01, bulk_mat("b", row), P)

    # 端の甲板: 係船柱・手すり・船首の巻き上げ機・船尾の物入れ
    X = lambda b: L / 2 - b   # noqa: E731
    for s in (-1, 1):
        S.bollards(f"bf{s}", X(1.55), s * 2.0, HULL_Z + 0.27, m["iron"], P, r=0.19, h=0.5, gap=0.7, base=(1.2, 0.5))
        S.bollards(f"ba{s}", X(21.8), s * 2.0, HULL_Z + 0.06, m["iron"], P, r=0.19, h=0.5, gap=0.7, base=(1.2, 0.5))
        rail(f"rf{s}", X(3.0), X(1.6), s * 3.12, HULL_Z + 0.22, m["rail"], P)
        rail(f"ra{s}", X(22.2), X(20.7), s * 3.3, HULL_Z + 0.05, m["rail"], P)
    S.winch("winch", X(1.75), 0.0, HULL_Z + 0.27, m["iron"], m["fit"], m["rope"], P, r=0.3, width=1.4)
    S.hatch("locker", X(22.3), X(21.3), -0.8, 0.8, HULL_Z + 0.05, 0.5, m["vent"], m["iron"], P, rim=0.12, parts=1)
    return P
