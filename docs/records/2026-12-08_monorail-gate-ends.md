# 高架のモノレールの門を直線の両端に置き、雪の梁を白くした

[#333](https://github.com/128-bit-net/pak256/issues/333) の続き。自前のインフラを描く AMI の道具の版（`infra/ami.env`）を `c722c7f1` から `746cf6b3` に上げ、`infra/monorail/pak256_monorail_track_elev/` を描き直した。配布の zip には入れていない。

## 版を上げただけの差

版だけを上げて、`infra/` の 20 物を全部描いた。dat と PNG は、20 物とも 1 バイトも変わらない。差の出た所が無いので、版の差の見本は無い。

間に入る AMI の変更と、pak256 への関わりは次のとおり。

| AMI の変更 | pak256 への関わり |
|---|---|
| 車庫の床が描く大きさの way を読める（PR 545） | 床の抜き形を 5 つの値で渡す今の呼び方は、前と同じ結果 |
| 路面表示のアイコン・置き方の画像（PR 547・551） | 使っていない |
| 描く順の `render_after.py`（PR 554） | `ami_way.py` は 1 物ずつ描くので関わらない。下の項を参照 |
| 直線の門を両端に置くキー `mono_gate_ends`（PR 556） | 今回使う |

`tools/build_ami256.py` の「2 回に分けて描く」は残し、説明だけを直した。`build_ami256.py` が組む版（`vendor/ami/build.env`）は今回上げていない。その版には `render_after.py` が無い。上げた版でも、跨座式のトンネルは `render_after.py` の順に無い。

## 変えたこと

- `way.json` の `profile` に `mono_gate_ends` を足した。直線と坂の門が、タイルの両端に 1 つずつになる。前の記録の差し替え（`_gate_frames`・`_gate_geometry`）は `tools/` に入れていないので、外す物は無い。
- 雪の絵の門の梁の上面を白くした（`tools/ami_way_blender.py` の `snow_gate_top`）。AMI の描き分けのキー `snow_skin` に、門の部品の材質の写しを渡し、上を向いた面だけを雪の色にする。

シートで変わったのは、夏は直線 2 コマ・坂 8 コマ・カーソル、雪は門のある全部のコマ。夏の曲がり・斜め・丁字・十字・行き止まりは変わらない。

![コマの前後](2026-12-08_monorail-gate-ends-screens/cells.png)

## ゲームの画面

- 本体: `sim-WinGDI64-OTRPv64.exe`（SHA256 `d2f1c2114088415f0e4dfddd565ad42238d86a247dd16511127ad81ae0c599cf`）。
- 保存データ `flat_512_left_v64` の写し、右側通行、等倍。道路は `pak256_road_inter`。MCP のポートは 47920・47921。
- 撮影は [shoot.py](2026-12-08_monorail-gate-ends-screens/shoot.py)。左が直す前の絵の pak、右が直した後。上が温暖、下が雪の側。

![東西の直線が道路をまたぐ](2026-12-08_monorail-gate-ends-screens/cross_ew.png)

![南北の直線が道路をまたぐ](2026-12-08_monorail-gate-ends-screens/cross_ns.png)

![行き止まりと直線の境](2026-12-08_monorail-gate-ends-screens/dead_end.png)

![直線と斜めの境](2026-12-08_monorail-gate-ends-screens/diag_end.png)

![東西の線の 1 段の坂](2026-12-08_monorail-gate-ends-screens/ridge_ew.png)

![南北の線の 1 段の坂](2026-12-08_monorail-gate-ends-screens/ridge_ns.png)

![2 段の台地とのつなぎ目](2026-12-08_monorail-gate-ends-screens/plateau.png)

見て分かったこと:

- 道路を直角にまたぐ所の門は、舗装の両脇に立った。脚は舗装の上に立たない。
- 行き止まりと直線の境は、行き止まりの中央の門と、隣の直線の端の細い門が近くに 2 つ並ぶ。
- 直線と斜めの境は、直線の端の門が曲がりの門と重なり、直す前より込んで見える。
- 雪の側の坂の下の境は、背中合わせの 2 つの門の片方だけが白く、2 本の筋に見える。坂のタイルは夏の絵になる（桁の上面も同じ所で灰色に変わる）ため。温暖の側は 1 つの太い門に見える。
- 台地の際は、台地に隠れた門の脚が 3px ほど崖の左に出る（直す前の絵には無い）。直線のタイルの端に門を置くことから出る。

![坂の境と台地の際の拡大](2026-12-08_monorail-gate-ends-screens/zoom.png)

## 確かめていないこと

- 2 段の坂の上の絵。
- 曲がりのタイルが下の道路をまたぐ所。
- 車両を走らせた画面（桁は変えていない）。
- 高架のモノレールの駅の絵の門型の柱（今の駅の絵には描いていない）。

## 残り（#333）

- トンネルの口の奥と手前の描き分け（AMI [#546](https://github.com/128na/simutrans-addon-dev/issues/546) を待つ）。
- 線路の東の口の足元の灰色の筋。
- モノレールの西の口の下の縁の点。
- 高架のモノレールの駅の絵の門型の柱。
- 2 段の坂の上の確認。
