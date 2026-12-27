"""馬 1 頭の姿勢の案（#1327）の Blender モデル。MIT License。変種は "<姿勢>_<向き>"（stand・walk・trot）。

馬具を付けた馬 1 頭を、道路の車両と同じ置き方（鼻先が基準点、右側の車線）で描く。拡大はバスと同じ（長さ 1.2375・幅 1.22・高さ 1.30）。
"""
import vehicles as V
from horse_parts import MOMENT, POSES, build_horse
from road_vehicle_parts import place, split_variant

CELL = 256
ORIGIN_Y = 192
VARIANTS = tuple(f"{p}_{d}" for p in POSES for d in V.DIRECTIONS)
SCALE = (9 * V.M_PER_UNIT / 12.0, 1.22, 1.30)


def build(variant):
    pose, d = split_variant(variant)
    P = place("horse", d, SCALE)
    build_horse(P, "a", 0.0, 0.0, pose, "chestnut", MOMENT[pose][0], traces=False)
    return P
