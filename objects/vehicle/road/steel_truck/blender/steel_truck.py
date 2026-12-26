"""鋼材のトラック（pak256_steel_truck。#1185）の Blender モデル。MIT License。

tools/blender/run.py が読む（docs/blender-art.md の「モデルの決まり」）。変種は "<行>_<向き>"（行 = empty・Stahl、向きは V.DIRECTIONS）。
- 1930 年代の前の平らな運転台（石炭・長物用・混載用の 1 代目のトラックと同じ部品）と、低い平らな鋼の荷台。荷台の前に鋼の守りの枠、床にコイルを受ける木のくさび。
  支柱の無い鋼の床と枠で、空でも長物用（支柱と板の前板）・混載用と見分ける。大きさと拡大は長物用のトラックと同じ。
- 積んだ絵（Stahl）: 横に寝かせたコイル 3 本（tools/blender/steel_loads.py。鋼材の貨車と同じ）。
- 運転台は会社の色1（戸は 2 段下）、荷台・積み荷は決まった色。夜の灯りは前照灯と尾灯だけ。
外接枠は draw_vehicles.py の STEEL_ROWS と ±2px。
"""
import steel_loads
import vehicles as V
from common import box, mat, player_paint
from road_vehicle_parts import base_materials, detail_materials, lin, lit_lamps, paint, place, split_variant, tail_lamps, truck_1930
from vehicle_parts import side_y

CELL = 256
ORIGIN_Y = 192
ROWS = ("empty", "Stahl")
VARIANTS = tuple(f"{r}_{d}" for r in ROWS for d in V.DIRECTIONS)

L = 7.0                              # 実物の長さ（m）
DRAW_L = 8 * V.M_PER_UNIT            # 描く長さ（length 8 × 1.65m）
SCALE = (DRAW_L / L, 1.40, 1.87)
W = 2.5
HW = W / 2
CAB_X = -2.1 * 1.3 / SCALE[0]        # 運転台の後ろの端（描く長さ 2.73m）
Z_FLOOR, Z_CAB, Z_DECK = 0.6, 2.7, 1.0
FRAME_HW = 2.1 / 2
AXLES = (-0.78, -5.75)
COIL_R, COIL_HW = 0.62, 0.86         # コイルの半径・半幅


def materials():
    m = base_materials("steelt")
    m.update(detail_materials("steelt", (110, 112, 116)))
    m["body"] = paint("steelt_body", (110, 112, 116))
    m["door"] = paint("steelt_door", (110, 112, 116))   # 運転台の戸（会社の色の段を車体より 2 段下にするため、材質を分ける）
    m["plate"] = mat("steelt_plate", lin((108, 106, 102), 1.1), rough=0.7, noise=(5.0, 0.12), bump=(30, 0.1))
    m["edge"] = mat("steelt_edge", lin((62, 64, 68)), rough=0.6, noise=(4.0, 0.05))
    m["guard"] = mat("steelt_guard", lin((166, 168, 170)), rough=0.55)
    m.update(steel_loads.materials("steelt"))
    return m


def bed(P, m, x0, x1):
    """低い平らな鋼の荷台（x0 > x1）: 床・両側の縁と荷締めの受け・後ろの縁・前の守りの枠"""
    box("bed", x1 + 0.04, x0 - 0.02, -HW + 0.10, HW - 0.10, Z_FLOOR + 0.02, Z_DECK, m["plate"], parent=P)
    for s in (-1, 1):
        box(f"edge{s}", x1, x0, *side_y(s, HW - 0.01, -0.12, 0.0), Z_FLOOR, Z_DECK + 0.04, m["edge"], bevel=0.012, parent=P)
        for i in range(6):
            x = x0 - 0.45 - i * (x0 - x1 - 0.9) / 5
            box(f"cleat{s}{i}", x - 0.07, x + 0.07, *side_y(s, HW - 0.01, -0.02, 0.01), Z_DECK - 0.16, Z_DECK - 0.02, m["guard"], parent=P)
    box("edgeb", x1 + 0.01, x1 + 0.09, -HW + 0.12, HW - 0.12, Z_FLOOR + 0.01, Z_DECK + 0.03, m["edge"], parent=P)
    for y in (-1.0, -0.34, 0.34, 1.0):
        box(f"guardpost{y}", x0 - 0.10, x0 + 0.02, y - 0.08, y + 0.08, Z_DECK - 0.05, 2.32, m["guard"], parent=P)
    for z in (1.24, 1.72, 2.20):
        box(f"guardbar{z}", x0 - 0.085, x0 + 0.005, -1.07, 1.07, z, z + 0.13, m["guard"], parent=P)


def build(variant):
    row, d = split_variant(variant)
    P = place("steel_truck", d, SCALE)
    m = lit_lamps(materials())
    truck_1930(P, m, m["body"], L, HW, CAB_X, FRAME_HW, AXLES, Z_FLOOR, Z_CAB, under_inset=0.025)   # 下回りの側面は荷台の縁の外面（HW − 0.01）より 1.5cm 内（#799）
    tail_lamps(P, m, -L, FRAME_HW - 0.2)
    x0, x1 = CAB_X - 0.06, -L
    bed(P, m, x0, x1)
    first, last = x0 - 0.12 - COIL_R * 1.08, x1 + 0.10 + COIL_R * 1.08
    xs = (first, (first + last) / 2, last)
    steel_loads.chocks(P, m, xs, Z_DECK, COIL_R, COIL_HW + 0.03)
    if row == "Stahl":
        for i, x in enumerate(xs):
            steel_loads.coil(P, m, i, x, Z_DECK + 0.03, COIL_R, COIL_HW, SCALE[0] / SCALE[2])
    player_paint(P, {m["body"]: 0, m["door"]: -2, m["doorline"]: -1})   # 運転台を会社の色1 に（荷台・積み荷は元の色）
    return P
