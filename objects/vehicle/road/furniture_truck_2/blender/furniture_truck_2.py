"""混載用のトラックの 2 代目（pak256_furniture_truck_2。1960 年）の Blender モデル（#1088）。MIT License。

緑がかった灰の低いあおり戸を立てた木の床。積んだ絵は、衣装だんす・白い冷蔵庫・長椅子・巻いた敷物・紙の箱。

tools/blender/run.py が読む（docs/blender-art.md の「モデルの決まり」）。変種は "<行>_<向き>"（行 = empty・Moebel・canned_food、向きは V.DIRECTIONS）。
運転台と車台は tools/blender/truck_1960_parts.py（3 台で共通）で、このファイルは荷台と積み荷だけ。
"""
import food_boxes
import vehicles as V
from common import box, cyl, mat
from road_vehicle_parts import lin, place, split_variant
from truck_1960_parts import FLOOR, HW, L, SCALE, cab, chassis, materials
from body_parts import side_box

CELL = 256
ORIGIN_Y = 192
ROWS = ("empty", "Moebel", "canned_food")
VARIANTS = tuple(f"{r}_{d}" for r in ROWS for d in V.DIRECTIONS)


def bed_materials(m):
    m["cut"] = mat("tr60_cut", lin((222, 184, 128), 1.05), rough=0.8, noise=(20.0, 0.1))
    m["plank"] = mat("tr60_plank", lin((150, 120, 84), 1.1), rough=0.8, noise=(6.0, 0.1), bump=(30, 0.12))
    m["side"] = mat("tr60_side", lin((126, 142, 116), 1.12), rough=0.6, noise=(4.0, 0.05))
    m["side_dk"] = mat("tr60_side_dk", lin((84, 98, 80), 1.05), rough=0.6)
    m["walnut"] = mat("tr60_walnut", lin((124, 78, 46), 1.15), rough=0.4, spec=0.5, noise=(8.0, 0.1))
    m["walnut_dk"] = mat("tr60_walnut_dk", lin((86, 54, 34), 1.1), rough=0.45)
    m["enamel"] = mat("tr60_enamel", lin((226, 226, 218)), rough=0.3, spec=0.6)
    m["sofa"] = mat("tr60_sofa", lin((196, 146, 52), 1.12), rough=0.95, noise=(8.0, 0.06))
    m["carton"] = mat("tr60_carton", lin((190, 150, 104), 1.08), rough=0.85, noise=(5.0, 0.05))
    m["tape"] = mat("tr60_tape", lin((142, 104, 66)), rough=0.8)
    m["rug"] = mat("tr60_rug", lin((160, 56, 52), 1.1), rough=0.95, noise=(12.0, 0.1))


def bed_furniture(P, m, x0, row):
    """混載用: 低いあおり戸（緑がかった灰の板）を立てた木の床。前に高い鳥居の枠"""
    x0 -= 0.1
    z0, z1 = FLOOR + 0.12, FLOOR + 0.58
    box("ff", -L + 0.035, x0 - 0.015, -HW + 0.035, HW - 0.035, FLOOR - 0.06, FLOOR + 0.06, m["rail"], parent=P)
    box("fw", -L + 0.08, x0 - 0.05, -HW + 0.08, HW - 0.08, FLOOR + 0.06, z0, m["plank"], parent=P)
    n, w = 3, (x0 + L - 0.04) / 3
    for s in (-1, 1):
        for k in range(n):
            a = x0 - 0.01 - k * w
            side_box(P, f"ds{s}{k}", s, HW - 0.02, a - 0.045, a - w + 0.045, FLOOR + 0.02, z1, m["side"], 0.0, depth=0.08)
            side_box(P, f"dk{s}{k}", s, HW - 0.02, a - 0.12, a - w + 0.12, FLOOR + 0.26, FLOOR + 0.35, m["side_dk"], 0.014, depth=0.05)
        for k in range(n + 1):
            x = min(x0 - 0.05, max(-L + 0.07, x0 - k * w))
            side_box(P, f"dp{s}{k}", s, HW - 0.02, x - 0.05, x + 0.05, FLOOR - 0.02, z1 + 0.03, m["rail"], 0.018, depth=0.1)
    box("dr", -L + 0.02, -L + 0.1, -HW + 0.12, HW - 0.12, FLOOR + 0.02, z1, m["side"], parent=P)
    box("drk", -L + 0.006, -L + 0.05, -HW + 0.2, HW - 0.2, FLOOR + 0.26, FLOOR + 0.35, m["side_dk"], parent=P)
    box("df", x0 - 0.07, x0, -HW + 0.04, HW - 0.04, FLOOR + 0.02, 1.75, m["side"], parent=P)
    for y in (-HW + 0.12, 0.0, HW - 0.12):
        box(f"dfp{y:.1f}", x0 - 0.03, x0 + 0.05, y - 0.08, y + 0.08, FLOOR, 2.2, m["rail"], parent=P)
    box("dft", x0 - 0.042, x0 + 0.062, -HW + 0.06, HW - 0.06, 2.12, 2.24, m["rail"], parent=P)
    if row == "Moebel":
        furniture(P, m, x0 - 0.14, z0)
    elif row == "canned_food":   # 家具の範囲と、一番高い紙の箱の高さ
        food_boxes.stack(P, "tr60", x0 - 0.14, -L + 0.16, 1.0, z0, 2.36, SCALE)


