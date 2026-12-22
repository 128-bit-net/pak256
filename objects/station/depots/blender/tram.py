"""路面電車の車庫（pak256_tram_depot）のモデル: 街なかの電車庫（#944 の案。#956）。MIT License。
漆喰の壁、丸い山の妻と時計、半円の窓、道に沿う棟 2 つとガラスの明かり取り。会社の色は腰のタイルと帯・軒。"""
import math

from parts_depot import (CELL, E, FOOT, ORIGIN_Y, VARIANTS, Depot, arched_window, bmat, door, ellipse, extrude_xz, rake,  # noqa: F401
                         slope_roof)
from parts_town_c import clock

W, T = 12.70, 0.42
ZW = 6.75                 # 横の壁の上
XR = 6.35                 # 棟の位置（中心から）
ZR, ZV = 8.40, 7.80       # 棟・真ん中の谷（谷の下に口の高さ 7.6m が通る）
ZS = 7.35                 # 妻の肩
DW, DH = door("tram")


def crest(up=0.0):
    """妻の上の線（右から左）: 平らな肩 → 小さい段 → 中央の丸い山。"""
    arch = ellipse(0, 8.05, 5.0, 0.86, 0, math.pi, 24)
    right = [(W, ZS + up), (8.3, ZS + up), (8.3, 7.86 + up), (6.2, 8.05 + up)]
    return right + [(x, z + up) for x, z in arch] + [(-x, z) for x, z in reversed(right)]


def roofline(up=0.0):
    """屋根の断面（右から左）。"""
    return [(W, ZW + up), (XR, ZR + up), (0, ZV + up), (-XR, ZR + up), (-W, ZW + up)]


