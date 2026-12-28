"""戦前の戸建て 4 種（house_porch・house_annex・house_veranda・house_hip）の敷地。MIT License。#1475。

ground.py が読む。<名前> は番号 0〜3、<名前>_corner は番号 4〜7。座標は升の中心が原点（x = 東、y = 南。m）で、番号 0（正面 +y）か番号 4（+y と +x が道）の向き。
回すのは ground.py。高さのある物を置ける範囲の決まりは site_house_era.py の先頭。
- 番号 0〜3 の道は、玄関の前の短い敷石だけ（同じ家が並んでも、升の端まで伸びる線がくり返さないように）。番号 4〜7 は、2 本の道（house_hip は升の角）まで踏み石を並べる（切れ目の無いコンクリートの道は、角ごとに明るい X 字に見える）。
- 番号 6 は道の側が家の裏に隠れる。踏み石・花・低木は、先だけが屋根の上に出るので置かない（hidden）。
- 木は、番号 0 だけ敷地に置く。番号 1〜7 は建物のモデルの側（手前に来ても建物に切られない）。
"""
import house_annex as annex
import house_hip as hipped
import house_porch as porch
import house_veranda as veranda
from parts_corner import outset, poly
from parts_ground import H
from site_house_era import era_site


def beds(s, *rects):
    """壁際の植え込みの土"""
    for r in rects:
        s.box("soil", *r, 0.07)


def bushes(s, *places):
    for i, (x, y, q) in enumerate(places):
        s.bush(x, y, q, q * 1.1, i)


def patch(s, x0, x1, y0, y1, nx, ny):
    """菜園（低い葉の列）"""
    s.box("soil", x0, x1, y0, y1, 0.08)
    for i in range(nx):
        for j in range(ny):
            s.bush(x0 + (i + 0.5) * (x1 - x0) / nx, y0 + (j + 0.5) * (y1 - y0) / ny, 0.4, 0.42, j)


def hidden(s):
    """道の側が家の裏に隠れる番号か"""
    return s.layout == 6


def pitches(q0, q1, d=1.0, pitch=1.52):
    """q0 から q1 までに並ぶ踏み石の (始め, 終わり)。最後の 1 枚が q1 で終わるよう、すき間を少し広げる"""
    n = int((q1 - q0 - d) / pitch) + 1
    step = (q1 - q0 - d) / max(1, n - 1)
    return [(q0 + step * i, q0 + step * i + d) for i in range(n)]


def stones(s, side, a, q0, w=1.3):
    """升の端までの踏み石。side の向きへ q0 から並べる（a は列の中心、w は幅）"""
    if hidden(s):
        return
    for b0, b1 in pitches(q0, H):
        s.box("slab", *((a - w / 2, a + w / 2, b0, b1) if side == "+y" else (b0, b1, a - w / 2, a + w / 2)), 0.062)


@era_site
def house_porch(s):
    """段の前の敷石 1 枚と両脇の花、左の脇の低い生け垣、裏に砂利の庭"""
    m, d = porch, porch.Y1 + porch.PD
    s.ring("conc", (m.X0, m.X1, m.Y0, d), 0.6, 0.05)
    beds(s, (-1.4, m.X1, d, d + 1.2), (m.X1, m.X1 + 1.2, -4.0, 2.7), (m.X0 - 1.2, m.X0, -3.6, 1.5), (-4.2, -1.2, m.Y0 - 1.2, m.Y0), (1.2, 4.2, m.Y0 - 1.2, m.Y0))
    s.box("slab", m.DX - 1.05, m.DX + 1.05, d + 0.4, d + 1.9, 0.06)
    s.flowers(m.DX - 2.5, m.DX - 1.25, d + 0.5, d + 2.6, 3)
    s.hedge(-9.6, -8.6, -5.0, 5.6, 0.75)
    s.box("gravel", -3.4, 3.4, -9.2, m.Y0 - 1.2, 0.04)
    s.bench(1.6, -7.6)
    bushes(s, (8.9, 6.2, 0.8), (10.0, 7.4, 0.7), (8.6, 7.7, 0.6))
    if not s.layout:
        s.tree(9.6, -2.4, 4.2, 1.6, 22)


@era_site
def house_porch_corner(s):
    """2 つの戸の前の敷石から 2 本の道への踏み石、裏の 2 辺の土と菜園"""
    m = porch
    poly("site_conc", outset(m.CPLAN, 0.7), 0.0, 0.05, s.m["conc"], s.P)
    a, d = m.CDX, m.CI + m.PD
    s.box("conc", m.CI, m.CF + 0.7, m.CI, d + 0.7, 0.045)
    s.box("conc", m.CI, d + 0.7, d + 0.7, m.CF + 0.7, 0.045)
    s.box("slab", d + 0.4, a + 0.65, d + 0.4, a + 0.65, 0.065)          # 2 つの列が交わる所は 1 枚の敷石
    for side in ("+y", "+x"):
        stones(s, side, a, a + 1.17)
    beds(s, (m.CO, m.CI - 0.3, m.CF, m.CF + 1.2), (m.CF, m.CF + 1.2, m.CO, m.CI - 0.3), (m.CO + 0.3, 3.6, m.CO - 1.2, m.CO), (m.CO - 1.2, m.CO, m.CO + 0.3, 3.6))
    s.flowers(a + 1.2, a + 2.4, 7.2, 11.4, 4)
    patch(s, -10.6, -8.2, -3.6, 1.2, 2, 4)
    s.hedge(-5.0, 3.6, -10.2, -9.2, 0.75)
    bushes(s, (7.6, 6.2, 0.8), (6.4, 7.2, 0.7))   # これより角へ寄せると、番号 6 で屋根の谷の上に葉が出る


