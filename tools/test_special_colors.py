"""コミット済みの絵（objects/・infra/ の PNG）に、許可の一覧に無い特別な色が無いことの検査。MIT License。

特別な色（tools/specialcolors.py）は、ゲームで会社の色や光る色に置き換わる。狙って使う絵は ALLOWED に色まで書く。
"""
import glob
import os
import sys
import tempfile
import unittest

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import specialcolors  # noqa: E402

_STOP_ROOF = (0x7497BD, 0x88ABD3, 0x9CBEE9)  # 停留所の屋根の縁の帯の会社の色1（段 4〜6）
# 線路の駅の屋根の縁の会社の色1 と駅名の板の色2（#847）
_RAIL_STOP = (0x7497BD, 0x88ABD3, 0x9CBEE9, 0xC6B408, 0xD9CB0A, 0xECE20B)
_RAIL_OLD = _RAIL_STOP[:-1]  # 1900 年ごろの駅（#1520）には ECE20B が無い
# 本社の屋根の縁・庇・時計台の帯の会社の色1（日なた 段 4・日陰 段 2・上 段 5）と、旗の色2（#920）
_HQ = (0x4C7191, 0x7497BD, 0x88ABD3, 0xA18605, 0xB49D07, 0xC6B408, 0xD9CB0A)
# 絵（リポジトリの根からの道）→ 使ってよい特別な色。一覧の色が無くなった絵も落とす（古い行を残さない）
ALLOWED = {
    # 草地の発着場と布張りの格納庫の旗・庇の会社の色1 と夜の窓・角灯（#1716）
    "objects/airport/airfield_depot/airfield_depot.png": (0x57656F, 0x7497BD, 0x88ABD3, 0x9CBEE9),
    "objects/airport/airfield_depot/airfield_depot_cursor.png": (0x57656F, 0x88ABD3, 0x9CBEE9),
    "objects/airport/airfield_stop/airfield_stop.png": (0x57656F, 0x7497BD, 0x88ABD3, 0x9CBEE9),
    "objects/airport/airfield_stop/airfield_stop_cursor.png": (0x7497BD, 0x88ABD3, 0x9CBEE9),
    **{f"infra/{n}/pak256_{n}_catenary/pak256_{n}_catenary.png": (0x395E7C, 0x4C7191, 0x6084A7)  # 架線柱の柱と腕の会社の色1（#1708）
       for n in ("rail", "narrow", "wide", "tram")},
    "objects/industry/coal_chain/coal_power_plant.png": (0x57656F, 0x4D4D4D, 0xFF211D),  # 夜の窓・作業灯・煙突の赤い灯（#975・#1004）
    "objects/industry/coal_chain/coal_mine.png": (0x57656F, 0x4D4D4D),  # 夜の窓・櫓と坑口の作業灯（#975・#1004）
    "objects/industry/wood_chain/forest_plantation.png": (0x57656F, 0x4D4D4D),  # 夜の作業小屋の窓（#975）
    "objects/industry/wood_chain/sawmill.png": (0x57656F, 0x4D4D4D),  # 夜の窓・ボイラー室の作業灯（#975・#1004）
    "objects/industry/wood_chain/furniture_factory.png": (0x57656F, 0x4D4D4D, 0x9B9B9B),  # 夜の窓・看板・荷台の作業灯（#975・#1004）
    "objects/industry/wood_chain/furniture_store.png": (0x57656F, 0x4D4D4D, 0x9B9B9B),  # 夜の店の窓・看板（#975）
    "objects/industry/wood_chain/furniture_store_b.png": (0x57656F, 0x4D4D4D, 0xC9C9C9),  # 夜の窓・作業灯・街灯の頭（#1332）
    "objects/industry/food_chain/food_factory.png": (0x57656F, 0x4D4D4D, 0xFF211D),  # 夜の窓・作業灯・煙突の赤い灯（#1605）
    "objects/industry/food_chain/grain_farm.png": (0x57656F, 0x4D4D4D),  # 夜の窓・作業灯（#1604）
    "objects/industry/food_chain/food_store.png": (0x57656F, 0x4D4D4D, 0xC9C9C9),  # 夜の店の窓・入口・街灯の頭（#1606）
    "objects/industry/food_chain/food_store_1900.png": (0x57656F, 0x4D4D4D, 0xC9C9C9),  # 夜の窓・入口・街灯の頭（#1606）
    "objects/industry/oil_chain/gas_station_a.png": (0x57656F, 0x4D4D4D, 0x9B9B9B),  # 夜の窓・給油機の灯り・看板（#1087）
    "objects/industry/oil_chain/gas_station_b.png": (0x57656F, 0x4D4D4D, 0x9B9B9B),  # 夜の店の窓・計器の窓・看板（#1087）
    "objects/industry/oil_chain/refinery.png": (0x57656F, 0x4D4D4D, 0xFF211D),  # 夜の窓・作業灯・塔と煙突の赤い灯（#1087）
    "objects/industry/oil_chain/oil_field.png": (0x57656F, 0x4D4D4D),  # 夜の詰所の窓・作業灯（#1087）
    "objects/industry/steel_chain/iron_mine.png": (0x57656F, 0x4D4D4D),  # 夜の建屋の窓・作業灯（#1185）
    "objects/industry/steel_chain/steel_mill.png": (0x57656F, 0x4D4D4D, 0xFF211D, 0xFFFF53),  # 夜の窓・作業灯・赤い灯・溶けた鉄（#1185）
    "objects/industry/steel_chain/builders_yard.png": (0x57656F, 0x4D4D4D, 0x9B9B9B),  # 夜の窓・作業灯・看板（#1185）
    "objects/industry/steel_chain/builders_yard_b.png": (0x57656F, 0x4D4D4D),  # 夜の窓・作業灯（#1185）
    "objects/city/town_buildings/office.png": (0x57656F, 0x4D4D4D, 0x9B9B9B),  # 夜の窓・入口の灯り（tools/lights.py。#938）
    "objects/city/town_buildings/shop.png": (0x57656F, 0x4D4D4D),  # 裏と横の面の夜の窓（#1418）
    "objects/city/town_buildings/store.png": (0x57656F, 0x4D4D4D),
    "objects/city/town_buildings/apartment.png": (0x57656F, 0x4D4D4D),
    "objects/city/town_buildings/apartment_tile.png": (0x57656F, 0x4D4D4D),
    "objects/city/town_buildings/apartment_gable.png": (0x57656F, 0x4D4D4D),
    "objects/city/town_buildings/store_terrace.png": (0x57656F, 0x4D4D4D),
    "objects/city/town_buildings/store_round.png": (0x57656F, 0x4D4D4D),
    "objects/city/town_buildings/office_stone.png": (0x57656F, 0x4D4D4D),
    "objects/city/town_buildings/office_brick.png": (0x57656F, 0x4D4D4D),
    "objects/city/town_buildings/office_campanile.png": (0x57656F, 0x4D4D4D),
    "objects/city/town_buildings/office_slant.png": (0x57656F, 0x4D4D4D),
    "objects/city/town_buildings/house_bungalow.png": (0x57656F, 0x4D4D4D),
    "objects/city/town_buildings/house_dormer.png": (0x57656F,),
    "objects/city/town_buildings/house_garage.png": (0x57656F, 0x4D4D4D),
    "objects/city/town_buildings/house_split_roof.png": (0x57656F, 0x4D4D4D),
    "objects/city/town_buildings/house_flat_roof.png": (0x57656F, 0x4D4D4D),
    "objects/city/town_buildings/house_solar.png": (0x57656F, 0x4D4D4D),
    "objects/city/town_buildings/shop_roadside.png": (0x57656F,),
    "objects/city/town_buildings/shop_convenience.png": (0x57656F,),
    "objects/city/town_buildings/workshop_vault.png": (0x57656F,),
    "objects/city/town_buildings/house_small.png": (0x57656F,),
    "objects/city/town_buildings/house_porch.png": (0x57656F, 0x4D4D4D),
    "objects/city/town_buildings/house_annex.png": (0x57656F, 0x4D4D4D),
    "objects/city/town_buildings/house_veranda.png": (0x57656F, 0x4D4D4D),
    "objects/city/town_buildings/house_hip.png": (0x57656F, 0x4D4D4D),
    "objects/city/town_buildings/house_wide.png": (0x57656F, 0x4D4D4D),
    "objects/city/town_buildings/row_house.png": (0x57656F, 0x4D4D4D),
    "objects/city/town_buildings/townhall.png": (0x57656F, 0x4D4D4D, 0xC1B1D1),
    "objects/city/town_buildings/townhall_2.png": (0x57656F, 0x4D4D4D, 0xC1B1D1),
    "objects/city/town_buildings/townhall_3.png": (0x57656F, 0x4D4D4D, 0xC1B1D1),
    "objects/city/town_buildings/factory.png": (0x57656F, 0x4D4D4D),
    "objects/city/town_buildings/workshop.png": (0x57656F,),
    "objects/city/town_buildings/warehouse.png": (0x57656F, 0x4D4D4D),
    "objects/city/town_buildings/farmhouse.png": (0x57656F, 0x4D4D4D),  # 夜の窓・軒の灯り（#1488）
    "objects/city/town_buildings/barn.png": (0x57656F, 0x4D4D4D),  # 夜の窓・軒の灯り（#1488）
    "objects/city/town_buildings/factory_prewar.png": (0x57656F,),  # 夜の窓・戸口の灯り（#1696）
    "objects/city/town_buildings/warehouse_prewar.png": (0x57656F, 0x4D4D4D),  # 夜の窓・戸口の灯り（#1696）
    "objects/city/town_buildings/workshop_prewar.png": (0x57656F, 0x4D4D4D),  # 夜の窓・戸口の灯り（#1696）
    "objects/city/town_buildings/shop_prewar.png": (0x57656F, 0x4D4D4D),  # 夜の窓・戸口の灯り（#1701。front の行だけ）
    "objects/city/large_buildings/department_store_arcade.png": (0x57656F, 0x4D4D4D),  # 夜の飾り窓・入口・ガラスの屋根（#1052）
    "objects/city/large_buildings/office_tower_white.png": (0x57656F, 0x4D4D4D),  # 夜の窓・店先・入口（#1052）
    "objects/city/large_buildings/department_store_rooftop.png": (0x57656F, 0x4D4D4D),  # 夜の飾り窓・入口（#1052）
    "objects/city/large_buildings/office_tower_twin.png": (0x57656F, 0x4D4D4D),  # 夜の窓・店先・入口・ガラスの吹き抜け（#1052）
    "objects/city/large_buildings/department_store_corner.png": (0x57656F, 0x4D4D4D),  # 夜の飾り窓・入口（#1052）
    "objects/city/large_buildings/office_tower_curved.png": (0x57656F, 0x4D4D4D),  # 夜の窓・店先・入口（#1052）
    "objects/city/town_blocks/row_shops.png": (0x57656F, 0x4D4D4D, 0xC9C9C9),  # 夜の窓・店先・街灯（#1092）
    "objects/city/town_blocks/corner_l.png": (0x57656F, 0x4D4D4D, 0xC9C9C9),  # 夜の窓・店先・入口・街灯（#1092）
    "objects/city/town_towers/twin_towers.png": (0x57656F, 0x4D4D4D, 0xC9C9C9),  # 夜の窓・店先・入口・吹き抜けと、街灯の頭（#1123）
    "objects/city/town_towers/slab_flats.png": (0x57656F, 0x4D4D4D, 0xC9C9C9),  # 夜の窓・店先・玄関と、街灯の頭（#1123）
    "objects/city/headquarters/hq_1.png": _HQ + (0x57656F, 0x4D4D4D, 0xC1B1D1, 0xC9C9C9),  # 夜の窓・時計の文字盤・街灯の灯り（tools/lights.py。#965・#1028）
    "objects/city/headquarters/hq_2.png": _HQ + (0x57656F, 0x4D4D4D, 0xC1B1D1, 0xC9C9C9),
    "objects/city/headquarters/hq_3.png": _HQ + (0x57656F, 0x4D4D4D, 0xC1B1D1, 0xC9C9C9),
    "objects/city/attraction/stadium.png": (0x57656F, 0x4D4D4D, 0xC9C9C9),  # 夜の窓・門・出入口・得点板・芝の薄い灯りと、照明の灯具（#1113）
    "infra/canal/pak256_canal_depot/pak256_canal_depot.png": (0x57656F, 0x7497BD, 0x88ABD3),  # 会社の色1（軒・妻の帯・クレーンのけた）、夜に灯る窓 57656F（#956）
    "infra/monorail/pak256_monorail_depot/pak256_monorail_depot.png": (0x57656F, 0x7497BD, 0x88ABD3),  # 会社の色1（入口の縁・窓の下の帯）、夜に灯る窓 57656F（#956）
    "infra/rail/pak256_rail_depot/pak256_rail_depot.png": (0x4C7191, 0x57656F, 0x6084A7, 0x7497BD, 0x88ABD3, 0x9CBEE9, 0xC6B408, 0xD9CB0A),  # 会社の色1（給水塔・軒・戸と、裏の妻の丸い印の色2）、夜に灯る窓 57656F（#956）
    "infra/narrow/pak256_narrow_rail_depot/pak256_narrow_rail_depot.png": (0x57656F, 0x6084A7, 0x7497BD, 0x88ABD3),  # 会社の色1（戸・破風板・軒）、夜に灯る窓 57656F（#956）
    "infra/wide/pak256_wide_rail_depot/pak256_wide_rail_depot.png": (0x57656F, 0x6084A7, 0x7497BD, 0x88ABD3),  # 会社の色1（大扉・帯・巻き上げ戸）、夜に灯る窓 57656F（#956）
    "infra/wide/pak256_wide_rail_depot_1900/pak256_wide_rail_depot_1900.png": (0x57656F, 0x6084A7, 0x7497BD, 0x88ABD3, 0x9CBEE9),  # れんがの車庫の会社の色1と、夜に灯る窓 57656F（#1771）
    "infra/road/pak256_road_depot_brick/pak256_road_depot_brick.png": (0x57656F, 0x6084A7, 0x7497BD, 0x88ABD3, 0x9CBEE9),  # れんがの車庫の会社の色1（破風・戸の金物）と、夜に灯る窓 57656F（#1520）
    "infra/road/pak256_road_depot/pak256_road_depot.png": (0x57656F, 0x6084A7, 0x7497BD, 0x88ABD3, 0xC6B408, 0xD9CB0A),  # 会社の色1（屋根の縁・戸・帯と、看板の色2）、夜に灯る窓 57656F（#956）
    "infra/tram/pak256_tram_depot/pak256_tram_depot.png": (0x57656F, 0x7497BD, 0x88ABD3),  # 会社の色1（腰のタイル・帯・軒）、夜に灯る窓 57656F（#956）
    **{f"infra/crossing/pak256_crossing_{n}/pak256_crossing_{n}.png": (0xFF211D,)  # 閉じた踏切の警報灯（#955）
       for n in ("rail_road_city", "rail_road_inter", "narrow_road_city", "narrow_road_inter", "wide_road_city", "wide_road_inter",
                 "rail_road_concrete", "narrow_road_concrete", "wide_road_concrete",
                 "rail_road_dirt", "narrow_road_dirt", "wide_road_dirt")},
    "infra/rail/pak256_rail/pak256_rail.png": (0xE3E3FF,),  # 車止めの白い灯り（AMI の track_parts.py の light_white。32 画素）
    "infra/rail/pak256_rail_light/pak256_rail_light.png": (0xE3E3FF,),  # 車止めの白い灯り（標準軌と同じ部品。#1511）
    "infra/rail/pak256_rail_overlay/pak256_rail_overlay.png": (0xE3E3FF,),  # 車止めの白い灯り（標準軌と同じ部品。#364）
    "infra/narrow/pak256_narrow_rail/pak256_narrow_rail.png": (0xE3E3FF,),  # 車止めの白い灯り（標準軌と同じ部品を縮めて描く。#633）
    "infra/wide/pak256_wide_rail/pak256_wide_rail.png": (0xE3E3FF,),  # 車止めの白い灯り（標準軌と同じ部品を広げて描く。#654）
    "infra/rail/pak256_rail_elev/pak256_rail_elev.png": (0xE3E3FF,),  # 高架の車止めの白い灯り（地上と同じ部品。AMI #726 で夜に光る。#888）
    "infra/rail/pak256_rail_fast/pak256_rail_fast.png": (0xE3E3FF,),  # 高速の線路の車止めの白い灯り（標準軌と同じ部品。#1522）
    "infra/rail/pak256_rail_fast_elev/pak256_rail_fast_elev.png": (0xE3E3FF,),  # 同上（高架）
    "infra/narrow/pak256_narrow_rail_elev/pak256_narrow_rail_elev.png": (0xE3E3FF,),  # 同上
    "infra/wide/pak256_wide_rail_elev/pak256_wide_rail_elev.png": (0xE3E3FF,),  # 同上
    "infra/monorail/pak256_monorail_track/pak256_monorail_track.png": (0xE3E3FF,),  # モノレールの行き止まりの車止めの灯り（AMI #685・#726。#888）
    "infra/monorail/pak256_monorail_track_elev/pak256_monorail_track_elev.png": (0xE3E3FF,),  # 同上
    "objects/airport/air_stop/air_stop.png": (0x4D4D4D, 0x57656F, 0x7497BD, 0x88ABD3, 0xA18605, 0xB49D07, 0xC6B408),  # 塔の胴の帯・妻の看板の会社の色1 と出入口のひさしの縁の色2（段 2〜4。#901）、夜の灯り 4D4D4D・57656F（#964）
    "objects/airport/air_stop_no_tower/air_stop_no_tower.png": (0x4D4D4D, 0x57656F, 0x7497BD, 0x88ABD3, 0xA18605, 0xB49D07, 0xC6B408),  # 空港の駅と同じ。塔の帯が無いだけ（#1692）
    "objects/vehicle/air/cargo_drone/cargo_drone.png": (0x4C7191, 0x6084A7, 0x7497BD, 0x88ABD3, 0x9CBEE9, 0xC9C9C9, 0xFF211D),  # 胴の覆いと箱の帯の会社の色1 と灯り（#1081）
    "objects/vehicle/air/cargo_drone_heavy/cargo_drone_heavy.png": (0x4C7191, 0x6084A7, 0x7497BD, 0x88ABD3, 0xC9C9C9, 0xFF211D),  # 胴の覆いと帯の会社の色1 と灯り（#1169）
    "objects/vehicle/air/helicopter/helicopter.png": (0x4D4D4D, 0x57656F, 0x6084A7, 0x7497BD, 0x88ABD3, 0x9CBEE9, 0xC9C9C9, 0xFF211D),  # 尾と帯の会社の色1 と夜の窓・灯り（旅客機と同じ。#1081）
    "objects/vehicle/air/airship/airship.png": (0x4C7191, 0x4D4D4D, 0x6084A7, 0x7497BD, 0x88ABD3, 0x9CBEE9),  # 帯と方向舵の会社の色1、夜の窓と尾の灯（#1713）
    "objects/vehicle/air/airship_large/airship_large.png": (0x4C7191, 0x4D4D4D, 0x6084A7, 0x7497BD, 0x88ABD3, 0x9CBEE9),  # 帯と方向舵の会社の色1、夜の窓と尾の灯（#1715）
    "objects/vehicle/air/airship_cargo/airship_cargo.png": (0x4C7191, 0x4D4D4D, 0x6084A7, 0x7497BD, 0x88ABD3, 0x9CBEE9),  # 帯と尾の輪の翼の会社の色1、夜の窓と尾の灯（#1715）
    "objects/vehicle/air/balloon/balloon.png": (0x244B67, 0x395E7C, 0x4C7191, 0x4D4D4D, 0x6084A7, 0x7497BD, 0x88ABD3, 0x9CBEE9),  # 縦の布の会社の色1 と夜のバーナーの灯り（#1714）
    "objects/airport/heliport_single/heliport_single.png": (0x4D4D4D, 0x57656F, 0x7497BD, 0x88ABD3, 0x9CBEE9, 0xA18605, 0xB49D07, 0xC6B408, 0xC9C9C9, 0xFF211D),  # ほかの乗り場と同じ。縁の低い灯は窓と同じ色（#1197）
    "objects/airport/air_depot/air_depot.png": (0x4D4D4D, 0x57656F, 0x7497BD, 0x88ABD3, 0x9CBEE9, 0xC6B408, 0xD9CB0A),  # 扉・奥の妻の帯の会社の色1 と丸い看板の色2（#901）、夜の窓 4D4D4D・57656F（#964）
    "objects/airport/air_tower/air_tower.png": (0x4D4D4D, 0x57656F, 0x7497BD, 0x88ABD3, 0xFF211D),  # 軸の上の帯の会社の色1、夜の窓と入口の淡い光 4D4D4D・57656F、屋根の赤い障害灯（#1451）
    "objects/airport/air_tower/air_tower_cursor.png": (0x7497BD, 0x88ABD3, 0xFF211D),  # 同上（道具の絵）
    "objects/airport/air_floodlight/air_floodlight.png": (0x4D4D4D, 0x7497BD, 0x88ABD3, 0x9CBEE9, 0xC9C9C9),  # 胴の帯の会社の色1、床の淡い光 4D4D4D、灯具 C9C9C9（#1449）
    "objects/airport/air_floodlight/air_floodlight_cursor.png": (0x7497BD, 0x88ABD3, 0x9CBEE9, 0xC9C9C9),  # 同上（道具の絵）
    "objects/airport/air_stop_large_busy/air_stop_large_busy_cursor.png": (0x7497BD, 0x88ABD3, 0x9B9B9B, 0x9CBEE9, 0xC6B408, 0xC9C9C9, 0xD9CB0A, 0xECE20B),  # シートの色と、床の淡い光を重ねて出る 9B9B9B（#1449）
    "objects/airport/air_stop_large/air_stop_large.png": (0x4D4D4D, 0x57656F, 0x7497BD, 0x88ABD3, 0x9CBEE9, 0xC6B408, 0xC9C9C9, 0xD9CB0A, 0xECE20B),  # 屋根の縁・搭乗橋の帯の会社の色1 と飛行機の印の板の色2（#901）、夜の窓 4D4D4D・57656F と照明塔の灯具 C9C9C9（#964）
    "objects/airport/air_stop_large_busy/air_stop_large_busy.png": (0x4D4D4D, 0x57656F, 0x7497BD, 0x88ABD3, 0x9CBEE9, 0xC6B408, 0xC9C9C9, 0xD9CB0A, 0xECE20B),  # 同じ建物に階段車とけん引車を足した絵（#1258）
    "objects/airport/hangar_3x3/hangar_3x3.png": (0x4D4D4D, 0x57656F, 0x7497BD, 0x88ABD3, 0x9CBEE9, 0xC6B408, 0xD9CB0A),  # 引き戸・奥の妻の帯の会社の色1 と丸い看板の色2（#901）、夜の窓 4D4D4D・57656F（#964）
    "objects/airport/hangar_3x3/hangar_3x3_bay_cursor.png": (0x4D4D4D, 0xD9CB0A),  # 口の中の作業灯（#1692）と、丸い看板の色2
    "objects/airport/hangar_3x3/hangar_3x3_bay.png": (0x4D4D4D, 0x88ABD3, 0xC6B408, 0xD9CB0A),  # 口の升に入る丸い看板の色2（#901）、道具の絵の引き戸の色1（#1162）、口の中の作業灯と床の光（#1692）
    "objects/airport/terminal/air_terminal.png": (0x4D4D4D, 0x57656F, 0x7497BD, 0x88ABD3, 0x9CBEE9, 0xC9C9C9),  # 庇と荷物の庇の縁の会社の色1、窓と灯具の夜の灯り（#1450）
    "objects/airport/terminal/air_terminal_wing.png": (0x4D4D4D, 0x57656F, 0x7497BD, 0x88ABD3, 0x9CBEE9, 0xC9C9C9),  # 本館と同じ（#1450）
    "objects/airport/terminal/air_terminal_wing_cursor.png": (0x7497BD, 0x88ABD3, 0x9CBEE9, 0xC9C9C9, 0x9B9B9B),  # 道具の絵。0x9B9B9B は上の広場と同じ（#1778）
    "objects/airport/terminal/air_terminal_pier.png": (0x4D4D4D, 0x57656F, 0x7497BD, 0x88ABD3),  # 荷物の庇の縁の会社の色1、窓の夜の灯り（#1468）
    "objects/airport/terminal/air_terminal_pier_cursor.png": (0x7497BD, 0x88ABD3),  # 同上（道具の絵）
    "objects/airport/terminal/air_terminal_plaza.png": (0x4D4D4D, 0xC9C9C9),  # 前の広場の街灯と床の光（#1692）
    "objects/airport/terminal/air_terminal_plaza_cursor.png": (0xC9C9C9, 0x9B9B9B),  # 道具の絵。0x9B9B9B はシートに無く、床の淡い光を重ねて出る数画素（#1778）
    "objects/airport/runway_end/approach_lights_front.png": (0xFFFF53,),  # 進入灯の灯（#964）
    "objects/airport/runway_end/runway_overrun_front.png": (0xFF211D, 0xFFFF53),  # 滑走路の末端の赤い灯と進入灯の灯（#964）
    "objects/gui/cursor_marked.png": (0x4C7191, 0x6084A7, 0x7497BD, 0x9CBEE9),  # 目印の看板の板（持ち主の会社の色）
    "objects/gui/sym_coloroptions.png": (0x6084A7, 0xB49D07),  # 会社の色を選ぶ窓の記号
    "objects/power/power_source.png": (0x57656F, 0x4D4D4D, 0x01DD01),  # 動いている変電所の、夜の窓・作業灯・緑の表示灯（#1275）
    "objects/power/power_dest.png": (0x4D4D4D, 0x01DD01),  # 動いている変電所の、夜の作業灯・緑の表示灯（#1275）
    "objects/power/blender/substations.png": (0x57656F, 0x4D4D4D, 0x01DD01),  # 上の 2 つの元の部品（#1275）
    "objects/signal/monorail_signal/monorail_choosesignal.png": (0x01DD01, 0xFF211D),  # 点いた灯（夜も同じ色で光る。#964）
    "objects/signal/monorail_signal/monorail_longblocksignal.png": (0x01DD01, 0xFF211D),  # 点いた灯（夜も同じ色で光る。#964）
    "objects/signal/monorail_signal/monorail_presignal.png": (0x01DD01, 0xFF211D, 0xFFFF53),  # 点いた灯（夜も同じ色で光る。#964）
    "objects/signal/monorail_signal/monorail_prioritysignal.png": (0x01DD01, 0xFF211D, 0xFFFF53),  # 点いた灯（夜も同じ色で光る。#964）
    "objects/signal/monorail_signal/monorail_signal.png": (0x01DD01, 0xFF211D),  # 点いた灯（夜も同じ色で光る。#964）
    "objects/signal/narrow_signal/narrow_choosesignal.png": (0x01DD01, 0xFF211D),  # 点いた灯（夜も同じ色で光る。#964）
    "objects/signal/narrow_signal/narrow_longblocksignal.png": (0x01DD01, 0xFF211D),  # 点いた灯（夜も同じ色で光る。#964）
    "objects/signal/narrow_signal/narrow_presignal.png": (0x01DD01, 0xFF211D, 0xFFFF53),  # 点いた灯（夜も同じ色で光る。#964）
    "objects/signal/narrow_signal/narrow_prioritysignal.png": (0x01DD01, 0xFF211D, 0xFFFF53),  # 点いた灯（夜も同じ色で光る。#964）
    "objects/signal/narrow_signal/narrow_signal.png": (0x01DD01, 0xFF211D),  # 点いた灯（夜も同じ色で光る。#964）
    "objects/signal/narrow_semaphore/narrow_semaphore.png": (0x01DD01, 0xFF211D),  # 点いた灯（夜も同じ色で光る。#964）
    "objects/signal/narrow_semaphore/narrow_semaphore_choosesignal.png": (0x01DD01, 0xFF211D),  # 点いた灯（夜も同じ色で光る。#964）
    "objects/signal/narrow_semaphore/narrow_semaphore_longblocksignal.png": (0x01DD01, 0xFF211D),  # 点いた灯（夜も同じ色で光る。#964）
    "objects/signal/narrow_semaphore/narrow_semaphore_presignal.png": (0x01DD01, 0xFF211D, 0xFFFF53),  # 点いた灯（夜も同じ色で光る。#964）
    "objects/signal/narrow_semaphore/narrow_semaphore_prioritysignal.png": (0x01DD01, 0xFF211D, 0xFFFF53),  # 点いた灯（夜も同じ色で光る。#964）
    "objects/signal/wide_semaphore/wide_semaphore.png": (0x01DD01, 0xFF211D),  # 点いた灯（夜も同じ色で光る。#964）
    "objects/signal/wide_semaphore/wide_semaphore_choosesignal.png": (0x01DD01, 0xFF211D),  # 点いた灯（夜も同じ色で光る。#964）
    "objects/signal/wide_semaphore/wide_semaphore_longblocksignal.png": (0x01DD01, 0xFF211D),  # 点いた灯（夜も同じ色で光る。#964）
    "objects/signal/wide_semaphore/wide_semaphore_presignal.png": (0x01DD01, 0xFF211D, 0xFFFF53),  # 点いた灯（夜も同じ色で光る。#964）
    "objects/signal/wide_semaphore/wide_semaphore_prioritysignal.png": (0x01DD01, 0xFF211D, 0xFFFF53),  # 点いた灯（夜も同じ色で光る。#964）
    "objects/signal/rail_semaphore/rail_semaphore.png": (0x01DD01, 0xFF211D),  # 点いた灯（夜も同じ色で光る。#964）
    "objects/signal/rail_semaphore/rail_semaphore_choosesignal.png": (0x01DD01, 0xFF211D),  # 点いた灯（夜も同じ色で光る。#964）
    "objects/signal/rail_semaphore/rail_semaphore_longblocksignal.png": (0x01DD01, 0xFF211D),  # 点いた灯（夜も同じ色で光る。#964）
    "objects/signal/rail_semaphore/rail_semaphore_presignal.png": (0x01DD01, 0xFF211D, 0xFFFF53),  # 点いた灯（夜も同じ色で光る。#964）
    "objects/signal/rail_semaphore/rail_semaphore_prioritysignal.png": (0x01DD01, 0xFF211D, 0xFFFF53),  # 点いた灯（夜も同じ色で光る。#964）
    "objects/signal/rail_signal/rail_choosesignal.png": (0x01DD01, 0xFF211D),  # 点いた灯（夜も同じ色で光る。#964）
    "objects/signal/rail_signal/rail_longblocksignal.png": (0x01DD01, 0xFF211D),  # 点いた灯（夜も同じ色で光る。#964）
    "objects/signal/rail_signal/rail_presignal.png": (0x01DD01, 0xFF211D, 0xFFFF53),  # 点いた灯（夜も同じ色で光る。#964）
    "objects/signal/rail_signal/rail_prioritysignal.png": (0x01DD01, 0xFF211D, 0xFFFF53),  # 点いた灯（夜も同じ色で光る。#964）
    "objects/signal/rail_signal/rail_signal.png": (0x01DD01, 0xFF211D),  # 点いた灯（夜も同じ色で光る。#964）
    "objects/signal/road_sign/road_traffic_light.png": (0x01DD01, 0xFF211D, 0xFFFF53),  # 道路の信号機の点いた灯（#1278）
    "objects/signal/tram_signal/tram_signal.png": (0x01DD01, 0xFF211D),  # 点いた灯（夜も同じ色で光る。#964）
    "objects/signal/wide_signal/wide_choosesignal.png": (0x01DD01, 0xFF211D),  # 点いた灯（夜も同じ色で光る。#964）
    "objects/signal/wide_signal/wide_longblocksignal.png": (0x01DD01, 0xFF211D),  # 点いた灯（夜も同じ色で光る。#964）
    "objects/signal/wide_signal/wide_presignal.png": (0x01DD01, 0xFF211D, 0xFFFF53),  # 点いた灯（夜も同じ色で光る。#964）
    "objects/signal/wide_signal/wide_prioritysignal.png": (0x01DD01, 0xFF211D, 0xFFFF53),  # 点いた灯（夜も同じ色で光る。#964）
    "objects/signal/wide_signal/wide_signal.png": (0x01DD01, 0xFF211D),  # 点いた灯（夜も同じ色で光る。#964）
    "objects/station/ports/pier.png": (0x7497BD, 0x88ABD3, 0x9CBEE9, 0xC6B408, 0xD9CB0A, 0x4D4D4D, 0x57656F, 0xC9C9C9, 0xB3B3B3),  # 小屋の屋根の会社の色1 と下の帯の色2（#849）、小屋の窓の夜の灯り（#964）、丸板の標識の白の灯り（#1028・#1727）
    "objects/station/ports/quay.png": (0x7497BD, 0x88ABD3, 0x9CBEE9, 0xC6B408, 0xD9CB0A, 0xC9C9C9, 0x57656F, 0x4D4D4D),  # 上屋の屋根の会社の色1 と下の帯の色2（#849）、荷役口の上と柱の頭の灯の夜の灯り（#964）、倉庫の窓（#1210）
    "objects/station/ports/quay_brick_cursor.png": (0x244B67, 0x395E7C, 0x4C7191, 0x8E6F04, 0xB49D07, 0xC9C9C9, 0x57656F, 0x4D4D4D),  # 同上（暗い段の会社の色）
    "objects/station/ports/quay_busy.png": (0x7497BD, 0x88ABD3, 0x9CBEE9, 0xC6B408, 0xD9CB0A, 0xC9C9C9, 0x57656F, 0x4D4D4D),  # 岸壁に部品を足した絵（#1258）
    "objects/station/ports/quay_crane.png": (0x4D4D4D, 0x57656F),  # 岸壁のクレーンの小屋の窓の夜の灯り（#1393）
    "objects/station/ports/quay_crane_cursor.png": (0x4D4D4D, 0x57656F),  # 同上
    "objects/station/ports/quay_crane_glow.png": (0x4D4D4D,),  # 同上
    "objects/station/ports/quay_moor.png": (0xC9C9C9,),  # 柱の頭の灯の夜の灯り（#1289。quay.py の灯と同じ）
    "objects/station/ports/canal_wharf.png": (0x7497BD, 0x88ABD3, 0x9CBEE9, 0xC6B408, 0xD9CB0A, 0x57656F, 0xC9C9C9, 0xB3B3B3),  # 小屋の屋根の会社の色1 と下の帯の色2（#849）、小屋の窓の夜の灯り（#964）、丸板の標識の白の灯り（#1028・#1727）
    "objects/station/ports/canal_wharf_brick.png": (0x7497BD, 0x88ABD3, 0x9CBEE9, 0x57656F, 0x4D4D4D),  # 破風と軒の縁の帯の会社の色1、小屋の窓と灯籠の夜の灯り（#1725）
    "objects/station/ports/large_berth.png": (0x7497BD, 0x88ABD3, 0x9CBEE9, 0xC6B408, 0xD9CB0A, 0xECE20B),  # 船が着く縁の帯の会社の色1 と係船柱の頭の色2（#849）
    "objects/station/ports/large_berth_busy.png": (0x7497BD, 0x88ABD3, 0x9CBEE9, 0xC6B408, 0xD9CB0A, 0xECE20B),  # 大型船の船着き場に部品を足した絵（#1258）
    "objects/station/ports/large_jetty.png": (0x7497BD, 0x88ABD3, 0x9CBEE9, 0xC6B408, 0xD9CB0A, 0xECE20B, 0xC9C9C9),  # 船が着く縁の帯の会社の色1 と係船柱の頭の色2（#849）、照明の灯具の夜の灯り（#964）
    "objects/station/rail_stops/train_station.png": _RAIL_STOP + (0xC9C9C9,),  # 名板の文字・街灯の頭の夜の灯り（#964）
    "objects/station/rail_stops/freight_station.png": _RAIL_STOP + (0xC9C9C9, 0x57656F),  # 名板の文字・街灯の頭と、倉庫の窓の夜の灯り（#964）
    "objects/station/rail_stops/train_station_elev.png": _RAIL_STOP + (0xC9C9C9,),  # 名板の文字の夜の灯り（高架の標準軌は街灯も窓も無い。#964）
    "objects/station/rail_stops/freight_station_elev.png": _RAIL_STOP + (0xC9C9C9,),  # 名板の文字の夜の灯り（高架の標準軌は街灯も窓も無い。#964）
    "objects/station/monorail_stops/monorail_station.png": _RAIL_STOP + (0xC9C9C9,),  # 名板の文字・街灯の頭の夜の灯り（#964）
    "objects/station/monorail_stops/monorail_station_elev.png": _RAIL_STOP + (0xC9C9C9,),  # 名板の文字・街灯の頭の夜の灯り（#964）
    "objects/station/monorail_stops/monorail_freight_station.png": _RAIL_STOP + (0x4D4D4D, 0x57656F, 0xC9C9C9),  # クレーンの主げた・小屋の屋根の縁の会社の色1、運転室の帯・名板の色2、窓・作業灯・街灯・名板の文字の夜の灯り（#1114）
    "objects/station/narrow_stops/narrow_train_station.png": _RAIL_STOP + (0xC9C9C9,),  # 名板の文字・街灯の頭の夜の灯り（#964）
    "objects/station/narrow_stops/narrow_freight_station.png": _RAIL_STOP + (0xC9C9C9, 0x57656F),  # 名板の文字・街灯の頭と、倉庫の窓の夜の灯り（#964）
    "objects/station/wide_stops/wide_train_station.png": _RAIL_STOP + (0xC9C9C9,),  # 名板の文字・街灯の頭の夜の灯り（#964）
    "objects/station/wide_stops/wide_freight_station.png": _RAIL_STOP + (0xC9C9C9, 0x57656F),  # 名板の文字・街灯の頭と、倉庫の窓の夜の灯り（#964）
    # 屋根の縁の帯の会社の色1（上面は段 6、見える 2 辺の側面は段 5・4。屋根の面は灰。#1011）
    "objects/station/rail_stops/train_station_terminus.png": _RAIL_STOP + (0x4D4D4D, 0x57656F, 0xC9C9C9, 0xFF211D),  # 改札の小屋の窓・名板・時計・街灯・車止めの灯の夜の灯り（#1086）
    "objects/station/rail_stops/train_station_both.png": _RAIL_STOP + (0xC9C9C9,),  # 名板の文字・街灯の頭の夜の灯り（#1086）
    "objects/station/rail_stops/train_station_open.png": _RAIL_STOP + (0xC9C9C9,),  # 名板の文字・街灯の頭の夜の灯り（#1303）
    "objects/station/rail_stops/train_station_open_both.png": _RAIL_STOP + (0xC9C9C9,),  # 名板の文字・街灯の頭の夜の灯り（#1303）
    "objects/station/rail_stops/train_station_wait.png": _RAIL_STOP + (0x4D4D4D, 0x57656F, 0xC9C9C9,),  # 待合室の窓・名板・街灯の夜の灯り（#1303）
    "objects/station/rail_stops/train_station_wait_both.png": _RAIL_STOP + (0x4D4D4D, 0x57656F, 0xC9C9C9,),  # 待合室の窓・名板・街灯の夜の灯り（#1303）
    "objects/station/narrow_stops/narrow_train_station_open.png": _RAIL_STOP + (0xC9C9C9,),  # 名板の文字・街灯の頭の夜の灯り（#1381）
    "objects/station/narrow_stops/narrow_train_station_open_both.png": _RAIL_STOP + (0xC9C9C9,),  # 名板の文字・街灯の頭の夜の灯り（#1381）
    "objects/station/narrow_stops/narrow_train_station_wait.png": _RAIL_STOP + (0x4D4D4D, 0x57656F, 0xC9C9C9,),  # 待合室の窓・名板・街灯の夜の灯り（#1381）
    "objects/station/narrow_stops/narrow_train_station_wait_both.png": _RAIL_STOP + (0x4D4D4D, 0x57656F, 0xC9C9C9,),  # 待合室の窓・名板・街灯の夜の灯り（#1381）
    "objects/station/wide_stops/wide_train_station_open.png": _RAIL_STOP + (0xC9C9C9,),  # 名板の文字・街灯の頭の夜の灯り（#1381）
    "objects/station/wide_stops/wide_train_station_open_both.png": _RAIL_STOP + (0xC9C9C9,),  # 名板の文字・街灯の頭の夜の灯り（#1381）
    "objects/station/wide_stops/wide_train_station_wait.png": _RAIL_STOP + (0x4D4D4D, 0x57656F, 0xC9C9C9,),  # 待合室の窓・名板・街灯の夜の灯り（#1381）
    "objects/station/wide_stops/wide_train_station_wait_both.png": _RAIL_STOP + (0x4D4D4D, 0x57656F, 0xC9C9C9,),  # 待合室の窓・名板・街灯の夜の灯り（#1381）
    "objects/station/rail_stops/train_station_bridge.png": _RAIL_STOP + (0x4D4D4D, 0x57656F, 0xC9C9C9),  # 橋の窓・名板・街灯の夜の灯り（#1086）
    "objects/station/rail_stops/train_station_bridge_side.png": _RAIL_STOP + (0x4D4D4D, 0x57656F, 0xC9C9C9),  # 片側ホームの跨線橋の駅（#1505）
    "objects/station/narrow_stops/narrow_train_station_terminus.png": _RAIL_STOP + (0x4D4D4D, 0x57656F, 0xC9C9C9, 0xFF211D),  # 改札の小屋の窓・名板・時計・街灯・車止めの灯の夜の灯り（#1086）
    "objects/station/narrow_stops/narrow_train_station_both.png": _RAIL_STOP + (0xC9C9C9,),  # 名板の文字・街灯の頭の夜の灯り（#1086）
    "objects/station/narrow_stops/narrow_train_station_bridge.png": _RAIL_STOP + (0x4D4D4D, 0x57656F, 0xC9C9C9),  # 橋の窓・名板・街灯の夜の灯り（#1086）
    "objects/station/narrow_stops/narrow_train_station_bridge_side.png": _RAIL_STOP + (0x4D4D4D, 0x57656F, 0xC9C9C9),  # 片側ホームの跨線橋の駅（#1505）
    "objects/station/wide_stops/wide_train_station_terminus.png": _RAIL_STOP + (0x4D4D4D, 0x57656F, 0xC9C9C9, 0xFF211D),  # 改札の小屋の窓・名板・時計・街灯・車止めの灯の夜の灯り（#1086）
    "objects/station/wide_stops/wide_train_station_both.png": _RAIL_STOP + (0xC9C9C9,),  # 名板の文字・街灯の頭の夜の灯り（#1086）
    "objects/station/wide_stops/wide_train_station_bridge.png": _RAIL_STOP + (0x4D4D4D, 0x57656F, 0xC9C9C9),  # 橋の窓・名板・街灯の夜の灯り（#1086）
    "objects/station/wide_stops/wide_train_station_bridge_side.png": _RAIL_STOP + (0x4D4D4D, 0x57656F, 0xC9C9C9),  # 片側ホームの跨線橋の駅（#1505）
    "objects/station/station_houses/station_house_small.png": (0x4D4D4D, 0x57656F, 0x7497BD, 0x88ABD3, 0x9CBEE9, 0xC1B1D1, 0xC6B408, 0xC9C9C9, 0xD9CB0A, 0xECE20B),  # 庇と屋根の縁の会社の色1・名板の色2、窓・時計の夜の灯り（#1086）
    "objects/station/station_houses/station_house_large.png": (0x4D4D4D, 0x57656F, 0x7497BD, 0x88ABD3, 0x9CBEE9, 0xC1B1D1, 0xC6B408, 0xC9C9C9, 0xD9CB0A, 0xECE20B),  # 庇と屋根の縁の会社の色1・名板の色2、窓・時計の夜の灯り（#1086）
    "objects/station/station_houses/station_shelter.png": (0x4D4D4D, 0x57656F),  # 中の灯りの夜の色（#1489）
    # 階段のカーソルの 0x9B9B9B はシートに無く、地面の印と重ねるときに出る数画素
    "objects/station/station_stairs/monorail_station_stairs_beam.png": (0x4D4D4D, 0x57656F, 0x7497BD, 0x88ABD3, 0x9CBEE9, 0xC9C9C9),  # 会社の色1の縁と案内板の枠、窓と街灯の灯り（#1693）
    "objects/station/station_stairs/monorail_station_stairs_beam_cursor.png": (0x9B9B9B, 0x88ABD3, 0x9CBEE9, 0xC9C9C9),  # 会社の色1の縁と案内板の枠、窓と街灯の灯り（#1693）
    "objects/station/station_stairs/monorail_station_stairs_deck.png": (0x4D4D4D, 0x57656F, 0x7497BD, 0x88ABD3, 0x9CBEE9, 0xC9C9C9),  # 会社の色1の縁と案内板の枠、窓と街灯の灯り（#1693）
    "objects/station/station_stairs/monorail_station_stairs_deck_cursor.png": (0x9B9B9B, 0x7497BD, 0x88ABD3, 0x9CBEE9, 0xC9C9C9),  # 会社の色1の縁と案内板の枠、窓と街灯の灯り（#1693）
    "objects/station/station_stairs/station_stairs.png": (0x4D4D4D, 0x57656F, 0x7497BD, 0x88ABD3, 0x9CBEE9, 0xC9C9C9),  # 会社の色1の縁と案内板の枠、窓と街灯の灯り（#1693）
    "objects/station/station_stairs/station_stairs_cursor.png": (0x9B9B9B, 0x7497BD, 0x88ABD3, 0x9CBEE9, 0xC9C9C9),  # 会社の色1の縁と案内板の枠、窓と街灯の灯り（#1693）
    "objects/station/station_stairs/station_stairs_old.png": (0x4D4D4D, 0x57656F, 0x7497BD, 0x88ABD3, 0x9CBEE9, 0xC9C9C9),  # 会社の色1の縁と案内板の枠、窓と街灯の灯り（#1693）
    "objects/station/station_stairs/station_stairs_old_cursor.png": (0x9B9B9B, 0x7497BD, 0x88ABD3, 0x9CBEE9, 0xC9C9C9),  # 会社の色1の縁と案内板の枠、窓と街灯の灯り（#1693）
    "objects/station/station_stairs/station_stairs_elevator.png": (0x4D4D4D, 0x57656F, 0x7497BD, 0x88ABD3, 0x9CBEE9, 0xC9C9C9),  # 会社の色1の縁と案内板の枠、窓と街灯の灯り（#1693）
    "objects/station/station_stairs/station_stairs_elevator_cursor.png": (0x9B9B9B, 0x7497BD, 0x88ABD3, 0x9CBEE9, 0xC9C9C9),  # 会社の色1の縁と案内板の枠、窓と街灯の灯り（#1693）
    "objects/station/station_plaza/station_plaza_lamp.png": (0x4D4D4D, 0xC9C9C9),  # 街灯の灯り
    "objects/station/station_plaza/station_plaza_lamp_cursor.png": (0xC9C9C9,),  # 街灯の灯り
    "objects/station/station_plaza/station_plaza_flowerbed_cursor.png": (0x9B9B9B, 0xC9C9C9),  # 足元灯の頭と、足元の光を重ねて出る色（#1421）
    "objects/station/station_plaza/station_plaza_planter_cursor.png": (0xC9C9C9,),  # 足元灯の頭（#1421）
    "objects/station/station_plaza/station_plaza_benches_cursor.png": (0xC9C9C9,),  # 足元灯の頭（#1421）
    "objects/station/station_plaza/station_plaza_flowerbed.png": (0x4D4D4D, 0xC9C9C9),  # 足元灯（#1421）
    "objects/station/station_plaza/station_plaza_planter.png": (0x4D4D4D, 0xC9C9C9),  # 足元灯（#1421）
    "objects/station/station_plaza/station_plaza_benches.png": (0x4D4D4D, 0xC9C9C9),  # 足元灯（#1421）
    "objects/station/seawall/seawall_fence.png": (0x4D4D4D, 0xC9C9C9),  # 護岸の散歩道の灯り（#1392）
    "objects/station/seawall/seawall_fence_cursor.png": (0x9B9B9B, 0xC9C9C9),  # 同上（足元の光を重ねて出る色）
    "objects/station/cargo_yard/cargo_yard_crane.png": (0x4D4D4D, 0x57656F),  # 荷役クレーンの小屋の窓の夜の灯り（#1393）
    "objects/station/cargo_yard/cargo_yard_crane_cursor.png": (0x4D4D4D, 0x57656F, 0x9B9B9B),  # 同上
    "objects/station/cargo_yard/cargo_yard_lamp.png": (0x4D4D4D, 0xC9C9C9),  # 荷さばき場の灯り（#1391）
    "objects/station/cargo_yard/cargo_yard_lamp_cursor.png": (0x9B9B9B, 0xC9C9C9),  # 灯の頭と、足元の光を重ねて出る色（#1391）
    "objects/station/rail_stops/train_station_wood.png": _RAIL_OLD + (0xC9C9C9,),  # 木造の駅（#1520）。名板の文字・街灯などの夜の灯り
    "objects/station/rail_stops/train_station_both_wood.png": _RAIL_OLD + (0xC9C9C9,),  # 木造の両側の駅（#1520）。名板の文字・街灯などの夜の灯り
    "objects/station/rail_stops/train_station_terminus_wood.png": _RAIL_OLD + (0x4D4D4D, 0x57656F, 0xC9C9C9, 0xFF211D),  # 木造の行き止まりの駅（#1520）。名板の文字・街灯などの夜の灯り
    "objects/station/rail_stops/freight_station_brick.png": _RAIL_OLD + (0x4D4D4D, 0x57656F, 0xC9C9C9),  # れんがの貨物の駅（#1520）。名板の文字・街灯などの夜の灯り
    "objects/station/narrow_stops/narrow_train_station_wood.png": _RAIL_OLD + (0xC9C9C9,),  # 木造の駅（#1520）。名板の文字・街灯などの夜の灯り
    "objects/station/narrow_stops/narrow_train_station_both_wood.png": _RAIL_OLD + (0xC9C9C9,),  # 木造の両側の駅（#1520）。名板の文字・街灯などの夜の灯り
    "objects/station/narrow_stops/narrow_train_station_terminus_wood.png": _RAIL_OLD + (0x4D4D4D, 0x57656F, 0xC9C9C9, 0xFF211D),  # 木造の行き止まりの駅（#1520）。名板の文字・街灯などの夜の灯り
    "objects/station/narrow_stops/narrow_freight_station_brick.png": _RAIL_OLD + (0x4D4D4D, 0x57656F, 0xC9C9C9),  # れんがの貨物の駅（#1520）。名板の文字・街灯などの夜の灯り
    "objects/station/wide_stops/wide_train_station_wood.png": _RAIL_OLD + (0xC9C9C9,),  # 木造の駅（#1520）。名板の文字・街灯などの夜の灯り
    "objects/station/wide_stops/wide_train_station_both_wood.png": _RAIL_OLD + (0xC9C9C9,),  # 木造の両側の駅（#1520）。名板の文字・街灯などの夜の灯り
    "objects/station/wide_stops/wide_train_station_terminus_wood.png": _RAIL_OLD + (0x4D4D4D, 0x57656F, 0xC9C9C9, 0xFF211D),  # 木造の行き止まりの駅（#1520）。名板の文字・街灯などの夜の灯り
    "objects/station/wide_stops/wide_freight_station_brick.png": _RAIL_OLD + (0x4D4D4D, 0x57656F, 0xC9C9C9),  # れんがの貨物の駅（#1520）。名板の文字・街灯などの夜の灯り
    "objects/station/rail_stops/train_station_open_wood.png": (0xC6B408, 0xD9CB0A, 0xC9C9C9),  # 木造の屋根の無いホームの駅（#1524）。名板の文字・街灯などの夜の灯り
    "objects/station/rail_stops/train_station_open_both_wood.png": (0xC6B408, 0xD9CB0A, 0xC9C9C9),  # 木造の屋根の無いホームの駅（#1524）。名板の文字・街灯などの夜の灯り
    "objects/station/rail_stops/train_station_wait_wood.png": _RAIL_OLD + (0x4D4D4D, 0x57656F, 0xC9C9C9,),  # 木造の待合室のあるホームの駅（#1524）。待合室の窓・名板・街灯の夜の灯り
    "objects/station/rail_stops/train_station_wait_both_wood.png": _RAIL_OLD + (0x4D4D4D, 0x57656F, 0xC9C9C9,),  # 木造の待合室のあるホームの駅（#1524）。待合室の窓・名板・街灯の夜の灯り
    "objects/station/narrow_stops/narrow_train_station_open_wood.png": (0xC6B408, 0xD9CB0A, 0xC9C9C9),  # 木造の屋根の無いホームの駅（#1524）。名板の文字・街灯などの夜の灯り
    "objects/station/narrow_stops/narrow_train_station_open_both_wood.png": (0xC6B408, 0xD9CB0A, 0xC9C9C9),  # 木造の屋根の無いホームの駅（#1524）。名板の文字・街灯などの夜の灯り
    "objects/station/narrow_stops/narrow_train_station_wait_wood.png": _RAIL_OLD + (0x4D4D4D, 0x57656F, 0xC9C9C9,),  # 木造の待合室のあるホームの駅（#1524）。待合室の窓・名板・街灯の夜の灯り
    "objects/station/narrow_stops/narrow_train_station_wait_both_wood.png": _RAIL_OLD + (0x4D4D4D, 0x57656F, 0xC9C9C9,),  # 木造の待合室のあるホームの駅（#1524）。待合室の窓・名板・街灯の夜の灯り
    "objects/station/wide_stops/wide_train_station_open_wood.png": (0xC6B408, 0xD9CB0A, 0xC9C9C9),  # 木造の屋根の無いホームの駅（#1524）。名板の文字・街灯などの夜の灯り
    "objects/station/wide_stops/wide_train_station_open_both_wood.png": (0xC6B408, 0xD9CB0A, 0xC9C9C9),  # 木造の屋根の無いホームの駅（#1524）。名板の文字・街灯などの夜の灯り
    "objects/station/wide_stops/wide_train_station_wait_wood.png": _RAIL_OLD + (0x4D4D4D, 0x57656F, 0xC9C9C9,),  # 木造の待合室のあるホームの駅（#1524）。待合室の窓・名板・街灯の夜の灯り
    "objects/station/wide_stops/wide_train_station_wait_both_wood.png": _RAIL_OLD + (0x4D4D4D, 0x57656F, 0xC9C9C9,),  # 木造の待合室のあるホームの駅（#1524）。待合室の窓・名板・街灯の夜の灯り
    "objects/station/road_stops/bus_stop_wood.png": _STOP_ROOF + (0xC9C9C9, 0xB3B3B3, 0x57656F, 0x4D4D4D),  # 木造のバス停（#1476）。今のバス停と同じ夜の灯り
    "objects/station/road_stops/bus_stop_both_wood.png": _STOP_ROOF + (0xC9C9C9, 0xB3B3B3, 0x57656F, 0x4D4D4D),  # 同上の升を組んだ物
    "objects/station/road_stops/truck_stop_brick.png": _STOP_ROOF + (0x57656F, 0x4D4D4D),  # れんがの荷役所の窓と標識の灯籠の夜の灯り（#1476）
    "objects/station/tram_stops/tram_stop_wood.png": _STOP_ROOF + (0xC9C9C9, 0xB3B3B3, 0x57656F, 0x4D4D4D),  # 木造の路面電車の停留所（#1476）
    "objects/station/tram_stops/tram_stop_both_wood.png": _STOP_ROOF + (0xC9C9C9, 0xB3B3B3, 0x57656F, 0x4D4D4D),  # 同上の升を組んだ物
    "objects/station/ports/quay_brick.png": (0x244B67, 0x395E7C, 0x4C7191, 0x8E6F04, 0xB49D07, 0xC9C9C9, 0x57656F, 0x4D4D4D),  # れんがの上屋の屋根の会社の色1 と帯の色2、夜の灯り（#1476）
    "objects/station/road_stops/bus_stop_wood_glow.png": (0x4D4D4D,),  # 床の灯り（#1476）
    "objects/station/tram_stops/tram_stop_wood_glow.png": (0x4D4D4D,),  # 床の灯り（#1476）
    "objects/station/ports/quay_brick_glow.png": (0x4D4D4D,),  # 床の灯り（#1476）
    "objects/station/road_stops/bus_stop_both.png": _STOP_ROOF + (0xC9C9C9, 0xB3B3B3),  # バス停の升を組んだ物（#1319）
    "objects/station/road_stops/bus_stop.png": _STOP_ROOF + (0xC9C9C9, 0xB3B3B3),  # 標識の板の白の夜の灯り（#964。赤い印は光らない。#1727）
    "objects/station/road_stops/truck_stop.png": _STOP_ROOF + (0x57656F,),  # 事務所の戸のガラスの夜の灯り（#964）
    "objects/station/tram_stops/tram_stop_both.png": _STOP_ROOF + (0xC9C9C9, 0xB3B3B3),  # 路面電車の停留所の升を組んだ物（#1320）
    "objects/station/tram_stops/tram_stop.png": _STOP_ROOF + (0xC9C9C9, 0xB3B3B3),  # 標識の板の白の夜の灯り（#964。緑の印は光らない。#1727）
    "objects/citycar/citycars/small.png": (0xC9C9C9, 0xFF211D),  # 夜の前照灯・尾灯（tools/lights.py。#963）
    "objects/citycar/citycars/sedan.png": (0xC9C9C9, 0xFF211D),  # 夜の前照灯・尾灯（tools/lights.py。#963）
    "objects/citycar/citycars/large.png": (0xC9C9C9, 0xFF211D),  # 夜の前照灯・尾灯（tools/lights.py。#963）
    "objects/citycar/citycars/compact_1960.png": (0xC9C9C9, 0xFF211D),  # 夜の前照灯・尾灯（tools/lights.py。#963）
    "objects/citycar/citycars/sedan_1960.png": (0xC9C9C9, 0xFF211D),  # 夜の前照灯・尾灯（tools/lights.py。#963）
    "objects/citycar/citycars/wagon_1960.png": (0xC9C9C9, 0xFF211D),  # 夜の前照灯・尾灯（tools/lights.py。#963）
    "objects/citycar/citycars/hatchback_1990.png": (0xC9C9C9, 0xFF211D),  # 夜の前照灯・尾灯（tools/lights.py。#963）
    "objects/citycar/citycars/sedan_1990.png": (0xC9C9C9, 0xFF211D),  # 夜の前照灯・尾灯（tools/lights.py。#963）
    "objects/citycar/citycars/minivan_1990.png": (0xC9C9C9, 0xFF211D),  # 夜の前照灯・尾灯（tools/lights.py。#963）
    "objects/citycar/citycars/tall_2015.png": (0xC9C9C9, 0xFF211D),  # 夜の前照灯・尾灯（tools/lights.py。#963）
    "objects/citycar/citycars/suv_2015.png": (0xC9C9C9, 0xFF211D),  # 夜の前照灯・尾灯（tools/lights.py。#963）
    "objects/citycar/citycars/electric_2015.png": (0xC9C9C9, 0xFF211D),  # 夜の前照灯・尾灯（tools/lights.py。#963）
    "objects/vehicle/road/bus/bus.png": (0x4D4D4D, 0x57656F, 0x6084A7, 0x7497BD, 0x88ABD3, 0xC9C9C9, 0xFF211D),  # 窓の下の会社の色（窓から上は淡い灰。#821）、夜の窓・前照灯・尾灯（#963）
    "objects/vehicle/road/bus_1930/bus_1930.png": (0x4D4D4D, 0x57656F, 0x6084A7, 0x7497BD, 0x88ABD3, 0xC9C9C9, 0xFF211D),  # ボンネット型。窓の下の会社の色、夜の窓・前照灯・尾灯（#1290）
    "objects/vehicle/road/city_bus/city_bus.png": (0x4D4D4D, 0x57656F, 0x6084A7, 0x7497BD, 0x88ABD3, 0xC9C9C9, 0xFF211D),  # 窓の下の会社の色（#821）と、夜の窓・前照灯・尾灯（#938）
    "objects/vehicle/road/coal_truck/coal_truck.png": (0x4C7191, 0x6084A7, 0x7497BD, 0x88ABD3, 0x9CBEE9, 0xC9C9C9, 0xFF211D),  # 運転台の会社の色（戸は 2 段下。荷台・積み荷は塗らない。#821）、夜の前照灯・尾灯（#963）
    "objects/vehicle/road/coal_truck_1930/coal_truck_1930.png": (0x4C7191, 0x6084A7, 0x7497BD, 0x88ABD3, 0x9CBEE9, 0xC9C9C9, 0xFF211D),  # ボンネット型。運転台と鼻の会社の色（戸は 2 段下）、夜の前照灯・尾灯（#1290）
    "objects/vehicle/road/oil_truck/oil_truck.png": (0x4C7191, 0x6084A7, 0x7497BD, 0x88ABD3, 0x9CBEE9, 0xC9C9C9, 0xFF211D),  # 運転台の会社の色（戸は 2 段下）、夜の前照灯・尾灯（#1087）
    "objects/vehicle/road/steel_truck/steel_truck.png": (0x4C7191, 0x6084A7, 0x7497BD, 0x88ABD3, 0x9CBEE9, 0xC9C9C9, 0xFF211D),  # 運転台の会社の色（戸は 2 段下）、夜の前照灯・尾灯（#1185）
    "objects/vehicle/road/steel_truck_1930/steel_truck_1930.png": (0x395E7C, 0x4C7191, 0x6084A7, 0x7497BD, 0x88ABD3, 0x9CBEE9, 0xC9C9C9, 0xFF211D),  # ボンネット型。運転台と鼻の会社の色（戸は 2 段下）、夜の前照灯・尾灯（#1290）
    "objects/vehicle/road/horse_omnibus/horse_omnibus.png": (0x4D4D4D, 0x57656F, 0x6084A7, 0x7497BD, 0x88ABD3, 0xFF211D),  # 窓の下の会社の色、夜の客室の窓と後ろの灯り（#1410）
    "objects/vehicle/road/horse_wagon/horse_wagon.png": (0x4D4D4D, 0x57656F, 0x6084A7, 0x7497BD, 0x88ABD3, 0xFF211D),  # 荷台の側板の会社の色、夜のランタン（#1410）
    "objects/vehicle/road/horse_goods_wagon/horse_goods_wagon.png": (0x4D4D4D, 0x57656F, 0x6084A7, 0x7497BD, 0x88ABD3, 0xFF211D),  # 荷台の会社の色、夜のランタンと後ろの灯り（#1456）
    "objects/vehicle/road/horse_log_wagon/horse_log_wagon.png": (0x4D4D4D, 0x57656F, 0x6084A7, 0x7497BD, 0x88ABD3, 0xFF211D),  # 荷台の会社の色、夜のランタンと後ろの灯り（#1456）
    "objects/vehicle/road/horse_steel_wagon/horse_steel_wagon.png": (0x4D4D4D, 0x57656F, 0x6084A7, 0x7497BD, 0x88ABD3, 0xFF211D),  # 荷台の会社の色、夜のランタンと後ろの灯り（#1456）
    "objects/vehicle/road/log_truck/log_truck.png": (0x4C7191, 0x6084A7, 0x7497BD, 0x88ABD3, 0x9CBEE9, 0xC9C9C9, 0xFF211D),  # 運転台の会社の色（戸は 2 段下。荷台・積み荷は塗らない。#821）、夜の前照灯・尾灯（#963）
    "objects/vehicle/road/log_truck_1930/log_truck_1930.png": (0x395E7C, 0x4C7191, 0x6084A7, 0x7497BD, 0x88ABD3, 0x9CBEE9, 0xC9C9C9, 0xFF211D),  # ボンネット型。運転台と鼻の会社の色（戸は 2 段下）、夜の前照灯・尾灯（#1290）
    "objects/vehicle/road/furniture_truck/furniture_truck.png": (0x4C7191, 0x6084A7, 0x7497BD, 0x88ABD3, 0x9CBEE9, 0xC9C9C9, 0xFF211D),  # 運転台の会社の色（戸は 2 段下。荷台・積み荷は塗らない。#821）、夜の前照灯・尾灯（#963）
    "objects/vehicle/road/furniture_truck_1930/furniture_truck_1930.png": (0x395E7C, 0x4C7191, 0x6084A7, 0x7497BD, 0x88ABD3, 0x9CBEE9, 0xC9C9C9, 0xFF211D),  # ボンネット型。運転台と鼻の会社の色（戸は 2 段下）、夜の前照灯・尾灯（#1290）
    "objects/vehicle/road/coal_truck_2/coal_truck_2.png": (0x395E7C, 0x4C7191, 0x6084A7, 0x7497BD, 0x88ABD3, 0x9CBEE9, 0xC9C9C9, 0xFF211D),  # 2 代目のトラック: 運転台の会社の色（丸い面の段。戸の線は 2 段下。#1088）、夜の前照灯・尾灯
    "objects/vehicle/road/log_truck_2/log_truck_2.png": (0x395E7C, 0x4C7191, 0x6084A7, 0x7497BD, 0x88ABD3, 0x9CBEE9, 0xC9C9C9, 0xFF211D),  # 2 代目のトラック: 運転台の会社の色（丸い面の段。戸の線は 2 段下。#1088）、夜の前照灯・尾灯
    "objects/vehicle/road/furniture_truck_2/furniture_truck_2.png": (0x395E7C, 0x4C7191, 0x6084A7, 0x7497BD, 0x88ABD3, 0x9CBEE9, 0xC9C9C9, 0xFF211D),  # 2 代目のトラック: 運転台の会社の色（丸い面の段。戸の線は 2 段下。#1088）、夜の前照灯・尾灯
    "objects/vehicle/road/coal_truck_3/coal_truck_3.png": (0x4C7191, 0x6084A7, 0x7497BD, 0x88ABD3, 0x9CBEE9, 0xC9C9C9, 0xFF211D),  # 3 代目のトラック: 運転台と風よけの会社の色、夜の前照灯・尾灯（#1775）
    "objects/vehicle/road/log_truck_3/log_truck_3.png": (0x4C7191, 0x6084A7, 0x7497BD, 0x88ABD3, 0x9CBEE9, 0xC9C9C9, 0xFF211D),  # 3 代目のトラック: 運転台と風よけの会社の色、夜の前照灯・尾灯（#1775）
    "objects/vehicle/road/furniture_truck_3/furniture_truck_3.png": (0x4C7191, 0x6084A7, 0x7497BD, 0x88ABD3, 0x9CBEE9, 0xC9C9C9, 0xFF211D),  # 3 代目のトラック: 運転台と風よけの会社の色、夜の前照灯・尾灯（#1775）
    "objects/vehicle/road/road_oil_truck_1995/road_oil_truck_1995.png": (0x4C7191, 0x6084A7, 0x7497BD, 0x88ABD3, 0x9CBEE9, 0xC9C9C9, 0xFF211D),  # タンクローリー 2 形: 運転台と風よけの会社の色、夜の前照灯・尾灯（#1775）
    "objects/vehicle/road/road_steel_truck_1995/road_steel_truck_1995.png": (0x4C7191, 0x6084A7, 0x7497BD, 0x88ABD3, 0x9CBEE9, 0xC9C9C9, 0xFF211D),  # 鋼材トラック 2 形: 運転台と風よけの会社の色、夜の前照灯・尾灯（#1775）
    "objects/vehicle/road/road_coal_truck_2040/road_coal_truck_2040.png": (0x6084A7, 0x7497BD, 0x88ABD3, 0x9CBEE9, 0xC9C9C9, 0xFF211D),  # 無人運転のトラック: 前後の端と荷台の縁が会社の色1、前照灯と尾灯
    "objects/vehicle/road/road_furniture_truck_2040/road_furniture_truck_2040.png": (0x6084A7, 0x7497BD, 0x88ABD3, 0x9CBEE9, 0xC9C9C9, 0xFF211D),  # 無人運転のトラック: 前後の端と荷台の縁が会社の色1、前照灯と尾灯
    "objects/vehicle/road/mail_truck/mail_truck.png": (0x4C7191, 0x6084A7, 0x7497BD, 0x88ABD3, 0x9CBEE9, 0x8E6F04, 0xA18605, 0xB49D07, 0xC6B408, 0xC9C9C9, 0xFF211D),  # 運転台と帯は会社の色1、箱の車体は会社の色2（決まりより 1 段下。#821・#1012）、夜の前照灯・尾灯（#963）
    "objects/vehicle/road/horse_mail/horse_mail.png": (0x4D4D4D, 0x57656F, 0x6084A7, 0x7497BD, 0x88ABD3, 0xA18605, 0xB49D07, 0xFF211D),  # 色1 の帯・色2 の荷室、ランタンと後ろの灯り（#1456）
    "objects/vehicle/road/mail_truck_1930/mail_truck_1930.png": (0x4C7191, 0x6084A7, 0x7497BD, 0x88ABD3, 0x9CBEE9, 0xA18605, 0xB49D07, 0xC6B408, 0xC9C9C9, 0xFF211D),  # 郵便のトラックと同じ色（#1456）
    "objects/vehicle/road/post_truck/post_truck.png": (0x6084A7, 0x7497BD, 0x88ABD3, 0x9CBEE9, 0x8E6F04, 0xA18605, 0xB49D07, 0xC6B408, 0xC9C9C9, 0xFF211D),  # 運転台と帯は会社の色1、箱の車体は会社の色2（決まりより 1 段下。#821・#1012。後ろの扉の線はさらに 1 段下。#1243）、夜の前照灯・尾灯（#963）
    "objects/vehicle/road/lowfloor_bus/lowfloor_bus.png": (0x4D4D4D, 0x57656F, 0x6084A7, 0x7497BD, 0x88ABD3, 0xC9C9C9, 0xFF211D),  # 低床バス: 窓の下の会社の色と、夜の窓・前照灯・尾灯（#1775）
    "objects/vehicle/road/electric_bus/electric_bus.png": (0x4D4D4D, 0x6084A7, 0x7497BD, 0x88ABD3, 0xC9C9C9, 0xFF211D),  # 電気バス: 窓の下の会社の色と、夜の窓・前照灯・尾灯（#1775）
    "objects/vehicle/road/post_truck_2/post_truck_2.png": (0x6084A7, 0x7497BD, 0x88ABD3, 0x8E6F04, 0x9CBEE9, 0xA18605, 0xB49D07, 0xC6B408, 0xC9C9C9, 0xFF211D),  # 郵便バン 2 形: 会社の色1・2 と、夜の前照灯・尾灯（#1775）
    "objects/vehicle/rail/emu/emu.png": (0x395E7C, 0x4C7191, 0x4D4D4D, 0x6084A7, 0x7497BD, 0x88ABD3, 0xC9C9C9, 0xFF211D),  # 車体の会社の色（戸・機器の面は下の段。#814）と、夜の窓・前照灯・尾灯（#963）
    "objects/vehicle/rail/emu_trailer/emu_trailer.png": (0x395E7C, 0x4C7191, 0x4D4D4D, 0x6084A7, 0x7497BD, 0x88ABD3),  # 車体の会社の色（#814）と、夜の窓（#963）
    "objects/vehicle/rail/emu_2/emu_2.png": (0x4C7191, 0x4D4D4D, 0x6084A7, 0x7497BD, 0x88ABD3, 0xC9C9C9, 0xFF211D),  # 車体の会社の色（#814）と、夜の窓・前照灯・尾灯（#963）
    "objects/vehicle/rail/emu_trailer_2/emu_trailer_2.png": (0x4C7191, 0x4D4D4D, 0x57656F, 0x6084A7, 0x7497BD, 0x88ABD3),  # 車体の会社の色（#814）と、夜の窓（#963）
    "objects/vehicle/rail/express_emu_lead/express_emu_lead.png": (0x395E7C, 0x4C7191, 0x4D4D4D, 0x6084A7, 0x7497BD, 0x88ABD3, 0x9CBEE9, 0xC9C9C9),  # 高速の電車の会社の色（#1089）と、夜の窓・前照灯・尾灯（#963）
    "objects/vehicle/rail/express_emu_middle/express_emu_middle.png": (0x395E7C, 0x4C7191, 0x4D4D4D, 0x6084A7, 0x7497BD, 0x88ABD3),  # 高速の電車の会社の色（#1089）と、夜の窓・前照灯・尾灯（#963）
    "objects/vehicle/rail/express_emu_tail/express_emu_tail.png": (0x395E7C, 0x4C7191, 0x4D4D4D, 0x6084A7, 0x7497BD, 0x88ABD3, 0xFF211D),  # 高速の電車の会社の色（#1089）と、夜の窓・前照灯・尾灯（#963）
    "objects/vehicle/rail/super_express_emu_lead/super_express_emu_lead.png": (0x395E7C, 0x4C7191, 0x57656F, 0x6084A7, 0x7497BD, 0x88ABD3, 0x9CBEE9, 0xC9C9C9),  # 超高速の電車の会社の色（#1522）と、夜の窓・前照灯・尾灯（#963）
    "objects/vehicle/rail/super_express_emu_middle/super_express_emu_middle.png": (0x395E7C, 0x4C7191, 0x57656F, 0x6084A7, 0x7497BD, 0x88ABD3),  # 超高速の電車の会社の色（#1522）と、夜の窓・前照灯・尾灯（#963）
    "objects/vehicle/rail/super_express_emu_tail/super_express_emu_tail.png": (0x4C7191, 0x57656F, 0x6084A7, 0x7497BD, 0x88ABD3, 0x9CBEE9, 0xFF211D),  # 超高速の電車の会社の色（#1522）と、夜の窓・前照灯・尾灯（#963）
    "objects/vehicle/tram/lowfloor_tram_front/lowfloor_tram_front.png": (0x4C7191, 0x4D4D4D, 0x6084A7, 0x7497BD, 0x88ABD3, 0x9CBEE9, 0xC9C9C9),  # 低床の路面電車の会社の色（#1089）と、夜の窓・前照灯・尾灯（#963）
    "objects/vehicle/tram/lowfloor_tram_middle/lowfloor_tram_middle.png": (0x4C7191, 0x4D4D4D, 0x6084A7, 0x7497BD, 0x88ABD3),  # 低床の路面電車の会社の色（#1089）と、夜の窓・前照灯・尾灯（#963）
    "objects/vehicle/tram/lowfloor_tram_rear/lowfloor_tram_rear.png": (0x4C7191, 0x4D4D4D, 0x6084A7, 0x7497BD, 0x88ABD3, 0xFF211D),  # 低床の路面電車の会社の色（#1089）と、夜の窓・前照灯・尾灯（#963）
    "objects/vehicle/tram/tram_car_1982_rear/tram_car_1982_rear.png": (0x4C7191, 0x4D4D4D, 0x6084A7, 0x7497BD, 0x88ABD3, 0xFF211D),  # 高床の連結車の会社の色（#1807）と、夜の窓・前照灯・尾灯（#963）
    "objects/vehicle/tram/tram_car_1982_front/tram_car_1982_front.png": (0x4C7191, 0x4D4D4D, 0x6084A7, 0x7497BD, 0x88ABD3, 0x9CBEE9, 0xC9C9C9),  # 高床の連結車の会社の色（#1807）と、夜の窓・前照灯・尾灯（#963）
    "objects/vehicle/tram/tram_battery_rear/tram_battery_rear.png": (0x4D4D4D, 0x6084A7, 0x7497BD, 0x88ABD3, 0xFF211D),  # 電池の路面電車の会社の色（#1807）と、夜の窓・前照灯・尾灯（#963）
    "objects/vehicle/tram/tram_battery_middle/tram_battery_middle.png": (0x4C7191, 0x4D4D4D, 0x6084A7, 0x7497BD, 0x88ABD3),  # 電池の路面電車の会社の色（#1807）と、夜の窓・前照灯・尾灯（#963）
    "objects/vehicle/tram/tram_battery_front/tram_battery_front.png": (0x4D4D4D, 0x6084A7, 0x7497BD, 0x88ABD3, 0x9CBEE9, 0xC9C9C9),  # 電池の路面電車の会社の色（#1807）と、夜の窓・前照灯・尾灯（#963）
    "objects/vehicle/rail/railcar/railcar.png": (0x4C7191, 0x4D4D4D, 0x6084A7, 0x7497BD, 0x88ABD3, 0xC9C9C9, 0xFF211D),  # 車体の会社の色（戸は下の段。#815）と、夜の窓・前照灯・尾灯（#963）
    "objects/vehicle/rail/railcar_trailer/railcar_trailer.png": (0x395E7C, 0x4C7191, 0x4D4D4D, 0x6084A7, 0x7497BD, 0x88ABD3),  # 車体の会社の色（#815）と、夜の窓（#963）
    "objects/vehicle/rail/passenger_coach/passenger_coach.png": (0x395E7C, 0x4C7191, 0x4D4D4D, 0x6084A7, 0x7497BD, 0x88ABD3),  # 車体の会社の色（#815）と、夜の窓（#963）
    "objects/vehicle/wide/railcar/railcar.png": (0x4C7191, 0x4D4D4D, 0x6084A7, 0x7497BD, 0x88ABD3, 0xC9C9C9, 0xFF211D),  # 車体の会社の色（#815）と、夜の窓・前照灯・尾灯（#963）
    "objects/vehicle/narrow/railcar_1980/railcar_1980.png": (0x395E7C, 0x4C7191, 0x4D4D4D, 0x6084A7, 0x7497BD, 0x88ABD3, 0xC9C9C9, 0xFF211D),  # 車体の会社の色と、夜の窓・前照灯・尾灯（#1804）
    "objects/vehicle/narrow/railcar/railcar.png": (0x395E7C, 0x4C7191, 0x4D4D4D, 0x6084A7, 0x7497BD, 0x88ABD3, 0xC9C9C9, 0xFF211D),  # 車体の会社の色（#815）と、夜の窓・前照灯・尾灯（#963）
    "objects/vehicle/rail/railcar_2/railcar_2.png": (0x4C7191, 0x4D4D4D, 0x57656F, 0x6084A7, 0x7497BD, 0x88ABD3, 0xC9C9C9, 0xFF211D),  # 車体の会社の色（戸は下の段。#816）と、夜の窓・前照灯・尾灯（#963）
    "objects/vehicle/rail/railcar_trailer_2/railcar_trailer_2.png": (0x395E7C, 0x4C7191, 0x4D4D4D, 0x57656F, 0x6084A7, 0x7497BD, 0x88ABD3),  # 車体の会社の色（#816）と、夜の窓（#963）
    "objects/vehicle/rail/passenger_coach_2/passenger_coach_2.png": (0x395E7C, 0x4C7191, 0x4D4D4D, 0x6084A7, 0x7497BD, 0x88ABD3),  # 車体の会社の色（#816）と、夜の窓（#963）
    "objects/vehicle/rail/diesel_loco/diesel_loco.png": (0x4C7191, 0x6084A7, 0x7497BD, 0x88ABD3, 0xC9C9C9, 0xFF211D),  # 車体の会社の色（戸・格子は下の段。#818）と、夜の前照灯・尾灯（#963）
    "objects/vehicle/rail/diesel_loco_2/diesel_loco_2.png": (0x395E7C, 0x4C7191, 0x6084A7, 0x7497BD, 0x88ABD3, 0xC9C9C9, 0xFF211D),  # 車体の会社の色（戸・格子は下の段。#818）と、夜の前照灯・尾灯（#963）
    "objects/vehicle/wide/diesel_loco/diesel_loco.png": (0x4C7191, 0x6084A7, 0x7497BD, 0x88ABD3, 0xC9C9C9, 0xFF211D),  # 車体の会社の色（戸・格子は下の段。#818）と、夜の前照灯・尾灯（#963）
    "objects/vehicle/wide/diesel_loco_2/diesel_loco_2.png": (0x395E7C, 0x4C7191, 0x6084A7, 0x7497BD, 0x88ABD3, 0xC9C9C9, 0xFF211D),  # 車体の会社の色（戸・格子は下の段。#818）と、夜の前照灯・尾灯（#963）
    "objects/vehicle/narrow/diesel_loco_1970/diesel_loco_1970.png": (0x395E7C, 0x4C7191, 0x6084A7, 0x7497BD, 0x88ABD3, 0xC9C9C9, 0xFF211D),  # 車体の会社の色と、夜の前照灯・尾灯（#1804）
    "objects/vehicle/narrow/diesel_loco/diesel_loco.png": (0x4C7191, 0x6084A7, 0x7497BD, 0x88ABD3, 0xC9C9C9, 0xFF211D),  # 車体の会社の色（戸・格子は下の段。#818）と、夜の前照灯・尾灯（#963）
    "objects/vehicle/rail/electric_loco/electric_loco.png": (0x4C7191, 0x4D4D4D, 0x6084A7, 0x7497BD, 0x88ABD3, 0xC9C9C9, 0xFF211D),  # 車体の会社の色（戸・通風口は下の段。#817）と、夜の窓・前照灯・尾灯（#963）
    "objects/vehicle/rail/electric_loco_2/electric_loco_2.png": (0x4C7191, 0x6084A7, 0x7497BD, 0x88ABD3, 0xC9C9C9, 0xFF211D),  # 車体の会社の色（戸・通風口は下の段。#817）と、夜の前照灯・尾灯（#963）
    "objects/vehicle/rail/steam_loco/steam_loco.png": (0x4C7191, 0x6084A7, 0x7497BD, 0xC9C9C9, 0xFF211D),  # 運転室と炭水車の会社の色（戸は 2 段下、炭水車の板は 1 段下。#817）と、夜の前照灯・尾灯（#963）
    "objects/vehicle/rail/diesel_loco_1995/diesel_loco_1995.png": (0x395E7C, 0x4C7191, 0x6084A7, 0x7497BD, 0x88ABD3, 0x9CBEE9, 0xC9C9C9, 0xFF211D),  # 車体の会社の色と、夜の前照灯・尾灯（#1791）
    "objects/vehicle/rail/hydrogen_loco/hydrogen_loco.png": (0x4C7191, 0x6084A7, 0x7497BD, 0x88ABD3, 0x9CBEE9, 0xC9C9C9, 0xFF211D),  # 車体の会社の色と、夜の前照灯・尾灯（#1791）
    "objects/vehicle/rail/electric_loco_2000/electric_loco_2000.png": (0x395E7C, 0x4C7191, 0x6084A7, 0x7497BD, 0x88ABD3, 0xC9C9C9, 0xFF211D),  # 車体の会社の色と、夜の前照灯・尾灯（#1791）
    "objects/vehicle/rail/emu_2005/emu_2005.png": (0x4D4D4D, 0x57656F, 0x6084A7, 0x7497BD, 0x88ABD3, 0x9CBEE9, 0xC9C9C9, 0xFF211D),  # 車体の会社の色と、夜の窓・前照灯・尾灯（#1791）
    "objects/vehicle/rail/emu_trailer_2005/emu_trailer_2005.png": (0x4D4D4D, 0x57656F, 0x6084A7, 0x7497BD, 0x88ABD3),  # 車体の会社の色と、夜の窓（#1791）
    "objects/vehicle/rail/coal_wagon/coal_wagon.png": (0x6084A7, 0x7497BD, 0x88ABD3),  # 壁の外の面の会社の色1（戸は 1 段下。縁・補強は決まった色。#819・#1012）
    "objects/vehicle/rail/oil_wagon/oil_wagon.png": (0x6084A7, 0x7497BD, 0x88ABD3, 0x9CBEE9),  # 胴の真ん中の帯の会社の色1（曲面なので高さで段を分ける。#1087）
    "objects/vehicle/rail/steel_wagon/steel_wagon.png": (0x6084A7, 0x7497BD, 0x88ABD3),  # 側ばりと両端の板の会社の色1（#1185）
    "objects/vehicle/rail/log_wagon/log_wagon.png": (0x6084A7, 0x7497BD, 0x88ABD3),  # 側板・妻板の会社の色1（側ばり・柱・杭は決まった色。#819・#1012）
    "objects/vehicle/rail/mixed_wagon/mixed_wagon.png": (0x6084A7, 0x7497BD, 0x88ABD3),  # 同上
    # 標準軌の 1980 年より後の貨車の会社の色（#1791）
    "objects/vehicle/rail/container_wagon/container_wagon.png": (0x6084A7, 0x7497BD, 0x88ABD3, 0x9CBEE9),
    "objects/vehicle/rail/hopper_wagon/hopper_wagon.png": (0x6084A7, 0x7497BD, 0x88ABD3),
    "objects/vehicle/rail/oil_wagon_1980/oil_wagon_1980.png": (0x4C7191, 0x6084A7, 0x7497BD, 0x88ABD3, 0x9CBEE9),
    "objects/vehicle/wide/coal_wagon/coal_wagon.png": (0x6084A7, 0x7497BD, 0x88ABD3),  # 広軌の貨車の会社の色1（#1771）
    "objects/vehicle/wide/log_wagon/log_wagon.png": (0x6084A7, 0x7497BD, 0x88ABD3),  # 広軌の貨車の会社の色1（#1771）
    "objects/vehicle/wide/oil_wagon/oil_wagon.png": (0x4C7191, 0x6084A7, 0x7497BD, 0x88ABD3, 0x9CBEE9),  # 広軌の貨車の会社の色1（#1771）
    "objects/vehicle/wide/steel_wagon/steel_wagon.png": (0x6084A7, 0x7497BD, 0x88ABD3),  # 広軌の貨車の会社の色1（#1771）
    "objects/vehicle/wide/mixed_wagon/mixed_wagon.png": (0x6084A7, 0x7497BD, 0x88ABD3),  # 同上
    "objects/vehicle/wide/steam_loco_1900/steam_loco_1900.png": (0x4C7191, 0x6084A7, 0x7497BD, 0x88ABD3, 0xC9C9C9, 0xFF211D),  # 水槽・運転室の会社の色と、夜の前照灯・尾灯（#1771）
    "objects/vehicle/wide/wooden_coach/wooden_coach.png": (0x4D4D4D, 0x6084A7, 0x7497BD, 0x88ABD3),  # 車体の会社の色と、夜の窓（#1771）
    "objects/vehicle/narrow/passenger_coach/passenger_coach.png": (0x4D4D4D, 0x6084A7, 0x7497BD, 0x88ABD3),  # 腰板の会社の色と、夜の窓（#1742）
    "objects/vehicle/narrow/steam_loco/steam_loco.png": (0x6084A7, 0x7497BD, 0x88ABD3, 0x9CBEE9, 0xC9C9C9, 0xFF211D),  # 水槽と運転室の会社の色と、夜の前照灯・尾灯（#1742）
    "objects/vehicle/narrow/mixed_wagon/mixed_wagon.png": (0x6084A7, 0x7497BD, 0x88ABD3, 0x9CBEE9),  # 同上（妻板の上の端に上の段が出る）
    "objects/vehicle/narrow/coal_wagon/coal_wagon.png": (0x6084A7, 0x7497BD, 0x88ABD3),  # 標準軌の石炭車と同じ（#826・#1012）
    "objects/vehicle/narrow/log_wagon/log_wagon.png": (0x6084A7, 0x7497BD, 0x88ABD3, 0x9CBEE9),  # 標準軌の長物車と同じ（#826・#1012。妻板の上の端に上の段が出る）
    "objects/vehicle/rail/mail_van/mail_van.png": (0x6084A7, 0x7497BD, 0x88ABD3, 0x9CBEE9, 0x8E6F04, 0xA18605, 0xB49D07, 0xC6B408),  # 裾の帯の会社の色1（段 3〜6）と車体の会社の色2（補助色。段 1〜4。決まりより 1 段下。#819・#1012）
    "objects/vehicle/wide/railcar_2/railcar_2.png": (0x395E7C, 0x4C7191, 0x4D4D4D, 0x57656F, 0x6084A7, 0x7497BD, 0x88ABD3, 0xC9C9C9, 0xFF211D),  # 車体の会社の色（#816）と、夜の窓・前照灯・尾灯（#963）
    "objects/vehicle/wide/passenger_coach/passenger_coach.png": (0x4C7191, 0x4D4D4D, 0x6084A7, 0x7497BD, 0x88ABD3),  # 車体の会社の色（#816）と、夜の窓（#963）
    "objects/vehicle/wide/diesel_loco_1995/diesel_loco_1995.png": (0x4C7191, 0x6084A7, 0x7497BD, 0x88ABD3, 0xC9C9C9, 0xFF211D),  # 車体の会社の色と、夜の前照灯・尾灯（#1771）
    "objects/vehicle/wide/hydrogen_loco/hydrogen_loco.png": (0x4C7191, 0x6084A7, 0x7497BD, 0x88ABD3, 0x9CBEE9, 0xC9C9C9, 0xFF211D),  # 車体の会社の色と、夜の前照灯・尾灯（#1771）
    "objects/vehicle/wide/double_deck_coach/double_deck_coach.png": (0x4C7191, 0x4D4D4D, 0x6084A7, 0x7497BD, 0x88ABD3),  # 車体の会社の色と、夜の窓（#1771）
    "objects/vehicle/wide/double_stack_wagon/double_stack_wagon.png": (0x6084A7, 0x7497BD, 0x88ABD3, 0x9CBEE9),  # 会社の色1（#1771）
    "objects/vehicle/wide/hopper_wagon/hopper_wagon.png": (0x6084A7, 0x7497BD, 0x88ABD3),  # 会社の色1（#1771）
    "objects/vehicle/air/airliner/airliner.png": (0x4D4D4D, 0x57656F, 0x6084A7, 0x7497BD, 0x88ABD3, 0x9CBEE9, 0xC9C9C9, 0xFF211D),  # 尾翼と細い帯の会社の色1（尾翼の線・前縁は 1 段下。#822）、夜の窓・灯（#963）
    "objects/vehicle/air/airliner_dc3/airliner_dc3.png": (0x4D4D4D, 0x57656F, 0x6084A7, 0x7497BD, 0x88ABD3, 0x9CBEE9, 0xC9C9C9, 0xFF211D),  # 尾翼と細い帯の会社の色1（尾翼の線・前縁は 1 段下。#822）、夜の窓・灯（#963）
    "objects/vehicle/air/airliner_constellation/airliner_constellation.png": (0x4D4D4D, 0x57656F, 0x6084A7, 0x7497BD, 0x88ABD3, 0x9CBEE9, 0xC9C9C9, 0xFF211D),  # 尾翼と細い帯の会社の色1（尾翼の線・前縁は 1 段下。#822）、夜の窓・灯（#963）
    "objects/vehicle/air/airliner_prop/airliner_prop.png": (0x4D4D4D, 0x57656F, 0x6084A7, 0x7497BD, 0x88ABD3, 0x9CBEE9, 0xC9C9C9, 0xFF211D),  # 尾翼と細い帯の会社の色1（尾翼の線・前縁は 1 段下。#822）、夜の窓・灯（#963）
    "objects/vehicle/air/airliner_jet/airliner_jet.png": (0x4D4D4D, 0x57656F, 0x6084A7, 0x7497BD, 0x88ABD3, 0x9CBEE9, 0xC9C9C9, 0xFF211D),  # 尾翼と細い帯の会社の色1（尾翼の線・前縁は 1 段下。#822）、夜の窓・灯（#963）
    "objects/vehicle/air/airliner_comet/airliner_comet.png": (0x4D4D4D, 0x57656F, 0x6084A7, 0x7497BD, 0x88ABD3, 0x9CBEE9, 0xC9C9C9, 0xFF211D),  # 尾翼と細い帯の会社の色1（尾翼の線・前縁は 1 段下。#822）、夜の窓・灯（#963）
    "objects/vehicle/air/airliner_727/airliner_727.png": (0x4D4D4D, 0x57656F, 0x6084A7, 0x7497BD, 0x88ABD3, 0x9CBEE9, 0xC9C9C9, 0xFF211D),  # 尾翼と細い帯の会社の色1（尾翼の線・前縁は 1 段下。#822）、夜の窓・灯（#963）
    "objects/vehicle/air/airliner_md90/airliner_md90.png": (0x4D4D4D, 0x57656F, 0x6084A7, 0x7497BD, 0x88ABD3, 0x9CBEE9, 0xC9C9C9, 0xFF211D),  # 尾翼と細い帯の会社の色1（尾翼の線・前縁は 1 段下。#822）、夜の窓・灯（#963）
    "objects/vehicle/air/airliner_dc10/airliner_dc10.png": (0x4D4D4D, 0x57656F, 0x6084A7, 0x7497BD, 0x88ABD3, 0x9CBEE9, 0xC9C9C9, 0xFF211D),  # 尾翼と細い帯の会社の色1（尾翼の線・前縁は 1 段下。#822）、夜の窓・灯（#963）
    "objects/vehicle/air/airliner_a300/airliner_a300.png": (0x4D4D4D, 0x57656F, 0x6084A7, 0x7497BD, 0x88ABD3, 0x9CBEE9, 0xC9C9C9, 0xFF211D),  # 尾翼と細い帯の会社の色1（尾翼の線・前縁は 1 段下。#822）、夜の窓・灯（#963）
    "objects/vehicle/air/airliner_large/airliner_large.png": (0x4D4D4D, 0x57656F, 0x6084A7, 0x7497BD, 0x88ABD3, 0x9CBEE9, 0xC9C9C9, 0xFF211D),  # 尾翼と細い帯の会社の色1（尾翼の線・前縁は 1 段下。#822）、夜の窓・灯（#963）
    "objects/vehicle/air/airliner_a350/airliner_a350.png": (0x4D4D4D, 0x57656F, 0x6084A7, 0x7497BD, 0x88ABD3, 0x9CBEE9, 0xC9C9C9, 0xFF211D),  # 尾翼と細い帯の会社の色1（尾翼の線・前縁は 1 段下。#822）、夜の窓・灯（#963）
    "objects/vehicle/water/ferry/ferry.png": (0x4D4D4D, 0x57656F, 0x6084A7, 0x7497BD, 0x88ABD3, 0xB49D07, 0xC6B408, 0xC9C9C9, 0xD9CB0A, 0xFF211D),  # 船体の側面が会社の色1、煙突が色2（#822）、夜の窓・灯（#963）
    "objects/vehicle/water/large_ferry/large_ferry.png": (0x244B67, 0x4D4D4D, 0x57656F, 0x6084A7, 0x7497BD, 0x88ABD3, 0xB49D07, 0xC6B408, 0xC9C9C9, 0xD9CB0A, 0xFF211D),  # 船体の側面が会社の色1、煙突が色2（#822）、夜の窓・灯（#963）、錨・車の扉の枠は色1 の一番暗い段（#1241）
    "objects/vehicle/water/liner/liner.png": (0x244B67, 0x4D4D4D, 0x57656F, 0x6084A7, 0x7497BD, 0x88ABD3, 0xB49D07, 0xC6B408, 0xC9C9C9, 0xD9CB0A, 0xFF211D),  # 船体の側面が会社の色1、煙突が色2（#822）、夜の窓・灯（#963）、錨・車の扉の枠は色1 の一番暗い段（#1241）
    "objects/vehicle/water/cargo_ship/cargo_ship.png": (0x244B67, 0x4D4D4D, 0x57656F, 0x6084A7, 0x7497BD, 0x88ABD3, 0x9CBEE9, 0xB49D07, 0xC6B408, 0xC9C9C9, 0xD9CB0A, 0xFF211D),  # 同上（#822）、夜の窓・灯（#963）、錨・車の扉の枠は色1 の一番暗い段（#1241）
    "objects/vehicle/water/barge_bulk/barge_bulk.png": (0x6084A7, 0x7497BD, 0x88ABD3, 0x9CBEE9),  # 船体の側面と甲板の縁の会社の色1（#1277）
    "objects/vehicle/water/barge_oil/barge_oil.png": (0x6084A7, 0x7497BD, 0x88ABD3, 0x9CBEE9),  # 船体の側面と甲板の縁の会社の色1（#1277）
    "objects/vehicle/water/barge_log/barge_log.png": (0x6084A7, 0x7497BD, 0x88ABD3, 0x9CBEE9),  # 船体の側面と甲板の縁の会社の色1（#1277）
    "objects/vehicle/water/barge_furniture/barge_furniture.png": (0x6084A7, 0x7497BD, 0x88ABD3, 0x9CBEE9),  # 船体の側面と甲板の縁の会社の色1（#1277）
    "objects/vehicle/water/barge_steel/barge_steel.png": (0x6084A7, 0x7497BD, 0x88ABD3, 0x9CBEE9),  # 船体の側面と甲板の縁の会社の色1（#1277）
    "objects/vehicle/water/push_tug/push_tug.png": (0x4D4D4D, 0x57656F, 0x6084A7, 0x7497BD, 0x88ABD3, 0x9CBEE9, 0xB49D07, 0xC6B408, 0xC9C9C9, 0xD9CB0A, 0xFF211D),  # 船体が会社の色1、煙突が色2、夜の窓・灯（#1277）
    "objects/vehicle/water/tanker/tanker.png": (0x244B67, 0x4D4D4D, 0x57656F, 0x6084A7, 0x7497BD, 0x88ABD3, 0x9CBEE9, 0xB49D07, 0xC6B408, 0xC9C9C9, 0xD9CB0A, 0xFF211D),  # 船体が会社の色1、煙突が色2、夜の窓・灯、錨は色1 の一番暗い段（#1277）
    "objects/vehicle/water/mail_ship/mail_ship.png": (0x244B67, 0x57656F, 0x6084A7, 0x7497BD, 0x88ABD3, 0x9CBEE9, 0xB49D07, 0xC6B408, 0xC9C9C9, 0xD9CB0A, 0xFF211D),  # 船体が会社の色1、郵便室の壁と煙突が色2、夜の窓・灯、錨の穴は色1 の一番暗い段（#1277）
    "objects/vehicle/water/catamaran/catamaran.png": (0x57656F, 0x6084A7, 0x7497BD, 0x88ABD3, 0xC6B408, 0xC9C9C9, 0xECE20B, 0xFF211D),  # 船体が会社の色1、客室の屋根の帯が色2、夜の窓・灯（#1813）
    "objects/vehicle/water/container_ship/container_ship.png": (0x244B67, 0x57656F, 0x6084A7, 0x7497BD, 0x88ABD3, 0x9CBEE9, 0xB49D07, 0xC6B408, 0xC9C9C9, 0xD9CB0A, 0xFF211D),  # 雑貨船と同じ色の使い方（#1813）
    "objects/vehicle/water/freighter/freighter.png": (0x244B67, 0x57656F, 0x6084A7, 0x7497BD, 0x88ABD3, 0x9CBEE9, 0xB49D07, 0xC6B408, 0xC9C9C9, 0xD9CB0A, 0xFF211D),  # 船体が会社の色1、煙突が色2、夜の窓・灯、錨は色1 の一番暗い段（#1277）
    "objects/vehicle/tram/tramcar_1900/tramcar_1900.png": (0x4D4D4D, 0x6084A7, 0x7497BD, 0x88ABD3, 0xC9C9C9, 0xFF211D),  # 窓の下の会社の色、夜の窓・前照灯・尾灯（#1407）
    "objects/vehicle/rail/steam_loco_1900/steam_loco_1900.png": (0x6084A7, 0x7497BD, 0x88ABD3, 0xC9C9C9, 0xFF211D),  # 水槽・運転室・石炭庫の会社の色と、夜の前照灯・尾灯（#1407）
    "objects/vehicle/tram/tramcar/tramcar.png": (0x4D4D4D, 0x4C7191, 0x6084A7, 0x7497BD, 0x88ABD3, 0xC9C9C9, 0xFF211D),  # 窓の下の会社の色（戸は下の段。#820）、夜の窓・前照灯・尾灯（#963）
    "objects/vehicle/tram/city_tram/city_tram.png": (0x4D4D4D, 0x4C7191, 0x6084A7, 0x7497BD, 0x88ABD3, 0xC9C9C9, 0xFF211D),  # 窓の下の会社の色（戸は下の段。#820）、夜の窓・前照灯・尾灯（#963）
    "objects/vehicle/monorail/monorail/monorail.png": (0x4C7191, 0x4D4D4D, 0x57656F, 0x6084A7, 0x7497BD, 0x88ABD3, 0x9CBEE9, 0xC9C9C9, 0xFF211D),  # 窓の下の会社の色（戸は下の段、帯の上の縁は上の段。#820）と、夜の窓・前照灯・尾灯（#963）
    "objects/vehicle/monorail/emu_1960/emu_1960.png": (0x4C7191, 0x4D4D4D, 0x57656F, 0x6084A7, 0x7497BD, 0x88ABD3, 0xC9C9C9, 0xFF211D),  # 会社の色の帯（戸は下の段）と、夜の窓・前照灯・尾灯（#1808）
    "objects/vehicle/monorail/emu_1985/emu_1985.png": (0x395E7C, 0x4C7191, 0x4D4D4D, 0x6084A7, 0x7497BD, 0x88ABD3, 0xC9C9C9, 0xFF211D),  # 同上（#1808）
    "objects/vehicle/monorail/emu_2015/emu_2015.png": (0x4D4D4D, 0x6084A7, 0x7497BD, 0x88ABD3, 0xC9C9C9, 0xFF211D),  # 同上（#1808）
    "objects/vehicle/monorail/cargo_motor_1985/cargo_motor_1985.png": (0x4C7191, 0x6084A7, 0x7497BD, 0x88ABD3, 0xC9C9C9, 0xFF211D),  # 同上（#1808）
    "objects/vehicle/monorail/cargo_motor/cargo_motor.png": (0x395E7C, 0x4C7191, 0x6084A7, 0x7497BD, 0x88ABD3, 0xC9C9C9, 0xFF211D),  # 車体の会社の色（戸・台車は 2 段下）、夜の前照灯・尾灯（#1114）
    "objects/vehicle/monorail/container_wagon/container_wagon.png": (0x4C7191, 0x6084A7, 0x7497BD, 0x88ABD3, 0x9CBEE9),  # 台枠と台車の会社の色（#1114）
    "objects/vehicle/monorail/hopper_wagon/hopper_wagon.png": (0x4C7191, 0x6084A7, 0x7497BD, 0x88ABD3, 0x9CBEE9),  # 壁と台枠と台車の会社の色（#1174）
    "objects/vehicle/monorail/tank_wagon/tank_wagon.png": (0x4C7191, 0x6084A7, 0x7497BD, 0x88ABD3, 0x9CBEE9),  # 胴の帯と台枠と台車の会社の色（#1174）
}


