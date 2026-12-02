# ディーゼル機関車・郵便車・貨車をゲームで確かめた記録（2026-12-02）

## 背景

[#250](https://github.com/128-bit-net/pak256/issues/250)。線路の車両に、ディーゼル機関車（`pak256_diesel_loco`）・郵便車（`pak256_mail_van`）・石炭の貨車（`pak256_coal_wagon`）・長物用の貨車（`pak256_log_wagon`）・混載用の貨車（`pak256_mixed_wagon`）を足した。値と作り・連結の決まりは [vehicles.md](../vehicles.md) の「線路の車両」、大きさは [standards.md](../standards.md) の 4 章。絵は仮（箱を組んだ物）。

線路の駅 `pak256_train_station` は旅客だけを扱う（[stations.md](../stations.md)）。貨物と郵便を駅から駅へ運ぶ確かめは、同じ名前の駅に `enables_post`・`enables_ware` を足した**試験用の駅**（コミットしない。作業フォルダの pak だけに入れ、確かめの後に消した）で行った。本物の貨物の駅は [#282](https://github.com/128-bit-net/pak256/issues/282) で足す（判断 50）。

## 条件

- OTRP v64（`F:\Simutrans\addon_check` の `sim-WinGDI64-OTRPv64.exe`。SHA256 の頭 `d2f1c2114088`）、保存データ `flat_512_left_v64` を写し、設定の窓で右側通行（`get_drive_on_left()` が `false`）に切り替えた。夏（春から夏）、昼。ポートは 47900〜47912。
- 組んだ pak: 変更の前は main の `f2d697d`（この PR の基点より前。その後 main が進んだ分の差は入っていない）（pak 49 個のうち 44。まとめた SHA256 の頭 16 桁 `22c331aa08f19998`）、後はこの PR（49 個。`1809a1f4946fbffe`）。変わった pak は、増えた 5 つ（`vehicle.rail.{diesel_loco,mail_van,coal_wagon,log_wagon,mixed_wagon}.pak`）と `vehicle.rail.railcar_trailer.pak`（連結の指定）だけ。ただし後の SHA は試験用の駅を入れた組みなので、`station.rail_stops.pak` も main と違う（コミットした PR の組みでは main と同じ）。makeobj の警告は 0。
- 手順は [shoot.py](2026-12-02_loco-wagons-screens/shoot.py)（4 つの段）。画像の組み立ては [crops.py](2026-12-02_loco-wagons-screens/crops.py)・[sprites.py](2026-12-02_loco-wagons-screens/sprites.py)。

```
python -X utf8 docs/records/2026-12-02_loco-wagons-screens/shoot.py <検証環境> <ポート> <出力フォルダ> couple
python -X utf8 docs/records/2026-12-02_loco-wagons-screens/shoot.py <検証環境> <ポート> <出力フォルダ> curve
python -X utf8 docs/records/2026-12-02_loco-wagons-screens/shoot.py <検証環境> <ポート> <出力フォルダ> lines --minutes 8 --watch 240
python -X utf8 docs/records/2026-12-02_loco-wagons-screens/shoot.py <検証環境> <ポート> <出力フォルダ> mail --minutes 6
```

- `couple`: 本体の連結の判定（`is_coupling_allowed`）を全部の組で読む。
- `curve`: コの字の線路（曲がり 2 つ、高さ 1 の丘。`tools/vehicle_check/rail_curve.nut`）を、機関車 + 郵便車 + 石炭・長物用・混載用の貨車の 5 両が走る。
- `lines`: 線路 4 本（石炭、植林地 → 製材所、製材所 → 家具工場、家具工場 → 家具店）を置き、それぞれに機関車の編成を走らせる。駅は産業から 2 タイル（`station_coverage = 2`）以内に置く。産業の生産量は 50 に固定した。
- `mail`: 街 2 つの間（`rail.nut`）を、機関車 + 郵便車 + 付随車が往復する。

## 結果

### 連結（本体の判定）

ゲームが読み込んだ pak の `is_coupling_allowed(前, 後)` を全部の組で読んだ。結果は [vehicles.md](../vehicles.md) の連結の表と同じ。

| 後ろの車両 | 前につなげた車両 |
|---|---|
| 機関車・気動車 | 全部（制約なし。先頭にもなれる） |
| 付随車・郵便車 | 機関車・郵便車・気動車・付随車 |
| 石炭・長物用・混載用の貨車 | 機関車・郵便車・3 種の貨車 |

- 先頭になれる（`can_be_first`）のは機関車と気動車だけ。郵便車・貨車・付随車は先頭になれない。
- 車庫の窓（まだ編成の無い車庫）の一覧は、先頭になれる車両だけ（気動車と機関車）。機関車を 1 両足すと、旅客車のタブに気動車・付随車・郵便車、貨車のタブに混載用・石炭・長物用の 3 種が並ぶ（[depot_passenger.png](2026-12-02_loco-wagons-screens/depot_passenger.png)・[depot_wagons.png](2026-12-02_loco-wagons-screens/depot_wagons.png)・[depot_loco.png](2026-12-02_loco-wagons-screens/depot_loco.png)）。色（機関車は青灰色・郵便車は赤・貨車は灰色か茶色）と形で見分けられる。一覧は「取扱い貨物のみ」の絞り込みで、貨車は駅が貨物を扱う線路の車庫で出る。
- スクリプトの `depot.append_vehicle` は連結の判定を通さない（気動車の後ろに石炭の貨車を足しても足せた）。判定は上の表（本体の関数）と、車庫の窓の一覧で確かめた。

### 曲がり・坂・隙間

[curve.jpg](2026-12-02_loco-wagons-screens/curve.jpg)（上から: 北東の角を曲がる、南東の角の手前の直線、丘の上り）。機関車 + 郵便車 + 貨車 3 種の 5 両。

- 車両の間に隙間も重なりも見えない（本体が `length` で並べる）。曲がりの角では、機関車の車体（13.2m）が線路の幅からはみ出して見える（[standards.md](../standards.md) の「曲がりでのはみ出し」の受け入れの範囲）。
- 丘の上りでも、5 両とも線路に乗って見えた。
- 8 方向の絵は [sprites.jpg](2026-12-02_loco-wagons-screens/sprites.jpg)（行ごとに空・積んだ。512 のセルの基準点のまわりを 2 倍）。
- **ゲームで見た方向**: 縦横の線路の直線では、絵の向きは斜めの 4 つ（`sw`・`se`・`ne`・`nw`）になる。残りの 4 つ（`s`・`n`・`w`・`e`）は、曲がりの角の途中で切り替わる（[corners.jpg](2026-12-02_loco-wagons-screens/corners.jpg)。北東の角で縦向き、南東の角で横向きの絵の機関車を撮った）。角では前の車両から順に切り替わり、編成が折れ曲がって見えるが、隙間・重なりは見えなかった。**`s`・`n`・`w`・`e` の 4 方向それぞれを、5 両全部で撮ったわけではない**（角の途中を撮れた枚数だけ）。絵のシートの位置は検査（`tools/test_vehicle_rail.py` の `check_sheet`）で見ている。

### 貨物と郵便を運べた

[overview.png](2026-12-02_loco-wagons-screens/overview.png)（4 本の線路の全体）。

| 線路 | 編成 | 運ぶ貨物 | 読み（`get_transported_goods`・`get_revenue` の今月） |
|---|---|---|---|
| 炭鉱 → 発電所 | 機関車 + 石炭 2 | `Kohle` | 30・102、50・171、70・236 など（炭鉱 1 本だけの実行と全体の実行の途中の読み） |
| 植林地 → 製材所 | 機関車 + 長物用 2 | `Holz` | 30・160、40・213、50・267 など |
| 製材所 → 家具工場 | 機関車 + 長物用 1 | `Bretter` | 20・79、40・158、50・197 など（長物用が `Holz` と同じ分類の `Bretter` を運んだ） |
| 家具工場 → 家具店 | 機関車 + 混載用 2 | `Moebel` | 36・220、18・110 など |
| 街 2 つ | 機関車 + 郵便車 + 付随車 | `Post`（と旅客） | 郵便の運送実績 2・収入 6.04$（今年度）、前年度は郵便 4・12.08$、旅客 20・52.20$（[finances_mail.png](2026-12-02_loco-wagons-screens/finances_mail.png)） |

- 4 本の線路を置いた 1 回の実行（速さ 16 で約 8 分）の財務の窓: 貨物の運送実績 668、貨物の収入 3,049.19$、運行費 −11,368.13$、維持費 −20,160$（[finances_lines.png](2026-12-02_loco-wagons-screens/finances_lines.png)）。会社は「破産」と出ている。地図を作るときの建設費（約 1.3 億）が資金を超えているためで、車両の収支とは別（[#249 の記録](2026-12-02_wood-trucks.md)と同じ）。
- **郵便車が郵便を運んだ**（郵便の収入が出た）。量は街 2 つの小さな需要なので少ない。
- 積んだ絵は、貨物ごとに切り替わった（[loaded.jpg](2026-12-02_loco-wagons-screens/loaded.jpg)。上から: 石炭の山、丸太を積んだ長物用、板の束の長物用、色違いの箱の混載用）。機関車の煙（`pak256_smoke_diesel`）が出る。
- 荷役は、産業の脇の駅（3 タイル）で行い、積むのも降ろすのも別の駅にした。1 つの駅で積んで満載を待つ形は試していない（[#249 の記録](2026-12-02_wood-trucks.md)の「荷役所の作り」と同じ見立てで、本線の上で待たせるとふさがる見込み）。

### 注意

- 石炭の線路は、全体の実行 4 回のうち 2 回で、編成が走っても読みが 0 のまま（積載率 0）だった。炭鉱 1 本だけの実行（4 分・3 分）と、ほかの全体の実行では運んだ（上の表）。原因は確かめていない（同じ線路・同じ編成・同じ pak。1 回目は発電所の名前が違い、産業をつなげていなかった。直した後の 2 回で再現した）。この PR の車両の問題とは見ていない（炭鉱 1 本だけの実行で運べた）が、確かめていない。原因は [#286](https://github.com/128-bit-net/pak256/issues/286) で調べる。
- 荷役所の名前を `pak256_coal_power_plant` と書いた誤り（正しくは `pak256_coal_kraftwerk`）は、スクリプトで直した。

## 確かめていないこと

- 雪の気候・夜・左側通行・本家 125.0.1。
- 音（`-mute` で起動。機関車の発車の音は気動車と同じファイル）。
- 郵便車の郵便の量（街 2 つで少ない）。旅客を引く編成（機関車 + 付随車を駅で旅客を乗せて走らせる）は、付随車を連結した確かめ（郵便車と一緒）だけ。
- 信号を置いた複数の編成、単線のすれ違い。
- 1 つの駅で満載まで待たせる積み方。
- 絵は仮。見た目の判断はユーザーの確認待ち。
