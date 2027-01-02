"""道路の車両（バス・郵便・石炭・長物用・混載用のトラック）の絵と表を書き出す（docs/vehicles.md・#41・#42・#59・#249）。MIT License。
絵（PNG）は、`"blender": True` の車両は Blender で描き（`<種類>/blender/render_<名前>.py`。docs/blender-art.md）、この道具は表だけを書く。
`parts`・`boxes` の形は、外接枠の検査（tools/test_vehicle_road.py）の決まりの枠と、試験の絵（`--marker`・`--emulate-right`）に使う。

長さと描画位置は tools/vehicles.py の決まりで決める。画面の大きさは pak128 の同じ種類の手本の 2 倍（`target_px`。長さ・幅・高さ。
docs/standards.md の 4 章「大きさ」）。`length` はその長さから決め、幅と高さは実物の値に `scale` の倍率を掛けて描く。
8 方向を 256px のセルに横に並べたシート（2048x256。積み荷の絵がある車両は
2 行目に積んだ絵を足した 2048x512）を車両ごとに `<種類>/<名前>.png` に、表を `<名前>.yaml` に書く（PNG は Blender の車両を除く）。値（登場年・速さ・定員・費用）は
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
ORE = COAL[:5] + ((120, 53, 39), "coal")   # 鉄鉱石の山（同じ箱。#1185）
GRAIN = COAL[:5] + ((208, 162, 78), "coal")   # 穀物の山（同じ箱。#1607）
PARTS_EMPTY = (CHASSIS, CAB, BED)
PARTS_LOADED = (CHASSIS, CAB, BED, COAL)
PARTS_ORE = (CHASSIS, CAB, BED, ORE)
PARTS_GRAIN = (CHASSIS, CAB, BED, GRAIN)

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
# 荷台の両側の支柱（#844）。Blender の絵は細い支柱 3 本ずつがどの行にも立つ（log_truck.py の stakes）。この箱は空の行だけに足す外接枠の決まり（ほかの行は積み荷と運転台が枠を決める）
LOG_STAKES = ((-CAB_M - 0.25, -_L + 0.0, LOG_DRAW_WIDTH_M - 0.1, 1.0, 1.5, (40, 40, 44), "load"),)
LOG_ROWS = (
    (LOG_CHASSIS, LOG_CAB, LOG_DECK) + LOG_STAKES,  # 0 行 = 空
    (LOG_CHASSIS, LOG_CAB, LOG_DECK) + LOG_LOGS,  # 1 行 = Holz
    (LOG_CHASSIS, LOG_CAB, LOG_DECK) + LOG_PLANKS,  # 2 行 = Bretter
)
# --- 鋼材のトラック（#1185）の箱。大きさは長物用のトラックと同じ。積むとコイル（丸めた鋼板）3 本が並ぶ。箱はコイルの列の、前後の中心の間・頂まで ---
STEEL_FRAME = (LOG_CHASSIS, LOG_CAB[:5] + ((110, 112, 116), "cab"), LOG_DECK[:5] + ((108, 106, 102), "deck"))
STEEL_ROWS = (STEEL_FRAME, STEEL_FRAME + ((-CAB_M - 1.6, -_L + 1.4, LOG_DRAW_WIDTH_M - 1.0, 1.0, 2.27, (150, 154, 160), "load"),))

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
# 加工食品の箱（tools/blender/food_boxes.py）の行の外接。前後と幅は家具と同じ 1 つの塊で、上端は後ろの低い列の高さ（#1607）
_MIX_FOOD = (MIX_LOAD[0][0], MIX_LOAD[2][1], MIX_LOAD[2][2], 1.0, 2.2, (226, 196, 142), "load")
MIX_ROWS = (
    (MIX_CHASSIS, MIX_CAB, MIX_DECK),
    (MIX_CHASSIS, MIX_CAB, MIX_DECK) + MIX_LOAD,
    (MIX_CHASSIS, MIX_CAB, MIX_DECK, _MIX_FOOD),  # 加工食品の箱
)
# --- ボンネット型の貨物のトラック（#1290。1920 年から。#1446。形は tools/blender/bonnet_parts.py）の箱。長さ・倍率は、同じ荷の今のトラックと同じ ---
# 低い鼻（"cab"。前の端から運転台の後ろまで）・運転台の屋根（"roof"）・荷台
NOSE_CAB_M = 2.84 * _L / 7.6  # 運転台の後ろの端（鼻の先から。タンクローリーと同じ）


def nose_frame(width, bed_kind, bed_top, bed_color):
    """ボンネット型の荷台までの箱。width = 描く幅。鼻と荷台の下の端は、前のバンパー・後ろの端の横梁の下の高さ"""
    return (
        (-1.0, -11.3, width * 0.95, 0.0, 0.6, (40, 40, 44), "chassis"),  # 前の車輪の前の端から後ろの車輪の後ろの端まで（地面に着くのは車輪だけ）
        (0.0, -NOSE_CAB_M, width - 0.9, 0.25, 1.45, (176, 52, 44), "cab"),
        (-1.9 * _L / 7.6, -NOSE_CAB_M, width - 0.3, 0.6, 2.5, (176, 52, 44), "roof"),
        (-NOSE_CAB_M, -_L, width, 0.25, bed_top, bed_color, bed_kind),
    )


NOSE_COAL = nose_frame(COAL_DRAW_WIDTH_M, "bed", 2.1, BED[5])
NOSE_HEAP = (-NOSE_CAB_M - 0.25, -_L + 0.2, COAL_DRAW_WIDTH_M - 0.4, 2.1, 2.5)
NOSE_COAL_ROWS = (NOSE_COAL, NOSE_COAL + (NOSE_HEAP + (COAL[5], "coal"),), NOSE_COAL + (NOSE_HEAP + (ORE[5], "coal"),), NOSE_COAL + (NOSE_HEAP + (GRAIN[5], "coal"),))  # 空・石炭・鉄鉱石・穀物
NOSE_LOG = nose_frame(LOG_DRAW_WIDTH_M, "deck", 1.05, LOG_DECK[5])
NOSE_LOG_ROWS = (
    NOSE_LOG + ((-NOSE_CAB_M - 0.6, -_L + 0.9, LOG_DRAW_WIDTH_M - 0.05, 1.05, 1.95, (155, 160, 165), "load"),),  # 空（両側の支柱）
    NOSE_LOG + ((-NOSE_CAB_M - 0.5, -_L + 0.3, 2.9, 1.05, 1.5, (92, 62, 38), "load"), (-NOSE_CAB_M - 0.5, -_L + 0.3, 1.7, 1.5, 2.2, (116, 80, 48), "load")),  # Holz
    NOSE_LOG + ((-NOSE_CAB_M - 0.5, -_L + 0.3, 2.8, 1.05, 2.15, (216, 182, 116), "load"),),  # Bretter
)
NOSE_STEEL = nose_frame(LOG_DRAW_WIDTH_M, "deck", 1.05, (108, 106, 102))
NOSE_STEEL_ROWS = (NOSE_STEEL + ((-NOSE_CAB_M - 0.3, -_L + 0.2, 2.5, 1.05, 1.31, (92, 72, 50), "load"),), NOSE_STEEL + ((-NOSE_CAB_M - 1.5, -_L + 1.4, 2.4, 1.05, 2.3, (150, 154, 160), "load"),))  # 空（床の木のくさび）・コイルの列の、前後の中心の間・頂まで
NOSE_MIX = nose_frame(MIX_DRAW_WIDTH_M, "deck", 1.05, MIX_DECK[5])
_NOSE_MIX_LOADED = NOSE_MIX + (  # 衣装だんす・長椅子・木箱（furniture_truck_1930.py の LOADS と同じ割合）
    (-0.393 * _L, -0.565 * _L, 3.19, 1.05, 2.25, (176, 130, 80), "load"),
    (-0.585 * _L, -0.775 * _L, 3.0, 1.05, 1.95, (96, 132, 100), "load"),
    (-0.795 * _L, -0.985 * _L, 3.19, 1.05, 2.25, (178, 100, 84), "load"),
)
_NOSE_MIX_FOOD = NOSE_MIX + ((-0.393 * _L, -0.985 * _L, 3.19, 1.05, 1.85, (226, 196, 142), "load"),)
NOSE_MIX_ROWS = (NOSE_MIX, _NOSE_MIX_LOADED, _NOSE_MIX_FOOD)  # 空・家具・加工食品の箱（#1607）

# --- 2 代目の 3 台（#1088。1960 年。絵は Blender。運転台は 3 台で共通の tools/blender/truck_1960_parts.py） ---
# 運転台は前の端から 1.62m（描く長さ 3.06m）。箱の高さは模型の値（高さの倍率 1.87 の前）
CAB2_M = 1.62 * _L / 7.0
CAB2_W = 2.34 * 1.40 - 0.5   # 角が丸いので、決まりの箱は角の分だけ狭い
BED2_W = 2.5 * 1.40
# 車輪の帯は前の車輪の前の端から後ろの車輪の後ろの端まで（地面に着くのは車輪だけ。前の端の下はバンパーの高さ 0.36 から）
CHASSIS2 = (-1.06, -11.3, 2.1 * 1.40, 0.0, 0.6, (40, 40, 44), "chassis")
CAB2 = (0.0, -CAB2_M, CAB2_W, 0.36, 2.55, (176, 52, 44), "cab")


def rows2(deck_kind, deck_top, *loads, stakes=None):
    """2 代目の行ごとの箱。loads は積んだ行ごとの (上の高さ, 色, 種類)。積み荷は荷台の内側に置く。"""
    bed = (-CAB2_M, -_L, BED2_W, 0.6, deck_top, (104, 96, 88), deck_kind)
    base = (CHASSIS2, CAB2, bed)
    empty = base + (((-CAB2_M - 0.25, -_L + 0.45, BED2_W - 0.1, deck_top, stakes, (40, 40, 44), "load"),) if stakes else ())  # 支柱は空の行だけに足す外接枠の決まり
    return (empty,) + tuple(base + ((-CAB2_M - 0.25, -_L + 0.5, BED2_W - 0.5, deck_top, top, color, kind),) for top, color, kind in loads)


# --- 3 代目の 3 台（#1775。1995 年。絵は Blender。運転台は 3 台で共通の tools/blender/truck_1995_parts.py） ---
# 長さ 10（実物 9m）。運転台は前の端から 1.78m（描く長さ 3.26m）。箱の高さは模型の値（高さの倍率 1.87 の前）
MIX3_LENGTH = 10
_L3 = MIX3_LENGTH * V.M_PER_UNIT
CAB3_M = 1.78 * _L3 / 9.0
CAB3_W = 2.36 * 1.40 - 0.5
BED3_W = 2.5 * 1.40
CHASSIS3 = (-1.06, -14.6, 2.1 * 1.40, 0.0, 0.6, (40, 40, 44), "chassis")
CAB3 = (0.0, -CAB3_M, CAB3_W, 0.36, 2.5, (176, 52, 44), "cab")
CAB3_ROOF = (-1.0, -CAB3_M, 2.2, 2.4, 3.0, (176, 52, 44), "roof")  # 屋根の上の風よけ（運転台より細い）


def rows3(deck_kind, deck_top, *loads, stakes=None, load_w=BED3_W - 0.5):
    """3 代目の行ごとの箱。loads は積んだ行ごとの (上の高さ, 色, 種類)。積み荷は荷台の内側に置く。"""
    bed = (-CAB3_M, -_L3, BED3_W, 0.6, deck_top, (104, 96, 88), deck_kind)
    base = (CHASSIS3, CAB3, CAB3_ROOF, bed)
    empty = base + (((-CAB3_M - 0.25, -_L3 + 0.45, load_w if load_w == BED3_W else BED3_W - 0.1, deck_top, stakes, (40, 40, 44), "load"),) if stakes else ())
    return (empty,) + tuple(base + ((-CAB3_M - 0.25, -_L3 + 0.5, load_w, deck_top, top, color, kind),) for top, color, kind in loads)


# --- 無人運転の 2 台（#1775。2040 年。絵は Blender。運転台の無い前後の端と車台は tools/blender/truck_2040_parts.py） ---
# 長さ・倍率は 3 代目と同じ。端は前後とも 1.2m（模型の値）・上端 1.6m。荷台は 1.28〜7.72m
def ends2040(deck_kind, deck_top):
    """前の端の部品（"cab"）・荷台・後ろの端の部品（"end"）の箱。"""
    k = _L3 / 9.0
    end_w = 2.5 * 1.40 - 0.4   # 角が丸いので、決まりの箱は角の分だけ狭い
    return (CHASSIS3,
            (0.0, -1.2 * k, end_w, 0.36, 1.6, (176, 52, 44), "cab"),
            (-1.2 * k, -7.8 * k, 2.48 * 1.40, 0.36, deck_top, (214, 218, 221), deck_kind),
            (-7.8 * k, -_L3, end_w, 0.36, 1.6, (176, 52, 44), "end"))


def rows2040(deck_kind, deck_top, *rows):
    """行ごとの箱。rows は行ごとの、荷台の上の箱 (上の高さ, 色) か None（空の行は荷台だけ）。"""
    k = _L3 / 9.0
    base = ends2040(deck_kind, deck_top)
    return tuple(base if r is None else base + ((-1.5 * k, -7.5 * k, 2.3 * 1.40, deck_top, r[0], r[1], "load"),) for r in rows)


# --- 馬車（#1410。1900 年。絵は Blender。形は tools/blender/horse_parts.py・carriage_parts.py） ---
# 箱は描いた絵の外接に合わせた（鼻先の首・2 頭の脚と胴・車の胴。±2px は tools/test_vehicle_road.py の TestHorseCarriages）。倍率はバスと同じ
HORSE_SCALE = (1.22, 1.30)
_HO, _HW = 6 * V.M_PER_UNIT, 5 * V.M_PER_UNIT  # 乗合馬車・荷馬車の長さ


def horse_boxes(length, neck_bottom, leg_top, hw, body_front, body_width, body_bottom, body_top, rear_trim, team_back):
    """馬車の箱: 馬の首（"cab"。前の端から 1m）・脚と胴（"roof"）・車（"bed"）。端は m（前が 0、後ろへ負）"""
    return ((0.0, -1.0, hw * 0.6, neck_bottom, 1.95, (120, 66, 36), "cab"),
            (team_back, body_front, hw, 0.0, leg_top, (120, 66, 36), "roof"),
            (body_front, -length + rear_trim, body_width, body_bottom, body_top, (170, 160, 140), "bed"))


OMNIBUS_PARTS = (horse_boxes(_HO, 1.2, 2.0, 1.85, -3.8, 2.5, 0.3, 2.55, 0.1, -1.4),)
WAGON_EMPTY = horse_boxes(_HW, 1.2, 2.35, 2.1, -3.5, 2.6, 0.4, 1.6, 0.0, -1.5)
_HEAP = (-4.5, -_HW + 0.2, 1.9, 1.6, 2.05)
WAGON_ROWS = (WAGON_EMPTY, WAGON_EMPTY + (_HEAP + ((30, 30, 34), "coal"),), WAGON_EMPTY + (_HEAP + ((120, 53, 39), "coal"),), WAGON_EMPTY + (_HEAP + (GRAIN[5], "coal"),))

# 長物・雑貨・鋼材の荷馬車と郵便馬車（#1456）。荷台は tools/blender/flat_wagon_parts.py
def _horse_row(*args):
    return horse_boxes(_HW, *args)


HORSE_LOG_ROWS = (
    _horse_row(0.45, 2.4, 2.4, -3.9, 2.05, 0.375, 2.4, -0.025, -3.1),   # 空（支柱）
    _horse_row(0.45, 2.4, 2.4, -3.2, 1.95, 0.375, 2.45, -0.05, -3.1),   # Holz
    _horse_row(0.45, 2.4, 2.4, -3.9, 2.05, 0.375, 2.4, -0.025, -3.1),   # Bretter
)
_GOODS_LOADED = _horse_row(0.45, 2.4, 2.4, -3.9, 2.325, 0.4, 2.225, -0.075, -3.1)
_GOODS_FOOD = _horse_row(0.45, 2.4, 2.4, -3.9, 2.325, 0.4, 2.1, -0.075, -3.1)
HORSE_GOODS_ROWS = (_horse_row(0.425, 2.35, 2.275, -3.5, 2.575, 0.4, 1.925, 0.0, -3.1), _GOODS_LOADED, _GOODS_FOOD)  # 空・雑貨・加工食品の箱（#1607）
HORSE_STEEL_ROWS = (_horse_row(0.45, 2.4, 2.4, -4.4, 2.05, 0.375, 1.0, -0.025, -3.1), _horse_row(0.45, 2.4, 2.4, -3.9, 2.1, 0.35, 1.575, 0.0, -3.1))
HORSE_MAIL_ROWS = (_horse_row(1.2, 1.95, 2.05, -3.1, 2.675, 0.45, 2.65, -0.1, -1.45),)

# ボンネット型の郵便のトラック（#1456）。前の輪の帯・低い鼻・屋根・郵便の箱。描いた絵の外接に合わせた
_ML = 6 * V.M_PER_UNIT
MAIL_1930_ROWS = ((
    (-1.0, -8.7, 3.325 * 0.95, 0.0, 0.6, (40, 40, 44), "chassis"),
    (0.0, -NOSE_CAB_M, 3.425, 0.25, 1.45, (176, 52, 44), "cab"),
    (-1.9, -NOSE_CAB_M, 2.55, 0.6, 2.5, (176, 52, 44), "roof"),
    (-NOSE_CAB_M, -_ML, 3.325, 0.425, 3.075, (200, 62, 52), "bed"),
),)

LOAD_KINDS = ("coal", "load")
BED_KINDS = ("bed", "deck")

# --- タンクローリー（#1087）。外接の検査の箱。大きさは oil_truck.py と同じ（実物 7.6m を length 8 の描く長さに） ---
OIL_SCALE = (1.32, 1.87)  # (幅, 高さ) の倍率。幅はタンクが細い分、石炭のトラックより広い
_OL = 8 * V.M_PER_UNIT
_OX = _OL / 7.6  # 長さの倍率
PARTS_OIL = (  # 外接の検査の箱。描いた絵の外接に合わせた（鼻の低いフード・後ろに寄った運転台の屋根・タンク）
    (-0.25 * _OX, -_OL, 2.1 * OIL_SCALE[0], 0.15, 0.6, (40, 40, 44), "chassis"),
    (0.0, -2.9 * _OX, 1.7 * OIL_SCALE[0], 0.6, 1.5, (176, 52, 44), "cab"),
    (-2.2 * _OX, -2.9 * _OX, 2.2 * OIL_SCALE[0], 0.6, 2.39, (176, 52, 44), "roof"),
    (-2.9 * _OX, -_OL, 2.34 * OIL_SCALE[0], 0.6, 2.25, (206, 208, 206), "bed"),
)

# --- 路線バスの世代 2（#676）と郵便のトラックの世代 2（#677）の、外接枠と試験の絵に使う色と高さ（絵は Blender で描く） ---
CITY_RED = (176, 50, 44)
CITY_BAND = (128, 128, 132)
POST_YELLOW = (240, 200, 60)
POST_RED = (196, 40, 36)
POST_VAN_H = 3.1  # 荷台の箱の高さ。屋根の縁を丸めた分、外接枠を今の郵便のトラック（3.0m の角のある箱）にそろえる
POST_CAB_H = 2.5  # 運転席の高さ。前が奥になる向き（w・n・nw）で、外接枠を今の郵便のトラックにそろえ、決まりの枠（部分の高さの箱）と ±2px に収まる上限

# 車両の表。値は pak128 の同じ種類を目安にした（docs/vehicles.md の表に理由）。
# panel の parts: 車体の部分。(前からの位置の始め, 終わり, 高さ m, 車体の色, 帯の色 or None, 窓の種類)。位置は車体の長さの 0〜1。
VEHICLES = [
    {
        "name": "pak256_bus", "dir": "bus", "stem": "bus", "title": "bus", "style": "panel",
        "real_length_m": 12.0, "width_m": 2.5, "standards": "バス",  # standards: docs/standards.md の 4 章の表の行（表には書き出さない）
        # 手本は pak128 の S_Kroytor_Ikarus-260（49,11,12）と Man_Lions_City（51,11,12）の平均の 2 倍
        "target_px": (100, 22, 24), "length": 9, "scale": (1.22, 1.30),
        "engine_type": "diesel", "freight": "Passagiere", "payload": 69, "power": 64, "speed": 40, "gear": 95,
        "weight": 15, "sound": "pak256_bus.wav", "cost": 984000, "runningcost": 90, "intro_year": 1947, "retire_year": 1963,
        "parts": [(0.0, 1.0, 3.2, (214, 196, 150), (52, 112, 84), "bus")],
        "player_band": True,  # 窓の下の帯を会社の色にする（docs/player-color.md）
        "blender": True,  # 絵は Blender で描く（bus/blender/render_bus.py。#682）。ここでは表だけ書く（--marker の試験の絵は Pillow で描く）
        "night_lights": True,  # 夜の窓・前照灯・尾灯（tools/lights.py。#963）
    },
    {
        # 戦前のボンネット型のバス（#1290）。1920 年の初代（#1446）。pak256_bus（1947 年〜）の前の形で、値は pak128 の RVg-KS_4510-45
        "name": "pak256_bus_1930", "dir": "bus_1930", "stem": "bus_1930", "title": "bus_1930", "style": "panel",
        "real_length_m": 12.0, "width_m": 2.5, "standards": "バス",  # 大きさは pak256_bus と同じ行
        "target_px": (100, 22, 24), "length": 9, "scale": (1.22, 1.30),
        "engine_type": "diesel", "freight": "Passagiere", "payload": 49, "power": 58, "speed": 43, "gear": 70,
        "weight": 8, "sound": "pak256_bus.wav", "cost": 914000, "runningcost": 74, "intro_year": 1920, "retire_year": 1955,
        "parts": [
            (0.0, 0.204, 1.5, (214, 196, 150), (52, 112, 84), "nose"),  # 低い鼻
            (0.204, 1.0, 3.0, (214, 196, 150), (52, 112, 84), "bus"),  # 客室
        ],
        "player_band": True,  # 窓の下（鼻と客室の腰）を会社の色にする（docs/player-color.md）
        "blender": True,  # 絵は Blender で描く（bus_1930/blender/render_bus_1930.py。#1290）
        "night_lights": True,  # 夜の窓・前照灯・尾灯（tools/lights.py）
    },
    {
        # 路線バスの世代 2（#676）。1958 年ごろの形: 平らな前面・大きな窓・丸い屋根の縁・赤とクリームの 2 色
        "name": "pak256_city_bus", "dir": "city_bus", "stem": "city_bus", "title": "city_bus", "style": "panel",
        "real_length_m": 12.0, "width_m": 2.5, "standards": "バス",  # 大きさは今のバスと同じ行
        "target_px": (100, 22, 24), "length": 9, "scale": (1.22, 1.30),
        # 値は pak128 の S_Kroytor_LiAZ-677 の機能上の数値（絵は使っていない）
        "engine_type": "diesel", "freight": "Passagiere", "payload": 65, "power": 105, "speed": 60, "gear": 100,
        "weight": 23, "sound": "pak256_bus.wav", "cost": 1792000, "runningcost": 77, "intro_year": 1958, "retire_year": 2006,
        # 高さ 3.3m: 屋根の縁を丸めた分、外接枠が今のバス（3.2m の角のある箱）より 1px 低くなるので、天井を 0.1m 上げてそろえた
        "parts": [(0.0, 1.0, 3.3, CITY_RED, CITY_BAND, "city_bus")],
        "player_band": True,  # 窓の下の帯を会社の色にする（docs/player-color.md）
        "blender": True,  # 絵は Blender で描く（city_bus/blender/render_city_bus.py。#763）
        "night_lights": True,  # 夜の窓・前照灯・尾灯（tools/lights.py。#938）
    },
    {
        # 低床バス（#1775）。路線バスの次の世代
        "name": "pak256_lowfloor_bus", "dir": "lowfloor_bus", "stem": "lowfloor_bus", "title": "lowfloor_bus", "style": "panel",
        "real_length_m": 12.0, "width_m": 2.5, "standards": "バス",
        "target_px": (100, 22, 24), "length": 9, "scale": (1.22, 1.30),
        # 値は pak128 の S_Kroytor_Mercedes_Citaro の機能上の数値（絵は使っていない）
        "engine_type": "diesel", "freight": "Passagiere", "payload": 91, "power": 180, "speed": 70, "gear": 100,
        "weight": 18, "sound": "pak256_bus.wav", "cost": 1429000, "runningcost": 75, "intro_year": 1998, "retire_year": 2038,
        "parts": [(0.0, 1.0, 3.3, CITY_RED, CITY_BAND, "city_bus")],
        "player_band": True,  # 窓の下を会社の色にする（docs/player-color.md）
        "blender": True,  # 絵は Blender で描く（lowfloor_bus/blender/render_lowfloor_bus.py。#1775）
        "night_lights": True,
    },
    {
        # 電気バス（#1775）。低床バスの次の世代
        "name": "pak256_electric_bus", "dir": "electric_bus", "stem": "electric_bus", "title": "electric_bus", "style": "panel",
        "real_length_m": 12.0, "width_m": 2.5, "standards": "バス",
        "target_px": (100, 22, 24), "length": 9, "scale": (1.22, 1.30),
        # 値は pak128 の Irisbus_Cristalis_ETB12 の機能上の数値（絵は使っていない）。架線の下でなくても走るように engine_type は battery
        "engine_type": "battery", "freight": "Passagiere", "payload": 97, "power": 160, "speed": 80, "gear": 200,
        "weight": 13, "sound": "pak256_bus.wav", "cost": 2255000, "runningcost": 80, "intro_year": 2030,
        "parts": [(0.0, 1.0, 3.3, CITY_RED, CITY_BAND, "city_bus")],
        "player_band": True,  # 窓の下を会社の色にする（docs/player-color.md）
        "blender": True,  # 絵は Blender で描く（electric_bus/blender/render_electric_bus.py。#1775）
        "night_lights": True,
    },
    {
        "name": "pak256_mail_truck", "dir": "mail_truck", "stem": "mail_truck", "title": "mail_truck", "style": "panel",
        "real_length_m": 7.0, "width_m": 2.2, "standards": "郵便のトラック",
        # 手本は pak128 の Mail_Truck_2（34,12,11）の 2 倍
        "target_px": (68, 24, 22), "length": 6, "scale": (1.62, 1.18),
        "engine_type": "diesel", "freight": "Post", "payload": 30, "power": 55, "speed": 45, "gear": 50,
        "weight": 3, "sound": "pak256_truck.wav", "cost": 573000, "runningcost": 41, "intro_year": 1947, "retire_year": 1965,
        "parts": [
            (0.0, 0.3, 2.3, (190, 52, 44), None, "cab"),  # 運転席
            (0.3, 1.0, 3.0, (200, 62, 52), (236, 220, 120), "van"),  # 荷台の箱
        ],
        "player_body": True,  # 運転台を会社の色1 にする（#821。docs/player-color.md）。検査は会社の色1 の画素を許し、8 方向すべて（全行）に求める
        "player_sub": True,  # 荷台の箱の車体を会社の色2 にする（#821）。検査は会社の色2 の画素を許し、8 方向すべてに求める
        "blender": True,  # 絵は Blender で描く（mail_truck/blender/render_mail_truck.py。#763）
        "night_lights": True,  # 夜の前照灯・尾灯（tools/lights.py。#963）
    },
    {
        # 郵便のトラックの世代 2（#677）。1957 年ごろの郵便バン: 黄色の箱・キャブオーバーの運転席・丸い屋根の縁
        "name": "pak256_post_truck", "dir": "post_truck", "stem": "post_truck", "title": "post_truck", "style": "panel",
        "real_length_m": 7.0, "width_m": 2.2, "standards": "郵便のトラック",  # 大きさは今の郵便のトラックと同じ行
        "target_px": (68, 24, 22), "length": 6, "scale": (1.62, 1.18),
        # 値は pak128 の RVg_Post_Truck_1 の機能上の数値（絵は使っていない）
        "engine_type": "diesel", "freight": "Post", "payload": 50, "power": 91, "speed": 65, "gear": 75,
        "weight": 8, "sound": "pak256_truck.wav", "cost": 1008000, "runningcost": 54, "intro_year": 1957, "retire_year": 2003,
        "parts": [
            (0.0, 0.25, POST_CAB_H, POST_YELLOW, None, "post_cab"),  # 運転席（屋根は箱より少し低い）
            (0.25, 1.0, POST_VAN_H, POST_YELLOW, POST_RED, "post_van"),  # 荷台の箱
        ],
        "player_body": True,  # 運転台を会社の色1 にする（#821。docs/player-color.md）。検査は会社の色1 の画素を許し、8 方向すべて（全行）に求める
        "player_sub": True,  # 荷台の箱の車体を会社の色2 にする（#821）。検査は会社の色2 の画素を許し、8 方向すべてに求める
        "blender": True,  # 絵は Blender で描く（post_truck/blender/render_post_truck.py。#763）
        "night_lights": True,  # 夜の前照灯・尾灯（tools/lights.py。#963）
    },
    {
        # 郵便バン 2 形（#1775）。郵便バンの次の世代
        "name": "pak256_post_truck_2", "dir": "post_truck_2", "stem": "post_truck_2", "title": "post_truck_2", "style": "panel",
        "real_length_m": 7.0, "width_m": 2.2, "standards": "郵便のトラック",
        "target_px": (68, 24, 22), "length": 6, "scale": (1.62, 1.18),
        # 値は pak128 の PMNV_Mail_Truck_1 の機能上の数値（絵は使っていない）
        "engine_type": "diesel", "freight": "Post", "payload": 60, "power": 163, "speed": 80, "gear": 85,
        "weight": 10, "sound": "pak256_truck.wav", "cost": 1240000, "runningcost": 54, "intro_year": 1995,
        "parts": [
            (0.0, 0.25, POST_CAB_H, POST_YELLOW, None, "post_cab"),
            (0.25, 1.0, POST_VAN_H, POST_YELLOW, POST_RED, "post_van"),
        ],
        "player_body": True,
        "player_sub": True,
        "blender": True,  # 絵は Blender で描く（post_truck_2/blender/render_post_truck_2.py。#1775）
        "night_lights": True,
    },
    {
        "name": "pak256_coal_truck", "dir": "coal_truck", "stem": "coal_truck", "title": "石炭のトラック", "style": "boxes",
        "real_length_m": COAL_REAL_LENGTH_M, "width_m": COAL_WIDTH_M, "standards": "石炭のトラック",
        # 手本は pak128 の Bulk_Truck_2（43,11,14）の 2 倍
        "target_px": (86, 22, 28), "length": COAL_LENGTH, "scale": COAL_SCALE,
        "engine_type": "diesel", "freight": "Kohle", "payload": 6, "power": 30, "speed": 42, "gear": 80,
        "weight": 2, "sound": "pak256_truck.wav", "cost": 157000, "runningcost": 12, "intro_year": 1947, "retire_year": 1968,
        "note": "値は pak128 の Praga_N_bulk に合わせた（docs/vehicles.md の表）。",
        "boxes_rows": (PARTS_EMPTY, PARTS_LOADED, PARTS_ORE, PARTS_GRAIN),  # 0 行 = 空、続いて積んだ（freight_types の順）
        "freight_types": vehicle_art.BULK_TYPES,
        "player_body": True,  # 運転台を会社の色1 にする（#821。docs/player-color.md）。検査は会社の色1 の画素を許し、8 方向すべて（全行）に求める
        "blender": True,  # 絵は Blender で描く（coal_truck/blender/render_coal_truck.py。#763）
        "night_lights": True,  # 夜の前照灯・尾灯（tools/lights.py。#963）
    },
    {
        # 戦前のボンネット型の石炭のトラック（#1290）。1920 年の初代（#1446）。pak256_coal_truck（1947 年〜）の前の形
        "name": "pak256_coal_truck_1930", "dir": "coal_truck_1930", "stem": "coal_truck_1930", "title": "ボンネット型の石炭のトラック", "style": "boxes",
        "real_length_m": COAL_REAL_LENGTH_M, "width_m": COAL_WIDTH_M, "standards": "石炭のトラック",  # 大きさは pak256_coal_truck と同じ行
        "target_px": (86, 22, 28), "length": COAL_LENGTH, "scale": COAL_SCALE,
        "engine_type": "diesel", "freight": "Kohle", "payload": 4, "power": 28, "speed": 30, "gear": 40,
        "weight": 2, "sound": "pak256_truck.wav", "cost": 72000, "runningcost": 8, "intro_year": 1920, "retire_year": 1955,
        "note": "値は pak128 の Kord_TT_bulk に合わせた（docs/vehicles.md の表）。",
        "boxes_rows": NOSE_COAL_ROWS,
        "freight_types": vehicle_art.BULK_TYPES,
        "player_body": True,  # 運転台と鼻を会社の色1 にする（docs/player-color.md）。検査は会社の色1 の画素を許し、8 方向すべて（全行）に求める
        "blender": True,  # 絵は Blender で描く（coal_truck_1930/blender/render_coal_truck_1930.py。#1290）
        "night_lights": True,  # 夜の前照灯・尾灯（tools/lights.py）
    },
    {
        "name": "pak256_oil_truck", "dir": "oil_truck", "stem": "oil_truck", "title": "タンクローリー", "style": "boxes",
        "real_length_m": 7.6, "width_m": 2.4, "standards": "タンクローリー",
        # 手本は pak128 の Praga_N_Cistern。大きさは石炭のトラックにそろえる
        "target_px": (86, 22, 26), "length": 8, "scale": OIL_SCALE,
        "engine_type": "diesel", "freight": "Oel", "payload": 6, "power": 30, "speed": 40, "gear": 90,
        "weight": 4, "sound": "pak256_truck.wav", "cost": 154000, "runningcost": 13, "intro_year": 1921, "retire_year": 2003,
        "note": "値は pak128 の Praga_N_Cistern に合わせた（docs/vehicles.md の表）。",
        "boxes_rows": (PARTS_OIL, PARTS_OIL),  # 積み荷はタンクの中で見えないので、空と積んだ絵は同じ形
        "player_body": True,  # 運転台を会社の色1 にする（docs/player-color.md）。検査は会社の色1 の画素を許し、8 方向すべてに求める
        "blender": True,  # 絵は Blender で描く（oil_truck/blender/render_oil_truck.py。#1087）
        "night_lights": True,  # 夜の前照灯・尾灯（tools/lights.py）
    },
    {
        "name": "pak256_log_truck", "dir": "log_truck", "stem": "log_truck", "title": "長物用のトラック", "style": "boxes",
        "real_length_m": LOG_REAL_LENGTH_M, "width_m": 2.5, "standards": "長物用のトラック",
        # 手本は pak128 の Planck_Truck_0（43,12,…）の 2 倍
        "target_px": (86, 24, 28), "length": LOG_LENGTH, "scale": LOG_SCALE,
        "engine_type": "diesel", "freight": "Holz", "payload": 9, "power": 45, "speed": 50, "gear": 100,
        "weight": 4, "sound": "pak256_truck.wav", "cost": 364000, "runningcost": 23, "intro_year": 1947, "retire_year": 1968,
        "note": "値は pak128 の Wood_Truck_1 に合わせた（docs/vehicles.md の表）。木材（Holz）と板（Bretter）は同じ分類。",
        "boxes_rows": LOG_ROWS,
        "freight_types": ("Holz", "Bretter"),  # 1 行目から、積み荷ごとの絵（freightimagetype の順）
        "player_body": True,  # 運転台を会社の色1 にする（#821。docs/player-color.md）。検査は会社の色1 の画素を許し、8 方向すべて（全行）に求める
        "blender": True,  # 絵は Blender で描く（log_truck/blender/render_log_truck.py。#763）
        "night_lights": True,  # 夜の前照灯・尾灯（tools/lights.py。#963）
    },
    {
        # 戦前のボンネット型の長物用のトラック（#1290）。1920 年の初代（#1446）。pak256_log_truck（1947 年〜）の前の形
        "name": "pak256_log_truck_1930", "dir": "log_truck_1930", "stem": "log_truck_1930", "title": "ボンネット型の長物用のトラック", "style": "boxes",
        "real_length_m": LOG_REAL_LENGTH_M, "width_m": 2.5, "standards": "長物用のトラック",  # 大きさは pak256_log_truck と同じ行
        "target_px": (86, 24, 28), "length": LOG_LENGTH, "scale": LOG_SCALE,
        "engine_type": "diesel", "freight": "Holz", "payload": 7, "power": 37, "speed": 40, "gear": 90,
        "weight": 2, "sound": "pak256_truck.wav", "cost": 237000, "runningcost": 18, "intro_year": 1920, "retire_year": 1955,
        "note": "値は pak128 の RVg-LK_Plank_Truck に合わせた（docs/vehicles.md の表）。木材（Holz）と板（Bretter）は同じ分類。",
        "boxes_rows": NOSE_LOG_ROWS,
        "freight_types": ("Holz", "Bretter"),  # 1 行目から、積み荷ごとの絵（freightimagetype の順）
        "player_body": True,  # 運転台と鼻を会社の色1 にする（docs/player-color.md）。検査は会社の色1 の画素を許し、8 方向すべて（全行）に求める
        "blender": True,  # 絵は Blender で描く（log_truck_1930/blender/render_log_truck_1930.py。#1290）
        "night_lights": True,  # 夜の前照灯・尾灯（tools/lights.py）
    },
    {
        "name": "pak256_steel_truck", "dir": "steel_truck", "stem": "steel_truck", "title": "鋼材のトラック", "style": "boxes",
        "real_length_m": LOG_REAL_LENGTH_M, "width_m": 2.5, "standards": "鋼材のトラック",
        "target_px": (86, 24, 28), "length": LOG_LENGTH, "scale": LOG_SCALE,  # 大きさは長物用のトラックと同じ
        "engine_type": "diesel", "freight": "Stahl", "payload": 6, "power": 38, "speed": 42, "gear": 90,
        "weight": 3, "sound": "pak256_truck.wav", "cost": 114000, "runningcost": 9, "intro_year": 1947, "retire_year": 2003,
        "note": "値は pak128 の RVg-LK_Steel_Truck に合わせた（docs/vehicles.md の表）。鋼材（Stahl）は分類 0 で、この車両のような専用の車両だけが運べる。",
        "boxes_rows": STEEL_ROWS,
        "player_body": True,  # 運転台を会社の色1 にする（docs/player-color.md）。検査は会社の色1 の画素を許し、8 方向すべて（全行）に求める
        "blender": True,  # 絵は Blender で描く（steel_truck/blender/render_steel_truck.py。#1185）
        "night_lights": True,  # 夜の前照灯・尾灯（tools/lights.py）
    },
    {
        # 戦前のボンネット型の鋼材のトラック（#1290）。1920 年の初代（#1446）。pak256_steel_truck（1947 年〜）の前の形
        "name": "pak256_steel_truck_1930", "dir": "steel_truck_1930", "stem": "steel_truck_1930", "title": "ボンネット型の鋼材のトラック", "style": "boxes",
        "real_length_m": LOG_REAL_LENGTH_M, "width_m": 2.5, "standards": "鋼材のトラック",  # 大きさは pak256_steel_truck と同じ行
        "target_px": (86, 24, 28), "length": LOG_LENGTH, "scale": LOG_SCALE,
        "engine_type": "diesel", "freight": "Stahl", "payload": 6, "power": 38, "speed": 42, "gear": 90,
        "weight": 3, "sound": "pak256_truck.wav", "cost": 114000, "runningcost": 9, "intro_year": 1920, "retire_year": 1955,
        "note": "値は pak128 の RVg-LK_Steel_Truck に合わせた（docs/vehicles.md の表）。鋼材（Stahl）は分類 0 で、この車両のような専用の車両だけが運べる。",
        "boxes_rows": NOSE_STEEL_ROWS,
        "player_body": True,  # 運転台と鼻を会社の色1 にする（docs/player-color.md）。検査は会社の色1 の画素を許し、8 方向すべて（全行）に求める
        "blender": True,  # 絵は Blender で描く（steel_truck_1930/blender/render_steel_truck_1930.py。#1290）
        "night_lights": True,  # 夜の前照灯・尾灯（tools/lights.py）
    },
    {
        "name": "pak256_furniture_truck", "dir": "furniture_truck", "stem": "furniture_truck", "title": "混載用のトラック", "style": "boxes",
        "real_length_m": MIX_REAL_LENGTH_M, "width_m": 2.5, "standards": "混載用のトラック",
        # 手本は pak128 の Goods_Truck_0（47,15,16）の 2 倍（幅は郵便のトラックと同じ 24px に絞った）
        "target_px": (94, 24, 30), "length": MIX_LENGTH, "scale": MIX_SCALE,
        "engine_type": "diesel", "freight": "Moebel", "payload": 8, "power": 35, "speed": 45, "gear": 70,
        "weight": 3, "sound": "pak256_truck.wav", "cost": 415000, "runningcost": 30, "intro_year": 1947, "retire_year": 1968,
        "note": "値は pak128 の Goods_Truck_5 に合わせた（docs/vehicles.md の表）。",
        "boxes_rows": MIX_ROWS,
        "freight_types": vehicle_art.PIECE_TYPES,
        "player_body": True,  # 運転台を会社の色1 にする（#821。docs/player-color.md）。検査は会社の色1 の画素を許し、8 方向すべて（全行）に求める
        "blender": True,  # 絵は Blender で描く（furniture_truck/blender/render_furniture_truck.py。#763）
        "night_lights": True,  # 夜の前照灯・尾灯（tools/lights.py。#963）
    },
    {
        # 戦前のボンネット型の混載用のトラック（#1290）。1920 年の初代（#1446）。pak256_furniture_truck（1947 年〜）の前の形
        "name": "pak256_furniture_truck_1930", "dir": "furniture_truck_1930", "stem": "furniture_truck_1930", "title": "ボンネット型の混載用のトラック", "style": "boxes",
        "real_length_m": MIX_REAL_LENGTH_M, "width_m": 2.5, "standards": "混載用のトラック（ボンネット型）",
        "target_px": (94, 24, 26), "length": MIX_LENGTH, "scale": (1.40, 1.87),  # 高さの倍率は、ほかのボンネット型と運転台をそろえる
        "engine_type": "diesel", "freight": "Moebel", "payload": 5, "power": 34, "speed": 34, "gear": 60,
        "weight": 4, "sound": "pak256_truck.wav", "cost": 133000, "runningcost": 13, "intro_year": 1920, "retire_year": 1955,
        "note": "値は pak128 の RVg-LK_Goods_Truck に合わせた（docs/vehicles.md の表）。",
        "boxes_rows": NOSE_MIX_ROWS,
        "freight_types": vehicle_art.PIECE_TYPES,
        "player_body": True,  # 運転台と鼻を会社の色1 にする（docs/player-color.md）。検査は会社の色1 の画素を許し、8 方向すべて（全行）に求める
        "blender": True,  # 絵は Blender で描く（furniture_truck_1930/blender/render_furniture_truck_1930.py。#1290）
        "night_lights": True,  # 夜の前照灯・尾灯（tools/lights.py）
    },
    {
        # 1900 年の乗合馬車（#1410）。手本の無い車両として docs/balance.md の 1.2 の逆算で出した（docs/vehicles.md）
        "name": "pak256_horse_omnibus", "dir": "horse_omnibus", "stem": "horse_omnibus", "title": "horse_omnibus", "style": "horse",
        "real_length_m": 8.0, "width_m": 2.0, "standards": "乗合馬車",
        "target_px": (68, 18, 19), "length": 6, "scale": HORSE_SCALE,
        "engine_type": "bio", "freight": "Passagiere", "payload": 20, "power": 6, "speed": 12, "gear": 100,
        "weight": 1, "sound": "pak256_horse.wav", "cost": 80000, "runningcost": 21, "intro_year": 1900, "retire_year": 1920,
        "boxes_rows": OMNIBUS_PARTS,
        "player_body": True,  # 窓の下の胴を会社の色1 にする（docs/player-color.md）
        "blender": True,  # 絵は Blender で描く（horse_omnibus/blender/render_horse_omnibus.py）
        "night_lights": True,  # 夜の窓・ランタン・後ろの赤い灯（tools/lights.py）
    },
    {
        "name": "pak256_horse_wagon", "dir": "horse_wagon", "stem": "horse_wagon", "title": "horse_wagon", "style": "horse",
        "real_length_m": 6.67, "width_m": 2.0, "standards": "荷馬車",
        "target_px": (56, 18, 17), "length": 5, "scale": HORSE_SCALE,
        "engine_type": "bio", "freight": "Kohle", "payload": 2, "power": 6, "speed": 10, "gear": 100,
        "weight": 1, "sound": "pak256_horse.wav", "cost": 12000, "runningcost": 6, "intro_year": 1900, "retire_year": 1925,
        "boxes_rows": WAGON_ROWS,
        "freight_types": vehicle_art.BULK_TYPES,
        "player_body": True,  # 荷台の左右と後ろの板を会社の色1 にする
        "blender": True,  # 絵は Blender で描く（horse_wagon/blender/render_horse_wagon.py）
        "night_lights": True,  # 夜のランタンと後ろの赤い灯
    },
    {
        "name": "pak256_horse_log_wagon", "dir": "horse_log_wagon", "stem": "horse_log_wagon", "title": "horse_log_wagon", "style": "horse",
        "real_length_m": 6.67, "width_m": 2.0, "standards": "荷台違いの荷馬車",
        "target_px": (56, 18, 18), "length": 5, "scale": HORSE_SCALE,
        "engine_type": "bio", "freight": "Holz", "payload": 2, "power": 6, "speed": 10, "gear": 100,
        "weight": 1, "sound": "pak256_horse.wav", "cost": 22000, "runningcost": 8, "intro_year": 1900, "retire_year": 1925,
        "boxes_rows": HORSE_LOG_ROWS,
        "freight_types": ("Holz", "Bretter"),
        "player_body": True,
        "blender": True,  # 絵は Blender で描く（render_horse_log_wagon.py）
        "night_lights": True,
    },
    {
        "name": "pak256_horse_goods_wagon", "dir": "horse_goods_wagon", "stem": "horse_goods_wagon", "title": "horse_goods_wagon", "style": "horse",
        "real_length_m": 6.67, "width_m": 2.0, "standards": "荷台違いの荷馬車",
        "target_px": (56, 18, 18), "length": 5, "scale": HORSE_SCALE,
        "engine_type": "bio", "freight": "Moebel", "payload": 2, "power": 6, "speed": 10, "gear": 100,
        "weight": 1, "sound": "pak256_horse.wav", "cost": 16000, "runningcost": 7, "intro_year": 1900, "retire_year": 1920,
        "boxes_rows": HORSE_GOODS_ROWS,
        "freight_types": vehicle_art.PIECE_TYPES,
        "player_body": True,
        "blender": True,  # 絵は Blender で描く（render_horse_goods_wagon.py）
        "night_lights": True,
    },
    {
        "name": "pak256_horse_steel_wagon", "dir": "horse_steel_wagon", "stem": "horse_steel_wagon", "title": "horse_steel_wagon", "style": "horse",
        "real_length_m": 6.67, "width_m": 2.0, "standards": "荷台違いの荷馬車",
        "target_px": (56, 18, 18), "length": 5, "scale": HORSE_SCALE,
        "engine_type": "bio", "freight": "Stahl", "payload": 2, "power": 6, "speed": 10, "gear": 100,
        "weight": 1, "sound": "pak256_horse.wav", "cost": 10000, "runningcost": 4, "intro_year": 1900, "retire_year": 1925,
        "boxes_rows": HORSE_STEEL_ROWS,
        "player_body": True,
        "blender": True,  # 絵は Blender で描く（render_horse_steel_wagon.py）
        "night_lights": True,
    },
    {
        "name": "pak256_horse_mail", "dir": "horse_mail", "stem": "horse_mail", "title": "horse_mail", "style": "horse",
        "real_length_m": 6.67, "width_m": 2.0, "standards": "郵便馬車",
        "target_px": (56, 20, 19), "length": 5, "scale": HORSE_SCALE,
        "engine_type": "bio", "freight": "Post", "payload": 10, "power": 6, "speed": 12, "gear": 100,
        "weight": 1, "sound": "pak256_horse.wav", "cost": 40000, "runningcost": 10, "intro_year": 1900, "retire_year": 1920,
        "boxes_rows": HORSE_MAIL_ROWS,
        "player_sub": True,  # 荷室の車体は会社の色2（郵便のトラックと同じ決まり）
        "player_body": True,
        "blender": True,  # 絵は Blender で描く（render_horse_mail.py）
        "night_lights": True,
    },
    {
        "name": "pak256_mail_truck_1930", "dir": "mail_truck_1930", "stem": "mail_truck_1930", "title": "ボンネット型の郵便のトラック", "style": "boxes",
        "real_length_m": 7.0, "width_m": 2.2, "standards": "郵便のトラック",
        "target_px": (68, 24, 22), "length": 6, "scale": (1.62, 1.18),
        "engine_type": "diesel", "freight": "Post", "payload": 30, "power": 45, "speed": 40, "gear": 50,
        "weight": 3, "sound": "pak256_truck.wav", "cost": 480000, "runningcost": 35, "intro_year": 1920, "retire_year": 1955,
        "boxes_rows": MAIL_1930_ROWS,
        "player_body": True,  # 運転台と帯は会社の色1
        "player_sub": True,  # 郵便の箱の車体は会社の色2
        "blender": True,  # 絵は Blender で描く（mail_truck_1930/blender/render_mail_truck_1930.py。#1456）
        "night_lights": True,
    },
    {
        "name": "pak256_coal_truck_2", "dir": "coal_truck_2", "stem": "coal_truck_2", "title": "石炭のトラック 2 形", "style": "boxes",
        "real_length_m": 7.0, "width_m": 2.5, "standards": "石炭のトラック 2 形",
        "target_px": (86, 24, 28), "length": COAL_LENGTH, "scale": (1.40, 1.87),
        "engine_type": "diesel", "freight": "Kohle", "payload": 15, "power": 132, "speed": 65, "gear": 60,
        "weight": 11, "sound": "pak256_truck.wav", "cost": 547000, "runningcost": 29, "intro_year": 1960, "retire_year": 2003,
        "note": "値は pak128 の VSYS_Tatra_138 に合わせた（docs/vehicles.md の表）。",
        "boxes_rows": rows2("bed", 1.92, (2.38, COAL[5], "coal"), (2.38, ORE[5], "coal"), (2.38, GRAIN[5], "coal")),
        "freight_types": vehicle_art.BULK_TYPES,
        "player_body": True,  # 運転台を会社の色1 にする（docs/player-color.md）
        "blender": True,  # 絵は Blender で描く（coal_truck_2/blender/render_coal_truck_2.py）。ここでは表だけ書く
        "night_lights": True,  # 夜の前照灯・尾灯（tools/lights.py）
    },
    {
        "name": "pak256_log_truck_2", "dir": "log_truck_2", "stem": "log_truck_2", "title": "長物用のトラック 2 形", "style": "boxes",
        "real_length_m": 7.0, "width_m": 2.5, "standards": "長物用のトラック",
        "target_px": (86, 24, 28), "length": LOG_LENGTH, "scale": (1.40, 1.87),
        "engine_type": "diesel", "freight": "Holz", "payload": 16, "power": 88, "speed": 70, "gear": 128,
        "weight": 3, "sound": "pak256_truck.wav", "cost": 898000, "runningcost": 41, "intro_year": 1960, "retire_year": 2003,
        "note": "値は pak128 の Plank_Truck_2 に合わせた（docs/vehicles.md の表）。木材（Holz）と板（Bretter）は同じ分類。",
        "boxes_rows": rows2("deck", 1.2, (2.3, (92, 62, 38), "load"), (2.3, (216, 182, 116), "load"), stakes=2.16),
        "freight_types": ("Holz", "Bretter"),
        "player_body": True,  # 運転台を会社の色1 にする（docs/player-color.md）
        "blender": True,  # 絵は Blender で描く（log_truck_2/blender/render_log_truck_2.py）。ここでは表だけ書く
        "night_lights": True,  # 夜の前照灯・尾灯（tools/lights.py）
    },
    {
        "name": "pak256_furniture_truck_2", "dir": "furniture_truck_2", "stem": "furniture_truck_2", "title": "混載用のトラック 2 形", "style": "boxes",
        "real_length_m": 7.0, "width_m": 2.5, "standards": "混載用のトラック 2 形",
        "target_px": (94, 24, 30), "length": MIX_LENGTH, "scale": (1.40, 1.87),
        "engine_type": "diesel", "freight": "Moebel", "payload": 13, "power": 138, "speed": 62, "gear": 60,
        "weight": 7, "sound": "pak256_truck.wav", "cost": 891000, "runningcost": 46, "intro_year": 1960, "retire_year": 2003,
        "note": "値は pak128 の RVg_1064_White_Goods に合わせた（docs/vehicles.md の表）。",
        "boxes_rows": rows2("deck", 1.56, (2.28, (176, 130, 80), "load"), (1.93, (226, 196, 142), "load")),
        "freight_types": vehicle_art.PIECE_TYPES,
        "player_body": True,  # 運転台を会社の色1 にする（docs/player-color.md）
        "blender": True,  # 絵は Blender で描く（furniture_truck_2/blender/render_furniture_truck_2.py）。ここでは表だけ書く
        "night_lights": True,  # 夜の前照灯・尾灯（tools/lights.py）
    },
    {
        "name": "pak256_coal_truck_3", "dir": "coal_truck_3", "stem": "coal_truck_3", "title": "石炭のトラック 3 形", "style": "boxes",
        "real_length_m": 9.0, "width_m": 2.5, "standards": "石炭のトラック 3 形",
        "target_px": (113, 24, 34), "length": MIX3_LENGTH, "scale": (1.40, 1.87),
        "engine_type": "diesel", "freight": "Kohle", "payload": 19, "power": 211, "speed": 70, "gear": 65,
        "weight": 11, "sound": "pak256_truck.wav", "cost": 743000, "runningcost": 37, "intro_year": 1995, "retire_year": 2048,
        "note": "値は pak128 の Bulk_Truck_0 に合わせた（docs/vehicles.md の表）。",
        "boxes_rows": rows3("bed", 2.3, (2.65, COAL[5], "coal"), (2.65, ORE[5], "coal"), (2.65, GRAIN[5], "coal")),
        "freight_types": vehicle_art.BULK_TYPES,
        "player_body": True,  # 運転台を会社の色1 にする（docs/player-color.md）
        "blender": True,  # 絵は Blender で描く（coal_truck_3/blender/render_coal_truck_3.py）。ここでは表だけ書く
        "night_lights": True,  # 夜の前照灯・尾灯（tools/lights.py）
    },
    {
        "name": "pak256_log_truck_3", "dir": "log_truck_3", "stem": "log_truck_3", "title": "長物用のトラック 3 形", "style": "boxes",
        "real_length_m": 9.0, "width_m": 2.5, "standards": "長物用のトラック 3 形",
        "target_px": (113, 24, 34), "length": MIX3_LENGTH, "scale": (1.40, 1.87),
        "engine_type": "diesel", "freight": "Holz", "payload": 18, "power": 169, "speed": 80, "gear": 80,
        "weight": 6, "sound": "pak256_truck.wav", "cost": 1051000, "runningcost": 46, "intro_year": 1995,
        "note": "値は pak128 の Planck_Truck_0 に合わせた（docs/vehicles.md の表）。木材（Holz）と板（Bretter）は同じ分類。",
        "boxes_rows": rows3("deck", 1.2, (2.65, (92, 62, 38), "load"), (2.65, (216, 182, 116), "load"), stakes=2.4),
        "freight_types": ("Holz", "Bretter"),
        "player_body": True,  # 運転台を会社の色1 にする（docs/player-color.md）
        "blender": True,  # 絵は Blender で描く（log_truck_3/blender/render_log_truck_3.py）。ここでは表だけ書く
        "night_lights": True,  # 夜の前照灯・尾灯（tools/lights.py）
    },
    {
        "name": "pak256_furniture_truck_3", "dir": "furniture_truck_3", "stem": "furniture_truck_3", "title": "混載用のトラック 3 形", "style": "boxes",
        "real_length_m": 9.0, "width_m": 2.5, "standards": "混載用のトラック 3 形",
        "target_px": (113, 24, 34), "length": MIX3_LENGTH, "scale": (1.40, 1.87),
        "engine_type": "diesel", "freight": "Moebel", "payload": 20, "power": 211, "speed": 80, "gear": 80,
        "weight": 8, "sound": "pak256_truck.wav", "cost": 1197000, "runningcost": 51, "intro_year": 1995, "retire_year": 2048,
        "note": "値は pak128 の Goods_Truck_2 に合わせた（docs/vehicles.md の表）。",
        "boxes_rows": rows3("deck", 1.56, (3.0, (222, 216, 198), "load"), (3.0, (226, 196, 142), "load"), stakes=3.0, load_w=BED3_W),
        "freight_types": vehicle_art.PIECE_TYPES,
        "player_body": True,  # 運転台を会社の色1 にする（docs/player-color.md）
        "blender": True,  # 絵は Blender で描く（furniture_truck_3/blender/render_furniture_truck_3.py）。ここでは表だけ書く
        "night_lights": True,  # 夜の前照灯・尾灯（tools/lights.py）
    },
    {
        "name": "pak256_road_steel_truck_1995", "dir": "road_steel_truck_1995", "stem": "road_steel_truck_1995", "title": "鋼材のトラック 2 形", "style": "boxes",
        "real_length_m": 9.0, "width_m": 2.5, "standards": "鋼材のトラック 2 形",
        "target_px": (113, 24, 34), "length": MIX3_LENGTH, "scale": (1.40, 1.87),
        "engine_type": "diesel", "freight": "Stahl", "payload": 20, "power": 164, "speed": 80, "gear": 70,
        "weight": 9, "sound": "pak256_truck.wav", "cost": 621000, "runningcost": 28, "intro_year": 1995,
        "note": "値は pak128 の Steel_Truck_0 に合わせた（docs/vehicles.md の表）。",
        "boxes_rows": rows3("deck", 1.2, (2.55, (150, 154, 160), "load"), stakes=1.55),  # 空は運転台の後ろの枠とくさび
        "player_body": True,  # 運転台を会社の色1 にする（docs/player-color.md）
        "blender": True,
        "night_lights": True,
    },
    {
        "name": "pak256_road_oil_truck_1995", "dir": "road_oil_truck_1995", "stem": "road_oil_truck_1995", "title": "タンクローリー 2 形", "style": "boxes",
        "real_length_m": 9.0, "width_m": 2.5, "standards": "タンクローリー 2 形",
        "target_px": (113, 24, 34), "length": MIX3_LENGTH, "scale": (1.40, 1.87),
        "engine_type": "diesel", "freight": "Oel", "payload": 16, "power": 213, "speed": 80, "gear": 100,
        "weight": 13, "sound": "pak256_truck.wav", "cost": 771000, "runningcost": 33, "intro_year": 1995,
        "note": "値は pak128 の Fluid_Truck_1 に合わせた（docs/vehicles.md の表）。",
        "boxes_rows": rows3("deck", 1.2, (2.75, (200, 204, 208), "load"), stakes=2.75),  # タンクは空の行にもある
        "player_body": True,  # 運転台を会社の色1 にする（docs/player-color.md）
        "blender": True,
        "night_lights": True,
    },
    {
        "name": "pak256_road_coal_truck_2040", "dir": "road_coal_truck_2040", "stem": "road_coal_truck_2040", "title": "無人運転の石炭トラック", "style": "boxes",
        "real_length_m": 9.0, "width_m": 2.5, "standards": "無人運転の石炭トラック",
        "target_px": (113, 24, 23), "length": MIX3_LENGTH, "scale": (1.40, 1.87),
        "engine_type": "battery", "freight": "Kohle", "payload": 20, "power": 190, "speed": 80, "gear": 130,
        "weight": 8, "sound": "pak256_truck.wav", "cost": 1172000, "runningcost": 40, "intro_year": 2040,
        "note": "値は電気バスが低床バスから変わった割合を 3 代目のトラックに当てた（docs/vehicles.md の表）。",
        "boxes_rows": rows2040("bed", 2.08, None, (2.3, COAL[5]), (2.3, ORE[5]), (2.3, GRAIN[5])),
        "freight_types": vehicle_art.BULK_TYPES,
        "player_body": True,  # 前後の端の部品と荷台の縁を会社の色1 にする（docs/player-color.md）
        "blender": True,  # 絵は Blender で描く（road_coal_truck_2040/blender/render_road_coal_truck_2040.py）。ここでは表だけ書く
        "night_lights": True,  # 夜の前照灯・尾灯（tools/lights.py）
    },
    {
        "name": "pak256_road_furniture_truck_2040", "dir": "road_furniture_truck_2040", "stem": "road_furniture_truck_2040", "title": "無人運転の混載用トラック", "style": "boxes",
        "real_length_m": 9.0, "width_m": 2.5, "standards": "無人運転の混載用トラック",
        "target_px": (113, 24, 31), "length": MIX3_LENGTH, "scale": (1.40, 1.87),
        "engine_type": "battery", "freight": "Moebel", "payload": 21, "power": 190, "speed": 90, "gear": 160,
        "weight": 6, "sound": "pak256_truck.wav", "cost": 1889000, "runningcost": 56, "intro_year": 2040,
        "note": "値は電気バスが低床バスから変わった割合を 3 代目のトラックに当てた（docs/vehicles.md の表）。",
        "boxes_rows": rows2040("deck", 1.16, (2.85, (214, 218, 221)), (2.85, (176, 130, 80)), (2.85, (226, 196, 142))),
        "freight_types": vehicle_art.PIECE_TYPES,
        "player_body": True,  # 前後の端の部品と荷台の縁を会社の色1 にする（docs/player-color.md）
        "blender": True,  # 絵は Blender で描く（road_furniture_truck_2040/blender/render_road_furniture_truck_2040.py）。ここでは表だけ書く
        "night_lights": True,  # 夜の前照灯・尾灯（tools/lights.py）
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


def draw_panel(c, spec, direction, whole):
    """panel: 車体を前から割った部分を全幅の箱として描く。"""
    # 奥の部分から描く（画面の x + y の小さい方が奥）
    parts = sorted(spec["parts"], key=lambda p: sum(
        (q[0] + q[1]) for q in part_corners(whole, p[0], p[1])))
    for t0, t1, height, body, band, kind in parts:
        box = part_corners(whole, t0, t1)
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
    """シートの行数（0 行 = 空。積んだ絵の行が続く。石炭 3・混載 2・長物用 3）。"""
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
        *vehicle_art.dat_lines(spec, "road", length, name=name),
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