def facade(sc, side, p, h):
    """妻の飾り（入口の側と裏で同じ）: 笠石・腰のタイル・付け柱・半円の窓・帯・時計。h は口の半幅（裏は、戸の脇まで）。"""
    on, M = sc.on, sc.M
    s0 = 1 if side == "+y" else -1
    rake_pts = [(x * 1.002, z) for x, z in crest(0.17)]
    a, b = sorted((p - s0 * (T + 0.10), p + s0 * 0.26))
    extrude_xz(sc, "crest", rake_pts + [(x * 1.002, z) for x, z in reversed(crest(-0.20))], a, b, "stone")
    for s in (-1, 1):
        a, b = sorted((s * (h + 0.6), s * (W - 0.03)))
        on(side, p, a, b, -0.02, 0.24, FOOT, 0.55, "stone", "plinth")
        on(side, p, a, b, 0.0, 0.22, 1.72, 1.96, "stone", "tilecap")
        sc.company(on(side, p, a, b, 0.02, 0.14, 0.55, 1.75, "under", "tile"), faces=(side,))
        for x, w in ((8.3, 0.55), (W - 0.36, 0.72)):     # 付け柱
            on(side, p, s * x - w / 2, s * x + w / 2, 0.0, 0.28, FOOT, ZS - 0.12, "stone", "pilaster")
        arched_window(sc, side, p, s * 6.5, 2.45, 2.1, 2.25)
        arched_window(sc, side, p, s * 10.35, 2.45, 2.3, 2.1)
        a, b = sorted((s * (h + 0.62), s * (W - 0.74)))
        sc.company(on(side, p, a, b, 0.02, 0.20, 6.32, 6.98, "under", "belt"), faces=(side,))
        on(side, p, a, b, 0.0, 0.17, 6.14, 6.33, "stone", "beltline")
    clock(sc.P, side, p + 0.34 * s0, 0, 8.27, 0.54, M["iron"], M["offwhite"], M["dark"])
    if sc.winter:
        a, b = sorted((p - s0 * T, p + s0 * 0.2))
        extrude_xz(sc, "sn", crest(0.25) + list(reversed(crest(0.13))), a, b, "snow")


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
    sc.inside(ZW - 0.2, windows=False)
    sc.drums(-8.6, 9.4, ("green", "red", "green"))
    B(-6.7, -5.3, 7.4, 9.4, 0.05, 1.5, "red", name="chest")
    B(-6.8, -5.2, 7.3, 9.5, 1.5, 1.64, "steel_lt", name="chesttop")
    B(-W, -W + T, -W + T, W - T, FOOT, ZW, "wall", name="wallfar")
    sc.at("back")
    if sc.near:
        extrude_xz(sc, "wallback", [(-W, FOOT), (W, FOOT)] + roofline(-0.1), -W, -W + T, "wall")
    else:
        extrude_xz(sc, "wallback", [(-W, FOOT), (W, FOOT)] + crest(), -W, -W + T, "wall")
        facade(sc, "-y", -W, 1.15)
        sc.door("-y", -W, 0.0, 2.6, 3.6, leaf="green")
        arched_window(sc, "-y", -W, 0.0, 4.5, 2.4, 0.9)

    # ---- 入口の妻 ----
    sc.at("entry")
    h, p = DW / 2, W
    mouth = [(-W, FOOT), (-h, FOOT), (-h, DH), (h, DH), (h, FOOT), (W, FOOT)]
    extrude_xz(sc, "entrywall", mouth + (crest() if sc.near else roofline(-0.1)), W - T, W, "wall")
    if sc.near:
        facade(sc, "+y", p, h)
        for s in (-1, 1):
            on("+y", p, *sorted((s * (h - 0.012), s * (h + 0.60))), -0.30, 0.28, FOOT, DH - 0.012, "stone", "jamb")
        on("+y", p, -h - 0.60, h + 0.60, -0.30, 0.34, DH, DH + 0.34, "stone", "lintel")

    # ---- +x の壁 ----
    sc.at("near")
    B(W - T, W, -W + 0.01, W - T - 0.01, 0.2, ZW, "wall", name="wallnear")
    on("+x", W, -W, W + 0.23, -0.02, 0.24, FOOT, 0.56, "stone", "plinth")
    sc.pc(W + 0.02, W + 0.14, -W, W, 0.56, 1.76, faces=("+x",), base="under", name="tile")
    on("+x", W, -W, W + 0.1, 0.0, 0.22, 1.73, 1.97, "stone", "tilecap")
    c = (W - 0.05, W + 0.268) if sc.near else (-W - 0.268, -W + 0.05)   # 手前の角の柱（妻の肩まで）
    B(W - 0.05, W + 0.268, *c, FOOT, ZS - 0.05, "stone", name="corner")
    n = 5
    step = 2 * W / n
    for i in range(n + 1):
        a = min(W - 0.30, max(-W + 0.30, -W + i * step))
        on("+x", W, a - 0.30, a + 0.30, 0.0, 0.28, FOOT, ZW - 0.1, "stone", "pilaster")
        if i < n:
            arched_window(sc, "+x", W, -W + (i + 0.5) * step, 2.35, 2.7, 1.85, bars=3, lit=i != 2)
    y0, y1 = (-W - 0.05, W + 0.02)
    sc.pc(W + 0.02, W + 0.32, y0, y1, 5.98, 6.52, faces=("+x",), base="under", name="eave")
    on("+x", W, y0, y1 + 0.01, -0.3, 0.44, 6.52, ZW + 0.17, "stone", "cornice")
    # ---- 屋根（道に沿う棟 2 つと、その上の明かり取り） ----
    ya, yb = -W + T + 0.02, W - T - 0.02
    for s in (-1, 1):
        slope_roof(sc, "roofout", s * (W - 0.02), ZW + 0.05, s * XR, ZR, ya, yb, "slate", thick=0.17, amp=0.09, snow_in=-0.06)
        slope_roof(sc, "roofin", s * 0.001, ZV, s * XR, ZR, ya, yb, "slate", thick=0.17, amp=0.09, snow_in=-0.06)
        lantern(sc, s * XR)
    # 奥の妻の上の縁（屋根の端に細く見える）
    side, p = ("-y", -W) if sc.near else ("+y", W)
    for pts in (roofline(0.24)[:3], roofline(0.24)[2:]):
        rake(sc, side, p, pts, -T - 0.10, 0.04, 0.42, "stone", "rakefar")
    return sc.finish()


def lantern(sc, c):
    """棟の上の、ガラスの屋根の明かり取り。"""
    z0, z1, w, y0, y1 = ZR - 0.4, ZR + 0.22, 1.55, -10.2, 10.0
    sc.B(c - w, c + w, y0, y1, z0, z1, "steel_lt", name="lantern")
    top = ZR + 0.52
    for s in (-1, 1):
        extrude_xz(sc, "lantroof", [(c + s * (w + 0.2), z1 - 0.02), (c, top - 0.14), (c, top), (c + s * (w + 0.2), z1 + 0.12)], y0 - 0.2, y1 + 0.2, "sky")
    for k in range(9):
        y = y0 + (y1 - y0) * k / 8
        extrude_xz(sc, "lantrib", [(c - w - 0.25, z1 + 0.02), (c + w + 0.25, z1 + 0.02), (c + w + 0.25, z1 + 0.18), (c, top + 0.07), (c - w - 0.25, z1 + 0.18)], y - 0.11, y + 0.11, "coping")
    sc.B(c - 0.16, c + 0.16, y0 - 0.22, y1 + 0.22, top - 0.02, top + 0.13, "coping", name="lantridge")
