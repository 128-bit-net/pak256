# 音

車両と産業の効果音の pak256 の物（[#175](https://github.com/128-bit-net/pak256/issues/175)）。音はどれも `tools/make_sounds.py` で合成した自作の物で、録音や他人の素材は使っていない（[../CREDITS.md](../CREDITS.md)）。

作り方の決まり（置き場・dat のキー・鳴る条件）は、サイトの [音](https://128-bit-net.github.io/pak256/spec/sound)（元は [site/spec/sound.md](../site/spec/sound.md)）。この文書には pak256 の値と道具の手順を残す。

## pak256 の形

- `sound/` に WAV と `sound.tab` を置く。配布の zip の `pak256/sound/` に入る。
- WAV は PCM 16bit・モノラル・22050Hz で、チャンクは `fmt `（16 バイト）と `data` だけにする。`test_sounds.py` が形と、dat の `sound=` が指すファイルがあることを検査する。
- ファイル名は `pak256_` で始め、英字の小文字と `_` にする。
- 本体は、起動の引数に `-sound` が無いと消音で始まる。`-mute` を付けると音を読み込まない。`tools/install_local.py --play-bat` が作る `play.bat` は `-sound` を付ける。

## 今の音

| ファイル | 使う物 | 中身 |
|---|---|---|
| `pak256_horse.wav` | `pak256_horse_omnibus`・`pak256_horse_wagon`・`pak256_horse_log_wagon`・`pak256_horse_goods_wagon`・`pak256_horse_steel_wagon`・`pak256_horse_mail` | 2 頭分の蹄の音が、だんだん速くなる |
| `pak256_bus.wav` | `pak256_bus`・`pak256_bus_1930`・`pak256_city_bus`・`pak256_lowfloor_bus`・`pak256_electric_bus` | 空気ブレーキを抜く音とディーゼルの発車（電気バスは仮） |
| `pak256_truck.wav` | `pak256_mail_truck`・`pak256_mail_truck_1930`・`pak256_post_truck`・`pak256_post_truck_2`・`pak256_coal_truck_1930`・`pak256_log_truck_1930`・`pak256_furniture_truck_1930`・`pak256_steel_truck_1930`・`pak256_coal_truck`・`pak256_oil_truck`・`pak256_log_truck`・`pak256_steel_truck`・`pak256_furniture_truck`・`pak256_coal_truck_2`・`pak256_log_truck_2`・`pak256_furniture_truck_2`・`pak256_coal_truck_3`・`pak256_log_truck_3`・`pak256_furniture_truck_3`・`pak256_road_steel_truck_1995`・`pak256_road_oil_truck_1995`・`pak256_road_coal_truck_2040`・`pak256_road_furniture_truck_2040` | 低いディーゼルの発車（無人運転の 2 両はディーゼルの音で仮） |
| `pak256_railcar.wav` | `pak256_railcar`・`pak256_railcar_2`・`pak256_diesel_loco`・`pak256_diesel_loco_2`・`pak256_rail_diesel_loco_1995`・`pak256_rail_hydrogen_loco`・`pak256_steam_loco`・`pak256_steam_loco_1900`・`pak256_electric_loco`・`pak256_electric_loco_2`・`pak256_rail_electric_loco_2000`・`pak256_emu`・`pak256_emu_2`・`pak256_rail_emu_2005`・`pak256_express_emu_lead`・`pak256_express_emu_tail`・`pak256_super_express_emu_lead`・`pak256_super_express_emu_middle`・`pak256_super_express_emu_tail`・`pak256_wide_hydrogen_loco`・`pak256_wide_diesel_loco_1995`・`pak256_wide_diesel_loco_2`・`pak256_wide_railcar_2`・`pak256_wide_diesel_loco`・`pak256_wide_railcar`・`pak256_wide_steam_loco_1900`・`pak256_narrow_steam_loco`・`pak256_narrow_diesel_loco`・`pak256_narrow_diesel_loco_1970`・`pak256_narrow_railcar`・`pak256_narrow_railcar_1980`（仮。蒸気の汽笛は別の音を作るときに替える。電車の付随車は動力が無いので音を書かない） | 短い汽笛と機関の音 |
| `pak256_tram.wav` | `pak256_tram_1900`・`pak256_tram`・`pak256_city_tram`・`pak256_lowfloor_tram_front`・`pak256_lowfloor_tram_middle`・`pak256_lowfloor_tram_rear`・`pak256_tram_car_1982_front`・`pak256_tram_car_1982_rear`・`pak256_tram_battery_front`・`pak256_tram_battery_middle`・`pak256_tram_battery_rear` | 鈴を 2 回（チリンチリン） |
| `pak256_monorail.wav` | `pak256_monorail`・`pak256_monorail_emu_1960`・`pak256_monorail_emu_1985`・`pak256_monorail_emu_2015`・`pak256_monorail_cargo_motor`・`pak256_monorail_cargo_motor_1985` | 上がっていくモーターの唸り（低め） |
| `pak256_ship.wav` | `pak256_ferry`・`pak256_cargo_ship`・`pak256_large_ferry`・`pak256_liner`・`pak256_tanker`・`pak256_freighter`・`pak256_mail_ship`・`pak256_ship_container`・`pak256_ship_catamaran`・`pak256_barge_bulk`・`pak256_barge_oil`・`pak256_barge_log`・`pak256_barge_furniture`・`pak256_barge_steel`・`pak256_push_tug`（発車の音は本体が先頭の車両で鳴らすので、はしけの編成では先頭のはしけの音が鳴る） | 低い汽笛 |
| `pak256_airplane.wav` | `pak256_airliner`・`pak256_airliner_prop`・`pak256_airliner_large`・`pak256_airliner_jet`・`pak256_airliner_a300`・`pak256_airliner_a350`・`pak256_airliner_md90`・`pak256_airliner_comet`・`pak256_airliner_727`・`pak256_airliner_dc10`・`pak256_airliner_dc3`・`pak256_airliner_constellation`・`pak256_helicopter`・`pak256_cargo_drone`・`pak256_cargo_drone_heavy`・`pak256_airship`・`pak256_airship_large`・`pak256_airship_cargo` | プロペラの回転が上がる音（大型旅客機・中型ジェット旅客機はジェット機だが、ジェットの音が無いので仮に同じ音） |
| `pak256_balloon.wav` | `pak256_balloon` | 熱気球のバーナーの「ゴーッ」という音（飛行機などより小さめ） |
| `pak256_coal_mine.wav` | `pak256_coal_mine`・`pak256_iron_mine` | 巻上げ機の唸りと炭車の金物の音 |
| `pak256_power_plant.wav` | `pak256_coal_kraftwerk` | タービンの唸りと蒸気 |
| `pak256_forest.wav` | `pak256_forest_plantation` | 斧で木を打つ音 |
| `pak256_sawmill.wav` | `pak256_sawmill` | 丸鋸が木を切る音 |
| `pak256_workshop.wav` | `pak256_furniture_factory` | 手鋸と金槌 |
| `pak256_shop.wav` | `pak256_furniture_store`・`pak256_furniture_store_1900`・`pak256_food_store`・`pak256_food_store_1900` | 店の扉の鈴 |
| `pak256_yard.wav` | `pak256_builders_yard`・`pak256_builders_yard_1880` | 板や角材を積む音 |
| `pak256_pumpjack.wav` | `pak256_oil_field` | くみ上げ機の往復ときしみ |
| `pak256_refinery.wav` | `pak256_refinery` | 塔の炎と配管の蒸気 |
| `pak256_gas_station.wav` | `pak256_gas_station_1930`・`pak256_gas_station` | 呼び鈴と給油ポンプ |
| `pak256_steel_mill.wav` | `pak256_steel_mill` | 鍛造の槌と炉の唸り |
| `pak256_threshing.wav` | `pak256_grain_farm` | 脱穀場で唐竿を打つ音 |
| `pak256_cannery.wav` | `pak256_food_factory` | 缶詰の機械がふたを締め、缶が送られる音 |

産業は全部、`sound` と `sound_interval` を持つ。合う音がまだ無い産業を足すときは、下の印の間に `- \`名前\`` の行で書く（`tools/test_sounds.py` は、産業のうち音の無い物がこの一覧と同じであることを確かめる）。

<!-- no-sound-factories -->
<!-- /no-sound-factories -->

音を付けない車両は、動力の無い物（表の `power: 0`。先頭にならない付随車・郵便車・貨車）で、停留所から発車しないため。

## 音を直す・足す

1. `tools/make_sounds.py` の音の関数を直すか足し、`python -X utf8 tools/make_sounds.py` で `sound/` を書き直す。乱数の種は固定なので、直していない音は変わらない（計算機が違うと、末尾の桁の丸めで数バイト違うことはある）。
2. 車両・産業の表は、その物を描くスクリプト（`draw_*.py`）の `sound` を直して流し直す。上の「今の音」の表の「使う物」にも名前を足す（`tools/test_sounds.py` が表と突き合わせる）。
3. 触った物のテスト（`test_sounds.py` など）を手元で流し、全部は PR の CI に任せる（[layout.md](layout.md) の「手元で流すテスト」）。
4. ゲームで読めたかは、`-debug 3 -log` を付けて起動し、ログの `Successfully loaded sound` と `not found` を見る。起動の道具は `Game(sound="load", front=True, extra_args=("-log", "-debug", "3"))`（[game-check.md](game-check.md)）。窓を最小化して起動すると、本体の音の初期化が通らず 1 つも読まれないことがある（2026-12-31 に `front=True` で全部読めた）。耳で確かめるときは `--sound on`。

## 耳で確かめる

運び方と一部の産業（炭鉱・発電所）の場面を 1 つ作って、閉じるまで待つ道具がある。馬車とほかの産業の場面は無い。pak を組んだ後（`python -X utf8 tools/build.py`）に流す。

```
python -X utf8 tools/vehicle_check/sound_run.py --env <検証環境> --port 47920 --scene bus
```

場面は `bus`・`coal`・`plant`・`rail`・`tram`・`monorail`・`air`・`ship`。停留所や産業の上にマウスのカーソルを置いて聞き、Enter で閉じる（端末で流す）。`plant` の発電所の音は、石炭が届いてから鳴る。
`--check` を付けると、鳴らさずに画面の中央の近くの停留所からの発車だけを読んで閉じる。

## sound.tab

`sound.tab` は、昔の番号で引く音と画面の操作の音（`sound[0]`〜`sound[15]`）の指定で、今はどれも指定していない。そのため、道具の音などは鳴らない。車両と産業の音は名前で読むので、`sound.tab` が無くても鳴る。`sound.tab` があると本体は環境の音（`beaches.wav`・`forest.wav`・気候の名前の WAV）も探し、無い分はログに `not found` の警告を出す。環境の音は入れていない。
