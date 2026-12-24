"""タイル張りの集合住宅の、向きの番号 1〜7 の敷地（舗装・植え込み・通路）。MIT License。#1051。

ground.py が読む（番号 0〜3 の表の敷地は ground.py の apartment_tile）。座標は升の中心が原点で、番号 0 か 4 の向き。建物の寸法はモデルから読む。
生け垣と植え込みは、舗装の縁の縁石に付ける（芝の上に離すと、浮いて見える）。
"""
import apartment_tile as m
from parts_corner import poly
from parts_ground import EDGE, H

IN = EDGE - 0.02   # 縁石の内側の舗装の端（ground.py と同じ）
FRONT = -8.62      # 番号 0 の敷地の、奥の縁石の外の縁


def apartment_tile_yard(s):
    """裏（番号 1〜3 だけ。番号 0 では建物の後ろ）: 勝手口から道への通路、駐輪場、生け垣と低い木の庭"""
    doors = [a - 0.95 for a in m.BACK_BAY]
    s.box("pave", -IN, IN, -IN, FRONT - 0.02, 0.041)
    s.kerb((-EDGE, EDGE, -EDGE, FRONT + 0.32), gaps=(("+y", -EDGE, EDGE), *(("-y", a - 1.0, a + 1.0) for a in doors)))
    for a in doors:
        s.box("walk", a - 1.0, a + 1.0, -H, m.Y0, 0.135)                 # 奥の縁石（高さ 0.12m）をまたぐ
    # 建物の際の土。通路と室外機の前は空ける
    edges = [m.X0, *(v for a in doors for v in (a - 1.05, a + 3.0)), m.X1]
    for x0, x1 in zip(edges[::2], edges[1::2]):
        s.box("soil", x0, x1, m.Y0 - 1.25, m.Y0, 0.07)
    for y0, y1 in ((m.Y0 + 0.2, m.END_MID - 1.0), (m.END_MID + 1.0, m.Y1 - 1.0)):
        s.box("soil", m.X0 - 1.25, m.X0, y0, y1, 0.07)
    s.box("walk", -IN + 0.34, m.X0, m.END_MID - 0.9, m.END_MID + 0.9, 0.065)
    # 道沿いの植え込み（縁石の内側）
    for x0, x1 in ((-11.95, doors[0] - 1.4), (doors[0] + 1.4, doors[1] - 1.4), (doors[1] + 1.4, 11.95)):
        s.planter(x0, x1, -11.95, -10.6, z=0.2)
    s.bench(-0.6, -9.6)
    for k in range(4):                                                   # 駐輪場の白い枠
        x = 6.2 + 1.4 * k
        s.box("line", x - 0.17, x + 0.17, -10.4, -8.9, 0.053)


def apartment_tile_corner(s):
    """角の形（番号 4〜7）: 塔の玄関から升の角へ石の道、廊下と +x の出入口から道への道、道沿いの植え込み。中庭は土の庭・ベンチ・駐輪場"""
    gc, g, mid, back = sum(m.CGAP) / 2, 9.4, m.CMID, m.CENDS["-y"][1]
    s.box("pave", -IN, IN, -IN, IN, 0.04)
    s.kerb((-EDGE, EDGE, -EDGE, EDGE), gaps=(("+y", gc - 1.0, gc + 1.0), ("+y", g, EDGE - 0.34), ("+x", mid - 1.0, mid + 1.0), ("+x", g, EDGE - 0.34),
                                             ("-y", back - 0.9, back + 0.9)))
    # 玄関の道: 対角線に沿う幅 3.8m。端は升の 2 辺に接する
    a, b, e, k = m.CTP / 2 ** 0.5, 1.9 / 2 ** 0.5, H - 2.2 * 2 ** 0.5, H - 2.2
    poly("site_walk", [(a - b, a + b), (k - 2 * b, k), (e, H), (H, H), (H, e), (k, k - 2 * b), (a + b, a - b)], 0.0, 0.135, s.m["walk"], s.P)
    s.box("walk", gc - 1.0, gc + 1.0, m.CE, H, 0.065)
    s.box("walk", m.CE, H, mid - 1.0, mid + 1.0, 0.065)
    for x0, x1 in ((m.CO, gc - 1.05), (gc + 1.05, m.CT0 - 0.1)):         # 廊下の前の土と縁石
        s.box("soil", x0, x1, m.CE, m.CE + 1.5, 0.07)
        s.box("kerb", x0, x1, m.CE + 1.5, m.CE + 1.84, 0.13)
    s.planter(-11.95, gc - 1.4, 10.5, 11.95, z=0.2)                      # 道沿いの植え込み（縁石の内側）
    s.planter(gc + 1.4, 7.6, 10.5, 11.95, z=0.2)
    s.planter(10.5, 11.95, -11.95, mid - 1.4, z=0.2)
    s.planter(10.5, 11.95, mid + 1.4, 7.6, z=0.2)
    for side, (_, d) in m.CENDS.items():                                 # 妻の植え込みの土と、通用口の前の道（-y は升の端まで）
        def put(mt, a0, a1, b0, b1, z):
            s.box(mt, *((a0, a1, b0, b1) if side == "-y" else (b0, b1, a0, a1)), z)
        for a0, a1 in ((m.CN + 0.3, d - 1.0), (d + 1.0, m.CE - 0.3)):
            put("soil", a0, a1, m.CO - 1.3, m.CO, 0.07)
        put("walk", d - 0.9, d + 0.9, -H if side == "-y" else -EDGE + 0.34, m.CO, 0.065)
    s.box("soil", -9.8, -5.9, -9.8, -5.9, 0.07)                          # 中庭の庭
    s.kerb((-10.1, -5.6, -10.1, -5.6), 0.3, 0.13)
    for i, (x, y) in enumerate(((-9.1, -6.6), (-6.6, -9.1), (-6.6, -6.6), (-9.1, -9.1))):
        s.bush(x, y, 0.65, 0.7, i)
    s.bench(-7.8, -4.5)
    for k in range(4):                                                   # 駐輪場の白い枠
        s.box("line", -3.6, -1.6, -6.9 + 1.4 * k, -6.56 + 1.4 * k, 0.052)
