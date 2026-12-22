# 本社の夜の灯り（2026-12-23）

[#965](https://github.com/128-bit-net/pak256/issues/965)。本社の 3 段に、夜の窓の灯りを入れた。決まりは [player-color.md](../player-color.md) の「夜と灯りの色」。

## 置き方

街の建物（[#962](2026-12-23_town-night-lights.md)）と同じ、`frontimage` の半透明の灯りと昼の打ち消し。起票では「上の段があるので front が使えず、back に不透明の灯りを置く」としていたが、本体が禁じるのは 2 段目以上の高さの front だけで（makeobj の `descriptor/writer/building_writer.cc`）、本社の絵はどれも高さ 1 段だった。多タイルの 2・3 段目も、タイルごとに front を置ける。

灯りは、灰色の段をそろえた敷地の全体の絵に置いてから、back と front を同じタイルの分け方で切る（`blender/render_headquarters.py`）。

| 段 | 点く窓 |
|---|---|
| 1 | 31 のうち 7 |
| 2 | 102 のうち 19 |
| 3 | 209 のうち 41 |

点く窓の表は `objects/city/headquarters/blender/headquarters.py` の `LIT1`〜。

## ゲームの前後の画面

左が前、右が後。上が昼、下が夜。4 つの向きを並べた。

![1 段目](2026-12-23_hq-night-lights/hq1-summer.png)
![2 段目（縮小）](2026-12-23_hq-night-lights/hq2-zoomout.png)
![3 段目（縮小）](2026-12-23_hq-night-lights/hq3-zoomout.png)

## 作るときに分かったこと

- 縮小は front の右端の列・下端の行を落とすことがあり、多タイルではタイルごとに起きる。タイルの右端・下端に来る窓は弱い灯り（`warm_dim`）にし、それでも下見で紫が出た窓と、3 段目でどれかの向きの右端に来る窓は、さらに弱い `floor` にした。
- 点く窓はタイルの継ぎ目をまたがない物を選んだ。ゲームで、灯りの切れ・ずれ・透けは出なかった。
- 縮小では、点く窓の明るい桟が少し薄れる。一色につぶれはしない。

## 確かめていないこと

- ゲームの 2 倍表示（拡大）と、右側通行の地図。
