"""コンテナ船（pak256_ship_container。1970 年。#1813）の Blender モデル。MIT License。

tools/blender/run.py が読む（docs/blender-art.md の「モデルの決まり」）。変種は "<行>_<向き>"（行 = empty・Moebel、向きは V.DIRECTIONS）。
実物 48m の中型船（実物比例）: 長さ 29 単位 = 47.85m・幅 9m。胴の真ん中が基準点で水路の中心、喫水線が z = 0。
船尾に背の高い船橋、その前は平らな倉口の蓋が 4 つ並ぶだけの甲板（荷を吊る柱は無い）。列の間に作業用の白い枠を立てる。
0 行 = 空（蓋と枠だけ）、1 行 = コンテナを横 3 列・1〜2 段に積み、船体が SINK だけ沈む。上端は運河のトンネルの口（高さ 8.0m）に収める。
コンテナは貨車と同じ部品（tools/blender/container_parts.py）。
"""
import os
import sys

import bpy

from common import G, box, pivot

import container_parts as C
import vehicles as V
from road_vehicle_parts import split_variant

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "blender"))
import litwin  # noqa: E402
import parts_ship as S  # noqa: E402

CELL = 512
ORIGIN_Y = 320
ROWS = ("empty", "Moebel")
VARIANTS = tuple(f"{r}_{d}" for r in ROWS for d in V.DIRECTIONS)

REAL_LENGTH_M = 48.0
L = V.length_units(REAL_LENGTH_M) * V.M_PER_UNIT   # 描く長さ（47.85m）
HALF = 4.5                   # width_m 9.0 の半分
BOW = 0.2 * L
HULL_Z = 2.0
HOUSE = (0.80, 0.905, 0.84, 2.0, 6.3)      # 船橋の下の 2 階（船首からの始め・終わりの割合、幅の割合、下、上）
BRIDGE = (0.795, 0.875, 0.90, 6.3, 7.55)   # 操舵室（下より少し広い）
FUNNEL = (0.915, 0.965, 0.34, 2.0, 7.3)
BAY0, BAY, BAY_GAP, BAYS = 8.9, 6.1, 0.95, 4          # 倉口（船首からの始め・長さ・間・数。m）
HATCH_HW = 3.85
HATCH_TOP = 2.6
COLUMN = 2.5                 # コンテナの列の間隔
COVER_SEAM = 0.22            # 列ごとの蓋の間の隙間（下の縁の色が暗い線に見える）
COVER_TONES = (0.90, 0.97, 1.03, 1.09)     # 蓋の明るさの段（色の倍率）
# ます（船首の側から）ごとの、左・真ん中・右の蓋の明るさの段（隣と同じ段を並べない）
COVERS = ((2, 0, 3), (1, 3, 0), (3, 1, 2), (0, 2, 1))
BOOT_Z = 0.6
SINK = 0.3                   # 積んだ絵で船体を沈める量
# 積み方: 船首の側のます → 左・真ん中・右の列の、下から積む色
STACKS = ((("red",), ("white", "green"), ("orange",)),
          (("green", "orange"), ("red", "white"), ("teal", "red")),
          (("orange", "red"), ("teal",), ("white", "green")),
          (("teal", "white"), ("red", "orange"), ("green", "teal")))


class SeaHull(S.Draft, S.Hull):
    pass


