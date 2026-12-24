"""貨物ドローン（箱をつるす多翼の機体。pak256_cargo_drone）の Blender モデル（#1081。案は #1075）。MIT License。

tools/blender/run.py が読む（docs/blender-art.md の「モデルの決まり」）。変種は 8 方向（V.DIRECTIONS。dat の emptyimage の順）。
- 特定の機種は写さない。前後に少し長い丸い胴・8 本の腕・電動機・つり具と、荷の箱 1 つ。
- 大きさは実物（差し渡し 4.2m・箱 1.3m）の 2 倍（#1075 で決めた）。下の値は 2 倍にした後の m。胴の真ん中が基準点、箱の底が地面。
- 回転翼の羽根はここで描かない（描いた後に ../../blender/rotor_blades.py が重ねる）。ここには電動機と軸だけを置く。
- 会社の色1: 胴の上の覆いと、箱の帯。夜に光る所: 前の 2 本の腕の先（白）・後ろの 2 本（赤）。灯は羽根に隠れないよう、電動機の下の端に置く。
モデルの座標（親のローカル。m）: x = 前、y = 右、z = 上（地面が 0）。
"""
import math
import os
import sys

import bpy
from common import box, cyl, mat, pivot, player_paint, player_zone
from vehicle_parts import hull

import vehicles as V

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "blender"))
import cargo_drone_layout as C  # noqa: E402
import litwin  # noqa: E402
import parts_air as A  # noqa: E402

CELL = 256
ORIGIN_Y = 192
VARIANTS = ("s", "w", "sw", "se", "n", "e", "ne", "nw")   # V.DIRECTIONS（dat の emptyimage の順）

REAL_LENGTH_M = 8.4                      # 絵の差し渡し（実物の 2 倍）
HEIGHT_M = 5.5
ARM_Z = 4.62                             # 腕の芯の高さ
CASE = (1.25, 0.96, 1.62)                # 荷の箱の 長さの半分・幅の半分・ふたの下の高さ
LID_TOP = 1.86
# 胴の覆い（会社の色）と、その下の胴: x, 幅の半分, 下, 上
SHELL = ((-1.36, 0.46, 4.66, 4.92), (-1.15, 0.72, 4.62, 5.14), (-0.7, 0.92, 4.60, 5.33), (0.0, 1.00, 4.60, 5.40), (0.6, 0.92, 4.60, 5.34),
         (1.1, 0.70, 4.60, 5.16), (1.42, 0.40, 4.64, 4.92))
BELLY = ((-1.25, 0.46, 4.38, 4.76), (-0.9, 0.78, 4.18, 4.76), (0.0, 0.94, 4.10, 4.76), (0.8, 0.80, 4.16, 4.76), (1.3, 0.50, 4.34, 4.76))


def prof(table):
    def f(x):
        return (0.0, *A.interp(table, x))
    return f


def materials():
    m = {}
    m["shell"] = player_zone(A.paint("cdrone_shell", A.UNDER, rough=0.5, spec=0.3), 3, False, shade=True, k=1.5)
    m["band"] = mat("cdrone_band", A.UNDER, rough=0.6)
    m["belly"] = mat("cdrone_belly", (0.60, 0.61, 0.61), rough=0.5)
    m["arm"] = mat("cdrone_arm", (0.050, 0.053, 0.060), rough=0.5)
    m["motor"] = mat("cdrone_motor", (0.075, 0.078, 0.086), rough=0.5)
    m["dark"] = mat("cdrone_dark", (0.022, 0.022, 0.025), rough=0.7)
    m["glass"] = A.glass("cdrone_glass", (0.022, 0.036, 0.055))
    m["card"] = mat("cdrone_card", (0.50, 0.335, 0.175), rough=0.85)
    m["lid"] = mat("cdrone_lid", (0.58, 0.40, 0.215), rough=0.85)
    m["edge"] = mat("cdrone_edge", (0.27, 0.165, 0.080), rough=0.85)
    m["label"] = mat("cdrone_label", (0.74, 0.74, 0.72), rough=0.7)
    m["sling"] = mat("cdrone_sling", (0.085, 0.09, 0.10), rough=0.6)
    return A.night(m)


