"""垂直離着陸の旅客機（2035 年。固定翼と、傾く回転翼 4 基）の Blender モデル。#1814 の見本の案 A。MIT License。

tools/blender/run.py が読む（docs/blender-art.md の「モデルの決まり」）。変種は 8 方向（V.DIRECTIONS。dat の emptyimage の順）。
- 実在の機種は写さない。窓の並ぶ細い客室・高い翼・V 字の尾翼。翼の端と尾翼の端に、上を向いた発動機の筒と回転翼（離着陸の形で描く）。
- 胴の真ん中が基準点。拡大は掛けない。胴 11m・差し渡し 14m（回転翼の端から端）。脚は格納式なので描かない（#805）。
- 回転翼の羽根はここで描かない（描いた後に ../../blender/rotor_blades.py が重ねる）。置き方は vtol_layout.py。
- 会社の色1: V 字の尾翼・窓の下の帯と、帯から尾へ上がる帯・筒の下。
モデルの座標（親のローカル。m）: x = 前、y = 右、z = 上。a = 機首の先から後ろへの距離。
"""
import math
import os
import sys

from common import cyl, mat, pivot

import vehicles as V

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "blender"))
import litwin  # noqa: E402
import parts_air as A  # noqa: E402
import vtol_layout as T  # noqa: E402

CELL = 256
ORIGIN_Y = 192
VARIANTS = ("s", "w", "sw", "se", "n", "e", "ne", "nw")   # V.DIRECTIONS（dat の emptyimage の順）

L = T.LENGTH
N = 2.5
# 胴: a, 幅の半分, 下, 上
FUS = ((0.03, 0.10, 1.28, 1.48), (0.3, 0.46, 0.98, 1.78), (0.8, 0.74, 0.76, 2.10), (1.5, 0.96, 0.62, 2.50), (2.3, 1.06, 0.56, 2.74), (3.2, 1.08, 0.55, 2.80),
       (6.2, 1.08, 0.55, 2.80), (7.4, 0.92, 0.80, 2.76), (8.8, 0.60, 1.32, 2.66), (10.2, 0.30, 1.86, 2.54), (10.95, 0.12, 2.12, 2.42))
BAND = (1.00, 1.38)
WIN_Z = (1.58, 2.22)
WINDOWS = ((2.75, 3.4), (3.7, 4.35), (4.65, 5.3), (5.6, 6.25))


def X(a):
    return L / 2 - a


def prof(table):
    def f(x):
        hw, zb, zt = A.interp(table, L / 2 - x)
        return 0.0, hw, zb, zt
    return f


fus = prof(FUS)


def materials(tag):
    """案 A・案 B に共通の材質"""
    m = {}
    m["fus"] = A.skin(f"{tag}_fus", "C", upper_white=0.85)
    m["white"] = A.paint(f"{tag}_white", (0.74, 0.745, 0.74), rough=0.55)
    m["silver"] = A.skin(f"{tag}_silver", "C")          # 翼・腕・筒。白の胴の前に重なっても形が読めるように銀にする
    m["tail"] = A.paint(f"{tag}_tail", A.UNDER)
    A.company_tail(m["tail"], None)
    m["stripe"] = A.paint(f"{tag}_stripe", A.UNDER)
    A.company_band(m["stripe"])
    m["glass"] = A.glass(f"{tag}_glass", (0.022, 0.036, 0.055))
    m["shine"] = A.glass(f"{tag}_shine", (0.20, 0.29, 0.38))
    m["hub"] = mat(f"{tag}_hub", (0.16, 0.165, 0.175), rough=0.5, metal=0.3)
    return A.night(m)


def smooth(a, a0, a1):
    u = min(1.0, max(0.0, (a - a0) / (a1 - a0)))
    return u * u * (3 - 2 * u)


def windshield(f, m, P, n, a0, a1, low):
    """前の大きな窓（左右。真ん中に柱）と、上の寄りの空の映り。low(a) は下の縁の高さ"""
    for s in (-1, 1):
        def th(x, s=s):
            a, b = max(0.12, A.theta_for_z(f, x, low(L / 2 - x), 1, n)), math.pi / 2 - 0.08
            return (a, b) if s > 0 else (math.pi - a, math.pi - b)

        def sky(x, th=th):
            a, b = th(x)
            u = (L / 2 - x - a0) / (a1 - a0)
            return a + (b - a) * (0.32 + 0.35 * u), a + (b - a) * (0.55 + 0.35 * u)
        A.body_patch(f"shield{s}", f, X(a1), X(a0), th, m["glass"], P, n=n, off=0.04, nx=8, nt=8)
        A.body_patch(f"sky{s}", f, X(a1 - 0.1), X(a0 + 0.2), sky, m["shine"], P, n=n, off=0.06, nx=8, nt=2)


def sash(f, m, P, n, a0, a1, lo, hi):
    """胴の側面の会社の色の帯。lo(a)・hi(a) は下と上の高さ"""
    for s in (-1, 1):
        def th(x, s=s):
            a = L / 2 - x
            return A.theta_for_z(f, x, lo(a), s, n), A.theta_for_z(f, x, hi(a), s, n)
        A.body_patch(f"sash{s}", f, X(a1), X(a0), th, m["stripe"], P, n=n, off=0.014, nx=30, nt=5)


