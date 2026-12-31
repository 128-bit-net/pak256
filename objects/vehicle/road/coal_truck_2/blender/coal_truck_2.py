"""石炭のトラックの 2 代目（pak256_coal_truck_2。1960 年）の Blender モデル（#1088）。MIT License。

鉄のダンプ荷台（赤茶。前の壁が高く、後ろの端が斜めに切れた箱）。積んだ絵は荷台に石炭か鉄鉱石か穀物の山（鉱石の材質は tools/blender/bulk_loads.py）。空でも 1 代目の灰の箱と色と形で分かれる。

tools/blender/run.py が読む（docs/blender-art.md の「モデルの決まり」）。変種は "<行>_<向き>"（行 = empty・Kohle・Eisenerz・grain、向きは V.DIRECTIONS）。
運転台と車台は tools/blender/truck_1960_parts.py（3 台で共通）で、このファイルは荷台と積み荷だけ。
"""
import vehicles as V
from bulk_loads import bulk_mat
from common import box, mat
from road_vehicle_parts import lin, mound, place, split_variant
from truck_1960_parts import FLOOR, HW, L, SCALE, cab, chassis, materials
from body_parts import side_box
from vehicle_parts import hull, side_y

CELL = 256
ORIGIN_Y = 192
ROWS = ("empty", "Kohle", "Eisenerz", "grain")
VARIANTS = tuple(f"{r}_{d}" for r in ROWS for d in V.DIRECTIONS)


def bed_materials(m):
    m["dump"] = mat("tr60_dump", lin((158, 88, 58), 1.12), rough=0.55, spec=0.35, noise=(3.0, 0.07), bump=(30, 0.04))
    m["dump_dk"] = mat("tr60_dump_dk", lin((118, 64, 44), 1.05), rough=0.6, noise=(3.0, 0.06))
    m["dump_in"] = mat("tr60_dump_in", lin((92, 74, 64), 0.9), rough=0.8, noise=(5.0, 0.14))
    m["coal"] = mat("tr60_coal", (0.008, 0.008, 0.009), rough=0.5, spec=0.35, noise=(30.0, 0.5), bump=(25, 0.8))


def bed_coal(P, m, x0, row):
    """鉄のダンプ荷台: 前の壁が高く、後ろの端が斜めに切れた箱。外に縦の補強"""
    x0 -= 0.1
    xb, top, front_top = -L + 0.02, 1.92, 2.18
    t = 0.09
    for s in (-1, 1):   # 側面の壁: 後ろの下の角が斜め
        prof = ((x0 - 0.02, FLOOR), (xb + 0.42, FLOOR), (xb + 0.01, top - 0.02), (x0 - 0.02, top - 0.02))
        hull(f"wall{s}", [(x, y, z) for x, z in prof for y in side_y(s, HW - 0.04, -t, 0.0)], m["dump"], P)
        for k in range(5):
            x = x0 - 0.12 - k * (x0 - xb - 0.5) / 4
            side_box(P, f"rib{s}{k}", s, HW - 0.04, x - 0.055, x + 0.055, FLOOR, top - 0.06, m["dump"], 0.04)
        side_box(P, f"rim{s}", s, HW - 0.04, x0 - 0.012, xb, top - 0.12, top, m["dump_dk"], 0.045, depth=t + 0.02)
        side_box(P, f"sill{s}", s, HW - 0.04, x0 - 0.012, xb + 0.4, FLOOR - 0.04, FLOOR + 0.1, m["dump_dk"], 0.03, depth=t - 0.02)
    box("bfront", x0 - t, x0, -HW + 0.055, HW - 0.055, FLOOR + 0.01, front_top, m["dump"], bevel=0.03, parent=P)
    for y in (-0.6, 0.0, 0.6):
        box(f"bfr{y}", x0 - 0.01, x0 + 0.05, y - 0.07, y + 0.07, FLOOR, front_top - 0.05, m["dump_dk"], parent=P)
    hull("gate", [(x + o, y, z) for x, z in ((xb + 0.4, FLOOR), (xb, top - 0.05)) for o in (0.0, 0.08) for y in (-HW + 0.12, HW - 0.12)], m["dump"], P)
    for y in (-0.7, 0.0, 0.7):
        hull(f"grib{y}", [(x + o, y + q, z) for x, z in ((xb + 0.4, FLOOR + 0.02), (xb, top - 0.07)) for o in (-0.012, 0.03) for q in (-0.07, 0.07)], m["dump_dk"], P)
    box("bfloor", xb + 0.42, x0 - 0.02, -HW + 0.1, HW - 0.1, FLOOR, FLOOR + 0.12, m["dump_in"], parent=P)
    if row != "empty":
        mound("heap", x0 - 0.06, xb + 0.06, HW - 0.12, top - 0.3, top - 0.08, 2.72,
              ((-0.5, 0.42, 0.95), (0.25, 0.42, 1.0), (0.8, 0.3, 0.78), (-0.95, 0.3, 0.7)), m["coal"] if row == "Kohle" else bulk_mat("tr60", row), P, lumps=0.05, seed=1074)


def build(variant):
    row, d = split_variant(variant)
    P = place("coal_truck_2", d, SCALE)
    m = materials(bed_materials)
    x0 = cab(P, m)
    chassis(P, m, x0)
    bed_coal(P, m, x0, row)
    return P
