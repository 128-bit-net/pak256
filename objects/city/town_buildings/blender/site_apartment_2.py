"""切妻の集合住宅と戦前向きの集合住宅（apartment）の、向きの番号 1〜7 の敷地（舗装・植え込み・通路）。MIT License。#1068。

ground.py が読む（番号 0 の敷地は ground.py の apartment_gable・apartment）。座標は升の中心が原点で、番号 0 か 4 の向き。建物の寸法はモデルから読む。
生け垣と植え込みは、舗装の縁の縁石に付ける（芝の上に離すと、浮いて見える）。
"""
import apartment as a
import apartment_gable as g
from parts_corner import poly
from parts_ground import EDGE, H

IN = EDGE - 0.02   # 縁石の内側の舗装の端（ground.py と同じ）


def _back_strip(s, front, door):
    """番号 0 の敷地の奥の縁石（外の縁が front）から升の奥の縁までの舗装。勝手口 door の前は、升の端まで道を伸ばす"""
    s.box("pave", -IN, IN, -IN, front - 0.02, 0.041)
    s.kerb((-EDGE, EDGE, -EDGE, front + 0.32), gaps=(("+y", -EDGE, EDGE), ("-y", door - 1.0, door + 1.0)))


def apartment_gable_yard(s):
    """裏（番号 1〜3 だけ）: 勝手口から道への通路、窓の下の土、雁行でできた奥の角の庭（木は建物の側）、中の棟の通用口の前の道"""
    y0, d, e = g.BLOCKS[2][2], g.BACK_DOOR, g.END_DOOR
    _back_strip(s, -10.62, d)
    s.box("walk", d - 1.0, d + 1.0, -H, y0, 0.135)
    for x0, x1 in ((-5.4, 1.0), (5.8, 9.6)):
        s.box("soil", x0, x1, y0 - 1.3, y0, 0.07)
    s.box("soil", -11.9, -6.2, -11.9, -4.4, 0.15)
    for i, (x, y) in enumerate(((-11.0, -11.0), (-9.4, -11.1), (-7.8, -11.0), (-11.1, -5.4), (-7.2, -5.4))):
        s.bush(x, y, 0.75, 0.85, i)
    s.bench(-7.8, -9.2)
    s.box("walk", -EDGE + 0.34, g.BLOCKS[1][0], e - 0.9, e + 0.9, 0.065)
    s.box("soil", g.BLOCKS[0][0] - 1.3, g.BLOCKS[0][0], 2.7, 8.0, 0.07)


def apartment_gable_corner(s):
    """角の形（番号 4〜7）: 2 つの玄関と妻の通用口から道への道、角の棟の前の植え込み。中庭は土の庭・ベンチ・駐輪場"""
    t, n, e = g.TC, g.ND, g.NED
    s.box("pave", -IN, IN, -IN, IN, 0.04)
    s.kerb((-EDGE, EDGE, -EDGE, EDGE), gaps=(("+y", t - 1.7, t + 1.7), ("+x", n - 1.5, n + 1.5), ("-y", e - 0.9, e + 0.9)))
    s.box("walk", t - 1.7, t + 1.7, g.TY, H, 0.065)
    s.box("walk", g.CF, H, n - 1.5, n + 1.5, 0.065)
    s.box("walk", e - 0.9, e + 0.9, -H, g.CO, 0.065)
    # 窓の下の土と縁石
    for x0, x1 in ((g.CO, t - 1.75), (t + 1.75, g.CN)):
        s.box("soil", x0, x1, g.CF, g.CF + 1.4, 0.07)
        s.box("kerb", x0, x1, g.CF + 1.4, g.CF + 1.72, 0.13)
    for y0, y1 in ((g.CO, n - 1.55), (n + 1.55, 0.4)):
        s.box("soil", g.CF, g.CF + 1.4, y0, y1, 0.07)
        s.box("kerb", g.CF + 1.4, g.CF + 1.72, y0, y1, 0.13)
    s.box("soil", g.CO - 1.3, g.CO, g.CN + 0.3, g.CF - 0.3, 0.07)
    # 道沿いの植え込み（縁石の内側）。角は空けて、2 つの道から入れる
    s.planter(-11.95, t - 2.2, 10.5, 11.95, z=0.2)
    s.planter(t + 2.2, 8.4, 10.9, 11.95, z=0.2)
    s.planter(10.5, 11.95, -11.95, n - 2.0, z=0.2)
    s.planter(10.9, 11.95, n + 2.0, 8.4, z=0.2)
    s.box("soil", -9.4, -5.4, -9.4, -5.4, 0.07)                          # 中庭の庭（木は建物の側）
    s.kerb((-9.7, -5.1, -9.7, -5.1), 0.3, 0.13)
    for i, (x, y) in enumerate(((-8.6, -6.2), (-6.2, -8.6), (-6.2, -6.2), (-8.6, -8.6))):
        s.bush(x, y, 0.65, 0.7, i)
    s.bench(-7.4, -3.9)
    s.box("walk", g.WD - 0.9, g.WD + 0.9, -1.8, g.CN, 0.065)
    s.box("walk", -1.8, g.CN, g.NCD - 0.9, g.NCD + 0.9, 0.065)
    for k in range(4):                                                   # 駐輪場の白い枠
        s.box("line", -2.6 + 1.0 * k, -2.32 + 1.0 * k, -11.3, -9.6, 0.052)


