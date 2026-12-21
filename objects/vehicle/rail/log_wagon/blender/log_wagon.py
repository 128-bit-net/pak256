"""長物用の貨車（pak256_log_wagon。#762）の Blender モデル。MIT License。

tools/blender/run.py が読む（docs/blender-art.md の「モデルの決まり」）。変種は "<行>_<向き>"（行 = empty・Holz・Bretter。
表の freightimagetype の順 0 = Holz・1 = Bretter が、シートの 1・2 行目）。
- 低い側板と四隅の柱の平らな板の貨車（混載用の貨車と同じ枠。tools/blender/wagon_parts.py の flat_wagon）に、丸太を止める杭を両側に 3 本ずつ。
  2 軸台車 2 つ・台車の間の魚腹形の側ばり。
- 積んだ絵: Holz は丸太の俵積み（下から 4・3・2 本。径 0.44m。道路の長物用のトラックと同じ log_pile と材質）、
  Bretter は淡い色の板の束（前後 2 束 × 2 段、下に敷き木、締め金）。高さは今の絵の箱（丸太 2.25m・板 2.2m）に合わせる。
外接枠は今の絵の箱（draw_trains.py の LOG_ROWS・辞書の大きさ）と ±2px。
"""
import vehicles as V
from wagon_parts import (RAIL_H, SLAB, finish_flat, flat_materials, flat_wagon, gear_materials, length_m, load_materials, logs, parse, place,
                         planks, running_gear)

CELL = 512
ORIGIN_Y = 320
ROWS = ("empty", "Holz", "Bretter")
VARIANTS = tuple(f"{r}_{d}" for r in ROWS for d in V.DIRECTIONS)

# 実物の大きさ（draw_trains.py の辞書と同じ値。HEIGHT_M は柱の上、FLOOR_M は床の下面）
REAL_LENGTH_M = 13.2
WIDTH_M = 2.2
HEIGHT_M = 2.4
FLOOR_M = 0.8
BOGIE_WIDTH_M = 1.8
GEAR = (0.43, 0.72, 0.9, 0.9)   # 車輪の半径・車輪の横の位置・台車の半幅・軸距の半分
LOG_DECK = (104, 90, 72)        # 今の絵の床と枠の色（draw_vehicles.py の LOG_DECK）


def build(variant):
    row, d = parse(variant)
    P = place("log_wagon", d)
    L = length_m(REAL_LENGTH_M)
    hw = WIDTH_M / 2
    m = gear_materials("logw")
    m.update(flat_materials("logw", LOG_DECK))
    m.update(load_materials("logw"))
    running_gear(P, m, L, FLOOR_M, GEAR)
    flat_wagon(P, m, L, hw, FLOOR_M, SLAB, RAIL_H, HEIGHT_M, stanchions=tuple(-L * t for t in (0.27, 0.5, 0.73)))
    finish_flat(P, m, L)
    z0 = FLOOR_M + SLAB
    x0, x1 = -0.06 * L, -0.94 * L   # 今の絵の積み荷の箱の前後
    if row == "Holz":
        logs(P, m, x0, x1, z0, (4, 3, 2), 0.44)
    elif row == "Bretter":
        planks(P, m, x0, x1, 0.75, z0, 2.2)
    return P
