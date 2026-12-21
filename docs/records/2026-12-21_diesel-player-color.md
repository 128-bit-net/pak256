# ディーゼル機関車 5 形の会社の色と連結のすき間（#818）

[#818](https://github.com/128-bit-net/pak256/issues/818)（親 [#809](https://github.com/128-bit-net/pak256/issues/809)）。ディーゼル機関車 5 形（`pak256_diesel_loco`・`pak256_diesel_loco_2`・`pak256_wide_diesel_loco`・`pak256_wide_diesel_loco_2`・`pak256_narrow_diesel_loco`）の車体を会社の色1 にし、連結のすき間 2px（[#808](https://github.com/128-bit-net/pak256/issues/808)）を入れた。作りは電車 4 形（[#814](https://github.com/128-bit-net/pak256/issues/814)、[記録](2026-12-21_emu-player-color.md)）・旅客車の世代 1（[#815](https://github.com/128-bit-net/pak256/issues/815)、[記録](2026-12-21_gen1-player-color.md)）と同じ。2026-12-21。値と決まりは [player-color.md](../player-color.md)・[art-style.md](../art-style.md) の 4.12。

## 図（今と新しい絵。会社の色は青+黄・赤系・緑系の 3 組、8 方向、同じ緑の地面）

各図の 1 行目が今（main の絵。青・朱・紫・茶の車体）、2〜4 行目が新しい絵（会社の色1 を青・赤・緑に替えた）。列は s・w・sw・se・n・e・ne・nw。2 倍。

- 標準軌のディーゼル機関車: ![](2026-12-21_diesel-player-color-screens/colors_rail_diesel_loco.jpg)
- 標準軌のディーゼル機関車 2 形: ![](2026-12-21_diesel-player-color-screens/colors_rail_diesel_loco_2.jpg)
- 広軌のディーゼル機関車: ![](2026-12-21_diesel-player-color-screens/colors_wide_diesel_loco.jpg)
- 広軌のディーゼル機関車 2 形: ![](2026-12-21_diesel-player-color-screens/colors_wide_diesel_loco_2.jpg)
- 狭軌のディーゼル機関車: ![](2026-12-21_diesel-player-color-screens/colors_narrow_diesel_loco.jpg)
- 5 両を並べた図（会社の色は赤。上から標準軌 1 形・2 形、広軌 1 形・2 形、狭軌。向き s・sw・e。3 倍）: ![](2026-12-21_diesel-player-color-screens/lineup.jpg)

## ゲームで確かめたこと（OTRP v64、右側通行の `flat_1024_left_3`、拡大 3 を 2 倍に切り出した）

- 直線で機関車 + 客車 2 両（標準軌と広軌）、機関車 + 混載貨車 2 両（狭軌）。すき間は連結部ごとに見えた（機関車と客車の間も、客車どうしも）。窓の行・屋根の継ぎ目に会社の色の点線は出なかった。
  - 標準軌（左: 1 形、右: 2 形）: ![](2026-12-21_diesel-player-color-screens/game-standard.jpg)
  - 広軌（左: 1 形、右: 2 形）: ![](2026-12-21_diesel-player-color-screens/game-wide.jpg)
  - 狭軌（3 倍）: ![](2026-12-21_diesel-player-color-screens/game-narrow.jpg)
- 路線に入れた編成と入れていない編成（標準軌の 2 形 + 客車。会社の色1 を青から赤に替えた後）: 左は路線に入れた編成（青のまま）、右は路線に入れていない編成（赤になった。客車も）。電車 4 形（[記録](2026-12-21_emu-player-color.md)）と同じ動き。![](2026-12-21_diesel-player-color-screens/game-line-color.jpg)
- 夜の見た目は見ていない。

## 確かめたこと

- 会社の色の画素の数は、5 形の 8 方向すべてで、マスク（`<変種>_mask.png`）の多数決で置き換わる画素の数と一致した（例: 標準軌の 1 形 s 837・sw 1139・se 136、2 形 s 675・sw 909・se 62、狭軌 s 335・sw 404・se 62）。使った段は 1〜5（1 は世代 2 の後ろ向きの戸）。会社の色1 のほかの特別な色は無い（`test_special_colors`）。
- 世代・軌間の見分け（5 両を並べた図）: 世代 1 は前後同形の箱に屋根のファン 3 つ・通風口 3 つ、世代 2 は前だけ全幅の運転室と細い機関室・淡い灰の屋根と裾で、色が同じ赤でも一目で分かれた。狭軌は小さな箱形で分かれた。標準軌と広軌の同じ世代は形が同じで、大きさ（広軌 16.5m・標準軌 13.2m）だけで分かれる（旅客車の世代 1 の広軌・狭軌と同じ扱い。弱いと判断するなら案を足す）。
- 放熱器の格子は、羽根も面と同じ 1 つの段の 1 色にした。最初の描きでは、羽根の上面・端の面が向きごとの段（上 6・側 4）になり、斜めの向きで格子の縁に縦の点々が出た。羽根の材質（`slat`）を分け、どの向きの面も格子と同じ段（側面の 4 − 1）にして消した（`player_paint` の `steps` に全部 4 を渡す。共通の道具は変えていない）。10 倍で見て市松・点々は無い。戸は 2 段下。#799 で直した世代 2 の屋根の縁の暗い帯は変えていない（会社の色の面は、帯の下 0.15m までにした）。
- 連結のすき間: 世代 2 は機関室が後ろの端だけに届くので、`trim_ends` では縮まない。`gap.trim_rear` で機関室（`hood`・`hoodtop`・`hoodband`）の後ろの端を 0.146m 縮めた。外接枠の検査は、車体の端の引っ込み（モデルの `XE`）を `body_inset_m` に書いて通した（最初に緩衝梁の 0.03m と書くと、世代 2 の真正面の上端が許容 2px を 0.25px 超えた）。
- `trim_rear` の縮め（約 1px）は外接枠の許容（±2px）に収まるので、検査では守られていない（外すと通ってしまう）。図とゲームで確かめた。
- 世代 2 の機関室の点検扉 3 枚のうち、真ん中をまたぐ 2 枚目だけは動かず、1・3 枚目が 0.146m ずつ寄るため、扉の間は 0.25m から約 0.10m になった（1px に満たない。見た目は図で確認済み）。
- 同じスクリプトを別の置き場に描き直すと、PNG は最大 2 段階・約 250〜880 画素（全体の 0.1% 未満）が違った（GPU の描き出しの揺れ。会社の色の画素・形は同じ）。
