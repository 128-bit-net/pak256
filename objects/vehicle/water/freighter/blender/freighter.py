"""海の雑貨船（pak256_freighter。#1277）の Blender モデル。MIT License。

tools/blender/run.py が読む（docs/blender-art.md の「モデルの決まり」）。変種は "<行>_<向き>"（行 = empty・Moebel・canned_food、向きは V.DIRECTIONS）。
実物 42m の中型船（実物比例）: 長さ 25 単位 = 41.25m・幅 9m。胴の真ん中が基準点で水路の中心、喫水線が z = 0。
船室・操舵室・煙突を胴の真ん中に置き、前と後ろに倉口 2 つずつと、荷を吊る柱と腕を立てる（船尾に船室があり、1 つの長い倉の開く貨物船・
緑の甲板の油槽船と見分ける）。0 行 = 空（倉口が開いて暗い倉の内が見える）、1 行 = 積んだ絵（倉口をシートで覆い、甲板にも木箱を積み、
船体が SINK だけ沈む）。上端は運河のトンネルの口（高さ 8.0m）に収める。
"""
import math
import os
import sys

from common import box, pivot

import vehicles as V
from road_vehicle_parts import split_variant

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "blender"))
import litwin  # noqa: E402
import parts_ship as S  # noqa: E402

CELL = 512
ORIGIN_Y = 320
ROWS = ("empty", "Moebel")
VARIANTS = tuple(f"{r}_{d}" for r in ROWS for d in V.DIRECTIONS)

REAL_LENGTH_M = 42.0
L = V.length_units(REAL_LENGTH_M) * V.M_PER_UNIT   # 描く長さ（41.25m）
HALF = 4.5                   # width_m 9.0 の半分
BOW = 0.2 * L
HULL_Z = 2.0
HOUSE = (0.41, 0.63, 0.82, 2.0, 4.5)      # 船室（船首からの始め・終わりの割合、幅の割合、下、上）
BRIDGE = (0.42, 0.51, 0.72, 4.5, 6.9)     # 操舵室
FUNNEL = (0.55, 0.61, 0.28, 4.5, 7.2)
HATCHES = ((5.6, 9.6), (11.6, 16.0), (27.0, 31.2), (33.2, 37.0))   # 倉口（船首からの始め・終わり、m）
HATCH_HW = 2.45
MASTS = ((10.6, -1, 1), (32.2, -1, 1))    # 荷を吊る柱（船首からの距離、腕の向き）
MAST_TOP = 7.2
BOOT_Z = 0.6
SINK = 0.25                  # 積んだ絵で船体を沈める量


class SeaHull(S.Draft, S.Hull):
    pass


