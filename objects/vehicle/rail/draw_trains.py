"""線路の車両（気動車・付随車）の絵と表を書き出す（docs/vehicles.md の「線路の車両」・#46）。MIT License。
絵は仮（箱を組んだ物）で、見た目は後から描き直す。

- 画面の大きさは pak128.Japan の手本（`yoshi_kiha35_m`）の 2 倍（docs/standards.md の 4 章「大きさ」）。長さは実物の換算のままで、
  幅と高さは実物の値に `tools/vehicles.py` の `RAIL_WIDTH_SCALE`・`RAIL_HEIGHT_SCALE` を掛けて描く。
- 長さと描画位置は tools/vehicles.py の決まりで決める。線路の車両は車線のずれを付けず、線路の中心（基準点）に描く
  （`footprint(centered=True)`）。20m の車体は length=12 で、横の斜めでは 1 タイルのセル（256）に収まらないので、512 のセルに描く
  （表に cell_size: 512 と位置合わせ -128,-128 を書く。docs/layout.md の「セルの大きさ」）。
- 8 方向を 512px のセルに横に並べたシート（4096x512）を車両ごとに `<名前>/<名前>.png` に、表を `<名前>.yaml` に書く。
- 道路の車両の描く道具（objects/vehicle/road/draw_vehicles.py）の箱を組む関数と色の決まりを読んで使う（道具を写して増やさない）。
- 車輪の下端の高さは `V.RAIL_WHEEL_DROP_PX`（地面より何 px 下に描くか。今は 0 = 地面の高さ。docs/vehicles.md）。

使い方（Pillow が要る。書き出した PNG と表は git に入れる）:
    python -X utf8 objects/vehicle/rail/draw_trains.py
試験の印（車体の地面の枠と基準点）を重ねた絵を別の場所に書くとき（git に入れない）:
    python -X utf8 objects/vehicle/rail/draw_trains.py --marker --out build/train_marker
"""
import argparse
import importlib.util
import os
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "..", "tools"))
import vehicle_art  # noqa: E402
import vehicles as V  # noqa: E402

_DV = os.path.join(HERE, "..", "road", "draw_vehicles.py")
_spec = importlib.util.spec_from_file_location("draw_vehicles", _DV)
dv = importlib.util.module_from_spec(_spec)
sys.modules["draw_vehicles"] = dv
_spec.loader.exec_module(dv)

CELL = 512  # 20m の車体が収まるセル
PAD = (CELL - V.CELL) // 2  # 256 のセルの絵を 512 のセルの真ん中に置く（256 のセルの座標 + PAD）。位置合わせは -PAD
CHASSIS = (44, 44, 50)  # 台車のあたりの暗い帯
GLASS = dv.GLASS
SIDE_WINDOWS = 6  # 車体の横の窓の数

WIDTH_M = 2.8
HEIGHT_M = 3.6
FLOOR_M = 0.9  # 床の下面（台車の上）
BOGIE_WIDTH_M = 2.2

# --- 貨車の箱（#250）。色は道路のトラックの荷台・積み荷と同じ（draw_vehicles.py の定数を読む。箱の並びと積んだ絵の色をそろえる） ---
_SLAB = 0.15  # 床の厚み（m）
_RAIL = 0.45  # 柱の間の低い側板の高さ（床の上。m）


def _floor(z, color):
    return (0.0, 1.0, 0.0, 1.0, z, z + _SLAB, color, "floor")


def _posts(z, top, color):
    """四隅の柱（長物用・混載用の貨車の枠）。外側の角が車体の四隅に来る。"""
    return tuple((t0, t1, s0, s1, z, top, color, "wall")
                 for t0, t1 in ((0.0, 0.04), (0.96, 1.0)) for s0, s1 in ((0.0, 0.08), (0.92, 1.0)))


def _sides(z, color):
    """柱の間の低い側板（前後の板と、左右の板）。"""
    return ((0.0, 0.04, 0.0, 1.0, z, z + _RAIL, color, "wall"), (0.96, 1.0, 0.0, 1.0, z, z + _RAIL, color, "wall"),
            (0.0, 1.0, 0.0, 0.08, z, z + _RAIL, color, "wall"), (0.0, 1.0, 0.92, 1.0, z, z + _RAIL, color, "wall"))


# 石炭の貨車: 上の開いた箱（灰色の鉄。荷台と同じ色）。空は底（INSIDE）が見え、積むと石炭の山が壁より少し高く盛る
COAL_BODY = dv.BED[5]
_CZ = 0.7  # 床の下面
COAL_TOP = 2.1  # 壁の上
COAL_EMPTY = (
    _floor(_CZ, dv.INSIDE),
    (0.0, 0.06, 0.0, 1.0, _CZ, COAL_TOP, COAL_BODY, "wall"), (0.94, 1.0, 0.0, 1.0, _CZ, COAL_TOP, COAL_BODY, "wall"),
    (0.06, 0.94, 0.0, 0.06, _CZ, COAL_TOP, COAL_BODY, "wall"), (0.06, 0.94, 0.94, 1.0, _CZ, COAL_TOP, COAL_BODY, "wall"),
)
COAL_ROWS = (COAL_EMPTY, COAL_EMPTY + ((0.08, 0.92, 0.1, 0.9, _CZ + _SLAB, COAL_TOP + 0.15, dv.COAL[5], "load"),))

# 長物用の貨車: 平らな床と四隅の柱。木材は丸太を 2 段に、板は淡い色の束を高く積む（トラックと同じ色）
LOG_DECK, LOG_Z, LOG_TOP = dv.LOG_DECK[5], 0.8, 2.4
_LZ = LOG_Z + _SLAB
LOG_FRAME = (_floor(LOG_Z, LOG_DECK),) + _posts(_LZ, LOG_TOP, LOG_DECK) + _sides(_LZ, LOG_DECK)
LOG_ROWS = (
    LOG_FRAME,
    LOG_FRAME + ((0.06, 0.94, 0.12, 0.88, _LZ, _LZ + 0.75, dv.LOG_LOGS[0][5], "load"),
                 (0.10, 0.90, 0.26, 0.74, _LZ + 0.75, _LZ + 1.3, dv.LOG_LOGS[1][5], "load")),
    LOG_FRAME + ((0.06, 0.94, 0.16, 0.84, _LZ, _LZ + 1.25, dv.LOG_PLANKS[0][5], "load"),),
)

