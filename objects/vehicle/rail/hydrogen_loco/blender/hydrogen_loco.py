"""標準軌の水素の機関車（pak256_rail_hydrogen_loco。#1791。2035 年）の Blender モデル。MIT License。

tools/blender/run.py が読む（docs/blender-art.md の「モデルの決まり」）。共有の部品は tools/blender/hydrogen_parts.py。
箱形の 3 形（両運転台）とも、広軌の水素の機関車（長手のタンク・前の端の寝た運転室）とも、輪郭で見分ける:
- 前の端寄りに運転室 1 つ。その前に短く低い鼻、後ろに長く低いボンネット。
- ボンネットの上に、淡い銀の円筒タンクを枕木の方向に 4 本並べる。横から丸い端が並んで見える。両脇の低い覆い（会社の色）が下の方を隠す。
- 後ろの端に燃料電池の補機の低い箱。煙突・大きなファン・通風格子は無く、側面は縦の継ぎ目だけ。
会社の色1 は側面（覆いも）と前後の面。夜の灯りは前の前照灯と後ろの尾灯だけ。
座標（親のローカル。m、拡大前）: x = 前（前の端が 0、後の端が −L）、y = 右、z = 上。
"""
import gap
from common import box, player_paint
from hydrogen_parts import Nose, cell_module, cross_tank, materials, radii, rear_lamps, saddle, seams, tank_cowl
from rail_body_parts import rail_parent
from rail_gen3_parts import bogie, ends
from roof_parts import hold
from vehicle_parts import hull, side_y

import vehicles as V

CELL = 512
ORIGIN_Y = 320
VARIANTS = ("s", "w", "sw", "se", "n", "e", "ne", "nw")   # V.DIRECTIONS（dat の emptyimage の順）

REAL_LENGTH_M = 13.2
WIDTH_M = 2.2
HEIGHT_M = 4.1             # 運転室の屋根（冷房の箱の上は 4.22）。タンクの頂は 4.04（架線に触れる集電舟の上は 5.08）
FLOOR_M = 0.9
BOGIE_WIDTH_M = 1.7

L = V.length_units(REAL_LENGTH_M) * V.M_PER_UNIT
HW = WIDTH_M / 2
XE = 0.2
BODY_Z = 1.08
BAND = (1.08, 1.42)            # 裾の淡い帯
NOSE_Z = 2.5                   # 前の鼻の上の面
HOOD_Z = 2.62                  # 後ろのボンネットの上の面
CAB = (-1.3, -3.95)           # 運転室の前（窓の下の端）・後ろ
CAB_Z = HEIGHT_M
GLASS = (2.72, 3.66)
TANK_R = 0.82                  # 描く大きさの半径
TANKS = (-5.06, -6.96, -8.86, -10.76)   # タンクの軸の x
TANK_HALF = 1.03
DIVIDER = (0.28, 0.66)        # タンクの間の仕切り: 厚さ（x）・軸からの高さ（半径に対する割合。頂より低い）
FCBOX = (-12.8, -11.95)       # 後ろの端の補機の箱の x
COWL_Z = 3.2                  # タンクの脇の覆いの上（タンクの高さの約 4 割を隠す）
SEAMS = (-6.01, -7.91, -9.81, -11.71)  # タンクの間に合わせた側面の継ぎ目
NOSE = Nose(HW, ((BODY_Z, -0.24), (1.5, -XE), (2.28, -XE), (NOSE_Z, -0.36)), corner=0.26, power=5.0)
FACE = Nose(HW - 0.02, ((NOSE_Z - 0.1, CAB[0]), (GLASS[0] - 0.1, CAB[0]), (CAB_Z - 0.14, CAB[0] - 0.55)), corner=0.26, power=5.0)


def cab(P, m):
    w = HW - 0.02
    FACE.solid("cab", CAB[1], m["body"], P)
    zt = CAB_Z - 0.14
    low = [(FACE.x(y, zt) + 0.1, y * 1.03) for y in FACE.columns()] + [(CAB[1] - 0.08, -w * 1.03), (CAB[1] - 0.08, w * 1.03)]
    hull("cabroof", [(x, y, zt - 0.02) for x, y in low] + [(x - (0.12 if x > -3 else -0.08), y * 0.92, CAB_Z) for x, y in low], m["roof"], P)
    box("cabac", -3.5, -2.35, -0.62, 0.62, CAB_Z - 0.03, CAB_Z + 0.12, m["module"], bevel=0.04, parent=P)   # 冷房の低い箱
    for s in (-1, 1):
        FACE.panel(f"ws{s}", *sorted((s * 0.06, s * w * 0.92)), *GLASS, m["glass"], P, off=0.015)
        za, zb = GLASS
        q = [(FACE.x(w, za) - 0.22, za), (FACE.x(w, zb) - 0.18, zb), (-2.84, zb), (-2.84, za)]
        hull(f"cw{s}", [(x, y, z) for x, z in q for y in side_y(s, w, -0.02, 0.03)], m["glass"], P)
        box(f"cdo{s}", -3.8, -3.04, *side_y(s, w, 0.0, 0.025), BAND[1] + 0.03, zb + 0.04, m["body_d"], parent=P)
        box(f"cdw{s}", -3.66, -3.18, *side_y(s, w, 0.0, 0.035), za, zb - 0.06, m["glass"], parent=P)


