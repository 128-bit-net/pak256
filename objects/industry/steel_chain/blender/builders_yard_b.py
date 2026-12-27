"""建材店の案 B（2x2 タイル。20 世紀の前半の姿。#1185）の Blender モデル。MIT License。

街の鉄と木の問屋。奥に煉瓦の 2 階建ての倉（妻に荷を上げる腕木）と、柱が木の上屋（立て掛けた板・棒鋼）、
手前に板の桟積みと形鋼の山、左の手前に店先のある帳場、煉瓦の塀と門。荷車と古い形のトラック。
変種は summer・winter。描くのは render_builders_yard_b.py。
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import parts_steel as T  # noqa: E402
from parts_steel import F, O, Z0, site  # noqa: E402

from parts_industry import split_layout, turn_site, turned_variants  # noqa: E402

CELL = 512
ORIGIN_Y = 288
S = 52.8
VARIANTS = turned_variants(("summer", "winter"))   # 配置 1〜3 は末尾に _1〜_3
TILES = (S / 2, S / 2, 2, 2)
LANES = (("y", 27.0, 26.0, S + 2), ("x", 35.2, 17.0, 36.0))      # 荷車とトラックの通り道（門から倉の前へ）


def build(variant):
    variant, layout = split_layout(variant)
    P = site("builders_yard_b", S / 2, S / 2)
    m = T.steel_mats(P)
    m["yard"] = F.ground("bb_yard", (0.300, 0.262, 0.205), P, panel=(1.6, 1.6), var=0.07, joint=0.80, dirt=(0.175, 0.140, 0.105), noise_=(2.4, 0.08), blobs=[
        (28, 30, 12, 16, 0.55), (30, 48, 6, 6, 0.4)])
    T.worn_paving(m["yard"], P, (1.6, 1.6), var=0.11, crack=0.0, oil=0.45, oil_color=(0.095, 0.078, 0.060), dust=0.30, dust_color=(0.38, 0.32, 0.23), lines=LANES)
    m["dry"] = m["concrete"].copy()
    m["tile"] = T.bmat("bb_tile", (0.330, 0.130, 0.080), P, rough=0.8, spec=0.2, noise=(1.2, 0.06), noise2=(0.3, 0.03, 0.35, 0.65))
    m["tile_y"] = T.worn_tile(m["tile"].copy(), P, "y")
    T.worn_tile(m["tile"], P, "x")
    m["green"] = T.bmat("bb_green", (0.060, 0.135, 0.095), P, rough=0.5, spec=0.35, noise=(1.0, 0.05))
    dry = {key: m[key].copy() for key in ("beam", "beam_hi", "sheet", "rebar", "tubes")}
    if variant == "winter":
        T.winter(P, m, ("yard",))
        T.trodden_snow(m, "yard", P, LANES)
    k = T.Kit(P, m, "bb")
    k.box("yard", 0, S, 0, S, 0, Z0)
    store(k, P, m)
    lean(k, P, m, dry)
    counter(k, P, m)
    piles(k, P, m)
    walls(k, P, m)
    k.flush()
    turn_site(P, layout)
    return P


def store(k, P, m):
    """煉瓦の倉（棟は y の向き。手前の妻に、荷を上げる戸 3 段と腕木）"""
    x0, x1, y0, y1, h, rise = 4.0, 20.0, 3.6, 21.0, 8.6, 4.4
    ze, zr = T.hall(k, "y", y0, y1, x0, x1, h, rise, "brick", "tile", base="coping", base_h=0.7, sheet=False)
    xm = (x0 + x1) / 2
    for z, hh in ((0.1, 3.4), (4.6, 2.7), (8.2, 2.2)):
        F.plank_door(k, "+y", y1, xm, Z0 + z, 2.7, hh, leaf="green", frame="coping")
    k.box("wood", xm - 0.2, xm + 0.2, y1 - 0.5, y1 + 2.1, zr - 1.5, zr - 1.1)
    k.bar("wood", (xm, y1 + 0.05, zr - 2.4), (xm, y1 + 1.3, zr - 1.45), 0.2)
    k.bar("wire", (xm, y1 + 1.8, Z0 + 5.6), (xm, y1 + 1.8, zr - 1.4), 0.13)
    T.boards(k, xm - 1.9, xm + 1.9, y1 + 1.4, y1 + 2.2, 1, 3, z=Z0 + 5.0, snow=False)
    for z, lit in ((1.4, (1,)), (5.2, (0, 1))):
        for i, a in enumerate((x0 + 2.9, x1 - 2.9)):
            F.window(k, "+y", y1, a, Z0 + z, 1.8, 2.0, 2, 2, frame="sash_w", lintel="coping")
            if i in lit:
                T.light_window(k, "+y", y1, a, Z0 + z, 1.8, 2.0, 2, "warm", frame="sash_w", nx=2)
        for i in range(4):
            a = y0 + (y1 - y0) * (i + 0.5) / 4
            F.window(k, "+x", x1, a, Z0 + z + (0.8 if z < 2 else 0), 1.7, 1.7, 2, 2, frame="sash_w", lintel="coping")
            if (z > 5 and i in (1, 2)):
                T.light_window(k, "+x", x1, a, Z0 + z, 1.7, 1.7, 2, "warm", frame="sash_w", nx=2)
    k.box("brick_hi", x0 - 0.12, x1 + 0.12, y0 - 0.12, y1 + 0.12, Z0 + 4.05, Z0 + 4.35)
    O.lamp(k, xm + 2.0, y1 + 0.3, Z0 + 3.9, 0.10)


def lean(k, P, m, dry):
    """木の柱の上屋（片流れ）: 中に板の束と棒鋼、奥の壁に立て掛けた板"""
    x0, x1, y0, y1 = 20.4, 49.6, 3.6, 14.6
    zb, zf = Z0 + 7.2, Z0 + 5.2
    k.box("dry", x0, x1 - 0.03, y0, y1 + 0.3, 0.1, Z0 + 0.12)
    k.box("post", x0, x1 - 0.3, y0 + 0.02, y0 + 0.3, Z0, zb - 0.05)
    n = 4
    w = (x1 - x0 - 0.5) / n
    for i in range(n + 1):
        a = x0 + 0.25 + w * i
        k.box("wood", a - 0.2, a + 0.2, y1 - 0.45, y1 - 0.05, Z0, zf + 0.1)
        k.box("coping", a - 0.38, a + 0.38, y1 - 0.63, y1 + 0.13, Z0, Z0 + 0.5)
        k.bar("wood", (a, y1 - 0.25, zf - 0.05), (a, y0 + 0.3, zb - 0.25), 0.26, 0.32)
        for s in (-1, 1):
            if x0 < a + s * 1.3 < x1:
                k.bar("wood", (a, y1 - 0.25, zf - 1.5), (a + s * 1.3, y1 - 0.25, zf - 0.15), 0.18)
    k.box("wood", x0, x1, y1 - 0.45, y1 - 0.05, zf - 0.2, zf + 0.12)
    T.plate("leanr", "x", x0 + 0.1, x1 + 0.5, y1 + 0.9, zf - 0.05, y0 - 0.3, zb + 0.15, 0.0, 0.18, m["tile"], P)
    T.roof_sheet("leans", "x", x0 + 0.11, x1 + 0.49, y1 + 0.9, zf - 0.05, y0 - 0.3, zb + 0.15, 0.19, 0.6, 0.10, m["tile"], P)
    k.sheet("x", x0 + 0.1, x1 + 0.5, y1 + 0.9, zf - 0.05, y0 - 0.3, zb + 0.15, 0.28)
    k.convex("post", [(x, y, z) for x in (x1 - 0.25, x1) for y, z in ((y0, Z0), (y1 - 5.0, Z0), (y1 - 5.0, zf + 0.75), (y0, zb))], F.QUADS)
    q = T.Kit(P, {**m, **dry}, "bbd")
    q.m.pop("snow", None)
    a = x0 + 0.8
    T.boards(q, a, a + w - 1.2, y1 - 4.6, y1 - 1.2, 5, 21, snow=False)
    T.beams(q, a + w, y1 - 4.0, w - 1.2, "x", 5, 4, 0.5, 0.5, 0.12, seed=5)
    T.rebar(q, a + 2 * w, a + 3 * w - 1.2, y1 - 4.4, y1 - 1.2, n=5, h=1.3)
    T.boards(q, a + 3 * w, a + 4 * w - 1.4, y1 - 4.6, y1 - 1.2, 6, 23, snow=False)
    q.flush()
    for i in (0, 2, 3):
        O.lamp(k, x0 + 0.25 + w * (i + 0.5), y1 + 0.2, zf - 0.55, 0.10)


def counter(k, P, m):
    """帳場: 店先の窓と戸・緑の庇・看板（H の断面と板の印）"""
    x0, x1, y0, y1, h = 3.6, 15.6, 37.0, 47.6, 4.6
    O.shed(k, x0, x1, y0, y1, h, 2.6, wall="cream", roof="tile", axis="x")
    k.wall("green", "+y", y1, x0 + 0.5, x1 - 0.5, 0, 0.09, Z0 + 0.3, Z0 + 3.5)
    for a, w in ((x0 + 2.7, 3.2), (x1 - 2.7, 3.2)):
        F.window(k, "+y", y1 + 0.1, a, Z0 + 1.0, w, 2.0, 3, 1, frame="sash_w", sill=None)
        T.light_window(k, "+y", y1 + 0.1, a, Z0 + 1.0, w, 2.0, 1, "warm_bright", frame="sash_w", nx=3)
    a = (x0 + x1) / 2
    k.wall("wood", "+y", y1, a - 0.75, a + 0.75, 0.1, 0.2, Z0 + 0.1, Z0 + 2.8)
    k.wall("glass_hi", "+y", y1, a - 0.5, a + 0.5, 0.15, 0.22, Z0 + 1.4, Z0 + 2.5)
    k.wall("linen", "+y", y1, x0 + 1.4, x1 - 1.4, 0.1, 0.3, Z0 + 3.6, Z0 + 4.7)
    for u in (-2.7, 2.1):
        c = a + u
        for a0, a1, z0, z1 in ((0, 1.0, 4.35, 4.55), (0.38, 0.62, 3.95, 4.35), (0, 1.0, 3.75, 3.95)):
            k.wall("weight", "+y", y1, c + a0, c + a1, 0.3, 0.34, Z0 + z0, Z0 + z1)
    for i in range(3):
        k.wall("board1", "+y", y1, a - 0.9, a + 0.9, 0.3, 0.34, Z0 + 3.76 + 0.28 * i, Z0 + 3.97 + 0.28 * i)
    for i in range(3):
        b = y0 + 1.9 + 3.4 * i
        F.window(k, "+x", x1, b, Z0 + 1.4, 1.5, 1.7, 2, 2, frame="sash_w")
        if i != 1:
            T.light_window(k, "+x", x1, b, Z0 + 1.4, 1.5, 1.7, 2, "warm", frame="sash_w", nx=2)
    k.box("brick", 5.6, 6.8, 40.2, 41.2, Z0 + 5.4, Z0 + 9.0)
    k.box("coping", 5.45, 6.95, 40.05, 41.35, Z0 + 9.0, Z0 + 9.3)
    k.cap(5.45, 6.95, 40.05, 41.35, Z0 + 9.3, 0.12)


def piles(k, P, m):
    """外の山: 桟積みの板 4 つ、形鋼 2 山、管、荷車とトラック"""
    T.boards(k, 23.4, 31.2, 17.4, 21.0, 4, 41)
    T.boards(k, 23.4, 31.2, 22.6, 26.2, 3, 42)
    T.boards(k, 5.0, 12.2, 26.2, 29.6, 3, 43)
    T.boards(k, 5.0, 12.2, 31.0, 34.2, 2, 44)
    T.beams(k, 36.0, 18.2, 12.6, "x", 7, 3, 0.6, 0.55, 0.12, seed=2)
    T.beams(k, 36.0, 24.8, 12.6, "x", 7, 2, 0.6, 0.55, 0.12, seed=3)
    T.bundle(k, "tubes", 36.4, 48.0, 32.2, Z0, 0.34, 4, "x")
    T.rebar(k, 36.4, 48.0, 36.0, 39.0, n=4, h=0.6)
    T.plates(k, 41.0, 48.4, 42.0, 46.0, 6, seed=5)
    T.lorry_flat(k, P, m, 27.0, 37.0, (0, 1), "lorry", "beam", old=True)
    F.handcart(k, P, m, 20.4, 30.0, load=False)
    T.boards(k, 19.2, 21.6, 29.4, 30.6, 1, 45, z=Z0 + 1.01, snow=False)
    # 小さな手動のクレーン（三脚の柱と腕）
    x, y = 34.2, 29.6
    k.rod("green", x, y, Z0, Z0 + 6.4, 0.28, n=12)
    k.box("concrete", x - 0.9, x + 0.9, y - 0.9, y + 0.9, Z0, Z0 + 0.5)
    k.bar("green", (x, y, Z0 + 5.8), (x + 4.6, y - 0.6, Z0 + 7.0), 0.3)
    k.bar("green", (x, y, Z0 + 3.4), (x + 2.8, y - 0.36, Z0 + 6.3), 0.22)
    k.bar("wire", (x + 4.4, y - 0.58, Z0 + 3.2), (x + 4.4, y - 0.58, Z0 + 6.9), 0.13)


def walls(k, P, m):
    """手前の 2 辺の低い煉瓦の塀と門、木"""
    def run(x0, x1, y0, y1):
        k.box("brick", x0, x1, y0, y1, Z0, Z0 + 1.5)
        k.box("coping", x0 - 0.1, x1 + 0.1, y0 - 0.1, y1 + 0.1, Z0 + 1.5, Z0 + 1.72)
        k.cap(x0 - 0.1, x1 + 0.1, y0 - 0.1, y1 + 0.1, Z0 + 1.72, 0.1, 0.0)
    run(1.0, 21.0, 51.4, 51.85)
    run(33.0, 51.85, 51.4, 51.85)
    run(51.4, 51.85, 3.0, 51.28)
    for x in (21.6, 32.4):
        k.box("brick", x - 0.55, x + 0.55, 51.1, 52.2, Z0, Z0 + 3.0)
        k.box("coping", x - 0.7, x + 0.7, 50.95, 52.35, Z0 + 3.0, Z0 + 3.3)
        k.cap(x - 0.7, x + 0.7, 50.95, 52.35, Z0 + 3.3, 0.1, 0.0)
        O.lamp(k, x, 52.4, Z0 + 2.6, 0.10)
    for i, (x, y, h, r) in enumerate(((2.6, 49.4, 5.6, 1.7), (48.6, 49.0, 5.4, 1.6), (2.2, 23.6, 5.2, 1.4))):
        F.tree(k, P, m, x, y, h, r, 20 + i)
