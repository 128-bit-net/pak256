"""広軌の石炭の貨車（pak256_wide_coal_wagon。#1771）の Blender モデル。MIT License。

tools/blender/run.py が読む（docs/blender-art.md の「モデルの決まり」）。変種は "<行>_<向き>"（行 = empty・Kohle・Eisenerz・grain、向きは V.DIRECTIONS）。
標準軌の石炭車（浅い箱の 2 軸）を大きくした物に見えないように、形を変える:
- 深い鋼のホッパー車。側面は、上は全長、下は両端が斜めに切れ上がる台形。斜めの妻板の下に、台枠の端の台と隅の柱が見える。
- 走り装置は 3 軸。軸の間に、荷を下ろす漏斗の口が 2 つ下がる。
- 空の絵は、中の両端の斜面と真ん中の山形の仕切りが見える。積んだ絵は bulk_loads の山（標準軌・狭軌と同じ形と材質）。
会社の色1 は側板と妻板の外の面だけ（縁・補強・斜めの妻板・台枠は暗い決まった色。docs/player-color.md）。
外接枠は draw_wide.py の辞書の大きさと ±2px。
"""
import bulk_loads
import gap
import vehicles as V
from common import box, player_paint
from vehicle_parts import hull, side_y
from wagon_parts import coal_materials, ends, length_m, parse, place, under, wheelset

CELL = 512
ORIGIN_Y = 320
ROWS = ("empty", "Kohle", "Eisenerz", "grain")
VARIANTS = tuple(f"{r}_{d}" for r in ROWS for d in V.DIRECTIONS)

# 実物の大きさ（draw_wide.py の辞書と同じ値。HEIGHT_M は壁の上、FLOOR_M は台枠の下面）
REAL_LENGTH_M = 9.9
WIDTH_M = 2.78
HEIGHT_M = 3.2
FLOOR_M = 1.0
BOGIE_WIDTH_M = 2.3
WHEEL_R, WHEEL_Y = 0.48, 0.83
AXLE_X = 2.3              # 前後の軸の、車両の端からの位置（もう 1 軸は真ん中）
SILL_TOP = 1.25           # 台枠の上
KNEE = 2.2                # 側板の端が斜めに切れ始める高さ
SLOPE = 1.6               # 斜めの妻板の下の端の、車両の端からの位置
RIB_STEP = 1.6            # 側板の縦の補強の間
WALL = 0.07


def both_ends(L, pts):
    """前の端の (x, z) の並びと、前後対称の後ろの端の並び"""
    return (("f", pts), ("r", [(-L - x, z) for x, z in pts]))


def prism(name, xz, y0, y1, m, P):
    """(x, z) の凸の多角形を y0〜y1 に伸ばした立体"""
    return hull(name, [(x, y, z) for x, z in xz for y in (y0, y1)], m, P)


def three_axle(P, m, L):
    """3 軸の走り装置: 軸ごとに車輪・軸箱守・明るい軸箱・重ね板ばね（wagon_parts.two_axle と同じ作り）。軸の間は漏斗の口と暗い下回り"""
    hw = BOGIE_WIDTH_M / 2
    axles = (-AXLE_X, -L / 2, -L + AXLE_X)
    for k, x in enumerate(axles):
        wheelset(P, m, k, x, WHEEL_Y, WHEEL_R)
        for s in (-1, 1):
            box(f"wiron{k}{s}", x - 0.42, x + 0.42, *side_y(s, hw, -0.1, 0.0), WHEEL_R + 0.12, FLOOR_M, m["frame"], parent=P)
            box(f"axbox{k}{s}", x - 0.17, x + 0.17, *side_y(s, hw, -0.14, -0.012), WHEEL_R - 0.18, WHEEL_R + 0.16, m["axle"], bevel=0.03, parent=P)
            box(f"spring{k}{s}", x - 0.6, x + 0.6, *side_y(s, hw, -0.12, -0.02), WHEEL_R + 0.18, WHEEL_R + 0.32, m["bogie"], bevel=0.02, parent=P)
    under(P, m, -AXLE_X, -L + AXLE_X, hw - 0.3, 0.62, FLOOR_M)
    for k in (0, 1):   # 漏斗の口（下すぼまり）
        xc = (axles[k] + axles[k + 1]) / 2
        prism(f"chute{k}", [(xc - 0.85, FLOOR_M), (xc + 0.85, FLOOR_M), (xc - 0.4, 0.34), (xc + 0.4, 0.34)], -hw + 0.1, hw - 0.1, m["rib"], P)


