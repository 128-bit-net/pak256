"""鋼材のトラックの 3 代目（pak256_road_steel_truck_1995。1995 年）の Blender モデル（#1775）。MIT License。

低い平らな鋼の荷台と、運転台を守る枠。積んだ絵（Stahl）は、横に寝かせたコイル 3 本（tools/blender/steel_loads.py。前の世代と同じ荷）を、
床に付けた黄色の受け台と木のくさびに載せる（真ん中は明るい亜鉛めっき）。

tools/blender/run.py が読む（docs/blender-art.md の「モデルの決まり」）。変種は "<行>_<向き>"（行 = empty・Stahl、向きは V.DIRECTIONS）。
運転台と車台は tools/blender/truck_1995_parts.py（共通）で、このファイルは荷台と積み荷だけ。
"""
import steel_loads
import vehicles as V
from common import box, mat
from road_vehicle_parts import lin, place, split_variant
from truck_1995_parts import BED_X, HW, L, SCALE, cab, chassis, materials
from vehicle_parts import hull, side_y

CELL = 256
ORIGIN_Y = 192
ROWS = ("empty", "Stahl")
VARIANTS = tuple(f"{r}_{d}" for r in ROWS for d in V.DIRECTIONS)

DECK = 1.12                      # 床の上の面
GUARD_TOP = 2.56
COIL_R, COIL_HW = 0.76, 0.90     # コイルの半径・半幅
CRADLE = 0.10                    # 受け台の高さ


def bed_materials(m):
    m["plate"] = mat("tr95_plate", lin((126, 126, 122), 1.1), rough=0.7, noise=(5.0, 0.10), bump=(30, 0.1))
    m["edge"] = mat("tr95_edge", lin((74, 78, 84)), rough=0.6, noise=(4.0, 0.05))
    m["guardp"] = mat("tr95_guardp", lin((176, 180, 184)), rough=0.5, metal=0.2)
    m["yellow"] = mat("tr95_yellow", lin((232, 172, 38), 1.1), rough=0.5)
    m.update(steel_loads.materials("tr95"))
    # 巻いた面は共有の材質より粗くする（真後ろ寄りの向きで、点の照り返しが球に見えるため）
    m["coil"] = mat("tr95_coil_soft", (0.300, 0.325, 0.360), rough=0.52, metal=0.35, noise=(3.0, 0.05))
    m["zinc"] = mat("tr95_zinc", (0.50, 0.53, 0.57), rough=0.52, metal=0.35, noise=(3.0, 0.05))
    m["zinc_end"] = mat("tr95_zinc_end", (0.68, 0.70, 0.73), rough=0.42, metal=0.3)


def deck(P, m, x0, x1):
    """低い平らな鋼の荷台: 床・縁と荷締めの受け・後ろの縁・運転台を守る枠"""
    box("deck", x1 + 0.04, x0 - 0.02, -HW + 0.1, HW - 0.1, 0.94, DECK, m["plate"], parent=P)
    for s in (-1, 1):
        box(f"edge{s}", x1 + 0.02, x0, *side_y(s, HW - 0.01, -0.13, 0.0), 0.92, DECK + 0.04, m["edge"], bevel=0.012, parent=P)
        for i in range(7):
            x = x0 - 0.5 - i * (x0 - x1 - 1.0) / 6
            box(f"cleat{s}{i}", x - 0.07, x + 0.07, *side_y(s, HW - 0.01, -0.02, 0.01), 0.97, DECK - 0.01, m["guardp"], parent=P)
    box("edgeb", x1 + 0.02, x1 + 0.12, -HW + 0.13, HW - 0.13, 0.93, DECK + 0.03, m["edge"], parent=P)
    box("guard", x0 - 0.05, x0 + 0.01, -HW + 0.14, HW - 0.14, DECK - 0.04, GUARD_TOP - 0.06, m["edge"], parent=P)
    for y in (-1.06, -0.36, 0.36, 1.06):
        box(f"gpost{y}", x0 - 0.12, x0 + 0.04, y - 0.07, y + 0.07, DECK - 0.05, GUARD_TOP, m["guardp"], parent=P)
    for z in (1.42, 1.94, GUARD_TOP - 0.12):
        box(f"gbar{z:.2f}", x0 - 0.105, x0 + 0.03, -1.12, 1.12, z, z + 0.12, m["guardp"], parent=P)


def coils(P, m, x0, x1, loaded):
    """黄色の受け台（縦の梁 2 本と、くさびを止める横の梁）・木のくさび・コイル 3 本（真ん中は明るい亜鉛めっき）"""
    first, last = x0 - 0.22 - COIL_R * 1.08, x1 + 0.2 + COIL_R * 1.08
    xs = (first, (first + last) / 2, last)
    z = DECK + CRADLE
    for s in (-1, 1):
        box(f"crad{s}", last - COIL_R * 1.1, first + COIL_R * 1.1, *side_y(s, 0.62, 0.0, 0.2), DECK - 0.02, z, m["yellow"], parent=P)
    for i, x in enumerate(xs):
        for s in (-1, 1):
            xe = x + s * COIL_R * 1.1
            box(f"cross{i}{s}", xe - 0.06, xe + 0.06, -1.03, 1.03, DECK - 0.01, z + 0.16, m["yellow"], parent=P)
    steel_loads.chocks(P, m, xs, z - 0.01, COIL_R * 0.98, COIL_HW + 0.03)
    if loaded:
        bright = dict(m, coil=m["zinc"], coil_end=m["zinc_end"])
        for i, x in enumerate(xs):
            steel_loads.coil(P, bright if i == 1 else m, i, x, z + 0.02, COIL_R, COIL_HW, SCALE[0] / SCALE[2])


def build(variant):
    row, d = split_variant(variant)
    P = place("road_steel_truck_1995", d, SCALE)
    m = materials(bed_materials)
    cab(P, m)
    chassis(P, m)
    deck(P, m, BED_X, -L)
    coils(P, m, BED_X, -L, row == "Stahl")
    return P
