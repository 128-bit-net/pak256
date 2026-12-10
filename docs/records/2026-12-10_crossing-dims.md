# 2026-12-10 踏切の寸法を決める（#436）

対象: [#436](https://github.com/128-bit-net/pak256/issues/436)（親 #433）。#408 で入った踏切の値には出どころが無かったので、案と見本を出してユーザーの判断をもらい（[issue のコメント](https://github.com/128-bit-net/pak256/issues/436#issuecomment-7571425432)、[判断 201 の答え](https://github.com/128-bit-net/pak256/issues/436#issuecomment-7572644578)）、規格 `site/spec/rail.md` の「踏切」に表で書いた。値の意味と出どころは規格の表が本体。

## 決まったこと

| 値 | 前 | 後 |
|---|---|---|
| 警報機の柱の高さ（`crossing.post_h`） | 4.2 | 4.2 |
| 標識・灯・背板・遮断機の箱 | AMI の定数の 0.6 倍 | m の値（0.6 倍を小数 2 桁に丸めた値） |
| 踏板が舗装の外へ出る長さ | 0.3 | 0（舗装の端で切る） |
| 踏板の半幅（`crossing.panel_half`） | 1.8 | 1.8 |
| レールの内側の溝（`crossing.flange_w`） | 0.12 | 0.1 |
| 停止線の幅（`crossing.stop_w`） | 0.5 | 0.45 |

描き直して絵が変わったのは、線路 × 街の道路と線路 × 街どうしの道路の 2 つだけ。運河の踏切 3 つは変わらない。

## 見本（前｜後）

前は 6eb3b34 のシートから組んだ pak。OTRP の exe の SHA256 `d2f1c2114088415f0e4dfddd565ad42238d86a247dd16511127ad81ae0c599cf`（検証環境 `addon_check`）、`flat_512_left_v64`、右側通行、ポート 47800、自前の pak だけ。上が道路が南北、下が東西。3 倍に拡大。

- 街の道路・温暖: ![](2026-12-10_crossing-dims-screens/after_city_temperate.png)
- 街の道路・雪: ![](2026-12-10_crossing-dims-screens/after_city_arctic.png)
- 街どうしの道路・温暖: ![](2026-12-10_crossing-dims-screens/after_inter_temperate.png)
- 街どうしの道路・雪: ![](2026-12-10_crossing-dims-screens/after_inter_arctic.png)

違いは小さい（踏板の端が片側約 1.5px 短くなる。溝と停止線の差は 1px 未満）。柱・標識の手前の絵も、m の値を丸めたため数画素から 20 画素ほど変わる。

`city_*.png`・`inter_*.png` は、判断の前に出した案の比較（前・案 A・案 B）。

## 確かめていないこと

- 閉じた踏切と、車両との重なりは撮っていない。
- 実物の寸法は、法令や規格の本文で確かめていない。

## 別に起票した物

踏板が厚い箱に見える（[#447](https://github.com/128-bit-net/pak256/issues/447)）、開いた遮断かんが架線より高い（[#448](https://github.com/128-bit-net/pak256/issues/448)）。
