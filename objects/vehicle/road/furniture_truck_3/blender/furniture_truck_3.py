"""混載用のトラックの 3 代目（pak256_furniture_truck_3。1995 年）の Blender モデル（#1775）。MIT License。

背の高い幌の荷台（生成りの幌に、えんじの帯）。屋根の幌は前から後ろまで張り、横の幌だけを前へ寄せて開ける。後ろも開けてあり、真正面（se）のほかは積み荷が見える。
積んだ絵は Moebel が衣装だんす・冷蔵庫・長椅子・洗濯機・敷物・紙の箱、canned_food が木箱の格子（tools/blender/food_boxes.py）。
低いあおり戸の 1 代目・2 代目とは、幌の高さと骨組み・3 軸の車輪で分かれる。

tools/blender/run.py が読む（docs/blender-art.md の「モデルの決まり」）。変種は "<行>_<向き>"（行 = empty・Moebel・canned_food、向きは V.DIRECTIONS）。
運転台と車台は tools/blender/truck_1995_parts.py（3 台で共通）で、このファイルは荷台と積み荷だけ。
"""
import food_boxes
import vehicles as V
from common import box, cyl, mat
from road_vehicle_parts import lin, place, split_variant
from truck_1995_parts import BED_X, FLOOR, HW, L, SCALE, cab, chassis, materials
from body_parts import side_box
from vehicle_parts import side_y

CELL = 256
ORIGIN_Y = 192
ROWS = ("empty", "Moebel", "canned_food")
VARIANTS = tuple(f"{r}_{d}" for r in ROWS for d in V.DIRECTIONS)

DECK = FLOOR + 0.16    # 床の上の面
CEIL = 2.97            # 幌の上の端（運転台の風よけより低い。3.06 だと、真後ろ寄りの nw で会社の色1 が 150px に足りない）
ROOF_T = 0.2           # 屋根の幌の縁の厚み（横の垂れ）
GATE_T = 0.34          # 後ろの門の上の板の高さ


def bed_materials(m):
    m["tarp"] = mat("tr95_tarp", lin((222, 216, 198), 1.05), rough=0.7, spec=0.25, noise=(2.0, 0.04))
    m["tarp_dk"] = mat("tr95_tarp_dk", lin((176, 170, 152), 1.0), rough=0.75)
    m["band"] = mat("tr95_band", lin((134, 46, 56), 1.1), rough=0.65, noise=(2.0, 0.04))
    m["band_dk"] = mat("tr95_band_dk", lin((100, 34, 42), 1.05), rough=0.7)
    m["inside"] = mat("tr95_inside", lin((92, 86, 76)), rough=0.9)   # 閉じた幌の中の暗がり
    m["alu"] = mat("tr95_alu", lin((178, 182, 186)), rough=0.5, metal=0.2)
    m["deck"] = mat("tr95_deck", lin((140, 108, 74), 1.1), rough=0.8, noise=(6.0, 0.1), bump=(30, 0.12))
    m["walnut"] = mat("tr95_walnut", lin((124, 78, 46), 1.15), rough=0.4, spec=0.5, noise=(8.0, 0.1))
    m["walnut_dk"] = mat("tr95_walnut_dk", lin((86, 54, 34), 1.1), rough=0.45)
    m["enamel"] = mat("tr95_enamel", lin((228, 228, 222)), rough=0.3, spec=0.6)
    m["sofa"] = mat("tr95_sofa", lin((48, 128, 124), 1.15), rough=0.95, noise=(8.0, 0.06))
    m["carton"] = mat("tr95_carton", lin((194, 152, 104), 1.08), rough=0.85, noise=(5.0, 0.05))
    m["tape"] = mat("tr95_tape", lin((142, 104, 66)), rough=0.8)


