"""製鉄所の案 B（4x4 タイル。#1171）の Blender モデル。MIT License。

20 世紀の後半の姿: 左の辺に高炉 2 基（高さ 44m）と白い熱風炉・斜めに上る長い覆いのコンベヤー、右の奥に転炉の塔（高さ 38m）と赤白の煙突、
右の手前に青い屋根の圧延の建屋、真ん中にコークス炉・鉱石と石炭の山、手前にコイルの積み場。256 のセルに収まらないので、512 のセルで描く案。
並びは案 A の左右を裏返した形（parts_steel.Kit.swap）。下の座標は裏返す前の物で、x と y を入れ替えて置く。
変種は summer・winter。描くのは render_ideas.py。
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import parts_steel as T  # noqa: E402
from parts_steel import F, O, Z0, site  # noqa: E402

CELL = 1024
ORIGIN_Y = 704
S = 105.6
TALL = 512                       # タイルのセルの px（256 に収まらない）
VARIANTS = ("summer", "winter")
TILES = (S / 2, S / 2, 4, 4)
BF = ((20.4, 21.4), (72.8, 21.4))
K = 1.23                         # 高炉の大きさの倍率
STACKS = ((7.4, 60.4, 47.0), (20.6, 60.4, 47.0))      # 転炉の煙突


def build(variant):
    P = site("steel_mill_b", S / 2, S / 2)
    m = T.steel_mats(P)
    m["yard"] = F.ground("sn_yard", (0.300, 0.292, 0.272), P, panel=(8.8, 8.8), var=0.03, joint=0.90, dirt=(0.165, 0.115, 0.090), noise_=(1.6, 0.08), big=0.08, blobs=[
        (28, 20, 16, 26, 0.45), (28, 72, 16, 26, 0.45), (70, 58, 13, 24, 0.75)])
    m["road"] = F.ground("sn_road", (0.120, 0.120, 0.122), P, dirt=(0.175, 0.160, 0.145), noise_=(2.6, 0.09), big=0.07)
    for key, new in (("shell", "shell_b"), ("shell_hi", "shell_bh")):          # 高炉の胴: 赤茶でなく、くすんだ青灰
        c = {"shell_b": (0.150, 0.185, 0.205), "shell_bh": (0.235, 0.275, 0.295)}[new]
        m[key] = T.bmat("sn_" + new, c, P, rough=0.6, spec=0.3, noise=(0.9, 0.08), noise2=(0.4, 0.08, 0.35, 0.65), streak=(1.1, 0.30, True))
    m["truss"] = T.bmat("sn_truss", (0.245, 0.265, 0.270), P, rough=0.6, spec=0.3, noise=(1.5, 0.06))
    m["stove"] = T.bmat("sn_stove", (0.560, 0.565, 0.545), P, rough=0.5, spec=0.35, noise=(0.9, 0.04), streak=(1.0, 0.18, True), grime=(0.2, 0.2, 3.0))
    m["stove_dome"] = T.bmat("sn_stoved", (0.600, 0.605, 0.585), P, rough=0.5, spec=0.35, noise=(0.9, 0.04))
    m["band"] = T.bmat("sn_band", (0.085, 0.200, 0.330), P, rough=0.55, spec=0.3, noise=(0.8, 0.05), streak=(1.0, 0.12, True))
    if variant == "winter":
        T.winter(P, m, ("yard",))
    T.Kit.swap = True
    try:
        k = T.Kit(P, m, "sn")
        grounds(k)
        irons(k, P, m)
        converter(k, P, m)
        mill(k, P, m)
        stock(k, P, m)
        products(k, P, m)
        k.flush()
    finally:
        T.Kit.swap = False
    return P


def grounds(k):
    k.box("yard", 0, S, 0, S, 0, Z0)
    k.box("road", 0.02, S - 0.02, 100.6, 105.2, 0.1, Z0 + 0.02)
    k.box("road", 33.0, 37.0, 50.0, 100.62, 0.1, Z0 + 0.024)
    for i in range(16):
        x = 2.4 + 6.6 * i
        k.box("line", x, x + 2.6, 102.8, 103.05, Z0 + 0.02, Z0 + 0.035)
    T.track(k, "x", 0.02, S - 0.02, 47.6)
    T.track(k, "x", 38.0, S - 0.02, 51.8)


def irons(k, P, m):
    for i, (x, y) in enumerate(BF):
        top = T.dust_catcher(k, x + 14.2, y + 5.4, 3.3, 17.0)
        T.furnace(k, x, y, K, down=(x + 14.2, y + 5.4, top))
        T.cast_house(k, x - 8.2, x + 8.2, y + 7.8, 44.2, fl=5.4, h=13.0, rise=2.4, spout=3.4, wall="clad_w", roof="roof_b")
        T.stoves(k, [x + 14.8 + 7.0 * j for j in range(3)], 11.4, 3.0, 25.5, main=(x + 6.9, y - 0.8, Z0 + 10.0))
        # 装入のコンベヤー: 手前の原料の家から、高炉の頂へ斜めに上る
        sx = x + 25.6
        T.gallery(k, (sx, 62.6, Z0 + 3.4), (x + 3.2, y + 2.4, Z0 + 36.6), w=2.9, h=2.7, legs=(0.30, 0.56), wall="clad_w", roof="roof_b")
        T.torpedo(k, "x", x, 47.6)
        T.hall(k, "x", sx - 4.6, sx + 4.6, 60.0, 67.4, 7.2, 1.6, "clad_w", "roof_b", ribs=None)
        T.windows(k, "+y", 67.4, sx - 4.2, sx + 4.2, 2, Z0 + 3.6, 2.4, 1.8, lit=(i,), nx=3)
    T.torpedo(k, "x", BF[0][0] + 14.8, 47.6)
    T.shunter(k, "x", BF[0][0] + 24.6, 47.6, -1, "crane")
    O.stack(k, 56.4, 9.6, Z0, 46.0, 1.7, 1.25, bands=6, zband=0.62)
    O.beacon(k, 57.4, 10.6, 45.6, 0.17)
    T.trestle_pipe(k, ((34.6, 30.6, Z0 + 9.0), (34.6, 43.4, Z0 + 9.0), (51.2, 43.4, Z0 + 9.0), (51.2, 37.2, Z0 + 9.0)), 0.95, gap=12.0)
    # 動力の建屋
    T.flat_block(k, 45.0, 57.6, 25.0, 37.0, Z0, Z0 + 11.0, "clad_w")
    k.box("band", 44.95, 57.65, 24.95, 37.05, Z0 + 8.0, Z0 + 9.4)
    T.windows(k, "+y", 37.0, 45.6, 57.0, 3, Z0 + 2.6, 2.6, 3.0, lit=(0, 2), nx=3, sheet=False)
    T.windows(k, "+x", 57.6, 25.6, 36.4, 3, Z0 + 3.2, 2.4, 3.0, lit=(1,), nx=3, sheet=False)
    for x, y in ((48.0, 28.6), (53.4, 30.6)):
        k.box("clad", x - 1.3, x + 1.3, y - 1.3, y + 1.3, Z0 + 10.7, Z0 + 12.6)
        k.lathe("dark", (x, y, Z0 + 12.61), ((0.95, 0.0), (0.0, 0.002)), n=20)
        k.cap(x - 1.3, x + 1.3, y - 1.3, y + 1.3, Z0 + 12.6, 0.12)


def tall_block(k, P, m, x0, x1, y0, y1, h, wall="clad_w", band=None):
    """平らな屋根の高い箱。縦の波板と、色の帯・柱形"""
    T.flat_block(k, x0, x1, y0, y1, Z0, Z0 + h, wall, "roof_s", "trim")
    T.wall_sheet("tbS", P, "+y", y1, x0, x1, Z0 + 1.2, Z0 + h - 0.4, 0.012, 0.95, 0.07, m[wall])
    T.wall_sheet("tbE", P, "+x", x1, y0, y1, Z0 + 1.2, Z0 + h - 0.4, 0.012, 0.95, 0.07, m[wall])
    k.box("concrete", x0 - 0.12, x1 + 0.12, y0 - 0.12, y1 + 0.12, Z0, Z0 + 1.4)
    for z0, z1 in band or ():
        k.box("band", x0 - 0.13, x1 + 0.13, y0 - 0.13, y1 + 0.13, Z0 + z0, Z0 + z1)


def converter(k, P, m):
    """転炉の工場: 高い塔（炉と集じん）・中くらいの装入の棟・低い連続鋳造の棟を、段にして並べる"""
    tall_block(k, P, m, 2.4, 26.0, 57.6, 73.4, 37.6, "clad_w", ((31.0, 33.6), (1.4, 5.0)))
    T.windows(k, "+x", 26.0, 58.4, 72.6, 3, Z0 + 23.0, 3.2, 3.0, lit=(0, 2), nx=4)
    T.windows(k, "+x", 26.0, 58.4, 72.6, 3, Z0 + 15.0, 3.2, 3.0, lit=(1,), nx=4)
    T.windows(k, "+y", 73.4, 3.0, 25.4, 5, Z0 + 26.6, 3.0, 2.6, lit=(1, 2, 4), nx=4)
    k.wall("ember", "+x", 26.0, 61.6, 69.4, 0.02, 0.17, Z0 + 0.2, Z0 + 9.0)               # 炉の前の大きな口
    k.wall("truss", "+x", 26.0, 61.1, 69.9, 0, 0.5, Z0 + 9.0, Z0 + 9.7)
    for a in (61.3, 69.7):
        k.wall("truss", "+x", 26.0, a - 0.25, a + 0.25, 0, 0.5, Z0, Z0 + 9.0)
    k.wall("ladle", "+x", 26.0, 63.6, 67.4, 0.15, 0.32, Z0 + 2.0, Z0 + 6.6)
    k.wall("molten", "+x", 26.0, 63.9, 67.1, 0.15, 0.36, Z0 + 6.3, Z0 + 7.1)
    O.lamp(k, 26.7, 65.5, Z0 + 10.3, 0.12)
    for x, y, z in STACKS:
        O.stack(k, x, y, Z0 + 37.0, z + 1.0, 1.25, 1.05, bands=4, zband=0.8)
        O.beacon(k, x + 0.8, y + 0.8, z + 0.5, 0.17)
    k.box("clad", 11.0, 17.2, 62.6, 70.2, Z0 + 37.3, Z0 + 40.6)                          # 屋上の集じんの機械
    k.box("trim", 10.8, 17.4, 62.4, 70.4, Z0 + 40.6, Z0 + 40.9)
    k.cap(10.8, 17.4, 62.4, 70.4, Z0 + 40.9, 0.14)
    k.tube("gas", ((17.0, 66.4, Z0 + 39.0), (23.0, 66.4, Z0 + 39.0), (23.0, 66.4, Z0 + 37.0)), 1.0, 16)
    T.hall(k, "y", 73.4, 99.0, 2.4, 26.0, 17.0, 3.4, "clad_w", "roof_b", monitor=(76.0, 96.0, 3.2, 2.4), ribs=5.6)
    k.box("band", 25.9, 26.13, 73.5, 99.0, Z0 + 13.4, Z0 + 15.2)
    k.box("band", 2.4, 26.13, 98.9, 99.13, Z0 + 13.4, Z0 + 15.2)
    T.windows(k, "+x", 26.0, 74.2, 98.4, 5, Z0 + 8.0, 3.4, 3.0, lit=(0, 1, 3), nx=4)
    T.windows(k, "+y", 99.0, 3.2, 25.2, 5, Z0 + 8.0, 3.0, 3.0, lit=(0, 2, 3), nx=4)
    T.monitor_lights(k, "y", 76.0, 96.0, 14.2, 3.2, Z0 + 20.4 - 3.4 / 11.8 * 3.2 + 0.45, Z0 + 20.4 + 2.4 - 0.35, (0, 2, 3, 5), "warm")
    k.wall("dark", "+y", 99.0, 10.5, 17.9, 0, 0.18, Z0 + 0.1, Z0 + 5.6)
    k.wall("ember", "+y", 99.0, 10.9, 17.5, 0.1, 0.2, Z0 + 0.2, Z0 + 5.0)
    k.wall("molten", "+y", 99.0, 11.9, 16.5, 0.1, 0.24, Z0 + 1.0, Z0 + 1.6)               # 出てくる鋼片
    k.wall("trim", "+y", 99.0, 10.1, 18.3, 0, 0.5, Z0 + 5.6, Z0 + 6.1)
    O.lamp(k, 14.2, 99.6, Z0 + 6.7, 0.12)


def mill(k, P, m):
    """圧延の長い建屋: 青い屋根に越屋根、白い壁に青い帯"""
    x0, x1, y0, y1, h, rise = 39.0, 86.0, 81.6, 99.0, 12.0, 2.8
    T.hall(k, "x", x0, x1, y0, y1, h, rise, "clad_w", "roof_b", monitor=(x0 + 4, x1 - 4, 2.7, 1.8), ribs=5.9)
    k.box("band", x0, x1 + 0.13, y1 - 0.1, y1 + 0.13, Z0 + 9.0, Z0 + 10.6)
    k.box("band", x1 - 0.1, x1 + 0.13, y0, y1, Z0 + 9.0, Z0 + 10.6)
    T.monitor_lights(k, "x", x0 + 4, x1 - 4, (y0 + y1) / 2, 2.7, Z0 + h + rise - rise / 8.7 * 2.7 + 0.45, Z0 + h + rise + 1.8 - 0.35, (0, 1, 3, 4, 6, 8, 9), "warm")
    T.windows(k, "+y", y1, x0 + 0.4, x1 - 0.4, 8, Z0 + 4.2, 3.8, 2.8, lit=(0, 1, 2, 4, 5, 7), nx=4)
    k.wall("dark", "+x", x1, 84.6, 92.0, 0, 0.16, Z0 + 0.1, Z0 + 6.4)
    k.wall("ember", "+x", x1, 85.0, 91.6, 0.1, 0.18, Z0 + 0.2, Z0 + 5.8)
    k.wall("molten", "+x", x1, 86.0, 90.6, 0.1, 0.22, Z0 + 1.0, Z0 + 1.6)
    k.wall("trim", "+x", x1, 84.1, 92.5, 0, 0.5, Z0 + 6.4, Z0 + 6.9)
    O.lamp(k, x1 + 0.6, 88.3, Z0 + 7.5, 0.12)
    for i in range(6):
        a = x0 + 6 + 7.0 * i
        k.rod("clad", a, y0 + 4.0, Z0 + h + 0.8, Z0 + h + 3.4, 0.7, n=16)
        k.lathe("trim", (a, y0 + 4.0, Z0 + h + 3.4), ((1.0, 0.0), (1.0, 0.22), (0.0, 0.5)), n=16)


def stock(k, P, m):
    """コークス炉の列、鉱石と石炭の細長い山、鉱石の貨車"""
    T.coke_battery(k, 58.4, 84.6, 56.0, 60.8, 7.0, hot=(3,))
    T.pile(P, k, "ore", 97.2, 26.6, 7.0, 7.6, 6.4, 41)
    T.pile(P, k, "coal", 96.8, 40.0, 5.6, 5.0, 4.6, 43, ("coal_hi", "coal_lump"), ridge=2.6)
    from iron_mine import ore_car
    for i in range(3):
        ore_car(k, 62.0 + 11.0 * i, 51.8, True)


def products(k, P, m):
    """鋼材の積み場: 並べたコイルと厚板、門形のクレーン 2 台"""
    k.box("concrete", 87.6, S - 1.0, 69.6, 99.4, 0.1, Z0 + 0.05)
    T.coil_rows(k, 89.8, 72.0, 6, 3, 1.05, 1.8, "y")
    T.coil_rows(k, 89.8, 90.6, 6, 4, 1.05, 1.8, "y")
    T.beams(k, 88.8, 80.8, 12.6, "x", 7, 3, 0.6, 0.55, 0.12, seed=3)
    T.bridge_crane(k, "y", 77.4, 87.4, 103.8, 9.6, trolley=0.36, leg=4.4, load=lambda x, y, z: T.coil(k, x, y, 1.0, 1.7, "y", z - 2.0))
    x, y = T.swapped(76.0, 101.8)
    T.Kit.swap = False
    T.lorry_flat(k, P, m, x, y, (0, 1), "lorry", "coil")
    x, y = 104.0, 46.0
    T.lorry_flat(k, P, m, x, y, (0, -1), "lorry2", "beam")
    for i, (x, y, h, r) in enumerate(((3.0, 4.0, 6.0, 1.8), (2.8, 104.0 - 1.6, 5.2, 1.6), (49.6, 2.6, 5.4, 1.6))):
        F.tree(k, P, m, x, y, h, r, 40 + i)
    for i, (x, y, rx, ry) in enumerate(((3.4, 3.6, 3.4, 4.0), (2.6, 102.4, 2.6, 2.6), (50, 2.2, 3.4, 2.0))):
        O.patch(k, "grass", x, y, rx, ry, i + 3, z=0.030 + 0.003 * i, S=S)
    T.Kit.swap = True
