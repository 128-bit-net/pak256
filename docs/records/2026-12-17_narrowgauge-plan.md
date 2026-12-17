# 狭軌の道の一式と車両の段取り（2026-12-17）

[#365](https://github.com/128-bit-net/pak256/issues/365)。作る前の段取りだけで、絵は描いていない。pak の中身（絵・表・dat）は変えていない。`narrowgauge` は本体の waytype 名で、アドオンの物の名前ではない。

## 決まっていること

出どころは [#360](https://github.com/128-bit-net/pak256/issues/360)（判断 90・92）、[docs/standards.md](../standards.md)、[site/spec/rail.md](../../site/spec/rail.md)、[軌間の記録](2026-12-04_gauge.md)。

- 狭軌は waytype `narrowgauge_track`。描く軌間は 0.88m（レールの中心の間。標準軌 1.5m との差 0.62m）。
- 道床・まくらぎは狭軌の道が描く。標準軌のレールだけの道（`tram_track`、[#364](https://github.com/128-bit-net/pak256/issues/364)）を上に重ねて 4 線軌条にする。中心をそろえる。
- 斜めは軌間・道床とも直線の 1/√2（[#330](https://github.com/128-bit-net/pak256/issues/330)）。
- 順番はユーザー（2026-12-17）: 狭軌（この issue）→ 広軌（[#366](https://github.com/128-bit-net/pak256/issues/366)）→ 表示名（[#367](https://github.com/128-bit-net/pak256/issues/367)）→ 標準軌のレールだけの道（#364）。
- 同梱の AMI の狭軌は #335 で外れた（`infra/` に狭軌は無い。`docs/unimplemented-parts.md` と `docs/roadmap.md` に「作らない」とある。判断 67 を解く）。

## 標準軌の一式の作り方（今）

絵は `tools/ami_way.py` が、`infra/<種類>/<名前>/way.json` と AMI の Blender の道具（`infra/ami.env` の版）から描く。dat・PNG はコミットし、CI では描かない（[docs/layout.md](../layout.md) の「自前のインフラ」）。

| 物 | 置き場 | 作り方 |
|---|---|---|
| 道 | `infra/rail/pak256_rail` | `kind: track`、`base: ami_rail_ballast`、寸法は `infra/rail/dims.json`（`rail.in`・`rail.out` が軌間、`rail.sleeper_len`、`rail.ballast_*`） |
| 橋・高架・トンネル・車庫 | `infra/rail/pak256_rail_bridge`・`_elev`・`_tunnel`・`_depot` | `kind: bridge`・`elevated`・`tunnel`・`depot`。同じ `dims.json`。トンネルの `dat.way` が道の名前 |
| 架線 | `infra/rail/pak256_rail_catenary` | `kind: catenary`（way-object） |
| 踏切 | `infra/crossing/` | `kind: crossing`・`canal_crossing`。`ways` に交わる 2 つの道のフォルダ |
| 信号 | `objects/signal/rail_signal` ほか | `draw_signal.py` が絵と表を書き出す（`roadsign`） |
| 駅 | `objects/station/rail_stops` | `draw_stops.py` が書き出す（`building`、`type=stop`） |
| 車両 | `objects/vehicle/rail` | `draw_trains.py` が書き出す。大きさは [docs/vehicles.md](../vehicles.md)・[車両の大きさ](../../site/spec/vehicle-size.md) |

モノレール（`infra/monorail/`・`objects/signal/monorail_signal`・`objects/station/monorail_stops`・`objects/vehicle/monorail`）は、標準軌と別の waytype で同じ一式を作った先例で、置き場・名前・訳・検査の足し方の手本になる。

## 狭軌の一式の作り方

### 標準軌から流用できる所

- **道具は変えずに足りる見込み**。AMI の道具の線路（`ami_rail_ballast`）に、`dims` で軌間を狭め、`dat` で `waytype` を差し替える（`ami_way.py` の `convert_dat` は、AMI の dat にあるキーなら差し替えられる。`waytype` は全種の dat にある）。AMI の狭軌の物（`ami_narrow_ballast` ほか）は、AMI 側の係数（`NARROW_GAUGE_K` 0.7 など）で軌間を決めていて 0.88m にならないので、手本にせず、標準軌の物と同じ基にする。
- 斜めの 1/√2、`trim_ends`、`bake_walls`、アイコンとカーソル（`way_icons.py`）、重い所の差し替え（`ami_way_hooks.py`）は、`way.json` の書き方もそのまま使える。
- 橋・高架・トンネルの形、車庫の形、踏切の板と遮断機の寸法は、標準軌の値をそのまま使う（理由は下の「重ねるときの中心」）。
- 信号・駅は、路面電車・モノレールの先例（`draw_signal.py`・`draw_stops.py` を読む形）で作る。

### 狭軌で違う所

| 項目 | 標準軌 | 狭軌（案） | 出どころ |
|---|---|---|---|
| 軌間（レールの中心の間） | 1.5 | **0.88** | 判断 92 |
| `rail.in`・`rail.out`（レールの内・外の端） | 0.70・0.80 | **0.39・0.49**（中心 0.44 ± 幅 0.1 の半分。標準軌の 0.75 ± 0.05 と同じ作り） | 計算 |
| `rail.stop_post_u`（車止めの柱） | 0.75 | 0.44（レールの中心） | 計算 |
| 車止めの形（`rail.buffer_*`） | 2.1・0.98・0.5・1.27・0.72 | 0.88 ÷ 1.5 ≒ 0.59 倍が目安（2.1 → 1.23 など）。描いて決める | 標準軌の #437 と同じ考え |
| 斜めの軌間 | 1.06 | 0.62 | 1/√2 |
| まくらぎ・道床（`rail.sleeper_len` 2.8、`rail.ballast_top_half` 2.5、`_bottom_half` 3.1） | 同左 | **標準軌と同じ値のまま**（理由は下） | 案 |
| `waytype`・名前 | `track`・`pak256_rail` | `narrowgauge_track`・`pak256_narrow_rail` ほか（`pak256_narrow_*`） | |
| 速さ・費用 | 160・24000 | 手本は AMI の狭軌（60km/h・10000 など）。段 1 の PR で決めて書く | 案 |

### 重ねるときの中心と断面

- 重ねた所のレール（下の狭軌と上の標準軌）は、どちらも線路の中心に対して左右対称に置く。狭軌のレールは中心から 0.39〜0.49、標準軌のレールは 0.70〜0.80。2 本の間は 0.21m で、等倍の縦で約 1px（1m が約 4.85px）。**2 本が接して見えるかは、描いてみないと分からない**（2026-12-04 の記録の見本でも、4 線は等倍で接して見える所があった）。段 1 で合成の見本を出して確かめる（下の「確かめていないこと」の 1）。
- **まくらぎ・道床は標準軌と同じ幅にする**。上に重ねる標準軌のレール（外の端 ±0.80）は狭軌のまくらぎの上に乗るので、まくらぎは標準軌のレールの外まで届く必要がある（標準軌の ±1.4 なら届く）。広軌（#366。レールの外の端 ±1.11）もそろえられる。実物の狭軌より幅が広いが、見た目を優先して軌間だけを替える（標準軌の道床を実物より広く決めた判断 301 と同じ考え）。
- **トンネル・橋・高架の幅もそろえる**。標準軌のレールだけの道が狭軌のトンネルに入れることは確かめてある（S15）が、橋・高架の上に重なるかは試していない（`2026-12-04_gauge.md` の「確かめていないこと」）。段 2 で確かめる。
- 車両は、本体がタイルの中心（線路の中心）を走らせる。4 線のどちらの軌間の車両も、レールと車輪が合う。

## 段の案

1 つの PR で済む大きさに 5 段に分ける。**どの段も、前の段のマージの後に始める**（後の段が前の段の物を `ways`・`dat.way` で指すので、並べて進められない）。5 段とも `check:user`（ゲーム内の見た目）。

### 段 1: 道（地上）と合成の見本

- 作る物: `infra/narrow/dims.json`、`infra/narrow/pak256_narrow_rail`（`kind: track`）。直線・曲がり・斜め・分岐・坂（1 段・2 段）・行き止まりの車止め・雪の絵・アイコンとカーソル。訳（ja・en）・CREDITS。
- **ツールバーの入口**: `config/menuconf.tab` に狭軌のツールバーが無い（`ways(2,..)`・`ways(5,..)` だけで、`ways(8,..)` は無い）。狭軌用の `toolbar[N]` に `ways(8,0)`・`tunnels(8)`・`signs(8)`・駅・車庫の行を足し、アイコンを描く（モノレールの行が手本。`docs/gui.md`）。これが無いとユーザーは画面から敷けない。広軌（#366）も同じ。
- 道具の足し方: `tools/icons_config.json`（`kinds` に `pak256_narrow`、`colors`、`corners` の `narrowgauge_track` の組。無いと `way_icons.py` が止まる見込み）・`tools/test_ami_way.py`（狭軌の dims と dat が合うこと。`TextTest` の固定のフォルダ一覧に `narrow` を足す）。`tools/check_zip.py` は、`way_type` が waytype の 1 バイトをそのまま返すので変更不要の見込み（OTRP の `narrowgauge_wt` は 8。`simtypes.h`）。`docs/layout.md`・`docs/roadmap.md`・`docs/unimplemented-parts.md`・`docs/standards.md`・`site/spec/rail.md`（「まだ作っていません」を直す）。
- 最初にやる試し（広がる前に）: `dims` の軌間の差し替えと `dat.waytype` の差し替えで、AMI の道具が止まらずに描くかを 1 つ描いて確かめる（約 30 秒）。止まったら、段の中で `ami_way_blender.py` に差し替えを足す（`ami_way_hooks.py` の先例どおり。AMI には頼まない）か、進捗管理に知らせる。
- 受け入れ条件: 地図に敷ける（直線・曲がり・斜め・分岐・坂）。標準軌と見分けられる軌間。重ねた時の見え方の合成の見本（標準軌のレールを足した画。`2026-12-04_gauge-screens/compose_diag.py` の形）。`redraw_check.py --infra` で差が無い。CI の `build`・`docs-lint`・テストが通る。
- 確かめ方: `tools/ami_way.py render`、`tools/build.py`、`tools/game.py`（割り当てのポート範囲、`docs/game-check.md` の現行の地図 `flat_1024_left_3`。雪の画面もこの地図）で敷く。走らせる車両はまだ無いので、`tools/vehicle_check/` の試しの車両は使わない（敷設と見た目だけ）。
- 見本（`check:user`）: 直線・斜め・曲がり・分岐・坂・車止め・雪の画面と、重ねた時の合成の見本（標準軌と並べた画）。
- ぶつかるファイル: `tools/check_zip.py`・`tools/way_icons.py`・`tools/test_ami_way.py`・`text/ja.tab`・`text/en.tab`・`CREDITS.md`・`docs/` の上の文書。広軌（#366）・#364・#367 も同じ所に触るので、順番どおりに進める。
- 注意: 狭軌の道は、ゲームの中で既定の道に選ばれるにはアイコンが要る（`check_zip.py` の `has_icon`）。

### 段 2: 橋・高架・トンネル

- 作る物: `pak256_narrow_rail_bridge`・`_elev`（高架と橋脚）・`_tunnel`（`dat.way` が段 1 の道）。形・幅は標準軌と同じ（`dims` は段 1 の物を共有）。
- 受け入れ条件: 敷ける。橋の端・橋脚・トンネルの口の絵が標準軌の物と同じ形で、雪の絵もある。**標準軌のレールだけの道を重ねられるかを確かめる**（橋の上・橋の端の坂・高架・トンネル）。確かめ済みなのは、標準軌の側を路面軌道の扱いにした道が狭軌のトンネルに入ること（S15）だけ。橋・高架の上は試していない（S16 は地面の高さで敷いて断られ、S40・S41 は逆の向き＝狭軌の側を路面軌道の扱いにした試しで、橋の端の坂は断られ、原因は未解明）。#364 は後の段なので、試しの物（`2026-12-04_gauge-screens/make_trial.py` の `trial_dual_std` の形。コミットしない）を使う。重ねられない所があれば、進捗管理に知らせて #364 の範囲か狭軌の道の作り直しかを決めてもらう。
- 見本（`check:user`）: 橋・高架・トンネルの画面（標準軌の物と並べる）。
- ぶつかるファイル: 段 1 と同じ。`infra/narrow/` に足すだけなので、段 1 と重ならない所が多い。

### 段 3: 車庫・信号・駅

- 作る物:
  - 車庫 `pak256_narrow_rail_depot`（`kind: depot`、`base: ami_rail_depot`、`dat.waytype` を差し替える。AMI の狭軌の車庫 `ami_narrow_depot` は `DEPOT_BASES` に無いので使わない。入口の幅は標準軌と同じ）。
  - 信号は閉塞信号の色灯式だけ（路面電車・モノレールと同じ。[#482](https://github.com/128-bit-net/pak256/issues/482)）。`objects/signal/narrow_signal/`。
  - 駅は旅客の駅と貨物の駅の 2 種（地上だけ）。`objects/station/narrow_stops/`。ホームは標準軌と同じ位置（線路の中心から 2.1m。重ねた時に標準軌の車両が通れる）。
- 受け入れ条件: 車庫が置け、信号・駅が置ける。信号は進む向きの右、駅の向きの 16 通りが標準軌と同じに動く。
- 見本（`check:user`）: 車庫・信号・駅の画面。
- ぶつかるファイル: `objects/signal/rail_signal/draw_signal.py`（`_spec` の表に狭軌の組を足す形。共有）、`objects/station/narrow_stops/`（新設）、`tools/redraw_check.py` の `SCRIPTS`（新しい `draw_*.py` を登録しないと `test_redraw_check.py` が落ちる）、`tools/test_signals.py`・`tools/test_stations.py`・`tools/test_depot_dims.py`（車庫の `dims.json` に `depot.rail.door_w` が要る）、訳、CREDITS。
- 確かめ: 信号の赤青と駅の積み降ろしは列車が要る。段 3 は置けることと絵の確認までにし、動きの確認は車両のある段 5 に回す。
- 決めること: 高架の駅を作るか（下の質問の 2）。重ねたタイルには車庫を置けない（記録の S20・S21。#364 の頁に書く）。

### 段 4: 踏切

- 作る物（`infra/crossing/`）: 狭軌 × 街の道路、狭軌 × 街どうしの道路、狭軌 × 運河（跳ね橋）、狭軌 × 標準軌（直角の交差）。AMI の同名の踏切（`ami_crossing_narrow_ballast_road_general` ほか）を base にする。
- 受け入れ条件: 狭軌と道路の交点が踏切になる。道路ごとに踏切が出る（道路の `topspeed` が違うので別々）。標準軌との直角の交差が敷ける。重ねた所に道路を通すかの扱いは #364 の issue に書いてあるので、ここでは扱わない。開閉の動きの確認は車両のある段 5 に回す。
- 見本（`check:user`）: 踏切 4 種の画面（標準軌の踏切と並べる）。
- ぶつかるファイル: `infra/crossing/` の新しい物、`tools/ami_way.py`・`tools/ami_way_blender.py`（下の注意）、`tools/test_ami_way.py`、訳、CREDITS、`site/spec/rail.md` の踏切の表。
- 注意（レビューで AMI のコミット `6a7c91f` を読んで分かった）: AMI の狭軌の踏切（`ami_crossing_narrow_ballast_road_general`・`..._rail_ballast`）は、AMI の別の表（`NARROW_ROAD_CROSSINGS`・`NARROW_RAIL_CROSSINGS`）にあり、今の `ami_way.py` が引く表（`catalog.CROSSINGS`）に無いので、名前を指定すると `KeyError` になる。AMI に狭軌 × 運河の踏切は無い（`CANAL_CROSSINGS` は標準軌の線路と道路だけ）。AMI の狭軌の踏切はレールを AMI の狭軌の定数で描くので、0.88m の軌間にならない見込み。標準軌の踏切（`ami_crossing_rail_ballast_*`）を base にして `waytype[0]` を差し替える形か、道具の直しになるかを、段 4 の最初に 1 つ描いて確かめる。4 種とも確かめていない。

### 段 5: 車両

- 作る物: `objects/vehicle/narrow/`（`draw_narrow.py`）。数は下の質問の 3。pak128 の dat に狭軌の車両は見つからなかった（`docs/unimplemented-parts.md`。数えてはいない）ので、`docs/vehicles.md` の「pak128 の dat の値と同じ」の規則から外れて、値の手本は標準軌の自前の車両を実物の長さ比で縮めた物にする。
- 受け入れ条件: 敷いた狭軌の線を走り、駅に止まって積み降ろしできる。標準軌の車両が狭軌の線に入れない。車両は標準軌の車両より幅・長さが小さい（実物の狭軌は幅 2.0〜2.2m ほどなので、描く幅は ±1.4〜1.5 の見込み。まくらぎ ±1.4 に近い値）。[docs/vehicles.md](../vehicles.md) に表を足す。
- 確かめ方: `tools/vehicle_check/rail_run.py` は `rail.nut` が `wt_rail`・`pak256_train_station`・`pak256_rail_depot`・`pak256_railcar` を固定しているので、そのままは使えない。モノレール（`monorail.nut`・`monorail_run.py`）と同じ形で `narrow.nut`・`narrow_run.py` を新設する。段 3・4 で回した動きの確認（信号の赤青・踏切の開閉・駅の積み降ろし）もここで行う。速さの上限は、狭軌の車両に標準軌の重ねる道の上限が効かないことを、2026-12-04 の記録で確かめてある。
- 見本（`check:user`）: 車両の絵の見本（標準軌の車両と並べた画）、走った画面。
- ぶつかるファイル: `docs/vehicles.md`・`site/spec/vehicle-rail.md`・`tools/vehicle_check/`（新設）・`tools/redraw_check.py` の `SCRIPTS`・`tools/test_run_pak.py`（`LAUNCHERS`）・`tools/test_game.py`・`tools/test_vehicle_art.py`・訳・CREDITS。

### 段の順

段 1 → 2 → 3 → 4 → 5（直列）。段 2 と 3 は置き場が別だが、訳と CREDITS で重なるので、直列を勧める。#366（広軌）は、順番（狭軌 → 広軌）に従い、狭軌の全段のマージの後に始める。段 1 の `dims` の作りを写せるので、急ぐなら段 1・2 のマージの後からでもよい（進捗管理が決める）。

## ユーザーの決定（2026-12-17）

次の 4 点は、ユーザーが 2026-12-17 に決めた（[#365 のコメント](https://github.com/128-bit-net/pak256/issues/365)。判断 462）。案のとおり:

1. 道床・まくらぎは標準軌と同じ幅。
2. 範囲は道・橋・高架・トンネル・車庫・信号・駅・踏切・車両。架線・高架の駅・腕木式の信号・路面電車は作らない。
3. 車両は 3 台（気動車・小型機関車・混載貨車）。
4. 最初の段で、試しの標準軌のレールだけの道（コミットしない）をゲームに敷いて、4 本の見え方を確かめる。

下は、聞いたときの案と理由。

1. **まくらぎ・道床を標準軌と同じ幅にしてよいか**（案: 同じ幅。上に重ねる標準軌のレールが狭軌のまくらぎに乗るため。広軌とも同じにできる。代わりに、狭軌の単独の絵は実物より幅の広いまくらぎ・道床になる）。決めた値は `site/spec/rail.md` に書く。
2. **作る物の範囲**（案: 道・橋・高架・トンネル・車庫・信号（色灯式の閉塞だけ）・駅（旅客と貨物の 2 種、地上だけ）・踏切（道路 2・運河 1・標準軌の交差 1）・車両。**架線は作らない**）。
   - 架線を作らない理由: pak256 に電気の線路の車両が無い（`site/spec/rail.md` の「確かめていないこと」）ので、狭軌の車両も内燃にする。
   - 高架の駅・腕木式の信号・先行などの信号の種類・狭軌の路面電車（`narrowgauge` と別）は作らない。足すなら段を増やす。
3. **車両の数**（案: 3 台。小型のディーゼル機関車 1・気動車 1・混載貨車 1。狭軌は短い編成の線を想定し、客車と石炭の貨車は後の issue に回す）。値の手本が pak128 に無いので、標準軌の車両を実物の長さ比で縮めた値で決める。
4. **4 線軌条の見え方の確かめを段 1 の合成の見本でするか、段 1 でも試しの標準軌のレールだけの道（コミットしない）をゲームに敷いて見るか**（案: 試しの道を敷く。#364 は順番の最後で、4 線の見え方をユーザーが見られるのが最後になるため。段 1 の工数が増える）。

## 確かめていないこと

1. 狭軌のレール（外の端 0.49）と標準軌のレール（内の端 0.70）の縁どうしの間の 0.21m が、等倍で約 1px なので、2 本が接して見えるか（2026-12-04 の記録の「縦 1.5px」は、レールの中心どうしの違い 0.31m の値で別の物）。広軌（#366）の軌間との組（狭軌と広軌は重ねない）は関係しない。
2. `ami_way.py` の道具が、`dims` で軌間を狭め `dat.waytype` を差し替えた線路を、止まらずに描くか。AMI の道具の読みだけで、描いては見ていない（段 1 の最初に確かめる）。
3. 狭軌の橋・高架の上に、標準軌のレールだけの道が重なるか（記録の S16 は標準軌の橋の上に狭軌を重ねた）。
4. `tools/check_zip.py` が狭軌の道をそのまま通すか（コードの読みでは変更不要。流してはいない）。
5. 狭軌 × 標準軌の踏切が、`crossing` の道具で描けるか。
6. 狭軌の道の速さの上限が、狭軌の車両に効くか（2026-12-04 の確かめは、道と車両の上限が同じで分からなかった）。

この記録は、割り当て（pak256 の進捗管理）を受けて作業者が書いた。数字（0.39・0.49・0.44・0.21 など）は、`site/spec/rail.md` の値（軌間 1.5 ± 0.05、差 0.62）から計算した。道具の読みは `tools/ami_way.py`（`KINDS`・`DEPOT_BASES`・`convert_dat`）と `infra/rail/` の `way.json` による。
