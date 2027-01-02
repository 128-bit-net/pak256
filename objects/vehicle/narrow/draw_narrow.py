"""狭軌の車両（小型蒸気機関車・客車・小型ディーゼル機関車・気動車・混載貨車・石炭の貨車・木材の貨車）の表を書き出す（docs/vehicles.md の「狭軌の車両」・#637）。MIT License。
絵（PNG）はすべて Blender で描く（各車両の <名前>/blender/。docs/blender-art.md）。このスクリプトは表（.yaml）を書き、車体の箱は外接の検査と試し描きに使う。

- 描き方は標準軌の線路の車両（objects/vehicle/rail/draw_trains.py）と同じ。その道具を読んで使う（道具を写して増やさない）。
- 大きさは、標準軌の自前の車両の実物の長さ・幅・高さを、実物の狭軌（600mm 軌間）の車両の比で縮めた値（長さは約 0.5 倍）。
  幅と高さは実物の値に tools/vehicles.py の `RAIL_WIDTH_SCALE`・`RAIL_HEIGHT_SCALE` を掛けて描く（標準軌と同じ倍率）。
  描く幅は道床・まくらぎの幅（標準軌と同じ ±1.4 = 2.8m）に収める。
- 線路の中心に描く（`footprint(centered=True)`）。標準軌の車両が狭軌の線に入れないのは、dat の waytype が narrowgauge_track だから。
- 8 方向を 512px のセルに横に並べたシート（4096x512）を車両ごとに `<名前>/<名前>.png` に、表を `<名前>.yaml` に書く。

使い方（Pillow が要る。書き出した表は git に入れる）:
    python -X utf8 objects/vehicle/narrow/draw_narrow.py
試験の印（車体の地面の枠と基準点）を重ねた絵を別の場所に書くとき（git に入れない）:
    python -X utf8 objects/vehicle/narrow/draw_narrow.py --marker --out build/narrow_marker
"""
import argparse
import importlib.util
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "..", "tools"))
import vehicle_art  # noqa: E402
import vehicles as V  # noqa: E402

_DT = os.path.join(HERE, "..", "rail", "draw_trains.py")
_spec = importlib.util.spec_from_file_location("draw_trains", _DT)
dt = importlib.util.module_from_spec(_spec)
sys.modules["draw_trains"] = dt
_spec.loader.exec_module(dt)
dv = dt.dv
PAD = dt.PAD

WAYTYPE = "narrowgauge_track"
COUPLER_WIDTH_M, COUPLER_Z = dt.COUPLER_WIDTH_M, dt.COUPLER_Z  # 連結器の頭の既定（draw_trains.py。辞書の coupler_width_m・coupler_z が優先）
MAX_WIDTH_M = 2.8 / V.RAIL_WIDTH_SCALE  # 描く幅の上限 2.8m（まくらぎ ±1.4）に収まる実物の幅

# 混載貨車: 低い側板と四隅の柱の平らな貨車に、色の違う箱を 3 つ並べる（標準軌の混載用の貨車と同じ並びを、低く）
MIX_Z = 0.6  # 床の下面（m）
MIX_TOP = 1.9  # 柱の上（m）
_MZ = MIX_Z + dt._SLAB
MIX_FRAME = (dt._floor(MIX_Z, dt.MIX_DECK),) + dt._posts(_MZ, MIX_TOP, dt.MIX_DECK) + dt._sides(_MZ, dt.MIX_DECK)
MIX_ROWS = (
    MIX_FRAME,
    MIX_FRAME + ((0.06, 0.34, 0.14, 0.86, _MZ, _MZ + 0.9, dt.dv.MIX_LOAD[0][5], "load"),
                 (0.37, 0.64, 0.17, 0.83, _MZ, _MZ + 0.6, dt.dv.MIX_LOAD[1][5], "load"),
                 (0.67, 0.94, 0.14, 0.86, _MZ, _MZ + 1.0, dt.dv.MIX_LOAD[2][5], "load")),
)
MIX_ROWS = (*MIX_ROWS, MIX_ROWS[1])  # 空・家具・加工食品の箱（#1607）

