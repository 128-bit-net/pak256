"""狭軌のディーゼル機関車 2 形（pak256_narrow_diesel_loco_1970。#1804）の Blender モデル。MIT License。

tools/blender/run.py が読む（docs/blender-art.md の「モデルの決まり」）。変種は 8 方向（V.DIRECTIONS。dat の emptyimage の順）。
6.6m の凸形の機関車。真ん中に高い運転室、前後に一段低いボンネット（前に灰色の吸気口と排気筒、後ろに機器の箱）、2 軸。
寸法は objects/vehicle/narrow/draw_narrow.py の pak256_narrow_diesel_loco_1970 と同じ値。屋根の部品は tools/blender/roof_parts.py。
車体は会社の色1（末尾の player_paint）、屋根・裾は灰。連結のすき間は gap.trim_ends。
前の世代（全高 2.8m の箱形）より軽く見えないよう、ボンネットは幅 1.56m・上面 1.94m まで大きくし、運転室との段は残す。
夜の灯りは、前の端の前照灯と、後ろの端の緩衝梁の尾灯だけ。
モデルの座標（親のローカル。m、拡大前）: x = 前（前の端が 0、後の端が −L）、y = 右、z = 上。
"""
import gap
from common import FACE_STEPS, PLAYER_UNDER, box, cyl, light_mat, mat, pivot, player_paint
from roof_parts import FANBOX, ROOF, VENT, disc, hold
from vehicle_parts import side_y

import vehicles as V

CELL = 512
ORIGIN_Y = 320
VARIANTS = ("s", "w", "sw", "se", "n", "e", "ne", "nw")   # V.DIRECTIONS（dat の emptyimage の順）

# 実物の大きさ（draw_narrow.py の表と同じ）
REAL_LENGTH_M = 6.6
WIDTH_M = 1.8
HEIGHT_M = 2.8
FLOOR_M = 0.6                  # 床の高さ（表の値）
BOGIE_WIDTH_M = 1.2            # 台車の幅（表の値）

L = V.length_units(REAL_LENGTH_M) * V.M_PER_UNIT   # 描く長さ 6.6m（length 4）
HW, H = WIDTH_M / 2, HEIGHT_M
DECK = 0.9             # 歩み板の上面
HOOD_X = 0.17          # ボンネットの端面の、車両の端からの距離
HOOD_HW = 0.78         # ボンネットの幅の半分（運転室は 0.85）
HOOD_TOP = 1.94        # ボンネットの上面
WIN_LOW = 2.0          # 運転室の前後の窓の下端（ボンネットのすぐ上）
INTAKE_X, INTAKE_HW = (-1.45, -0.7), 0.34   # 前のボンネットの吸気口（後ろの箱と同じ灰の平らな板。暗い丸のファンは、明るい青の上の黒いしみに見えた）
EXH_X, EXH_Y, EXH_H = (-2.0, -1.75), (0.5, 0.76), 0.14   # 排気筒（運転室の前の右の角。吸気口から離す。運転室に付けるか高くすると se で窓に重なる）
GREY = (0.55, 0.55, 0.53)      # 裾の淡い灰


def mats():
    m = {}
    for k in ("body", "body_d", "grille", "slat"):
        m[k] = mat("nl70_" + k, PLAYER_UNDER, rough=0.45, spec=0.5)
    m["roof"] = mat("nl70_roof", ROOF, rough=0.7, spec=0.3)
    m["fanbox"] = mat("nl70_fanbox", FANBOX, rough=0.6, spec=0.3)
    m["vent"] = mat("nl70_vent", VENT, rough=0.6, spec=0.3)
    m["grey"] = mat("nl70_grey", GREY, rough=0.5)
    m["deck"] = mat("nl70_deck", (0.10, 0.10, 0.105), rough=0.6)
    m["yellow"] = mat("nl70_yellow", (0.75, 0.55, 0.02), rough=0.45)
    m["beam"] = mat("nl70_beam", (0.06, 0.06, 0.065), rough=0.6)
    m["glass"] = mat("nl70_glass", (0.025, 0.04, 0.055), rough=0.12, spec=0.25)
    m["exh"] = mat("nl70_exh", (0.26, 0.254, 0.249), rough=0.7)   # 黒だと正面で窓の下の汚れに見える
    m["dark"] = mat("nl70_dark", (0.02, 0.02, 0.022), rough=0.7)
    m["steel"] = mat("nl70_steel", (0.45, 0.46, 0.48), rough=0.45, metal=0.9)
    m["lamp"] = mat("nl70_lamp", (0.72, 0.70, 0.60), rough=0.25, spec=0.6)
    m["bogie"] = mat("nl70_bogie", (0.14, 0.14, 0.145), rough=0.6)
    m["tank"] = mat("nl70_tank", (0.05, 0.05, 0.055), rough=0.6)
    tail = mat("nl70_tail", (0.30, 0.03, 0.025), rough=0.3, spec=0.5)
    return dict(m, lamp_lit=light_mat(m["lamp"], "lamp"), tail_lit=light_mat(tail, "tail"))