def cargo(P, m):
    """荷の箱: 段ボールの色の箱・一回り大きいふた・会社の色の帯・白い荷札。"""
    hx, hy, top = CASE
    box("case", -hx, hx, -hy, hy, 0.10, top, m["card"], bevel=0.03, parent=P)
    box("foot", -hx + 0.06, hx - 0.06, -hy + 0.06, hy - 0.06, 0.0, 0.12, m["edge"], parent=P)
    box("lidrim", -hx - 0.05, hx + 0.05, -hy - 0.05, hy + 0.05, top - 0.14, top + 0.04, m["edge"], parent=P)
    box("lid", -hx - 0.05, hx + 0.05, -hy - 0.05, hy + 0.05, top + 0.03, LID_TOP, m["lid"], bevel=0.03, parent=P)
    box("band", -0.30, 0.30, -hy - 0.08, hy + 0.08, 0.02, LID_TOP + 0.03, m["band"], parent=P)
    for s in (-1, 1):                    # 荷札（前後の面の真ん中と、横の面の後ろ寄り）
        x0, x1 = sorted((s * (hx - 0.01), s * (hx + 0.03)))
        box(f"tagx{s}", x0, x1, -0.42, 0.42, 0.62, 1.18, m["label"], parent=P)
        y0, y1 = sorted((s * (hy - 0.01), s * (hy + 0.03)))
        box(f"tagy{s}", -1.02, -0.52, y0, y1, 0.62, 1.12, m["label"], parent=P)


def rods(P, m):
    """つり具: 箱の四隅の金具から胴の下へ寄る 4 本の棒。"""
    t = 0.075
    for i, (sx, sy) in enumerate(((-1, -1), (-1, 1), (1, -1), (1, 1))):
        ends = ((sx * 0.98, sy * 0.72, LID_TOP), (sx * 0.42, sy * 0.36, 4.26))
        hull(f"sling{i}", [(x + a, y + b, z) for x, y, z in ends for a in (-t, t) for b in (-t, t)], m["sling"], P)
        box(f"lug{i}", sx * 0.98 - 0.13, sx * 0.98 + 0.13, sy * 0.72 - 0.13, sy * 0.72 + 0.13, LID_TOP - 0.02, LID_TOP + 0.12, m["sling"], parent=P)


def machine(P, m):
    belly, shell = prof(BELLY), prof(SHELL)
    A.body("belly", [-1.25, -1.1, -0.9, -0.5, 0.0, 0.4, 0.8, 1.05, 1.3], belly, m["belly"], P, n=2.4, k=32, tip0=(-1.32, 0.0, 4.56), tip1=(1.38, 0.0, 4.54))
    A.body("shell", [-1.36, -1.25, -1.15, -0.95, -0.7, -0.35, 0.0, 0.3, 0.6, 0.85, 1.1, 1.28, 1.42], shell, m["shell"], P, n=2.3, k=36,
           tip0=(-1.44, 0.0, 4.78), tip1=(1.52, 0.0, 4.77))
    box("eye", 1.18, 1.62, -0.30, 0.30, 4.24, 4.60, m["glass"], bevel=0.06, parent=P)    # 前の目（向きが分かる）
    # 覆いの前の窓（黒い帯。どの向きでも前後が分かる）と、後ろ寄りの測位の白い円
    A.body_patch("visor", shell, 0.62, 1.22, lambda x: (0.55, math.pi - 0.55), m["glass"], P, n=2.3, off=0.03, nx=8, nt=16)
    cyl("gps", -0.55, 0.0, 5.38, 0.26, 0.16, "z", m["belly"], verts=20, parent=P)
    for i, a in enumerate(C.ANGLES):
        t = math.radians(a)
        c, s = math.cos(t), math.sin(t)
        pts = [(c * r - s * w * k, s * r + c * w * k, ARM_Z + h * k) for r, k in ((0.75, 1.25), (C.ARM, 0.85)) for w in (-0.12, 0.12) for h in (-0.11, 0.11)]
        hull(f"arm{i}", pts, m["arm"], P)
        x, y = c * C.ARM, s * C.ARM
        cyl(f"pod{i}", x, y, ARM_Z + 0.02, 0.25, 0.40, "z", m["dark"], verts=20, parent=P)
        cyl(f"motor{i}", x, y, ARM_Z + 0.34, 0.27, 0.26, "z", m["motor"], verts=20, parent=P)
        cyl(f"shaft{i}", x, y, C.ROTOR_Z - 0.08, 0.12, 0.26, "z", m["dark"], verts=12, parent=P)


def build(variant):
    P = pivot("cargo_drone", (0.0, 0.0, 0.0), V.HEADING[variant])
    m = materials()
    cargo(P, m)
    rods(P, m)
    machine(P, m)
    player_paint(P, {m["band"]: 0})
    bpy.context.view_layer.update()
    for i, key in ((0, "lamp"), (7, "lamp"), (3, "red"), (4, "red")):
        t = math.radians(C.ANGLES[i])
        r = C.ARM + 0.10
        litwin.spot(f"nav{i}", P, (r * math.cos(t), r * math.sin(t), ARM_Z - 0.32), 2, 2, m[key], near=1.0)
    return P