def nose(P, m):
    NOSE.solid("nose", CAB[0] - 0.5, m["body"], P)
    NOSE.panel("nband", -HW, HW, BAND[0] + 0.01, BAND[1], m["white"], P, off=0.02)
    for s in (-1, 1):
        NOSE.panel(f"hlh{s}", *sorted((s * 0.26, s * 0.92)), 1.58, 2.06, m["dark"], P, off=0.01)
        NOSE.panel(f"hl{s}", *sorted((s * 0.4, s * 0.78)), 1.69, 1.95, m["lamp_lit"], P, off=0.016)


def hood(P, m):
    r = -L + XE
    box("hood", r, CAB[0] - 0.3,   # 運転室の下まで通す
        -HW + 0.006, HW - 0.006, BODY_Z, HOOD_Z - 0.03, m["body"], bevel=0.05, parent=P)
    box("hoodtop", r, CAB[1] + 0.3, -HW + 0.002, HW - 0.002, HOOD_Z - 0.12, HOOD_Z, m["roof"], bevel=0.04, parent=P)
    box("sill", r - 0.02, -XE - 0.36, -HW - 0.014, HW + 0.014, *BAND, m["white"], parent=P)
    seams(P, L, "seam", SEAMS, HW, BAND[1] + 0.02, COWL_Z - 0.14, m["body_d"])
    # 覆い: 車体の側面をそのまま上へ延ばす。後ろの端は斜めに下りる
    tank_cowl(P, "cowl", TANKS[-1] - TANK_R - 0.55, CAB[1] + 0.1, HW, HOOD_Z - 0.3, COWL_Z, m["body"], m["roof"], t=0.13, slope=0.4)
    rz = radii(TANK_R)[1]
    zc = HOOD_Z + 0.05 + rz
    for i, x in enumerate(TANKS):
        cross_tank(P, L, f"tank{i}", x, TANK_HALF, zc, TANK_R, m, straps=(-0.7, 0.7), strap_w=0.15)
        saddle(P, L, f"sad{i}", x, -0.9, 0.9, HOOD_Z - 0.03, HOOD_Z + 0.3, m, half=0.5)
    # タンクの間の暗い仕切り: 正面・後ろから見て、手前のタンクの頂の上に暗い線で出て、1 本ずつ分かれて見える
    for i, (xa, xb) in enumerate(zip(TANKS, TANKS[1:])):
        a, b = hold(L, (xa + xb) / 2 - DIVIDER[0] / 2, (xa + xb) / 2 + DIVIDER[0] / 2)
        box(f"div{i}", a, b, -TANK_HALF + 0.06, TANK_HALF - 0.06, HOOD_Z - 0.03, zc + rz * DIVIDER[1], m["dark"], parent=P)
    # 補機の箱は無地（通風の溝は、斜めと後ろの向きで点に崩れて読めない）
    cell_module(P, L, "fcbox", *FCBOX, HW - 0.24, HOOD_Z - 0.03, 2.9, m, slits=0)


def rear(P, m):
    x = -L + XE
    rear_lamps(P, x, m, y=0.7)


def build(variant):
    P = rail_parent(variant)
    m = materials("rhydro")
    box("frame", -L + 0.1, -0.1, -HW + 0.06, HW - 0.06, 0.84, BODY_Z + 0.02, m["frame"], parent=P)
    for k, c in enumerate((-L / 2 + 0.72, -L / 2 - 0.72)):
        box(f"bat{k}", c - 0.66, c + 0.66, -0.94, 0.94, 0.36, 0.86, m["battery"], bevel=0.05, parent=P)
    nose(P, m)
    cab(P, m)
    hood(P, m)
    rear(P, m)
    for tag, c in (("f", -3.6), ("r", -L + 3.6)):
        bogie(P, m, tag, c, (-1.25, 0.0, 1.25), 0.48, (0.8, 0.92))
    ends(P, m, L, XE, HW)
    gap.trim_ends(P, L)
    gap.trim_rear(P, L, ("hood",))
    player_paint(P, {m["body"]: 0, m["body_d"]: -1}, end_cap=(CAB_Z - 0.2, m["roof"]))
    return P
