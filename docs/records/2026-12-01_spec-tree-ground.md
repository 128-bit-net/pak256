# アドオン作者向けの仕様: 木と地面（#209）

木と地面の決まりを、公開のサイト（`site/spec/tree.md`・`ground.md`）へ移した。2026-12-01。構成は [#177 の記録](2026-11-27_spec-common.md)。

## 置き場の分け方

- 木の値の表（`docs/trees.md` の「種類」は `tools/test_trees.py` が読むので、形を変えていない）、気候ごとの割り当て、季節の絵の中身、道具の手順は `docs/` に残した。見出しは変えていない。
- `docs/ground.md` は作り方・描いた中身・直すときの約束を残し、寸法と番号の並びはサイトの「地面」へのリンクにした。
- `docs/standards.md` の 6 章と 7 章の地面の行は、行き先のリンクにした。

## 元の文書の古い記述・食い違い

- **雪の模様の坂の面**（`docs/ground.md` は「坂の明るい面が白く飛ばない明るさに抑えた」だった）: 高さで決まる雪線の台地を撮ると、光の当たる面は (248, 248, 248) の白になった（下の画面の `snowline`）。文書とサイトを「白く飛ぶ」に直した。絵は直していない（#209 の範囲外）。
- **`ClimateTexture` の幅が `Outside` と違うと止まる**（`docs/ground.md`）: 本体は `assert` で見ている（`descriptor/ground_desc.cc`）。公開版で止まるかは確かめていないので、サイトには「同じ幅にする」と書いた。
- **`climates` を省いた木**（`site/spec/dat.md` は「どの気候も無い扱い」）: makeobj 60.12 で組むと気候のビットが 0 になった。本体の writer のソース（タグ `125.0`）は `WARNING` を出して北極以外の全部にする形だが、組んだ物では `WARNING` が出ず 0 だった。キーが無いと `tabfileobj_t::get`（`dataobj/tabfile.cc`）が空の文字列を返すので、writer の `else`（`WARNING`）には入らないため。記述はそのままにした。

## 本体・makeobj で確かめた事

OTRP は fork の作業ツリー（ブランチ `feature/script-save`）を読んだ。公開版の v64 とは違いうる。

- 木の dat（`descriptor/writer/tree_writer.cc`）: `seasons`（省くと 1）、`distributionweight`（省くと 3）、`image[age 0〜4][season]` は全部要る。
- 樹齢の段（`bauer/tree_builder.cc` の `tree_age_index`、64 か月ごと）: 0〜63 か月が 0、64〜127 が 1、128〜191 が 2、192〜575 が 3、576 以上が 4。樹齢の上限は 704 か月、512 か月で若木を増やす（`obj/baum.h`）。
- 森と地図で生える木の樹齢は 0〜702 か月の一様な乱数（`baum_t::baum_t(koord3d)`）。だから 384/704 が `age` 3。
- タイルの中の位置（`baum_t::calc_off`）: 座標と種類と生まれた月から 0〜31 の 2 つの値を作り、画面のずれ（64px 基準）にする。256 のタイルでは菱形のほぼ全体に散らばる。
- 季節（`baum_t::calc_image`・`tree_builder_t::successfully_loaded`）: 雪線以上と北極は 4。雪線の 1 段下は夏の間だけ 3 か 1。`seasons` が 2・3 のときは雪だけ 1、4 のときは雪が 2。
- 森は `tree_climates`・`no_tree_climates` を見ない（`create_forest`）。
- 地面（`descriptor/ground_desc.cc`）: 名前で 11 個を求め、`Shore` は無くてもよい。`LightTexture` の 16〜80 に抜けがあると 2 段の坂なしの扱い。
- 地面の画像の番号（`descriptor/writer/ground_writer.cc`）: 最初の抜けた番号で読むのをやめる。

[page_dat.py](2026-12-01_spec-tree-ground-screens/page_dat.py) で、ページの dat の例 2 つが `Warning`・`ERROR` なしで組めること、`climates` を省くと気候が 0 になること、`image[4][0]` が無いと `FATAL ERROR` になること、地面の番号を抜くとそれより後が `Warning` で無視されることを確かめた。

## ゲームの画面

- 本体: `sim-WinGDI64-OTRPv64.exe`（SHA256 の頭 `d2f1c2114088`）。`flat_512_left_v64` の写し、pak は `tools/build.py` で組んだ物と同梱の AMI。MCP のポートは 47900〜47903。坂の丘と雪線の台地は、`shoot.py` の `hills` で撮り直した。
- 地図は左側通行なので、設定の窓で `drive_left=0` に切り替え、開き直したチェックと `settings.get_drive_on_left`（`false`）で確かめてから撮った。
- 撮影は [shoot.py](2026-12-01_spec-tree-ground-screens/shoot.py)、切り出しは [crop.py](2026-12-01_spec-tree-ground-screens/crop.py)。名札は `show_names = 0` で消した。
- 11-27 までの画像とは比べていない。

| 対象 | 画面（サイトの画像） | 結果 |
|---|---|---|
| 熱帯の森（ヤシ・パンヤ） | `tree-screen-climates` | ヤシ 125 本・パンヤ 105 本 |
| 砂漠の森（アカシア） | 同上 | 224 本 |
| 地中海の森（カサマツ） | 同上 | 233 本 |
| 温帯の森（ケヤキ・スギ・シラカバ） | 同上、`tree-screen-seasons` | ケヤキ 87・スギ 96・シラカバ 39 本。4 季節で絵が替わった |
| ツンドラの森（トウヒ） | 同上 | 225 本 |
| 北極の森（トウヒ） | 同上 | 233 本。7 月でも雪の絵 |
| 岩の気候 | （画像なし） | 森の道具で 0 本 |
| 水の気候 | （画像なし） | 撮っていない |
| ツンドラの冬（トウヒ） | （画像なし。撮って見た） | 雪の載った絵 |
| 地中海・熱帯・砂漠の冬 | （画像なし。撮って見た） | 夏と同じ絵（`seasons=2`） |
| 雪線の上の温帯の台地 | `tree-screen-snow` | 7 月でも雪の絵 |
| 育ちの段 | `tree-screen-grow` | 樹齢 12・72・144・204 か月で `age` 0・1・2・3 の絵。`age` 4（48 年〜）は撮っていない |
| 7 気候の平地と境 | `ground-screen-climates` | 隙間・継ぎ目のずれなし |
| 1 段の坂（丘。上は平らな 3×3 升） | `ground-screen-slopes` の左 | 隙間・重なりなし。奥と手前の角の升の坂の番号は 3 と 27 |
| 2 段の坂（1 升で 2 段。同じ大きさの丘） | `ground-screen-slopes` の右 | 同上。奥と手前の角の升の坂の番号は 6 と 54、画面の左上の辺は 24、右下の辺は 56 |
| 水と海岸（温帯・砂漠の湖） | `ground-screen-coast` | 同上 |
| 高さで決まる雪線 | `ground-screen-snowline` | 14 段の台地の全体。草地、高さで決まる気候の帯、雪の順になった。奥と手前の角に三角の段が並ぶ（下の「台地の角の三角の段」） |
| 壁と柵 | `ground-screen-walls` | 継ぎ目のずれなし |
| 地図の端（`Outside`）・水の動き・`Basement`・`Marker`・`Borders` | （画像なし） | 撮っていない |

森の本数は、14×14 の区画 1 つの数。

## 台地の角の三角の段

14 段の台地（上は 2×2 升）の、4 つの角の対角に並ぶ升の坂の番号（`tile_x.get_slope()`）と底の高さを読んだ。

| 角（画面の位置） | 坂の番号 | 上がっている隅 | 底の高さ（角の升から外へ） | `LightTexture` の画素 |
|---|---|---|---|---|
| 北（奥） | 6 | 南東だけ 2 段 | 12・10・…・0 | 全部 134 |
| 南（手前） | 54 | 北西だけ 2 段 | 12・10・…・0 | 全部 134 |
| 西（左） | 18 | 北東だけ 2 段 | 12・10・…・0 | 全部 186 |
| 東（右） | 2 | 南西だけ 2 段 | 12・10・…・0 | 全部 90 |

坂の番号と高さは [hills_log.txt](2026-12-01_spec-tree-ground-screens/hills_log.txt)、画素の値は [lightmap.py](2026-12-01_spec-tree-ground-screens/lightmap.py) の出力。

地形はどの角も規則どおりで、乱れた升は無い。左右の角の升は隣の斜面と同じ側の明るさになる。奥と手前の角の升は、`draw_ground.py` の `lightmap`（明るさ = 134 + 26 × (gu − gv)）で平らと同じ 134 になるので、左の明るい斜面と右の暗い斜面の間に、平らな明るさの三角が並んで見える。絵は直していない。

## `SlopeTrans` の読み方

- 本体は、気候の境と雪の重ねで、絵の緑の値と青の値を足した濃さを使う（`display/simgraph16.cc` の `pix_alpha_15`、呼ぶ側は `boden/grund.cc` の `ALPHA_GREEN | ALPHA_BLUE`）。雪線が升の底より 2 段上のときは、2 段の坂の升だけに青だけ（`ALPHA_BLUE`）で重ねる。
- pak256 の絵は、高い所の値が緑 248・青 248 で、画面では水色に見える。前の版のサイトの「青」はこの水色のことだった。
- 番号 14 は、四隅すべてに重ねるときの絵（`descriptor/ground_desc.cc` の `init_ground_textures`。`corners == 15` が 80、80 の case が 14 を引く）。図の「2・2・2・2」はこの番号の引き方で、表は正しい。

## 組んだサイトの画面

手元の `vitepress preview` を Edge の画面なしの撮影（幅 1280px）で撮り、縮めた（ゲームの画面ではない）。

![木](2026-12-01_spec-tree-ground-screens/1_tree.png)

![地面](2026-12-01_spec-tree-ground-screens/2_ground.png)

## 地面の確かめ（これまで）

`docs/ground.md` の「確かめたこと」にあった内容。

- `LightTexture` 81 枚・`Slopes`・`Basement` 22 枚の形は、2 倍にした pak128 の同じ番号の絵（比べるためだけに読んだ。コピーしていない）と重なりを比べて、全部が合う。`SlopeTrans`・`ShoreTrans` は重なる領域の向きが合う。
- `Marker`・`Borders` は「枠の線」の決まりで描き、地面の絵と画素単位で一致することを `tools/test_frames.py` が確かめる。`Marker`（平地・1 段と 2 段の坂）と `Borders`（格子の表示）はゲームでも確かめた（[記録](2026-11-26_cursor-frame.md)）。
- ゲームで、平地・単段と複段の坂・海岸・水（動く）・壁・柵・地図の端を確かめ、AMI の 256 版の線路が坂に合うことを見た（[画面](2026-11-25_ground-screens.md)）。`Basement` は絵の比較だけで、ゲーム内では見ていない。
- 気候の描き分け（#101、[記録](2026-11-26_climate-ground-screens.md)）。気候の境の坂にはつなぎ目の絵（`SlopeTrans`）が重なり、縁に小さな丸い突起が並ぶのは `SlopeTrans` の形のため。
- 1 枚の絵がタイルごとに繰り返されるので、大きな模様（砂のうねり・土のまだら）は繰り返しが見えやすい。目立つ特徴は細かく・弱くして抑えた。
- `Marker`・`Borders` の端の点を線の道具で結ぶと、傾きが割り切れずに階段が崩れ、地面の縁ともずれる（[#112](https://github.com/128-bit-net/pak256/issues/112)）。両端の高さが違う辺は 128 列で 0・32・96・128 行の変化になり、2:1 にはならない。

## 確かめていないこと

- 本家 125.0.1。
- ページの dat の例をゲームで動かすこと。
- 地面をアドオンで差し替えること。
- `age` 4、若木が増えること、枯れること、雪線の 1 段下の木、512 のセルの木。
- `Basement`・`Marker`・`Borders`・地図の端の今の版の画面と、水の動き。
