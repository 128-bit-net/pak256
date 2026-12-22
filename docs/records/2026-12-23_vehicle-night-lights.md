# 線路の車両の夜の灯り（2026-12-23）

[#963](https://github.com/128-bit-net/pak256/issues/963)。標準軌の旅客車両と機関車に、客室の側窓・前照灯・尾灯の灯りを入れた。決まりは [player-color.md](../player-color.md) の「夜と灯りの色」、足し方は [blender-art.md](../blender-art.md) の「夜の灯り」。

## ゲームの画面

左が昼、右が夜。ゲームの画面を 3 倍にした。明るさは `daynight_level`（昼 0・夜 4。`day_night_shift = 0` のとき効く。本体の `display/simview.cc`）で固定した。

電車（電動車と付随車の 5 両）。中間の電動車の前照灯は、つなぎ目に 1 画素ほど見える。

![電車](2026-12-23_vehicle-night-lights/emu_day_night.png)

気動車（気動車・付随車・気動車）。

![気動車](2026-12-23_vehicle-night-lights/dmu_day_night.png)

## 気動車の前照灯

世代 1 の気動車の前照灯は屋根の上にある。屋根の灯りを光らせると、後ろに付く気動車の灯りが編成の途中の屋根に白い点として浮いた。屋根の灯具は形を残して光らせず、前の端の腰に小さい灯りを 2 つ足して光らせた。