# 混載用の貨車: 長物用と同じ枠で、色の違う箱を 3 つ並べる
MIX_DECK, MIX_Z, MIX_TOP = dv.MIX_DECK[5], 0.8, 2.4
_MZ = MIX_Z + _SLAB
MIX_FRAME = (_floor(MIX_Z, MIX_DECK),) + _posts(_MZ, MIX_TOP, MIX_DECK) + _sides(_MZ, MIX_DECK)
MIX_ROWS = (
    MIX_FRAME,
    MIX_FRAME + ((0.06, 0.34, 0.14, 0.86, _MZ, _MZ + 1.0, dv.MIX_LOAD[0][5], "load"),
                 (0.37, 0.64, 0.17, 0.83, _MZ, _MZ + 0.7, dv.MIX_LOAD[1][5], "load"),
                 (0.67, 0.94, 0.14, 0.86, _MZ, _MZ + 1.1, dv.MIX_LOAD[2][5], "load")),
)

# 蒸気機関車（炭水車を含む 1 両）: 前（t=0）から煙室・ボイラー・運転室・炭水車。箱を組んだ物（貨車と同じ組み方）。
# 位置は車体の長さ・幅の 0〜1、高さは m。煙突・ドーム・石炭の山・動輪（横の黒い円盤の代わりの薄い箱）で蒸気機関車に読ませる。
STEAM_BLACK = (44, 44, 50)
STEAM_BOILER = (84, 88, 100)
STEAM_BRASS = (176, 142, 64)
STEAM_CAB = (126, 52, 40)
STEAM_WHEEL = (170, 40, 36)  # 動輪の縁（赤）
_SZ = 1.0  # 台枠の上面（床の下面は 0.9。台車の帯の上）


def _wheels(spans, z0, z1):
    """動輪・従輪（両側の薄い箱）。spans は (前からの位置の始め, 終わり) の並び。"""
    return tuple((t0, t1, s0, s1, z0, z1, STEAM_WHEEL, "wall")
                 for t0, t1 in spans for s0, s1 in ((0.06, 0.12), (0.88, 0.94)))


STEAM_BODY = (
    (0.0, 1.0, 0.0, 1.0, 0.9, _SZ, STEAM_BLACK, "floor"),                       # 台枠
    (0.02, 0.50, 0.18, 0.82, _SZ, 3.2, STEAM_BOILER, "wall"),                      # ボイラーと煙室
    (0.02, 0.10, 0.16, 0.84, _SZ, 3.25, STEAM_BLACK, "wall"),                      # 煙室
    (0.04, 0.12, 0.36, 0.64, 3.25, 4.5, STEAM_BLACK, "wall"),                       # 煙突
    (0.26, 0.36, 0.34, 0.66, 3.2, 3.85, STEAM_BRASS, "wall"),                       # 蒸気ドーム
    (0.50, 0.72, 0.08, 0.92, _SZ, 3.7, STEAM_CAB, "wall"),                         # 運転室
    (0.48, 0.74, 0.05, 0.95, 3.7, 3.9, (60, 60, 68), "floor"),                     # 運転室の屋根
    (0.72, 1.0, 0.10, 0.90, _SZ, 2.3, (66, 70, 82), "wall"),                        # 炭水車
    (0.74, 0.98, 0.17, 0.83, 2.3, 2.75, dv.COAL[5], "load"),                       # 石炭の山
) + _wheels(((0.10, 0.18), (0.26, 0.38), (0.40, 0.50), (0.78, 0.86), (0.90, 0.98)), 0.1, 1.0)
STEAM_ROWS = (STEAM_BODY,)

# 電気機関車（#669）: 前後対称の箱形。両端に運転台（前面ガラス）、屋根の両端に菱形のパンタグラフ（上げた形）、真ん中に屋根の機器。
# 車体と台枠・屋根の板は箱（boxes_rows。外接の検査もこの箱で出す）で、窓・帯・通風口は車体の箱の面に貼る（draw_body と同じ描き方。
# 面に薄い箱を足すと、奥行きの順で端の窓が車体の下に潜るため）。屋根の上の箱（下の高さが ELEC_ROOF_Z 以上）は車体の後に描く。
ELEC_BODY_COLOR = (98, 40, 46)  # ぶどう色に近い濃い赤茶（ディーゼル機関車の青灰・蒸気機関車の黒・気動車のクリームと見分ける）
ELEC_STRIPE = (236, 214, 150)  # 明るい帯
ELEC_ROOF = (124, 124, 130)
ELEC_FRAME = (44, 44, 50)  # 台枠
ELEC_PANTO = (52, 54, 60)  # パンタグラフ（暗い灰色）
ELEC_EQUIP = (96, 98, 106)  # 屋根の機器
ELEC_ROOF_Z = 3.75  # 屋根の板の上面
ELEC_SHELL = (0.01, 0.99, 0.03, 0.97)  # 車体の箱（前から・横から）。台枠は全幅で、両横に少し張り出す
_EZ = 1.15  # 台枠の上面（車体の下面）
_PANTO_LO, _PANTO_MID, _PANTO_HI = 3.83, 4.45, 5.0  # 菱形の下の頂点・左右の頂点・上の頂点の高さ
ELEC_TOP = 5.08  # 集電舟の上（箱の最高点。辞書の height_m）


def _pantograph(tc, half=0.095, arm=0.014, steps=6, frames=((0.33, 0.38), (0.62, 0.67))):
    """菱形のパンタグラフ 1 基（屋根の上の台・菱形の枠 2 枚・集電舟）。tc は前からの位置。枠は細い箱を段に積んで斜めの腕にする。"""
    parts = [(tc - 0.04, tc + 0.04, 0.28, 0.72, ELEC_ROOF_Z, _PANTO_LO, ELEC_PANTO, "floor")]  # 台（碍子の上の枠）
    zs = [_PANTO_LO + (_PANTO_MID - _PANTO_LO) * i / steps for i in range(steps + 1)]
    zs += [_PANTO_MID + (_PANTO_HI - _PANTO_MID) * i / steps for i in range(1, steps + 1)]
    for z0, z1 in zip(zs, zs[1:]):
        zc = (z0 + z1) / 2
        w = half * (1 - abs(zc - _PANTO_MID) / ((_PANTO_MID - _PANTO_LO) if zc < _PANTO_MID else (_PANTO_HI - _PANTO_MID)))
        for s0, s1 in frames:  # 枠は両側の 2 枚（端から見ると門の形）
            for t in (tc - w, tc + w):
                parts.append((t - arm, t + arm, s0, s1, z0, z1, ELEC_PANTO, "wall"))
    parts.append((tc - 0.016, tc + 0.016, 0.18, 0.82, _PANTO_HI, ELEC_TOP, ELEC_PANTO, "wall"))  # 集電舟（横いっぱいの棒）
    return tuple(parts)


