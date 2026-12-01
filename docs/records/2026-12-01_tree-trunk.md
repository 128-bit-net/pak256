# 仮の木の幹と樹冠の離れを直した（#234）

仮の木の絵で、幹と樹冠が離れて見える物を直した。2026-12-01。

## 調べ方

[connect.py](2026-12-01_tree-trunk-screens/connect.py) で、8 種・5 段・全部の見た目の 120 セルごとに、透明でない画素の塊を数えた（斜めに接する画素もつながりに数える）。塊が 1 つなら、つながっている。

## 直す前に離れていた物（22 セル）

| 種類 | セル | 離れ方 | 原因 |
|---|---|---|---|
| パンヤ | 夏・雪の `age` 0〜4（10） | 幹の上と樹冠の下の間に隙間 | 幹の上の端（高さの 0.55 倍）が、樹冠の下の端より低い |
| カサマツ | 夏・雪の `age` 2〜4（6） | 同上 | 幹の上の端が、樹冠の下の端のすぐ下で止まる |
| アカシア | 夏・雪の `age` 4（2） | 同上 | 同上 |
| ケヤキ | 冬の `age` 3・4、雪の `age` 2・3（4） | 1〜10 画素の小枝の先が宙に浮く | 小枝の付け根が枝の上に無い（x と y に別の乱数を使っていた）。細い線は縮めて半透明を切ると途中で切れる |

直す前の画像（離れている塊に色を塗った）: [パンヤ](2026-12-01_tree-trunk-screens/before_kapok.png)・[カサマツ](2026-12-01_tree-trunk-screens/before_pine.png)・[アカシア](2026-12-01_tree-trunk-screens/before_acacia.png)・[ケヤキ](2026-12-01_tree-trunk-screens/before_zelkova.png)。スギ・シラカバ・ヤシ・トウヒは離れていなかった。

## 直したこと（`objects/scenery/trees/draw_trees.py`）

- パンヤ・カサマツ・アカシアの幹を、樹冠の中まで伸ばした。樹冠は後から描くので、伸ばした先は隠れる。
- 小枝の付け根を枝の上にそろえた（ケヤキ・シラカバの冬と雪）。乱数を引く順は変えていない。
- 落葉樹の冬と雪の絵から、幹につながらない画素の塊を消す（`drop_orphans`）。

高さ・樹冠の幅・根元の点 (128, 192) は変えていない。120 セルの全部で、透明でない画素の外接枠が直す前と同じ（`connect.py` に直す前のシートのフォルダを渡して比べた。違うセル 0）。画素が変わったのはケヤキ（冬・雪）・シラカバ（冬・雪）・カサマツ・パンヤ・アカシアで、表（`.yaml`）は変わらない。

シラカバの冬・雪は離れていなかったが、ケヤキと同じ枝の描き方（`bare_crown`）なので、小枝の付け根を直すと小枝の位置が少し変わる。原因を直した結果として、そのままにした。

雪の絵の幹に見える白い点は、直す前からある雪（`snowify`）で、足した物ではない。

離れを自動で止める検査は `tools/test_trees.py` に足していない（#234 の割り当てで `tools/` は変えない）。絵を描き直したら `connect.py` を流す。

## 直した後（120 セル）

塊の数（斜めに接する画素もつながりに数える）。全部 1。

| 種類 | 見た目の行 | `age` 0〜4 | 画像 |
|---|---|---|---|
| ケヤキ | 夏・秋・冬・春・雪 | 全部 1 | [zelkova](2026-12-01_tree-trunk-screens/after/zelkova.png) |
| スギ | 夏・冬・雪 | 全部 1 | [cedar](2026-12-01_tree-trunk-screens/after/cedar.png) |
| シラカバ | 夏・秋・冬・春・雪 | 全部 1 | [birch](2026-12-01_tree-trunk-screens/after/birch.png) |
| カサマツ | 夏・雪 | 全部 1 | [pine](2026-12-01_tree-trunk-screens/after/pine.png) |
| ヤシ | 夏・雪 | 全部 1 | [palm](2026-12-01_tree-trunk-screens/after/palm.png) |
| パンヤ | 夏・雪 | 全部 1 | [kapok](2026-12-01_tree-trunk-screens/after/kapok.png) |
| アカシア | 夏・雪 | 全部 1 | [acacia](2026-12-01_tree-trunk-screens/after/acacia.png) |
| トウヒ | 夏・冬・雪 | 全部 1 | [spruce](2026-12-01_tree-trunk-screens/after/spruce.png) |

