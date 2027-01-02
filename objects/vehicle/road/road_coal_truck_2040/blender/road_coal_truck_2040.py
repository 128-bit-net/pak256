"""ばら積みのトラックの 2040 年の形（pak256_road_coal_truck_2040。運転台の無い電動の無人トラック）の Blender モデル（#1775）。MIT License。

淡い灰白の低い箱の荷台に、会社の色の太い縁。積んだ絵は石炭・鉄鉱石・穀物の山（材質は tools/blender/bulk_loads.py）。

tools/blender/run.py が読む（docs/blender-art.md の「モデルの決まり」）。変種は "<行>_<向き>"（行 = empty・Kohle・Eisenerz・grain、向きは V.DIRECTIONS）。
端の箱と車台は tools/blender/truck_2040_parts.py（2 台で共通）で、このファイルは荷台と積み荷だけ。
"""
import vehicles as V
from bulk_loads import bulk_mat
from road_vehicle_parts import mound, place, split_variant
from truck_1995_parts import HW, SCALE
from truck_2040_parts import BED, chassis, low_walls, materials

CELL = 256
ORIGIN_Y = 192
ROWS = ("empty", "Kohle", "Eisenerz", "grain")
VARIANTS = tuple(f"{r}_{d}" for r in ROWS for d in V.DIRECTIONS)
WALL_TOP = 2.08    # 荷台の壁の上の端
HEAP_TOP = 2.74    # 山の頂


def build(variant):
    row, d = split_variant(variant)
    P = place("road_coal_truck_2040", d, SCALE)
    m = materials()
    chassis(P, m)
    low_walls(P, m, WALL_TOP, 0.18)
    if row != "empty":
        x0, x1 = BED
        mound("heap", x0 - 0.1, x1 + 0.1, HW - 0.14, WALL_TOP - 0.3, WALL_TOP - 0.1, HEAP_TOP,
              ((-0.55, 0.36, 0.95), (0.12, 0.36, 1.0), (0.7, 0.28, 0.85)), bulk_mat("tr40", row), P, nx=48, lumps=0.05, seed=2040)
    return P
