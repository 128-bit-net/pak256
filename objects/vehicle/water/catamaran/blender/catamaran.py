"""高速の双胴の旅客船（pak256_ship_catamaran。1990 年。#1813）の Blender モデル。MIT License。

tools/blender/run.py が読む（docs/blender-art.md の「モデルの決まり」）。変種は 8 方向（V.DIRECTIONS）。
実物 33m の中型船（実物比例）: 長さ 20 単位 = 33.0m・幅 10m。胴の真ん中が基準点で水路の中心、喫水線が z = 0。
細い船体 2 つ（間は水面が見える）を平らな甲板でつなぎ、低い流線形の客室と、前へ傾いた操舵室を載せる。煙突は無い。
船首と船尾では甲板を短くして、2 つの船体の先を別々に見せる。会社の色は、船体の外と内の側面が色1、客室の屋根の縁の帯が色2。
"""
import os
import sys

from common import G, box, pivot, player_mat

import vehicles as V

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "blender"))
import litwin  # noqa: E402
import parts_ship as S  # noqa: E402

CELL = 512
ORIGIN_Y = 320
VARIANTS = ("s", "w", "sw", "se", "n", "e", "ne", "nw")   # V.DIRECTIONS

REAL_LENGTH_M = 33.0
L = V.length_units(REAL_LENGTH_M) * V.M_PER_UNIT   # 描く長さ（33.0m）
HALF = 5.0                   # width_m 10.0 の半分
DEMI = 1.45                  # 船体 1 つの幅の半分
DEMI_Y = HALF - DEMI         # 船体の真ん中の横の位置
HULL_Z = 1.9
BOOT_Z = 0.45
DECK = (6.6, 31.9)           # つなぐ甲板（船首からの始め・終わり、m）
CABIN = (7.4, 12.4, 28.6)    # 客室（とがった先・真っすぐな所の始め・後ろの端。船首から m）
CABIN_HW = 4.45
CABIN_Z = (2.0, 4.5)
BRIDGE = (12.2, 17.4, 2.5, 4.5, 6.5)        # 操舵室（前・後ろ、幅の半分、下、上）
LEAN = 1.0                   # 操舵室の上の端が前へ出る量


def materials():
    m = {}
    m["hull"] = S.hull_paint("w_hull", S.UNDER, S.target((44, 52, 66)), BOOT_Z, streak=0.03)
    S.company_hull(m["hull"], BOOT_Z)
    m["deck"] = S.paint("w_deck", S.target((146, 154, 156), S.TOP), rough=0.8, noise=None, spec=0.15)
    m["white"] = S.paint("w_white", (0.98, 0.97, 0.93), rough=0.4)
    m["roof"] = S.paint("w_roof", S.target((196, 202, 204), S.TOP), rough=0.5, noise=None, spec=0.2)
    m["panel"] = S.paint("w_panel", S.target((150, 158, 162), S.TOP), rough=0.6, noise=None, spec=0.2)   # 屋根の平らな蓋
    m["glass"] = S.glass("w_glass", S.target((46, 62, 84)))
    m["shade"] = S.glass("w_shade", S.target((38, 50, 68), S.TOP))     # 前の斜めの窓（上を向くので、映り込みの分を濃くする）
    m["frame"] = S.paint("w_frame", S.srgb((120, 126, 130)), rough=0.5)
    m["dark"] = S.paint("w_dark", S.srgb((46, 46, 50)), rough=0.6)
    m["stripe"] = player_mat(S.paint("w_stripe", S.UNDER, rough=0.5), 4, sub=True)
    m["stripe_top"] = player_mat(S.paint("w_stripe_top", S.UNDER, rough=0.5), 6, sub=True)
    m["under"] = S.paint("w_under", S.srgb((92, 98, 104)), rough=0.8, spec=0.1)
    m.update(S.fittings("w"))
    S.keep(m["dark"])
    return m


def slab(name, prof, hw, m, P):
    """横から見た凸の輪郭 prof [(x, z)] を、左右 ±hw へ伸ばした立体"""
    n = len(prof)
    verts = [(x, -hw, z) for x, z in prof] + [(x, hw, z) for x, z in prof]
    faces = [tuple(range(n)), tuple(range(n, 2 * n))] + [(i, (i + 1) % n, (i + 1) % n + n, i + n) for i in range(n)]
    c = (sum(p[0] for p in prof) / n, 0.0, sum(p[1] for p in prof) / n)
    return S.solid(name, verts, faces, m, P, lambda _: c)


