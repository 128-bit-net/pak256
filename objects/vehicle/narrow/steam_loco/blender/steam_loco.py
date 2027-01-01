"""狭軌の小型蒸気機関車（pak256_narrow_steam_loco。#1742。1900 年代の軽便鉄道の、薪をたく 2 軸のタンク式）の Blender モデル。MIT License。

tools/blender/run.py が読む（docs/blender-art.md の「モデルの決まり」）。変種は 8 方向（V.DIRECTIONS。dat の emptyimage の順）。
前（x = 0）から、煙室・ボイラーに馬乗りの水槽（サドルタンク）・運転室・薪の棚。小さい動輪 2 軸。長さ 6.6m（length 4）。
目印は、上の膨らんだ大きな火の粉止めの煙突・丸い水槽・真鍮のドーム・運転室の後ろに積んだ薪。
会社の色1 は水槽（丸い面なので player_zone）・運転室・薪の棚。
部品は標準軌の 1900 年の機関車（objects/vehicle/rail/steam_loco_1900/blender/steam_loco_1900.py）と蒸気機関車（steam_loco.py）の物を読む。
車体は始めから前後を GAP_TRIM_M ずつ短く作る（標準軌の 1900 年の機関車と同じ理由で gap.trim_ends は使わない）。
夜の灯り（docs/player-color.md「夜と灯りの色」）: 煙室の上の前照灯と、後ろの梁の尾灯だけを光らせる。
モデルの座標（親のローカル。m、拡大前）: x = 前（前の端が 0、後の端が −L）、y = 右、z = 上。
"""
import math
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "rail", "steam_loco_1900", "blender"))
import steam_loco_1900 as E  # noqa: E402  （読むと、標準軌の steam_loco のフォルダも sys.path の先頭に入る）
import vehicles as V  # noqa: E402
from common import G, PLAYER_UNDER, box, cyl, mat, player_zone  # noqa: E402
from gap import GAP_TRIM_M  # noqa: E402
from vehicle_parts import bar, extrude_roof, mesh, roof_profile, side_y  # noqa: E402

S = E.S   # 標準軌の蒸気機関車の部品（車輪・材質）
VARIANTS = ("s", "w", "sw", "se", "n", "e", "ne", "nw")   # V.DIRECTIONS（dat の emptyimage の順）
CELL = 512
ORIGIN_Y = 320
# 大きさは draw_narrow.py の辞書と同じ値
REAL_LENGTH_M = 6.6
WIDTH_M = 1.8
HEIGHT_M = 3.0        # 煙突の上
FLOOR_M = 0.5
BOGIE_WIDTH_M = 1.2
L = V.length_units(REAL_LENGTH_M) * V.M_PER_UNIT
HW = WIDTH_M / 2
XE = 0.05 + GAP_TRIM_M      # 前後の梁の外の面の、車両の端からの距離（連結器の頭だけが端まで出る）
ROUND = 1 / V.RAIL_WIDTH_SCALE   # 縦の軸の丸い物の、横の縮め（親の幅の拡大を打ち消して、上から丸く見せる）
DECK = (0.84, 0.96)         # 歩み板
AXLES, R, WY = (-2.2, -3.8), 0.38, 0.66
Z, BR = 1.46, 0.43          # ボイラーの中心の高さと半径
SMOKE_X, SMOKE_R = (-0.45, -1.22), 0.47
TANK_X = (-1.3, -3.84)      # 水槽（前・後）
TANK_HW, TANK_Z = 0.66, (1.14, 1.56, 2.06)   # 水槽の半幅と、下・肩・頂の高さ
CAB = (-3.86, -5.3, 0.82, 0.94, 2.36)        # 運転室: 前・後・半幅・下・上
BUNK = (-5.3, -6.22, 0.78, 0.94, 1.56)       # 薪の棚
CHIM_X = -0.84


def materials():
    m = E.materials()
    m["tank"] = player_zone(mat("n_tank", PLAYER_UNDER, rough=0.45, spec=0.5), 4, k=-1.0)   # 会社の色1（丸い水槽。横 4 → 上 6 をなめらかに。前の面は 3 に下げ、明るい上の面と分ける）
    m["stack"] = mat("n_stack", (0.040, 0.040, 0.045), rough=0.6, noise=(4.0, 0.08))
    m["roof"] = mat("n_roof", (0.060, 0.058, 0.060), rough=0.65, noise=(3.0, 0.06))
    m["hatch"] = mat("n_hatch", (0.115, 0.110, 0.108), rough=0.65)
    m["wood"] = mat("n_wood", (0.30, 0.155, 0.065), rough=0.85, noise=(6.0, 0.2))      # 薪（皮をむいた面）
    m["wood2"] = mat("n_wood2", (0.19, 0.095, 0.042), rough=0.9, noise=(6.0, 0.2))     # 薪（皮の付いた面）
    return m


