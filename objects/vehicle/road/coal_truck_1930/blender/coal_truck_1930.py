"""ボンネット型の石炭のトラック（pak256_coal_truck_1930）の Blender モデル（#1290）。MIT License。

tools/blender/run.py が読む（docs/blender-art.md の「モデルの決まり」）。変種は "<行>_<向き>"（行 = empty・Kohle・Eisenerz・grain、向きは V.DIRECTIONS）。
- 1930 年に買える戦前の形: 鼻のある運転台（tools/blender/bonnet_parts.py の bonnet_cab。タンクローリーと同じ系統）と、上の開いた鉄の荷台（灰）。
  この車の見分け: 明るい枠の縦長の放熱器・踏み板まで流れる黒い泥よけ・補強の並ぶ鉄の荷台。
  積んだ絵は荷台に石炭か鉄鉱石か穀物の山（材質は tools/blender/bulk_loads.py）。
- 大きさ: 実物 7m × 2.5m を、親の拡大 (13.2 / 7, 1.22, 1.87) で描く（length 8。描く長さと幅は pak256_coal_truck と同じ）。
  運転台は鼻の先から 4.93m（描く長さ）、荷台はその後ろ全部。高さは運転台 2.55m・荷台 2.1m・石炭の頂 2.5m。
- 運転台と鼻は会社の色1（#821。戸は 2 段下。泥よけ・荷台・積み荷は元の色）。
- 夜の灯り（#963）: 前照灯と尾灯だけを光らせる。運転台の窓は光らせない。尾灯は後ろの端の横梁。
"""
import vehicles as V
from bonnet_parts import bonnet_cab, bonnet_chassis, truck_materials
from bulk_loads import bulk_mat
from common import box, mat
from road_vehicle_parts import lin, mound, open_bed, place, split_variant

CELL = 256
ORIGIN_Y = 192
ROWS = ("empty", "Kohle", "Eisenerz", "grain")
VARIANTS = tuple(f"{r}_{d}" for r in ROWS for d in V.DIRECTIONS)

L = 7.0                              # 実物の長さ（m）
SCALE = (8 * V.M_PER_UNIT / L, 1.22, 1.87)
HW = 1.265                           # 画面の幅が 22px になる値（1.25 では両端の画素が半分に届かず 20px）
Z_CAB, Z_FLOOR, Z_BED, Z_COAL = 2.55, 0.80, 2.12, 2.50
AXLES = (-0.98, -5.55)
WHEEL_R = 0.45
STEEL = (118, 124, 132)


def materials():
    m = truck_materials("coal1930")
    m["steel"] = mat("coal1930_steel", lin(STEEL, 1.25), rough=0.5, metal=0.35, noise=(4.0, 0.05), grime=0.25, height=2.2, bump=(30, 0.04))
    m["rib"] = mat("coal1930_rib", lin((93, 101, 105), 1.25), rough=0.55, metal=0.3)      # 側板の補強（壁の 0.8 倍ほど）
    m["rim"] = mat("coal1930_rim", lin((146, 152, 156), 1.25), rough=0.45, metal=0.3)     # 上の縁（壁より明るい）
    m["inside"] = mat("coal1930_inside", lin((84, 88, 96), 0.9), rough=0.8, noise=(6.0, 0.12), bump=(60, 0.1))
    return m


def build(variant):
    row, d = split_variant(variant)
    P = place("coal_truck_1930", d, SCALE)
    m = materials()
    cab = bonnet_cab(P, m, HW, AXLES[0], WHEEL_R, top=Z_CAB, grille="shell", fender_style="sweep")
    bed = cab - 0.03
    bonnet_chassis(P, m, L, HW, bed, AXLES, WHEEL_R, Z_FLOOR)
    # ---- 荷台: 前の板は少しだけ高い（高くすると、真後ろから運転台の会社の色が見えなくなる） ----
    open_bed(P, m, m["steel"], m["inside"], bed, -L, HW, Z_FLOOR, Z_BED, ribs=4, rib_mat=m["rib"], rim_mat=m["rim"], rib_half=0.07)
    box("guard", bed - 0.075, bed - 0.005, -HW + 0.12, HW - 0.12, Z_BED - 0.12, Z_BED + 0.10, m["rim"], bevel=0.02, parent=P)
    if row != "empty":
        # 3 つの山（ショベルで積んだ山）。縁は荷台の壁の中に隠れる
        mound("coalheap", bed - 0.1, -L + 0.03, HW - 0.09, Z_BED - 0.25, Z_BED - 0.02, Z_COAL + 0.22,
              ((-0.55, 0.35, 1.0), (0.1, 0.33, 0.95), (0.7, 0.3, 0.85), (-0.95, 0.3, 0.85)), bulk_mat("coal1930", row), P, lumps=0.05)
    return P
