# 広軌 段 3: 車庫・信号・駅（2026-12-18）

[#656](https://github.com/128-bit-net/pak256/issues/656)（親 [#366](https://github.com/128-bit-net/pak256/issues/366)）。段取りは [2026-12-18_widegauge-plan.md](2026-12-18_widegauge-plan.md)、段 1・2 は [stage1](2026-12-18_widegauge-stage1.md)・[stage2](2026-12-18_widegauge-stage2.md)、手本は狭軌の [stage3](2026-12-18_narrowgauge-stage3.md)。軌間は段 1 で決めた 2.40m（段取りの 2.12m は読み替え）。`maglev` は本体の waytype 名で、アドオンの物の名前ではない。

## 作った物

| 物 | 置き場 | 標準軌との違い |
|---|---|---|
| 車庫 `pak256_wide_rail_depot` | `infra/wide/pak256_wide_rail_depot`（`kind: depot`、`base: ami_rail_depot`、`dims` は段 1 の物） | `dat.waytype=maglev_track`。費用 850000・維持費 1800 は標準軌と同じ（広軌の地上の道が標準軌と同じ 24000・480 なので、橋・高架・トンネルと同じく揃えた）。絵は標準軌と同じ（入口の幅も同じ。`depot.rail.door_w` 8.0・`door_h` 7.6）。道具の絵のセルだけ地の色が違う |
| 信号 `pak256_wide_signal`（色灯式の閉塞のみ） | `objects/signal/wide_signal/`（`rail_signal/draw_signal.py` の `SIGNALS` に 1 組足した） | `waytype=maglev_track`、道具の絵の地の色（赤茶）だけ。位置・形・offset_left・登場年 1900 は線路・モノレール・狭軌の閉塞信号と同じ |
| 駅 `pak256_wide_train_station`・`pak256_wide_freight_station`（地上だけ） | `objects/station/wide_stops/draw_stops.py`（線路の駅の道具を読んで使う。狭軌の駅と同じ形） | `waytype=maglev_track`、名前、道具の絵の地の色（赤茶）だけ。ホームは標準軌と同じ位置（中心から 2.1m）、向き 16 通り、`level` 2 |

訳（`text/ja.tab`・`text/en.tab`。広軌の車庫・信号・駅・貨物の駅。英語は #367 に合わせ Broad Gauge）・CREDITS・`docs/stations.md`・`docs/signals.md`・`docs/layout.md`・`docs/standards.md`・`docs/roadmap.md`・`docs/unimplemented-parts.md`・`site/spec/rail.md` を足した。道具は `tools/redraw_check.py` の `SCRIPTS`（駅）、`tools/test_signals.py`・`tools/test_stations.py`・`tools/test_special_colors.py`（車庫の特別な色）に足した。`tools/test_depot_dims.py` は車庫の `way.json` を拾うので、そのまま広軌の車庫も照らす。ツールバー（`config/menuconf.tab`）は段 1 で `signs(6)`・`buildings(33〜35,6)` を足してあり、物が入ると並ぶ。

絵の同一の確かめ（Pillow、`tobytes()` の一致。256px の行ごと）: 駅は 0 行（後ろ）・1 行（前）が標準軌の `train_station.png`・`freight_station.png` とバイトで同じで、2 行目（道具の絵）だけ地の色が違う。信号は 0 行（直線）・2〜3 行（斜め）が標準軌の `rail_signal.png`・狭軌の `narrow_signal.png` と同じで、1 行（道具の絵・カーソル）だけ違う。車庫は 2560×2048 の全体の差が道具の絵のセル（x 2048〜2320、y 0〜696）だけ。

## ホームと広軌の車体の間

- 広軌の外側のレールの外の端は中心から 1.25m、ホームの端は 2.1m。間は 0.85m（標準軌はレールの外の端が 0.80m で、ホームとの間は 1.30m。issue の本文の 1.0m は軌間 2.12m のときの値で、2.40m に決めたので読み替える）。
- ホームの位置は標準軌と同じ（`rail_stops/draw_stops.py` の「線路はタイルの中央を通ると見て」の注: 線路側の端がタイル内の座標 0.58（中心の 0.5 から 0.08 タイル）= 中心から 2.1m。標準軌の車体の半幅 1.95m との間は約 0.15m）。**広軌の車両の半幅が 1.95m を超えるとホームに触れる**。広軌の車両は段 5 で描くので、車体の幅はこの上限の中で決める（issue の「標準軌より大きい」は、長さ・高さで大きくする）。
- 広軌の車両はまだ無いので、ホームと車体の重なりは画面では確かめていない（下の「確かめていないこと」）。上の見本は、広軌のレールとホームの間の見え方（ホームの端はレールの外側のまくらぎの上を覆わない）。

## ゲームでの確かめ

OTRP v64（`sim-WinGDI64-OTRPv64.exe`）、`flat_1024_left_3`、右側通行（`drive="right"`）、名札なし（`show_names = 0`）。温帯 (100, 100)、雪の台地 (612, 100)・高さ 8。場面: [wide_stage3_scene.nut](2026-12-18_widegauge-stage3-screens/wide_stage3_scene.nut)（標準軌と広軌を同じ並びで置く）、撮影: [shoot.py](2026-12-18_widegauge-stage3-screens/shoot.py)。標準軌は (OX, OY)、広軌は (OX, OY+36)。

- 車庫: 東・西・南・北に道が続く 4 通りを、標準軌・広軌とも置けた（`build_depot` の戻りは `null`）。
- 信号: 広軌の道に置けた（`sign_desc_x.get_available_signs(wt_maglev)` に `pak256_wide_signal`）。2 回で西・南向き、3 回で東・北向きにして 4 方向を置いた。柱は進む向きの右、灯りの面は西・北へ進む向きだけ見える（標準軌と同じ）。
- 駅: 旅客・貨物を、東西と南北の 3 升ずつ置けた（`tool_build_station` の戻りは `null`）。向きは道の並びから決まり、標準軌と同じ絵。

各画像の上が標準軌、下が広軌。`shoot.py` は標準軌と広軌を別々の画像（`<plain|snow>_<名前>_<std|wide>_z<拡大>.png`）に撮る。載せた画像は、その 2 枚から上のツールバーを除いて切り抜き、縦に並べて名前を焼き込んだ物（合成の手順はコミットしていない）。

| | 温帯 | 雪 |
|---|---|---|
| 車庫・4 方向（等倍） | [plain_depot](2026-12-18_widegauge-stage3-screens/plain_depot.png) | [snow_depot](2026-12-18_widegauge-stage3-screens/snow_depot.png) |
| 信号・東西の線路（2 倍） | [plain_signal_ew](2026-12-18_widegauge-stage3-screens/plain_signal_ew.png) | [snow_signal_ew](2026-12-18_widegauge-stage3-screens/snow_signal_ew.png) |
| 信号・南北の線路（2 倍） | [plain_signal_ns](2026-12-18_widegauge-stage3-screens/plain_signal_ns.png) | [snow_signal_ns](2026-12-18_widegauge-stage3-screens/snow_signal_ns.png) |
| 駅・旅客 3 升・東西（等倍） | [plain_station_ew](2026-12-18_widegauge-stage3-screens/plain_station_ew.png) | [snow_station_ew](2026-12-18_widegauge-stage3-screens/snow_station_ew.png) |
| 駅・ホームとレールの寄り（2 倍） | [plain_station_close](2026-12-18_widegauge-stage3-screens/plain_station_close.png) | [snow_station_close](2026-12-18_widegauge-stage3-screens/snow_station_close.png) |
| 駅・南北（旅客・貨物。等倍） | [plain_station_ns](2026-12-18_widegauge-stage3-screens/plain_station_ns.png) | [snow_station_ns](2026-12-18_widegauge-stage3-screens/snow_station_ns.png) |

## 確かめていないこと

- 信号の赤青の動き・駅の積み降ろし・車庫から出ること・ホームと広軌の車両の重なり（車両のある段 5）。
- 斜めの線路の信号を置いた画面（絵は標準軌とバイトで同じ）。
- 駅の向き 16 通りのうち、置いて見たのは 3 升の連なりの中と端（0〜5）。1 升だけの駅（6・7）と奥のホーム（8〜15）は、絵が標準軌とバイトで同じなので省いた。
- 重ねた道（標準軌のレールだけの道）の上の車庫・信号・駅（段取りの記録のとおり、重ねたタイルに車庫は置けない）。
- 信号の左に立てる設定の地図。