ELEC_BODY = (
    (0.0, 1.0, 0.0, 1.0, 0.9, _EZ, ELEC_FRAME, "floor"),                                   # 台枠
    ELEC_SHELL + (_EZ, 3.6, ELEC_BODY_COLOR, "wall"),                                       # 車体
    ELEC_SHELL + (3.6, ELEC_ROOF_Z, ELEC_ROOF, "floor"),                                    # 屋根の板
    (0.36, 0.64, 0.22, 0.78, ELEC_ROOF_Z, 4.0, ELEC_EQUIP, "wall"),                         # 屋根の機器
) + _pantograph(0.19) + _pantograph(0.81)
ELEC_ROWS = (ELEC_BODY,)
# 電車の電動車（#714。Blender の絵）。外接の検査の箱: 車体（床 〜 屋根 3.6m）・パンタグラフの菱形の枠・集電舟（今の電気機関車の ELEC_TOP と同じ高さ）。
# 位置は前からの割合（20m の車体。パンタグラフは屋根の真ん中 9.9m）。窓・帯などは貼らない（絵は Blender。このスクリプトは表と検査の箱だけ）
_EMU_L = 12 * 1.65  # 描く長さ 19.8m
EMU_BODY = (
    (0.0, 1.0, 0.0, 1.0, 0.9, 3.6, ELEC_FRAME, "wall"),  # 車体（台枠の下面 〜 屋根の頂）
    ((9.9 - 1.254) / _EMU_L, (9.9 + 1.254) / _EMU_L, 0.5 - 0.41 / 2.8, 0.5 + 0.41 / 2.8, 3.6, 4.57, ELEC_PANTO, "wall"),  # 菱形の枠
    ((9.9 - 0.21) / _EMU_L, (9.9 + 0.21) / _EMU_L, 0.5 - 0.77 / 2.8, 0.5 + 0.77 / 2.8, 4.9, ELEC_TOP, ELEC_PANTO, "wall"),  # 集電舟
)
EMU_ROWS = (EMU_BODY,)
# 車体の面に貼る物。横: (前からの位置の始め, 終わり, 下, 上, 色)。端（前面・後面）: (横の位置の始め, 終わり, 下, 上, 色)。前後対称に置く
ELEC_SIDE = (
    (0.0, 1.0, _EZ, 1.45, ELEC_FRAME),                                                     # 裾の暗い帯
    (0.0, 1.0, 2.0, 2.18, ELEC_STRIPE),                                                     # 明るい帯
    (0.04, 0.11, 2.45, 3.15, GLASS), (0.89, 0.96, 2.45, 3.15, GLASS),                       # 運転室の横の窓
) + tuple((t, t + 0.08, 2.45, 3.05, (54, 26, 30)) for t in (0.24, 0.36, 0.56, 0.68))      # 機械室の通風口
ELEC_END = (
    (0.0, 1.0, _EZ, 1.45, ELEC_FRAME),
    (0.0, 1.0, 2.0, 2.18, ELEC_STRIPE),
    (0.10, 0.46, 2.45, 3.2, GLASS), (0.54, 0.90, 2.45, 3.2, GLASS),                         # 前面ガラス（2 枚）
    (0.44, 0.56, 3.3, 3.5, (240, 230, 170)),                                                # 前照灯
)

