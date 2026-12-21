# 蒸気機関車の会社の色と連結のすき間（#817）

[#817](https://github.com/128-bit-net/pak256/issues/817)（親 [#809](https://github.com/128-bit-net/pak256/issues/809)）のうち、蒸気機関車（`pak256_steam_loco`）。電気機関車 2 形は[別の記録](2026-12-21_eloco-player-color.md)。2026-12-21。値と決まりは [player-color.md](../player-color.md)・[art-style.md](../art-style.md) の 4.14。

## 決めたこと

見本を 3 案（A: 運転室と炭水車、B: 運転室だけ、C: 炭水車だけ）作って比べ、ユーザーが **案 A（運転室と炭水車を会社の色）** を選んだ（2026-12-21）。運転室の戸は 2 段下（パネルの境目が見えるように）、炭水車の側面のパネルは 1 段下。窓枠・炭水車の縁の線は強めない。ボイラー・煙室・煙突の黒、赤い動輪、真鍮の蒸気ドームは決まった色のまま。連結のすき間は両端 0.146m ずつ（`trim_ends`）。

## 図

- 今と新しい絵（会社の色 3 組、8 方向、等倍。1 行目が今）: ![](2026-12-21_steam-player-color-screens/colors_steam_loco.jpg)
- 蒸気機関車 + 客車 2 両（sw・se）: ![](2026-12-21_steam-player-color-screens/train.jpg)

## ゲームで確かめたこと（OTRP v64、`flat_1024_left_3`）

- 客車をつないだ走り。すき間が機関車と客車の間にも見え、会社の色の点線は出なかった。
  ![](2026-12-21_steam-player-color-screens/game-steam-e.jpg) ![](2026-12-21_steam-player-color-screens/game-steam-w.jpg)
- 煙の出る位置: 煙は煙突の上に出て、走る向きの後ろへ流れた（上の 2 枚）。
- 会社の色を青から赤に替えた比べ（左が路線あり、右が路線なし）。路線ありの列車は青のまま（路線の色が会社の色 1 に勝つ）、路線なしは客車を含めて赤になった: ![](2026-12-21_steam-player-color-screens/game-line-color.jpg)
- 会社の色の画素の数は、8 方向すべてでマスクの多数決と一致（s 324・w 392・sw 464・se 12・n 392・e 324・ne 464・nw 100）。se は正面に近く、色の画素が 12 しか出ないので、検査の下限を `player_min_px` で 10 にした。

## まだ見ていないこと

夜の見た目、GPU 描画のゆれ。ゲーム内の見た目はユーザーの確認待ち。
