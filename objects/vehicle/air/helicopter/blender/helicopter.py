"""旅客ヘリ（十数人乗り。pak256_helicopter）の Blender モデル（#1081。案は #1075）。MIT License。

tools/blender/run.py が読む（docs/blender-art.md の「モデルの決まり」）。変種は 8 方向（V.DIRECTIONS。dat の emptyimage の順）。
- 特定の機種は写さない。箱に近い丸みの客室・背の低い発動機の覆い・細い尾の胴・そり（固定なので描く。#805）の代表的な形。
- 飛行機と同じく拡大は掛けない。胴の真ん中が基準点。胴 13.2m（8 単位）・幅 2.4m・主の回転翼の直径 14m・尾の回転翼 2.6m。
- 主の回転翼の羽根はここで描かない（描いた後に ../../blender/rotor_blades.py が重ねる）。ここには軸だけを置く。尾の回転翼は細い羽根 3 枚をここで描く（垂直尾翼との前後が正しく出る）。
- 会社の色1: 尾翼・尾の胴・窓の下の帯と、帯から尾の胴へ上がる斜めの帯。夜に光る所: 客室の窓・尾の灯・横の灯。
モデルの座標（親のローカル。m）: x = 前、y = 右、z = 上（地面が 0）。a = 機首の先から後ろへの距離。
"""
import math
import os
import sys

from common import box, cyl, mat, pivot
from vehicle_parts import hull

import vehicles as V

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "blender"))
import helicopter_layout as H  # noqa: E402
import litwin  # noqa: E402
import parts_air as A  # noqa: E402

CELL = 256
ORIGIN_Y = 192
VARIANTS = ("s", "w", "sw", "se", "n", "e", "ne", "nw")   # V.DIRECTIONS（dat の emptyimage の順）

REAL_LENGTH_M = 13.2
SPAN_M = 14.0                            # 主の回転翼の直径
HEIGHT_M = 4.4                           # 垂直尾翼の上の端
L = REAL_LENGTH_M
TAIL = A.UNDER                           # 会社の色の面の下の灰（#822）
N = 2.9                                  # 胴の断面（超楕円の指数。大きいほど箱に近い）
MAST = (H.MAST_A, H.MAST_Z - 0.04)       # 主の回転翼の軸 (a, 高さ)
TAIL_ROTOR = (12.75, 0.42, 3.25, 1.3)    # 尾の回転翼 (a, 横, 高さ, 半径)
# 胴: a, 幅の半分, 下, 上
FUS = ((0.03, 0.10, 1.32, 1.52), (0.25, 0.48, 1.06, 1.80), (0.6, 0.76, 0.90, 2.02), (1.1, 0.98, 0.78, 2.32), (1.7, 1.13, 0.72, 2.66),
       (2.3, 1.20, 0.70, 2.86), (3.2, 1.22, 0.70, 2.92), (5.6, 1.22, 0.70, 2.92), (6.5, 1.12, 0.78, 2.90), (7.3, 0.84, 1.10, 2.84),
       (8.0, 0.56, 1.52, 2.78), (8.7, 0.40, 1.82, 2.72), (10.5, 0.30, 2.05, 2.66), (12.6, 0.21, 2.24, 2.62), (13.1, 0.12, 2.34, 2.56))
COWL = ((3.05, 0.42, 2.70, 3.02), (3.35, 0.66, 2.70, 3.32), (3.9, 0.80, 2.70, 3.55), (5.6, 0.82, 2.70, 3.60), (6.6, 0.72, 2.66, 3.48),
        (7.4, 0.46, 2.62, 3.16), (8.3, 0.22, 2.60, 2.84))
BAND = (1.02, 1.44)                      # 窓の下の帯の高さ
WINDOWS = ((3.02, 3.86), (4.12, 4.96), (5.22, 6.00))   # 客室の窓（a の範囲）
WIN_Z = (1.62, 2.44)


def X(a):
    return L / 2 - a


def prof(table):
    def f(x):
        hw, zb, zt = A.interp(table, L / 2 - x)
        return 0.0, hw, zb, zt
    return f