def materials():
    m = {}
    m["hull"] = S.hull_paint("g_hull", S.UNDER, S.target((120, 44, 38)), BOOT_Z, streak=0.08)   # 喫水線の帯は錆止めの赤
    S.company_hull(m["hull"], BOOT_Z)
    S.hull_seams(m["hull"], BOOT_Z, [L / 2 - b for b in (11.0, 18.5, 26.0, 33.5)], width=0.26)
    m["bulwark"] = S.paint("g_bulwark", S.UNDER, rough=0.6, noise=(4.0, 0.06))
    S.company_hull(m["bulwark"], -99.0)
    m["deck"] = S.deck_planks("g_deck", S.srgb((176, 146, 106)))
    S.deck_seams(m["deck"], pitch=1.75, width=0.24, dark=0.8, length=5.0)
    m["white"] = S.paint("g_white", (0.98, 0.96, 0.88), rough=0.5)
    m["roof"] = S.deck_planks("g_roof", S.srgb((166, 136, 100)))
    m["top"] = S.paint("g_top", S.target((150, 156, 158), S.TOP), rough=0.6, noise=None, spec=0.2)
    m["funnel"] = S.two_tone("g_funnel", S.UNDER, S.srgb((52, 52, 56)), FUNNEL[4] - 0.6, rough=0.6)
    S.company_funnel(m["funnel"], FUNNEL[4] - 0.6)
    m["glass"] = S.glass("g_glass", S.target((52, 68, 90)))
    m["frame"] = S.paint("g_frame", S.srgb((92, 94, 98)), rough=0.5)
    m["soot"] = S.paint("g_soot", S.srgb((26, 26, 28)), rough=0.9, spec=0.1)
    m["dark"] = S.paint("g_dark", S.srgb((46, 46, 50)), rough=0.6)
    m["mast"] = S.paint("g_mast", S.srgb((218, 180, 112)), rough=0.5)       # 柱と腕は黄土
    m["coaming"] = S.paint("g_coaming", S.srgb((150, 154, 152)), rough=0.6)
    m["pit"] = S.paint("g_pit", S.target((62, 50, 42), S.TOP), rough=0.9, noise=(1.5, 0.15), spec=0.1)
    m["pitbeam"] = S.paint("g_pitbeam", S.srgb((120, 98, 74)), rough=0.85, spec=0.1)
    m["tarp"] = S.paint("g_tarp", S.target((108, 116, 92), S.TOP), rough=0.9, noise=(1.2, 0.08), spec=0.1)     # 倉口のシート
    m["batten"] = S.paint("g_batten", S.srgb((76, 80, 66)), rough=0.8)
    m["crate"] = S.paint("g_crate", S.target((200, 156, 98), S.TOP), rough=0.8, noise=(2.0, 0.08), spec=0.1)
    m["crate2"] = S.paint("g_crate2", S.target((178, 108, 84), S.TOP), rough=0.8, noise=(2.0, 0.08), spec=0.1)
    m["slat"] = S.paint("g_slat", S.srgb((112, 78, 48)), rough=0.8)
    m.update(S.fittings("g"))
    S.keep(m["dark"])
    return m


def rod(name, a, b, r, m, P, k=10):
    """2 点の間の丸い棒"""
    ax = S._norm(S._sub(b, a))
    u = S._norm(S._cross(ax, (0.0, 1.0, 0.0)))
    v = S._cross(ax, u)
    rings = [[tuple(c[q] + r * (math.cos(2 * math.pi * i / k) * u[q] + math.sin(2 * math.pi * i / k) * v[q]) for q in range(3)) for i in range(k)]
             for c in (a, b)]

    def inside(c):
        t = sum((c[q] - a[q]) * ax[q] for q in range(3))
        n = math.dist(a, b)
        t = min(n * 0.9, max(n * 0.1, t))
        return tuple(a[q] + ax[q] * t for q in range(3))
    S.loft(name, rings, m, P, inside, tip0=a, tip1=b)


def crate(name, x0, x1, y0, y1, z, h, m_body, m_slat, P):
    """木箱（板の帯を上下と真ん中に巻く）"""
    box(name, x0, x1, y0, y1, z, z + h, m_body, parent=P)
    for k, x in enumerate((x0 + 0.02, (x0 + x1) / 2 - 0.1, x1 - 0.22)):
        box(f"{name}_v{k}", x, x + 0.2, y0 - 0.04, y1 + 0.04, z + 0.01, z + h + 0.04, m_slat, parent=P)