def bed(P, m, x0, x1, row, closed=0.30):
    """幌の荷台（前の端 x0・後ろの端 x1）。屋根の幌は全長に張り、横の幌だけを前へ寄せる。closed = 横の幌が残る前の部分の割合"""
    e = HW - 0.015
    xm = x0 - (x0 - x1) * closed       # 横の幌の後ろの端
    fold = 0.52                        # そのうち、寄せてひだになった長さ
    box("df", x1 + 0.03, x0, -e, e, FLOOR - 0.08, FLOOR + 0.1, m["alu"], parent=P)
    box("dw", x1 + 0.06, x0 - 0.04, -e + 0.05, e - 0.05, FLOOR + 0.1, DECK, m["deck"], parent=P)
    # 横の幌が残る所: 平らな所と、ひだの所
    xa = xm + fold
    z0, b0, b1 = FLOOR + 0.06, 1.5, 1.86
    box("tarp", xa, x0 - 0.01, -e + 0.02, e - 0.02, z0, CEIL - 0.02, m["tarp"], bevel=0.05, parent=P)
    for s in (-1, 1):
        side_box(P, f"band{s}", s, e - 0.02, x0 - 0.06, xa, b0, b1, m["band"], 0.008)
        n = max(2, round((x0 - xa) / 0.75))
        for k in range(1, n):
            x = x0 - (x0 - xa) * k / n
            side_box(P, f"buckle{s}{k}", s, e - 0.02, x - 0.03, x + 0.03, z0 - 0.06, z0 + 0.16, m["band_dk"], 0.016)
    for k in range(4):
        x = xa - fold * (k + 0.5) / 4
        g = 0.0 if k % 2 else 0.07
        key, bkey = ("tarp", "band") if k % 2 else ("tarp_dk", "band_dk")
        box(f"fold{k}", x - fold / 8, x + fold / 8, -e + 0.01 + g, e - 0.01 - g, z0 + 0.02, CEIL - 0.1, m[key], parent=P)
        for s in (-1, 1):
            side_box(P, f"foldb{k}{s}", s, e - 0.01 - g, x - fold / 8 + 0.002, x + fold / 8 - 0.002, b0, b1, m[bkey], 0.006, depth=0.03)
    box("inside", xm - 0.02, xm + 0.03, -e + 0.14, e - 0.14, DECK, CEIL - 0.14, m["inside"], parent=P)   # 後ろから見た、荷室の奥
    # 屋根の幌（前から後ろまで）と、その左右の垂れ
    box("roof", x1 + 0.04, x0 - 0.01, -e + 0.01, e - 0.01, CEIL - ROOF_T, CEIL, m["tarp"], bevel=0.05, parent=P)
    for s in (-1, 1):
        side_box(P, f"roofhem{s}", s, e - 0.01, xm, x1 + 0.27, CEIL - ROOF_T - 0.05, CEIL - ROOF_T + 0.01, m["tarp_dk"], 0.004, depth=0.06)
    n = max(2, round((x0 - x1) / 1.7))
    for k in range(1, n):   # 屋根の桟の上の、幌の張り
        x = x0 - (x0 - x1) * k / n
        box(f"roofrib{k}", x - 0.045, x + 0.045, -e + 0.08, e - 0.08, CEIL - 0.03, CEIL + 0.012, m["tarp_dk"], parent=P)
    # 後ろの門（口は開いたまま）と、横の口の中ほどの柱
    for s in (-1, 1):
        box(f"gate{s}", x1 + 0.03, x1 + 0.27, *side_y(s, e + 0.004, -0.2, 0.0), FLOOR - 0.02, CEIL - 0.02, m["alu"], parent=P)
        side_box(P, f"gband{s}", s, e + 0.004, x1 + 0.034, x1 + 0.266, b0, b1, m["band"], 0.006)
        xc = (xm + x1) / 2
        box(f"gatemid{s}", xc - 0.08, xc + 0.08, *side_y(s, e - 0.004, -0.1, 0.0), FLOOR + 0.08, CEIL - ROOF_T, m["alu"], parent=P)
    box("gatetop", x1 + 0.02, x1 + 0.27, -e, e, CEIL - GATE_T, CEIL + 0.004, m["pc"], parent=P)   # 後ろの門の上の板は会社の色1（後ろから持ち主が分かる）
    for o in P.children:   # 屋根と柱の影は落とさない（積み荷が暗く沈み、空の床に斜めの線が出る）
        if o.name.startswith(("roof", "gate", "gband")):
            o.visible_shadow = False
    a, b = xm - 0.1, x1 + 0.3
    if row == "Moebel":
        furniture(P, m, a, b)
    elif row == "canned_food":
        food_boxes.stack(P, "tr95", a, b, 1.04, DECK, 2.62, SCALE)


