"""ばら積みはしけ（pak256_barge_bulk。動力なし。#1277）の Blender モデル。MIT License。

tools/blender/run.py が読む（docs/blender-art.md の「モデルの決まり」）。変種は "<行>_<向き>"（行 = empty・Kohle・Eisenerz・grain、向きは V.DIRECTIONS）。
シートは 0 行 = 空（開いた倉の内の床）、1〜3 行 = 積んだ絵（倉に盛った石炭・鉄鉱石・穀物の山。材質は tools/blender/bulk_loads.py）。
船体と端の甲板は、はしけで共有の objects/vehicle/water/blender/parts_barge.py（積んだ絵は船体が沈む）。灯り・煙は無い。
"""
import math
import os
import random
import sys

from bulk_loads import bulk_mat

import vehicles as V

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "blender"))
import parts_barge as B  # noqa: E402
import parts_ship as S  # noqa: E402

CELL = 512
ORIGIN_Y = 320
ROWS = ("empty", "Kohle", "Eisenerz", "grain")
VARIANTS = tuple(f"{r}_{d}" for r in ROWS for d in V.DIRECTIONS)

HULL_Z = 1.4
HOLD = (0.13, 0.89, 0.78)    # 倉（船首からの始め・終わりの割合、幅の割合）
HOLD_TOP = HULL_Z + 0.65     # 倉の縁の上
FLOOR_Z = 0.4                # 倉の底
LOAD_TOP = HULL_Z + 1.8      # 積み荷の山の頂
CREST = {"Kohle": (0.050, 0.050, 0.054), "Eisenerz": (0.34, 0.085, 0.050), "grain": (0.82, 0.50, 0.12)}   # 山の頂の色（線形）


def heap(x0, x1, hw, m, P, piles=4, seed=1277):
    """積み荷の山: 樋で落とした piles 個の円錐がつながった形。縁は倉の縁の少し下。むらは固定の種"""
    rnd = random.Random(seed)
    nx, ny = 60, 22
    base = HOLD_TOP - 0.32
    r = (x1 - x0) / piles * 0.68
    tops = [(x0 + (x1 - x0) * (k + 0.5) / piles, q) for k, q in zip(range(piles), (0.94, 1.0, 0.92, 0.98))]

    def z(x, y):
        edge = min(1.0, (x - x0) / 0.5, (x1 - x) / 0.5, (hw - abs(y)) / 0.4)
        h = max(q * (1 - min(1.0, math.hypot((x - c) / r, y / (hw * 1.2)))) for c, q in tops)
        return base + (LOAD_TOP - base) * h * edge + (rnd.uniform(-0.07, 0.07) if edge > 1e-6 else 0.0)
    verts = [(x0 + (x1 - x0) * i / nx, -hw + 2 * hw * j / ny) for i in range(nx + 1) for j in range(ny + 1)]
    verts = [(x, y, z(x, y)) for x, y in verts]
    w = ny + 1
    faces = [(i * w + j, i * w + j + 1, (i + 1) * w + j + 1, (i + 1) * w + j) for i in range(nx) for j in range(ny)]
    S.solid("load", verts, faces, m, P, lambda c: (c[0], c[1], c[2] - 5.0))


def build(variant):
    row, d, P, m, _ = B.start(variant, "barge_bulk", HOLD)
    x0, x1, hw = B.hold_rect(HOLD)
    B.coaming(x0, x1, hw, HOLD_TOP, m, P)
    ix0, ix1, ihw = x0 + 0.28, x1 - 0.28, hw - 0.28
    mh = B.hold_materials("bulk", (122, 92, 74), (156, 122, 98), (112, 92, 78))
    B.hold_box(ix0, ix1, ihw, FLOOR_Z, HOLD_TOP - 0.05, mh, P, ribs=row == "empty")
    if row != "empty":
        # 画面の縦の向き（se・nw）は 4 つの山が縦に重なって板に見えるので、頂をほかの向きより明るくする
        load = B.lighten_top(bulk_mat("b", row), HOLD_TOP + 0.2, LOAD_TOP - 0.1, CREST[row], 1.0 if d in ("se", "nw") else 0.5)
        heap(ix0 + 0.01, ix1 - 0.01, ihw - 0.01, load, P)
    return P
