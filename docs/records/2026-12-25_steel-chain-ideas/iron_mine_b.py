"""鉄鉱山の案 B（3x3 タイル。#1171）の Blender モデル。MIT License。

山を削る露天掘り: 奥の緑の山を、赤い壁の 5 段の段に削った物。段の上にショベルとダンプ、下に細長い鉱石の山 2 つ、
手前に斜めの覆いのコンベヤーと、道路と線路へ落とす丸い貯蔵の塔（サイロ）2 本。地面より下は描かない。
変種は summer・winter。描くのは render_ideas.py。座標は敷地の北の角が原点（x = 画面の右下、y = 画面の左下、z = 上。m）。
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import parts_steel as T  # noqa: E402
from parts_steel import F, O, Z0, mix, nz, site, smooth  # noqa: E402

CELL = 768
ORIGIN_Y = 384
S = 79.2
VARIANTS = ("summer", "winter")
TILES = (S / 2, S / 2, 3, 3)
FOOT = 54.0                       # 山の裾の、北の角からの距離
BENCH, WIDE, STEPS = 3.3, 5.0, 5  # 段の高さ・奥行き・数
TOP = BENCH * STEPS


def reach(x, y):
    """山の裾から奥への距離（裾の外は負）。北の角を囲む、うねった弧。山は北の角に寄り、両端で低くなる"""
    r = (abs(x / 1.02) ** 2.3 + abs(y / 0.98) ** 2.3) ** (1 / 2.3)
    a = math.atan2(y, x)
    return FOOT - r + 2.6 * nz(math.cos(a) * 2.6 + 3.0, math.sin(a) * 2.6) + 0.5 * nz(x * 0.3, y * 0.3, 1.0)


def cut_edge(x, y):
    """削った所か（1）、元の斜面か（0）。両端は元の草の斜面のまま"""
    a = math.degrees(math.atan2(y, x)) + 5 * nz(x * 0.12, y * 0.12, 8.0)
    return smooth(8, 13, a) * smooth(82, 77, a)


def ramp(x, y, d):
    """段をつなぐ斜めの道 (中心の高さ, 掛かり具合)"""
    a = math.degrees(math.atan2(y, x))
    u = (a - 20) / 48.0
    if not -0.04 < u < 1.04:
        return 0.0, 0.0
    u = max(0.0, min(1.0, u))
    c = 1.6 + (WIDE * 3 + 1.2) * u
    return BENCH * 3 * u, smooth(2.5, 1.8, abs(d - c))


def height(x, y):
    d = reach(x, y)
    if d < -1.0:
        return 0.0
    steps = BENCH * sum(smooth(0.2 + WIDE * i, 1.35 + WIDE * i, d) for i in range(STEPS))
    r, k = ramp(x, y, d)
    steps += (r - steps) * k
    steps += 0.15 * nz(x * 0.7, y * 0.7, 9.0) * smooth(0, 1, d)
    hill = 0.80 * max(0.0, d - 0.4) * smooth(-1, 6, d) + 1.0 * nz(x * 0.14, y * 0.14, 4.0) * smooth(0, 6, d)
    top = TOP + 2.6 * smooth(STEPS * WIDE - 1, STEPS * WIDE + 12, d) + 0.8 * nz(x * 0.12, y * 0.12, 4.0) * smooth(STEPS * WIDE, STEPS * WIDE + 4, d)
    hill = min(hill, top)
    if d > STEPS * WIDE - 1.5:
        steps = max(steps, steps + (top - steps) * smooth(STEPS * WIDE - 1.5, STEPS * WIDE + 3, d))
    c = cut_edge(x, y)
    h = hill + (steps - hill) * c
    return max(0.0, h * smooth(-0.6, 0.4, d) * smooth(0.0, 5.0, S - x) * smooth(0.0, 5.0, S - y))


def build(variant):
    P = site("iron_mine_b", S / 2, S / 2)
    m = T.steel_mats(P)
    snow = variant == "winter"
    m["yard"] = F.ground("ib_yard", (0.300, 0.205, 0.135), P, dirt=(0.215, 0.095, 0.054), noise_=(2.2, 0.10), big=0.08, blobs=[
        (44, 44, 18, 18, 0.75), (60, 30, 18, 12, 0.6), (30, 62, 14, 14, 0.6), (64, 62, 14, 14, 0.45)])
    m["road"] = F.ground("ib_road", (0.345, 0.240, 0.160), P, dirt=(0.225, 0.120, 0.075), noise_=(2.6, 0.08), big=0.06)
    if snow:
        T.winter(P, m, ("yard",))

    def color(x, y, h, s):
        d = reach(x, y)
        c = cut_edge(x, y)
        _, k = ramp(x, y, d)
        g = mix((0.110, 0.150, 0.050), (0.165, 0.185, 0.075), 0.5 + 0.9 * nz(x * 0.25, y * 0.25, 2.0))
        grass = max(1 - c, smooth(STEPS * WIDE + 0.8, STEPS * WIDE + 2.6, d))
        flat = mix((0.310, 0.175, 0.108), (0.235, 0.098, 0.055), 0.5 + 0.9 * nz(x * 0.16, y * 0.16, 2.0))
        if snow:
            flat = mix(T.SNOW_COLOR, flat, 0.10 * smooth(0.0, 0.5, nz(x * 0.3, y * 0.3)))
            g = mix(T.SNOW_COLOR, g, 0.10 + 0.25 * smooth(0.45, 0.8, s))
        flat = mix(flat, (0.355, 0.235, 0.155), 0.85 * k * c)
        rock = mix(flat, T.strata(x, y, h), smooth(0.30, 0.62, s))
        return mix(rock, g, grass) if d > 0 else m_yard(x, y, snow)
    T.terrain(P, height, color, 0.0, 62.0, 0.0, 62.0, 0.3, "hill")
    k = T.Kit(P, m, "ib")
    k.box("yard", 62.0, S, 0, S, 0, Z0)
    k.box("yard", 0, 62.0, 62.0, S, 0, Z0)
    k.box("yard", 0.05, 61.95, 0.05, 61.95, 0, Z0 + 0.012)          # 地形の平らな所の上の地面（色をそろえる）
    k.box("road", 30.0, 35.4, 50.0, S - 0.02, 0.1, Z0 + 0.03)
    k.box("road", 35.38, S - 0.02, 61.6, 66.6, 0.1, Z0 + 0.03)
    works(k, P, m)
    machines(k, P, m)
    silos(k, P, m)
    camp(k, P, m)
    k.flush()
    return P


def m_yard(x, y, snow):
    return T.SNOW_COLOR if snow else mix((0.300, 0.205, 0.135), (0.215, 0.095, 0.054), 0.5 + 0.6 * nz(x * 0.1, y * 0.1))


def on(x, y):
    """段の上の高さ（Z0 からの）"""
    return max(height(x + a, y + b) for a in (-1.2, 0, 1.2) for b in (-1.2, 0, 1.2))


def machines(k, P, m):
    x, y = 25.6, 30.4
    T.shovel(k, x, y, on(x, y), 200, 0.85)
    x, y = 33.6, 25.0
    T.dumper(k, P, m, x, y, on(x, y), (0, 1))
    x, y = 16.8, 42.0
    T.dumper(k, P, m, x, y, on(x, y), (0, 1), None)
    x, y = 42.8, 9.6
    T.shovel(k, x, y, on(x, y), 170, 0.75)
    T.dumper(k, P, m, 32.6, 66.0, 0.02, (0, -1), None)
    for i, (x, y, h, r) in enumerate(((5, 7, 5.4, 1.8), (9.5, 3.4, 5.0, 1.7), (3.0, 14.0, 5.2, 1.8), (13.6, 9.6, 4.8, 1.6), (18.8, 3.2, 5.0, 1.7), (8.6, 17.6, 4.8, 1.7), (3.2, 23.4, 4.6, 1.5), (26.5, 3.6, 4.6, 1.5),
                                      (3.0, 34.0, 4.6, 1.5), (38.0, 2.6, 4.4, 1.4), (2.8, 44.6, 4.6, 1.5), (47.6, 2.6, 4.2, 1.3))):
        z = height(x, y)
        n = T.Kit(P, m, f"tree{i}")
        n.rod("trunk", x, y, Z0 + z - 0.4, Z0 + z + h - r * 0.9, 0.22, 0.15, 8)
        n.flush()
        F.foliage(P, m[f"leaf{i % 2}"], x, y, Z0 + z + h - r * 0.85, r, 80 + i)
        F.foliage(P, m[f"leaf{(i + 1) % 2}"], x + 0.5 * r, y + 0.4 * r, Z0 + z + h - r * 1.3, r * 0.62, 180 + i)


def works(k, P, m):
    """荒砕きの建屋と、コンベヤー、細長い鉱石の山 2 つ"""
    T.hall(k, "y", 45.6, 56.0, 39.6, 48.6, 9.0, 2.0, "clad_b", "roof_s", ribs=3.4)      # x = 39.6〜48.6
    T.windows(k, "+x", 48.6, 46.0, 55.6, 3, Z0 + 5.4, 1.9, 1.8, lit=(0, 2))
    k.wall("dark", "+y", 56.0, 41.4, 46.8, -0.05, 0.16, Z0 + 0.1, Z0 + 5.4)
    k.wall("crane", "+y", 56.0, 40.9, 47.3, 0.0, 0.34, Z0 + 5.4, Z0 + 5.9)
    O.lamp(k, 44.1, 56.5, Z0 + 6.4, 0.11)
    T.gallery(k, (48.0, 51.4, Z0 + 6.4), (66.0, 51.4, Z0 + 16.4), legs=(0.42, 0.74), wall="clad_b")
    T.pile(P, k, "ore", 66.4, 21.0, 7.4, 6.6, 5.6, 21, ridge=9.0)
    T.pile(P, k, "ore", 66.4, 36.8, 7.4, 6.2, 5.2, 24, ridge=9.0)
    T.pile(P, k, "ore", 17.0, 68.4, 6.0, 5.8, 4.6, 27, ridge=9.0)
    T.dumper(k, P, m, 53.6, 29.0, 0.02, (1, 0))
    T.shovel(k, 52.0, 34.6, 0, 20, 0.62)


def silos(k, P, m):
    """丸い貯蔵の塔 2 本（下を線路と道路が通る）と、頭をつなぐ機械の家"""
    y = 51.4
    for x in (62.6, 71.6):
        for i in range(8):
            a = T.TAU * (i + 0.5) / 8
            k.rod("concrete", x + 3.5 * math.cos(a), y + 3.5 * math.sin(a), Z0, Z0 + 5.0, 0.42, n=10)
        k.lathe("concrete", (x, y, 0), ((0.0, Z0 + 4.6), (4.2, Z0 + 4.6), (4.2, Z0 + 16.6), (0.0, Z0 + 16.6)), n=44)
        for z in (5.2, 8.0, 10.8, 13.6, 16.2):
            k.lathe("coping", (x, y, 0), ((4.2, Z0 + z - 0.16), (4.32, Z0 + z - 0.13), (4.32, Z0 + z + 0.13), (4.2, Z0 + z + 0.16)), n=44)
        k.lathe("shell_dk", (x, y, 0), ((2.6, Z0 + 4.6), (0.8, Z0 + 2.9), (0.8, Z0 + 2.5), (0, Z0 + 2.5)), n=24)
        O.lamp(k, x + 1.0, y + 4.3, Z0 + 4.9, 0.12)
    x0, x1 = 58.6, 75.6
    k.box("clad_b", x0, x1, y - 2.6, y + 2.6, Z0 + 16.5, Z0 + 20.6)
    T.wall_sheet("hdS", P, "+y", y + 2.6, x0, x1, Z0 + 16.7, Z0 + 20.6, 0.012, 0.95, 0.07, m["clad_b"])
    T.wall_sheet("hdE", P, "+x", x1, y - 2.6, y + 2.6, Z0 + 16.7, Z0 + 20.6, 0.012, 0.95, 0.07, m["clad_b"])
    for x in (x0, x1 - 0.3):
        T.gable_wall(k, "clad_b", "x", x, 0.3, y - 2.6, y + 2.6, Z0 + 20.59, Z0 + 21.8)
    T.ridge_roof(k, "x", x0, x1, y - 2.6, y + 2.6, Z0 + 20.6, Z0 + 21.8, "roof_s", over=0.5)
    T.windows(k, "+y", y + 2.6, x0 + 0.4, x1 - 0.4, 6, Z0 + 18.0, 1.6, 1.4, lit=(1, 2, 4))
    T.windows(k, "+x", x1, y - 2.0, y + 2.0, 1, Z0 + 18.0, 1.6, 1.4, lit=(0,))
    O.ladder(k, 71.6, y, 62, 4.2, Z0 + 0.4, Z0 + 16.6)
    T.track(k, "x", 53.0, S - 0.02, y)
    for i, c in enumerate((58.2, 73.0)):
        from iron_mine import ore_car
        ore_car(k, c, y, i)
    T.lorry_flat(k, P, m, 70.2, 64.1, (1, 0), "lorry2", None)


def camp(k, P, m):
    T.hall(k, "x", 42.0, 58.0, 69.6, 76.6, 4.6, 1.8, "wall_c", "roof_s", base="brick", base_h=1.0, sheet=False)
    T.windows(k, "+y", 76.6, 42.4, 57.6, 5, Z0 + 1.6, 1.8, 1.6, lit=(0, 1, 3), frame="sash_w", sheet=False, skip=(2,))
    k.wall("door", "+y", 76.6, 49.3, 50.7, 0, 0.16, Z0 + 0.1, Z0 + 2.6)
    T.windows(k, "+x", 58.0, 70.0, 76.2, 2, Z0 + 1.6, 1.8, 1.6, lit=(1,), frame="sash_w", sheet=False)
    O.lamp(k, 50.0, 76.9, Z0 + 3.3, 0.1)
    F.car(P, m, 63.6, 73.0, (0, 1), "car1")
    F.car(P, m, 67.0, 73.0, (0, 1), "car2")
    for i, (x, y, h, r) in enumerate(((76.4, 72.0, 5.6, 1.7), (72.4, 76.8, 5.2, 1.6), (77.0, 5.0, 6.0, 1.9), (38.6, 76.2, 5.0, 1.5), (4.0, 76.4, 5.4, 1.7), (3.0, 60.0, 5.6, 1.7), (76.8, 60.0, 4.8, 1.4))):
        F.tree(k, P, m, x, y, h, r, 90 + i)
    for i, (x, y, rx, ry) in enumerate(((3, 66, 3.4, 13), (13, 77.2, 15, 1.8), (74, 75, 5.6, 4.0), (76.6, 5.4, 3.0, 6.0), (62, 2.4, 14, 2.4), (77.8, 30, 1.6, 12), (50, 78, 12, 1.4))):
        O.patch(k, "grass", x, y, rx, ry, i + 13, z=0.034 + 0.003 * i, S=S)
    O.rail(k, [(0.5, 78.7, Z0), (29.0, 78.7, Z0)], h=1.5, gap=6.6, t=0.30, mt="frame")
