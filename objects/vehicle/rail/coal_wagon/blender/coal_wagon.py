"""石炭の貨車（pak256_coal_wagon。#762）の Blender モデル。MIT License。

tools/blender/run.py が読む（docs/blender-art.md の「モデルの決まり」）。変種は "<行>_<向き>"（行 = empty・Kohle）。
- 上の開いた鋼の 2 軸の無蓋車（灰。今の絵の色）。壁の下に暗い側ばり。側面と妻に縦の補強、上の縁、側面の真ん中に下ろし戸。中の床は暗い。
- 走り装置は 2 軸（軸箱守・軸箱・重ね板ばね）。軸の間は暗い下回り（ブレーキの装置）。
- 積んだ絵（Kohle）: 石炭の山（道路の石炭のトラックと同じ mound と材質）。壁の上から 0.35m 盛る（頂 2.45m。今の絵の箱は 2.25m）。
外接枠は今の絵の箱（draw_trains.py の COAL_ROWS・辞書の大きさ）と ±2px。
"""
import gap
import vehicles as V
from common import box, mat, player_paint
from road_vehicle_parts import lin, mound
from vehicle_parts import side_y
from wagon_parts import ends, gear_materials, length_m, parse, place, two_axle

CELL = 512
ORIGIN_Y = 320
ROWS = ("empty", "Kohle")
VARIANTS = tuple(f"{r}_{d}" for r in ROWS for d in V.DIRECTIONS)

# 実物の大きさ（draw_trains.py の辞書と同じ値。HEIGHT_M は壁の上、FLOOR_M は床の下面）
REAL_LENGTH_M = 8.25
WIDTH_M = 2.6
HEIGHT_M = 2.1
FLOOR_M = 0.7
BOGIE_WIDTH_M = 2.0
WHEEL_R = 0.43
WHEEL_Y = 0.72
STEEL = (118, 124, 132)   # 今の絵の車体（draw_vehicles.py の BED の色）
INSIDE = (84, 88, 96)     # 今の絵の空の中の床
WALL = 0.07               # 壁の厚み
SOLE = 0.22               # 側ばりの高さ（車体の下端から）
BODY_Z = 0.95             # 車体（側ばり）の下端。辞書の床の下面 0.7m より上げ、車輪（径 0.86m）を車体の下に見せる。
#                           0.7m だと車輪は車体の下に 2〜3px の点しか出ず、箱が小さな足で浮いて見えた。外接の下の端は車輪と軸箱で決まる


def materials():
    m = gear_materials("coalw")
    m["body"] = mat("coalw_body", lin(STEEL, 1.4), rough=0.5, metal=0.35, noise=(4.0, 0.05), grime=0.25, height=2.1, bump=(30, 0.04))
    # 縦の補強と下ろし戸は、壁と同じ鋼の色でも別の材質にする（会社の色にしたとき、壁より 1・2 段暗くして面の境を見せるため。#819）
    for k in ("rib", "door"):
        m[k] = mat(f"coalw_{k}", lin(STEEL, 1.4), rough=0.5, metal=0.35, noise=(4.0, 0.05), grime=0.25, height=2.1, bump=(30, 0.04))
    m["inside"] = mat("coalw_inside", lin(INSIDE, 1.15), rough=0.8, noise=(6.0, 0.12), bump=(60, 0.1))
    m["coal"] = mat("coalw_coal", (0.006, 0.006, 0.007), rough=0.5, spec=0.35, noise=(30.0, 0.5), bump=(25, 0.8))   # 道路の石炭と同じ
    return m


