# 戦前向きの集合住宅の見本

2026-12-27。[#1290](https://github.com/128-bit-net/pak256/issues/1290)。本番の絵（`objects/city/town_buildings/apartment.png`）は変えていない。見本は、1900 年の街の見た目（[#1325](https://github.com/128-bit-net/pak256/issues/1325)）でユーザーに見せて決める。

黄土のれんがに淡い石の 1 階・階の帯・軒の蛇腹・隅石、縦長の上げ下げ窓、正面の箱の張り出し窓 2 つ、屋上は階段の小屋・煙突・天窓・水の樽・換気の筒。大きさ・敷地・5 階は今の建物と同じ。

夏の昼と夜（正面の 1 向き、ゲームの色、3 倍）:

![戦前向きの集合住宅の見本](2026-12-27_apartment-prewar-screens/sample.png)

8 向き・夏冬・灯りのシート: [sheet.png](2026-12-27_apartment-prewar-screens/sheet.png)。描いた台本の写し: [apartment.py](2026-12-27_apartment-prewar-screens/apartment.py)（今の `objects/city/town_buildings/blender/apartment.py` を書き換えた物）。

本番に使うときは、灯りの画素が増える（正面は 206 → 515）ので、`tools/test_town_buildings.py` の `LIGHT_PIXELS` を直す。
