"""広軌の車両（ディーゼル機関車・気動車・貨車と、2 形・客車）の表を書き出す（docs/vehicles.md の「広軌の車両」・#658）。MIT License。
絵（PNG）はすべて Blender で描く（各車両の <名前>/blender/。docs/blender-art.md）。このスクリプトは表（.yaml）を書き、車体の箱は外接の検査と試し描きに使う。

- 描き方は標準軌の線路の車両（objects/vehicle/rail/draw_trains.py）と同じ。その道具を読んで使う（道具を写して増やさない）。
- 大きさは、標準軌の自前の車両の実物の長さを 1.25 倍にし（実物の広軌の車両は標準軌より大きい）、高さを上げる。
  幅と高さは実物の値に tools/vehicles.py の `RAIL_WIDTH_SCALE`・`RAIL_HEIGHT_SCALE` を掛けて描く（標準軌と同じ倍率）。
  **描く幅は、ホームに触れない半幅 1.95m（3.90m）以内**（ホームの端は線路の中心から 2.1m。段 3 の記録）。実物の広軌の幅（3.1m 前後）に
  倍率を掛けると超えるので、幅は上限（実物 2.78m・描く 3.89m）に張り付ける。標準軌の気動車（2.8m・描く 3.92m）が既に上限なので、気動車は幅では標準軌を超えない。
- 線路の中心に描く（`footprint(centered=True)`）。標準軌・狭軌の車両が広軌の線に入れないのは、dat の waytype が maglev_track だから。
- 8 方向を 512px のセルに横に並べたシート（4096x512）を車両ごとに `<名前>/<名前>.png` に、表を `<名前>.yaml` に書く。

使い方（Pillow が要る。書き出した表は git に入れる）:
    python -X utf8 objects/vehicle/wide/draw_wide.py
試験の印（車体の地面の枠と基準点）を重ねた絵を別の場所に書くとき（git に入れない）:
    python -X utf8 objects/vehicle/wide/draw_wide.py --marker --out build/wide_marker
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

WAYTYPE = "maglev_track"
COUPLER_WIDTH_M, COUPLER_Z = dt.COUPLER_WIDTH_M, dt.COUPLER_Z  # 連結器の頭の既定（draw_trains.py。辞書の coupler_width_m・coupler_z が優先）
MAX_HALF_WIDTH_M = 1.95  # 描く半幅の上限（ホームの端 2.1m の内側。docs/records/2026-12-18_widegauge-stage3.md）
MAX_WIDTH_M = 2 * MAX_HALF_WIDTH_M / V.RAIL_WIDTH_SCALE  # 描く幅が 3.90m に収まる実物の幅（約 2.786m）
WIDTH_M = 2.78  # 実物の幅（描く幅 3.892m）。3 台とも上限に近い値にそろえる

# 混載貨車: 標準軌の混載用の貨車と同じ並びを、枠を高く・箱を大きく
MIX_Z = 1.0  # 床の下面（m）
MIX_TOP = 2.9  # 柱の上（m）
_MZ = MIX_Z + dt._SLAB
MIX_FRAME = (dt._floor(MIX_Z, dt.MIX_DECK),) + dt._posts(_MZ, MIX_TOP, dt.MIX_DECK) + dt._sides(_MZ, dt.MIX_DECK)
MIX_ROWS = (
    MIX_FRAME,
    MIX_FRAME + ((0.06, 0.34, 0.14, 0.86, _MZ, _MZ + 1.2, dt.dv.MIX_LOAD[0][5], "load"),
                 (0.37, 0.64, 0.17, 0.83, _MZ, _MZ + 0.85, dt.dv.MIX_LOAD[1][5], "load"),
                 (0.67, 0.94, 0.14, 0.86, _MZ, _MZ + 1.35, dt.dv.MIX_LOAD[2][5], "load")),
)
MIX_ROWS = (*MIX_ROWS, MIX_ROWS[1])  # 空・家具・加工食品の箱（#1607）

# 1900 年の組（#1771）の外接の検査の箱。長さ・高さは辞書の値。絵は Blender
STEAM_1900_BODY = (
    (0.0, 1.0, 0.0, 1.0, 0.9, 1.5, dt.STEAM_BLACK, "floor"),                          # 前後の梁と歩み板
    (0.045, 0.65, 0.17, 0.83, 1.5, 3.5, dt.STEAM_BOILER, "wall"),                     # ボイラーと煙室と火室
    (0.07, 0.155, 0.36, 0.64, 3.3, 4.5, dt.STEAM_BLACK, "wall"),                       # 煙突
    (0.316, 0.65, 0.02, 0.98, 2.0, 3.0, dt.STEAM_CAB, "wall"),                         # 水槽
    (0.65, 0.824, 0.02, 0.98, 1.5, 3.7, dt.STEAM_CAB, "wall"),                         # 運転室
    (0.62, 0.852, 0.0, 1.0, 3.7, 4.0, (60, 60, 68), "floor"),                          # 運転室の屋根
    (0.824, 0.984, 0.03, 0.97, 1.5, 2.8, dt.STEAM_CAB, "wall"),                         # 石炭庫
) + dt._wheels(((0.08, 0.12), (0.22, 0.26), (0.35, 0.43), (0.52, 0.60), (0.81, 0.87)), 0.0, 1.9)  # 先輪 2・動輪 2・従輪

# 広軌の貨車 4 両（#1771）の外接の検査の箱。絵は Blender（<名前>/blender/）。荷の行の並びは標準軌の同じ貨車（draw_trains.py）と同じ
COAL_Z, COAL_TOP = 1.0, 3.2
_CF = (dt._floor(COAL_Z, dt.dv.INSIDE),
       (0.0, 0.05, 0.0, 1.0, COAL_Z, COAL_TOP, dt.COAL_BODY, "wall"), (0.95, 1.0, 0.0, 1.0, COAL_Z, COAL_TOP, dt.COAL_BODY, "wall"),
       (0.05, 0.95, 0.0, 0.06, COAL_Z, COAL_TOP, dt.COAL_BODY, "wall"), (0.05, 0.95, 0.94, 1.0, COAL_Z, COAL_TOP, dt.COAL_BODY, "wall"))
COAL_ROWS = (_CF, *(_CF + ((0.07, 0.93, 0.1, 0.9, COAL_Z + dt._SLAB, COAL_TOP + 0.2, c, "load"),) for c in (dt.dv.COAL[5], dt.dv.ORE[5], dt.dv.GRAIN[5])))

LOG_Z, LOG_TOP = 1.0, 3.1
_LZ = LOG_Z + dt._SLAB
_LF = (dt._floor(LOG_Z, dt.LOG_DECK),) + dt._posts(_LZ, LOG_TOP, dt.LOG_DECK) + dt._sides(_LZ, dt.LOG_DECK)
LOG_ROWS = (
    _LF,
    _LF + ((0.033, 0.967, 0.07, 0.93, 1.62, 2.7, dt.dv.LOG_LOGS[0][5], "load"), (0.033, 0.967, 0.28, 0.72, 2.7, 3.25, dt.dv.LOG_LOGS[1][5], "load")),
    _LF + ((0.033, 0.967, 0.09, 0.91, 1.62, 3.17, dt.dv.LOG_PLANKS[0][5], "load"),),
)

OIL_Z, OIL_TOP = 1.0, 4.4
OIL_ROWS = ((
    (0.0, 1.0, 0.0, 1.0, OIL_Z, 1.34, (40, 40, 44), "floor"),
    (0.04, 0.455, 0.054, 0.946, 2.0, 3.3, (74, 76, 80), "wall"), (0.545, 0.96, 0.054, 0.946, 2.0, 3.3, (74, 76, 80), "wall"),     # 胴 2 つ
    (0.05, 0.445, 0.22, 0.78, 3.3, 3.8, (74, 76, 80), "wall"), (0.555, 0.95, 0.22, 0.78, 3.3, 3.8, (74, 76, 80), "wall"),         # 胴の上の丸み
    (0.2, 0.295, 0.25, 0.75, 3.8, OIL_TOP, (126, 129, 130), "wall"), (0.705, 0.8, 0.25, 0.75, 3.8, OIL_TOP, (126, 129, 130), "wall"),  # ドーム 2 つ
),)

STEEL_Z, STEEL_TOP = 1.0, 2.0
_SF = ((0.0, 1.0, 0.0, 1.0, STEEL_Z, 1.45, dt.STEEL_DECK, "floor"),
       (0.0, 0.01, 0.0, 1.0, STEEL_Z, STEEL_TOP, dt.STEEL_DECK, "wall"), (0.99, 1.0, 0.0, 1.0, STEEL_Z, STEEL_TOP, dt.STEEL_DECK, "wall"))
STEEL_ROWS = (_SF, _SF + ((0.11, 0.89, 0.13, 0.87, 1.4, 3.15, (150, 154, 160), "load"),))

# 1980 年以降の 4 両（#1771）の外接の検査の箱。長さ・高さは辞書の値。絵は Blender（<名前>/blender/）
# 高さの上限は、架線のトロリ線（レールから描いて 6.0m = 実物 5.0m）
HOP_Z, HOP_TOP = 1.0, 3.8
_HF = (dt._floor(HOP_Z, dt.dv.INSIDE),
       (0.0, 0.05, 0.0, 1.0, HOP_Z, HOP_TOP, dt.COAL_BODY, "wall"), (0.95, 1.0, 0.0, 1.0, HOP_Z, HOP_TOP, dt.COAL_BODY, "wall"),
       (0.05, 0.95, 0.0, 0.06, HOP_Z, HOP_TOP, dt.COAL_BODY, "wall"), (0.05, 0.95, 0.94, 1.0, HOP_Z, HOP_TOP, dt.COAL_BODY, "wall"))
HOPPER_ROWS = (_HF, *(_HF + ((0.07, 0.93, 0.1, 0.9, HOP_Z + dt._SLAB, HOP_TOP + 0.2, c, "load"),) for c in (dt.dv.COAL[5], dt.dv.ORE[5], dt.dv.GRAIN[5])))

# 二段積み: 台車の間を低くした床に、コンテナ 2 段
STK_Z, STK_BOX, STK_TOP, STK_DECK = 0.35, 2.3, 5.0, 1.27
_SFZ = STK_Z + dt._SLAB
_KF = (dt._floor(STK_Z, dt.LOG_DECK), (0.0, 0.08, 0.0, 1.0, STK_Z, 1.5, dt.STEEL_DECK, "wall"), (0.92, 1.0, 0.0, 1.0, STK_Z, 1.5, dt.STEEL_DECK, "wall"))
STACK_ROWS = (
    _KF,
    _KF + ((0.1, 0.9, 0.06, 0.94, _SFZ, _SFZ + STK_BOX, dt.dv.MIX_LOAD[0][5], "load"), (0.1, 0.9, 0.06, 0.94, _SFZ + STK_BOX, STK_TOP, dt.dv.MIX_LOAD[1][5], "load")),
    _KF + ((0.1, 0.9, 0.06, 0.94, _SFZ, _SFZ + STK_BOX, dt.dv.MIX_LOAD[2][5], "load"), (0.1, 0.9, 0.06, 0.94, _SFZ + STK_BOX, STK_TOP, dt.dv.MIX_LOAD[0][5], "load")),
)

# 車両の表。値の手本は pak128 に無いので、標準軌の自前の車両（docs/vehicles.md の表）を長さ比（1.25）で拡大した。
# 速さは標準軌と同じ（広軌の道の上限は 160km/h で、車両はそれより遅い）。
VEHICLES = [
    # 1900 年の組（#1771）。値は標準軌の 1900 年の同じ役（pak256_steam_loco_1900・pak256_passenger_coach）の長さ比 1.25（客車は定員をさらに 1.2 倍・購入費を 1.44 倍。docs/balance.md の 6 章）
    {
        "name": "pak256_wide_steam_loco_1900", "role": "loco", "dir": "steam_loco_1900", "stem": "steam_loco_1900", "title": "広軌のタンク式蒸気機関車", "style": "steam",
        "blender": True,  # 絵は Blender（steam_loco_1900/blender/）。このスクリプトは表だけ書く
        "player_body": True, "night_lights": True, "gap_trim_m": V.GAP_TRIM_M,
        "body_inset_m": 0.05, "coupler_width_m": 0.56, "coupler_z": (1.0, 1.2),
        "real_length_m": 12.4, "width_m": WIDTH_M, "height_m": 4.5, "floor_m": 0.9, "bogie_width_m": 2.3, "boxes_rows": (STEAM_1900_BODY,),
        "freight": "None", "engine_type": "steam", "sound": "pak256_railcar.wav", "smoke": "pak256_smoke_steam",
        "payload": 0, "power": 488, "speed": 55, "gear": 85, "weight": 60,
        "cost": 6434000, "runningcost": 138, "intro_year": 1900, "retire_year": 1938,
    },
    {
        "name": "pak256_wide_wooden_coach", "role": "coach", "dir": "wooden_coach", "stem": "wooden_coach", "title": "広軌の木造の客車", "style": "coach",
        "real_length_m": 24.75, "width_m": WIDTH_M, "height_m": 4.4, "floor_m": 1.1, "bogie_width_m": 2.4,
        "freight": "Passagiere",
        "payload": 66, "power": 0, "speed": 115, "gear": 100, "weight": 30,
        "cost": 5343840, "runningcost": 44, "intro_year": 1900, "retire_year": 1961,
        "body": (104, 72, 44), "band": (198, 170, 110), "cab": False,
        "blender": True, "player_body": True, "night_lights": True, "gap_trim_m": V.GAP_TRIM_M,
        "body_inset_m": 0.25, "coupler_width_m": 0.56, "coupler_z": (1.027, 1.222),
    },
    {
        "name": "pak256_wide_diesel_loco", "role": "loco", "dir": "diesel_loco", "stem": "diesel_loco", "title": "広軌のディーゼル機関車", "style": "loco",
        "real_length_m": 16.5, "width_m": WIDTH_M, "height_m": 4.2, "floor_m": 1.1, "bogie_width_m": 2.3,
        "blender": True,  # 絵は Blender（diesel_loco/blender/render_diesel_loco.py。#760）。このスクリプトは表だけ書く
        "player_body": True,  # 車体の側面と前面が会社の色1（#818。docs/player-color.md）。検査は会社の色1 の画素を許し、8 方向すべてに求める
        "night_lights": True,  # 夜の前照灯・尾灯（tools/lights.py。#963）
        "gap_trim_m": V.GAP_TRIM_M,  # 車体を前後で短く描く（連結のすき間。#818）。外接枠の検査は短くした車体で見る
        "body_inset_m": 0.2,  # 車体の端の面（運転室の前面・屋根）の、車両の端からの引っ込み（Blender のモデルの XE。連結器と緩衝梁は端近くまで）
        "coupler_width_m": 0.71, "coupler_z": (1.027, 1.219),  # 連結器の頭（広軌 diesel_loco.py の cph）
        "freight": "None", "engine_type": "diesel", "sound": "pak256_railcar.wav", "smoke": "pak256_smoke_diesel",
        "payload": 0, "power": 1250, "speed": 90, "gear": 100, "weight": 110,
        "cost": 32810000, "runningcost": 220, "intro_year": 1930, "retire_year": 1968,  # 引退年 = 後継（diesel_loco_2）の登場年 1960 + 8（#726。標準軌と同じ）
        "body": (92, 64, 112), "band": (44, 44, 52), "cab": True,
    },
    {
        "name": "pak256_wide_railcar", "role": "railcar", "dir": "railcar", "stem": "railcar", "title": "広軌の気動車",
        "real_length_m": 24.75, "width_m": WIDTH_M, "height_m": 4.4, "floor_m": 1.1, "bogie_width_m": 2.4,
        "freight": "Passagiere", "engine_type": "diesel", "sound": "pak256_railcar.wav", "smoke": "pak256_smoke_diesel",
        "payload": 78, "power": 226, "speed": 60, "gear": 110, "weight": 29,
        "cost": 8042400, "runningcost": 125, "intro_year": 1930, "retire_year": 1961,  # 引退年 = 後継（railcar_2）の登場年 1953 + 8（#726。標準軌と同じ）
        "body": (214, 196, 150), "band": (150, 52, 72), "cab": True,
        "blender": True,  # 絵は Blender（railcar/blender/render_railcar.py。#761）。このスクリプトは表だけ書く
        "player_body": True,  # 車体の側面と前面が会社の色1（#815。docs/player-color.md）。検査は会社の色1 の画素を許し、8 方向すべてに求める
        "night_lights": True,  # 夜の窓・前照灯・尾灯（tools/lights.py。#963）
        "gap_trim_m": V.GAP_TRIM_M,  # 車体を前後で短く描く（連結のすき間。#815）。外接枠の検査は短くした車体で見る
        "body_inset_m": 0.05,  # 車体の端（屋根・前面の窓・緩衝梁の出）の、車両の端からの引っ込み（parts_gen1.py の XE − Car.end_out）
        "coupler_width_m": 0.5, "coupler_z": (1.002, 1.198),  # 連結器の頭（parts_gen1.py の cph。幅 0.5m、高さ z(0.82)〜z(0.98)）
    },
    {
        "name": "pak256_wide_mixed_wagon", "role": "wagon", "dir": "mixed_wagon", "stem": "mixed_wagon", "title": "広軌の混載貨車", "style": "wagon",
        "real_length_m": 16.5, "width_m": WIDTH_M, "height_m": MIX_TOP, "floor_m": MIX_Z, "bogie_width_m": 2.3,
        "freight": "Moebel", "freight_image": True, "boxes_rows": MIX_ROWS, "freight_types": vehicle_art.PIECE_TYPES,
        "payload": 30, "power": 0, "speed": 90, "gear": 100, "weight": 20,
        "cost": 1798560, "runningcost": 19, "intro_year": 1900, "retire_year": 1993,  # 1900 年の組（#1771）。引退年 = 後継（二段積み）の登場年 1985 + 8
        "blender": True,  # 絵は Blender（mixed_wagon/blender/render_mixed_wagon.py。#762）。このスクリプトは表と外接の検査の箱（boxes_rows）だけ
        "player_body": True,  # 側面が会社の色1（#819。docs/player-color.md）。検査は会社の色1 の画素を許し、8 方向すべてに求める
        "gap_trim_m": V.GAP_TRIM_M,  # 車体を前後で短く描く（連結のすき間。#819）。外接枠の検査は短くした車体で見る
        "body_inset_m": 0.02,  # 車体の端（柱・壁）の、車両の端からの引っ込み
        "coupler_width_m": 0.52, "coupler_z": (0.90, 1.06),  # 連結器の頭（幅 ±0.26m、高さ wagon_parts.running_gear の ends（床の下面 1.0m − 0.12m + 0.02〜0.18m））
    },
    {
        "name": "pak256_wide_coal_wagon", "role": "wagon", "dir": "coal_wagon", "stem": "coal_wagon", "title": "広軌の石炭の貨車", "style": "wagon",
        "real_length_m": 9.9, "width_m": WIDTH_M, "height_m": COAL_TOP, "floor_m": COAL_Z, "bogie_width_m": 2.3,
        "freight": "Kohle", "freight_image": True, "boxes_rows": COAL_ROWS, "freight_types": vehicle_art.BULK_TYPES,
        "payload": 30, "power": 0, "speed": 50, "gear": 100, "weight": 16,
        "cost": 630000, "runningcost": 12, "intro_year": 1900, "retire_year": 1988,  # 引退年 = 後継（大型ホッパ）の登場年 1980 + 8。 値は標準軌の同じ荷の貨車の長さ比 1.25（定員 ×1.2・購入費 ×1.44。docs/balance.md の 6 章）
        "blender": True,  # 絵は Blender（coal_wagon/blender/render_coal_wagon.py）。このスクリプトは表と外接の検査の箱だけ
        "player_body": True,  # 側面が会社の色1（docs/player-color.md）
        "gap_trim_m": V.GAP_TRIM_M,
        "body_inset_m": 0.02,
        "coupler_width_m": 0.52, "coupler_z": (0.90, 1.06),
    },
    {
        "name": "pak256_wide_log_wagon", "role": "wagon", "dir": "log_wagon", "stem": "log_wagon", "title": "広軌の長物用の貨車", "style": "wagon",
        "real_length_m": 16.5, "width_m": WIDTH_M, "height_m": LOG_TOP, "floor_m": LOG_Z, "bogie_width_m": 2.3,
        "freight": "Holz", "freight_image": True, "boxes_rows": LOG_ROWS, "freight_types": ("Holz", "Bretter"),
        "payload": 18, "power": 0, "speed": 50, "gear": 100, "weight": 5,
        "cost": 464400, "runningcost": 9, "intro_year": 1900,  # 値は標準軌の同じ荷の貨車の長さ比 1.25（定員 ×1.2・購入費 ×1.44。docs/balance.md の 6 章）
        "blender": True,  # 絵は Blender（log_wagon/blender/render_log_wagon.py）。このスクリプトは表と外接の検査の箱だけ
        "player_body": True,  # 側面が会社の色1（docs/player-color.md）
        "gap_trim_m": V.GAP_TRIM_M,
        "body_inset_m": 0.02,
        "coupler_width_m": 0.52, "coupler_z": (0.90, 1.06),
    },
    {
        "name": "pak256_wide_oil_wagon", "role": "wagon", "dir": "oil_wagon", "stem": "oil_wagon", "title": "広軌の石油のタンク車", "style": "tank",
        "real_length_m": 16.5, "width_m": WIDTH_M, "height_m": OIL_TOP, "floor_m": OIL_Z, "bogie_width_m": 2.4,
        "freight": "Oel", "boxes_rows": OIL_ROWS,
        "payload": 23, "power": 0, "speed": 70, "gear": 100, "weight": 9,
        "cost": 646200, "runningcost": 9, "intro_year": 1921,  # 値は標準軌の同じ荷の貨車の長さ比 1.25（定員 ×1.2・購入費 ×1.44。docs/balance.md の 6 章）
        "blender": True,  # 絵は Blender（oil_wagon/blender/render_oil_wagon.py）。このスクリプトは表と外接の検査の箱だけ
        "player_body": True,  # 側面が会社の色1（docs/player-color.md）
        "gap_trim_m": V.GAP_TRIM_M,
        "body_inset_m": 0.02,
        "coupler_width_m": 0.52, "coupler_z": (0.90, 1.06),
    },
    {
        "name": "pak256_wide_steel_wagon", "role": "wagon", "dir": "steel_wagon", "stem": "steel_wagon", "title": "広軌の鋼材の貨車", "style": "wagon",
        "real_length_m": 16.5, "width_m": WIDTH_M, "height_m": STEEL_TOP, "floor_m": STEEL_Z, "bogie_width_m": 2.3,
        "freight": "Stahl", "freight_image": True, "boxes_rows": STEEL_ROWS,
        "payload": 46, "power": 0, "speed": 70, "gear": 100, "weight": 10,
        "cost": 882000, "runningcost": 12, "intro_year": 1900,  # 値は標準軌の同じ荷の貨車の長さ比 1.25（定員 ×1.2・購入費 ×1.44。docs/balance.md の 6 章）
        "blender": True,  # 絵は Blender（steel_wagon/blender/render_steel_wagon.py）。このスクリプトは表と外接の検査の箱だけ
        "player_body": True,  # 側面が会社の色1（docs/player-color.md）
        "gap_trim_m": V.GAP_TRIM_M,
        "body_inset_m": 0.02,
        "coupler_width_m": 0.52, "coupler_z": (0.90, 1.06),
    },
    # 世代 2（#726）。標準軌の 2 形（pak256_diesel_loco_2・pak256_railcar_2。手本は pak128 の Renfe_Series_316・Evil_P-100）を、世代 1 と同じ決まりで
    # 長さ比 1.25 に拡げた物（出力・積載・重さ・費用は長さ比、速さは標準軌と同じ）。色は標準軌の 2 形と同じ朱と淡い灰（見本の承認 2026-12-19。
    # 見分けは大きさ）。大きさ・length は今の広軌の機関車・気動車と同じ。絵は Blender（<名前>/blender/）。
    # 気動車 2 形の runningcost は、手本の 263 × 1.25 = 329 の 0.5 倍（損益分岐の乗車率を現役の初めに 41% にする。docs/records/2026-12-19_wide-gen2.md）。
    # 引退年は広軌の客車（#733）の PR で 1985 年に入れた（下の気動車 2 形）。
    {
        "name": "pak256_wide_diesel_loco_2", "role": "loco", "dir": "diesel_loco_2", "stem": "diesel_loco_2", "title": "広軌のディーゼル機関車 2 形", "style": "loco",
        "real_length_m": 16.5, "width_m": WIDTH_M, "height_m": 4.2, "floor_m": 1.1, "bogie_width_m": 2.3,
        "freight": "None", "engine_type": "diesel", "sound": "pak256_railcar.wav", "smoke": "pak256_smoke_diesel",
        "payload": 0, "power": 1494, "speed": 120, "gear": 100, "weight": 126,
        "cost": 29752000, "runningcost": 161, "intro_year": 1960, "retire_year": 2003,  # 引退年 = 後継（3 形）の登場年 1995 + 8
        "body": (160, 80, 52), "band": (172, 176, 176), "cab": True,
        "blender": True,  # 絵は Blender（diesel_loco_2/blender/render_diesel_loco_2.py。#726）。このスクリプトは表だけ書く
        "player_body": True,  # 車体の側面と前面が会社の色1（#818。docs/player-color.md）。検査は会社の色1 の画素を許し、8 方向すべてに求める
        "night_lights": True,  # 夜の前照灯・尾灯（tools/lights.py。#963）
        "gap_trim_m": V.GAP_TRIM_M,  # 車体を前後で短く描く（連結のすき間。#818）。外接枠の検査は短くした車体で見る
        "body_inset_m": 0.2,  # 車体の端の面（運転室の前面・屋根）の、車両の端からの引っ込み（Blender のモデルの XE。連結器と緩衝梁は端近くまで）
        "coupler_width_m": 0.71, "coupler_z": (1.027, 1.219),  # 連結器の頭（広軌 diesel_loco_2.py の cph）
    },
    {
        "name": "pak256_wide_railcar_2", "role": "railcar", "dir": "railcar_2", "stem": "railcar_2", "title": "広軌の気動車 2 形",
        "real_length_m": 24.75, "width_m": WIDTH_M, "height_m": 4.4, "floor_m": 1.1, "bogie_width_m": 2.4,
        "freight": "Passagiere", "engine_type": "diesel", "sound": "pak256_railcar.wav", "smoke": "pak256_smoke_diesel",
        "payload": 84, "power": 500, "speed": 100, "gear": 116, "weight": 50,
        "cost": 20695680, "runningcost": 165, "intro_year": 1953, "retire_year": 1985,  # 引退年 = 現役の間の最大 L* が 95%（1988 年に 100% 超の前）。広軌の客車（#733）の後も機関車 2 形 + 客車で客を運べる
        "body": (160, 80, 52), "band": (172, 176, 176), "cab": True,
        "blender": True,  # 絵は Blender（railcar_2/blender/render_railcar_2.py。#726）。このスクリプトは表だけ書く
        "player_body": True,  # 車体の側面と前面が会社の色1（#816。docs/player-color.md）。検査は会社の色1 の画素を許し、8 方向すべてに求める
        "night_lights": True,  # 夜の窓・前照灯・尾灯（tools/lights.py。#963）
        "gap_trim_m": V.GAP_TRIM_M,  # 車体を前後で短く描く（連結のすき間。#816）。外接枠の検査は短くした車体で見る
        "body_inset_m": 0.04,  # 車体の端の、車両の端からの引っ込み（railcar_2.py の XE）
        "coupler_width_m": 0.56, "coupler_z": (1.002, 1.198),  # 連結器の頭（cph。幅 0.56m、高さ KZ 倍）
    },
    # 世代 2 の客車（#733）。標準軌の客車 2 形（pak256_passenger_coach_2。手本は pak128 の Passagierwagen）を長さ比 1.25 に拡げた物（積載・重さ・費用・運行費は長さ比、速さは標準軌と同じ）。
    # 世代 1 の客車は足さない（1930〜1950 年は気動車で客を運べる。ユーザーの決定、2026-12-19）。色は標準軌の客車 2 形と同じ（#733 の時点では淡い灰に朱の帯。#816 で車体は会社の色1、帯は淡い灰。"body"・"band" の値は標準軌との一致検査が使う）（見本の承認 2026-12-19）。
    # 大きさ・length は広軌の気動車と同じ（24.75m・length 15）。広軌のディーゼル機関車（世代 1・2）の後ろだけにつながる（気動車は引かない。広軌に郵便車・電気機関車は無い）。引退年なし。
    {
        "name": "pak256_wide_passenger_coach", "role": "coach", "dir": "passenger_coach", "stem": "passenger_coach", "title": "広軌の客車", "style": "coach",
        "real_length_m": 24.75, "width_m": WIDTH_M, "height_m": 4.4, "floor_m": 1.1, "bogie_width_m": 2.4,
        "freight": "Passagiere",
        "payload": 150, "power": 0, "speed": 120, "gear": 100, "weight": 43,
        "cost": 13432320, "runningcost": 90, "intro_year": 1951, "retire_year": 2011,  # 引退年 = 後継（二階建て）の登場年 2003 + 8
        "body": (172, 176, 176), "band": (204, 76, 40), "cab": False,
        "blender": True,  # 絵は Blender（passenger_coach/blender/render_passenger_coach.py。#733）。このスクリプトは表だけ書く
        "player_body": True,  # 車体の側面と前面が会社の色1（#816。docs/player-color.md）。検査は会社の色1 の画素を許し、8 方向すべてに求める
        "night_lights": True,  # 夜の窓（tools/lights.py。#963）
        "gap_trim_m": V.GAP_TRIM_M,  # 車体を前後で短く描く（連結のすき間。#816）。外接枠の検査は短くした車体で見る
        "body_inset_m": 0.25,  # 車体の端の、車両の端からの引っ込み（passenger_coach.py の XE）
        "coupler_width_m": 0.56, "coupler_z": (1.027, 1.222),  # 連結器の頭（cph。幅 0.56m、高さ KZ 倍）
    },
    # 1980 年以降の 4 両（#1771）。標準軌に対応する車両が無いので、値は前の世代との比と L* で決めた（docs/vehicle-eras.md の 3.8）
    {
        "name": "pak256_wide_hopper_wagon", "role": "wagon", "dir": "hopper_wagon", "stem": "hopper_wagon", "title": "広軌の大型ホッパ貨車", "style": "wagon",
        "real_length_m": 16.5, "width_m": WIDTH_M, "height_m": HOP_TOP, "floor_m": HOP_Z, "bogie_width_m": 2.3,
        "freight": "Kohle", "freight_image": True, "boxes_rows": HOPPER_ROWS, "freight_types": vehicle_art.BULK_TYPES,
        "payload": 55, "power": 0, "speed": 90, "gear": 100, "weight": 24,
        "cost": 1300000, "runningcost": 20, "intro_year": 1980,
        "blender": True, "player_body": True, "gap_trim_m": V.GAP_TRIM_M,
        "body_inset_m": 0.02, "coupler_width_m": 0.52, "coupler_z": (0.90, 1.06),
    },
    {
        "name": "pak256_wide_double_stack_wagon", "role": "wagon", "dir": "double_stack_wagon", "stem": "double_stack_wagon", "title": "広軌の二段積み貨車", "style": "wagon",
        "real_length_m": 16.5, "width_m": WIDTH_M, "height_m": STK_TOP, "floor_m": STK_Z, "bogie_width_m": 2.3,
        "empty_height_m": STK_DECK,  # 空の絵は端の台の上まで（コンテナが無い）
        "freight": "Moebel", "freight_image": True, "boxes_rows": STACK_ROWS, "freight_types": vehicle_art.PIECE_TYPES,
        "payload": 60, "power": 0, "speed": 110, "gear": 100, "weight": 28,
        "cost": 3500000, "runningcost": 34, "intro_year": 1985,
        "blender": True, "player_body": True, "gap_trim_m": V.GAP_TRIM_M,
        "body_inset_m": 0.02, "coupler_width_m": 0.52, "coupler_z": (0.90, 1.06),
    },
    {
        "name": "pak256_wide_diesel_loco_1995", "role": "loco", "dir": "diesel_loco_1995", "stem": "diesel_loco_1995", "title": "広軌のディーゼル機関車 3 形", "style": "loco",
        "real_length_m": 16.5, "width_m": WIDTH_M, "height_m": 4.6, "floor_m": 1.1, "bogie_width_m": 2.3,
        "freight": "None", "engine_type": "diesel", "sound": "pak256_railcar.wav", "smoke": "pak256_smoke_diesel",
        "payload": 0, "power": 3000, "speed": 120, "gear": 100, "weight": 130,
        "cost": 38000000, "runningcost": 170, "intro_year": 1995, "retire_year": 2043,
        "body": (160, 80, 52), "band": (172, 176, 176), "cab": True,
        "blender": True, "player_body": True, "night_lights": True, "gap_trim_m": V.GAP_TRIM_M,
        "body_inset_m": 0.2, "coupler_width_m": 0.71, "coupler_z": (1.027, 1.219),
    },
    {
        "name": "pak256_wide_double_deck_coach", "role": "coach", "dir": "double_deck_coach", "stem": "double_deck_coach", "title": "広軌の二階建て客車", "style": "coach",
        "real_length_m": 24.75, "width_m": WIDTH_M, "height_m": 5.0, "floor_m": 0.5, "bogie_width_m": 2.4,
        "end_floor_m": 1.1,  # 車両の端（台車の上）の床。外接の検査はこの高さで見る（台車の間は floor_m の低い床）
        "freight": "Passagiere",
        "payload": 220, "power": 0, "speed": 120, "gear": 100, "weight": 58,
        "cost": 19600000, "runningcost": 125, "intro_year": 2003,
        "body": (172, 176, 176), "band": (204, 76, 40), "cab": False,
        "blender": True, "player_body": True, "night_lights": True, "gap_trim_m": V.GAP_TRIM_M,
        "body_inset_m": 0.25, "coupler_width_m": 0.56, "coupler_z": (1.027, 1.222),
    },
    # 水素の機関車（#1771 の最後の分。2035 年）。ディーゼル 3 形の後継。engine_type は diesel のまま（機関車の動力は蒸気・ディーゼル・電気だけ）で、煙は出さない
    {
        "name": "pak256_wide_hydrogen_loco", "role": "loco", "dir": "hydrogen_loco", "stem": "hydrogen_loco", "title": "広軌の水素の機関車", "style": "tank",
        # 外接の検査の箱（前から・右からの割合、高さ m）: 車体と、屋根の上の内側のタンク（5.0m）。上の端が 8 方向とも絵に合う値
        "boxes_rows": ([(0.0, 1.0, 0.0, 1.0, 1.1, 3.2, (160, 80, 52), "body"), (0.26, 0.86, 0.28, 0.72, 3.72, 5.0, (196, 198, 200), "load")],),
        "real_length_m": 16.5, "width_m": WIDTH_M, "height_m": 5.0, "floor_m": 1.1, "bogie_width_m": 2.3,
        "freight": "None", "engine_type": "diesel", "sound": "pak256_railcar.wav",
        "payload": 0, "power": 3200, "speed": 120, "gear": 100, "weight": 130,
        "cost": 46000000, "runningcost": 160, "intro_year": 2035,
        "body": (160, 80, 52), "band": (172, 176, 176), "cab": True,
        "blender": True, "player_body": True, "night_lights": True, "gap_trim_m": V.GAP_TRIM_M,
        "body_inset_m": 0.2, "coupler_width_m": 0.71, "coupler_z": (1.027, 1.219),
    },
]
dt.couple(VEHICLES)

length_of = dt.length_of
dims = dt.dims
rows_of = dt.rows_of
box_corners = dt.box_corners  # 外接の検査（蒸気機関車の箱。#1771）
draw_cell = dt.draw_cell
draw_sheet = dt.draw_sheet


def yaml_lines(spec):
    """標準軌の表（draw_trains.yaml_lines）の waytype と、車両の種類についての注釈だけを広軌に替える。"""
    text = dt.yaml_lines(spec)
    lines = text.split("\n")
    if spec.get("blender"):
        lines[0] = f"# {spec['title']}。この表は draw_wide.py が、PNG は {spec['dir']}/blender/render_{spec['stem']}.py（Blender）が書き出す。直すときはスクリプトを直して流し直す。"
    else:
        lines[0] = f"# {spec['title']}（絵は仮）。この表と PNG は draw_wide.py が書き出す。直すときはスクリプトを直して流し直す。"
    lines[2] = "# 広軌の車両は 512 のセルに描く（標準軌の線路の車両と同じ。cell_size と、各絵の位置合わせ）。"
    assert "waytype: track" in lines
    lines[lines.index("waytype: track")] = f"waytype: {WAYTYPE}"
    return "\n".join(lines)


def write_vehicle(spec, out, marker=False, trial=False):
    """表と PNG を書く。Blender で描く物（blender: True）は、表だけ書く（PNG は Blender の絵のまま。試し描きでは箱の絵も書く）。"""
    os.makedirs(out, exist_ok=True)
    if trial or not spec.get("blender"):
        draw_sheet(spec, marker).save(os.path.join(out, spec["stem"] + ".png"))
    with open(os.path.join(out, spec["stem"] + ".yaml"), "w", encoding="utf-8", newline="\n") as f:
        f.write(yaml_lines(spec))
    pillow = trial or not spec.get("blender")
    print("wrote", os.path.join(out, spec["stem"] + (".png" if pillow else ".yaml（PNG は Blender）")))


def main():
    ap = argparse.ArgumentParser()
    vehicle_art.add_trial_args(ap)
    args = ap.parse_args()
    for spec in vehicle_art.select(VEHICLES, args.only):
        write_vehicle(spec, args.out or os.path.join(HERE, spec["dir"]), args.marker, trial=args.out is not None)


if __name__ == "__main__":
    main()
