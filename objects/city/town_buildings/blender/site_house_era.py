"""年代別の戸建て 6 種（1950・1980・2010 年〜）の敷地。MIT License。#1045。

ground.py が読む。<名前> は番号 0〜3、<名前>_corner は番号 4〜7。座標は升の中心が原点（x = 東、y = 南。m）で、番号 0（正面 +y）か番号 4（+y と +x が道）の向き。回すのは ground.py。角の形の寸法はモデルから読む。
- 敷地の端は ±12.3m。道への道だけ升の端（13.2m）まで。
- 高さ h・半径 r の物は、x と y が -13.2 + 1.23h より大きくないと、升の菱形の上の辺で切れる（r の分も見る）。角の形はどの辺も奥に来るので、4 辺とも同じだけ内側に置く。
- 高い物（木・物干し）は、番号 0 だけ敷地に置く。番号 1〜7 では建物の手前に来て切れるので、建物のモデルの側にある。
"""
import functools

import house_bungalow as bungalow
import house_dormer as dormer
import house_flat_roof as flat
import house_garage as garage
import house_solar as solar
import house_split_roof as split

import bpy

from common import box
from parts import bmat
from parts_corner import outset, poly
from parts_ground import F, H


def clear_paths(s):
    """冬: 除雪した道・敷石・白線にも、雪を斑に残す"""
    if s.winter:
        for k in ("walk", "slab", "line"):
            F.snowy(s.m[k], s.P, 0.90, scale=0.30, bare=0.85, band=(0.42, 0.54))


def settle(s):
    """株・生け垣の、地面より下の部分をつぶす（敷地の絵は地面を写さないので、残すと根元に黒い点が並ぶ）"""
    for o in s.P.children:
        if o.type == "MESH" and any(m and m.name.startswith(("s_leaf", "s_veg", "s_red", "s_yel")) for m in o.data.materials):
            M = o.matrix_basis
            inv = M.inverted()
            for v in o.data.vertices:
                p = M @ v.co
                if p.z < 0.02:
                    p.z = 0.02
                    v.co = inv @ p


def era_site(lay):
    """年代別の敷地に共通の仕上げ（前に clear_paths、後に settle）"""
    @functools.wraps(lay)
    def run(s):
        clear_paths(s)
        lay(s)
        settle(s)
    return run


def paint(s, name, color, piled=False, **kw):
    """この敷地だけの色の材質。冬は雪を混ぜる（piled: 除雪しない置いた物。雪を厚く残す）"""
    made = "s2_" + name in bpy.data.materials
    m = bmat("s2_" + name, color, s.P, **dict(dict(rough=0.8, noise=(3, 0.1)), **kw))
    if s.winter and not made:
        if piled:
            F.snowy(m, s.P, 0.9)
        else:
            F.snowy(m, s.P, 0.88, scale=0.30, bare=0.85, band=(0.42, 0.54))
    return m


def block(s, m, x0, x1, y0, y1, z0, z1):
    return box("site2", x0, x1, y0, y1, z0, z1, m, parent=s.P)


def fork(s, a, w, mt, z):
    """入り隅の玄関の前から、2 本の道へ 1 本ずつまっすぐ出る敷石（幅 w m、内側の縁が a）。升の角へは向かわない"""
    b = a + w
    poly("site_path", [(a, a), (H, a), (H, b), (b, b), (b, H), (a, H)], 0.0, z, s.m[mt], s.P)


def fence(s, x0, x1, y0, y1):
    """白い柵（番号 0 と同じ）"""
    white = paint(s, "white", (0.80, 0.80, 0.77), rough=0.6)
    lx = x1 - x0 > y1 - y0
    n = round((x1 - x0 if lx else y1 - y0) / 0.62)
    for z in (0.26, 0.58):
        block(s, white, x0, x1, y0, y1, z, z + 0.1)
    for i in range(n + 1):
        t = i / n
        x, y = (x0 + (x1 - x0) * t, (y0 + y1) / 2) if lx else ((x0 + x1) / 2, y0 + (y1 - y0) * t)
        block(s, white, x - 0.15, x + 0.15, y - 0.15, y + 0.15, 0.0, 0.84)


