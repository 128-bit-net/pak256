# 石炭火力発電所を Blender の絵に差し替える（#831）

[#790](https://github.com/128-bit-net/pak256/issues/790) で選んだ案 B の絵に、`pak256_coal_kraftwerk` を差し替えた記録。

- 絵: 3x3 タイルを 1 枚に描き、`tools/blender/cells.py` でタイルごとのセルに切った（夏の 3 行の下に雪の 3 行）。足跡・高さ・煙突の位置・表の値は変えていない。
- 雪: 屋根・タンク・コンベヤーの覆い・集じん器・地面に載せた。煙突の口と石炭の山には載せない（山は搬入で毎日崩れ、熱も持つので積もらない）。タービン棟の棟の笠は、雪の変種では置かない（雪の板の間から点線のように出たため）。
- ゲームでの確認: 煙は煙突の口から出る（`smoketile`・`smokeoffset` は変えていない）。街の戸建てと並べて、夏と雪の地域で見た。建物は向きが 1 通りなので、四方の確かめは無い。
- 検査: `coplanar.py` は夏・雪とも 0 組。GPU の描き直しは画素が少し揺れる。

| 図 | 内容 |
|---|---|
| ![今・案 B・夏・雪](2026-12-21_power-plant-art-screens/fig1_now_B_summer_snow_1x.png) | 今の絵・案 B・夏・雪（同じ緑の地面に置いた等倍） |
| ![煙](2026-12-21_power-plant-art-screens/fig2_game_smoke.png) | 煙の出ているゲームの画面 |
| ![夏の街](2026-12-21_power-plant-art-screens/fig3_game_with_town_houses.png) | 街の戸建てと並べた画面（夏の地域） |
| ![雪の街](2026-12-21_power-plant-art-screens/fig4_game_winter_with_houses.png) | 雪の地域で街の戸建てと並べた画面 |