# 車両の表。値は pak128 の同じ時代の手本の機能上の数値に合わせた（手本の名前は docs/vehicles.md の表）。
# 表を書く所と検査（tools/test_vehicle_rail.py）は、次の項目から表と絵の期待値を出す。郵便・貨物の車両も同じ項目で足す。
# - freight: 積む物（dat の freight）。docs/vehicles.md の表の freight と同じにする。
# - engine_type / sound / smoke: 動力のある車両だけに書く（無ければ dat にも書かない）。音と煙の名前は objects/smoke/・sound/ にあるもの。
# - constraint_prev: 連結の指定（dat の constraint[prev]）の物の名前。先頭にならない車両だけに書く（無ければ先頭にもなれる）。
#   貨車（style: wagon）には書かない（couple_wagons が役割から埋める）。
# - freight_image: True なら、積んだ絵（freightimage）の行をシートの 2 行目以降に描いて表に書く（無ければ空の絵の 1 行だけ）。
# - standards: docs/standards.md の 4 章「大きさ」の表の、この車両の行の名前（目標の画面の大きさと length は、そこから引く）。
# - style: 車体の描き方。coach（既定。窓の並ぶ客車）・loco（機関車）・mailvan（郵便車）・wagon（貨車。boxes_rows の箱を組む）・steam（蒸気機関車。boxes_rows の箱を組む。前後が非対称）・
#   electric（電気機関車。boxes_rows の箱に、窓・帯を車体の面に貼る。前後対称。draw_electric）。
# - blender: True なら、絵（PNG）は Blender で描く（<dir>/blender/render_<stem>.py。docs/blender-art.md）。このスクリプトは表（.yaml）だけを書き、
#   PNG は書かない（街の建物の draw_buildings.py の draw=None と同じ）。表の検査と絵の検査（tools/test_vehicle_rail.py）は、コミットした PNG を見る。
# - width_m / height_m / floor_m / bogie_width_m: 車体の幅・屋根（壁の上）の高さ・床の下面・台車の幅（実物の m）。書かなければ上の既定
#   （気動車の値）。検査は `dims(spec)` で同じ値を読む。
# - boxes_rows（wagon）: シートの行ごとの箱の並び（0 行 = 空、1 行から積んだ絵）。箱は
#   (前からの位置の始め, 終わり, 横の位置の始め, 終わり, 下の高さ m, 上の高さ m, 色, 種類)。位置は車体の長さ・幅の 0〜1。
#   種類は floor（床。上の面も描く）・wall（壁・柱）・load（積み荷）。
# - freight_types（wagon）: 積み荷ごとに絵を分けるときの貨物の名前（1 行目から。表に freightimagetype が出る）。
# - glass_z（loco・運転席のある coach）: 前面ガラスの下端・上端の高さ m（無ければ気動車と同じ 1.9〜3.1）。
# - vent_z（loco）: 横の通風口の下端・上端（無ければ 1.6〜2.7）。window_z（coach）: 横の窓の下端・上端（無ければ 1.9〜3.0）。狭軌の車両（objects/vehicle/narrow/）が
#   低い車体に合わせて書く（無い車両の絵は変わらない）。
VEHICLES = [
    {
        "name": "pak256_railcar", "dir": "railcar", "stem": "railcar", "title": "気動車",
        "real_length_m": 20.0, "standards": "気動車・付随車",
        "freight": "Passagiere", "engine_type": "diesel", "sound": "pak256_railcar.wav", "smoke": "pak256_smoke_diesel",
        "payload": 52, "power": 181, "speed": 60, "gear": 110, "weight": 23,
        "cost": 4468000, "runningcost": 100, "intro_year": 1930, "retire_year": 1961,  # 引退年 = 後継（railcar_2）の登場年 1953 + 8（#713）
        "body": (214, 196, 150), "band": (52, 112, 84), "cab": True,
    },
    {
        "name": "pak256_railcar_trailer", "dir": "railcar_trailer", "stem": "railcar_trailer", "title": "気動車の付随車",
        "real_length_m": 20.0, "standards": "気動車・付随車",
        "freight": "Passagiere", "constraint_prev": ["pak256_railcar", "pak256_railcar_trailer", "pak256_diesel_loco", "pak256_mail_van", "pak256_diesel_loco_2", "pak256_railcar_2", "pak256_railcar_trailer_2"],
        "payload": 70, "power": 0, "speed": 82, "gear": 100, "weight": 23,
        "cost": 2582000, "runningcost": 43, "intro_year": 1930, "retire_year": 1961,  # 引退年 = 後継（railcar_trailer_2）の登場年 1953 + 8（#713）
        "body": (214, 196, 150), "band": (52, 112, 84), "cab": False,
    },
    # 以下は #250。値は pak128 の同じ種類の手本（docs/vehicles.md の表）の機能上の数値。手本の大きさは docs/standards.md の 4 章。
    {
        "name": "pak256_diesel_loco", "dir": "diesel_loco", "stem": "diesel_loco", "title": "ディーゼル機関車", "style": "loco",
        "real_length_m": 13.2, "standards": "ディーゼル機関車",
        "width_m": 2.2, "height_m": 3.5, "floor_m": 0.9, "bogie_width_m": 1.7, "glass_z": (2.0, 3.2),
        "freight": "None", "engine_type": "diesel", "sound": "pak256_railcar.wav", "smoke": "pak256_smoke_diesel",
        "payload": 0, "power": 1000, "speed": 90, "gear": 100, "weight": 89,
        "cost": 26248000, "runningcost": 176, "intro_year": 1930, "retire_year": 1968,  # 引退年 = 後継（diesel_loco_2）の登場年 1960 + 8（#698）
        "body": (64, 88, 120), "band": (44, 44, 52), "cab": True,
        "blender": True,  # 絵は Blender（diesel_loco/blender/render_diesel_loco.py。#683）。このスクリプトは表だけ書く
    },
    {
        "name": "pak256_mail_van", "dir": "mail_van", "stem": "mail_van", "title": "郵便車", "style": "mailvan",
        "real_length_m": 13.2, "standards": "郵便車",
        "width_m": 2.4, "height_m": 3.4, "floor_m": 0.9, "bogie_width_m": 1.8,
        "freight": "Post", "constraint_prev": ["pak256_diesel_loco", "pak256_railcar", "pak256_railcar_trailer", "pak256_mail_van", "pak256_steam_loco", "pak256_passenger_coach", "pak256_passenger_coach_2", "pak256_electric_loco", "pak256_diesel_loco_2", "pak256_railcar_2", "pak256_railcar_trailer_2", "pak256_electric_loco_2"],
        "payload": 65, "power": 0, "speed": 112, "gear": 100, "weight": 26,
        "cost": 5294000, "runningcost": 64, "intro_year": 1930,
        "body": (200, 62, 52), "band": (236, 220, 120), "cab": False,
    },
    {
        "name": "pak256_coal_wagon", "dir": "coal_wagon", "stem": "coal_wagon", "title": "石炭の貨車", "style": "wagon",
        "real_length_m": 8.25, "standards": "石炭の貨車",
        "width_m": 2.6, "height_m": COAL_TOP, "floor_m": _CZ, "bogie_width_m": 2.0,
        "freight": "Kohle", "freight_image": True, "boxes_rows": COAL_ROWS,
        "payload": 20, "power": 0, "speed": 50, "gear": 100, "weight": 13,
        "cost": 350000, "runningcost": 10, "intro_year": 1930,
    },
    {
        "name": "pak256_log_wagon", "dir": "log_wagon", "stem": "log_wagon", "title": "長物用の貨車", "style": "wagon",
        "real_length_m": 13.2, "standards": "長物用の貨車",
        "width_m": 2.2, "height_m": LOG_TOP, "floor_m": LOG_Z, "bogie_width_m": 1.8,
        "freight": "Holz", "freight_image": True, "boxes_rows": LOG_ROWS, "freight_types": ("Holz", "Bretter"),
        "payload": 12, "power": 0, "speed": 50, "gear": 100, "weight": 4,
        "cost": 258000, "runningcost": 7, "intro_year": 1930,
    },
    {
        "name": "pak256_mixed_wagon", "dir": "mixed_wagon", "stem": "mixed_wagon", "title": "混載用の貨車", "style": "wagon",
        "real_length_m": 13.2, "standards": "混載用の貨車",
        "width_m": 2.2, "height_m": MIX_TOP, "floor_m": MIX_Z, "bogie_width_m": 1.8,
        "freight": "Moebel", "freight_image": True, "boxes_rows": MIX_ROWS,
        "payload": 20, "power": 0, "speed": 90, "gear": 100, "weight": 16,
        "cost": 999000, "runningcost": 15, "intro_year": 1930,
    },
    # 以下は #668（蒸気機関車と客車。方針は docs/vehicle-eras.md の 3.1 の順 1）。
    {
        "name": "pak256_steam_loco", "dir": "steam_loco", "stem": "steam_loco", "title": "蒸気機関車", "style": "steam",
        "real_length_m": 16.5, "standards": "蒸気機関車（炭水車を含む 1 両）",
        "width_m": 2.6, "height_m": 4.5, "floor_m": 0.9, "bogie_width_m": 1.9, "boxes_rows": STEAM_ROWS,
        "freight": "None", "engine_type": "steam", "sound": "pak256_railcar.wav", "smoke": "pak256_smoke_steam",
        "payload": 0, "power": 1348, "speed": 112, "gear": 95, "weight": 92,
        "cost": 33722000, "runningcost": 242, "intro_year": 1930, "retire_year": 1968,  # 後継はディーゼル機関車 2 形（1960）・電気機関車 2 形（1956）（#751）
    },
    {
        "name": "pak256_passenger_coach", "dir": "passenger_coach", "stem": "passenger_coach", "title": "客車", "style": "coach",
        "real_length_m": 20.0, "standards": "気動車・付随車",
        "freight": "Passagiere", "constraint_prev": ["pak256_steam_loco", "pak256_passenger_coach", "pak256_passenger_coach_2", "pak256_diesel_loco", "pak256_mail_van", "pak256_electric_loco", "pak256_diesel_loco_2", "pak256_electric_loco_2"],
        "payload": 44, "power": 0, "speed": 115, "gear": 100, "weight": 24,
        "cost": 2969000, "runningcost": 35, "intro_year": 1930, "retire_year": 1961,  # 引退年 = 後継（passenger_coach_2）の登場年 1951 + 10（#699）
        "body": (70, 96, 72), "band": (186, 160, 100), "cab": False,
    },
    # 以下は #669（電気機関車。手本は pak128 の Renfe_270）。煙は出ないので smoke を書かない。
    {
        "name": "pak256_electric_loco", "dir": "electric_loco", "stem": "electric_loco", "title": "電気機関車", "style": "electric",
        "real_length_m": 13.2, "standards": "電気機関車（パンタグラフ込み）",
        "width_m": 2.4, "height_m": ELEC_TOP, "floor_m": 0.9, "bogie_width_m": 1.8, "boxes_rows": ELEC_ROWS,
        "freight": "None", "engine_type": "electric", "sound": "pak256_railcar.wav",
        "payload": 0, "power": 1323, "speed": 70, "gear": 100, "weight": 102,
        "cost": 42400000, "runningcost": 284, "intro_year": 1930, "retire_year": 1964,  # 引退年 = 後継（electric_loco_2）の登場年 1956 + 8（#734）
    },
    {
        # 世代 2（#698）。手本は pak128 の Renfe_Series_316_(Player_Colors)（1955〜1975。docs/vehicles.md の「値の手本」）。
        # gear は手本の dat に書かれていない（makeobj の既定が 100 なので、手本のとおり 100）。大きさ・length は今のディーゼル機関車と同じ（standards.md の 4 章）。
        # 色は朱と淡い灰（今の青の箱形と分ける。見本の承認 2026-12-19）。
        "name": "pak256_diesel_loco_2", "dir": "diesel_loco_2", "stem": "diesel_loco_2", "title": "ディーゼル機関車 2 形", "style": "loco",
        "real_length_m": 13.2, "standards": "ディーゼル機関車",
        "width_m": 2.2, "height_m": 3.5, "floor_m": 0.9, "bogie_width_m": 1.7, "glass_z": (2.0, 3.2),
        "freight": "None", "engine_type": "diesel", "sound": "pak256_railcar.wav", "smoke": "pak256_smoke_diesel",
        "payload": 0, "power": 1195, "speed": 120, "gear": 100, "weight": 101,
        "cost": 23802000, "runningcost": 129, "intro_year": 1960,
        "body": (160, 80, 52), "band": (172, 176, 176), "cab": True,
        "blender": True,  # 絵は Blender（diesel_loco_2/blender/render_diesel_loco_2.py。#698）。このスクリプトは表だけ書く
    },
    {
        # 旅客車の世代 2 ① 客車（#699）。手本は pak128 の Passagierwagen（1951〜。docs/vehicles.md の「値の手本」）。値は手本のまま（gear は手本の dat に無く、makeobj の既定 100）。
        # 大きさ・length は今の客車と同じ（20m・2.8m・3.6m。standards.md の「気動車・付随車」）。色は淡い灰の車体に朱の帯（新しいディーゼル機関車 2 形と並んで一体に見える。見本の承認 2026-12-19）。
        "name": "pak256_passenger_coach_2", "dir": "passenger_coach_2", "stem": "passenger_coach_2", "title": "客車 2 形", "style": "coach",
        "real_length_m": 20.0, "standards": "気動車・付随車",
        "freight": "Passagiere", "constraint_prev": ["pak256_steam_loco", "pak256_passenger_coach", "pak256_passenger_coach_2", "pak256_diesel_loco", "pak256_mail_van", "pak256_electric_loco", "pak256_diesel_loco_2", "pak256_electric_loco_2"],
        "payload": 100, "power": 0, "speed": 140, "gear": 100, "weight": 34,
        "cost": 7462000, "runningcost": 72, "intro_year": 1951,
        "body": (172, 176, 176), "band": (204, 76, 40), "cab": False,
        "blender": True,  # 絵は Blender（passenger_coach_2/blender/render_passenger_coach_2.py。#699）。このスクリプトは表だけ書く
    },
    # 世代 2（#713）。手本は pak128 の Evil_P-100_(front_engine)（動力車。1944〜1974。docs/vehicles.md の「値の手本」）と Evil_P-100_(carriage)（付随車）。
    # 大きさ・length は今の気動車・付随車と同じ（standards.md の 4 章）。色は朱と淡い灰（#698 のディーゼル機関車 2 形と同じ組。見本の承認 2026-12-19）。
    {
        "name": "pak256_railcar_2", "dir": "railcar_2", "stem": "railcar_2", "title": "気動車 2 形",
        "real_length_m": 20.0, "standards": "気動車・付随車",
        "freight": "Passagiere", "engine_type": "diesel", "sound": "pak256_railcar.wav", "smoke": "pak256_smoke_diesel",
        "payload": 56, "power": 400, "speed": 100, "gear": 116, "weight": 40,
        "cost": 11498000, "runningcost": 132, "intro_year": 1953, "retire_year": 1985,  # 運行費は手本の 263 の半分（切り上げ）。引退年は広軌の気動車 2 形と同じ（#751）
        "body": (160, 80, 52), "band": (172, 176, 176), "cab": True,
        "blender": True,  # 絵は Blender（railcar_2/blender/render_railcar_2.py。#713）。このスクリプトは表だけ書く
    },
    {
        "name": "pak256_railcar_trailer_2", "dir": "railcar_trailer_2", "stem": "railcar_trailer_2", "title": "気動車の付随車 2 形",
        "real_length_m": 20.0, "standards": "気動車・付随車",
        "freight": "Passagiere", "constraint_prev": ["pak256_railcar", "pak256_railcar_trailer", "pak256_railcar_2", "pak256_railcar_trailer_2", "pak256_diesel_loco", "pak256_mail_van", "pak256_diesel_loco_2"],
        "payload": 102, "power": 0, "speed": 100, "gear": 100, "weight": 25,
        "cost": 3760000, "runningcost": 51, "intro_year": 1953, "retire_year": 1985,  # 気動車 2 形とともに引退（#751）
        "body": (160, 80, 52), "band": (172, 176, 176), "cab": False,
        "blender": True,  # 絵は Blender（railcar_trailer_2/blender/render_railcar_trailer_2.py。#713）。このスクリプトは表だけ書く
    },
    {
        # 旅客車の世代 2 ③ 電車の電動車（#714）。手本は pak128 の SMC_XT-300_Toasted_Duck（1946〜1973。docs/vehicles.md の「値の手本」）。値は手本のまま（登場年だけ 1950）。
        # 両端運転台・前後同形・屋根の真ん中にパンタグラフ 1 つ。電気の動力種別なので、架線の下でしか走らない。連結の指定は書かない（先頭にも末尾にもなれる。気動車と同じ）。
        # 色は淡い水色の車体に白の帯（見本の承認 2026-12-19）。パンタグラフの先は今の電気機関車と同じ 5.08m（外接枠の高さ）。
        "name": "pak256_emu", "dir": "emu", "stem": "emu", "title": "電車（電動車）", "style": "electric",
        "real_length_m": 20.0, "standards": "電車の電動車（パンタグラフ込み）",
        "width_m": 2.8, "height_m": ELEC_TOP, "floor_m": 0.9, "bogie_width_m": 2.2, "boxes_rows": EMU_ROWS,
        "freight": "Passagiere", "engine_type": "electric", "sound": "pak256_railcar.wav", "train_set": True,  # 貨車を引かない（couple_wagons が除く）
        "payload": 64, "power": 550, "speed": 100, "gear": 110, "weight": 39,
        "cost": 14531000, "runningcost": 252, "intro_year": 1950, "retire_year": 1979,  # 引退年 = 後継（emu_2）の登場年 1971 + 8（#735）
        "blender": True,  # 絵は Blender（emu/blender/render_emu.py。#714）。このスクリプトは表だけ書く
    },
    {
        # 電車の付随車（#714）。手本は pak128 の SMC_XT-301_(car)。動力なし・運転台なし。電動車・付随車の後ろだけにつながる。
        "name": "pak256_emu_trailer", "dir": "emu_trailer", "stem": "emu_trailer", "title": "電車の付随車", "style": "coach",
        "real_length_m": 20.0, "standards": "気動車・付随車",
        "freight": "Passagiere", "constraint_prev": ["pak256_emu", "pak256_emu_trailer", "pak256_emu_2", "pak256_emu_trailer_2"],
        "payload": 82, "power": 0, "speed": 100, "gear": 100, "weight": 23,
        "cost": 2924000, "runningcost": 39, "intro_year": 1950, "retire_year": 1979,  # 引退年 = 後継（emu_trailer_2）の登場年 1971 + 8（#735）
        "body": (96, 150, 170), "band": (230, 232, 236), "cab": False,
        "blender": True,  # 絵は Blender（emu_trailer/blender/render_emu_trailer.py。#714）。このスクリプトは表だけ書く
    },
    {
        # 電気機関車の世代 2（#734）。手本は pak128 の Renfe_276_(French)（1956〜1997。120km/h・2208kW・length 8）。値は手本のまま（登場年は手本と同じ 1956）。
        # 前後対称・両端運転台・屋根にパンタグラフ 2 基（先は今の電気機関車と同じ 5.08m。外接枠・boxes_rows は今の電気機関車と同じ）。
        # 色はからし色の車体に濃い灰の帯と屋根（見本の承認 2026-12-19。今の赤茶と別）。電気の動力種別なので架線の下でしか走らない。煙は出ない。
        "name": "pak256_electric_loco_2", "dir": "electric_loco_2", "stem": "electric_loco_2", "title": "電気機関車 2 形", "style": "electric",
        "real_length_m": 13.2, "standards": "電気機関車（パンタグラフ込み）",
        "width_m": 2.4, "height_m": ELEC_TOP, "floor_m": 0.9, "bogie_width_m": 1.8, "boxes_rows": ELEC_ROWS,
        "freight": "None", "engine_type": "electric", "sound": "pak256_railcar.wav",
        "payload": 0, "power": 2208, "speed": 120, "gear": 100, "weight": 120,
        "cost": 57442000, "runningcost": 236, "intro_year": 1956,
        "blender": True,  # 絵は Blender（electric_loco_2/blender/render_electric_loco_2.py。#734）。このスクリプトは表だけ書く
    },
    {
        # 電車の世代 2 の電動車（#735）。手本は pak128 の SMC_XT-500_Hot_Duck（1971〜。130km/h・620kW・length 12）。値は手本のまま（登場年は手本と同じ 1971）。
        # 両端運転台・前後同形・屋根の真ん中にパンタグラフ 1 つ（先は今の電車と同じ 5.08m）。電気の動力種別なので、架線の下でしか走らない。連結の指定は書かない（先頭にも末尾にもなれる）。
        # 色は灰緑の銀の車体に赤い帯・濃い灰の屋根（見本の承認 2026-12-20。今の淡い水色と別）。冷房の箱は屋根の色に寄せた（承認の条件）。
        "name": "pak256_emu_2", "dir": "emu_2", "stem": "emu_2", "title": "電車 2 形（電動車）", "style": "electric",
        "real_length_m": 20.0, "standards": "電車の電動車（パンタグラフ込み）",
        "width_m": 2.8, "height_m": ELEC_TOP, "floor_m": 0.9, "bogie_width_m": 2.2, "boxes_rows": EMU_ROWS,
        "freight": "Passagiere", "engine_type": "electric", "sound": "pak256_railcar.wav", "train_set": True,  # 貨車を引かない（couple_wagons が除く）
        "payload": 87, "power": 620, "speed": 130, "gear": 110, "weight": 41,
        "cost": 17865000, "runningcost": 247, "intro_year": 1971,
        "blender": True,  # 絵は Blender（emu_2/blender/render_emu_2.py。#735）。このスクリプトは表だけ書く
    },
    {
        # 電車の世代 2 の付随車（#735）。手本は pak128 の SMC_XT-501_(car)。動力なし・運転台なし。電動車・付随車（今のも 2 形も）の後ろだけにつながる。
        "name": "pak256_emu_trailer_2", "dir": "emu_trailer_2", "stem": "emu_trailer_2", "title": "電車 2 形の付随車", "style": "coach",
        "real_length_m": 20.0, "standards": "気動車・付随車",
        "freight": "Passagiere", "constraint_prev": ["pak256_emu", "pak256_emu_trailer", "pak256_emu_2", "pak256_emu_trailer_2"],
        "payload": 112, "power": 0, "speed": 130, "gear": 100, "weight": 25,
        "cost": 4382000, "runningcost": 45, "intro_year": 1971,
        "body": (150, 172, 160), "band": (170, 40, 44), "cab": False,
        "blender": True,  # 絵は Blender（emu_trailer_2/blender/render_emu_trailer_2.py。#735）。このスクリプトは表だけ書く
    },
]


