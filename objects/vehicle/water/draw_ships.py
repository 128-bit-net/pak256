"""船（旅客船・貨物船・大型フェリー・大型客船）の表を書き出す（docs/vehicles.md の「船」・#154・#765）。MIT License。
絵（PNG）は Blender で描き（`<種類>/blender/render_<名前>.py`。docs/blender-art.md）、この道具は表だけを書く。
`hull_z`・`hold`・`house`・`funnel` の大きさは Blender の模型の定数と同じ値（`tools/test_blender_art.py` が比べる）。
`hull_of`・`Frame` は、コミットした絵の外接枠の検査（tools/test_vehicle_ship.py）に使う。

長さと描画位置は tools/vehicles.py の決まりと site/spec/ship.md で決める。船は水路の中心に描く（本体の左側通行のずれは
道路の車両だけ）。喫水線は地面の高さ（水面）。船は大きいセル（512・768）の真ん中に 256 のセルの絵を置く形で描く。
基準点は中型船も大型船も胴の真ん中で、船体はそこから前と後ろへ半分ずつ伸びる（大型船は #538、中型船は #559）。
- 中型船: 実物比例で `length` = 実物の長さ（m）÷ 1.65。512 のセル（-128,-128）。
- 大型船: 長さ・幅・高さとも実物の 0.47 倍。768 のセル（-256,-256）。

使い方（Pillow が要る。書き出した表は git に入れる）:
    python -X utf8 objects/vehicle/water/draw_ships.py
別の場所へ試しに書く（`--only <名前>` で 1 台だけ。絵は書かないので、`--marker` は何も変えない）:
    python -X utf8 objects/vehicle/water/draw_ships.py --out build/ship_table
"""
import argparse
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "..", "tools"))
import vehicle_art  # noqa: E402
import vehicles as V  # noqa: E402

SS = vehicle_art.SS

