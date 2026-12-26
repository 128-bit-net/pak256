"""長物はしけ（pak256_barge_log。動力なし。#1277）の Blender モデル。MIT License。

tools/blender/run.py が読む（docs/blender-art.md の「モデルの決まり」）。変種は "<行>_<向き>"（行 = empty・Holz・Bretter、向きは V.DIRECTIONS）。
倉は無く、一段高い板張りの荷台の両側に支柱を立てる。シートは 0 行 = 空（板の床・枕の横木・支柱）、1 行 = 丸太の俵積み 3 山、
2 行 = 製材の束（前後 4 × 左右 2 × 2 段）。
船体と端の甲板は、はしけで共有の objects/vehicle/water/blender/parts_barge.py（積んだ絵は船体が沈む）。灯り・煙は無い。
"""
import os
import sys

from common import box
from road_vehicle_parts import log_pile
from wagon_parts import load_materials

import vehicles as V

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "blender"))
import parts_barge as B  # noqa: E402
import parts_ship as S  # noqa: E402

CELL = 512
ORIGIN_Y = 320
ROWS = ("empty", "Holz", "Bretter")
VARIANTS = tuple(f"{r}_{d}" for r in ROWS for d in V.DIRECTIONS)

HULL_Z = 1.4
BED = (3.2, 20.2, 3.1)       # 荷台: 船首からの始め・終わり（m）、幅の半分
BED_Z = HULL_Z + 0.24        # 荷台の床
STAKE_Z = BED_Z + 1.5        # 支柱の上
LOG_D = 0.62


def bundles(x0, x1, z0, m, P):
    """製材の束: 前後 4 × 左右 2 × 2 段。上の面に板の目、束ごとに締め金 2 本"""
    deals = S.deck_planks("l_deals", S.target((224, 190, 128), S.TOP), plank=0.42, length=9.0, tint=0.16, seam=0.55)
    step, h, w = (x1 - x0) / 4, 0.74, 2.55
    for t in range(2):
        za = z0 + t * (h + 0.1)
        for i in range(4):
            a, b = x0 + step * i + 0.14, x0 + step * (i + 1) - 0.14
            for s in (-1, 1):
                y0, y1 = sorted((s * 0.1, s * (0.1 + w)))
                d = 0.012 * t   # 段で面をずらす
                box(f"deal{t}{i}{s}", a + d, b - d, y0 + d, y1 - d, za, za + h, deals, bevel=0.03, parent=P)
                for k, x in enumerate((a + 0.8, b - 0.8)):
                    box(f"band{t}{i}{s}{k}", x - 0.08, x + 0.08, y0 - 0.015, y1 + 0.015, za + 0.03, za + h + 0.02, m["strap"], parent=P)
            for k, x in enumerate((a + 0.35, b - 0.35)):
                box(f"dun{t}{i}{k}", x - 0.1, x + 0.1, -w - 0.12, w + 0.12, za - 0.1, za + 0.005, m["dunnage"], parent=P)


def build(variant):
    row, _, P, m, _ = B.start(variant, "barge_log")
    m.update(load_materials("l"))
    bed = S.deck_planks("l_bed", S.target((158, 124, 84), S.TOP), plank=0.55, length=6.0, tint=0.12, seam=0.62)
    steel = S.paint("l_stake", S.srgb((86, 92, 98)), rough=0.6)
    b0, b1, hw = BED
    x0, x1 = B.X(b1), B.X(b0)
    box("bed", x0, x1, -hw, hw, HULL_Z - 0.1, BED_Z, bed, parent=P)
    for i in range(7):      # 枕の横木
        x = x0 + (x1 - x0) * (i + 0.5) / 7
        box(f"bearer{i}", x - 0.17, x + 0.17, -hw + 0.12, hw - 0.12, BED_Z - 0.02, BED_Z + 0.2, m["dunnage"], parent=P)
    for i in range(6):      # 支柱と、根元の座
        x = x0 + (x1 - x0) * (i + 0.5) / 6
        for s in (-1, 1):
            y = s * (hw - 0.02)
            box(f"stake{i}{s}", x - 0.16, x + 0.16, y - 0.13, y + 0.13, HULL_Z - 0.05, STAKE_Z, steel, parent=P)
            box(f"shoe{i}{s}", x - 0.27, x + 0.27, y - 0.2, y + 0.2, HULL_Z - 0.05, BED_Z + 0.12, steel, parent=P)
    z = BED_Z + 0.2
    if row == "Holz":
        third = (x1 - x0) / 3
        for i in range(3):
            log_pile(P, m, m["bark"], m["cut"], x0 + third * (i + 1) - 0.1, x0 + third * i + 0.1, z, (9, 8, 7), d=LOG_D, seed=7 + i)
    elif row == "Bretter":
        bundles(x0, x1, z + 0.02, m, P)
    return P
