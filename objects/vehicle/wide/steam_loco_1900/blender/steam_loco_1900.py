"""広軌のタンク式蒸気機関車（pak256_wide_steam_loco_1900。#1771）の Blender モデル。MIT License。

tools/blender/run.py が読む（docs/blender-art.md の「モデルの決まり」）。変種は 8 方向（V.DIRECTIONS。dat の emptyimage の順）。
前（x = 0）から、煙室・太いボイラー・角ばった火室（両脇に水槽）・運転室・石炭庫。先台車 2 軸・大きい動輪 2 軸・従輪 1 軸（4-4-2T 風）。描く長さ 13.2m（length 8）。
標準軌の 1900 年の機関車（動輪 3 軸・直径 1.2m）との見分け: 直径 1.92m の動輪 2 軸を隠さずに見せる。歩み板は前が低く、動輪の上で 1 段上がり、水槽はその上に載る。
会社の色1 は水槽・運転室・石炭庫（板は 1 段下）。材質・煙突の回し方・石炭の山は標準軌の同じ役のモデルの部品を読む。
車体は始めから前後を GAP_TRIM_M ずつ短く作る（連結のすき間）。
夜の灯り（docs/player-color.md「夜と灯りの色」）: 前の梁の上の左右の前照灯と、後ろの梁の尾灯だけを光らせる。
モデルの座標（親のローカル。m、拡大前）: x = 前（前の端が 0、後の端が −L）、y = 右、z = 上。
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "rail", "steam_loco", "blender"))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "rail", "steam_loco_1900", "blender"))
import steam_loco as S  # noqa: E402
import steam_loco_1900 as B  # noqa: E402  標準軌の同じ役（sys.path の先頭が標準軌のフォルダなので、このファイルでなくそちらを読む）
import vehicles as V  # noqa: E402
from common import box, cyl, mat  # noqa: E402
from gap import GAP_TRIM_M  # noqa: E402
from vehicle_parts import bar, extrude_roof, hull, roof_profile, side_y  # noqa: E402

VARIANTS = ("s", "w", "sw", "se", "n", "e", "ne", "nw")   # V.DIRECTIONS（dat の emptyimage の順）
CELL = 512
ORIGIN_Y = 320
# 大きさは draw_wide.py の辞書と同じ値
REAL_LENGTH_M = 12.4
WIDTH_M = 2.78
HEIGHT_M = 4.5        # 煙突の上
FLOOR_M = 0.9
BOGIE_WIDTH_M = 2.3   # 台車（輪の外の面）の幅
L = V.length_units(REAL_LENGTH_M) * V.M_PER_UNIT
HW = WIDTH_M / 2
XE = 0.05 + GAP_TRIM_M      # 前後の梁の外の面の、車両の端からの距離（連結器の頭だけが端まで出る）
CPL_Z = (1.0, 1.2)
R = 0.96                    # 動輪の半径（標準軌の 0.6m の 1.6 倍）
DRIVERS = (-5.15, -7.4)
LEAD, LEAD_R = (-1.5, -3.25), 0.46
TRAIL, TRAIL_R = -10.95, 0.56
WY = 1.1                    # 動輪の横の中心（外の面 1.17m）
CRANK = 0.4
CYL = (-1.85, -2.9, 0.98, 1.0, 0.36)          # シリンダー: 前・後・横の中心・高さ・半径（先台車の 2 軸の間の上）
LOW, HIGH = (1.42, 1.56), (1.96, 2.08)        # 歩み板の下・上（前の低い段、動輪の上の高い段）
STEP_X = (-3.75, -4.1)                        # 段の前・後
Z, BR, SR = 2.58, 0.84, 0.92                  # ボイラーの中心の高さ・半径、煙室の半径
SMOKE = (-0.78, -2.5)
CHIM_X, DOME_X, SAND_X = -1.62, -4.95, -3.35
FIRE = (-6.5, 0.9, 3.56)                      # 火室: 前の端・幅の半分・上
TANK = (-4.25, 0.86, 1.33, HIGH[1], 2.98)     # 水槽: 前・内・外・下・上（後ろは運転室まで）
CAB = (-8.5, -10.75, 1.33, 1.5, 3.72)         # 運転室: 前・後・幅の半分・下・上
BUNK = (-10.75, -12.8, 1.3, 1.5, 2.8)         # 石炭庫


def materials():
    m = B.materials()
    m["fire"] = mat("wl_fire", (0.075, 0.08, 0.098), rough=0.45, spec=0.45, noise=(3.0, 0.05))   # 火室の覆い（ボイラーより少し明るく、角を読ませる）
    m["edge"] = mat("wl_edge", (0.14, 0.14, 0.145), rough=0.55, noise=(4.0, 0.05))              # 歩み板の縁（動輪の上の線）
    return m


def ends(P, m):
    """前後の赤い梁・連結器・尾灯"""
    for tag, sgn, x in (("f", 1, -XE), ("r", -1, -L + XE)):
        a, b = sorted((x, x - sgn * 0.3))
        box(f"beam{tag}", a, b, -HW, HW, 0.82, 1.5, m["black"], bevel=0.03, parent=P)
        c0, c1 = sorted((x + sgn * 0.025, x - sgn * 0.05))
        box(f"beamface{tag}", c0, c1, -HW + 0.07, HW - 0.07, 0.9, 1.42, m["red"], parent=P)
        h0, h1 = sorted((x + sgn * XE, x + sgn * (XE - 0.1)))
        box(f"cpl{tag}", h0, h1, -0.28, 0.28, *CPL_Z, m["dark"], bevel=0.01, parent=P)
        s0, s1 = sorted((x - sgn * 0.02, x + sgn * (XE - 0.09)))
        box(f"shank{tag}", s0, s1, -0.1, 0.1, CPL_Z[0] + 0.04, CPL_Z[1] - 0.04, m["dark"], parent=P)
    for sy in (-1, 1):
        box(f"tl{sy}", -L + XE - 0.05, -L + XE + 0.02, sy * 0.98 - 0.13, sy * 0.98 + 0.13, 1.02, 1.3, m["tail_lit"], parent=P)
        # 前照灯は梁の上の左右に 1 つずつ（標準軌は真ん中に 1 つ）
        y = sy * 0.95
        box(f"hlbox{sy}", -0.62, -0.3, y - 0.17, y + 0.17, LOW[1] - 0.01, 1.98, m["black"], bevel=0.03, parent=P)
        box(f"hl{sy}", -0.32, -0.275, y - 0.12, y + 0.12, 1.64, 1.88, m["lamp_lit"], parent=P)


def frames(P, m):
    """台枠と、前が低く動輪の上で上がる歩み板"""
    box("frame", -L + 0.45, -0.4, -0.8, 0.8, 0.86, 1.5, m["black"], parent=P)
    box("framehigh", CAB[0], STEP_X[0], -0.95, 0.95, 1.48, HIGH[0] + 0.02, m["black"], parent=P)
    box("decklow", STEP_X[0] - 0.05, -0.3, -HW + 0.01, HW - 0.01, *LOW, m["edge"], parent=P)
    box("deckhigh", CAB[0] - 0.05, STEP_X[1], -HW + 0.02, HW - 0.02, *HIGH, m["edge"], parent=P)
    bar("deckstep", (STEP_X[0], LOW[1] - 0.08), (STEP_X[1] - 0.02, HIGH[1] - 0.07), -HW + 0.03, HW - 0.03, m["edge"], P, t=0.2)
    box("rearframe", -L + 0.45, -8.55, -1.05, 1.05, 0.95, 1.5, m["black"], bevel=0.04, parent=P)
    box("ashpan", -9.9, -8.6, -0.95, 0.95, 0.5, 1.0, m["black"], bevel=0.05, parent=P)


def boiler(P, m):
    s0, s1 = SMOKE
    cyl("smokebox", (s0 + s1) / 2, 0.0, Z, SR, s0 - s1, "x", m["smokebox"], verts=48, parent=P)
    cyl("smokering", s0 + 0.02, 0.0, Z, SR * 0.98, 0.06, "x", m["edge"], verts=48, parent=P)
    cyl("door", s0 + 0.06, 0.0, Z, SR * 0.78, 0.07, "x", m["black"], verts=40, parent=P)
    cyl("doorhub", s0 + 0.12, 0.0, Z, 0.12, 0.06, "x", m["steel"], verts=12, parent=P)
    box("saddle", s1 + 0.1, s0 - 0.15, -0.62, 0.62, LOW[1] - 0.02, Z - 0.3, m["smokebox"], parent=P)
    cyl("boiler", (s1 + FIRE[0]) / 2, 0.0, Z, BR, s1 - FIRE[0] + 0.1, "x", m["boiler"], verts=48, parent=P)
    for k, x in enumerate((s1 - 0.08, -4.1, -5.75)):
        cyl(f"band{k}", x, 0.0, Z, BR + 0.02, 0.14, "x", m["band"], verts=48, parent=P)
    # 角ばった火室（ボイラーより高い箱。肩だけ丸い）。前の縁に真鍮の帯
    x0, hw, top = FIRE
    box("firebox", CAB[0] - 0.05, x0, -hw, hw, HIGH[1] - 0.02, top, m["fire"], bevel=0.16, seg=4, parent=P)
    box("fireband", x0 - 0.2, x0 - 0.06, -hw - 0.02, hw + 0.02, HIGH[1], top + 0.02, m["band"], bevel=0.17, seg=4, parent=P)
    k = 1 / V.RAIL_WIDTH_SCALE   # 幅の拡大を戻して、上から見て円にする
    for name, prof, mt in (
            ("chim", [(0.62, 3.34), (0.44, 3.56), (0.35, 3.8), (0.37, 4.2)], m["smokebox"]),
            ("chimcap", [(0.39, 4.16), (0.44, 4.22), (0.56, 4.38), (0.56, HEIGHT_M), (0.4, HEIGHT_M)], m["copper"])):
        B.lathe(name, CHIM_X, prof, mt, P).scale = (1.0, k, 1.0)
    cyl("chimhole", CHIM_X, 0.0, HEIGHT_M - 0.03, 0.42, 0.02, "z", m["dark"], verts=24, parent=P).scale = (1.0, k, 1.0)
    S.dome("dome", DOME_X, 0.52, 3.2, 4.12, m["brass"], P).scale = (1.0, 0.85, 1.0)
    S.dome("sand", SAND_X, 0.36, 3.2, 3.78, m["boiler"], P)
    for j, y in enumerate((-0.2, 0.2)):   # 火室の上の安全弁 2 つ（横並び）
        cyl(f"valve{j}", -7.7, y, top + 0.16, 0.11, 0.36, "z", m["brass"], verts=12, parent=P)


def tanks(P, m):
    x0, yi, yo, z0, z1 = TANK
    x1 = CAB[0] - 0.02
    for s in (-1, 1):
        ys = (s * yi, s * yo)
        # 前の上の角を斜めに落とした水槽
        pts = [(x, y, z) for y in ys for x, z in ((x0, z0), (x0, z0 + 0.42), (x0 - 0.62, z1), (x1, z1), (x1, z0))]
        hull(f"tank{s}", pts, m["body"], P)
        ya, yb = side_y(s, yo, 0.0, 0.02)
        box(f"tpanel{s}", x1 + 0.2, x0 - 0.8, ya, yb, z0 + 0.2, z1 - 0.2, m["panel"], parent=P)
        ya, yb = sorted((s * yi, s * (yo - 0.06)))
        box(f"tlid{s}", x1, x0 - 0.68, ya, yb, z1 - 0.02, z1 + 0.03, m["plate"], parent=P)
        cyl(f"filler{s}", x0 - 1.15, s * 1.1, z1 + 0.08, 0.15, 0.16, "z", m["brass"], verts=16, parent=P)


def cab(P, m):
    c0, c1, hw, z0, z1 = CAB
    box("cab", c1, c0, -hw, hw, z0, z1, m["cab"], parent=P)
    box("eave", c1 - 0.32, c0 + 0.34, -HW + 0.02, HW - 0.02, z1 - 0.06, z1 + 0.04, m["black"], parent=P)
    extrude_roof("cabroof", roof_profile(HW, z1 + 0.03, 0.27, 3.0), c1 - 0.35, c0 + 0.37, m["roof"], P)
    box("roofvent", (c0 + c1) / 2 - 0.45, (c0 + c1) / 2 + 0.45, -0.42, 0.42, 3.96, 4.14, m["plate"], bevel=0.05, parent=P)
    for s in (-1, 1):
        # 横: 前の窓（真鍮の枠）と、後ろの開いた出入口、低い戸
        ya, yb = side_y(s, hw, -0.03, 0.02)
        box(f"wframe{s}", c0 - 1.0, c0 - 0.2, ya, yb, 2.66, 3.46, m["band"], bevel=0.1, parent=P)
        ya, yb = side_y(s, hw, -0.03, 0.03)
        box(f"wglass{s}", c0 - 0.88, c0 - 0.32, ya, yb, 2.78, 3.34, m["glass"], bevel=0.06, parent=P)
        ya, yb = side_y(s, hw, -0.03, 0.02)
        box(f"open{s}", c1 + 0.25, c1 + 1.0, ya, yb, 2.6, 3.48, m["dark"], bevel=0.05, parent=P)
        ya, yb = side_y(s, hw, -0.03, 0.035)
        box(f"cdoor{s}", c1 + 0.25, c1 + 1.0, ya, yb, 1.62, 2.6, m["panel"], parent=P)
        for tag, x, sg in (("f", c0, 1), ("r", c1, -1)):   # 前後の丸窓
            y = s * (1.08 if sg > 0 else 0.72)
            r = 0.2 if sg > 0 else 0.27
            cyl(f"eye{tag}{s}", x + sg * 0.02, y, 3.34, r, 0.06, "x", m["band"], verts=20, parent=P)
            cyl(f"eyeg{tag}{s}", x + sg * 0.04, y, 3.34, r - 0.08, 0.06, "x", m["glass"], verts=20, parent=P)
        for k, z in enumerate((0.55, 1.0)):   # 出入口の下の踏み段
            ya, yb = side_y(s, 1.12, 0.0, 0.2)
            box(f"step{s}{k}", c1 + 0.95, c1 + 1.45, ya, yb, z, z + 0.12, m["edge"], parent=P)
        ya, yb = side_y(s, 1.12, 0.0, 0.05)
        box(f"stepb{s}", c1 + 0.98, c1 + 1.42, ya, yb, 0.6, 1.52, m["black"], parent=P)


def bunk(P, m):
    b0, b1, hw, z0, z1 = BUNK
    box("bunk", b1, b0 + 0.02, -hw, hw, z0, z1, m["cab"], bevel=0.05, parent=P)
    box("bunktrim", b1 - 0.02, b0, -hw - 0.02, hw + 0.02, z1 - 0.08, z1 + 0.04, m["black"], parent=P)
    for s in (-1, 1):
        ya, yb = side_y(s, hw, 0.0, 0.02)
        box(f"bpanel{s}", b1 + 0.25, b0 - 0.25, ya, yb, z0 + 0.25, z1 - 0.28, m["panel"], parent=P)
    B.coal(P, m, b0 - 0.08, b1 + 0.12, hw - 0.12, z1 + 0.03, 0.5)


def gear(P, m):
    """先台車・動輪・従輪と、シリンダー・連結棒・主連棒"""
    face = WY + S.WT / 2
    c0, c1, cy, cz, cr = CYL
    box("bogie", LEAD[1] - 0.5, LEAD[0] + 0.5, -0.9, 0.9, 0.42, 0.78, m["black"], bevel=0.04, parent=P)
    for s in (-1, 1):
        for k, x in enumerate(LEAD):
            S.wheel(P, m, f"lead{s}{k}", x, s, LEAD_R, 8, wy=1.02)
        for k, x in enumerate(DRIVERS):
            S.wheel(P, m, f"drv{s}{k}", x, s, R, 14, counter=True, wy=WY)
        S.wheel(P, m, f"trail{s}", TRAIL, s, TRAIL_R, 9, wy=1.06)
        cyl(f"cyl{s}", (c0 + c1) / 2, s * cy, cz, cr, c0 - c1, "x", m["edge"], verts=28, parent=P)
        for q, x in enumerate((c0 - 0.03, c1 + 0.03)):
            cyl(f"cylr{s}{q}", x, s * cy, cz, cr + 0.03, 0.1, "x", m["black"], verts=28, parent=P)
        ya, yb = side_y(s, 1.2, -0.05, 0.05)
        box(f"guide{s}", c1 - 0.95, c1, ya, yb, cz - 0.09, cz + 0.1, m["steel"], parent=P)
        ya, yb = side_y(s, face, 0.05, 0.095)
        bar(f"crod{s}", (DRIVERS[0] + CRANK, R), (DRIVERS[1] + CRANK, R), ya, yb, m["steel"], P, t=0.15)
        ya, yb = side_y(s, face, 0.1, 0.15)
        bar(f"mrod{s}", (c1 - 0.85, cz), (DRIVERS[0] + CRANK, R), ya, yb, m["steel"], P, t=0.17)


def build(variant):
    P = B.start(variant, "wideloco")
    m = materials()
    ends(P, m)
    frames(P, m)
    boiler(P, m)
    tanks(P, m)
    cab(P, m)
    bunk(P, m)
    gear(P, m)
    B.finish(P, m, 2.6)
    return P
