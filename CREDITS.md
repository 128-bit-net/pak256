# 作者の一覧

pak256.LongScale に入っている物の作者と、直した人の一覧。書き方は [CONTRIBUTING.md](CONTRIBUTING.md) の「クレジットの書き方」。

元の作者の名前は、作者本人から外すよう求められたとき以外は消しません。直した人は「改変」の欄に足します。

「作者の連絡先」は任意です。書くときは公開してよい連絡先（GitHub のアカウント、SNS など）にしてください。

| 物（フォルダ） | 作者 | 作者の連絡先 | 改変 | 許諾 |
|---|---|---|---|---|
| `objects/airport/runway`・`objects/airport/taxiway`・`objects/airport/air_stop`・`objects/airport/air_stop_no_tower`・`objects/airport/air_depot`・`objects/airport/air_floodlight`・`objects/airport/air_paving`・`objects/airport/air_tower`（滑走路・誘導路・空港の駅・格納庫。滑走路と誘導路の絵は数式、駅と格納庫の絵は Blender。滑走路と誘導路の値は pak128 の初期の物を目安にした） | pak256.LongScale チーム | | | CC BY-SA 4.0（`draw_airport.py`・`pavement.py`・`blender/` は MIT） |
| `objects/airport/heliport_single`（ヘリポートの乗り場。絵は Blender） | pak256.LongScale チーム | | | CC BY-SA 4.0（`draw_airport.py`・`blender/` は MIT） |
| `objects/airport/runway_large`・`objects/airport/runway_shoulder`・`objects/airport/taxiway_large`・`objects/airport/taxiway_shoulder`・`objects/airport/taxiway_shoulder_outer`・`objects/airport/runway_end`・`objects/airport/apron`・`objects/airport/air_stop_large`・`objects/airport/air_stop_large_busy`（部品入り）・`objects/airport/hangar_3x3`（大型の滑走路・誘導路・路肩、滑走路の端の飾り、大型の駐機場と 3×3 の格納庫。値は今の滑走路・誘導路に合わせた） | pak256.LongScale チーム | | | CC BY-SA 4.0（`draw_airport_large.py`・`blender/` は MIT） |
| `objects/airport/terminal`（空港のターミナルの本館・ウイング・両側の搭乗棟・前の広場。絵は Blender で、`blender/`・`terminal_layout.py`・`draw_terminal.py` は MIT） | pak256.LongScale チーム | | | CC BY-SA 4.0 |
| `objects/airport/oneway_sign`（誘導路の一方通行の標識。路面の矢印） | pak256.LongScale チーム | | | CC BY-SA 4.0（`draw_airport_sign.py` は MIT） |
| `objects/city/town_buildings`（役場・住宅・商業・工業の街の建物。絵は Blender で描いた物で、`blender/` は MIT） | pak256.LongScale チーム | | | CC BY-SA 4.0（`draw_buildings.py` は MIT） |
| `objects/city/headquarters`（本社 3 段。絵は Blender で描いた物で、`blender/` は MIT） | pak256.LongScale チーム | | | CC BY-SA 4.0（`draw_headquarters.py` は MIT） |
| `objects/city/attraction`（競技場。絵は Blender で描いた物で、`blender/` は MIT） | pak256.LongScale チーム | | | CC BY-SA 4.0（`draw_attraction.py` は MIT） |
| `objects/city/large_buildings`（2×2 升の百貨店と高層の事務所。絵は Blender で描いた物で、`blender/` は MIT） | pak256.LongScale チーム | | | CC BY-SA 4.0（`draw_large_buildings.py` は MIT） |
| `objects/city/town_blocks`（店の列と L 字の角地。絵は Blender で描いた物で、`blender/` は MIT） | pak256.LongScale チーム | | | CC BY-SA 4.0（`draw_town_blocks.py` は MIT） |
| `objects/city/town_towers`（3×3 升の再開発の塔と 3×1 升の長い集合住宅。絵は Blender で描いた物で、`blender/` は MIT） | pak256.LongScale チーム | | | CC BY-SA 4.0（`draw_town_towers.py` は MIT） |
| `objects/citycar/citycars`（街の車 12 種。絵は Blender。1930 年の 3 種の値は pak128 の街の車の機能上の数値と同じ） | pak256.LongScale チーム | | | CC BY-SA 4.0（`draw_citycars.py`・`blender/` は MIT） |
| `objects/ground/Outside` | pak256.LongScale チーム | | | CC BY-SA 4.0 |
| `objects/ground/temperate`（地面一式） | pak256.LongScale チーム | | | CC BY-SA 4.0（`.py` は MIT） |
| `objects/gui`（GUI の絵一式） | pak256.LongScale チーム | | | CC BY-SA 4.0（`draw_gui.py`・`gui_art.py`・`gui_icons.py`・`gui_symbols.py`・`icon_parts.py`・`logo.py`・`make_logo_scene.py`・`tile_art.py`・`blender/` は MIT） |
| `objects/industry/coal_chain`（炭鉱と石炭火力の発電所。絵は Blender で描いた物で、`blender/` は MIT。値は pak128 に合わせた） | pak256.LongScale チーム | | | CC BY-SA 4.0（`draw_industry.py` は MIT） |
| `objects/industry/wood_chain`（植林地・製材所・家具工場・家具店。絵は Blender で描いた物で、`blender/` は MIT。値は pak128 を目安にした） | pak256.LongScale チーム | | | CC BY-SA 4.0（`draw_wood_chain.py` は MIT） |
| `objects/industry/oil_chain`（油田・製油所・給油所 2 つ。絵は Blender で描いた物で、`blender/` は MIT。値は pak128 に合わせた） | pak256.LongScale チーム | | | CC BY-SA 4.0（`draw_oil_chain.py` は MIT） |
| `objects/industry/steel_chain`（鉄鉱山・製鉄所・建材店 2 つ。絵は Blender で描いた物で、`blender/` は MIT。値は pak128 に合わせた） | pak256.LongScale チーム | | | CC BY-SA 4.0（`draw_steel_chain.py` は MIT） |
| `objects/industry/food_chain`（穀物の農場と畑・食品工場・食料品店 2 つ。建物の絵は Blender（`blender/`）、畑はスクリプトで描いた絵。値は pak128 を目安にした） | pak256.LongScale チーム | | | CC BY-SA 4.0（`draw_food_chain.py`・`grain_field_art.py`・`blender/` の `.py` は MIT） |
| `objects/industry/industry_art.py`（産業の表を書く部品） | pak256.LongScale チーム | | | MIT |
| `objects/pedestrian/walkers`（歩行者 3 種。絵は 1 画素ずつ描いた点の絵） | pak256.LongScale チーム | | | CC BY-SA 4.0（`draw_pedestrians.py` は MIT） |
| `objects/power`（送電線・橋・トンネル・地下の線・変電所。絵は Blender で描いた物に、電線をスクリプトで引いた。値は pak128 に合わせた） | pak256.LongScale チーム | | | CC BY-SA 4.0（`draw_power.py`・`power_layout.py`・`blender/` の `.py` は MIT） |
| `objects/river`（川 3 段。値は pak128 の川を目安にした） | pak256.LongScale チーム | | | CC BY-SA 4.0（`draw_river.py` は MIT） |
| `objects/scenery/trees`（木 8 種。絵は Blender） | pak256.LongScale チーム | | | CC BY-SA 4.0（`draw_trees.py`・`blender/` の `.py` は MIT） |
| `objects/scenery/fields`（地面の飾りの緑の畑 2 向き・麦畑・刈り跡の畑 2 向き。共通の部品は `objects/scenery/decor/`） | pak256.LongScale チーム | | | CC BY-SA 4.0（`.py` は MIT） |
| `objects/scenery/shrubs`（地面の飾りの茂みと丈の高い草は密とまばら、野の花の草地、葦） | pak256.LongScale チーム | | | CC BY-SA 4.0（`.py` は MIT） |
| `objects/scenery/rocks`（地面の飾りの岩。転石 2 種と露岩、川原の石） | pak256.LongScale チーム | | | CC BY-SA 4.0（`.py` は MIT） |
| `objects/signal/rail_signal`・`rail_semaphore`・`tram_signal`・`monorail_signal`・`narrow_signal`・`wide_signal`・`narrow_semaphore`・`wide_semaphore`（線路・路面電車・モノレール・狭軌・広軌の信号と、選択の終わり・一方通行の標識。絵は Blender で、`signal_layout.py`・`blender/`・`rail_signal/draw_signal.py` は MIT） | pak256.LongScale チーム | | | CC BY-SA 4.0 |
| `objects/signal/road_sign`（道路の信号機と標識 6 種。絵は Blender で、`road_sign_layout.py`・`blender/road_signs.py`・`blender/render_road_signs.py`・`road_sign/draw_road_sign.py` は MIT） | pak256.LongScale チーム | | | CC BY-SA 4.0 |
| `objects/smoke`（煙 4 種。絵は Blender） | pak256.LongScale チーム | | | CC BY-SA 4.0（`draw_smoke.py`・`smoke_spec.py`・`blender/` の `.py` は MIT） |
| `objects/station/road_stops`（バス停と荷役所。絵は Blender で、`blender/` と `draw_stops.py` は MIT） | pak256.LongScale チーム | | | CC BY-SA 4.0 |
| `objects/station/rail_stops`（線路の駅。絵は Blender で、`blender/`・`layout.py`・`draw_stops.py` は MIT） | pak256.LongScale チーム | | | CC BY-SA 4.0 |
| `objects/station/station_houses`（駅舎。絵は Blender で、`blender/`・`house_layout.py`・`draw_houses.py` は MIT） | pak256.LongScale チーム | | | CC BY-SA 4.0 |
| `objects/station/station_plaza`（駅前広場の部品。絵は Blender で、`blender/`・`plaza_layout.py`・`draw_plaza.py` は MIT） | pak256.LongScale チーム | | | CC BY-SA 4.0 |
| `objects/station/station_stairs`（高架の駅の階段。絵は Blender で、`blender/`・`stairs_layout.py`・`draw_stairs.py` は MIT） | pak256.LongScale チーム | | | CC BY-SA 4.0 |
| `objects/station/tram_stops`（路面電車の停留所。絵は Blender で、`blender/` と `draw_stops.py` は MIT） | pak256.LongScale チーム | | | CC BY-SA 4.0 |
| `objects/station/ports`（桟橋・岸壁・運河の船着き場・大型船の港。絵は Blender で描いた物） | pak256.LongScale チーム | | | CC BY-SA 4.0（`draw_ports.py`・`layout.py`・`blender/` は MIT） |
| `objects/station/monorail_stops`（モノレールの駅。絵は Blender で、`blender/`・`layout.py`・`draw_stops.py` は MIT） | pak256.LongScale チーム | | | CC BY-SA 4.0 |
| `objects/station/narrow_stops`（狭軌の駅。絵は線路の駅の Blender のモデルで描き、`draw_stops.py` は MIT） | pak256.LongScale チーム | | | CC BY-SA 4.0 |
| `objects/station/wide_stops`（広軌の駅。絵は線路の駅の Blender のモデルで描き、`draw_stops.py` は MIT） | pak256.LongScale チーム | | | CC BY-SA 4.0 |
| `objects/station/seawall`（港の護岸の部品。絵は Blender で、`blender/`・`seawall_layout.py`・`draw_seawall.py` は MIT） | pak256.LongScale チーム | | | CC BY-SA 4.0 |
| `objects/station/cargo_yard`（港の荷さばき場の部品。絵は Blender で、`blender/`・`yard_layout.py`・`draw_yard.py` は MIT） | pak256.LongScale チーム | | | CC BY-SA 4.0 |
| `objects/vehicle/air/cargo_drone`（貨物ドローン。絵は Blender で描いた。値は自分で決めた（docs/airport.md）） | pak256.LongScale チーム | | | CC BY-SA 4.0（`draw_aircraft.py` と `objects/vehicle/air/` の `blender/` は MIT） |
| `objects/vehicle/air/cargo_drone_heavy`（大型の貨物ドローン。絵は Blender で描いた。値は自分で決めた（docs/airport.md）） | pak256.LongScale チーム | | | CC BY-SA 4.0（`draw_aircraft.py` と `objects/vehicle/air/` の `blender/` は MIT） |
| `objects/vehicle/air/helicopter`（旅客ヘリコプター。絵は Blender で描いた。値は実物の Bell 212 級を元に決めた（docs/airport.md）） | pak256.LongScale チーム | | | CC BY-SA 4.0（`draw_aircraft.py` と `objects/vehicle/air/` の `blender/` は MIT） |
| `objects/vehicle/air/airliner`（旅客機。絵は Blender で描いた（#766）。値は pak128 の機能上の数値を元にした（変えた値は docs/vehicles.md）） | pak256.LongScale チーム | | | CC BY-SA 4.0（`draw_aircraft.py` と `objects/vehicle/air/` の `blender/` は MIT） |
| `objects/vehicle/air/airliner_large`（大型旅客機。絵は Blender で描いた（#767）。値は pak128 の機能上の数値を元にした（変えた値は docs/vehicles.md）） | pak256.LongScale チーム | | | CC BY-SA 4.0（`draw_aircraft.py` と `objects/vehicle/air/` の `blender/` は MIT） |
| `objects/vehicle/air/airliner_jet`（中型ジェット旅客機。絵は Blender で描いた（#767）。値は pak128 の機能上の数値を元にした（変えた値は docs/vehicles.md）） | pak256.LongScale チーム | | | CC BY-SA 4.0（`draw_aircraft.py` と `objects/vehicle/air/` の `blender/` は MIT） |
| `objects/vehicle/air/airliner_prop`（中型プロペラ旅客機。絵は Blender で描いた（#766）。値は pak128 の機能上の数値を元にした（変えた値は docs/vehicles.md）） | pak256.LongScale チーム | | | CC BY-SA 4.0（`draw_aircraft.py` と `objects/vehicle/air/` の `blender/` は MIT） |
| `objects/vehicle/air/airliner_a300`（中型広胴ジェット旅客機。絵は Blender で描いた（#767）。値は pak128 の機能上の数値を元にした（変えた値は docs/vehicles.md）） | pak256.LongScale チーム | | | CC BY-SA 4.0（`draw_aircraft.py` と `objects/vehicle/air/` の `blender/` は MIT） |
| `objects/vehicle/air/airliner_a350`（大型広胴ジェット旅客機。絵は Blender で描いた（#767）。値は pak128 の機能上の数値を元にした（変えた値は docs/vehicles.md）） | pak256.LongScale チーム | | | CC BY-SA 4.0（`draw_aircraft.py` と `objects/vehicle/air/` の `blender/` は MIT） |
| `objects/vehicle/air/airliner_md90`（中型後部エンジンジェット旅客機。絵は Blender で描いた（#767）。値は pak128 の機能上の数値を元にした（変えた値は docs/vehicles.md）） | pak256.LongScale チーム | | | CC BY-SA 4.0（`draw_aircraft.py` と `objects/vehicle/air/` の `blender/` は MIT） |
| `objects/vehicle/air/airliner_comet`（初期ジェット旅客機。絵は Blender で描いた（#767）。値は pak128 の機能上の数値を元にした（変えた値は docs/vehicles.md）） | pak256.LongScale チーム | | | CC BY-SA 4.0（`draw_aircraft.py` と `objects/vehicle/air/` の `blender/` は MIT） |
| `objects/vehicle/air/airliner_727`（中型三発ジェット旅客機。絵は Blender で描いた（#767）。値は pak128 の機能上の数値を元にした（変えた値は docs/vehicles.md）） | pak256.LongScale チーム | | | CC BY-SA 4.0（`draw_aircraft.py` と `objects/vehicle/air/` の `blender/` は MIT） |
| `objects/vehicle/air/airliner_dc10`（広胴三発ジェット旅客機。絵は Blender で描いた（#767）。値は pak128 の機能上の数値を元にした（変えた値は docs/vehicles.md）） | pak256.LongScale チーム | | | CC BY-SA 4.0（`draw_aircraft.py` と `objects/vehicle/air/` の `blender/` は MIT） |
| `objects/vehicle/air/airliner_dc3`（初期双発旅客機。絵は Blender で描いた（#766）。値は pak128 の機能上の数値を元にした（変えた値は docs/vehicles.md）） | pak256.LongScale チーム | | | CC BY-SA 4.0（`draw_aircraft.py` と `objects/vehicle/air/` の `blender/` は MIT） |
| `objects/vehicle/air/airliner_constellation`（大型四発旅客機。絵は Blender で描いた（#766）。値は pak128 の機能上の数値を元にした（変えた値は docs/vehicles.md）） | pak256.LongScale チーム | | | CC BY-SA 4.0（`draw_aircraft.py` と `objects/vehicle/air/` の `blender/` は MIT） |
| `objects/vehicle/air/airship`（小型の飛行船。絵は Blender で描いた。値は自分で決めた（docs/airport.md）） | pak256.LongScale チーム | | | CC BY-SA 4.0（`draw_aircraft.py` と `objects/vehicle/air/` の `blender/` は MIT） |
| `objects/vehicle/air/airship_large`（大型の飛行船。絵は Blender で描いた。値は自分で決めた（docs/airport.md）） | pak256.LongScale チーム | | | CC BY-SA 4.0（`draw_aircraft.py` と `objects/vehicle/air/` の `blender/` は MIT） |
| `objects/vehicle/air/airship_cargo`（大型の貨物飛行船。絵は Blender で描いた。値は自分で決めた（docs/airport.md）） | pak256.LongScale チーム | | | CC BY-SA 4.0（`draw_aircraft.py` と `objects/vehicle/air/` の `blender/` は MIT） |
| `objects/vehicle/air/balloon`（熱気球。絵は Blender で描いた。値は自分で決めた（docs/airport.md）） | pak256.LongScale チーム | | | CC BY-SA 4.0（`draw_aircraft.py` と `objects/vehicle/air/` の `blender/` は MIT） |
| `objects/vehicle/monorail/monorail`（跨座式のモノレール。絵は Blender で描いた（#764）。値は pak128 の機能上の数値を元にした（変えた値は docs/vehicles.md）。`draw_monorail.py` と `blender/` は MIT） | pak256.LongScale チーム | | | CC BY-SA 4.0 |
| `objects/vehicle/monorail/emu_1960`・`emu_1985`・`emu_2015`（モノレールの旅客の 2 代目・3 代目・無人運転。絵は Blender で描いた（#1808）。値は pak128 の機能上の数値を元にした（docs/vehicles.md）。`blender/` は MIT） | pak256.LongScale チーム | | | CC BY-SA 4.0 |
| `objects/vehicle/monorail/cargo_motor`・`cargo_motor_1985`（モノレールの貨物の動力車と 2 形。絵は Blender で描いた（#1114・#1808）。値は docs/vehicles.md（#1080・#1808）。`blender/` は MIT） | pak256.LongScale チーム | | | CC BY-SA 4.0 |
| `objects/vehicle/monorail/hopper_wagon`・`tank_wagon`（モノレールの石炭のホッパー車・タンク車。絵は Blender で描いた（#1174）。値は docs/vehicles.md。`blender/` は MIT） | pak256.LongScale チーム | | | CC BY-SA 4.0 |
| `objects/vehicle/monorail/container_wagon`（モノレールのコンテナの貨車。絵は Blender で描いた（#1114）。値は docs/vehicles.md（#1080）。`blender/` は MIT） | pak256.LongScale チーム | | | CC BY-SA 4.0 |
| `objects/vehicle/narrow/coal_wagon`（狭軌の石炭の貨車。絵は Blender で、`blender/` は MIT。値は pak256 の標準軌の自前の車両が元（docs/vehicles.md）。`draw_narrow.py` は MIT） | pak256.LongScale チーム | | | CC BY-SA 4.0 |
| `objects/vehicle/narrow/diesel_loco`（狭軌の小型ディーゼル機関車。絵は Blender で、`blender/` は MIT。値は pak256 の標準軌の自前の車両が元（docs/vehicles.md）。`draw_narrow.py` は MIT） | pak256.LongScale チーム | | | CC BY-SA 4.0 |
| `objects/vehicle/narrow/diesel_loco_1970`（狭軌のディーゼル機関車 2 形。絵は Blender で、`blender/` は MIT。値は pak256 の標準軌の自前の車両が元（docs/vehicles.md）。`draw_narrow.py` は MIT） | pak256.LongScale チーム | | | CC BY-SA 4.0 |
| `objects/vehicle/narrow/log_wagon`（狭軌の木材の貨車。絵は Blender で、`blender/` は MIT。値は pak256 の標準軌の自前の車両が元（docs/vehicles.md）。`draw_narrow.py` は MIT） | pak256.LongScale チーム | | | CC BY-SA 4.0 |
| `objects/vehicle/narrow/mixed_wagon`（狭軌の混載貨車。絵は Blender で、`blender/` は MIT。値は pak256 の標準軌の自前の車両が元（docs/vehicles.md）。`draw_narrow.py` は MIT） | pak256.LongScale チーム | | | CC BY-SA 4.0 |
| `objects/vehicle/narrow/railcar`（狭軌の気動車。絵は Blender で、`blender/` は MIT。値は pak256 の標準軌の自前の車両が元（docs/vehicles.md）。`draw_narrow.py` は MIT） | pak256.LongScale チーム | | | CC BY-SA 4.0 |
| `objects/vehicle/narrow/railcar_1980`（狭軌の気動車 2 形。絵は Blender で、`blender/` は MIT。値は pak256 の標準軌の自前の車両が元（docs/vehicles.md）。`draw_narrow.py` は MIT） | pak256.LongScale チーム | | | CC BY-SA 4.0 |
| `objects/vehicle/narrow/steam_loco`（狭軌の小型蒸気機関車。絵は Blender で、`blender/` は MIT。値は pak256 の標準軌の自前の車両が元。`draw_narrow.py` は MIT） | pak256.LongScale チーム | | | CC BY-SA 4.0 |
| `objects/vehicle/narrow/passenger_coach`（狭軌の客車。絵は Blender で、`blender/` は MIT。値は pak256 の標準軌の自前の車両が元。`draw_narrow.py` は MIT） | pak256.LongScale チーム | | | CC BY-SA 4.0 |
| `objects/vehicle/rail/railcar`（気動車。絵は Blender で、`blender/` は MIT。値は pak128 の機能上の数値を元にした（変えた値は docs/vehicles.md）） | pak256.LongScale チーム | | | CC BY-SA 4.0（`draw_trains.py` は MIT） |
| `objects/vehicle/rail/railcar_trailer`（気動車の付随車。絵は Blender で、`blender/` は MIT。値は pak128 の機能上の数値を元にした（変えた値は docs/vehicles.md）） | pak256.LongScale チーム | | | CC BY-SA 4.0（`draw_trains.py` は MIT） |
| `objects/vehicle/rail/railcar_2`（気動車 2 形。絵は Blender で、`blender/` は MIT。値は pak128 の機能上の数値を元にした（変えた値は docs/vehicles.md）） | pak256.LongScale チーム | | | CC BY-SA 4.0（`draw_trains.py` は MIT） |
| `objects/vehicle/rail/railcar_trailer_2`（気動車の付随車 2 形。絵は Blender で、`blender/` は MIT。値は pak128 の機能上の数値を元にした（変えた値は docs/vehicles.md）） | pak256.LongScale チーム | | | CC BY-SA 4.0（`draw_trains.py` は MIT） |
| `objects/vehicle/rail/diesel_loco`（ディーゼル機関車。絵は Blender で、`blender/` は MIT。値は pak128 の機能上の数値を元にした（変えた値は docs/vehicles.md）） | pak256.LongScale チーム | | | CC BY-SA 4.0（`draw_trains.py` は MIT） |
| `objects/vehicle/rail/diesel_loco_2`（ディーゼル機関車 2 形。絵は Blender で、`blender/` は MIT。値は pak128 の機能上の数値を元にした（変えた値は docs/vehicles.md）） | pak256.LongScale チーム | | | CC BY-SA 4.0（`draw_trains.py` は MIT） |
| `objects/vehicle/rail/diesel_loco_1995`（ディーゼル機関車 3 形。絵は Blender で、`blender/` は MIT。値は pak128 の機能上の数値を元にした（変えた値は docs/vehicles.md）） | pak256.LongScale チーム | | | CC BY-SA 4.0（`draw_trains.py` は MIT） |
| `objects/vehicle/rail/hydrogen_loco`（水素の機関車。絵は Blender で、`blender/` は MIT。値は pak128 の機能上の数値を元にしたディーゼル機関車 3 形に、広軌の 3 形から水素の機関車と同じ比を掛けた（docs/vehicles.md）） | pak256.LongScale チーム | | | CC BY-SA 4.0（`draw_trains.py` は MIT） |
| `objects/vehicle/rail/mail_van`（郵便車。絵は Blender で、`blender/` は MIT。値は pak128 の機能上の数値を元にした（変えた値は docs/vehicles.md）） | pak256.LongScale チーム | | | CC BY-SA 4.0（`draw_trains.py` は MIT） |
| `objects/vehicle/rail/coal_wagon`（石炭の貨車。絵は Blender で、`blender/` は MIT。値は pak128 の機能上の数値を元にした（変えた値は docs/vehicles.md）） | pak256.LongScale チーム | | | CC BY-SA 4.0（`draw_trains.py` は MIT） |
| `objects/vehicle/rail/oil_wagon`（石油のタンク車。絵は Blender で、`blender/` は MIT。値は pak128 の機能上の数値を元にした（変えた値は docs/vehicles.md）） | pak256.LongScale チーム | | | CC BY-SA 4.0（`draw_trains.py` は MIT） |
| `objects/vehicle/rail/log_wagon`（長物用の貨車。絵は Blender で、`blender/` は MIT。値は pak128 の機能上の数値を元にした（変えた値は docs/vehicles.md）） | pak256.LongScale チーム | | | CC BY-SA 4.0（`draw_trains.py` は MIT） |
| `objects/vehicle/rail/steel_wagon`（鋼材の貨車。絵は Blender で、`blender/` は MIT。値は pak128 の機能上の数値を元にした（変えた値は docs/vehicles.md）） | pak256.LongScale チーム | | | CC BY-SA 4.0（`draw_trains.py` は MIT） |
| `objects/vehicle/rail/mixed_wagon`（混載用の貨車。絵は Blender で、`blender/` は MIT。値は pak128 の機能上の数値を元にした（変えた値は docs/vehicles.md）） | pak256.LongScale チーム | | | CC BY-SA 4.0（`draw_trains.py` は MIT） |
| `objects/vehicle/rail/container_wagon`（コンテナ貨車。絵は Blender で、`blender/` は MIT。値は pak128 の機能上の数値を元にした（docs/vehicles.md）） | pak256.LongScale チーム | | | CC BY-SA 4.0（`draw_trains.py` は MIT） |
| `objects/vehicle/rail/hopper_wagon`（大型ホッパ貨車。絵は Blender で、`blender/` は MIT。値は pak128 の機能上の数値を元にした（docs/vehicles.md）） | pak256.LongScale チーム | | | CC BY-SA 4.0（`draw_trains.py` は MIT） |
| `objects/vehicle/rail/oil_wagon_1980`（大型タンク車。絵は Blender で、`blender/` は MIT。値は pak128 の機能上の数値を元にした（docs/vehicles.md）） | pak256.LongScale チーム | | | CC BY-SA 4.0（`draw_trains.py` は MIT） |
| `objects/vehicle/rail/steam_loco`（蒸気機関車。絵は Blender で、`blender/` は MIT。値は pak128 の機能上の数値を元にした（変えた値は docs/vehicles.md）） | pak256.LongScale チーム | | | CC BY-SA 4.0（`draw_trains.py` は MIT） |
| `objects/vehicle/rail/steam_loco_1900`（タンク式蒸気機関車。絵は Blender で、`blender/` は MIT。値は pak128 の機能上の数値を元にした。変えた値は docs/vehicles.md） | pak256.LongScale チーム | | | CC BY-SA 4.0（`draw_trains.py` は MIT） |
| `objects/vehicle/rail/passenger_coach`（客車。絵は Blender で、`blender/` は MIT。値は pak128 の機能上の数値を元にした（変えた値は docs/vehicles.md）） | pak256.LongScale チーム | | | CC BY-SA 4.0（`draw_trains.py` は MIT） |
| `objects/vehicle/rail/electric_loco`（電気機関車。絵は Blender で、`blender/` は MIT。値は pak128 の機能上の数値を元にした（変えた値は docs/vehicles.md）） | pak256.LongScale チーム | | | CC BY-SA 4.0（`draw_trains.py` は MIT） |
| `objects/vehicle/rail/electric_loco_2`（電気機関車 2 形。絵は Blender で、`blender/` は MIT。値は pak128 の機能上の数値を元にした（変えた値は docs/vehicles.md）） | pak256.LongScale チーム | | | CC BY-SA 4.0（`draw_trains.py` は MIT） |
| `objects/vehicle/rail/electric_loco_2000`（電気機関車 3 形。絵は Blender で、`blender/` は MIT。値は pak128 の機能上の数値を元にした（変えた値は docs/vehicles.md）） | pak256.LongScale チーム | | | CC BY-SA 4.0（`draw_trains.py` は MIT） |
| `objects/vehicle/rail/passenger_coach_2`（客車 2 形。絵は Blender で、`blender/` は MIT。値は pak128 の機能上の数値を元にした（変えた値は docs/vehicles.md）） | pak256.LongScale チーム | | | CC BY-SA 4.0（`draw_trains.py` は MIT） |
| `objects/vehicle/rail/emu`（電車（電動車）。絵は Blender で、`blender/` は MIT。値は pak128 の機能上の数値を元にした（変えた値は docs/vehicles.md）） | pak256.LongScale チーム | | | CC BY-SA 4.0（`draw_trains.py` は MIT） |
| `objects/vehicle/rail/emu_trailer`（電車の付随車。絵は Blender で、`blender/` は MIT。値は pak128 の機能上の数値を元にした（変えた値は docs/vehicles.md）） | pak256.LongScale チーム | | | CC BY-SA 4.0（`draw_trains.py` は MIT） |
| `objects/vehicle/rail/emu_2`（電車 2 形（電動車）。絵は Blender で、`blender/` は MIT。値は pak128 の機能上の数値を元にした（変えた値は docs/vehicles.md）） | pak256.LongScale チーム | | | CC BY-SA 4.0（`draw_trains.py` は MIT） |
| `objects/vehicle/rail/emu_2005`（電車 3 形（電動車）。絵は Blender で、`blender/` は MIT。値は pak128 の機能上の数値を元にした（変えた値は docs/vehicles.md）） | pak256.LongScale チーム | | | CC BY-SA 4.0（`draw_trains.py` は MIT） |
| `objects/vehicle/rail/emu_trailer_2`（電車 2 形の付随車。絵は Blender で、`blender/` は MIT。値は pak128 の機能上の数値を元にした（変えた値は docs/vehicles.md）） | pak256.LongScale チーム | | | CC BY-SA 4.0（`draw_trains.py` は MIT） |
| `objects/vehicle/rail/emu_trailer_2005`（電車 3 形の付随車。絵は Blender で、`blender/` は MIT。値は pak128 の機能上の数値を元にした（変えた値は docs/vehicles.md）） | pak256.LongScale チーム | | | CC BY-SA 4.0（`draw_trains.py` は MIT） |
| `objects/vehicle/rail/express_emu_lead`（高速の電車の先頭車。絵は Blender で、`blender/` は MIT。値は pak128 の機能上の数値を元にした（変えた値は docs/vehicles.md）） | pak256.LongScale チーム | | | CC BY-SA 4.0（`draw_trains.py` は MIT） |
| `objects/vehicle/rail/express_emu_middle`（高速の電車の中間車。絵は Blender で、`blender/` は MIT。値は pak128 の機能上の数値を元にした（変えた値は docs/vehicles.md）） | pak256.LongScale チーム | | | CC BY-SA 4.0（`draw_trains.py` は MIT） |
| `objects/vehicle/rail/express_emu_tail`（高速の電車の後ろの先頭車。絵は Blender で、`blender/` は MIT。値は pak128 の機能上の数値を元にした（変えた値は docs/vehicles.md）） | pak256.LongScale チーム | | | CC BY-SA 4.0（`draw_trains.py` は MIT） |
| `objects/vehicle/rail/super_express_emu_lead`（超高速の電車の先頭車。絵は Blender で、`blender/` は MIT。値は pak128 の機能上の数値を元にした（変えた値は docs/vehicles.md）） | pak256.LongScale チーム | | | CC BY-SA 4.0（`draw_trains.py` は MIT） |
| `objects/vehicle/rail/super_express_emu_middle`（超高速の電車の中間車。絵は Blender で、`blender/` は MIT。値は pak128 の機能上の数値を元にした（変えた値は docs/vehicles.md）） | pak256.LongScale チーム | | | CC BY-SA 4.0（`draw_trains.py` は MIT） |
| `objects/vehicle/rail/super_express_emu_tail`（超高速の電車の後ろの先頭車。絵は Blender で、`blender/` は MIT。値は pak128 の機能上の数値を元にした（変えた値は docs/vehicles.md）） | pak256.LongScale チーム | | | CC BY-SA 4.0（`draw_trains.py` は MIT） |
| `objects/vehicle/road/bus`（バス。絵は Blender で、`blender/` は MIT。値は pak128 の機能上の数値を元にした（変えた値は docs/vehicles.md）） | pak256.LongScale チーム | | | CC BY-SA 4.0（`draw_vehicles.py` は MIT） |
| `objects/vehicle/road/bus_1930`（ボンネットバス。絵は Blender で、`blender/` は MIT。値は pak128 の機能上の数値を元にした（変えた値は docs/vehicles.md）） | pak256.LongScale チーム | | | CC BY-SA 4.0（`draw_vehicles.py` は MIT） |
| `objects/vehicle/road/city_bus`（路線バス。絵は Blender で、`blender/` は MIT。値は pak128 の機能上の数値を元にした（変えた値は docs/vehicles.md）） | pak256.LongScale チーム | | | CC BY-SA 4.0（`draw_vehicles.py` は MIT） |
| `objects/vehicle/road/lowfloor_bus`（低床バス。絵は Blender で、`blender/` は MIT。値は pak128 の機能上の数値を元にした（変えた値は docs/vehicles.md）） | pak256.LongScale チーム | | | CC BY-SA 4.0（`draw_vehicles.py` は MIT） |
| `objects/vehicle/road/electric_bus`（電気バス。絵は Blender で、`blender/` は MIT。値は pak128 の機能上の数値を元にした（変えた値は docs/vehicles.md）） | pak256.LongScale チーム | | | CC BY-SA 4.0（`draw_vehicles.py` は MIT） |
| `objects/vehicle/road/horse_omnibus`（乗合馬車。絵は Blender で、`blender/` は MIT。値の根拠は docs/vehicles.md の「馬車」） | pak256.LongScale チーム | | | CC BY-SA 4.0（`draw_vehicles.py` は MIT） |
| `objects/vehicle/road/horse_wagon`（荷馬車。絵は Blender で、`blender/` は MIT。値の根拠は docs/vehicles.md の「馬車」） | pak256.LongScale チーム | | | CC BY-SA 4.0（`draw_vehicles.py` は MIT） |
| `objects/vehicle/road/horse_log_wagon`・`horse_goods_wagon`・`horse_steel_wagon`・`horse_mail`（長物・雑貨・鋼材の荷馬車と郵便馬車。絵は Blender で、`blender/` は MIT。値の根拠は docs/vehicles.md） | pak256.LongScale チーム | | | CC BY-SA 4.0（`draw_vehicles.py` は MIT） |
| `objects/vehicle/road/mail_truck`（郵便のトラック。絵は Blender で、`blender/` は MIT。値は pak128 の機能上の数値を元にした（変えた値は docs/vehicles.md）） | pak256.LongScale チーム | | | CC BY-SA 4.0（`draw_vehicles.py` は MIT） |
| `objects/vehicle/road/mail_truck_1930`（ボンネット型の郵便のトラック。絵は Blender で、`blender/` は MIT。値の根拠は docs/vehicles.md） | pak256.LongScale チーム | | | CC BY-SA 4.0（`draw_vehicles.py` は MIT） |
| `objects/vehicle/road/post_truck`（郵便バン。絵は Blender で、`blender/` は MIT。値は pak128 の機能上の数値を元にした（変えた値は docs/vehicles.md）） | pak256.LongScale チーム | | | CC BY-SA 4.0（`draw_vehicles.py` は MIT） |
| `objects/vehicle/road/post_truck_2`（郵便バン 2 形。絵は Blender で、`blender/` は MIT。値は pak128 の機能上の数値を元にした（変えた値は docs/vehicles.md）） | pak256.LongScale チーム | | | CC BY-SA 4.0（`draw_vehicles.py` は MIT） |
| `objects/vehicle/road/coal_truck`（石炭トラック。絵は Blender で、`blender/` は MIT。値は pak128 の機能上の数値を元にした（変えた値は docs/vehicles.md）） | pak256.LongScale チーム | | | CC BY-SA 4.0（`draw_vehicles.py` は MIT） |
| `objects/vehicle/road/coal_truck_1930`（ボンネット型石炭トラック。絵は Blender で、`blender/` は MIT。値は pak128 の機能上の数値を元にした（変えた値は docs/vehicles.md）） | pak256.LongScale チーム | | | CC BY-SA 4.0（`draw_vehicles.py` は MIT） |
| `objects/vehicle/road/oil_truck`（タンクローリー。絵は Blender で、`blender/` は MIT。値は pak128 の機能上の数値を元にした（変えた値は docs/vehicles.md）） | pak256.LongScale チーム | | | CC BY-SA 4.0（`draw_vehicles.py` は MIT） |
| `objects/vehicle/road/log_truck`（長物用のトラック。絵は Blender で、`blender/` は MIT。値は pak128 の機能上の数値を元にした（変えた値は docs/vehicles.md）） | pak256.LongScale チーム | | | CC BY-SA 4.0（`draw_vehicles.py` は MIT） |
| `objects/vehicle/road/log_truck_1930`（ボンネット型長物用トラック。絵は Blender で、`blender/` は MIT。値は pak128 の機能上の数値を元にした（変えた値は docs/vehicles.md）） | pak256.LongScale チーム | | | CC BY-SA 4.0（`draw_vehicles.py` は MIT） |
| `objects/vehicle/road/steel_truck`（鋼材のトラック。絵は Blender で、`blender/` は MIT。値は pak128 の機能上の数値を元にした（変えた値は docs/vehicles.md）） | pak256.LongScale チーム | | | CC BY-SA 4.0（`draw_vehicles.py` は MIT） |
| `objects/vehicle/road/steel_truck_1930`（ボンネット型鋼材トラック。絵は Blender で、`blender/` は MIT。値は pak128 の機能上の数値を元にした（変えた値は docs/vehicles.md）） | pak256.LongScale チーム | | | CC BY-SA 4.0（`draw_vehicles.py` は MIT） |
| `objects/vehicle/road/furniture_truck`（混載用のトラック。絵は Blender で、`blender/` は MIT。値は pak128 の機能上の数値を元にした（変えた値は docs/vehicles.md）） | pak256.LongScale チーム | | | CC BY-SA 4.0（`draw_vehicles.py` は MIT） |
| `objects/vehicle/road/furniture_truck_1930`（ボンネット型混載用トラック。絵は Blender で、`blender/` は MIT。値は pak128 の機能上の数値を元にした（変えた値は docs/vehicles.md）） | pak256.LongScale チーム | | | CC BY-SA 4.0（`draw_vehicles.py` は MIT） |
| `objects/vehicle/road/coal_truck_2`（石炭トラック 2 形。絵は Blender で、`blender/` は MIT。値は pak128 の機能上の数値を元にした（変えた値は docs/vehicles.md）） | pak256.LongScale チーム | | | CC BY-SA 4.0（`draw_vehicles.py` は MIT） |
| `objects/vehicle/road/coal_truck_3`（石炭トラック 3 形。絵は Blender で、`blender/` は MIT。値は pak128 の機能上の数値を元にした（変えた値は docs/vehicles.md）） | pak256.LongScale チーム | | | CC BY-SA 4.0（`draw_vehicles.py` は MIT） |
| `objects/vehicle/road/log_truck_3`（長物用のトラック 3 形。絵は Blender で、`blender/` は MIT。値は pak128 の機能上の数値を元にした（変えた値は docs/vehicles.md）） | pak256.LongScale チーム | | | CC BY-SA 4.0（`draw_vehicles.py` は MIT） |
| `objects/vehicle/road/furniture_truck_3`（混載用のトラック 3 形。絵は Blender で、`blender/` は MIT。値は pak128 の機能上の数値を元にした（変えた値は docs/vehicles.md）） | pak256.LongScale チーム | | | CC BY-SA 4.0（`draw_vehicles.py` は MIT） |
| `objects/vehicle/road/road_steel_truck_1995`（鋼材トラック 2 形。絵は Blender で、`blender/` は MIT。値は pak128 の機能上の数値を元にした（変えた値は docs/vehicles.md）） | pak256.LongScale チーム | | | CC BY-SA 4.0（`draw_vehicles.py` は MIT） |
| `objects/vehicle/road/road_oil_truck_1995`（タンクローリー 2 形。絵は Blender で、`blender/` は MIT。値は pak128 の機能上の数値を元にした（変えた値は docs/vehicles.md）） | pak256.LongScale チーム | | | CC BY-SA 4.0（`draw_vehicles.py` は MIT） |
| `objects/vehicle/road/road_coal_truck_2040`（無人運転の石炭トラック。絵は Blender で、`blender/` は MIT。値は pak128 に手本が無く、電気バスと低床バスの割合から出した） | pak256.LongScale チーム | | | CC BY-SA 4.0（`draw_vehicles.py` は MIT） |
| `objects/vehicle/road/road_furniture_truck_2040`（無人運転の混載用トラック。絵は Blender で、`blender/` は MIT。値は pak128 に手本が無く、電気バスと低床バスの割合から出した） | pak256.LongScale チーム | | | CC BY-SA 4.0（`draw_vehicles.py` は MIT） |
| `objects/vehicle/road/log_truck_2`（長物用のトラック 2 形。絵は Blender で、`blender/` は MIT。値は pak128 の機能上の数値を元にした（変えた値は docs/vehicles.md）） | pak256.LongScale チーム | | | CC BY-SA 4.0（`draw_vehicles.py` は MIT） |
| `objects/vehicle/road/furniture_truck_2`（混載用のトラック 2 形。絵は Blender で、`blender/` は MIT。値は pak128 の機能上の数値を元にした（変えた値は docs/vehicles.md）） | pak256.LongScale チーム | | | CC BY-SA 4.0（`draw_vehicles.py` は MIT） |
| `objects/vehicle/tram/city_tram`（市電。絵は Blender で描いた（#764）。値は pak128 の機能上の数値を元にした（変えた値は docs/vehicles.md）） | pak256.LongScale チーム | | | CC BY-SA 4.0（`draw_tram.py` と `blender/` は MIT） |
| `objects/vehicle/tram/lowfloor_tram_front`（低床の路面電車（前の車体）。絵は Blender で描いた（#1089）。値は pak128 の機能上の数値を元にした（変えた値は docs/vehicles.md）） | pak256.LongScale チーム | | | CC BY-SA 4.0（`draw_tram.py` と `blender/` は MIT） |
| `objects/vehicle/tram/lowfloor_tram_middle`（低床の路面電車（中の車体）。絵は Blender で描いた（#1089）。値は pak128 の機能上の数値を元にした（変えた値は docs/vehicles.md）） | pak256.LongScale チーム | | | CC BY-SA 4.0（`draw_tram.py` と `blender/` は MIT） |
| `objects/vehicle/tram/lowfloor_tram_rear`（低床の路面電車（後ろの車体）。絵は Blender で描いた（#1089）。値は pak128 の機能上の数値を元にした（変えた値は docs/vehicles.md）） | pak256.LongScale チーム | | | CC BY-SA 4.0（`draw_tram.py` と `blender/` は MIT） |
| `objects/vehicle/tram/tram_car_1982_front`（高床の連結車（前の車体）。絵は Blender で描いた（#1807）。値は pak128 の機能上の数値を元にした（変えた値は docs/vehicles.md）） | pak256.LongScale チーム | | | CC BY-SA 4.0（`draw_tram.py`・`blender/`・`tools/blender/tram_gen4_parts.py` は MIT） |
| `objects/vehicle/tram/tram_car_1982_rear`（高床の連結車（後ろの車体）。絵は Blender で描いた（#1807）。値は pak128 の機能上の数値を元にした（変えた値は docs/vehicles.md）） | pak256.LongScale チーム | | | CC BY-SA 4.0（`draw_tram.py`・`blender/`・`tools/blender/tram_gen4_parts.py` は MIT） |
| `objects/vehicle/tram/tram_battery_front`（電池の路面電車（前の車体）。絵は Blender で描いた（#1807）。値は pak128 の機能上の数値を元にした（変えた値は docs/vehicles.md）） | pak256.LongScale チーム | | | CC BY-SA 4.0（`draw_tram.py`・`blender/`・`tools/blender/tram_gen4_parts.py` は MIT） |
| `objects/vehicle/tram/tram_battery_middle`（電池の路面電車（中の車体）。絵は Blender で描いた（#1807）。値は pak128 の機能上の数値を元にした（変えた値は docs/vehicles.md）） | pak256.LongScale チーム | | | CC BY-SA 4.0（`draw_tram.py`・`blender/`・`tools/blender/tram_gen4_parts.py` は MIT） |
| `objects/vehicle/tram/tram_battery_rear`（電池の路面電車（後ろの車体）。絵は Blender で描いた（#1807）。値は pak128 の機能上の数値を元にした（変えた値は docs/vehicles.md）） | pak256.LongScale チーム | | | CC BY-SA 4.0（`draw_tram.py`・`blender/`・`tools/blender/tram_gen4_parts.py` は MIT） |
| `objects/vehicle/tram/tramcar`（路面電車。絵は Blender で描いた（#764）。値は pak128 の機能上の数値を元にした（変えた値は docs/vehicles.md）） | pak256.LongScale チーム | | | CC BY-SA 4.0（`draw_tram.py` と `blender/` は MIT） |
| `objects/vehicle/tram/tramcar_1900`（初期の路面電車。絵は Blender で描いた（#1407）。値は pak128 の機能上の数値を元にした。変えた値は docs/vehicles.md） | pak256.LongScale チーム | | | CC BY-SA 4.0（`draw_tram.py` と `blender/` は MIT） |
| `objects/vehicle/water/ferry`（旅客船。絵は Blender で、`blender/` は MIT。値は pak128 の機能上の数値を元にした（変えた値は docs/vehicles.md）） | pak256.LongScale チーム | | | CC BY-SA 4.0（`draw_ships.py` と `blender/` は MIT） |
| `objects/vehicle/water/cargo_ship`（貨物船。絵は Blender で、`blender/` は MIT。値は pak128 の機能上の数値を元にした（変えた値は docs/vehicles.md）） | pak256.LongScale チーム | | | CC BY-SA 4.0（`draw_ships.py` と `blender/` は MIT） |
| `objects/vehicle/water/large_ferry`（大型フェリー。絵は Blender で、`blender/` は MIT。値は pak128 の機能上の数値を元にした（変えた値は docs/vehicles.md）） | pak256.LongScale チーム | | | CC BY-SA 4.0（`draw_ships.py` と `blender/` は MIT） |
| `objects/vehicle/water/liner`（大型客船。絵は Blender で、`blender/` は MIT。値は pak128 の機能上の数値を元にした（変えた値は docs/vehicles.md）） | pak256.LongScale チーム | | | CC BY-SA 4.0（`draw_ships.py` と `blender/` は MIT） |
| `objects/vehicle/water/container_ship`（コンテナ船。絵は Blender で、`blender/` は MIT。値は pak128 の機能上の数値を元にした（変えた値は docs/vehicles.md）） | pak256.LongScale チーム | | | CC BY-SA 4.0（`draw_ships.py` と `blender/` は MIT） |
| `objects/vehicle/water/catamaran`（高速双胴船。絵は Blender で、`blender/` は MIT。値は pak128 の機能上の数値を元にした（変えた値は docs/vehicles.md）） | pak256.LongScale チーム | | | CC BY-SA 4.0（`draw_ships.py` と `blender/` は MIT） |
| `objects/vehicle/wide/diesel_loco`（広軌のディーゼル機関車。絵は Blender で、`blender/` は MIT。値は pak256 の標準軌の自前の車両が元（docs/vehicles.md）。`draw_wide.py` は MIT） | pak256.LongScale チーム | | | CC BY-SA 4.0 |
| `objects/vehicle/wide/diesel_loco_2`（広軌のディーゼル機関車 2 形。絵は Blender で、`blender/` は MIT。値は pak256 の標準軌の自前の車両が元（docs/vehicles.md）。`draw_wide.py` は MIT） | pak256.LongScale チーム | | | CC BY-SA 4.0 |
| `objects/vehicle/wide/diesel_loco_1995`（広軌のディーゼル機関車 3 形。絵は Blender で、`blender/` は MIT。値は pak256 の広軌の前の世代との比と損益分岐の乗車率で決めた（docs/vehicles.md）。`draw_wide.py` は MIT） | pak256.LongScale チーム | | | CC BY-SA 4.0 |
| `objects/vehicle/wide/hydrogen_loco`（広軌の水素の機関車。絵は Blender で、`blender/` は MIT。値は pak256 の広軌の前の世代との比と損益分岐の乗車率で決めた（docs/vehicles.md）。`draw_wide.py` は MIT） | pak256.LongScale チーム | | | CC BY-SA 4.0 |
| `objects/vehicle/wide/double_deck_coach`（広軌の二階建て客車。絵は Blender で、`blender/` は MIT。値は pak256 の広軌の前の世代との比と損益分岐の乗車率で決めた（docs/vehicles.md）。`draw_wide.py` は MIT） | pak256.LongScale チーム | | | CC BY-SA 4.0 |
| `objects/vehicle/wide/double_stack_wagon`（広軌の二段積み貨車。絵は Blender で、`blender/` は MIT。値は pak256 の広軌の前の世代との比と損益分岐の乗車率で決めた（docs/vehicles.md）。`draw_wide.py` は MIT） | pak256.LongScale チーム | | | CC BY-SA 4.0 |
| `objects/vehicle/wide/hopper_wagon`（広軌の大型ホッパ貨車。絵は Blender で、`blender/` は MIT。値は pak256 の広軌の前の世代との比と損益分岐の乗車率で決めた（docs/vehicles.md）。`draw_wide.py` は MIT） | pak256.LongScale チーム | | | CC BY-SA 4.0 |
| `objects/vehicle/wide/mixed_wagon`（広軌の混載貨車。絵は Blender で、`blender/` は MIT。値は pak256 の標準軌の自前の車両が元（docs/vehicles.md）。`draw_wide.py` は MIT） | pak256.LongScale チーム | | | CC BY-SA 4.0 |
| `objects/vehicle/wide/coal_wagon`（広軌の石炭の貨車。絵は Blender で、`blender/` は MIT。値は pak256 の標準軌の自前の車両が元（docs/vehicles.md）。`draw_wide.py` は MIT） | pak256.LongScale チーム | | | CC BY-SA 4.0 |
| `objects/vehicle/wide/log_wagon`（広軌の長物用の貨車。絵は Blender で、`blender/` は MIT。値は pak256 の標準軌の自前の車両が元（docs/vehicles.md）。`draw_wide.py` は MIT） | pak256.LongScale チーム | | | CC BY-SA 4.0 |
| `objects/vehicle/wide/oil_wagon`（広軌の石油のタンク車。絵は Blender で、`blender/` は MIT。値は pak256 の標準軌の自前の車両が元（docs/vehicles.md）。`draw_wide.py` は MIT） | pak256.LongScale チーム | | | CC BY-SA 4.0 |
| `objects/vehicle/wide/steel_wagon`（広軌の鋼材の貨車。絵は Blender で、`blender/` は MIT。値は pak256 の標準軌の自前の車両が元（docs/vehicles.md）。`draw_wide.py` は MIT） | pak256.LongScale チーム | | | CC BY-SA 4.0 |
| `objects/vehicle/wide/passenger_coach`（広軌の客車。絵は Blender で、`blender/` は MIT。値は pak256 の標準軌の自前の車両が元（docs/vehicles.md）。`draw_wide.py` は MIT） | pak256.LongScale チーム | | | CC BY-SA 4.0 |
| `objects/vehicle/wide/railcar`（広軌の気動車。絵は Blender で、`blender/` は MIT。値は pak256 の標準軌の自前の車両が元（docs/vehicles.md）。`draw_wide.py` は MIT） | pak256.LongScale チーム | | | CC BY-SA 4.0 |
| `objects/vehicle/wide/railcar_2`（広軌の気動車 2 形。絵は Blender で、`blender/` は MIT。値は pak256 の標準軌の自前の車両が元（docs/vehicles.md）。`draw_wide.py` は MIT） | pak256.LongScale チーム | | | CC BY-SA 4.0 |
| `objects/vehicle/wide/steam_loco_1900`（広軌のタンク式蒸気機関車。絵は Blender で、`blender/` は MIT。値は pak256 の標準軌の自前の車両が元。`draw_wide.py` は MIT） | pak256.LongScale チーム | | | CC BY-SA 4.0 |
| `objects/vehicle/wide/wooden_coach`（広軌の木造の客車。絵は Blender で、`blender/` は MIT。値は pak256 の標準軌の自前の車両が元。`draw_wide.py` は MIT） | pak256.LongScale チーム | | | CC BY-SA 4.0 |
| `objects/goods`（貨物 13 個。穀物の分類のほかの名前と値は pak128 と同じ） | pak256.LongScale チーム | | | CC BY-SA 4.0 |
| `infra`（道路・線路・路面軌道・運河・モノレール・狭軌・広軌の way、標準軌のレールだけの重ねる道、高架、橋、トンネル、車庫、架線、踏切。絵は AMI の Blender の描く道具で描き、路面・線路・高架・橋・坑口・踏切・架線などは pak256 の部品や材質に差し替えた（`tools/ami_way*.py`。車庫の絵は AMI の道具でなく pak256 が描いた。下の行）。dat は `tools/ami_way.py` が書き出す。建設費と維持費は、手本のある物は pak128 の機能上の数値と同じ） | 128na（AMI） | `128na/simutrans-addon-dev` | pak256.LongScale チーム（AMI の絵と寸法をもとに 256 の規格で描き直した） | CC BY-SA 4.0（元の AMI は CC BY 4.0） |
| `infra/*/pak256_*_depot*/` の PNG（車庫 9 種の絵。Blender で描いた物。`objects/station/depots/blender/` は MIT） | pak256.LongScale チーム | | | CC BY-SA 4.0 |
| `infra/rail/pak256_rail_bridge_trestle/`・`infra/narrow/pak256_narrow_rail_bridge_trestle/`（谷を渡る鉄橋の PNG と dat。今の橋のシートに Blender で描いた桁と脚を重ねた物。`objects/bridge/trestle/blender/` は MIT） | 128na（AMI） | `128na/simutrans-addon-dev`（床） | pak256.LongScale チーム | CC BY-SA 4.0（元の AMI は CC BY 4.0） |
| `infra/road/pak256_road_bridge_stone/`（石のアーチの道路橋の PNG と dat。Blender で描いた物。床の石畳は石畳の道の絵（AMI 由来）を使う。`objects/bridge/stone_arch/blender/` は MIT） | 128na（AMI） | `128na/simutrans-addon-dev`（床） | pak256.LongScale チーム | CC BY-SA 4.0（元の AMI は CC BY 4.0） |
| `infra/road/pak256_road_bridge_concrete_girder/`・`infra/road/pak256_road_bridge_timber/`・`infra/road/pak256_road_bridge_concrete_open_arch/`・`infra/road/pak256_road_bridge_rubble/`（コンクリートと木の桁、コンクリートと野石のアーチの道路橋の PNG と dat。Blender で描いた物。床はコンクリートの道・土の道の絵（AMI 由来）を使う。`objects/bridge/road_deck/blender/` は MIT） | 128na（AMI） | `128na/simutrans-addon-dev`（床） | pak256.LongScale チーム | CC BY-SA 4.0（元の AMI は CC BY 4.0） |
| `text`（物の名前の訳・街の名前。日本語・英語） | pak256.LongScale チーム | | | CC BY-SA 4.0 |
| `sound`（車両と産業の効果音と `sound.tab`。`tools/make_sounds.py` で合成した自作の物。録音や他人の素材は使っていない） | pak256.LongScale チーム | | | CC BY-SA 4.0（`tools/make_sounds.py` は MIT） |
| `tool/large_shoulder`（大型の路肩をまとめて敷くスクリプトの道具。考え方と座標の回し方は AMI の `script_tools/shoulder.nut`（128na/simutrans-addon-dev、MIT）を元にした） | pak256.LongScale チーム | | | MIT |
| `demo`（初期マップ `demo.sve`） | 128na | `128na` | | CC BY-SA 4.0 |
