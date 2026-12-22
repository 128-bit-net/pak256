"""狭軌の木材の貨車（pak256_narrow_log_wagon。#826）の Blender モデル。MIT License。

tools/blender/run.py が読む（docs/blender-art.md の「モデルの決まり」）。変種は "<行>_<向き>"（行 = empty・Holz・Bretter。
表の freightimagetype の順 0 = Holz・1 = Bretter が、シートの 1・2 行目）。
- 枠と走り装置は狭軌の混載貨車と同じ（低い側板・四隅の柱・2 軸）に、丸太を止める支柱を両側に 2 本ずつ。支柱は空の絵でも見える。
- 積んだ絵: Holz は丸太の俵積み（下から 3・2・1 本。径 0.42m）、Bretter は淡い色の板の束（前後 2 束 × 2 段）。材質と作りは標準軌の長物車と同じ。
外接枠は draw_narrow.py の LOG_ROWS・辞書の大きさと ±2px。
"""
import vehicles as V
from wagon_parts import (RAIL_H, SLAB, finish_flat, flat_materials, flat_wagon, gear_materials, length_m, load_materials, logs, parse, place,
                         planks, running_gear)

CELL = 512
ORIGIN_Y = 320
ROWS = ("empty", "Holz", "Bretter")
VARIANTS = tuple(f"{r}_{d}" for r in ROWS for d in V.DIRECTIONS)

# 実物の大きさ（辞書と同じ値。HEIGHT_M は柱の上、FLOOR_M は床の下面。どれも狭軌の混載貨車と同じ）
REAL_LENGTH_M = 6.6
WIDTH_M = 1.8
HEIGHT_M = 1.9
FLOOR_M = 0.6
BOGIE_WIDTH_M = 1.2
GEAR = (0.26, 0.32, 0.6, None)   # 車輪の半径・車輪の横の位置・台車の半幅・軸距の半分（None は 2 軸貨車）
LOG_DECK = (104, 90, 72)         # 標準軌の長物車の床と枠の色


def build(variant):
    row, d = parse(variant)
    P = place("narrow_log_wagon", d)
    L = length_m(REAL_LENGTH_M)
    hw = WIDTH_M / 2
    m = gear_materials("nlogw")
    m.update(flat_materials("nlogw", LOG_DECK))
    m.update(load_materials("nlogw"))
    running_gear(P, m, L, FLOOR_M, GEAR)
    flat_wagon(P, m, L, hw, FLOOR_M, SLAB, RAIL_H, HEIGHT_M, stanchions=tuple(-L * t for t in (0.34, 0.66)))
    finish_flat(P, m, L)
    z0 = FLOOR_M + SLAB
    x0, x1 = -0.06 * L, -0.94 * L
    if row == "Holz":
        logs(P, m, x0, x1, z0, (3, 2, 1), 0.42)
    elif row == "Bretter":
        planks(P, m, x0, x1, 0.62, z0, 1.75)
    return P