# 貨車の前につなげる役割（style）。気動車・付随車（coach）の後ろにはつながない
WAGON_PULLERS = ("loco", "steam", "electric", "mailvan", "wagon")


def couple_wagons(vehicles):
    """貨車（style: wagon）の constraint_prev を、表の並びの順で役割から埋める。"""
    names = [s["name"] for s in vehicles if s.get("style") in WAGON_PULLERS and not s.get("train_set")]  # train_set: 電車の電動車（貨車を引かない。#714）
    for spec in vehicles:
        if spec.get("style") == "wagon":
            spec["constraint_prev"] = list(names)


couple_wagons(VEHICLES)


def length_of(spec):
    return V.length_units(spec["real_length_m"])


def dims(spec):
    """車体の (幅, 屋根の高さ, 床の下面, 台車の幅)（実物の m）。辞書に書かなければ気動車の値。検査も同じ値を読む。"""
    return (spec.get("width_m", WIDTH_M), spec.get("height_m", HEIGHT_M), spec.get("floor_m", FLOOR_M),
            spec.get("bogie_width_m", BOGIE_WIDTH_M))


def rows_of(spec):
    """シートの行数（空の絵 + 積んだ絵）。boxes_rows のある貨車はその数、それ以外は積んだ絵の有無で 1 か 2。"""
    if "boxes_rows" in spec:
        return len(spec["boxes_rows"])
    return 2 if spec.get("freight_image") else 1