def apartment_yard(s):
    """集合住宅（apartment）の裏（番号 1〜3 だけ）: 階段室の戸から道への通路、窓の下の土、物置き場の砂利と生け垣、妻の通用口の前"""
    y0, d, e = -a.D / 2, a.STAIR, a.END_DOOR
    _back_strip(s, -7.6, d)
    s.box("walk", d - 1.2, d + 1.2, -H, y0 - a.STAIR_D, 0.135)
    s.box("soil", -10.8, -1.6, y0 - 1.2, y0, 0.07)
    s.box("soil", 4.4, 10.8, y0 - 1.2, y0, 0.07)
    s.planter(-11.95, d - 1.7, -11.95, -10.5, z=0.2)
    s.planter(d + 1.7, 7.4, -11.95, -10.5, z=0.2)
    s.bench(-4.4, -9.2)
    for k in range(3):                                                   # 駐輪場の白い枠
        s.box("line", 8.4 + 1.3 * k, 8.72 + 1.3 * k, -11.4, -9.4, 0.053)
    s.box("walk", -EDGE + 0.34, -a.W / 2, e - 0.9, e + 0.9, 0.065)


def apartment_corner(s):
    """集合住宅（apartment）の角の形（番号 4〜7）: 角の玄関から升の角へ石の道、+x の入口と妻の通用口から道への道、道沿いの植え込み。中庭は生け垣と木の庭"""
    c, e, st, k0 = a.CDOOR, a.CEND, a.CSTAIR, 9.4
    s.box("pave", -IN, IN, -IN, IN, 0.04)
    s.kerb((-EDGE, EDGE, -EDGE, EDGE), gaps=(("+y", k0, EDGE - 0.34), ("+x", c - 1.4, c + 1.4), ("+x", k0, EDGE - 0.34), ("-y", e - 0.9, e + 0.9)))
    # 玄関の道: 対角線に沿う幅 3.6m。端は升の 2 辺に接する
    m, b, q, k = a.CFP / 2 ** 0.5, 1.8 / 2 ** 0.5, H - 2.2 * 2 ** 0.5, H - 2.2
    poly("site_walk", [(m - b, m + b), (k - 2 * b, k), (q, H), (H, H), (H, q), (k, k - 2 * b), (m + b, m - b)], 0.0, 0.135, s.m["walk"], s.P)
    s.box("walk", a.CE, H, c - 1.4, c + 1.4, 0.065)
    s.box("walk", e - 0.9, e + 0.9, -H, a.CO, 0.065)
    s.box("soil", a.CO, a.CLX, a.CE, a.CE + 1.2, 0.07)                   # 窓の下の土
    for y0, y1 in ((a.CO, c - 1.45), (c + 1.45, 5.0)):
        s.box("soil", a.CE, a.CE + 1.2, y0, y1, 0.07)
    s.box("soil", a.CO - 1.2, a.CO, a.CN + 0.3, a.CE - 0.3, 0.07)
    s.planter(-11.95, -3.6, 10.7, 11.95, z=0.2)                          # 道沿いの植え込み（縁石の内側）
    s.planter(-2.6, 6.6, 10.7, 11.95, z=0.2)
    s.planter(10.7, 11.95, -11.95, c - 1.9, z=0.2)
    s.planter(10.7, 11.95, c + 1.9, 6.6, z=0.2)
    s.box("soil", -10.2, -5.0, -10.2, -5.0, 0.07)                        # 中庭の庭（木は建物の側）
    s.kerb((-10.5, -4.7, -10.5, -4.7), 0.3, 0.13)
    s.hedge(-10.0, -5.2, -10.1, -9.1, 0.7)
    s.hedge(-10.1, -9.1, -8.9, -5.2, 0.7)
    s.bench(-7.2, -3.6)
    s.box("walk", st - 1.1, st + 1.1, -2.6, a.CN - a.STAIR_D, 0.065)