def hatch(i, hull, laden, m, P):
    """倉口: 縁と、空の絵は暗い倉の内（はりと、脇に寄せた蓋の板）、積んだ絵はシートと押さえの帯"""
    b0, b1 = HATCHES[i]
    x0, x1, hw = hull.X(b1), hull.X(b0), HATCH_HW
    base = max(S.deck_at(hull, b0), S.deck_at(hull, b1))
    top = base + 0.75
    S._band(f"coam{i}", S.rect_loop(x0, x1, hw), [HULL_Z - 0.05] * 4, [top] * 4, 0.22, m["coaming"], P)
    if laden:
        box(f"tarp{i}", x0 - 0.06, x1 + 0.06, -hw - 0.06, hw + 0.06, top - 0.3, top + 0.16, m["tarp"], bevel=0.1, parent=P)
        for k in (0.0, 0.5, 1.0):
            x = x0 + 0.3 + (x1 - x0 - 0.6) * k
            box(f"batten{i}{k}", x - 0.09, x + 0.09, -hw - 0.09, hw + 0.09, top - 0.32, top + 0.21, m["batten"], parent=P)
        return top + 0.2
    box(f"pit{i}", x0 + 0.2, x1 - 0.2, -hw + 0.2, hw - 0.2, base - 0.3, base + 0.12, m["pit"], parent=P)
    for k in (1, 2):
        x = x0 + (x1 - x0) * k / 3
        box(f"beam{i}{k}", x - 0.12, x + 0.12, -hw + 0.15, hw - 0.15, top - 0.36, top - 0.1, m["pitbeam"], parent=P)
    return top