def draw_body(c, spec, whole, cx, cy, style, floor_m, height_m):
    """客車（coach）・機関車（loco）・郵便車（mailvan）の車体。床から屋根まで車体の長さいっぱいの箱で、端と横の飾りだけが違う。
    coach の描き方は気動車・付随車の絵（git に入っている物）と同じに保つ。"""
    glass_lo, glass_hi = spec.get("glass_z", (1.9, 3.1))
    vent_lo, vent_hi = spec.get("vent_z", (1.6, 2.7))
    win_lo, win_hi = spec.get("window_z", (1.9, 3.0))
    band_top = 1.5 if style == "coach" else 1.3
    for a, b, k, is_front in dv.visible_faces(whole, cx, cy):
        rear = a is whole[2]
        c.quad(a, b, floor_m, band_top, dv.shade(spec["band"], k))  # 下の帯
        c.quad(a, b, band_top, height_m, dv.shade(spec["body"], k))
        if is_front or rear:  # 車体の端
            if spec["cab"]:
                c.quad(dv.lerp(a, b, 0.1), dv.lerp(a, b, 0.9), glass_lo, glass_hi, dv.shade(GLASS, k))  # 運転席の前面ガラス
            else:
                c.quad(dv.lerp(a, b, 0.35), dv.lerp(a, b, 0.65), 1.7, 3.0, dv.shade(GLASS, k))  # 貫通扉の窓
        elif style == "loco":  # 横: 機関室の通風口（暗い）と、運転室の小さな窓
            for t0, t1 in ((0.28, 0.40), (0.44, 0.56), (0.60, 0.72)):
                c.quad(dv.lerp(a, b, t0), dv.lerp(a, b, t1), vent_lo, vent_hi, dv.shade(spec["band"], k))
            for t0, t1 in ((0.05, 0.14), (0.86, 0.95)):
                c.quad(dv.lerp(a, b, t0), dv.lerp(a, b, t1), glass_lo, glass_hi, dv.shade(GLASS, k))
        elif style == "mailvan":  # 横: 引き戸（暗い）と、端の小さな窓
            c.quad(dv.lerp(a, b, 0.40), dv.lerp(a, b, 0.60), 1.3, 2.7, dv.shade(spec["body"], k * 0.7))
            for t0, t1 in ((0.10, 0.18), (0.82, 0.90)):
                c.quad(dv.lerp(a, b, t0), dv.lerp(a, b, t1), 2.0, 2.7, dv.shade(GLASS, k))
        else:  # 横の窓
            for i in range(SIDE_WINDOWS):
                t0 = 0.08 + i * 0.84 / SIDE_WINDOWS
                c.quad(dv.lerp(a, b, t0), dv.lerp(a, b, t0 + 0.84 / SIDE_WINDOWS * 0.7), win_lo, win_hi, dv.shade(GLASS, k))
    c.top(whole, height_m, dv.shade(spec["body"], 1.1))  # 屋根
    if style == "loco":  # 屋根の真ん中の冷却ファン（屋根と同じ高さの暗い面）
        c.top(box_corners(whole, 0.28, 0.72, 0.25, 0.75), height_m, dv.shade(spec["band"], 1.2))