# 小さい無人駅のホーム（#1698）。駅名の板の縁の会社の色1（段 4〜6）と、街灯の夜の灯り
ALLOWED.update({f"objects/station/{d}_stops/{p}train_station_{k}{s}.png": (0x7497BD, 0x88ABD3, 0x9CBEE9, 0xC9C9C9)
                for d, p in (("rail", ""), ("narrow", "narrow_")) for k in ("halt", "halt_plank") for s in ("", "_cursor")})


# 夜の床の淡い光の絵（#1288）。色は半透明の 4D4D4D だけで、この一覧の絵の外では使えない
ALLOWED.update({f"objects/station/{name}_glow.png": (0x4D4D4D,) for name in (
    "rail_stops/train_station", "rail_stops/freight_station", "rail_stops/train_station_terminus",
    "rail_stops/train_station_both", "rail_stops/train_station_bridge",
    *(f"{d}_stops/{p}train_station_{k}" for d, p in (("rail", ""), ("narrow", "narrow_"), ("wide", "wide_")) for k in ("open", "open_both", "wait", "wait_both", "open_wood", "open_both_wood", "wait_wood", "wait_both_wood")),
    "narrow_stops/narrow_train_station", "narrow_stops/narrow_freight_station", "narrow_stops/narrow_train_station_terminus",
    "narrow_stops/narrow_train_station_both", "narrow_stops/narrow_train_station_bridge",
    "wide_stops/wide_train_station", "wide_stops/wide_freight_station", "wide_stops/wide_train_station_terminus",
    "wide_stops/wide_train_station_both", "wide_stops/wide_train_station_bridge",
    *(f"{d}_stops/{p}train_station_bridge_side" for d, p in (("rail", ""), ("narrow", "narrow_"), ("wide", "wide_"))),
    *(f"{d}_stops/{p}train_station_{k}" for d, p in (("rail", ""), ("narrow", "narrow_")) for k in ("halt", "halt_plank")),  # #1698
    "monorail_stops/monorail_station", "monorail_stops/monorail_station_elev", "monorail_stops/monorail_freight_station",
    "ports/quay", "ports/quay_brick", "ports/quay_busy", "ports/quay_moor", "ports/quay_crane", "ports/large_jetty", "road_stops/bus_stop", "road_stops/bus_stop_both", "tram_stops/tram_stop", "tram_stops/tram_stop_both",
    "road_stops/bus_stop_wood", "road_stops/bus_stop_both_wood", "tram_stops/tram_stop_wood", "tram_stops/tram_stop_both_wood",
    *(f"{d}_stops/{p}{k}" for d, p in (("rail", ""), ("narrow", "narrow_"), ("wide", "wide_")) for k in ("train_station_wood", "train_station_both_wood", "train_station_terminus_wood", "freight_station_brick")),  # #1520
)})


