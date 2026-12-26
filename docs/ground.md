# 地面の描き方

地面一式（`objects/ground/`）の決め事。256px のタイルで、本体（OTRP）が地面をどう読むかをまとめた。[#5](https://github.com/128-bit-net/pak256/issues/5) で描いた。気候・水・壁の絵は、選ばれた案の写実的な絵（[#911](https://github.com/128-bit-net/pak256/issues/911)。[案](records/2026-12-22_ground-river-ideas.md)・[描き直しの記録](records/2026-12-22_ground-river-redraw.md)）。

地面の決まり（タイルの寸法、物ごとの番号と並び、つなぎ目、本体の動き）は、[サイトの地面](https://128-bit-net.github.io/pak256/spec/ground)（元は [site/spec/ground.md](../site/spec/ground.md)）が本体。ここには pak256 の作り方と描いた中身を残す。経緯と確かめたことは [記録](records/2026-12-01_spec-tree-ground.md)。

本体の読み方は `simutrans/descriptor/ground_desc.cc`・`simutrans/boden/grund.cc`、並べ方の見本は、作業場の参照用の pak128（リポジトリの外。`landscape/grounds`）で確かめた。pak128 の絵は写していない（並べ方の決まりだけを読んだ）。

## 置き場と作り方

| 場所 | 中身 |
|---|---|
| `objects/ground/Outside/` | 地図の外のタイル 1 枚だけ。本体は `ground.Outside.pak` というファイルを先に探してタイルの幅を決めるので、別のフォルダにしてある（フォルダ名の大文字小文字もそのまま pak の名前になる） |
| `objects/ground/temperate/` | それ以外の地面。`draw_ground.py`（元・MIT）が絵（PNG のシート）と dat を書き出す。気候・水・壁の模様は `ground_art.py`、周期つきの面と光の部品は `ground_field.py`。書き出した物もコミットしてある |
| `objects/ground/temperate/blender/` | 温帯の草の元の絵（`grass_base.png`）と、それを Blender で描く `render_grass.py`・`grass.py`。柵（`fences.png`）を Blender で描く `render_fence.py`・`fence.py` |

作り直すとき: `python -X utf8 objects/ground/temperate/draw_ground.py`（numpy と Pillow。十数秒）。組むのは `python -X utf8 tools/build.py`。

- 草の房の形を直すときだけ、先に `python -X utf8 objects/ground/temperate/blender/render_grass.py`（Blender。クラウドの CPU で約 1 分）を流す。色と濃淡は `ground_art.py` の `GRASS`・`GRASS_CONTRAST` で決まり、Blender は要らない。
- 柵の絵（`fences.png`）は `python -X utf8 objects/ground/temperate/blender/render_fence.py`（Blender。約 30 秒）が描く。`draw_ground.py` は `fences.dat` だけを書く。
- 数式の絵は CI の `redraw` が描き直して、画素が同じことを確かめる。草の元の絵と柵は Blender の組（`redraw_check.py --blender`）。
- 川（`objects/river/draw_river.py`）も同じ部品を使う。水の波か雪の模様を直したら、川も描き直す。

## タイルの寸法

サイトの「地面」の「大きさと基準点」。`tile_height = 8` はこのリポジトリの `config/simuconf.tab`（[config.md](config.md)）に入っている。

## 枠の線（印・格子の線・カーソル）

決まりはサイトの「地面」の「印と格子の線」。`Marker`・`Borders` と GUI のカーソル（[gui.md](gui.md)）の枠は、`draw_ground.py` の `edge_pixels` で描く（[#112](https://github.com/128-bit-net/pak256/issues/112)）。`tools/test_frames.py` が地面の縁との一致と色を確かめる。

帯の色は、印が外の端から明るい線・橙・暗い縁の 3 行（`MARKER_COLORS`。雪の上でも草の上でも読める。外を暗くした順は、隣の升の印と合わさると暗い筋が真ん中に来て沈んで見えた）、格子の線が下の地面の透ける灰色の 2 行（`BORDER_COLORS`。半透明の色は本体が粗く丸めるので、丸めても灰色が残る値。外の暗い行は夜の地面の上で、内の明るい行は地下の表示の黒い背景で見える。[#970](https://github.com/128-bit-net/pak256/issues/970)）。

半透明の画素は、色が赤 3・緑 4・青 3 ビットに丸まる（本家 Simutrans の `descriptor/writer/image_writer.cc` の `pixrgb_to_pixval`。上の段を残して下は切り捨て）。暗い (24,26,30) は (0,16,0) の緑になり、地下の表示の黒い背景ではほとんど見えない。半透明の色は、赤と青が 32 の倍数、緑が 16 の倍数の値で選ぶ。描くときの色の作り直しは `display/simgraph16.cc`（夜の係数もここで掛かる）。

## 物ごとの決め事

物の名前と番号の並びは、サイトの「地面」の「絵」。pak256 の描き方は次のとおり。

| Name | pak256 の絵 |
|---|---|
| `ClimateTexture` | 高さのある面を作り、太陽（画面の左）の光と影を付けて描く。砂漠は風の波、熱帯は丸い株の茂み、地中海は枯れ草（房は温帯と同じ絵）と赤茶の土と石のかけら、温帯は草の房（Blender）、ツンドラは低いこけと灰色の地衣類にこけの緑と枯れ草色の色むら、岩は砕けた石、雪は風が削った浅い段。平均の色は `ground_art.py` の `SAND`・`TROPIC` など。砂漠と雪は、光の当たる坂の面が真っ白にならない明るさに抑えた（[#233](https://github.com/128-bit-net/pak256/issues/233)）。波長 40px より長いむらは弱める（タイルごとに同じ染みが並んで見えるため） |
| `LightTexture` | 平らが 134。光の当たる面は 1 段 152・2 段 160（`LIT`）、陰の面は 116・102（`SHADE`。108・90 は升ごとの貼り合わせに見えた、[#1354](https://github.com/128-bit-net/pak256/issues/1354)・[記録](records/2026-12-26_slope-light-ideas.md)）。一方の面に続く坂は 1 つの明るさ。丘と凹みの奥と手前の角（3・27・6・54・13・37・26・74）は中央の縦の線で左右に分け（[#232](https://github.com/128-bit-net/pak256/issues/232)・[#233](https://github.com/128-bit-net/pak256/issues/233)）、線の左右 28px ずつはなだらかに混ぜる（`RIDGE`）。1 隅だけ違う升などは、平らな側の隅へ向けて平らの明るさへ半分まで近づける（`FADE`。152 の面も、この升では一部が暗くなる）。本体は各色を 5 ビット（8 の倍数へ切り捨て）で読むので、途中の明るさは隣り合う 2 刻みの点で混ぜる。角の分け方と雪の面が真っ白にならないことは `tools/test_ground.py` が確かめる。特別な色（`0x6B6B6B` など）に当たる値は 1 ずらす |
| `SlopeTrans` | 回転 0 の絵の四隅は `draw_ground.py` の `SLOPE_TRANS_CORNERS`。境は、大きさの違う雑音を重ねた葉先のような細かいぎざぎざ（`SLOPE_OCTAVES`。[#970](https://github.com/128-bit-net/pak256/issues/970)） |
| `ShoreTrans` | ゆるくうねる岸（`SHORE_OCTAVES`。乱れを大きくすると草や雪の小さい島が水に残るので抑える）と、その外の薄い浅瀬（`SHORE_SHALLOWS`）。浅瀬を 2 段にすると、明るい地面（雪・砂漠）で灰色の縁に見えたので 1 段にした。内側の形は絵ごとに変え、縁の形は共通。四隅とも水の 11 番は浅瀬を持たない（[#1021](https://github.com/128-bit-net/pak256/issues/1021)） |
| `Water` | 深さ 0〜5 の行に 8 コマ。波長 8〜24px の波を重ね、波の背に空が映る。波の数は斜め格子の整数、動きは 8 コマで整数回なので、周期も最後 → 最初のコマもつながる |
| `Slopes` | 岩の混じった土の崖。模様は横 128px・縦 32px（1 段）の周期 |
| `Basement` | コンクリートの擁壁。横 32px ごと・縦 16px ごとに継ぎ目。周期は `Slopes` と同じ |
| `Fence` | 0〜2 番（自然）は木の柵（柱 4.4m おきと横板 2 段、約 2.6m）、3〜5 番（建物）は石の低い壁と鉄の手すり（約 2.8m）。低くしてあるのは、家の 1 階より高く見えないように（[#941](https://github.com/128-bit-net/pak256/issues/941)）。隣の升の分まで続けて描いてから升の列で切るので、つなぎ目が合う |

壁の明るさは建物の光に合わせ、奥の壁（左下を向く）が日なた、左の壁（右下を向く）が日陰（0.78 倍）。壁の上の縁に陰は付けない（2 段を超える壁は本体が 2 段の絵を積むので、途中に線が出る）。

柵は、左か奥の隣の地面が低い升に本体が出す（道がその辺を越える所には出ない）。本体は柵を**地面より先に**描く（`boden/grund.cc` の `grund_t::display_boden`）ので、升の菱形の中に入った画素は地面の絵に隠れる。柵は升の辺の外（画面の上の側）に立てて描く（`fence.py` の `WOOD_IN`・`STONE_IN`。#941 のゲームの画面で確かめた、2026-12-23）。3〜5 番になるのは、柵の立つ升が建物の升（`fundament`）のとき。隣り合う升でも、草地と建物では柵の種類が替わる（OTRP の `boden/grund.cc` の `calc_back_image`・`display_boden`）。

絵を 5 ビットに丸めたときに段の縞が出ないように、どの模様も細かい点に散らしてから整数にする（`ground_field.py` の `to_bytes`）。

`SlopeTrans`・`ShoreTrans` は本体が回して（2 段の坂では裏返しても）使うので、縁の乱れは 4 辺とも同じ形で、辺の中央で対称にする（`draw_ground.py` の `_edge_value`）。そうしないと、隣のタイルと境がつながらない。隅では乱れを 0 にする。

`Shore`（本体が重ねる海岸の絵）は作らない。波打ち際の砂や小石の帯を `Shore` で試した（[#1021](https://github.com/128-bit-net/pak256/issues/1021)）が、本体は `Shore` を**坂の形だけ**で選び（雪かどうかは別）、水がどの隅に出るかは見ない（`boden/grund.cc` の `grund_t::display_boden`）。自然の地図では `Shore` を重ねる升の 1 割ほどで坂の低い隅と水の隅が食い違い、帯が水から離れて陸に乗った。平らな水際の升には重ねない。数と数え方は [記録](records/2026-12-23_shore-band.md)。

川は地面でなく水の道なので、`objects/river/` にある（[config.md](config.md) の「川」）。地面の形と画素の置き方は `draw_ground.py` の関数を使う。

## 確かめたこと

[2026-12-01 の記録](records/2026-12-01_spec-tree-ground.md) の「地面の確かめ（これまで）」。

## 絵を足す・直すとき

- 地面の決まりを変えるときは、進捗管理から AMI の進捗管理へ知らせる（AMI の `check_ground_mask.py` が同じ決まりを持っている）。
- 壁と柵は、地面の高さ 0 の菱形に合わせて描く。本体が段の分だけ上に動かす。
- 絵の色は RGBA で、透明は α = 0。`0xE7FFFF` と、makeobj が特別な色にする物（`tools/specialcolors.py` の `SPECIAL`）は使わない。
- 斜め格子の周期: ClimateTexture と Water は、`(128,64)` ずらしても `(128,-64)` ずらしても同じ模様になるように描く（隣のタイルとつなげるため）。`ground_field.py` の輪（256 × 128）の上で作ると、必ず合う。`tools/test_ground.py` が、ClimateTexture はコミットしてある PNG と元の色で、Water は菱形に切る前の模様と、並べた境の差で確かめる。
