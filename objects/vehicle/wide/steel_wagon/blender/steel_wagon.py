"""広軌の鋼材の貨車（pak256_wide_steel_wagon。#1771）の Blender モデル。MIT License。

tools/blender/run.py が読む（docs/blender-art.md の「モデルの決まり」）。変種は "<行>_<向き>"（行 = empty・Stahl、向きは V.DIRECTIONS）。
標準軌の鋼材の貨車（まっすぐな低い側ばりに、コイル 5 本）を大きくした物に見えないように、形を変える:
- 側ばりは、台車の間で下へ深くなる魚腹形の桁。両端に高めの妻板、両側に短い杭 3 本ずつ。
- 積んだ絵（Stahl）: 太いコイル 4 本（tools/blender/steel_loads.py。道路・標準軌と同じ部品で、径 2.1m）。空の絵は大きな木のくさび 4 組。
会社の色1 は桁と妻板の外の面だけ（補強・杭・床・くさび・コイルは決まった色。docs/player-color.md）。
外接枠は draw_wide.py の辞書の大きさと ±2px。
"""
import gap
import steel_loads
import vehicles as V
from common import FACE_STEPS, box, mat, player_paint
from road_vehicle_parts import lin
from vehicle_parts import hull, side_y
from wagon_parts import bogies, dark_gear, ends, gear_materials, length_m, parse, place, under

CELL = 512
ORIGIN_Y = 320
ROWS = ("empty", "Stahl")
VARIANTS = tuple(f"{r}_{d}" for r in ROWS for d in V.DIRECTIONS)

# 実物の大きさ（draw_wide.py の辞書と同じ値。HEIGHT_M は妻板の上、FLOOR_M は桁の端の下面）
REAL_LENGTH_M = 16.5
WIDTH_M = 2.78
HEIGHT_M = 2.0
FLOOR_M = 1.0
BOGIE_WIDTH_M = 2.3
GEAR = (0.48, 0.83, 1.15, 1.0)   # 車輪の半径・車輪の横の位置・台車の半幅・軸距の半分
SILL_TOP = 1.5                   # 桁の上
DECK = 1.36                      # 床の上
BELLY = (5.35, 6.5, 0.45)        # 魚腹の始まり・平らになる所（車両の端から）と、下の高さ
COIL_R, COIL_HW, COIL_STEP = 1.05, 1.02, 3.5


def build(variant):
    row, d = parse(variant)
    P = place("wide_steel_wagon", d)
    L = length_m(REAL_LENGTH_M)
    hw = WIDTH_M / 2
    m = gear_materials("wsteelw")
    m.update(dark_gear("wsteelw"))
    m.update(steel_loads.materials("wsteelw"))
    m["girder"] = mat("wsteelw_girder", (0.2, 0.2, 0.2), rough=0.5)
    m["deck"] = mat("wsteelw_deck", lin((92, 90, 88), 1.1), rough=0.75, noise=(5.0, 0.12), bump=(30, 0.1))
    r, wheel_y, bhw, half_wb = GEAR
    bogies(P, m, L, half_wb, wheel_y, r, bhw, FLOOR_M)
    ends(P, m, L, 0.5, FLOOR_M - 0.12, FLOOR_M + 0.02)
    b0, b1, low = BELLY
    under(P, m, -b0, -L + b0, bhw - 0.2, 0.62, FLOOR_M)
    e = hw - 0.03
    c = -L / 2
    for s in (-1, 1):
        ys = side_y(s, e, -0.12, 0.0)
        box(f"girder{s}", -L + 0.03, -0.03, *ys, FLOOR_M, SILL_TOP, m["girder"], parent=P)
        hull(f"belly{s}", [(x, y, z) for x, z in ((-b0, FLOOR_M), (-L + b0, FLOOR_M), (-b1, low), (-L + b1, low)) for y in ys], m["girder"], P)
        for i, x in enumerate((-b0, c, -L + b0)):   # 桁の縦の補強
            box(f"stiff{s}{i}", x - 0.1, x + 0.1, *side_y(s, e, 0.0, 0.03), low + 0.03 if x == c else FLOOR_M, SILL_TOP - 0.01, m["sill"], parent=P)
        for i, x in enumerate((c - COIL_STEP, c, c + COIL_STEP)):   # コイルの間の短い杭
            box(f"post{s}{i}", x - 0.13, x + 0.13, *side_y(s, e, -0.2, -0.01), SILL_TOP - 0.02, HEIGHT_M, m["sill"], parent=P)
    box("deck", -L + 0.10, -0.10, -e + 0.11, e - 0.11, FLOOR_M + 0.04, DECK, m["deck"], parent=P)
    for tag, (a, b) in (("f", (-0.18, -0.02)), ("r", (-L + 0.02, -L + 0.18))):   # 妻板
        box(f"endp{tag}", a, b, -e + 0.01, e - 0.01, FLOOR_M + 0.01, HEIGHT_M, m["girder"], bevel=0.015, parent=P)
    for tag, (a, b) in (("f", (-0.25, -0.17)), ("r", (-L + 0.17, -L + 0.25))):   # 妻板の内の面は暗い鋼（会社の色は外の面だけ）
        box(f"endin{tag}", a, b, -e + 0.13, e - 0.13, DECK - 0.02, HEIGHT_M - 0.02, m["sill"], parent=P)
    gap.trim_ends(P, L)
    player_paint(P, {m["girder"]: 0}, steps=dict(FACE_STEPS, top=FACE_STEPS["side"]))   # 上の面は幅 1px ほどなので側面と同じ段
    xs = [c + (i - 1.5) * COIL_STEP for i in range(4)]
    steel_loads.chocks(P, m, xs, DECK, COIL_R, COIL_HW + 0.06)
    if row == "Stahl":
        for i, x in enumerate(xs):
            steel_loads.coil(P, m, i, x, DECK + 0.06, COIL_R, COIL_HW, 1 / V.RAIL_HEIGHT_SCALE)
    return P