# 石炭の貨車（#826）: 上の開いた鋼の箱。床の下面は端ばりの下の端（車体の下端は 0.66m。Blender のモデルの BODY_Z）
COAL_Z, COAL_TOP = 0.5, 1.8
COAL_EMPTY = (
    dt._floor(COAL_Z, dt.dv.INSIDE),
    (0.0, 0.06, 0.0, 1.0, COAL_Z, COAL_TOP, dt.COAL_BODY, "wall"), (0.94, 1.0, 0.0, 1.0, COAL_Z, COAL_TOP, dt.COAL_BODY, "wall"),
    (0.06, 0.94, 0.0, 0.06, COAL_Z, COAL_TOP, dt.COAL_BODY, "wall"), (0.06, 0.94, 0.94, 1.0, COAL_Z, COAL_TOP, dt.COAL_BODY, "wall"),
)
COAL_ROWS = (COAL_EMPTY, *(COAL_EMPTY + ((0.08, 0.92, 0.1, 0.9, COAL_Z + dt._SLAB, COAL_TOP + 0.15, color, "load"),) for color in (dt.dv.COAL[5], dt.dv.ORE[5], dt.dv.GRAIN[5])))

# 木材の貨車（#826）: 混載貨車と同じ枠（床の高さ・柱の高さも同じ）。丸太は 3・2・1 本の俵積み、板は束を高く積む
LOG_FRAME = (dt._floor(MIX_Z, dt.LOG_DECK),) + dt._posts(_MZ, MIX_TOP, dt.LOG_DECK) + dt._sides(_MZ, dt.LOG_DECK)
LOG_ROWS = (
    LOG_FRAME,
    LOG_FRAME + ((0.06, 0.94, 0.15, 0.85, _MZ, _MZ + 0.42, dt.dv.LOG_LOGS[0][5], "load"),
                 (0.06, 0.94, 0.27, 0.73, _MZ + 0.42, _MZ + 0.78, dt.dv.LOG_LOGS[0][5], "load"),
                 (0.06, 0.94, 0.38, 0.62, _MZ + 0.78, _MZ + 1.15, dt.dv.LOG_LOGS[1][5], "load")),
    LOG_FRAME + ((0.06, 0.94, 0.16, 0.84, _MZ, _MZ + 1.0, dt.dv.LOG_PLANKS[0][5], "load"),),
)

# 1900 年の蒸気機関車と客車（#1742）。値は標準軌の 1900 年の車両より小さくした物（docs/vehicles.md の「狭軌の車両」）。
# 箱は外接の検査と試し描きに使う（絵は Blender）
STEAM_N_Z, STEAM_N_TOP = 0.5, 3.0
STEAM_N_ROWS = ((
    (0.0, 1.0, 0.0, 1.0, STEAM_N_Z, 0.9, dt.STEAM_BLACK, "floor"),
    (0.04, 0.17, 0.24, 0.76, 0.9, 1.93, dt.STEAM_BOILER, "wall"),       # 煙室
    (0.02, 0.19, 0.3, 0.7, 2.1, STEAM_N_TOP, dt.STEAM_BLACK, "wall"),   # 火の粉止めの煙突
    (0.18, 0.59, 0.13, 0.87, 1.14, 2.06, dt.STEAM_CAB, "wall"),         # 馬乗りの水槽
    (0.59, 0.82, 0.04, 0.96, 0.9, 2.36, dt.STEAM_CAB, "wall"),          # 運転室
    (0.82, 0.97, 0.07, 0.93, 0.9, 2.0, dt.STEAM_CAB, "wall"),           # 薪の棚と薪
    (0.56, 0.86, 0.0, 1.0, 2.36, 2.62, (60, 60, 68), "floor"),          # 運転室の屋根
) + dt._wheels(((0.26, 0.38), (0.52, 0.64)), 0.0, 0.76),)

