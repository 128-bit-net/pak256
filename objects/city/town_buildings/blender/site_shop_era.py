"""年代別の商店 2 種と町工場（1950・1980 年〜）の敷地。MIT License。#1046。

ground.py が読む。<名前> は番号 0〜3、<名前>_corner は番号 4〜7。座標は升の中心が原点（x = 東、y = 南。m）で、番号 0（正面 +y）か番号 4（+y と +x が道）の向き。回すのは ground.py。角の形の寸法はモデルから読む。
- 敷地の端は ±12.3m。道への道だけ升の端（13.2m）まで。
- 高さ h・半径 r の物は、x と y が -13.2 + 1.23h より大きくないと、升の菱形の上の辺で切れる（r の分も見る）。角の形はどの辺も奥に来るので、4 辺とも同じだけ内側に置く。
- 看板の柱・車・煙突・タンクは、建物の手前に来る番号でも切れないように、建物のモデルにある。
"""
import shop_convenience as convenience
import shop_roadside as roadside
import workshop_vault as vault
from common import cyl
from parts_corner import outset, poly
from parts_ground import EDGE, H
from site_house_era import block, era_site, paint


def asphalt(s):
    return paint(s, "asphalt", (0.135, 0.135, 0.138), rough=0.95, noise=(2.0, 0.06), noise2=(0.25, 0.08, 0.4, 0.6))


@era_site
def shop_roadside(s):
    """色違いの舗石の前庭・丸い植え込み・ベンチ・広い入口"""
    s.box("pave", -10.6, 9.6, 2.8, 9.6, 0.05)
    s.ring("conc", (-5.6, 5.9, -4.6, 2.8), (0.8, 1.3, 0.8, 0.3), 0.04)
    for a, b in ((-10.4, -1.2), (5.4, 9.6)):                             # 舗装と花壇の間（番号 2・3 では裏から見えるので埋める）
        s.box("pave", a, b, 9.6, 10.0, 0.045)
    s.box("walk", 0.6, 4.0, 2.8, H, 0.075)
    pink = paint(s, "pink", (0.56, 0.33, 0.25))
    for i in range(6):                                                   # 市松の色石
        for j in range(2):
            if (i + j) % 2 == 0:
                block(s, pink, -9.0 + 1.6 * i, -7.4 + 1.6 * i, 6.3 + 1.6 * j, 7.9 + 1.6 * j, 0.0, 0.062)
    s.planter(-10.4, -1.2, 9.9, 11.7, 0.6, z=0.3, seed=3)
    s.planter(5.4, 9.6, 9.9, 11.7, 0.6, z=0.3, seed=5)
    s.bench(6.8, 8.2)
    s.hedge(8.4, 9.4, -7.6, 2.0, 0.85)


@era_site
def shop_roadside_corner(s):
    """舗石の前庭（街角の側）・市松の色石・2 本の道への入口・植え込み"""
    poly("site_conc", outset(roadside.CPLAN, 1.0), 0.0, 0.04, s.m["conc"], s.P)
    e, c = 11.0, 7.0                                                    # 街角の先は斜めに落として植え込みに（舗装を角へ向けない）
    i = roadside.CI - 0.6
    poly("site_pave", [(i, i), (e, i), (e, c), (c, e), (i, e)], 0.0, 0.05, s.m["pave"], s.P)
    for k, (x, y) in enumerate(((8.6, 10.6), (9.5, 9.5), (10.6, 8.6), (11.3, 11.3), (9.6, 11.4), (11.4, 9.6))):
        s.bush(x, y, 0.62, 0.7, k)
    s.box("walk", 3.4, 7.0, 8.0, H, 0.075)
    s.box("walk", 8.0, H, 3.4, 7.0, 0.075)
    pink = paint(s, "pink", (0.56, 0.33, 0.25))
    for i in range(5):
        for j in range(5):
            if (i + j) % 2 == 0 and max(i, j) >= 2 and i + j < 7:
                block(s, pink, 0.4 + 1.6 * i, 2.0 + 1.6 * i, 0.4 + 1.6 * j, 2.0 + 1.6 * j, 0.0, 0.062)
    s.planter(-1.4, 2.8, 10.0, 11.8, 0.6, z=0.3, seed=3)
    s.planter(10.0, 11.8, -1.4, 2.8, 0.0, z=0.3, seed=5)
    s.planter(-8.4, -2.2, 10.0, 11.8, 0.6, z=0.3, seed=7)
    s.planter(10.0, 11.8, -8.4, -2.2, 0.0, z=0.3, seed=9)
    s.bench(0.8, 8.7)
    s.hedge(-11.6, -10.6, -10.8, 6.0, 0.85)
    s.hedge(-10.2, 6.0, -11.6, -10.6, 0.85)