def box_corners(whole, t0, t1, s0, s1):
    """車体の地面の四隅（前の右・前の左・後の左・後の右）から、前から t0〜t1・右から s0〜s1 の箱の四隅を出す（同じ並び）。"""
    fr, fl, bl, br = whole

    def point(t, s):
        return dv.lerp(dv.lerp(fr, br, t), dv.lerp(fl, bl, t), s)

    return (point(t0, s0), point(t0, s1), point(t1, s1), point(t1, s0))


def draw_wagon_parts(c, whole, direction, parts):
    """貨車の箱を奥から重ねる。奥の壁 → 床 → 積み荷 → 手前の壁の順になるよう、中心の奥行き（x + y）、同じなら下の高さの順に描く。"""
    def depth(p):
        box = box_corners(whole, *p[:4])
        return sum(q[0] + q[1] for q in box) / 4

    for part in sorted(parts, key=lambda p: (depth(p), p[4])):
        t0, t1, s0, s1, z0, z1, color, kind = part
        box = box_corners(whole, t0, t1, s0, s1)
        cx = (box[0][0] + box[2][0]) / 2
        cy = (box[0][1] + box[2][1]) / 2
        for a, b, k, _ in dv.visible_faces(box, cx, cy):
            c.quad(a, b, z0, z1, dv.shade(color, k))
        c.top(box, z1, dv.shade(color, 1.0 if kind == "floor" else 1.3 if kind == "load" else 1.15))


def draw_electric(c, whole, parts):
    """電気機関車: 車体の高さまでの箱 → 車体の面に貼る窓・帯 → 屋根の上の箱（パンタグラフ・機器）の順に描く。"""
    draw_wagon_parts(c, whole, None, [p for p in parts if p[4] < ELEC_ROOF_Z])
    shell = box_corners(whole, *ELEC_SHELL)
    cx = (shell[0][0] + shell[2][0]) / 2
    cy = (shell[0][1] + shell[2][1]) / 2
    for a, b, k, is_front in dv.visible_faces(shell, cx, cy):
        if is_front or a is shell[2]:  # 前面・後面
            for u0, u1, z0, z1, color in ELEC_END:
                c.quad(dv.lerp(a, b, u0), dv.lerp(a, b, u1), z0, z1, dv.shade(color, k))
        else:  # 横（前から後ろへの向きにそろえる）
            front, rear = (a, b) if a is shell[1] else (b, a)
            for u0, u1, z0, z1, color in ELEC_SIDE:
                c.quad(dv.lerp(front, rear, u0), dv.lerp(front, rear, u1), z0, z1, dv.shade(color, k))
    draw_wagon_parts(c, whole, None, [p for p in parts if p[4] >= ELEC_ROOF_Z])


