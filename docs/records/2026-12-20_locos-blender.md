# 機関車 4 両の絵を Blender で描き直したときの確かめ（#760）

2026-12-20。`pak256_steam_loco`・`pak256_electric_loco`・`pak256_wide_diesel_loco`・`pak256_narrow_diesel_loco`。OTRP、`F:\Simutrans\addon_check`、`flat_1024_left_3`（画面は右側通行にして撮った）。選んだ案と値は [art-style.md](../art-style.md) の 4.9。直したのは絵と、yaml の先頭の注釈だけで、値・大きさ・位置は変えていない。

## 運んだ量と収入

走らせて、4 両とも運んだ量と収入が 0 でないことを確かめた。どの場面も費用が収入より大きく利益は負だが（例: 蒸気は収入 10551・費用 43792）、値はこの直しで変えていない（収支の決まりは [balance.md](../balance.md)）。

| 機関車 | 場面 | 期間 | 運んだ量 | 収入 |
|---|---|---|---|---|
| 蒸気機関車 | `balance_run.py --scene coach --consist pak256_steam_loco,pak256_passenger_coach,…`（客車 3 両）、1930 年 | 24 か月の合計 | 旅客 2340 | 10551 |
| 電気機関車 | 同上（先頭は `pak256_electric_loco`。`--catenary 1`） | 24 か月の合計 | 旅客 1803 | 3980 |
| 広軌のディーゼル機関車 | 同上（`--wide 1 --year 1955 --consist pak256_wide_diesel_loco,pak256_wide_passenger_coach,pak256_wide_passenger_coach`） | 24 か月の合計 | 旅客 1940 | 3861 |
| 狭軌のディーゼル機関車 | `narrow_run.py --save flat_1024_left_3 --freight-chain`。狭軌の混載貨車 | 1 か月（先月） | 家具 48 | 104 |

## 画面

左が今（直す前の絵）、右が新。上が手前へ来る向き、下が奥へ行く向き。駅の間を走っている所で一時停止して撮った。2 倍の拡大。

電気機関車のパンタグラフと架線の重なり方は今の絵と同じ（架線がパンタグラフの上端を通り、車体には食い込まない）。

![蒸気機関車](2026-12-20_locos-blender-screens/steam.jpg)

![電気機関車](2026-12-20_locos-blender-screens/electric.jpg)

![広軌のディーゼル機関車](2026-12-20_locos-blender-screens/wide_diesel.jpg)

![狭軌のディーゼル機関車](2026-12-20_locos-blender-screens/narrow_diesel.jpg)
