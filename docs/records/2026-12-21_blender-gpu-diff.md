# #794: Blender の絵を GPU で描いた差の実測（2026-12-21）

Blender で描く 55 本（65 枚の PNG）を GPU（RTX 4070 Ti・OptiX・ノイズ除去も GPU）で 1 本ずつ描き、コミット済みの絵（CPU）と比べた。コミット済みの絵は描き直していない。幅の決め方は [blender-art.md](../blender-art.md) の「検査の許す幅」。#799（面の重なりを直す）の材料。

- 例外: 面の重なる 8 枚（`redraw_check.py` の `NEAR_EXCEPTIONS`）。既定の幅には収まらず、その物だけの幅で通す。#799 で直して表から消す。
- 列: **違う画素** = 見える画素に対する、1 でも違う画素の割合。**最大の差** = R・G・B の差の最大。**8 超** = 差が 8 を超える画素の割合。**平均** = 見える画素の差の平均。**区画の大差** = 16 四方の区画に入る、差が 32 を超える画素の最大の数。**入れ替わり** = 透明と不透明が入れ替わった画素の数（括弧は 16 四方の区画の最大）。
- 44 本・54 枚は 2026-12-21 の午前、#762 の 6 両（貨車・郵便車）と #761 の 5 両（旅客車・railcar 系）は、それぞれ main の取り込みのあとに描いた。#761 の 5 両は、すべて既定の幅に収まった。
- 見た目は、差の大きい物の 6 倍の拡大図で確かめた（Opus と作業者）。等倍で見える差は無い。拡大すると、面が重なる縁に 1 画素の線が出る・消える（石炭トラックは後輪の上に黒い線が出る、ディーゼル機関車 2 形は運転室の屋根の下の暗い線が消える、narrow の mixed_wagon は縁の暗い線が消える）。これはモデルの面の重なりが原因と見ていて（推測）、#799 で直す。
- GPU 同士の再現: 石炭トラック・ディーゼル機関車 2 形（rail）・電気機関車 2 形を 2 回描くと、最大の差は 2 以下で再現した。以前の測定で電気機関車 2 形が 48 と 129 になったことがあるが、今回は再現しなかった。

