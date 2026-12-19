"""道路の車両（バス・郵便・石炭・長物用・混載用のトラック）の絵と表を書き出す（docs/vehicles.md・#41・#42・#59・#249）。MIT License。
絵は仮（箱を組んだ物）で、見た目は後から描き直す。

長さと描画位置は tools/vehicles.py の決まりで決める。画面の大きさは pak128 の同じ種類の手本の 2 倍（`target_px`。長さ・幅・高さ。
docs/standards.md の 4 章「大きさ」）。`length` はその長さから決め、幅と高さは実物の値に `scale` の倍率を掛けて描く。
8 方向を 256px のセルに横に並べたシート（2048x256。積み荷の絵がある車両は
2 行目に積んだ絵を足した 2048x512）を車両ごとに `<種類>/<名前>.png` に、表を `<名前>.yaml` に書く。値（登場年・速さ・定員・費用）は
docs/vehicles.md の表。車両を足すときは `VEHICLES` に 1 件足す（絵の組み方は 2 通り）:
- `style: panel`: 車体の長さを前から割った部分（`parts`）を、全幅の箱として組む（バス・郵便のトラック）。
- `style: boxes`: 前後の端と幅・高さを持つ箱（`boxes`）を重ねる（石炭・長物用・混載用のトラック）。
  `boxes_rows` に、シートの行ごとの箱の並びを書く（0 行 = 空、1 行から積んだ絵）。積み荷の箱（kind が `coal`・`load`）は荷台
  （kind が `bed`・`deck`）の上に載せる。積み荷の貨物ごとに絵を分けるときは `freight_types` に貨物の名前を並べる（1 行目から。表に
  `freightimagetype` が出る）。

使い方（Pillow が要る。書き出した PNG と表は git に入れる）:
    python -X utf8 objects/vehicle/road/draw_vehicles.py
試験の印（車体の地面の枠と基準点）を重ねた絵を別の場所に書くとき（描画位置を確かめる試験用。git に入れない）:
    python -X utf8 objects/vehicle/road/draw_vehicles.py --marker --out build/vehicle_marker
一部の車両だけ書くとき: `--only pak256_coal_truck`（名前は何回でも）。
"""
import argparse
import os
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "..", "tools"))
import vehicle_art  # noqa: E402
import vehicles as V  # noqa: E402
from vehicle_art import SS, Canvas  # noqa: E402

SKIRT = (40, 40, 44)  # 車輪のあたりの暗い帯
GLASS = (58, 72, 88)
INSIDE = (84, 88, 96)  # 空の荷台の内側（上から見える底）

VIEW = (1.0, 1.0)  # 見る側（画面の手前 = x + y の大きい側）

# --- 石炭のトラックの箱 ---
# (前の端, 後ろの端, 幅, 下の高さ, 上の高さ, 色, 種類)。端は基準点から車体の前を正にした m（前の端 = 0、後ろの端 = -length × 1.65）。
# 長さは dat の length（単位）× 1.65m に合わせる。運転席は 2.1m の 1.3 倍・荷台はその後ろ全部。幅は実物の 1.22 倍
COAL_REAL_LENGTH_M = 7.0  # 実物の長さ（仮。2 軸の貨物車の大きさ）
COAL_WIDTH_M = 2.5
COAL_LENGTH = 8  # dat の length。手本（pak128 の Bulk_Truck_2）の 2 倍の長さ 86px から
COAL_SCALE = (1.22, 1.87)  # (幅, 高さ) の倍率
COAL_DRAW_WIDTH_M = COAL_WIDTH_M * COAL_SCALE[0]
_L = COAL_LENGTH * V.M_PER_UNIT
CAB_M = 2.1 * 1.3
CHASSIS = (0.0, -_L, 2.1 * COAL_SCALE[0], 0.0, 0.6, (40, 40, 44), "chassis")  # 車輪のあたりの暗い帯（全長）
CAB = (0.0, -CAB_M, COAL_DRAW_WIDTH_M, 0.6, 2.7, (176, 52, 44), "cab")  # 運転席（赤）
BED = (-CAB_M, -_L, COAL_DRAW_WIDTH_M, 0.6, 2.2, (118, 124, 132), "bed")  # 荷台（灰色の鉄）
# 積んだ石炭の山（荷台の内側）。荷台の壁より少し高い
COAL = (-CAB_M - 0.25, -_L + 0.2, COAL_DRAW_WIDTH_M - 0.4, 2.2, 2.55, (30, 30, 34), "coal")
PARTS_EMPTY = (CHASSIS, CAB, BED)
PARTS_LOADED = (CHASSIS, CAB, BED, COAL)

