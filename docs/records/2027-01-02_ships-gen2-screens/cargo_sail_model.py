"""風も使う貨物船（pak256_cargo_sail。2035 年。#1813）の Blender モデル。MIT License。

tools/blender/run.py が読む（docs/blender-art.md の「モデルの決まり」）。変種は "<行>_<向き>"。
見本の段階なので、帆の 2 案を行で分けてある（選んだら片方を消し、行を empty・Kohle だけにする）:
empty・Kohle = 回る円筒の帆、emptyW・KohleW = 硬い翼の帆。
実物 45m の中型船（実物比例）: 長さ 27 単位 = 44.55m・幅 9m。胴の真ん中が基準点で水路の中心、喫水線が z = 0。
操舵室は船首の側に置き（帆に前を遮られない。船尾に船楼のある貨物船と見分ける）、後ろへ帆 3 本と、その間の倉 2 つを並べる。煙突は無い。
積んだ絵は倉に石炭の山、船体が SINK だけ沈む。会社の色は、船体の側面が色1、帆の上の帯が色2。上端は運河のトンネルの口（高さ 8.0m）に収める。
"""
import math
import os
import random
import sys

from common import box, mat, pivot, player_zone

import vehicles as V
from road_vehicle_parts import split_variant

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "blender"))
import litwin  # noqa: E402
import parts_ship as S  # noqa: E402

CELL = 512
ORIGIN_Y = 320
ROWS = ("empty", "Kohle", "emptyW", "KohleW")
VARIANTS = tuple(f"{r}_{d}" for r in ROWS for d in V.DIRECTIONS)

REAL_LENGTH_M = 45.0
L = V.length_units(REAL_LENGTH_M) * V.M_PER_UNIT   # 描く長さ（44.55m）
HALF = 4.5                   # width_m 9.0 の半分
BOW = 0.2 * L
HULL_Z = 1.9
HOUSE = (6.0, 10.6, 3.35, 1.9, 4.3)         # 船首の側の船室（船首からの始め・終わり（m）、幅の半分、下、上）
BRIDGE = (6.2, 9.4, 2.9, 4.3, 6.2)          # 操舵室
HOLDS = ((15.2, 23.2), (26.8, 34.8))        # 倉
HOLD_HW = 3.3
HOLD_TOP = HULL_Z + 0.65
COAL_TOP = HULL_Z + 2.3
SAILS = (12.9, 25.0, 36.8)                  # 帆の真ん中（船首から m）
SAIL_TOP = 7.95
ROTOR_R = 0.88
WING = (4.5, 1.0, 22.0)                    # 翼の帆の前後の幅・厚さ（m）・船の向きからの回し（度）
AFT = (38.9, 42.3, 2.7, 1.9, 3.7)           # 船尾の機械室
BOOT_Z = 0.55
SINK = 0.3


class SeaHull(S.Draft, S.Hull):
    pass


def materials():
    m = {}
    m["hull"] = S.hull_paint("v_hull", S.UNDER, S.target((38, 84, 80)), BOOT_Z, streak=0.05)   # 喫水線の帯は青緑
    S.company_hull(m["hull"], BOOT_Z)
    S.hull_seams(m["hull"], BOOT_Z, [L / 2 - b for b in (12.9, 19.0, 25.0, 31.0, 36.8)], width=0.26)
    m["bulwark"] = S.paint("v_bulwark", S.UNDER, rough=0.6, noise=(4.0, 0.05))
    S.company_hull(m["bulwark"], -99.0)
    m["deck"] = S.paint("v_deck", S.target((132, 154, 158), S.TOP), rough=0.8, noise=(1.4, 0.05), spec=0.15)    # 青みの灰の甲板
    m["coaming"] = S.paint("v_coaming", S.srgb((176, 180, 176)), rough=0.6)
    m["hold"] = S.paint("v_hold", S.target((84, 72, 64), S.TOP), rough=0.9, noise=(1.5, 0.12), spec=0.1)
    S.cross_seams(m["hold"], [L / 2 - (a + (b - a) * k / 3) for a, b in HOLDS for k in (1, 2)], width=0.3, dark=0.6)
    m["lining"] = S.paint("v_lining", S.target((84, 72, 64), k=0.8), rough=0.9, noise=(5.0, 0.08))
    m["white"] = S.paint("v_white", (0.98, 0.97, 0.93), rough=0.45)
    m["roof"] = S.paint("v_roof", S.target((204, 208, 206), S.TOP), rough=0.6, noise=None, spec=0.2)
    m["sail"] = S.paint("v_sail", S.target((222, 224, 218)), rough=0.5, noise=None, spec=0.2)
    m["band2"] = S.paint("v_band2", S.UNDER, rough=0.5)
    player_zone(m["band2"], 4, True, shade="screen", k=1.0)
    m["plate"] = S.paint("v_plate", S.target((196, 200, 198), S.TOP), rough=0.5, noise=None, spec=0.2)
    m["base"] = S.paint("v_base", S.srgb((118, 126, 128)), rough=0.6)
    m["glass"] = S.glass("v_glass", S.target((48, 66, 86)))
    m["frame"] = S.paint("v_frame", S.srgb((92, 98, 102)), rough=0.5)
    m["dark"] = S.paint("v_dark", S.srgb((46, 46, 50)), rough=0.6)
    m.update(S.fittings("v"))
    S.keep(m["dark"])
    m["coal"] = mat("v_coal", (0.010, 0.010, 0.012), rough=0.7, spec=0.12, noise=(14.0, 0.5), bump=(18, 0.8))
    return m