@era_site
def shop_convenience(s):
    """アスファルトの駐車場・白線・車止め・道沿いの低い植え込み"""
    asp = asphalt(s)
    stop = paint(s, "stop", (0.62, 0.61, 0.57))
    s.ring("conc", (-7.2, 7.2, -7.0, 0.8), (0.6, 1.2, 0.6, 0.3), 0.05)
    block(s, asp, -EDGE, EDGE, 2.0, EDGE, 0.0, 0.045)
    block(s, asp, -8.6, 5.6, EDGE, H, 0.0, 0.045)
    for i in range(6):                                                   # 区画の白線（2.9m ごと）
        x = -7.65 + 2.9 * i
        s.box("line", x - 0.13, x + 0.13, 3.4, 8.7, 0.062)
        if i < 5:
            block(s, stop, x + 0.7, x + 2.2, 3.15, 3.45, 0.0, 0.22)
    s.kerb((-EDGE, EDGE, 2.0, EDGE), gaps=(("+y", -8.6, 5.6), ("-y", -EDGE, EDGE)))
    s.planter(6.2, 12.0, 10.6, 12.1, 0.0, z=0.22)
    s.planter(-12.0, -9.0, 10.6, 12.1, 0.0, z=0.22)
    s.box("soil", 8.6, 11.9, -7.0, 1.7, 0.07)
    s.hedge(9.7, 10.8, -7.4, 1.4, 0.9)


@era_site
def shop_convenience_corner(s):
    """アスファルトの駐車場（2 つの道へ出入口）・区画の白線・街角の植え込みの島"""
    asp = asphalt(s)
    poly("site_conc", outset(convenience.CPLAN, 1.15), 0.0, 0.06, s.m["conc"], s.P)
    a = -2.9
    block(s, asp, a, EDGE, a, EDGE, 0.0, 0.045)
    block(s, asp, 5.0, 9.2, EDGE, H, 0.0, 0.045)
    block(s, asp, EDGE, H, 5.0, 9.2, 0.0, 0.045)
    stop = paint(s, "stop", (0.62, 0.61, 0.57))
    for i in range(4):                                                   # 翼の前の区画（+x の側の列）
        x = 3.4 + 2.9 * i
        s.box("line", x - 0.13, x + 0.13, -0.8, 4.4, 0.062)
        if i < 3:
            block(s, stop, x + 0.7, x + 2.2, -1.2, -0.9, 0.0, 0.22)
    for i in range(3):                                                   # もう一方の翼の前の区画
        y = 6.3 + 2.9 * i
        s.box("line", -0.6, 4.6, y - 0.13, y + 0.13, 0.062)
        if i < 2:
            block(s, stop, -1.0, -0.7, y + 0.7, y + 2.2, 0.0, 0.22)
    s.kerb((a, EDGE, a, EDGE), gaps=(("+y", 5.0, 9.2), ("+x", 5.0, 9.2), ("-y", a, 6.0), ("-x", a, 6.0)))
    s.kerb((9.3, 12.1, 9.3, 12.1), 0.34, 0.25)                             # 看板の島
    s.box("soil", 9.6, 11.8, 9.6, 11.8, 0.18)
    for i, (x, y) in enumerate(((9.95, 9.95), (11.45, 9.95), (9.95, 11.45), (11.45, 11.45))):
        s.bush(x, y, 0.42, 0.6, i)
    s.planter(-9.6, -3.4, 10.2, 11.8, 0.0, z=0.22)
    s.planter(10.2, 11.8, -9.6, -3.6, 0.0, z=0.22)
    s.box("conc", -11.9, -10.0, -5.2, -1.2, 0.062)
    s.box("soil", -9.8, 4.0, -12.2, -11.4, 0.07)
    s.hedge(-9.6, 3.8, -12.1, -11.3, 0.6)
    s.box("soil", -12.2, -11.4, -9.8, 4.0, 0.07)
    s.hedge(-12.1, -11.3, -9.6, 3.8, 0.6)


