# Blender で描く絵

Blender で形と材質を作って描いた、写実的な絵の作り方と決まり（[#670](https://github.com/128-bit-net/pak256/issues/670) の試作 → [#681](https://github.com/128-bit-net/pak256/issues/681) で道具と最初の 2 物）。今 Blender で描いている物は次のとおり（1 物か 1 種類につき 1 行。足すときは、同じ種類の物の行の次に 1 行足す。最後の行に足すと、同時に進む PR とぶつかる）。

- 街の建物の戸建て（`pak256_house_small`）とオフィス（`pak256_office`）
- やや大きな戸建て・長屋・町工場・倉庫（`pak256_house_wide`・`pak256_row_house`・`pak256_workshop`・`pak256_warehouse`。[#691](https://github.com/128-bit-net/pak256/issues/691) の 1 回目）
- 工場・集合住宅・商店・量販店（`pak256_factory`・`pak256_apartment`・`pak256_shop`・`pak256_store`。2 回目）
- 役場（`pak256_townhall`。3 回目）
- バス（`pak256_bus`。[#682](https://github.com/128-bit-net/pak256/issues/682)）
- ディーゼル機関車（`pak256_diesel_loco`。[#683](https://github.com/128-bit-net/pak256/issues/683)。会社の色の面は #818 で入れた。下の「ディーゼル機関車 5 形」の行）
- 蒸気機関車（`pak256_steam_loco`）の会社の色の面（運転室と炭水車）も #817 で入れた（運転室の戸は 2 段下、炭水車の側面のパネルは 1 段下、前後で `GAP_TRIM_M` ずつ短い）。
- 電気機関車 2 形（`pak256_electric_loco`・`pak256_electric_loco_2`）の会社の色の面は #817 で入れた（車体は会社の色1、乗務員の戸は 2 段下、世代 2 のよろい戸は 1 段下の 1 色、前後で `GAP_TRIM_M` ずつ短い。[#817](https://github.com/128-bit-net/pak256/issues/817)）
- ディーゼル機関車 2 形（`pak256_diesel_loco_2`。[#698](https://github.com/128-bit-net/pak256/issues/698)）
- 気動車・付随車の 2 形（`pak256_railcar_2`・`pak256_railcar_trailer_2`。[#713](https://github.com/128-bit-net/pak256/issues/713)）
- 蒸気機関車・電気機関車・広軌と狭軌のディーゼル機関車（`pak256_steam_loco`・`pak256_electric_loco`・`pak256_wide_diesel_loco`・`pak256_narrow_diesel_loco`。[#760](https://github.com/128-bit-net/pak256/issues/760)）
- 道路の路線バス・郵便・トラックの 6 台（[下](#車両郵便トラック路線バス)。#763）。バス 2 形は窓の下、貨物のトラック 3 形は運転台、郵便のトラック 2 形は箱の車体が色2・運転台と帯が色1の会社の色の面がある（#821）
- プロペラの旅客機 4 機（`pak256_airliner`・`pak256_airliner_dc3`・`pak256_airliner_constellation`・`pak256_airliner_prop`。[#766](https://github.com/128-bit-net/pak256/issues/766)。尾翼と窓の下の帯は会社の色1。[#822](https://github.com/128-bit-net/pak256/issues/822)）
- 路面電車・市電とモノレール（`pak256_tram`・`pak256_city_tram`・`pak256_monorail`。[#764](https://github.com/128-bit-net/pak256/issues/764)。会社の色1 は窓の下だけ。#820）
- 船 4 隻（`pak256_ferry`・`pak256_cargo_ship`・`pak256_large_ferry`・`pak256_liner`。[#765](https://github.com/128-bit-net/pak256/issues/765)。船体の側面は会社の色1、煙突の本体は色2。[#822](https://github.com/128-bit-net/pak256/issues/822)）
- ジェット旅客機 8 機（狭胴の `pak256_airliner_jet`・`pak256_airliner_comet`・`pak256_airliner_727`・`pak256_airliner_md90` と、広胴の `pak256_airliner_dc10`・`pak256_airliner_a300`・`pak256_airliner_large`・`pak256_airliner_a350`。[#767](https://github.com/128-bit-net/pak256/issues/767)。尾翼と窓の下の帯は会社の色1。[#822](https://github.com/128-bit-net/pak256/issues/822)）
- 貨車と郵便車（`pak256_coal_wagon`・`pak256_log_wagon`・`pak256_mixed_wagon`・`pak256_wide_mixed_wagon`・`pak256_narrow_mixed_wagon`・`pak256_mail_van`。[#762](https://github.com/128-bit-net/pak256/issues/762)。会社の色の面は #819 で入れた〔郵便車は車体が色2・裾の帯が色1、貨車は側面が色1。下の行〕）
- 狭軌の石炭と木材の貨車（`pak256_narrow_coal_wagon`・`pak256_narrow_log_wagon`。[#826](https://github.com/128-bit-net/pak256/issues/826)。側面は会社の色1。石炭の貨車の形は標準軌と共有〔`wagon_parts.py` の `build_coal`〕）
- 旅客車の世代 1 の 5 両（`pak256_railcar`・`pak256_railcar_trailer`・`pak256_passenger_coach`・`pak256_wide_railcar`・`pak256_narrow_railcar`。[#761](https://github.com/128-bit-net/pak256/issues/761)。車体の側面と前面は会社の色1、車体は前後で `GAP_TRIM_M` ずつ短い。[#815](https://github.com/128-bit-net/pak256/issues/815)）
- 旅客車の世代 2 の標準軌 3 両（`pak256_railcar_2`・`pak256_railcar_trailer_2`・`pak256_passenger_coach_2`。車体の側面と前面は会社の色1、帯は淡い灰、車体は前後で `GAP_TRIM_M` ずつ短い。[#816](https://github.com/128-bit-net/pak256/issues/816)）。広軌の 2 両（`pak256_wide_railcar_2`・`pak256_wide_passenger_coach`）も同じ
- ディーゼル機関車 5 形（`pak256_diesel_loco`・`pak256_diesel_loco_2`・`pak256_wide_diesel_loco`・`pak256_wide_diesel_loco_2`・`pak256_narrow_diesel_loco`）も同じ（車体は会社の色1、戸は 2 段下、放熱器の格子は 1 段下の 1 色、前後で `GAP_TRIM_M` ずつ短い。機関室が後ろの端だけに届く世代 2 は `gap.trim_rear` で機関室の後ろの端も縮める。[#818](https://github.com/128-bit-net/pak256/issues/818)）
- 郵便車（`pak256_mail_van`）も同じ決まり（車体の側面と妻は色2（`player_paint(..., sub=True)`、前 5・側 4・後ろ 3・上 6、引き戸・貫通戸は 2 段下）、裾の帯は色1、屋根・通風器は灰、妻の肩から下 0.15m は屋根の灰。前後で `GAP_TRIM_M` ずつ短い。[#819](https://github.com/128-bit-net/pak256/issues/819)）

一覧はこの段だけに頼らず、`blender/` のあるフォルダを見る。ほかの物は、箱を塗った仮の絵（Pillow）のまま。
- 製材所（`pak256_sawmill`。2x2 タイルを 1 枚に描き、`cells.py` でセルに切る。[#832](https://github.com/128-bit-net/pak256/issues/832)。夏と雪の 2 季節。経緯は [記録](records/2026-12-21_sawmill-astra-b.md)）
- 家具工場・家具店（`pak256_furniture_factory`・`pak256_furniture_store`。2x2 タイルを 1 枚に描き、`cells.py` でセルに切る。[#887](https://github.com/128-bit-net/pak256/issues/887)。夏と雪の 2 季節。経緯は [記録](records/2026-12-22_furniture-redraw.md)）
- 石炭火力発電所（`pak256_coal_kraftwerk`。3x3 タイルを 1 枚に描き、`tools/blender/cells.py` でタイルごとのセルに切る。[#831](https://github.com/128-bit-net/pak256/issues/831)。夏と雪の 2 季節）
- 信号と標識 15 種（`objects/signal/`。[#856](https://github.com/128-bit-net/pak256/issues/856)）。部品は `objects/signal/blender/parts_signal.py`、位置と並びは `objects/signal/signal_layout.py`。点いている灯りは、光と影に左右されない発光の面（普通の色）。灯りのひさしは 0.2m まで（長いと灯りが欠けて読めない）。
- 炭鉱（`pak256_coal_mine`。2x2 タイルを 1 枚に描き、`cells.py` でセルに切る。[#866](https://github.com/128-bit-net/pak256/issues/866)。夏と雪の 2 季節。経緯は [記録](records/2026-12-22_coal-mine-redraw.md)）
- 植林地（`pak256_forest_plantation`。3x3 タイルを 1 枚に描き、`cells.py` でセルに切る。[#883](https://github.com/128-bit-net/pak256/issues/883)。夏と雪の 2 季節。経緯は [記録](records/2026-12-22_forest-plantation-redraw.md)）

## 何を目指しているか

観点ごとに選んだ案・理由・値・落とした案は、物の種類ごとに [art-style.md](art-style.md) にまとめてある（作業の前に読む）。

今の仮の絵は、ベタ塗りの面を並べた物。256px のセルは pak128 の 4 倍の画素があるので、質感（瓦の段・窓の枠とカーテン・汚れ・設備）を描ける。方式は、Blender（3D）に手続きの材質（写真は使わない）を付けて描く案 A に決めた（2026-12-19、ユーザー「アプローチはAでよさそう」）。比べた案: PIL に模様を足す案 B、写真のテクスチャを使う案 C（256px では差が小さく、写真の特徴が汚れに見えた）。試作の比べと精細化の記録は #670。

## 置き場

| 場所 | 中身 |
|---|---|
| `tools/blender/common.py` | Blender の中で動く共通部品: 場面（カメラ・光・縮尺）、材質 `mat`、箱 `box`、円柱 `cyl`、会社の色の面 `player_mat`・面の向きごとに段を付けて替える `player_paint`・マスクの描き出し `render_mask` |
| `tools/blender/run.py` | Blender の中の入口（`blender -b -P run.py -- <モデル> <出力（絶対パス）> [変種]`）。変種ごとに物と材質を消して、`<変種>_raw.png`（3 倍）と、会社の色の面があれば `<変種>_mask.png` を書く |
| `tools/blender/post.py` | Blender の外の後処理（Pillow だけ）: 縮める・α を切る・特別な色を避ける・会社の色にする |
| `tools/blender/render.py` | Blender を流す部品（Blender を探す・マシン全体の枠を取る・失敗を見る・`post` でセルにする）と、車両の描くスクリプトの中身（引数・8 方向の絵・シートの書き出し。線路は `vehicle()`＝#748、道路は `road_vehicle()`＝#763） |
| `tools/blender/vehicle_parts.py` | Blender の中で動く、線路の車両のモデルの共通部品（側面の範囲・前後対称・丸い屋根・傾いた板・凸包・パンタグラフ。#748） |
| `tools/blender/gap.py` | Blender の中で動く、連結のすき間の部品 `trim_ends`（車体を前後で `GAP_TRIM_M` ずつ短くし、連結器の頭は端に残して胴を足す。量は `tools/vehicles.py` の `GAP_TRIM_M`。#814）。連結する車両のモデルが、形を作った後に呼ぶ |
| `tools/blender/wagon_parts.py` | Blender の中で動く、貨車と郵便車のモデルの共通部品（置き方・2 軸台車・2 軸の走り装置・魚腹形の側ばり・端ばり・低い側板と柱の平らな貨車・積み荷・混載用の貨車の形 `build_mixed`。#762）。積み荷の丸太と石炭の山は `road_vehicle_parts.py` の部品を読む |
| `objects/city/town_buildings/blender/` | 街の建物のモデル（`house_small.py`・`office.py`・`house_wide.py`・`row_house.py`・`workshop.py`・`warehouse.py`・`factory.py`・`apartment.py`・`shop.py`・`store.py`・`townhall.py`）、共有の部品（`parts.py`。役場の時計塔・ポーチ・四角錐の屋根の部品は `parts_town_c.py`。戸建ての切妻・窓・染みの部品は `parts_house.py`、工場・倉庫の波板・巻き上げ戸・鋼製の窓は `parts_industrial.py`、工場のこぎり屋根・煙突・ガラスの戸は `parts_town_a.py`、商店・量販店の縞の庇・店先・看板・屋上の縁は `parts_town_b.py`）、描くスクリプト（`render_buildings.py`） |
| `objects/vehicle/road/bus/blender/` | バスのモデル（`bus.py`）と描くスクリプト（`render_bus.py`） |
| `objects/vehicle/road/city_bus/blender/` ほか 5 つ | 路線バス・郵便・石炭・長物用・混載用のトラックのモデルと描くスクリプト（[下](#車両郵便トラック路線バス)。#763） |
| `objects/vehicle/rail/diesel_loco/blender/` | ディーゼル機関車のモデル（`diesel_loco.py`。512 のセル・8 方向）と描くスクリプト（`render_diesel_loco.py`。#683） |
| `objects/vehicle/rail/steam_loco/blender/`・`objects/vehicle/rail/electric_loco/blender/` | 蒸気機関車（`steam_loco.py`）・電気機関車（`electric_loco.py`）のモデル（512 のセル・8 方向）と描くスクリプト（`render_*.py`。#760） |
| `objects/vehicle/wide/diesel_loco/blender/`・`objects/vehicle/narrow/diesel_loco/blender/` | 広軌・狭軌のディーゼル機関車のモデル（`diesel_loco.py`。512 のセル・8 方向）と描くスクリプト（`render_diesel_loco.py`。#760） |
| `objects/vehicle/rail/diesel_loco_2/blender/` | ディーゼル機関車 2 形のモデル（`diesel_loco_2.py`。512 のセル・8 方向）と描くスクリプト（`render_diesel_loco_2.py`。#698） |
| `objects/vehicle/rail/electric_loco_2/blender/` | 電気機関車 2 形のモデル（`electric_loco_2.py`。512 のセル・8 方向）と描くスクリプト（`render_electric_loco_2.py`。#734） |
| `objects/vehicle/rail/emu_2/blender/`・`objects/vehicle/rail/emu_trailer_2/blender/` | 電車 2 形の電動車（`emu_2.py`）と付随車（`emu_trailer_2.py`）のモデル（形は共有の `emu_2/blender/parts_emu_2.py`）（512 のセル・8 方向）と描くスクリプト（`render_emu_2.py`・`render_emu_trailer_2.py`。#735）。車体の側面と前面は会社の色1、車体は前後で `GAP_TRIM_M` ずつ短い（#814） |
| `objects/vehicle/rail/emu/blender/`・`objects/vehicle/rail/emu_trailer/blender/` | 電車の電動車（`emu.py`）と付随車（`emu_trailer.py`）のモデル（512 のセル・8 方向）と描くスクリプト（`render_emu.py`・`render_emu_trailer.py`。#714）。形は共有の `emu/blender/parts_emu.py` の `build_car` で、2 つのモデルは大きさの値と `motor` の指定だけを持つ。車体の側面と前面は会社の色1、車体は前後で `GAP_TRIM_M` ずつ短い（#814） |
| `objects/vehicle/wide/diesel_loco_2/blender/`・`objects/vehicle/wide/railcar_2/blender/`・`objects/vehicle/wide/passenger_coach/blender/` | 広軌のディーゼル機関車 2 形・気動車 2 形・客車のモデル（`diesel_loco_2.py`・`railcar_2.py`・`passenger_coach.py`。標準軌の 2 形を広軌の寸法に拡げた物。標準軌のモデルは読まない。512 のセル・8 方向）と描くスクリプト（`render_*.py`。#726） |
| `objects/vehicle/rail/railcar/blender/`・`objects/vehicle/rail/railcar_trailer/blender/`・`objects/vehicle/rail/passenger_coach/blender/`・`objects/vehicle/wide/railcar/blender/`・`objects/vehicle/narrow/railcar/blender/` | 旅客車の世代 1 の 5 両（気動車・付随車・客車・広軌の気動車・狭軌の気動車）のモデル（`railcar.py`・`railcar_trailer.py`・`passenger_coach.py`。512 のセル・8 方向）と描くスクリプト（`render_*.py`。#761）。形は共有の `rail/railcar/blender/parts_gen1.py` の `Car`（大きさ・腰の帯の高さ・端の出 `end_out`・2 軸）と `build_car`（気動車・付随車・客車）、屋根の色は `palette_gen1.py`（車体・戸は会社の色1、腰は淡い灰。車体は前後で `GAP_TRIM_M` ずつ短い。#815）。モデルは大きさの値・色・`Car` の指定だけを持つ（世代 2 の広軌のモデルと違い、広軌・狭軌も標準軌のフォルダのこの共有部品を読む）。`end_out` は画素の半ばに乗ると端に 1px の出っ張りが出るので、変えたら `redraw_check.py --blender` で端を確かめる |
| `objects/vehicle/rail/passenger_coach_2/blender/` | 客車 2 形のモデル（`passenger_coach_2.py`。512 のセル・8 方向）と描くスクリプト（`render_passenger_coach_2.py`。#699） |
| `objects/vehicle/rail/railcar_2/blender/`・`railcar_trailer_2/blender/` | 気動車 2 形・付随車 2 形のモデル（`railcar_2.py`・`railcar_trailer_2.py`。形は共有の `parts_dmu.py`。512 のセル・8 方向）と描くスクリプト（`render_railcar_2.py`・`render_railcar_trailer_2.py`。#713） |
| `objects/vehicle/air/{airliner,airliner_dc3,airliner_constellation,airliner_prop}/blender/` | プロペラの旅客機 4 機のモデル（512 のセル・8 方向）と描くスクリプト（`render_*.py`）。胴・翼・プロペラ・脚・地肌の仕上げの部品は共有の `objects/vehicle/air/blender/parts_air.py`（#766） |
| `objects/vehicle/water/{ferry,cargo_ship,large_ferry,liner}/blender/` | 船 4 隻のモデル（旅客船・貨物船は 512 のセル、大型の 2 隻は 768・8 方向。貨物船は空と石炭の 2 行）と描くスクリプト（`render_*.py`）。船体・甲板の縁・窓・煙突・救命艇などの部品は共有の `objects/vehicle/water/blender/parts_ship.py`（#765） |
| `tools/blender/cells.py` | 大きい物（複数のタイルにまたがる産業）の 1 枚の絵をタイルごとのセルに切る（Pillow だけ。#831）。モデルが `TILES = (cx, cy, nx, ny)` を持つと `run.py` が「見えている面の足元がどのタイルか」を画素の値にした絵（`common.render_tile_ids`）も描き、縮めた絵の画素を持つタイルのセルへ入れる。セルを戻すと 1 枚の絵と画素まで同じ（描くたびに確かめる）。タイルが持つ画素が 256 のセルの窓をはみ出すと止まる |
| `objects/industry/blender/`・`objects/industry/coal_chain/blender/`・`objects/industry/wood_chain/blender/`（製材所のモデル `sawmill.py` と描くスクリプト `render_sawmill.py`、植林地のモデル `forest_plantation.py`・部品 `parts_forest.py`・描くスクリプト `render_forest_plantation.py`、家具工場・家具店のモデル `furniture_factory.py`・`furniture_store.py`・部品 `parts_furniture.py`・描くスクリプト `render_furniture_*.py`） | 産業のモデルの共有の部品（`parts_industry.py`。柵・鉄構・梯子の太さ `t` は既定 1、細い線を減らすときに上げる。石炭の山・塊・雪の斑は炭鉱と発電所で使う `parts_coal.py`）と、発電所のモデル（`coal_power_plant.py`）・描くスクリプト（`render_coal_power_plant.py`。#831）、炭鉱のモデル（`coal_mine.py`）・描くスクリプト（`render_coal_mine.py`。#866） |
| `tools/test_blender_art.py` | Blender 無しで流す検査（縮め方・特別な色・マスク・起動のコマンド・モデルの決まり・コミットした絵の形） |

道具は MIT License。写真・pak128 の絵・ほかのアドオンの絵は使っていない。

## 描き方

- カメラは正射影（回転 60°, 0, 45°）。1 タイル = 26.4m の菱形が 2:1 になる。水平 1m ≒ 6.86px、高さ 1m = 5.94px（[buildings.md](buildings.md) の縮尺と同じ）。原点（足元の菱形の中心）は 256 のセルの (128, 192)。512 のセルは (256, 320)（`ORIGIN_Y`）。
- 座標は「ゲームの座標」（x = 東 = 画面の右下、y = 南 = 画面の左下、z = 上。m）。Blender へは (x, −y, z)。
- Cycles（48 サンプル・ノイズ除去。既定は GPU、下の「描く装置（GPU・CPU）」）で **3 倍**（768px）に描き、縮める。背景は透明。
- 縮め方（`post.py`）: 乗算済みの α で BOX 縮小（縁に暗い輪が出ない）→ α ≥ 0.5 を不透明・それ以外を透明色 #E7FFFF（半透明は残さない。本体が半透明の画素を別の色で描くため。[player-color.md](player-color.md)）。
- 特別な色: 縮めた色が会社の色・光る色の RGB に完全に一致したら、青を 1 ずらす（`tools/specialcolors.py` の `safe` と同じ）。コミットした絵は `tools/test_special_colors.py` と `tools/test_blender_art.py` が見る。
- 材質は手続きだけ（ノイズ・汚れの縦の勾配・細かい凹凸。物の座標で張るので UV は無い）。

## 光の決まり

光は太陽 1 つ（エネルギー 2.0、画面の左上から）と空（強さ 0.65）。**左下を向く面（SW）と右下を向く面（SE）の明るさの比が、PIL の絵の面の明るさ（`draw_buildings.py` の `LIT_SW = 1.0`・`LIT_SE = 0.78`。空港・産業などの PIL の物が使う）に近いこと**を決まりにする（0.75〜0.85）。確かめ: 同じ光で灰色の立方体を描き、2 つの壁の面の輝度の中央値の比を取る。2026-12-19 の結果は 0.815（SE ÷ SW）。インフラ（AMI の道・線路）の光とは別の決まり（インフラの値は未確認）。

屋根の面は日向。窓ガラスは空を映すので、面の比には数えない。

## モデルの決まり

モデルは `.py` で、`run.py` が読む。

```python
CELL = 256        # セルの px（省略すると 256）
ORIGIN_Y = 192    # セルの中の原点の y（省略すると 192）
VARIANTS = ("summer", "winter")
def build(variant): ...   # その変種の物を作る
```

- 複数のタイルにまたがる大きい物は、`TILES = (cx, cy, nx, ny)`（cx・cy は敷地の中心の座標、nx・ny はタイル数）を書く。`run.py` がタイル番号の絵（`<変種>_tiles.png`）も描き、`tools/blender/cells.py` がセルに切る。
- `from common import ...`（`tools/blender/common.py`）と、同じフォルダの部品、`tools/blender/vehicle_parts.py`（線路の車両の共通部品）・`tools/blender/wagon_parts.py`（貨車と郵便車の共通部品）を import できる。隣の物の部品を読むときは `sys.path` にそのフォルダを足す（付随車が電動車の `parts_*.py` を読む形）。環境変数や乱数の種を読まない（描き直しが環境で変わるため。`tools/test_blender_art.py` が `os.environ` を見る）。
- カメラ・光・縮尺（`common.setup`）は変えない。例外は起動のロゴの場面（`objects/gui/blender/logo_scene.py`）で、384 四方の絵の中で車両を右へ寄せるため `shift_x` だけを足す（縮尺・`shift_y` は既定と同じ値）。
- 変種の間で物と材質は全部消える。変種ごとの違いは `build(variant)` の中で作る。
- 建物の向きは今のゲームの向き（窓は SW・SE の面、戸は SW の面）の 1 通り。
- ガラス（半透明の板）の後ろの面の重なりは、重なりの確かめの道具（`tools/blender/coplanar.py` と `docs/records/2026-12-22_furniture-ideas/check_model.py`）の「カメラから見えるか」の確かめで落ちる。ガラスの物を外してもう一度流す。

## 車両（バス）

- 8 方向（`V.DIRECTIONS`）を 1 変種ずつ描き、`render_bus.py` が 2048×256 の RGBA のシート（`bus.png`）に並べる。透明な所は (0, 0, 0, 0)（建物の透明色 #E7FFFF ではない。`post.downsample(rgba=True)`）。
- 置き方は `tools/vehicles.py` の決まりそのまま（`lane_point`・`HEADING`。右側の車線・前の端が基準点）。親の空オブジェクトに倍率 (長さ 14.85/12、幅 1.22、高さ 1.30)（`length` 9 × 1.65m、今の PIL の絵と同じ）。
- 検査は今の絵と同じ（`tools/test_vehicle_road.py`: 外接矩形が決まりの位置の ±2px、全高 ±2px、帯の面積 5〜30%）。
- 会社の色: 窓の下だけ（#821。窓から上は淡い灰）。窓の下の面を前・左・右・後ろの 4 枚の面に分け、材質ごとに `player_mat` の段を付ける（前 = 段 5、左右の側面 = 段 4、後ろ = 段 3。今の PIL の絵の `visible_faces` の明るさ 1.0・0.85・0.7 と同じ）。下に塗る色（縁で混ざる色）は灰（`PLAYER_UNDER`）。ゲームでの帯は会社の色（既定は青）で出る。
- 扉は右側（進行方向の右。右側通行の道路で、停留所の側。判断 506）。前の戸が前輪のアーチにかぶらない配置にした。
- 灯り（前照灯・尾灯・行先表示）は発光させない（判断 508。今の絵も光らない）。屋根は白（判断 508）。

## 車両（郵便・トラック・路線バス）

`pak256_city_bus`・`pak256_mail_truck`・`pak256_post_truck`・`pak256_coal_truck`・`pak256_log_truck`・`pak256_furniture_truck`（#763）。

- モデルは `objects/vehicle/road/<種類>/blender/<名前>.py`、描くスクリプトは `render_<名前>.py`（`tools/blender/render.py` の `road_vehicle`）。共通の部品は `tools/blender/road_vehicle_parts.py`（道路の車両と、積み荷をそろえる貨車の `wagon_parts.py` が読む。#762）。部品と `city_bus.py` は線路の車両の `vehicle_parts.py`（`hull`・`side_y`・`mesh`・`roof_profile`・`extrude_roof`）も読むので、そちらを直すと道路の絵も変わりうる。
- 8 方向を 2048×256 のシートに並べる。積み荷の絵がある車両は、0 行 = 空、1 行目から積んだ絵（石炭・混載は 2 行、長物用は 3 行）。表（`.yaml`）は `draw_vehicles.py` が書く。
- 1 台の描き方: `python -X utf8 objects/vehicle/road/<種類>/blender/render_<名前>.py`（`--out` で出力先、変種を指定すると途中の絵だけを描く）。
- 検査は `tools/test_vehicle_road.py`（外接枠 ±2px は `draw_vehicles.py` の `parts`・`boxes` の形と比べる）と `tools/test_blender_art.py`。
- 屋根の丸みは `vehicle_parts.extrude_roof` を使う（線路の車両と共通）。両端の面と下の面の頂点は、なめらかにする上の面と分けてある。共有すると、端の頂点の法線に端の面の向きが混ざり、長さ方向に明るさの差が出る（路線バスの屋根で、両端の明るさが (233,236,240)・(162,165,170) になった。分けると中ほどは 217〜219 にそろった。客車の真横の屋根も、左寄り 140・右寄り 101 が、分けるとどちらも 131 になった。#774）。丸い屋根を自分で組むときも分ける。

## 飛行機

- 線路の車両と同じ 512 のセル・8 方向の RGBA。大型機（777-300ER 級・A350-900 級）は 1024 のセル（原点 (512, 576)・位置合わせ -384,-384）で、描くスクリプトが `render.vehicle` に `cell=1024`・`timeout=3600` を渡す。車両の拡大は掛けない（実物の大きさ）。胴の真ん中が基準点。影は無い。会社の色の面は尾翼（区切り線と前の縁の帯は 1 段下）と窓の下の帯（元の絵に帯が無い機は胴に足した。窓の列の前後の範囲だけ）。尾翼と帯の下の色は灰（`parts_air.UNDER`）。曲面なので `common.player_zone` を使う（下の「会社の色」）。[#822](https://github.com/128-bit-net/pak256/issues/822)
- 表（`.yaml`）は `objects/vehicle/air/draw_aircraft.py` が書き、飛行機の絵は全部 Blender が描く（`draw_aircraft.py` は表だけを書く）。
- ジェット機を描くときは、`parts_air.py` の地肌・窓・翼とエンジンの部品（`jet_nacelle`・`pylon`・`stub`）を使う。格納式の脚と車輪は描かない（固定脚の `wheel`・`gear_leg` は Ju 52 級・DC-3 級だけが使う。#805）。選んだ案と値は [art-style.md](art-style.md) の 7 章。

## 路面電車とモノレール

- 256 のセル・8 方向の RGBA（2048×256）。`render.vehicle()` に `cell=256` を渡す（線路の車両の 512 のセルと違う）。置き方は線路の車両の決まり（線路の中心・車両の倍率）。
- 路面電車と市電は、形を `objects/vehicle/tram/tramcar/blender/parts_tram.py` が共有し、モデルは各物の `blender/`。モノレールは `objects/vehicle/monorail/monorail/blender/`。
- 表（`.yaml`）は `draw_tram.py`・`draw_monorail.py` が書く（PNG は書かない）。途中の絵の置き場は `tram_<名前>`・`monorail_monorail`。
- 集電装置は影と照り返しを出さない（屋根に黒い形や映りが乗る）。腕は拡大の後で約 2px（太いと腕の間の屋根がつぶれる）。
- モノレールは、裾の溝を抜き（holdout）の箱で埋めて、桁の通る切り欠きを透明にする。
- 会社の色（#820）: 窓の下の面を `player_paint` で色1 にし（路面電車・市電は `parts_tram.build_tram`、モノレールは `monorail.build` の終わり）、車体を `gap.trim_ends` で前後 0.146m 短くする。戸は窓の下の半分（色1 の 2 段下）と上（灰）の 2 つの箱に分けて、窓の縁に色のかけらを残さない。
- 検査は `tools/test_vehicle_tram.py`・`test_vehicle_monorail.py`（外接枠 ±2px、集電装置が架線に届く）と `tools/test_blender_art.py`。
- 選んだ形と値は [art-style.md](art-style.md) の 8 章。

## 船

- 8 方向の RGBA。車両の拡大は掛けない（大型船は実物の 0.47 倍）。胴の真ん中が基準点、喫水線が z = 0。影は無い。会社の色の面は、船体の側面（喫水線の帯の上。色1）と煙突の本体（上の暗い帯を除く。色2）。下の色は灰（`parts_ship.UNDER`）。舷窓・錨の穴は `parts_ship.keep` で会社の色から守る。曲面なので `common.player_zone` を使う（下の「会社の色」）。[#822](https://github.com/128-bit-net/pak256/issues/822)
- `render.vehicle()` に `cell`（大型船は 768）と `rows`（貨物船は `("empty", "Kohle")`。モデルの変種は `"<行>_<向き>"`）を渡す。
- 表（`.yaml`）は `objects/vehicle/water/draw_ships.py` が書く。大きさを変えるときは、表とモデルの定数の両方を直す。選んだ案と値は [art-style.md](art-style.md) の 9 章。

## 停留所（バス停・トラックの荷役所・路面電車の停留所）

[#846](https://github.com/128-bit-net/pak256/issues/846)。8 列（向き）× 3 行（0 行 = 後ろ、1 行 = 前、2 行 = 道具の絵）のシート。

- モデルは `objects/station/road_stops/blender/{bus_stop,truck_stop}.py`・`objects/station/tram_stops/blender/tram_stop.py`、共通の部品は `objects/station/blender/parts_station.py`、シートを組むのは `objects/station/blender/stop_sheet.py`（Blender の外）。描くスクリプトは各 `blender/render_<物>.py`。表（`.yaml`）は `draw_stops.py` が書く（このスクリプトは書かない）。
- 変種は `b<向き>`（後ろの絵）・`f<向き>`（前の絵）・`icon`（道具の絵の元）。向き 0〜7 は `draw_stops.py` の `LAYOUT`（軸 NS・EW と連なりの端）。道具の絵の元は会社の色にせず描いた色で描き（`Scene.player` が False）、`tools/tool_art.py` の `tool_icon` で 192px の四角にする。
- 位置と大きさは前の絵（PIL）と同じ値（歩道の c の範囲・屋根の範囲・高さ）。縁石より内側（道路の中央の側）には何も置かない（`tools/test_stations.py`）。
- 会社の色（案 A。屋根の広い面）: 屋根の板の上面を色1 の段 6、見える 2 辺（a の大きい端と c の大きい側）の縁を段 5・4、縁の下の細い帯を色2、屋根の上の立ちはぜの筋（幅 0.26m・間隔 0.9m）を段 5（上面の 1 段下。点々・ぎざぎざにならない太さ）にする。`parts_station.player_roof`。
- 歩道の色は、街の道路の歩道（前の絵の `CONCRETE` (172, 170, 164)・縁 (190, 188, 182)）に、描いた後の画素が合うように材質を決めた（つなぎ目が出ない）。
- 屋根の下の影で奥のガラスとベンチが見えなくなるので、ベンチは道路の側の端に置き、時刻表は屋根の外の柱に立てる。標識の丸板は直径 1.2m。

## 線路の駅

[#847](https://github.com/128-bit-net/pak256/issues/847)・[#848](https://github.com/128-bit-net/pak256/issues/848)。線路の駅 4 種（地上の旅客・貨物、高架の旅客・貨物）と、狭軌・広軌の駅（線路の地上の旅客・貨物と同じモデル。道具の絵の地の色だけが違う）、モノレールの駅 2 種。16 列（向き）× 3 行のシートで、8〜15 は線路の奥のホーム。描くのはすべて `rail_stops/blender/render_rail.py`。

- モデルは `objects/station/rail_stops/blender/<物>.py`、共通の部品は `blender/parts_rail.py`（`parts_station.py` を使う）、描くスクリプトは `blender/render_rail.py`、寸法は `objects/station/rail_stops/layout.py`（Blender の外の検査も読む）。表（`.yaml`）は `draw_stops.py` が書く。
- モノレールの駅のモデルは `monorail_stops/blender/`（共通の部品は `parts_monorail.py`）、寸法は `monorail_stops/layout.py`。車両の床の高さ（2.4m）のホームが車両より手前にあるので、手前の向きでも前の絵に入れる。後ろの絵は、地上は線路の側の柱だけ、高架は空。高架のモノレールの駅にも街灯がある。
- 手前の向き（0〜7。以下はモノレール以外）は、後ろの絵がホーム、前の絵がホームの上の物。奥の向きは c の符号を替えて全部を後ろの絵に描く。相手の層の物はカメラからだけ隠して置き、屋根や柱の影を落とす。
- 会社の色（案 B）: 屋根は灰、屋根の縁の帯が色1、駅名の板の面が色2。
- 屋根は `parts_rail.roof` の引数で、端の帯と雨どいを外せる（隣のマスと屋根をつなぐ [#850](https://github.com/128-bit-net/pak256/issues/850) 用）。筋の間隔 1.2m はタイルを割り切る。
- 手前の向きでは線路と反対の側の壁がベンチを隠すので、壁は中央の風よけだけにし、ベンチは屋根の両側の端に外向きで置く。
- 線路の高架の駅は、全部の物を欄干の内側（c ≦ 6.2m）に収める。街灯は置く幅が無いので付けない。

## 港

港 5 種（`objects/station/ports/`。[#849](https://github.com/128-bit-net/pak256/issues/849)）は、`blender/<物>.py` がモデル、`blender/render_ports.py` が描いてシートに組む。表（`.yaml`）は `draw_ports.py` が書く。冬の絵は持たない。

- 共通の部品は `blender/parts_port.py`（板・係船柱・会社の色の面・道路の軸の座標）、大型の港の床と壁は `blender/deck.py`。向きと升の辺の決まりは `layout.py`（Blender の外の検査と共有）。
- 大きさ・位置・向きは、#849 の前の数式の絵に合わせる（サイトの「船・港」の寸法の表）。桟橋の杭と係船柱、大型の港の係船柱と防舷材の形は、見本で見てもらった形に変えた（寸法は表のとおり）。
- 同じ平面・同じ高さの面を重ねない（壁と笠石と床は 0.02〜0.03m ずらし、陸の側と隣の無い脇の帯は、船が着く辺の帯と重ねない）。重ねると色のかけらや点々が出る（#849 の見本）。
- 隣へ続く辺には笠石を置かず、半分の幅の目地を置く（笠石を置くと床の境目に明るい線が出る）。
- 道具の絵は `icon` の変種（`parts_port.set_player(False)`）で、会社の色の面を描いた色にする。

## 冬の絵

PNG は夏（左）・冬（右）の 2 枚並び（[buildings.md](buildings.md) の季節の絵）。冬は、屋根に雪が載った絵: 戸建ては瓦と同じ 0.5m ごとの雪の塊で、棟と軒先に厚みと垂れを付け、瓦の段の線が浅く読める。オフィスは屋上の面・パラペット・設備の上に雪。壁・窓・庇・植え込みは夏と同じ（差は照り返しのノイズ程度）。地面は描かない。

丸太・枕木・鉄骨・石炭の粒のように雪の板を載せられない物は、上を向く面に雪の色を混ぜる（`objects/industry/blender/parts_coal.py` の `snowy`。石炭の山の斑は `coal_snow`）。石炭の山は面の向きだけで混ぜると白と黒のざらつきになるので、数 m の斑で載せて粒を黒く残す。

木は、枝の房の頂点に雪の載りやすさ（背の中ほどが 1、縁の小枝が 0.12）を持たせ、上を向く面と掛けて雪の色を混ぜる。縁と先に緑が残る。丸太の山の一番上の段は、丸みに沿ってうねる 1 枚の雪にする（植林地の `log_snow`）。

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

- Blender の絵は CI で再現できない（CI は Pillow と makeobj だけ。Cycles の画素は Blender の版・装置（GPU・CPU）で変わりうる）。PNG は git に入れ、描き直しの確かめは手元の `python -X utf8 tools/redraw_check.py --blender`（[layout.md](layout.md)。許す幅は下の「検査の許す幅」）。
- 描く: `python -X utf8 objects/city/town_buildings/blender/render_buildings.py`（Blender が要る。`SHEET_BLENDER` か PATH。約 2 分）。途中の絵とログは `build/blender/town_buildings/<名前>/`（git 無視）。
- 描いている間も端末やゲームが遅くならないように、Blender は優先度「低」で動く（Windows だけ。[`priority.py`](../tools/blender/priority.py)。道・橋の `tools/ami_way.py` も同じ）。環境変数 `SHEET_PRIORITY` で `below_normal`（通常以下）・`normal`（下げない）にできる（名前と値は AMI と同じ）。
- Blender はマシン全体で 16 枠まで。[`render.py`](../tools/blender/render.py) は CPU で描く 1 本で AMI の枠を 4〜8 個取り、枠の数 × 1.5 を `--threads` に渡す（Cycles は 1 本でもコアを全部使うため。[`slots.py`](../tools/blender/slots.py)）。GPU で描く 1 本は枠 2 個（`--threads 3`）と、マシン全体で 1 本だけの GPU の鍵を取る（下の「描く装置（GPU・CPU）」）。道・橋の `tools/ami_way.py`（AMI の Eevee の描き）は 1 本 1 枠で、`--threads 1` を渡す（#798。測り: 4 個を並べた描きで CPU の時間が 90 秒 → 77 秒、全体は約 31 秒で同じ、1 個だけの描きも 7.2 秒で同じ。絵は画素まで同じ）。出力のフォルダは絶対パス（相対だと Blender を起動したフォルダに書く）。

## 物を足すとき

0. **作業の前に [art-style.md](art-style.md) を読む**。似た物（建物・道路の車両・線路の車両）の観点と選んだ案・値・落とした案を下敷きにして、見た目をそろえる。ラウンドで新しく選んだ案は、作業の後に同じ表に足す（[art-style.md](art-style.md) の 6 章）。
1. モデルを `objects/<種類>/<物>/blender/<名前>.py` に書く（部品は同じフォルダの `parts.py` か、複数の種類で使うなら `tools/blender/` に）。
2. 描くスクリプト（建物は `render_buildings.py` の形。線路の車両は `render.vehicle()` を呼ぶだけの `render_<物>.py`。8 方向のうち一部だけを描くと PNG は書かず、分けて描いた後は `--assemble`）を書く（`tools/redraw_check.py` は `blender/` の置き場から見つけるので、一覧には足さない）。Pillow の描き方がある物は、その物の描く関数を外し、表だけ書くようにする（`draw_buildings.py` は表だけを書く）。
3. 今の絵と重ねて足元の位置と大きさが合うことを確かめる（足元の菱形と原点）。
4. `tools/run_tests.py` を通し、`redraw_check.py --blender` で差が無いことを確かめる。

## 描く装置（GPU・CPU）

Blender の描きは、既定で **GPU（OptiX・ノイズ除去も GPU）** で流れる（[#794](https://github.com/128-bit-net/pak256/issues/794)。実装は [`device.py`](../tools/blender/device.py)）。

- **既定は auto**。NVIDIA の GPU が見つかれば GPU、見つからなければ（クラウドや CI など）「CPU で描く」と 1 行出して CPU で描く。毎回、使った装置を `[blender] 装置: …` の行に出す。
- **環境変数 `PAK256_BLENDER_DEVICE`**: `auto`（既定）・`gpu`（GPU が使えなければ止まる）・`cpu`（CPU に固定）。ほかの値は止まる。
- **GPU が使えないときは、黙って CPU に落とさない。** GPU が見えているのに OptiX が使えない・GPU のメモリ不足・ドライバのエラーなら、理由を出して終了コード 1 で止まる（Blender が終了コード 0 でもログのエラーで見る）。CPU で描くなら `PAK256_BLENDER_DEVICE=cpu`。
- **GPU の描きは、マシン全体で一度に 1 本だけ**（AMI の枠置き場の `pak256-gpu` の鍵。2026-12-04 に Blender が動いている間に NVIDIA のドライバのエラーで PC が落ちたため）。CPU の枠は 2 個・`--threads 3` に減らす（GPU の描きが使う CPU は約 3 コア）。CPU の描きは今までの枠（4〜8 個）のまま。AMI の Eevee の描きは鍵を見ない（GPU の描きと重なると、GPU の描きは 3〜5 倍遅くなった。#787）。
- **速さ**（#787。RTX 4070 Ti・i9-12900F）: GPU だけにしても、ノイズ除去（OIDN）が CPU のままだと CPU と同じ速さ。ノイズ除去も GPU にすると、電気機関車の 8 方向が 67.9 秒 → 11.8 秒。最初の 44 本を GPU で流し直して約 24 分（ほかの CPU の描きと同時）。GPU メモリは 256・512 セルの物で +2.3 GB、1024 セルの大型機で +3.05 GB（ピーク約 3.9 GB）。
- **絵は変わる。** GPU の絵は CPU の絵と同じ画素にならない（GPU は同じ物を 2 回描いても少し違う）。**コミット済みの絵は描き直さない**（CPU の絵のまま。ただし #799 で直した 13 枚は GPU の絵で、`--exact` では差として出る。下の「コミットした 13 枚は GPU の絵」）。CPU 固定で描き直した絵は、コミット済みの絵とバイトまで同じになる（#787・#794 で確かめた）。
- **クラウド**（[`tools/ci/bpy_blender.py`](../tools/ci/bpy_blender.py)、PyPI の bpy）は GPU が無いので、auto で CPU になる。

## 検査の許す幅

`redraw_check.py --blender` の既定は、GPU と CPU の描き方の差を許す。`--exact` は `PAK256_BLENDER_DEVICE=cpu` で描き、画素が完全に同じことを求める（`--content` は PNG のバイトだけの違いを差に数えない。どちらにも付けられる）。以前の `--small-diff` は、この既定の幅に統合した。

幅は PNG 1 枚ごとに決める。見えない画素は、RGBA は α=0、RGB は #E7FFFF。差は**両方で見える画素**だけで数え、片方だけ見える画素は「入れ替わり」として別に数える。割合と平均の分母は、どちらかで見える画素の数。次のどれかを超えたら差。

実測（65 枚）は、きれいに 2 つに分かれた。**面の重なる 8 枚**だけ差が大きく、残りの 57 枚は小さかった。そこで、**既定の幅は 57 枚に合わせて狭くし**（全体を 8 枚に合わせて広げると、色の薄い変化を見逃すため）、面の重なりは [#799](https://github.com/128-bit-net/pak256/issues/799) でモデルを直した（下の「面の重なり」）。今は全部が既定の幅で通る。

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
- **コミットした 13 枚は GPU の絵**（#799。ユーザーの承認の図と同じ絵）。ほかの絵は CPU のままなので、`--exact`（CPU で描いて完全一致）は、この 13 枚の GPU の絵で差として出る（最大 2〜3。mail_truck は 67）。完全一致を確かめるときは、この 13 枚を除くか、既定の幅で見る。
- **面の重なり**（#799）: 別の物の面が同じ平面で重なると、どちらが手前に出るかが CPU と GPU の交差の丸めで入れ替わり、縁の 1 画素の線が出る・消えた（石炭トラックの後輪の上の黒い線、貨車の下の縁の黒い点など）。モデルを直して、部品の面を 6mm〜3cm（画素の約 1/5 以下）ずらし、同じ平面で重ねない（検査の既定の幅 5mm より大きく離す）。見つけ方は下の「同じ平面の検査」。直した後の CPU と GPU の差は、最大 2〜3（石炭トラックなど 13 枚のうち 12 枚。mail_truck だけ 67 で、後ろ扉の合わせ目の画素の拾い方。面の重なり rdseam × stripeb を直しても 67 のままだった）。測りと前後の図は [records](records/2026-12-21_coplanar-faces.md)。
- **限界**: 次の変化は通る（既定の幅の場合）。
  - 色の薄い変化: 差が 9〜32 の面は、見える画素の 1.5% まで通る（見える画素が 10000 なら 150 画素、35000 なら 525 画素）。差がそれより大きい面は、平均 0.7 の分まで（差 47 なら見える画素の 1.5%、差 100 なら 0.7%）。絵全体の色の変化は、平均 0.7 段まで。
  - 小さな欠け: 部品の外れは、1 区画に透明の入れ替わりが 5 画素以上あれば落ちる。色の変化は、差が 32 を超える画素が 1 区画に 9 画素以上入れば落ちる。8 画素以下の変化は通る。
- **区画の検査**は、大きな絵の中の小さな部品の色の変化が、全体の統計に薄まって通るのを防ぐ。GPU の差は 1 画素幅の線に沿うので、区画で最大 4 画素、部品 1 つ（16 四方）の色が大きく変われば 144〜256 になる。1 画素幅の線が 1 つの区画に 9 画素以上ぶん消えた絵（区画は 16 四方なので、16 画素以上の線は少なくとも 1 区画に 9 画素入る形が多い）は、この検査で落ちる（`test_redraw_check.py` が見る）。
- **1px ほどの隙間で出す線**: 部品の隙間から奥の面をのぞかせた細い線は、GPU の描きで消えることがある（炭鉱の大戸の欄間の下の線。CPU の絵とは区画の幅を超えて違った。2026-12-22、#866）。線にしたい所は部品にする（[記録](records/2026-12-22_coal-mine-redraw.md)）。
- **同じ平面の検査**（`tools/blender/coplanar.py`。Blender が要る手元の確かめ）: `blender -b -P tools/blender/coplanar.py -- <モデルの .py> --all` で、組み上がったモデルの別々の部品の面が同じ平面（法線が同じ向きで、平面の距離が 5mm 以内）で重なる所を探す。カメラから見える物（光線が重なりの位置に最初に当たる）だけを挙げ、重なりがあれば終了コード 1。新しい部品を足したら流して、0 組になるのを確かめる。直し方は、片方の面を既定の幅（5mm）より大きく、できれば 1cm 以上ずらす（内側に入れるか、外へ出す。外へ出すのは 0.03m 以内）。`--eps 0.012` で流すと 5〜12mm の近い組も挙がるが、直した 13 枚は CPU と GPU の差が最大 2〜3 だったので（mail_truck を除く）、そこまでは直していない。純粋な部分は `tools/test_coplanar.py` が見る。
- 大きさ・モードが違う PNG と、PNG 以外（dat・表）の違いは、幅に関係なく差。幅の内の PNG は、違う画素の数・最大の差・8 超の割合・平均の差・入れ替わりを出して、差に数えない。
- 定数は [`redraw_check.py`](../tools/redraw_check.py) の `NEAR_*`。GPU の機種・Blender の版・描き方を変えたら、全件を GPU で描き直して比べ、幅を見直す。