def hopper(P, m, L, hw):
    e = hw - 0.03
    # 台枠（暗い鋼。全長・全幅。両端は斜めの妻板の下の台になる）
    box("frame", -L + 0.02, -0.02, -hw, hw, FLOOR_M, SILL_TOP, m["sill"], parent=P)
    # 側板: 上は全長、下は両端が斜めに切れ上がる
    out = [(-0.03, HEIGHT_M - 0.1), (-L + 0.03, HEIGHT_M - 0.1), (-L + 0.03, KNEE), (-0.03, KNEE), (-SLOPE, SILL_TOP), (-L + SLOPE, SILL_TOP)]
    inn = [(-0.05, HEIGHT_M - 0.11), (-L + 0.05, HEIGHT_M - 0.11), (-L + 0.05, KNEE + 0.02), (-0.05, KNEE + 0.02), (-SLOPE - 0.02, SILL_TOP + 0.01), (-L + SLOPE + 0.02, SILL_TOP + 0.01)]
    ribs = [-L / 2 + RIB_STEP * i for i in range(-2, 3)]
    for s in (-1, 1):
        prism(f"wall{s}", out, *side_y(s, e, -WALL / 2, 0.0), m["body"], P)
        prism(f"wallin{s}", inn, *side_y(s, e, -WALL, -WALL / 2), m["inside"], P)
        box(f"rim{s}", -L + 0.01, -0.01, *side_y(s, e, -WALL - 0.07, 0.03), HEIGHT_M - 0.15, HEIGHT_M, m["rib"], bevel=0.02, parent=P)
        for x in ribs:
            box(f"rib{s}{x:.2f}", x - 0.1, x + 0.1, *side_y(s, e, 0.0, 0.03), SILL_TOP, HEIGHT_M - 0.15, m["rib"], parent=P)
        for tag, (x0, x1) in (("f", (-0.24, -0.02)), ("r", (-L + 0.02, -L + 0.24))):   # 隅の柱（台枠から縁まで）
            box(f"post{tag}{s}", x0, x1, *side_y(s, e, -0.2, 0.028), SILL_TOP, HEIGHT_M - 0.15, m["rib"], parent=P)
    y = e - WALL
    for tag, q in both_ends(L, [(-0.03, KNEE), (-0.03, HEIGHT_M - 0.1), (-0.07, KNEE), (-0.07, HEIGHT_M - 0.1)]):
        prism(f"endw{tag}", q, -y, y, m["body"], P)
    for tag, q in both_ends(L, [(-0.07, KNEE), (-0.07, HEIGHT_M - 0.11), (-0.11, KNEE), (-0.11, HEIGHT_M - 0.11)]):
        prism(f"endin{tag}", q, -y, y, m["inside"], P)
    for tag, q in both_ends(L, [(-0.04, KNEE), (-SLOPE, SILL_TOP), (-SLOPE - 0.06, SILL_TOP + 0.04), (-0.1, KNEE + 0.04)]):   # 斜めの妻板
        prism(f"slope{tag}", q, -y, y, m["rib"], P)
    for tag, q in both_ends(L, [(-0.1, KNEE + 0.04), (-SLOPE - 0.06, SILL_TOP + 0.04), (-SLOPE - 0.12, SILL_TOP + 0.1), (-0.12, KNEE + 0.12)]):
        prism(f"slopein{tag}", q, -y, y, m["inside"], P)
    for tag, q in both_ends(L, [(-0.1, KNEE), (-0.1, SILL_TOP), (-SLOPE, SILL_TOP)]):   # 斜めの妻板の下の控え板（隅から向こうの地面が透けないように、側板より内でふさぐ）
        for s in (-1, 1):
            prism(f"gusset{tag}{s}", q, *side_y(s, e, -0.32, -0.22), m["frame"], P)
    for tag, (x0, x1) in (("f", (-0.18, -0.02)), ("r", (-L + 0.02, -L + 0.18))):
        box(f"endrim{tag}", x0, x1, -e, e, HEIGHT_M - 0.14, HEIGHT_M - 0.01, m["rib"], bevel=0.02, parent=P)
    # 中の床と、2 つの漏斗を分ける山形の仕切り
    box("inside", -L + SLOPE, -SLOPE, -y, y, SILL_TOP, SILL_TOP + 0.08, m["inside"], parent=P)
    c = -L / 2
    prism("ridge", [(c - 1.2, SILL_TOP + 0.08), (c + 1.2, SILL_TOP + 0.08), (c, KNEE)], -y, y, m["inside"], P)


def build(variant):
    row, d = parse(variant)
    P = place("wide_coal_wagon", d)
    L = length_m(REAL_LENGTH_M)
    hw = WIDTH_M / 2
    m = coal_materials("wcoalw")
    three_axle(P, m, L)
    ends(P, m, L, 0.5, FLOOR_M - 0.12, FLOOR_M + 0.02)
    hopper(P, m, L, hw)
    gap.trim_ends(P, L)
    player_paint(P, {m["body"]: 0})
    if row != "empty":   # 縮めた壁の内に収める（wagon_parts.build_coal と同じ）
        bulk_loads.heap(P, bulk_loads.bulk_mat("wcoalw", row), -0.14 - V.GAP_TRIM_M, -L + 0.14 + V.GAP_TRIM_M, hw - 0.14, HEIGHT_M)
    return P