# 船の表。値は pak128 の同じ種類を手本にした（docs/vehicles.md の「船」）。ただし旅客船 3 種の runningcost は収支のレンジに合わせて下げた（#720）。
# hull_z: 船体の高さ（m）。house: 甲板の上の箱。funnel: 煙突。どちらも (船首からの始め, 終わり（長さに対する割合）, 幅の割合, 下, 上（m）)。
# hold: 倉の (始め, 終わり, 幅の割合)。色と細部は Blender の模型が持つ。
# 大型船の width_m・高さは描く値（実物の 0.47 倍）。real_length_m は実物の長さで、scale を掛けて描く。
# ほかの項目: cell（セルの大きさ。既定 512）、bow（とがる部分の長さの割合。既定 0.2）、
# stern_r（船尾の角の丸みの半径（m）。模型の船体の stern_r と同じ値。小さい丸みは書かない）、
# demi（双胴船の 1 つの船体の幅の半分（m））。
# blunt（端の平らな船の、上から見た角の落とし。前の端の幅の半分, 前の角の長さ, 後ろの端の幅の半分, 後ろの角の長さ（m））。
BARGE_PLAN = (2.15, 2.5, 3.0, 0.8)   # はしけの blunt（全部同じ船体。objects/vehicle/water/blender/parts_barge.py の PLAN と同じ値）
BARGE_WEIGHT = 90   # はしけの weight。どれも同じ船体なので、ばら積みはしけと同じにする
VEHICLES = [
    {
        "name": "pak256_ferry", "dir": "ferry", "stem": "ferry", "title": "旅客船",
        "player_body": True, "player_sub": True,  # 船体の側面が会社の色1、煙突が色2（#822）。検査は両方を許し、8 方向すべてに求める
        "night_lights": True,  # 夜の客室の窓・前の白い灯・船尾の赤い灯（tools/lights.py。#963）
        "real_length_m": 30.0, "width_m": 7.0,
        "engine_type": "diesel", "sound": "pak256_ship.wav", "smoke": "pak256_smoke_ship",
        "freight": "Passagiere", "payload": 310, "power": 510, "speed": 26, "gear": 200,
        "weight": 345, "cost": 1507848, "runningcost": 676, "fixed_cost": 200, "intro_year": 1900, "retire_year": 1958,
        "hull_z": 1.6,
        "house": [
            (0.30, 0.86, 0.80, 1.6, 4.0),
            (0.38, 0.58, 0.56, 4.0, 5.8),  # 操舵室
        ],
        "funnel": (0.68, 0.76, 0.30, 4.0, 6.6),
    },
    {
        "name": "pak256_cargo_ship", "dir": "cargo_ship", "stem": "cargo_ship", "title": "貨物船",
        "player_body": True, "player_sub": True,  # 船体の側面が会社の色1、煙突が色2（#822）。検査は両方を許し、8 方向すべてに求める
        "night_lights": True,  # 夜の客室の窓・前の白い灯・船尾の赤い灯（tools/lights.py。#963）
        "real_length_m": 36.0, "width_m": 8.0,
        "engine_type": "diesel", "sound": "pak256_ship.wav", "smoke": "pak256_smoke_ship",
        "freight": "Kohle", "payload": 200, "power": 3800, "speed": 20, "gear": 100,
        "weight": 680, "cost": 3438700, "runningcost": 764, "intro_year": 1900,
        "hull_z": 1.8,
        "hold": (0.16, 0.72, 0.74),  # 積んだ絵（freightimage）は倉の石炭・鉄鉱石・穀物の山
        "house": [
            (0.75, 0.94, 0.78, 1.8, 4.2),
        ],
        "funnel": (0.88, 0.93, 0.22, 4.2, 6.0),
        "freight_image": True, "freight_types": vehicle_art.BULK_TYPES,
    },
    {
        # 値の手本は pak128 の RMS_Baltic（docs/vehicles.md の「値の手本」）。幅は実物 27m の 0.47 倍
        "name": "pak256_large_ferry", "dir": "large_ferry", "stem": "large_ferry", "title": "大型フェリー",
        "player_body": True, "player_sub": True,  # 船体の側面が会社の色1、煙突が色2（#822）。検査は両方を許し、8 方向すべてに求める
        "night_lights": True,  # 夜の客室の窓・前の白い灯・船尾の赤い灯（tools/lights.py。#963）
        "real_length_m": 224.5, "scale": 0.47, "width_m": 12.7, "cell": 768, "bow": 0.152,
        "engine_type": "diesel", "sound": "pak256_ship.wav", "smoke": "pak256_smoke_ship",
        "freight": "Passagiere", "payload": 1200, "power": 2400, "speed": 29, "gear": 100,
        "weight": 990, "cost": 12070600, "runningcost": 3170, "fixed_cost": 3000, "intro_year": 1930, "retire_year": 1958,
        "hull_z": 5.0,
        "house": [
            (0.123, 0.947, 0.94, 5.0, 7.8),
            (0.161, 0.795, 0.86, 7.8, 10.4),
            (0.180, 0.265, 0.96, 10.4, 12.4),  # 船橋
            (0.379, 0.587, 0.60, 10.4, 11.6),
            (0.270, 0.277, 0.06, 10.4, 17.0),  # マスト
            (0.653, 0.710, 0.36, 15.0, 15.8),  # 煙突の頭
        ],
        "funnel": (0.644, 0.720, 0.40, 10.4, 15.0),
    },
    {
        # 値の手本は pak128 の Gripsholm（1925〜1966。docs/vehicles.md の「値の手本」）。実物 175m・幅 22.6m の 0.47 倍
        "name": "pak256_liner", "dir": "liner", "stem": "liner", "title": "大型客船（世代 2）",
        "player_body": True, "player_sub": True,  # 船体の側面が会社の色1、煙突が色2（#822）。検査は両方を許し、8 方向すべてに求める
        "night_lights": True,  # 夜の客室の窓・前の白い灯・船尾の赤い灯（tools/lights.py。#963）
        "real_length_m": 175.0, "scale": 0.47, "width_m": 10.6, "cell": 768, "bow": 0.16,
        "engine_type": "diesel", "sound": "pak256_ship.wav", "smoke": "pak256_smoke_ship",
        "freight": "Passagiere", "payload": 1900, "power": 6800, "speed": 32, "gear": 100,
        "weight": 1075, "cost": 33826100, "runningcost": 4910, "fixed_cost": 4000, "intro_year": 1950,
        "hull_z": 4.2,
        "house": [
            (0.14, 0.93, 0.92, 4.2, 6.4),
            (0.20, 0.84, 0.84, 6.4, 8.6),
            (0.24, 0.72, 0.70, 8.6, 10.2),
            (0.24, 0.33, 0.70, 10.2, 12.0),  # 船橋
            (0.285, 0.291, 0.05, 12.0, 15.6),  # マスト
        ],
        "funnel": (0.50, 0.62, 0.36, 10.2, 14.6),
    },
    {
        # 値の手本は pak128 の MHz-P11C_Bulk_Boat（cost・payload）と MHz-C11C_Bulk_Barge（runningcost。docs/vehicles.md の「値の手本」）。
        # 動力なし。押し船が後ろから押す（役 "barge"。連結の指定は下の constraint_lines）
        "name": "pak256_barge_bulk", "dir": "barge_bulk", "stem": "barge_bulk", "title": "ばら積みはしけ", "role": "barge",
        "player_body": True,
        "real_length_m": 23.1, "width_m": 7.5, "blunt": BARGE_PLAN,
        "engine_type": "none", "sound": "pak256_ship.wav", "freight": "Kohle", "payload": 165, "power": 0, "speed": 25, "gear": 100,
        "weight": BARGE_WEIGHT, "cost": 782042, "runningcost": 573, "intro_year": 1930,
        "hull_z": 1.4, "hold": (0.13, 0.89, 0.78),
        "house": [], "funnel": None,
        "freight_image": True, "freight_types": vehicle_art.BULK_TYPES,
    },
    {
        # payload の手本は pak128 の MHz-OT5_Oil_Barge（自走）。積荷はタンクの中なので、積んだ絵は船体が沈むだけ（ガソリンも同じ絵）
        "name": "pak256_barge_oil", "dir": "barge_oil", "stem": "barge_oil", "title": "油槽はしけ", "role": "barge",
        "player_body": True,
        "real_length_m": 23.1, "width_m": 7.5, "blunt": BARGE_PLAN,
        "engine_type": "none", "sound": "pak256_ship.wav", "freight": "Oel", "payload": 205, "power": 0, "speed": 25, "gear": 100,
        "weight": BARGE_WEIGHT, "cost": 860000, "runningcost": 750, "intro_year": 1930,
        "hull_z": 1.4,
        "house": [], "funnel": None,
        "freight_image": True,
    },
    {
        # payload の手本は pak128 の MHz-C11C_Wood_Barge、cost は MHz-P11C_Wood_Boat
        "name": "pak256_barge_log", "dir": "barge_log", "stem": "barge_log", "title": "長物はしけ", "role": "barge",
        "player_body": True,
        "real_length_m": 23.1, "width_m": 7.5, "blunt": BARGE_PLAN,
        "engine_type": "none", "sound": "pak256_ship.wav", "freight": "Holz", "payload": 140, "power": 0, "speed": 25, "gear": 100,
        "weight": BARGE_WEIGHT, "cost": 825111, "runningcost": 750, "intro_year": 1930,
        "hull_z": 1.4,
        "house": [], "funnel": None,
        "freight_image": True, "freight_types": ("Holz", "Bretter"),
    },
    {
        # payload の手本は pak128 の MHz-C35_Goods_Barge（自走）。屋根つきで、空の絵は前の半分の覆いが開く
        "name": "pak256_barge_furniture", "dir": "barge_furniture", "stem": "barge_furniture", "title": "家具はしけ", "role": "barge",
        "player_body": True,
        "real_length_m": 23.1, "width_m": 7.5, "blunt": BARGE_PLAN,
        "engine_type": "none", "sound": "pak256_ship.wav", "freight": "Moebel", "payload": 150, "power": 0, "speed": 25, "gear": 100,
        "weight": BARGE_WEIGHT, "cost": 825000, "runningcost": 750, "intro_year": 1930,
        "hull_z": 1.4, "hold": (0.15, 0.88, 0.76),
        "house": [], "funnel": None,
        "freight_image": True,
    },
    {
        # payload はばら積みはしけと同じ（pak128 に鋼材の船の手本は無い）
        "name": "pak256_barge_steel", "dir": "barge_steel", "stem": "barge_steel", "title": "鋼材はしけ", "role": "barge",
        "player_body": True,
        "real_length_m": 23.1, "width_m": 7.5, "blunt": BARGE_PLAN,
        "engine_type": "none", "sound": "pak256_ship.wav", "freight": "Stahl", "payload": 165, "power": 0, "speed": 25, "gear": 100,
        "weight": BARGE_WEIGHT, "cost": 782000, "runningcost": 470, "intro_year": 1930,
        "hull_z": 1.4, "hold": (0.14, 0.88, 0.78),
        "house": [], "funnel": None,
        "freight_image": True,
    },
    {
        # 値の手本は pak128 の MHz-R2A_Push-Tug（cost・weight・runningcost）。出力は満載のはしけ 3 隻が動くよう 1200kW（役 "tug"）。
        # front_units: 船首が基準点より前に出る量（単位）。前のはしけ（length 14）の船尾に船首が来るように 7（胴の真ん中は基準点ではない）
        "name": "pak256_push_tug", "dir": "push_tug", "stem": "push_tug", "title": "押し船", "role": "tug",
        "player_body": True, "player_sub": True,
        "night_lights": True,
        "real_length_m": 14.85, "width_m": 6.0, "front_units": 7, "blunt": (2.4, 1.8, 2.0, 1.0),
        "engine_type": "diesel", "sound": "pak256_ship.wav", "smoke": "pak256_smoke_ship",
        "freight": "None", "payload": 0, "power": 1200, "speed": 25, "gear": 100,
        "weight": 68, "cost": 280231, "runningcost": 30, "intro_year": 1930,
        "hull_z": 1.7,
        "house": [(0.27, 0.80, 0.74, 1.7, 3.8), (0.30, 0.53, 0.60, 3.8, 7.1)],
        "funnel": (0.61, 0.73, 0.22, 3.8, 6.2),
    },
    {
        # 値の手本は pak128 の British_Premier（docs/vehicles.md の「値の手本」）。海の中型船
        "name": "pak256_tanker", "dir": "tanker", "stem": "tanker", "title": "油槽船",
        "player_body": True, "player_sub": True,
        "night_lights": True,
        "real_length_m": 42.0, "width_m": 9.0, "stern_r": 1.2,
        "engine_type": "diesel", "sound": "pak256_ship.wav", "smoke": "pak256_smoke_ship",
        "freight": "Oel", "payload": 280, "power": 3600, "speed": 19, "gear": 100,
        "weight": 1020, "cost": 6083200, "runningcost": 1071, "intro_year": 1930,
        "hull_z": 2.0,
        "house": [(0.74, 0.95, 0.80, 2.0, 4.6), (0.75, 0.86, 0.68, 4.6, 6.6)],
        "funnel": (0.88, 0.94, 0.28, 4.6, 7.3),
    },
    {
        # 値の手本は pak128 の Post_Barge（docs/vehicles.md の「値の手本」）。自走の小さな船
        "name": "pak256_mail_ship", "dir": "mail_ship", "stem": "mail_ship", "title": "郵便船",
        "player_body": True, "player_sub": True,  # 船体が色1、郵便室の壁と煙突が色2
        "night_lights": True,
        "real_length_m": 24.0, "width_m": 5.6, "bow": 0.28, "stern_r": 1.5,
        "engine_type": "diesel", "sound": "pak256_ship.wav", "smoke": "pak256_smoke_ship",
        "freight": "Post", "payload": 220, "power": 440, "speed": 30, "gear": 140,
        "weight": 87, "cost": 375280, "runningcost": 534, "intro_year": 1930,
        "hull_z": 1.5, "hold": (0.20, 0.41, 0.60),
        "house": [(0.60, 0.90, 0.76, 1.5, 3.7), (0.44, 0.60, 0.68, 1.5, 5.0)],
        "funnel": (0.63, 0.71, 0.30, 3.7, 6.1),
        "freight_image": True,
    },
    {
        # 値の手本は pak128 の Black_Osprey_(goods)（docs/vehicles.md の「値の手本」）。海の中型船
        "name": "pak256_freighter", "dir": "freighter", "stem": "freighter", "title": "雑貨船",
        "player_body": True, "player_sub": True,
        "night_lights": True,
        "real_length_m": 42.0, "width_m": 9.0, "stern_r": 2.2,
        "engine_type": "diesel", "sound": "pak256_ship.wav", "smoke": "pak256_smoke_ship",
        "freight": "Moebel", "payload": 300, "power": 2500, "speed": 20, "gear": 100,
        "weight": 820, "cost": 6789800, "runningcost": 1323, "intro_year": 1930,
        "hull_z": 2.0,
        "house": [(0.41, 0.63, 0.82, 2.0, 4.5), (0.42, 0.51, 0.72, 4.5, 6.9)],
        "funnel": (0.55, 0.61, 0.28, 4.5, 7.2),
        "freight_image": True,
    },
    {
        # 値の手本は pak128 の Patagonia（運行費は収支のレンジに合わせて 1405 → 2200。docs/vehicles.md の「値の手本」）
        "name": "pak256_ship_container", "dir": "container_ship", "stem": "container_ship", "title": "コンテナ船",
        "player_body": True, "player_sub": True,
        "night_lights": True,
        "real_length_m": 48.0, "width_m": 9.0, "stern_r": 0.8,
        "engine_type": "diesel", "sound": "pak256_ship.wav", "smoke": "pak256_smoke_ship",
        "freight": "Moebel", "payload": 350, "power": 9500, "speed": 35, "gear": 100,
        "weight": 840, "cost": 10221400, "runningcost": 2200, "intro_year": 1970,
        "hull_z": 2.0,
        "house": [(0.80, 0.905, 0.84, 2.0, 6.3), (0.795, 0.875, 0.90, 6.3, 7.55)],
        "funnel": (0.915, 0.965, 0.34, 2.0, 7.3),
        "freight_image": True,
    },
    {
        # 値の手本は pak128 の Ferry_yeu_128set（速さ 37 → 55、運行費 915 → 1100。docs/vehicles.md の「値の手本」）
        "name": "pak256_ship_catamaran", "dir": "catamaran", "stem": "catamaran", "title": "高速双胴船",
        "player_body": True, "player_sub": True,  # 船体の側面が色1、客室の屋根の縁と操舵室の屋根の帯が色2
        "night_lights": True,
        "real_length_m": 33.0, "width_m": 10.0, "demi": 1.45, "bow": 0.3, "stern_r": 0.25,
        "engine_type": "diesel", "sound": "pak256_ship.wav", "smoke": "pak256_smoke_ship",
        "freight": "Passagiere", "payload": 300, "power": 2400, "speed": 55, "gear": 100,
        "weight": 70, "cost": 800000, "runningcost": 1100, "fixed_cost": 1000, "intro_year": 1990,
        "hull_z": 1.9,
        "house": [], "funnel": None,
    },
]


