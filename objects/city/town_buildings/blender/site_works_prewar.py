"""戦前の工業の建物 3 種（factory_prewar・warehouse_prewar・workshop_prewar）の敷地。MIT License。#1696。

ground.py が読む。<名前> は番号 0〜3、<名前>_yard は番号 1〜3 で足す裏、<名前>_corner は番号 4〜7。座標は升の中心が原点（x = 東、y = 南。m）で、番号 0（正面 +y）か番号 4（+y と +x が道）の向き。
- 踏み固めた土の構内（yard）・石畳の犬走り（conc）・砂利（gravel）。白線・パレット・コンクリートは置かない。
- 敷地の端は ±12.3m。搬入口から道への土の道だけ升の端（13.2m）まで（今の姿の敷地と同じ所）。
- 荷・樽・材木・荷車は、建物の手前に来る番号でも切れないように、建物のモデルにある。
"""
import functools

import workshop_prewar as W
from palette import EARTH, EARTH_LIGHT
from parts import bmat
from parts_corner import outset, poly
from parts_ground import EDGE, F, H
from parts_old import albedo
from site_house_era import block, clear_paths, settle

IN = EDGE - 0.02


def works_site(lay):
    """戦前の構内の材質に替えてから敷く（表と裏の 2 回呼ばれても、材質は 1 回だけ作る）"""
    @functools.wraps(lay)
    def run(s):
        if "rut" not in s.m:
            P, t = s.P, tuple(a + (b - a) * 0.35 for a, b in zip(EARTH, EARTH_LIGHT))
            dirt = dict(rough=0.97, spec=0.06, noise=(2.2, 0.12), noise2=(0.35, 0.10, 0.35, 0.65), bump=(20, 0.5))
            s.m["yard"] = bmat("p_dirt", albedo(t), P, **dirt)
            s.m["rut"] = bmat("p_rut", tuple(c * 0.84 for c in albedo(t)), P, **dirt)
            s.m["conc"] = F.ground("p_setts", (0.30, 0.275, 0.23), P, panel=(0.9, 0.9), var=0.10, joint=0.74)
            s.m["gravel"] = bmat("p_gravel", (0.27, 0.225, 0.16), P, rough=0.96, spec=0.08, noise=(5.0, 0.16), noise2=(0.6, 0.08, 0.35, 0.65), bump=(30, 0.6))
            if s.winter:
                for key in ("yard", "rut", "conc", "gravel"):
                    F.snowy(s.m[key], P, 0.88, scale=0.30 if key != "gravel" else 0.5, bare=0.85, band=(0.44, 0.57))
            clear_paths(s)
        lay(s)
        settle(s)
    return run


def ruts(s, side, a, q0, q1, z, gauge=1.5):
    """荷車の轍: 道へ向かう 2 本の暗い筋"""
    for c in (a - gauge / 2, a + gauge / 2):
        r = (c - 0.22, c + 0.22)
        block(s, s.m["rut"], *((*r, q0, q1) if side[1] == "y" else (q0, q1, *r)), 0.0, z)


@works_site
def factory_prewar(s):
    """大戸の前の土の構内と轍、窓の前の植え込みの帯"""
    s.ring("conc", (-11.0, 11.0, -8.0, 8.0), (IN - 11.0, IN - 11.0, 1.2, 0.3), 0.04)
    s.box("yard", -EDGE, EDGE, 8.0, EDGE, 0.05)
    s.box("yard", -10.6, -3.4, EDGE, H, 0.05)
    ruts(s, "+y", -8.25, 8.6, H, 0.056)
    s.planter(-2.2, 11.9, 10.4, 12.1, z=0.22)


@works_site
def factory_prewar_yard(s):
    """裏: 引き戸の前の土の構内と轍"""
    s.box("yard", -EDGE, EDGE, -EDGE, -8.0, 0.05)
    s.box("yard", 1.0, 10.1, -H, -EDGE, 0.05)
    ruts(s, "-y", 8.25, -H, -8.4, 0.056)


