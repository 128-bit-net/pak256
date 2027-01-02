# Blender で描く絵

Blender で形と材質を作って描いた、写実的な絵の作り方と決まり（[#670](https://github.com/128-bit-net/pak256/issues/670) の試作 → [#681](https://github.com/128-bit-net/pak256/issues/681) で道具と最初の 2 物）。Blender で描いた物は、`blender/` のあるフォルダ。`objects/` のほかの絵には、ほかのフォルダの `blender/` が描く物と、Pillow・numpy で描く物（舗装・地面・水・川・アイコンと記号・歩行者）がある。経緯は [記録](records/)と[移した一覧](records/2026-12-22_blender-art-list.md)。地面で Blender を使うのは、温帯の草の元の絵と崖の縁の柵（`objects/ground/temperate/blender/`）。ほかの地面・水・川・壁は numpy の数式で描き、光の向きは Blender の絵と同じ。

## 何を目指しているか

観点ごとに選んだ案・理由・値・落とした案は、物の種類ごとに [art-style.md](art-style.md) にまとめてある（作業の前に読む）。

前の仮の絵は、ベタ塗りの面を並べた物だった。256px のセルは pak128 の 4 倍の画素があるので、質感（瓦の段・窓の枠とカーテン・汚れ・設備）を描ける。方式は、Blender（3D）に手続きの材質（写真は使わない）を付けて描く案 A に決めた（2026-12-19、ユーザー「アプローチはAでよさそう」）。比べた案: PIL に模様を足す案 B、写真のテクスチャを使う案 C（256px では差が小さく、写真の特徴が汚れに見えた）。試作の比べと精細化の記録は #670。

## 置き場

| 場所 | 中身 |
|---|---|
| `tools/blender/common.py` | Blender の中で動く共通部品: 場面（カメラ・光・縮尺）、材質 `mat`、箱 `box`、円柱 `cyl`、会社の色の面 `player_mat`・面の向きごとに段を付けて替える `player_paint`・マスクの描き出し `render_mask` |
| `tools/blender/run.py` | Blender の中の入口（`blender -b -P run.py -- <モデル> <出力（絶対パス）> [変種]`）。変種ごとに物と材質を消して、`<変種>_raw.png`（3 倍）と、会社の色の面があれば `<変種>_mask.png` を書く |
| `tools/blender/post.py` | Blender の外の後処理（Pillow だけ）: 縮める・α を切る・特別な色を避ける・会社の色にする |
| `tools/blender/render.py` | Blender を流す部品（Blender を探す・マシン全体の枠を取る・失敗を見る・`post` でセルにする）と、車両の描くスクリプトの中身（引数・8 方向の絵・シートの書き出し。線路は `vehicle()`＝#748、道路は `road_vehicle()`＝#763） |
| `tools/blender/vehicle_parts.py` | Blender の中で動く、線路の車両のモデルの共通部品（側面の範囲・前後対称・丸い屋根・傾いた板・凸包・パンタグラフ。#748） |
| `tools/blender/roof_parts.py` | Blender の中で動く、線路の車両の屋根の描き込みの共通部品（路面電車・市電・路線バスの屋根も使う。#1243。屋根の灰・継ぎ目と煤の塗り `roof_marks`・丸い通風器 `disc`・放熱器の箱とファン `fan_box`・並びの間隔を保つ `hold`。気動車 2 形・付随車 2 形・ディーゼル機関車 2 形・郵便車。#1029。世代 1 の気動車 3 形・付随車・客車は継ぎ目と丸い通風器だけ使う。ディーゼル機関車の世代 1 の 3 形も継ぎ目とファンの円を使う。#1243） |
| `tools/blender/gap.py` | Blender の中で動く、連結のすき間の部品 `trim_ends`（車体を前後で `GAP_TRIM_M` ずつ短くし、連結器の頭は端に残して胴を足す。量は `tools/vehicles.py` の `GAP_TRIM_M`。#814）。連結する車両のモデルが、形を作った後に呼ぶ |
| `tools/blender/litwin.py` | Blender の中で動く、夜に灯る窓を画素の境にそろえる部品（`align`。飛行機の曲面の窓は `parts_air.cabin_windows` がここの計算を使う。#963）と、灯の光る面（`lamp_face`・`spot`） |
| `tools/blender/wagon_parts.py` | Blender の中で動く、貨車と郵便車のモデルの共通部品（置き方・2 軸台車・2 軸の走り装置・魚腹形の側ばり・端ばり・低い側板と柱の平らな貨車・積み荷・混載用の貨車の形 `build_mixed`。#762）。積み荷の丸太と石炭の山は `road_vehicle_parts.py` の部品を読む |
| `tools/blender/hydrogen_parts.py` | Blender の中で動く、水素の車両の共通部品（円筒タンクと受け台・両脇の覆い・縦の継ぎ目・燃料電池の箱・下回り・曲面の前面・後ろの灯り・材質・横向きのタンク。広軌と標準軌の水素の機関車。#1771・#1791） |
| `tools/blender/bulk_loads.py`・`tools/blender/steel_loads.py` | Blender の中で動く、積み荷の共通部品。前者は分類 2（ばら積み）の貨物ごとの山の色と材質（石炭・鉄鉱石・穀物。表の側の貨物の並びは `tools/vehicle_art.py` の `BULK_TYPES`）、後者は鋼材のコイルと木のくさび。#1185 |
| `tools/blender/bonnet_parts.py` | Blender の中で動く、ボンネット型の道路の車両の共通部品（鼻の板金・泥よけ・放熱器・前照灯と、貨物のトラックの運転台ひとそろい `bonnet_cab`・荷台より下の `bonnet_chassis`。`pak256_bus_1930` と、`pak256_coal_truck_1930`・`pak256_log_truck_1930`・`pak256_furniture_truck_1930`・`pak256_steel_truck_1930` が使う。[#1290](https://github.com/128-bit-net/pak256/issues/1290)） |
| `tools/blender/horse_parts.py` | Blender の中で動く、馬（歩く姿勢）と馬具の部品。体は管をボクセルで 1 つの皮にする。馬車のモデルが使う（#1410） |
| `tools/blender/carriage_parts.py` | Blender の中で動く、馬車の部品（2 頭とながえ・手綱 `team`、木の車輪 `spoke_wheel`、御者 `person`、油のランタン `lantern`） |
| `tools/blender/flat_wagon_parts.py` | Blender の中で動く、長物・雑貨・鋼材の荷馬車の共通部品（荷台違いを 1 つの関数 `build_wagon` で作る。#1456） |
| `objects/smoke/blender/` | 煙 4 種のモデル（`smoke.py`）・煙だけの縮め方（`finish.py`。半透明を残す）・描くスクリプト（`render_smoke.py`）。[smoke.md](smoke.md) |
| `objects/city/town_buildings/blender/` | 街の建物のモデル（`house_small.py`・`office.py`・`house_wide.py`・`row_house.py`・`workshop.py`・`warehouse.py`・`factory.py`・`apartment.py`・`shop.py`・`store.py`・`townhall.py`。役場の段 2・段 3 は `townhall_2.py`・`townhall_3.py` と、その部品 `parts_townhall.py`（#1652）。2 つめ以降の絵は `apartment_tile.py`・`apartment_gable.py`・`store_terrace.py`・`store_round.py`・`office_stone.py`・`office_brick.py` と、その部品 `parts_apartment_2.py`・`parts_store_2.py`・`parts_office_2.py`。年代の建物は `house_bungalow.py`・`house_dormer.py`・`house_garage.py`・`house_split_roof.py`・`house_flat_roof.py`・`house_solar.py`・`shop_roadside.py`・`shop_convenience.py`・`workshop_vault.py` と、その部品 `parts_roof_planes.py`・`parts_facade.py`・`parts_shopfront.py`、敷地 `site_house_era.py`・`site_shop_era.py`。戦前の戸建ての仲間は `house_porch.py`・`house_annex.py`・`house_veranda.py`・`house_hip.py` と、部品 `parts_house_prewar.py`、敷地 `site_house_prewar.py`。戦前の商店は `shop_prewar.py`、敷地 `site_shops_prewar.py`。戦前の工業の 3 物は `workshop_prewar.py`・`warehouse_prewar.py`・`factory_prewar.py` と、部品 `parts_works_prewar.py`、敷地 `site_works_prewar.py`）、共有の部品（`parts.py`。役場の時計塔・ポーチ・四角錐の屋根の部品は `parts_town_c.py`。戸建ての切妻・窓・染みの部品は `parts_house.py`、工場・倉庫の波板・巻き上げ戸・鋼製の窓は `parts_industrial.py`、工場のこぎり屋根・煙突・ガラスの戸は `parts_town_a.py`、商店・量販店の縞の庇・店先・看板・屋上の縁は `parts_town_b.py`）、描くスクリプト（`render_buildings.py`）、足元の敷地（`ground.py`・`parts_ground.py`） |
| `objects/city/large_buildings/blender/` | 2×2 の百貨店 3 種と高層の事務所 3 種のモデル（`department_store_*.py`・`office_tower_*.py`）、共有の部品（`parts_large.py`）、描くスクリプト（`render_large_buildings.py`。[buildings.md](buildings.md) の「2×2 の建物の作り方」） |
| `objects/city/town_blocks/blender/` | 店の列（3×1）と L 字の角地（2×2）のモデル（`row_shops.py`・`corner_l.py`）、共有の部品（`parts_blocks.py`）、描くスクリプト（`render_town_blocks.py`。[buildings.md](buildings.md) の「正方形でない街の建物の作り方」） |
| `objects/city/town_towers/blender/` | 再開発の塔（3×3）と長い集合住宅（3×1）のモデル（`twin_towers.py`・`slab_flats.py`。#1123）、共有の部品（`parts_towers.py`）、描くスクリプト（`render_town_towers.py`。シートの並びはファイルの先頭） |
| `objects/citycar/citycars/blender/` | 街の車 12 種のモデル（車ごとの `<名前>.py`。1930 年ごろの 3 台の形と色は共有の `street_car.py`、1960 年より後の 9 台は `modern_car.py`）と描くスクリプト（`render_citycars.py`。#939） |
| `objects/ground/temperate/blender/` | 温帯の草の元の絵（`grass.py`・`render_grass.py`）と、崖の縁の柵（`fence.py`・`render_fence.py`。[ground.md](ground.md)） |
| `objects/gui/blender/` | 工事中の敷地（`construction.py`・`render_construction.py`。[gui.md](gui.md) の「升に敷く絵」）と、起動のロゴの場面（`logo_scene.py`） |
| `objects/city/headquarters/blender/` | 本社 3 段のモデル（`headquarters.py`。入口は `hq_1.py`〜`hq_3.py`）、部品（`parts_hq.py`）、描くスクリプト（`render_headquarters.py`） |
| `objects/city/attraction/blender/` | 競技場（4×4 の観光地。#1113）のモデル（`stadium.py`）、部品（`parts_attraction.py`）、描くスクリプト（`render_stadium.py`。シートの並びはファイルの先頭） |
| `objects/vehicle/road/bus/blender/` | バスのモデル（`bus.py`）と描くスクリプト（`render_bus.py`） |
| `objects/vehicle/road/city_bus/blender/` ほか 5 つ | 路線バス・郵便・石炭・長物用・混載用のトラックのモデルと描くスクリプト（[下](#車両郵便トラック路線バス)。#763） |
| `objects/vehicle/rail/diesel_loco/blender/` | ディーゼル機関車のモデル（`diesel_loco.py`。512 のセル・8 方向）と描くスクリプト（`render_diesel_loco.py`。#683） |
| `objects/vehicle/rail/steam_loco/blender/`・`objects/vehicle/rail/electric_loco/blender/` | 蒸気機関車（`steam_loco.py`）・電気機関車（`electric_loco.py`）のモデル（512 のセル・8 方向）と描くスクリプト（`render_*.py`。#760） |
| `objects/vehicle/wide/diesel_loco/blender/`・`objects/vehicle/narrow/diesel_loco/blender/` | 広軌・狭軌のディーゼル機関車のモデル（`diesel_loco.py`。512 のセル・8 方向）と描くスクリプト（`render_diesel_loco.py`。#760） |
| `objects/vehicle/wide/steam_loco_1900/blender/`・`objects/vehicle/wide/wooden_coach/blender/` | 広軌のタンク式蒸気機関車（`steam_loco_1900.py`）と木造の客車（`wooden_coach.py`）のモデルと描くスクリプト（`render_*.py`。512 のセル・8 方向。#1771） |
| `objects/vehicle/narrow/diesel_loco_1970/blender/`・`objects/vehicle/narrow/railcar_1980/blender/` | 狭軌のディーゼル機関車 2 形（`diesel_loco_1970.py`）と気動車 2 形（`railcar_1980.py`）のモデルと描くスクリプト（`render_*.py`。512 のセル・8 方向。#1804） |
| `objects/vehicle/narrow/steam_loco/blender/`・`objects/vehicle/narrow/passenger_coach/blender/` | 狭軌の小型蒸気機関車（`steam_loco.py`）と客車（`passenger_coach.py`）のモデルと描くスクリプト（`render_*.py`。512 のセル・8 方向。#1742） |
| `objects/vehicle/rail/steam_loco_1900/blender/`・`objects/vehicle/tram/tramcar_1900/blender/` | タンク式蒸気機関車（`steam_loco_1900.py`。512 のセル）と初期の路面電車（`tramcar_1900.py`。256 のセル）のモデルと描くスクリプト（`render_*.py`。#1407） |
| `objects/vehicle/rail/diesel_loco_2/blender/` | ディーゼル機関車 2 形のモデル（`diesel_loco_2.py`。512 のセル・8 方向）と描くスクリプト（`render_diesel_loco_2.py`。#698） |
| `objects/vehicle/rail/electric_loco_2/blender/` | 電気機関車 2 形のモデル（`electric_loco_2.py`。512 のセル・8 方向）と描くスクリプト（`render_electric_loco_2.py`。#734） |
| `objects/vehicle/rail/emu_2/blender/`・`objects/vehicle/rail/emu_trailer_2/blender/` | 電車 2 形の電動車（`emu_2.py`）と付随車（`emu_trailer_2.py`）のモデル（形は共有の `emu_2/blender/parts_emu_2.py`）（512 のセル・8 方向）と描くスクリプト（`render_emu_2.py`・`render_emu_trailer_2.py`。#735）。車体の側面と前面は会社の色1、車体は前後で `GAP_TRIM_M` ずつ短い（#814） |
| `objects/vehicle/rail/diesel_loco_1995/blender/`・`electric_loco_2000/blender/`・`emu_2005/blender/`・`emu_trailer_2005/blender/`・`hydrogen_loco/blender/` | 標準軌の 3 形と水素の機関車のモデル（共有の部品は `tools/blender/rail_gen3_parts.py`、電車は `emu_2005/blender/parts_emu_2005.py`。512 のセル・8 方向）と描くスクリプト（#1791） |
| `objects/vehicle/rail/emu/blender/`・`objects/vehicle/rail/emu_trailer/blender/` | 電車の電動車（`emu.py`）と付随車（`emu_trailer.py`）のモデル（512 のセル・8 方向）と描くスクリプト（`render_emu.py`・`render_emu_trailer.py`。#714）。形は共有の `emu/blender/parts_emu.py` の `build_car` で、2 つのモデルは大きさの値と `motor` の指定だけを持つ。車体の側面と前面は会社の色1、車体は前後で `GAP_TRIM_M` ずつ短い（#814） |
| `objects/vehicle/wide/diesel_loco_2/blender/`・`objects/vehicle/wide/railcar_2/blender/`・`objects/vehicle/wide/passenger_coach/blender/` | 広軌のディーゼル機関車 2 形・気動車 2 形・客車のモデル（`diesel_loco_2.py`・`railcar_2.py`・`passenger_coach.py`。標準軌の 2 形を広軌の寸法に拡げた物。標準軌のモデルは読まない。512 のセル・8 方向）と描くスクリプト（`render_*.py`。#726） |
| `objects/vehicle/rail/railcar/blender/`・`objects/vehicle/rail/railcar_trailer/blender/`・`objects/vehicle/rail/passenger_coach/blender/`・`objects/vehicle/wide/railcar/blender/`・`objects/vehicle/narrow/railcar/blender/` | 旅客車の世代 1 の 5 両（気動車・付随車・客車・広軌の気動車・狭軌の気動車）のモデル（`railcar.py`・`railcar_trailer.py`・`passenger_coach.py`。512 のセル・8 方向）と描くスクリプト（`render_*.py`。#761）。形は共有の `rail/railcar/blender/parts_gen1.py` の `Car`（大きさ・腰の帯の高さ・端の出 `end_out`・2 軸）と `build_car`（気動車・付随車・客車）、屋根の色は `palette_gen1.py`（車体・戸は会社の色1、腰は淡い灰。車体は前後で `GAP_TRIM_M` ずつ短い。#815）。モデルは大きさの値・色・`Car` の指定だけを持つ（世代 2 の広軌のモデルと違い、広軌・狭軌も標準軌のフォルダのこの共有部品を読む）。`end_out` は画素の半ばに乗ると端に 1px の出っ張りが出るので、変えたら `redraw_check.py --blender` で端を確かめる |
| `objects/vehicle/rail/passenger_coach_2/blender/` | 客車 2 形のモデル（`passenger_coach_2.py`。512 のセル・8 方向）と描くスクリプト（`render_passenger_coach_2.py`。#699） |
| `objects/vehicle/rail/railcar_2/blender/`・`railcar_trailer_2/blender/` | 気動車 2 形・付随車 2 形のモデル（`railcar_2.py`・`railcar_trailer_2.py`。形は共有の `parts_dmu.py`。512 のセル・8 方向）と描くスクリプト（`render_railcar_2.py`・`render_railcar_trailer_2.py`。#713） |
| `objects/vehicle/air/{airliner,airliner_dc3,airliner_constellation,airliner_prop}/blender/` | プロペラの旅客機 4 機のモデル（512 のセル・8 方向）と描くスクリプト（`render_*.py`）。胴・翼・プロペラ・脚・地肌の仕上げの部品は共有の `objects/vehicle/air/blender/parts_air.py`（#766） |
| `objects/vehicle/water/{ferry,cargo_ship,large_ferry,liner}/blender/` | 船 4 隻のモデル（旅客船・貨物船は 512 のセル、大型の 2 隻は 768・8 方向。貨物船は空・石炭・鉄鉱石・穀物の 4 行）と描くスクリプト（`render_*.py`）。船体・甲板の縁・窓・煙突・救命艇などの部品は共有の `objects/vehicle/water/blender/parts_ship.py`（#765）。#1277 の 9 隻（押し船・はしけ 5 種・油槽船・雑貨船・郵便船）のモデルは各物の `blender/`。はしけの船体と端の甲板は共有の `objects/vehicle/water/blender/parts_barge.py` |
| `tools/blender/cells.py` | 大きい物（複数のタイルにまたがる産業）の 1 枚の絵をタイルごとのセルに切る（Pillow だけ。#831）。モデルが `TILES = (cx, cy, nx, ny)` を持つと `run.py` が「見えている面の足元がどのタイルか」を画素の値にした絵（`common.render_tile_ids`）も描き、縮めた絵の画素を持つタイルのセルへ入れる。セルを戻すと 1 枚の絵と画素まで同じ（描くたびに確かめる）。タイルが持つ画素が 256 のセルの窓をはみ出すと止まる |
| `objects/industry/blender/`（夜の灯りを置いてタイルに切る `lit.py`、共有の部品）・`objects/industry/coal_chain/blender/`・`objects/industry/food_chain/blender/`（食品工場のモデル `food_factory.py`・部品 `parts_food.py`・描くスクリプト `render_food_factory.py`。#1605）・`objects/industry/wood_chain/blender/`（製材所のモデル `sawmill.py` と描くスクリプト `render_sawmill.py`、植林地のモデル `forest_plantation.py`・部品 `parts_forest.py`・描くスクリプト `render_forest_plantation.py`、家具工場・家具店のモデル `furniture_factory.py`・`furniture_store.py`・部品 `parts_furniture.py`・描くスクリプト `render_furniture_*.py`、1939 年までの家具店のモデル `furniture_store_b.py`・部品 `parts_old_store.py`、手前の縁の穴を塞ぐ `sheet_edge.py`） | 産業のモデルの共有の部品（`parts_industry.py`。柵・鉄構・梯子の太さ `t` は既定 1、細い線を減らすときに上げる。石炭の山・塊・雪の斑は炭鉱と発電所で使う `parts_coal.py`）と、発電所のモデル（`coal_power_plant.py`）・描くスクリプト（`render_coal_power_plant.py`。#831）、炭鉱のモデル（`coal_mine.py`）・描くスクリプト（`render_coal_mine.py`。#866） |
| `tools/test_blender_art.py` | Blender 無しで流す検査（縮め方・特別な色・マスク・起動のコマンド・モデルの決まり・コミットした絵の形） |

道具は MIT License。写真・pak128 の絵・ほかのアドオンの絵は使っていない。

## 描き方

- カメラは正射影（回転 60°, 0, 45°）。1 タイル = 26.4m の菱形が 2:1 になる。水平 1m ≒ 6.86px、高さ 1m = 5.94px（[buildings.md](buildings.md) の縮尺と同じ）。原点（足元の菱形の中心）は 256 のセルの (128, 192)。512 のセルは (256, 320)（`ORIGIN_Y`）。
- 座標は「ゲームの座標」（x = 東 = 画面の右下、y = 南 = 画面の左下、z = 上。m）。Blender へは (x, −y, z)。
- Cycles（48 サンプル・ノイズ除去。既定は GPU、下の「描く装置（GPU・CPU）」）で **3 倍**（768px）に描き、縮める。背景は透明。
- 縮め方（`post.py`）: 乗算済みの α で BOX 縮小（縁に暗い輪が出ない）→ α ≥ 0.5 を不透明・それ以外を透明色 #E7FFFF（半透明は残さない。本体が半透明の画素を別の色で描くため。[player-color.md](player-color.md)）。例外は煙と地面の影。煙は半透明を残すので、`objects/smoke/blender/finish.py` で縮める（[smoke.md](smoke.md)）。影は縮めた後に別に重ねる（下の「地面の影」）。
- 特別な色: 縮めた色が会社の色・光る色の RGB に完全に一致したら、青を 1 ずらす（`tools/specialcolors.py` の `safe` と同じ）。コミットした絵は `tools/test_special_colors.py` と `tools/test_blender_art.py` が見る。
- 材質は手続きだけ（ノイズ・汚れの縦の勾配・細かい凹凸。物の座標で張るので UV は無い）。

## 光の決まり

光は太陽 1 つ（エネルギー 2.0、画面の左上から）と空（強さ 0.65）。**左下を向く面（SW）と右下を向く面（SE）の明るさの比が、PIL の絵の面の明るさ（`draw_buildings.py` の `LIT_SW = 1.0`・`LIT_SE = 0.78`。Pillow で面を塗る部品の値）に近いこと**を決まりにする（0.75〜0.85）。確かめ: 同じ光で灰色の立方体を描き、2 つの壁の面の輝度の中央値の比を取る。2026-12-19 の結果は 0.815（SE ÷ SW）。インフラ（AMI の道・線路）の光とは別の決まり（インフラの値は未確認）。

屋根の面は日向。窓ガラスは空を映すので、面の比には数えない。

## 地面の影

街の建物と木、舗装の無い駅の待合（#1489）は、地面に落ちる影を**半透明の黒**で描く（[#1010](https://github.com/128-bit-net/pak256/issues/1010)。道具は `tools/blender/shadow.py`。経緯は[記録](records/2026-12-23_town-tree-ground.md)）。本体は半透明の黒を下の地面に掛け算で重ねるので、草の模様が残り、夜や雪の地面でも、その地面なりに暗くなる。

- **斜面の鉄塔の土台（#1622。`objects/power/`）の影と下の端**: 影は描かせず、土台の角を日の向き（`common.py` の sun）で地面の面へ落とした多角形を `draw_power.py` が塗る。シートは影のある 2 枚だけ RGBA にし、影の画素は (0, 0, 0) にする（透明の色の上に半透明で重ねると、色が混ざって青緑の影になった）。地面より下（山の側の脚の端）は、Blender の中で地面の形の holdout（`is_holdout`）を置いて切り落とす。
- **色は (0, 0, 0) だけ。** 本体は半透明の色を赤 3・緑 4・青 3 ビットに落とすので、黒でない色は偏る。
- **濃さは 0.42 まで**（`CAP`。PNG の α は `MAX_ALPHA`）。縮小の表示では、画素の区画の色が 1 つの半透明の画素で決まることがあり、根元の細い濃い影が黒い点に見えた。0.32 から先をなだらかに抑える。
- **建物の影は升の菱形の中だけ。** 升の端の 1.8m でなだらかに消す。外に出すと、隣の升の道・線路・建物の上に重なる。長い影は升の端で終わる。
- **作り方（建物）**: 灰色の地面だけの絵と、建物をカメラに写さずに影だけ落とした絵を描き、明るさの比を濃さにする。太陽は建物の絵と同じなので、向きと長さが合う。ごく薄い陰（濃さ 0.03〜0.10 より下）は消す（残すと升の菱形が見える）。
- **作り方（木）**: 根元に、樹冠の幅に比例した楕円を少し右へずらして重ねる。木は升の中でずらして植わり、斜面にも立つので、描画の長い影は使わない。
- **影は絵の一番後ろに置く。** 建物・木・敷地の画素の下だけにあり、それらの画素は変わらない。夜の灯り（front）には重ねない。
- **升の端まで塗る舗装は、下の 2 辺の画素を全部塗る**（`fill_edge`）。地面と歩道の絵は、升の下の辺を全部塗り、上の辺を 1 画素おきに空ける。舗装をそのまま菱形で切ると、下の辺が 1 画素おきに空き、手前の歩道との間に芝が点線で見える。
- **建物の床の板も下の辺が透けうる**。AMI（pak128）では、建物の描画の菱形が本体の地面より 1.5px 上にあり、板を升の端まで敷いても手前の舗装との間に地面の線が点で出た。上の `fill_edge` と同じく、本体の地面の画素の中の透けを床の色で塞ぐ（[way-addon.md](https://github.com/128na/simutrans-addon-dev/blob/main/docs/reference/way-addon.md) の 2 章。pak256 の絵では確かめていない）。
- **菱形の左の角の外へ出した画素は、左手前の升の物の上に点で出る**（同じ `x + y` の升は x の小さい順に描く。[way-addon.md](https://github.com/128na/simutrans-addon-dev/blob/main/docs/reference/way-addon.md) の 2 章。AMI が確かめた物で、pak256 では確かめていない）。
- **タイルの全面を塗る部品は、辺ちょうどで終えず、少し外まではみ出させて切り抜く**。辺ちょうどで終えると、手前の縁の画素が下の色に寄る（AMI の道路の走行跡で起きた。AMI の [way-addon.md](https://github.com/128na/simutrans-addon-dev/blob/main/docs/reference/way-addon.md) の `CLIP_PAD`。pak256 の絵では確かめていない）。

本社・産業の敷地は、不透明の敷地の絵の中に影も描いてある（別の作り）。

## モデルの決まり

モデルは `.py` で、`run.py` が読む。

```python
CELL = 256        # セルの px（省略すると 256）
ORIGIN_Y = 192    # セルの中の原点の y（省略すると 192）
VARIANTS = ("summer", "winter")
def build(variant): ...   # その変種の物を作る
```

- 複数のタイルにまたがる大きい物は、`TILES = (cx, cy, nx, ny)`（cx・cy は敷地の中心の座標、nx・ny はタイル数）を書く。`run.py` がタイル番号の絵（`<変種>_tiles.png`）も描き、`tools/blender/cells.py` がセルに切る。
- 地面の土のように隣の升と接する材質は、ノイズを升の 1 辺で一周させる（x・y を円に巻いた 4 次元のノイズ。`objects/gui/blender/construction.py` の `periodic`、道のコンクリートは `tools/ami_way_concrete.py`）。
- `from common import ...`（`tools/blender/common.py`）と、同じフォルダの部品、`tools/blender/vehicle_parts.py`（線路の車両の共通部品）・`tools/blender/wagon_parts.py`（貨車と郵便車の共通部品）を import できる。隣の物の部品を読むときは `sys.path` にそのフォルダを足す（付随車が電動車の `parts_*.py` を読む形）。環境変数や乱数の種を読まない（描き直しが環境で変わるため。`tools/test_blender_art.py` が `os.environ` を見る）。
- 部品の多い物の組み立てに `bpy.ops` を使わない。`bpy.ops` は呼ぶたびに場面の全部を更新するので、組み立ての時間が部品の数の 2 乗で伸びる（箱 922 個のマンションで 89.6 秒）。共通部品の `box`・`cyl` は `bmesh` で形を作り、残る物（名前・位置・頂点と面の並び・UV・材質・角の丸め・親・選択・今の物）は `bpy.ops` の版と同じ（[#1100](https://github.com/128-bit-net/pak256/issues/1100)。`tools/test_blender_art.py` の `ShapeTest` が、Blender があれば比べる。[記録](records/2026-12-24_box-data-api.md)）。
  - `box`・`cyl` は場面を更新しないので、置いた物の `matrix_world` を読む前に `bpy.context.view_layer.update()` を呼ぶ。
  - `bmesh` で作った面には、選んだ印（`f.select = True`）を付ける。印が無いと、角を丸めた後の面の並びが変わり、絵が変わることがある。
- カメラ・光・縮尺（`common.setup`）は変えない。例外は起動のロゴの場面（`objects/gui/blender/logo_scene.py`）で、384 四方の絵の中で車両を右へ寄せるため `shift_x` だけを足す（縮尺・`shift_y` は既定と同じ値）。
- 変種の間で物と材質は全部消える。変種ごとの違いは `build(variant)` の中で作る。
- 1 通りの街の建物は、今のゲームの向き（窓は SW・SE の面、戸は SW の面）で描く。向きの多い街の建物（1×1 の 8 通り、2×2 や正方形でない建物など）は [buildings.md](buildings.md)。本社（`hq`）は 4 通り。敷地を 1 つの形で作り、親を 90 度ずつ回す（`parts_hq.place`）。会社の色の段は、回した後の面の向きで決める。
- 線路の車両の側面に横線（よろい戸など）を並べるときは、**間隔を 6px（0.84m）以上にして、線は 3px ほどの太さにする**。斜めの向きは横線が 2:1 の階段になるので、間隔 2〜3px はれんが積みに、4px（1 組が暗い 2px と明るい 2px）は 1/2 の縮小で市松に見える。会社の色は縮小で平均されず 1 画素が選ばれる。6px・太さ 3.2px は標準軌のディーゼル機関車 2 形の値（広軌は 7px・3.8px）で、1/4 では斜めの向きの線が途切れた濃淡になる（[#1029](https://github.com/128-bit-net/pak256/issues/1029)、2026-12-24。[art-style.md](art-style.md) の 4.17）。
- 大型船の船着き場の部品入りは、CPU（`PAK256_BLENDER_DEVICE=cpu`）で描くとゲームでタイルの角に 1px の黒い線が出て、GPU の描きでは消えた（[#1258](https://github.com/128-bit-net/pak256/issues/1258)）。元の `large_berth.py` に `berthline`・`djoint` の同じ平面の重なりがあり（下の行の `coplanar.py` で 20 組）、部品入りもそれを持つ。
- 同じ高さで重なる面は、装置によって黒い穴（CPU）や明るい小片（GPU）になる。見せる面を決め、見せない方を内側（下）へ沈める（量は下の「同じ平面の検査」に合わせる。給油所 A の看板の基礎と植え込みの土が `Z0 + 0.25` で重なっていた。基礎を 0.02 上げると根元が明るい四角になり、土の下へ 0.02 沈めると消えた。#1109）。別の材質（オブジェクト）の重なりは `tools/blender/coplanar.py` で探せる（同じオブジェクトの中の面は挙げないので、同じ `Kit` の 1 回の `flush` でまとめた面どうしの重なりは出ない）。直すときは、CPU で描いた前後の拡大図で消えたのを確かめてから、GPU の描画を 1 回だけ流す。
- ガラス（半透明の板）の後ろの面の重なりは、重なりの確かめの道具（`tools/blender/coplanar.py` と `docs/records/2026-12-22_furniture-ideas/check_model.py`）の「カメラから見えるか」の確かめで落ちる。ガラスの物を外してもう一度流す。
- 街の建物の小物（#1244、2026-12-26。集合住宅・量販店・役場）:
  - 平らな屋根の小さな箱（室外機など）は、雪を載せると灰色の三角に見える。0.25m ほどの台に載せて胴を少し暗くする。
  - 窓の真下に置いた小物は、1/2 の縮小で窓とつながって縦長の汚れに見える。窓の無い壁へ置く。
  - 同じ向きの建物は同じ絵なので、色の付いた布は並べると同じ位置の点になる。手すりや窓に掛けた布は置かない（特定の国の町並みにも寄せない）。

- **画面で 1px に満たない縦の面は、点の列になる**（0.15m の縁石の側面。dat の ew の向きの道だけ。ns の向きは線に見える。#1589、2026-12-30）。向きを分けて高さをほぼ 0 にする（`tools/ami_way_blender.py` の `flatten_curb_sides`。下げた帯は画面に縁石の色が出ない）。分岐の角は 2 つの向きが頂点を共有するので、残す向きの帯の外側で切ってから下げる。
- **2 つの部品の面を同じ位置に置かない**。Cycles はどちらを取るか画素ごとに変わり、まだらになる（道路の橋の端の、躯体と鋼の桁。片方を 0.02 内へ寄せる。`tools/ami_way_deck.py` の `TUCK`。#1589、2026-12-30）。

## ゲームの色で確かめる

本体は色を R・G・B とも 8 段きざみに落とすので、元の PNG の弱い濃淡は段の中に収まって消える。絵を描いたら、元の PNG でなくゲームの色で決める（[#1192](https://github.com/128-bit-net/pak256/issues/1192)。2026-12-25、ユーザーのテストプレイ）。街どうしの道路の路面は、横の隣と色が違う画素が、[#988](https://github.com/128-bit-net/pak256/issues/988) の前は元の色で 97%・ゲームの色で 82%、#1193 の直前は 66% と 6%、粒を戻した [#1193](https://github.com/128-bit-net/pak256/issues/1193) の後は 50% と 50%（2026-12-25、`tools/game_colors.py`）。

- `python -X utf8 tools/game_colors.py` は、基点（`origin/main` との分かれ目）から変わった PNG の数字（横の隣と色が違う画素の割合、ゲームの色の段の内訳、色ずれ）と、前と今の元の色・ゲームの色を並べた図（`build/game_colors/`）を出す。シートを指定するときは引数に書き、比べる版は `--base`。
- 面は `--spread`（灰色は 24）・`--min`・`--max`（緑の明るさ）・`--near`・`--rect`・`--exclude` で選ぶ。色ずれ（赤紫・黄緑）の数字は灰色の面のための物で、色のある面では意味が無い。道路の路面は `--spread 24 --max 71 --exclude 0,0,1024,512`。
- 元の色の割合が 30% 以上で、ゲームの色が 15% 以下の面には「★平ら」の印が付く。平らでよい面もあるので、止める検査ではない。
- `python -X utf8 tools/game_colors.py --survey --spread 24 infra objects` は、8 px 四方の中の濃淡がゲームの色で 1 色になった面の多い絵を順に並べ、上の `--top` 件の図を出す。dat（`build/dat/` と絵のフォルダ）から引いた雪の絵の割合も出るので、雪の面の平らさを夏の面と取り違えない（先に `tools/build.py` で組む）。

## 夜の灯り

決まり（色・置き場所・割合・本体の癖）は [player-color.md](player-color.md) の「夜と灯りの色」。ここはモデルの書き方。

- 灯る所は、材質を `common.light_mat(材質, 名前)` の写しにする。名前は `tools/lights.py` の `LIGHTS`（`warm_dim`・`warm`・`warm_bright`・`white`・`entrance`・`floor` は建物の front、`window`・`lamp`・`tail` は車両と、信号を除く駅・停留所・港の不透明、`worklamp` は産業の作業灯の不透明、`molten` は溶けた鉄（奥の赤と手前の黄を重ねる。`lights.pour_molten`）、`ember` は溶けた鉄の照り返しの front、`lamp_head` は本社の街灯の頭の不透明、`dial` は本社と役場の時計の文字盤の front、`glow`・`glow_dim` は大きなガラスの薄い front で、`glow` は双子の塔の窓と吹き抜け、`glow_dim` はアーケードの百貨店のガラス屋根）。本社は、front の灯りのうち 4 画素以下の塊を消す（`render_headquarters.py` の `light_mask`）。昼の見た目は元の材質と同じ。
- `run.py` は印のある材質があると、灯りの番号だけを描いた `<変種>_light.png` を書く。合成は `lights.apply`（建物は `render.lit_cells`、道路の車両は `render.road_vehicle`、線路の車両・船・飛行機は `render.vehicle`、駅・停留所・港は `objects/station/blender/stop_sheet.py` の `lit_sheet` が呼ぶ）。
- 街灯の足元の淡い光（#1126）: モデルが街灯の足元に `common.glow_point` を置くと、`run.py` が地面の円の明るさを描いた `<変種>_glow.png` も書く（`common.render_glow_mask`。手前の物に隠れた所は出ない）。合成は `lights.ground_glow`（`lights.apply` の後。駅舎は `objects/industry/blender/lit.py` の `layers`、本社は `render_headquarters.py`、旗の動く段は `tools/blender/motion.py` の `split`、競技場は `render_stadium.py`）。`glow_point` に `paved`（舗装の材質の名前）を渡すと、名前が `_<材質>` で終わる物（`Kit.flush` が材質ごとに作る物）の面だけに出る。冬の芝と舗装は同じ雪の材質になるので、材質でなく物の名前で分ける。値と置いてよい所は [player-color.md](player-color.md) の「夜と灯りの色」。
- `glow_point` は `radius` を渡すと、その目印だけ半径を変えられる（省くと `lights.GLOW_RADIUS`。#1449）。
- 駅と港の床の光（#1288）: 灯具の下に `glow_point` を置く（線路の駅は `parts_rail.lamp_post` が置く）。合成は `stop_sheet.glow_sheet` が下の絵を打ち消し、重ねる絵のシート `<物>_glow.png`（夏の行の下に雪の行）を書く。表は `glow=True` の駅（`draw_stops.py`・`draw_ports.py`）が高さ 1 に置く。
- 地面より下（露天掘りの穴）を描くモデルは、場面の値 `tile_ground_z` に地面の高さを置く。タイル番号の絵は、それより 0.5m より深い面を、視線が地面と交わる点で決める（`common.render_tile_ids`。置かないと、穴の底が手前のタイルに入ってセルの下へはみ出す）。
- 縮小表示の下見は `python -X utf8 tools/zoom_preview.py <シート.png> --back 列,行 --front 列,行 --before <前のシート.png> -o out.png`（本体と同じ切り捨てで、前の昼・今の昼・今の夜を倍率ごとに並べる。窓の色のくずれや端の紫を、ゲームを起動する前に見る。512 のセルは `--cell 512 --offset=-128,-128` を、多タイルは `--tiles 2x2`（`--back`・`--front` は左上のタイル）を足す。決めるのはゲームの画面）。
- 窓の手前のブラインドのように、灯る窓の一部を隠す物にも同じ灯りを付ける（付けないと窓が欠けて見える）。これは事務所のような大きい窓の決まりで、街の建物の小さい窓はカーテン・ブラインドを光らせない（[player-color.md](player-color.md) の「小さい窓」）。
- 地面に広い光（`floor`）を楕円や斜めの四角で置くと、縁の角の画素が打ち消されず、昼に点線に見える。角の画素を打ち消さないのは、2 倍の表示で窓の縁に点が並ぶのを防ぐ決まり（`lights.py` の `corner`、[#938](https://github.com/128-bit-net/pak256/issues/938)）。広い光は避ける（`floor` の灯りの話。街灯の足元の光は上の項の別の作り）（[#1087](https://github.com/128-bit-net/pak256/issues/1087)）。
- 小さい窓の街の建物は、部品を作った後に範囲で切って内側だけを灯りの材質にする（`town_buildings/blender/parts.py` の `light_inside`・`light_window`、`parts_house.py` の `lit_glass`・`lit_step`）。形と昼の見た目は変わらない。
- 動く部品は、建物なら back を 1 コマにして、動く所のコマを front に描く（`render_buildings.save_lit`）。本体は back の無いコマを 1 コマ目で代える（`descriptor/building_desc.h` の `get_background`）。表は `animation_time` と、`frontimage` のコマ（`draw_buildings.py` の `anim`）。
- 産業（複数のタイル）は、敷地の全体の絵に `lights.apply` をかけてから、タイルごとのセルに切る（`objects/industry/blender/lit.py`。灯りがタイルの境で切れない）。描くスクリプトは `lit.render_seasons` を呼び、表は `industry_art` の `lit=True`。
- 車両の細かい窓は、角の画素が 1 つ欠けると `tools/test_vehicle_rail.py` の検査が落ちる（灯る窓が四角にならない）。窓の幅・間隔・ずらしを小さく変えて直す（広軌の二階建て客車は幅 1.29・間隔 1.896・ずらし 0.036m。暗い窓の箱の面取りは外す。2027-01-02、[#1771](https://github.com/128-bit-net/pak256/issues/1771)）。
- 灯りと動く部品は重ねない（重なると `save_lit` が止まる）。
- 複数のタイルの物（炭鉱・本社・家具店。[#1018](https://github.com/128-bit-net/pak256/issues/1018)）は `tools/blender/motion.py` で組む。モデルは、コマ 0（今の名前）・動く部品の無い `<変種>_base`・`<変種>_p<コマ>` を持つ。動く所は back を `_base` の画素にし、全部のコマ（0 も）を front に描く。旗や車輪の輻は輪郭の外へ動くので、back に残すと前のコマの画素が消えないため。表は、動くタイルだけに front のコマを 4 つ書く（`draw_industry.py`・`draw_wood_chain.py`・`draw_headquarters.py` の `anim`）。
  - 本体は建物をタイルごとに別の物として持ち、コマの始まりもタイルごとに違う。1 つの部品を 2 つのタイルにまたがせない（本社の旗の布は 1 タイルに収める）。並ぶ旗は、どの向き・コマでも布の間が 2px 以上空く長さにする（空かないと 1 本の帯に見える。`tools/test_headquarters.py` が数える）。
  - 動く布の後ろが透明な縁の画素は、会社の色の面の標本が 1 つでもあれば会社の色にする（`motion.color_edges`。過半に届かず灰色の点が残るため）。
  - 本社の旗の影は、カメラに映らない動かない布が落とす（影はコマで動かさない）。
  - 本体は `animation_time`（ミリ秒。表の値）ごとに 1 コマ進む。1 回の描き直しで進むのは 1 コマまでなので、フレームより短い値は速くならない。値の型は 16 ビット（65535 まで）。重さは、コマのあるタイルだけが動きの一覧に入り（`welt->sync_eyecandy`）、1 件ごとに毎ステップ時間を足して、コマが進むときに front を描き直しの対象にする（`obj/gebaeude.cc` の `sync_step`）。本社は会社に 1 つ、産業は 1 軒に 1〜3 タイルなので件数は少ない。建物を多数置いたときの描画の時間は測っていない。
    - 引いた: docs/trees.md の「重さ」の測り方 — 木の描画の測定で、建物のコマ送りの数字は無い
- 灰色の段をそろえる物（`tools/test_greys.py` の `ART`）に灯りを置いて、昼の打ち消しで下の画素の色が変わり、`ART` の「もう一度かけても変わらない」の比べ方が合わなくなったら、名前を `LIT_ART`（産業は `LIT_INDUSTRY`）に移す。描くスクリプトが `level_art` をかける絵が `ART`・`LIT_ART` のどちらにも無いと、`tools/test_greys.py` が落ちる（#1033）。不透明の光る色に置き換える駅・停留所・港は、`ART` のままでよい。
- 夜の灯りの打ち消し（`stop_sheet` の `glow_sheet`）は、灰がかった石や木の色の段を 1 つずらすことがある。灯りの後で `level_art` をもう一度かける（`render_rail.py` が古い姿と形の違う駅でしている。#1520）。
- 建物を足すときは、モデルに `PHASES` と `<季節>_p<コマ>` の変種を書き、`render_buildings.py` の `LIT` に名前とコマ数を足す。`build` は季節だけの名前でも呼ばれる（起動のロゴ）。 動く部品の無い物は、変種は `summer`・`winter` のままでよく、表を書くスクリプトの物に `lit=True` を足す（街の建物は `draw_buildings.py`）。
- 車両は、材質の辞書を写して光る材質（`window`・`lamp`・`tail`）を足し、光らせる部品だけに使う（`city_bus.py` の `lit`）。窓の上の端に残す元の色は、元の材質の薄い部品を別に置く（`WIN_EDGE`）。
- 夜に灯る窓は、どの向きでも角の画素が欠けず、同じ列で形がそろうようにする（光る画素は 9 つの標本の過半で決まるので、端が画素の途中に来ると欠ける）。光らせる窓を作り、部品を全部置いた後に `litwin.align(P)` を呼ぶと、向きごとに画素の境へそろえた光る面を置き、隣の窓との間に光らない列を 1px 以上残す（連結のすき間で寄った真ん中の 2 枚が 1 枚につながらない）。検査は `vehicle_testlib.assert_even_windows`。使うのは船・飛行機と、側窓の灯る線路の車両（電車の世代 2 と広軌の客車は、使わなくてもそろっているのでそのまま）・路面電車・バス（#963・#1012）。窓の幅が少しずつ違う列は、光らせる幅をそろえる（`bus.py` の `LIT_W`）。
- 道路の車両は、`draw_vehicles.py` の辞書に `night_lights: True` を足し、`tools/blender/road_vehicle_parts.py` の `lit_lamps`（前照灯・尾灯を光る材質にする）・`tail_lamps`（トラックの後ろの尾灯を足す）を使う。`render.cells` を直に呼ぶ描くスクリプト（`render_bus.py`）は `render.light_vehicle` も呼ぶ。
- 線路の車両は、`night_lights: True` を表を書くスクリプト（`draw_trains.py`・`draw_narrow.py`・`draw_wide.py`・`draw_monorail.py`）の辞書に足し、`tools/test_special_colors.py` の `ALLOWED` に絵に出る灯りの色を足す。前の端と後ろの端で光らせる物を分けるときは、部品を作る向き（`sgn`）で材質を替える（`parts_emu.py` の `cab_face`）。窓を「光る面」と「上の端の元のガラス」に分けるときは、足す方の内側の面の深さを窓の枠とずらす（同じ深さだと、同じ平面で重なる組が増える）。光る面の上下の端は画素の境にそろえる（上下も左右も画素の 2/3 だと、四隅が画素の 4/9 になって光らず、夜に角の欠けた窓になる。真横の向きで見て、標本 1 つ分 = 線路の車両は 0.047m、道路の車両は 0.043m ずつ動かす）。

## 産業の敷地に置く車と重機

産業の敷地に置くトラック・フォークリフト・重機は、建物と同じ実寸（m）で作り、拡大を掛けない（鉄鉱山の重機と同じ。建物の戸や窓の大きさに合わせる）。道路を走る車両は `tools/vehicles.py` の決まりで拡大して描く（丸太のトラックは、実物 7.0×2.5m を長さ 1.89 倍・幅 1.40 倍・高さ 1.87 倍）ので、敷地の前の道を走るトラックは、敷地の中のトラックの約 2 倍の長さに見える。この差はそろえない（[#1242](https://github.com/128-bit-net/pak256/issues/1242) で決めた）。例外は植林地で、丸太のトラックと積み込み機は実寸の 1.2 倍のまま（`objects/industry/wood_chain/blender/parts_forest.py` の `MACHINE`）。

## 車庫

- モデルは `objects/station/depots/blender/`（`render_depots.py` が描く。[layout.md](layout.md) の「自前のインフラ」）。入口が南の形だけを書き、ほかの向きは裏返しも含めて回す。字や左右で形の違う印は描かない（裏返ると読めない）。
- 奥の絵の床は、道の絵の幅の外だけに描く（本体は道 → 車庫の順に描く）。
- 道の上に置く車庫は、裏の壁の下まで台か縁の石で覆う（覆わないと、道の絵の黒い縁がのぞく。#1520）。
- 奥の絵は、手前の絵が不透明な画素を手前の絵と同じにする（`render_depots.py` の `cover`）。上を高架が通る升では本体が手前も奥も高架の高さで切る（`simplan.cc` の `display_obj`）が、道がつながる北・西の隣の升が奥の絵だけを切らずに描き足す（`boden/grund.cc` の「display background s/e」の `display_obj_bg`。本体 `OTRP-KUTAv6` の f20199816 で確かめた）。奥の絵に屋根の裏の黒い面が残っていると、高架の向こうに黒い線が出る（[#992](https://github.com/128-bit-net/pak256/issues/992)）。
- 一番高い所は、上を通る高架・橋の床の下面（9.18m。`parts_depot.py` の `TOP`）より低くする。`check_depots.py` が見る。
- 夜に灯る窓は、材質を `night_lit` にする。`render_depots.py` が夜に灯る色（[player-color.md](player-color.md) の「夜と灯りの色」）を入れる。

## 車両（バス）

- 8 方向（`V.DIRECTIONS`）を 1 変種ずつ描き、`render_bus.py` が 2048×256 の RGBA のシート（`bus.png`）に並べる。透明な所は (0, 0, 0, 0)（建物の透明色 #E7FFFF ではない。`post.downsample(rgba=True)`）。
- 置き方は `tools/vehicles.py` の決まりそのまま（`lane_point`・`HEADING`。右側の車線・前の端が基準点）。親の空オブジェクトに倍率 (長さ 14.85/12、幅 1.22、高さ 1.30)（`length` 9 × 1.65m、前の仮の絵と同じ）。
- 検査は前の仮の絵と同じ（`tools/test_vehicle_road.py`: 外接矩形が決まりの位置の ±2px、全高 ±2px、帯の面積 5〜30%）。
- 会社の色: 窓の下だけ（#821。窓から上は淡い灰）。窓の下の面を前・左・右・後ろの 4 枚の面に分け、材質ごとに `player_mat` の段を付ける（前 = 段 5、左右の側面 = 段 4、後ろ = 段 3。前の仮の絵（`draw_vehicles.py` の `visible_faces`）の明るさ 1.0・0.85・0.7 と同じ）。下に塗る色（縁で混ざる色）は灰（`PLAYER_UNDER`）。ゲームでの帯は会社の色（既定は青）で出る。
- 扉は右側（進行方向の右。右側通行の道路で、停留所の側。判断 506）。前の戸が前輪のアーチにかぶらない配置にした。
- 灯り（前照灯・尾灯・行先表示）は昼に発光させて見せない（判断 508。前の仮の絵も光らない）。夜に灯すのは上の「夜の灯り」（路線バス `pak256_city_bus` から）。屋根は白（判断 508）。

## 車両（郵便・トラック・路線バス）

`pak256_city_bus`・`pak256_mail_truck`・`pak256_post_truck`・`pak256_lowfloor_bus`・`pak256_electric_bus`・`pak256_post_truck_2`・`pak256_coal_truck`・`pak256_log_truck`・`pak256_furniture_truck`（#763）。トラックの 2 代目 `pak256_coal_truck_2`・`pak256_log_truck_2`・`pak256_furniture_truck_2`（#1088）。3 代目 `pak256_coal_truck_3`・`pak256_log_truck_3`・`pak256_furniture_truck_3`（#1775。運転台と車台は `tools/blender/truck_1995_parts.py`）。鋼材のトラック `pak256_steel_truck`（#1185）。鋼材とタンクの 2 形 `pak256_road_steel_truck_1995`・`pak256_road_oil_truck_1995`（#1775。3 代目と同じ運転台と車台）。無人運転の 2 両 `pak256_road_coal_truck_2040`・`pak256_road_furniture_truck_2040`（#1775。運転台の無い前後の端と車台は `tools/blender/truck_2040_parts.py`）。ボンネット型のバス `pak256_bus_1930` と貨物のトラック `pak256_coal_truck_1930`・`pak256_log_truck_1930`・`pak256_furniture_truck_1930`・`pak256_steel_truck_1930`（[#1290](https://github.com/128-bit-net/pak256/issues/1290)。形の決まりは [art-style.md](art-style.md)）。ボンネット型郵便トラック `pak256_mail_truck_1930`（#1456。側面に封筒の印）。

- モデルは `objects/vehicle/road/<種類>/blender/<名前>.py`、描くスクリプトは `render_<名前>.py`（`tools/blender/render.py` の `road_vehicle`）。共通の部品は `tools/blender/road_vehicle_parts.py`（道路の車両と、積み荷をそろえる貨車の `wagon_parts.py` が読む。#762）。部品と `city_bus.py` は線路の車両の `vehicle_parts.py`（`hull`・`side_y`・`mesh`・`roof_profile`・`extrude_roof`）も読むので、そちらを直すと道路の絵も変わりうる。`city_bus.py` は `roof_parts.py` も読む（#1243）。
- 8 方向を 2048×256 のシートに並べる。積み荷の絵がある車両は、0 行 = 空、1 行目から積んだ絵（石炭は 4 行、長物用と混載は 3 行、鋼材は 2 行）。表（`.yaml`）は `draw_vehicles.py` が書く。
- 1 台の描き方: `python -X utf8 objects/vehicle/road/<種類>/blender/render_<名前>.py`（`--out` で出力先、変種を指定すると途中の絵だけを描く）。
- 検査は `tools/test_vehicle_road.py`（外接枠 ±2px は `draw_vehicles.py` の `parts`・`boxes` の形と比べる）と `tools/test_blender_art.py`。
- 屋根の丸みは `vehicle_parts.extrude_roof` を使う（線路の車両と共通）。両端の面と下の面の頂点は、なめらかにする上の面と分けてある。共有すると、端の頂点の法線に端の面の向きが混ざり、長さ方向に明るさの差が出る（路線バスの屋根で、両端の明るさが (233,236,240)・(162,165,170) になった。分けると中ほどは 217〜219 にそろった。客車の真横の屋根も、左寄り 140・右寄り 101 が、分けるとどちらも 131 になった。#774）。丸い屋根を自分で組むときも分ける。

- 郵便のトラック 2 形と鉄道の郵便車の側面には、白い封筒の印を付ける（`road_vehicle_parts.mail_mark`。縦横とも 9px ほど）。縮めた画面では、区画に会社の色の画素が 1 つでもあると区画全体がその色になるので、印は小さいと消え、側面の中ほどの細い帯や濃い線は点に散る。帯は箱の下の端に寄せ、戸の板は周りと同じ段、線は 1 段下だけにする（#1012）。

## 街の車

- 1930 年ごろの 3 種の形と色は `street_car.py`、1960 年より後の 9 種は `modern_car.py`。1930 年の色（`COLORS`）は、道路から浮かないように明るさと彩度を落としてある（#1012）。
- 車両の影は、不透明の暗い下回り（`shade`・`shadein`）で描く。#1010 の半透明は使わない（本体の縮小で区画ごと影に置き換わり、黒い塊になる。動く物なので、升に合わせて切れない）。

## 飛行機

- 線路の車両と同じ 512 のセル・8 方向の RGBA。大型機（777-300ER 級・A350-900 級）は 1024 のセル（原点 (512, 576)・位置合わせ -384,-384）で、描くスクリプトが `render.vehicle` に `cell=1024`・`timeout=3600` を渡す。車両の拡大は掛けない（実物の大きさ）。胴の真ん中が基準点。影は無い。会社の色の面は尾翼（区切り線と前の縁の帯は 1 段下）と窓の下の帯（元の絵に帯が無い機は胴に足した。窓の列の前後の範囲だけ）。尾翼と帯の下の色は灰（`parts_air.UNDER`）。曲面なので `common.player_zone` を使う（下の「会社の色」）。[#822](https://github.com/128-bit-net/pak256/issues/822)
- 表（`.yaml`）は `objects/vehicle/air/draw_aircraft.py` が書き、飛行機の絵は全部 Blender が描く（`draw_aircraft.py` は表だけを書く）。
- ジェット機を描くときは、`parts_air.py` の地肌・窓・翼とエンジンの部品（`jet_nacelle`・`pylon`・`stub`）を使う。格納式の脚と車輪は描かない（固定脚の `wheel`・`gear_leg` は Ju 52 級・DC-3 級だけが使う。#805）。選んだ案と値は [art-style.md](art-style.md) の 7 章。

## 路面電車とモノレール

- 256 のセル・8 方向の RGBA（2048×256）。`render.vehicle()` に `cell=256` を渡す（線路の車両の 512 のセルと違う）。置き方は線路の車両の決まり（線路の中心・車両の倍率）。
- 路面電車と市電は、形を `objects/vehicle/tram/tramcar/blender/parts_tram.py` が共有し、モデルは各物の `blender/`。モノレールは `objects/vehicle/monorail/monorail/blender/`。
- 表（`.yaml`）は `draw_tram.py`・`draw_monorail.py` が書く（PNG は書かない）。途中の絵の置き場は `tram_<名前>`・`monorail_monorail`。
- 集電装置は影と照り返しを出さない（屋根に黒い形や映りが乗る）。腕は拡大の後で約 2px（太いと腕の間の屋根がつぶれる）。
- モノレールは、裾の溝を抜き（holdout）の箱で埋めて、桁の通る切り欠きを透明にする。夜の窓は `litwin.align` で画素の境にそろえる（#1012）。裾の色はむらを付けず、どの向きでも本体の 8 段きざみで紫や緑に寄らない値にしてある（値を変えたら 8 段に落とした色で確かめる）。
- 会社の色（#820）: 窓の下の面を `player_paint` で色1 にし（路面電車・市電は `parts_tram.build_tram`、モノレールは `monorail.build` の終わり）、車体を `gap.trim_ends` で前後 0.146m 短くする。戸は窓の下の半分（色1 の 2 段下）と上（灰）の 2 つの箱に分けて、窓の縁に色のかけらを残さない。
- 検査は `tools/test_vehicle_tram.py`・`test_vehicle_monorail.py`（外接枠 ±2px、集電装置が架線に届く）と `tools/test_blender_art.py`。
- 選んだ形と値は [art-style.md](art-style.md) の 8 章。

## 船

- 8 方向の RGBA。車両の拡大は掛けない（大型船は実物の 0.47 倍）。胴の真ん中が基準点、喫水線が z = 0。影は無い。会社の色の面は、船体の側面（喫水線の帯の上。色1）と煙突の本体（上の暗い帯を除く。色2）。下の色は灰（`parts_ship.UNDER`）。舷窓・小型の 2 隻の錨の穴は `parts_ship.keep` で会社の色から守り、大型の 2 隻の錨の穴・錨・車の扉の枠と貨物船の錨は色1 の一番暗い段にする（`parts_ship.fittings` の `mark`）。曲面なので `common.player_zone` を使う（下の「会社の色」）。[#822](https://github.com/128-bit-net/pak256/issues/822)
- `render.vehicle()` に `cell`（大型船は 768）と `rows`（貨物船は `("empty", "Kohle", "Eisenerz")`。モデルの変種は `"<行>_<向き>"`）を渡す。
- 表（`.yaml`）は `objects/vehicle/water/draw_ships.py` が書く。大きさを変えるときは、表とモデルの定数の両方を直す。選んだ案と値は [art-style.md](art-style.md) の 9 章。

## 停留所（バス停・トラックの荷役所・路面電車の停留所）

[#846](https://github.com/128-bit-net/pak256/issues/846)。8 列（向き。バス停と路面電車の停留所は 16 列）× 5 行（0 行 = 後ろ、1 行 = 前、2 行 = 道具の絵、3・4 行 = 雪の後ろ・前）のシート。

- モデルは `objects/station/road_stops/blender/{bus_stop,truck_stop}.py`・`objects/station/tram_stops/blender/tram_stop.py`、共通の部品は `objects/station/blender/parts_station.py`、バス停と路面電車の停留所の手前の待合室（向き 8〜15）の部品は `objects/station/blender/parts_near.py`、シートを組むのは `objects/station/blender/stop_sheet.py`（Blender の外）。描くスクリプトは各 `blender/render_<物>.py`。表（`.yaml`）は `draw_stops.py` が書く（このスクリプトは書かない）。バス停・路面電車の停留所の絵を描き直したら、その置き場の `draw_stops.py` も流す（両側の待合室の停留所の絵を組み直す）。
- 変種は `b<向き>`（後ろの絵）・`f<向き>`（前の絵）・その雪の絵（名前の後ろに `_snow`）・`icon`（道具の絵の元）。向き 0〜7 は `draw_stops.py` の `LAYOUT`（軸 NS・EW と連なりの端）。バス停と路面電車の停留所の 8〜15 は同じ並びで、待合室が道の手前の側にある（[#1319](https://github.com/128-bit-net/pak256/issues/1319)・[#1320](https://github.com/128-bit-net/pak256/issues/1320)）。道具の絵の元も会社の色で描き、`tools/tool_art.py` の `tool_icon` で 192px の四角にする（[#1162](https://github.com/128-bit-net/pak256/issues/1162)。会社の色の縮め方は [player-color.md](player-color.md)）。
- 位置と大きさは前の絵（PIL）と同じ値（歩道の c の範囲・屋根の範囲・高さ）。縁石より内側（道路の中央の側）には何も置かない（`tools/test_stations.py`）。
- 屋根と会社の色（[#1011](https://github.com/128-bit-net/pak256/issues/1011)）: 灰の折板（筋の間隔 1.2375m）で、縁だけを色1 にする（手前の 2 辺の縁は幅 0.45m、奥の 2 辺は 0.3m）。色2 は無い。`parts_station.player_roof`。道具の絵の屋根も同じ。
- 歩道の色は、街の道路の歩道（前の絵の `CONCRETE` (172, 170, 164)・縁 (190, 188, 182)）に、描いた後の画素が合うように材質を決めた（つなぎ目が出ない）。
- 屋根の下の影で奥のガラスとベンチが見えなくなるので、ベンチは道路の側の端に置き、時刻表は屋根の外の柱に立てる。標識の丸板は直径 1.2m。

## 線路の駅

[#847](https://github.com/128-bit-net/pak256/issues/847)・[#848](https://github.com/128-bit-net/pak256/issues/848)。線路の駅 4 種（地上の旅客・貨物、高架の旅客・貨物）と、狭軌・広軌の駅（線路の地上の旅客・貨物と同じモデル。道具の絵の地の色だけが違う）、モノレールの駅 2 種。16 列 × 5 行（雪の行は停留所と同じ）のシートで、列 8〜15 は線路の奥のホーム（向きの番号は 0〜7 と 8〜15 が入れ替わる。片側ホームは 0〜7 が奥。[stations.md](stations.md)）。描くのはすべて `rail_stops/blender/render_rail.py`。

- モデルは `objects/station/rail_stops/blender/<物>.py`、共通の部品は `blender/parts_rail.py`（`parts_station.py` を使う）、描くスクリプトは `blender/render_rail.py`、寸法は `objects/station/rail_stops/layout.py`（Blender の外の検査も読む）。表（`.yaml`）は `draw_stops.py` が書く。
- モノレールの駅のモデルは `monorail_stops/blender/`（共通の部品は `parts_monorail.py`）、寸法は `monorail_stops/layout.py`。車両の床の高さ（2.4m）のホームが車両より手前にあるので、手前の向きでも前の絵に入れる。後ろの絵は、地上は線路の側の柱だけ、高架は空。高架のモノレールの駅にも街灯がある。
- 手前のホーム（シートの列 0〜7。以下はモノレール以外）は、後ろの絵がホーム、前の絵がホームの上の物。奥の向きは c の符号を替えて全部を後ろの絵に描く。相手の層の物はカメラからだけ隠して置き、屋根や柱の影を落とす。
- 会社の色（案 B）: 屋根は灰、屋根の縁の帯が色1、駅名の板の面が色2。
- 屋根は `parts_rail.roof` の引数で、端の帯と雨どいを外せる。筋の間隔 1.2m はタイルを割り切る。
- 旅客の駅（地上・高架・モノレール。狭軌・広軌は地上の線路の駅と同じモデル）は、隣のマスと屋根をつなぐ（[#850](https://github.com/128-bit-net/pak256/issues/850)）。共通の部品は `parts_rail.joined_roof`。隣へ続く側は屋根をタイルの端まで伸ばし、南・東の側は端の帯を隣へ少し出す。柱（6.6m ごと）・ベンチ（13.2m ごと）はタイルを割り切る間隔にし、駅名の板と街灯は 1 マスに 1 つずつを交互に置く（貨物の駅も板と街灯は同じ位置）。時計は屋根の外に出る南・東の端（と単独）のマスだけ。影は、続く側にカメラから隠した隣の駅の物（`RailScene.neighbors`）を置いてそろえる。
- 本体は端の絵を隣の有無だけで選び、隣の駅の種類を見ない。貨物の駅が隣でも、旅客の駅はつながった絵になる。隣を撤去すると、端の閉じた絵に戻る。
- 手前の向きでは線路と反対の側の壁がベンチを隠すので、壁は中央の風よけだけにし、ベンチは屋根の下の、風よけの両側に外向きで置く。
- 線路の高架の駅は、全部の物を欄干の内側（c ≦ 6.2m）に収める。街灯は置く幅が無いので付けない。旅客の駅の奥の向きは、駅名の板を外端に置くと屋根に隠れるので、線路の側の屋根の縁の下に立てる（モノレールも同じ考え）。
- 高架のモノレールの駅の奥の向きは、走行路の桁が脚より手前にあるので、桁の形の holdout で脚をくり抜く。長さは 1 マス分（隣の桁に隠れる所は、後から描く隣の桁が覆う。広げると、行き止まりで脚に穴が開く）。

## 港

港の絵（`objects/station/ports/`。[#849](https://github.com/128-bit-net/pak256/issues/849)）は、`blender/<物>.py` がモデル、`blender/render_ports.py` が描いてシートに組む。表（`.yaml`）は `draw_ports.py` が書く。夏と雪の 2 枚を持つ（下の「駅・停留所・港の雪」）。

- 共通の部品は `blender/parts_port.py`（板・係船柱・会社の色の面・道路の軸の座標）、大型の港の床と壁は `blender/deck.py`。向きと升の辺の決まりは `layout.py`（Blender の外の検査と共有）。
- 大きさ・位置・向きは、#849 の前の数式の絵に合わせる（サイトの「船・港」の寸法の表）。桟橋の杭と係船柱、大型の港の係船柱と防舷材の形は、見本で見てもらった形に変えた（寸法は表のとおり）。
- 同じ平面・同じ高さの面を重ねない（壁と笠石と床は 0.02〜0.03m ずらし、陸の側と隣の無い脇の帯は、船が着く辺の帯と重ねない）。重ねると色のかけらや点々が出る（#849 の見本）。
- 隣へ続く辺には笠石を置かず、半分の幅の目地を置く（笠石を置くと床の境目に明るい線が出る）。
- 道具の絵は `icon` の変種から作る。会社の色は建物と同じ所に入れる。
- 岸壁の上屋と木箱の細かい部品（下見板の壁・シャッター・窓・戸・縦樋・屋根の筋・軒樋・木箱の板）は `blender/parts_quay.py`（[#1011](https://github.com/128-bit-net/pak256/issues/1011)）。描き込みの細かさは船の車庫に合わせ、1px より細い線は作らない（窓の桟は車庫と同じく細い）。窓は夜も灯さない（灯りの数を前と同じに保つ）。

## 駅・停留所・港の雪

[#1026](https://github.com/128-bit-net/pak256/issues/1026)。絵は夏と雪の 2 枚で、雪の絵は雪の気候と雪線の上でだけ出る（下の線路・道路・地面の雪と同じ時に切り替わる。4 枚にして暦の冬にも出すと、まわりの地面と合わない）。雪の量は、街の建物の冬の屋根にそろう多めの案にした（少なめの案は、屋根の筋に雪がまだらに残って傷みに見えた）。

- 通る所は床を出し、雪は縁と裏に寄せる。船が両側に着く大型の突堤は真ん中に寄せる。同じ太さの帯はロープに見えたので、大きさの違う山を突堤の全体で 1 つの配置にした（`ports/blender/deck.py` の `JETTY_HEAPS`）。
- 雪の部品は `objects/station/blender/parts_snow.py`。モデルは `with_snow` で変種に雪を足す。夏の変種の場面は変えない。
- 夏の升の画素は変えない。シートを描き直すと GPU の揺れで夏の画素も少し変わるので、雪の行だけを足すときは、夏の行を前の PNG から写す。

## 空港の建物

空港の建物 4 種（`pak256_airport`・`pak256_hangar`・`pak256_airport_large`・`pak256_hangar_3x3` と口の升の `pak256_hangar_3x3_bay`。[#901](https://github.com/128-bit-net/pak256/issues/901)。夏と雪の 2 季節）は、`objects/airport/blender/` のモデルと `render_airport.py` が描く。モデルは向き 0 だけを書き、`parts_airport.py` の `Site.finish` が残りの向きへ回す。3×3 の格納庫は全体を 1 枚で描いて升に切る。決まりは [airport.md](airport.md) の「建物の絵」。

面のまだらは、色の差が 1 段（8）に満たないと同じ段に落ちて一枚板に見えることがあるので、昼の色で 8 以上の差を付ける（AMI の [pak-image-color.md](https://github.com/128na/simutrans-addon-dev/blob/main/docs/reference/pak-image-color.md)、遷車台の雪で確かめた物）。

本体は色を R・G・B とも 8 段きざみに落とすので、暖色寄りの灰色の広い面は、境目をまたぐと赤紫や黄緑のまだらになる。元の PNG では見えないので、絵はゲームの画面か、8 段に落とした色で確かめる。空港の建物は、描いた後に `render_airport.py` の `level_greys` で段をそろえる（`tools/test_air.py` が見る。2026-12-22、[記録](records/2026-12-22_airport-building-redraw.md)の「舗装のまだら」）。そのほかの絵の共有の処理は `tools/greys.py`（建物・駅・港などは描いた後に `level_art`。幅の表も同じファイル。灯りのある物は、灯りを置く前にかける。`tools/test_greys.py` が見る）。赤紫に寄る画素は `level_greys`（建物など）、緑寄りのまだらも出るコンクリートの面は `level_steps` を使う（[#953](https://github.com/128-bit-net/pak256/issues/953)）。道の絵で掛かるのは、`ami_way_hooks.LEVEL_KINDS` の kind（モノレール。シートの全部）と `DECK_KINDS` の kind（橋・高架・坑口。足した部品のマスクの中だけ）。塗って描く道の灰色は、赤と緑が同じ段に入る値にする。大型の滑走路・誘導路の路肩は、(152, 150, 144) だと画面で (152, 144, 144) の赤紫に寄った（2026-12-22、[#925](https://github.com/128-bit-net/pak256/issues/925) でゲームの画面の画素を数えた）。今の舗装の色は `objects/airport/pavement.py` が決め（`draw_airport_large.py` の `SHOULDER` は材料の目印）、灰色のそろえ方は [airport.md](airport.md) の「舗装の絵」。進入灯の灯の列は `objects/airport/blender/render_lights.py` が描く（同じ節）。

## 砂利の線路

部品は `tools/ami_way_rail.py`（地上の線路と、高架・橋・坑口の床の線路。[#954](https://github.com/128-bit-net/pak256/issues/954)、[記録](records/2026-12-23_rail-redraw.md)）。

- 砕石は画面で 2〜3px の石を 1 個ずつ立体で並べる。1px の粒は、本体が色を 8 段きざみに落とすと虫食いの模様になる。
- まくらぎは濃い茶色の木、砕石は明るい灰色。狭軌の砕石は土の色に寄せ、レールはくすませて、上に重ねる標準軌のレールと見分ける。
- 床の上の線路の部品名は、床の部品（`tools/ami_way_deck.py`）の名前と重ねない。材質が名前で効くので、重なると壁の色が替わる。
- 升の辺で切る部品は、坂に合わせて `assemble` でずらした後に切る。先に切ると、坂の上の端で砕石が桁の前へ垂れる。
- 床の上の灰色のまだらは、床の部品のマスクの内と外で分けてそろえる。

## 道のコンクリート

モノレールの軌道と、高架・橋・坑口のコンクリートは `tools/ami_way_concrete.py` の `concrete`（[#942](https://github.com/128-bit-net/pak256/issues/942)・[#953](https://github.com/128-bit-net/pak256/issues/953)、[記録](records/2026-12-23_monorail-redraw.md)）。引数は [layout.md](layout.md)。

- 細かい粒は入れない（本体が色を 8 段きざみに落とすと、虫食いの模様になる）。型枠の跡・雨だれ・大きなむら・高さごとの明暗で質感を出す。
- 灰色のそろえ方と検査（モノレール・高架・橋・坑口）は [layout.md](layout.md)。

## 道路・軌道・運河の面

部品は `tools/ami_way_surface.py`（[#988](https://github.com/128-bit-net/pak256/issues/988)、[記録](records/2026-12-23_road-canal-redraw.md)）。

- 舗装の地は 1 つ（`asphalt`・`BASE`）。街の道路はわだちと細かいひびに側溝と横断歩道を重ね、街どうしの道路はわだちと細かいひびだけにして見分ける。軌道は、レールの間が同じ舗装で、レールの外が敷石（石の軌道 `pak256_tram_track_cobble` は、床が石畳の道と同じ石。#1464）。
- 舗装には、描いた後に 1 画素の粒を入れる（`ami_way_hooks.grain_pavement`。[#1193](https://github.com/128-bit-net/pak256/issues/1193)）。緑に濃淡を足して R・G・B を同じ段に丸めるので、色みは出ない。材質のまだらで粒を作ると、縁の混ざった画素だけ 1 色ずれて青や赤紫に寄るので、粒は材質に足さない。濃淡の表はどの絵もセルの同じ位置で引く（道と橋・高架の境で粒がそろう）。横に長い粒や 2px の粒は、等倍で短い横筋や黒い染みに見える。
- 土の道とコンクリートの道は、この粒でなく専用の関数（`ami_way_hooks.level_dirt`・`level_concrete`。[#1616](https://github.com/128-bit-net/pak256/issues/1616)）が、8 段きざみの段の数を 3 色に同じ量だけ足し引きする（色味は変わらない）。土は粒と小石、コンクリートは骨材の粒・ひび・目地の欠け・穴で、強さは `ROAD_GRAIN`。模様は隣の升のずれ（縦 64・横 128px）で一致する表から引くので、升の境で切れない。大きなしみと目立つ 1 点は、直線で升ごとに並ぶので作らない。
- 材質の模様は 2px 以上か、1 段だけの弱い差にする。大きいむら・波・目地は、縮小で縞や点線に見えない濃さに抑える。
- 直線の升の決まった位置の模様は置かない（升ごとに同じ物が並んで見える。#1125 で継ぎはぎの四角を外した）。
- 街の道路の丁字・十字には、口ごとに横断歩道（`crosswalk_paint`）を描き、丁字・十字の升の中には中央線と停止線を描かない（手で選ぶ分岐の絵も同じで、通常の絵とほぼ変わらない）。停止線は、両側の車線を横切ると升目に見え、片側だけでは左右の通行のどちらかで逆になるので使わない（[記録](records/2026-12-25_road-crosswalk.md)）。
- マンホールは丁字・十字だけ。
- わだち（中心から 4.0 と 5.9 の帯 2 本）は左右の車線に同じように描き、丁字・十字でも区間と同じ位置で切らずに通す（`junction_ruts`）。右左折は、隣り合う口の帯を弧で結ぶ（丁字の枝の帯は両側の弧に分かれる）。弧の両端は升の辺で区間の帯と位置・向きをそろえるので、短い切れ端に見えない。重なりは濃い方を取り、足さない（[#1220](https://github.com/128-bit-net/pak256/issues/1220)）。
- 曲がる車は、升の中を辺の車線の点から点へ斜めにまっすぐ進む（本体の `calc_set_direction`）。弧は角を中心にした円弧から車の線の側へ寄せる（`TURN_BEND`）。小回りを寄せすぎると歩道の角の上に乗って消え、大回りを寄せすぎると十字が格子に見える。大回りは小回りより薄くする（`TURN_WIDE`）。0.7 では舗装の 2 段の明るさにほとんど出ない。まっすぐ抜ける帯は升の中ほどだけ薄くする（`TURN_THROUGH`）。左右の通行で車の線の集まりは同じなので、絵は通行の向きで変えなくてよい。今の値では、弧は車の線（斜めの直線）より小回りで約 1.8m、大回りで約 4.0m 升の中心寄りを通る。寄せきらないのは、歩道の角で消えることと、十字が格子に見えることを避けるため。
- わだちは舗装の 2 段の明るさでしか出ず、粒を入れた後は升の広さで見た平均の帯になる（粒を入れるときに、地との差を 1.2 倍にする。大きくすると黒い点のつながりに見える）。道の種類の差は濃さでなく帯の幅で付ける。むらを強くすると、帯が切れて升ごとに同じ点線が並ぶ（`ROADS` の `mark`）。
- 車線の片側だけに帯を置かない（上りと下りで道が違って見える。#1159）。
- 舗装の材質は、平らな面より明るくなる向きの坂だけ、平らと同じ光にする（`material` の `level`。粒そのものは変えない）。太陽（南西）に向く急な坂では地が明るくなり、粒が 8 段目に入って灰色のまだらになる（#1159）。暗くなる向きの坂は変えない。
- 舗装の地は、8 段きざみの 5・6 の段で描き、粒で 3・4 の段を少しまぜる。7 の段は、いちばん暗い夜に赤だけが 1 段上がり、赤紫のまだらに見える（本体の夜の表の切り捨て）。`ami_way_hooks.level_pavement` が 6 に下げ、粒も 6 の段で打ち切る。
- 本体は色を R・G・B とも 5 bit（8 段きざみ）で持つ（本体の `descriptor/writer/image_writer.cc`）。粒の量を数えるときも、緑を 6 bit で数えない。
- 夜は、5 bit の色に倍率（R・G は 0.75 の n 乗、B は 0.83 の n 乗。夜の深さ n は 1〜4）を掛けてから画面の 565 に切り捨てる（`display/simgraph16.cc` の `calc_base_pal_from_night_shift`）。R は 8 きざみ、G は 4 きざみになるので、昼に R と G が同じ値の灰色でも、段が違うと夜の G−R は 0 か 4 に分かれ、並べると 0 の側が赤茶・紫寄りに見える。G−R は n = 1・2・3・4 の順に、(168,168,160) が 4・4・4・4、(144,144,144) が 4・0・4・4、(152,152,144) が 0・4・0・0、(160,160,152) が 0・0・0・0（計算。ゲームで見えたのは舗装の目地と暗い平板。[PR #1311](https://github.com/128-bit-net/pak256/pull/1311)）。舗装の夜の色むらを減らすには、並べる面の昼の段を、この値がそろうもの（(168,168,160) と (144,144,144) は n = 2 だけが違う）にする。
- 道路の跳ね橋の床は、写す道路の絵の代わりに専用の床（鋼板に薄い舗装。白線なし）にする。橋は速さで選ばれ、道の種類を見分けられないため（コンクリートの道は街どうしの橋になる）。昼の明るさは石畳の道の平均と同じ 96、床の両端に明るい伸縮装置の線（奥の端は、AMI が奥の辺の外を埋める帯のいちばん外に描く）、3.3 単位（タイル 1 辺 = 10）ごとの合わせ目。雪は、道のセルが夏より明るい分だけ白を混ぜる（`ami_way_crossing.deck_texture`・`deck_cells`）。起こした床は光によらず 1 段暗い 88 の 1 色（`LEAF_RGB`。下りた床と同じだと折れ目が見えない）。線路と路面軌道の橋はまくらぎが床を覆うので変えない（[#1657 の記録](records/2026-12-31_canal-bridge-deck.md)）。

## 冬の絵

PNG は夏（左）・冬（右）の 2 枚並び（[buildings.md](buildings.md) の季節の絵。夜の灯りのある物は下に front のコマの行が足る）。冬は、屋根に雪が載った絵: 戸建ては瓦と同じ 0.5m ごとの雪の塊で、棟と軒先に厚みと垂れを付け、瓦の段の線が浅く読める。オフィスは屋上の面・パラペット・設備の上に雪。壁・窓・庇・植え込みは夏と同じ（差は照り返しのノイズ程度）。地面は描かない。

丸太・枕木・鉄骨・石炭の粒のように雪の板を載せられない物は、上を向く面に雪の色を混ぜる（`objects/industry/blender/parts_coal.py` の `snowy`。石炭の山の斑は `coal_snow`）。石炭の山は面の向きだけで混ぜると白と黒のざらつきになるので、数 m の斑で載せて粒を黒く残す。

木は、枝の房の頂点に雪の載りやすさ（背の中ほどが 1、縁の小枝が 0.12）を持たせ、上を向く面と掛けて雪の色を混ぜる。縁と先に緑が残る。丸太の山の一番上の段は、丸みに沿ってうねる 1 枚の雪にする（植林地の `log_snow`）。

細い物の小さい基礎（送電線の鉄塔の足の 0.56m 角）には、丸い雪の山を置かず、基礎の上の薄い蓋（厚さ 0.1m の角を丸めた板）を載せる。半径 0.6m の半球は基礎より大きく、等倍でも 1/2 でも白い玉に見えた。低く広い山（高さ 0.16m）も白い粒が残った（[#1631](https://github.com/128-bit-net/pak256/issues/1631)、2026-12-30。降雪の台地で比べた[案の画面](records/2026-12-30_mast-snow-feet-screens/candidates.png)と[全向きの画面](records/2026-12-30_mast-snow-feet-screens/all-masts.png)）。

ひさしの下と、除雪した道には雪を載せない。夏だけの線（駐車の枠）は、冬に描かない。

## 会社の色

会社の色にする面は、材質に `common.player_mat(材質, 段)`（段 0〜7。暗い方から）で印を付ける。補助色（色2）の面は `player_mat(材質, 段, sub=True)`（マスクの値は 9〜16。置き換えは `playercolor.PALETTE`＝色1 の 8 段 + 色2 の 8 段。#809）。`run.py` は印のある物があれば、全部の面を発光の単色に替えて（会社の色の面は 段 + 1、ほかは 0）、1 サンプル・縁のぼかし無しで `<変種>_mask.png` を描く。1 画素が 1 つの面だけを映すので、`post.py` が縮めるときに `tools/playercolor.py` の `Mask.apply`（3×3 の多数決）に渡し、マスクの所を色1 か色2 の 8 段にする。決まりは [player-color.md](player-color.md) のとおり（半透明にしない・縁に混ざる下の色は灰色などにする）。

- 面の向きで明るさが変わる面（日向と日陰）は、段が違う。材質を面ごとに分けて、段を渡す。1 つの物（車体の箱・凸包）の面を向きで分けるときは、`common.player_paint(親, {材質: 段のずらし})` を形を作った後に呼ぶ。親のローカル（x = 前）での法線で、前 5・側 4・後ろ 3・上 6・下 2（`FACE_STEPS`）に段のずらし（戸は −2 など）を足した段の材質に替え、下に描く色は `PLAYER_UNDER`（灰 0.20）にする（電車 4 形。#814。旅客車の世代 1 の 5 両。#815）。連結する車両は `end_cap=(高さ, 材質)` で、妻・前面の肩の下の帯を会社の色にせずその材質（屋根の灰か暗い色）にする（面をその高さで切る。形は変えない）。渡さないと、ゲームで連結の継ぎ目の屋根のすき間から、後ろの車両の妻の上端（段 5）が会社の色の 1px の点線にのぞいた（#814）。
- 曲面の物（船体・煙突・飛行機の胴と尾翼）は `player_paint` の面の向きでは足りないので、材質に `common.player_zone(材質, 段, sub, z, x, shade, k, extra)` で指定する（#822）。`run.py` のマスクの描き出しが、画素ごとに段を決める。
  - `shade`: True は物のローカルの法線（前 = +k・後ろ = −k・上 = +2。`FACE_STEPS` をなめらかにした物）、`"screen"` は画面の左右の向きの法線（縦の円柱が画面の縦の 2〜3 本の帯になる。煙突）、False は一定。`k` は法線の効きで、船体は 0.7（1.0 だと船首で段の境が縦の直線で切れ、板を貼ったように見えた）。
  - `z`・`x`: 物の座標の高さ・前後の範囲だけを会社の色にする（船体は喫水線の帯の上、飛行機の帯の無い機は窓の下の高さと窓の列の前後）。範囲外はマスク 0。
  - `extra(N, L, obj, v)`: 段の節点を直す関数（尾翼の区切り線・前の縁の帯を 1 段下げる。`parts_air.company_tail`）。同じ Blender の中だけで有効。
  - 会社の色の面の下は灰（線形 0.2）で描く（縮めた縁に混ざる色。どの会社の色にも合う）。
  - `common.player_keep(材質)`: 会社の色の面の上の小さな物（舷窓・錨の穴）を守る。マスクの値 254（`playercolor.KEEP_BLEND`。前照灯用の `keep_color` の 255 とは別）で、`Mask.apply` は守る面の割合だけ暗い色（`playercolor.KEEP_COLOR`）を会社の色に混ぜる（元の絵の舷窓と同じ、縁がなめらかな丸い点になる。守らないと、会社の色に食われて 1〜3px の不ぞろいな点になった）。
- 戸建て・オフィスには、会社の色にする面は無い（前の PIL の絵にも無かった。街の建物は持ち主が無く、最初の会社の色で出る）。マスクの仕組みは、バス（#682）の帯で使う。仕組みの検査は `tools/test_blender_art.py`（縮めたマスクの段の色）。Blender でのマスクの描き出しは、灰色の立方体に段 5 の帯を巻いて確かめた（2026-12-19。マスクの値は 0 と 6 だけ、縮めた絵の帯が段 5 の色1 になった）。実際の絵に入れるのはバス（#682）から。車体の主な塗りに入れたのは電車 4 形（`pak256_emu`・`pak256_emu_trailer`・`pak256_emu_2`・`pak256_emu_trailer_2`。#814）から。旅客車の世代 1 の 5 両（#815）も同じ作り。色2（値 9〜16。#809）は、使い捨ての見本の描きで、値 11〜14 の面が混ざらず描けたのを確かめた（2026-12-21）。色2 を本番の絵に入れたのは郵便車（`pak256_mail_van`。#819）が最初で、郵便のトラック 2 形（#821。箱の車体。段 3〜6 が出る）も同じ。値 9・16 の実描画は確かめていない（計算上は 1〜16 が区別できる）。バス 2 形は窓の下（#821）、貨物のトラック 3 形は運転台（#821）に会社の色1 を入れた。
- 会社の色の面の中にある小さな物（前照灯など。数画素）は、材質を `common.keep_color(材質)` にする。マスクの値 255（`playercolor.KEEP`）で描かれ、その物が 1 点でも映る画素は色に塗り替えない。付けないと、縮めるときの多数決で縁の画素が色に変わって灯りが欠ける（路面電車・市電で起きた。#820）。灯りは、会社の色の面の前の面より前へ出す（モノレールで、帯の裏に埋まって消えた）。

## 描き直しの確かめ

- Blender の絵は CI で再現できない（CI は Pillow と makeobj だけ。Cycles の画素は Blender の版・装置（GPU・CPU）で変わりうる）。PNG は git に入れ、描き直しの確かめは手元の `python -X utf8 tools/redraw_check.py --blender`（`--changed` を付けると、変えたファイルを使う物だけを流す。[layout.md](layout.md)。許す幅は下の「検査の許す幅」）。
- 流す物の絞り方: `--changed` は、訳の表（`text/`）の変更が理由で選ぶ物は無い（描くスクリプトは読まない。追いきれない読み方のあるスクリプトは、何を変えてもいつも選ぶ）。名前で絞るときは、ファイル名・フォルダ名・種の名前がちょうど合う物があればそれだけを選ぶ（`render_rail` は駅の 1 本）。無ければ部分一致になり、その旨と本数が最初に出る。流す前に、選んだ本数と一覧が出るので、想定より多ければ止めて絞り直す。
- 「絵が変わっていないこと」を GPU の順番を待たずに確かめるときは、直す前と後の木を `git archive` で作業フォルダの外へ書き出し、両方を `PAK256_BLENDER_DEVICE=cpu` で描いて画素を比べる（CPU の描きは、同じ物なら画素まで同じになる）。書き出した木からは隣の AMI の道具が見えないので、`AMI_REPO` に simutrans-addon-dev の場所を渡す（渡さないと、Blender の枠も GPU の鍵も見ずに流れる）。コミット済みの GPU の絵とは比べない（装置が違うと画素が違う）。
- 描く: `python -X utf8 objects/city/town_buildings/blender/render_buildings.py`（Blender が要る。`SHEET_BLENDER` か PATH。約 2 分）。途中の絵とログは `build/blender/town_buildings/<名前>/`（git 無視）。
- 描いている間も端末やゲームが遅くならないように、Blender は優先度「低」で動く（Windows だけ。[`priority.py`](../tools/blender/priority.py)。道・橋の `tools/ami_way.py` も同じ）。GPU で描く Blender だけは、既定が `normal`（下げない。[#1750](https://github.com/128-bit-net/pak256/issues/1750)）。「通常以下」だと、CPU がほぼ埋まった時に起動と組み立てがほとんど進まず、GPU の鍵を持ったまま止まってほかの描画も待たせた。鍵を持つ間だけ上げる形は、鍵の前の起動と組み立てが進まないので、ほとんど縮まなかった。環境変数 `SHEET_PRIORITY` で `low`（低）・`below_normal`（通常以下）・`normal`（下げない）に決められる（名前と値は AMI と同じ）。描いている間にほかの作業が遅くなったら、`SHEET_PRIORITY=below_normal` を付けて流すと、GPU の描きは前の「通常以下」に戻る（同じ変数は CPU の描きと道・橋にも効き、そちらは「低」から「通常以下」に上がる）。
- Blender はマシン全体で 16 枠まで。[`render.py`](../tools/blender/render.py) は CPU で描く 1 本で AMI の枠を 4〜8 個取り、枠の数 × 1.5 を `--threads` に渡す（Cycles は 1 本でもコアを全部使うため。[`slots.py`](../tools/blender/slots.py)）。GPU で描く 1 本は枠 2 個（`--threads 3`）を取り、描く間だけ GPU の鍵を持つ（下の「描く装置（GPU・CPU）」）。道・橋の `tools/ami_way.py`（AMI の Eevee の描き）は 1 本 1 枠で、`--threads 1` を渡す（#798。測り: 4 個を並べた描きで CPU の時間が 90 秒 → 77 秒、全体は約 31 秒で同じ、1 個だけの描きも 7.2 秒で同じ。絵は画素まで同じ）。出力のフォルダは絶対パス（相対だと Blender を起動したフォルダに書く）。

### 並べて流す

`redraw_check.py --blender` は単位を 1 本ずつ流し、`--jobs 2` のように指定すると並べて流す（既定を 1 にしたのは、CPU がほかの処理で埋まった PC で 2 本が縮まなかったから。[記録](records/2026-12-25_redraw-scene.md)）。同じ物のフォルダに書く単位は 1 本ずつ流し、街の建物の種は並べる。GPU で描くのは 1 本ずつのまま（枠と鍵は `tools/blender/render.py`）で、組み立てと後の処理が重なる。差の有無と `--resume` の記録は、単位の置き場ごとに決める。どの単位の置き場でもない所が変わった回は、`--resume` の記録を残さない。

### 場面が同じ物は描かない

`redraw_check.py --blender --changed` は、変わったのが Blender の中だけで読むモデル・部品なら、基点の写し（`build/redraw/scene/`）と今の木の両方で描かずに組み、描くはずの 1 枚ごとの場面の中身（物・メッシュ・材質のノードと値・光・カメラ・描く設定・タイル番号の絵やマスクのための差し替え）が全部同じ物は描かない（[#1143](https://github.com/128-bit-net/pak256/issues/1143)。`tools/redraw_scene.py`・`tools/blender/scene_digest.py`）。小数は 1e-5 の刻みで比べる（角の丸め（BEVEL）の UV が、組むたびに 1e-7 ほど揺れる）。基点の値は取っておくので、2 回目からは今の木だけを組む。街の建物の足元（`ground.py`）のように物の間で共有するモデルは、その物の名前で始まる変種（と `ref`）だけを組む。

コメント・空行・説明文だけを変えた `.py` は、変わっていないと数えるので、下の理由にならない（[layout.md](layout.md) の「使う絵だけを自動で選ぶ」）。

次のときは、今までどおり描く。

- 変わったファイルに `.py` 以外の物（絵・表・dat・json）がある。
- 変わった `.py` を、描くスクリプトが Blender の外で読む（後の処理など）。
- 描き方のファイル（`run.py`・`device.py`・`render.py`・`post.py` など）か、`common.py` の描く設定・描き出し・マスクの関数が変わった。
- 読み方を追いきれない、値を作れない。

Blender・ドライバ・Pillow の版を替えたことは git の差に出ないので、そのときは `--changed` を付けずに全部を描く。比べを使わず、選んだ物を全部描くときは `--no-scene`。`--exact` では使わない。

## 物を足すとき

0. **作業の前に [art-style.md](art-style.md) を読む**。似た物（建物・道路の車両・線路の車両）の観点と選んだ案・値・落とした案を下敷きにして、見た目をそろえる。ラウンドで新しく選んだ案は、作業の後に同じ表に足す（[art-style.md](art-style.md) の 6 章）。
1. モデルを `objects/<種類>/<物>/blender/<名前>.py` に書く（部品は同じフォルダの `parts.py` か、複数の種類で使うなら `tools/blender/` に）。
2. 描くスクリプト（建物は `render_buildings.py` の形。線路の車両は `render.vehicle()` を呼ぶだけの `render_<物>.py`。8 方向のうち一部だけを描くと PNG は書かず、分けて描いた後は `--assemble`）を書く（`tools/redraw_check.py` は `blender/` の置き場から見つけるので、一覧には足さない）。Pillow の描き方がある物は、その物の描く関数を外し、表だけ書くようにする（`draw_buildings.py` は表だけを書く）。
3. 今の絵と重ねて足元の位置と大きさが合うことを確かめる（足元の菱形と原点）。
4. 触った物のテストだけを手元で流し（全部は PR の CI に任せる。流し方と CI が飛ばすテストは [layout.md](layout.md) の「手元で流すテスト」）、`redraw_check.py --blender --changed` で差が無いことを確かめる（基点から変えたファイルを使う物だけを、道具が自動で選ぶ。共通の部品を直したときも同じ。`--list` で先に選んだ物と理由を見られる。全部を流す時は [layout.md](layout.md) の「使う絵だけを自動で選ぶ」）。自前のインフラ（`infra/`）の描き方を直したときは、`redraw_check.py --infra --changed` も流す（[layout.md](layout.md) の「自前のインフラを描き直して差を確かめる」）。

## 描く装置（GPU・CPU）

Blender の描きは、既定で **GPU（OptiX・ノイズ除去も GPU）** で流れる（[#794](https://github.com/128-bit-net/pak256/issues/794)。実装は [`device.py`](../tools/blender/device.py)）。

- **既定は auto**。NVIDIA の GPU が見つかれば GPU、見つからなければ（クラウドや CI など）「CPU で描く」と 1 行出して CPU で描く。毎回、使った装置を `[blender] 装置: …` の行に出す。
- **環境変数 `PAK256_BLENDER_DEVICE`**: `auto`（既定）・`gpu`（GPU が使えなければ止まる）・`cpu`（CPU に固定）。ほかの値は止まる。
- **GPU が使えないときは、黙って CPU に落とさない。** GPU が見えているのに OptiX が使えない・GPU のメモリ不足・ドライバのエラーなら、理由を出して終了コード 1 で止まる（Blender が終了コード 0 でもログのエラーで見る）。CPU で描くなら `PAK256_BLENDER_DEVICE=cpu`。
- **GPU の描きは、マシン全体で一度に 1 本だけ**（AMI の枠置き場の `pak256-gpu` の鍵。2026-12-04 に Blender が動いている間に NVIDIA のドライバのエラーで PC が落ちたため）。鍵は Blender の中で 1 枚描く間（`common.render`）だけ持ち、形の組み立ての間はほかの 1 本が描ける（[#1112](https://github.com/128-bit-net/pak256/issues/1112)）。GPU で描く Blender が同時に並ぶのは 3 本まで（`pak256-gpu-jobs`。待つ Blender が枠を埋めて CPU の描きと AMI を止めないため。枠の合計が 5 以下なら、鍵を通しで持つ）。鍵を待った時間は、描画の打ち切りの時間に数えず、終わりに「GPU の鍵を待った N 秒」と出る。描く呼び出しを足すときは `common.render` を通す。CPU の枠は 2 個・`--threads 3` に減らす（GPU の描きが使う CPU は約 3 コア）。CPU の描きは今までの枠（4〜8 個）のまま。AMI の Eevee の描きは鍵を見ない（GPU の描きと重なると、GPU の描きは 3〜5 倍遅くなった。#787）。
- **速さ**（#787。RTX 4070 Ti・i9-12900F）: GPU だけにしても、ノイズ除去（OIDN）が CPU のままだと CPU と同じ速さ。ノイズ除去も GPU にすると、電気機関車の 8 方向が 67.9 秒 → 11.8 秒。最初の 44 本を GPU で流し直して約 24 分（ほかの CPU の描きと同時）。GPU メモリは 256・512 セルの物で +2.3 GB、1024 セルの大型機で +3.05 GB（ピーク約 3.9 GB）。
- **絵は変わる。** GPU の絵は CPU の絵と同じ画素にならない（GPU は同じ物を 2 回描いても少し違う）。**コミット済みの絵は描き直さない**（CPU の絵のまま。ただし #799 で直した 13 枚、空港の建物の 5 枚（#901）、運河と道路の車庫の 2 枚（#956）、岸壁と停留所 3 種の 4 枚（#1011）、部品入りの 3 枚（#1258）は GPU の絵で、`--exact` では差として出る。下の「コミットした 13 枚は GPU の絵」）。CPU 固定で描き直した絵は、コミット済みの絵とバイトまで同じになる（#787・#794 で確かめた）。今ある絵を少しだけ直すときは、前の絵と同じ装置で描く（CPU の絵は `PAK256_BLENDER_DEVICE=cpu`）。
- **クラウド**（[`tools/ci/bpy_blender.py`](../tools/ci/bpy_blender.py)、PyPI の bpy）は GPU が無いので、auto で CPU になる。

## 検査の許す幅

`redraw_check.py --blender` の既定は、GPU と CPU の描き方の差を許す。`--exact` は `PAK256_BLENDER_DEVICE=cpu` で描き、画素が完全に同じことを求める（`--content` は PNG のバイトだけの違いを差に数えない。どちらにも付けられる）。以前の `--small-diff` は、この既定の幅に統合した。

幅は PNG 1 枚ごとに決める。見えない画素は、RGBA は α=0、RGB は #E7FFFF。差は**両方で見える画素**だけで数え、片方だけ見える画素は「入れ替わり」として別に数える。割合と平均の分母は、どちらかで見える画素の数。α 32 以下の画素が出る・消えるのは、入れ替わりでなく小さな差として数える（煙の縁）。次のどれかを超えたら差。

実測（65 枚）は、きれいに 2 つに分かれた。**面の重なる 8 枚**だけ差が大きく、残りの 57 枚は小さかった。そこで、**既定の幅は 57 枚に合わせて狭くし**（全体を 8 枚に合わせて広げると、色の薄い変化を見逃すため）、面の重なりは [#799](https://github.com/128-bit-net/pak256/issues/799) でモデルを直した（下の「面の重なり」）。#794 の時点では全部が既定の幅で通る。車庫（#956）の運河と道路の 2 枚は、CPU で描いた絵が GPU の描き直しで 8 超の割合の上限を超えたので、GPU の絵に差し替えた（[記録](records/2026-12-23_depot-redraw.md)）。

| 見るもの | 既定の上限 | 57 枚の実測の最悪 |
|---|---|---|
| 1 画素の差（R・G・B の最大）の最大 | 160 | 67（mail_truck。電気機関車 2 形を描き直して 48 → 129 と揺れた前例があるので、余裕を持たせた） |
| 差が 8 を超える画素の割合 | 1.5% | 0.90%（mail_van） |
| 差の平均 | 0.7 | 0.44（mail_van） |
| 16 四方の区画の中の、差が 32 を超える画素の数 | 8 | 4（mail_van） |
| 透明と不透明の入れ替わり（見える画素に対する割合） | 0.05% | 0.0103%（electric_loco_2 の 2 画素。57 枚で 8 枚・計 9 画素。輪郭の画素が α の閾値をまたぐ） |
| 16 四方の区画の中の、透明と不透明の入れ替わり | 4 | 1 |

- **例外の表**（[`redraw_check.py`](../tools/redraw_check.py) の `NEAR_EXCEPTIONS`）: 今は**空**。既定の幅を広げずに通したい物を、PNG のパスとその物だけの幅（最大の差・8 超の割合・平均・区画の大差。どの項目も既定以上）で、物ごとの理由つきで載せる所。表が空であること、表のパスが実物にあること、表に無い物には既定の幅が使われることは、`tools/test_redraw_check.py` が見る。
- **決め方**: 全 55 本・65 枚を GPU で描いてコミット済みの絵と比べた（2026-12-21、#794。PNG ごとの表は [records](records/2026-12-21_blender-gpu-diff.md)）。以前の測定で電気機関車 2 形の最大の差が 48 → 129 と揺れたことがあるので（今回の再測定は再現して差 2 以下）、最大の差の既定は 160 に置いた。
- **コミットした 13 枚は GPU の絵**（#799。ユーザーの承認の図と同じ絵）。空港の建物の 5 枚（`objects/airport/` の駅・駐機場・格納庫 2 つと口の升。#901）も GPU の絵。運河と道路の車庫の 2 枚（#956）、岸壁と停留所 3 種の 4 枚（#1011）、部品入りの 3 枚（#1258）も GPU の絵。ほかの絵は CPU のままなので、`--exact`（CPU で描いて完全一致）は、これらの GPU の絵で差として出る（13 枚の実測は最大 2〜3。mail_truck は 67）。完全一致を確かめるときは、これらを除くか、既定の幅で見る。
- **面の重なり**（#799）: 別の物の面が同じ平面で重なると、どちらが手前に出るかが CPU と GPU の交差の丸めで入れ替わり、縁の 1 画素の線が出る・消えた（石炭トラックの後輪の上の黒い線、貨車の下の縁の黒い点など）。モデルを直して、部品の面を 6mm〜3cm（画素の約 1/5 以下）ずらし、同じ平面で重ねない（検査の既定の幅 5mm より大きく離す）。見つけ方は下の「同じ平面の検査」。直した後の CPU と GPU の差は、最大 2〜3（石炭トラックなど 13 枚のうち 12 枚。mail_truck だけ 67 で、後ろ扉の合わせ目の画素の拾い方。面の重なり rdseam × stripeb を直しても 67 のままだった）。測りと前後の図は [records](records/2026-12-21_coplanar-faces.md)。
- **限界**: 次の変化は通る（既定の幅の場合）。
  - 色の薄い変化: 差が 9〜32 の面は、見える画素の 1.5% まで通る（見える画素が 10000 なら 150 画素、35000 なら 525 画素）。差がそれより大きい面は、平均 0.7 の分まで（差 47 なら見える画素の 1.5%、差 100 なら 0.7%）。絵全体の色の変化は、平均 0.7 段まで。
  - 小さな欠け: 部品の外れは、1 区画に透明の入れ替わりが 5 画素以上あれば落ちる。色の変化は、差が 32 を超える画素が 1 区画に 9 画素以上入れば落ちる。8 画素以下の変化は通る。
- **区画の検査**は、大きな絵の中の小さな部品の色の変化が、全体の統計に薄まって通るのを防ぐ。GPU の差は 1 画素幅の線に沿うので、区画で最大 4 画素、部品 1 つ（16 四方）の色が大きく変われば 144〜256 になる。1 画素幅の線が 1 つの区画に 9 画素以上ぶん消えた絵（区画は 16 四方なので、16 画素以上の線は少なくとも 1 区画に 9 画素入る形が多い）は、この検査で落ちる（`test_redraw_check.py` が見る）。
- **1px ほどの隙間で出す線**: 部品の隙間から奥の面をのぞかせた細い線は、GPU の描きで消えることがある（炭鉱の大戸の欄間の下の線。CPU の絵とは区画の幅を超えて違った。2026-12-22、#866）。線にしたい所は部品にする（[記録](records/2026-12-22_coal-mine-redraw.md)）。
- **同じ平面の検査**（`tools/blender/coplanar.py`。Blender が要る手元の確かめ）: `blender -b -P tools/blender/coplanar.py -- <モデルの .py> --all` で、組み上がったモデルの別々の部品の面が同じ平面（法線が同じ向きで、平面の距離が 5mm 以内）で重なる所を探す。カメラから見える物（光線が重なりの位置に最初に当たる）だけを挙げ、重なりがあれば終了コード 1。新しい部品を足したら流して、0 組になるのを確かめる。直し方は、片方の面を既定の幅（5mm）より大きく、できれば 1cm 以上ずらす（内側に入れるか、外へ出す。外へ出すのは 0.03m 以内）。`--eps 0.012` で流すと 5〜12mm の近い組も挙がるが、直した 13 枚は CPU と GPU の差が最大 2〜3 だったので（mail_truck を除く）、そこまでは直していない。純粋な部分は `tools/test_coplanar.py` が見る。
- 大きさ・モードが違う PNG と、PNG 以外（dat・表）の違いは、幅に関係なく差。幅の内の PNG は、違う画素の数・最大の差・8 超の割合・平均の差・入れ替わりを出して、差に数えない。
- 定数は [`redraw_check.py`](../tools/redraw_check.py) の `NEAR_*`。GPU の機種・Blender の版・描き方を変えたら、全件を GPU で描き直して比べ、幅を見直す。

## のっぺりした面の検査

濃淡の無い広い面があるシートを挙げる道具（[`tools/grain_check.py`](../tools/grain_check.py)、[#1452](https://github.com/128-bit-net/pak256/issues/1452)）。新しい物が今の水準から外れたときに気づくためのもので、**警告だけ**（超えても終了コードは 0、CI は落ちない）。Blender は要らない。

```bash
python -X utf8 tools/grain_check.py                 # 基点（origin/main との分岐点）から変えたシート。コミット前の変更も含む
python -X utf8 tools/grain_check.py --base v0.23.0  # 基点を替える
python -X utf8 tools/grain_check.py --all           # 全部のシートと、種類ごとの分布
python -X utf8 tools/grain_check.py --all --verbose # 1 枚ずつの値
```

全部は手元で約 15 秒。CI は `build` のジョブが、PR で変えたシートだけを測り、超えた物を注記（警告）に出す。

### 測り方

- 5×5 の窓が全部不透明（透明色 #E7FFFF でなく、アルファが 255）で、明るさ（R・G・B の平均）の幅が 60 以下の所を「面」とする。
- 面の窓のうち、明るさの標準偏差が 1.5 未満の窓の割合を出す。
- 窓の明るさの平均が 190 以下を「夏」としてしきい値と比べる。190 を超える窓（雪。白いコンクリートや白い壁も入る）は値を出すだけ。
- 夏と雪は別々に数え、面の窓が 1500 に満たない側は値を出さない（細い物・小さい物）。
- 雪の値は、超えた物の行と `--all` の分布、`--verbose` に出る。
- 測らない絵: `*_glow.png`・`*_cursor.png`・`objects/gui/`・`blender/` の中の画像。シートに同居しているメニューのアイコンとカーソルの升は、同じフォルダの dat・表の `icon`・`cursor` が指す升（`cell_size`。無ければ 256）として除く。

### しきい値と読み方

種類は置き場のフォルダで決める。値は道具の `LIMITS`（値を変えるときは、`LIMITS` と下の表の両方を直す。一致は検査が見る）。下の分布は 2026-12-28 の全部の絵（夏。測った枚数 / 中央 / 上位 1 割の境 / 最大）。

| 種類 | 置き場 | しきい値 | 2026-12-28 の分布 |
|---|---|---|---|
| 街 | `objects/city` | 0.25 | 42 / 0.05 / 0.15 / 0.19 |
| 道 | `infra/road`・`crossing`・`canal` | 0.25 | 24 / 0.03 / 0.25 / 0.28 |
| 産業 | `objects/industry` | 0.35 | 15 / 0.12 / 0.26 / 0.35 |
| 線路 | `infra/rail`・`narrow`・`wide`・`monorail`・`tram` | 0.35 | 22 / 0.05 / 0.44 / 0.47 |
| 車両 | `objects/vehicle`・`citycar` | 0.45 | 99 / 0.14 / 0.34 / 0.48 |
| 駅と港 | `objects/station` | 0.65 | 68 / 0.08 / 0.45 / 0.61 |
| 空港 | `objects/airport` | 0.60 | 24 / 0.13 / 0.39 / 0.55 |
| 空港の建物 | `objects/airport` の名前に `terminal`・`tower` のある物 | 0.25 | まだ無い |
| その他 | 木・地面・送電・川・信号など | 無し（値だけ） | 39 / 0.00 / 0.36 / 1.00 |

- 駅と港・空港の値が高いのは、舗装が主の物だから。
- **超えたら、等倍で開いて見る**。直すかどうかは絵で決める。平らでよい理由があれば、そのままでよい（PR の本文に書く）。
- **値を通すために粒や汚れを足さない**。[art-style.md](art-style.md) の「汚れの「むら」を強くしない」「地面は建物・車両より静かにする」が先。
- **木や天然素材の建物は、面が細かく切れてこの測りに出ない**。そういう物の質感は、等倍の画面で見て決める。
- CI の警告の注記は、GitHub の画面に出る数に上限がある。全部はログに出る。
- 2026-12-28 に超えていた 8 枚（線路・狭軌・広軌の鉄橋の盛土の側壁 0.46〜0.47、運河と道路の踏切の舗装の面 0.28、運河の護岸と水面 0.26、`bus_1930` の車体の側面 0.48、`gas_station_b` の屋根と舗装 0.35）は、開いて見て、どれも実際に平らな面だった（測り方の誤りではない）。この検査を理由には直さない。
- この値で分からないこと: 粒の強すぎ、形や汚しの良し悪し。