fus, cowl = prof(FUS), prof(COWL)


def materials():
    m = {}
    m["fus"] = A.skin("heli_fus", "C", upper_white=0.98)
    A.company_fus_band(m["fus"], BAND, (X(6.9), X(0.9)))
    m["boom"] = A.paint("heli_boom", TAIL)
    A.company_tail(m["boom"], None)
    m["fin"] = A.paint("heli_fin", TAIL)
    A.company_tail(m["fin"], [(A.LINE, [((X(12.92), 2.75), (X(13.42), 4.2))], 0.2, "xz")])   # 方向舵の区切り線は 1 段下
    m["blade"] = mat("heli_blade", (0.21, 0.21, 0.215), rough=0.8, spec=0.1)
    m["cowl"] = A.paint("heli_cowl", (0.66, 0.67, 0.67), rough=0.55)
    m["line"] = mat("heli_line", (0.30, 0.31, 0.32), rough=0.7)
    m["glass"] = A.glass("heli_glass", (0.022, 0.036, 0.055))
    m["shine"] = A.glass("heli_shine", (0.20, 0.29, 0.38))
    m["dark"] = mat("heli_dark", (0.022, 0.022, 0.025), rough=0.7)
    m["steel"] = mat("heli_steel", (0.11, 0.115, 0.125), rough=0.5, metal=0.3)
    m["skid"] = mat("heli_skid", (0.085, 0.09, 0.10), rough=0.6)
    m["hub"] = mat("heli_hub", (0.22, 0.225, 0.235), rough=0.45, metal=0.4)
    m["burnt"] = mat("heli_burnt", (0.16, 0.135, 0.12), rough=0.6, metal=0.4)
    return A.night(m)


def patch(name, x0, x1, z0, z1, side, m, P, off=0.02, nx=5):
    A.side_window(name, fus, x0, x1, z0, z1, side, m, P, n=N, off=off, nx=nx)


def fuselage(P, m):
    xs = [X(a) for a in (0.03, 0.12, 0.25, 0.42, 0.6, 0.85, 1.1, 1.4, 1.7, 2.0, 2.3, 2.7, 3.2, 4.0, 4.8, 5.6, 6.0, 6.5, 6.9, 7.3, 7.65, 8.0, 8.35, 8.7)]
    A.body("fus", xs, fus, m["fus"], P, n=N, k=44, tip0=(X(0.0), 0.0, 1.42))
    # 尾の胴の後ろ 3/5 は会社の色（胴より 1cm 太い筒）
    def boom(x):
        cy, hw, zb, zt = fus(x)
        return cy, hw + 0.012, zb - 0.012, zt + 0.012
    A.body("boom", [X(a) for a in (8.62, 8.9, 9.5, 10.2, 11.0, 11.8, 12.6, 13.1)], boom, m["boom"], P, n=2.3, k=32, tip1=(X(13.2), 0.0, 2.45))
    # 窓の下の帯から尾の胴へ上がる斜めの帯
    def sash(side):
        def th(x):
            u = (L / 2 - x - 6.84) / (8.68 - 6.84)
            s = u * u * (3 - 2 * u)
            return (A.theta_for_z(fus, x, BAND[0] + (1.86 - BAND[0]) * s, side, N), A.theta_for_z(fus, x, BAND[1] + (2.70 - BAND[1]) * s, side, N))
        return th
    for s in (-1, 1):
        A.body_patch(f"sash{s}", fus, X(8.68), X(6.84), sash(s), m["boom"], P, n=N, off=0.014, nx=14, nt=6)
    A.body("cowl", [X(a) for a in (3.05, 3.2, 3.35, 3.6, 3.9, 4.6, 5.6, 6.1, 6.6, 7.0, 7.4, 7.9, 8.3)], cowl, m["cowl"], P, n=2.6, k=36)
    top = math.pi / 2
    for s in (-1, 1):
        # 前の窓（真ん中に柱）と、足元の小窓、操縦席の横の窓
        def shield(x, s=s):
            t = A.theta_for_z(fus, x, 1.62 + 0.10 * max(0.0, (L / 2 - x) - 0.7), 1, N)
            a, b = max(t, 0.12), top - 0.075
            return (a, b) if s > 0 else (math.pi - a, math.pi - b)
        A.body_patch(f"shield{s}", fus, X(1.78), X(0.52), shield, m["glass"], P, n=N, off=0.035, nx=8, nt=8)
        # 前の窓の上の寄りに、空の映り（斜めの明るい帯）
        def sky(x, s=s):
            a, b = shield(x)
            u = (X(0.75) - x) / (X(0.75) - X(1.65))
            return a + (b - a) * (0.30 + 0.35 * u), a + (b - a) * (0.55 + 0.35 * u)
        A.body_patch(f"sky{s}", fus, X(1.65), X(0.75), sky, m["shine"], P, n=N, off=0.05, nx=8, nt=2)
        patch(f"chin{s}", X(1.15), X(0.62), 1.04, 1.34, s, m["glass"], P)
        patch(f"cock{s}", X(2.74), X(1.94), WIN_Z[0], WIN_Z[1], s, m["glass"], P)
        # 引き戸の輪郭（窓 2 つ分）と操縦席の戸の後ろの線
        for a in (2.88, 5.09):
            patch(f"door{s}{a}", X(a + 0.045), X(a - 0.045), 0.86, 2.62, s, m["line"], P, off=0.012, nx=1)
        patch(f"rail{s}", X(6.5), X(2.88), 1.50, 1.56, s, m["line"], P, off=0.016, nx=6)
    A.cabin_windows(fus, [(X(b), X(a)) for a, b in WINDOWS], WIN_Z[0], WIN_Z[1], m, P, n=N)


