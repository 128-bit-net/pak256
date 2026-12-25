"""鋼材の貨車（pak256_steel_wagon。#1185）の Blender モデル。MIT License。

tools/blender/run.py が読む（docs/blender-art.md の「モデルの決まり」）。変種は "<行>_<向き>"（行 = empty・Stahl、向きは V.DIRECTIONS）。
- 側板も柱も無い低い鋼の床の、2 軸台車 2 つの平らな貨車。両側の深い側ばりと両端の低い板が会社の色1。床にコイルを受ける木のくさびが並ぶ
  （空でも、側板と杭のある長物用の貨車と見分ける）。
- 積んだ絵（Stahl）: 横に寝かせたコイル 5 本（tools/blender/steel_loads.py。道路の鋼材のトラックと同じ）。
外接枠は draw_trains.py の STEEL_ROWS・辞書の大きさと ±2px。
"""
import gap
import steel_loads
import vehicles as V
from common import FACE_STEPS, box, mat, player_paint
from road_vehicle_parts import lin
from vehicle_parts import side_y
from wagon_parts import dark_gear, gear_materials, length_m, parse, place, running_gear

CELL = 512
ORIGIN_Y = 320
ROWS = ("empty", "Stahl")
VARIANTS = tuple(f"{r}_{d}" for r in ROWS for d in V.DIRECTIONS)

# 実物の大きさ（draw_trains.py の辞書と同じ値。HEIGHT_M は両端の板の上、FLOOR_M は側ばりの下面）
REAL_LENGTH_M = 13.2
WIDTH_M = 2.4
HEIGHT_M = 1.44
FLOOR_M = 0.82
BOGIE_WIDTH_M = 1.8
GEAR = (0.43, 0.72, 0.9, 0.9)   # 車輪の半径・車輪の横の位置・台車の半幅・軸距の半分（長物用の貨車と同じ）
SILL_TOP = 1.22                 # 側ばりの上
DECK = 1.10                     # 床の上（側ばりの上より低い）
COIL_R, COIL_HW, COIL_STEP = 0.80, 0.80, 2.28   # コイルの半径・半幅・中心の間


def build(variant):
    row, d = parse(variant)
    P = place("steel_wagon", d)
    L = length_m(REAL_LENGTH_M)
    hw = WIDTH_M / 2
    m = gear_materials("steelw")
    m.update(dark_gear("steelw"))
    m.update(steel_loads.materials("steelw"))
    m["girder"] = mat("steelw_girder", (0.2, 0.2, 0.2), rough=0.5)
    m["deck"] = mat("steelw_deck", lin((92, 90, 88), 1.1), rough=0.75, noise=(5.0, 0.12), bump=(30, 0.1))
    running_gear(P, m, L, FLOOR_M + 0.04, GEAR)
    for s in (-1, 1):
        box(f"girder{s}", -L + 0.03, -0.03, *side_y(s, hw - 0.03, -0.10, 0.0), FLOOR_M, SILL_TOP, m["girder"], bevel=0.015, parent=P)
        for i in range(7):   # 側ばりの縦の補強
            x = -0.9 - (L - 1.8) * i / 6
            box(f"stiff{s}{i}", x - 0.07, x + 0.07, *side_y(s, hw - 0.03, 0.0, 0.03), FLOOR_M + 0.04, SILL_TOP - 0.05, m["sill"], parent=P)
    box("deck", -L + 0.10, -0.10, -hw + 0.12, hw - 0.12, FLOOR_M + 0.04, DECK, m["deck"], parent=P)
    for tag, (a, b) in (("f", (-0.16, -0.02)), ("r", (-L + 0.02, -L + 0.16))):   # 両端の低い板（前後から見る向きの会社の色）
        box(f"endp{tag}", a, b, -hw + 0.08, hw - 0.08, FLOOR_M + 0.01, HEIGHT_M, m["girder"], bevel=0.015, parent=P)
    gap.trim_ends(P, L)
    player_paint(P, {m["girder"]: 0}, steps=dict(FACE_STEPS, top=FACE_STEPS["side"]))   # 上の面は幅が 1px に満たないので、側面と同じ段（finish_flat と同じ）
    xs = [-L / 2 + (i - 2) * COIL_STEP for i in range(5)]
    steel_loads.chocks(P, m, xs, DECK, COIL_R, COIL_HW + 0.02)
    if row == "Stahl":
        for i, x in enumerate(xs):
            steel_loads.coil(P, m, i, x, DECK + 0.06, COIL_R, COIL_HW, 1 / V.RAIL_HEIGHT_SCALE)
    return P