@era_site
def workshop_vault(s):
    """搬入口の前のコンクリート・砂利・鋼管の山・ドラム缶・木箱"""
    s.box("gravel", -10.6, 10.6, -6.6, 10.4, 0.04)
    s.box("yard", -5.6, 1.6, 4.6, H, 0.06)
    s.box("walk", 3.4, 5.1, 5.2, 10.4, 0.065)
    pipe = paint(s, "pipe", (0.27, 0.31, 0.35), piled=True, rough=0.45)
    for k, (dx, z) in enumerate(((0.0, 0.26), (0.5, 0.26), (1.0, 0.26), (1.5, 0.26), (0.25, 0.68), (0.75, 0.68), (1.25, 0.68), (0.5, 1.1), (1.0, 1.1))):
        cyl("pipe", 7.6, 8.0 + dx, z, 0.24, 4.6 + 0.2 * (k % 2), "x", pipe, verts=14, parent=s.P)
    for x in (5.8, 9.2):
        s.box("wood", x - 0.12, x + 0.12, 7.6, 9.9, 0.12)
    blue, red = paint(s, "drumb", (0.07, 0.17, 0.30), piled=True, rough=0.5), paint(s, "drumr", (0.45, 0.13, 0.06), piled=True, rough=0.5)
    for x, y, mt in ((-8.9, 6.0, blue), (-8.0, 6.2, blue), (-8.7, 6.95, red), (-7.7, 7.1, blue)):
        cyl("drum", x, y, 0.46, 0.38, 0.92, "z", mt, verts=16, parent=s.P)
    s.pallets(-8.2, 9.2, 3, 1.3)
    s.hedge(9.4, 10.4, -6.4, 3.6, 0.9)


@era_site
def workshop_vault_corner(s):
    """2 つの搬入口から道へのコンクリート・砂利・鋼管の山・ドラム缶・木箱"""
    poly("site_gravel", [(-11.4, -11.6), (11.4, -11.6), (11.4, 8.4), (8.6, 11.2), (-11.4, 11.2)], 0.0, 0.04, s.m["gravel"], s.P)
    for k, (x, y) in enumerate(((11.0, 10.0), (10.0, 11.0), (11.3, 11.3))):   # 街角の先は砂利を落として株に
        s.bush(x, y, 0.62, 0.7, k)
    s.box("yard", vault.CCX - 3.2, vault.CCX + 3.2, vault.CY1, H, 0.06)
    s.box("yard", vault.CX1, H, vault.CCY - 2.8, vault.CCY + 2.8, 0.061)
    s.box("walk", 0.5, 2.1, vault.COY1, H, 0.065)
    pipe = paint(s, "pipe", (0.27, 0.31, 0.35), piled=True, rough=0.45)
    for k, (dx, z) in enumerate(((0.0, 0.26), (0.5, 0.26), (1.0, 0.26), (1.5, 0.26), (0.25, 0.68), (0.75, 0.68), (1.25, 0.68), (0.5, 1.1), (1.0, 1.1))):
        cyl("pipe", 7.0, 8.4 + dx, z, 0.24, 4.6 + 0.2 * (k % 2), "x", pipe, verts=14, parent=s.P)
    for x in (5.2, 8.6):
        s.box("wood", x - 0.12, x + 0.12, 8.0, 10.3, 0.12)
    blue, red = paint(s, "drumb", (0.07, 0.17, 0.30), piled=True, rough=0.5), paint(s, "drumr", (0.45, 0.13, 0.06), piled=True, rough=0.5)
    for x, y, mt in ((9.4, 1.4, blue), (10.3, 1.6, blue), (9.6, 2.4, red), (10.5, 2.6, blue)):
        cyl("drum", x, y, 0.46, 0.38, 0.92, "z", mt, verts=16, parent=s.P)
    s.pallets(9.8, 4.8, 3, 1.3)
    s.pallets(-9.8, 8.8, 2, 1.3)
    s.pallets(-10.2, 7.0, 3, 1.2)
    s.hedge(-11.9, 10.8, -12.1, -11.5, 0.6)
    s.hedge(-12.1, -11.5, -11.2, 6.0, 0.6)
