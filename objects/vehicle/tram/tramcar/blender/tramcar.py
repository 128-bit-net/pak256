"""路面電車（pak256_tram。1930 年代の 2 軸ボギーの路面電車）の Blender モデル（#764）。MIT License。

tools/blender/run.py が読む（docs/blender-art.md の「モデルの決まり」）。変種は 8 方向（V.DIRECTIONS。dat の emptyimage の順）。
形は市電（city_tram/blender/city_tram.py）と共有する parts_tram.py の build_tram。窓の下が会社の色1・窓の上は淡い灰の車体（#820）、浅い丸屋根、
両端の運転台に 3 枚の前面の窓、両側面の両端に扉、屋根の真ん中に集電装置。大きさと位置は objects/vehicle/tram/draw_tram.py の SPEC。
屋根と戸の描き込み（#1243）は、ここで足す（build_tram の後 = 連結のすき間を空けた後の座標）。市電の丸い通風器に対し、古い車なので四角い通風器にする。
"""

import math

import bpy
import litwin
from common import box, mat
from gap import GAP_TRIM_M
from parts_tram import FLOOR, HW, L, T_DOOR, T_ROOF_TOP, T_WIN, build_tram
from road_vehicle_parts import lin
from roof_parts import roof_marks
from vehicle_parts import side_y

CELL = 256
ORIGIN_Y = 192
VARIANTS = ("s", "w", "sw", "se", "n", "e", "ne", "nw")   # V.DIRECTIONS（dat の emptyimage の順）

# 描き込み（m。x は前の端が 0・後ろが負、y は幅の拡大の前）
ROOF_RGB, ROOF_GAIN = (150, 152, 156), 1.1       # 屋根の地の色（parts_tram.materials の tr_roof と同じ）
SEAMS, SEAM_K = (-2.5, -9.05), 0.8               # 継ぎ目の x と濃さ（地の色の倍率。幅 0.28m = 約 2px）
BASE = (-7.25, -5.25, 0.68)                      # 集電装置の台（後ろ・前・幅の半分）
VENTS, VENT_HALF = (-1.55, -3.45, -8.1, -10.0), (0.36, 0.27)   # 四角い通風器の x と、前後・左右の半分（約 5×5px）


def roof_details(P):
    """屋根の継ぎ目・集電装置の台・通風器。どれも低くして、屋根の輪郭の内に収める。"""
    z = T_ROOF_TOP
    roof = next(o for o in P.children if o.name == "roof")
    c = lin(ROOF_RGB, ROOF_GAIN)
    roof.data.materials[0] = mat("tr_roof_marks", c, rough=0.6, spec=0.4, noise=(3.0, 0.03),
                                 base_node=roof_marks(c, seams=SEAMS, seam_k=SEAM_K))
    x0, x1, hw = BASE
    box("cplate", x0, x1, -hw, hw, z - 0.06, z + 0.07, mat("tr_plate", (0.19, 0.19, 0.188), rough=0.7, spec=0.3), bevel=0.02, parent=P)
    vent = mat("tr_vent", (0.44, 0.435, 0.425), rough=0.6, spec=0.3)   # 屋根より明るい灰（暗いと、しみに見える）
    hx, hy = VENT_HALF
    for i, x in enumerate(VENTS):
        box(f"vent{i}", x - hx, x + hx, -hy, hy, z - 0.04, z + 0.2, vent, bevel=0.05, parent=P)


def door_lines(P):
    """両開きの戸の合わせ目。窓の高さは戸の灰の細い柱、窓の下は暗い線。どの戸でも同じ太さに見えるよう、向きごとに画面の 1 画素の列にそろえる。"""
    post = mat("tr_door_post", (0.40, 0.41, 0.42), rough=0.5)
    seam = mat("tr_door_seam", (0.02, 0.02, 0.022), rough=0.7)
    bpy.context.view_layer.update()
    c = sum(T_DOOR) / 2 + GAP_TRIM_M
    for k, x in enumerate((-c, -L + c)):
        for s in (-1, 1):
            px = [litwin.screen(litwin.ground(P, (u, s * (HW + 0.05), 1.5)))[0] for u in (x, x + 1)]
            per_m = px[1] - px[0]
            if abs(per_m) < 1:   # 正面・真後ろの向き（側面が見えない）
                continue
            xc, half = x + (math.floor(px[0]) + 0.5 - px[0]) / per_m, 0.5 / abs(per_m)
            box(f"dpost{k}{s}", xc - half, xc + half, *side_y(s, HW, 0.015, 0.056), T_WIN[0] + 0.03, T_WIN[1] - 0.03, post, parent=P)
            box(f"dseam{k}{s}", xc - half, xc + half, *side_y(s, HW, 0.015, 0.043), FLOOR + 0.1, T_WIN[0] + 0.02, seam, parent=P)


def build(variant):
    P = build_tram(variant, "tram")
    roof_details(P)
    door_lines(P)
    return P
