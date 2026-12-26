"""ボンネット型の鋼材のトラック（pak256_steel_truck_1930）の Blender モデル（#1290）。MIT License。

tools/blender/run.py が読む（docs/blender-art.md の「モデルの決まり」）。変種は "<行>_<向き>"（行 = empty・Stahl、向きは V.DIRECTIONS）。
- 1930 年に買える戦前の形: 鼻のある運転台（tools/blender/bonnet_parts.py の bonnet_cab。暗い口に横の桟の格子と、踏み板まで流れる泥よけ）と、
  低い平らな鋼の荷台。
  この車の見分け: 荷台の前の鋼の守りの枠と、床のコイルを受ける木のくさび（空でも見える。1 代目の steel_truck と同じ）。
- 積んだ絵（Stahl）: 横に寝かせたコイル 3 本（tools/blender/steel_loads.py。鋼材の貨車・steel_truck と同じ）。
- 大きさ: 実物 7m × 2.5m を、親の拡大 (13.2 / 7, 1.40, 1.87) で描く（length 8。steel_truck と同じ）。運転台は鼻の先から 4.93m（描く長さ）、荷台はその後ろ全部。
- 運転台と鼻は会社の色1（戸は 2 段下。泥よけ・荷台・積み荷は元の色）。夜の灯りは前照灯と尾灯だけ。
"""
import steel_loads
import vehicles as V
from bonnet_parts import bonnet_cab, bonnet_chassis, truck_materials
from common import box, mat
from road_vehicle_parts import lin, place, split_variant
from vehicle_parts import side_y

CELL = 256
ORIGIN_Y = 192
ROWS = ("empty", "Stahl")
VARIANTS = tuple(f"{r}_{d}" for r in ROWS for d in V.DIRECTIONS)

L = 7.0                              # 実物の長さ（m）
SCALE = (8 * V.M_PER_UNIT / L, 1.40, 1.87)
HW = 1.25
Z_CAB, Z_FLOOR, Z_DECK = 2.55, 0.73, 1.05
AXLES = (-0.98, -5.55)
WHEEL_R = 0.45
COIL_R, COIL_HW = 0.62, 0.86         # コイルの半径・半幅（steel_truck と同じ）


def materials():
    m = truck_materials("steel1930")
    m.update(steel_loads.materials("steel1930_load"))
    m["plate"] = mat("steel1930_plate", lin((108, 106, 102), 1.1), rough=0.7, noise=(5.0, 0.12), bump=(30, 0.1))
    m["edge"] = mat("steel1930_edge", lin((62, 64, 68)), rough=0.6, noise=(4.0, 0.05))
    m["guard"] = mat("steel1930_guard", lin((166, 168, 170)), rough=0.55)
    return m


def flat_bed(P, m, x0, x1):
    """低い平らな鋼の荷台（x0 > x1）: 床・両側の縁と荷締めの受け・後ろの縁・前の守りの枠"""
    box("bed", x1 + 0.04, x0 - 0.02, -HW + 0.10, HW - 0.10, Z_FLOOR + 0.02, Z_DECK, m["plate"], parent=P)
    for s in (-1, 1):
        box(f"edge{s}", x1, x0, *side_y(s, HW - 0.01, -0.12, 0.0), Z_FLOOR, Z_DECK + 0.04, m["edge"], bevel=0.012, parent=P)
        for i in range(4):
            x = x0 - 0.45 - i * (x0 - x1 - 0.9) / 3
            box(f"cleat{s}{i}", x - 0.07, x + 0.07, *side_y(s, HW - 0.01, -0.02, 0.01), Z_DECK - 0.16, Z_DECK - 0.02, m["guard"], parent=P)
    box("edgeb", x1 + 0.01, x1 + 0.09, -HW + 0.12, HW - 0.12, Z_FLOOR + 0.01, Z_DECK + 0.03, m["edge"], parent=P)
    for y in (-1.0, -0.34, 0.34, 1.0):
        box(f"guardpost{y}", x0 - 0.10, x0 - 0.01, y - 0.08, y + 0.08, Z_DECK - 0.05, 2.12, m["guard"], parent=P)
    for z in (1.42, 1.98):
        box(f"guardbar{z}", x0 - 0.085, x0 - 0.02, -1.07, 1.07, z, z + 0.13, m["guard"], parent=P)


def build(variant):
    row, d = split_variant(variant)
    P = place("steel_truck_1930", d, SCALE)
    m = materials()
    x0, x1 = bonnet_cab(P, m, HW, AXLES[0], WHEEL_R, top=Z_CAB, grille="bars", fender_style="sweep") - 0.03, -L
    bonnet_chassis(P, m, L, HW, x0, AXLES, WHEEL_R, Z_FLOOR)
    flat_bed(P, m, x0, x1)
    first, last = x0 - 0.12 - COIL_R * 1.08, x1 + 0.10 + COIL_R * 1.08
    xs = (first, (first + last) / 2, last)
    steel_loads.chocks(P, m, xs, Z_DECK, COIL_R, COIL_HW + 0.03)
    if row == "Stahl":
        for i, x in enumerate(xs):
            steel_loads.coil(P, m, i, x, Z_DECK + 0.03, COIL_R, COIL_HW, SCALE[0] / SCALE[2])
    return P
