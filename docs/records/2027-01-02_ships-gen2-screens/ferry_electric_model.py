"""電気フェリー（pak256_ferry_electric。2030 年。#1813）の Blender モデル。MIT License。

tools/blender/run.py が読む（docs/blender-art.md の「モデルの決まり」）。変種は 8 方向（V.DIRECTIONS）。
実物 30m の中型船（実物比例）: 長さ 18 単位 = 29.7m・幅 8m。胴の真ん中が基準点で水路の中心、喫水線が z = 0。
煙突は無い。長い客室の平らな屋根に太陽電池の板（暗い青の格子）を敷き、操舵室は船首の側に低く載せる。後ろの甲板に電池の箱を 2 つ置く。
会社の色は、船体の側面が色1、客室の屋根の縁の帯が色2。
"""
import os
import sys

from common import box, pivot, player_mat

import vehicles as V

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "blender"))
import litwin  # noqa: E402
import parts_ship as S  # noqa: E402

CELL = 512
ORIGIN_Y = 320
VARIANTS = ("s", "w", "sw", "se", "n", "e", "ne", "nw")   # V.DIRECTIONS

REAL_LENGTH_M = 30.0
L = V.length_units(REAL_LENGTH_M) * V.M_PER_UNIT   # 描く長さ（29.7m）
HALF = 4.0                   # width_m 8.0 の半分
BOW = 0.24 * L
HULL_Z = 1.6
HOUSE = (0.235, 0.855, 0.86, 1.6, 4.3)      # 客室（船首からの始め・終わりの割合、幅の割合、下、上）
BRIDGE = (0.265, 0.41, 0.62, 4.3, 6.2)      # 操舵室
SOLAR = (0.445, 0.835)                      # 太陽電池の板の並ぶ範囲
CELLS = (6, 3)                              # 板の数（前後・左右）
BOOT_Z = 0.45


def materials():
    m = {}
    m["hull"] = S.hull_paint("e_hull", S.UNDER, S.target((40, 92, 84)), BOOT_Z, streak=0.03)   # 喫水線の帯は青緑
    S.company_hull(m["hull"], BOOT_Z)
    m["deck"] = S.deck_planks("e_deck", S.srgb((178, 160, 128)))
    S.deck_seams(m["deck"], pitch=1.75, width=0.24, dark=0.82, length=5.0)
    m["white"] = S.paint("e_white", (0.98, 0.97, 0.93), rough=0.45)
    m["roof"] = S.paint("e_roof", S.target((206, 208, 204), S.TOP), rough=0.6, noise=None, spec=0.2)
    m["solar"] = S.paint("e_solar", S.target((30, 58, 106), S.TOP), rough=0.35, noise=None, spec=0.25)
    m["solar2"] = S.paint("e_solar2", S.target((40, 74, 128), S.TOP), rough=0.35, noise=None, spec=0.25)
    m["rack"] = S.paint("e_rack", S.target((150, 164, 182), S.TOP), rough=0.5, noise=None, spec=0.2)      # 板の間に見える明るい枠
    m["glass"] = S.glass("e_glass", S.target((46, 66, 86)))
    m["frame"] = S.paint("e_frame", S.srgb((104, 112, 116)), rough=0.5)
    m["dark"] = S.paint("e_dark", S.srgb((46, 46, 50)), rough=0.6)
    m["stripe"] = player_mat(S.paint("e_stripe", S.UNDER, rough=0.5), 4, sub=True)
    m["stripe_f"] = player_mat(S.paint("e_stripe_f", S.UNDER, rough=0.5), 5, sub=True)
    m["stripe_a"] = player_mat(S.paint("e_stripe_a", S.UNDER, rough=0.5), 3, sub=True)
    m["battery"] = S.paint("e_battery", S.target((196, 200, 198), S.TOP), rough=0.5, noise=None, spec=0.2)
    m["green"] = S.paint("e_green", S.target((70, 158, 96)), rough=0.5, noise=None)
    m.update(S.fittings("e"))
    S.keep(m["dark"])
    return m