上下左右の画素だけをつながりに数えると、パンヤ・カサマツ・アカシア・スギ・トウヒは全部 1 つで、幹と樹冠は辺で接している。次の所は 2 つ以上になる。細い小枝と葉の先が、斜めの画素でつながる所で、幹を含む塊が画素の 9 割以上ある。

| 種類 | 塊が 2 つ以上のセル（塊の数） | 本体でない塊の最大 |
|---|---|---|
| ケヤキ | 冬の `age` 1〜4（8・6・5・3）、雪の `age` 1〜3（3・4・9） | 16 画素 |
| シラカバ | 雪の `age` 3（2） | 2 画素 |
| ヤシ | 夏・雪の `age` 2〜4（2・4・7） | 2 画素 |

## ゲームの画面

- 本体: `sim-WinGDI64-OTRPv64.exe`（SHA256 の頭 `d2f1c2114088`）。`flat_512_left_v64` の写しを右側通行に切り替えた（`drive_left=0`、`settings.get_drive_on_left` が `false`）。MCP のポートは 47920（前）・47921（後）。
- 撮影は [#209 の shoot.py](2026-12-01_spec-tree-ground-screens/shoot.py) の `trees` を、直す前と後の pak で 1 回ずつ。並べるのとサイトの画面の切り出しは [compare.py](2026-12-01_tree-trunk-screens/compare.py)。
- 森の道具は起動のたびに木の並びと本数が変わるので、森の画面は同じ見方で並べただけ。1 升に 1 本ずつ植えた並び（育ち）は、同じ位置に同じ木が出る。
- 温帯の夏・ツンドラ・北極の森は、前後に並べていない。ツンドラ・北極はトウヒだけで、温帯の夏の絵（ケヤキ・スギ・シラカバ）とともに画素が変わっていない。直した後の画面はサイトの `tree-screen-climates.png`。

| 対象 | 画面 | 見た点 |
|---|---|---|
| パンヤ `age` 3 | [拡大](2026-12-01_tree-trunk-screens/zoom_kapok_17y.png) | 隙間が無くなった |
| カサマツ `age` 3 | [拡大](2026-12-01_tree-trunk-screens/zoom_pine_17y.png) | 隙間が無くなった |
| カサマツ・ヤシ・パンヤの `age` 0〜3 | [1 年](2026-12-01_tree-trunk-screens/pair_grow_start.png)・[6 年](2026-12-01_tree-trunk-screens/pair_grow_6y.png)・[12 年](2026-12-01_tree-trunk-screens/pair_grow_12y.png)・[17 年](2026-12-01_tree-trunk-screens/pair_grow_17y.png) | 大きさと位置は前後で同じ |
| 熱帯の森 | [前後](2026-12-01_tree-trunk-screens/pair_tropic.png) | パンヤの幹が樹冠につながる |
| 砂漠の森 | [前後](2026-12-01_tree-trunk-screens/pair_desert.png) | 見た目の違いは小さい |
| 地中海の森 | [前後](2026-12-01_tree-trunk-screens/pair_mediterran.png) | カサマツの幹が樹冠につながる |
| 温帯の冬の森 | [前後](2026-12-01_tree-trunk-screens/pair_temperate_winter.png) | 枝の形はほぼ同じ |
| 雪線の上の温帯 | [前後](2026-12-01_tree-trunk-screens/pair_temperate_high_summer.png) | 同上 |

サイトの「木」の画像（`tree-species.png`・`tree-seasons.png`・`tree-screen-*.png`）は、直した後の絵と画面に差し替えた。本文は変えていない。

## 確かめていないこと

- ゲームの画面の `age` 4（48 年〜）。アカシアの離れは `age` 4 だけだったので、アカシアの直りは画像で確かめた。
- 雪の絵のパンヤ・カサマツ・アカシアのゲームの画面（雪線の上の台地は温帯の木だけ）。画像で確かめた。
- 本家 125.0.1。
