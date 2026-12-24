"""貨物ドローン（箱をつるす多翼の機体）の案（#1075）の Blender モデル。MIT License。tools/blender/run.py が読む。

- 8 本の腕の先に回転翼（回っている円は rotor.py が重ねる。ここは電動機だけ）。真ん中の胴の下に、つり具で荷の箱を 1 つ。
- 変種は "<倍率>_<向き>"。x10 = 実物の大きさ（差し渡し 4.2m）、x15・x20・x25 = その 1.5・2・2.5 倍。形は同じで、親の拡大だけを変える。
- 会社の色1: 胴の上の覆いと、箱の帯。夜に光る所: 前の 2 本の腕の先（白）・後ろの 2 本（赤）。
モデルの座標（倍率 1。m）: x = 前、y = 右、z = 上。箱の底が地面（z = 0）。
"""
import math

import bpy

import litwin
import vehicles as V
from common import box, cyl, light_mat, mat, pivot, player_paint
from vehicle_parts import hull

CELL, ORIGIN_Y = 256, 192
SIZES = {"x10": 1.0, "x15": 1.5, "x20": 2.0, "x25": 2.5}
VARIANTS = tuple(f"{s}_{d}" for s in SIZES for d in V.DIRECTIONS)
ARM, ROTOR, ROTOR_Z = 1.55, 0.55, 2.12       # 腕の長さ・回転翼の半径・円の高さ（rotor.py の drone も同じ値）
ANGLES = tuple(22.5 + 45 * k for k in range(8))


def build(variant):
    size, direction = variant.split("_")
    k = SIZES[size]
    P = pivot("drone", (0.0, 0.0, 0.0), V.HEADING[direction])
    P.scale = (k, k, k)
    shell = mat("dr_shell", (0.2, 0.2, 0.2), rough=0.4)
    band = mat("dr_band", (0.2, 0.2, 0.2), rough=0.6)
    white = mat("dr_white", (0.66, 0.67, 0.67), rough=0.5)
    arm = mat("dr_arm", (0.060, 0.063, 0.070), rough=0.5)
    motor = mat("dr_motor", (0.20, 0.205, 0.215), rough=0.45, metal=0.3)
    dark = mat("dr_dark", (0.022, 0.022, 0.025), rough=0.7)
    card = mat("dr_case", (0.50, 0.33, 0.17), rough=0.85, noise=(2.0, 0.05))
    edge = mat("dr_edge", (0.33, 0.21, 0.10), rough=0.85)
    lamp = light_mat(mat("dr_lamp", (0.72, 0.70, 0.60), rough=0.3), "lamp")
    red = light_mat(mat("dr_red", (0.30, 0.03, 0.025), rough=0.4), "tail")
    # 荷の箱（ふたの縁と、会社の色の帯。角の当て木は縦の縞に見えたので付けない）
    box("case", -0.62, 0.62, -0.48, 0.48, 0.0, 0.80, card, parent=P)
    box("lid", -0.65, 0.65, -0.51, 0.51, 0.74, 0.88, edge, parent=P)
    box("lidtop", -0.56, 0.56, -0.42, 0.42, 0.86, 0.90, card, parent=P)
    box("band", -0.15, 0.15, -0.53, 0.53, 0.01, 0.915, band, parent=P)
    # つり具（4 本の斜めの棒。箱の上の面が見えるよう、枠は付けない）
    for x in (-1, 1):
        for y in (-1, 1):
            hull("sling", [(x * (0.46 + d), y * (0.33 + e), 0.89) for d in (0, 0.06) for e in (0, 0.06)]
                 + [(x * (0.14 + d), y * (0.10 + e), 1.70) for d in (0, 0.06) for e in (0, 0.06)], arm, P)
    # 胴: 平たい八角の箱に、丸い覆い
    ring = [(math.cos(math.radians(a)), math.sin(math.radians(a))) for a in ANGLES]
    hull("belly", [(c * r, s * r, z) for z, r in ((1.62, 0.36), (1.72, 0.58), (1.86, 0.58)) for c, s in ring], white, P)
    hull("shell", [(c * r * 1.12, s * r, z) for z, r in ((1.82, 0.52), (2.00, 0.48), (2.14, 0.28)) for c, s in ring], shell, P)
    box("nose", 0.45, 0.66, -0.17, 0.17, 1.70, 1.88, dark, bevel=0.03, parent=P)      # 前の目
    for i, (c, s) in enumerate(ring):
        hull(f"arm{i}", [(c * r - s * w, s * r + c * w, 1.80 + h) for r in (0.45, ARM) for w in (-0.05, 0.05) for h in (-0.05, 0.05)], arm, P)
        cyl(f"motor{i}", c * ARM, s * ARM, 1.90, 0.12, 0.26, "z", motor, verts=12, parent=P)
        cyl(f"cap{i}", c * ARM, s * ARM, 2.06, 0.07, 0.10, "z", dark, verts=10, parent=P)
    player_paint(P, {shell: 0, band: 0})
    bpy.context.view_layer.update()
    for i, m in ((0, lamp), (7, lamp), (3, red), (4, red)):
        c, s = ring[i]
        n = 1 if k < 1.5 else 2
        litwin.spot(f"nav{i}", P, (c * (ARM + 0.10), s * (ARM + 0.10), 1.78), n, n, m, near=0.3)
    return P
