# 作者の一覧

pak256.LongScale に入っている物の作者と、直した人の一覧。書き方は [CONTRIBUTING.md](CONTRIBUTING.md) の「クレジットの書き方」。

元の作者の名前は、作者本人から外すよう求められたとき以外は消しません。直した人は「改変」の欄に足します。

「作者の連絡先」は任意です。書くときは公開してよい連絡先（GitHub のアカウント、SNS など）にしてください。

| 物（フォルダ） | 作者 | 作者の連絡先 | 改変 | 許諾 |
|---|---|---|---|---|
| `objects/airport/runway`・`objects/airport/taxiway`・`objects/airport/air_stop`・`objects/airport/air_depot`（滑走路・誘導路・空港の駅・格納庫。滑走路と誘導路の絵は数式、駅と格納庫の絵は Blender。滑走路と誘導路の値は pak128 の初期の物を目安にした） | pak256.LongScale チーム | | | CC BY-SA 4.0（`draw_airport.py`・`pavement.py`・`blender/` は MIT） |
| `objects/airport/heliport`・`objects/airport/heliport_stop`（ヘリポートの離着陸場と乗り場。離着陸場の絵は数式、乗り場の絵は Blender。値は滑走路と同じ） | pak256.LongScale チーム | | | CC BY-SA 4.0（`draw_airport.py`・`blender/` は MIT） |
| `objects/airport/runway_large`・`objects/airport/runway_shoulder`・`objects/airport/taxiway_large`・`objects/airport/taxiway_shoulder`・`objects/airport/taxiway_shoulder_outer`・`objects/airport/runway_end`・`objects/airport/apron`・`objects/airport/air_stop_large`・`objects/airport/hangar_3x3`（大型の滑走路・誘導路・路肩、滑走路の端の飾り、大型の駐機場と 3×3 の格納庫。値は今の滑走路・誘導路に合わせた） | pak256.LongScale チーム | | | CC BY-SA 4.0（`draw_airport_large.py`・`blender/` は MIT） |
| `objects/airport/oneway_sign`（誘導路の一方通行の標識。路面の矢印） | pak256.LongScale チーム | | | CC BY-SA 4.0（`draw_airport_sign.py` は MIT） |
| `objects/city/town_buildings`（役場・住宅・商業・工業 28 種。絵は Blender で描いた物で、`blender/` は MIT） | pak256.LongScale チーム | | | CC BY-SA 4.0（`draw_buildings.py` は MIT） |
| `objects/city/headquarters`（本社 3 段。絵は Blender で描いた物で、`blender/` は MIT） | pak256.LongScale チーム | | | CC BY-SA 4.0（`draw_headquarters.py` は MIT） |
| `objects/city/attraction`（競技場。絵は Blender で描いた物で、`blender/` は MIT） | pak256.LongScale チーム | | | CC BY-SA 4.0（`draw_attraction.py` は MIT） |
| `objects/city/large_buildings`（2×2 升の百貨店と高層の事務所。絵は Blender で描いた物で、`blender/` は MIT） | pak256.LongScale チーム | | | CC BY-SA 4.0（`draw_large_buildings.py` は MIT） |
| `objects/city/town_blocks`（店の列と L 字の角地。絵は Blender で描いた物で、`blender/` は MIT） | pak256.LongScale チーム | | | CC BY-SA 4.0（`draw_town_blocks.py` は MIT） |
| `objects/city/town_towers`（3×3 升の再開発の塔と 3×1 升の長い集合住宅。絵は Blender で描いた物で、`blender/` は MIT） | pak256.LongScale チーム | | | CC BY-SA 4.0（`draw_town_towers.py` は MIT） |
| `objects/citycar/citycars`（街の車 3 種。絵は Blender。値は pak128 の街の車の機能上の数値と同じ） | pak256.LongScale チーム | | | CC BY-SA 4.0（`draw_citycars.py`・`blender/` は MIT） |
| `objects/ground/Outside` | pak256.LongScale チーム | | | CC BY-SA 4.0 |
| `objects/ground/temperate`（地面一式） | pak256.LongScale チーム | | | CC BY-SA 4.0（`.py` は MIT） |
| `objects/gui`（GUI の絵一式） | pak256.LongScale チーム | | | CC BY-SA 4.0（`draw_gui.py`・`gui_art.py`・`gui_icons.py`・`gui_symbols.py`・`icon_parts.py`・`logo.py`・`make_logo_scene.py`・`tile_art.py`・`blender/` は MIT） |
| `objects/industry/coal_chain`（炭鉱と石炭火力の発電所。絵は Blender で描いた物で、`blender/` は MIT。値は pak128 に合わせた） | pak256.LongScale チーム | | | CC BY-SA 4.0（`draw_industry.py` は MIT） |
| `objects/industry/wood_chain`（植林地・製材所・家具工場・家具店。絵は Blender で描いた物で、`blender/` は MIT。値は pak128 を目安にした） | pak256.LongScale チーム | | | CC BY-SA 4.0（`draw_wood_chain.py` は MIT） |
| `objects/industry/oil_chain`（油田・製油所・給油所 2 つ。絵は Blender で描いた物で、`blender/` は MIT。値は pak128 に合わせた） | pak256.LongScale チーム | | | CC BY-SA 4.0（`draw_oil_chain.py` は MIT） |
| `objects/industry/industry_art.py`（産業を描く部品） | pak256.LongScale チーム | | | MIT |
| `objects/pedestrian/walkers`（歩行者 3 種。絵は 1 画素ずつ描いた点の絵） | pak256.LongScale チーム | | | CC BY-SA 4.0（`draw_pedestrians.py` は MIT） |
| `objects/river`（川 3 段。値は pak128 の川を目安にした） | pak256.LongScale チーム | | | CC BY-SA 4.0（`draw_river.py` は MIT） |
| `objects/scenery/trees`（木 8 種。絵は Blender） | pak256.LongScale チーム | | | CC BY-SA 4.0（`draw_trees.py`・`blender/` の `.py` は MIT） |
| `objects/signal/rail_signal`・`rail_semaphore`・`tram_signal`・`monorail_signal`・`narrow_signal`・`wide_signal`（線路・路面電車・モノレール・狭軌・広軌の信号と、選択の終わりの標識。絵は Blender で、`signal_layout.py`・`blender/`・`rail_signal/draw_signal.py` は MIT） | pak256.LongScale チーム | | | CC BY-SA 4.0 |
| `objects/smoke`（煙 4 種。絵は Blender） | pak256.LongScale チーム | | | CC BY-SA 4.0（`draw_smoke.py`・`smoke_spec.py`・`blender/` の `.py` は MIT） |
| `objects/station/road_stops`（バス停と荷役所。絵は Blender で、`blender/` と `draw_stops.py` は MIT） | pak256.LongScale チーム | | | CC BY-SA 4.0 |
| `objects/station/rail_stops`（線路の駅。絵は Blender で、`blender/`・`layout.py`・`draw_stops.py` は MIT） | pak256.LongScale チーム | | | CC BY-SA 4.0 |
| `objects/station/station_houses`（駅舎。絵は Blender で、`blender/`・`house_layout.py`・`draw_houses.py` は MIT） | pak256.LongScale チーム | | | CC BY-SA 4.0 |
| `objects/station/tram_stops`（路面電車の停留所。絵は Blender で、`blender/` と `draw_stops.py` は MIT） | pak256.LongScale チーム | | | CC BY-SA 4.0 |
| `objects/station/ports`（桟橋・岸壁・運河の船着き場・大型船の港。絵は Blender で描いた物） | pak256.LongScale チーム | | | CC BY-SA 4.0（`draw_ports.py`・`layout.py`・`blender/` は MIT） |
| `objects/station/monorail_stops`（モノレールの駅。絵は Blender で、`blender/`・`layout.py`・`draw_stops.py` は MIT） | pak256.LongScale チーム | | | CC BY-SA 4.0 |
| `objects/station/narrow_stops`（狭軌の駅。絵は線路の駅の Blender のモデルで描き、`draw_stops.py` は MIT） | pak256.LongScale チーム | | | CC BY-SA 4.0 |
| `objects/station/wide_stops`（広軌の駅。絵は線路の駅の Blender のモデルで描き、`draw_stops.py` は MIT） | pak256.LongScale チーム | | | CC BY-SA 4.0 |
| `objects/vehicle/air/cargo_drone`（貨物ドローン。絵は Blender で描いた。値は自分で決めた（docs/airport.md）） | pak256.LongScale チーム | | | CC BY-SA 4.0（`draw_aircraft.py` と `objects/vehicle/air/` の `blender/` は MIT） |
| `objects/vehicle/air/helicopter`（旅客ヘリコプター。絵は Blender で描いた。値は実物の Bell 212 級を元に決めた（docs/airport.md）） | pak256.LongScale チーム | | | CC BY-SA 4.0（`draw_aircraft.py` と `objects/vehicle/air/` の `blender/` は MIT） |
| `objects/vehicle/air/airliner`・`objects/vehicle/air/airliner_large`・`objects/vehicle/air/airliner_jet`・`objects/vehicle/air/airliner_prop`（旅客機・大型旅客機・中型ジェット旅客機・中型プロペラ旅客機。絵は Blender で描いた（小型と中型プロペラは #766、中型ジェットと大型は #767）。値は pak128 の機能上の数値を元にした（変えた値は docs/vehicles.md）） | pak256.LongScale チーム | | | CC BY-SA 4.0（`draw_aircraft.py` と `objects/vehicle/air/` の `blender/` は MIT） |
| `objects/vehicle/air/airliner_a300`・`objects/vehicle/air/airliner_a350`・`objects/vehicle/air/airliner_md90`（中型広胴ジェット旅客機・大型広胴ジェット旅客機・中型後部エンジンジェット旅客機。絵は Blender で描いた（#767）。値は pak128 の機能上の数値を元にした（変えた値は docs/vehicles.md）） | pak256.LongScale チーム | | | CC BY-SA 4.0（`draw_aircraft.py` と `objects/vehicle/air/` の `blender/` は MIT） |
| `objects/vehicle/air/airliner_comet`・`objects/vehicle/air/airliner_727`・`objects/vehicle/air/airliner_dc10`（初期ジェット旅客機・中型三発ジェット旅客機・広胴三発ジェット旅客機。絵は Blender で描いた（#767）。値は pak128 の機能上の数値を元にした（変えた値は docs/vehicles.md）） | pak256.LongScale チーム | | | CC BY-SA 4.0（`draw_aircraft.py` と `objects/vehicle/air/` の `blender/` は MIT） |
| `objects/vehicle/air/airliner_dc3`・`objects/vehicle/air/airliner_constellation`（初期双発旅客機・大型四発旅客機。絵は Blender で描いた（#766）。値は pak128 の機能上の数値を元にした（変えた値は docs/vehicles.md）） | pak256.LongScale チーム | | | CC BY-SA 4.0（`draw_aircraft.py` と `objects/vehicle/air/` の `blender/` は MIT） |
| `objects/vehicle/monorail/monorail`（跨座式モノレールの車両。絵は Blender で描いた（#764）。値は pak128 の機能上の数値を元にした（変えた値は docs/vehicles.md）。`draw_monorail.py` と `blender/` は MIT） | pak256.LongScale チーム | | | CC BY-SA 4.0 |
| `objects/vehicle/monorail/cargo_motor`・`container_wagon`（モノレールの貨物の動力車とコンテナの貨車。絵は Blender で描いた（#1114）。値は docs/vehicles.md（#1080）。`blender/` は MIT） | pak256.LongScale チーム | | | CC BY-SA 4.0 |
| `objects/vehicle/narrow/`（狭軌の小型ディーゼル機関車・気動車・混載貨車・石炭の貨車・木材の貨車。絵は Blender で、`blender/` は MIT。値は pak256 の標準軌の自前の車両が元（docs/vehicles.md）。`draw_narrow.py` は MIT） | pak256.LongScale チーム | | | CC BY-SA 4.0 |
| `objects/vehicle/rail/railcar`・`objects/vehicle/rail/railcar_trailer`（気動車と付随車。絵は Blender。`blender/` は MIT）。`objects/vehicle/rail/railcar_2`・`railcar_trailer_2`（気動車と付随車の 2 形。絵は Blender。`blender/` は MIT）。`objects/vehicle/rail/diesel_loco`・`diesel_loco_2`（絵は Blender。`blender/` は MIT。`diesel_loco_2` は 2 形）・`mail_van`・`coal_wagon`・`oil_wagon`・`log_wagon`・`mixed_wagon`（ディーゼル機関車・郵便車・石炭の貨車・石油のタンク車・長物用の貨車・混載用の貨車。絵は Blender で、各フォルダの `blender/` は MIT）。`objects/vehicle/rail/steam_loco`・`passenger_coach`・`electric_loco`（蒸気機関車・客車・電気機関車。絵は Blender で、`blender/` は MIT）。`objects/vehicle/rail/electric_loco_2`（電気機関車 2 形。絵は Blender。`blender/` は MIT）。`objects/vehicle/rail/passenger_coach_2`（客車 2 形。絵は Blender。`blender/` は MIT）。`objects/vehicle/rail/emu`・`emu_trailer`（電車の電動車と付随車。絵は Blender。`blender/` は MIT）。`objects/vehicle/rail/emu_2`・`emu_trailer_2`（電車 2 形の電動車と付随車。絵は Blender。`blender/` は MIT）。`objects/vehicle/rail/express_emu_lead`・`express_emu_middle`・`express_emu_tail`（高速の電車の先頭車・中間車・後ろの先頭車。絵は Blender。`blender/` は MIT）。いずれも値は pak128 の機能上の数値を元にした（変えた値は docs/vehicles.md） | pak256.LongScale チーム | | | CC BY-SA 4.0（`draw_trains.py` は MIT） |
| `objects/vehicle/road/bus`・`objects/vehicle/road/city_bus`・`objects/vehicle/road/mail_truck`・`objects/vehicle/road/post_truck`・`objects/vehicle/road/coal_truck`・`objects/vehicle/road/oil_truck`・`objects/vehicle/road/log_truck`・`objects/vehicle/road/furniture_truck`・`objects/vehicle/road/coal_truck_2`・`objects/vehicle/road/log_truck_2`・`objects/vehicle/road/furniture_truck_2`（バス・路線バス・郵便のトラック・郵便バン・石炭のトラック・タンクローリー・長物用のトラック・混載用のトラック・トラックの 2 代目 3 台。絵は Blender で、各フォルダの `blender/` は MIT。値は pak128 の機能上の数値を元にした（変えた値は docs/vehicles.md）） | pak256.LongScale チーム | | | CC BY-SA 4.0（`draw_vehicles.py` は MIT） |
| `objects/vehicle/tram`（路面電車と市電と低床の路面電車（`lowfloor_tram_*`。#1089）。絵は Blender で描いた（#764）。値は pak128 の機能上の数値を元にした（変えた値は docs/vehicles.md）） | pak256.LongScale チーム | | | CC BY-SA 4.0（`draw_tram.py` と `blender/` は MIT） |
| `objects/vehicle/water/ferry`・`objects/vehicle/water/cargo_ship`・`objects/vehicle/water/large_ferry`・`objects/vehicle/water/liner`（旅客船・貨物船・大型フェリー・大型客船。絵は Blender で、`blender/` は MIT。値は pak128 の機能上の数値を元にした（変えた値は docs/vehicles.md）） | pak256.LongScale チーム | | | CC BY-SA 4.0（`draw_ships.py` と `blender/` は MIT） |
| `objects/vehicle/wide/`（広軌のディーゼル機関車・気動車・混載貨車と、2 形（ディーゼル機関車 2 形・気動車 2 形）・客車。絵は Blender で、`blender/` は MIT。値は pak256 の標準軌の自前の車両が元（docs/vehicles.md）。`draw_wide.py` は MIT） | pak256.LongScale チーム | | | CC BY-SA 4.0 |
| `objects/goods`（貨物 9 つ。名前と値は pak128 と同じ） | pak256.LongScale チーム | | | CC BY-SA 4.0 |
| `infra`（道路・線路・路面軌道・運河・モノレール・狭軌・広軌の way、標準軌のレールだけの重ねる道、高架、橋、トンネル、車庫、架線、踏切。絵は AMI の Blender の描く道具で描き、路面・線路・高架・橋・坑口・踏切・架線などは pak256 の部品や材質に差し替えた（`tools/ami_way*.py`。車庫の絵は AMI の道具でなく pak256 が描いた。下の行）。dat は `tools/ami_way.py` が書き出す。建設費と維持費は、手本のある物は pak128 の機能上の数値と同じ） | 128na（AMI） | `128na/simutrans-addon-dev` | pak256.LongScale チーム（AMI の絵と寸法をもとに 256 の規格で描き直した） | CC BY-SA 4.0（元の AMI は CC BY 4.0） |
| `infra/*/pak256_*_depot/` の PNG（車庫 7 種の絵。Blender で描いた物。`objects/station/depots/blender/` は MIT） | pak256.LongScale チーム | | | CC BY-SA 4.0 |
| `text`（物の名前の訳・街の名前。日本語・英語） | pak256.LongScale チーム | | | CC BY-SA 4.0 |
| `sound`（車両と産業の効果音と `sound.tab`。`tools/make_sounds.py` で合成した自作の物。録音や他人の素材は使っていない） | pak256.LongScale チーム | | | CC BY-SA 4.0（`tools/make_sounds.py` は MIT） |
| `demo`（初期マップ `demo.sve`） | 128na | `128na` | | CC BY-SA 4.0 |
