# 2026-12-10 踏切の踏板の側面を描かない（#447）

対象: [#447](https://github.com/128-bit-net/pak256/issues/447)（親 #433）。線路 × 道路の踏切の踏板が厚い箱に見え、側面が路面の上に出ていた。[見本と案](https://github.com/128-bit-net/pak256/issues/447#issuecomment-7575967457)を出し、ユーザーが「側面を描かない」と決めた（判断 225）。決まりは規格 `site/spec/rail.md` の「踏切」の表が本体。

## 原因

AMI の `sheetlib/crossing.py`（`7c1da2e8`）の `_deck` は、踏板の下の端を固定の値（描く単位で -0.3）にして、上の端をレールの頭にする。pak256 はレールの頭を地面の高さに下げるので、箱の全体（約 1.39m）が路面より下の位置になり、その側面が道路の絵の上に描かれた。等倍のシートで、前後の差が出る縦の幅は約 9px。

## 直し方

`tools/ami_way_blender.py` の `trim_deck` で、踏板の下の端を上の面の直下（`PANEL_SKIN`、約 1mm）まで上げる。踏板の部品が見つからないときは描くときに止まる。描き直して絵が変わったのは、線路 × 街の道路と線路 × 街どうしの道路の 2 つ。運河の踏切（跳ね橋）は踏板を持たない。

## 端が線路と途切れて見えた件（判断 226）

側面を描かない最初の版は、ユーザーが「手前の線路と途切れて見える」と承認しなかった。AMI の `_deck` は、レールの基準面を画面で下げる分、形を地面の上で手前（南北の線路は東、東西の線路は南の側）へ約 0.31 単位（約 0.8m）動かす。`trim_deck` は舗装の端で切る範囲を動かしていなかったので、手前の端が約 0.8m 足りず、奥の端が約 0.8m はみ出していた。側面があったときは箱の端の面が隙間を隠していた。切る範囲を同じだけ動かした。

レールの頭だけをタイルの端まで延ばす案も描いたが、踏切のレールの色が線路のレールより白く、道路の外の線路に白い線が出たので採らなかった。道路の縁の線（街の道路は縁石、街どうしは外側線）は、レールを横切ったまま残る。

![](2026-12-10_crossing-plank-screens/ends_warm.png) ![](2026-12-10_crossing-plank-screens/ends_snow.png)

## 見本（左が前、右が後）

前は 9c3160b のシートから組んだ pak。検証環境 `addon_check` の OTRP v64、`flat_512_left_v64`、右側通行、AMI の pak を除いた自前の pak だけ。2 倍に拡大（`zoom_*` は 8 倍）。

- 開いた踏切（道路が南北・東西）: ![](2026-12-10_crossing-plank-screens/open_city_warm.png) ![](2026-12-10_crossing-plank-screens/open_inter_warm.png) ![](2026-12-10_crossing-plank-screens/open_city_snow.png) ![](2026-12-10_crossing-plank-screens/open_inter_snow.png)
- 閉じた踏切と、列車が通る所（道路が南北）: ![](2026-12-10_crossing-plank-screens/train_warm.png) ![](2026-12-10_crossing-plank-screens/train_snow.png)
- 拡大: ![](2026-12-10_crossing-plank-screens/zoom_warm.png) ![](2026-12-10_crossing-plank-screens/zoom_snow.png)

## 確かめていないこと

- 道路が東西の踏切の、閉じた絵と列車の重なり。
- 道路の車両が踏板を通る所。
- 拡大率を変えた表示。
