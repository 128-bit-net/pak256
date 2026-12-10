# 2026-12-10 踏切の縁石・外側線がレールを横切る（#467）

対象: [#467](https://github.com/128-bit-net/pak256/issues/467)（親 #433）。線路 × 道路の踏切で、道路の縁石（街）・外側線（街どうし）がレールを横切っていた。[見本と案](https://github.com/128-bit-net/pak256/issues/467#issuecomment-7579425129)を出し、ユーザーが「案 1 踏板の位置を合わせる」と決めた（判断 242）。決まりは規格 `site/spec/rail.md` の「踏切」の表が本体。

## 原因

AMI（`7c1da2e8`）は道路の絵を `ROAD_CY`、地面と線路を `GROUND_CY` に描き、256px では道路の絵が画面で 2px 下になる。踏板とその切る範囲は地面の位置にあるので、画面の手前の端で踏板が舗装の端の線に約 2px 届かなかった。「舗装の端で切る」決まり（#436）そのものが原因ではない。

## 直し方

`tools/ami_way_blender.py` の `trim_deck` で、切る範囲の**手前の端だけ**を `ROAD_CY − GROUND_CY` の分伸ばす。規格の値は変えていない。描き直して絵が変わったのは、線路 × 街の道路と線路 × 街どうしの道路の 2 つ（手前の端の周りだけ。シートの違う画素は、街 490・街どうし 458）。

範囲の全体を手前へ寄せる形を先に試したが、奥の端が引っ込み、奥の縁石・外側線がレールの上に出たので採らなかった。

## 見本（左が前、右が後）

検証環境 `addon_check` の OTRP v64（`sim-WinGDI64-OTRPv64.exe`、SHA256 `d2f1c2114088415f0e4dfddd565ad42238d86a247dd16511127ad81ae0c599cf`）、`flat_512_left_v64`、右側通行、AMI の pak を除いた自前の pak と自前のインフラ。撮り方は [shoot.py](2026-12-10_crossing-lines-screens/shoot.py)。

- 開いた踏切: ![](2026-12-10_crossing-lines-screens/open_warm.png) ![](2026-12-10_crossing-lines-screens/open_snow.png)
- 手前の端の拡大: ![](2026-12-10_crossing-lines-screens/zoom_warm.png) ![](2026-12-10_crossing-lines-screens/zoom_snow.png)
- 閉じた踏切と列車: ![](2026-12-10_crossing-lines-screens/closed_warm.png) ![](2026-12-10_crossing-lines-screens/closed_snow.png)

直す前の案の見本（画素を合成した物）は `467_*.png`。

## 残ること

- 踏板（線路の中心から ±1.8m）の外、道床の肩（±2.4m）の上には、縁石・外側線が両端で残る（案 2・3 は採らなかった）。

## 確かめていないこと

- 道路の車両が踏板を通る所。
- 拡大率を変えた表示。
- 閉じた絵は、列車が踏切を覆うので、レールと線の重なりは開いた絵で確かめた。