def build(variant):
    P = pivot("ferry_electric", (0.0, 0.0, 0.0), V.HEADING[variant])
    m = S.even_panes(S.night(materials()), "e_pane")
    hull = S.Hull(L, HALF, BOW, deck_z=HULL_Z, sheer=(0.4, 0.0), rake=0.4, counter=0.3, stern_r=1.3)
    X = hull.X
    hull.build("hull", m["hull"], m["deck"], P)
    S.bulwark("bulwark", hull.edge(), 0.7, 0.18, m["white"], P)

    # 客室と、大きな窓の列
    mw = {"glass": m["glass"], "frame": m["frame"], "wall": m["white"]}
    lit = dict(mw, glass=m["window"])
    a, b, w, _, top = HOUSE
    hx0, hx1, hhw = X(b * L), X(a * L), w * HALF
    box("house", hx0, hx1, -hhw, hhw, 1.45, top, m["white"], bevel=0.06, parent=P)
    doors = [(f, hx0 + 0.45, hx0 + 1.35) for f in "sp"]
    S.windows("hw", hx0, hx1, hhw, 2.5, 3.45, "framed", lit, P, faces="sp", pitch=1.95, width=1.4, margin=0.45, frame=0.1, skip=doors)
    S.windows("hx", hx0, hx1, hhw, 2.5, 3.45, "framed", mw, P, faces="fa", pitch=1.95, width=1.4, margin=0.5, frame=0.1)
    for s in (-1, 1):
        S.door(f"door{s}", hx0 + 0.9, hhw, 1.9, 3.55, s, m["frame"], m["glass"], P, width=0.8, pane=0.4)

    # 屋根: 張り出した板と、縁の色2 の帯
    e = 0.3
    rx0, rx1, rhw = hx0 - e, hx1 + e, hhw + e
    roof_z = top + 0.2
    box("roof", rx0 + 0.05, rx1 - 0.05, -rhw + 0.05, rhw - 0.05, top - 0.25, roof_z, m["roof"], parent=P)
    for s in (-1, 1):
        y0, y1 = sorted((s * (rhw - 0.06), s * rhw))
        box(f"edge{s}", rx0, rx1, y0, y1, top - 0.24, roof_z + 0.02, m["stripe"], parent=P)
    box("edge_f", rx1 - 0.06, rx1 + 0.01, -rhw + 0.01, rhw - 0.01, top - 0.24, roof_z + 0.01, m["stripe_f"], parent=P)
    box("edge_a", rx0 - 0.01, rx0 + 0.06, -rhw + 0.01, rhw - 0.01, top - 0.24, roof_z + 0.01, m["stripe_a"], parent=P)

    # 太陽電池: 明るい台の上に、暗い青の板を格子に並べる（間の枠が明るい線になる）
    sx0, sx1, shw = X(SOLAR[1] * L), X(SOLAR[0] * L), hhw - 0.15
    box("rack", sx0, sx1, -shw, shw, roof_z - 0.02, roof_z + 0.14, m["rack"], parent=P)
    nx, ny = CELLS
    px, py, g = (sx1 - sx0) / nx, 2 * shw / ny, 0.13
    for i in range(nx):
        for j in range(ny):
            box(f"pv{i}{j}", sx0 + px * i + g, sx0 + px * (i + 1) - g, -shw + py * j + g, -shw + py * (j + 1) - g, roof_z + 0.1, roof_z + 0.24,
                m["solar2" if (i + j) % 2 else "solar"], parent=P)

    # 操舵室（前の壁は幅いっぱいの窓）と、屋根の低い帆柱
    a, b, w, _, btop = BRIDGE
    bx0, bx1, bhw = X(b * L), X(a * L), w * HALF
    S.deckhouse("bridge", bx0, bx1, bhw, roof_z - 0.1, btop, m["white"], m["roof"], P, eave=0.26, roof_t=0.16)
    S.windows("bw", bx0, bx1, bhw, 4.95, 5.85, "band", mw, P, faces="spfa", pitch=1.25, margin=0.25, mullion=0.18)
    S.post("mast", bx0 + 0.7, 0.0, btop, 7.5, 0.15, m["white"], P)
    box("lid", bx0 + 1.5, bx1 - 0.9, -1.1, 1.1, btop + 0.1, btop + 0.3, m["rack"], bevel=0.03, parent=P)

    # 後ろの甲板の電池の箱 2 つ（緑の帯）、前の甲板の長椅子と係船柱
    zd = S.deck_at(hull, 27.3, 1.3)
    for s in (-1, 1):
        y0, y1 = sorted((s * 0.35, s * 2.25))
        x0, x1 = X(28.5), X(26.6)
        box(f"bat{s}", x0, x1, y0, y1, zd - 0.05, zd + 1.4, m["battery"], bevel=0.05, parent=P)
        box(f"batg{s}", x0 - 0.03, x1 + 0.03, y0 - 0.03, y1 + 0.03, zd + 0.75, zd + 1.05, m["green"], parent=P)
    S.bench("bench", X(5.3), -1.5, 1.5, S.deck_at(hull, 5.3), m["door"], P, sgn=1, seat=0.7, h=0.4)
    for s in (-1, 1):
        S.bollards(f"bf{s}", X(3.4), s * 1.7, S.deck_at(hull, 3.4, 1.7), m["iron"], P, r=0.16, h=0.45, gap=0.6, base=(1.1, 0.45))

    # 夜の灯り: 前の灯は操舵室の前の窓の下、尾灯は船尾の壁の外の面
    S.lamp("head", bx1 + 0.02, 4.72, 1, m["lamp"], m["dark"], P, w=0.6, h=0.3, rim=0.05)
    S.lamp("stern", -L / 2 + 0.01, hull.zd(L) + 0.35, -1, m["tail"], m["dark"], P)
    litwin.align(P)
    return P