def engine(P, m):
    for s in (-1, 1):
        # 空気の取り入れ口（暗い口）と、後ろの排気の筒
        A.body_patch(f"intake{s}", cowl, X(4.05), X(3.5), lambda x, s=s: ((0.25, 0.85) if s > 0 else (math.pi - 0.25, math.pi - 0.85)), m["dark"], P, n=2.6, off=0.02)
        A.body_patch(f"louver{s}", cowl, X(5.75), X(4.75), lambda x, s=s: ((0.25, 0.70) if s > 0 else (math.pi - 0.25, math.pi - 0.70)), m["line"], P, n=2.6, off=0.02)
        A.loft(f"exh{s}", [A.ring(X(a), s * y, z, r, r, 2.0, 16) for a, y, z, r in ((6.1, 0.55, 3.22, 0.24), (6.75, 0.74, 3.24, 0.25), (7.05, 0.86, 3.25, 0.25))], m["burnt"], P)
        A.loft(f"exhd{s}", [A.ring(X(a), s * y, z, 0.18, 0.18, 2.0, 16) for a, y, z in ((7.0, 0.84, 3.25), (7.08, 0.87, 3.25))], m["dark"], P)
    x, z = X(MAST[0]), MAST[1]
    cyl("mastfoot", x, 0, 3.66, 0.34, 0.22, "z", m["steel"], parent=P)
    cyl("mast", x, 0, 3.9, 0.15, 0.6, "z", m["steel"], parent=P)
    cyl("swash", x, 0, 3.86, 0.30, 0.09, "z", m["hub"], parent=P)
    cyl("hub", x, 0, z, 0.42, 0.22, "z", m["hub"], parent=P)
    cyl("hubcap", x, 0, z + 0.15, 0.22, 0.14, "z", m["steel"], parent=P)


