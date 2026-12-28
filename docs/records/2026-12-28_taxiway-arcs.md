# 誘導の線の曲がりを弧にする

[#1467](https://github.com/128-bit-net/pak256/issues/1467)。決まりは [airport.md](../airport.md) の「舗装の絵」。

## 案の比べ

弧の半径 0.5 升（案 A）と 0.35 升（案 B）を描き、ゲームで比べて A を選んだ（2026-12-28、進捗管理）。飛行機の通り道にいちばん近く、1/2 の表示でも弧と中の線が分かれて読め、滑走路の口で黄色が白い破線に長く重ならない。

![左から前・案 A・案 B（大型、等倍）](2026-12-28_taxiway-arcs-screens/compare.png)

## 確かめ

昼・夜・雪の等倍と、地図の 4 向きで、大型と小型の十字・T 字・曲がり・滑走路の口（2 升続く所を含む）・誘導線付きのエプロン・一方通行の矢印を付けた T 字を撮った。線の切れ・直角の残り・舗装からのはみ出しは無い。誘導路には夜の灯の絵が無いので、夜は線が舗装と同じように暗くなる。

![昼の画面](2026-12-28_taxiway-arcs-screens/day.png)

## サイトの画面の撮り直し

線が写る 6 枚を撮り直した。

| 画像 | 撮り方 | 切り出し |
|---|---|---|
| air-airport・air-plane・air-apron・air-large-airliner | [#940 の site_shoot.py](2026-12-22_airport-pavement-redraw/site_shoot.py) | [crop.py](2026-12-28_taxiway-arcs-screens/crop.py)（箱は前の回と同じ。飛んでいる機だけ選び直した） |
| air-large | [#914 の shoot.py](2026-12-22_spec-screens/shoot.py) の airlarge | 同上 |
| air-heliport | [#1239 の site_shots.py](2026-12-26_v0200-prep/site_shots.py) のヘリポートだけ | [site_crop.py](2026-12-26_v0200-prep/site_crop.py) の該当の箱と同じ |