def length_of(spec):
    return V.length_units(spec["real_length_m"] * spec.get("scale", 1))


def cell_of(spec):
    return spec.get("cell", 512)


def pad_of(spec):
    """256 のセルの座標を大きいセルの真ん中へ置くときのずれ。"""
    return (cell_of(spec) - 256) // 2


def shift_of(spec):
    """基準点が船首の先から後ろへ何 m か。ふつうは胴の真ん中。押し船は front_units（前のはしけの船尾に船首を合わせる）。"""
    return spec.get("front_units", length_of(spec) / 2) * V.M_PER_UNIT


def hull_of(spec):
    length = length_of(spec) * V.M_PER_UNIT
    if "demi" in spec:   # 双胴船: 2 つの細い船体（中心線の間は水面）
        off = spec["width_m"] / 2 - spec["demi"]
        one = outline(0.0, length, spec["demi"], bow=length * spec["bow"], stern_r=spec["stern_r"])
        return [(b, y + s * off) for s in (1, -1) for b, y in one]
    if "blunt" in spec:
        bow_w, bow_c, stern_w, stern_c = spec["blunt"]
        right = [(0.0, bow_w), (bow_c, spec["width_m"] / 2), (length - stern_c, spec["width_m"] / 2), (length, stern_w)]
        return right + [(b, -y) for b, y in reversed(right)]
    return outline(0.0, length, spec["width_m"] / 2, bow=length * spec.get("bow", 0.2), stern_r=spec.get("stern_r", 0.0))