def tail(P, m, head_on):
    t = 0.40 if head_on else 0.20
    fin = ((2.35, 11.75, 13.15), (2.75, 12.0, 13.25), (3.3, 12.35, 13.45), (3.9, 12.72, 13.66), (4.25, 12.95, 13.78), (4.4, 13.12, 13.74))
    f = A.surface("fin", [(z, X(a), b - a, 0.0, min(0.3 if head_on else 0.16, t / (b - a))) for z, a, b in fin], m["fin"], P, vertical=True)
    low = ((1.55, 12.95, 13.45), (1.9, 12.7, 13.4), (2.4, 12.3, 13.2))
    g = A.surface("finlow", [(z, X(a), b - a, 0.0, 0.16) for z, a, b in low], m["fin"], P, vertical=True)
    for o in (f, g):
        o.visible_diffuse = o.visible_glossy = False
    for s in (-1, 1):                    # 水平尾翼と、端の小さな板
        A.surface(f"stab{s}", [(s * y, X(a), c, 2.42, 0.13) for y, a, c in ((0.15, 11.0, 0.9), (1.35, 11.05, 0.85), (1.6, 11.1, 0.75))], m["cowl"], P)
        A.surface(f"plate{s}", [(z, X(a), c, s * 1.6, 0.12) for z, a, c in ((1.95, 11.35, 0.7), (2.42, 11.0, 0.95), (2.95, 11.4, 0.65))], m["fin"], P, vertical=True)
    x, y, z, r = X(TAIL_ROTOR[0]), *TAIL_ROTOR[1:]
    cyl("tshaft", x, y / 2, z, 0.10, y + 0.1, "y", m["steel"], verts=12, parent=P)
    cyl("thub", x, y, z, 0.19, 0.16, "y", m["hub"], verts=16, parent=P)
    for k in range(3):                   # 尾の羽根（x と z の面で回る細い板。厚さは正面・真後ろの向きで消えない太さ）
        t = math.radians(80 + 120 * k)
        c, s = math.cos(t), math.sin(t)
        hull(f"tblade{k}", [(x + c * d - s * w, y + e, z + s * d + c * w) for d in (0.1, r) for w in (-0.10, 0.10) for e in (-0.09, 0.09)], m["blade"], P)
    box("tbump", X(8.4), X(8.9), -0.05, 0.05, 2.7, 3.0, m["line"], bevel=0.02, parent=P)      # 尾の胴の上の小さな灯の台


def skids(P, m):
    """そり: 左右の管（前が反り上がる）と、横の 2 本の柱。"""
    for s in (-1, 1):
        y = s * 1.30
        path = ((6.95, 0.10), (2.35, 0.10), (1.85, 0.16), (1.5, 0.34), (1.3, 0.56))
        A.loft(f"skid{s}", [A.ring(X(a), y, z, 0.095, 0.095, 2.0, 12) for a, z in path], m["skid"], P)
        for a in (2.9, 5.9):
            pts = [(X(a + d), y + s * e, z) for d in (-0.075, 0.075) for e, z in ((-0.08, 0.12), (0.08, 0.12), (-0.62, 0.86), (-0.42, 0.90))]
            hull(f"strut{s}{a}", pts, m["skid"], P)
        box(f"step{s}", X(4.9), X(3.2), y - 0.16, y + 0.16, 0.42, 0.49, m["steel"], parent=P)   # 乗り降りの踏み板
        for a in (3.3, 4.8):
            box(f"stepleg{s}{a}", X(a + 0.05), X(a - 0.05), y - 0.05, y + 0.05, 0.15, 0.43, m["skid"], parent=P)


def build(variant):
    P = pivot("heli", (0.0, 0.0, 0.0), V.HEADING[variant])
    m = materials()
    fuselage(P, m)
    engine(P, m)
    tail(P, m, variant in ("se", "nw"))
    skids(P, m)
    # 横の灯（左が赤・右が白。飛行機と同じ決まり）は水平尾翼の端の板の前、尾の灯は胴の先
    import bpy
    bpy.context.view_layer.update()
    for s, key in ((-1, "red"), (1, "lamp")):
        if litwin.facing(P, (0, s)) > -0.3:
            litwin.spot(f"nav{s}", P, (X(11.35), s * 1.70, 2.45), 2, 2, m[key])
    if litwin.facing(P, (-1, 0)) > 0:
        litwin.spot("navt", P, (X(13.75), 0.0, 4.1), 2, 2, m["lamp"])
    return P
