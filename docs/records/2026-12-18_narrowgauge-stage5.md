# 狭軌 段 5: 車両 3 台と走らせる確かめ（2026-12-18）

[#637](https://github.com/128-bit-net/pak256/issues/637)（親 [#365](https://github.com/128-bit-net/pak256/issues/365)）。段取りは [2026-12-17_narrowgauge-plan.md](2026-12-17_narrowgauge-plan.md)、段 1〜4 は [stage1](2026-12-18_narrowgauge-stage1.md)〜[stage4](2026-12-18_narrowgauge-stage4.md)。軌間は 0.60m（判断 470）。

## 作った物

`objects/vehicle/narrow/`（`draw_narrow.py`。標準軌の `draw_trains.py` を読んで使う）に 3 台。表は [docs/vehicles.md](../vehicles.md) の「狭軌の車両」。

| 物 | `length` | 描く幅 | 標準軌の対応車 |
|---|---|---|---|
| `pak256_narrow_diesel_loco`（小型ディーゼル機関車） | 4 | 2.52m | 機関車（length 8・3.08m） |
| `pak256_narrow_railcar`（気動車） | 6 | 2.80m | 気動車（length 12・3.92m） |
| `pak256_narrow_mixed_wagon`（混載貨車） | 4 | 2.52m | 混載用の貨車（length 8・3.08m） |

### 大きさの決め方（stage1 の「やり残し」）

0.88m の軌間を前提にした値（plan の「幅 ±1.4〜1.5」）を、0.60m に合わせて見直した。

- 描く軌間 0.60 は標準軌 1.5 の 0.4 倍で、実物の 600mm と 1435mm の比（0.42）に近い。車両も実物の比で縮める。
- **長さ**: 実物の 600mm 軌間の車両（機関車 5〜7m・気動車 9〜11m・貨車 5〜7m）は標準軌の約半分。標準軌の自前の車両の実物の長さ（機関車・貨車 13.2m、気動車 20m）の 0.5 倍（6.6m・10m・6.6m）にして、実物の長さ ÷ 1.65 を四捨五入する（4・6・4）。実物の寸法は一般に知られる値で、ここでは出典を確かめていない。
- **幅・高さ**: 実物の幅 1.8〜2.0m・高さ 1.9〜2.9m に、線路の車両の倍率（幅 ×1.40・高さ ×1.20）を掛けて描く。**描く幅の上限は、道床・まくらぎの幅（標準軌と同じ値の ±1.4 = 2.8m）**で、気動車（2.80m）が上限ちょうど。標準軌の同じ種類の車両より細く低い（`tools/test_vehicle_narrow.py` が長さの比 0.45〜0.55・幅と高さが標準軌以下・描く幅 ≤ 2.8m を検査する）。
- 台車の幅は軌間に合わせて 1.2〜1.4m（標準軌の 1.7〜2.2m）。
- 512 のセルのまま（標準軌の線路の車両と描く道具・検査を共通にするため。length 4〜6 は 256 にも収まる。やるなら別の整理）。
- 値（出力・重さ・費用）は pak128 に手本が無いので、標準軌の自前の車両を長さ比・出力比で縮めた案。速さは狭軌の道の上限 60。
- `draw_trains.py` に、低い車体の窓・通風口の高さを書く項目（`window_z`・`vent_z`）を足した（無い車両は今までの高さ。標準軌の 7 台の絵はバイトで変わらない。`draw_trains.py` を流し直して `git status` で確かめた）。

## ゲームでの確かめ

OTRP v64（`addon_check` の `sim-WinGDI64-OTRPv64.exe`）、`flat_1024_left_3`、右側通行（`--drive right`）。道具: [narrow_run.py](../../tools/vehicle_check/narrow_run.py)（`narrow.nut`・`narrow_city.nut`）。温帯 (100, 100)、雪の台地 (612, 100)（高さ 8）。

| 確かめ | 結果 | 画像・出力 |
|---|---|---|
| 狭軌の線を走る | 周回線（24 × 8 升）を気動車（2 両連結）と機関車 + 混載貨車の編成が走った。気動車と機関車は車庫から出て、駅 2 つの間を周回した | [plain_station](2026-12-18_narrowgauge-stage5-screens/plain_station.png)・[snow_station](2026-12-18_narrowgauge-stage5-screens/snow_station.png)・[plain_depot](2026-12-18_narrowgauge-stage5-screens/plain_depot.png) |
| 駅で旅客の積み降ろし | 街 2 つの脇の旅客の駅で、気動車が旅客を運んだ（財務の窓の旅客: 前年度 12 人・収入 11.22$。別の回は 14 人・13.08$）。1 回の走り（実時間で数分の早送り）が短く、収入は小さい | [plain_finances](2026-12-18_narrowgauge-stage5-screens/plain_finances.png) |
| 駅で貨物の積み降ろし | 木材の連鎖（植林地 → 製材所 → 家具工場 → 家具店）のうち、家具工場 → 家具店だけを狭軌の機関車 + 混載貨車 2 両が運んだ（前 2 区間は長物用トラック。家具のトラックは出さない）。家具店の `in_Moebel` が 24〜25 に増え、機関車の編成の運んだ数 30〜36（今月）・収入 65〜78 | [freight_loaded](2026-12-18_narrowgauge-stage5-screens/freight_loaded.png)・[freight_station_b](2026-12-18_narrowgauge-stage5-screens/freight_station_b.png)・[freight_finances](2026-12-18_narrowgauge-stage5-screens/freight_finances.png) |
| 信号 | 閉塞信号（色灯式）の手前で編成が止まった（`speed=0`、信号から 3 升以内、駅の外）。止まった所を撮った（走り出すところは撮っていない）。機関車 + 貨車 1 両の編成を 2 つ足した回（温帯・雪とも）に撮れた。赤と青の灯りの色の見分けまでは撮っていない（止まって進んだ動きで確かめた） | [plain_signal](2026-12-18_narrowgauge-stage5-screens/plain_signal.png)・[snow_signal](2026-12-18_narrowgauge-stage5-screens/snow_signal.png) |
| 踏切の開閉 | 狭軌 × 街の道路（`pak256_crossing_narrow_road_city`）の升を編成が速さ 60 で渡る所を撮った（警報の柱が立った絵）。開く・閉じるの 2 つの状態を並べて撮ってはいない | [plain_crossing](2026-12-18_narrowgauge-stage5-screens/plain_crossing.png)・[snow_crossing](2026-12-18_narrowgauge-stage5-screens/snow_crossing.png) |
| 標準軌の車両が狭軌に入らない | 一覧: `get_available_vehicles(wt_narrowgauge)` は狭軌の 3 台だけ、`wt_rail` に狭軌の車両は 0。標準軌の機関車（`pak256_diesel_loco`）を、スクリプトで狭軌の車庫に入れて予定表を付けて出したが、車庫の升（99, 101）から 40 秒（速さ 8）動かなかった（`speed=0`）。この回は狭軌の車両を同時には出していない（`--reject` は他の編成を出さない）ので、動かないことは文字の出力（`speed=0`）で見ただけで、画は車庫の中で動かない車両を写したもの。構造の根拠は waytype の違い（テストが検査する）。狭軌の車両が動くことは別の回で確かめた | [reject_depot](2026-12-18_narrowgauge-stage5-screens/reject_depot.png) |
| 標準軌と並べた見え方 | 同じ並びの駅に止めた標準軌の気動車（+ 付随車）・機関車（+ 混載貨車 2 両）と狭軌の 3 台を並べて撮った | [side_railcar](2026-12-18_narrowgauge-stage5-screens/side_railcar.png)・[side_freight](2026-12-18_narrowgauge-stage5-screens/side_freight.png)・[compare_std_vs_narrow](2026-12-18_narrowgauge-stage5-screens/compare_std_vs_narrow.png)（[compare_vehicles.py](2026-12-18_narrowgauge-stage5-screens/compare_vehicles.py)） |

### 速さの比べ（上限を超えて見える件）

標準軌の気動車（`pak256_railcar`、速さ 60）を標準軌の線（`rail_run.py`、速さ 4、右側通行、25 回読んで）で走らせた。`get_speed` の最大は **60**（表の値どおり）で、画面の下の通知は「最高速度記録（鉄道） 時速 **65.5** km」だった。狭軌では、`get_speed` が 56〜65（雪の回で 65）、通知は気動車だけの回で「最高速度記録（ナローゲージ） 時速 **76.6〜77.4** km」、機関車 + 貨車の回で 79.9 km だった（どの車両も表の速さは 60）。

- **標準軌でも、表の速さを超える通知が出る**（65.5 / 60）。路面電車でも同じで（[2026-11-26_tram.md](2026-11-26_tram.md)）、本体の既知の食い違い。レビューで本体のコード（手元の simutrans のソース。ブランチは確かめていない）を読んだところ、`get_speed` は km/h を返し（`script/api/api_convoy.cc`）、`simconvoi.cc` に、上限（`akt_speed_soll`）を最大 +20 km/h まで超えた速さを戻す処理と、その速さを最高速度記録にする処理がある。狭軌の 76.6〜79.9 は上限 60 + 20 = 80 にほぼ当たる（[2026-11-25_bus-mail.md](2026-11-25_bus-mail.md) の道路 40 に対し 60 も同じ仕組みで説明できる）。
- **狭軌のほうが超え幅が大きい**（65.5 → 76.6〜79.9）。狭軌だけの原因というより、超え幅がゲームの速さと加速で変わる本体の挙動と見ている。速さを同じ値に固定して標準軌と狭軌を測り直す切り分けは、していない（標準軌は速さ 4、狭軌の一部は速さ 64 の区間があり、同じ条件ではない）。道の上限（60）が効いているかも、上限と車両の速さが同じなので分からない。
- 見た目と動きへの影響は、走らせた画面では見えなかった。起票案は done の報告に書いた。

## 確かめていないこと

- 踏切の閉じた絵（遮断機が下りた状態）と、跳ね橋・標準軌との平面交差を車両が渡る動き。道路との踏切の通過だけ。
- 信号の赤・青の灯りの色（止まって進んだ動きだけ）。斜めの線の信号。
- 速さの上限が狭軌の車両に効いているか、狭軌の超え幅が大きい原因（上記）。
- 標準軌の機関車を狭軌の道に走らせる確かめは、スクリプトで車庫に入れた場合だけ（画面の車庫の窓は、一覧に無い車両を選べない）。
- 重ねた道（4 線軌条）の上を走る狭軌の車両。
- 広軌の車両・橋・高架・トンネルの上を走る動き（橋・高架・トンネルは段 2 で敷けることまで）。
- 本家の Simutrans。
