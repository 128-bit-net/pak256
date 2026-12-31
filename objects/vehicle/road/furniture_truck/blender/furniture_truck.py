"""混載用のトラック（pak256_furniture_truck）の Blender モデル（#763）。MIT License。

tools/blender/run.py が読む（docs/blender-art.md の「モデルの決まり」）。変種は "<行>_<向き>"（行 = empty・Moebel・canned_food）。
- 1930 年代の前の平らな運転台（青）と、平らな板の荷台。運転台の後ろに荷台の前の板。
- 積んだ絵（Moebel）: 前から、茶の衣装だんす（扉の板と上の飾りの縁）・緑の布張りの長椅子（背もたれと肘掛け）・
  赤茶の木箱 2 段（縁の枠）。前の PIL の絵の 3 つの箱と同じ色・位置・高さ（2.5m・2.0m・2.6m）。
- 大きさは Blender にする前の PIL の絵（draw_vehicles.py の MIX_* の箱）と同じ: 実物 7m × 2.5m を、親の拡大 (13.2 / 7, 1.40, 1.80) で描く。
- 運転台は会社の色1（#821。戸は 2 段下。荷台・積み荷は元の色）。下に塗る色は灰。
- 夜の灯り（#963）: 前照灯と尾灯だけを光らせる（road_vehicle_parts.lit_lamps）。運転台の窓は光らせない。尾灯は後ろの端の横梁に足した。
- 部品は tools/blender/road_vehicle_parts.py（道路の車両の共通部品）。
"""
import food_boxes
import vehicles as V
from common import box, mat, player_paint
from road_vehicle_parts import base_materials, detail_materials, flat_deck, headboard, lin, lit_lamps, paint, place, split_variant, tail_lamps, truck_1930

CELL = 256
ORIGIN_Y = 192
ROWS = ("empty", "Moebel", "canned_food")
VARIANTS = tuple(f"{r}_{d}" for r in ROWS for d in V.DIRECTIONS)

L = 7.0
DRAW_L = 8 * V.M_PER_UNIT
SCALE = (DRAW_L / L, 1.40, 1.80)
W = 2.5
HW = W / 2
CAB_X = -2.1 * 1.3 / SCALE[0]
Z_FLOOR, Z_CAB, Z_DECK = 0.6, 2.7, 1.0
FRAME_HW = 2.1 / 2
AXLES = (-0.78, -5.75)
BLUE = (52, 86, 152)
DECK = (104, 96, 88)
_MB = -2.1 * 1.3                     # 描く長さでの運転台の後ろの端（draw_vehicles.py の _MB）
# 前の PIL の絵の 3 つの箱（描く長さの前後の端を実物の長さに直す。幅は実物の半幅）
WARDROBE = ((_MB - 0.2) / SCALE[0], (_MB - 3.5) / SCALE[0], (2.5 * 1.4 - 0.3) / 2.8, 2.5)
SOFA = ((_MB - 3.7) / SCALE[0], (_MB - 7.0) / SCALE[0], (2.5 * 1.4 - 0.5) / 2.8, 2.0)
CRATES = ((_MB - 7.2) / SCALE[0], (-DRAW_L + 0.15) / SCALE[0], (2.5 * 1.4 - 0.3) / 2.8, 2.6)


# 塗りの彩度（sat）は、描くと前の PIL の絵より 0.1 ほど淡くなる分を先に上げる（road_vehicle_parts.vivid）
def materials():
    m = base_materials("mix")
    m.update(detail_materials("mix", BLUE, sat=0.32))
    m["body"] = paint("mix_body", BLUE, sat=0.32)
    m["door"] = paint("mix_door", BLUE, sat=0.32)   # 運転台の戸（会社の色の段を車体より 2 段下にするため、材質を分ける）
    m["deck"] = mat("mix_deck", lin(DECK, 1.2), rough=0.8, noise=(5.0, 0.12), bump=(30, 0.15))
    m["edge"] = mat("mix_edge", lin((70, 64, 58), 1.1), rough=0.75, noise=(5.0, 0.1))
    m["seam"] = mat("mix_seam", lin(DECK, 1.0), rough=0.85, noise=(5.0, 0.12))   # 床の板の継ぎ目（床の 0.85 倍ほど）
    m["wood"] = mat("mix_wood", lin((176, 130, 80), 1.15), rough=0.45, spec=0.5, noise=(8.0, 0.08), bump=(60, 0.05))
    m["wood_dk"] = mat("mix_wood_dk", lin((130, 92, 54), 1.15), rough=0.45, spec=0.5, noise=(8.0, 0.08))
    m["cloth"] = mat("mix_cloth", lin((96, 132, 100), 1.2), rough=0.95, noise=(10.0, 0.08), bump=(90, 0.2))
    m["crate"] = mat("mix_crate", lin((178, 100, 84), 1.15), rough=0.7, noise=(6.0, 0.1), bump=(50, 0.08))
    m["crate_dk"] = mat("mix_crate_dk", lin((128, 70, 58), 1.1), rough=0.7)
    return m


