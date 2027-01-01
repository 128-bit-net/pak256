"""広軌の大型ホッパ貨車（pak256_wide_hopper_wagon。#1771。1980 年）の Blender モデル。MIT License。

tools/blender/run.py が読む（docs/blender-art.md の「モデルの決まり」）。変種は "<行>_<向き>"（行 = empty・Kohle・Eisenerz・grain、向きは V.DIRECTIONS）。
同じ広軌の石炭の貨車（coal_wagon。3 軸・暗い縁）と形で見分ける:
- 長い箱のボギー車（2 軸台車 2 つ）。側板の両端は、台車の上で長く斜めに切れ上がり、その下に端の台と隅の柱が見える。
- 台車の間に、下すぼまりの明るい排出口が 3 つ並ぶ。
- 上の縁・斜めの縁・縦の補強は明るい鋼（coal_wagon は暗い鋼）。
- 空の絵は、中の両端の斜面と、3 つの漏斗を分ける山形の仕切り 2 つが見える。積んだ絵は bulk_loads の山。
会社の色1 は側板と妻板の外の面だけ（coal_wagon と同じ決まり）。
"""
import bulk_loads
import gap
import vehicles as V
from common import box, mat, player_paint
from vehicle_parts import hull, side_y
from wagon_parts import bogies, coal_materials, ends, length_m, parse, place, under

CELL = 512
ORIGIN_Y = 320
ROWS = ("empty", "Kohle", "Eisenerz", "grain")
VARIANTS = tuple(f"{r}_{d}" for r in ROWS for d in V.DIRECTIONS)

# 実物の大きさ（draw_wide.py の辞書と同じ値。HEIGHT_M は壁の上、FLOOR_M は台枠の下面）
REAL_LENGTH_M = 16.5
WIDTH_M = 2.78
HEIGHT_M = 3.8
FLOOR_M = 1.0
BOGIE_WIDTH_M = 2.3
WHEEL_R, WHEEL_Y, HALF_WB = 0.48, 0.83, 0.9
SILL_TOP = 1.28           # 台枠の上
KNEE = 2.55               # 側板の端が斜めに切れ始める高さ
SLOPE = 3.3               # 斜めの妻板の下の端の、車両の端からの位置（台車の真上まで）
CHUTE = (2.0, 0.8, 0.3)   # 排出口の上の長さ・下の長さ・下の端の高さ
CHUTE_TOP = 1.85          # 側面に見せる排出口の上の端（側板の下の縁に食い込む V の並び。台枠より下だけでは 3px しか見えなかった）
CHUTE_STEP = 2.15         # 排出口の間（約 15px）
RIB_STEP = 2.15           # 縦の補強の間（排出口とそろえる）
WALL = 0.07


def prism(name, xz, y0, y1, m, P):
    """(x, z) の凸の多角形を y0〜y1 に伸ばした立体"""
    return hull(name, [(x, y, z) for x, z in xz for y in (y0, y1)], m, P)


def both_ends(L, pts):
    """前の端の (x, z) の並びと、前後対称の後ろの端の並び"""
    return (("f", pts), ("r", [(-L - x, z) for x, z in pts]))


def chutes(P, m, L, hw):
    """台車の間の排出口 3 つ: 明るい鋼の下すぼまりの漏斗と、下の端の暗い戸"""
    top, low, z0 = CHUTE
    for k in (-1, 0, 1):
        xc = -L / 2 + k * CHUTE_STEP
        prism(f"chute{k}", [(xc - 0.75, FLOOR_M + 0.02), (xc + 0.75, FLOOR_M + 0.02), (xc - low / 2, z0 + 0.14), (xc + low / 2, z0 + 0.14)], -hw, hw, m["chute"], P)
        mid = low + (top - low) * (FLOOR_M - z0) / (CHUTE_TOP - z0)   # 台枠の下面での長さ（上と下で傾きをそろえる）
        for s in (-1, 1):
            prism(f"vee{k}{s}", [(xc - top / 2, CHUTE_TOP), (xc + top / 2, CHUTE_TOP), (xc - mid / 2, FLOOR_M), (xc + mid / 2, FLOOR_M)], *side_y(s, WIDTH_M / 2, -0.05, 0.006), m["chute"], P)
        box(f"gate{k}", xc - low / 2 - 0.1, xc + low / 2 + 0.1, -hw + 0.03, hw - 0.03, z0, z0 + 0.16, m["dark"], parent=P)


