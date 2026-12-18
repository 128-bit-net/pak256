# 蒸気機関車と客車のゲームでの確かめ（#668）

2026-12-19。OTRP v64 の `F:\Simutrans\addon_check`（`sim-WinGDI64-OTRPv64.exe`）、保存データ `flat_1024_left_3`、1600x900、拡大 3。`tools/vehicle_check/rail_run.py --head pak256_steam_loco --coach pak256_passenger_coach --coaches 2 --cities`（60 タイルの直線の線路、駅 2 つ、街 2 つ）。

## 結果

- 蒸気機関車 + 客車 2 両の編成が、車庫から出て 2 つの駅の間を往復した。速さは 63 → 107 → 112（`speed` 112 まで上がる）で、客車に旅客が乗った（積載の値 2）。
- 煙 `pak256_smoke_steam` が、走っている間、機関車の後ろへ流れて出た。
- 煙突側が進行方向。連結（機関車 → 客車 → 客車）は離れず、継ぎ目の隙間も無い。

画面（走行中）: [convoy.png](2026-12-19_steam-loco-screens/convoy.png)、3 倍に拡大した切り抜き: [convoy_crop3x.png](2026-12-19_steam-loco-screens/convoy_crop3x.png)。

## 確かめていないこと

- 逆向き運転（炭水車が前になる）。
- 蒸気機関車で貨車（石炭・長物用・混載用）・郵便車を引く編成のゲームでの走り。連結の指定は検査で確かめた（`tools/test_vehicle_rail.py`）。
- 曲がり・坂での見え方。
- 蒸気の発車の音（仮に気動車の音を流用している）。
