# 地面の描き方

地面一式（`objects/ground/`）の決め事。256px のタイルで、本体（OTRP）が地面をどう読むかをまとめた。[#5](https://github.com/128-bit-net/pak256/issues/5) で描いた。絵は仮（数式で描いた物）で、見た目は後から描き直す。

地面の決まり（タイルの寸法、物ごとの番号と並び、つなぎ目、本体の動き）は、[サイトの地面](https://128-bit-net.github.io/pak256/spec/ground)（元は [site/spec/ground.md](../site/spec/ground.md)）が本体。ここには pak256 の作り方と描いた中身を残す。経緯と確かめたことは [記録](records/2026-12-01_spec-tree-ground.md)。

本体の読み方は `simutrans/descriptor/ground_desc.cc`・`simutrans/boden/grund.cc`、並べ方の見本は、作業場の参照用の pak128（リポジトリの外。`landscape/grounds`）で確かめた。pak128 の絵は写していない（並べ方の決まりだけを読んだ）。

## 置き場と作り方

| 場所 | 中身 |
|---|---|
| `objects/ground/Outside/` | 地図の外のタイル 1 枚だけ。本体は `ground.Outside.pak` というファイルを先に探してタイルの幅を決めるので、別のフォルダにしてある（フォルダ名の大文字小文字もそのまま pak の名前になる） |
| `objects/ground/temperate/` | それ以外の地面。`draw_ground.py`（元・MIT）が絵（PNG のシート）と dat を書き出す。書き出した物もコミットしてある |

作り直すとき: `python -X utf8 objects/ground/temperate/draw_ground.py`（Pillow だけで動く。十数秒）。組むのは `python -X utf8 tools/build.py`。

## タイルの寸法

サイトの「地面」の「大きさと基準点」。`tile_height = 8` はこのリポジトリの `config/simuconf.tab`（[config.md](config.md)）に入っている。

## 枠の線（印・格子の線・カーソル）

決まりはサイトの「地面」の「印と格子の線」。`Marker`・`Borders` と GUI のカーソル（[gui.md](gui.md)）の枠は、`draw_ground.py` の `edge_pixels` で描く（[#112](https://github.com/128-bit-net/pak256/issues/112)）。`tools/test_frames.py` が地面の縁との一致を確かめる。

## 物ごとの決め事

物の名前と番号の並びは、サイトの「地面」の「絵」。pak256 の描き方は次のとおり。

| Name | pak256 の絵 |
|---|---|
| `ClimateTexture` | 7 気候を気候ごとの式で描き分けた（[#101](https://github.com/128-bit-net/pak256/issues/101)）: 砂漠は砂丘のさざ波と小石、熱帯は濃い茂みと若葉、地中海は乾いた草と赤茶の土・石灰岩、温帯は草、ツンドラはこけと地衣類・湿った土・残雪、岩は割れ目のある岩盤、雪は吹きだまりの青い影（模様全体の明るさは `SNOW_LEVEL` = 0.92。光の当たる坂の面が真っ白にならないように抑えた。[#233](https://github.com/128-bit-net/pak256/issues/233)） |
| `LightTexture` | 平らが 134。光の当たる面は 1 段 152・2 段 160（`LIT`）、陰の面は 108・90（`SHADE_STEP`）。斜面は升を南西-北東の線で 2 面に分けて塗る。丘と凹みの奥と手前の角（3・27・6・54・13・37・26・74）だけは中央の縦の線で左右に分ける（[#232](https://github.com/128-bit-net/pak256/issues/232)・[#233](https://github.com/128-bit-net/pak256/issues/233)）。角の分け方と雪の面が真っ白にならないことは `tools/test_ground.py` が確かめる。特別な色（`0x6B6B6B` など）に当たる値は 1 ずらす |
| `SlopeTrans` | 回転 0 の絵の四隅は `draw_ground.py` の `SLOPE_TRANS_CORNERS` |
| `Water` | 深さ 0〜5 の行に 8 コマ |
| `Slopes`・`Basement` | 128・64 の周期の模様 |

`SlopeTrans` の境は、pak256 の絵では縁に小さな丸い突起が並ぶ。

`Shore`（本体が重ねる海岸の絵）は作らなかった。

川は地面でなく水の道なので、`objects/river/` にある（[config.md](config.md) の「川」）。地面の形と画素の置き方は `draw_ground.py` の関数を使う。

## 確かめたこと

[2026-12-01 の記録](records/2026-12-01_spec-tree-ground.md) の「地面の確かめ（これまで）」。

## 絵を足す・直すとき

- 地面の決まりを変えるときは、進捗管理から AMI の進捗管理へ知らせる（AMI の `check_ground_mask.py` が同じ決まりを持っている）。
- 壁と柵は、地面の高さ 0 の菱形に合わせて描く。本体が段の分だけ上に動かす。
- 絵の色は RGBA で、透明は α = 0。`0xE7FFFF` と、makeobj が特別な色にする物（`tools/specialcolors.py` の `SPECIAL`）は使わない。
- 斜め格子の周期: ClimateTexture と Water は、`(128,64)` ずらしても `(128,-64)` ずらしても同じ模様になるように描く（隣のタイルとつなげるため）。`draw_ground.py` の `lattice()` と `vnoise()` がその座標。ClimateTexture は `tools/test_ground.py` が、コミットしてある PNG で確かめる（Water は菱形で、ずらした先が重ならないので対象外）。