def wardrobe(P, m):
    """衣装だんす: 本体・上の飾りの縁・両側面に扉の板 2 枚（少し浮かせた暗い木）。"""
    x0, x1, hw, top = WARDROBE
    box("wardrobe", x1, x0, -hw, hw, Z_DECK, top - 0.1, m["wood"], bevel=0.02, parent=P)
    box("cornice", x1 - 0.03, x0 + 0.03, -hw, hw, top - 0.12, top, m["wood_dk"], bevel=0.02, parent=P)
    box("plinth", x1 + 0.03, x0 - 0.03, -hw + 0.02, hw - 0.02, Z_DECK, Z_DECK + 0.12, m["wood_dk"], parent=P)
    for s in (-1, 1):
        for k, (a, b) in enumerate(((x1 + 0.12, (x0 + x1) / 2 - 0.05), ((x0 + x1) / 2 + 0.05, x0 - 0.12))):
            y0, y1 = (hw - 0.01, hw + 0.02) if s > 0 else (-hw - 0.02, -hw + 0.01)
            box(f"wpanel{s}{k}", a, b, y0, y1, Z_DECK + 0.25, top - 0.3, m["wood_dk"], bevel=0.01, parent=P)


def sofa(P, m):
    """長椅子: 台（座面）・左の側面に背もたれ・前後に肘掛け。"""
    x0, x1, hw, top = SOFA
    box("sofabase", x1 + 0.15, x0 - 0.15, -hw, hw, Z_DECK, Z_DECK + 0.55, m["cloth"], bevel=0.08, seg=3, parent=P)
    box("sofaback", x1 + 0.15, x0 - 0.15, -hw, -hw + 0.4, Z_DECK + 0.4, top, m["cloth"], bevel=0.1, seg=3, parent=P)
    for k, x in enumerate((x0, x1)):
        xa, xb = (x - 0.3, x) if k == 0 else (x, x + 0.3)
        box(f"sofaarm{k}", xa, xb, -hw, hw, Z_DECK, Z_DECK + 0.78, m["cloth"], bevel=0.1, seg=3, parent=P)
    for x in (x0 - 0.35, x1 + 0.35):
        box(f"sofafoot{x:.2f}", x - 0.06, x + 0.06, -hw + 0.1, hw - 0.1, Z_DECK - 0.0, Z_DECK + 0.08, m["wood_dk"], parent=P)


def crates(P, m):
    """木箱 2 段: 箱ごとに上下の縁の帯と前後の柱（暗い色の板）。帯と箱の上の面を同じ高さに置かない（黒い面が出た）。"""
    x0, x1, hw, top = CRATES
    zm = (Z_DECK + top) / 2
    for k, (z0, z1) in enumerate(((Z_DECK, zm - 0.01), (zm + 0.01, top))):
        box(f"crate{k}", x1 + 0.03, x0 - 0.03, -hw + 0.03, hw - 0.03, z0, z1, m["crate"], parent=P)
        for zz in (z0 + 0.02, z1 - 0.14):
            box(f"crband{k}{zz:.2f}", x1, x0, -hw, hw, zz, zz + 0.1, m["crate_dk"], parent=P)
        for x in (x1, x0 - 0.1):
            for s in (-1, 1):   # 柱は左右 2 本に分け、間の板と面をそろえる（重ねない）
                box(f"crpost{k}{x:.2f}{s}", x, x + 0.1, *sorted((s * (hw - 0.14), s * (hw - 0.01))), z0 + 0.12, z1 - 0.14, m["crate_dk"], parent=P)
        for tag, xa, xb in (("r", x1, x1 + 0.1), ("f", x0 - 0.1, x0)):   # 前後の面も、側面と同じ枠の中の板に見せる（無地の広い面だった）
            box(f"crend{k}{tag}", xa, xb, -hw + 0.14, hw - 0.14, z0 + 0.12, z1 - 0.14, m["crate"], parent=P)


def deck_seams(P, m, n=7):
    """荷台の床の、横に張った板の継ぎ目（薄い 1px の線。空の荷台の床が無地の広い面だった）。床の面より 6mm 出す。"""
    x0, x1 = CAB_X - 0.2, -L + 0.08
    for k in range(1, n + 1):
        x = x1 + (x0 - x1) * k / (n + 1)
        box(f"dseam{k}", x - 0.05, x + 0.05, -HW + 0.09, HW - 0.09, Z_DECK - 0.02, Z_DECK + 0.006, m["seam"], parent=P)


def build(variant):
    row, d = split_variant(variant)
    P = place("furniture_truck", d, SCALE)
    m = lit_lamps(materials())
    # 下回りの側面は荷台の枠の外面（hw）にそろえる（張り出しの陰が荷台の下端の黒い筋に見えた）
    truck_1930(P, m, m["body"], L, HW, CAB_X, FRAME_HW, AXLES, Z_FLOOR, Z_CAB, under_inset=0.015)   # 下回りの側面は荷台の枠の外面（hw）より 1.5cm 内（枠と同じ平面で重ねない。#799）
    tail_lamps(P, m, -L, FRAME_HW - 0.2)
    flat_deck(P, m, m["deck"], m["edge"], CAB_X - 0.04, -L, HW, Z_FLOOR, Z_DECK, rail=0.1)
    deck_seams(P, m)
    headboard(P, m, m["edge"], CAB_X - 0.05, HW, Z_DECK, 2.45)
    if row == "Moebel":
        wardrobe(P, m)
        sofa(P, m)
        crates(P, m)
    elif row == "canned_food":   # 高さは家具の一番高い箱（木箱 2 段）まで
        food_boxes.stack(P, "mix", WARDROBE[0], CRATES[1], CRATES[2], Z_DECK, CRATES[3], SCALE)
    player_paint(P, {m["body"]: 0, m["door"]: -2, m["doorline"]: -1})   # 運転台を会社の色1 に（荷台・積み荷は元の色。#821）
    return P
