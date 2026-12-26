"""海の油槽船（pak256_tanker。#1277）の Blender モデル。MIT License。

tools/blender/run.py が読む（docs/blender-art.md の「モデルの決まり」）。変種は向きの名前（V.DIRECTIONS の 8 つ）。
実物 42m の中型船（実物比例）: 長さ 25 単位 = 41.25m・幅 9m。胴の真ん中が基準点で水路の中心、喫水線が z = 0。
船尾に船室・操舵室・煙突、前は一段高い船首楼、間は緑のタンクの甲板（一段高いタンクの上面 TANK に、ふた・配管・荷役の管・通路）。
開いた倉の貨物船・客室の並ぶ旅客船と、甲板の色と形で見分ける。上端は運河のトンネルの口（高さ 8.0m）に収める。
"""
import math
import os
import sys

from common import box, pivot

import vehicles as V

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "blender"))
import litwin  # noqa: E402
import parts_ship as S  # noqa: E402

CELL = 512
ORIGIN_Y = 320
VARIANTS = ("s", "w", "sw", "se", "n", "e", "ne", "nw")   # V.DIRECTIONS（dat の emptyimage の順）

REAL_LENGTH_M = 42.0
L = V.length_units(REAL_LENGTH_M) * V.M_PER_UNIT   # 描く長さ（41.25m）
HALF = 4.5                   # width_m 9.0 の半分
BOW = 0.2 * L
HULL_Z = 2.0
HOUSE = (0.74, 0.95, 0.80, 2.0, 4.6)      # 船尾の船室（船首からの始め・終わりの割合、幅の割合、下、上）
BRIDGE = (0.75, 0.86, 0.68, 4.6, 6.6)     # 操舵室
FUNNEL = (0.88, 0.94, 0.28, 4.6, 7.3)
TANK = (0.18, 0.70, 0.68, 2.0, 2.75)      # タンクの上面（甲板より一段高い）
FORE = 5.6                   # 船首楼の後ろの端（船首から m）
FORE_H = 0.85                # 船首楼の甲板の、甲板からの高さ
WALK_Z = 3.15                # 通路の床
BOOT_Z = 0.55


def materials():
    m = {}
    m["hull"] = S.hull_paint("k_hull", S.UNDER, S.target((120, 44, 38)), BOOT_Z, streak=0.08)   # 喫水線の帯は錆止めの赤
    S.company_hull(m["hull"], BOOT_Z)
    S.hull_seams(m["hull"], BOOT_Z, [L / 2 - b for b in (11.0, 18.5, 26.0, 33.5)], width=0.26)
    m["bulwark"] = S.paint("k_bulwark", S.UNDER, rough=0.6, noise=(4.0, 0.06))
    S.company_hull(m["bulwark"], -99.0)
    m["deck"] = S.paint("k_deck", S.target((64, 100, 82), S.TOP), rough=0.75, noise=(1.4, 0.08), spec=0.15)   # 緑の鉄の甲板
    m["tank"] = S.paint("k_tank", S.target((92, 138, 112), S.TOP), rough=0.7, noise=(1.4, 0.06), spec=0.15)
    m["seam"] = S.paint("k_seam", S.target((58, 92, 76), S.TOP), rough=0.75, spec=0.15)
    m["white"] = S.paint("k_white", (0.98, 0.96, 0.88), rough=0.5)
    m["roof"] = S.paint("k_roof", S.target((156, 158, 156), S.TOP), rough=0.7, noise=None, spec=0.2)
    m["top"] = S.paint("k_top", S.target((196, 178, 138), S.TOP), rough=0.6, noise=None, spec=0.2)
    m["funnel"] = S.two_tone("k_funnel", S.UNDER, S.srgb((52, 52, 56)), FUNNEL[4] - 0.55, rough=0.6)
    S.company_funnel(m["funnel"], FUNNEL[4] - 0.55)
    m["glass"] = S.glass("k_glass", S.target((52, 68, 90)))
    m["frame"] = S.paint("k_frame", S.srgb((92, 94, 98)), rough=0.5)
    m["soot"] = S.paint("k_soot", S.srgb((26, 26, 28)), rough=0.9, spec=0.1)
    m["dark"] = S.paint("k_dark", S.srgb((46, 46, 50)), rough=0.6)
    m["pipe"] = S.paint("k_pipe", S.srgb((214, 208, 190)), rough=0.5)
    m["pipe2"] = S.paint("k_pipe2", S.srgb((196, 88, 52)), rough=0.5)
    m["lid"] = S.paint("k_lid", S.srgb((206, 204, 190)), rough=0.5)
    m["walk"] = S.paint("k_walk", S.target((150, 146, 134), S.TOP), rough=0.7, spec=0.2)
    m.update(S.fittings("k"))
    S.keep(m["dark"])
    return m


