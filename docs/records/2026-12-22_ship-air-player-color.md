# 船 4 隻と飛行機 12 機の会社の色（#822）

[#822](https://github.com/128-bit-net/pak256/issues/822)（親 [#809](https://github.com/128-bit-net/pak256/issues/809)）。船と飛行機に会社の色を入れた。

決めたこと（ユーザーの選択、2026-12-22）: 船 = 案 A「船体の側面」（船体 = 色1、煙突 = 色2）。飛行機 = 案 A「尾翼と細い帯」（垂直尾翼と胴の細い帯 = 色1）。見本の会社の色は、近似の色相でなく本体の `special_pal`（OTRP の `display/simgraph16.cc`）の値: 青+黄（既定。0 番と 3 番）・赤+灰（16 番と 1 番）・緑+橙（17 番と 19 番）。

## 作り

- 船体は曲面で、面ごとの段（`player_paint`）では前の面と側面の境が段差になるので、画素ごとに段を決める `common.player_zone` を足した。法線の向き（船首側が明るく、船尾側が暗い。係数 0.7）と高さ（喫水線より上だけ）で段を引く。煙突は画面の向きの法線で縦の帯 2〜3 本にした（ぎざぎざの段差にしない）。
- 舷窓・ホース穴・窓は `player_keep`（マスクの値 255）で保つ。縮めるとき、保つ割合に応じて会社の色と窓の暗い色を混ぜるので、点は丸くなる（`playercolor.KEEP_COLOR`）。
- 会社の色の下は灰（`UNDER`）。縁に混ざる色が目立たない。
- 飛行機は、帯を持つ機は既存の `stripe` の面、持たない機（`airliner`・`airliner_dc3`・`airliner_a300`・`airliner_large`・`airliner_a350`）は胴の材質に高さと前後の範囲で帯を足した（`company_fus_band`。大型機は帯が機首の手前で終わる）。尾翼の線・前縁の暗い線は 1 段下（`_marks_down`）。脚は描かない（#805 のまま）。
- 同じ会社の色でも機は形で見分ける（胴の太さ・翼・エンジンの数と付き方・尾翼の形。下の図）。

## 図

旅客船（会社の色 3 組 × 8 方向。向きは s・w・sw・se / n・e・ne・nw）。

![](2026-12-22_ship-air-player-color-screens/ferry.jpg)

大型客船。

![](2026-12-22_ship-air-player-color-screens/liner.jpg)

飛行機 12 機を同じ会社の色で並べた図（向き sw。実寸の比）。

![](2026-12-22_ship-air-player-color-screens/air_all12.jpg)

ジェット機（3 組 × 8 方向）。

![](2026-12-22_ship-air-player-color-screens/airliner_jet.jpg)

## 確かめたこと

- 色1 の画素は船 4 隻・飛行機 12 機の 8 方向すべてにある。色2（煙突）は船 4 隻の 8 方向すべてにある（`test_vehicle_ship.py`）。
- 既存の絵の描き直しに差は出ない（`player_zone`・`player_keep` は指定した材質にだけ効く）。