# --- 長物用のトラックと混載用のトラック（#249）の箱 ---
# 平らな荷台（kind "deck"）に、積み荷の箱（kind "load"）を載せる。端と高さの意味は石炭のトラックと同じ。
# 積み荷の箱は荷台の内側（運転席の後ろ〜車体の後ろの端）に収め、車体全体の外接枠は運転席・荷台が決める。
LOG_REAL_LENGTH_M = 7.0
LOG_LENGTH = 8  # 手本（pak128 の Planck_Truck_0、43px）の 2 倍 86px から
LOG_SCALE = (1.40, 1.87)  # (幅, 高さ) の倍率
LOG_DRAW_WIDTH_M = 2.5 * LOG_SCALE[0]
LOG_CHASSIS = (0.0, -_L, 2.1 * LOG_SCALE[0], 0.0, 0.6, (40, 40, 44), "chassis")
LOG_CAB = (0.0, -CAB_M, LOG_DRAW_WIDTH_M, 0.6, 2.7, (62, 112, 72), "cab")  # 運転席（緑）
LOG_DECK = (-CAB_M, -_L, LOG_DRAW_WIDTH_M, 0.6, 1.0, (104, 90, 72), "deck")  # 平らな荷台
# 木材: 丸太を 2 段に積む（下は幅いっぱい、上は幅の半分ほど）
LOG_LOGS = (
    (-CAB_M - 0.25, -_L + 0.15, LOG_DRAW_WIDTH_M - 0.3, 1.0, 1.8, (92, 62, 38), "load"),
    (-CAB_M - 0.45, -_L + 0.35, LOG_DRAW_WIDTH_M * 0.55, 1.8, 2.5, (116, 80, 48), "load"),
)
# 板: 淡い色の板の束を、幅を絞って高く積む
LOG_PLANKS = ((-CAB_M - 0.25, -_L + 0.15, LOG_DRAW_WIDTH_M - 0.7, 1.0, 2.3, (216, 182, 116), "load"),)
LOG_ROWS = (
    (LOG_CHASSIS, LOG_CAB, LOG_DECK),  # 0 行 = 空
    (LOG_CHASSIS, LOG_CAB, LOG_DECK) + LOG_LOGS,  # 1 行 = Holz
    (LOG_CHASSIS, LOG_CAB, LOG_DECK) + LOG_PLANKS,  # 2 行 = Bretter
)

MIX_REAL_LENGTH_M = 7.0
MIX_LENGTH = 8  # 手本（pak128 の Goods_Truck_0、47px）の 2 倍 94px から
MIX_SCALE = (1.40, 1.80)
MIX_DRAW_WIDTH_M = 2.5 * MIX_SCALE[0]
MIX_CHASSIS = (0.0, -_L, 2.1 * MIX_SCALE[0], 0.0, 0.6, (40, 40, 44), "chassis")
MIX_CAB = (0.0, -CAB_M, MIX_DRAW_WIDTH_M, 0.6, 2.7, (52, 86, 152), "cab")  # 運転席（青）
MIX_DECK = (-CAB_M, -_L, MIX_DRAW_WIDTH_M, 0.6, 1.0, (104, 96, 88), "deck")
# 家具などの箱を 3 つ、前から順に並べる（色も高さも違う）
_MB = -CAB_M
MIX_LOAD = (
    (_MB - 0.2, _MB - 3.5, MIX_DRAW_WIDTH_M - 0.3, 1.0, 2.5, (176, 130, 80), "load"),
    (_MB - 3.7, _MB - 7.0, MIX_DRAW_WIDTH_M - 0.5, 1.0, 2.0, (96, 132, 100), "load"),
    (_MB - 7.2, -_L + 0.15, MIX_DRAW_WIDTH_M - 0.3, 1.0, 2.6, (178, 100, 84), "load"),
)
MIX_ROWS = (
    (MIX_CHASSIS, MIX_CAB, MIX_DECK),
    (MIX_CHASSIS, MIX_CAB, MIX_DECK) + MIX_LOAD,
)
LOAD_KINDS = ("coal", "load")
BED_KINDS = ("bed", "deck")

# --- 路線バスの世代 2（kind "city_bus"、#676）---
# 下は赤、窓から上はクリームの 2 色。窓の下の帯は会社の色（下に塗る色は、縮めた縁に混ざっても目立たない灰色）
CITY_RED = (176, 50, 44)
CITY_CREAM = (234, 226, 204)
CITY_ROOF = (204, 206, 208)  # 屋根は淡い灰色（今のバスのクリームの屋根と上から見分ける）
CITY_BAND = (128, 128, 132)
CITY_LAMP = (240, 228, 170)
# 高さ（m）: 帯・窓・窓の上のクリームの帯・屋根の丸み（縁を面取りした高さと、内へ寄せる幅）
CITY_BAND_Z = (1.2, 1.5)
CITY_WIN_Z = (1.58, 2.62)
CITY_FRONT_WIN_Z = (1.55, 2.7)
CITY_ROUND_Z = 0.32  # 屋根の縁の面取りの高さ
CITY_ROUND_IN = 0.3  # 屋根の縁の面取りで内へ寄せる幅（m）

