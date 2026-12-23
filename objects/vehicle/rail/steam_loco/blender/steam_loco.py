"""蒸気機関車（pak256_steam_loco。#668 の絵を #760 で Blender に描き直す。炭水車を含む 1 両）の Blender モデル。MIT License。

tools/blender/run.py が読む（docs/blender-art.md の「モデルの決まり」）。変種は 8 方向（V.DIRECTIONS。dat の emptyimage の順）。
前（x = 0）から、煙室・ボイラー・運転室・炭水車の順（前後非対称。煙突が前）。軸の並びは 1C1（先輪 1・動輪 3・従輪 1）と、炭水車の 2 軸の台車 2 つ。
- 色は Blender にする前の PIL の絵（draw_trains.py の STEAM_*）の系統: 黒い車体（ボイラーは丸みが読める濃い灰、煙室・台枠は黒に近い灰）、真鍮の蒸気ドーム、
  赤い動輪。運転室と炭水車の車体は #817 で会社の色1 にした（旧の赤茶・青灰は会社の色に置き換わった。common.player_paint。戸は 2 段下、炭水車の側面の板は 1 段下）。連結のすき間は gap.trim_ends（車体を前後で GAP_TRIM_M ずつ短くする）。煙は別の物（pak256_smoke_steam）なので描かない。
- 外接枠は前の PIL の絵と同じ決まり（tools/test_vehicle_rail.py の check_sheet の style: steam。STEAM_ROWS の箱の外接と台車の箱の ±2px）:
  前の端の緩衝梁と炭水車の後ろの梁を全幅・床の高さ（0.9m）に、煙突の上を 4.5m に置く。車輪は STEAM_ROWS の車輪の箱の中。
夜の灯り（#963。docs/player-color.md「夜と灯りの色」）: 煙室の上の前照灯と、炭水車の後ろの梁の尾灯だけを光らせる。運転室の窓は光らせない。
モデルの座標（親のローカル。m、拡大前）: x = 前（前の端が 0、後の端が −L）、y = 右、z = 上。
"""
import math

import gap
from common import PLAYER_UNDER, box, cyl, light_mat, mat, pivot, player_paint
from vehicle_parts import bar, extrude_roof, hull, roof_profile, side_y

import vehicles as V

CELL = 512
ORIGIN_Y = 320
VARIANTS = ("s", "w", "sw", "se", "n", "e", "ne", "nw")   # V.DIRECTIONS（dat の emptyimage の順）

# 実物の大きさ（今の蒸気機関車と同じ。draw_trains.py の pak256_steam_loco の辞書）
REAL_LENGTH_M = 16.5
WIDTH_M = 2.6
HEIGHT_M = 4.5        # 煙突の上
FLOOR_M = 0.9
BOGIE_WIDTH_M = 1.9   # 外接枠の検査の決まり（辞書の bogie_width_m）。車輪はこの幅の外にも出る（STEAM_ROWS の車輪の箱の中）

L = V.length_units(REAL_LENGTH_M) * V.M_PER_UNIT   # 描く長さ 16.5m
HW = WIDTH_M / 2
XE = 0.05             # 前後の梁の、車両の端から内側への距離（連結器の頭だけが端まで出る）

# 位置（x。前の PIL の絵の STEAM_BODY の割合 × L に合わせた）
SMOKEBOX_X = (-0.35, -1.68)     # 煙室（前の面 〜 ボイラーとの継ぎ目）
CAB_X = (-8.25, -11.88)         # 運転室（STEAM_BODY の 0.50〜0.72）
TENDER_X = (-12.0, -16.2)       # 炭水車の車体（STEAM_BODY の 0.72〜1.0 の内）
BOILER_Z = 2.42                 # ボイラーの中心の高さ
BOILER_R = 0.8                  # ボイラーの半径（上 3.22m。STEAM_BODY の 3.2m）
SMOKEBOX_R = 0.86               # 煙室の半径（上 3.28m。STEAM_BODY の 3.25m）
DECK = (1.5, 1.65)              # 歩み板（縁の板を含む。0.15m ≒ 1px）
CHIMNEY_X = -1.2                # 煙突の中心（STEAM_BODY の 0.04〜0.12 の真ん中）
DOME_X = -5.1                   # 蒸気ドーム（STEAM_BODY の 0.26〜0.36 の真ん中）
SAND_X = -3.2                   # 砂箱
VALVE_X = -6.85                 # 安全弁

