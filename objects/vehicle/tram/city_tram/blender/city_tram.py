"""市電（pak256_city_tram。路面電車の世代 2。1950 年代の路面電車）の Blender モデル（#764）。MIT License。

tools/blender/run.py が読む（docs/blender-art.md の「モデルの決まり」）。変種は 8 方向（V.DIRECTIONS。dat の emptyimage の順）。
形は路面電車（tramcar/blender/tramcar.py）と共有する tramcar/blender/parts_tram.py の build_tram。窓の下が会社の色1・上は淡い灰の 2 色（#820）、
角を丸めた車体、縁を丸めた淡い灰の屋根、前面の窓 2 枚、両側面の両端に折り戸、細い柱の連続窓。大きさと位置は draw_tram.py の SPEC2。
屋根の描き込み（#1243）は市電だけの物なので、ここで足す（build_tram の後 = 連結のすき間を空けた後の座標。x の寄せ直しは要らない）。
"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tramcar", "blender"))
import vehicles as V  # noqa: E402
from common import box, cyl, mat  # noqa: E402
from parts_tram import C_ROOF_TOP, build_tram  # noqa: E402
from road_vehicle_parts import lin  # noqa: E402
from roof_parts import roof_marks  # noqa: E402

CELL = 256
ORIGIN_Y = 192
VARIANTS = ("s", "w", "sw", "se", "n", "e", "ne", "nw")   # V.DIRECTIONS（dat の emptyimage の順）

# 屋根の描き込み（m。x は前の端が 0・後ろが負、y は幅の拡大の前）
ROOF_RGB = (182, 185, 190)       # 屋根の地の色（parts_tram.materials の ct_roof と同じ）
SEAMS, SEAM_K = (-2.5, -9.05), 0.8      # 継ぎ目の x と濃さ（地の色の倍率。幅 0.28m = 約 2px）
BASE = (-7.25, -5.25, 0.68)        # 集電装置の台（後ろ・前・幅の半分）
VENTS, VENT_R = (-1.55, -3.45, -8.1, -10.0), 0.35    # 丸い通風器の x と半径（直径 約 5px）


def roof_details(P):
    """屋根の継ぎ目・集電装置の台・通風器。どれも低くして、屋根の輪郭の内に収める。"""
    z = C_ROOF_TOP
    roof = next(o for o in P.children if o.name == "roof")
    c = lin(ROOF_RGB)
    roof.data.materials[0] = mat("ct_roof_marks", c, rough=0.6, spec=0.4, noise=(3.0, 0.03),
                                 base_node=roof_marks(c, seams=SEAMS, seam_k=SEAM_K))
    x0, x1, hw = BASE
    box("cplate", x0, x1, -hw, hw, z - 0.03, z + 0.07, mat("ct_plate", (0.285, 0.285, 0.283), rough=0.7, spec=0.3), bevel=0.02, parent=P)
    vent = mat("ct_vent", (0.27, 0.267, 0.262), rough=0.6, spec=0.3)
    for i, x in enumerate(VENTS):
        o = cyl(f"vent{i}", x, 0, z + 0.07, VENT_R, 0.2, "z", vent, verts=24, parent=P)
        o.scale = (1.0, 1 / V.RAIL_WIDTH_SCALE, 1.0)   # 親の幅の拡大を戻して、上から見て円にする


def build(variant):
    P = build_tram(variant, "city")
    roof_details(P)
    return P