# --- 郵便のトラックの世代 2（kind "post_cab"・"post_van"、#677）---
# 郵便の黄色の箱。前の面が平らなキャブオーバーの運転席と荷台の箱がほぼ一続き（運転席の屋根を少しだけ低く）。
# 箱の側面に細い赤の帯、後ろの面に観音開きの扉の合わせ目。高さ 1m は約 7px（scale 1.18）
POST_YELLOW = (240, 200, 60)
POST_ROOF = (246, 222, 128)  # 屋根は淡い黄色
POST_RED = (196, 40, 36)
POST_SEAM = (150, 118, 30)  # 扉の合わせ目（黄色を暗くした色）
POST_LAMP = (250, 240, 190)
POST_STRIPE_Z = (1.12, 1.30)  # 箱の側面の赤の帯（1px）
POST_WIN_Z = (1.4, 2.1)  # 運転席の窓（上に屋根の面取りとの間の縁を 1px 残す）
POST_ROUND_Z = 0.3  # 屋根の縁の面取りの高さ
POST_ROUND_IN = 0.28  # 屋根の縁の面取りで内へ寄せる幅（m）
POST_VAN_H = 3.1  # 荷台の箱の高さ。屋根の縁を丸めた分、外接枠を今の郵便のトラック（3.0m の角のある箱）にそろえる
POST_CAB_H = 2.5  # 運転席の高さ。前が奥になる向き（w・n・nw）で、外接枠を今の郵便のトラックにそろえ、決まりの枠（部分の高さの箱）と ±2px に収まる上限
POST_CAB_FRONT_IN = 0.3  # 運転席の屋根の前の縁を、ほかの縁より余分に後ろへ寄せる幅（m。前を丸く見せる）

