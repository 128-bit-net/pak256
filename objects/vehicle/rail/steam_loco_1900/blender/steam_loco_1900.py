"""小型の蒸気機関車（pak256_steam_loco_1900。#1407。1900 年代の炭水車の無いタンク式）の Blender モデル。MIT License。

tools/blender/run.py が読む（docs/blender-art.md の「モデルの決まり」）。変種は 8 方向（V.DIRECTIONS。dat の emptyimage の順）。
前（x = 0）から、煙室・ボイラー（両脇に水槽）・運転室・石炭庫。動輪 3 軸。長さ 9.9m（length 6）。
会社の色1 は水槽・運転室・石炭庫。背の高い煙突（銅の口）と大きな真鍮のドームが目印。
置き方・拡大・光は今の蒸気機関車（steam_loco/blender/steam_loco.py）と同じ決まりで、車輪とドームはその部品を読む。
車体は始めから前後を GAP_TRIM_M ずつ短く作る（連結のすき間。gap.trim_ends は、真ん中の部品と車輪の位置がずれるので使わない）。
夜の灯り（docs/player-color.md「夜と灯りの色」）: 前の梁の上の前照灯と、後ろの梁の尾灯だけを光らせる。
モデルの座標（親のローカル。m、拡大前）: x = 前（前の端が 0、後の端が −L）、y = 右、z = 上。
"""
import math
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "steam_loco", "blender"))
import steam_loco as S  # noqa: E402
import vehicles as V  # noqa: E402
from common import FACE_STEPS, G, PLAYER_UNDER, box, cyl, mat, pivot, player_paint  # noqa: E402
from gap import GAP_TRIM_M  # noqa: E402
from vehicle_parts import bar, extrude_roof, hull, mesh, roof_profile, side_y  # noqa: E402

VARIANTS = ("s", "w", "sw", "se", "n", "e", "ne", "nw")   # V.DIRECTIONS（dat の emptyimage の順）
CELL = 512
ORIGIN_Y = 320
# 大きさは draw_trains.py の辞書と同じ値
REAL_LENGTH_M = 9.9
WIDTH_M = 2.4
HEIGHT_M = 4.0        # 煙突の上
FLOOR_M = 0.72
BOGIE_WIDTH_M = 1.9
L = V.length_units(REAL_LENGTH_M) * V.M_PER_UNIT
HW = 1.2                    # 梁の幅の半分
AXLES, R = (-2.95, -4.55, -6.15), 0.6
Z, BR = 2.12, 0.62          # ボイラーの中心の高さと半径
TANK = (-2.75, -6.3, 0.66, 1.14, 1.42, 2.42)     # 水槽: 前・後・内・外・下・上
CAB = (-6.3, -8.15, 1.14, 1.3, 3.2)              # 運転室: 前・後・幅の半分・下・上
BUNK = (-8.15, -9.6, 1.06, 1.3, 2.4)             # 石炭庫
XE = 0.05 + GAP_TRIM_M      # 前後の梁の外の面の、車両の端からの距離（連結器の頭だけが端まで出る）
CPL_Z = (0.84, 1.0)         # 連結器の頭の高さ（今の客車・電車と同じ。石炭の貨車は 0.72〜0.88）
WT = S.WT
WY = 0.88                   # 車輪の横の中心（今の蒸気機関車と同じ）



def materials():
    m = S.lit(S.materials())
    m["boiler"] = mat("e_boiler", (0.062, 0.066, 0.082), rough=0.42, spec=0.5, noise=(3.0, 0.05))
    m["copper"] = mat("e_copper", (0.42, 0.17, 0.075), rough=0.32, metal=0.75, noise=(4.0, 0.05))   # 煙突の口の銅
    m["band"] = mat("e_band", (0.40, 0.27, 0.065), rough=0.4, metal=0.7)                       # ボイラーの帯（真鍮。細いので少し暗く）
    m["red"] = mat("e_red", (0.34, 0.022, 0.018), rough=0.5, spec=0.4)                         # 前の梁の面
    m["body"] = mat("e_body", PLAYER_UNDER, rough=0.5, spec=0.4)       # 会社の色1（前の面も塗る所: 水槽・動輪の覆い）
    m["cab"] = mat("e_cab", PLAYER_UNDER, rough=0.5, spec=0.4)         # 会社の色1（後ろの上の端を塗らない所: 運転室・石炭庫・炭水車）
    m["panel"] = mat("e_panel", PLAYER_UNDER, rough=0.5, spec=0.4)     # 1 段下の板（縁取りに見せる）
    m["lump"] = mat("e_lump", (0.045, 0.045, 0.05), rough=0.4, spec=0.5)                        # 石炭の山の上の、照った塊
    m["plate"] = mat("e_plate", (0.085, 0.085, 0.09), rough=0.6, noise=(4.0, 0.06))   # 歩み板の縁（台枠より少し明るい）
    return m