# 車輪（y は中心。厚み WT。外の面 0.95m は STEAM_ROWS の車輪の箱 0.78〜1.14m の中）
WY = 0.88
WT = 0.14
DRIVER_R = 0.76                 # 動輪（直径 1.52m）
DRIVERS = (-4.3, -5.95, -7.6)   # 動輪 3 軸（軸距 1.65m）
LEAD = (-2.6, 0.45, 1.0)        # 先輪（x, 半径, 横の中心）。外接の下端（STEAM_ROWS の先輪の箱 0.1〜0.18・横 0.88〜0.94）に届くよう、前へ・外へ寄せる
TRAIL = (-9.45, 0.5)            # 従輪（運転室の下）
TENDER_AXLES = (-12.55, -13.55, -14.95, -15.95)   # 炭水車の 2 軸の台車 2 つ
TENDER_R = 0.4
CRANK = 0.36                    # クランクの半径（主連棒・連結棒の付く点。前の水平の位置）
CYL = (-1.35, -2.5, 1.0, 1.12, 0.3)   # シリンダー（x 前・後、横の中心、高さの中心、半径）


def materials():
    m = {}
    # ボイラー: 黒い塗りだが真っ黒に潰さず、丸みの陰と照りが読める濃い灰（前の PIL の絵の STEAM_BOILER (84,88,100) の系統）
    m["boiler"] = mat("st_boiler", (0.06, 0.064, 0.086), rough=0.5, spec=0.4, noise=(3.0, 0.05))
    m["black"] = mat("st_black", (0.03, 0.03, 0.034), rough=0.6, noise=(4.0, 0.08))          # 煙室・台枠・梁・歩み板（STEAM_BLACK (44,44,50)）
    m["smokebox"] = mat("st_smokebox", (0.028, 0.028, 0.03), rough=0.7, noise=(5.0, 0.1), bump=(40, 0.05))   # 煙室（つやの無い黒灰）
    m["brass"] = mat("st_brass", (0.56, 0.37, 0.07), rough=0.35, metal=0.8, noise=(4.0, 0.05))   # 真鍮（STEAM_BRASS (176,142,64)）
    m["cab"] = mat("st_cab", PLAYER_UNDER, rough=0.5, spec=0.35)   # 運転室は会社の色1 の面（末尾の player_paint で面の向きごとの段に替える。ここの色は下に描く灰。#817）
    m["cab_d"] = mat("st_cab_d", PLAYER_UNDER, rough=0.5, spec=0.35)   # 運転室の戸（会社の色1 の、車体より 2 段下の面。#817）
    m["roof"] = mat("st_roof", (0.042, 0.042, 0.05), rough=0.6, noise=(3.0, 0.06))          # 運転室の屋根（(60,60,68)）
    m["tender"] = mat("st_tender", PLAYER_UNDER, rough=0.5, spec=0.45)   # 炭水車は会社の色1 の面（#817）
    m["tender_d"] = mat("st_tender_d", PLAYER_UNDER, rough=0.5, spec=0.45)   # 炭水車の側面の板（会社の色1 の、車体より 1 段下の面。#817）
    m["coal"] = mat("st_coal", (0.012, 0.012, 0.013), rough=0.45, spec=0.35, bump=(9, 1.0), noise=(7.0, 0.6))   # 石炭（塊の照り）
    m["wheel"] = mat("st_wheel", (0.52, 0.02, 0.016), rough=0.5, spec=0.5, noise=(5.0, 0.05))   # 動輪の縁・輻・心（STEAM_WHEEL (170,40,36)）
    m["wdark"] = mat("st_wdark", (0.018, 0.018, 0.02), rough=0.7)                           # 輻の間（奥の暗がり）
    m["steel"] = mat("st_steel", (0.50, 0.50, 0.52), rough=0.35, metal=0.85)                # 主連棒・連結棒・滑り棒
    m["dark"] = mat("st_dark", (0.015, 0.015, 0.017), rough=0.7)                            # 窓の穴・煙突の口
    m["glass"] = mat("st_glass", (0.025, 0.04, 0.055), rough=0.12, spec=0.25)
    m["lamp"] = mat("st_lamp", (0.72, 0.70, 0.60), rough=0.25, spec=0.6)                    # 前照灯（淡い面。光る方は lit）
    return m


