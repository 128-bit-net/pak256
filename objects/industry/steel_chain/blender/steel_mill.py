"""製鉄所の案 A（4x4 タイル。#1185）の Blender モデル。MIT License。

20 世紀の前半の姿: 奥の辺に高炉 2 基（頂の弁まで 36m）と熱風炉 3 本ずつ・鋳床の建屋、左の辺に平炉の建屋と 5 本の煙突、
手前の左に圧延の長い建屋、真ん中に鉱石・石炭・石灰石の山と門形のクレーン、右の手前に鋼材の積み場。256 のセルに収まる高さで作る。
溶けた鉄（molten）: 鋳床の樋と口・鍋の車・鋼塊の台車。まわりの照り返し（ember）: 鋳床の中と平炉の建屋の口。
変種は summer・winter。描くのは render_steel_mill.py。座標は敷地の北の角が原点（x = 画面の右下、y = 画面の左下、z = 上。m）。
"""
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