def start(variant, name="loco"):
    heading = V.HEADING[variant]
    front = V.FRONT_UNITS * V.M_PER_UNIT
    P = pivot(name, (heading[0] * front, heading[1] * front, -V.RAIL_WHEEL_DROP_PX / V.PX_PER_M_Z), heading)
    P.scale = (1.0, V.RAIL_WIDTH_SCALE, V.RAIL_HEIGHT_SCALE)
    return P


def finish(P, m, cap):
    """会社の色の面。cap は、後ろの面を塗らない高さ（連結の継ぎ目に色の点線を出さない。今の決まりの end_cap）"""
    # 水槽と動輪の覆いの上の縁は、横の面と同じ段にする（上の段だと、斜めの向きで明るい画素が 1 つおきに並ぶ）
    player_paint(P, {m["body"]: 0}, steps=dict(FACE_STEPS, top=FACE_STEPS["side"]))
    player_paint(P, {m["cab"]: 0, m["panel"]: -1}, end_cap=(cap, m["black"]))


def ends(P, m, L, hw):
    """前後の梁・連結器・尾灯。前の梁は赤（黒い車体の端が読めるように）"""
    for tag, sgn, x in (("f", 1, -XE), ("r", -1, -L + XE)):
        a, b = sorted((x, x - sgn * 0.28))
        box(f"beam{tag}", a, b, -hw, hw, 0.72, 1.28, m["black"], bevel=0.03, parent=P)
        c0, c1 = sorted((x + sgn * 0.025, x - sgn * 0.05))
        box(f"beamface{tag}", c0, c1, -hw + 0.07, hw - 0.07, 0.8, 1.2, m["red"], parent=P)
        h0, h1 = sorted((x + sgn * XE, x + sgn * (XE - 0.1)))
        box(f"cpl{tag}", h0, h1, -0.22, 0.22, *CPL_Z, m["dark"], bevel=0.01, parent=P)
        s0, s1 = sorted((x - sgn * 0.02, x + sgn * (XE - 0.09)))
        box(f"shank{tag}", s0, s1, -0.09, 0.09, CPL_Z[0] + 0.03, CPL_Z[1] - 0.03, m["dark"], parent=P)
    for sy in (-1, 1):
        box(f"tl{sy}", -L + XE - 0.05, -L + XE + 0.02, sy * (hw - 0.3) - 0.12, sy * (hw - 0.3) + 0.12, 0.9, 1.16, m["tail_lit"], parent=P)


def lathe(name, x, prof, m, P, n=28):
    """縦の軸の回転体（煙突など）。prof = [(半径, 高さ), ...] を下から上へ。段の間はなめらか、上下は開いたまま"""
    verts = [G(x + r * math.cos(2 * math.pi * k / n), r * math.sin(2 * math.pi * k / n) / 1.0, z) for r, z in prof for k in range(n)]
    faces = [(j * n + k, j * n + (k + 1) % n, (j + 1) * n + (k + 1) % n, (j + 1) * n + k) for j in range(len(prof) - 1) for k in range(n)]
    return mesh(name, verts, faces, m, P, smooth=range(len(faces)))


def chimney(P, m, x, z0, top, r, lip):
    """煙突: 裾の広がった黒い筒と、外へ開いた銅の口"""
    lathe("chim", x, [(r * 1.5, z0), (r * 1.12, z0 + 0.22), (r, z0 + 0.4), (r * 1.08, top - 0.3)], m["smokebox"], P)
    lathe("chimcap", x, [(r * 1.1, top - 0.32), (r * 1.2, top - 0.24), (lip, top - 0.1), (lip, top), (lip * 0.74, top)], m["copper"], P)
    cyl("chimhole", x, 0.0, top - 0.03, lip * 0.78, 0.02, "z", m["dark"], verts=24, parent=P)


def boiler(P, m, x0, x1, z, r, bands, smoke_x, smoke_r):
    """煙室（つやの無い黒）とボイラー（照りのある濃い灰）。真鍮の帯は 1px ほどの輪"""
    s0, s1 = smoke_x
    cyl("smokebox", (s0 + s1) / 2, 0.0, z, smoke_r, s0 - s1, "x", m["smokebox"], verts=40, parent=P)
    cyl("smokering", s0 + 0.02, 0.0, z, smoke_r * 0.98, 0.06, "x", m["plate"], verts=40, parent=P)
    cyl("door", s0 + 0.06, 0.0, z, smoke_r * 0.76, 0.06, "x", m["black"], verts=40, parent=P)
    cyl("doorhub", s0 + 0.1, 0.0, z, 0.1, 0.05, "x", m["steel"], verts=12, parent=P)
    box("saddle", s1 + 0.1, s0 - 0.12, -0.5, 0.5, 1.3, z - 0.2, m["smokebox"], parent=P)
    cyl("boiler", (x0 + x1) / 2, 0.0, z, r, x0 - x1, "x", m["boiler"], verts=40, parent=P)
    for k, x in enumerate(bands):
        cyl(f"band{k}", x, 0.0, z, r + 0.018, 0.13, "x", m["band"], verts=40, parent=P)


