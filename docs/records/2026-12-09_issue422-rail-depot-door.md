# 線路の車庫の入口を規格（8.0×7.6）にした前後の絵（#422）

`infra/rail/dims.json` に `depot.rail.door_w`（8.0）・`depot.rail.door_h`（7.6）を足して `pak256_rail_depot` を描き直した。足す前は AMI の既定（幅 約 9.0・高さ 約 8.8）だった。

- `redraw_check.py --infra --force --kind depot`（5 個の車庫を描き直し）で変わったのは `pak256_rail_depot.png` だけ（dat と、道路・路面軌道・運河・モノレールの車庫は変わらない）。
- ゲームは OTRP、検証環境 `F:\Simutrans\addon_check`、`flat_512_left_v64`（右側通行、x≥256 が雪）。`build/pak_infra` の `rail.pak256_rail`・`rail.pak256_rail_depot` を足し、前後とも同じ場面（南の出口・東の出口）を撮った。

トンネルの絵は変わらない（トンネルの口の寸法は `tools/ami_way_blender.py` の定数で、車庫の dims とは別）。この前の「線路の車庫の入口が規格でなく AMI の既定のまま」（[2026-12-04_canal-monorail.md](2026-12-04_canal-monorail.md)、#330）は、これで解消した。

## シート（上から 温帯の前・温帯の後・雪の前・雪の後。列は車庫の向き 3 つ。入口の見える向きが変わっている）

![シートの前後](2026-12-09_issue422-rail-depot-door/sheet_cmp.png)

## ゲーム（左が前、右が後）

南の出口・温帯（2 倍）: ![](2026-12-09_issue422-rail-depot-door/pair_south_warm_2x.png)

南の出口・雪（2 倍）: ![](2026-12-09_issue422-rail-depot-door/pair_south_snow_2x.png)

東の出口・温帯（2 倍）: ![](2026-12-09_issue422-rail-depot-door/pair_east_warm_2x.png)

東の出口・雪（2 倍）: ![](2026-12-09_issue422-rail-depot-door/pair_east_snow_2x.png)

等倍（拡大 3 の画面を 2 倍に引き伸ばして切り出し）: ![](2026-12-09_issue422-rail-depot-door/pair_south_warm.png) ![](2026-12-09_issue422-rail-depot-door/pair_south_snow.png) ![](2026-12-09_issue422-rail-depot-door/pair_east_warm.png) ![](2026-12-09_issue422-rail-depot-door/pair_east_snow.png)
