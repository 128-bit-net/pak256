# 旅客車の世代 2（広軌）の会社の色と連結のすき間（#816）

[#816](https://github.com/128-bit-net/pak256/issues/816)（親 [#809](https://github.com/128-bit-net/pak256/issues/809)）の 2 つ目。広軌の `pak256_wide_railcar_2`・`pak256_wide_passenger_coach` を、標準軌の 3 両（[記録](2026-12-21_gen2-player-color.md)）と同じ作りで直した。

## 図

- 今と新しい絵（青+黄・赤系・緑系。向き s・e、2 倍。赤系・緑系は色1 の 8 段を別の組に置き換えた見本）: ![](2026-12-21_gen2-wide-player-color-screens/colors.jpg)
- 標準軌の世代 2・広軌の世代 2・広軌の世代 1 を並べた図（向き s・e、2 倍。気動車と客車）: ![](2026-12-21_gen2-wide-player-color-screens/standard-vs-wide.jpg)
- 8 方向（青+黄。2 倍。上が気動車 2 形、下が客車）: ![](2026-12-21_gen2-wide-player-color-screens/eight-directions.jpg)
- ゲーム（前 = 直す前、後 = 新しい絵。広軌の気動車 3 両）: ![](2026-12-21_gen2-wide-player-color-screens/game-dmu.jpg)
- ゲーム（広軌のディーゼル機関車 2 形 + 客車 2 両）: ![](2026-12-21_gen2-wide-player-color-screens/game-coach.jpg)

## 確かめたこと

- 車体の側面と前面を会社の色1、戸・貫通幕の面は 2 段下、妻の肩から下 0.15m は灰、帯は淡い灰（客車の朱の帯は淡い灰）。連結のすき間は `gap.trim_ends` で 2px。標準軌と同じ値・作り。
- 検査: `tools/run_tests.py` 1265 件が通った。広軌の 2 両を会社の色・すき間の検査の対象（ディーゼル機関車 5 形を含む）19 形に加えた。
- ゲーム: 広軌の直線（右側通行、`flat_1024_left_3`、`addon_check`）に 2 編成を置いて前後を撮った。車両の間にすき間が見える。

## 確かめていないこと

- 路線に入れたときの色1 の入れ替え、曲がり・坂のすき間、夜、手本との比べ（標準軌と同じ）。