# 高架と鉄道の橋の会社の色1（#1709・#1748）。コンクリートは壁の上の縁の線（段 2）だけ。高架の車止めの灯りなど、上の一覧の色に足す
for _name in ("rail/pak256_rail_elev", "rail/pak256_rail_fast_elev", "narrow/pak256_narrow_rail_elev", "wide/pak256_wide_rail_elev",
              "road/pak256_road_elev", "monorail/pak256_monorail_track_elev", "monorail/pak256_monorail_track_bridge"):
    _path = f"infra/{_name}/{_name.split('/')[1]}.png"
    ALLOWED[_path] = ALLOWED.get(_path, ()) + (0x4C7191,)

# 鋼の鉄道の橋の主桁と、鉄橋の手すりと床の縁（段 0〜5。#1748）
for _name in ("rail/pak256_rail_bridge", "rail/pak256_rail_fast_bridge", "narrow/pak256_narrow_rail_bridge", "wide/pak256_wide_rail_bridge",
              "rail/pak256_rail_bridge_trestle", "narrow/pak256_narrow_rail_bridge_trestle"):
    _path = f"infra/{_name}/{_name.split('/')[1]}.png"
    ALLOWED[_path] = ALLOWED.get(_path, ()) + (0x244B67, 0x395E7C, 0x4C7191, 0x6084A7, 0x7497BD, 0x88ABD3)


