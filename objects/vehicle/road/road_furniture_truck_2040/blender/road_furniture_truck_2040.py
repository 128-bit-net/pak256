"""混載用のトラックの 2040 年の形（pak256_road_furniture_truck_2040。運転台の無い電動の無人トラック）の Blender モデル（#1775）。MIT License。

淡い灰白の屋根付きの箱に、会社の色の帯が屋根の縁を一回りする。空の絵は横と後ろの戸を閉じた箱、積んだ絵は横と後ろの戸を開けて積み荷を見せる。
積んだ絵は Moebel が家具（furniture_truck_3.py と同じ物を、高さだけ縮める）、canned_food が木箱の格子（tools/blender/food_boxes.py）。

tools/blender/run.py が読む（docs/blender-art.md の「モデルの決まり」）。変種は "<行>_<向き>"（行 = empty・Moebel・canned_food、向きは V.DIRECTIONS）。
端の箱と車台は tools/blender/truck_2040_parts.py（2 台で共通）で、このファイルは荷台と積み荷だけ。
"""
import os
import sys

import food_boxes
import vehicles as V
from body_parts import end_box, side_box
from common import box
from road_vehicle_parts import place, split_variant
from truck_1995_parts import FLOOR, HW, SCALE
from truck_2040_parts import BED, chassis, materials, puck, squash
from vehicle_parts import side_y

sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "furniture_truck_3", "blender"))
import furniture_truck_3 as F3  # noqa: E402

CELL = 256
ORIGIN_Y = 192
ROWS = ("empty", "Moebel", "canned_food")
VARIANTS = tuple(f"{r}_{d}" for r in ROWS for d in V.DIRECTIONS)
CEIL = 2.8          # 屋根の上の端
EAVE = CEIL - 0.3   # 会社の色の帯の下の端（戸の口の上の端）
E = HW - 0.02       # 箱の半幅
SQUASH = 0.86       # 家具の高さの倍率（頂は 2.47）
FOOD_TOP = 2.44     # 木箱の上の端
BAYS = 3            # 横の戸の枚数


def roof(P, m):
    """床と屋根と、屋根の縁を一回りする会社の色の帯"""
    x0, x1 = BED
    box("floor", x1, x0, -E, E, FLOOR - 0.06, FLOOR + 0.1, m["shell_dk"], parent=P)
    box("roof", x1, x0, -E, E, EAVE + 0.02, CEIL, m["shell"], bevel=0.04, parent=P)
    for s in (-1, 1):
        side_box(P, f"hem{s}", s, E, x0 + 0.012, x1 - 0.012, EAVE, CEIL - 0.05, m["pc_rim"], 0.012, depth=0.1)
    for n, x, d in (("f", x0, 1), ("b", x1, -1)):
        end_box(P, f"hem{n}", x, d, -E + 0.02, E - 0.02, EAVE + 0.004, CEIL - 0.054, m["pc_rim"], 0.01, depth=0.1)
        xc = x - d * 0.3
        box(f"roofband{n}", xc - 0.25, xc + 0.25, -E + 0.05, E - 0.05, CEIL - 0.03, CEIL + 0.012, m["pc_rim"], parent=P)
    for k in range(1, BAYS):   # 屋根の板の継ぎ目
        x = x0 - (x0 - x1) * k / BAYS
        box(f"roofrib{k}", x - 0.045, x + 0.045, -E + 0.05, E - 0.05, CEIL - 0.03, CEIL + 0.01, m["shell_dk"], parent=P)
    puck(P, m, "roof", x0 - 0.3, CEIL)


def closed(P, m):
    """戸を閉じた箱: 横に BAYS 枚の戸、後ろに両開きの戸"""
    x0, x1 = BED
    e = E - 0.03
    box("body", x1 + 0.02, x0 - 0.02, -e, e, FLOOR + 0.06, EAVE + 0.06, m["shell"], parent=P)
    w = (x0 - x1) / BAYS
    for s in (-1, 1):
        for k in range(BAYS + 1):   # 戸の境の柱
            x = min(max(x0 - w * k, x1 + 0.06), x0 - 0.06)
            side_box(P, f"post{s}{k}", s, e, x - 0.05, x + 0.05, FLOOR + 0.09, EAVE + 0.03, m["shell_dk"], 0.02)
        side_box(P, f"sill{s}", s, e, x0 - 0.02, x1 + 0.02, FLOOR + 0.08, FLOOR + 0.24, m["shell_dk"], 0.014)   # 戸の下の縁
    end_box(P, "seam", x1 + 0.02, -1, -0.035, 0.035, FLOOR + 0.1, EAVE + 0.03, m["shell_dk"], 0.01)   # 暗い線にすると、nw で手前のセンサーとつながって 1 本の棒に見える
    for s in (-1, 1):
        end_box(P, f"jamb{s}", x1 + 0.02, -1, *sorted((s * (e - 0.1), s * (e - 0.004))), FLOOR + 0.1, EAVE + 0.03, m["shell_dk"], 0.01)


def opened(P, m):
    """戸を開けた箱: 前の壁と、横の柱・後ろの角の柱だけが残る"""
    x0, x1 = BED
    box("deck", x1 + 0.03, x0 - 0.1, -E + 0.04, E - 0.04, FLOOR + 0.1, F3.DECK, m["deck"], parent=P)
    box("endwall", x0 - 0.2, x0 - 0.01, -E + 0.01, E - 0.01, FLOOR + 0.09, EAVE + 0.06, m["shell"], parent=P)
    for s in (-1, 1):
        for k in range(1, BAYS):
            x = x0 - (x0 - x1) * k / BAYS
            box(f"post{s}{k}", x - 0.06, x + 0.06, *side_y(s, E - 0.01, -0.1, 0.0), FLOOR + 0.09, EAVE + 0.05, m["shell_dk"], parent=P)
        box(f"postb{s}", x1 + 0.01, x1 + 0.17, *side_y(s, E - 0.01, -0.13, 0.0), FLOOR + 0.09, EAVE + 0.05, m["shell"], parent=P)


def build(variant):
    row, d = split_variant(variant)
    P = place("road_furniture_truck_2040", d, SCALE)
    m = materials(F3.bed_materials)
    chassis(P, m)
    roof(P, m)
    if row == "empty":
        closed(P, m)
        return P
    opened(P, m)
    for o in P.children:   # 屋根と柱の影で積み荷が沈まないように（furniture_truck_3 と同じ）
        if o.name.startswith(("roof", "hem", "post")):
            o.visible_shadow = False
    a, b = BED[0] - 0.28, BED[1] + 0.22
    if row == "Moebel":
        before = set(P.children)
        F3.furniture(P, m, a, b)
        squash([o for o in P.children if o not in before], F3.DECK, SQUASH)
    else:
        food_boxes.stack(P, "tr40", a, b, 1.04, F3.DECK, FOOD_TOP, SCALE)
    return P
