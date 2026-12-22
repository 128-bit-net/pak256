# 大きさの規格

大きさの決まりをまとめた文書（[#80](https://github.com/128-bit-net/pak256/issues/80)）。アドオン作者向けの仕様は、[公開のサイト](https://128-bit-net.github.io/pak256/spec/)（元は `site/spec/`）へ順に移している（[#177](https://github.com/128-bit-net/pak256/issues/177)）。1〜3 章と、4 章のうち道路と線路の車両の決まり・船と飛行機の決まり・歩行者の決まり、5 章の建物・産業・駅、6 章の木、7 章の地面は移し終え、ここには行き先と、検査が読む表を残す。章の番号はコードの注釈が引くので変えない。

- **サイトへ移していない決まりの本体はここに書く。** 移した分（1〜3 章と、4 章の道路と線路の車両・船と飛行機・歩行者、5 章の建物・産業・駅、6 章の木、7 章の地面）の決まりはサイトが本体。 [concept.md](concept.md)・[vehicles.md](vehicles.md)・[buildings.md](buildings.md) などは、この文書へリンクで引く。ただし各文書の表（車両の値・種類ごとの高さなど）は、確かめた記録としてそれぞれの文書に残してあり、ここからは指すだけにした（車線のずれの 8 方向の表はサイトの「道路の車両」にある）。決まりを変えるときは、この文書と、残してある表・`tools/vehicles.py` を一緒に直す。
- 決めた経緯と理由は、各項目の「出典」の文書にある。ここは結論と数値だけを書く。
- 決まりの前提でまだ確かめていないことは、末尾の 8 章にまとめた。

## 1. 縮尺（すべての基準）

サイトの [縮尺と大きさ](https://128-bit-net.github.io/pak256/spec/scale)（元は [site/spec/scale.md](../site/spec/scale.md)）。1 単位 = 1.65m、1 タイル = 26.4m、高さ 1m ≒ 5.94px。

## 2. タイルとセル

サイトの [タイルとセル](https://128-bit-net.github.io/pak256/spec/tile-and-cell)（元は [site/spec/tile-and-cell.md](../site/spec/tile-and-cell.md)）。基準点は 256 のセルの (128, 192)。

## 3. 絵の共通の決まり

サイトの [絵の共通の決まり](https://128-bit-net.github.io/pak256/spec/drawing)と [dat の共通のキー](https://128-bit-net.github.io/pak256/spec/dat)（元は [site/spec/](../site/spec/index.md)）。このリポジトリに物を入れるときの置き場と元データの約束は [layout.md](layout.md) と [CONTRIBUTING.md](../CONTRIBUTING.md)。

## 4. 車両

出典: [vehicles.md](vehicles.md)（道路の車両は #40、線路の車両は #46）。大きさは #104。計算は `tools/vehicles.py` に置き、`tools/test_vehicle_rules.py` と種類ごとの `tools/test_vehicle_*.py` が検査する。

道路と線路の車両の決まりは、サイトの [車両の大きさ](https://128-bit-net.github.io/pak256/spec/vehicle-size)・[線路の車両](https://128-bit-net.github.io/pak256/spec/vehicle-rail)・[道路の車両](https://128-bit-net.github.io/pak256/spec/vehicle-road)・[街の車](https://128-bit-net.github.io/pak256/spec/citycar)（元は [site/spec/](../site/spec/index.md)）が本体。ここには検査が読む表と、移していない決まりを残す。

### 大きさ（道路と線路の車両。2026-11-26、ユーザーの決定）

サイトの [車両の大きさ](https://128-bit-net.github.io/pak256/spec/vehicle-size)の「画面の大きさ」。次の表は `tools/test_vehicle_*.py`（読むのは `tools/vehicle_testlib.py` の `standards_rows`）が読み、サイトの同じページが取り込んで出すので、表を直すときは region の印を残し、表の中に相対リンクを書かない。手本の測り方の道具は `docs/records/2026-11-26_scale-check-screens/vehicle_sizes.py`（手本の絵はこのリポジトリに置かない）。

<!-- #region vehicle-size-table -->
| 車両 | 手本（元の px。長さ・幅・高さ） | 目標 px（256 の 1 タイル） | `length` | 実寸に直した大きさ（長さ・幅・高さ） | 実物に掛けた倍率（幅・高さ） |
|---|---|---|---|---|---|
| バス | pak128 の路線バス 2 種の平均（50・11・12） | 100・22・24 | 9 | 14.9m・3.1m・4.2m | 1.22・1.30 |
| 郵便のトラック | pak128 の `Mail_Truck_2`（34・12・11） | 68・24・22 | 6 | 9.9m・3.6m・3.5m | 1.62・1.18 |
| 石炭のトラック | pak128 の `Bulk_Truck_2`（43・11・14） | 86・22・28 | 8 | 13.2m・3.1m・5.0m | 1.22・1.87 |
| 長物用のトラック | pak128 の `Planck_Truck_0`（43・12。高さは測っていないので、石炭のトラックと同じ 28px に合わせた仮） | 86・24・28 | 8 | 13.2m・3.5m・5.0m | 1.40・1.87 |
| 混載用のトラック | pak128 の `Goods_Truck_0`（47・15・16。幅だけ郵便のトラックに合わせて 24px に絞った） | 94・24・30 | 8 | 13.2m・3.5m・4.9m | 1.40・1.80 |
| 気動車・付随車 | pak128.Japan の `yoshi_kiha35_m`（66・14・12） | 132・28・24 | 12 | 19.8m・3.9m・4.3m | 1.40・1.20 |
| ディーゼル機関車 | pak128 の `2Diesellokomotive`（45・11・11.5） | 90・22・23 | 8 | 13.2m・3.1m・4.2m | 1.40・1.20 |
| 蒸気機関車（炭水車を含む 1 両） | pak128 の `RVg-2-4-0`（50・13・11.5）。炭水車（`RVg-Express_Tender` 40px）を足すと実物より長いので、実物の 16.5m に合わせて炭水車を含む 1 両にした。高さは手本の 2 倍（23px）より 3px 高い（煙突を見せるため。ユーザーが承認した見本の見た目。手本の 11.5px も煙突を含む） | 113・26・26 | 10 | 16.5m・3.6m・5.4m | 1.40・1.20 |
| 電気機関車（パンタグラフ込み） | pak128 の `Renfe_270`（47・12・17。高さは外接枠 23px − 幅の半分 6px で、小さなパンタグラフを含む）。箱形で、実物の 13.2m に合わせた。高さは 2 倍の 34px より 2px 低い（パンタグラフの高さを見本で承認した形にそろえた） | 91・24・32 | 8 | 13.2m・3.4m・6.1m（パンタグラフ込み） | 1.40・1.20 |
| 電車の電動車（パンタグラフ込み） | 気動車・付随車と同じ車体（132・28）に、今の電気機関車と同じ高さのパンタグラフを足した。高さは 2 倍の 24px より 8px 高い（パンタグラフの先を今の電気機関車と同じ高さにそろえた。見本で承認） | 132・28・32 | 12 | 19.8m・3.9m・6.1m（パンタグラフ込み） | 1.40・1.20 |
| 郵便車 | pak128 の `Post_waggon_0`（47・12・11） | 94・24・22 | 8 | 13.2m・3.4m・4.1m | 1.40・1.20 |
| 石炭の貨車 | pak128 の `RVg_Bulk_Waggon_01`（29・13・6.5） | 58・26・13 | 5 | 8.3m・3.6m・2.5m | 1.40・1.20 |
| 長物用の貨車 | pak128 の `Holzwagen_0`（47・11・7.5） | 94・22・15 | 8 | 13.2m・3.1m・2.9m | 1.40・1.20 |
| 混載用の貨車 | pak128 の `Goods_waggon_1`（45・11。高さは荷を見せる開いた貨車なので、長物用の貨車と同じ 15px に合わせた仮） | 90・22・15 | 8 | 13.2m・3.1m・2.9m | 1.40・1.20 |
| 路面電車 | pak128.Japan の `Toden 400`（41・11。高さは屋根まで） | 82・22・25 | 7 | 11.6m・3.1m・4.2m | 1.40・1.20 |
| 街の車（小型） | pak128 の `MS_30s_car_white`（24・11・8.5） | 48・22・17 | 無し（描く長さ 4.2） | 7.0m・3.2m・2.9m | — |
| 街の車（セダン） | pak128 の `ms_1932_dodge_green`（27・11・7.5） | 54・22・15 | 無し（描く長さ 4.8） | 7.9m・3.2m・2.5m | — |
| 街の車（大型） | pak128 の `MS_28_mercedes_brown`（32・11・7.5） | 64・22・15 | 無し（描く長さ 5.7） | 9.3m・3.2m・2.5m | — |
<!-- #endregion vehicle-size-table -->

実物の寸法は [vehicles.md](vehicles.md) の表（飛行機は [airport.md](airport.md)）に残す。この「手本の 2 倍」は飛行機には当てはめない（下の「船・飛行機」）。

### 長さ

サイトの [車両の大きさ](https://128-bit-net.github.io/pak256/spec/vehicle-size)の「長さ」。計算は `tools/vehicles.py` の `length_units`（線路）・`length_from_px`（道路）。

### 幅と高さ

サイトの [車両の大きさ](https://128-bit-net.github.io/pak256/spec/vehicle-size)の「幅と高さ」。線路の車両の倍率は `tools/vehicles.py` の `RAIL_WIDTH_SCALE`・`RAIL_HEIGHT_SCALE`、道路の車両の倍率は `draw_vehicles.py` の `scale`。

- 郵便のトラックがバスより太いのは、手本の比をそのまま 2 倍したため（そのままにする。2026-11-26）。

### 画面での 1 単位の長さ（256px のタイル）

サイトの [縮尺と大きさ](https://128-bit-net.github.io/pak256/spec/scale)の「画面での 1 単位の長さ」。軸の向きは横 8px・縦 4px。

### 描画位置

前後・高さ・線路の車両の横の位置は、サイトの [車両の大きさ](https://128-bit-net.github.io/pak256/spec/vehicle-size)の「描く位置」。道路の車両の横の位置（車線のずれの 8 方向の表）は、サイトの [道路の車両](https://128-bit-net.github.io/pak256/spec/vehicle-road)の「車線の位置」。計算は `tools/vehicles.py` の `lane_offset_px`。

### セル

サイトの [車両の大きさ](https://128-bit-net.github.io/pak256/spec/vehicle-size)の「セル」。

### 見本

| 種類 | 実物の長さ | `length` | セル |
|---|---|---|---|
| バス | 12m | 9 | 256 |
| 郵便のトラック | 7m | 6 | 256 |
| 石炭のトラック | 7m | 8 | 256 |
| 長物用・混載用のトラック | 7m | 8 | 256 |
| 気動車・付随車 | 20m | 12 | 512 |
| ディーゼル機関車・郵便車・長物用と混載用の貨車 | 13.2m（仮） | 8 | 512 |
| 蒸気機関車（炭水車を含む 1 両） | 16.5m | 10 | 512 |
| 電気機関車 | 13.2m | 8 | 512 |
| 石炭の貨車 | 8.25m（仮） | 5 | 512 |
| 路面電車 | 12m | 7 | 256 |

dat の値（`speed`・`power`・`cost` など）は規格ではなく、各車両の表にある（[vehicles.md](vehicles.md)）。

### 船・飛行機（2026-11-25、ユーザーの決定。船の大型船は 2026-11-27 に直した）

決まりはサイトの [船・港](https://128-bit-net.github.io/pak256/spec/ship)（元は [site/spec/ship.md](../site/spec/ship.md)）と [飛行機・空港](https://128-bit-net.github.io/pak256/spec/air)（元は [site/spec/air.md](../site/spec/air.md)）。決めた経緯は [記録](records/2026-11-27_spec-ship-air.md)。

**飛行機の `length` は最大 16 の例外**（2026-12-19、ユーザーの決定。[#697](https://github.com/128-bit-net/pak256/issues/697)）。絵の胴は実物の長さ ÷ 1.65 × 1.65m のまま描くが、表の `length` は 16（1 升）で頭打ちにする。本体は、停留所の長さ（その停留所の升の数 × 16）に収まる車両だけを積む（`simconvoi.cc` の `hat_gehalten`。船は無制限だが飛行機は無制限でない）。飛行機の停留所（`pak256_airport`・大型の駐機場）は 1 升で、行き止まり型（`simtool.cc` の `tool_station_aux`）。誘導路を延ばして駅の隣に次の駅を置こうとすると「No terminal station here!」で置けず（試した）、長くする手が見つからなかったので、`length` が 16 を超える機は旅客を 1 人も積めなかった（中型プロペラ 20 → 16、中型ジェット 27 → 16、大型旅客機 45 → 16。小型旅客機の 11 はそのまま）。`length` は停留所の判定にしか使わない。確かめは [記録](records/2026-12-19_prop-airliner.md)。仮の物は、船が [vehicles.md](vehicles.md) の「船」（#154）、飛行機が [airport.md](airport.md)（#155）。

### 道路・線路の幅（2026-11-25、ユーザーの決定。道路・路面軌道・線路は 2026-12-03 に変え、道路の車線の数は 2026-12-08 に変えた）

**道路と路面軌道は pak256 が決める**（2026-12-03、ユーザーの決定。判断 73。[#324](https://github.com/128-bit-net/pak256/issues/324)。車線の数は 2026-12-08 に見直した。判断 118。[#381](https://github.com/128-bit-net/pak256/issues/381)）。道路 2 種（街の道路・街どうしの道路）は **片側 1 車線**: 中央線 1 本（中心。街の道路は実線、街どうしの道路は破線）、舗装は 8.8m まで、街の道路だけ縁石（8.8〜9.0m）で路側の白線は無し（縁石が車線の端）、街どうしの道路は路側の白線が 8.65m に有る。街の道路の T 字・十字の縁石の角は半径 4.2m で丸め、街どうしの路側線は直角。車両は本体が置く位置（中心から 4.95m）を走る。路面軌道の軌道敷は 0〜1.6m、架線の柱は 9.4m。数値とセルの中の位置は、サイトの [道路と路面軌道](https://128-bit-net.github.io/pak256/spec/road)（元は [site/spec/road.md](../site/spec/road.md)）が本体。AMI の道路との違いの表は [ami-differences.md](ami-differences.md)。本体の前提は [#324 の記録](records/2026-12-03_road-spec.md)、128 向けのアドオンの移植で比べた 5 つの案と見本は [#381 の記録](records/2026-12-08_road-lanes.md)。この道路は描き直してあり（[#386](https://github.com/128-bit-net/pak256/issues/386)。[記録](records/2026-12-08_road-1lane.md)）、[#335](https://github.com/128-bit-net/pak256/issues/335) で AMI の道路から替えた。停留所の位置の合わせ直しは [#334](https://github.com/128-bit-net/pak256/issues/334)。

線路の幅は、2026-11-25 から線路の規格ができるまで AMI が決め、pak256 の側が合わせていた。道路の停留所は pak256 の物（[stations.md](stations.md)）。停留所と駅の位置は pak256 の自前の道路・線路・路面軌道に合わせ直し、ゲームで確かめた（道路の停留所は街の道路だけ。[#334 の記録](records/2026-12-11_align-own-ways.md)）。それより前の AMI の道路 4 種・線路 4 種での幅の確かめは[記録](records/2026-11-27_standards-8-2.md)。線路の駅（`pak256_train_station`）と信号（`pak256_rail_signal`）は pak256 の物で、「線路はタイルの中央を通る」という見立てで置いてある（AMI は駅と信号を作らない。置き換えない）。

**線路・架線・踏切は pak256 が決める**（2026-12-03、ユーザーの決定。判断 74。[#325](https://github.com/128-bit-net/pak256/issues/325)）。線路は 1 種で、車両と同じ倍率（幅 ×1.40・高さ ×1.20）で狭軌から描く: 軌間 1.5m、まくらぎ ±1.4m、道床の上面 ±2.5m・底 ±3.1m（決めたときは ±1.8・±2.4。2026-12-12 に広げた。判断 301。[#497](https://github.com/128-bit-net/pak256/issues/497)）、レールの頭は地面の高さ。架線は線路・路面軌道とも柱を奥の側だけ（線路 3.3m、路面軌道 9.4m）、柱の上端 7.0m、トロリ線 6.0m。踏切は線路 × 道路 2 種（道路の速さが違うので別々）と線路 × 運河（道路 × 運河は運河の決まりで足した。下の段落）。踏切は作ってある（[#332](https://github.com/128-bit-net/pak256/issues/332)。[記録](records/2026-12-09_crossing.md)）。数値とセルの中の位置は、サイトの [線路・架線・踏切](https://128-bit-net.github.io/pak256/spec/rail)（元は [site/spec/rail.md](../site/spec/rail.md)）が本体。AMI の線路との違いの表は [ami-differences.md](ami-differences.md)。比べた 3 つの案・見本・本体の前提は [記録](records/2026-12-03_rail-spec.md)。この線路は作ってあり（`infra/rail/`）、[#335](https://github.com/128-bit-net/pak256/issues/335) で AMI の線路から替えた。駅は今の形のまま重ならない。路面電車の集電装置の描き直し（トロリ線 6.0m に合わせる）と駅のホームの寄せ（任意）は [#334](https://github.com/128-bit-net/pak256/issues/334)。

**狭軌は `narrowgauge`、広軌は `maglev` に割り当てる**（2026-12-04、ユーザーの決定。判断 90。[#360](https://github.com/128-bit-net/pak256/issues/360)）。描く軌間は狭軌 0.60m・標準軌 1.5m・広軌 2.40m で、広軌と標準軌の差は 0.90m（等倍の縦 4px ほど）にする（見た目を優先し、実物の値の比は追わない。判断 92）。広軌は当初 2.12m（差 0.62m）としたが、段 1 で 2.12・2.26・2.40m を描いて 4 線軌条の見え方を比べ、2.40m に決めた（標準軌のレールとのすき間は 2.12m が 0.21m・2.40m が 0.35m。2026-12-18、ユーザーの決定。判断 483。[記録](records/2026-12-18_widegauge-stage1.md)）。狭軌は 4 線軌条で標準軌のレールと 4 本に読めるよう、当初の 0.88m（差を同じにする）から 0.60m に狭めた（標準軌のレールとのすき間 0.35m。2026-12-18、ユーザーの決定。判断 466〜470。縦の線でも 4 本が読めるのは 0.60m だけだった。[記録](records/2026-12-18_narrowgauge-stage1.md)）。軌間の違う線路は、標準軌の路面軌道（`tram_track`）の道を狭軌・広軌の道に重ねて表す（重ねる道は `infra/rail/pak256_rail_overlay`。[#364](https://github.com/128-bit-net/pak256/issues/364)・[記録](records/2026-12-18_overlay-track.md)）。重ねる道は、道路に敷く路面軌道とは別の、レールだけを描く道にし、道床・まくらぎは下の道が描く。普通の線路（`track`）は重ねない。重ねた所は中心をそろえる 4 線軌条。斜めの描き方は [#330](https://github.com/128-bit-net/pak256/issues/330)、同梱していた AMI のリニアの道は [#335](https://github.com/128-bit-net/pak256/issues/335) で外した。表と本体の決まりはサイトの [線路・架線・踏切](https://128-bit-net.github.io/pak256/spec/rail)、確かめたことは [記録](records/2026-12-04_gauge.md)。狭軌の地上の道は作ってある（`infra/narrow/pak256_narrow_rail`。2026-12-17 にユーザーが作ると決めた。[#365](https://github.com/128-bit-net/pak256/issues/365)・[#633](https://github.com/128-bit-net/pak256/issues/633)。橋・高架・トンネル（`pak256_narrow_rail_bridge`・`_elev`・`_tunnel`）は [#634](https://github.com/128-bit-net/pak256/issues/634) 、車庫・信号・駅は [#635](https://github.com/128-bit-net/pak256/issues/635)、踏切は [#636](https://github.com/128-bit-net/pak256/issues/636)、車両は [vehicles.md](vehicles.md)（最初の車両は [#637](https://github.com/128-bit-net/pak256/issues/637)））。広軌の地上の道は作ってある（`infra/wide/pak256_wide_rail`。[#366](https://github.com/128-bit-net/pak256/issues/366)・[#654](https://github.com/128-bit-net/pak256/issues/654)。橋・高架・トンネル（`pak256_wide_rail_bridge`・`_elev`・`_tunnel`）は [#655](https://github.com/128-bit-net/pak256/issues/655) で作った。車庫（`pak256_wide_rail_depot`）・信号・駅は [#656](https://github.com/128-bit-net/pak256/issues/656) で作った。踏切は [#657](https://github.com/128-bit-net/pak256/issues/657) で、車両は [vehicles.md](vehicles.md)（最初の車両は [#658](https://github.com/128-bit-net/pak256/issues/658)））。

**高架・橋・トンネル・坂は pak256 が決める**（2026-12-03、ユーザーの決定。判断 75。[#326](https://github.com/128-bit-net/pak256/issues/326)）。`way_height_clearance = 2`（本体の既定も 2。[#335](https://github.com/128-bit-net/pak256/issues/335) で `config/simuconf.tab` に書いた）で、道をまたぐ高架・橋の道の面は下の道から 2 段（10.78m。線路はレールの頭で、床の上面は 10.18m）、下面は 9.18m。床は上に置く物が乗る幅（線路 ±6.6m で信号の柱が乗る、道路 ±12.3m で歩行者が乗る）に、道の面から高さ 1.1m の欄干（判断 97）。高架の柱は高架の道の絵に描く（[#480](https://github.com/128-bit-net/pak256/issues/480)）。橋の柱は 2 タイルごと。トンネルの穴は線路 ±4.5m・道路 ±12.3m、高さ 8.0m。道・架線は 1 段と 2 段の坂の絵を描き、橋は `ramp2`・`start2` を描く。トンネルの口は 2 段の坂だけ。高架の道・橋・トンネルは線路 1・道路 1（道路 2 種で共用。高架の道はモノレール 1 も）、運河とモノレールの橋は作らない。数値・セルの中の位置・本体が決めていることは、サイトの [高架・橋・トンネル・坂](https://128-bit-net.github.io/pak256/spec/elevated)（元は [site/spec/elevated.md](../site/spec/elevated.md)）が本体。AMI との違いの表は [ami-differences.md](ami-differences.md)。比べた 3 つの案・見本・ゲームで確かめたことは [記録](records/2026-12-03_elevated-spec.md)。

**運河・モノレール・車庫は pak256 が決める**（2026-12-03、ユーザーの決定。判断 76〜78。[#327](https://github.com/128-bit-net/pak256/issues/327)）。運河は 1 種で、水面の幅 19.0m（船着き場の板の内側にそろえる）、水面は地面の高さ、岸は石の護岸。踏切は線路 × 運河 1 つと道路 × 運河 2 つ（道路 2 種で速さが違う。2026-12-09）を作り、動く床は水面の幅を渡す。モノレールは跨座式の 1 種（懸垂式と電化は無し）で、桁は今の車両に合わせて幅 2.24m・上面 1.85m。高架は 2 段で、柱は門型にして高架の道の絵に描く。地上と高架は台地でつなぎ、地上のモノレールと道路・線路の踏切は作らない。車庫はどれも 1×1・4 向き・高さ 2 段で、入口は中を通る物に合わせる（道路 ±7.5m・線路と路面軌道 ±4.0m・運河 ±6.0m・モノレール ±3.0m）。数値・セルの中の位置・本体が決めていることは、サイトの [運河・モノレール・車庫](https://128-bit-net.github.io/pak256/spec/canal-monorail-depot)（元は [site/spec/canal-monorail-depot.md](../site/spec/canal-monorail-depot.md)）が本体。AMI との違いの表は [ami-differences.md](ami-differences.md)。比べた案・見本・ゲームで確かめたことは [記録](records/2026-12-03_canal-mono-depot.md)。

AMI の線路は当面の物とし、上の規格で pak256 専用の線路を作ると決めた（2026-11-26、ユーザー。[記録](records/2026-12-16_roadmap-ami-history.md)）。道路を pak256 が決めることにしたのは、AMI の生活道路は 1 車線が約 9m 相当で車両が細く見えるため（[記録](records/2026-11-26_scale-check.md)）。

### 曲がりでのはみ出し（2026-11-25、ユーザーの決定）

長い車両（`length=12` 以上）は曲がりの角で車体がはみ出して見える。**今は受け入れる**。線路の車両と路面電車の見え方は、サイトの [線路の車両](https://128-bit-net.github.io/pak256/spec/vehicle-rail)の「本体の動きの注意」。本絵を描くときに、特によく曲がる車両（路面電車・連節バス）だけ見直す。連節バスは pak256 に無いので、1 枚の長いバス（`length=14`）の仮の物で確かめた（西南の角は舗装の中、45° の曲がりでは後ろの端が舗装の外へ出る瞬間がある。[記録](records/2026-11-27_standards-8-2.md)）。

### 歩行者

サイトの [歩行者](https://128-bit-net.github.io/pak256/spec/pedestrian)（元は [site/spec/pedestrian.md](../site/spec/pedestrian.md)）。大人 16px（2026-11-27、ユーザーの決定。#172。比べは[記録](records/2026-11-27_pedestrians.md)）。

## 5. 建物

出典: [buildings.md](buildings.md)（街の建物 #8）・[industry.md](industry.md)（産業 #43）・[stations.md](stations.md)（停留所・駅 #44・#46）。

### 足跡（占める面積）

決まりはサイトの [建物](https://128-bit-net.github.io/pak256/spec/building) の「大きさと基準点」（元は [site/spec/building.md](../site/spec/building.md)）。次の表は pak256 の今の物の大きさ。

| 種類 | 大きさ | 例 |
|---|---|---|
| 街の住宅・役場 | 1×1 | 戸建て 9×7m〜集合住宅 22×12m、役場 22×16m |
| 街の商業・工業 | 1×1 | 商店 11×8m〜量販店 20×12m・オフィス 16×14m、町工場 13×10m〜工場 22×16m（#103。2×2 以上は向きごとの絵が要るので本絵のとき） |
| 炭鉱 | 2×2（52.8m 四方） | 立坑の櫓・積込み小屋 |
| 火力発電所 | 3×3（79.2m 四方） | ボイラー棟・煙突 |
| 植林地 | 3×3 | 針葉樹の区画 |
| 製材所・家具工場・家具店 | 2×2 | 製材の建屋・工場の棟・店と駐車場 |
| 停留所・駅（1 つ） | 1×1 | 停留所の連なり・駅は 1×1 を並べる（下の「駅」） |

### 高さとセル

サイトの [建物](https://128-bit-net.github.io/pak256/spec/building) の「大きさと基準点」と [タイルとセル](https://128-bit-net.github.io/pak256/spec/tile-and-cell) の「高さがセルに収まる上限」。産業は収まらないとスクリプトが止まる（`industry_art.py`）。

### 絵の形（足跡が 1×1 でないとき）

タイルごとのセルと並べ方はサイトの [産業](https://128-bit-net.github.io/pak256/spec/industry) の「大きい物の絵」、足元の座標の式は [建物](https://128-bit-net.github.io/pak256/spec/building) の「足元の位置」（`draw_buildings.py` の `P()`）。

### 産業（2026-11-25、ユーザーの決定）

決まりはサイトの [産業](https://128-bit-net.github.io/pak256/spec/industry) の「大きさと基準点」（高い物だけ 512 のセル、足跡は変えない）。発電所の煙突は 28m（256 のセルに収まる高さ。[#831](https://github.com/128-bit-net/pak256/issues/831) の本絵も同じ。ユーザーの決定、2026-12-22、[#899](https://github.com/128-bit-net/pak256/issues/899)）。

### 駅（線路）

サイトの [駅・停留所](https://128-bit-net.github.io/pak256/spec/station)（元は [site/spec/station.md](../site/spec/station.md)）。1×1 の部品を並べ、大きな駅舎（2×1・2×2）は線路の脇の `type=extension` の 1 つの建物にする（2026-11-25・11-27、ユーザーの決定。#176。[記録](records/2026-11-27_standards-8-2.md)）。道具の絵の大きさは [stations.md](stations.md)。

## 6. 木と景観

サイトの [木](https://128-bit-net.github.io/pak256/spec/tree)（元は [site/spec/tree.md](../site/spec/tree.md)）。pak256 の木の値と道具は [trees.md](trees.md)。

## 7. 地面・GUI（寸法だけ）

物の大きさの基準になる、地面と GUI の寸法。作り方は [ground.md](ground.md)・[gui.md](gui.md)。

- 地面: サイトの [地面](https://128-bit-net.github.io/pak256/spec/ground)（元は [site/spec/ground.md](../site/spec/ground.md)）の「大きさと基準点」。
- アイコンとカーソル: サイトの [GUI の絵](https://128-bit-net.github.io/pak256/spec/gui)（元は [site/spec/gui.md](../site/spec/gui.md)）の「大きさと基準点」。

## 8. 決めていないこと・確かめること

### 8.1 縮尺の確定（決まった）

**1.65m は確定した**（2026-11-26、ユーザー。#104）。車両・建物・木・駅を並べて撮り、車両の大きさは手本の 2 倍にすると決めた（1 章・4 章。[記録](records/2026-11-26_scale-check.md)）。建物・木・タイルは変えない。

### 8.2 確かめること（決まりの前提）

決まりは上の章に移した（2026-11-25、ユーザーの決定）。前提は #176 で本体（OTRP v64）のコードの読みとゲームで確かめた（2026-11-27。画面・コードの場所・直し方の案の表は [記録](records/2026-11-27_standards-8-2.md)）。本家 125.0.1 では確かめていない。

- **産業の足跡の上限**（確かめた）: 本体が 3×3 で止めるのは街の建物だけ（`bauer/hausbauer.cc` の `hausbauer_t::successfully_loaded`）。4×4・6×6 の産業を道具で置けた。地図を作るときの自動の配置は確かめていない。
- **複数タイルの駅舎**（確かめた）: `type=stop` は 1 タイルしか置かれない（`get_tile(layout, 0, 0)`。`hausbauer_t::build_station_extension_depot_with_complete_layout_bits`）。`type=extension` なら 2×1・2×2 を線路の脇に置けて、同じ停留所になる。大きな駅舎は `type=extension` にすると決めた（5 章「駅」）。
- **大型船の絵**（サイトの [船・港](https://128-bit-net.github.io/pak256/spec/ship)。確かめた）: `length=64` の船は組めて走る。本体の既定の描画（画面を縦の帯に分ける。`display/simview.cc` の `main_view_t::display`）では、長い絵の端が欠けることがある（欠けるのは確かめた。車両のタイルから横に約 1 タイル幅より遠い所、という境はコードの読みで、実験では確かめていない）。欠けは受け入れると決めた（[#207 の記録](records/2026-11-27_spec-ship-air.md)）。港の建物との釣り合いは、大型船の港（船着き場・突堤。#537）と大型フェリーを置いて確かめた（[記録](records/2026-12-12_large-ferry.md)）。
- **停留所・駅の幅**（#335 まで同梱していた AMI の道で確かめた）: 道路 4 種（生活・一般・幹線・高速）の直線で停留所は白線の外の路肩、線路 4 種の直線で駅のホームと屋根は手前のレールに掛からない（屋根の奥の端は道床の上まで来る）。曲がり・列車を停めた所・信号は見ていない。
- **太くした車両**（#104）: すれ違いと郵便・石炭のトラックの曲がりは #116、雪の気候のトラックは #176 で確かめた（西北の角で、石炭の 2 両連結の後ろが白線の外に掛かる瞬間がある）。冬の温帯の地面との組み合わせは見ていない（車両の dat は季節の絵を持たない）。
- **曲がり・分岐・斜め・2 段以上の坂**: 分岐・画面で横向きの斜め・2 段の坂（1 段が 2 つ続く所と、1 タイルで 2 段）と、路面電車の 1 段の坂を撮った。車体は水平の 1 枚の絵のままで、坂の変わり目に継ぎ目の段差と、車両がレールから外れて見える瞬間がある。1 タイルで 2 段の坂がいちばん大きい（決まりは変えていない）。縦向きの斜めと、分岐のタイルで斜めになる瞬間は見ていない（撮れた画面に無かった）。
- **連節バスの曲がり**: pak256 に連節バスが無いので、1 枚の長いバス（`length=14`）の仮の物で確かめた。西南の角は舗装の中、45° の曲がりでは後ろの端が舗装の外へ出る瞬間がある。2 両に分けた連節バスは、まだ物が無いので作るときに確かめる。