def furniture(P, m, x0, x1):
    """積んだ家具。長い荷台では 2 組並べる（2 組目は左右が逆）"""
    sets = max(1, round((x0 - x1) / 4.4))
    w = (x0 - x1) / sets
    for i in range(sets):
        group(P, m, f"g{i}", x0 - i * w, x0 - (i + 1) * w + (0.08 if i < sets - 1 else 0.0), -1 if i % 2 else 1)


def group(P, m, g, x0, x1, q):
    """家具 1 組（前から後ろへ）: 衣装だんす・冷蔵庫と箱・長椅子・紙の箱と洗濯機と敷物。q = 左右の向き"""
    t, z0 = x0 - x1, DECK

    def put(name, xa, xb, ya, yb, za, zb, key, bevel=0.02):
        y0, y1 = sorted((q * ya, q * yb))
        return box(g + name, xb, xa, y0, y1, za, zb, m[key], bevel=bevel, seg=3 if bevel > 0.05 else 2, parent=P)
    a = x0 - t * 0.26
    put("wd", x0, a, -1.0, 1.0, z0, 2.62, "walnut")
    put("wdt", x0 + 0.02, a - 0.03, -1.04, 1.04, 2.56, 2.68, "walnut_dk")
    for s in (-1, 1):
        for k in (0, 1):
            h = (x0 - a) / 2
            side_box(P, f"{g}wdp{s}{k}", s, 1.0, a + k * h + 0.07, a + (k + 1) * h - 0.07, z0 + 0.3, 2.44, m["walnut_dk"], 0.016)
    b, c = a - 0.1, a - 0.1 - t * 0.16
    put("fr", b, c, 0.1, 1.0, z0, 2.46, "enamel", 0.07)
    side_box(P, g + "frl", q, 1.0, c + 0.03, b - 0.03, 1.94, 2.0, m["cover_dk"], 0.01)
    put("tb", b, c, -1.0, 0.0, z0, 1.94, "carton", 0.015)
    put("tb2", b - 0.05, c + 0.06, -0.94, -0.1, 1.945, 2.3, "carton", 0.015)
    e, f = c - 0.12, c - 0.12 - t * 0.3
    put("sb", e, f, -0.95, 1.0, z0, z0 + 0.5, "sofa", 0.08)       # 長椅子（背もたれは奥）
    put("sk", e, f, -1.0, -0.56, z0 + 0.2, 2.24, "sofa", 0.1)
    for k, x in enumerate((e, f + 0.26)):
        put(f"sa{k}", x + 0.01, x - 0.27, -0.9, 1.012, z0 + 0.1, z0 + 0.8, "sofa", 0.09)
    h = f - 0.1
    for k, (xa, xb, ya, yb, za, zb) in enumerate(((h, x1, 0.03, 1.0, z0, 1.82), (h - 0.06, x1 + 0.03, -0.1, 0.94, 1.83, 2.4))):
        put(f"ct{k}", xa, xb, ya, yb, za, zb, "carton", 0.015)
        xc = (xa + xb) / 2
        put(f"cta{k}", xc + 0.06, xc - 0.06, ya - 0.012, yb + 0.012, za + 0.02, zb + 0.012, "tape", 0.0)
    # 洗濯機: 真後ろ（nw）で、床と似た茶の箱だけにならないように、白い面を後ろへ向ける
    put("wm", h, x1, -1.0, -0.03, z0, 1.8, "enamel", 0.04)
    cyl(g + "wmd", x1, q * -0.515, z0 + 0.3, 0.2, 0.03, "x", m["cover_dk"], verts=20, parent=P)
    cyl(g + "rug", (h + x1) / 2, q * -0.6, 1.99, 0.17, (h - x1) * 0.94, "x", m["band"], verts=18, parent=P)   # 巻いた敷物


def build(variant):
    row, d = split_variant(variant)
    P = place("furniture_truck_3", d, SCALE)
    m = materials(bed_materials)
    cab(P, m, intake=False)
    chassis(P, m)
    bed(P, m, BED_X + 0.06, -L, row)
    return P
