"""広軌の水素の機関車（pak256_wide_hydrogen_loco。#1771。2035 年）の Blender モデル。MIT License。

tools/blender/run.py が読む（docs/blender-art.md の「モデルの決まり」）。変種は 8 方向（V.DIRECTIONS。dat の emptyimage の順）。
ディーゼル 3 形と輪郭で見分ける:
- 低い屋根に、淡い銀の円筒タンクを 2 列 × 2 組。両脇に会社の色の低い覆いを通し、タンクの下の方を隠して車体の一部に見せる。
- 前は、窓が大きく寝た流線形寄りの運転室。通風格子・ファン・煙突は無い。側面は縦の細い継ぎ目だけ。
会社の色1 は側面（覆いも）と前面・後面。夜の灯りは前の前照灯と後ろの尾灯だけ（3 形と同じ）。
モデルの座標（親のローカル。m、拡大前）: x = 前（前の端が 0、後の端が −L）、y = 右、z = 上。
"""
import gap
from common import box, pivot, player_paint
from hydrogen_parts import Nose, cell_module, gear, materials, radii, rear_lamps, saddle, seams, tank, tank_cowl
from vehicle_parts import hull, side_y

import vehicles as V

CELL = 512
ORIGIN_Y = 320
VARIANTS = ("s", "w", "sw", "se", "n", "e", "ne", "nw")

REAL_LENGTH_M = 16.5
WIDTH_M = 2.78
HEIGHT_M = 5.0             # タンクの頂（描く高さ 6.0m）
BOGIE_WIDTH_M = 2.3
FLOOR_M = 1.1

L = V.length_units(REAL_LENGTH_M) * V.M_PER_UNIT
HW = WIDTH_M / 2
BW = HW - 0.05
XE = 0.2
BODY_Z = 1.2
BAND = (1.34, 1.8)
ROOF_Z = 3.72              # 機関室の屋根
CAB_Z = 4.12               # 運転室の屋根
CAB_BACK = -4.5
NOSE = Nose(BW, ((BODY_Z, -0.3), (1.9, -XE), (2.34, -XE), (2.52, -0.4), (CAB_Z - 0.1, -2.0)), corner=0.42, power=7.0)
TANK_R = 0.8               # 描く大きさの半径
TANK_Y = 0.615
COWL_Z = 4.25              # タンクの脇の覆いの上（タンクの高さの約 4 割）
SEAMS = (-5.9, -8.0, -10.1, -12.2, -14.3)   # 側面の縦の継ぎ目
TANKS = ((-9.35, -5.0), (-14.15, -9.8))   # 前の組・後ろの組（x）


def cab(P, m):
    NOSE.solid("cab", CAB_BACK, m["body"], P)
    zt = CAB_Z - 0.1
    low = [(NOSE.x(y, zt) + 0.06, y) for y in NOSE.columns()] + [(CAB_BACK, -BW - 0.004), (CAB_BACK, BW + 0.004)]
    hull("cabroof", [(x, y, zt - 0.02) for x, y in low] + [(x - (0.16 if x > -3 else 0.0), y * 0.93, CAB_Z) for x, y in low], m["roof"], P)
    # 1 枚に見える大きな前の窓（寝た面の全体）。下に細い前照灯
    NOSE.panel("ws", -BW * 0.93, BW * 0.93, 2.62, zt - 0.16, m["glass"], P)
    for s in (-1, 1):
        a, b = sorted((s * 0.3, s * 0.82))
        NOSE.panel(f"hlh{s}", a, b, 1.95, 2.4, m["dark"], P, off=0.008)
        a, b = sorted((s * 0.38, s * 0.74))
        NOSE.panel(f"hl{s}", a, b, 2.03, 2.31, m["lamp_lit"], P, off=0.012)
        # 側窓: 前の縁が前面と同じ傾き。後ろに乗務員の戸
        za, zb = 2.68, zt - 0.2
        q = [(NOSE.x(BW, za) - 0.3, za), (NOSE.x(BW, zb) - 0.2, zb), (-3.0, zb), (-3.0, za)]
        hull(f"cw{s}", [(x, y, z) for x, z in q for y in side_y(s, BW, -0.02, 0.03)], m["glass"], P)
        box(f"cdo{s}", -4.15, -3.3, *side_y(s, BW, 0.0, 0.02), BAND[1] + 0.03, zb + 0.06, m["body_d"], parent=P)
        box(f"cdw{s}", -3.98, -3.47, *side_y(s, BW, 0.0, 0.03), za + 0.06, zb - 0.06, m["glass"], parent=P)
        box(f"cband{s}", CAB_BACK, -XE - 0.47, *side_y(s, BW, -0.05, 0.02), *BAND, m["white"], parent=P)
    NOSE.panel("nband", -BW, BW, *BAND, m["white"], P, off=0.02)