def build(variant):
    P = pivot("catamaran", (0.0, 0.0, 0.0), V.HEADING[variant])
    m = S.even_panes(S.night(materials()), "w_pane")
    hull = S.Hull(L, DEMI, 0.30 * L, deck_z=HULL_Z, sheer=(0.45, 0.0), rake=2.6, counter=0.2, stern_r=0.25, flare=(0.1, 0.25))
    X = hull.X
    for s in (-1, 1):
        parts = list(hull.build(f"hull{s}", m["hull"], m["deck"], P, camber=0.05))
        parts.append(S.bulwark(f"rim{s}", hull.edge(), 0.28, 0.16, m["white"], P))
        for o in parts:
            o.location = G(0.0, s * DEMI_Y, 0.0)

    # つなぐ甲板（下の面は水から 1.35m 上。前から間の水が見える）
    d0, d1 = X(DECK[1]), X(DECK[0])
    slab("bridge_deck", [(d0, 1.35), (d1 - 1.4, 1.35), (d1, 1.75), (d1, 2.02), (d0, 2.02)], DEMI_Y, m["under"], P)
    box("deck_top", d0, d1, -DEMI_Y - 1.0, DEMI_Y + 1.0, 1.98, 2.06, m["deck"], parent=P)

    # 客室: 前は上から見ても横から見ても先細り
    zb, zt = CABIN_Z
    nose, full, aft = (X(b) for b in CABIN)
    hw, c = CABIN_HW, 0.45       # c: 屋根の肩の面取り
    nhw = 2.9                    # 先の幅の半分

    def ring(x, w, z):
        k = min(1.0, (z - zb) / (zt - zb))
        return [(x, -w, zb), (x, -w, zb + (zt - c - zb) * k), (x, -w + c, z), (x, w - c, z), (x, w, zb + (zt - c - zb) * k), (x, w, zb)]
    rings = [ring(nose, nhw, zb + 0.5), ring(full, hw, zt), ring(aft, hw, zt)]
    S.loft("cabin", rings, m["white"], P, lambda q: (min(full - 0.5, max(aft + 1.0, q[0])), 0.0, zb + 0.6), close=False,
           tip0=(nose, 0.0, zb), tip1=(aft, 0.0, zb), smooth=False)
    box("roof", aft + 0.1, full - 0.1, -hw + c + 0.05, hw - c - 0.05, zt - 0.05, zt + 0.05, m["roof"], parent=P)

    # 前の斜めの窓（先と肩の間の面に沿わせた暗い帯。真ん中と左右の 3 枚）
    def nosept(t, v, off=0.05):   # t: 先 0 → 肩 1、v: −1〜1
        w = (nhw - c) + (hw - nhw) * t
        return (nose + (full - nose) * t + off * 0.4, v * w, zb + 0.5 + (zt - zb - 0.5) * t + off)
    for i, (v0, v1) in enumerate(((-0.94, -0.36), (-0.30, 0.30), (0.36, 0.94))):
        S.solid(f"wind{i}", [nosept(0.34, v0), nosept(0.34, v1), nosept(0.86, v1), nosept(0.86, v0)], [(0, 1, 2, 3)], m["shade"], P,
                lambda q: (q[0], q[1], q[2] - 1.0))
    # 先の側面の窓（先へ向かって細くなる三角）
    for s in (-1, 1):
        def sidept(t, z, s=s):
            return (nose + (full - nose) * t, s * (nhw + (hw - nhw) * t + 0.05), z)
        S.solid(f"cheek{s}", [sidept(0.40, 2.75), sidept(0.93, 2.75), sidept(0.93, 3.6)], [(0, 1, 2)], m["glass"], P, lambda q: (q[0], 0.0, q[2]))

    # 客室の横の窓の列（夜に灯る）と、屋根の縁の色2 の帯
    mw = {"glass": m["glass"], "frame": m["frame"], "wall": m["white"]}
    S.windows("cw", aft, full, hw, 2.75, 3.6, "framed", dict(mw, glass=m["window"]), P, faces="sp", pitch=1.75, width=1.3, margin=0.45, frame=0.1)
    S.windows("ca", aft, full, hw, 2.75, 3.6, "framed", dict(mw, glass=m["window"]), P, faces="a", pitch=1.9, width=1.0, margin=1.0)
    for s in (-1, 1):
        y0, y1 = sorted((s * (hw - 0.06), s * (hw + 0.015)))
        box(f"stripe{s}", aft - 0.03, full + 0.1, y0, y1, 3.68, 4.02, m["stripe"], parent=P)
    box("stripe_a", aft - 0.05, aft + 0.05, -hw + 0.02, hw - 0.02, 3.69, 4.01, m["stripe"], parent=P)

    # 操舵室: 横から見て前へ傾いた平行四辺形。窓は前・横・後ろ
    f, a, bw, z0, z1 = BRIDGE
    fx, ax = X(f), X(a)

    def lean(z):
        return LEAN * (z - z0) / (z1 - z0)
    slab("wheel", [(ax, z0 - 0.1), (fx, z0 - 0.1), (fx + LEAN, z1), (ax + LEAN, z1)], bw, m["white"], P)
    box("wheel_r", ax + LEAN - 0.15, fx + LEAN + 0.3, -bw - 0.18, bw + 0.18, z1 - 0.04, z1 + 0.14, m["roof"], bevel=0.04, parent=P)
    w0, w1 = 5.15, 6.2
    for s in (-1, 1):
        for i, (u, v) in enumerate(((0.06, 0.34), (0.39, 0.66), (0.71, 0.95))):
            n = fx - ax
            pts = [(ax + n * u + lean(w0), w0), (ax + n * v + lean(w0), w0), (ax + n * v + lean(w1), w1), (ax + n * u + lean(w1), w1)]
            S.solid(f"ws{s}{i}", [(x, s * (bw + 0.03), z) for x, z in pts], [(0, 1, 2, 3)], m["glass"], P, lambda q: (q[0], 0.0, q[2]))
    for i, (u, v) in enumerate(((-0.94, -0.36), (-0.30, 0.30), (0.36, 0.94))):
        S.solid(f"wf{i}", [(fx + lean(z) + 0.03, bw * y, z) for y, z in ((u, w0), (v, w0), (v, w1), (u, w1))], [(0, 1, 2, 3)], m["glass"], P,
                lambda q: (q[0] - 2.0, q[1], q[2]))

    # 屋根の上: 操舵室の後ろのレーダーの枠、平らな蓋、救命いかだの白い筒
    top = zt + 0.05
    box("wheel_s", ax + LEAN + 1.3, ax + LEAN + 2.5, -bw - 0.19, bw + 0.19, z1 + 0.1, z1 + 0.17, m["stripe_top"], parent=P)   # 操舵室の屋根を横に渡る色2 の帯
    for s in (-1, 1):
        S.post(f"rp{s}", ax - 0.9, s * 0.9, top - 0.02, 7.2, 0.15, m["white"], P)
    box("rbar", ax - 1.1, ax - 0.7, -1.5, 1.5, 7.1, 7.35, m["white"], bevel=0.04, parent=P)
    for i, b in enumerate((21.6, 25.0)):
        box(f"lid{i}", X(b) - 1.1, X(b) + 1.1, -1.5, 1.5, top - 0.02, top + 0.16, m["panel"], bevel=0.04, parent=P)
        for s in (-1, 1):
            S.drum(f"raft{i}{s}", X(b), *sorted((s * 2.3, s * 3.5)), top + 0.32, 0.34, m["white"], P)

    # 後ろの甲板の長椅子と係船柱
    for s in (-1, 1):
        S.bollards(f"ba{s}", X(31.6), s * 3.6, 2.0, m["iron"], P, r=0.16, h=0.42, gap=0.6, base=(1.1, 0.45))

    # 夜の灯り: 前の灯は操舵室の屋根の前の縁、尾灯は甲板の後ろの端
    S.lamp("head", fx + LEAN + 0.3, z1 + 0.05, 1, m["lamp"], m["dark"], P, w=0.6, h=0.3, rim=0.04)
    S.lamp("stern", d0 + 0.0, 1.72, -1, m["tail"], m["dark"], P, h=0.36)
    litwin.align(P)
    return P