@era_site
def house_bungalow(s):
    """菜園の畝・物干し・敷石の道・裏の生け垣"""
    s.ring("gravel", (-6.5, 6.5, -4.8, 4.0), 1.15, 0.05)
    s.box("walk", -2.6, -0.4, 6.2, H, 0.08)                              # 玄関への明るい敷石
    s.box("soil", -11.6, -3.7, 6.7, 11.7, 0.07)                          # 菜園
    for i, y in enumerate((7.3, 8.6, 9.9, 11.2)):
        s.box("soil", -11.3, -4.0, y - 0.36, y + 0.36, 0.24, 0.06)
        for k in range(8):
            s.bush(-10.8 + 0.91 * k, y, (0.34, 0.42, 0.30, 0.40)[i], (0.5, 0.75, 0.45, 0.65)[i], i)
    if not s.winter and not s.layout:
        bungalow.laundry(s.P, bungalow.LAUNDRY)
    s.hedge(8.6, 9.7, -11.6, 5.6, 0.9)
    if not s.layout:                                                     # 番号 1〜3 は建物のモデルの側
        s.tree(*bungalow.TREE)


@era_site
def house_bungalow_corner(s):
    """玄関から 2 本の道への敷石・菜園の畝・物干しの下の砂利・裏の生け垣"""
    poly("site_gravel", outset(bungalow.CPLAN, 1.15), 0.0, 0.05, s.m["gravel"], s.P)
    fork(s, 1.9, 1.8, "walk", 0.08)
    s.box("soil", -11.4, 0.4, 8.5, 12.0, 0.07)
    for i, y in enumerate((9.1, 10.3, 11.5)):
        s.box("soil", -11.1, 0.1, y - 0.36, y + 0.36, 0.24, 0.06)
        for k in range(12):
            s.bush(-10.7 + 0.92 * k, y, (0.34, 0.42, 0.30)[i], (0.5, 0.75, 0.45)[i], i)
    if not s.winter:                                                     # 物干しの下の砂利（冬は物干しごと外す）
        s.box("gravel", 9.4, 11.8, -8.2, 0.2, 0.045)
    s.hedge(-11.9, 7.4, -11.9, -10.9, 0.85)
    s.hedge(-11.9, -10.9, -10.6, 7.2, 0.85)
    for i, (x, y) in enumerate(((8.6, 9.6), (9.8, 8.8), (9.9, 10.2), (5.6, 10.8), (10.8, 5.6))):
        s.bush(x, y, 0.65, 0.75, i)


@era_site
def house_dormer(s):
    """白い柵で囲んだ前庭・花壇・まっすぐな道"""
    s.ring("soil", (-5.6, 5.4, -4.4, 4.0), (0.4, 1.2, 0.4, 1.2), 0.07)
    s.box("walk", -1.0, 0.8, 4.0, H, 0.09)
    fence(s, -11.0, -1.3, 11.45, 11.55)
    fence(s, 1.1, 11.0, 11.45, 11.55)
    fence(s, 10.95, 11.05, -6.0, 10.9)
    s.flowers(-10.4, -1.7, 9.7, 10.9, 3)
    s.flowers(1.5, 10.2, 9.7, 10.9, 6)
    if not s.layout:                                                     # 番号 1〜3 は建物のモデルの側
        s.tree(*dormer.TREE)
    s.bush(-9.6, 4.6, 0.9, 1.1)
    s.bush(-8.6, 5.6, 0.7, 0.8)