def build(variant):
    row, d = split_variant(variant)
    laden = row != "empty"
    sink = SINK if laden else 0.0
    P = pivot("freighter", (0.0, 0.0, -sink), V.HEADING[d])
    m = S.even_panes(S.night(materials()), "g_pane")
    hull = SeaHull(L, HALF, BOW, deck_z=HULL_Z, sheer=(1.0, 0.45), rake=1.7, counter=1.0, stern_r=2.2)
    hull.sink = sink
    X = hull.X
    hull.build("hull", m["hull"], m["deck"], P)
    S.hawse("hawse", hull, 2.2, 2.2, 0.28, m["mark"], P)
    S.anchor("anchor", hull, 2.3, 2.15, m["mark"], P, h=0.8, w=1.2, t=0.24)
    S.bulwark("bulwark", hull.edge(), 0.6, 0.18, m["bulwark"], P, out=0.02)

    tops = [hatch(i, hull, laden, m, P) for i in range(len(HATCHES))]
    if laden:   # 甲板の積み荷の木箱（真ん中寄りの倉口の上）
        for i, spots in ((1, ((0.2, 1.9, -2.1, -0.2, 1.1, 0), (0.25, 2.0, 0.1, 2.0, 0.8, 1), (2.3, 4.1, -1.9, 0.2, 0.8, 1), (2.35, 4.0, 0.5, 2.1, 1.2, 0))),
                         (2, ((0.2, 2.0, -2.0, 0.0, 0.8, 1), (0.3, 1.8, 0.3, 2.1, 1.2, 0), (2.2, 3.9, -2.1, -0.3, 1.15, 0), (2.3, 4.0, 0.0, 2.0, 0.8, 1)))):
            x0 = X(HATCHES[i][1])
            for k, (a, b, y0, y1, h, c) in enumerate(spots):
                crate(f"crate{i}{k}", x0 + a, x0 + b, y0, y1, tops[i], h, m["crate2" if c else "crate"], m["slat"], P)

    # 荷を吊る柱と、斜めの腕（柱ごとに前と後ろへ 1 本ずつ。左右にずらす）
    for i, (b, *ways) in enumerate(MASTS):
        zd = S.deck_at(hull, b)
        box(f"house_m{i}", X(b) - 0.6, X(b) + 0.6, -1.5, 1.5, zd - 0.1, zd + 0.9, m["white"], bevel=0.04, parent=P)
        S.post(f"mast{i}", X(b), 0.0, zd, MAST_TOP, 0.24, m["mast"], P, r1=0.18)
        box(f"cross{i}", X(b) - 0.13, X(b) + 0.13, -1.1, 1.1, 6.3, 6.56, m["mast"], parent=P)
        for w in ways:
            y = w * 0.75
            rod(f"boom{i}{w}", (X(b) + w * 0.3, y, zd + 1.1), (X(b) + w * 4.3, y, 6.0), 0.15, m["mast"], P)

    # 真ん中の船室
    a, b, w, z0, z1 = HOUSE
    hx0, hx1, hhw = X(b * L), X(a * L), w * HALF
    S.deckhouse("house", hx0, hx1, hhw, z0 - 0.15, z1, m["white"], m["roof"], P)
    mw = {"glass": m["glass"], "frame": m["frame"], "wall": m["white"]}
    doors = [(f, hx0 + 0.4, hx0 + 1.3) for f in "sp"]
    S.windows("hw", hx0, hx1, hhw, 3.05, 3.85, "framed", dict(mw, glass=m["window"]), P, faces="sp", pitch=1.7, width=0.9, margin=0.6, skip=doors)
    S.windows("hf", hx0, hx1, hhw, 3.2, 3.95, "framed", mw, P, faces="fa", pitch=1.7, width=0.9, margin=0.5)
    for s in (-1, 1):
        S.door(f"door{s}", hx0 + 0.85, hhw, z0 + 0.2, z0 + 1.95, s, m["door"], m["glass"], P, width=0.72, pane=0.32)
    roof_z = z1 + 0.12
    S.bulwark("upper", S.rect_edge(hx0 - 0.14, hx1 + 0.14, hhw + 0.14, roof_z), 0.55, 0.14, m["white"], P, sink=0.04)

    # 操舵室
    a, b, w, z0, z1 = BRIDGE
    bx0, bx1, bhw = X(b * L), X(a * L), w * HALF
    S.deckhouse("bridge", bx0, bx1, bhw, z0, z1, m["white"], m["top"], P, eave=0.2)
    S.windows("bw", bx0, bx1, bhw, 5.5, 6.4, "band", mw, P, faces="spf", pitch=1.3, margin=0.35, mullion=0.18)
    top = z1 + 0.12
    S.bulwark("monkey", S.rect_edge(bx0 - 0.16, bx1 + 0.16, bhw + 0.16, top), 0.45, 0.14, m["white"], P, sink=0.04)

    # 煙突と、両脇の救命艇
    a, b, w, z0, z1 = FUNNEL
    f = (X(b * L), X(a * L), w * HALF, roof_z - 0.1, z1)
    S.funnel("funnel", *f, m["funnel"], P, rake=0.35, n=2.2, m_hole=m["soot"])
    S.funnel_ring("fband", *f, z1 - 1.25, z1 - 0.9, m["band"], P, rake=0.35, n=2.2)
    S.funnel_ring("fbase", *f, roof_z - 0.05, roof_z + 0.22, m["fit"], P, rake=0.35, n=2.2, out=0.14)
    m_boat = S.two_tone("g_boat", S.srgb((236, 236, 230)), S.srgb((200, 188, 160)), roof_z + 0.3 + 0.4)
    for s in (-1, 1):
        S.lifeboat(f"boat{s}", X(23.7), s * 2.6, roof_z + 0.3, 3.4, 1.3, 0.8, m_boat, m["fit"], P, deck_z=roof_z)

    # 船首と船尾の甲板
    S.winch("winch", X(4.0), 0.0, S.deck_at(hull, 4.0), m["iron"], m["fit"], m["rope"], P, r=0.32, width=1.7)
    S.hatch("steer", X(39.7), X(38.2), -0.9, 0.9, S.deck_at(hull, 39.0), 0.6, m["vent"], m["iron"], P, parts=1)
    for s in (-1, 1):
        S.bollards(f"ba{s}", X(38.8), s * 2.7, S.deck_at(hull, 38.8, 2.7), m["iron"], P, r=0.18, h=0.5, gap=0.7, base=(1.2, 0.5))

    # 夜の灯り: 前の灯は操舵室の屋根の前の壁、尾灯は船尾の壁の外の面。操舵室と前後の面の窓は光らせず、横の船室の窓を灯す
    S.lamp("head", bx1 + 0.17, top + 0.2, 1, m["lamp"], m["dark"], P, rim=0.08)
    S.lamp("stern", -L / 2 + 0.01, hull.zd(L) + 0.3, -1, m["tail"], m["dark"], P)
    litwin.align(P)
    return P