| PNG | 例外 | 違う画素 | 最大の差 | 8 超 | 平均 | 区画の大差 | 入れ替わり |
|---|---|---|---|---|---|---|---|
| city/town_buildings/apartment.png |  | 28.7% | 2 | 0.00% | 0.29 | 0 | 0（区画 0） |
| city/town_buildings/factory.png |  | 21.3% | 30 | 0.05% | 0.22 | 0 | 0（区画 0） |
| city/town_buildings/house_small.png |  | 29.1% | 48 | 0.09% | 0.33 | 1 | 0（区画 0） |
| city/town_buildings/house_wide.png |  | 27.4% | 35 | 0.05% | 0.30 | 1 | 0（区画 0） |
| city/town_buildings/office.png |  | 18.7% | 2 | 0.00% | 0.19 | 0 | 0（区画 0） |
| city/town_buildings/row_house.png |  | 27.6% | 34 | 0.05% | 0.29 | 1 | 0（区画 0） |
| city/town_buildings/shop.png |  | 25.3% | 2 | 0.00% | 0.25 | 0 | 0（区画 0） |
| city/town_buildings/store.png |  | 20.6% | 2 | 0.00% | 0.21 | 0 | 0（区画 0） |
| city/town_buildings/townhall.png |  | 24.8% | 21 | 0.01% | 0.25 | 0 | 0（区画 0） |
| city/town_buildings/warehouse.png |  | 23.7% | 20 | 0.01% | 0.24 | 0 | 0（区画 0） |
| city/town_buildings/workshop.png |  | 23.6% | 23 | 0.06% | 0.25 | 0 | 0（区画 0） |
| vehicle/air/airliner/airliner.png |  | 28.9% | 2 | 0.00% | 0.29 | 0 | 0（区画 0） |
| vehicle/air/airliner_727/airliner_727.png |  | 28.7% | 2 | 0.00% | 0.29 | 0 | 0（区画 0） |
| vehicle/air/airliner_a300/airliner_a300.png |  | 27.4% | 2 | 0.00% | 0.28 | 0 | 1（区画 1） |
| vehicle/air/airliner_a350/airliner_a350.png |  | 27.4% | 3 | 0.00% | 0.28 | 0 | 0（区画 0） |
| vehicle/air/airliner_comet/airliner_comet.png |  | 29.2% | 2 | 0.00% | 0.30 | 0 | 0（区画 0） |
| vehicle/air/airliner_constellation/airliner_constellation.png |  | 28.9% | 2 | 0.00% | 0.29 | 0 | 0（区画 0） |
| vehicle/air/airliner_dc10/airliner_dc10.png |  | 27.1% | 4 | 0.00% | 0.27 | 0 | 0（区画 0） |
| vehicle/air/airliner_dc3/airliner_dc3.png |  | 29.2% | 2 | 0.00% | 0.30 | 0 | 0（区画 0） |
| vehicle/air/airliner_jet/airliner_jet.png |  | 28.6% | 2 | 0.00% | 0.29 | 0 | 0（区画 0） |
| vehicle/air/airliner_large/airliner_large.png |  | 28.1% | 2 | 0.00% | 0.28 | 0 | 0（区画 0） |
| vehicle/air/airliner_md90/airliner_md90.png |  | 28.6% | 2 | 0.00% | 0.29 | 0 | 0（区画 0） |
| vehicle/air/airliner_prop/airliner_prop.png |  | 28.8% | 2 | 0.00% | 0.29 | 0 | 0（区画 0） |
| vehicle/monorail/monorail/monorail.png |  | 25.3% | 9 | 0.01% | 0.27 | 0 | 0（区画 0） |
| vehicle/narrow/diesel_loco/diesel_loco.png |  | 17.3% | 2 | 0.00% | 0.18 | 0 | 0（区画 0） |
| vehicle/narrow/mixed_wagon/mixed_wagon.png | **例外** | 47.5% | 89 | 10.03% | 2.77 | 15 | 0（区画 0） |
| vehicle/narrow/railcar/railcar.png |  | 21.6% | 29 | 0.10% | 0.24 | 0 | 0（区画 0） |
| vehicle/rail/coal_wagon/coal_wagon.png | **例外** | 25.5% | 85 | 2.00% | 0.84 | 13 | 0（区画 0） |
| vehicle/rail/diesel_loco/diesel_loco.png |  | 18.2% | 27 | 0.07% | 0.20 | 0 | 0（区画 0） |
| vehicle/rail/diesel_loco_2/diesel_loco_2.png | **例外** | 25.3% | 88 | 0.98% | 0.57 | 24 | 0（区画 0） |
| vehicle/rail/electric_loco/electric_loco.png |  | 17.1% | 34 | 0.22% | 0.22 | 1 | 0（区画 0） |
| vehicle/rail/electric_loco_2/electric_loco_2.png |  | 19.6% | 48 | 0.21% | 0.25 | 3 | 2（区画 1） |
| vehicle/rail/emu/emu.png |  | 19.9% | 35 | 0.06% | 0.22 | 1 | 0（区画 0） |
| vehicle/rail/emu_2/emu_2.png |  | 18.7% | 32 | 0.06% | 0.20 | 0 | 0（区画 0） |
| vehicle/rail/emu_trailer/emu_trailer.png |  | 18.5% | 2 | 0.00% | 0.19 | 0 | 0（区画 0） |
| vehicle/rail/emu_trailer_2/emu_trailer_2.png |  | 18.2% | 2 | 0.00% | 0.18 | 0 | 0（区画 0） |
| vehicle/rail/log_wagon/log_wagon.png | **例外** | 42.7% | 82 | 4.63% | 1.61 | 8 | 2（区画 1） |
| vehicle/rail/mail_van/mail_van.png |  | 22.7% | 56 | 0.90% | 0.44 | 4 | 0（区画 0） |
| vehicle/rail/mixed_wagon/mixed_wagon.png | **例外** | 42.3% | 87 | 6.08% | 1.96 | 8 | 0（区画 0） |
| vehicle/rail/passenger_coach/passenger_coach.png |  | 18.5% | 18 | 0.03% | 0.19 | 0 | 1（区画 1） |
| vehicle/rail/passenger_coach_2/passenger_coach_2.png |  | 19.2% | 29 | 0.07% | 0.21 | 0 | 0（区画 0） |
| vehicle/rail/railcar/railcar.png |  | 20.0% | 23 | 0.03% | 0.21 | 0 | 1（区画 1） |
| vehicle/rail/railcar_2/railcar_2.png |  | 22.3% | 2 | 0.00% | 0.23 | 0 | 1（区画 1） |
| vehicle/rail/railcar_trailer/railcar_trailer.png |  | 20.5% | 18 | 0.02% | 0.21 | 0 | 1（区画 1） |
| vehicle/rail/railcar_trailer_2/railcar_trailer_2.png |  | 22.2% | 2 | 0.00% | 0.23 | 0 | 1（区画 1） |
| vehicle/rail/steam_loco/steam_loco.png |  | 13.1% | 11 | 0.02% | 0.14 | 0 | 0（区画 0） |
| vehicle/road/bus/bus.png |  | 21.6% | 2 | 0.00% | 0.22 | 0 | 0（区画 0） |
| vehicle/road/city_bus/city_bus.png |  | 22.2% | 2 | 0.00% | 0.22 | 0 | 0（区画 0） |
| vehicle/road/coal_truck/coal_truck.png | **例外** | 24.4% | 126 | 2.56% | 0.94 | 28 | 0（区画 0） |
| vehicle/road/furniture_truck/furniture_truck.png |  | 22.9% | 28 | 0.23% | 0.34 | 0 | 0（区画 0） |
| vehicle/road/log_truck/log_truck.png |  | 24.4% | 26 | 0.17% | 0.33 | 0 | 0（区画 0） |
| vehicle/road/mail_truck/mail_truck.png |  | 22.1% | 67 | 0.45% | 0.34 | 3 | 0（区画 0） |
| vehicle/road/post_truck/post_truck.png |  | 21.7% | 2 | 0.00% | 0.22 | 0 | 0（区画 0） |
| vehicle/tram/city_tram/city_tram.png |  | 19.9% | 3 | 0.00% | 0.20 | 0 | 0（区画 0） |
| vehicle/tram/tramcar/tramcar.png |  | 23.8% | 4 | 0.00% | 0.25 | 0 | 0（区画 0） |
| vehicle/water/cargo_ship/cargo_ship.png |  | 13.1% | 2 | 0.00% | 0.13 | 0 | 0（区画 0） |
| vehicle/water/ferry/ferry.png |  | 22.5% | 2 | 0.00% | 0.23 | 0 | 0（区画 0） |
| vehicle/water/large_ferry/large_ferry.png |  | 22.9% | 3 | 0.00% | 0.23 | 0 | 0（区画 0） |
| vehicle/water/liner/liner.png |  | 18.9% | 2 | 0.00% | 0.19 | 0 | 0（区画 0） |
| vehicle/wide/diesel_loco/diesel_loco.png |  | 16.0% | 35 | 0.12% | 0.18 | 1 | 0（区画 0） |
| vehicle/wide/diesel_loco_2/diesel_loco_2.png | **例外** | 25.1% | 89 | 1.07% | 0.57 | 24 | 0（区画 0） |
| vehicle/wide/mixed_wagon/mixed_wagon.png | **例外** | 36.4% | 70 | 4.77% | 1.36 | 7 | 0（区画 0） |
| vehicle/wide/passenger_coach/passenger_coach.png |  | 18.1% | 36 | 0.05% | 0.19 | 1 | 0（区画 0） |
| vehicle/wide/railcar/railcar.png |  | 22.4% | 46 | 0.10% | 0.26 | 3 | 1（区画 1） |
| vehicle/wide/railcar_2/railcar_2.png |  | 22.6% | 2 | 0.00% | 0.23 | 0 | 0（区画 0） |