def pod(name, x, y, z0, z1, r, m, P, cap):
    """上を向いた発動機の筒: 下はとがって会社の色、上は銀で細って軸につながる。z1 は筒の上の端、cap は羽根の回る面の高さ"""
    h = z1 - z0
    parts = (("b", "stripe", ((0.0, 0.12), (0.10, 0.5), (0.24, 0.8), (0.40, 0.95))),
             ("t", "silver", ((0.40, 0.95), (0.6, 1.0), (0.82, 0.92), (0.95, 0.72), (1.0, 0.5))))
    for part, key, rows in parts:
        rings = [[(x + 1.15 * r * k * math.cos(2 * math.pi * i / 24), y + r * k * math.sin(2 * math.pi * i / 24), z0 + h * u) for i in range(24)]
                 for u, k in rows]
        A.loft(f"{name}{part}", rings, m[key], P)
    cyl(f"{name}s", x, y, (z1 + cap) / 2, 0.11, cap - z1 + 0.1, "z", m["hub"], parent=P)
    cyl(f"{name}h", x, y, cap, 0.24, 0.14, "z", m["hub"], parent=P)


def lights(P, m, points, tail):
    """横の灯（左が赤・右が白）と、後ろが見える向きの尾の灯"""
    import bpy
    bpy.context.view_layer.update()
    for p, key in points:
        litwin.spot(f"nav{key}", P, p, 2, 2, m[key])
    if litwin.facing(P, (-1, 0)) > 0:
        litwin.spot("navt", P, tail, 2, 2, m["lamp"])


def build(variant):
    head_on = variant in ("se", "nw")
    P = pivot("vtol", (0.0, 0.0, 0.0), V.HEADING[variant])
    m = materials("vtol")
    A.body("fus", [X(a) for a in (0.03, 0.1, 0.2, 0.3, 0.45, 0.6, 0.8, 1.0, 1.25, 1.5, 1.8, 2.1, 2.5, 3.2, 4.2, 5.2, 6.2, 6.6, 7.0, 7.4, 7.9, 8.4, 8.8,
                                  9.3, 9.8, 10.2, 10.6, 10.95)],
           fus, m["fus"], P, n=N, k=44, tip0=(X(0.0), 0.0, 1.38), tip1=(X(11.0), 0.0, 2.27))
    windshield(fus, m, P, N, 0.6, 2.05, lambda a: 1.42 + 0.14 * a)
    A.cabin_windows(fus, [(X(b), X(a)) for a, b in WINDOWS], WIN_Z[0], WIN_Z[1], m, P, n=N)
    sash(fus, m, P, N, 1.0, 10.3, lambda a: BAND[0] + 0.95 * smooth(a, 6.2, 9.6), lambda a: BAND[1] + 1.25 * smooth(a, 6.4, 9.0))
    # 翼（胴の上。端に筒）と、真ん中の覆い
    (wx, wy, wz), (tx, ty, tz) = T.TILT_A
    n = 12
    wing = []
    for i in range(n + 1):
        u = 2 * i / n - 1
        wing.append((wy * u, wx + 0.72 - 0.16 * abs(u), 1.75 - 0.45 * abs(u), 2.86 + 0.06 * abs(u), 0.16))
    A.surface("wing", wing, m["silver"], P, camber=0.03)

    def hump(x):
        f = math.sin(math.pi * (wx + 1.5 - x) / 3.3) ** 0.6
        return 0.0, 0.1 + 0.62 * f, 2.5, 2.7 + 0.34 * f
    A.body("hump", [wx + 1.5 - 3.3 * i / 14 for i in range(1, 14)], hump, m["silver"], P, n=2.6)
    t = 0.34 if head_on else 0.24
    tilt = math.atan2(1.15, ty - 0.2)
    for s in (-1, 1):
        pod(f"wp{s}", wx, s * wy, 2.0, 3.5, 0.5, m, P, wz)
        # V 字の尾翼（会社の色）と、端の筒
        rings = []
        for i in range(7):
            u = i / 6
            c = 1.75 - 0.55 * u
            rings.append([(tx + 0.95 - 0.2 * u - p * c, s * (0.2 + (ty - 0.2) * u - q * c * math.sin(tilt)), 2.35 + 1.15 * u + q * c * math.cos(tilt))
                          for p, q in A.airfoil(t / c, 0.0, 10)])
        f = A.loft(f"vt{s}", rings, m["tail"], P)
        f.visible_diffuse = f.visible_glossy = False
        pod(f"tp{s}", tx, s * ty, 2.7, 4.0, 0.42, m, P, tz)
    lights(P, m, (((wx + 0.1, -wy - 0.45, 2.95), "red"), ((wx + 0.1, wy + 0.45, 2.95), "lamp")), (X(11.0), 0.0, 2.27))
    return P
