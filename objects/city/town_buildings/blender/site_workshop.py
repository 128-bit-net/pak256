"""町工場（workshop）の、番号 1〜3 で足す裏の敷地と、番号 4〜7（角の形）の敷地。MIT License。#1120。

ground.py が読む。番号 0 の敷地（砂利・搬入口の前の土間・パレット）は ground.py の workshop。座標は升の中心が原点（x = 東、y = 南。m）で、番号 0 か番号 4 の向き。
回すのは ground.py。角の形の寸法はモデルから読む。
- 敷地の端は ±12.3m。搬入口から道への土間だけ升の端（13.2m）まで。
- 高さ h・半径 r の物は、x と y が -13.2 + 1.23h より大きくないと、升の菱形の上の辺で切れる（r の分も見る）。
- 建物の手前に来る番号でも切れないように、高い物（差し掛け・ボンベ・ドラム缶）は建物のモデルにある。ここには高さ 1m までの物だけを置く。
"""
import workshop as W
from parts_corner import outset, poly
from parts_ground import EDGE, H
from site_house_era import era_site


@era_site
def workshop_yard(s):
    """裏の材料置き場: 砂利、通用口の前の石、差し掛けの下の土間、パレット、奥の低い生け垣"""
    x0, y0 = -W.W / 2, -W.D / 2
    s.box("gravel", -9.9, 9.6, -10.6, y0 - 0.5, 0.04)
    s.box("gravel", -9.9, x0 - 0.5, y0 - 0.5, 4.4, 0.04)
    s.box("gravel", -x0 + 0.5, 9.6, y0 - 0.5, -3.6, 0.04)                # 番号 0 の砂利との間
    s.box("conc", W.SX0 - 0.4, W.SX1 + 0.4, y0 - W.SD - 0.5, y0 - 0.3, 0.06)
    s.box("slab", -1.75, -0.15, y0 - 2.0, y0, 0.07)                      # -y の通用口
    s.box("slab", x0 - 2.0, x0, -0.05, 1.55, 0.07)                       # -x の通用口
    s.pallets(-5.6, -8.6, 3)
    s.pallets(-4.0, -8.9, 2)
    s.pallets(7.2, -8.4, 3)
    s.hedge(-9.8, 9.5, -11.4, -10.5, 0.7)


@era_site
def workshop_corner(s):
    """2 つの搬入口から道への土間、建物の周りの砂利、街角の植え込み、中庭のパレット"""
    plan = [(W.AX0, W.AY1), (W.AX1, W.AY1), (W.AX1, W.AY0), (W.BX1, W.AY0), (W.BX1, W.BY0), (W.BX0, W.BY0), (W.BX0, W.AY0), (W.AX0, W.AY0)]
    c = 7.4                                                              # 街角の先は斜めに落として植え込みに
    e = 10.6
    poly("site_gravel", [(-e, -11.4), (e, -11.4), (e, c), (c, e), (-e, e)], 0.0, 0.04, s.m["gravel"], s.P)
    poly("site_conc", outset(plan, 0.6), 0.0, 0.05, s.m["conc"], s.P)
    s.box("yard", W.ASH - 2.9, W.ASH + 2.9, W.AY1, H, 0.06)
    s.box("yard", W.BX1, H, W.BSH - 2.6, W.BSH + 2.6, 0.061)
    s.box("slab", -2.0 - 0.7, -2.0 + 0.9, W.AY1, W.AY1 + 2.0, 0.07)
    s.box("slab", W.AX0 - 1.7, W.AX0, 0.95, 2.55, 0.07)
    s.box("slab", -5.4, -3.8, W.AY0 - 2.0, W.AY0, 0.07)
    for i, (x, y) in enumerate(((10.0, 8.7), (9.3, 9.4), (8.6, 10.1), (10.3, 9.9))):
        s.bush(x, y, 0.62, 0.7, i)
    s.pallets(2.6, 8.9, 2)
    s.pallets(4.4, 8.4, 4)
    s.pallets(8.9, 3.4, 3)
    s.pallets(8.9, 1.9, 4)
    s.pallets(-8.6, -8.6, 3)
    s.pallets(-7.0, -8.9, 2)
    s.hedge(-11.4, -10.5, -11.2, 6.4, 0.7)
    s.hedge(-10.4, 6.6, -12.0, -11.1, 0.7)
