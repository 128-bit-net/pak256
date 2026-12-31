"""ボンネット型の混載用のトラック（pak256_furniture_truck_1930）の Blender モデル（#1290）。MIT License。

tools/blender/run.py が読む（docs/blender-art.md の「モデルの決まり」）。変種は "<行>_<向き>"（行 = empty・Moebel・canned_food、向きは V.DIRECTIONS）。
- 1930 年に買える戦前の形: 鼻のある運転台（tools/blender/bonnet_parts.py の bonnet_cab。石炭のトラックと同じ、明るい枠の放熱器と
  踏み板まで流れる泥よけ）と、平らな板の荷台。
  この車の見分け: 横に張った板の床と低い枠だけで、支柱の無い荷台（1 代目の furniture_truck と同じ）。
- 積んだ絵（Moebel）: 前から衣装だんす・緑の長椅子・木箱 2 段。形と材質は tools/blender/wagon_parts.py（混載用の貨車と同じ）。
- 大きさ: 実物 7m × 2.5m を、親の拡大 (13.2 / 7, 1.40, 1.87) で描く（length 8。長さと幅は furniture_truck と同じ。高さの倍率は、ほかのボンネット型と運転台をそろえるため 1.87）。
 運転台は鼻の先から 4.93m（描く長さ）、荷台はその後ろ全部。
- 運転台と鼻は会社の色1（戸は 2 段下。泥よけ・荷台・積み荷は元の色）。夜の灯りは前照灯と尾灯だけ。
"""
import food_boxes
import vehicles as V
from bonnet_parts import bonnet_cab, bonnet_chassis, truck_materials
from common import box, mat
from road_vehicle_parts import flat_deck, headboard, lin, place, split_variant
from wagon_parts import furniture, load_materials

CELL = 256
ORIGIN_Y = 192
ROWS = ("empty", "Moebel", "canned_food")
VARIANTS = tuple(f"{r}_{d}" for r in ROWS for d in V.DIRECTIONS)

L = 7.0                              # 実物の長さ（m）
SCALE = (8 * V.M_PER_UNIT / L, 1.40, 1.87)
HW = 1.25
Z_CAB, Z_FLOOR, Z_DECK = 2.55, 0.73, 1.05
AXLES = (-0.98, -5.55)
WHEEL_R = 0.45
DECK = (104, 96, 88)
# 家具の (前の割合, 後ろの割合, 半幅, 床の上の高さ): 衣装だんす・長椅子・木箱
LOADS = ((0.393, 0.565, 1.14, 1.20), (0.585, 0.775, 1.07, 0.90), (0.795, 0.985, 1.14, 1.20))   # 衣装だんすを高くすると、真後ろから運転台の会社の色が見えなくなる


def materials():
    m = truck_materials("mix1930")
    m.update(load_materials("mix1930"))
    m["deck"] = mat("mix1930_deck", lin(DECK, 1.2), rough=0.8, noise=(5.0, 0.12), bump=(30, 0.15))
    m["edge"] = mat("mix1930_edge", lin((70, 64, 58), 1.1), rough=0.75, noise=(5.0, 0.1))
    m["seam"] = mat("mix1930_seam", lin(DECK), rough=0.85, noise=(5.0, 0.12))   # 床の板の継ぎ目（床の 0.85 倍ほど）
    return m


def build(variant):
    row, d = split_variant(variant)
    P = place("furniture_truck_1930", d, SCALE)
    m = materials()
    bed = bonnet_cab(P, m, HW, AXLES[0], WHEEL_R, top=Z_CAB, grille="shell", fender_style="sweep") - 0.03
    bonnet_chassis(P, m, L, HW, bed, AXLES, WHEEL_R, Z_FLOOR)
    flat_deck(P, m, m["deck"], m["edge"], bed, -L, HW, Z_FLOOR, Z_DECK, rail=0.1)
    x0, x1 = bed - 0.12, -L + 0.08
    for k in range(1, 6):   # 床の板の継ぎ目
        x = x1 + (x0 - x1) * k / 6
        box(f"dseam{k}", x - 0.05, x + 0.05, -HW + 0.09, HW - 0.09, Z_DECK - 0.02, Z_DECK + 0.006, m["seam"], parent=P)
    headboard(P, m, m["edge"], bed - 0.01, HW, Z_DECK, 2.0)   # 高くすると、真後ろから運転台の会社の色が見えなくなる
    if row == "Moebel":
        furniture(P, m, L, Z_DECK, LOADS)
    elif row == "canned_food":   # 家具の 3 つの箱の範囲と、一番高い箱の高さ
        food_boxes.stack(P, "mix1930", -LOADS[0][0] * L, -LOADS[-1][1] * L, LOADS[-1][2], Z_DECK, Z_DECK + LOADS[-1][3], SCALE)
    return P