def furniture(P, m, x0, z0):
    """積んだ家具: 衣装だんす・白い冷蔵庫・長椅子・巻いた敷物・紙の箱（前から後ろへ）"""
    x1 = -L + 0.16
    t = (x0 - x1)
    a = x0 - t * 0.3     # 衣装だんす（全幅）
    box("wd", a, x0, -1.0, 1.0, z0, 2.3, m["walnut"], bevel=0.02, parent=P)
    box("wdt", a - 0.03, x0 + 0.03, -1.04, 1.04, 2.24, 2.36, m["walnut_dk"], bevel=0.02, parent=P)
    for s in (-1, 1):
        for k in (0, 1):
            u = a + 0.09 + k * (x0 - a - 0.09) / 2
            side_box(P, f"wdp{s}{k}", s, 1.0, u, u + (x0 - a - 0.27) / 2, z0 + 0.45, 2.16, m["walnut_dk"], 0.016)
    b = a - 0.08
    c = b - t * 0.15     # 冷蔵庫（右）と、横に立てた机の板（左）
    box("fr", c, b, 0.12, 1.0, z0, 2.3, m["enamel"], bevel=0.09, seg=3, parent=P)
    side_box(P, "frl", 1, 1.0, c + 0.02, b - 0.02, 1.78, 1.84, m["under"], 0.01)
    side_box(P, "frh", 1, 1.0, c + 0.08, c + 0.16, 1.9, 2.12, m["under"], 0.02)
    box("tb", c, b, -1.0, -0.02, z0, 2.06, m["plank"], bevel=0.03, parent=P)
    e = c - 0.1
    f = e - t * 0.3      # 長椅子（右を向く。背もたれは左）
    box("sb", f, e, -0.95, 1.0, z0, z0 + 0.62, m["sofa"], bevel=0.09, seg=3, parent=P)
    box("sk", f, e, -1.0, -0.52, z0 + 0.3, 2.14, m["sofa"], bevel=0.12, seg=3, parent=P)
    for k, x in enumerate((e - 0.26, f)):
        box(f"sa{k}", x - 0.012, x + 0.272, -0.9, 1.012, z0 + 0.2, z0 + 0.92, m["sofa"], bevel=0.1, seg=3, parent=P)
    cyl("rug", (e + f) / 2, 0.36, z0 + 0.62 + 0.17, 0.2, e - f + 0.1, "x", m["rug"], verts=20, parent=P)
    for s in (-1, 1):
        cyl(f"ruge{s}", (e + f) / 2 + s * ((e - f) / 2 + 0.05), 0.36, z0 + 0.62 + 0.17, 0.12, 0.03, "x", m["cut"], verts=16, parent=P)
    g = f - 0.08         # 紙の箱 3 つ
    for k, (xa, xb, ya, yb, za, zb) in enumerate(((x1, g, -1.0, 1.0, z0, 1.78), (x1 + 0.02, g - 0.3, -0.92, 0.2, 1.79, 2.36), (x1 + 0.1, g - 0.05, 0.28, 0.96, 1.79, 2.16))):
        box(f"ct{k}", xa, xb, ya, yb, za, zb, m["carton"], bevel=0.015, parent=P)
        xm, ym = (xa + xb) / 2, (ya + yb) / 2
        box(f"cta{k}", xm - 0.06, xm + 0.06, ya - 0.012, yb + 0.012, za + 0.02, zb + 0.012, m["tape"], parent=P)
        if k == 0:
            box("ctm", xa - 0.012, xb + 0.0, ya - 0.008, yb + 0.008, (za + zb) / 2 - 0.03, (za + zb) / 2 + 0.03, m["tape"], parent=P)


def build(variant):
    row, d = split_variant(variant)
    P = place("furniture_truck_2", d, SCALE)
    m = materials(bed_materials)
    x0 = cab(P, m)
    chassis(P, m, x0)
    bed_furniture(P, m, x0, row)
    return P