def lathe(name, x, prof, m, P, n=28):
    """縦の軸の回転体。prof = [(半径, 高さ), ...] を下から上へ。上からも丸く見えるよう横を縮める"""
    verts = [G(x + r * math.cos(2 * math.pi * k / n), ROUND * r * math.sin(2 * math.pi * k / n), z) for r, z in prof for k in range(n)]
    faces = [(j * n + k, j * n + (k + 1) % n, (j + 1) * n + (k + 1) % n, (j + 1) * n + k) for j in range(len(prof) - 1) for k in range(n)]
    faces.append(tuple(range((len(prof) - 1) * n, len(prof) * n)))   # 上のふた
    return mesh(name, verts, faces, m, P, smooth=range(len(faces) - 1))


def chimney(P, m):
    """火の粉止めの煙突: 細い首から大きく膨らみ、上ですぼむ。一番太い所に銅の帯"""
    t = HEIGHT_M
    lathe("chimbase", CHIM_X, [(0.27, 1.80), (0.20, 1.98), (0.17, 2.06)], m["stack"], P)
    lathe("chim", CHIM_X, [(0.16, 2.0), (0.18, 2.14), (0.50, 2.54)], m["stack"], P)
    lathe("chimband", CHIM_X, [(0.51, 2.52), (0.53, 2.55), (0.53, 2.66), (0.51, 2.69)], m["copper"], P)
    lathe("chimtop", CHIM_X, [(0.50, 2.68), (0.31, t - 0.06), (0.31, t)], m["stack"], P)
    lathe("chimhole", CHIM_X, [(0.22, t - 0.02), (0.22, t + 0.005)], m["dark"], P)


def tank(P, m):
    """ボイラーに馬乗りの水槽。両脇は縦の面、上は丸い。前の端に真鍮の帯、運転室の窓の前に水の口"""
    x0, x1 = TANK_X
    z0, eave, top = TANK_Z

    def shell(name, a, b, grow, mt):
        hw = TANK_HW + grow
        prof = [(-hw, z0 - grow)] + roof_profile(hw, eave, top - eave + grow, 2.3) + [(hw, z0 - grow)]
        return extrude_roof(name, prof, b, a, mt, P)

    shell("tank", x0, x1, 0.0, m["tank"])
    shell("tband0", x0 - 0.10, x0 - 0.23, 0.018, m["band"])
    # 後ろの端には帯も継ぎ目の線も付けない（運転室の窓や前の面との間で、1px ずつの点になる）
    # 水の口は運転室の窓のすぐ前に置き、窓の暗い面とつなげる（離すと、間に水槽の色の点が残る）
    lathe("filler", x1 + 0.24, [(0.2, top - 0.06), (0.2, top + 0.09), (0.15, top + 0.13)], m["plate"], P, n=20)
    d = 0.27   # 真鍮のドーム
    lathe("dome", -2.2, [(d * 1.12, top - 0.08), (d, top + 0.04), (d, top + 0.22)]
          + [(d * math.cos(a), top + 0.22 + 0.2 * math.sin(a)) for a in (0.35, 0.7, 1.05, 1.35)], m["brass"], P)


def cab(P, m):
    c0, c1, hw, z0, z1 = CAB
    box("cab", c1, c0, -hw, hw, z0, z1, m["cab"], parent=P)
    E.roof(P, m, c0 + 0.2, c1 - 0.2, HW, z1 + 0.02, 0.24)
    box("hatch", c1 + 0.45, c0 - 0.45, -0.3, 0.3, z1 + 0.2, z1 + 0.34, m["hatch"], bevel=0.03, parent=P)   # 屋根の換気の口
    for tag, x, sg in (("f", c0, 1), ("r", c1, -1)):   # 前と後ろの窓（水槽の上にのぞく所が切れ切れの点にならないよう、横に長い 1 枚）
        a, b = sorted((x - sg * 0.02, x + sg * 0.025))
        box(f"eye{tag}", a, b, -hw + 0.02, hw - 0.02, 1.98, z1 - 0.005, m["glass"], parent=P)
    for s in (-1, 1):
        ya, yb = side_y(s, hw, -0.03, 0.02)
        box(f"open{s}", c1 + 0.26, c0 - 0.26, ya, yb, 1.66, 2.2, m["dark"], parent=P)            # 横の開いた口
        ya, yb = side_y(s, hw, -0.03, 0.03)
        box(f"cdoor{s}", c1 + 0.4, c0 - 0.4, ya, yb, 1.04, 1.58, m["panel"], parent=P)           # 低い戸
        ya, yb = side_y(s, 0.66, 0.0, 0.18)
        box(f"step{s}", -4.8, -4.36, ya, yb, 0.4, 0.5, m["plate"], parent=P)
        box(f"stepb{s}", -4.76, -4.4, *side_y(s, 0.66, 0.0, 0.06), 0.48, DECK[0], m["black"], parent=P)


def firewood(P, m):
    """運転室の後ろの棚と、横に積んだ薪（3 列 2 段と、上に 2 本）"""
    b0, b1, hw, z0, z1 = BUNK
    box("bunk", b1, b0 + 0.02, -hw, hw, z0, z1, m["cab"], parent=P)
    box("bunktrim", b1 - 0.015, b0, -hw - 0.02, hw + 0.02, z1 - 0.05, z1 + 0.04, m["black"], parent=P)
    r, step = 0.155, (b0 - b1 - 0.1) / 3
    for row, (n, z) in enumerate(((3, z1 + 0.13), (2, z1 + 0.37))):
        for k in range(n):
            x = b0 - 0.05 - step * (k + 0.5 + 0.5 * row)
            half = hw - 0.06 - 0.07 * E.scatter(k, row)
            cyl(f"log{row}{k}", x, 0.03 * (-1) ** k, z, r, 2 * half, "y", m["wood" if (row + k) % 2 == 0 else "wood2"], verts=10, parent=P)