def grid(name, x0, x1, hw, zf, m, P, nx, ny):
    """倉の中の格子の面（cargo_ship.py と同じ作り）"""
    verts = [(x0 + (x1 - x0) * i / nx, -hw + 2 * hw * j / ny) for i in range(nx + 1) for j in range(ny + 1)]
    verts = [(x, y, zf(x, y)) for x, y in verts]
    faces = [(i * (ny + 1) + j, i * (ny + 1) + j + 1, (i + 1) * (ny + 1) + j + 1, (i + 1) * (ny + 1) + j) for i in range(nx) for j in range(ny)]
    return S.solid(name, verts, faces, m, P, lambda c: (c[0], c[1], c[2] - 5.0))


def coal_heap(name, x0, x1, hw, floor, z_top, m, P, piles=2, seed=1813):
    """石炭の山（cargo_ship.py の coal_heap と同じ形。倉 1 つに円錐 piles 個）"""
    rnd = random.Random(seed)
    span = x1 - x0
    tops = [x0 + span * (k + 0.5) / piles for k in range(piles)]
    r = span / piles * 0.85

    def z(x, y):
        if min(x - x0, x1 - x, hw - abs(y)) < 1e-6:
            return floor + 0.02
        h = max((1 - min(1.0, math.hypot((x - c) / r, y / (hw * 1.25)))) ** 1.1 for c in tops)
        edge = min(1.0, (x - x0) / 0.8, (x1 - x) / 0.8, (hw - abs(y)) / 0.6)
        return floor + 0.02 + 0.4 * edge + (z_top - floor - 0.42) * h * edge + rnd.uniform(-0.07, 0.07) * edge
    return grid(name, x0, x1, hw, z, m, P, 40, 22)


def rotor(i, x, zd, m, P):
    """回る円筒の帆: 台・白い円筒・色2 の帯 2 本・広い円板"""
    S.post(f"rb{i}", x, 0.0, zd - 0.1, zd + 0.7, ROTOR_R + 0.45, m["base"], P, k=28)
    S.post(f"rc{i}", x, 0.0, zd + 0.65, SAIL_TOP - 0.2, ROTOR_R, m["sail"], P, k=32)
    for q, z in enumerate((SAIL_TOP - 1.35, SAIL_TOP - 3.0)):
        S.post(f"rs{i}{q}", x, 0.0, z, z + 0.7, ROTOR_R + 0.03, m["band2"], P, k=32)
    S.post(f"rp{i}", x, 0.0, SAIL_TOP - 0.24, SAIL_TOP, ROTOR_R + 0.42, m["plate"], P, k=32)


def wing(i, x, zd, m, P):
    """硬い翼の帆: 丸い前の縁ととがった後ろの縁の断面を立てる。上の帯が色2"""
    chord, thick, turn = WING
    a = math.radians(turn)

    def ring(z, out=0.0, k=14):
        half = []
        for j in range(k + 1):
            u = (1 - math.cos(math.pi * j / k)) / 2     # 前の縁 0 → 後ろの縁 1
            t = (thick / 2) * 2.6 * (math.sqrt(u) * 0.97 - 0.42 * u - 1.15 * u * u + 0.95 * u ** 3 - 0.35 * u ** 4)
            half.append((chord * (0.4 - u), max(0.05, t) + out))
        pts = half + [(p, -q) for p, q in reversed(half)]
        return [(x + p * math.cos(a) - q * math.sin(a), p * math.sin(a) + q * math.cos(a), z) for p, q in pts]

    def part(name, z0, z1, mm, out=0.0):
        r0, r1 = ring(z0, out), ring(z1, out)

        def inside(c):       # 断面の中心線の上の一番近い点
            p = max(-0.55 * chord, min(0.36 * chord, (c[0] - x) * math.cos(a) + c[1] * math.sin(a)))
            return (x + p * math.cos(a), p * math.sin(a), (z0 + z1) / 2)
        S.loft(name, [r0, r1], mm, P, inside, tip1=(x, 0.0, z1))
    S.post(f"wb{i}", x, 0.0, zd - 0.1, zd + 0.55, 1.15, m["base"], P, k=24)
    part(f"wc{i}", zd + 0.5, SAIL_TOP - 0.03, m["sail"])
    part(f"ws{i}", SAIL_TOP - 1.5, SAIL_TOP - 0.6, m["band2"], out=0.03)


