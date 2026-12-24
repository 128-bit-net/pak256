"""やや大きな戸建て（house_wide）の敷地のうち、向きの番号 1〜7 の分。MIT License。#1120。

ground.py が TURNED に登録して読む: house_wide_yard は番号 1〜3 で番号 0 の敷地（ground.py の house_wide）に足す裏庭、house_wide_corner は番号 4〜7。
座標は升の中心が原点（x = 東、y = 南。m）で、番号 0（正面 +y）か番号 4（+y と +x が道）の向き。回すのは ground.py。
庭の木は建物のモデル（house_wide.py の TREE）にある。敷地に置くと、建物の手前に来る番号で切れるため。
"""
import house_wide as M
from parts_corner import outset, poly
from parts_ground import EDGE, H


def terrace(s, x0, x1, y1, door):
    """裏のテラス（舗石と縁石）・勝手口の前の石と踏み石・奥の低い生け垣。生け垣と木の下の土は、テラスの縁に付ける"""
    y0 = -EDGE + 1.3
    s.box("pave", x0, x1, y0, y1, 0.055)
    s.box("kerb", x1, x1 + 0.3, y0, y1, 0.12)
    s.box("soil", x1 + 0.3, x1 + 2.6, y0, y1, 0.07)
    for i in range(4):
        s.bush(x1 + 1.0 + 0.9 * (i % 2), y0 + 0.9 + 1.25 * i, 0.55, 0.7, i)
    tx, ty = M.TREE[:2]
    s.box("soil", tx - 1.5, x0, ty - 1.5, ty + 1.7, 0.075)
    s.box("slab", door - 0.8, door + 0.8, y1 - 0.75, y1 + 0.7, 0.065)
    s.bench(x0 + 2.2, y0 + 1.5)
    s.hedge(tx - 1.5, x1 + 2.6, y0 - 1.0, y0 + 0.05, 0.75)


def house_wide_yard(s):
    """番号 1〜3 で足す裏: テラスと、裏の窓の下・裏の軒の側の植え込み"""
    terrace(s, -5.6, 2.6, -5.2, 1.1)
    s.box("soil", 2.7, 6.0, -5.7, -4.5, 0.07)
    s.box("soil", -7.1, -6.0, -3.4, 3.6, 0.07)


def house_wide_corner(s):
    """角の戸建て: ポーチから 2 本の道へコンクリートの道、窓の下の植え込み、主屋の脇に砂利の駐車場所（番号 0 と同じ大きさ）、裏はテラス"""
    plan = [(M.CX0, M.CY0), (M.CX1, M.CY0), (M.CX1, M.CWY0), (M.CWX, M.CWY0), (M.CWX, M.CY1), (M.CX0, M.CY1)]
    poly("site_conc", outset(plan, 0.75), 0.0, 0.05, s.m["conc"], s.P)
    s.box("soil", M.CX0, M.CPATH - 1.05, M.CY1, M.CY1 + 1.2, 0.07)
    s.box("soil", M.CWX, M.CWX + 1.2, M.CWY0, M.CWY1 - 0.1, 0.07)
    s.box("soil", M.CX0 - 1.1, M.CX0, M.CY0 + 0.4, M.CY1 - 0.4, 0.07)
    s.box("soil", 1.5, M.CWX, M.CWY0 - 1.75, M.CWY0, 0.07)
    s.box("conc", M.CPATH - 1.0, M.CPATH + 1.0, M.CY1 + 0.2, H, 0.06)
    s.box("conc", M.CWX + 0.2, H, M.CWY1 + 0.05, M.CY1 - 0.25, 0.063)
    s.box("gravel", -11.9, -8.3, -1.6, H, 0.05)
    s.kerb((-12.2, -8.0, -1.9, H), 0.32, 0.12, gaps=(("+y", -12.6, -7.6),))
    s.box("slab", -11.3, -8.9, -0.7, -0.35, 0.16)
    for i, (x, y, q) in enumerate(((9.4, 6.6, 0.85), (10.7, 7.4, 0.7), (9.5, 8.1, 0.65), (0.4, 9.4, 0.7), (-0.9, 10.2, 0.6))):
        s.bush(x, y, q, q * 1.15, i)
    terrace(s, -5.6, 1.4, -5.3, 0.0)
