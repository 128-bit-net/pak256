"""広軌の長物用の貨車（pak256_wide_log_wagon。#1771）の Blender モデル。MIT License。

tools/blender/run.py が読む（docs/blender-art.md の「モデルの決まり」）。変種は "<行>_<向き>"（行 = empty・Holz・Bretter、向きは V.DIRECTIONS）。
標準軌の長物車（低い側板と四隅の柱）を大きくした物に見えないように、形を変える:
- 側板は無い。厚い側ばりの木の床に、横の受け木と両側の高い杭で作った U 形の枠を 6 組（前後 3 組ずつ）立てる。
- 2 軸台車 2 つ。台車の間は、側ばりを下から吊る鉄の棒（トラス棒）。
- 積み荷は前後 2 山: Holz は太い丸太の俵積み（径 0.6m）、Bretter は上の段を細くした板の山。材質と部品は標準軌・道路と同じ。
会社の色1 は側ばりと端のはりの外の面だけ（杭・受け木・床・積み荷は決まった色。docs/player-color.md）。
外接枠は draw_wide.py の辞書の大きさと ±2px。
"""
import gap
import vehicles as V
from common import FACE_STEPS, box, player_paint
from vehicle_parts import hull, side_y
from wagon_parts import MIX_DECK, bogies, ends, flat_materials, gear_materials, length_m, load_materials, logs, parse, place, planks, under

CELL = 512
ORIGIN_Y = 320
ROWS = ("empty", "Holz", "Bretter")
VARIANTS = tuple(f"{r}_{d}" for r in ROWS for d in V.DIRECTIONS)

# 実物の大きさ（draw_wide.py の辞書と同じ値。HEIGHT_M は杭の上、FLOOR_M は側ばりの下面）
REAL_LENGTH_M = 16.5
WIDTH_M = 2.78
HEIGHT_M = 3.1
FLOOR_M = 1.0
BOGIE_WIDTH_M = 2.3
GEAR = (0.48, 0.83, 1.15, 1.0)   # 車輪の半径・車輪の横の位置・台車の半幅・軸距の半分
SILL_TOP = 1.42
DECK = 1.37                      # 床の上
BUNK_TOP = 1.62                  # 受け木の上（積み荷の下）
STAKES = (0.45, 3.9, 7.1)       # 前の半分の枠の、車両の端からの位置
PILE = (0.55, 7.8)               # 前の山の、車両の端からの範囲


def truss(P, m, L, x0, x1, hw):
    """台車の間の側ばりを吊る棒（x0 > x1。太さ 0.15m = 約 1px）と、奥の暗い下回り"""
    k, lo, t = 1.5, 0.42, 0.15
    under(P, m, x0, x1, hw - 0.2, 0.62, FLOOR_M)
    for s in (-1, 1):
        ys = side_y(s, hw, -0.14, 0.0)
        for i, ((xa, za), (xb, zb)) in enumerate((((x0, FLOOR_M - t), (x0 - k, lo)), ((x0 - k, lo), (x1 + k, lo)), ((x1 + k, lo), (x1, FLOOR_M - t)))):
            hull(f"rod{s}{i}", [(x, y, z + dz) for x, z in ((xa, za), (xb, zb)) for dz in (0.0, t) for y in ys], m["sill"], P)
        for x in (x0 - k, x1 + k):
            box(f"queen{s}{x:.2f}", x - 0.12, x + 0.12, *ys, lo + 0.02, FLOOR_M, m["sill"], parent=P)


def build(variant):
    row, d = parse(variant)
    P = place("wide_log_wagon", d)
    L = length_m(REAL_LENGTH_M)
    hw = WIDTH_M / 2
    m = gear_materials("wlogw")
    m.update(flat_materials("wlogw", MIX_DECK))
    m.update(load_materials("wlogw"))
    r, wheel_y, bhw, half_wb = GEAR
    c0, c1 = bogies(P, m, L, half_wb, wheel_y, r, bhw, FLOOR_M)
    truss(P, m, L, c0 - half_wb - r - 0.1, c1 + half_wb + r + 0.1, bhw)
    ends(P, m, L, 0.5, FLOOR_M - 0.12, FLOOR_M + 0.02)
    e = hw - 0.03
    for s in (-1, 1):
        box(f"sidesill{s}", -L + 0.03, -0.03, *side_y(s, e, -0.13, 0.0), FLOOR_M, SILL_TOP, m["side"], parent=P)
    for tag, (a, b) in (("f", (-0.17, -0.02)), ("r", (-L + 0.02, -L + 0.17))):
        box(f"endsill{tag}", a, b, -e + 0.01, e - 0.01, FLOOR_M + 0.005, SILL_TOP - 0.005, m["side"], parent=P)
    box("deck", -L + 0.15, -0.15, -e + 0.12, e - 0.12, FLOOR_M + 0.03, DECK, m["deck"], parent=P)
    xs = [-x for x in STAKES] + [-L + x for x in STAKES]
    for i, x in enumerate(xs):   # U 形の枠: 受け木と両側の杭
        box(f"bunk{i}", x - 0.16, x + 0.16, -hw + 0.1, hw - 0.1, DECK - 0.02, BUNK_TOP, m["sill"], bevel=0.02, parent=P)
        for s in (-1, 1):
            box(f"stake{i}{s}", x - 0.13, x + 0.13, *side_y(s, hw, -0.2, 0.0), FLOOR_M + 0.02, HEIGHT_M, m["sill"], parent=P)
    gap.trim_ends(P, L)
    player_paint(P, {m["side"]: 0}, steps=dict(FACE_STEPS, top=FACE_STEPS["side"]))   # 上の面は幅 1px ほどなので側面と同じ段（finish_flat と同じ）
    for a, b in ((-PILE[0], -PILE[1]), (-L + PILE[1], -L + PILE[0])):
        if row == "Holz":
            logs(P, m, a, b, BUNK_TOP, (4, 3, 2), 0.59)
        elif row == "Bretter":
            planks(P, m, a, b, 1.14, BUNK_TOP - 0.06, BUNK_TOP + 0.85, bundles=2, layers=1)
            planks(P, m, a - 0.25, b + 0.25, 0.76, BUNK_TOP + 0.85, BUNK_TOP + 1.55, bundles=2, layers=1)
    return P
