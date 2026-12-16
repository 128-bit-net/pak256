# 地面の描画を速くする（2026-12-17）

[#604](https://github.com/128-bit-net/pak256/issues/604)。`objects/ground/temperate/draw_ground.py` を速くした。絵と dat は変えていない。

## 時間のかかっていた所

`cProfile` で測った（測る分の上乗せがあるので、秒は割合を見るためのもの）。直す前は全体 137 秒で、`climate_texture` 51 秒、`lightmap` 41 秒（うち `solve_uv` 31 秒）、`slope_trans` 17 秒、`shore_trans` 14 秒。

`solve_uv` の結果を地面の形ごとに使い回す案（#604 の本文）は、このスクリプトでは効かない。`build_all` は `lightmap` を形ごとに 1 回だけ呼んでいて、同じ形を 2 回解かない（川の描画は同じ形を何枚も描くので [#597](https://github.com/128-bit-net/pak256/pull/597) で効いた）。

## 直したこと

- 雑音の格子の升の 4 隅の乱数を覚える（`_cell_corners`）。
- 気候と水の絵は、色が `lattice` の座標だけで決まるので、同じ座標は 1 回だけ計算する（`by_lattice`。256×256 の画素の中の座標は 1/4）。
- つなぎ目の絵の乱れは、同じ seed の絵で使い回す（`_edge_noise`。`SlopeTrans` の 14 枚）。
- `lightmap` の色は、1 枚の中で明るさごとに 1 回だけ作る。
- `solve_uv` の `min`・`max` の呼び出しを比較に置き換える。

`by_lattice` を通す色の関数は、`x`・`y` を `lattice` の座標を通してだけ使う。それ以外の使い方をすると、周期の絵に化ける（`tools/test_ground.py` の周期の検査では見つからない）。

## 時間

手元（Windows、Python 3.14.6）で、直す前と後を交互に 3 回ずつ、`draw_ground.py` だけを流した。

| | 秒 |
|---|---|
| 直す前 | 36.8・36.1・36.2 |
| 直した後 | 15.6・16.0・11.4 |

書き出した 22 ファイル（`temperate/` 20 と `Outside/` 2）は、前と後でバイトまで同じ。CI の `redraw` の時間は PR に書く。
