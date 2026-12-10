# 車止め・レール・路面の細部の寸法（#437）

[#437](https://github.com/128-bit-net/pak256/issues/437) の値と出どころ。値は 2026-12-10 にユーザーが決めた（判断 202）。案の比較は [#437 のコメント](https://github.com/128-bit-net/pak256/issues/437#issuecomment-7571591013)。

## 値

| 値 | 意味 | 値 | 出どころ |
|---|---|---|---|
| `rail.buffer_beam_w`・`leg_u0`・`leg_u1`・`head_w`・`plate_w` | 車止めの横の寸法 | 2.1・0.98・0.5・1.27・0.72（変えない） | AMI の 3.43・1.64・0.85・2.11・1.21 に軌間の比 0.59〜0.61 を掛けた値に当たる（比 1.5 ÷ 2.53 なら 2.03・0.97・0.50・1.25・0.72）。決めたときの記録は残っていない |
| `BUFFER_Z_SCALE` | 車止めの縦の倍率（レールの頭を基準） | **0.59**（新規） | 軌間の比 1.5 ÷ 2.53。灯りの上端は約 4.2 → 2.5m、受けの箱の中心は 2.30 → 約 1.4m、灯りの箱の中心は 3.78 → 約 2.2m（車両の高さは 4.3） |
| `road.wear_in`・`road.wear_out` | わだち 2 本の中心（道路の中心から） | 4.0・5.9（変えない） | 中点 4.95 は車両の中心。間隔 1.9 の元の決め方は不明（#329 から）。大型バスの左右の車輪の間隔（約 2m、検索で見た二次情報）と合う |
| `rail.foot` | レールの下端の高さ（AMI の描く道具の高さ） | 0.4（変えない） | まくらぎの上面（レールの頭の 0.2 下、`rail.top` 0.6 との差）に当たる |
| `rail.sleeper_h` | まくらぎの厚さ | 0.14（変えない） | [並まくらぎ](http://hosenwiki.com/index.php?title=%E4%B8%A6%E3%81%BE%E3%81%8F%E3%82%89%E3%81%8E)の厚さ 140mm と同じ（高さの倍率 1.20 は掛けていない） |
| `tram.edge_in` | 軌道敷の縁の明るい帯の内の端 | 1.2（変えない） | 帯の幅 0.4m は約 1.9px。AMI の `tram_parts.py` の注は約 1.5px |
| `catenary.beam_t` | 架線の腕の厚さ | 0.3（変えない） | 線路の架線は AMI の腕の厚さの既定 `CAT_MAST_ARM_T` と同じ値。路面軌道の腕は AMI の既定（`CAT_BEAM_T`、約 0.66m）より細くなる |
| 架線の `topspeed` | 線路・路面軌道の架線の速さ | **1100・500km/h**（前は 500・400） | AMI の `ami_dat.py` の `CATENARY_VALUES`・`TRAM_CATENARY_VALUES` と同じ。いちばん速い線路（AMI の 480km/h）より速く、線路を路面軌道より速くする |
| `TUNNEL_CLEARANCE` | 坑口を通る車両の空間 | 変えない | [入口の表](../../site/spec/canal-monorail-depot.md)と同じことを `tools/test_depot_dims.py` が確かめる |

## 変わった絵

- `pak256_rail.png` の 8 セル（地面の行き止まり 4 向き × 夏・雪）、`pak256_rail_elev.png` の 8 セル（高架の行き止まり）。橋のシートは車止めを描かないので変わらない。
- 架線は dat の速さだけが変わる。

## ゲームの画面

前は main（a94322d）の pak、後ろはこの変更の pak。右側通行、温暖と雪。

### 地面の行き止まり

![地面の車止め 温暖 等倍](2026-12-10_detail-dims-screens/buffer-temp-x1.png)
![地面の車止め 温暖 2 倍](2026-12-10_detail-dims-screens/buffer-temp-x2.png)
![地面の車止め 雪 等倍](2026-12-10_detail-dims-screens/buffer-snow-x1.png)
![地面の車止め 雪 2 倍](2026-12-10_detail-dims-screens/buffer-snow-x2.png)

### 高架の行き止まり

![高架の車止め 温暖 等倍](2026-12-10_detail-dims-screens/buffer-elev-temp-x1.png)
![高架の車止め 温暖 2 倍](2026-12-10_detail-dims-screens/buffer-elev-temp-x2.png)
![高架の車止め 雪 等倍](2026-12-10_detail-dims-screens/buffer-elev-snow-x1.png)
![高架の車止め 雪 2 倍](2026-12-10_detail-dims-screens/buffer-elev-snow-x2.png)

## 架線の張り替え

OTRP v64 で、線路（`pak256_rail`）の同じ区間に 2 つを順に張り（Ctrl 無し）、残った物を読んだ。

| 先に張った物 | 後に張った物 | 残った物 |
|---|---|---|
| 自前の路面軌道の架線（500） | 自前の線路の架線（1100） | 線路の架線（置き換わる） |
| 自前の線路の架線（1100） | 自前の路面軌道の架線（500） | 線路の架線（置き換わらない） |
| AMI の線路の壁 `ami_wall_rail_single`（1000） | 自前の線路の架線（1100） | 線路の架線（**壁が無くなる**） |
| AMI の線路の壁 `ami_wall_rail_single`（1000） | 自前の路面軌道の架線（500） | 壁（置き換わらない） |

## 確かめていないこと

- AMI の 2 枚の版の壁（`ami_wall_rail_twin`、1001km/h）の上に張る場合（試したのは 1 枚の版だけ）。