def root(variant):
    h = V.HEADING[variant]
    front = V.FRONT_UNITS * V.M_PER_UNIT
    P = pivot("nl70", (h[0] * front, h[1] * front, -V.RAIL_WHEEL_DROP_PX / V.PX_PER_M_Z), h)
    P.scale = (1.0, V.RAIL_WIDTH_SCALE, V.RAIL_HEIGHT_SCALE)
    return P


def wheels(P, m, axles, r, y=0.5, fy=(0.56, 0.68), ext=0.5):
    """側枠 1 枚・軸箱・車輪。axles は 1 組の軸の x（前から）。"""
    t = f"{axles[0]:.2f}"
    for s in (-1, 1):
        ya, yb = side_y(s, fy[0], 0.0, fy[1] - fy[0])
        box(f"sf{t}{s}", min(axles) - ext, max(axles) + ext, ya, yb, r - 0.02, r + 0.24, m["bogie"], bevel=0.04, parent=P)
        for ax in axles:
            ya, yb = side_y(s, fy[1], -0.03, 0.02)
            box(f"ab{ax:.2f}{s}", ax - 0.17, ax + 0.17, ya, yb, r - 0.2, r + 0.16, m["bogie"], bevel=0.03, parent=P)
            cyl(f"wh{ax:.2f}{s}", ax, s * y, r, r, 0.12, "y", m["steel"], verts=24, parent=P)
            cyl(f"whh{ax:.2f}{s}", ax, s * (y + 0.07), r, r * 0.55, 0.03, "y", m["dark"], verts=16, parent=P)


def panel(P, name, s, e, x0, x1, z0, z1, off, m, bevel=0.0):
    """側面 s（外面 e）に貼る板。"""
    ya, yb = side_y(s, e, -0.02, off)
    return box(name, min(x0, x1), max(x0, x1), ya, yb, z0, z1, m, bevel=bevel, parent=P)


def endbox(P, name, x, sgn, y0, y1, z0, z1, off, m, back=-0.02, bevel=0.0):
    """端の面 x（外の向き sgn）に貼る板。"""
    xa, xb = sorted((x + sgn * back, x + sgn * off))
    return box(name, xa, xb, min(y0, y1), max(y0, y1), z0, z1, m, bevel=bevel, parent=P)


def loco_frame(P, m):
    """台枠・歩み板・緩衝梁・2 軸・連結器・尾灯（今の狭軌の機関車と同じ決まり）。"""
    box("frame", -L + 0.1, -0.1, -HW + 0.1, HW - 0.1, 0.55, 0.74, m["tank"], parent=P)
    box("sill", -L + 0.12, -0.12, -HW, HW, 0.7, DECK - 0.03, m["grey"], bevel=0.02, parent=P)
    box("deck", -L + 0.14, -0.14, -HW + 0.02, HW - 0.02, DECK - 0.05, DECK, m["deck"], parent=P)
    box("tank", -3.85, -2.75, -0.62, 0.62, 0.22, 0.56, m["tank"], bevel=0.05, parent=P)
    wheels(P, m, (-1.95, -L + 1.95), 0.36)
    for end, sgn in ((-0.15, 1), (-L + 0.15, -1)):
        endbox(P, f"beam{sgn}", end, sgn, -HW + 0.02, HW - 0.02, 0.42, 0.86, 0.12, m["beam"], back=-0.3, bevel=0.04)
        endbox(P, f"cph{sgn}", end, sgn, -0.2, 0.2, 0.5, 0.66, 0.14, m["dark"], back=0.06)
        if sgn < 0:
            for sy in (-1, 1):
                endbox(P, f"tl{sy}", end, sgn, sy * 0.6 - 0.12, sy * 0.6 + 0.12, 0.54, 0.79, 0.14, m["tail_lit"], back=0.1)


