"""建材店の案 A（2x2 タイル。1960 年代から後の姿。#1185）の Blender モデル。MIT License。

街の中の、車で乗り付ける建材の置き場。奥に前の開いた長い上屋（板の束・形鋼・鉄筋・管を棚に積む）、右に門形のクレーンと鋼材、
左の手前に 2 階建ての事務所、真ん中に荷さばき場、角に H 形鋼と板を組んだ大きな看板。陳列窓のある家具店とは、壁の無い上屋と、見えている鋼材で分ける。
変種は summer・winter。描くのは render_builders_yard.py。座標は敷地の北の角が原点（x = 画面の右下、y = 画面の左下、z = 上。m）。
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
LANES = (("y", 25.0, 19.5, 49.0), ("y", 31.0, 19.5, 49.0), ("x", 22.2, 12.0, 46.0))      # 車の通り道（車道から上屋の前へ）


def build(variant):
    variant, layout = split_layout(variant)
    P = site("builders_yard", S / 2, S / 2)
    m = T.steel_mats(P)
    m["yard"] = F.ground("by_yard", (0.335, 0.325, 0.300), P, panel=(4.4, 4.4), var=0.05, joint=0.78, dirt=(0.190, 0.165, 0.140), noise_=(2.4, 0.07), blobs=[
        (27, 30, 9, 14, 0.5), (43, 34, 9, 13, 0.35), (26, 12, 24, 8, 0.35)])
    T.worn_paving(m["yard"], P, (4.4, 4.4), lines=LANES, dust=0.35)
    m["lane"] = F.ground("by_lane", (0.118, 0.118, 0.122), P, blobs=[(26, 50, 26, 2.4, 0.4)], dirt=(0.178, 0.172, 0.162), noise_=(2.8, 0.10), big=0.08)
    T.worn_paving(m["lane"], P, (8.4, 2.8), var=0.16, crack=0.35, oil=0.5, oil_color=(0.055, 0.054, 0.055), dust=0.45, dust_color=(0.225, 0.215, 0.195), mottle=0.14)
    m["dry"] = m["concrete"].copy()                      # 上屋の下の床（雪が積もらない）
    m["wall_o"] = T.bmat("by_wall", (0.560, 0.505, 0.400), P, rough=0.85, spec=0.18, noise=(1.6, 0.04), streak=(1.2, 0.07, True), grime=(0.14, 0.3, 1.4))
    m["fascia"] = T.bmat("by_fascia", (0.560, 0.180, 0.045), P, rough=0.5, spec=0.35, noise=(1.0, 0.04))
    m["skylight"] = T.bmat("by_skylight", (0.300, 0.335, 0.325), P, rough=0.45, spec=0.35, noise=(0.8, 0.14), noise2=(0.3, 0.12, 0.35, 0.65))
    dry = {key: m[key].copy() for key in ("beam", "beam_hi", "sheet", "rebar", "tubes", "coil", "coil_edge")}
    if variant == "winter":
        T.winter(P, m, ("yard",))
        T.trodden_snow(m, "yard", P, LANES)
    k = T.Kit(P, m, "by")
    k.box("yard", 0, S, 0, S, 0, Z0)
    k.box("lane", 18.6, 35.4, 47.2, S - 0.02, 0.1, Z0 + 0.015)
    shed(k, P, m, dry)
    office(k, P, m)
    steel(k, P, m)
    court(k, P, m)
    k.flush()
    turn_site(P, layout)
    return P


def shed(k, P, m, dry):
    """奥の長い上屋: 柱 6 本・片流れに近い切妻の屋根・橙の幕板。中に 5 間の棚"""
    x0, x1, y0, y1, h, rise = 3.0, 50.2, 3.4, 18.4, 7.4, 1.9
    ze = Z0 + h
    k.box("dry", x0 + 0.02, x1 - 0.02, y0, y1 + 1.0, 0.1, Z0 + 0.12)
    k.box("clad_g", x0, x1, y0, y0 + 0.3, Z0, ze)                                     # 奥の壁
    k.box("clad_g", x0, x0 + 0.3, y0, y1, Z0, ze)
    n = 5
    for i in range(n + 1):
        a = x0 + 0.3 + (x1 - x0 - 0.6) * i / n
        k.box("crane", a - 0.24, a + 0.24, y1 - 0.5, y1 - 0.02, Z0, ze)
        k.box("coping", a - 0.45, a + 0.45, y1 - 0.75, y1 + 0.2, Z0, Z0 + 0.7)
        k.bar("crane", (a, y1 - 0.3, ze - 0.2), (a, y0 + 0.4, ze - 0.2), 0.3, 0.4)
        if i < n:
            b = a + (x1 - x0 - 0.6) / n
            for s, c in ((1, a), (-1, b)):                                            # 柱の頭の方づえ
                k.bar("crane", (c + s * 0.2, y1 - 0.26, ze - 1.7), (c + s * 1.6, y1 - 0.26, ze - 0.3), 0.22)
    T.ridge_roof(k, "x", x0, x1, y0, y1, ze, ze + rise, "roof_s", over=1.0)
    if "snow" not in m:                                                              # 明かり取りの波板（1 間に 2 枚。屋根の波の 2cm 上）
        ym, sl = (y0 + y1) / 2, rise / ((y1 - y0) / 2)
        for i in range(2 * n):
            a = x0 + 0.95 * round((x1 - x0) * (i + 0.5) / (2 * n) / 0.95)
            for f0, f1 in ((0.30, 0.68),):
                ya, yb = y1 + (ym - y1) * f0, y1 + (ym - y1) * f1
                T.roof_sheet("skylight", "x", a - 0.7 + 0.01, a - 0.7 + 1.9, ya, ze + sl * (y1 - ya), yb, ze + sl * (y1 - yb), 0.29, 0.95, 0.03, m["skylight"], P)
    for x in (x0, x1 - 0.3):
        T.gable_wall(k, "clad_g", "x", x, 0.3, y0, y1, ze - 0.02, ze + rise)
    k.box("fascia", x0 - 0.3, x1 + 0.3, y1 + 0.02, y1 + 0.3, ze - 0.75, ze + 0.05)
    k.box("fascia", x1 - 0.02, x1 + 0.28, y0 - 0.3, y1 + 0.02, ze - 0.75, ze + 0.05)
    # 棚の中身（冬も雪を載せない材質で置く）
    q = T.Kit(P, {**m, **dry}, "byd")
    q.m.pop("snow", None)
    w = (x1 - x0 - 0.6) / n
    bays = [x0 + 0.3 + w * i for i in range(n)]
    for i in (0, 1):                                                                 # 板: 床に 2 山、棚の上に 1 段
        a = bays[i] + 0.7
        T.boards(q, a, a + w - 1.4, y1 - 5.2, y1 - 1.2, 5 - i, 11 + i, snow=False)
        T.boards(q, a, a + w - 1.4, y1 - 10.6, y1 - 6.6, 7 - i, 13 + i, snow=False)
    a = bays[2] + 0.6
    T.beams(q, a, y1 - 4.8, w - 1.4, "x", 6, 4, 0.55, 0.52, 0.12, seed=5)
    T.beams(q, a, y1 - 10.4, w - 1.4, "x", 6, 6, 0.55, 0.52, 0.12, seed=6)
    a = bays[3] + 0.6
    T.bundle(q, "tubes", a, a + w - 1.4, y1 - 3.2, Z0 + 0.12, 0.30, 6, "x")
    T.rebar(q, a, a + w - 1.4, y1 - 10.4, y1 - 6.4, n=5, h=1.2)
    a = bays[4] + 0.7
    T.plates(q, a, a + w - 1.6, y1 - 4.8, y1 - 1.4, 9, seed=4)
    T.boards(q, a, a + w - 1.6, y1 - 10.6, y1 - 6.6, 6, 19, snow=False)
    q.flush()
    for i in range(n):
        O.lamp(k, bays[i] + w / 2, y1 + 0.42, ze - 0.95, 0.10)


def office(k, P, m):
    """2 階建ての事務所: 1 階は受付の大きな窓と戸、橙の帯、屋上の機械"""
    x0, x1, y0, y1, h = 3.4, 16.4, 33.0, 45.4, 7.2
    k.box("concrete", x0 - 0.1, x1 + 0.1, y0 - 0.1, y1 + 0.1, Z0, Z0 + 0.5)
    T.flat_block(k, x0, x1, y0, y1, Z0 + 0.4, Z0 + h, "wall_o")
    k.box("fascia", x0 - 0.1, x1 + 0.1, y0 - 0.1, y1 + 0.1, Z0 + 3.55, Z0 + 4.05)
    T.windows(k, "+y", y1, x0 + 0.5, x1 - 0.5, 4, Z0 + 4.65, 2.1, 1.5, lit=(0, 2, 3), nx=2, ny=1, frame="sash_w", sheet=False)
    T.windows(k, "+x", x1, y0 + 0.5, y1 - 0.5, 4, Z0 + 4.65, 2.0, 1.5, lit=(1, 2), nx=2, ny=1, frame="sash_w", sheet=False)
    T.windows(k, "+y", y1, x0 + 0.5, x0 + 6.6, 2, Z0 + 1.0, 2.3, 2.1, lit=(0, 1), nx=2, ny=1, frame="sash_w", name="warm_bright", sheet=False)
    T.windows(k, "+x", x1, y0 + 5.4, y1 - 0.6, 2, Z0 + 1.0, 2.4, 2.1, lit=(0, 1), nx=2, ny=1, frame="sash_w", name="warm_bright", sheet=False)
    F.shutter(k, "+x", x1, y0 + 2.7, Z0 + 0.05, 3.0, 2.8)
    a = x1 - 3.2                                                                     # 入口
    k.wall("glass_lo", "+y", y1, a - 1.2, a + 1.2, -0.02, 0.06, Z0 + 0.4, Z0 + 2.7)
    k.wall(F.lit(k, "glass_lo", "entrance"), "+y", y1, a - 1.02, a - 0.08, 0.04, 0.070, Z0 + 0.6, Z0 + 2.5)
    k.wall(F.lit(k, "glass_lo", "entrance"), "+y", y1, a + 0.08, a + 1.02, 0.04, 0.070, Z0 + 0.6, Z0 + 2.5)
    for u in (-1.28, -0.08, 1.12):
        k.wall("sash_w", "+y", y1, a + u, a + u + 0.16, 0, 0.12, Z0 + 0.4, Z0 + 2.75)
    k.wall("fascia", "+y", y1, a - 1.9, a + 1.9, 0, 1.7, Z0 + 3.05, Z0 + 3.35)
    k.cap(a - 1.9, a + 1.9, y1 + 0.1, y1 + 1.7, Z0 + 3.35, 0.12)
    k.box("coping", a - 1.6, a + 1.6, y1, y1 + 1.5, Z0, Z0 + 0.35)
    for x, y in ((7.0, 36.6), (11.4, 38.0)):
        k.box("clad", x, x + 2.0, y, y + 1.5, Z0 + h - 0.25, Z0 + h + 0.9)
        k.lathe("dark", (x + 1.0, y + 0.75, Z0 + h + 0.905), ((0.55, 0.0), (0.0, 0.002)), n=18)
        k.cap(x, x + 2.0, y, y + 1.5, Z0 + h + 0.9, 0.12)


def steel(k, P, m):
    """右の鋼材の置き場: 形鋼・管・コイル・鉄筋と、またいで走る黄色いクレーン"""
    T.beams(k, 37.8, 22.6, 11.8, "x", 6, 4, 0.6, 0.55, 0.12, seed=2)
    T.bundle(k, "tubes", 37.8, 49.4, 30.0, Z0, 0.36, 5, "x")
    T.rebar(k, 37.8, 49.0, 41.0, 44.6, n=5, h=0.75)
    T.coil_rows(k, 38.8, 47.6, 4, 1, 0.95, 1.7, "y")
    T.plates(k, 46.6, 50.8, 46.0, 49.6, 7, seed=7)
    T.bridge_crane(k, "y", 36.0, 36.2, 51.0, 7.6, trolley=0.42, leg=4.0, cargo=lambda x, y, z: T.beams(k, x - 3.2, y - 0.6, 6.4, "x", 3, 1, 0.55, 0.5, 0.12, z - 1.3, 8))


def court(k, P, m):
    """荷さばき場: トラック 2 台・フォークリフト・板の束、角の看板、生け垣"""
    T.lorry_flat(k, P, m, 22.4, 31.6, (0, 1), "lorry2", "beam")
    T.lorry_flat(k, P, m, 29.6, 38.0, (0, 1), "lorry", "board")
    T.forklift(k, P, m, 20.8, 42.6, (1, 0))
    T.boards(k, 5.0, 11.6, 23.0, 26.2, 3, 31)
    T.boards(k, 5.0, 11.6, 27.4, 30.6, 2, 32)
    T.boards(k, 13.0, 17.4, 24.0, 28.6, 3, 33, axis="y")
    # 看板: 立てた 2 本の H 形鋼に、板の束の形
    x, y = 7.4, 49.6
    k.box("coping", x - 4.6, x + 4.6, y - 1.1, y + 1.1, Z0, Z0 + 0.5)
    for u in (-3.6, 3.6):
        for v in (-0.55, 0.40):
            k.box("fascia", x + u - 0.42, x + u + 0.42, y + v, y + v + 0.15, Z0 + 0.4, Z0 + 6.6)
        k.box("fascia", x + u - 0.09, x + u + 0.09, y - 0.42, y + 0.42, Z0 + 0.4, Z0 + 6.6)
    k.box("linen", x - 3.1, x + 3.1, y - 0.2, y + 0.2, Z0 + 2.5, Z0 + 6.2)
    k.box("sash", x - 3.2, x + 3.2, y - 0.16, y + 0.16, Z0 + 2.36, Z0 + 6.34)
    white = F.lit(k, "linen", "white")
    k.wall(white, "+y", y + 0.2, x - 2.95, x + 2.95, 0, 0.012, Z0 + 2.65, Z0 + 6.05)
    for a0, a1, z0, z1 in ((-2.5, -0.5, 5.2, 5.65), (-1.72, -1.28, 3.45, 5.2), (-2.5, -0.5, 3.0, 3.45)):      # H の断面の印
        k.wall("fascia", "+y", y + 0.2, x + a0, x + a1, 0.0, 0.05, Z0 + z0, Z0 + z1)
    for i in range(3):                                                               # 板の印
        k.wall("board1", "+y", y + 0.2, x + 0.4, x + 2.6, 0.0, 0.05, Z0 + 3.0 + 0.95 * i, Z0 + 3.72 + 0.95 * i)
    k.cap(x - 3.2, x + 3.2, y - 0.2, y + 0.2, Z0 + 6.34, 0.12, 0.0)
    F.hedge(P, m, 12.6, 18.0, 50.6, 51.8, 0.9, 9)
    for i, (x, y, h, r) in enumerate(((1.8, 31.2, 5.2, 1.4), (1.9, 21.6, 5.0, 1.4))):
        F.tree(k, P, m, x, y, h, r, 20 + i)
    if "snow" not in m:
        for i in range(4):
            k.box("line", 19.6 + 5.0 * i - 0.12, 19.6 + 5.0 * i + 0.12, 26.6, 33.4 if i in (0, 3) else 34.6, Z0 - 0.05, Z0 + 0.03) if i in (0, 1) else None
