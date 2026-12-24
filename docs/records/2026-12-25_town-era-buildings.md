# 年代の戸建て 6 種・商店 2 種・町工場 1 種（#1045・#1046）

2026-12-25。OTRP（`addon_check` の写し）、`flat_1024_left_3`。本家 125.0.1 では動かしていない。作り方の決まりは [buildings.md](../buildings.md) の「年代ごとの計画」と「向き」。

## 向き

9 種 × 道の 8 通りを `tools/layout_shot.py` で建てた。本体が選んだ番号は全部期待どおり: [layouts-a.png](2026-12-25_town-era-buildings/layouts-a.png)・[layouts-b.png](2026-12-25_town-era-buildings/layouts-b.png)。

## 街の画面（左が足す前、右が足した後。等倍）

街は撮るたびに育ち方が変わるので、左右で並びは一致しない。

- 昼: [town-day.png](2026-12-25_town-era-buildings/town-day.png)
- 冬（草の土地）: [town-winter-grass.png](2026-12-25_town-era-buildings/town-winter-grass.png)
- 冬（雪の台地）: [town-winter-snow.png](2026-12-25_town-era-buildings/town-winter-snow.png)
- 夜: [town-night.png](2026-12-25_town-era-buildings/town-night.png)
- 2015 年から育てた街（戸建て 6 種がそろう）: [town-2015.png](2026-12-25_town-era-buildings/town-2015.png)

## 数え

`tools/town_mix.py` で、9 種を外した組と今の組を、各 2 回育てて数えた。家と長屋の割合と隣が同じ絵の割合は [buildings.md](../buildings.md) の「年代ごとの計画」。

- 1990 年から育てて 2020 年まで続けた 8 都市（1 回）では、2010 年の戸建て 2 種は 0 棟。2015 年から育てた街（1 回）では 221 棟ずつ。
- 商店は `com` 1 が大きな街の 1% 未満なので、8 都市の合計でもほとんど建たない。

## pak の大きさ

街の建物の pak は約 12MB → 約 21MB、pak 全体（約 188MB）で約 5% 増えた。
