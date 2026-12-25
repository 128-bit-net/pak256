"""石炭のトラック（pak256_coal_truck）の Blender モデル（#763）。MIT License。

tools/blender/run.py が読む（docs/blender-art.md の「モデルの決まり」）。変種は "<行>_<向き>"（行 = empty・Kohle・Eisenerz、向きは V.DIRECTIONS）。
- 1930 年代の前の平らな運転台（赤）と、上の開いた鉄の荷台（灰）。積んだ絵は荷台に石炭か鉄鉱石の山（材質は tools/blender/bulk_loads.py）。
- 大きさは Blender にする前の PIL の絵（draw_vehicles.py の COAL_* の箱）と同じ: 実物 7m × 2.5m を、親の拡大
  (13.2 / 7, 1.22, 1.87) で描く。運転台 2.73m（描く長さ）・荷台はその後ろ全部、高さは運転台 2.7m・荷台 2.2m・石炭 2.55m。
- 運転台は会社の色1（#821。戸は 2 段下。荷台・積み荷は元の色）。下に塗る色は灰。
- 夜の灯り（#963）: 前照灯と尾灯だけを光らせる（road_vehicle_parts.lit_lamps）。運転台の窓は光らせない。尾灯は後ろの端の横梁に足した。
- 部品は tools/blender/road_vehicle_parts.py（道路の車両の共通部品）。
"""
import vehicles as V
from bulk_loads import bulk_mat
from common import mat, player_paint
from road_vehicle_parts import DETAILS, base_materials, detail_materials, lin, lit_lamps, mound, open_bed, paint, place, split_variant, tail_lamps, truck_1930

CELL = 256
ORIGIN_Y = 192
ROWS = ("empty", "Kohle", "Eisenerz")
VARIANTS = tuple(f"{r}_{d}" for r in ROWS for d in V.DIRECTIONS)

L = 7.0                              # 実物の長さ（m）
DRAW_L = 8 * V.M_PER_UNIT            # 描く長さ（length 8 × 1.65m）
SCALE = (DRAW_L / L, 1.22, 1.87)
W = 2.5
HW = W / 2
CAB_X = -2.1 * 1.3 / SCALE[0]        # 運転台の後ろの端（描く長さ 2.73m）
Z_FLOOR, Z_CAB, Z_BED, Z_COAL = 0.6, 2.7, 2.2, 2.55
FRAME_HW = 2.1 / 2                   # 車台の半幅（前の PIL の絵の暗い帯の幅 2.1m）
AXLES = (-0.78, -5.75)
RED = (176, 52, 44)
STEEL = (118, 124, 132)
DETAIL = DETAILS                     # 運転台と下回りの描き込み（road_vehicle_parts.truck_1930 の detail）


# 塗りの彩度（sat）は、描くと前の PIL の絵より 0.1 ほど淡くなる分を先に上げる（road_vehicle_parts.vivid）
def materials():
    m = base_materials("coal")
    m.update(detail_materials("coal", RED, sat=0.9))
    m["body"] = paint("coal_body", RED, sat=0.9)
    m["door"] = paint("coal_door", RED, sat=0.9)   # 運転台の戸（会社の色の段を車体より 2 段下にするため、材質を分ける）
    m["steel"] = mat("coal_steel", lin(STEEL, 1.25), rough=0.5, metal=0.35, noise=(4.0, 0.05), grime=0.25, height=2.2, bump=(30, 0.04))
    m["rib"] = mat("coal_rib", lin((93, 101, 105), 1.25), rough=0.55, metal=0.3)      # 側板の補強（壁の 0.8 倍ほど）
    m["rim"] = mat("coal_rim", lin((140, 146, 150), 1.25), rough=0.45, metal=0.3)     # 上の縁（壁より明るい）
    m["inside"] = mat("coal_inside", lin((84, 88, 96), 0.9), rough=0.8, noise=(6.0, 0.12), bump=(60, 0.1))
    return m


def build(variant):
    row, d = split_variant(variant)
    P = place("coal_truck", d, SCALE)
    m = lit_lamps(materials())
    # 下回りは車体の幅いっぱい（タンクの出の 1.2cm だけ内）にし、上の端を荷台の下端に 0.12m 重ねる（荷台と下回りの境目が真っ黒な筋に見えた）
    truck_1930(P, m, m["body"], L, HW, CAB_X, FRAME_HW, AXLES, Z_FLOOR, Z_CAB, under_inset=0.012, under_top=0.12, detail=DETAIL)
    tail_lamps(P, m, -L, FRAME_HW - 0.2)
    open_bed(P, m, m["steel"], m["inside"], CAB_X - 0.04, -L, HW, Z_FLOOR, Z_BED, rib_mat=m["rib"], rim_mat=m["rim"], rib_half=0.08)
    if row != "empty":
        # 3 つの山（ショベルで積んだ山）。後ろの端の高さは外接枠（前の PIL の絵の石炭の箱 2.55m）にそろえる
        mound("coalheap", CAB_X - 0.1, -L + 0.03, HW - 0.09, Z_BED - 0.25, Z_BED, Z_COAL + 0.25,
              ((-0.55, 0.35, 1.0), (0.1, 0.33, 0.95), (0.7, 0.3, 0.85), (-0.95, 0.3, 0.85)), bulk_mat("coal", row), P, lumps=0.05)
    player_paint(P, {m["body"]: 0, m["door"]: -2, m["doorline"]: -1, m["visor"]: -2})   # 運転台を会社の色1 に（荷台・積み荷は元の色。#821）
    return P
