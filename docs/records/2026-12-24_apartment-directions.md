# 集合住宅 2 種の向きを 8 つにしたときの確かめ（#1068）

集合住宅（`apartment`・`apartment_gable`）を `dims: 1,1,8` にした（2026-12-24）。作り方は [buildings.md](../buildings.md) の「向き」。

## ゲームの画面

- 道の 8 通り（南・東・北・西と角 4 通り）の升に建てた物。`tools/layout_shot.py` で撮った: [roads-all.png](2026-12-24_apartment-directions/roads-all.png)
- 道で囲った街区に敷き詰めた街: [夏](2026-12-24_apartment-directions/town-summer.png)・[夜](2026-12-24_apartment-directions/town-night.png)・[冬](2026-12-24_apartment-directions/town-winter.png)
- 前の版の pak で建てて保存し、新しい pak で開いた物: [old-save.png](2026-12-24_apartment-directions/old-save.png)

## 大きさ

`city.town_buildings.pak` は 6,754,166 → 9,962,622 バイト（1 種あたり約 1.6 MB）。

## 夜の灯りの画素数（番号 0〜7）

| 建物 | 画素 |
| --- | --- |
| `apartment` | 206・274・342・278・632・214・538・388 |
| `apartment_gable` | 360・274・399・361・483・393・361・413 |
