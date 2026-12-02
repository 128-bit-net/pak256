# 線路の貨物の駅をゲームで確かめた記録（2026-12-02）

## 背景

[#282](https://github.com/128-bit-net/pak256/issues/282)。線路の駅 `pak256_train_station` は旅客だけを扱っていた。[#250](https://github.com/128-bit-net/pak256/issues/250) で貨車・郵便車が入ったので、貨物を扱う線路の駅 `pak256_freight_station` を足した（判断 50）。値と置き場は [stations.md](../stations.md)。絵は仮（箱を数式で描いた物）。

## 郵便をどちらの駅で扱うか

道路の形（バス停が旅客と郵便、トラックの荷役所が貨物）に合わせた。

| 駅 | 扱う物 |
|---|---|
| `pak256_train_station`（駅） | 旅客・郵便（`enables_pax`・`enables_post`。今回、郵便を足した） |
| `pak256_freight_station`（貨物の駅） | 貨物（`enables_ware`） |

理由: 郵便車は旅客の駅に着く街の間を走り、郵便の荷主は街（旅客と同じ集まり）で、産業の貨物とは別。道路でも郵便は旅客の停留所が受け持つ。貨物の駅は、産業の脇に置く積み降ろし用に絞る。この分け方は案で、ユーザーが画像と一緒に見て決める（確認待ち。覆るときは `train_station` の `enables_post`・`draw_stops.py`・`stations.md`・サイトの表の 1 行を戻す）。検査 `tools/test_stations.py` の `test_rail_station_roles` が、この分け方と、貨物の駅の絵が旅客の駅と違うことを固定している。

## 絵

旅客の駅と同じ高さ 0.9m のホーム（置き方・高さ・向きの決まりはサイトの [駅・停留所](../../site/spec/station.md) のまま）に、壁のある倉庫（灰色の壁・橙の屋根）と木箱を置く。旅客の駅は青い屋根の待合。色で見分けられる。ホームは旅客の駅と同じ関数で描く（`draw_stops.py` の `freight_back`）。

## 条件

- OTRP v64（`F:\Simutrans\addon_check` の `sim-WinGDI64-OTRPv64.exe`。SHA256 の頭 `d2f1c2114088`）、保存データ `flat_512_left_v64` を写し、`Game(drive="right")` で右側通行に切り替えた。昼。ポートは 47900〜47903。
- 組んだ pak: 前は main の `cf57ee0`（pak 49 個）、後はこの PR（49 個）。変わった pak は `station.rail_stops.pak` だけ（頭 16 桁 `69a085ee49cb51b4` → `f0c72c880c787b4f`。前は AMI を入れない組みの値で、後も同じ組みでは変わった 1 つ以外は同じバイト）。makeobj の警告は 0。
- 手順は [shoot.py](2026-12-02_freight-station-screens/shoot.py)（3 つの段）。

```
python -X utf8 docs/records/2026-12-02_freight-station-screens/shoot.py <検証環境> <ポート> <出力フォルダ> side
python -X utf8 docs/records/2026-12-02_freight-station-screens/shoot.py <検証環境> <ポート> <出力フォルダ> lines --minutes 7
python -X utf8 docs/records/2026-12-02_freight-station-screens/shoot.py <検証環境> <ポート> <出力フォルダ> mail --minutes 6
```

## 結果

### 旅客の駅と並べて見分けられる

[side_static.png](2026-12-02_freight-station-screens/side_static.png)（1 本の線路に旅客の駅 3 タイル（左上）と貨物の駅 3 タイル（右下）。zoom 3）、[side_train_at_freight.png](2026-12-02_freight-station-screens/side_train_at_freight.png)・[side_train_at_pax.png](2026-12-02_freight-station-screens/side_train_at_pax.png)（機関車 + 郵便車 + 石炭の貨車が、それぞれの駅に停まった所）。青い屋根（旅客）と橙の屋根（貨物）で一目で分かり、列車は両方の駅に停まった。

### 貨物を運べた（貨物の駅）

[lines_overview.png](2026-12-02_freight-station-screens/lines_overview.png)（炭鉱の脇の貨物の駅）。石炭（炭鉱 → 発電所）と木材（植林地 → 製材所）の 2 本の線路に、機関車 + 石炭の貨車 2 / 長物用の貨車 2 を走らせた。駅は産業から 2 タイル以内、積む駅と降ろす駅は別。

- 7 分（速さ 16）の実行: 20 秒ごとの読み（`get_transported_goods`・`get_revenue` の今月）で、石炭は 10〜60 個・34〜202$、木材は 20〜50 個・107〜267$ が、積んで降ろすたびに出た。月が替わる所で 0 に戻る。財務の窓（[lines_finances.png](2026-12-02_freight-station-screens/lines_finances.png) は 3 分の別の実行）は、貨物の運送実績 110・収入 490.63$。7 分の実行の終わりの財務は、貨物の運送実績 700・収入 3,133.68$（旅客・郵便は 0）。会社は「破産」と出ている（地図を作るときの建設費が資金を超えているためで、車両の収支とは別。[#250 の記録](2026-12-02_loco-wagons.md)と同じ）。
- 積んだ絵: [lines_loaded_1_105_150.png](2026-12-02_freight-station-screens/lines_loaded_1_105_150.png)（石炭）、[lines_loaded_0_105_136.png](2026-12-02_freight-station-screens/lines_loaded_0_105_136.png)（丸太。貨物の駅の脇、植林地の前）。

### 郵便を運べた（旅客の駅）

街 2 つの間を、機関車 + 郵便車 + 付随車が往復（6 分、速さ 16）。[mail_finances.png](2026-12-02_freight-station-screens/mail_finances.png): 今年度の運送実績は旅客 4・郵便 4、収入は旅客 10.44$・郵便 12.08$（前年度は旅客 28・郵便 14）。郵便の収入が出たので、旅客の駅の `enables_post` が効いていると見る（`enables_post` を外した駅との比べは取っていない。推論）。量は街 2 つの小さな需要なので少ない。

## 注意

- 石炭の線路で読みが 0 のままになる件（[#286](https://github.com/128-bit-net/pak256/issues/286)）は、この実行では再現しなかった（石炭 2 回の実行とも運んだ。月が替わる所の 0 は、月の集計が戻るだけ）。#250 の実行との違いは、駅が貨物の駅であることと、産業の生産量を固定しなかったこと（`0050` で置いた）。
- 絵の確認でユーザーが見る点: 倉庫の大きさと屋根の色、木箱の置き方、旅客の駅との見分け。

## 確かめていないこと

- 雪の気候・夜・左側通行・本家 125.0.1。
- 1 つの貨物の駅で積んで満載まで待たせる形（積む駅と降ろす駅は別にした）。
- 貨物の駅を 1 タイルだけ置いた形（向き 6・7）と、端の向き（2〜5）のゲーム画面（絵のシートは `draw_stops.py` の出力のとおり。シートの位置は検査 `tools/test_stations.py` で見ている）。
- 郵便を貨物の駅で積み降ろせないこと（`enables_post` が無い駅に郵便車が停まって積まない動き）。
- 絵は仮。見た目の判断と、郵便の割り当て（旅客の駅が郵便を扱う）はユーザーの確認待ち。
