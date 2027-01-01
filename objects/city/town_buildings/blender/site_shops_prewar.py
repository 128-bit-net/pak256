"""1900 年から建つ商店と量販店の、時代の合う敷地。MIT License。#1701。

ground.py が読む。shop_prewar は番号 0〜3、shop_prewar_yard・store_yard は番号 1〜3 で足す裏。座標は升の中心が原点（正面 +y）。
白線・コンクリート・パレットは置かず、石畳（conc）・土（yard）・轍で作る（材質は site_works_prewar.py）。荷は建物のモデルの側。
"""
from parts_ground import EDGE, H
from site_works_prewar import ruts, works_site


@works_site
def shop_prewar(s):
    """店の前の敷石と鉢の植え込み・ベンチ（今の商店と同じ並び）。犬走りは石畳"""
    s.ring("conc", (-5.5, 5.5, -4.0, 4.0), 0.7, 0.05)
    s.box("pave", -6.6, 6.6, 4.0, 8.0, 0.06)
    s.box("kerb", -6.6, 6.6, 8.0, 8.34, 0.12)
    s.box("walk", -3.2, -0.6, 4.0, H, 0.13)
    for x in (-5.3, 4.6):
        s.planter(x - 0.95, x + 0.95, 6.3, 7.7, z=0.35)
    s.bench(1.6, 7.1)


@works_site
def shop_prewar_yard(s):
    """裏: 荷の戸の前の土の庭と轍、外階段から店の前への石畳の通路、奥の低い生け垣"""
    s.box("yard", -6.2, 6.5, -9.5, -4.6, 0.045)
    ruts(s, "-y", 2.6, -9.3, -4.9, 0.052)
    s.box("conc", -8.2, -6.2, -9.5, 8.0, 0.055)
    s.box("kerb", -8.54, -8.2, -9.5, 8.34, 0.12)
    s.box("kerb", -8.2, -6.6, 8.0, 8.34, 0.12)
    s.hedge(-8.4, 6.4, -10.6, -9.6, 0.7)


@works_site
def store_yard(s):
    """量販店の裏: 荷捌きの台の前の石畳、奥の植え込み"""
    s.box("conc", -8.6, -0.4, -EDGE + 0.36, -7.5, 0.055)
    s.planter(5.0, 11.7, -11.9, -10.2)
