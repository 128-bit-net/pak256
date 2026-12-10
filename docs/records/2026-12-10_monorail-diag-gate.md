# 高架のモノレールの斜めの門を直す（#333、判断 246）

## 原因

- 2026-12-08 の決定の後、[#391](https://github.com/128-bit-net/pak256/pull/391) の時点では、斜めのタイルは AMI の置き方（タイルの中央に、桁に直交する門を 1 つ。脚の内 8.0）で正しく写っていた（[12-08 の記録](./2026-12-08_monorail-gate.md)の斜めの見本）。
- [#440](https://github.com/128-bit-net/pak256/pull/440) の「辺ごとに 1 つ」の差し替え（判断 175。曲がり・丁字・十字が対象）は、辺を 2 つ持つタイルすべてに当たる。斜めのタイルもこれに入り、V 字の 2 つの門になった。
- AMI のシートは、90 度の曲がりと斜めが同じコマ（`image[sw]` と `diagonal[sw]` が同じ参照）なので、曲がりを辺ごとにすると斜めも同じ絵になる。#440 の本文は、斜めを画面で未確認としていた。

## 直し方

- 曲がりのコマを列 5〜8 に分けた。中身は直す前の絵と同じ画素（`ami_way.paste_corner_cells`）。dat の `image[sw]`・`nw`・`ne`・`se` は列 5〜8 を指す（`ami_way_hooks.corner_cells`）。
- 斜めのコマ（列 0〜3）は差し替えを通さず、AMI の中央の直交の門にする（`ami_way_hooks.straight_diagonal`）。新しい寸法の値は無い。
- 描くときは、辺ごとの斜めのコマだけを先に描いて、曲がりのコマの元にする。

## 確かめたこと

- シートのコマの比較: 変わったのは斜め（2 行・6 行の 0〜3 列）と、新しい曲がりのコマ（同じ行の 5〜8 列）だけ。曲がりのコマは、直す前の斜めのコマと画素が一致する。
- ゲーム（`sim-WinGDI64-OTRPv64.exe`、`flat_512_left_v64`、右側通行）の前後で、曲がり・丁字・十字・行き止まりと直線の画面は、温暖・雪とも画素が一致する。
- `python -X utf8 -m unittest tools.test_ami_way tools.test_stations`: 108 件が通る。

撮り方は [shoot.py](./2026-12-10_monorail-diag-gate-screens/shoot.py)。直す前の pak は、直す前のシートで組んだ。

## 見本

斜めの区間（画面で縦・横）:

![斜め 温暖](./2026-12-10_monorail-diag-gate-screens/diag_warm.png)
![斜め 雪](./2026-12-10_monorail-diag-gate-screens/diag_snow.png)

直線とのつなぎ:

![つなぎ 温暖](./2026-12-10_monorail-diag-gate-screens/join_warm.png)
![つなぎ 雪](./2026-12-10_monorail-diag-gate-screens/join_snow.png)

変わらない所（曲がり・丁字・十字・行き止まり）:

![変わらない所 温暖](./2026-12-10_monorail-diag-gate-screens/unchanged_warm.png)
![変わらない所 雪](./2026-12-10_monorail-diag-gate-screens/unchanged_snow.png)

## 未確認

- 左側通行、本家の Simutrans、保存して読み込み直した後。