@era_site
def house_annex(s):
    """玄関の前の敷石 1 枚、下屋の前の砂利の作業場とベンチ、右の奥に菜園"""
    m = annex
    s.ring("conc", (m.X0, m.X1, m.Y0, m.Y1), 0.6, 0.05)
    s.ring("conc", (m.X1 - 0.3, m.AX, m.AY0, m.AY1), 0.6, 0.045)
    beds(s, (-1.7, m.X1, m.Y1, m.Y1 + 1.2), (1.9, 4.4, m.AY1, m.AY1 + 1.2), (m.AX, m.AX + 1.2, -3.2, 2.1), (m.X0 - 1.2, m.X0, -3.5, 3.7), (-4.7, 0.9, m.Y0 - 1.2, m.Y0))
    s.box("slab", m.DX - 1.05, m.DX + 1.05, m.Y1 + 1.4, m.Y1 + 2.9, 0.06)
    s.box("gravel", 1.6, 6.4, m.AY1 + 1.2, 7.4, 0.045)
    s.bench(4.4, 5.9)
    patch(s, 7.6, 11.0, 0.4, 5.6, 3, 4)
    s.hedge(-6.0, 5.6, -10.4, -9.4, 0.75)
    bushes(s, (-8.6, 5.6, 0.85), (-9.8, 6.8, 0.7), (-8.4, 7.2, 0.6))
    if not s.layout:
        s.tree(-8.8, -1.6, 4.3, 1.6, 27)


@era_site
def house_annex_corner(s):
    """玄関から +y の道へ、離れの前から +x の道への踏み石。裏に菜園"""
    m = annex
    poly("site_conc", outset([(m.CX0, m.CY0), (m.CX1, m.CY0), (m.CX1, m.BY0), (m.BX, m.BY0), (m.BX, m.BY1), (m.CX1, m.BY1), (m.CX1, m.CY1), (m.CX0, m.CY1)], 0.6),
         0.0, 0.05, s.m["conc"], s.P)
    stones(s, "+y", m.CDX, m.BY1 + 1.7)
    stones(s, "+x", m.BY1 + 3.72, m.CDX + 1.17)                          # +y の列の 2 枚目から分かれる
    beds(s, (m.CX0, -0.1, m.CY1, m.CY1 + 1.2), (3.1, m.BX, m.BY1, m.BY1 + 1.2), (m.BX, m.BX + 1.2, -3.6, 1.2), (m.CX0 - 1.2, m.CX0, -4.4, 3.3), (m.CX0 + 0.2, -0.8, m.CY0 - 1.2, m.CY0),
         (2.8, 5.2, m.BY0 - 1.2, m.BY0))
    patch(s, 1.4, 6.4, -9.4, -6.6, 4, 2)
    s.hedge(-10.0, -9.0, -3.6, 5.4, 0.75)
    if not hidden(s):
        s.flowers(3.2, 4.5, 7.0, 11.4, 4)
        bushes(s, (8.4, 8.0, 0.85), (9.7, 9.0, 0.7), (7.2, 9.4, 0.65))


@era_site
def house_veranda(s):
    """段の前の広い敷石、ベランダの前の芝に丸い花壇、左の奥に生け垣"""
    m, d = veranda, veranda.Y1 + veranda.VD
    s.ring("conc", (m.X0, m.X1, m.Y0, m.WY), 0.6, 0.05)
    beds(s, (m.WX0, m.WX1 - 0.1, m.WY, m.WY + 1.25), (1.7, m.X1, d + 0.05, d + 1.3), (m.X1, m.X1 + 1.2, -4.5, 1.4), (m.X0 - 1.2, m.X0, -4.2, 0.9),
         (-5.6, -3.2, m.Y0 - 1.2, m.Y0), (0.4, 5.7, m.Y0 - 1.2, m.Y0))
    s.box("slab", m.DX - 1.2, m.DX + 1.2, d + 0.4, d + 2.6, 0.06)
    s.flowers(3.4, 6.6, 7.7, 9.2, 7)
    s.kerb((3.1, 6.9, 7.4, 9.5), 0.28, 0.13)
    s.hedge(-7.6, 7.0, -11.2, -10.2, 0.8)
    s.box("gravel", -4.4, 3.2, -9.6, m.Y0 - 1.2, 0.04)
    s.bench(1.4, -8.0)
    bushes(s, (-8.6, 7.4, 0.9), (-9.8, 8.4, 0.7), (-8.0, 8.8, 0.65))
    if not s.layout:
        s.tree(10.0, -1.6, 4.4, 1.6, 31)


