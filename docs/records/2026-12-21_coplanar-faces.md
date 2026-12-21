# 面の重なりを直した後の CPU と GPU の差（#799）

[#794](https://github.com/128-bit-net/pak256/issues/794) で、Blender の絵を GPU で描くようにしたとき、面の重なる 8 枚だけ CPU と GPU の差が大きかった（[2026-12-21_blender-gpu-diff.md](2026-12-21_blender-gpu-diff.md)）。原因は、別の部品の面が同じ平面で重なり、どちらが手前に出るかが CPU と GPU の交差の丸めで入れ替わることだった（2026-12-21 に `tools/blender/coplanar.py` で座標から確かめた。直した 8 枚と 5 枚は、見える重なりが直したあと 0 組になる。触らなかった物は下に書く）。モデルの部品の面を 6mm〜3cm（画素の 1/5 以下。検査の既定の幅 5mm より大きく）ずらして直した。外接枠・会社の色の面・数値は変えていない。

## 直した所

- `tools/blender/road_vehicle_parts.py`: 道路の車両の共通部品（運転室の窓枠と前照灯、荷台の床と縁、階段、杭）。
- `tools/blender/wagon_parts.py`: 貨車の共通部品（台車の側枠・弦・軸箱、緩衝梁と連結器の頭、平らな貨車の側ばり・柱・側板・縁・杭）。
- 物ごとの `blender/*.py`: 石炭貨車（床・妻の縁）、ディーゼル機関車 2 形の標準軌・広軌（運転室と屋根・前照灯・窓・踏み板）、log_truck・furniture_truck（下回りを荷台の枠の 1.5cm 内へ）。
- ディーゼル機関車 2 形の運転室の屋根の下端の暗い線は、運転室と屋根の同じ面の重なりが偶然作っていた。`eave`（屋根の面の 1cm 外・高さ 0.16m の決まった暗い茶）の帯にして残した。標準軌・広軌とも CPU と GPU で同じに出る。会社の色に塗り替えても変わらない。
- 共通の部品を直したので、8 枚のほかに log_truck・furniture_truck・post_truck・mail_van・mail_truck の 5 枚も変わった（同じ重なりを持つか、共通の部品の影響）。上記の 13 枚だけが変わり、ほかの 52 枚の PNG（42 本）は `redraw_check.py --blender --exact` を全部流して、コミット済みと同じことを確かめた。
- 触らなかった物: mail_truck の CPU と GPU の最大差 67 は、後ろの扉の合わせ目（幅 6cm で 1 画素に満たない）の画素の拾い方で、面の重なりではない（既定の幅の内。67 の画素は 4 つで、後ろの扉の縦線上。面の重なり `rdseam × stripeb` を直しても 67 のままだったので、この重なりが原因ではない）。mail_truck・mail_van には `rdseam × stripeb`・`roof × vent` などの重なりが残るが、CPU と GPU の差は 2 以下（mail_truck は上記の 67）なので触っていない。electric_loco_2 には見える重なり（`phi × plo`・`body × roof`）があるが、CPU と GPU の差は 2 以下で幅の内なので触っていない。

## 見える重なりの検査（`coplanar.py --all`）

直した物の全変種（8〜24）で 0 組（既定の幅 5mm）: 石炭トラック・log_truck・furniture_truck・post_truck・ディーゼル機関車 2 形（標準軌・広軌）・混載貨車 3 種・丸太貨車・石炭貨車。`--eps 0.012` では、5〜12mm の近い組（`cab × swf`・`hl × hlh`・`bedrim × bedside` など）が挙がるが、CPU と GPU の差が最大 2〜3 なので、そこまでは直していない。

## 測り

13 枚を CPU と GPU で描いた（Blender 4.5.16・RTX 4070 Ti）。「CPU 対 GPU」の列は、直した絵の CPU と GPU の差。「直す前と直した絵」の列は、今までのコミット済みの絵（直す前）と直した絵（GPU）の差で、直した部品の分だけ違うので既定の幅を超える物がある（絵を直したので当然）。入れ替わりは、透明と不透明が入れ替わった画素の数（区画は 16 四方の中の最大）。CPU 対 GPU の列は、全 13 枚が既定の幅で通る。

| 絵（objects/ の下） | CPU 対 GPU 最大 | 8 超 | 平均 | 区画の大差 | 直す前と直した絵 最大 | 8 超 | 平均 | 区画の大差 | 入れ替わり |
|---|---|---|---|---|---|---|---|---|---|
| vehicle/narrow/mixed_wagon/mixed_wagon.png | 2 | 0.00% | 0.20 | 0 | 91 | 10.62% | 3.31 | 15 | 79（区画 10） |
| vehicle/rail/coal_wagon/coal_wagon.png | 2 | 0.00% | 0.20 | 0 | 89 | 2.60% | 1.26 | 17 | 134（区画 8） |
| vehicle/rail/diesel_loco_2/diesel_loco_2.png | 2 | 0.00% | 0.22 | 0 | 85 | 3.39% | 1.38 | 30 | 0（区画 0） |
| vehicle/rail/log_wagon/log_wagon.png | 3 | 0.00% | 0.25 | 0 | 96 | 4.81% | 1.90 | 7 | 333（区画 12） |
| vehicle/rail/mail_van/mail_van.png | 2 | 0.00% | 0.19 | 0 | 60 | 0.89% | 0.49 | 2 | 39（区画 9） |
| vehicle/rail/mixed_wagon/mixed_wagon.png | 2 | 0.00% | 0.19 | 0 | 96 | 4.15% | 1.66 | 7 | 174（区画 12） |
| vehicle/road/coal_truck/coal_truck.png | 2 | 0.00% | 0.15 | 0 | 138 | 3.46% | 1.17 | 29 | 2（区画 1） |
| vehicle/road/furniture_truck/furniture_truck.png | 2 | 0.00% | 0.17 | 0 | 30 | 0.97% | 0.47 | 0 | 150（区画 8） |
| vehicle/road/log_truck/log_truck.png | 3 | 0.00% | 0.19 | 0 | 30 | 0.48% | 0.48 | 0 | 241（区画 8） |
| vehicle/road/mail_truck/mail_truck.png | 67 | 0.06% | 0.21 | 2 | 67 | 1.21% | 0.50 | 6 | 2（区画 1） |
| vehicle/road/post_truck/post_truck.png | 2 | 0.00% | 0.22 | 0 | 7 | 0.00% | 0.23 | 0 | 0（区画 0） |
| vehicle/wide/diesel_loco_2/diesel_loco_2.png | 2 | 0.00% | 0.22 | 0 | 83 | 3.23% | 1.20 | 25 | 0（区画 0） |
| vehicle/wide/mixed_wagon/mixed_wagon.png | 2 | 0.00% | 0.19 | 0 | 80 | 1.32% | 0.87 | 8 | 196（区画 12） |

## 前後の図

左から 今のコミット済みの絵・直した絵（CPU）・直した絵（GPU）・差（×8）。6 倍の拡大。

![混載貨車 3 種・丸太貨車](2026-12-21_coplanar-faces/zoom6x-1.jpg)

![石炭貨車・石炭トラック・ディーゼル機関車 2 形](2026-12-21_coplanar-faces/zoom6x-2.jpg)

等倍の 2 倍の図（左 今の絵、右 直した絵 GPU）。

![2 倍](2026-12-21_coplanar-faces/zoom2x.jpg)