def lit(m):
    """夜に灯る灯（tools/lights.py。#963）。元の材質も残し、光らせる部品だけに *_lit を使う。
    尾灯は元の形に無かったので、光る面だけを後ろの端に足す。"""
    tail = mat("st_tail", (0.30, 0.03, 0.025), rough=0.3, spec=0.5)
    return dict(m, lamp_lit=light_mat(m["lamp"], "lamp"), tail_lit=light_mat(tail, "tail"))


def dome(name, x, r, z0, top, m, P):
    """ボイラーの上の丸いドーム（凸包）。下は z0（ボイラーに埋める）、上は top"""
    pts = []
    for k in range(16):
        a = 2 * math.pi * k / 16
        for z in (z0, top - r * 0.6):
            pts.append((x + r * math.cos(a), r * math.sin(a), z))
        for j in (1, 2, 3):
            t = math.pi / 2 * j / 4
            pts.append((x + r * math.cos(t) * math.cos(a), r * math.cos(t) * math.sin(a), top - r * 0.6 + r * 0.6 * math.sin(t)))
    pts.append((x, 0.0, top))
    return hull(name, pts, m, P, smooth=True)


def wheel(P, m, name, x, s, r, spokes, counter=False, wy=None):
    """側面 s の車輪 1 つ（横の中心 wy。省くと WY）: 赤い縁（全面の円盤）の外の面に、暗い奥・赤い輻・心。動輪は釣り合いおもり（赤い弓形）も"""
    wy = WY if wy is None else wy
    cyl(f"{name}t", x, s * wy, r, r, WT, "y", m["wheel"], verts=32, parent=P)
    face = wy + WT / 2
    ya, yb = side_y(s, face, 0.005, 0.025)
    cyl(f"{name}d", x, (ya + yb) / 2, r, r * 0.8, yb - ya, "y", m["wdark"], verts=32, parent=P)
    ya, yb = side_y(s, face, 0.005, 0.035)
    ri = r * 0.82
    for k in range(spokes):
        a = 2 * math.pi * (k + 0.5) / spokes
        bar(f"{name}s{k}", (x, r), (x + ri * math.cos(a), r + ri * math.sin(a)), ya, yb, m["wheel"], P, t=0.1)
    ya, yb = side_y(s, face, 0.005, 0.045)
    cyl(f"{name}h", x, (ya + yb) / 2, r, r * 0.2, yb - ya, "y", m["wheel"], verts=16, parent=P)
    if counter:   # 釣り合いおもり: クランク（前）と反対の後ろ側の弓形
        pts = []
        for k in range(9):
            a = math.radians(140 + 80 * k / 8)
            for y in (ya, yb - 0.005):
                pts.append((x + ri * math.cos(a), y, r + ri * math.sin(a)))
        hull(f"{name}c", pts, m["wheel"], P)