# 車両の表。値は pak128 の同じ種類を目安にした（docs/vehicles.md の表に理由）。
# panel の parts: 車体の部分。(前からの位置の始め, 終わり, 高さ m, 車体の色, 帯の色 or None, 窓の種類)。位置は車体の長さの 0〜1。
VEHICLES = [
    {
        "name": "pak256_bus", "dir": "bus", "stem": "bus", "title": "bus", "style": "panel",
        "real_length_m": 12.0, "width_m": 2.5, "standards": "バス",  # standards: docs/standards.md の 4 章の表の行（表には書き出さない）
        # 手本は pak128 の S_Kroytor_Ikarus-260（49,11,12）と Man_Lions_City（51,11,12）の平均の 2 倍
        "target_px": (100, 22, 24), "length": 9, "scale": (1.22, 1.30),
        "engine_type": "diesel", "freight": "Passagiere", "payload": 69, "power": 64, "speed": 40, "gear": 95,
        "weight": 15, "sound": "pak256_bus.wav", "cost": 984000, "runningcost": 90, "intro_year": 1930, "retire_year": 1966,
        "parts": [(0.0, 1.0, 3.2, (214, 196, 150), (52, 112, 84), "bus")],
        "player_band": True,  # 窓の下の帯を会社の色にする（docs/player-color.md）
        "blender": True,  # 絵は Blender で描く（bus/blender/render_bus.py。#682）。ここでは表だけ書く（--marker の試験の絵は Pillow で描く）
    },
    {
        # 路線バスの世代 2（#676）。1958 年ごろの形: 平らな前面・大きな窓・丸い屋根の縁・赤とクリームの 2 色（draw_city_bus）
        "name": "pak256_city_bus", "dir": "city_bus", "stem": "city_bus", "title": "city_bus", "style": "panel",
        "real_length_m": 12.0, "width_m": 2.5, "standards": "バス",  # 大きさは今のバスと同じ行
        "target_px": (100, 22, 24), "length": 9, "scale": (1.22, 1.30),
        # 値は pak128 の S_Kroytor_LiAZ-677 の機能上の数値（絵は使っていない）
        "engine_type": "diesel", "freight": "Passagiere", "payload": 65, "power": 105, "speed": 60, "gear": 100,
        "weight": 23, "sound": "pak256_bus.wav", "cost": 1792000, "runningcost": 110, "intro_year": 1958,
        # 高さ 3.3m: 屋根の縁を丸めた分、外接枠が今のバス（3.2m の角のある箱）より 1px 低くなるので、天井を 0.1m 上げてそろえた
        "parts": [(0.0, 1.0, 3.3, CITY_RED, CITY_BAND, "city_bus")],
        "player_band": True,  # 窓の下の帯を会社の色にする（docs/player-color.md）
    },
    {
        "name": "pak256_mail_truck", "dir": "mail_truck", "stem": "mail_truck", "title": "mail_truck", "style": "panel",
        "real_length_m": 7.0, "width_m": 2.2, "standards": "郵便のトラック",
        # 手本は pak128 の Mail_Truck_2（34,12,11）の 2 倍
        "target_px": (68, 24, 22), "length": 6, "scale": (1.62, 1.18),
        "engine_type": "diesel", "freight": "Post", "payload": 30, "power": 55, "speed": 45, "gear": 50,
        "weight": 3, "sound": "pak256_truck.wav", "cost": 573000, "runningcost": 41, "intro_year": 1930, "retire_year": 1965,
        "parts": [
            (0.0, 0.3, 2.3, (190, 52, 44), None, "cab"),  # 運転席
            (0.3, 1.0, 3.0, (200, 62, 52), (236, 220, 120), "van"),  # 荷台の箱
        ],
    },
    {
        # 郵便のトラックの世代 2（#677）。1957 年ごろの郵便バン: 黄色の箱・キャブオーバーの運転席・丸い屋根の縁（draw_post_truck）
        "name": "pak256_post_truck", "dir": "post_truck", "stem": "post_truck", "title": "post_truck", "style": "panel",
        "real_length_m": 7.0, "width_m": 2.2, "standards": "郵便のトラック",  # 大きさは今の郵便のトラックと同じ行
        "target_px": (68, 24, 22), "length": 6, "scale": (1.62, 1.18),
        # 値は pak128 の RVg_Post_Truck_1 の機能上の数値（絵は使っていない）
        "engine_type": "diesel", "freight": "Post", "payload": 50, "power": 91, "speed": 65, "gear": 75,
        "weight": 8, "sound": "pak256_truck.wav", "cost": 1008000, "runningcost": 54, "intro_year": 1957,
        "parts": [
            (0.0, 0.25, POST_CAB_H, POST_YELLOW, None, "post_cab"),  # 運転席（屋根は箱より少し低い）
            (0.25, 1.0, POST_VAN_H, POST_YELLOW, POST_RED, "post_van"),  # 荷台の箱
        ],
    },
    {
        "name": "pak256_coal_truck", "dir": "coal_truck", "stem": "coal_truck", "title": "石炭のトラック", "style": "boxes",
        "real_length_m": COAL_REAL_LENGTH_M, "width_m": COAL_WIDTH_M, "standards": "石炭のトラック",
        # 手本は pak128 の Bulk_Truck_2（43,11,14）の 2 倍
        "target_px": (86, 22, 28), "length": COAL_LENGTH, "scale": COAL_SCALE,
        "engine_type": "diesel", "freight": "Kohle", "payload": 6, "power": 30, "speed": 42, "gear": 80,
        "weight": 2, "sound": "pak256_truck.wav", "cost": 157000, "runningcost": 12, "intro_year": 1930,
        "note": "値は pak128 の Praga_N_bulk に合わせた（docs/vehicles.md の表）。",
        "boxes_rows": (PARTS_EMPTY, PARTS_LOADED),  # 0 行 = 空、1 行 = 積んだ（freightimage）
    },
    {
        "name": "pak256_log_truck", "dir": "log_truck", "stem": "log_truck", "title": "長物用のトラック", "style": "boxes",
        "real_length_m": LOG_REAL_LENGTH_M, "width_m": 2.5, "standards": "長物用のトラック",
        # 手本は pak128 の Planck_Truck_0（43,12,…）の 2 倍
        "target_px": (86, 24, 28), "length": LOG_LENGTH, "scale": LOG_SCALE,
        "engine_type": "diesel", "freight": "Holz", "payload": 9, "power": 45, "speed": 50, "gear": 100,
        "weight": 4, "sound": "pak256_truck.wav", "cost": 364000, "runningcost": 23, "intro_year": 1930,
        "note": "値は pak128 の Wood_Truck_1 に合わせた（docs/vehicles.md の表）。木材（Holz）と板（Bretter）は同じ分類。",
        "boxes_rows": LOG_ROWS,
        "freight_types": ("Holz", "Bretter"),  # 1 行目から、積み荷ごとの絵（freightimagetype の順）
    },
    {
        "name": "pak256_furniture_truck", "dir": "furniture_truck", "stem": "furniture_truck", "title": "混載用のトラック", "style": "boxes",
        "real_length_m": MIX_REAL_LENGTH_M, "width_m": 2.5, "standards": "混載用のトラック",
        # 手本は pak128 の Goods_Truck_0（47,15,16）の 2 倍（幅は郵便のトラックと同じ 24px に絞った）
        "target_px": (94, 24, 30), "length": MIX_LENGTH, "scale": MIX_SCALE,
        "engine_type": "diesel", "freight": "Moebel", "payload": 8, "power": 35, "speed": 45, "gear": 70,
        "weight": 3, "sound": "pak256_truck.wav", "cost": 415000, "runningcost": 30, "intro_year": 1930,
        "note": "値は pak128 の Goods_Truck_5 に合わせた（docs/vehicles.md の表）。",
        "boxes_rows": MIX_ROWS,
    },
]


