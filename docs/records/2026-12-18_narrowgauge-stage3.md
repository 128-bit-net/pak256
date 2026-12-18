# 狭軌 段 3: 車庫・信号・駅（2026-12-18）

[#635](https://github.com/128-bit-net/pak256/issues/635)（親 [#365](https://github.com/128-bit-net/pak256/issues/365)）。段取りは [2026-12-17_narrowgauge-plan.md](2026-12-17_narrowgauge-plan.md)、段 1・2 は [stage1](2026-12-18_narrowgauge-stage1.md)・[stage2](2026-12-18_narrowgauge-stage2.md)。軌間は 0.60m（判断 470。issue 本文の 0.88m は読み替え）。

## 作った物

| 物 | 置き場 | 標準軌との違い |
|---|---|---|
| 車庫 `pak256_narrow_rail_depot` | `infra/narrow/pak256_narrow_rail_depot`（`kind: depot`、`base: ami_rail_depot`、`dims` は段 1 の物） | `dat.waytype=narrowgauge_track`、費用 567000・維持費 1200（標準軌の 850000・1800 に、狭軌の道と標準軌の道の比 16000÷24000 を当てた案。段 1・2 と同じ決め方）。絵は標準軌と同じ（入口の幅も同じ。`dims` の `depot.rail.door_w` 8.0・`door_h` 7.6） |
| 信号 `pak256_narrow_signal`（色灯式の閉塞のみ） | `objects/signal/narrow_signal/`（`rail_signal/draw_signal.py` の `SIGNALS` に 1 組足した） | `waytype=narrowgauge_track`、道具の絵の地の色（緑）だけ。位置・形・offset_left・登場年 1900 は線路・モノレールの閉塞信号と同じ |
| 駅 `pak256_narrow_train_station`・`pak256_narrow_freight_station`（地上だけ） | `objects/station/narrow_stops/draw_stops.py`（線路の駅の道具を読んで使う。モノレールの駅と同じ形） | `waytype=narrowgauge_track`、名前、道具の絵の地の色（緑）だけ。ホームは標準軌と同じ位置（中心から 2.1m）、向き 16 通り、`level` 2 |

訳（`text/ja.tab`・`text/en.tab`）・CREDITS・`docs/stations.md`・`docs/signals.md`・`docs/layout.md`・`site/spec/rail.md` を足した。道具は `tools/redraw_check.py` の `SCRIPTS`（駅）、`tools/test_signals.py`・`tools/test_stations.py`・`tools/test_special_colors.py`（車庫の特別な色）に足した。`tools/test_depot_dims.py` は車庫の `way.json` を拾うので、そのまま狭軌の車庫も照らす。ツールバー（`config/menuconf.tab`）は段 1 で `signs(8)`・`buildings(33〜35,8)` を足してあり、物が入ると並ぶ。

駅の絵は、0 行（後ろ）・1 行（前）が標準軌の物とバイトで同じ（`train_station.png` と比べた。2 行目の道具の絵だけ地の色が違う）。信号は、0 行（直線）・2〜3 行（斜め）が同じで、1 行（道具の絵・カーソル）だけ地の色が違う（レビューで、モノレールの信号とも比べて確かめた）。車庫の絵も標準軌と同じ形（道具の絵のセルだけ地の色が違う）。

## ゲームでの確かめ

OTRP v64（`sim-WinGDI64-OTRPv64.exe`）、`flat_1024_left_3`、右側通行（`--drive right`）、温帯 (100, 100)・(100, 140)、雪の台地 (612, 100)・(612, 140)・高さ 8。場面: [narrow_stage3_scene.nut](2026-12-18_narrowgauge-stage3-screens/narrow_stage3_scene.nut)（標準軌と狭軌を同じ並びで置く）。

- 車庫: 東・西・南・北に道が続く 4 通りを、標準軌・狭軌とも置けた（`build_depot` の戻りは `null`）。
- 信号: 狭軌の道に置けた（`sign_desc_x.get_available_signs(wt_narrowgauge)` に `pak256_narrow_signal`）。`build_sign_at` を 2 回で西・南向き、3 回で東・北向きにして 4 方向を置いた。柱は進む向きの右、灯りの面は西・北へ進む向きだけ見える（標準軌と同じ）。
- 駅: 旅客・貨物を、東西と南北の 3 升ずつ置けた（`tool_build_station` の戻りは `null`）。向きは道の並びから決まり、標準軌と同じ絵。

| | 温帯 | 雪 |
|---|---|---|
| 車庫・4 方向 | [plain_depot](2026-12-18_narrowgauge-stage3-screens/plain_depot.png) | [snow_depot](2026-12-18_narrowgauge-stage3-screens/snow_depot.png) |
| 信号・4 方向（2 倍） | [plain_signal](2026-12-18_narrowgauge-stage3-screens/plain_signal.png) | （雪の絵は無い） |
| 駅（旅客・貨物 × 東西・南北） | [plain_station](2026-12-18_narrowgauge-stage3-screens/plain_station.png) | （雪の絵は無い） |

各画像の上の行が標準軌、下の行が狭軌。

## 確かめていないこと

- 信号の赤青の動き・駅の積み降ろし・車庫から出ること（車両のある段 5）。
- 斜めの線路の信号を置いた画面（絵は標準軌とバイトで同じ）。
- 駅の向き 16 通りのうち、置いて見たのは 3 升の連なりの中と端（0〜5）。1 升だけの駅（6・7）と奥のホーム（8〜15）は、絵が標準軌とバイトで同じなので省いた。
- 重ねた道（標準軌のレールだけの道）の上の車庫・信号・駅（段取りの記録のとおり、重ねたタイルに車庫は置けない）。
- 信号の左に立てる設定の地図。
