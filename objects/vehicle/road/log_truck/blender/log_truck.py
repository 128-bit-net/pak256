"""長物用のトラック（pak256_log_truck）の Blender モデル（#763）。MIT License。

tools/blender/run.py が読む（docs/blender-art.md の「モデルの決まり」）。変種は "<行>_<向き>"（行 = empty・Holz・Bretter）。
- 1930 年代の前の平らな運転台（緑）と、平らな板の荷台。運転台の後ろに荷台の前の板。
- 積んだ絵: Holz は丸太の俵積み（下から 6・5・4・3 本。径 0.4m）、Bretter は淡い色の板の束（前後 2 束 × 2 段、下に敷き木）。
- 大きさは Blender にする前の PIL の絵（draw_vehicles.py の LOG_* の箱）と同じ: 実物 7m × 2.5m を、親の拡大 (13.2 / 7, 1.40, 1.87) で描く。
  運転台 2.73m（描く長さ）・高さ 2.7m、荷台 1.0m、丸太の山 2.5m・板 2.3m。
- 荷台の両側に支柱を 3 本ずつ立てる（空・Holz・Bretter のどの絵にも。長物の貨車 log_wagon と同じ見分け方で、家具のトラック furniture_truck は立てない。#844）。
- 運転台は会社の色1（#821。戸は 2 段下。荷台・積み荷は元の色）。下に塗る色は灰。
- 夜の灯り（#963）: 前照灯と尾灯だけを光らせる（road_vehicle_parts.lit_lamps）。運転台の窓は光らせない。尾灯は後ろの端の横梁に足した。
- 部品は tools/blender/road_vehicle_parts.py（道路の車両の共通部品）。
"""
import vehicles as V
from common import box, mat, player_paint
from road_vehicle_parts import base_materials, detail_materials, flat_deck, headboard, lin, lit_lamps, log_pile, paint, place, split_variant, tail_lamps, truck_1930
from vehicle_parts import side_y

CELL = 256
ORIGIN_Y = 192
ROWS = ("empty", "Holz", "Bretter")
VARIANTS = tuple(f"{r}_{d}" for r in ROWS for d in V.DIRECTIONS)

L = 7.0
DRAW_L = 8 * V.M_PER_UNIT
SCALE = (DRAW_L / L, 1.40, 1.87)
W = 2.5
HW = W / 2
CAB_X = -2.1 * 1.3 / SCALE[0]
Z_FLOOR, Z_CAB, Z_DECK = 0.6, 2.7, 1.0
FRAME_HW = 2.1 / 2
AXLES = (-0.78, -5.75)
GREEN = (62, 112, 72)
DECK = (104, 90, 72)
STAKE = (155, 160, 165)   # 支柱の色（会社の色にしない）
STAKE_W = 0.16            # 支柱の太さ（x・y とも。どの向きでも 2px の線になる値）
LOAD_X0, LOAD_X1 = CAB_X - 0.13, -L + 0.08    # 積み荷の前・後ろの端（前の PIL の絵の積み荷の箱と同じ）


# 塗りの彩度（sat）は、描くと前の PIL の絵より 0.1 ほど淡くなる分を先に上げる（road_vehicle_parts.vivid）
def materials():
    m = base_materials("log")
    m.update(detail_materials("log", GREEN, sat=0.2))
    m["body"] = paint("log_body", GREEN, sat=0.2)
    m["door"] = paint("log_door", GREEN, sat=0.2)   # 運転台の戸（会社の色の段を車体より 2 段下にするため、材質を分ける）
    m["deck"] = mat("log_deck", lin(DECK, 1.2), rough=0.8, noise=(5.0, 0.12), bump=(30, 0.15))
    m["edge"] = mat("log_edge", lin((70, 60, 50), 1.1), rough=0.75, noise=(5.0, 0.1))
    m["bark"] = mat("log_bark", lin((92, 62, 38), 1.25), rough=0.9, noise=(12.0, 0.3), bump=(45, 0.6))
    m["cut"] = mat("log_cut", lin((214, 176, 120), 1.05), rough=0.8, noise=(20.0, 0.12))
    m["plank"] = mat("log_plank", lin((216, 182, 116), 1.08), rough=0.75, noise=(6.0, 0.08), bump=(80, 0.08))
    m["stake"] = mat("log_stake", lin(STAKE, 1.0), rough=0.55, noise=(6.0, 0.03))   # 支柱は鋼材の明るい灰（路面と荷台の床のどちらよりも明るい。#844）
    m["dunnage"] = mat("log_dunnage", lin((80, 62, 44), 1.0), rough=0.85)
    return m