def draw_cell(spec, direction, marker, loaded=0):
    """1 方向のセル（512x512、RGBA）を描く。蒸気機関車（style: steam）以外は前後が同じ形で、逆向きに走っても崩れない（蒸気機関車は逆向きだと炭水車が前に出る）。
    loaded は行の番号（0 = 空の絵、1 から積んだ絵）。貨車（style: wagon）だけが行ごとに荷を描き分け、
    客車・機関車・郵便車は空の絵と同じ（積んだ絵を持たない）。"""
    length = length_of(spec)
    width_m, height_m, floor_m, bogie_width_m = dims(spec)
    style = spec.get("style", "coach")
    whole = V.footprint(direction, length, width_m * V.RAIL_WIDTH_SCALE, V.FRONT_UNITS, centered=True)
    bogie = V.footprint(direction, length - 3, bogie_width_m * V.RAIL_WIDTH_SCALE, V.FRONT_UNITS - 1.5, centered=True)
    cx = (whole[0][0] + whole[2][0]) / 2
    cy = (whole[0][1] + whole[2][1]) / 2
    c = vehicle_art.Canvas((PAD, PAD + V.RAIL_WHEEL_DROP_PX), V.RAIL_HEIGHT_SCALE, CELL)
    # 台車のあたり（暗い帯）。車体より狭く、車体の下に隠れる
    for a, b, k, _ in dv.visible_faces(bogie, cx, cy):
        c.quad(a, b, 0.0, floor_m, dv.shade(CHASSIS, k))
    if style == "electric":
        draw_electric(c, whole, spec["boxes_rows"][int(loaded)])
    elif "boxes_rows" in spec:
        draw_wagon_parts(c, whole, direction, spec["boxes_rows"][int(loaded)])
    else:
        draw_body(c, spec, whole, cx, cy, style, floor_m, height_m)
    if marker:
        vehicle_art.draw_marker(c.d, [c.scr(p, 0.0) for p in whole], c.scr((0.0, 0.0), 0.0))
    return c.finish()


def yaml_lines(spec):
    length = length_of(spec)
    stem = spec["stem"]
    lines = [
        (f"# {spec['title']}。この表は draw_trains.py が、PNG は {spec['dir']}/blender/render_{stem}.py（Blender）が書き出す。直すときはスクリプトを直して流し直す。"
         if spec.get("blender") else
         f"# {spec['title']}（絵は仮）。この表と PNG は draw_trains.py が書き出す。直すときはスクリプトを直して流し直す。"),
        f"# 実物 {spec['real_length_m']:g}m ÷ 1.65 = {spec['real_length_m'] / V.M_PER_UNIT:.2f} → length {length}（docs/vehicles.md）。",
        ("# 20m の車体は 256 のセルに収まらないので 512 のセルに描く（cell_size と、各絵の位置合わせ）。"
         if spec.get("style", "coach") == "coach" else
         "# 線路の車両は 512 のセルに描く（気動車と同じ。cell_size と、各絵の位置合わせ）。"),
        "obj: vehicle",
        f"name: {spec['name']}",
        "copyright: pak256.LongScale チーム",
        "waytype: track",
        "cell_size: 512",
        f"freight: {spec['freight']}",
        f"payload: {spec['payload']}",
    ]
    lines += vehicle_art.drive_lines(spec)
    lines += [
        f"power: {spec['power']}",
        f"speed: {spec['speed']}",
        f"gear: {spec['gear']}",
        f"intro_year: {spec['intro_year']}",
        *([f"retire_year: {spec['retire_year']}"] if "retire_year" in spec else []),
        f"cost: {spec['cost']}",
        f"runningcost: {spec['runningcost']}",
        f"weight: {spec['weight']}",
        f"length: {length}",
    ]
    if "constraint_prev" in spec:  # 先頭にならない車両（連結の指定した物の後ろだけにつながる）
        lines += ["constraint:", "  prev:"]
        lines += [f"    {i}: {name}" for i, name in enumerate(spec["constraint_prev"])]
    lines += [
        "emptyimage:       # 向きごとの絵（画像名,x の位置合わせ,y の位置合わせ）",
    ]
    for i, direction in enumerate(V.DIRECTIONS):
        lines.append(f"  {direction}: \"{stem}.0.{i},{-PAD},{-PAD}\"")
    lines += vehicle_art.freight_lines(lambda row, i: f'"{stem}.{row}.{i},{-PAD},{-PAD}"', spec.get("freight_types"),
                                       spec.get("freight_image"), "積み荷を積んだ絵（シートの 2 行目）")
    return "\n".join(lines) + "\n"


def draw_sheet(spec, marker=False):
    rows = rows_of(spec)
    sheet = Image.new("RGBA", (CELL * len(V.DIRECTIONS), CELL * rows), (0, 0, 0, 0))
    for row in range(rows):
        for i, direction in enumerate(V.DIRECTIONS):
            sheet.paste(draw_cell(spec, direction, marker, loaded=row), (i * CELL, row * CELL))
    return sheet


def write_vehicle(spec, out, marker=False, trial=False):
    """表と PNG を書く。Blender で描く物（blender: True）は、表だけ書く（PNG は Blender の絵のまま）。
    ただし試し描き（trial。--out で別の場所に書く）では、箱の絵に印を入れた PNG も書く。"""
    os.makedirs(out, exist_ok=True)
    pillow = trial or not spec.get("blender")
    if pillow:
        draw_sheet(spec, marker).save(os.path.join(out, spec["stem"] + ".png"))
    with open(os.path.join(out, spec["stem"] + ".yaml"), "w", encoding="utf-8", newline="\n") as f:
        f.write(yaml_lines(spec))
    print("wrote", os.path.join(out, spec["stem"] + (".png" if pillow else ".yaml（PNG は Blender）")))


def main():
    ap = argparse.ArgumentParser()
    vehicle_art.add_trial_args(ap)
    args = ap.parse_args()
    for spec in vehicle_art.select(VEHICLES, args.only):
        write_vehicle(spec, args.out or os.path.join(HERE, spec["dir"]), args.marker, trial=args.out is not None)


if __name__ == "__main__":
    main()
