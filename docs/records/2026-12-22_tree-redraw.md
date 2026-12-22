# 木 8 種の絵の描き直し（#896）

[#896](https://github.com/128-bit-net/pak256/issues/896)（親 [#812](https://github.com/128-bit-net/pak256/issues/812)）で、木 8 種の仮の絵（数式で描いた物）を、全部の育ちと季節で Blender の絵に差し替えた。[#884 の案](2026-12-22_tree-ideas.md)でユーザーが選んだ案 A（葉の房が見える作り）を元にした。物の名前・値・シートの並びは変えていない。

- 描いた所: クラウドの Claude Code（PyPI の bpy、CPU 4 コア）。2026-12-22。
- モデルは `objects/scenery/trees/blender/trees.py`、部品は `parts_tree.py`、描くのは `render_trees.py`。表は `draw_trees.py`。作りの決まりは [trees.md](../trees.md) の「絵の作り」。
- 比べの絵を作るのは [2026-12-22_tree-redraw/](2026-12-22_tree-redraw/) の `compose.py`、大きさとざらつきを測るのは `measure.py`。
- ユーザーが見たのは、案のときのケヤキ・スギ・ヤシの夏だけ。ほかの 5 種と、秋・冬・春・雪の絵はまだ見てもらっていない。

## 比べの絵

成木の夏の「今・新しい絵」（等倍）。2 倍は [compare_2x.png](2026-12-22_tree-redraw/compare_2x.png)。

![8 種の今と新しい絵](2026-12-22_tree-redraw/compare_1x.png)

見た目（季節）× 育ち 5 段（等倍）:

- [ケヤキ](2026-12-22_tree-redraw/sheet_zelkova.png)
- [スギ](2026-12-22_tree-redraw/sheet_cedar.png)
- [シラカバ](2026-12-22_tree-redraw/sheet_birch.png)
- [カサマツ](2026-12-22_tree-redraw/sheet_pine.png)
- [ヤシ](2026-12-22_tree-redraw/sheet_palm.png)
- [パンヤ](2026-12-22_tree-redraw/sheet_kapok.png)
- [アカシア](2026-12-22_tree-redraw/sheet_acacia.png)
- [トウヒ](2026-12-22_tree-redraw/sheet_spruce.png)

気候ごとの林（等倍。22 本、育ちを混ぜ、`age` 3 を多くした）と、街の商店:

- [温帯の夏](2026-12-22_tree-redraw/forest_temperate_summer.png)・[秋](2026-12-22_tree-redraw/forest_temperate_autumn.png)・[冬](2026-12-22_tree-redraw/forest_temperate_winter.png)・[春](2026-12-22_tree-redraw/forest_temperate_spring.png)・[雪](2026-12-22_tree-redraw/forest_temperate_snow.png)
- [地中海](2026-12-22_tree-redraw/forest_mediterran.png)・[熱帯](2026-12-22_tree-redraw/forest_tropic.png)・[砂漠](2026-12-22_tree-redraw/forest_desert.png)・[ツンドラ](2026-12-22_tree-redraw/forest_tundra.png)・[ツンドラの冬](2026-12-22_tree-redraw/forest_tundra_winter.png)
