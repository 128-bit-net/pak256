"""製鉄所の案 A（4x4 タイル。#1185）の Blender モデル。MIT License。

20 世紀の前半の姿: 奥の辺に高炉 2 基（頂の弁まで 36m）と熱風炉 3 本ずつ・鋳床の建屋、左の辺に平炉の建屋と 5 本の煙突、
手前の左に圧延の長い建屋、真ん中に鉱石・石炭・石灰石の山と門形のクレーン、右の手前に鋼材の積み場。256 のセルに収まる高さで作る。
溶けた鉄（molten）: 鋳床の樋と口・鍋の車・鋼塊の台車。まわりの照り返し（ember）: 鋳床の中と平炉の建屋の口。
変種は summer・winter。描くのは render_steel_mill.py。座標は敷地の北の角が原点（x = 画面の右下、y = 画面の左下、z = 上。m）。
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import parts_steel as T  # noqa: E402
from parts_steel import F, O, Z0, site  # noqa: E402

from parts_industry import split_layout, turn_site, turned_variants  # noqa: E402

CELL = 1024
ORIGIN_Y = 640
S = 105.6
VARIANTS = turned_variants(("summer", "winter"))   # 配置 1〜3 は末尾に _1〜_3
TILES = (S / 2, S / 2, 4, 4)
LANES = (("x", 81.0, 36.0, 104.0), ("x", 61.0, 84.0, S + 2), ("y", 90.5, 44.0, 64.0), ("x", 45.2, 34.0, 100.0))      # 構内の車の通り道
BF = ((19.5, 19.6), (72.3, 19.6))                  # 高炉の中心
STACKS = tuple((24.0, 55.6 + 9.6 * i, 30.5) for i in range(5))     # 平炉の煙突（煙を出す所）


def build(variant):
    variant, layout = split_layout(variant)
    P = site("steel_mill", S / 2, S / 2)
    m = T.steel_mats(P)
    m["yard"] = F.ground("sm_yard", (0.265, 0.245, 0.220), P, panel=(8.8, 8.8), var=0.03, joint=0.90, dirt=(0.150, 0.092, 0.070), noise_=(1.6, 0.09), big=0.09, blobs=[
        (20, 28, 26, 16, 0.55), (72, 28, 26, 16, 0.55), (52, 57, 26, 12, 0.85), (78, 57, 16, 10, 0.8), (30, 74, 8, 34, 0.4)])
    T.worn_paving(m["yard"], P, (8.8, 8.8), var=0.09, oil=0.55, oil_color=(0.085, 0.066, 0.056), crack=0.28, dust=0.40, dust_color=(0.250, 0.150, 0.110), lines=LANES)
    m["coalyard"] = F.ground("sm_coalyard", (0.150, 0.128, 0.115), P, dirt=(0.045, 0.040, 0.038), noise_=(1.6, 0.12), big=0.10, blobs=[(50, 72, 22, 10, 0.95)])
    T.worn_soil(m["coalyard"], P, wet=(0.060, 0.050, 0.046), pale=(0.215, 0.165, 0.135), amt=0.5)
    m["road"] = F.ground("sm_road", (0.120, 0.118, 0.118), P, dirt=(0.175, 0.150, 0.130), noise_=(2.6, 0.09), big=0.07, blobs=[(60, 102.6, 60, 2.4, 0.4)])
    T.worn_paving(m["road"], P, (13.2, 2.4), var=0.12, oil=0.45, oil_color=(0.060, 0.056, 0.055), crack=0.32, dust=0.45, dust_color=(0.215, 0.170, 0.140), mottle=0.13)
    if variant == "winter":
        T.winter(P, m, ("yard",))
        T.trodden_snow(m, "yard", P, LANES)
    k = T.Kit(P, m, "sm")
    grounds(k)
    irons(k, P, m)
    shop(k, P, m)
    mill(k, P, m)
    stock(k, P, m)
    products(k, P, m)
    if layout:
        irons_back(k)
        blower_back(k)
        shop_back(k)
        mill_back(k)
    k.flush()
    turn_site(P, layout)
    return P


def grounds(k):
    k.box("yard", 0, S, 0, S, 0, Z0)
    k.box("coalyard", 37.6, 86.0, 63.6, 79.4, 0.1, Z0 + 0.02)
    k.box("road", 0.02, S - 0.02, 100.2, 105.0, 0.1, Z0 + 0.02)
    k.box("road", 33.6, 37.4, 49.0, 100.22, 0.1, Z0 + 0.024)
    for i in range(16):
        x = 2.4 + 6.6 * i
        k.box("line", x, x + 2.6, 102.5, 102.75, Z0 + 0.02, Z0 + 0.035)
    T.track(k, "x", 0.02, S - 0.02, 43.2)
    T.track(k, "x", 27.0, S - 0.02, 47.2)
    T.track(k, "y", 45.0, 99.6, 30.6)
    T.track(k, "x", 86.6, S - 0.02, 86.4)


def irons(k, P, m):
    """高炉 2 組: 高炉・巻き上げの橋・除塵器・熱風炉・鋳床の建屋。間に送風機の建屋、太いガスの管"""
    for i, (x, y) in enumerate(BF):
        top = T.dust_catcher(k, x + 11.6, y + 4.4)
        T.furnace(k, x, y, 1.0, down=(x + 11.6, y + 4.4, top), skip=15.6)
        T.cast_house(k, x - 6.8, x + 6.8, y + 6.4, 40.1, spout=3.1)
        T.stoves(k, [x + 12.4 + 6.1 * j for j in range(3)], 11.6, 2.6, 19.4 - 0.0, main=(x + 5.6, y - 0.6, Z0 + 8.1))
        T.ladle_car(k, "x", x, 43.2)
    T.ladle_car(k, "x", BF[0][0] + 7.4, 43.2)
    T.ladle_car(k, "x", BF[1][0] + 7.4, 43.2, False)
    T.shunter(k, "x", BF[0][0] + 15.2, 43.2, -1)
    T.chimney(k, 49.8, 8.6, 32.4, 1.75, 1.25, lamp=True)
    T.chimney(k, 102.4, 10.4, 32.4, 1.65, 1.2, lamp=True)
    # 送風機の建屋（煉瓦・縦長の窓）
    x0, x1, y0, y1 = 42.6, 57.6, 24.0, 37.6
    T.hall(k, "x", x0, x1, y0, y1, 10.4, 2.6, "brick", "roof_s", base="coping", base_h=0.8, sheet=False)
    for i in range(4):
        a = x0 + (x1 - x0) * (i + 0.5) / 4
        F.window(k, "+y", y1, a, Z0 + 3.0, 1.9, 5.2, 2, 4, frame="sash_w", lintel="coping")
        if i != 2:
            T.light_window(k, "+y", y1, a, Z0 + 3.0, 1.9, 5.2, 4, "warm", frame="sash_w", nx=2)
    for i in range(3):
        a = y0 + (y1 - y0) * (i + 0.5) / 3
        F.window(k, "+x", x1, a, Z0 + 3.0, 1.9, 5.2, 2, 4, frame="sash_w", lintel="coping")
        if i == 1:
            T.light_window(k, "+x", x1, a, Z0 + 3.0, 1.9, 5.2, 4, "warm", frame="sash_w", nx=2)
    for a in (x0 + 0.2, (x0 + x1) / 2, x1 - 0.2):
        k.wall("brick_hi", "+y", y1, a - 0.35, a + 0.35, 0, 0.22, Z0 + 0.8, Z0 + 10.2)
    T.trestle_pipe(k, ((31.1, 27.2, Z0 + 7.2), (31.1, 40.6, Z0 + 7.2), (62.0, 40.6, Z0 + 7.2), (62.0, 24.0, Z0 + 7.2), (81.2, 24.0, Z0 + 7.2)), 0.85, gap=10.0)


def shop(k, P, m):
    """平炉の建屋（左の辺に沿う。棟は y の向き）: 高い本棟・右の低い張り出し・煙突 5 本・手前の開いた口"""
    x0, x1, y0, y1, h, rise = 3.4, 20.6, 50.0, 98.6, 17.0, 3.4
    ze, zr = T.hall(k, "y", y0, y1, x0, x1, h, rise, "clad_g", "roof_r", base="brick", base_h=2.4, monitor=(y0 + 3, y1 - 3, 2.8, 2.6), ribs=6.1)
    T.monitor_lights(k, "y", y0 + 3, y1 - 3, (x0 + x1) / 2, 2.8, zr - rise / 8.6 * 2.8 + 0.45, zr + 2.6 - 0.35, (1, 2, 5, 6, 7, 10), "warm")
    T.windows(k, "+x", x1, y0 + 0.6, y1 - 0.6, 8, Z0 + 11.6, 3.6, 3.0, lit=(0, 1, 3, 4, 6), nx=4)
    # 張り出し（蓄熱室と煙道）
    T.plate("annexr", "y", y0 + 2, y1 - 5.0, 27.4, Z0 + 5.6, x1 - 0.2, Z0 + 8.4, 0.0, 0.2, T.slope_mat(m, "roof_r", "y"), P)
    T.roof_sheet("annexs", "y", y0 + 2.01, y1 - 5.01, 27.4, Z0 + 5.6, x1 - 0.2, Z0 + 8.4, 0.21, 0.95, 0.1, T.slope_mat(m, "roof_r", "y"), P)
    k.sheet("y", y0 + 2, y1 - 5.0, 27.4, Z0 + 5.6, x1 - 0.2, Z0 + 8.4, 0.31)
    k.box("brick", x1 - 0.1, 26.8, y0 + 2.6, y1 - 5.6, Z0, Z0 + 5.8)
    k.convex("brick", [(x, y, z) for y in (y1 - 5.62, y1 - 5.9) for x, z in ((x1, Z0 + 5.7), (26.8, Z0 + 5.7), (x1, Z0 + 8.2))], [(0, 1, 2), (3, 4, 5), (0, 1, 4, 3), (1, 2, 5, 4), (2, 0, 3, 5)])
    T.windows(k, "+x", 26.8, y0 + 3.2, y1 - 6.2, 9, Z0 + 1.6, 2.4, 2.4, lit=(1, 3, 4, 7), sheet=False)
    for x, y, h1 in STACKS:
        T.chimney(k, x, y, h1, 1.55, 1.1)
    O.beacon(k, STACKS[0][0] + 0.9, STACKS[0][1] + 0.9, 30.0, 0.17)
    O.beacon(k, STACKS[4][0] + 0.9, STACKS[4][1] + 0.9, 30.0, 0.17)
    # 手前の口: 照り返しと、鋳込みの鍋・鋼塊の台車
    xm = (x0 + x1) / 2
    k.wall("ember", "+y", y1, xm - 5.2, xm + 5.2, -0.02, 0.20, Z0 + 0.05, Z0 + 9.4)
    k.wall("truss", "+y", y1, xm - 5.7, xm + 5.7, 0, 0.5, Z0 + 9.4, Z0 + 10.0)
    for a in (xm - 5.5, xm + 5.5, xm):
        k.wall("truss", "+y", y1, a - 0.24, a + 0.24, 0, 0.42, Z0, Z0 + 9.4)
    k.wall("ladle", "+y", y1, xm + 1.2, xm + 4.6, 0.18, 0.34, Z0 + 3.4, Z0 + 7.0)       # つった鍋の影
    k.wall("molten", "+y", y1, xm + 1.4, xm + 4.4, 0.18, 0.36, Z0 + 6.7, Z0 + 7.15)
    k.wall("molten", "+y", y1, xm + 2.75, xm + 3.1, 0.18, 0.36, Z0 + 1.6, Z0 + 3.4)
    k.wall("molten", "+y", y1, xm - 4.4, xm - 1.2, 0.18, 0.30, Z0 + 0.3, Z0 + 1.5)
    O.lamp(k, xm - 5.9, y1 + 0.45, Z0 + 10.6, 0.12)
    O.lamp(k, xm + 5.9, y1 + 0.45, Z0 + 10.6, 0.12)
    T.windows(k, "+y", y1, x0 + 0.8, x1 - 0.8, 4, Z0 + 12.0, 2.4, 2.8, lit=(0, 1, 3))
    T.ingots(k, "y", 82.0, 30.6, 4)
    T.ingots(k, "y", 71.8, 30.6, 4)
    T.shunter(k, "y", 62.4, 30.6, -1, "crane")


def mill(k, P, m):
    """圧延の長い建屋（棟は x の向き）。煙突 1 本の加熱炉の棟を後ろに付ける"""
    x0, x1, y0, y1, h, rise = 39.4, 86.2, 82.6, 98.8, 9.6, 3.0
    ze, zr = T.hall(k, "x", x0, x1, y0, y1, h, rise, "clad_g", "roof_s", base="brick", base_h=1.8, monitor=(x0 + 4, x1 - 4, 2.5, 2.0), ribs=5.2)
    T.monitor_lights(k, "x", x0 + 4, x1 - 4, (y0 + y1) / 2, 2.5, zr - rise / 8.1 * 2.5 + 0.45, zr + 2.0 - 0.35, (1, 2, 3, 6, 7, 9), "warm")
    T.windows(k, "+y", y1, x0 + 0.4, x1 - 0.4, 9, Z0 + 4.4, 3.3, 3.2, lit=(0, 1, 3, 4, 6, 7), nx=4)
    T.windows(k, "+x", x1, y0 + 8.4, y1 - 0.6, 2, Z0 + 4.4, 2.6, 3.2, lit=(1,), nx=3)
    k.wall("dark", "+x", x1, 83.6, 89.2, 0, 0.16, Z0 + 0.1, Z0 + 6.0)
    k.wall("ember", "+x", x1, 84.0, 88.8, 0.1, 0.18, Z0 + 0.3, Z0 + 5.4)
    k.wall("molten", "+x", x1, 84.8, 88.0, 0.1, 0.22, Z0 + 1.0, Z0 + 1.6)                 # 出てくる赤い鋼片
    k.wall("trim", "+x", x1, 83.1, 89.7, 0, 0.5, Z0 + 6.0, Z0 + 6.5)
    O.lamp(k, x1 + 0.6, 86.4, Z0 + 7.0, 0.12)
    F.shutter(k, "+y", y1 + 0.1, 0.5 * (x0 + x1), Z0 + 0.05, 4.2, 4.0)
    for i in range(5):
        a = x0 + 7 + 8.4 * i
        k.rod("clad", a, y0 + 3.6, zr - 2.4, zr - 0.2, 0.55, n=14)
        k.lathe("trim", (a, y0 + 3.6, zr - 0.2), ((0.8, 0.0), (0.8, 0.2), (0.0, 0.45)), n=14)
    T.flatcar(k, "x", 93.6, 86.4, "beam")


def stock(k, P, m):
    """原料の置き場: 鉱石 2 山・石炭・石灰石と、またいで走る門形のクレーン。鉱石の貨車"""
    T.pile(P, k, "ore", 51.0, 56.2, 7.8, 6.4, 6.6, 31, ridge=9.0)
    T.pile(P, k, "ore", 78.4, 56.4, 7.2, 6.2, 5.6, 33, ridge=3.0)
    T.pile(P, k, "coal", 50.6, 71.6, 7.6, 6.2, 6.0, 35, ("coal_hi", "coal_lump"), ridge=9.0)
    T.pile(P, k, "lime", 78.2, 71.8, 6.0, 5.8, 4.4, 37, None)
    T.bridge_crane(k, "x", 65.4, 49.8, 79.8, 13.6, over=(0.6, 0.6), trolley=0.30, cargo=T.grab(k), leg=5.4)
    from iron_mine import ore_car
    for i in range(3):
        ore_car(k, 44.0 + 11.0 * i, 47.2, True)
    T.shovel(k, 88.6, 60.4, 0, 190, 0.62)


def products(k, P, m):
    """鋼材の積み場: コイル・形鋼・厚板と、黄色い門形のクレーン。鋼材を運ぶトラック"""
    k.box("concrete", 87.4, S - 1.0, 64.6, 83.6, 0.1, Z0 + 0.05)
    T.coil_rows(k, 89.4, 67.2, 4, 3, 1.0, 1.7, "y")
    T.beams(k, 98.6, 66.0, 7.6, "y", 6, 4, 0.6, 0.55, 0.12, seed=3)
    T.beams(k, 98.6, 75.0, 7.6, "y", 6, 3, 0.6, 0.55, 0.12, seed=4)
    T.plates(k, 88.6, 96.4, 75.4, 78.4, 6, seed=2)
    T.plates(k, 88.6, 96.4, 79.6, 82.4, 4, seed=6)
    T.bridge_crane(k, "y", 73.6, 87.6, 103.6, 8.6, trolley=0.62, leg=4.4, cargo=lambda x, y, z: k.box("beam", x - 2.6, x + 2.6, y - 0.3, y + 0.3, z - 0.7, z - 0.1))
    k.box("concrete", 88.6, S - 1.0, 89.4, 99.4, 0.1, Z0 + 0.05)
    T.coil_rows(k, 90.4, 91.4, 6, 2, 1.0, 1.7, "y")
    T.bundle(k, "tubes", 91.0, 100.6, 97.4, Z0 + 0.1, 0.34, 4, "x")
    T.lorry_flat(k, P, m, 76.0, 101.6, (1, 0), "lorry2", "coil")
    T.lorry_flat(k, P, m, 40.0, 103.8, (-1, 0), "lorry", "beam")
    T.clarifier(k, 95.4, 27.6)
    T.clarifier(k, 86.2, 36.6, 3.6)
    k.box("brick", 95.0, 101.0, 35.6, 39.8, Z0, Z0 + 3.4)
    k.box("roof", 94.7, 101.3, 35.3, 40.1, Z0 + 3.4, Z0 + 3.7)
    k.cap(94.7, 101.3, 35.3, 40.1, Z0 + 3.7)
    T.windows(k, "+y", 39.8, 95.3, 100.7, 2, Z0 + 1.0, 1.7, 1.5, lit=(1,), nx=2, frame="sash_w", sheet=False)
    for i, (x, y, h, r) in enumerate(((2.6, 47.2, 5.4, 1.6), (2.4, 5.4, 6.0, 1.8), (103.4, 52.0, 5.2, 1.5), (103.6, 60.0, 5.2, 1.5))):
        F.tree(k, P, m, x, y, h, r, 40 + i)
    for i, (x, y, rx, ry) in enumerate(((2.4, 5, 2.6, 6), (2.2, 47.0, 2.2, 2.4), (103.6, 55.6, 2.0, 7.4))):
        O.patch(k, "grass", x, y, rx, ry, i + 3, z=0.030 + 0.003 * i, S=S)


# ---------- 裏の面（#1431。配置 1〜3 だけで作る。壁の部品は iron_mine.py の裏の面の節） ----------
def arc_rail(k, x, y, z, r, a0, a1):
    """輪の足場の、裏の側の手すり"""
    n = max(3, round(abs(a1 - a0) / 22))
    O.rail(k, [(x + r * math.cos(math.radians(a0 + (a1 - a0) * i / n)), y + r * math.sin(math.radians(a0 + (a1 - a0) * i / n)), z) for i in range(n + 1)])


def irons_back(k):
    """高炉・熱風炉・鋳床の -x と -y、煙道、巻き上げ機の小屋、奥の辺の置き物"""
    import iron_mine as B
    for i, (x, y) in enumerate(BF):
        for h, r in ((11.35, 4.65), (15.6, 4.02), (19.8, 3.4)):
            arc_rail(k, x, y, Z0 + h, r + 1.48, 163, 287)
        q, z = 4.1, Z0 + 24.3
        O.rail(k, [(x - q, y + q, z), (x - q, y + 1.7, z)], gap=2.0)
        O.rail(k, [(x - q, y - 1.7, z), (x - q, y - q, z), (x + q, y - q, z)], gap=2.0)
        O.rail(k, [(x - 4.0, y + 1.25, Z0 + 33.5), (x - 4.0, y - 1.25, Z0 + 33.5), (x + 4.0, y - 1.25, Z0 + 33.5)], gap=2.6)
        O.ladder(k, x, y, 262, 4.75, Z0 + 1.4, Z0 + 11.2)
        for a, h, r in ((205, 11.0, 6.35), (250, 15.3, 5.7), (285, 11.0, 6.35), (215, 19.5, 5.05)):
            O.lamp(k, x + r * math.cos(math.radians(a)), y + r * math.sin(math.radians(a)), Z0 + h, 0.10)
        # 熱風炉: 足場の手すり・はしご・焚き口と弁・煙道へ下りる管
        xs = [x + 12.4 + 6.1 * j for j in range(3)]
        for j, sx in enumerate(xs):
            arc_rail(k, sx, 11.6, Z0 + 19.4 - 1.2 + 0.03 * (j % 2), 2.6 + 1.03, 153, 297)
            O.ladder(k, sx, 11.6, 238, 2.6, Z0 + 0.6, Z0 + 19.0)
            k.box("frame", sx - 0.9, sx + 0.9, 7.9, 9.2, Z0 + 0.6, Z0 + 2.9)
            k.cap(sx - 0.9, sx + 0.9, 7.9, 9.0, Z0 + 2.9)
            k.wall("dark", "-y", 7.9, sx - 0.5, sx + 0.5, -0.05, 0.06, Z0 + 1.0, Z0 + 2.2)
            k.tube("gas", ((sx + 1.5, 9.8, Z0 + 4.6), (sx + 1.5, 6.9, Z0 + 4.6), (sx + 1.5, 6.9, Z0 + 1.2)), 0.5, 12, bend=0.8)
            k.rod("valve", sx + 1.5, 6.9, Z0 + 2.5, Z0 + 3.0, 0.72, n=14)
        # 煙突へ行く煉瓦の煙道
        cx, cy = ((49.8, 8.6), (102.4, 10.4))[i]
        a, b = xs[0] - 1.6, cx + 0.8
        k.box("brick", a, b, 6.1, 7.7, Z0, Z0 + 1.3)
        k.box("concrete", a - 0.12, b + 0.12, 5.98, 7.82, Z0 + 1.3, Z0 + 1.52)
        k.cap(a, b, 6.0, 7.8, Z0 + 1.52)
        if cy > 9:
            k.box("brick", cx - 0.8, cx + 0.8, 7.7, cy - 1.2, Z0, Z0 + 1.3)
            k.box("concrete", cx - 0.92, cx + 0.92, 7.82, cy - 1.3, Z0 + 1.3, Z0 + 1.52)
        cast_back(k, B, x, y)
    # 巻き上げ機の小屋（橋の足元の横）
    for x0, y0 in ((6.2, 7.6), (57.6, 7.6)):
        x1, y1 = x0 + 6.0, y0 + 5.2
        T.flat_block(k, x0, x1, y0, y1, Z0, Z0 + 4.4, "brick")
        T.windows(k, "-y", y0, x0 + 2.6, x1 - 0.3, 2, Z0 + 1.5, 1.2, 1.7, lit=(0,), nx=2, frame="sash_w", sheet=False)
        B.back_door(k, "-y", y0, x0 + 1.5, 1.4, 2.3)
        T.windows(k, "-x", x0, y0 + 0.4, y1 - 0.4, 2, Z0 + 1.5, 1.3, 1.7, lit=(1,), nx=2, frame="sash_w", sheet=False)
        k.bar("wire", (x0 + 1.0, y1, Z0 + 3.0), (x0 - 0.6, y1 + 5.4, Z0 + 1.6), 0.14)
    # 奥の辺の置き物: 銑鉄の山・管の束・耐火れんがの山・ドラム缶
    for j in range(3):
        T.plates(k, 66.4 + 5.0 * j, 70.6 + 5.0 * j, 3.0, 5.8, (6, 4, 5)[j], mt="slab", seed=11 + j)
    T.bundle(k, "tubes", 14.6, 25.4, 3.2, Z0 + 0.1, 0.36, 4, "x")
    for j, h in enumerate((1.5, 1.5, 1.0)):
        a = 29.6 + 2.6 * j
        k.box("tie", a, a + 2.1, 2.3, 4.3, Z0, Z0 + 0.2)
        k.box("stackbrick", a + 0.05, a + 2.05, 2.35, 4.25, Z0 + 0.2, Z0 + 0.2 + h)
        k.cap(a + 0.05, a + 2.05, 2.35, 4.25, Z0 + 0.2 + h)
    B.drums(k, ((54.0, 4.2), (55.0, 4.0), (54.4, 3.1), (55.5, 3.2)))
    B.drums(k, ((90.6, 3.8), (91.6, 3.6), (92.5, 4.0)))
    # ポンプの小屋
    T.windows(k, "-y", 35.6, 97.4, 100.8, 2, Z0 + 1.1, 1.2, 1.5, lit=(0,), nx=2, frame="sash_w", sheet=False)
    B.back_door(k, "-y", 35.6, 96.3, 1.4, 2.2)
    T.windows(k, "-x", 95.0, 36.4, 39.2, 1, Z0 + 1.1, 1.5, 1.5, nx=2, frame="sash_w", sheet=False)


def cast_back(k, B, x, y):
    """鋳床の建屋の -x（表の +x と同じ窓）と、奥の妻"""
    x0, x1, y0, y1, zf, ze = x - 6.8, x + 6.8, y + 6.4, 40.1, Z0 + 5.0, Z0 + 11.0
    q = B.back_sheet(k, "-x", x0, y0, y1, zf, ze)
    for i in range(3):
        a = y0 + (y1 - y0) * (i + 0.5) / 3
        if i == 1:
            F.plank_door(k, "-x", x0, a, Z0 + 0.05, 2.2, 3.0)
        else:
            F.window(k, "-x", x0, a, Z0 + 1.3, 1.9, 2.0, 2, 2, frame="sash", sill=None)
        F.window(k, "-x", q, a, zf + 1.6, 2.3, 2.2, 3, 2, frame="sash", sill=None)
        T.light_window(k, "-x", q, a, zf + 1.6, 2.3, 2.2, 2, "warm_bright", nx=3)
    k.box("clad_g", x0 + 0.3, x1 - 0.3, y0, y0 + 0.3, zf, ze)
    q = B.back_sheet(k, "-y", y0, x0, x1, zf, ze)
    T.windows(k, "-y", q, x0 + 0.5, x1 - 0.5, 4, zf + 2.0, 2.0, 2.2, lit=(0, 3), sheet=False)
    B.louver(k, "-y", y0, x, ze + 0.2, 2.2, 1.0)
    xm, n = x, 3
    for i in range(n):                                       # 越屋根の裏のガラス
        p0, p1 = y0 + 1.5 + (y1 - y0 - 3.0) * i / n + 0.25, y0 + 1.5 + (y1 - y0 - 3.0) * (i + 1) / n - 0.25
        k.wall("glass_lo", "-x", xm - 1.5, p0, p1, 0, 0.03, ze + 2.25, ze + 3.65)


def blower_back(k):
    """送風機の建屋の -y と -x: 縦長の窓・戸・柱形、熱風炉へ行く冷風の管"""
    import iron_mine as B
    x0, x1, y0, y1 = 42.6, 57.6, 24.0, 37.6

    def tall(side, p, a, on):
        F.window(k, side, p, a, Z0 + 3.0, 1.9, 5.2, 2, 4, frame="sash_w", lintel="coping")
        if on:
            T.light_window(k, side, p, a, Z0 + 3.0, 1.9, 5.2, 4, "warm", frame="sash_w", nx=2)
    for i in range(4):
        if i != 2:
            tall("-y", y0, x0 + (x1 - x0) * (i + 0.5) / 4, i != 1)
    a = x0 + (x1 - x0) * 2.5 / 4
    F.shutter(k, "-y", y0, a, Z0 + 0.05, 2.6, 3.6)
    B.canopy(k, "-y", y0, a, 3.4, Z0 + 4.5)
    F.window(k, "-y", y0, a, Z0 + 6.0, 1.9, 2.2, 2, 2, frame="sash_w", lintel="coping")
    for i in range(3):
        tall("-x", x0, y0 + (y1 - y0) * (i + 0.5) / 3, i != 1)
    for c in (x0 + 0.2, (x0 + x1) / 2, x1 - 0.2):
        k.wall("brick_hi", "-y", y0, c - 0.35, c + 0.35, 0, 0.22, Z0 + 0.8, Z0 + 10.2)
    for c in (y0 + 0.2, y0 + (y1 - y0) / 3, y0 + (y1 - y0) * 2 / 3, y1 - 0.2):
        k.wall("brick_hi", "-x", x0, c - 0.3, c + 0.3, 0, 0.22, Z0 + 0.8, Z0 + 10.2)
    B.louver(k, "-x", x0, (y0 + y1) / 2, Z0 + 10.5, 1.8, 1.1)
    k.tube("stove", ((46.35, y0 + 0.3, Z0 + 3.6), (46.35, 12.4, Z0 + 3.6)), 0.55, 14)
    for y in (21.6, 17.6):
        k.box("frame", 46.0, 46.7, y - 0.2, y + 0.2, Z0, Z0 + 3.1)
        k.lathe("shell_dk", (46.35, y, Z0 + 3.6), ((0.55, -0.14), (0.66, -0.12), (0.66, 0.12), (0.55, 0.14)), axis="y", n=18)


def shop_back(k):
    """平炉の建屋の長い -x と、-y の妻、煙道の張り出しの奥の端"""
    import iron_mine as B
    x0, x1, y0, y1, h, rise = 3.4, 20.6, 50.0, 98.6, 17.0, 3.4
    zr, w = Z0 + h + rise, (y1 - y0) / 8
    q = B.back_sheet(k, "-x", x0, y0, y1, Z0 + 2.4, Z0 + h, ribs=6.1)
    T.windows(k, "-x", q, y0 + 0.6, y1 - 0.6, 8, Z0 + 11.6, 3.6, 3.0, lit=(0, 2, 3, 5, 6), nx=4, sheet=False)
    T.windows(k, "-x", q, y0 + 0.6, y1 - 0.6, 8, Z0 + 5.6, 3.6, 2.8, lit=(1, 4, 7), skip=(3, 6), nx=4, sheet=False)
    B.back_monitor(k, "y", y0 + 3, y1 - 3, (x0 + x1) / 2, 2.8, zr - rise / 8.6 * 2.8 + 0.45, zr + 2.6 - 0.35, (1, 3, 4, 8, 9, 11))
    # 太いガスの管（2 段の窓の間。両端は壁の中へ入る）
    zp = Z0 + 9.7
    k.tube("gas", ((x0 + 0.1, y0 + 1.0, zp), (x0 - 0.95, y0 + 1.0, zp), (x0 - 0.95, y1 - 2.6, zp), (x0 + 0.1, y1 - 2.6, zp)), 0.55, 14, bend=0.7)
    for i in range(8):
        y = y0 + w * (i + 0.06) + 0.6
        k.bar("truss", (x0, y, zp - 0.75), (x0 - 1.6, y, zp - 0.7), 0.26)
        k.bar("truss", (x0, y, zp - 2.0), (x0 - 1.5, y, zp - 0.8), 0.2)
        k.lathe("shell_dk", (x0 - 0.95, y + 1.4, zp), ((0.55, -0.13), (0.66, -0.11), (0.66, 0.11), (0.55, 0.13)), axis="y", n=18)
    # 低い張り出し 2 つ（変電と修理）、荷の戸、はしご、置き物
    for a, b, on in ((y0 + 2 * w + 0.4, y0 + 4 * w - 0.6, (0, 2)), (y0 + 7 * w + 0.4, y1 - 0.6, (0,))):
        f = B.lean_to(k, "-x", x0, a, b, 2.4, 3.1, 4.8)
        n = 3 if b - a > 8 else 1
        T.windows(k, "-x", f, a + (2.2 if n == 3 else 2.4), b - 0.3, n, Z0 + 1.1, 1.8, 1.5, lit=on, nx=2, frame="sash_w", sheet=False)
        F.plank_door(k, "-x", f, a + 1.2, Z0 + 0.05, 1.4, 2.2)
        T.windows(k, "-y", a, x0 - 1.9, x0 - 0.5, 1, Z0 + 1.2, 1.1, 1.4, nx=2, frame="sash_w", sheet=False)
    for i in (1, 5):
        a = y0 + w * (i + 0.5)
        F.shutter(k, "-x", q, a, Z0 + 0.05, 3.8, 4.0)
        B.canopy(k, "-x", q, a, 4.8, Z0 + 4.75, 1.6)
    B.wall_ladder(k, "-x", q, y0 + w * 6 + 1.1, Z0 + 0.4, Z0 + h - 0.6)
    T.plates(k, 0.7, 2.7, y0 + w * 6 + 2.0, y0 + w * 6 + 5.4, 5, mt="slab", seed=21)
    B.drums(k, ((2.4, y0 + w * 4 + 1.0), (2.3, y0 + w * 4 + 2.1), (1.4, y0 + w * 4 + 1.5)))
    # -y の妻: 照り返しの見える口、上の窓、脇の戸
    q, xm = B.back_sheet(k, "-y", y0, x0, x1, Z0 + 2.4, Z0 + h), (x0 + x1) / 2
    k.wall("ember", "-y", y0, xm - 3.9, xm + 3.9, -0.02, 0.20, Z0 + 0.05, Z0 + 7.6)
    k.wall("truss", "-y", y0, xm - 4.4, xm + 4.4, 0, 0.5, Z0 + 7.6, Z0 + 8.2)
    for a in (xm - 4.2, xm, xm + 4.2):
        k.wall("truss", "-y", y0, a - 0.24, a + 0.24, 0, 0.42, Z0, Z0 + 7.6)
    k.wall("molten", "-y", y0, xm + 0.9, xm + 3.4, 0.18, 0.30, Z0 + 0.4, Z0 + 1.4)          # 奥の炉の口の光
    for a in (xm - 4.4, xm + 4.4):
        O.lamp(k, a, y0 - 0.45, Z0 + 8.8, 0.12)
    T.windows(k, "-y", q, x0 + 0.8, x1 - 0.8, 4, Z0 + 12.0, 2.4, 2.8, lit=(1, 2), sheet=False)
    B.louver(k, "-y", y0, xm, Z0 + h + 0.4, 2.6, 1.4)
    B.back_door(k, "-y", q, x1 - 2.2, 1.6, 2.5)
    T.windows(k, "-y", q, x0 + 0.8, x0 + 3.6, 1, Z0 + 4.2, 1.8, 2.2, lit=(0,), nx=2, sheet=False)
    # 張り出しの奥の端: 屋根の下の三角と窓・戸
    ya = y0 + 2.6
    k.convex("brick", [(x, y, z) for y in (ya + 0.02, ya + 0.3) for x, z in ((x1, Z0 + 5.7), (26.8, Z0 + 5.7), (x1, Z0 + 8.2))], [(0, 1, 2), (3, 4, 5), (0, 1, 4, 3), (1, 2, 5, 4), (2, 0, 3, 5)])
    T.windows(k, "-y", ya, 23.9, 26.5, 1, Z0 + 1.6, 1.8, 2.2, lit=(0,), sheet=False)
    B.back_door(k, "-y", ya, 22.3, 1.5, 2.4)


def mill_back(k):
    """圧延の建屋の長い -y（原料の置き場の側）と、道に向いた -x の妻"""
    import iron_mine as B
    x0, x1, y0, y1, h, rise = 39.4, 86.2, 82.6, 98.8, 9.6, 3.0
    zr, w = Z0 + h + rise, (x1 - x0) / 9
    q = B.back_sheet(k, "-y", y0, x0, x1, Z0 + 1.8, Z0 + h, ribs=5.2)
    T.windows(k, "-y", q, x0 + 0.4, x1 - 0.4, 9, Z0 + 5.2, 3.3, 2.8, lit=(0, 2, 3, 5, 8), skip=(6, 7), nx=4, sheet=False)
    B.back_monitor(k, "x", x0 + 4, x1 - 4, (y0 + y1) / 2, 2.5, zr - rise / 8.1 * 2.5 + 0.45, zr + 2.0 - 0.35, (0, 2, 4, 5, 8, 10))
    for i in (1, 4):
        a = x0 + w * (i + 0.5)
        F.shutter(k, "-y", q, a, Z0 + 0.05, 3.4, 3.7)
        B.canopy(k, "-y", q, a, 4.4, Z0 + 4.4)
    a, b = x0 + 6 * w + 0.5, x0 + 8 * w - 0.5                  # 加熱炉の張り出しと、屋根へ上がる排気の管
    f = B.lean_to(k, "-y", y0, a, b, 2.3, 3.9, 5.6, "brick", "roof_s")
    T.windows(k, "-y", f, a + 2.6, b - 0.3, 2, Z0 + 1.4, 1.9, 1.7, lit=(0, 1), nx=2, frame="sash_w", sheet=False)
    F.plank_door(k, "-y", f, a + 1.5, Z0 + 0.05, 1.5, 2.3)
    for u in (0.32, 0.68):
        c = a + (b - a) * u
        k.tube("gas", ((c, y0 - 0.7, Z0 + 4.4), (c, y0 - 0.7, Z0 + h + 1.6)), 0.42, 12)
        k.lathe("trim", (c, y0 - 0.7, 0), ((0.66, Z0 + h + 1.6), (0.66, Z0 + h + 1.75), (0.0, Z0 + h + 2.1)), n=14)
        k.disc(c, y0 - 0.7, Z0 + h + 1.8, 0.6)
    B.drums(k, ((x0 + w * 2.6, 81.4), (x0 + w * 2.6 + 1.1, 81.5), (x0 + w * 2.6 + 0.5, 80.6)))
    q = B.back_sheet(k, "-x", x0, y0, y1, Z0 + 1.8, Z0 + h)
    ym = (y0 + y1) / 2
    F.shutter(k, "-x", q, ym, Z0 + 0.05, 4.2, 4.4)
    B.canopy(k, "-x", q, ym, 5.2, Z0 + 5.15, 1.5)
    for c, on in ((y0 + 3.0, (0,)), (y1 - 3.0, ())):
        T.windows(k, "-x", q, c - 1.6, c + 1.6, 1, Z0 + 4.4, 2.6, 3.0, lit=on, nx=3, sheet=False)
    B.louver(k, "-x", x0, ym, Z0 + h + 0.2, 2.4, 1.3)
