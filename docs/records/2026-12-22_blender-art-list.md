# Blender で描いた物の一覧（2026-12-22 時点）

`docs/blender-art.md` の頭にあった一覧を移した（#899）。今の一覧は、`blender/` のあるフォルダで見る。

今 Blender で描いている物は次のとおり（1 物か 1 種類につき 1 行。足すときは、同じ種類の物の行の次に 1 行足す。最後の行に足すと、同時に進む PR とぶつかる）。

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
- 道路の路線バス・郵便・トラックの 6 台（[下](../blender-art.md#車両郵便トラック路線バス)。#763）。バス 2 形は窓の下、貨物のトラック 3 形は運転台、郵便のトラック 2 形は箱の車体が色2・運転台と帯が色1の会社の色の面がある（#821）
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
- 製材所（`pak256_sawmill`。2x2 タイルを 1 枚に描き、`cells.py` でセルに切る。[#832](https://github.com/128-bit-net/pak256/issues/832)。夏と雪の 2 季節。経緯は [記録](2026-12-21_sawmill-astra-b.md)）
- 家具工場・家具店（`pak256_furniture_factory`・`pak256_furniture_store`。2x2 タイルを 1 枚に描き、`cells.py` でセルに切る。[#887](https://github.com/128-bit-net/pak256/issues/887)。夏と雪の 2 季節。経緯は [記録](2026-12-22_furniture-redraw.md)）
- 石炭火力発電所（`pak256_coal_kraftwerk`。3x3 タイルを 1 枚に描き、`tools/blender/cells.py` でタイルごとのセルに切る。[#831](https://github.com/128-bit-net/pak256/issues/831)。夏と雪の 2 季節）
- 信号と標識 15 種（`objects/signal/`。[#856](https://github.com/128-bit-net/pak256/issues/856)）。部品は `objects/signal/blender/parts_signal.py`、位置と並びは `objects/signal/signal_layout.py`。点いている灯りは、光と影に左右されない発光の面（普通の色）。灯りのひさしは 0.2m まで（長いと灯りが欠けて読めない）。
- 炭鉱（`pak256_coal_mine`。2x2 タイルを 1 枚に描き、`cells.py` でセルに切る。[#866](https://github.com/128-bit-net/pak256/issues/866)。夏と雪の 2 季節。経緯は [記録](2026-12-22_coal-mine-redraw.md)）
- 植林地（`pak256_forest_plantation`。3x3 タイルを 1 枚に描き、`cells.py` でセルに切る。[#883](https://github.com/128-bit-net/pak256/issues/883)。夏と雪の 2 季節。経緯は [記録](2026-12-22_forest-plantation-redraw.md)）