class Frame:
    """船の座標（前からの長さ m, 右への距離 m, 高さ m）を、セルの画面の座標にする。"""

    def __init__(self, spec, direction):
        self.h = V.HEADING[direction]
        self.r = (-self.h[1], self.h[0])
        self.pad = pad_of(spec)
        self.shift = shift_of(spec)

    def ground(self, back_m, side_m):
        hx, hy = self.h
        rx, ry = self.r
        back_m -= self.shift
        return (-hx * back_m + rx * side_m) / V.M_PER_TILE, (-hy * back_m + ry * side_m) / V.M_PER_TILE

    def P(self, pt, z):
        x, y = self.ground(*pt)
        sx, sy = V.to_screen(x, y, z)
        return (sx + self.pad) * SS, (sy + self.pad) * SS

    def depth(self, pt):
        x, y = self.ground(*pt)
        return x + y


def outline(back0, back1, half, bow=0.0, stern_r=0.0):
    """上から見た輪郭（前からの長さ, 右への距離）。bow（m）> 0 なら、前の端をとがらせる。右回り。
    stern_r（m）> 0 なら、船尾の角を、半径 stern_r の丸みに 45° で接する線で落とす。"""
    if bow and stern_r:
        cut = (2 - 2 ** 0.5) * stern_r
        right = [(back0 + bow * 0.5, half * 0.7), (back0 + bow, half), (back1 - cut, half * 0.92), (back1, half * 0.92 - cut)]
        return [(back0, 0.0)] + right + [(b, -y) for b, y in reversed(right)]
    if bow:
        return [(back0, 0.0), (back0 + bow * 0.5, half * 0.7), (back0 + bow, half), (back1, half * 0.92),
                (back1, -half * 0.92), (back0 + bow, -half), (back0 + bow * 0.5, -half * 0.7)]
    return [(back0, half), (back1, half), (back1, -half), (back0, -half)]