def used_colors(img):
    """絵の中の、見える画素の特別な色（透明色は除く）。"""
    img = img.convert("RGBA")
    special = set(specialcolors.SPECIAL_COLORS)
    # getcolors は上限が大きいほど遅いので、小さい上限で収まらないときだけ画素の数にする
    colors = img.getcolors(1 << 16) or img.getcolors(img.width * img.height)
    return {v for _, (r, g, b, a) in colors if a and (v := r << 16 | g << 8 | b) in special}


def problems(root, allowed):
    out, seen = [], set()
    for top in ("objects", "infra"):
        for path in sorted(glob.glob(os.path.join(root, top, "**", "*.png"), recursive=True)):
            name = os.path.relpath(path, root).replace(os.sep, "/")
            seen.add(name)
            with Image.open(path) as img:
                got = used_colors(img)
            # カーソルの絵（tools/station_cursors.py）は元のシートの 1 升を重ねた物なので、元のシートに許した色を使ってよい
            if name.endswith("_cursor.png") and name not in allowed:
                extra = got - set(allowed.get(name[:-len("_cursor.png")] + ".png", ()))
                if extra:
                    out.append(f"{name}: 許可の無い特別な色 {sorted(f'{v:06X}' for v in extra)}")
                continue
            want = set(allowed.get(name, ()))
            if got - want:
                out.append(f"{name}: 許可の無い特別な色 {sorted(f'{v:06X}' for v in got - want)}")
            if want - got:
                out.append(f"{name}: 許可の一覧にあるのに使っていない色 {sorted(f'{v:06X}' for v in want - got)}")
    out += [f"{name}: 許可の一覧にある絵が無い" for name in sorted(set(allowed) - seen)]
    return out


