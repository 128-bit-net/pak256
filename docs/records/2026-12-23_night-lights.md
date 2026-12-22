# 夜の灯りと建物の動きの試し（2026-12-23）

[#938](https://github.com/128-bit-net/pak256/issues/938)。事務所（街の建物）に夜の窓の灯りと屋上のファンの動きを、路線バスに窓と灯火の灯りを入れた。灯りの色と置き方の決まりは [player-color.md](../player-color.md) の「夜と灯りの色」、足し方は [blender-art.md](../blender-art.md) の「夜の灯り」。

## 事務所の前後

左が前、中が後、右が灯りの無い集合住宅を手前と奥に置いた形。ゲームの画面を 1.6 倍にした。

![夏](2026-12-23_night-lights/office_summer.png)
![冬](2026-12-23_night-lights/office_winter.png)
![雪](2026-12-23_night-lights/office_snow.png)

縮小した画面。

![縮小](2026-12-23_night-lights/office_zoomout.png)

屋上のファンのコマ（手前の絵が 4 コマ、奥の絵が 1 コマ、animation_time 150）。

![ファン](2026-12-23_night-lights/office_fan.png)

## 路線バスの前後

ゲームの画面（等倍）。走っている所を撮った。

![昼・夕方・夜](2026-12-23_night-lights/bus_game.png)

窓の形（8 向き。3 倍と等倍）。

![窓](2026-12-23_night-lights/bus_windows.png)

## 広げるときの手順

1. モデルで灯る面を `common.light_mat` にする（建物は `VARIANTS` のコマも決める）。
2. 描くスクリプトで灯りのある描き方にする（建物は `render_buildings.py` の `LIT`。道路の車両は `road_vehicle` がそのまま重ねる）。
3. 描き直して、ゲームで昼・夕方・夜を見る。

- 1 種あたりの時間: 今回は路線バスが約 1 時間、事務所は仕組み作りと合わせて約 2 時間だった。次の 1 種は、描画とゲームでの確認を含めて 1 時間前後の見込み。
- 難しい物: 2 マス以上や上の段のある建物（奥の絵の扱い）、駅・停留所（建物を選ぶ窓で奥の絵だけが出る）、線路などの車両（`render.vehicle` は灯りの印を読まないので、つなぐ直しが要る）。
