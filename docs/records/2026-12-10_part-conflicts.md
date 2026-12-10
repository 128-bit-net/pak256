# 部材どうしの寸法の矛盾の直し（#438）

[#438](https://github.com/128-bit-net/pak256/issues/438) の直しと前後の見本。値は 2026-12-10 にユーザーが決めた（判断 209〜213。案と見本は [#438 の質問](https://github.com/128-bit-net/pak256/issues/438#issuecomment-7573477242)）。

## 直した値

| 部分 | 前 | 後 | 出どころ |
|---|---|---|---|
| 跳ね橋の道路の床の半幅 | 9.6 | 9.0 | 街の道路の縁石の外の端（[道路](../../site/spec/road.md)） |
| 跳ね橋の道路の欄干の高さ | 1.2 | 1.1 | [高架の欄干](../../site/spec/elevated.md) |
| 跳ね橋の線路の欄干の高さ | 1.2 | 1.84 | 床はレールの頭の約 0.74 下。上端がレールの頭から 1.1 になる |
| 跳ね橋の線路のまくらぎの長さ | 約 6.3（AMI の定数） | 2.8 | 線路の道の `rail.sleeper_len` |
| 道路の坑口の車両の空間の半幅 | 7.5 | 8.8 | 街どうしの道路の舗装の端。追い越される車の外の端 8.73 を覆わない |

## 線路の跳ね橋の両端（判断 216・217）

直しの途中で、線路の跳ね橋が地上の線路と途切れて見える、とユーザーから指摘があった（判断 216）。跳ね橋の奥の絵はタイル全体を覆い、灰色の床と白いレールを描くため。直す前の main でも同じ。判断 217 で、岸に線路の道の絵を写し、橋の上のレールを道の茶色にした（橋の上は鋼の床のまま）。閉じた絵の岸も同じ。

升の端に見えた白い点の線は、このシートの岸の床とレールの縁の半透明の画素が、透過色と混ざって残ったもの。岸の床を描かなくしたので消えた。

直さないもの: F-4（信号の土台と欄干の重なり。判断 213）、F-6（駅。駅の規格の issue で決める。判断 212）。道路の車庫の入口は 7.5 のまま。

## 前後の見本

前は main（`4abe448`）の絵、後はこの直しの絵から `tools/build.py` で組んだ pak。検証環境は `addon_check`、OTRP の exe の SHA256 は `d2f1c2114088415f0e4dfddd565ad42238d86a247dd16511127ad81ae0c599cf`、`flat_512_left_v64`、右側通行、2 倍の切り出しをさらに 2 倍。

| 絵 | 内容 |
|---|---|
| [f1_bridge_city.png](2026-12-10_part-conflicts-screens/f1_bridge_city.png)・[f1_bridge_inter.png](2026-12-10_part-conflicts-screens/f1_bridge_inter.png) | 道路の跳ね橋（街・街どうし） |
| [ends_after_ew.png](2026-12-10_part-conflicts-screens/ends_after_ew.png)・[ends_after_ns.png](2026-12-10_part-conflicts-screens/ends_after_ns.png) | 線路の跳ね橋（東西・南北）と両端の拡大 |
| [ends_after_tram.png](2026-12-10_part-conflicts-screens/ends_after_tram.png) | 路面軌道 × 運河。同じ物なので、岸に線路のバラストが出る |
| [ends_after_closed.png](2026-12-10_part-conflicts-screens/ends_after_closed.png) | 船が通る間の閉じた絵（シートの画素） |
| [f3_tunnel_front.png](2026-12-10_part-conflicts-screens/f3_tunnel_front.png) | 道路の坑口の手前の絵（シートの画素。赤が抜けた所） |
| [f3_mouth_e.png](2026-12-10_part-conflicts-screens/f3_mouth_e.png)・[f3_mouth_s.png](2026-12-10_part-conflicts-screens/f3_mouth_s.png) | ゲーム内の口。車がいないと見た目は変わらない |

坑口の中で車が追い越される場面は、ゲームで作って確かめていません（手前の絵の画素で確かめた）。