def drive(P, m):
    """両側の走り装置: 小さい動輪 2 軸・連結棒・主連棒・シリンダー"""
    face = WY + S.WT / 2
    crank, cz = 0.17, 0.5
    for s in (-1, 1):
        for k, x in enumerate(AXLES):
            S.wheel(P, m, f"drv{s}{k}", x, s, R, 6, counter=True, wy=WY)
        cyl(f"cyl{s}", -1.0, s * 0.74, cz + 0.04, 0.22, 0.66, "x", m["plate"], verts=20, parent=P)
        for q, x in enumerate((-0.69, -1.31)):
            cyl(f"cylr{s}{q}", x, s * 0.74, cz + 0.04, 0.25, 0.09, "x", m["black"], verts=20, parent=P)
        ya, yb = side_y(s, face, 0.045, 0.085)
        bar(f"crod{s}", (AXLES[0] + crank, R), (AXLES[1] + crank, R), ya, yb, m["steel"], P, t=0.13)
        ya, yb = side_y(s, face, 0.09, 0.13)
        bar(f"mrod{s}", (-1.3, cz), (AXLES[1] + crank, R), ya, yb, m["steel"], P, t=0.11)


def ends(P, m):
    """前後の赤い梁・連結器・尾灯"""
    for tag, sgn, x in (("f", 1, -XE), ("r", -1, -L + XE)):
        a, b = sorted((x, x - sgn * 0.22))
        box(f"beam{tag}", a, b, -HW, HW, FLOOR_M, 0.95, m["black"], parent=P)
        a, b = sorted((x + sgn * 0.02, x - sgn * 0.05))
        box(f"beamface{tag}", a, b, -HW + 0.05, HW - 0.05, FLOOR_M + 0.05, 0.89, m["red"], parent=P)
        a, b = sorted((x + sgn * XE, x + sgn * (XE - 0.1)))
        box(f"cpl{tag}", a, b, -0.22, 0.22, 0.50, 0.66, m["dark"], bevel=0.01, parent=P)
        a, b = sorted((x - sgn * 0.02, x + sgn * (XE - 0.09)))
        box(f"shank{tag}", a, b, -0.09, 0.09, 0.53, 0.63, m["dark"], parent=P)
    for sy in (-1, 1):
        box(f"tl{sy}", -L + XE - 0.045, -L + XE + 0.02, sy * 0.6 - 0.12, sy * 0.6 + 0.12, 0.6, 0.85, m["tail_lit"], parent=P)


def build(variant):
    P = E.start(variant, "nsteam")
    m = materials()
    ends(P, m)
    box("frame", -L + 0.4, -0.4, -0.5, 0.5, 0.42, DECK[0] + 0.02, m["black"], parent=P)
    box("deck", -L + XE + 0.01, -XE - 0.01, -HW + 0.02, HW - 0.02, *DECK, m["plate"], parent=P)
    s0, s1 = SMOKE_X
    cyl("smokebox", (s0 + s1) / 2, 0.0, Z, SMOKE_R, s0 - s1, "x", m["smokebox"], verts=40, parent=P)
    cyl("smokering", s0 + 0.02, 0.0, Z, SMOKE_R * 0.98, 0.06, "x", m["plate"], verts=40, parent=P)
    cyl("door", s0 + 0.06, 0.0, Z, SMOKE_R * 0.76, 0.06, "x", m["black"], verts=40, parent=P)
    cyl("doorhub", s0 + 0.1, 0.0, Z, 0.09, 0.05, "x", m["steel"], verts=12, parent=P)
    box("saddle", s1 + 0.08, s0 - 0.1, -0.36, 0.36, DECK[1] - 0.02, Z - 0.2, m["smokebox"], parent=P)
    cyl("boiler", (s1 + CAB[0]) / 2, 0.0, Z, BR, s1 - CAB[0], "x", m["boiler"], verts=40, parent=P)
    box("firebox", CAB[0], CAB[0] + 0.9, -0.42, 0.42, DECK[1] - 0.02, Z, m["boiler"], parent=P)
    chimney(P, m)
    box("hlbox", -0.52, -0.26, -0.17, 0.17, 1.86, 2.2, m["black"], bevel=0.02, parent=P)   # 煙室の上の前照灯
    box("hlfoot", -0.5, -0.34, -0.1, 0.1, 1.7, 1.88, m["black"], parent=P)
    box("hl", -0.28, -0.235, -0.11, 0.11, 1.92, 2.14, m["lamp_lit"], parent=P)
    tank(P, m)
    cab(P, m)
    firewood(P, m)
    drive(P, m)
    E.finish(P, m, 1.9)
    return P