# ディーゼル機関車 2 形（#1804）: 凸形なので屋根が全長に続かない。箱は外接の検査と試し描きに使う（絵は Blender）
DIESEL_N2_TOP = 2.8
DIESEL_N2_ROWS = ((
    (0.0, 1.0, 0.0, 1.0, 0.6, 0.9, (44, 44, 52), "floor"),                 # 台枠と歩み板
    (0.0, 0.4, 0.07, 0.93, 0.9, 1.94, (140, 96, 52), "wall"),              # 前のボンネット
    (0.6, 1.0, 0.07, 0.93, 0.9, 1.94, (140, 96, 52), "wall"),              # 後ろのボンネット
    (0.34, 0.66, 0.03, 0.97, 0.9, 2.63, (140, 96, 52), "wall"),            # 運転室
    (0.33, 0.67, 0.0, 1.0, 2.63, DIESEL_N2_TOP, (60, 60, 68), "floor"),    # 運転室の屋根
),)

# 気動車 2 形（#1804）: 前後の顔が傾いて屋根が車体より短く、その上に放熱器の箱が載る。箱は外接の検査と試し描きに使う（絵は Blender）
RAILCAR_N2_TOP = 3.1
RAILCAR_N2_ROWS = ((
    (0.0, 1.0, 0.0, 1.0, 0.6, 1.35, (214, 196, 150), "floor"),             # 腰（顔の傾きの始まりまで）
    (0.07, 0.93, 0.0, 1.0, 1.35, 2.56, (214, 196, 150), "wall"),           # 窓の段（軒の長さ）
    (0.095, 0.905, 0.11, 0.89, 2.56, 2.76, (60, 60, 68), "floor"),         # 屋根
    (0.52, 0.78, 0.19, 0.81, 2.76, RAILCAR_N2_TOP, (60, 60, 68), "floor"), # 放熱器の箱
),)