def shade(color, k):
    return tuple(max(0, min(255, int(c * k))) for c in color)


def lerp(a, b, t):
    return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)


def part_corners(corners, t0, t1):
    """車体の地面の四隅（前の右・前の左・後の左・後の右）から、前から t0〜t1 の部分の四隅を出す。"""
    fr, fl, bl, br = corners
    return (lerp(fr, br, t0), lerp(fl, bl, t0), lerp(fl, bl, t1), lerp(fr, br, t1))


def body_box(spec):
    """車体の長さ（dat の length）。"""
    return spec["length"]


def corners(direction, part):
    """boxes の箱の地面の四隅（前の右・前の左・後の左・後の右。タイルの単位）。"""
    front, back, width = part[0], part[1], part[2]
    # footprint は「基準点から前の端までの単位」と「長さ（単位）」を取る。端を m から単位に直して渡す
    return V.footprint(direction, (front - back) / V.M_PER_UNIT, width, front / V.M_PER_UNIT)


def depth(direction, part):
    """箱の奥行き（画面の手前ほど大きい。x + y）。描く順を決める。"""
    return sum(p[0] + p[1] for p in corners(direction, part)) / 4


def visible_faces(box, cx, cy):
    """箱の地面の四隅から、見る側（VIEW）を向く側面を (a, b, 明るさ, 前の面か) で返す。cx, cy は箱が広がる向きを決める中心。"""
    fr, fl, bl, br = box
    for a, b, k, is_front in ((fr, fl, 1.0, True), (fl, bl, 0.85, False), (bl, br, 0.7, False), (br, fr, 0.85, False)):
        nx, ny = b[1] - a[1], -(b[0] - a[0])
        mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
        if nx * (mx - cx) + ny * (my - cy) < 0:
            nx, ny = -nx, -ny
        if nx * VIEW[0] + ny * VIEW[1] <= 1e-9:
            continue
        yield a, b, k, is_front


def box_faces(box):
    """箱の 4 つの側面を (始めの角の番号, 終わりの角の番号, 明るさ, 名前, 見えるか) で返す。明るさと見えるかは visible_faces と同じ。
    名前は front（前）・left（左の側面。前の角から後ろへ）・back（後ろ）・right（右の側面。後ろの角から前へ）。"""
    cx = (box[0][0] + box[2][0]) / 2
    cy = (box[0][1] + box[2][1]) / 2
    for i, j, k, name in ((0, 1, 1.0, "front"), (1, 2, 0.85, "left"), (2, 3, 0.7, "back"), (3, 0, 0.85, "right")):
        a, b = box[i], box[j]
        nx, ny = b[1] - a[1], -(b[0] - a[0])
        mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
        if nx * (mx - cx) + ny * (my - cy) < 0:
            nx, ny = -nx, -ny
        yield i, j, k, name, nx * VIEW[0] + ny * VIEW[1] > 1e-9


def inset_box(box, inset_m):
    """箱の地面の四隅を、四辺とも inset_m（m）だけ内へ寄せる（屋根の面取りの上の縁）。"""
    fr, fl, bl, br = box
    d = inset_m / V.M_PER_TILE

    def unit(p, q):
        x, y = q[0] - p[0], q[1] - p[1]
        n = (x * x + y * y) ** 0.5
        return x / n, y / n

    back = unit(fr, br)  # 前から後ろへ
    left = unit(fr, fl)  # 右から左へ
    out = []
    for p, sl, sw in ((fr, 1, 1), (fl, 1, -1), (bl, -1, -1), (br, -1, 1)):
        out.append((p[0] + (back[0] * sl + left[0] * sw) * d, p[1] + (back[1] * sl + left[1] * sw) * d))
    return tuple(out)