@era_site
def house_dormer_corner(s):
    """白い柵で囲んだ前庭・花壇・玄関から 2 本の道への敷石"""
    poly("site_soil", outset(dormer.CPLAN, 1.15), 0.0, 0.05, s.m["soil"], s.P)
    a, w = 1.3, 1.7
    fork(s, a, w, "walk", 0.09)
    g0, g1 = a - 0.35, a + w + 0.35
    fence(s, -11.2, g0, 11.45, 11.55)
    fence(s, g1, 11.2, 11.45, 11.55)
    fence(s, 11.45, 11.55, -11.0, g0)
    fence(s, 11.45, 11.55, g1, 11.0)
    s.flowers(-10.6, g0 - 0.3, 9.7, 10.9, 3)
    s.flowers(g1 + 0.3, 7.4, 9.7, 10.9, 6)
    s.flowers(9.7, 10.9, -9.8, g0 - 0.3, 4)
    s.flowers(9.7, 10.9, g1 + 0.3, 6.4, 8)
    s.hedge(-11.9, 9.8, -11.9, -10.9, 0.85)
    s.hedge(-11.9, -10.9, -10.6, 10.4, 0.85)


@era_site
def house_garage(s):
    """車庫の前のコンクリートの広い道・玄関への敷石・刈り込みの植え込み"""
    s.ring("conc", (-6.8, 6.9, -4.8, 2.2), (0.5, 1.2, 0.5, 0.3), 0.04)
    s.box("conc", 2.75, 6.75, 1.4, H, 0.06)                              # 車庫の前
    s.box("walk", -0.6, 1.4, 2.2, 7.6, 0.075)
    s.box("walk", 1.4, 2.75, 6.0, 7.6, 0.075)
    s.box("soil", -6.6, -1.2, 4.8, 6.1, 0.07)
    s.box("kerb", -6.6, -1.2, 6.1, 6.4, 0.13)
    s.planter(-11.6, 1.9, 10.5, 12.2, 0.0, z=0.22)
    s.hedge(9.6, 10.8, -8.6, 9.8, 0.95)
    if not s.layout:                                                     # 番号 1〜3 は建物のモデルの側
        s.tree(*garage.TREE)


@era_site
def house_garage_corner(s):
    """玄関から +y の道への敷石・車庫から +x の道へのコンクリート・低い植え込み"""
    plan = [(garage.CX0, garage.CY0), (garage.CGX0, garage.CY0), (garage.CGX0, garage.CGY0), (garage.CGX1, garage.CGY0), (garage.CGX1, garage.CY0),
            (garage.CX1, garage.CY0), (garage.CX1, garage.CY1), (garage.CWX1, garage.CY1), (garage.CWX1, garage.CWY),
            (garage.CWX0, garage.CWY), (garage.CWX0, garage.CY1), (garage.CX0, garage.CY1)]
    poly("site_conc", outset(plan, 1.1), 0.0, 0.04, s.m["conc"], s.P)
    gc = (garage.CGY0 + garage.CY0) / 2
    s.box("conc", garage.CGX1, H, gc - 2.0, gc + 2.0, 0.06)
    s.box("walk", 1.5, 3.4, garage.CWY, H, 0.08)
    s.box("walk", 3.4, H, 5.0, 6.7, 0.075)
    s.planter(-11.9, 0.4, 10.5, 12.1, 0.0, z=0.22)
    s.planter(10.5, 12.1, -3.4, 4.0, 0.0, z=0.22)
    s.planter(5.4, 12.1, 10.5, 12.1, 0.0, z=0.22)
    s.hedge(-11.9, -10.8, -11.6, 6.0, 0.9)
    s.hedge(-10.4, 6.0, -11.9, -10.8, 0.9)


@era_site
def house_split_roof(s):
    """カーポートの前の道・弧に並ぶ踏み石・木製の縁の花壇"""
    s.ring("gravel", (-6.8, 4.4, -4.6, 4.4), (0.4, 0.4, 0.4, 1.1), 0.05)
    s.box("conc", 4.75, 8.3, -3.6, H, 0.06)
    s.box("line", 6.42, 6.62, 3.4, 12.9, 0.072)
    s.steps(0.2, 5.6, H, w=1.7)
    for x0, x1 in ((-11.2, -6.9), (-6.3, -2.0)):
        s.box("wood", x0, x1, 8.0, 10.6, 0.34)
        s.box("soil", x0 + 0.25, x1 - 0.25, 8.25, 10.35, 0.36, 0.3)
        for i in range(4):
            s.bush(x0 + 0.85 + 0.88 * i, 8.85 + 0.75 * (i % 2), 0.55, 0.95, i)
    if not s.layout:                                                     # 番号 1〜3 は建物のモデルの側
        s.tree(*split.TREE)
    s.bush(10.2, -1.0, 0.9, 1.0)
    s.bush(10.6, 0.5, 0.7, 0.8)