def build(variant):
    heading = V.HEADING[variant]
    front = V.FRONT_UNITS * V.M_PER_UNIT
    drop = V.RAIL_WHEEL_DROP_PX / V.PX_PER_M_Z
    P = pivot("steam", (heading[0] * front, heading[1] * front, -drop), heading)
    P.scale = (1.0, V.RAIL_WIDTH_SCALE, V.RAIL_HEIGHT_SCALE)
    m = lit(materials())

    # ---- 台枠・梁・歩み板 ----
    box("frame", SMOKEBOX_X[0], TENDER_X[0] + 0.05, -0.55, 0.55, 0.9, DECK[0], m["black"], parent=P)   # 機関車の板台枠（動輪の内）
    box("beamf", -0.35, -XE, -HW + 0.02, HW - 0.02, 0.75, 1.45, m["black"], bevel=0.03, parent=P)      # 前の緩衝梁（全幅。下を 0.75m まで下げ、s・e の外接の下端（先輪の箱の前の角）に届かせる）
    box("cplf", -XE - 0.1, 0.0, -0.22, 0.22, 0.98, 1.16, m["dark"], bevel=0.01, parent=P)              # 連結器
    box("deck", SMOKEBOX_X[0] - 0.01, CAB_X[0] - 0.01, -1.2, 1.2, DECK[0], DECK[1], m["black"], parent=P)   # 歩み板（動輪の上）
    box("tframe", TENDER_X[0], TENDER_X[1], -1.03, 1.03, 0.72, 1.25, m["black"], parent=P)              # 炭水車の台枠（胴の下に通し、台車の側枠とつなぐ）
    box("fall", TENDER_X[0] + 0.04, CAB_X[1] - 0.04, -0.9, 0.9, 0.9, 2.2, m["black"], parent=P)         # 運転室と炭水車の間の渡り板・連結（すき間を埋める）
    box("cabframe", CAB_X[0] + 0.3, CAB_X[1] - 0.02, -0.98, 0.98, 0.95, 1.32, m["black"], parent=P)     # 運転室の下の台枠（従輪の上を隠してつなぐ）
    box("trailbox", TRAIL[0] - 0.7, TRAIL[0] + 0.7, -1.04, 1.04, 0.62, 1.0, m["black"], bevel=0.03, parent=P)   # 従台車の枠（外側）
    box("frontframe", SMOKEBOX_X[0] - 0.01, -3.4, -0.92, 0.92, 0.82, DECK[0], m["black"], parent=P)     # 前の台枠（先輪・シリンダーの奥）
    box("leadbox", LEAD[0] - 0.6, LEAD[0] + 0.6, -1.15, 1.15, 0.66, 0.84, m["black"], bevel=0.03, parent=P)   # 先台車の枠（先輪の上を隠してつなぐ）
    box("beamr", -L + XE, TENDER_X[1] + 0.01, -HW + 0.02, HW - 0.02, 0.9, 1.4, m["black"], bevel=0.03, parent=P)   # 後ろの梁（全幅）
    for sy in (-1, 1):   # 尾灯 2 つ（後ろの梁の左右。約 2px 角。#963）
        box(f"tl{sy}", -L + XE - 0.03, -L + XE + 0.01, sy * 0.73 - 0.12, sy * 0.73 + 0.12, 1.1, 1.36, m["tail_lit"], parent=P)
    box("cplr", -L, -L + XE + 0.1, -0.22, 0.22, 0.98, 1.16, m["dark"], bevel=0.01, parent=P)

    # ---- 煙室・ボイラー・上の物 ----
    sx0, sx1 = SMOKEBOX_X
    cyl("smokebox", (sx0 + sx1) / 2, 0.0, BOILER_Z, SMOKEBOX_R, sx0 - sx1, "x", m["smokebox"], verts=40, parent=P)
    box("saddle", sx1 + 0.1, sx0 - 0.15, -0.6, 0.6, DECK[1] - 0.02, BOILER_Z - 0.3, m["smokebox"], parent=P)   # 煙室の下の台
    cyl("door", sx0 + 0.02, 0.0, BOILER_Z - 0.04, 0.7, 0.05, "x", m["black"], verts=40, parent=P)            # 煙室の戸（少し照る黒）
    cyl("doorhub", sx0 + 0.06, 0.0, BOILER_Z - 0.04, 0.12, 0.04, "x", m["smokebox"], verts=12, parent=P)     # 戸の真ん中の締め金（暗く。明るい点にしない）
    box("numplate", sx0 + 0.035, sx0 + 0.07, -0.24, 0.24, BOILER_Z - 0.56, BOILER_Z - 0.34, m["brass"], parent=P)   # 数字板
    box("hlbox", sx0 - 0.42, sx0 - 0.02, -0.2, 0.2, 3.12, 3.46, m["black"], bevel=0.03, parent=P)            # 前照灯（暗い箱）
    box("hl", sx0 - 0.04, sx0 + 0.0, -0.13, 0.13, 3.18, 3.4, m["lamp_lit"], parent=P)                        # 前照灯の面（夜の灯り。#963）
    bx0, bx1 = sx1 + 0.02, CAB_X[0] - 0.02
    cyl("boiler", (bx0 + bx1) / 2, 0.0, BOILER_Z, BOILER_R, bx0 - bx1, "x", m["boiler"], verts=40, parent=P)
    # 煙突（黒い筒 + 上の縁 + 暗い口）
    cyl("chimney", CHIMNEY_X, 0.0, (3.0 + 4.32) / 2, 0.33, 1.32, "z", m["smokebox"], verts=24, parent=P)
    cyl("chimlip", CHIMNEY_X, 0.0, 4.41, 0.4, 0.18, "z", m["smokebox"], verts=24, parent=P)
    cyl("chimhole", CHIMNEY_X, 0.0, HEIGHT_M - 0.005, 0.29, 0.02, "z", m["dark"], verts=24, parent=P)
    # 砂箱（ボイラーの色の丸いドーム）・蒸気ドーム（真鍮）・安全弁（真鍮の小さな筒 2 つ）
    dome("sand", SAND_X, 0.36, 2.9, 3.62, m["boiler"], P)
    dome("dome", DOME_X, 0.42, 2.9, 3.85, m["brass"], P)
    box("valvebase", VALVE_X - 0.28, VALVE_X + 0.28, -0.2, 0.2, 3.0, 3.3, m["boiler"], bevel=0.04, parent=P)
    for k, dx in enumerate((-0.13, 0.13)):
        cyl(f"valve{k}", VALVE_X + dx, 0.0, 3.4, 0.1, 0.24, "z", m["brass"], verts=12, parent=P)

    # ---- 運転室 ----
    cx0, cx1 = CAB_X
    box("cab", cx1, cx0, -1.09, 1.09, 1.3, 3.7, m["cab"], parent=P)
    # 屋根: 低い弧（肩 3.78m → 頂 3.9m）。肩を下げすぎると se の上端（屋根の後ろの角 3.9m）が足りない。下に屋根の色の縁の板（軒）
    box("cabeave", cx1 - 0.33, cx0 + 0.33, -1.17, 1.17, 3.66, 3.79, m["roof"], parent=P)
    extrude_roof("cabroof", roof_profile(1.17, 3.78, 0.12, 4.0), cx1 - 0.33, cx0 + 0.33, m["roof"], P)
    for sy in (-1, 1):   # 前の面の小窓（ボイラーの肩の両脇）
        ya, yb = sorted((sy * 0.6, sy * 0.98))
        box(f"cfw{sy}", cx0 - 0.07, cx0, ya, yb, 2.95, 3.45, m["dark"], parent=P)
    for s in (-1, 1):
        for k, (xa, xb) in enumerate(((-8.55, -9.45), (-9.75, -10.65))):   # 側窓 2 枚
            ya, yb = side_y(s, 1.09, -0.03, 0.02)
            box(f"cw{s}{k}", xb, xa, ya, yb, 2.5, 3.35, m["dark"], bevel=0.02, parent=P)
            ya, yb = side_y(s, 1.09, -0.03, 0.025)
            box(f"cwg{s}{k}", xb + 0.07, xa - 0.07, ya, yb, 2.57, 3.28, m["glass"], parent=P)
        ya, yb = side_y(s, 1.09, -0.03, 0.02)   # 後ろの出入口（運転室の後ろの端の暗い縦の口）
        box(f"cdoor{s}", cx1 + 0.12, cx1 + 0.62, ya, yb, 1.4, 3.2, m["dark"], parent=P)
        ya, yb = side_y(s, 1.09, 0.0, 0.025)   # 運転室の戸（窓と後ろの出入口の間。車体より 2 段下の面。#817）
        box(f"cdr{s}", cx1 + 0.72, cx1 + 1.2, ya, yb, 1.45, 3.3, m["cab_d"], parent=P)

    # ---- 炭水車 ----
    tx0, tx1 = TENDER_X
    box("tender", tx1, tx0, -1.04, 1.04, 1.22, 2.3, m["tender"], bevel=0.04, parent=P)
    for s in (-1, 1):   # 炭水車の側面の板（車体より 1 段下の面。面の境を見せる。#817）
        ya, yb = side_y(s, 1.04, 0.0, 0.02)
        box(f"tpanel{s}", tx1 + 0.4, tx0 - 0.4, ya, yb, 1.5, 2.05, m["tender_d"], parent=P)
    box("trim", tx1 - 0.01, tx0 + 0.01, -1.06, 1.06, 2.22, 2.34, m["black"], parent=P)   # 上の縁（0.12m ≒ 1px。車体と屋根の境を締める）
    # 石炭の山（凸包）: 前は縁から斜めに盛り、後ろは縁の内いっぱいに 2.75m まで（外接の上端 s・e・se は STEAM_ROWS の石炭の箱の後ろの上の角で決まる）
    pts = [(x, y, 2.3) for x in (tx0 - 0.12, tx1 + 0.1) for y in (-0.95, 0.95)]
    pts += [(x, y, 2.75) for x in (tx0 - 0.9, tx1 + 0.15) for y in (-0.82, 0.82)]
    pts += [(tx0 - 0.4, y, 2.6) for y in (-0.6, 0.6)]
    hull("coal", pts, m["coal"], P)

    # ---- 走り装置（両側） ----
    for s in (-1, 1):
        # シリンダー（黒い筒）と滑り棒（鋼）・ピストン棒
        c0, c1, cy, cz, cr = CYL
        cyl(f"cyl{s}", (c0 + c1) / 2, s * cy, cz, cr, c0 - c1, "x", m["black"], verts=24, parent=P)
        ya, yb = side_y(s, cy, -0.05, 0.05)
        box(f"guide{s}", -3.45, c1, ya, yb, cz - 0.1, cz + 0.12, m["steel"], parent=P)
        # 先輪・動輪・従輪
        wheel(P, m, f"lead{s}", LEAD[0], s, LEAD[1], 8, wy=LEAD[2])
        for k, x in enumerate(DRIVERS):
            wheel(P, m, f"drv{s}{k}", x, s, DRIVER_R, 12, counter=True)
        wheel(P, m, f"trail{s}", TRAIL[0], s, TRAIL[1], 10)
        # 連結棒（動輪 3 つのクランクを結ぶ）と主連棒（滑り棒の端 → 真ん中の動輪のクランク）
        face = WY + WT / 2
        ya, yb = side_y(s, face, 0.045, 0.085)
        bar(f"crod{s}", (DRIVERS[0] + CRANK, DRIVER_R), (DRIVERS[2] + CRANK, DRIVER_R), ya, yb, m["steel"], P, t=0.16)
        ya, yb = side_y(s, face, 0.085, 0.13)
        bar(f"mrod{s}", (-3.3, CYL[3]), (DRIVERS[1] + CRANK, DRIVER_R), ya, yb, m["steel"], P, t=0.18)
        # 炭水車の台車（灰の側枠）と車輪
        for c in ((TENDER_AXLES[0] + TENDER_AXLES[1]) / 2, (TENDER_AXLES[2] + TENDER_AXLES[3]) / 2):
            ya, yb = side_y(s, face, 0.04, 0.12)
            box(f"tb{s}{c}", c - 0.95, c + 0.95, ya, yb, 0.32, 0.8, m["black"], bevel=0.04, parent=P)
        for k, x in enumerate(TENDER_AXLES):
            wheel(P, m, f"tw{s}{k}", x, s, TENDER_R, 8)
    gap.trim_ends(P, L, heads=("cpl",), beams=("beam",))   # 連結のすき間（#817）。車体を前後で GAP_TRIM_M ずつ短くする
    player_paint(P, {m["cab"]: 0, m["cab_d"]: -2, m["tender"]: 0, m["tender_d"]: -1}, end_cap=(0.5, m["black"]))
    return P
