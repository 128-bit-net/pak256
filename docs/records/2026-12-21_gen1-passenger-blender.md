# 旅客車の世代 1 の 5 両の絵を Blender で描き直したときの確かめ（#761）

2026-12-21。`pak256_railcar`・`pak256_railcar_trailer`・`pak256_passenger_coach`・`pak256_wide_railcar`・`pak256_narrow_railcar`。OTRP、`F:\Simutrans\addon_check` の `sim-WinGDI64-OTRPv64.exe`（SHA256 `ED296001D3049FB0FE48A50A6DE6CD20D9117B03EF237CE0A0DD90DD5DDA893C`）、`flat_1024_left_3` の写し（道具が作業フォルダに写した物で、年代設定を有効にした。画面は右側通行）。pak は `tools/build.py` で組んだ本番の絵の物。選んだ案と値は [art-style.md](../art-style.md) の 4.11。直したのは絵（PNG）と、yaml の先頭の注釈と、使わなくなった Pillow の描画だけで、値・大きさ・位置は変えていない。

## 運んだ量と収入

5 両とも、街を置いた場面で旅客を運び、運んだ人数と収入が 0 でないことを確かめた。どの場面も費用が収入より大きく利益は負だが、値はこの直しで変えていない（収支の決まりは [balance.md](../balance.md)）。

| 車両 | 場面 | 期間 | 運んだ旅客 | 収入 |
|---|---|---|---|---|
| 気動車 + 付随車 | `balance_run.py --scene rail`（`pak256_railcar` + `pak256_railcar_trailer`）、1930 年 | 24 か月の合計 | 1784 | 2885 |
| 客車 | `balance_run.py --scene coach --consist pak256_steam_loco,pak256_passenger_coach,pak256_passenger_coach,pak256_passenger_coach`（蒸気機関車 + 客車 3 両）、1930 年 | 24 か月の合計 | 1298 | 5855 |
| 広軌の気動車 | `balance_run.py --scene wide --head pak256_wide_railcar`（単車）、1930 年 | 24 か月の合計 | 1912 | 3094 |
| 狭軌の気動車 | `narrow_run.py --save flat_1024_left_3`（2 両の編成。年代設定は `balance_run.patch_prepare` と同じやり方で写しに入れた）、1930 年 | 1 か月（先月） | 26 | 51 |

`balance_run.py` の場面は、停留所の届く範囲を共同住宅で埋めて乗客を増やす（道具の決まり）。

## 画面

### 今と新（5 両）

左が今（#761 で描き直す前の Pillow の絵）、右が新。上から sw・se・s・e。最近傍で拡大した。

![気動車](2026-12-21_gen1-passenger-blender-screens/railcar.jpg)

![付随車](2026-12-21_gen1-passenger-blender-screens/railcar_trailer.jpg)

![客車](2026-12-21_gen1-passenger-blender-screens/passenger_coach.jpg)

![広軌の気動車](2026-12-21_gen1-passenger-blender-screens/wide_railcar.jpg)

![狭軌の気動車](2026-12-21_gen1-passenger-blender-screens/narrow_railcar.jpg)

### ゲームの画面

`tools/vehicle_shot.py`（右側通行、2 倍）。左が前（今の絵の pak）、右が後（本番の絵の pak）。

![気動車 + 付随車 + 気動車（e）](2026-12-21_gen1-passenger-blender-screens/game_dmu1_e.jpg)

![気動車 + 付随車 + 気動車（w）](2026-12-21_gen1-passenger-blender-screens/game_dmu1_w.jpg)

![蒸気機関車 + 客車 2 両（w）](2026-12-21_gen1-passenger-blender-screens/game_coach1_w.jpg)

![広軌の気動車 2 両（w）](2026-12-21_gen1-passenger-blender-screens/game_wide1_w.jpg)

![狭軌の気動車 2 両（e）](2026-12-21_gen1-passenger-blender-screens/game_narrow1_e.jpg)

世代 1（新しい絵）と世代 2 の気動車の編成を並べた物。世代 1 は灰の屋根・柱で分けた窓・黒い台車、世代 2 は朱と淡い灰・連続した窓の帯で、2 倍の画面で分かれる。

![世代 1 と世代 2](2026-12-21_gen1-passenger-blender-screens/game_gen1_vs_gen2.jpg)

## 気づいた点

- 両端に運転室のある気動車を 2 両つなぐと、つないだ側の屋根の上にも前照灯が載る（両運転台の車両なので形の上では正しい）。
- 屋根の上の前照灯は、2 倍の画面では小さな暗い点に見える。
- 客車の編成の e 向きは、撮る枠の都合で機関車と客車 1 両の前だけが写る（w 向きで編成全体が見える）。

## 確かめていないこと

- 雪の地図での見え方。
- 坂・曲線を走る所の見え方（8 方向の絵の外接は検査で確かめた）。
- 狭軌の気動車の収支を 24 か月で数えること（`balance_run.py` に狭軌の場面が無い。1 か月の値だけ）。