def headlamp(P, m, x, z):
    box("hlbox", x - 0.3, x, -0.19, 0.19, z, z + 0.36, m["black"], bevel=0.03, parent=P)
    box("hl", x - 0.02, x + 0.025, -0.13, 0.13, z + 0.06, z + 0.28, m["lamp_lit"], parent=P)


def drive(P, m, axles, r, spokes, crank, cylinder, mid, wheels=True):
    """両側の走り装置: 動輪・連結棒・主連棒・シリンダー。cylinder = (前, 後, 高さ, 半径)、mid は主連棒の付く動輪の番号"""
    c0, c1, cz, cr = cylinder
    face = WY + WT / 2
    for s in (-1, 1):
        for k, x in enumerate(axles):
            S.wheel(P, m, f"drv{s}{k}", x, s, r, spokes, counter=True, wy=WY)
        cy = 1.06   # 歩み板より外へ出して、光が当たるようにする（奥だと黒い穴に見えた）
        cyl(f"cyl{s}", (c0 + c1) / 2, s * cy, cz, cr, c0 - c1, "x", m["plate"], verts=24, parent=P)
        for q, x in enumerate((c0 - 0.03, c1 + 0.03)):
            cyl(f"cylr{s}{q}", x, s * cy, cz, cr + 0.03, 0.1, "x", m["black"], verts=24, parent=P)
        ya, yb = side_y(s, cy, -0.05, 0.05)
        end = c1 - 0.75
        box(f"guide{s}", end, c1, ya, yb, cz - 0.09, cz + 0.1, m["steel"], parent=P)
        ya, yb = side_y(s, face, 0.045, 0.085)
        bar(f"crod{s}", (axles[0] + crank, r), (axles[-1] + crank, r), ya, yb, m["steel"], P, t=0.15)
        ya, yb = side_y(s, face, 0.085, 0.13)
        bar(f"mrod{s}", (end + 0.1, cz), (axles[mid] + crank, r), ya, yb, m["steel"], P, t=0.16)


def scatter(k, j):
    """0 以上 1 未満の散らばった値（描くたびに同じ）"""
    v = math.sin(k * 12.9898 + j * 78.233 + 1.0) * 43758.5453
    return v - math.floor(v)


def coal(P, m, x0, x1, hw, z, rise):
    """石炭の山（凸包）。x0 が前"""
    pts = [(x, y, z) for x in (x0, x1) for y in (-hw, hw)]
    pts += [(x, y, z + rise * 0.8) for x in (x0 - 0.25, x1 + 0.2) for y in (-hw * 0.72, hw * 0.72)]
    pts += [((x0 + x1) / 2, y, z + rise) for y in (-hw * 0.35, hw * 0.35)]
    hull("coal", pts, m["coal"], P)
    for k in range(int((x0 - x1) * 9)):   # 照った塊（2〜3px）。無地の黒い箱に見えないように
        u, v = scatter(k, 0), scatter(k, 1) * 1.5 - 0.75
        r = 0.13 + 0.07 * scatter(k, 2)
        x, y, top = x1 + 0.2 + (x0 - x1 - 0.45) * u, v * hw * 0.85, z + rise * (0.98 - 0.35 * v * v - 0.3 * (2 * u - 1) ** 2)
        pts = [(x + r * (2 * scatter(k, 3 + 3 * j) - 1), y + r * 0.7 * (2 * scatter(k, 4 + 3 * j) - 1), top + r * (1.1 * scatter(k, 5 + 3 * j) - 0.6)) for j in range(9)]
        hull(f"lump{k}", pts, m["lump"], P)


def roof(P, m, x0, x1, hw, eave, rise, n=2.6):
    """運転室の丸い屋根。下に暗い縁の板"""
    box("eave", x1 + 0.01, x0 - 0.01, -hw + 0.01, hw - 0.01, eave - 0.07, eave + 0.02, m["black"], parent=P)
    extrude_roof("cabroof", roof_profile(hw, eave, rise, n), x1, x0, m["roof"], P)