def body(P, m, L, hw):
    """上の開いた鋼の箱: 床・4 枚の壁（外面 hw − 0.03）・縦の補強と上の縁（外面 hw）・側面の下ろし戸"""
    e = hw - 0.03
    z0, z1 = BODY_Z, HEIGHT_M
    box("floor", -L + 0.04, -0.04, -e + 0.01, e - 0.01, z0, z0 + 0.15, m["body"], parent=P)   # 壁の外面・端より 1cm 内（同じ平面で重ねない。#799）
    # 側ばり（暗い鋼。壁の下の 0.22m。下の走り装置と一続きの暗い帯に見せ、車輪の上を区切る）
    for s in (-1, 1):
        y0, y1 = side_y(s, hw, -0.06, 0.0)
        box(f"sole{s}", -L + 0.02, -0.02, y0, y1, z0, z0 + SOLE, m["frame"], parent=P)
    box("inside", -L + WALL, -WALL, -e + WALL, e - WALL, z0 + 0.15, z0 + 0.25, m["inside"], parent=P)
    for s in (-1, 1):
        y0, y1 = side_y(s, e, -WALL, 0.0)
        box(f"wall{s}", -L + 0.03, -0.03, y0, y1, z0, z1 - 0.08, m["body"], parent=P)
        y0, y1 = side_y(s, e, -WALL - 0.02, 0.03)
        box(f"rim{s}", -L + 0.01, -0.01, y0, y1, z1 - 0.1, z1, m["body"], bevel=0.02, parent=P)
        # 縦の補強（両端に 2 本ずつ）と、真ん中の下ろし戸（板を少し浮かせ、両脇に補強の形の柱）
        for x in (-0.15, -1.3, -L + 1.3, -L + 0.15):
            y0, y1 = side_y(s, e, 0.0, 0.03)
            box(f"rib{s}{x:.2f}", x - 0.1, x + 0.1, y0, y1, z0 + SOLE, z1 - 0.1, m["rib"], parent=P)
        y0, y1 = side_y(s, e, 0.0, 0.015)
        dx = (-L / 2 - 0.85, -L / 2 + 0.85)
        box(f"door{s}", dx[0], dx[1], y0, y1, z0 + SOLE + 0.05, z1 - 0.18, m["door"], parent=P)
        for x in dx:
            y0, y1 = side_y(s, e, 0.0, 0.03)
            box(f"dpost{s}{x:.2f}", x - 0.09, x + 0.09, y0, y1, z0 + SOLE, z1 - 0.1, m["rib"], parent=P)
    for tag, (a, b) in (("f", (-WALL - 0.03, -0.03)), ("r", (-L + 0.03, -L + WALL + 0.03))):
        box(f"endw{tag}", a, b, -e + WALL, e - WALL, z0, z1 - 0.08, m["body"], parent=P)
        ra, rb = (a, b + 0.01) if tag == "f" else (a - 0.01, b)   # 側の縁の端（0.01）より 1cm 内、上も 1cm 低い（同じ平面で重ねない。#799）
        box(f"endrim{tag}", ra, rb, -e, e, z1 - 0.1, z1 - 0.01, m["body"], bevel=0.02, parent=P)
        for y in (-0.55, 0.55):
            xa, xb = (b, b + 0.02) if tag == "f" else (a - 0.02, a)
            box(f"endrib{tag}{y}", xa, xb, y - 0.08, y + 0.08, z0, z1 - 0.1, m["rib"], parent=P)


def build(variant):
    row, d = parse(variant)
    P = place("coal_wagon", d)
    L = length_m(REAL_LENGTH_M)
    hw = WIDTH_M / 2
    m = materials()
    two_axle(P, m, L, WHEEL_Y, WHEEL_R, BOGIE_WIDTH_M / 2, BODY_Z)
    # 端ばりは全幅で、辞書の床の下面（0.7m）まで下ろす（斜めの向きの外接の下の端が、決まりの箱の床の角で決まる）
    ends(P, m, L, hw - 0.02, FLOOR_M, BODY_Z + 0.02, xe=0.02)
    body(P, m, L, hw)
    # 連結のすき間 2px（車体を前後で縮める）と、会社の色1（壁・縁・端の壁。補強は 1 段、戸は 2 段暗い。#819）
    gap.trim_ends(P, L)
    player_paint(P, {m["body"]: 0, m["rib"]: -1, m["door"]: -2})
    if row == "Kohle":
        # 3 つの山（ショベルで積んだ山）。縮めた壁（前後 GAP_TRIM_M ずつ内側）の内に収め、縁は壁の中に下ろす。頂は壁の上から 0.35m（今の絵の石炭の箱は 0.15m）
        top = HEIGHT_M + 0.15
        mound("coalheap", -0.12 - V.GAP_TRIM_M, -L + 0.12 + V.GAP_TRIM_M, hw - 0.14, HEIGHT_M - 0.3, HEIGHT_M - 0.05, top + 0.2,
              ((-0.6, 0.35, 1.0), (0.0, 0.35, 0.95), (0.6, 0.35, 1.0)), m["coal"], P, lumps=0.05)
    return P