def draw_city_bus(c, box, height, body, band, player):
    """路線バスの世代 2（#676）の 1 つの部分。下は赤、窓から上はクリーム。窓の下に会社の色の帯。
    前は平らで、2 枚の大きな窓（行き先の表示は窓と 1px の隙間で溶けるので描かない）。左の側面の前に運転席の窓、右の側面の前に扉。屋根の縁は面取りして丸く見せる。"""
    shoulder = height - CITY_ROUND_Z
    faces = list(box_faces(box))
    for i, j, k, name, seen in faces:
        if not seen:
            continue
        a, b = box[i], box[j]

        def span(f0, f1):
            """前からの位置 f0〜f1（車体の長さの 0〜1）を、この側面の a→b の位置にする。"""
            return (f0, f1) if name == "left" else (1 - f1, 1 - f0)

        def win(t0, t1, z0, z1, color=GLASS):
            c.quad(lerp(a, b, t0), lerp(a, b, t1), z0, z1, shade(color, k))

        c.quad(a, b, 0.0, 0.5, shade(SKIRT, k))
        c.quad(a, b, 0.5, shoulder, shade(body, k))
        c.quad(a, b, CITY_BAND_Z[1], shoulder, shade(CITY_CREAM, k))
        c.quad(a, b, CITY_BAND_Z[0], CITY_BAND_Z[1], shade(band, k), k if player else None)
        if name == "front":
            win(0.07, 0.46, *CITY_FRONT_WIN_Z)  # 2 枚の窓（間の柱は 1〜2px 残る幅）
            win(0.54, 0.93, *CITY_FRONT_WIN_Z)
            win(0.08, 0.2, 0.72, 0.95, color=CITY_LAMP)
            win(0.8, 0.92, 0.72, 0.95, color=CITY_LAMP)
        elif name == "back":
            win(0.22, 0.78, 1.9, 2.55)
        else:
            if name == "left":
                win(*span(0.012, 0.085), *CITY_WIN_Z)  # 運転席の窓
            else:
                win(*span(0.012, 0.085), 0.62, CITY_WIN_Z[1])  # 扉（帯を切って下まで）
            n, f0, f1, gap = 6, 0.1, 0.975, 0.014
            step = (f1 - f0 + gap) / n
            for p in range(n):
                win(*span(f0 + p * step, f0 + p * step + step - gap), *CITY_WIN_Z)
    # 屋根の縁の面取り。見えない向きの面を先に塗る（箱は凸なので、見える面が後から正しく覆う）
    top = inset_box(box, CITY_ROUND_IN)
    for i, j, k, name, seen in sorted(faces, key=lambda f: f[4]):
        c.poly([c.scr(box[i], shoulder), c.scr(box[j], shoulder), c.scr(top[j], height), c.scr(top[i], height)],
               shade(CITY_CREAM, (k + 1.15) / 2 if seen else 0.9))
    c.top(top, height, shade(CITY_ROOF, 1.05))


def draw_post_truck(c, box, height, body, band, kind):
    """郵便のトラックの世代 2（#677）の 1 つの部分（kind が post_cab = 運転席、post_van = 荷台の箱）。黄色の車体で、屋根の縁は面取りして丸く見せる。
    運転席: 前の面に大きな窓と灯り、右の側面に運転席の扉（窓と後ろの合わせ目）、左の側面に窓。
    荷台の箱: 左右の側面に細い赤の帯、後ろの面に観音開きの扉の合わせ目。"""
    shoulder = height - POST_ROUND_Z
    faces = list(box_faces(box))
    for i, j, k, name, seen in faces:
        if not seen:
            continue
        a, b = box[i], box[j]

        def span(f0, f1):
            """部分の前からの位置 f0〜f1（0〜1）を、この側面の a→b の位置にする。"""
            return (f0, f1) if name == "left" else (1 - f1, 1 - f0)

        def win(t0, t1, z0, z1, color=GLASS):
            c.quad(lerp(a, b, t0), lerp(a, b, t1), z0, z1, shade(color, k))

        c.quad(a, b, 0.0, 0.5, shade(SKIRT, k))
        c.quad(a, b, 0.5, shoulder, shade(body, k))
        if kind == "post_cab":
            if name == "front":
                win(0.07, 0.48, *POST_WIN_Z)  # 2 枚の大きな窓
                win(0.52, 0.93, *POST_WIN_Z)
                win(0.08, 0.2, 0.72, 0.95, color=POST_LAMP)
                win(0.8, 0.92, 0.72, 0.95, color=POST_LAMP)
            elif name == "right":
                # 運転席の扉の窓と、扉の後ろの合わせ目（荷台の箱との境から離して、隙間に見えないようにする）
                win(*span(0.12, 0.68), *POST_WIN_Z)
                win(*span(0.73, 0.8), 0.62, POST_WIN_Z[1], color=POST_SEAM)
            elif name == "left":
                win(*span(0.12, 0.78), *POST_WIN_Z)
        else:
            if name in ("left", "right"):
                c.quad(a, b, *POST_STRIPE_Z, shade(band, k))  # 細い赤の帯
            elif name == "back":
                win(0.47, 0.53, 0.62, shoulder - 0.08, color=POST_SEAM)  # 観音開きの扉の合わせ目
    # 屋根の縁の面取り。見えない向きの面を先に塗る（箱は凸なので、見える面が後から正しく覆う）
    top = inset_box(box, POST_ROUND_IN)
    if kind == "post_cab":
        # 運転席の前の縁は大きく丸める（前の上の角を後ろへ寄せる）。前が奥になる向き（w・n・nw）で、運転席の屋根が
        # 今の郵便のトラックの外接枠より上に出ないようにする
        fr, fl, bl, br = box
        n = ((br[0] - fr[0]) ** 2 + (br[1] - fr[1]) ** 2) ** 0.5
        d = POST_CAB_FRONT_IN / V.M_PER_TILE
        ux, uy = (br[0] - fr[0]) / n * d, (br[1] - fr[1]) / n * d
        top = ((top[0][0] + ux, top[0][1] + uy), (top[1][0] + ux, top[1][1] + uy), top[2], top[3])
    for i, j, k, name, seen in sorted(faces, key=lambda f: f[4]):
        c.poly([c.scr(box[i], shoulder), c.scr(box[j], shoulder), c.scr(top[j], height), c.scr(top[i], height)],
               shade(body, (k + 1.15) / 2 if seen else 0.9))
    c.top(top, height, shade(POST_ROOF, 1.0))