def forecastle(hull, m, P):
    """一段高い船首の甲板。壁は船体の続きの会社の色で、甲板の縁の低い壁を兼ねる"""
    side = [(b, y) for b, y in hull.plan() if b < FORE - 0.2] + [(FORE, hull.hw(FORE))]
    pts = [(0.0, 0.0)] + side + [(b, -y) for b, y in reversed(side)]
    loop = [(hull.X(b), y) for b, y in pts]
    zs = [hull.zd(b) for b, _ in pts]
    S._band("fore", loop, [z - 0.1 for z in zs], [z + FORE_H + 0.45 for z in zs], 0.2, m["bulwark"], P)
    inner = S.offset_loop(loop, 0.1)
    n = len(pts)
    verts = [(x, y, z + FORE_H) for (x, y), z in zip(inner, zs)]
    # 左右の組で横に張る（反りがあるので 1 枚の面にしない）
    faces = [(0, 1, n - 1)] + [(i, i + 1, n - 1 - i, n - i) for i in range(1, len(side))]
    S.solid("fore_deck", verts, faces, m["deck"], P, lambda c: (c[0], c[1], c[2] - 1.0))
    # 段の後ろの壁（白く塗って段を見せる）
    y = hull.hw(FORE) - 0.25
    box("fore_wall", hull.X(FORE) - 0.03, hull.X(FORE) + 0.05, -y, y, HULL_Z, hull.zd(FORE) + FORE_H + 0.3, m["white"], parent=P)


def pipe(name, x0, x1, y, z, r, m, P, k=12):
    """前後に走る管"""
    rings = [[(x, y + r * math.cos(2 * math.pi * i / k), z + r * math.sin(2 * math.pi * i / k)) for i in range(k)] for x in (x0, x1)]
    S.loft(name, rings, m, P, lambda c: ((x0 + x1) / 2, y, z), tip0=(x0, y, z), tip1=(x1, y, z))


