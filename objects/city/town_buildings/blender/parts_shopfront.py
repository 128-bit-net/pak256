"""年代別の商店の部品: 看板の印（円・星）と、上が前へ倒れたショーウィンドウ。MIT License。#1046。

shop_roadside・shop_convenience が読む（bpy が要る）。座標は「ゲームの座標」（x = 東、y = 南、z = 上。m）。
"""
import math

from parts import light_inside
from parts_roof_planes import Plane, extrude


def star(r, inner=0.45, n=5):
    """星形の点の並び（中心が原点、上に頂点）"""
    return [((r if i % 2 == 0 else r * inner) * math.sin(math.pi * i / n), (r if i % 2 == 0 else r * inner) * math.cos(math.pi * i / n))
            for i in range(2 * n)]


def disc(r, n=28):
    return [(r * math.sin(2 * math.pi * i / n), r * math.cos(2 * math.pi * i / n)) for i in range(n)]


def badge(P, name, pts, side, a, z, d0, d1, m, lit=None, lit_r=0.0):
    """面 side（"+y" か "+x"）を向いた印の板。d0〜d1 は面に直交する座標。lit: 中央の四角い範囲（半分の幅 lit_r）だけ光らせる"""
    before = set(P.children)
    o = extrude(name, [(a + u, z + v) for u, v in pts], "y" if side == "+y" else "x", d0, d1, m, P)
    if lit:
        light_inside(P, before, side, a - lit_r, a + lit_r, z - lit_r, z + lit_r, {m: lit})
    return o


def slanted_glass(P, x0, x1, y0, z0, y1, z1, n, m, frame, goods=(), lit=(), light="warm"):
    """上が前へ倒れたショーウィンドウ（+y の面）。(y0, z0) = 下の端、(y1, z1) = 上の端。商品の色の塊を下の方に置く"""
    extrude("sg_body", [(y0 - 0.05, z0), (y0, z0), (y1, z1), (y0 - 0.05, z1)], "x", x0, x1, frame, P)
    pl = Plane((x0, y0, z0), (x1, y0, z0), (x0, y1, z1))
    if pl.n.y < 0:                       # 前へ倒れた面は、表の法線が下を向く
        pl.n = -pl.n
    ln, d = pl.ts((x0, y1, z1))[1], (x1 - x0) / n
    for i in range(n):
        before = set(P.children)
        a, b = i * d + 0.08, (i + 1) * d - 0.08
        pl.slab("sg_lo", a, b, 0.1, ln * 0.6, 0.0, 0.02, m["g_lo"], P)
        pl.slab("sg_hi", a, b, ln * 0.6, ln - 0.1, 0.0, 0.02, m["g_hi"], P)
        if goods:
            g = goods[i % len(goods)]
            pl.slab("sg_goods", a + 0.1, a + (b - a) * 0.48, 0.12, 0.85 + 0.25 * (i % 2), 0.01, 0.04, g, P)
            pl.slab("sg_goods", a + (b - a) * 0.54, b - 0.1, 0.12, 0.6 + 0.3 * ((i + 1) % 2), 0.01, 0.04, goods[(i + 2) % len(goods)], P)
        if i in lit:
            light_inside(P, before, "+y", x0 + a + 0.2, x0 + b - 0.2, z0 + 0.3, z1 - 0.45, {m["g_lo"]: light, m["g_hi"]: light})
    for i in range(n + 1):
        t = i * d
        pl.slab("sg_bar", max(0.0, t - 0.08), min(x1 - x0, t + 0.08), 0.0, ln, 0.0, 0.09, m["sash"], P)
    pl.slab("sg_top", 0.0, x1 - x0, ln - 0.1, ln, 0.0, 0.1, m["sash"], P)
    pl.slab("sg_bot", 0.0, x1 - x0, 0.0, 0.1, 0.0, 0.1, m["sash"], P)