def draw_panel(c, spec, direction, whole):
    """panel: 車体を前から割った部分を全幅の箱として描く。"""
    # 奥の部分から描く（画面の x + y の小さい方が奥）
    parts = sorted(spec["parts"], key=lambda p: sum(
        (q[0] + q[1]) for q in part_corners(whole, p[0], p[1])))
    for t0, t1, height, body, band, kind in parts:
        box = part_corners(whole, t0, t1)
        if kind == "city_bus":
            draw_city_bus(c, box, height, body, band, spec.get("player_band"))
            continue
        if kind in ("post_cab", "post_van"):
            draw_post_truck(c, box, height, body, band, kind)
            continue
        # 面の向きは部分の箱の中心から決める（車体全体の中心からだと、前の部分の後ろの面を手前向きと誤り、前の面に塗り重ねる。#116）
        cx = (box[0][0] + box[2][0]) / 2
        cy = (box[0][1] + box[2][1]) / 2
        for a, b, k, is_front in visible_faces(box, cx, cy):
            c.quad(a, b, 0.0, 0.5, shade(SKIRT, k))
            c.quad(a, b, 0.5, height, shade(body, k))
            if band:
                c.quad(a, b, 0.5, 1.0, shade(band, k), k if spec.get("player_band") else None)
            if kind == "bus":
                if is_front:
                    c.quad(lerp(a, b, 0.1), lerp(a, b, 0.9), 1.5, 2.8, shade(GLASS, k))
                else:
                    c.quad(lerp(a, b, 0.06), lerp(a, b, 0.94), 1.7, 2.6, shade(GLASS, k))
            elif kind == "cab":
                if is_front:
                    c.quad(lerp(a, b, 0.1), lerp(a, b, 0.9), 1.3, 2.1, shade(GLASS, k))
                else:
                    c.quad(lerp(a, b, 0.15), lerp(a, b, 0.85), 1.3, 2.1, shade(GLASS, k))
            elif kind == "van" and not is_front and band:
                c.quad(lerp(a, b, 0.1), lerp(a, b, 0.9), 1.6, 1.9, shade(band, k))  # 郵便の帯
        c.top(box, height, shade(body, 1.15))


def draw_boxes(c, spec, direction, loaded):
    """boxes: 前後の端・幅・高さを持つ箱を奥から重ねる。積み荷（石炭の山・木材・板・箱）は荷台の上に載るので、
    荷台と同じ奥行きとして荷台の後に、低い物から順に描く。loaded は行の番号（0 = 空。True は 1）。"""
    parts = spec["boxes_rows"][int(loaded)]
    bed = next(p for p in parts if p[6] in BED_KINDS)

    def order(p):
        if p[6] in LOAD_KINDS:
            return (depth(direction, bed), 1, p[3], depth(direction, p))
        return (depth(direction, p), 0, 0, 0)

    for part in sorted(parts, key=order):
        box = corners(direction, part)
        fr, fl, bl, br = box
        _, _, _, z0, z1, color, kind = part
        cx = (fr[0] + bl[0]) / 2
        cy = (fr[1] + bl[1]) / 2
        for a, b, k, is_front in visible_faces(box, cx, cy):
            c.quad(a, b, z0, z1, shade(color, k))
            if kind == "cab" and a is fr:  # 運転席の前の面に窓
                c.quad(lerp(a, b, 0.1), lerp(a, b, 0.9), 1.5, 2.45, shade(GLASS, k))
        if kind == "bed" and not loaded:
            c.top(box, z1, INSIDE)
        elif kind == "coal":
            c.top(box, z1, shade(color, 1.35))
        elif kind == "load":
            c.top(box, z1, shade(color, 1.3))
        elif kind == "deck":
            c.top(box, z1, shade(color, 1.15))
        elif kind == "cab":
            c.top(box, z1, shade(color, 1.25))
        elif kind == "bed":
            c.top(box, z1, shade(color, 1.15))  # 荷台の上の縁（壁の上の面）。内側は石炭の山が覆う


