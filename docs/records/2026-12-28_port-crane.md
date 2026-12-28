# 港の荷役クレーン（#1393）

2026-12-28。荷さばき場の部品と岸壁の 2 種類を足した。仕様は [stations.md](../stations.md) の「港」と「港の荷さばき場の部品」。

## 画像

- [4 向き](2026-12-28_port-crane-screens/directions.jpg)
- [昼と雪](2026-12-28_port-crane-screens/day-snow.jpg)
- [夜](2026-12-28_port-crane-screens/night.jpg)

場面の台本は [scene.py](2026-12-28_port-crane-screens/scene.py)。

## 升より背の高い駅の物の作り方

- 絵は 2 段。上の段は、Blender のカメラを 1 升ぶん上へずらして描く（`parts_crane.py` の `with_upper`・`view`）。
- **本体は、空の高さより上を読まない。** 上の段が空の向きで、床の光の絵を高さ 2 に置くと、makeobj が `Entry ... ignored` を出し、夜の灯りが消える。光の絵は、上の段がある向きだけ高さ 2、ほかは高さ 1 に置く（`draw_ports.py`。`test_stations.py` が空の段を見る）。
- 表を直した後は `tools/build.py` の終了コードを見る。テストは警告を見ない。