def tank_deck(hull, m, P):
    """タンクの上面と、その上の物"""
    X = hull.X
    a, b, w, z0, z1 = TANK
    x0, x1, hw = X(b * L), X(a * L), w * HALF
    box("tank", x0, x1, -hw, hw, z0 - 0.1, z1, m["tank"], bevel=0.08, parent=P)
    n = 5
    for i in range(1, n):   # タンクの境の桁
        x = x0 + (x1 - x0) * i / n
        box(f"tseam{i}", x - 0.15, x + 0.15, -hw - 0.03, hw + 0.03, z0, z1 + 0.05, m["seam"], parent=P)
    for i in range(n):      # タンクのふた（左右 1 つずつ）
        x = x0 + (x1 - x0) * (i + 0.5) / n
        for s in (-1, 1):
            if i == 2:
                continue    # 真ん中は荷役の管
            S.post(f"lid{i}{s}", x, s * 2.15, z1 - 0.04, z1 + 0.42, 0.62, m["lid"], P, k=18)
            S.post(f"lid{i}{s}k", x, s * 2.15, z1 + 0.38, z1 + 0.55, 0.26, m["iron"], P)
    # 前後の管 2 本
    pipe("pipe_a", x0 - 0.8, x1 - 0.8, 0.55, z1 + 0.3, 0.2, m["pipe"], P)
    pipe("pipe_b", x0 - 0.8, x1 - 0.8, 1.15, z1 + 0.3, 0.2, m["pipe2"], P)
    # 荷役の管（横に 3 本、両舷の端に継ぎ手）
    xm = (x0 + x1) / 2
    for i in (-1, 0, 1):
        x = xm + i * 0.95
        S.drum(f"man{i}", x, -hw - 0.35, hw + 0.35, z1 + 0.62, 0.21, m["pipe2"] if i == 0 else m["pipe"], P)
        for s in (-1, 1):
            S.drum(f"man{i}{s}f", x, s * (hw + 0.2), s * (hw + 0.42), z1 + 0.62, 0.34, m["iron"], P)
            box(f"man{i}{s}l", x - 0.14, x + 0.14, s * (hw - 0.35) - 0.14, s * (hw - 0.35) + 0.14, z1 - 0.02, z1 + 0.5, m["iron"], parent=P)
    # 通路（船首楼から船尾の船室まで。床・脚と、左の手すりだけ: 両側に付けると白い線が重なり、横の向きで配管を隠した）
    wx0, wx1, yc, half = X(HOUSE[0] * L) - 0.02, X(FORE) + 0.1, -0.55, 0.42
    box("walk", wx0, wx1, yc - half, yc + half, WALK_Z - 0.14, WALK_Z, m["walk"], parent=P)
    k = 9
    for i in range(k + 1):
        x = wx0 + 0.2 + (wx1 - wx0 - 0.4) * i / k
        for s in (-1, 1):
            y = yc + s * half
            box(f"wleg{i}{s}", x - 0.09, x + 0.09, y - 0.09, y + 0.09, z0, WALK_Z + (0.7 if s < 0 else -0.05), m["white"], parent=P)
    y = yc - half
    box("wrail", wx0, wx1, y - 0.08, y + 0.08, WALK_Z + 0.56, WALK_Z + 0.74, m["white"], parent=P)
    # 荷役のホースを吊る柱と腕（荷役の管の前）
    xc = xm + 2.0
    S.post("crane", xc, 0.85, z1 - 0.04, z1 + 3.2, 0.2, m["band"], P)
    S.post("crane_f", xc, 0.85, z1 - 0.04, z1 + 0.4, 0.42, m["fit"], P)
    box("boom", xc - 4.2, xc + 0.3, 0.85 - 0.14, 0.85 + 0.14, z1 + 2.75, z1 + 3.05, m["band"], parent=P)


