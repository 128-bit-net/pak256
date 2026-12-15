# 高架の道路の分岐の切り替わった絵で、壁が枝の口をふさぐ（#557）

## 原因

AMI（固定している版 7c1da2e）の `sheetlib.py` の `_road_sheet` は、分岐の切り替わった絵（`image[nse1]`〜`image[sew2]`）の経路に枝を足すのを、壁を way-object に分ける版（`if wall_sheet:`）でだけ行う。pak256 の高架の道路は壁を絵に焼き込む（`bake_walls`）ので `wall_sheet` が外れ、経路が本線だけになる。枝の側に壁と縁石が立ち、枝の轍がその上に黒く出る。十字の切り替わった絵は経路が初めから 2 本で、開いていた。

[2026-12-09 の確かめ](2026-12-09_ingame-check.md) の 4 場面で差が無かったのは、この症状が出ないことの確認ではない（切り替えの絵を出したかは、記録から分からない）。

## 直し方

`tools/ami_way_blender.py` の `open_switch_mouths` が、`_road_sheet` のソースのその 1 行を書き換えて組み直す（[layout.md](../layout.md) の「AMI の中の差し替え」）。AMI のファイルと版は変えない。

## 確かめたこと

- シートで変わったセルは、T 字の切り替わった絵（奥の絵 4 向き × 1・2、手前の絵は手前が枝になる 2 向き × 1・2、夏と雪）だけ。透明の形は元の T 字と同じになった（`tools/test_ami_way.py` の `SwitchMouthTest`）。
- ゲーム（OTRP v64 の公開版、SHA256 `ed296001d3049fb0fe48a50a6de6cd20d9117b03ef237ce0a0dd90dd5dda893c`、`flat_512_left_v64` を右側通行にして、温暖と降雪、等倍を 2 倍に拡大）で、直す前後を同じ所で撮った。画像は [2026-12-15_elevated-switch-mouth-screens/](2026-12-15_elevated-switch-mouth-screens/)。
  - T 字 4 向きと十字の値 1・2（`tool_set_switch_image`）: `temperate_switch1.png`・`temperate_switch2.png`・`snow_switch1.png`・`snow_switch2.png`。
  - 枝が次の升で曲がる形（自動で切り替わる）: `temperate_natural.png`・`snow_natural.png`。
  - 分岐を通る街の車: `cars.png`。直した後は、車が枝の口を通る（直す前の画像では、車が壁に重なる瞬間は撮れていない）。

切り替わった絵の手前の絵（欄干）は、元の T 字・十字と画素まで同じ。床と壁の透明の形も同じなので、隣の升とのつながりと、車両に欄干が重なる所は、元の T 字と変わらない。

降雪では、元の T 字は雪をよけた 2 つの角が両方丸いが、切り替わった絵は片方の角だけ角張り、値 1 と 2 で入れ替わる（`snow_corners.png`）。今回は変えていない。

引いた: なし（探した語: 切り替え・分岐の絵・雪の角・除雪の角・corner_arcs／場所: pak256 の docs、AMI の docs、両リポジトリの issue）

## 確かめていないこと

- 斜めの道や坂が分岐の隣に来る形と、自分の路線の車両は、撮っていない（上の画素の比べからの判断）。
- AMI 側の同じ分かれ（AMI の道路の高架で `bake_walls` を使う描き分け）。
