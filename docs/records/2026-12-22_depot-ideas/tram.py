"""路面電車の車庫の案（#944。案 B の作風）: 街なかの電車庫。漆喰の壁、曲線の切妻と時計、半円の窓、棟の明かり取り。
会社の色は腰のタイル・口の両脇の戸・軒の帯。MIT License。"""
import math

from parts_depot import (CELL, E, FOOT, ORIGIN_Y, VARIANTS, Depot, arched_window, bmat, ellipse, extrude_xz, extrude_yz)  # noqa: F401
from parts_town_c import clock

W, T = 12.70, 0.42
ZW = 8.55                 # 横の壁の上
DW, DH = 8.0, 7.6


def crest(up=0.0):
    """入口の妻の上の線（右から左）: 平らな肩 → 小さい段 → 中央の丸い山。"""
    arch = ellipse(0, 9.75, 5.2, 2.1, 0, math.pi, 24)
    return [(W, 9.0 + up), (8.3, 9.0 + up), (8.3, 9.55 + up), (6.6, 9.75 + up)] + [(x, z + up) for x, z in arch] + [(-6.6, 9.75 + up), (-8.3, 9.55 + up), (-8.3, 9.0 + up), (-W, 9.0 + up)]


def build(variant):
    sc = Depot(variant, track=1.75)
    sc.lap = 0.12
    B, M, on = sc.B, sc.M, sc.on
    sc.door_half, sc.door_h = DW / 2, DH
    M["wall"] = bmat("t_wall", (0.66, 0.50, 0.255), sc.P, rough=0.9, spec=0.15, noise=(1.0, 0.04), streak=(1.0, 0.12, True), grime=(0.18, 1.5, 3.2))
    M["stone"] = bmat("t_stone", (0.62, 0.59, 0.51), sc.P, rough=0.9, spec=0.15, noise=(2.0, 0.05), streak=(1.2, 0.12, True))

    # ---- 床と中（軌道の両脇は石の床） ----
    sc.floor()
    sc.pit(-3.0, -2.0, 11.6, w=0.8)
    for x, y, rx, ry, k in ((-6.0, 10.6, 0.9, 0.6, 0.3), (-7.6, 7.0, 0.8, 0.6, 1.4)):
        sc.stain(x, y, rx, ry, k=k)
    sc.inside(ZW - 0.4)
    sc.drums(-8.6, 9.4, ("green", "red", "green"))
    B(-6.7, -5.3, 7.4, 9.4, 0.05, 1.5, "red", name="chest")
    B(-6.8, -5.2, 7.3, 9.5, 1.5, 1.64, "steel_lt", name="chesttop")
    B(-W, -W + T, -W + T, W - T, FOOT, ZW, "wall", name="wallfar")
    sc.at("back")
    B(-W, W, -W, -W + T, FOOT, ZW, "wall", name="wallback")

    # ---- 入口の妻 ----
    sc.at("entry")
    h, p = DW / 2, W
    extrude_xz(sc, "entrywall", [(-W, FOOT), (-h, FOOT), (-h, DH), (h, DH), (h, FOOT), (W, FOOT)] + crest(), W - T, W, "wall")
    line = crest(0.30)
    extrude_xz(sc, "crest", [(x * 1.002, z) for x, z in line] + [(x * 1.002, z) for x, z in reversed(crest(-0.12))], W - T - 0.10, W + 0.26, "stone")
    for s in (-1, 1):
        a, b = sorted((s * (h + 0.6), s * (W - 0.03)))
        on("+y", p, a, b, -0.02, 0.24, FOOT, 0.55, "stone", "plinth")
        sc.pc(a, b, p + 0.02, p + 0.14, 0.55, 1.75, faces=("+y",), base="under", name="tile")
        on("+y", p, a, b, 0.0, 0.22, 1.72, 1.98, "stone", "tilecap")
        for x, w in ((h + 0.30, 0.60), (8.3, 0.55), (W - 0.36, 0.72)):     # 付け柱
            z = 9.0 if x > 5 else DH - 0.012
            on("+y", p, s * x - w / 2, s * x + w / 2, 0.0, 0.28, FOOT, z - 0.1, "stone", "pilaster")
        arched_window(sc, "+y", p, s * 6.55, 2.6, 2.1, 2.6)
        arched_window(sc, "+y", p, s * 10.35, 2.6, 2.3, 2.6)
    on("+y", p, -h - 0.60, h + 0.60, -0.30, 0.34, DH, DH + 0.42, "stone", "lintel")
    sc.pc(-W + 0.75, W - 0.75, p + 0.02, p + 0.20, 8.20, 8.78, faces=("+y",), base="under", name="belt")
    on("+y", p, -W + 0.74, W - 0.74, 0.0, 0.17, 8.02, 8.21, "stone", "beltline")
    clock(sc.P, "+y", p + 0.06, 0, 10.15, 1.08, M["iron"], M["offwhite"], M["dark"])
    for s in (-1, 1):                       # 時計の両脇の丸い飾り窓
        sc.C(s * 2.75, p + 0.05, 9.85, 0.62, 0.2, "y", "stone", verts=20, name="oculusrim")
        sc.C(s * 2.75, p + 0.10, 9.85, 0.42, 0.2, "y", "glass_hi", verts=20, name="oculus")

    # ---- +x の壁 ----
    sc.at("near")
    B(W - T, W, -W + 0.01, W - T - 0.01, 0.2, ZW, "wall", name="wallnear")
    on("+x", W, -W, W + 0.23, -0.02, 0.24, FOOT, 0.56, "stone", "plinth")
    sc.pc(W + 0.02, W + 0.14, -W, W, 0.56, 1.76, faces=("+x",), base="under", name="tile")
    on("+x", W, -W, W + 0.1, 0.0, 0.22, 1.73, 1.99, "stone", "tilecap")
    sc.B(W - 0.05, W + 0.268, W - 0.05, W + 0.268, FOOT, 8.88, "stone", name="corner")     # 手前の角の柱
    n = 5
    step = 2 * W / n
    for i in range(n + 1):
        a = min(W - 0.30, max(-W + 0.30, -W + i * step))
        on("+x", W, a - 0.30, a + 0.30, 0.0, 0.28, FOOT, ZW - 0.1, "stone", "pilaster")
        if i < n:
            arched_window(sc, "+x", W, -W + (i + 0.5) * step, 2.6, 2.7, 2.6, bars=3)
    sc.pc(W + 0.02, W + 0.32, -W - 0.05, W + 0.02, 7.72, 8.30, faces=("+x",), base="under", name="eave")
    on("+x", W, -W - 0.05, W + 0.03, -0.3, 0.44, 8.30, ZW + 0.22, "stone", "cornice")
    # ---- 屋根（道に沿う棟 2 つと、その上の明かり取り） ----
    for c in (-6.3, 6.3):
        for s in (-1, 1):
            roof_half(sc, c + s * 6.35, c, -W + 0.05, W - T - 0.12)
        lantern(sc, c)
    return sc.finish()