def hood(P, m, name, x0, x1, hw, top, outer, louvre):
    """運転室より低いボンネット。outer は端の面の向き（+1 前・−1 後ろ）、louvre は側面のよろい戸の x の範囲の並び。"""
    box(name, x0, x1, -hw, hw, DECK - 0.03, top, m["body"], bevel=0.1, seg=3, parent=P)
    for s in (-1, 1):
        for i, (a, b) in enumerate(louvre):
            a, b = hold(L, a, b)
            z0, z1 = DECK + 0.17, top - 0.16
            panel(P, f"lv{name}{i}{s}", s, hw, a, b, z0, z1, 0.02, m["grille"])
            zc = (z0 + z1) / 2
            panel(P, f"sl{name}{i}{s}", s, hw, a + 0.12, b - 0.12, zc - 0.2, zc + 0.2, 0.035, m["slat"])
    x = x1 if outer > 0 else x0
    endbox(P, f"warn{name}", x, outer, -hw + 0.06, hw - 0.06, DECK + 0.02, DECK + 0.28, 0.02, m["yellow"])
    # 前照灯は真ん中に 1 つ（今の狭軌の機関車と同じ。2 つ並べると小さな面が点に散った）
    endbox(P, f"hlh{name}", x, outer, -0.26, 0.26, top - 0.52, top - 0.1, 0.018, m["dark"])
    endbox(P, f"hl{name}", x, outer, -0.16, 0.16, top - 0.44, top - 0.18, 0.027, m["lamp_lit"] if outer > 0 else m["lamp"])


def cab(P, m, x0, x1, top, low_front, low_rear, windows):
    """運転室。low_front / low_rear は前・後ろの窓の下端（ボンネットの上）。windows は側窓の (x0, x1, 戸か)。"""
    hw = HW - 0.05
    box("cab", x0, x1, -hw, hw, DECK - 0.02, top - 0.12, m["body"], bevel=0.06, parent=P)
    box("cabroof", x0 - 0.1, x1 + 0.1, -hw - 0.05, hw + 0.05, top - 0.17, top, m["roof"], bevel=0.06, seg=3, parent=P)
    wz = top - 0.24
    # 真ん中をまたぐ運転室は trim_ends で動かない。窓だけが寄って車体に沈まないよう、先に戻しておく
    d = gap.GAP_TRIM_M if x0 < -L / 2 < x1 else 0.0
    for s in (-1, 1):
        for i, (a, b, door) in enumerate(windows):
            if d:
                a, b = hold(L, a, b)
            if door:
                panel(P, f"cdo{i}{s}", s, hw, a, b, DECK + 0.03, wz, 0.02, m["body_d"])
                a, b = a + 0.1, b - 0.1
            panel(P, f"cw{i}{s}", s, hw, a, b, 1.72, wz, 0.03, m["dark"])
            panel(P, f"cwg{i}{s}", s, hw, a + 0.06, b - 0.06, 1.78, wz - 0.05, 0.04, m["glass"])
    for x, sgn, lo in ((x1 + d, 1, low_front), (x0 - d, -1, low_rear)):
        for sy in (-1, 1):
            ya, yb = sorted((sy * 0.1, sy * (hw - 0.1)))
            endbox(P, f"ws{sgn}{sy}", x, sgn, ya, yb, lo, wz, 0.022, m["dark"])
            endbox(P, f"wsg{sgn}{sy}", x, sgn, ya + 0.05, yb - 0.05, lo + 0.06, wz - 0.05, 0.03, m["glass"])


def build(variant):
    P, m = root(variant), mats()
    loco_frame(P, m)
    hw, top = HOOD_HW, HOOD_TOP
    hood(P, m, "hoodf", -2.7, -HOOD_X, hw, top, 1, ((-2.15, -0.5),))
    hood(P, m, "hoodr", -L + HOOD_X, -L + 2.7, hw, top, -1, ((-L + 0.5, -L + 2.15),))
    c = -L / 2
    cab(P, m, c - 0.95, c + 0.95, H, WIN_LOW, WIN_LOW, ((c - 0.82, c - 0.1, False), (c + 0.06, c + 0.84, True)))
    xa, xb = hold(L, *INTAKE_X)
    box("intake", xa, xb, -INTAKE_HW, INTAKE_HW, top - 0.03, top + 0.06, m["fanbox"], bevel=0.03, parent=P)
    # 排気筒: 運転室の前の右の角に寄せた低い筒。正面（se・nw）で運転室の窓に重ならない高さにする
    xa, xb = hold(L, *EXH_X)
    box("exh", xa, xb, *EXH_Y, top - 0.03, top + EXH_H, m["exh"], parent=P)
    xa, xb = hold(L, -L + 0.55, -L + 2.05)
    box("rbox", xa, xb, -0.5, 0.5, top - 0.03, top + 0.1, m["fanbox"], bevel=0.04, parent=P)
    disc(P, L, "cvent", c, 0.34, H - 0.04, H + 0.1, m["vent"])
    gap.trim_ends(P, L)   # 連結のすき間
    # ボンネットの上の面は広いので、明るい段（6）でなく前面と同じ段（5）にして、軽く見せない
    player_paint(P, {m["body"]: 0, m["body_d"]: -2}, steps=dict(FACE_STEPS, top=5))
    player_paint(P, {m["grille"]: -1, m["slat"]: -2}, steps={c: 4 for c in FACE_STEPS})
    return P