def materials():
    m = {}
    m["hull"] = S.hull_paint("k_hull", S.UNDER, S.target((120, 44, 38)), BOOT_Z, streak=0.06)
    S.company_hull(m["hull"], BOOT_Z)
    S.hull_seams(m["hull"], BOOT_Z, [L / 2 - b for b in (12.0, 19.0, 26.0, 33.0, 40.0)], width=0.26)
    m["bulwark"] = S.paint("k_bulwark", S.UNDER, rough=0.6, noise=(4.0, 0.06))
    S.company_hull(m["bulwark"], -99.0)
    m["deck"] = S.paint("k_deck", S.target((134, 78, 64), S.TOP), rough=0.8, noise=(1.4, 0.07), spec=0.15)   # 塗った鉄の甲板（赤茶）
    for k, tone in enumerate(COVER_TONES):   # 倉口の蓋（明るさの段ごと）。横の線は蓋の補強
        m[f"cover{k}"] = S.paint(f"k_cover{k}", S.target((164, 172, 164), S.TOP, tone), rough=0.7, noise=(0.9, 0.09), spec=0.2)
        S.cross_seams(m[f"cover{k}"], (-1.02, 1.02), width=0.2, dark=0.8)
    m["coaming"] = S.paint("k_coaming", S.srgb((104, 110, 110)), rough=0.6)
    m["white"] = S.paint("k_white", (0.98, 0.96, 0.88), rough=0.5)
    m["roof"] = S.paint("k_roof", S.target((128, 138, 140), S.TOP), rough=0.6, noise=None, spec=0.2)
    m["funnel"] = S.two_tone("k_funnel", S.UNDER, S.srgb((52, 52, 56)), FUNNEL[4] - 0.6, rough=0.6)
    S.company_funnel(m["funnel"], FUNNEL[4] - 0.6)
    m["glass"] = S.glass("k_glass", S.target((52, 68, 90)))
    m["frame"] = S.paint("k_frame", S.srgb((92, 94, 98)), rough=0.5)
    m["soot"] = S.paint("k_soot", S.srgb((26, 26, 28)), rough=0.9, spec=0.1)
    m["dark"] = S.paint("k_dark", S.srgb((46, 46, 50)), rough=0.6)
    m["guide"] = S.paint("k_guide", S.srgb((224, 222, 212)), rough=0.5)
    m["bar"] = S.paint("k_bar", S.srgb((186, 188, 184)), rough=0.5)
    for name, rgb in (("red", (164, 62, 48)), ("orange", (214, 122, 46)), ("green", (70, 122, 82)),
                      ("teal", (58, 124, 132)), ("white", (206, 204, 192))):
        m.update(C.paint("k", name, rgb))
    m.update(S.fittings("k"))
    S.keep(m["dark"])
    return m


def column(P, y):
    """親 P の下の、横へ y だけずらした親（コンテナの列）"""
    e = bpy.data.objects.new(f"col{y}", None)
    bpy.context.scene.collection.objects.link(e)
    e.location = G(0.0, y, 0.0)
    e.parent = P
    return e