# 車両の表。項目の意味は draw_trains.py の表の上の注釈と同じ。値の手本は pak128 に無いので、標準軌の自前の車両（docs/vehicles.md の表）を
# 長さ比（約 0.5。1900 年の 2 両は 0.67・0.33）・出力と重さの比で縮めた。速さは狭軌の道の上限（60km/h）。
VEHICLES = [
    {
        "name": "pak256_narrow_diesel_loco", "role": "loco", "dir": "diesel_loco", "stem": "diesel_loco", "title": "狭軌の小型ディーゼル機関車", "style": "loco",
        "real_length_m": 6.6, "width_m": 1.8, "height_m": 2.8, "floor_m": 0.6, "bogie_width_m": 1.2,
        "blender": True,  # 絵は Blender（diesel_loco/blender/render_diesel_loco.py。#760）。このスクリプトは表だけ書く
        "player_body": True,  # 車体の側面と前面が会社の色1（#818。docs/player-color.md）。検査は会社の色1 の画素を許し、8 方向すべてに求める
        "night_lights": True,  # 夜の前照灯・尾灯（tools/lights.py。#963）
        "gap_trim_m": V.GAP_TRIM_M,  # 車体を前後で短く描く（連結のすき間。#818）。外接枠の検査は短くした車体で見る
        "body_inset_m": 0.15,  # 車体の端の面（運転室の前面・屋根）の、車両の端からの引っ込み（Blender のモデルの XE。連結器と緩衝梁は端近くまで）
        "coupler_width_m": 0.44, "coupler_z": (0.5, 0.66),  # 連結器の頭（狭軌 diesel_loco.py の cph）
        "freight": "None", "engine_type": "diesel", "sound": "pak256_railcar.wav", "smoke": "pak256_smoke_diesel",
        "payload": 0, "power": 300, "speed": 60, "gear": 100, "weight": 22,
        "cost": 9200000, "runningcost": 70, "intro_year": 1930, "retire_year": 1975,  # 引退年 = 後継（diesel_loco_1970）の登場年 1970 + 5（#1804）
        "body": (140, 96, 52), "band": (44, 44, 52), "cab": True,
    },
    {
        # 世代 2（#1804）。中央に運転室のある凸形。値は標準軌の 1 形 → 2 形の変え方（docs/vehicles.md の「狭軌の車両」）
        "name": "pak256_narrow_diesel_loco_1970", "role": "loco", "dir": "diesel_loco_1970", "stem": "diesel_loco_1970", "title": "狭軌のディーゼル機関車 2 形", "style": "electric",
        "real_length_m": 6.6, "width_m": 1.8, "height_m": DIESEL_N2_TOP, "floor_m": 0.6, "bogie_width_m": 1.2,
        "boxes_rows": DIESEL_N2_ROWS,  # style の electric は「箱の部品の外接で検査する」の意味（凸形。電気機関車ではない）
        "blender": True,  # 絵は Blender（diesel_loco_1970/blender/render_diesel_loco_1970.py）。このスクリプトは表だけ書く
        "player_body": True, "night_lights": True, "gap_trim_m": V.GAP_TRIM_M, "body_inset_m": 0.15,
        "coupler_width_m": 0.44, "coupler_z": (0.5, 0.66),
        "freight": "None", "engine_type": "diesel", "sound": "pak256_railcar.wav", "smoke": "pak256_smoke_diesel",
        "payload": 0, "power": 420, "speed": 60, "gear": 100, "weight": 24,
        "cost": 8400000, "runningcost": 51, "intro_year": 1970,
        "body": (140, 96, 52), "band": (44, 44, 52), "cab": True,
    },
    {
        "name": "pak256_narrow_railcar", "role": "railcar", "dir": "railcar", "stem": "railcar", "title": "狭軌の気動車",
        "real_length_m": 10.0, "width_m": 2.0, "height_m": 2.9, "floor_m": 0.6, "bogie_width_m": 1.4,
        "freight": "Passagiere", "engine_type": "diesel", "sound": "pak256_railcar.wav", "smoke": "pak256_smoke_diesel",
        "payload": 26, "power": 90, "speed": 60, "gear": 110, "weight": 12,
        "cost": 1800000, "runningcost": 70, "intro_year": 1930, "retire_year": 1985,  # 引退年 = 後継（railcar_1980）の登場年 1980 + 5（#1804）
        "body": (214, 196, 150), "band": (150, 72, 52), "cab": True,
        "blender": True,  # 絵は Blender（railcar/blender/render_railcar.py。#761）。このスクリプトは表だけ書く
        "player_body": True,  # 車体の側面と前面が会社の色1（#815。docs/player-color.md）。検査は会社の色1 の画素を許し、8 方向すべてに求める
        "night_lights": True,  # 夜の窓・前照灯・尾灯（tools/lights.py。#963）
        "gap_trim_m": V.GAP_TRIM_M,  # 車体を前後で短く描く（連結のすき間。#815）。外接枠の検査は短くした車体で見る
        "body_inset_m": 0.03,  # 車体の端（屋根・前面の窓・緩衝梁の出）の、車両の端からの引っ込み（parts_gen1.py の XE − Car.end_out）
        "coupler_width_m": 0.5, "coupler_z": (0.547, 0.668),  # 連結器の頭（parts_gen1.py の cph。幅 0.5m、高さ z(0.82)〜z(0.98)）
    },
    {
        # 世代 2（#1804）。傾いた顔・大きな側窓・屋根の放熱器の箱の 2 軸ボギー車（docs/vehicles.md の「狭軌の車両」）
        "name": "pak256_narrow_railcar_1980", "role": "railcar", "dir": "railcar_1980", "stem": "railcar_1980", "title": "狭軌の気動車 2 形", "style": "electric",
        "real_length_m": 11.55, "width_m": 2.0, "height_m": RAILCAR_N2_TOP, "floor_m": 0.6, "bogie_width_m": 1.5,
        "freight": "Passagiere", "engine_type": "diesel", "sound": "pak256_railcar.wav", "smoke": "pak256_smoke_diesel",
        "payload": 34, "power": 150, "speed": 60, "gear": 110, "weight": 16,
        "cost": 4600000, "runningcost": 64, "intro_year": 1980,
        "body": (214, 196, 150), "band": (150, 72, 52), "cab": True,
        "boxes_rows": RAILCAR_N2_ROWS,  # style の electric は「箱の部品の外接で検査する」の意味（傾いた顔。電車ではない）
        "blender": True,  # 絵は Blender（railcar_1980/blender/render_railcar_1980.py）。このスクリプトは表だけ書く
        "player_body": True, "night_lights": True, "gap_trim_m": V.GAP_TRIM_M, "body_inset_m": 0.03,
        "coupler_width_m": 0.34, "coupler_z": (0.52, 0.68),
    },
    # 1900 年の蒸気機関車と客車（#1742）
    {
        "name": "pak256_narrow_steam_loco", "role": "loco", "dir": "steam_loco", "stem": "steam_loco", "title": "狭軌の小型蒸気機関車", "style": "steam",
        "real_length_m": 6.6, "width_m": 1.8, "height_m": STEAM_N_TOP, "floor_m": STEAM_N_Z, "bogie_width_m": 1.2,
        "boxes_rows": STEAM_N_ROWS,
        "blender": True, "player_body": True, "night_lights": True, "gap_trim_m": V.GAP_TRIM_M, "body_inset_m": 0.05,
        "coupler_width_m": 0.44, "coupler_z": (0.50, 0.66),
        "freight": "None", "engine_type": "steam", "sound": "pak256_railcar.wav", "smoke": "pak256_smoke_steam",
        "payload": 0, "power": 120, "speed": 40, "gear": 85, "weight": 12,
        "cost": 1800000, "runningcost": 55, "intro_year": 1900, "retire_year": 1950,
    },
    {
        "name": "pak256_narrow_passenger_coach", "role": "coach", "dir": "passenger_coach", "stem": "passenger_coach", "title": "狭軌の客車", "style": "coach",
        "real_length_m": 6.6, "width_m": 1.8, "height_m": 2.9, "floor_m": 0.6, "bogie_width_m": 1.2,
        "freight": "Passagiere",
        "payload": 16, "power": 0, "speed": 60, "gear": 100, "weight": 4,
        "cost": 800000, "runningcost": 16, "player_min_px": {"se": 20, "nw": 20},  # 端から見ると色は腰板の端だけ（約 28）
     "intro_year": 1900,
        "body": (122, 74, 50), "band": (214, 190, 140), "cab": False,
        "blender": True, "player_body": True, "night_lights": True, "gap_trim_m": V.GAP_TRIM_M, "body_inset_m": 0.03,
        "coupler_width_m": 0.5, "coupler_z": (0.50, 0.66),
    },
    {
        "name": "pak256_narrow_mixed_wagon", "role": "wagon", "dir": "mixed_wagon", "stem": "mixed_wagon", "title": "狭軌の混載貨車", "style": "wagon",
        "real_length_m": 6.6, "width_m": 1.8, "height_m": MIX_TOP, "floor_m": MIX_Z, "bogie_width_m": 1.2,
        "freight": "Moebel", "freight_image": True, "boxes_rows": MIX_ROWS, "freight_types": vehicle_art.PIECE_TYPES,
        "payload": 10, "power": 0, "speed": 60, "gear": 100, "weight": 6,
        "cost": 400000, "runningcost": 8, "intro_year": 1900,
        "blender": True,  # 絵は Blender（mixed_wagon/blender/render_mixed_wagon.py。#762）。このスクリプトは表と外接の検査の箱（boxes_rows）だけ
        "player_body": True,  # 側面が会社の色1（#819。docs/player-color.md）。検査は会社の色1 の画素を許し、8 方向すべてに求める
        "gap_trim_m": V.GAP_TRIM_M,  # 車体を前後で短く描く（連結のすき間。#819）。外接枠の検査は短くした車体で見る
        "body_inset_m": 0.02,  # 車体の端（柱・壁）の、車両の端からの引っ込み
        "coupler_width_m": 0.52, "coupler_z": (0.50, 0.66),  # 連結器の頭（幅 ±0.26m、高さ wagon_parts.running_gear の ends（床の下面 0.6m − 0.12m + 0.02〜0.18m））
    },
    # 石炭の貨車と木材の貨車（#826）。値は、標準軌の同じ貨車の値 × 混載貨車の狭軌 ÷ 標準軌の比（根拠と収支は docs/vehicles.md の「狭軌の車両」）
    {
        "name": "pak256_narrow_coal_wagon", "role": "wagon", "dir": "coal_wagon", "stem": "coal_wagon", "title": "狭軌の石炭の貨車", "style": "wagon",
        "real_length_m": 6.6, "width_m": 1.8, "height_m": COAL_TOP, "floor_m": COAL_Z, "bogie_width_m": 1.2,
        "freight": "Kohle", "freight_image": True, "boxes_rows": COAL_ROWS, "freight_types": vehicle_art.BULK_TYPES,
        "payload": 10, "power": 0, "speed": 60, "gear": 100, "weight": 5,
        "cost": 140000, "runningcost": 5, "intro_year": 1900,
        "blender": True,  # 絵は Blender（coal_wagon/blender/render_coal_wagon.py）。このスクリプトは表と外接の検査の箱（boxes_rows）だけ
        "player_body": True,  # 側面が会社の色1（docs/player-color.md の貨車の決まり）。検査は会社の色1 の画素を許し、8 方向すべてに求める
        "gap_trim_m": V.GAP_TRIM_M,  # 車体を前後で短く描く（連結のすき間）。外接枠の検査は短くした車体で見る
        "body_inset_m": 0.02,  # 車体の端（壁）の、車両の端からの引っ込み
        "coupler_width_m": 0.52, "coupler_z": (0.52, 0.68),  # 連結器の頭（幅 ±0.26m、高さ wagon_parts.build_coal の ends（床の下面 0.5m + 0.02〜0.18m））
    },
    {
        "name": "pak256_narrow_log_wagon", "role": "wagon", "dir": "log_wagon", "stem": "log_wagon", "title": "狭軌の木材の貨車", "style": "wagon",
        "real_length_m": 6.6, "width_m": 1.8, "height_m": MIX_TOP, "floor_m": MIX_Z, "bogie_width_m": 1.2,
        "freight": "Holz", "freight_image": True, "boxes_rows": LOG_ROWS, "freight_types": ("Holz", "Bretter"),
        "payload": 6, "power": 0, "speed": 60, "gear": 100, "weight": 2,
        "cost": 103000, "runningcost": 4, "intro_year": 1900,
        "blender": True,  # 絵は Blender（log_wagon/blender/render_log_wagon.py）。このスクリプトは表と外接の検査の箱（boxes_rows）だけ
        "player_body": True,  # 側面が会社の色1（docs/player-color.md の貨車の決まり）。検査は会社の色1 の画素を許し、8 方向すべてに求める
        "gap_trim_m": V.GAP_TRIM_M,  # 車体を前後で短く描く（連結のすき間）。外接枠の検査は短くした車体で見る
        "body_inset_m": 0.02,  # 車体の端（柱・壁）の、車両の端からの引っ込み
        "coupler_width_m": 0.52, "coupler_z": (0.50, 0.66),  # 連結器の頭（混載貨車と同じ）
    },
]
dt.couple(VEHICLES)