def roof_half(sc, xe, xr, y0, y1):
    from parts_depot import slope_roof
    slope_roof(sc, "roof", xe, ZW + 0.05, xr, ZW + 1.75, y0, y1, "slate", thick=0.22, period=0.8, amp=0.09)


def lantern(sc, c):
    z0, z1, w, y0, y1 = ZW + 1.2, ZW + 2.05, 1.35, -10.2, 9.4
    sc.B(c - w, c + w, y0, y1, z0, z1, "steel_lt", name="lantern")
    n = 8
    for k in range(n):
        a = y0 + (y1 - y0) * (k + 0.5) / n
        sc.on("+x", c + w, a - 1.0, a + 1.0, -0.02, 0.05, z1 - 0.62, z1 - 0.08, "glass_hi", "lantglass")
    for s in (-1, 1):
        pts = [(c + s * (w + 0.2), z1 - 0.02), (c, z1 + 0.62), (c, z1 + 0.80), (c + s * (w + 0.2), z1 + 0.16)]
        extrude_xz(sc, "lantroof", pts, y0 - 0.2, y1 + 0.2, "sky")
    for k in range(9):
        y = y0 + (y1 - y0) * k / 8
        extrude_xz(sc, "lantrib", [(c - w - 0.25, z1 + 0.05), (c + w + 0.25, z1 + 0.05), (c + w + 0.25, z1 + 0.22), (c, z1 + 0.88), (c - w - 0.25, z1 + 0.22)], y - 0.11, y + 0.11, "coping")
    sc.B(c - 0.14, c + 0.14, y0 - 0.22, y1 + 0.22, z1 + 0.76, z1 + 0.94, "coping", name="lantridge")