def build(variant):
    row, d = split_variant(variant)
    laden = row != "empty"
    sink = SINK if laden else 0.0
    P = pivot("container_ship", (0.0, 0.0, -sink), V.HEADING[d])
    m = S.even_panes(S.night(materials()), "k_pane")
    hull = SeaHull(L, HALF, BOW, deck_z=HULL_Z, sheer=(1.1, 0.2), rake=2.2, counter=0.7, stern_r=0.8)
    hull.sink = sink
    X = hull.X
    hull.build("hull", m["hull"], m["deck"], P)
    S.hawse("hawse", hull, 2.4, 2.25, 0.28, m["mark"], P)
    S.anchor("anchor", hull, 2.5, 2.2, m["mark"], P, h=0.8, w=1.2, t=0.24)
    S.bulwark("bulwark", hull.edge(), 0.45, 0.18, m["bulwark"], P, out=0.02)

    # 倉口の蓋と、列の間の枠、コンテナ
    cols = {y: column(P, y) for y in (-COLUMN, 0.0, COLUMN)}
    for i in range(BAYS):
        b0 = BAY0 + i * (BAY + BAY_GAP)
        x0, x1 = X(b0 + BAY), X(b0)
        hw = min(HATCH_HW, hull.hw(b0) - 0.5)
        box(f"coam{i}", x0 - 0.08, x1 + 0.08, -hw - 0.08, hw + 0.08, HULL_Z - 0.1, HATCH_TOP - 0.16, m["coaming"], parent=P)
        for j, tone in enumerate(COVERS[i]):   # 列ごとに 1 枚の蓋と、両端の取っ手（積むと隠れるので空の絵だけ）
            y0 = -hw if j == 0 else (j - 1.5) * COLUMN + COVER_SEAM / 2
            y1 = hw if j == 2 else (j - 0.5) * COLUMN - COVER_SEAM / 2
            box(f"cover{i}{j}", x0, x1, y0, y1, HATCH_TOP - 0.2, HATCH_TOP, m[f"cover{tone}"], bevel=0.04, parent=P)
            if not laden:
                yc = (y0 + y1) / 2
                for q, xh in enumerate((x0 + 0.75, x1 - 0.75)):
                    box(f"grip{i}{j}{q}", xh - 0.14, xh + 0.14, yc - 0.4, yc + 0.4, HATCH_TOP - 0.02, HATCH_TOP + 0.12, m["iron"], parent=P)
        if i:   # 枠（柱 4 本と上の渡り板）。ますの間に立てる
            xc, top = x1 + BAY_GAP / 2, HATCH_TOP + 1.9
            for y in (-3.75, -1.25, 1.25, 3.75):
                box(f"gp{i}{y}", xc - 0.15, xc + 0.15, y - 0.15, y + 0.15, HULL_Z, top - 0.1, m["guide"], parent=P)
            box(f"gt{i}", xc - 0.3, xc + 0.3, -3.95, 3.95, top - 0.12, top + 0.12, m["guide"], parent=P)
        if laden:
            for y, stack in zip(cols, STACKS[i]):
                for t, body in enumerate(stack):
                    z = HATCH_TOP + 0.02 + t * C.TIER
                    C.container(cols[y], m, f"{i}{y}{t}", x1 - 0.02, x0 + 0.02, z, z + C.TIER - 0.03, body)

    # 船橋（2 階の箱の上に、少し広い操舵室）
    mw = {"glass": m["glass"], "frame": m["frame"], "wall": m["white"]}
    lit = dict(mw, glass=m["window"])
    a, b, w, z0, z1 = HOUSE
    hx0, hx1, hhw = X(b * L), X(a * L), w * HALF
    S.deckhouse("house", hx0, hx1, hhw, z0 - 0.15, z1, m["white"], m["roof"], P, eave=0.04)
    S.windows("h1", hx0, hx1, hhw, 2.95, 3.75, "framed", lit, P, faces="sp", pitch=1.6, width=0.9, margin=0.4)
    S.windows("h2", hx0, hx1, hhw, 4.95, 5.75, "framed", lit, P, faces="sp", pitch=1.6, width=0.9, margin=0.4)
    S.windows("hf", hx0, hx1, hhw, 4.95, 5.75, "framed", mw, P, faces="f", pitch=1.6, width=0.9, margin=0.5)
    for s in (-1, 1):   # 階の境の細い線
        y0, y1 = sorted((s * (hhw - 0.02), s * (hhw + 0.1)))
        box(f"belt{s}", hx0, hx1, y0, y1, 4.2, 4.42, m["frame"], parent=P)
    a, b, w, z0, z1 = BRIDGE
    bx0, bx1, bhw = X(b * L), X(a * L), w * HALF
    S.deckhouse("bridge", bx0, bx1, bhw, z0, z1, m["white"], m["roof"], P, eave=0.14)
    S.windows("bw", bx0, bx1, bhw, 6.7, 7.35, "band", mw, P, faces="spfa", pitch=1.3, margin=0.3, mullion=0.18)
    top = z1 + 0.12
    S.bulwark("monkey", S.rect_edge(bx0 - 0.1, bx1 + 0.1, bhw + 0.1, top), 0.32, 0.16, m["white"], P, sink=0.04)
    box("rlid", bx0 + 0.7, bx0 + 1.9, -2.6, -1.0, top - 0.03, top + 0.2, m["vent"], bevel=0.03, parent=P)
    box("radar", bx0 + 1.5, bx0 + 1.85, -0.3, 2.4, top + 0.05, top + 0.3, m["white"], parent=P)

    # 煙突（船橋の後ろに離して立てる）と機関室の囲い
    a, b, w, z0, z1 = FUNNEL
    f = (X(b * L), X(a * L), w * HALF, z0 - 0.1, z1)
    box("casing", X(0.972 * L), hx0 + 0.02, -2.5, 2.5, HULL_Z - 0.1, 3.9, m["white"], bevel=0.05, parent=P)
    box("casing_r", X(0.972 * L) - 0.06, hx0 - 0.02, -2.56, 2.56, 3.86, 4.0, m["roof"], parent=P)
    S.funnel("funnel", *f, m["funnel"], P, rake=0.3, n=3.2, m_hole=m["soot"])
    S.funnel_ring("fband", *f, z1 - 1.35, z1 - 1.0, m["band"], P, rake=0.3, n=3.2)

    # 船首の甲板: 短い前の灯の柱と巻き上げ機
    S.winch("winch", X(4.9), 0.0, S.deck_at(hull, 4.9), m["iron"], m["fit"], m["rope"], P, r=0.32, width=1.7)
    S.post("mast", X(3.0), 0.0, S.deck_at(hull, 3.0), 5.6, 0.2, m["guide"], P)
    for s in (-1, 1):
        S.bollards(f"bf{s}", X(6.9), s * 2.5, S.deck_at(hull, 6.9, 2.5), m["iron"], P, r=0.18, h=0.5, gap=0.7, base=(1.2, 0.5))

    # 夜の灯り: 前の灯は操舵室の前の屋根の下、尾灯は船尾の壁の外の面。操舵室と前の面の窓は光らせない
    S.lamp("head", bx1 + 0.02, 6.5, 1, m["lamp"], m["dark"], P, w=0.6, h=0.36, rim=0.05)
    S.lamp("stern", -L / 2 + 0.01, hull.zd(L) - 0.1, -1, m["tail"], m["dark"], P)
    litwin.align(P)
    return P