@era_site
def house_veranda_corner(s):
    """ベランダの 2 つの段から 2 本の道への踏み石、角の花壇、裏の 2 辺の生け垣"""
    m = veranda
    poly("site_conc", outset(m.CPLAN, 0.6), 0.0, 0.05, s.m["conc"], s.P)
    a, e = m.CDX, m.CI + m.CV
    for side in ("+y", "+x"):
        stones(s, side, a, e + 0.7, 1.5)
    beds(s, (m.CO, -0.4, m.CF, m.CF + 1.25), (m.CF, m.CF + 1.25, m.CO, -0.4), (e + 0.1, m.CF, 0.0, a - 1.05), (0.0, a - 1.05, e + 0.1, m.CF),
         (m.CO + 0.2, 5.4, m.CO - 1.2, m.CO), (m.CO - 1.2, m.CO, m.CO + 0.2, 5.4))
    if not hidden(s):
        s.flowers(5.4, 8.6, 5.4, 8.6, 7)
        s.kerb((5.1, 8.9, 5.1, 8.9), 0.28, 0.13)
    s.hedge(-5.6, 6.0, -10.6, -9.6, 0.8)
    s.hedge(-10.6, -9.6, -5.6, 6.0, 0.8)


@era_site
def house_hip(s):
    """玄関の前の石畳を中心に、左右対称の四角い刈り込み。右の張り出しの前に砂利"""
    m, y = hipped, hipped.Y1
    bx = m.X1 + m.BD
    s.ring("conc", (m.X0, m.X1, m.Y0, y), 0.6, 0.05)
    beds(s, (m.X0, m.CX - 1.6, y, y + 1.3), (m.CX + 1.6, m.X1, y, y + 1.3), (bx, bx + 1.2, m.BY0, m.BY1), (m.X0 - 1.2, m.X0, -4.0, 3.6),
         (m.X0 + 0.3, m.CX - 1.2, m.Y0 - 1.2, m.Y0), (m.CX + 1.2, m.X1 - 0.3, m.Y0 - 1.2, m.Y0))
    s.box("walk", m.CX - 1.5, m.CX + 1.5, y + 1.6, y + 3.4, 0.065)
    for q in (-1, 1):
        x = m.CX + q * 4.2
        s.kerb((x - 1.9, x + 1.9, 7.6, 9.2), 0.28, 0.2)
        s.box("soil", x - 1.65, x + 1.65, 7.85, 8.95, 0.14)
        s.hedge(x - 1.55, x + 1.55, 7.9, 8.9, 0.8)
    s.box("pave", -3.6, 2.6, -9.0, m.Y0 - 1.2, 0.045)
    s.bench(1.0, -7.4)
    s.hedge(-7.4, 6.4, -11.2, -10.2, 0.8)
    bushes(s, (10.2, 5.4, 0.85), (10.8, 6.8, 0.7))
    if not s.layout:
        s.tree(10.4, -3.6, 4.3, 1.55, 35)


@era_site
def house_hip_corner(s):
    """45° の玄関から升の角へ幅の広い踏み石、両側に刈り込み。裏は石畳と生け垣"""
    m = hipped
    poly("site_conc", outset(m.CPLAN, 0.6), 0.0, 0.05, s.m["conc"], s.P)
    beds(s, (m.CO, 1.6, m.CE, m.CE + 1.3), (m.CE, m.CE + 1.3, m.CO, 1.6), (m.CO + 0.2, -1.2, m.CO - 1.2, m.CO), (1.0, m.CE - 0.3, m.CO - 1.2, m.CO),
         (m.CO - 1.2, m.CO, m.CO + 0.2, -1.2), (m.CO - 1.2, m.CO, 1.0, m.CE - 0.3))
    # 玄関から升の角へ、対角線に沿う踏み石（幅 2m）。最後の 1 枚の角が、升の 2 辺に接する
    r2, w = 2 ** 0.5, 1.0
    if not hidden(s):
        for t0, t1 in pitches(m.CFP + 1.95, H * r2 - w):
            poly("site_slab", [((t + v) / r2, (t - v) / r2) for t, v in ((t0, -w), (t0, w), (t1, w), (t1, -w))], 0.0, 0.062, s.m["slab"], s.P)
    for x0, x1, y0, y1 in ((1.0, 5.4, 9.8, 11.2), (9.8, 11.2, 1.0, 5.4)):
        s.kerb((x0, x1, y0, y1), 0.28, 0.2)
        s.box("soil", x0 + 0.25, x1 - 0.25, y0 + 0.25, y1 - 0.25, 0.14)
        s.hedge(x0 + 0.3, x1 - 0.3, y0 + 0.25, y1 - 0.25, 0.8)
    s.hedge(-5.4, 5.4, -10.4, -9.4, 0.8)
    s.hedge(-10.4, -9.4, -5.4, 5.4, 0.8)
    s.box("pave", -3.0, 3.0, -9.2, m.CO - 1.2, 0.045)
    s.bench(1.4, -7.8)