class SpecialColorsTest(unittest.TestCase):
    def test_committed_images(self):
        self.assertEqual(problems(ROOT, ALLOWED), [])

    def test_broken_inputs_fail(self):
        with tempfile.TemporaryDirectory() as root:
            os.makedirs(os.path.join(root, "objects"))
            img = Image.new("RGBA", (4, 4), (10, 20, 30, 255))
            img.putpixel((0, 0), (0x60, 0x84, 0xA7, 255))
            img.save(os.path.join(root, "objects", "a.png"))
            self.assertIn("許可の無い", problems(root, {})[0])
            self.assertEqual(problems(root, {"objects/a.png": (0x6084A7,)}), [])
            self.assertIn("使っていない", problems(root, {"objects/a.png": (0x6084A7, 0x88ABD3)})[0])
            self.assertIn("絵が無い", problems(root, {"objects/a.png": (0x6084A7,), "objects/b.png": ()})[0])

    def test_one_table(self):
        """表の写しを描くスクリプトや道具に作らない。"""
        found = []
        for top in ("objects", "tools"):
            for path in glob.glob(os.path.join(ROOT, top, "**", "*.py"), recursive=True):
                if os.path.basename(path) in ("specialcolors.py", os.path.basename(__file__)):
                    continue
                with open(path, encoding="utf-8") as f:
                    if "0x244b67" in f.read().lower():
                        found.append(os.path.relpath(path, ROOT))
        self.assertEqual(found, [])


if __name__ == "__main__":
    unittest.main()