@era_site
def house_split_roof_corner(s):
    """玄関から +y の道への踏み石・カーポートから +x の道へのコンクリート・木の縁の花壇"""
    s.ring("gravel", (split.CWX0, split.CWX1, split.CWY0, split.CWY1), (1.1, 0.3, 1.1, 1.1), 0.05)
    block(s, s.m["gravel"], split.CWX1 + 0.3, split.CEX1 + 0.3, split.CEY0 - 1.1, split.CEY0 + 0.3, 0.0, 0.05)
    block(s, s.m["gravel"], split.CWX1 + 0.3, split.CEX1 + 0.6, split.CEY1 - 0.3, split.CEY1 + 1.2, 0.0, 0.05)
    s.box("conc", split.CEX1 + 0.3, H, split.CPY0 - 0.1, split.CPY1 + 0.1, 0.06)
    yc = (split.CPY0 + split.CPY1) / 2
    s.box("line", 7.4, 12.9, yc - 0.1, yc + 0.1, 0.072)
    s.steps(-0.4, 2.6, H, w=1.7)
    for x0, x1 in ((-11.4, -7.1), (-6.5, -2.2)):
        s.box("wood", x0, x1, 8.6, 11.2, 0.34)
        s.box("soil", x0 + 0.25, x1 - 0.25, 8.85, 10.95, 0.36, 0.3)
        for i in range(4):
            s.bush(x0 + 0.85 + 0.88 * i, 9.45 + 0.75 * (i % 2), 0.55, 0.95, i)
    s.box("wood", 8.8, 11.4, -1.4, 3.4, 0.34)
    s.box("soil", 9.05, 11.15, -1.15, 3.15, 0.36, 0.3)
    for i in range(4):
        s.bush(9.65 + 0.75 * (i % 2), -0.5 + 0.95 * i, 0.55, 0.95, i)
    for i in range(3):
        s.bush(5.0 + 1.0 * i, 10.6 - 0.5 * (i % 2), 0.6, 0.75, i)
    s.hedge(-11.9, -10.9, -11.4, 6.4, 0.85)
    s.hedge(-10.5, 9.0, -11.9, -10.9, 0.85)


@era_site
def house_flat_roof(s):
    """大判の舗装の前庭・駐車場所・細い草の帯・1 本の木"""
    s.ring("gravel", (-6.6, 6.6, -4.4, 2.6), (0.5, 0.5, 0.5, 0.5), 0.04)
    s.box("conc", 1.75, 6.8, -1.6, H, 0.06)
    for i in range(4):                                                   # 大判の敷石
        s.box("slab", -1.9, 0.8, 4.0 + 2.3 * i, 5.95 + 2.3 * i, 0.07)
    s.box("soil", -6.6, -2.7, 2.6, 3.9, 0.07)
    dark = paint(s, "dark", (0.13, 0.135, 0.145))
    block(s, dark, -11.4, -2.8, 10.4, 10.75, 0.0, 0.7)                      # 低い塀と、その内側の草
    block(s, dark, -11.4, -11.05, 3.0, 10.4, 0.0, 0.7)
    s.box("soil", -11.05, -2.8, 9.0, 10.4, 0.10)
    for i in range(9):
        s.bush(-10.5 + 0.92 * i, 9.7, 0.44, 0.9, 1)
    if not s.layout:                                                     # 番号 1〜3 は建物のモデルの側
        s.tree(*flat.TREE)
    for i in range(6):
        s.bush(8.4, -3.6 + 1.9 * i, 0.5, 0.75, i)


