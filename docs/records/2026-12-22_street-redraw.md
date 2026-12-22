# 街の車と歩行者の絵の差し替え（2026-12-22、#939）

[#939](https://github.com/128-bit-net/pak256/issues/939)（親 [#812](https://github.com/128-bit-net/pak256/issues/812)）で、街の車 3 種と歩行者 3 人の仮の絵を、[案の記録](2026-12-22_street-ideas.md)の案 B の絵に差し替えた。

## 決めたこと（見本）

- **セダンの色は緑の中間**（車体 (112,182,118)、泥よけ (50,104,64)、屋根は白）。水色は会社の色の青と紛れる。ミントは等倍で水色寄りに見え、若草は黄緑が強くて街で浮く。
- **歩行者の頭の幅は、大人 4px・子ども 5px。** 大人は漫画風が弱まり向きも読める。子どもを 4px にすると、帽子が後ろ向きで金髪に見えやすい。
- 子どもの正面（`se`）は、帽子のつばを 1 行上げて、目の高さの肌を見せた。
- 正面と背面は頭が半画素左に寄るが、等倍では分からないのでそのまま。

![セダンの色の見本](2026-12-22_street-redraw/sample_sedan_colors.png)

![歩行者の頭の幅の見本](2026-12-22_street-redraw/sample_people_head.png)

## 作り

- 車: `objects/citycar/citycars/blender/`（形と色は `street_car.py`、描くのは `render_citycars.py`）。表は `draw_citycars.py`。前照灯・尾灯・窓は材質 `lamp`・`tail`・`glass` に分けてある（夜に光らせるのは別の issue）。
- 歩行者: `draw_pedestrians.py` の点の絵（`FIGURES`）。Pillow だけで動く。
- 車の位置の検査（`tools/test_citycars.py`）の許す幅を ±2px から ±3px にした。丸い屋根・泥よけ・後ろの予備の車輪が、決まりの箱の角より最大 2.7px 内側になる。

## 前後

![車の前後](2026-12-22_street-redraw/before_after_cars.png)

![歩行者の前後](2026-12-22_street-redraw/before_after_people.png)

## ゲームの画面

OTRP v64、`flat_1024_left_3` の写しを右側通行に切り替え、夏に撮った（[shoot.py](2026-12-22_street-redraw/shoot.py)）。

![車](2026-12-22_street-redraw/game_cars.png)

![街と縮小表示](2026-12-22_street-redraw/game_town.png)

![歩行者](2026-12-22_street-redraw/game_people.png)

## 歩く動きの試し

今回の差し替えには入れない（歩行者は止まった絵のまま）。コマは [walk_frames.py](2026-12-22_street-redraw/walk_frames.py)（男性の 4 コマ × 5 つの見え方）に残した。

- 作り: 脚と手の行だけを差し替えた 4 コマ。試しの pak は、同じ絵に `steps_per_frame` 4・6・10 を付けた 3 人分を `image[向き][コマ]` で組んだ（`build/` の外で組み、リポジトリの dat は変えていない）。
- ゲームで確かめられたこと: 本体はコマを順に切り替え、脚が交互に出る（下の画像。1 人を、ゲームを止めては少しずつ進めて撮った）。
- 確かめられていないこと: 動きの見え方と足の滑り。撮影の間隔が歩く速さより長く、最小化した窓は録画できないため。
- 計算の目安: side のコマで接地した足が 1 コマに約 2.5 画素ぶん後ろへ動くので、`steps_per_frame` は 4〜5 が滑りにくいはず（1 歩分は画面の約 0.56 画素と見積もった）。
- 別にするときに残る作業: 女性と子供のコマ、`draw_pedestrians.py` のシートと表、テストと文書（[docs/pedestrians.md](../pedestrians.md)・仕様の頁）の「止まった絵」の記述、動く画面を録って見ること。

![歩く動きの試し。同じ 1 人を順に切り抜いた物](2026-12-22_street-redraw/walk_trial.png)