def build(variant):
    P = pivot("tanker", (0.0, 0.0, 0.0), V.HEADING[variant])
    m = S.even_panes(S.night(materials()), "k_pane")
    hull = S.Hull(L, HALF, BOW, deck_z=HULL_Z, sheer=(0.6, 0.25), rake=1.5, counter=0.8, stern_r=1.2)
    X = hull.X
    hull.build("hull", m["hull"], m["deck"], P)
    S.hawse("hawse", hull, 2.2, 1.95, 0.28, m["mark"], P)
    S.anchor("anchor", hull, 2.3, 1.9, m["mark"], P, h=0.8, w=1.2, t=0.24)
    S.bulwark("bulwark", hull.edge(-0.0), 0.5, 0.18, m["bulwark"], P, out=0.02)
    forecastle(hull, m, P)
    tank_deck(hull, m, P)

    # 船首楼の上: 巻き上げ機・係船柱・前マスト
    zf = lambda b: hull.zd(b) + FORE_H   # noqa: E731
    S.winch("winch", X(3.9), 0.0, zf(3.9), m["iron"], m["fit"], m["rope"], P, r=0.32, width=1.7)
    S.post("mast", X(2.3), 0.0, zf(2.3) - 0.1, zf(2.3) + 1.9, 0.2, m["band"], P)
    S.post("mast_foot", X(2.3), 0.0, zf(2.3) - 0.1, zf(2.3) + 0.35, 0.4, m["fit"], P)
    for s in (-1, 1):
        S.bollards(f"bf{s}", X(4.5), s * 2.4, zf(4.5), m["iron"], P, r=0.18, h=0.5, gap=0.7, base=(1.2, 0.5))
        S.bollards(f"ba{s}", X(40.1), s * 2.6, hull.zd(40.1), m["iron"], P, r=0.18, h=0.5, gap=0.7, base=(1.2, 0.5))

    # 船尾の船室
    a, b, w, z0, z1 = HOUSE
    hx0, hx1, hhw = X(b * L), X(a * L), w * HALF
    S.deckhouse("house", hx0, hx1, hhw, z0 - 0.15, z1, m["white"], m["roof"], P)
    mw = {"glass": m["glass"], "frame": m["frame"], "wall": m["white"]}
    doors = [(f, hx1 - 1.3, hx1 - 0.4) for f in "sp"]
    S.windows("hw", hx0, hx1, hhw, 3.1, 3.9, "framed", dict(mw, glass=m["window"]), P, faces="spa", pitch=1.7, width=0.9, margin=0.6, skip=doors)
    S.windows("hf", hx0, hx1, hhw, 3.25, 4.0, "framed", mw, P, faces="f", pitch=1.7, width=0.9, margin=0.5)
    for s in (-1, 1):
        S.door(f"door{s}", hx1 - 0.72, hhw, z0 + 0.25, z0 + 2.0, s, m["door"], m["glass"], P, width=0.72, pane=0.32)
    roof_z = z1 + 0.12
    S.bulwark("upper", S.rect_edge(hx0 - 0.14, hx1 + 0.14, hhw + 0.14, roof_z), 0.55, 0.14, m["white"], P, sink=0.04)

    # 操舵室
    a, b, w, z0, z1 = BRIDGE
    bx0, bx1, bhw = X(b * L), X(a * L), w * HALF
    S.deckhouse("bridge", bx0, bx1, bhw, z0, z1, m["white"], m["top"], P, eave=0.2)
    S.windows("bw", bx0, bx1, bhw, 5.6, 6.5, "band", mw, P, faces="spf", pitch=1.3, margin=0.35, mullion=0.18)
    top = z1 + 0.12
    S.bulwark("monkey", S.rect_edge(bx0 - 0.16, bx1 + 0.16, bhw + 0.16, top), 0.45, 0.14, m["white"], P, sink=0.04)
    S.radar("radar", (bx0 + bx1) / 2, 0.0, top, m["fit"], m["band"], P, h=0.45, bar=2.2)

    # 煙突と、両脇の救命艇
    a, b, w, z0, z1 = FUNNEL
    f = (X(b * L), X(a * L), w * HALF, roof_z - 0.1, z1)
    S.funnel("funnel", *f, m["funnel"], P, rake=0.3, n=2.2, m_hole=m["soot"])
    S.funnel_ring("fband", *f, z1 - 1.15, z1 - 0.82, m["band"], P, rake=0.3, n=2.2)
    S.funnel_ring("fbase", *f, roof_z - 0.05, roof_z + 0.22, m["fit"], P, rake=0.3, n=2.2, out=0.14)
    m_boat = S.two_tone("k_boat", S.srgb((236, 236, 230)), S.srgb((224, 112, 52)), roof_z + 0.3 + 0.4)   # 覆いは橙
    for s in (-1, 1):
        S.lifeboat(f"boat{s}", X(37.3), s * 2.6, roof_z + 0.3, 3.2, 1.25, 0.8, m_boat, m["fit"], P, deck_z=roof_z)

    # 夜の灯り（貨物船と同じ決まり）: 前の灯は操舵室の屋根の前の壁、尾灯は船尾の壁の外の面。操舵室の窓は光らせず、横と後ろの船室の窓を灯す
    S.lamp("head", bx1 + 0.17, top + 0.2, 1, m["lamp"], m["dark"], P, rim=0.08)
    S.lamp("stern", -L / 2 + 0.01, hull.zd(L) + 0.25, -1, m["tail"], m["dark"], P)
    litwin.align(P)
    return P