def body(P, m):
    r = -L + XE
    box("hull", r, CAB_BACK + 0.4, -BW + 0.006, BW - 0.006, BODY_Z, ROOF_Z - 0.03, m["body"], bevel=0.05, parent=P)
    box("hullroof", r, CAB_BACK + 0.4, -BW - 0.002, BW + 0.002, ROOF_Z - 0.14, ROOF_Z, m["roof"], bevel=0.05, parent=P)
    box("hullband", r - 0.02, CAB_BACK + 0.3, -BW - 0.014, BW + 0.014, *BAND, m["white"], parent=P)
    seams(P, L, "seam", SEAMS, BW, BAND[1] + 0.02, COWL_Z - 0.3, m["body_d"])
    tank_cowl(P, "cowl", -14.95, CAB_BACK + 0.2, BW + 0.006, ROOF_Z - 0.3, COWL_Z, m["body"], m["roof"])
    rz = radii(TANK_R)[1]
    zc = HEIGHT_M - rz - 0.03
    for g, (x0, x1) in enumerate(TANKS):
        st = (x0 + 1.05, x1 - 1.05)
        for s in (-1, 1):
            tank(P, L, f"tank{g}{s}", x0, x1, s * TANK_Y, zc, TANK_R, m, straps=st)
        for i, x in enumerate(st):
            saddle(P, L, f"sad{g}{i}", x, -BW + 0.1, BW - 0.1, ROOF_Z - 0.03, zc - 0.2, m)
        # タンクの上の配管の覆い（描く高さの上限 6.0m ちょうど）
        for s in (-1, 1):
            box(f"valve{g}{s}", x0 + 1.4, x1 - 1.4, s * TANK_Y - 0.14, s * TANK_Y + 0.14, HEIGHT_M - 0.14, HEIGHT_M, m["roof"], bevel=0.03, parent=P)
    cell_module(P, L, "fcbox", -16.0, -14.55, BW - 0.22, ROOF_Z - 0.03, 4.12, m, slits=2)


def rear(P, m):
    x = -L + XE
    box("rdoor", x - 0.02, x + 0.02, -0.38, 0.38, BAND[1] + 0.03, 3.45, m["body_d"], parent=P)
    box("rdoorw", x - 0.028, x + 0.02, -0.24, 0.24, 2.7, 3.3, m["glass"], parent=P)
    rear_lamps(P, x, m)


def build(variant):
    heading = V.HEADING[variant]
    front = V.FRONT_UNITS * V.M_PER_UNIT
    drop = V.RAIL_WHEEL_DROP_PX / V.PX_PER_M_Z
    P = pivot("whydro", (heading[0] * front, heading[1] * front, -drop), heading)
    P.scale = (1.0, V.RAIL_WIDTH_SCALE, V.RAIL_HEIGHT_SCALE)
    m = materials("whydro")
    gear(P, L, m, WIDTH_M, BOGIE_WIDTH_M, BODY_Z)
    body(P, m)
    cab(P, m)
    rear(P, m)
    gap.trim_ends(P, L)
    gap.trim_rear(P, L, ("hull",))
    player_paint(P, {m["body"]: 0, m["body_d"]: -1}, end_cap=(ROOF_Z - 0.22, m["roof"]))
    return P
