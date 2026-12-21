# 路面電車・市電・モノレールの会社の色と連結のすき間（#820）

[#820](https://github.com/128-bit-net/pak256/issues/820)（親 [#809](https://github.com/128-bit-net/pak256/issues/809)）。`pak256_tram`・`pak256_city_tram`・`pak256_monorail` の窓の下を会社の色1 にし、連結のすき間 2px（[#808](https://github.com/128-bit-net/pak256/issues/808)）を入れた。2026-12-21。値と決まりは [player-color.md](../player-color.md)・[art-style.md](../art-style.md) の 8 章。

## 見本と選ばれた案

3 形それぞれ 2 案を描き、今の絵と並べて、ユーザーが選んだ（2026-12-21、質問欄）。

| 案 | 内容 |
|---|---|
| A | 車体の主な塗りを全部色1（戸は 2 段下）、腰の帯は淡い灰。鉄道の電車と同じ作り |
| **B（選ばれた）** | **窓の下だけ色1**、窓の上の車体は淡い灰。戸は窓の下の半分だけ色1 の 2 段下 |

選んだ理由（ユーザー）: 今の 2 色塗りの配置に近く、塗り方が鉄道の電車と違うので、並んでも見分けやすい。

見本で気になった点（案 B の赤の組）: 戸の窓の縁に色1 の細い線が上まで残っていた。戸を窓の下の半分（色1 の 2 段下）と上（灰）の 2 つの箱に分けて直した。

## 図

- 今と新しい絵（8 方向、3 倍。上から今・青（初期）・赤・緑。赤・緑は色1 の 8 段を別の組の色に置き換えた見本）
  - 路面電車: ![](2026-12-21_tram-monorail-player-color-screens/eight-tramcar.jpg)
  - 市電: ![](2026-12-21_tram-monorail-player-color-screens/eight-city_tram.jpg)
  - モノレール: ![](2026-12-21_tram-monorail-player-color-screens/eight-monorail.jpg)
- 鉄道の電車（`pak256_emu`）との並び（青・赤。s・e、2 倍。電車は車体の主な塗りが色1、路面電車・市電・モノレールは窓の下だけ）: ![](2026-12-21_tram-monorail-player-color-screens/compare-emu.jpg)

## ゲームで確かめたこと（OTRP v64、右側通行の `flat_1024_left_3`、`addon_check`）

使った exe の SHA256: `ed296001d3049fb0fe48a50a6de6cd20d9117b03ef237ce0a0dd90dd5dda893c`（`sim-WinGDI64-OTRPv64.exe`）。

- 3 両編成の直線（前 = 直す前、後 = 新しい絵。`tools/vehicle_shot.py`）。連結部ごとにすき間が見え、窓の行に会社の色の点線は出なかった。
  - 路面電車（道路の上の軌道）: ![](2026-12-21_tram-monorail-player-color-screens/game-tram.jpg)
  - 市電: ![](2026-12-21_tram-monorail-player-color-screens/game-city-tram.jpg)
  - モノレール（桁の上。奥側の裾は描かない、#806 のまま）: ![](2026-12-21_tram-monorail-player-color-screens/game-monorail.jpg)
- 路線に入れた編成と入れていない編成（編成を作り、路線に入れてから、会社の色1 を設定の窓で赤に替えた後。左は路線に入れた編成で、路線を作ったときの青のまま。右は路線に入れていない編成で、赤になった）。3 形とも同じ動き: ![](2026-12-21_tram-monorail-player-color-screens/game-line-color.jpg)
  - 手順: 車庫で 3 両の編成を作る → スクリプトで路線を作り、`set_line` で編成を入れる → `gui.open_dialog_tool(10)`（プレーヤーの色）を開いて基調色の赤を `gui.click(67, 167)` で押す → 窓を閉じて編成を出す。路線の作成は `pl.create_line(wt)`（戻り値は無い。`get_line_list()` で予定表の空の線を探す）。
- 夜の見た目・曲がり・坂でのすき間・色2 は見ていない（色2 は使わない）。

## 確かめたこと

- 会社の色の画素の数は、3 形・8 方向すべてで、マスク（`<変種>_mask.png`）の多数決で置き換わる画素の数と一致した（路面電車 s 471・sw 539・se 132・nw 124、市電 s 466・sw 532・se 132・nw 126、モノレール s 781・sw 884・se 240）。使った段は 2〜5（モノレールは帯の上の縁に段 6 が 168 画素）。
- 連結のすき間: `gap.trim_ends` で車体を前後 0.146m ずつ短くした。真横（sw）の外接枠が左右 1px ずつ狭くなった（3 形とも。路面電車の例: 幅 128〜207 が 129〜206）。`length` は変えていない。連結器の頭は 3 形とも無いので、胴は足していない。
- 窓の下の面の上端は窓の下端と同じ（路面電車 1.7m・市電 1.72m・モノレール 3.2m）。前は路面電車の帯の上が 1.5m・市電の緑の上が 1.62m・モノレールの帯が床の上 0.6m だった。
- 前後の面の肩から下 0.15m を屋根の色にする指定（`end_cap`）は、窓の下までしか色1 が無いので実質何もしない（電車 4 形と並びをそろえて残した）。
- 検査: `test_vehicle_tram`・`test_vehicle_monorail`（8 方向の会社の色の画素・真横の外接枠が決まりより狭いこと・会社の色の面の上が窓の下端と同じ）・`test_special_colors`（許可する色の集合。路面電車と市電は段 2〜5、モノレールは段 2〜6）が通った（`tools/run_tests.py` 全体で 68 ファイル 1270 件が通った）。
- Blender の描画は GPU（`PAK256_BLENDER_DEVICE` の既定）。3 形で数分。