def build(variant):
    P = start(variant)
    m = materials()
    ends(P, m, L, HW)
    box("frame", -L + 0.4, -0.4, -0.62, 0.62, 0.72, 1.3, m["black"], parent=P)
    box("deck", -L + 0.22, -0.22, -HW, HW, 1.28, 1.42, m["plate"], parent=P)
    box("rearframe", -L + 0.45, -7.0, -0.95, 0.95, 0.62, 1.3, m["black"], bevel=0.04, parent=P)      # 後ろの張り出しの下
    boiler(P, m, -1.7, CAB[0] + 0.02, Z, BR, (-2.35,), (-0.62, -1.72), 0.68)
    chimney(P, m, -1.17, 2.6, 4.0, 0.25, 0.4)
    S.dome("dome", -3.55, 0.4, 2.5, 3.42, m["brass"], P)
    S.dome("sand", -2.42, 0.27, 2.5, 3.05, m["boiler"], P)
    box("vbase", -5.55, -5.05, -0.2, 0.2, 2.6, 2.86, m["boiler"], bevel=0.04, parent=P)
    for k, x in enumerate((-5.42, -5.18)):
        cyl(f"valve{k}", x, 0.0, 2.98, 0.09, 0.26, "z", m["brass"], verts=12, parent=P)
    headlamp(P, m, -0.36, 1.42)

    x0, x1, yi, yo, z0, z1 = TANK
    for s in (-1, 1):
        ya, yb = sorted((s * yi, s * yo))
        box(f"tank{s}", x1, x0, ya, yb, z0, z1, m["body"], bevel=0.05, parent=P)
        ya, yb = side_y(s, yo, 0.0, 0.02)
        box(f"tpanel{s}", x1 + 0.24, x0 - 0.24, ya, yb, z0 + 0.19, z1 - 0.2, m["panel"], parent=P)
        box(f"tlid{s}", x1, x0 - 0.05, *sorted((s * yi, s * (yo - 0.05))), z1 - 0.02, z1 + 0.025, m["plate"], parent=P)   # 水槽の上は暗い板（奥の水槽の上の面が、ボイラーの向こうに色のかけらで出ないように）
        box(f"tcap{s}", x0 - 0.03, x0 + 0.012, *sorted((s * yi, s * (yo - 0.1))), z1 - 0.3, z1 + 0.02, m["plate"], parent=P)   # 水槽の前の面の上の内側も同じ
        cyl(f"filler{s}", x0 - 0.75, s * (yi + yo) / 2, z1 + 0.06, 0.15, 0.14, "z", m["plate"], verts=16, parent=P)   # 水の口
        ya, yb = side_y(s, 0.98, 0.0, 0.18)
        for k, x in enumerate((-6.75, -7.95)):
            box(f"step{s}{k}", x - 0.2, x + 0.2, ya, yb, 0.5, 0.62, m["plate"], parent=P)
            box(f"stepb{s}{k}", x - 0.18, x + 0.18, ya, yb - 0.1 if s > 0 else yb, 0.6, 1.3, m["black"], parent=P)

    c0, c1, hw, cz0, cz1 = CAB
    box("cab", c1, c0, -hw, hw, cz0, cz1, m["cab"], parent=P)
    roof(P, m, c0 + 0.24, c1 - 0.3, hw + 0.1, cz1 + 0.02, 0.3)
    for s in (-1, 1):
        ya, yb = side_y(s, hw, -0.03, 0.02)
        box(f"open{s}", c1 + 0.32, c0 - 0.42, ya, yb, 2.3, 3.02, m["dark"], bevel=0.05, parent=P)      # 横の開いた口
        ya, yb = side_y(s, hw, -0.03, 0.035)
        box(f"cdoor{s}", c1 + 0.62, c0 - 0.68, ya, yb, 1.5, 2.3, m["panel"], parent=P)                # 低い戸
        for tag, x, sg in (("f", c0, 1), ("r", c1, -1)):                                             # 前と後ろの丸窓
            cyl(f"eye{tag}{s}", x + sg * 0.02, s * 0.66, 2.86, 0.25, 0.06, "x", m["band"], verts=20, parent=P)
            cyl(f"eyeg{tag}{s}", x + sg * 0.04, s * 0.66, 2.86, 0.18, 0.06, "x", m["glass"], verts=20, parent=P)
    b0, b1, hw, bz0, bz1 = BUNK
    box("bunk", b1, b0 + 0.02, -hw, hw, bz0, bz1, m["cab"], bevel=0.05, parent=P)
    box("bunktrim", b1 - 0.015, b0, -hw - 0.02, hw + 0.02, bz1 - 0.08, bz1 + 0.03, m["black"], parent=P)
    for s in (-1, 1):
        ya, yb = side_y(s, hw, 0.0, 0.02)
        box(f"bpanel{s}", b1 + 0.2, b0 - 0.2, ya, yb, bz0 + 0.24, bz1 - 0.24, m["panel"], parent=P)
    coal(P, m, b0 - 0.06, b1 + 0.1, hw - 0.1, bz1 + 0.02, 0.36)

    drive(P, m, AXLES, R, 10, 0.27, (-1.0, -1.95, 0.78, 0.29), 1)
    finish(P, m, 2.2)
    return P
