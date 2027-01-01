"""石炭のトラックの 3 代目（pak256_coal_truck_3。1995 年）の Blender モデル（#1775）。MIT License。

深い緑のダンプ荷台: 壁が上へ開いた深い箱で、太い縁と、間の広い補強。前の壁は運転台へ傾き、運転台との間に荷台を上げる筒が立つ。後ろの扉は斜め。
積んだ絵は石炭・鉄鉱石・穀物の山（材質は tools/blender/bulk_loads.py）。1 代目の灰の箱・2 代目の赤茶の浅い箱とは、色・深さ・3 軸の車輪で分かれる。

tools/blender/run.py が読む（docs/blender-art.md の「モデルの決まり」）。変種は "<行>_<向き>"（行 = empty・Kohle・Eisenerz・grain、向きは V.DIRECTIONS）。
運転台と車台は tools/blender/truck_1995_parts.py（3 台で共通）で、このファイルは荷台と積み荷だけ。
"""
import vehicles as V
from bulk_loads import bulk_mat
from common import box, cyl, mat
from road_vehicle_parts import lin, mound, place, split_variant
from truck_1995_parts import BED_X, FLOOR, HW, L, SCALE, cab, chassis, materials
from vehicle_parts import hull

CELL = 256
ORIGIN_Y = 192
ROWS = ("empty", "Kohle", "Eisenerz", "grain")
VARIANTS = tuple(f"{r}_{d}" for r in ROWS for d in V.DIRECTIONS)

LOW, WIDE = HW - 0.2, HW - 0.03   # 壁の外の面の半幅（下・上）
WALL_TOP = 2.3
T = 0.09


def bed_materials(m):
    m["dump"] = mat("tr95_dump", lin((62, 118, 84), 1.12), rough=0.5, spec=0.4, noise=(3.0, 0.05), bump=(30, 0.03))
    m["dump_dk"] = mat("tr95_dump_dk", lin((42, 84, 60), 1.05), rough=0.55, noise=(3.0, 0.05))
    m["dump_hi"] = mat("tr95_dump_hi", lin((92, 148, 112), 1.1), rough=0.5, noise=(3.0, 0.04))
    m["dump_in"] = mat("tr95_dump_in", lin((92, 96, 92), 0.95), rough=0.7, noise=(5.0, 0.16))


def half(z):
    """高さ z の、壁の外の面の半幅"""
    return LOW + (WIDE - LOW) * (z - FLOOR) / (WALL_TOP - FLOOR)


def bed(P, m, x0, x1, row, ribs=4):
    """ダンプ荷台（前の端 x0・後ろの端 x1）と積み荷"""
    zt = WALL_TOP
    xf, xr = x0 - 0.3, x1 + 0.34      # 床の前と後ろの端（壁は前へ・後ろへ開く）

    def xs(z):
        t = (z - FLOOR) / (zt - FLOOR)
        return xf + (x0 - xf) * t, xr + (x1 + 0.02 - xr) * t
    for s in (-1, 1):
        hull(f"wall{s}", [(x, s * (half(z) - o), z) for z in (FLOOR, zt - 0.05) for x in xs(z) for o in (0.0, T)], m["dump"], P)
        (fa, ra), zr = xs(zt), zt - 0.17
        hull(f"rim{s}", [(x, s * (half(z) + o), z) for z in (zr, zt) for x in (fa - 0.006, ra + 0.006) for o in (-T - 0.01, 0.028)], m["dump_hi"], P)
        for k in range(ribs):
            x = xf - 0.25 - k * (xf - xr - 0.5) / (ribs - 1)
            hull(f"rib{s}{k}", [(x + q, s * (half(z) + o), z) for z in (FLOOR + 0.02, zr + 0.01) for q in (-0.07, 0.07) for o in (-0.02, 0.026)], m["dump_dk"], P)
        box(f"sill{s}", xr - 0.02, xf + 0.02, *sorted((s * (LOW - 0.16), s * (LOW + 0.03))), FLOOR - 0.07, FLOOR + 0.1, m["dump_dk"], parent=P)
    for name, i, d in (("front", 0, -1), ("gate", 1, 1)):   # 前の壁と後ろの扉
        hull(name, [(xs(z)[i] + o, s * (half(z) - 0.02), z) for z in (FLOOR + 0.004, zt - 0.03) for o in (0.0, d * T) for s in (-1, 1)], m["dump"], P)
        hull(name + "rim", [(xs(z)[i] + o, s * (half(z) - 0.03), z) for z in (zt - 0.16, zt - 0.006) for o in (-d * 0.014, d * (T + 0.01)) for s in (-1, 1)], m["dump_hi"], P)
        for y in (-0.5, 0.5):
            hull(f"{name}rib{y}", [(xs(z)[i] + o, y + q, z) for z in (FLOOR + 0.03, zt - 0.17) for o in (-d * 0.018, d * 0.03) for q in (-0.07, 0.07)], m["dump_dk"], P)
    box("bfloor", xr, xf, -LOW + 0.03, LOW - 0.03, FLOOR, FLOOR + 0.1, m["dump_in"], parent=P)
    cyl("ram", x0 + 0.1, 0.0, 1.5, 0.11, 1.3, "z", m["steel"], verts=20, parent=P)   # 荷台を上げる筒
    if row != "empty":
        mound("heap", x0 - 0.1, x1 + 0.12, WIDE - 0.1, zt - 0.35, zt - 0.1, 2.98,
              ((-0.52, 0.40, 0.96), (0.22, 0.42, 1.0), (0.78, 0.3, 0.8), (-0.95, 0.3, 0.6)), bulk_mat("tr95", row), P, nx=44, lumps=0.05, seed=1775)


def build(variant):
    row, d = split_variant(variant)
    P = place("coal_truck_3", d, SCALE)
    m = materials(bed_materials)
    cab(P, m)
    chassis(P, m)
    bed(P, m, BED_X, -L, row)
    return P
