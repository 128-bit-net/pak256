# モノレール・狭軌・広軌の駅 6 種を Blender で描き直す（2026-12-22、#848）

モノレール（地上・高架）、狭軌・広軌（旅客・貨物）の駅を Blender の絵にし、屋根の縁の帯に会社の色1、駅名の板に色2 を入れた（案 B。ユーザーの決定、2026-12-22）。作りは [blender-art.md](../blender-art.md) の「線路の駅」。

## 作り

- 狭軌・広軌は、今の形が標準軌の駅と同じ（違うのは道具の絵の地の色だけ）なので、標準軌の駅のモデルで描いた。
- モノレールは、今のホームの高さ 2.4m・幅・柱の位置・高架の脚の位置を保ち、屋根から上を標準軌の駅の部品でそろえた。ホームは手前の向きでも前の絵に入る（今の分け方のまま）。
- モノレールの街灯は、屋根の角に接して灯りだけが浮いて見える位置と、隣のマスの板の後ろになる位置を避け、線路の側の中ほどに立てた。
- 使わなくなった、箱を数式で描く関数は消した。`draw_stops.py` は表だけを書く。

## 確かめ

- ゲーム（OTRP v64、右側通行、`flat_1024_left_3` の写し、addon_check の写し）で、6 種を置き、旅客・貨物の列車を停めて、直す前の pak と同じ並びで撮った。隣のマスと並べた所（旅客と貨物を隣り合わせ）、建てる順を逆にした並び、南北の 1 線・2 線も撮った。
- 会社の色は、ゲームの中で 3 組（青と黄、赤と橙、緑と灰）に替えて撮った。16 の向きはシートから組んだ。
- 駅には冬の絵が無いので、雪は撮っていない。

## 直さなかった所

- 高架のモノレールの駅で線路が手前の向きのとき、脚がホームより手前の桁の上に描かれる。直す前の絵も同じ位置で同じ。脚は全部手前の層に置く作り（引いた: docs/records/2026-12-09_gate-station.md:39-40）で、前後の分け方は変えない決まりなので直していない。分け方を変えて直るかは試していない。

## 画面

| 画面 | |
|---|---|
| 狭軌の旅客の停車（前と後） | ![狭軌の旅客](2026-12-22_other-gauge-stations-redraw-screens/zoom_narrow_stop_pax.jpg) |
| 狭軌の貨物の停車 | ![狭軌の貨物](2026-12-22_other-gauge-stations-redraw-screens/zoom_narrow_stop_freight.jpg) |
| 狭軌の島式（旅客と貨物が隣） | ![狭軌の島式](2026-12-22_other-gauge-stations-redraw-screens/zoom_narrow_island.jpg) |
| 広軌の旅客の停車 | ![広軌の旅客](2026-12-22_other-gauge-stations-redraw-screens/zoom_wide_stop_pax.jpg) |
| 広軌の貨物の停車 | ![広軌の貨物](2026-12-22_other-gauge-stations-redraw-screens/zoom_wide_stop_freight.jpg) |
| モノレールの停車 | ![モノレール](2026-12-22_other-gauge-stations-redraw-screens/zoom_mono_stop_pax.jpg) |
| モノレールの島式 | ![モノレールの島式](2026-12-22_other-gauge-stations-redraw-screens/zoom_mono_island.jpg) |
| 高架のモノレールの停車 | ![高架のモノレール](2026-12-22_other-gauge-stations-redraw-screens/zoom_elev_stop_pax.jpg) |
| 建てる順を逆にした並び、南北の 1 線・2 線（後） | ![向きと並び](2026-12-22_other-gauge-stations-redraw-screens/directions.jpg) |
| ゲームの中の会社の色 3 組（狭軌） | ![色（狭軌）](2026-12-22_other-gauge-stations-redraw-screens/gamecolor_narrow.jpg) |
| 同（広軌） | ![色（広軌）](2026-12-22_other-gauge-stations-redraw-screens/gamecolor_wide.jpg) |
| 同（モノレール） | ![色（モノレール）](2026-12-22_other-gauge-stations-redraw-screens/gamecolor_mono.jpg) |
| 同（高架のモノレール） | ![色（高架）](2026-12-22_other-gauge-stations-redraw-screens/gamecolor_elev.jpg) |
| 16 の向きと色 3 組（狭軌の旅客） | ![向き 狭軌旅客](2026-12-22_other-gauge-stations-redraw-screens/colors_1_narrow_train_station.jpg) |
| 同（狭軌の貨物） | ![向き 狭軌貨物](2026-12-22_other-gauge-stations-redraw-screens/colors_2_narrow_freight_station.jpg) |
| 同（広軌の旅客） | ![向き 広軌旅客](2026-12-22_other-gauge-stations-redraw-screens/colors_3_wide_train_station.jpg) |
| 同（広軌の貨物） | ![向き 広軌貨物](2026-12-22_other-gauge-stations-redraw-screens/colors_4_wide_freight_station.jpg) |
| 同（モノレール） | ![向き モノレール](2026-12-22_other-gauge-stations-redraw-screens/colors_5_monorail_station.jpg) |
| 同（高架のモノレール） | ![向き 高架](2026-12-22_other-gauge-stations-redraw-screens/colors_6_monorail_station_elev.jpg) |
