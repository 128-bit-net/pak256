"""油槽はしけ（pak256_barge_oil。動力なし。#1277）の Blender モデル。MIT License。

tools/blender/run.py が読む（docs/blender-art.md の「モデルの決まり」）。変種は "<行>_<向き>"（行 = empty・Oel、向きは V.DIRECTIONS）。
積み荷はタンクの中で見えないので、1 行目（積んだ絵。石油・ガソリンで同じ）は船体が沈むだけ。
緑のタンクの上面（海の油槽船と同じ色）に、丸いふた・前後の管・横に渡る荷役の管・船尾寄りのポンプ室を置き、開いた倉のはしけと見分ける。
船体と端の甲板は、はしけで共有の objects/vehicle/water/blender/parts_barge.py。灯り・煙は無い。
"""
import math
import os
import sys

from common import box

import vehicles as V

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "blender"))
import parts_barge as B  # noqa: E402
import parts_ship as S  # noqa: E402

CELL = 512
ORIGIN_Y = 320
ROWS = ("empty", "Oel")
VARIANTS = tuple(f"{r}_{d}" for r in ROWS for d in V.DIRECTIONS)

HULL_Z = 1.4
TANK = (3.3, 20.3, 2.75, 2.15)   # タンクの上面: 船首からの始め・終わり（m）、幅の半分、上の高さ
PUMP = (17.6, 19.7, 1.5, 3.7)    # ポンプ室: 船首からの始め・終わり（m）、幅の半分、上の高さ


def pipe(name, x0, x1, y, z, r, m, P, k=12):
    """前後に走る管"""
    rings = [[(x, y + r * math.cos(2 * math.pi * i / k), z + r * math.sin(2 * math.pi * i / k)) for i in range(k)] for x in (x0, x1)]
    S.loft(name, rings, m, P, lambda c: ((x0 + x1) / 2, y, z), tip0=(x0, y, z), tip1=(x1, y, z))


def build(variant):
    _, _, P, m, _ = B.start(variant, "barge_oil")
    tank = S.paint("o_tank", S.target((92, 138, 112), S.TOP), rough=0.7, noise=(1.4, 0.06), spec=0.15)
    seam = S.paint("o_seam", S.target((58, 92, 76), S.TOP), rough=0.75, spec=0.15)
    lid = S.paint("o_lid", S.srgb((206, 204, 190)), rough=0.5)
    cream = S.paint("o_pipe", S.srgb((214, 208, 190)), rough=0.5)
    red = S.paint("o_pipe2", S.srgb((196, 88, 52)), rough=0.5)
    white = S.paint("o_white", (0.94, 0.92, 0.84), rough=0.5)
    b0, b1, hw, top = TANK
    x0, x1 = B.X(b1), B.X(b0)
    box("tank", x0, x1, -hw, hw, HULL_Z - 0.1, top, tank, bevel=0.08, parent=P)
    n = 5
    for i in range(1, n):   # タンクの境の桁
        x = x0 + (x1 - x0) * i / n
        box(f"tseam{i}", x - 0.15, x + 0.15, -hw - 0.03, hw + 0.03, HULL_Z, top + 0.05, seam, parent=P)
    for i in range(1, n):   # 丸いふた（左右 1 つずつ。一番後ろはポンプ室）
        x = x0 + (x1 - x0) * (i + 0.5) / n
        if i == 2:
            continue    # 真ん中は荷役の管
        for s in (-1, 1):
            S.post(f"lid{i}{s}", x, s * 1.75, top - 0.04, top + 0.5, 0.66, lid, P, k=18)
            S.post(f"lid{i}{s}k", x, s * 1.75, top + 0.46, top + 0.66, 0.26, m["iron"], P)
    xp = B.X(PUMP[0])
    pipe("pipe_a", xp - 0.1, x1 - 0.7, -0.35, top + 0.3, 0.2, cream, P)
    pipe("pipe_b", xp - 0.1, x1 - 0.7, 0.35, top + 0.3, 0.2, red, P)
    # 荷役の管（横に 2 本、両舷の端に継ぎ手と脚）
    xm = (x0 + x1) / 2
    for i in (-1, 1):
        x = xm + i * 0.6
        S.drum(f"man{i}", x, -hw - 0.2, hw + 0.2, top + 0.66, 0.22, red if i > 0 else cream, P)
        for s in (-1, 1):
            S.drum(f"man{i}{s}f", x, s * (hw + 0.05), s * (hw + 0.3), top + 0.66, 0.36, m["iron"], P)
            y = s * (hw - 0.45)
            box(f"man{i}{s}l", x - 0.14, x + 0.14, y - 0.14, y + 0.14, top - 0.02, top + 0.52, m["iron"], parent=P)
    # ポンプ室
    p0, p1, phw, pz = PUMP
    S.roof_house("pump", B.X(p1), B.X(p0), phw, top, pz - top, white, m["fit"], m["iron"], P, eave=0.14, pane=0.42)
    S.mushroom("vent", B.X(p1) + 0.75, 0.75, pz + 0.12, m["vent"], m["fit"], P, r=0.4, h=0.7)
    return P
