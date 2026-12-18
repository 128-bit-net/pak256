# 狭軌 段 5 の続き: 信号の灯り・踏切の開閉・標準軌の車両の拒否（2026-12-18）

[#648](https://github.com/128-bit-net/pak256/issues/648)（#637・PR 647 の続き。親 [#365](https://github.com/128-bit-net/pak256/issues/365)）。[段 5 の記録](2026-12-18_narrowgauge-stage5.md)で撮れなかった 3 つ（信号の灯り・踏切の開閉・標準軌の車両の拒否）を、ゲームで撮った。

## 条件

- OTRP v64（`addon_check` の `sim-WinGDI64-OTRPv64.exe`、SHA-256 `ed296001d3049fb0fe48a50a6de6cd20d9117b03ef237ce0a0dd90dd5dda893c`）、地図 `flat_1024_left_3` の写しを右側通行に切り替え（`settings.get_drive_on_left()` が `false`。各回の先頭で読んだ値は [state/](2026-12-18_narrowgauge-signal-crossing-screens/state/)）。
- pak は origin/main（21e18cc）の `tools/build.py` で組んだ物。温帯は (100, 100) 付近、雪は台地 (612, 100)（高さ 8）。名札は消した（`show_names = 0`）。
- 場面と撮り方: [signals_scene.nut](2026-12-18_narrowgauge-signal-crossing-screens/signals_scene.nut)・[crossings_scene.nut](2026-12-18_narrowgauge-signal-crossing-screens/crossings_scene.nut)・[shoot.py](2026-12-18_narrowgauge-signal-crossing-screens/shoot.py)（`--phase signals|crossings|reject`、`--snow`）、並べて拡大する [compose.py](2026-12-18_narrowgauge-signal-crossing-screens/compose.py)。値は [state/](2026-12-18_narrowgauge-signal-crossing-screens/state/)。
- 信号の状態は `tile.find_object(mo_signal).get_state()`（0 赤・1 青・2 黄。[signal-types の記録](2026-12-12_signal-types.md)と同じ読み方）で読み、狙いの状態で `debug.pause()` して撮った。
- 画像は最近傍の拡大（灯り 2 倍・踏切の詳細 4 倍・発車の画面 3 倍）で、パネルごとに内容を焼き込んだ。

## 場面の表（issue の本文から）

| 確かめること | 場面 | 結果 | 画像 |
|---|---|---|---|
| 信号の赤・青の灯り（温帯・雪・東西・南北） | 空き線（列車なし）と、列車が近づく線 | 赤（列車なし）と青（列車が近づく）の灯りが出た。温帯・雪、東西（西へ走る）・南北（北へ走る）とも | [signals_plain](2026-12-18_narrowgauge-signal-crossing-screens/signals_plain.png)・[signals_snow](2026-12-18_narrowgauge-signal-crossing-screens/signals_snow.png) |
| 青で走り出す動き | 先の列車が駅に止まっている区間の手前（赤）で待つ編成を、先の列車を消して出す | 赤で止まり、出ると加速した。撮った 4 コマでは、先頭が信号を過ぎており 2 つの信号とも赤だった（下の「見つかった点」） | [departure_plain](2026-12-18_narrowgauge-signal-crossing-screens/departure_plain.png)・[departure_snow](2026-12-18_narrowgauge-signal-crossing-screens/departure_snow.png) |
| 踏切の開いた絵と閉じた絵（街の道路・街どうしの道路） | 狭軌の線の踏切のすぐ先に 1 升の駅を置き、4 両の気動車を止めて後ろの車体を踏切の升にかける | 開（遮断機が立つ）と閉（遮断機が下りる・警報灯）の違いが出た。温帯・雪、東西 | [crossings_plain_a](2026-12-18_narrowgauge-signal-crossing-screens/crossings_plain_a.png)・[crossings_snow_a](2026-12-18_narrowgauge-signal-crossing-screens/crossings_snow_a.png)・拡大 [crossing_detail_plain](2026-12-18_narrowgauge-signal-crossing-screens/crossing_detail_plain.png)・[crossing_detail_snow](2026-12-18_narrowgauge-signal-crossing-screens/crossing_detail_snow.png) |
| 踏切（南北の狭軌） | 同じ手順（北から南へ走り、踏切のすぐ南の駅に止める） | 閉の絵が出た | [crossings_plain_b](2026-12-18_narrowgauge-signal-crossing-screens/crossings_plain_b.png)・[crossings_snow_b](2026-12-18_narrowgauge-signal-crossing-screens/crossings_snow_b.png) |
| 標準軌との交差（列車が渡る場面があれば） | 東西の狭軌を、南北の標準軌（列車なし）と交差させ、狭軌の列車をかける | 列車が渡る升の絵が出た（この踏切には遮断機・警報灯が無い） | 同上の `_b`（下段） |
| 運河との交差（跳ね橋） | 場面なし（船を走らせていない） | 撮っていない | — |
| 標準軌の車両を狭軌の車庫から出す見せ方 | 狭軌の車庫の窓を開き、スクリプトで標準軌の機関車を入れて出す | 入れる前の一覧に標準軌の車両は出ない。スクリプトで入れた標準軌の車両は、試した 2 通りでは出なかった（原因の切り分けは未了。下の「結果」） | [reject_depot](2026-12-18_narrowgauge-signal-crossing-screens/reject_depot.png)・[reject_convoy_list](2026-12-18_narrowgauge-signal-crossing-screens/reject_convoy_list.png) |

## 結果

### 信号の灯り

- 空き線の信号は、列車がいないときは**赤**（状態 0）。列車が走ってくると、信号の 3 升前に先頭が来た時点で**青**（状態 1）になった（東西 114 と 122、南北 (138, 108) と (138, 116)、雪も同じ並び。[state/plain_signals.txt](2026-12-18_narrowgauge-signal-crossing-screens/state/plain_signals.txt)・[state/plain_signals_ns.txt](2026-12-18_narrowgauge-signal-crossing-screens/state/plain_signals_ns.txt)）。青の画面は、先頭が約 3 升前に来て一時停止した（0.15 秒おきの読みで最初に見えた位置）瞬間で、通り抜ける所は撮っていない。
- 灯りの色は、赤と青が画像で見分けられた（温帯・雪とも）。灯りの位置・暗い側の色の細かい描き分けは記録していない。
- **南北の線は、信号を 3 回置いて北向きにした。** 2 回目の置き方（南向き）は、画面で信号の背中が見えて灯りが見えなかった（最初の回で南向きにして撮り、灯りが写らなかったので北向きに直した。その回の画像は残していない。背中が黒いままの向きは [docs/signals.md](../signals.md) の「見分け方」にもある）。`state/plain_signals.txt`・`state/snow_signals.txt` の南北（N1）の行は、この捨てた南向きの回のログで、数値の根拠は `*_ns.txt` の北向きの回。
- 先の列車が 2 つの信号の間の駅に止まっているとき、手前の信号は赤のままで、後の編成は信号の升で止まった（温帯 (122, 105)・雪 (634, 105)。`speed=0`）。編成の状態値は、作業中の使い捨てログで 9（空き待ち）と読んだが、コミットした state には残していない。

### 踏切の開閉

- 開: 遮断機が立ち、警報灯は暗い。閉: 遮断機が下り（黄黒の棒が道路の上に横になる）、警報灯が赤く光った（拡大の画像で確かめた）。街の道路・街どうしの道路・南北の街の道路の 3 つとも、温帯・雪とも出た。
- 閉の絵は、列車が踏切の升にいる間に撮った。4 両の気動車（約 1.5 升）を、踏切のすぐ手前の 1 升の駅に止めると、後ろの車体が踏切の升にかかり、閉のまま保たれた（`debug.pause()` を使わずに止めて撮れた。`docs/game-check.md` の「車両を決まった位置に置いて撮る」の駅で止める手順）。列車の車体が奥側の遮断機の棒を隠す（手前側の棒は見える）。
- 遮断機が下りる途中・上がる途中の絵、列車が先頭から踏切に入る瞬間は撮っていない。

### 標準軌の車両の拒否

- 狭軌の車庫（`pak256_narrow_rail_depot`）の窓の車両一覧は、旅客車の欄に狭軌の気動車、機関車の欄に狭軌の機関車だけが出た。混載貨車がどの欄にも出ない理由は調べていない（`get_available_vehicles(wt_narrowgauge)` は狭軌の 3 台、`wt_rail` に狭軌の車両は 0）。標準軌の車両は選べない。
- スクリプトで標準軌の機関車（`pak256_diesel_loco`）を車庫に入れると、窓の「入庫中の編成 1 / 1」に出る。入れた後は、窓の機関車の欄に標準軌の機関車（青）も並ぶ。窓の「スタート」ボタンは押せる色のまま。
- 「スタート」を押す（`gui.click`）、`start_convoy` を呼ぶ（戻りは `true`）、のどちらでも、編成は車庫の中のまま（状態 0、位置 (120, 100)）で、速さ 4 の 6 秒・32 秒の間、動かなかった。**メッセージの窓にも、標準軌の車両に関する通知は出なかった**（[reject_messages](2026-12-18_narrowgauge-signal-crossing-screens/reject_messages.png)）。ただし「スタート」の後の窓には `<スケジュールなし>` と出ている（[reject_depot](2026-12-18_narrowgauge-signal-crossing-screens/reject_depot.png) 右下）。 編成一覧では「(入庫中) ナローゲージ車庫」のまま。
- 同じ車庫から狭軌の機関車 + 貨車 1 両を出すと、駅へ走って止まった（状態 7）。同じ車庫で、狭軌は出られて、スクリプトで入れた標準軌は出なかった。**ただし、これが「車両の種類による拒否」か「標準軌の機関車に狭軌の予定表が付かなかっただけ」かは切り分けていない**（`change_schedule` の戻りと `get_schedule()` の中身を読んでいない。同じ形の落とし穴は [hangar-tool-icon](2026-12-17_hangar-tool-icon.md) と [game-check.md](../game-check.md) にある）。

## 見つかった点

- **灯りが青にならない発車**（信号）。赤で止まった編成は、機関車の先頭が信号の柱を越えて止まる（柱が貨車の脇に見える。[departure_plain](2026-12-18_narrowgauge-signal-crossing-screens/departure_plain.png)）。先の列車を消して出した後の 4 コマ（速さ 5・19・32・44 km/h）は、2 つの信号とも状態 0（赤）。ただし 4 コマとも先頭は 1 つ目の信号を過ぎており、2 つ目は 6 升先で青になる範囲の外なので、「発車の時に灯りが青にならない」とまでは言えない。止まる前後・先頭が柱に着く前の読みが要る。標準軌の信号との比べは、この変更には載せていない。原因は調べていない。
- **「ホームが短すぎます」の通知**。`--phase reject` の場面で、狭軌の機関車 + 貨車 1 両（長さ 8）が 3 升の狭軌の駅へ着くとき、「(2) 狭軌の小型ディーゼル機関車 が停車できません。ホームが短すぎます!」が 2 回出た（[reject_messages](2026-12-18_narrowgauge-signal-crossing-screens/reject_messages.png)。「長さ 8」は `convoy_stats` の値）。車両は駅で止まり、状態 7（積み込み待ち）になった。信号・踏切の場面では出たか確かめていない。本体の `simvehicle.cc` に同じ文言のキー（`Vehicle %s cannot choose because stop too short!`）があり、経路が「ホームが短い」と返したときに出る。なぜ 3 升の駅で出るかは調べていない。

## 確かめていないこと

引いた: [段 5 の記録](2026-12-18_narrowgauge-stage5.md)・[signal-types の記録](2026-12-12_signal-types.md)・[hangar-tool-icon](2026-12-17_hangar-tool-icon.md)（予定表の落とし穴）

- 跳ね橋（狭軌 × 運河）で列車が渡る場面と、標準軌の列車が狭軌と平面交差を渡る場面。
- 遮断機が下りる・上がる途中の絵。
- 斜めの線の信号、分岐の近くの信号、夜の見え方。
- 南北の線を南へ走らせたときの信号（灯りは背中で見えない向き）と、東西の線を東へ走らせたとき。
- 標準軌の信号で同じ止まり方・灯りになるか。
- 標準軌の機関車に予定表が付いていたか（拒否かどうかの切り分け）。
- `compose.py` は作業中の生画面（`work/648`）を前提にしており、コミットした物だけでは画像を作り直せない。
- 画面からの操作で標準軌の機関車を狭軌の車庫に入れること（窓の一覧に出ないので、できない。スクリプトで入れた場合だけ）。
- 本家の Simutrans。