def stakes(P, m, xs, z0, z1):
    """荷台の両側の支柱（空・丸太・板材のどの絵にも立つ。#844）。外面（HW）より 1.5cm 内に、断面 STAKE_W 角で立てる（同じ平面で重ねない。#799）。"""
    for x in xs:
        for s in (-1, 1):
            y0, y1 = side_y(s, HW - 0.015, -STAKE_W, 0.0)
            box(f"stake{s}{x:.2f}", x - STAKE_W / 2, x + STAKE_W / 2, y0, y1, z0, z1, m["stake"], parent=P)


def planks(P, m):
    """板の束: 前後 2 束 × 2 段。束の下と間に暗い敷き木、束ごとに 2 本の締め金。"""
    mid = (LOAD_X0 + LOAD_X1) / 2
    hw = 1.0
    for t, (z0, z1) in enumerate(((Z_DECK + 0.08, 1.64), (1.72, 2.3))):
        for b, (x0, x1) in enumerate(((LOAD_X0, mid + 0.08), (mid - 0.08, LOAD_X1))):
            box(f"bundle{t}{b}", x1, x0, -hw, hw, z0, z1, m["plank"], bevel=0.015, parent=P)
            for xs in (x0 - 0.45, x1 + 0.45):
                box(f"dun{t}{b}{xs:.2f}", xs - 0.09, xs + 0.09, -hw - 0.02, hw + 0.02, z0 - 0.08, z0, m["dunnage"], parent=P)
                box(f"strap{t}{b}{xs:.2f}", xs - 0.06, xs + 0.06, -hw - 0.012, hw + 0.012, z0 + 0.02, z1 + 0.012, m["frame"], parent=P)


def build(variant):
    row, d = split_variant(variant)
    P = place("log_truck", d, SCALE)
    m = lit_lamps(materials())
    # 下回りの側面は荷台の枠の外面（hw）にそろえる（張り出しの陰が荷台の下端の黒い筋に見えた）
    truck_1930(P, m, m["body"], L, HW, CAB_X, FRAME_HW, AXLES, Z_FLOOR, Z_CAB, under_inset=0.015)   # 下回りの側面は荷台の枠の外面（hw）より 1.5cm 内（枠と同じ平面で重ねない。#799）
    tail_lamps(P, m, -L, FRAME_HW - 0.2)
    flat_deck(P, m, m["deck"], m["edge"], CAB_X - 0.04, -L, HW, Z_FLOOR, Z_DECK, rail=0.1)
    headboard(P, m, m["edge"], CAB_X - 0.05, HW, Z_DECK, 2.45)
    stakes(P, m, (-2.3, -4.3, -6.4), Z_DECK, 1.85)   # 荷台の両側の支柱は空の絵にも立てる（家具のトラックと、空でも形で見分ける。#844）
    if row == "Holz":
        log_pile(P, m, m["bark"], m["cut"], LOAD_X0, LOAD_X1, Z_DECK, (6, 5, 4, 3), d=0.4)
    elif row == "Bretter":
        planks(P, m)
    player_paint(P, {m["body"]: 0, m["door"]: -2, m["doorline"]: -1})   # 運転台を会社の色1 に（荷台・積み荷は元の色。#821）
    return P