def build(variant):
    row, d = split_variant(variant)
    laden = row.startswith("Kohle")
    sink = SINK if laden else 0.0
    P = pivot("cargo_sail", (0.0, 0.0, -sink), V.HEADING[d])
    m = S.even_panes(S.night(materials()), "v_pane")
    hull = SeaHull(L, HALF, BOW, deck_z=HULL_Z, sheer=(0.9, 0.2), rake=0.5, counter=0.6, stern_r=1.6)
    hull.sink = sink
    X = hull.X
    hull.build("hull", m["hull"], m["deck"], P)
    S.hawse("hawse", hull, 2.0, 2.0, 0.26, m["mark"], P)
    S.bulwark("bulwark", hull.edge(), 0.6, 0.18, m["bulwark"], P, out=0.02)

    # 倉 2 つ
    for i, (b0, b1) in enumerate(HOLDS):
        x0, x1, hw = X(b1), X(b0), HOLD_HW
        floor = HULL_Z + 0.16
        S._band(f"coam{i}", S.rect_loop(x0, x1, hw), [HULL_Z - 0.05] * 4, [HOLD_TOP] * 4, 0.26, m["coaming"], P)
        S._band(f"lin{i}", S.rect_loop(x0, x1, hw), [HULL_Z + 0.1] * 4, [HOLD_TOP - 0.03] * 4, 0.04, m["lining"], P, out=0.26)
        grid(f"floor{i}", x0 + 0.31, x1 - 0.31, hw - 0.31, lambda x, y: floor, m["hold"], P, 8, 2)
        if laden:
            coal_heap(f"coal{i}", x0 + 0.32, x1 - 0.32, hw - 0.32, floor, COAL_TOP, m["coal"], P, seed=1813 + i)

    # 帆 3 本
    for i, b in enumerate(SAILS):
        (wing if row.endswith("W") else rotor)(i, X(b), S.deck_at(hull, b), m, P)

    # 船首の側の船室と操舵室
    mw = {"glass": m["glass"], "frame": m["frame"], "wall": m["white"]}
    lit = dict(mw, glass=m["window"])
    b0, b1, hhw, z0, z1 = HOUSE
    hx0, hx1 = X(b1), X(b0)
    S.deckhouse("house", hx0, hx1, hhw, z0 - 0.1, z1, m["white"], m["roof"], P)
    S.windows("hw", hx0, hx1, hhw, 2.95, 3.75, "framed", lit, P, faces="sp", pitch=1.5, width=0.9, margin=0.35)
    S.windows("ha", hx0, hx1, hhw, 2.95, 3.75, "framed", lit, P, faces="a", pitch=1.6, width=0.9, margin=0.5)
    b0, b1, bhw, z0, z1 = BRIDGE
    bx0, bx1 = X(b1), X(b0)
    S.deckhouse("bridge", bx0, bx1, bhw, z0, z1, m["white"], m["roof"], P, eave=0.22)
    S.windows("bw", bx0, bx1, bhw, 4.95, 5.85, "band", mw, P, faces="spfa", pitch=1.25, margin=0.3, mullion=0.18)

    # 船尾の機械室（平らな屋根に灰色の蓋）
    b0, b1, ahw, z0, z1 = AFT
    ax0, ax1 = X(b1), X(b0)
    S.deckhouse("aft", ax0, ax1, ahw, z0 - 0.1, z1, m["white"], m["roof"], P)
    S.windows("aw", ax0, ax1, ahw, 2.65, 3.35, "framed", lit, P, faces="spa", pitch=1.6, width=0.9, margin=0.45)
    box("lid", ax0 + 0.7, ax1 - 0.7, -1.4, 1.4, z1 + 0.08, z1 + 0.34, m["base"], bevel=0.04, parent=P)
    S.winch("winch", X(3.9), 0.0, S.deck_at(hull, 3.9), m["iron"], m["fit"], m["rope"], P, r=0.3, width=1.5)

    # 夜の灯り: 前の灯は操舵室の前の窓の下、尾灯は船尾の壁の外の面
    S.lamp("head", bx1 + 0.02, 4.64, 1, m["lamp"], m["dark"], P, w=0.6, h=0.32, rim=0.05)
    S.lamp("stern", -L / 2 + 0.01, hull.zd(L) + 0.25, -1, m["tail"], m["dark"], P)
    litwin.align(P)
    return P