length_of = dt.length_of
dims = dt.dims
rows_of = dt.rows_of
box_corners = dt.box_corners
draw_cell = dt.draw_cell
draw_sheet = dt.draw_sheet


def yaml_lines(spec):
    """標準軌の表（draw_trains.yaml_lines）の waytype と、車両の種類についての注釈だけを狭軌に替える。"""
    text = dt.yaml_lines(spec)
    lines = text.split("\n")
    if spec.get("blender"):
        lines[0] = f"# {spec['title']}。この表は draw_narrow.py が、PNG は {spec['dir']}/blender/render_{spec['stem']}.py（Blender）が書き出す。直すときはスクリプトを直して流し直す。"
    else:
        lines[0] = f"# {spec['title']}（絵は仮）。この表と PNG は draw_narrow.py が書き出す。直すときはスクリプトを直して流し直す。"
    lines[2] = "# 狭軌の車両は 512 のセルに描く（標準軌の線路の車両と同じ。cell_size と、各絵の位置合わせ）。"
    assert "waytype: track" in lines
    lines[lines.index("waytype: track")] = f"waytype: {WAYTYPE}"
    return "\n".join(lines)


def write_vehicle(spec, out, marker=False, trial=False):
    """表と PNG を書く。Blender で描く物（blender: True）は、表だけ書く（PNG は Blender の絵のまま。試し描きでは箱の絵も書く）。"""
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
