# 電車 4 形の会社の色と連結のすき間（#814）

[#814](https://github.com/128-bit-net/pak256/issues/814)（親 [#809](https://github.com/128-bit-net/pak256/issues/809)）。電車 4 形（`pak256_emu`・`pak256_emu_trailer`・`pak256_emu_2`・`pak256_emu_trailer_2`）の車体を会社の色1 にし、連結のすき間 2px（[#808](https://github.com/128-bit-net/pak256/issues/808)）を入れた。2026-12-21。値と決まりは [player-color.md](../player-color.md)・[art-style.md](../art-style.md) の 4.4・4.8。

## 図

- 今と新しい絵（青+黄・赤系・緑系）: ![](2026-12-21_emu-player-color-screens/colors.jpg)
- `pak256_emu` の通風口（羽根と下の面の段が 1px ずつ混ざって点々に見えたのを、羽根も 1 段下の 1 色にした。前後）: ![](2026-12-21_emu-player-color-screens/louvre.jpg)

## ゲームで確かめたこと（OTRP v64、右側通行の `flat_1024_left_3`）

- 直線（真横・東西・南北。電動車 + 付随車 + 電動車の 3 両編成）: ![](2026-12-21_emu-player-color-screens/game-straight.jpg)
  - 屋根の継ぎ目の会社の色の 1px の点線は、妻の上端 0.15m を会社の色にしない直しで消えた（会社の色を赤にした 8 倍の前後を同じ図に載せた）。
  - 真横の向きで、窓の行に背景が 2px 見えた（4 か所のうち 1 か所は 1px。止めた位置が前と 1 升違い、車両の位置の丸めと見ている。確かめていない）。斜め・縦の向きは前の車両の妻がすき間に重なり、暗い線 1〜2px に見える。
- 曲がり（45°・直角）と坂（1 段・2 段）: ![](2026-12-21_emu-player-color-screens/game-curve-slope.jpg)
  - 45° の曲がりで連結部が横に約 20px 離れて見えたのは、すき間を入れる前の気動車でも約 17px で同じ。2px のすき間のせいで増えたのは 3〜4px。直角の曲がりと坂は問題なし。
- 路線の色: ![](2026-12-21_emu-player-color-screens/game-line-color.jpg)
  - 会社の色1 を青から赤に替えると、路線に入れていない編成だけが赤になり、路線に入れた編成は青のまま（[player-color.md](../player-color.md) の「ゲームで確かめたこと」と同じ動き）。電車は色2 を使わないので、色2 は確かめていない。
- 夜の見た目は見ていない。