@works_site
def warehouse_prewar(s):
    """荷受けの台の前いっぱいの土の荷捌き場と轍"""
    s.ring("conc", (-11.0, 11.0, -7.0, 7.0), (IN - 11.0, IN - 11.0, 1.2, 0.3), 0.04)
    s.box("yard", -EDGE, EDGE, 7.0, EDGE, 0.05)
    s.box("yard", -9.8, 9.8, EDGE, H, 0.05)
    ruts(s, "+y", 0.0, 9.0, H, 0.056)
    ruts(s, "+y", 7.33, 9.0, H, 0.056)


@works_site
def warehouse_prewar_yard(s):
    """裏: 台の前の土の荷捌き場"""
    s.box("yard", -EDGE, EDGE, -EDGE, -7.0, 0.05)
    s.box("yard", -9.4, -0.3, -H, -EDGE, 0.05)
    ruts(s, "-y", -7.2, -H, -8.8, 0.056)


@works_site
def workshop_prewar(s):
    """引き戸の前だけ土、残りは砂利。脇に株"""
    s.ring("conc", (W.X0, W.X1, W.Y0, W.Y1), 0.6, 0.05)
    s.box("gravel", 0.4, 9.6, W.Y1 + 0.5, 9.6, 0.04)
    s.box("gravel", W.X1 + 0.5, 9.6, -3.6, W.Y1 + 0.5, 0.04)
    s.box("yard", -5.8, 0.4, W.Y1, H, 0.06)
    ruts(s, "+y", W.DOOR[0], W.Y1 + 0.4, H, 0.066)
    s.bush(-7.9, 6.2, 0.7, 0.8)
    s.bush(-8.6, 7.4, 0.55, 0.6)


@works_site
def workshop_prewar_yard(s):
    """裏の材料置き場: 砂利、板戸の前の踏み石、下屋の土間、奥の低い生け垣"""
    s.box("gravel", -10.6, 9.6, -10.6, W.Y0 - 0.5, 0.04)
    s.box("gravel", -10.6, W.X0 - 0.5, W.Y0 - 0.5, 4.4, 0.04)
    s.box("gravel", W.X1 + 0.5, 9.6, W.Y0 - 0.5, -3.6, 0.04)
    x0, x1, d = W.SHED[:3]
    s.box("yard", x0 - 0.4, x1 + 0.4, W.Y0 - d - 0.5, W.Y0 - 0.3, 0.06)
    s.box("conc", -3.2, -1.8, W.Y0 - 2.0, W.Y0 - 0.3, 0.055)
    s.hedge(-9.8, 9.5, -11.4, -10.5, 0.7)


@works_site
def workshop_prewar_corner(s):
    """2 つの引き戸から道への土と轍、建物の周りの砂利、街角の植え込み、裏の 2 辺の生け垣"""
    plan = [(W.AX0, W.AY1), (W.AX1, W.AY1), (W.AX1, W.AY0), (W.BX1, W.AY0), (W.BX1, W.BY0), (W.BX0, W.BY0), (W.BX0, W.AY0), (W.AX0, W.AY0)]
    c, e = 7.4, 10.6                                                     # 街角の先は斜めに落として植え込みに
    poly("site_gravel", [(-e, -11.4), (e, -11.4), (e, c), (c, e), (-e, e)], 0.0, 0.04, s.m["gravel"], s.P)
    poly("site_conc", outset(plan, 0.6), 0.0, 0.05, s.m["conc"], s.P)
    s.box("yard", W.ASH - 2.9, W.ASH + 2.9, W.AY1, H, 0.06)
    s.box("yard", W.BX1, H, W.BSH - 2.6, W.BSH + 2.6, 0.061)
    ruts(s, "+y", W.ASH, W.AY1 + 0.4, H, 0.067)
    ruts(s, "+x", W.BSH, W.BX1 + 0.4, H, 0.067)
    s.box("conc", -5.1, -3.7, W.AY0 - 2.0, W.AY0 - 0.3, 0.055)
    for i, (x, y) in enumerate(((10.0, 8.7), (9.3, 9.4), (8.6, 10.1), (10.3, 9.9))):
        s.bush(x, y, 0.62, 0.7, i)
    s.hedge(-11.4, -10.5, -11.2, 6.4, 0.7)
    s.hedge(-10.4, 6.6, -12.0, -11.1, 0.7)