def draw_cell(spec, direction, marker, emulate_right=False, loaded=False):
    """1 方向のセル（256x256、RGBA）を描く。

    emulate_right: 左側通行の地図で右側通行の見え方を確かめる試験の絵。本体が左側通行で足すずれ
    （tools/vehicles.py の DRIVELEFT_64）をあらかじめ引いて描く。
    """
    whole = V.footprint(direction, body_box(spec), spec["width_m"] * spec["scale"][0], V.FRONT_UNITS)
    shift = (0.0, 0.0)
    if emulate_right:
        lx, ly = V.DRIVELEFT_64[direction]
        shift = (-lx * V.CELL / 64, -ly * V.CELL / 64)
    c = Canvas(shift, spec["scale"][1])
    if spec["style"] == "panel":
        draw_panel(c, spec, direction, whole)
    else:
        draw_boxes(c, spec, direction, loaded)

    if marker:
        vehicle_art.draw_marker(c.d, [c.scr(p, 0.0) for p in whole], c.scr((0.0, 0.0), 0.0),
                                c.scr(V.lane_point(direction), 0.0))
    return c.finish()


def sheet_rows(spec):
    """シートの行数（0 行 = 空。積んだ絵の行が続く。石炭 2・混載 2・長物用 3）。"""
    return len(spec["boxes_rows"]) if spec.get("boxes_rows") else 1


def yaml_lines(spec, name=None):
    """表（yaml）の全文。name は試験の絵（_right_test）のときだけ変える。"""
    length = body_box(spec)
    stem = spec["stem"]
    lines = [
        (f"# {spec['title']}。この表は draw_vehicles.py が書き出す。絵（PNG）は Blender で描く（{spec['dir']}/blender/render_{spec['stem']}.py。docs/blender-art.md）。"
         if spec.get("blender") else
         f"# {spec['title']}（絵は仮）。この表と PNG は draw_vehicles.py が書き出す。直すときはスクリプトを直して流し直す。"),
        f"# 実物 {spec['real_length_m']:g}m。画面の大きさは pak128 の手本の 2 倍で、length {length}（docs/standards.md の 4 章）。",
    ]
    if spec.get("note"):
        lines.append(f"# {spec['note']}")
    lines += [
        "obj: vehicle",
        f"name: {name or spec['name']}",
        "copyright: pak256.LongScale チーム",
        "waytype: road",
        f"freight: {spec['freight']}",
        f"payload: {spec['payload']}",
        *vehicle_art.drive_lines(spec),
        f"power: {spec['power']}",
        f"speed: {spec['speed']}",
        f"gear: {spec['gear']}",
        f"intro_year: {spec['intro_year']}",
        *([f"retire_year: {spec['retire_year']}"] if "retire_year" in spec else []),
        f"cost: {spec['cost']}",
        f"runningcost: {spec['runningcost']}",
        f"weight: {spec['weight']}",
        f"length: {length}",
        "emptyimage:       # 向きごとの絵" + ("（0 行 = 空）" if sheet_rows(spec) > 1 else ""),
    ]
    for i, direction in enumerate(V.DIRECTIONS):
        lines.append(f"  {direction}: {stem}.0.{i}")
    lines += vehicle_art.freight_lines(lambda row, i: f"{stem}.{row}.{i}", spec.get("freight_types"), sheet_rows(spec) > 1)
    return "\n".join(lines) + "\n"


def draw_sheet(spec, marker=False, emulate_right=False):
    """車両のシート（8 方向 × 1〜2 行）を描く。"""
    sheet = Image.new("RGBA", (V.CELL * len(V.DIRECTIONS), V.CELL * sheet_rows(spec)), (0, 0, 0, 0))
    for row in range(sheet_rows(spec)):
        for i, direction in enumerate(V.DIRECTIONS):
            sheet.paste(draw_cell(spec, direction, marker, emulate_right, loaded=row), (i * V.CELL, row * V.CELL))
    return sheet


def write_vehicle(spec, out, marker=False, emulate_right=False):
    os.makedirs(out, exist_ok=True)
    if not spec.get("blender") or marker or emulate_right:
        draw_sheet(spec, marker, emulate_right).save(os.path.join(out, spec["stem"] + ".png"))
        print("wrote", os.path.join(out, spec["stem"] + ".png"))
    with open(os.path.join(out, spec["stem"] + ".yaml"), "w", encoding="utf-8", newline="\n") as f:
        f.write(yaml_lines(spec, spec["name"] + ("_right_test" if emulate_right else "")))


def main():
    ap = argparse.ArgumentParser()
    vehicle_art.add_trial_args(ap)
    ap.add_argument("--emulate-right", action="store_true",
                    help="左側通行の地図で右側通行の見え方を確かめる試験の絵（名前に _right_test を付ける。git に入れない）")
    args = ap.parse_args()
    for spec in vehicle_art.select(VEHICLES, args.only):
        write_vehicle(spec, args.out or os.path.join(HERE, spec["dir"]), args.marker, args.emulate_right)


if __name__ == "__main__":
    main()