def sheet_rows(spec):
    return len(vehicle_art.freight_rows(spec))


def constraint_lines(spec):
    """押し船とはしけの連結の指定。はしけは前に（無し・はしけ）、後ろに（はしけ・押し船）。押し船は前にはしけだけ、後ろは無し。"""
    role = spec.get("role")
    if not role:
        return []
    barges = [s["name"] for s in VEHICLES if s.get("role") == "barge"]
    tugs = [s["name"] for s in VEHICLES if s.get("role") == "tug"]
    prev = ["none", *barges] if role == "barge" else barges
    nxt = barges + tugs if role == "barge" else ["none"]
    lines = ["constraint:       # 押し船とはしけのつなぎ方（docs/vehicles.md の「船」）"]
    for key, names in (("prev", prev), ("next", nxt)):
        lines.append(f"  {key}:")
        lines += [f"    {i}: {name}" for i, name in enumerate(names)]
    return lines


def yaml_lines(spec):
    stem = spec["stem"]
    length = length_of(spec)
    pad = pad_of(spec)
    scale = f"大型船は実物の {spec['scale']:g} 倍" if "scale" in spec else "船は実物比例"
    lines = [
        f"# {spec['title']}。この表は draw_ships.py が書き出す。絵は Blender で描く（blender/。docs/blender-art.md）。",
        f"# 実物 {spec['real_length_m']:g}m。{scale}で、length {length}（docs/standards.md の 4 章「船・飛行機」）。",
        "# 値は pak128 の同じ種類の船の機能上の数値に合わせた（docs/vehicles.md の「船」）。",
        *vehicle_art.dat_lines(spec, "water", length),
        *constraint_lines(spec),
        f"cell_size: {cell_of(spec)}",
        "emptyimage:       # 向きごとの絵" + ("（0 行 = 空）" if spec.get("freight_image") else ""),
    ]
    for i, direction in enumerate(V.DIRECTIONS):
        lines.append(f"  {direction}: {stem}.0.{i},-{pad},-{pad}")
    lines += vehicle_art.freight_lines(lambda row, i: f"{stem}.{row}.{i},-{pad},-{pad}", spec.get("freight_types"), spec.get("freight_image"))
    return "\n".join(lines) + "\n"


def main():
    ap = argparse.ArgumentParser()
    vehicle_art.add_trial_args(ap)
    args = ap.parse_args()
    for spec in vehicle_art.select(VEHICLES, args.only):
        out = args.out or os.path.join(HERE, spec["dir"])
        os.makedirs(out, exist_ok=True)
        with open(os.path.join(out, spec["stem"] + ".yaml"), "w", encoding="utf-8", newline="\n") as f:
            f.write(yaml_lines(spec))
        print("wrote", os.path.join(out, spec["stem"] + ".yaml"))


if __name__ == "__main__":
    main()
