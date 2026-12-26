"""ボンネット型の長物用のトラック（pak256_log_truck_1930）の Blender モデル（#1290）。MIT License。

tools/blender/run.py が読む（docs/blender-art.md の「モデルの決まり」）。変種は "<行>_<向き>"（行 = empty・Holz・Bretter、向きは V.DIRECTIONS）。
- 1930 年に買える戦前の形: 鼻のある運転台（tools/blender/bonnet_parts.py の bonnet_cab）と、平らな板の荷台。
  この車の見分け: 荷台の両側の明るい支柱 3 本ずつ（空でも立つ。1 代目の log_truck・貨車の log_wagon と同じ。#844）。
  運転台は、暗い口に横の桟の格子と、車輪だけを覆う丸い泥よけ。
- 積んだ絵: Holz は丸太の俵積み（下から 5・4・3 本）、Bretter は板の束（前後 2 束 × 2 段）。形と材質は tools/blender/wagon_parts.py（貨車と同じ）。
- 大きさ: 実物 7m × 2.5m を、親の拡大 (13.2 / 7, 1.40, 1.87) で描く（length 8。log_truck と同じ）。運転台は鼻の先から 4.93m（描く長さ）、荷台はその後ろ全部。
- 運転台と鼻は会社の色1（戸は 2 段下。泥よけ・荷台・積み荷は元の色）。夜の灯りは前照灯と尾灯だけ。
"""
import vehicles as V
from bonnet_parts import bonnet_cab, bonnet_chassis, truck_materials
from common import box, mat
from road_vehicle_parts import flat_deck, headboard, lin, place, split_variant
from vehicle_parts import side_y
from wagon_parts import load_materials, logs, planks

CELL = 256
ORIGIN_Y = 192
ROWS = ("empty", "Holz", "Bretter")
VARIANTS = tuple(f"{r}_{d}" for r in ROWS for d in V.DIRECTIONS)

L = 7.0                              # 実物の長さ（m）
SCALE = (8 * V.M_PER_UNIT / L, 1.40, 1.87)
HW = 1.25
Z_CAB, Z_FLOOR, Z_DECK = 2.55, 0.73, 1.05
AXLES = (-0.98, -5.55)
WHEEL_R = 0.45
STAKE_W = 0.16                       # 支柱の太さ（どの向きでも 2px の線になる値。log_truck と同じ）
STAKES = (-3.05, -4.75, -6.45)


def materials():
    m = truck_materials("log1930")
    m.update(load_materials("log1930"))
    m["deck"] = mat("log1930_deck", lin((104, 90, 72), 1.2), rough=0.8, noise=(5.0, 0.12), bump=(30, 0.15))
    m["edge"] = mat("log1930_edge", lin((70, 60, 50), 1.1), rough=0.75, noise=(5.0, 0.1))
    m["stake"] = mat("log1930_stake", lin((155, 160, 165)), rough=0.55, noise=(6.0, 0.03))
    return m


def build(variant):
    row, d = split_variant(variant)
    P = place("log_truck_1930", d, SCALE)
    m = materials()
    bed = bonnet_cab(P, m, HW, AXLES[0], WHEEL_R, top=Z_CAB, grille="bars", fender_style="round") - 0.03
    bonnet_chassis(P, m, L, HW, bed, AXLES, WHEEL_R, Z_FLOOR)
    flat_deck(P, m, m["deck"], m["edge"], bed, -L, HW, Z_FLOOR, Z_DECK, rail=0.1)
    headboard(P, m, m["edge"], bed - 0.01, HW, Z_DECK, 2.0)   # 高くすると、真後ろから運転台の会社の色が見えなくなる
    for x in STAKES:
        for s in (-1, 1):
            box(f"stake{s}{x}", x - STAKE_W / 2, x + STAKE_W / 2, *side_y(s, HW - 0.015, -STAKE_W, 0.0), Z_DECK, 1.95, m["stake"], parent=P)
    x0, x1 = bed - 0.2, -L + 0.1
    if row == "Holz":
        logs(P, m, x0, x1, Z_DECK, (5, 4, 3), 0.42)
    elif row == "Bretter":
        planks(P, m, x0, x1, 1.0, Z_DECK, 2.15)
    return P