def hopper(P, m, L, hw):
    e = hw - 0.03
    y = e - WALL
    box("frame", -L + 0.02, -0.02, -hw, hw, FLOOR_M, SILL_TOP, m["sill"], parent=P)
    out = [(-0.03, HEIGHT_M - 0.1), (-L + 0.03, HEIGHT_M - 0.1), (-L + 0.03, KNEE), (-0.03, KNEE), (-SLOPE, SILL_TOP), (-L + SLOPE, SILL_TOP)]
    inn = [(-0.05, HEIGHT_M - 0.11), (-L + 0.05, HEIGHT_M - 0.11), (-L + 0.05, KNEE + 0.02), (-0.05, KNEE + 0.02), (-SLOPE - 0.02, SILL_TOP + 0.01), (-L + SLOPE + 0.02, SILL_TOP + 0.01)]
    for s in (-1, 1):
        prism(f"wall{s}", out, *side_y(s, e, -WALL / 2, 0.0), m["body"], P)
        prism(f"wallin{s}", inn, *side_y(s, e, -WALL, -WALL / 2), m["inside"], P)
        box(f"rim{s}", -L + 0.01, -0.01, *side_y(s, e, -WALL - 0.09, 0.03), HEIGHT_M - 0.2, HEIGHT_M, m["light"], bevel=0.02, parent=P)
        for i in range(-3, 4):   # 縦の補強。斜めの縁より下へは出さない
            x = -L / 2 + RIB_STEP * i
            d = min(-x, L + x)
            zb = SILL_TOP if d > SLOPE else KNEE - (KNEE - SILL_TOP) * d / SLOPE
            box(f"rib{s}{i}", x - 0.1, x + 0.1, *side_y(s, e, 0.0, 0.03), zb, HEIGHT_M - 0.2, m["rib"], parent=P)
        for tag, q in both_ends(L, [(-0.03, KNEE), (-0.03, KNEE + 0.2), (-SLOPE, SILL_TOP), (-SLOPE - 0.3, SILL_TOP + 0.06)]):   # 斜めの縁
            prism(f"edge{tag}{s}", q, *side_y(s, e, -0.05, 0.022), m["light"], P)
        for tag, (x0, x1) in (("f", (-0.24, -0.02)), ("r", (-L + 0.02, -L + 0.24))):   # 隅の柱
            box(f"post{tag}{s}", x0, x1, *side_y(s, e, -0.2, 0.026), SILL_TOP, HEIGHT_M - 0.2, m["rib"], parent=P)
        for tag, q in both_ends(L, [(-0.3, KNEE - 0.1), (-0.3, SILL_TOP), (-SLOPE, SILL_TOP)]):   # 斜めの下をふさぐ奥の暗い板（地面を透かさない）
            prism(f"gusset{tag}{s}", q, *side_y(s, e, -0.5, -0.4), m["frame"], P)
    for tag, q in both_ends(L, [(-0.03, KNEE), (-0.03, HEIGHT_M - 0.1), (-0.07, KNEE), (-0.07, HEIGHT_M - 0.1)]):
        prism(f"endw{tag}", q, -y, y, m["body"], P)
    for tag, q in both_ends(L, [(-0.07, KNEE), (-0.07, HEIGHT_M - 0.11), (-0.11, KNEE), (-0.11, HEIGHT_M - 0.11)]):
        prism(f"endin{tag}", q, -y, y, m["inside"], P)
    for tag, q in both_ends(L, [(-0.04, KNEE), (-SLOPE, SILL_TOP), (-SLOPE - 0.06, SILL_TOP + 0.04), (-0.1, KNEE + 0.04)]):   # 斜めの妻板（外）
        prism(f"slope{tag}", q, -y, y, m["rib"], P)
    for tag, q in both_ends(L, [(-0.1, KNEE + 0.04), (-SLOPE - 0.06, SILL_TOP + 0.04), (-SLOPE - 0.12, SILL_TOP + 0.1), (-0.12, KNEE + 0.12)]):
        prism(f"slopein{tag}", q, -y, y, m["slopein"], P)
    for tag, (x0, x1) in (("f", (-0.2, -0.02)), ("r", (-L + 0.02, -L + 0.2))):
        box(f"endrim{tag}", x0, x1, -e, e, HEIGHT_M - 0.19, HEIGHT_M - 0.01, m["light"], bevel=0.02, parent=P)
        for s in (-1, 1):   # 端の台から妻板へ上がるはしご形の柱
            box(f"endpost{tag}{s}", x0 + 0.02, x1 - 0.02, s * 0.5 - 0.08, s * 0.5 + 0.08, SILL_TOP, KNEE + 0.02, m["rib"], parent=P)
    box("inside", -L + SLOPE, -SLOPE, -y, y, SILL_TOP, SILL_TOP + 0.08, m["inside"], parent=P)
    for k in (-0.5, 0.5):   # 漏斗を分ける山形の仕切り
        c = -L / 2 + k * (L - 2 * SLOPE) / 3
        prism(f"ridge{k}", [(c - 1.1, SILL_TOP + 0.08), (c + 1.1, SILL_TOP + 0.08), (c - 0.1, KNEE - 0.45), (c + 0.1, KNEE - 0.45)], -y, y, m["slopein"], P)


def build(variant):
    row, d = parse(variant)
    P = place("wide_hopper_wagon", d)
    L = length_m(REAL_LENGTH_M)
    hw = WIDTH_M / 2
    m = coal_materials("whopw")
    m["light"] = mat("whopw_light", (0.40, 0.41, 0.42), rough=0.55, noise=(4.0, 0.05))      # 明るい鋼の縁
    m["chute"] = mat("whopw_chute", (0.27, 0.275, 0.28), rough=0.6, noise=(4.0, 0.06))      # 排出口
    m["slopein"] = mat("whopw_slopein", (0.17, 0.175, 0.185), rough=0.7, noise=(5.0, 0.1))  # 中の斜面（床より明るい）
    bhw = BOGIE_WIDTH_M / 2
    c0, c1 = bogies(P, m, L, HALF_WB, WHEEL_Y, WHEEL_R, bhw, FLOOR_M)
    under(P, m, c0 - 1.3, c1 + 1.3, bhw - 0.45, 0.6, FLOOR_M)
    chutes(P, m, L, bhw - 0.03)
    ends(P, m, L, 0.5, FLOOR_M - 0.12, FLOOR_M + 0.02)
    hopper(P, m, L, hw)
    gap.trim_ends(P, L)
    player_paint(P, {m["body"]: 0})
    if row != "empty":   # 縮めた壁の内に収める
        bulk_loads.heap(P, bulk_loads.bulk_mat("whopw", row), -0.14 - V.GAP_TRIM_M, -L + 0.14 + V.GAP_TRIM_M, hw - 0.14, HEIGHT_M)
    return P