@era_site
def house_flat_roof_corner(s):
    """玄関から +y の道への大判の敷石・駐車場所から +x の道へのコンクリート・低い塀と草の帯・裏の中庭"""
    s.ring("gravel", (flat.CO + 0.3, flat.CF - flat.CSET, flat.CI + 0.3, flat.CF - flat.CSET), (0.5, 0.9, 0.5, 0.9), 0.04)
    s.box("conc", flat.CI + 0.4, H, flat.CO + 0.1, flat.CPK, 0.06)
    for i in range(3):
        s.box("slab", -2.3, 0.5, 6.95 + 2.12 * i, 8.75 + 2.12 * i, 0.07)
    dark = paint(s, "dark", (0.13, 0.135, 0.145))
    for x0, x1 in ((-11.6, -3.4), (1.6, 11.6)):
        block(s, dark, x0, x1, 11.3, 11.65, 0.0, 0.7)
        s.box("soil", x0, x1, 9.9, 11.3, 0.10)
        for i in range(round((x1 - x0) / 0.92)):
            s.bush(x0 + 0.5 + 0.92 * i, 10.6, 0.44, 0.9, 1)
    block(s, dark, 11.3, 11.65, 0.2, 9.9, 0.0, 0.7)
    s.box("soil", 9.9, 11.3, 0.2, 9.9, 0.10)
    for i in range(10):
        s.bush(10.6, 0.7 + 0.92 * i, 0.44, 0.9, 1)
    block(s, dark, -11.65, -11.3, -11.3, 11.3, 0.0, 0.7)
    block(s, dark, -11.3, 6.0, -11.65, -11.3, 0.0, 0.7)
    s.box("slab", -7.6, -3.2, -2.6, 0.4, 0.06)                            # 中庭のテラス
    for i, (x, y) in enumerate(((-10.1, -5.4), (-9.6, -4.2), (-5.6, -10.0), (-1.0, -9.8), (0.2, -10.1), (-10.0, 2.6), (-10.0, 3.9))):
        s.bush(x, y, 0.65, 0.85, i)


@era_site
def house_solar(s):
    """EV の駐車場所（芝の目地の舗装）・玄関への道・デッキの前の庭"""
    s.ring("gravel", (-5.2, 6.0, -4.7, 3.9), (0.5, 1.2, 0.5, 0.4), 0.05)
    for x in (-8.7, -7.1):                                             # 車の下: 2 本のコンクリートと、間の芝
        s.box("conc", x - 0.55, x + 0.55, 1.0, H, 0.06)
    s.box("conc", -9.3, -6.5, 1.0, 2.0, 0.055)
    s.box("walk", -3.6, -1.6, 3.9, H, 0.07)
    s.planter(0.2, 11.4, 10.4, 12.1, 0.0, z=0.25)
    if not s.layout:                                                     # 番号 1〜3 は建物のモデルの側
        s.tree(*solar.TREE, solar.LEAVES[0])
    s.bush(8.9, 8.7, 0.75, 0.9)
    s.bush(7.7, 9.2, 0.55, 0.7)


@era_site
def house_solar_corner(s):
    """玄関から +y の道への短い敷石・EV の駐車場所から +x の道へのわだち・低い植え込み"""
    poly("site_gravel", outset(solar.CPLAN, 1.0), 0.0, 0.05, s.m["gravel"], s.P)
    for y in (-5.4, -3.8):                                             # 車の下: 2 本のコンクリートと、間の芝
        s.box("conc", solar.CF + 0.4, H, y - 0.55, y + 0.55, 0.06)
    s.box("conc", solar.CF + 0.4, solar.CF + 1.4, -4.9, -4.3, 0.055)
    s.box("walk", -2.5, -0.5, solar.CF, H, 0.07)
    s.planter(0.6, 11.9, 10.6, 12.1, 0.0, z=0.25)
    s.planter(-11.9, -3.6, 10.6, 12.1, 0.0, z=0.25)
    s.planter(10.6, 12.1, -1.8, 7.0, 0.0, z=0.25)
    s.hedge(-11.9, -10.9, -11.4, 8.8, 0.85)
    s.hedge(-10.5, 8.0, -11.9, -10.9, 0.85)
