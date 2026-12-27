"""鉄鉱山の案 A（3x3 タイル。#1185）の Blender モデル。MIT License。

掘り下げた露天掘り: 4 段の段と、らせんに下りる道、底の動力ショベルとダンプ。奥に砕く建屋と、貨車へ落とす積み込みの建屋、
右に赤茶の鉱石の山と張り出しのコンベヤー。立坑の櫓のある炭鉱とは、赤い大きな穴と、横に長いコンベヤーの輪郭で分ける。
地面より下（最大 10.8m）を描くので、場面の値 tile_ground_z を置く（タイル番号は地面で決める）。
変種は summer・winter。描くのは render_iron_mine.py。座標は敷地の北の角が原点（x = 画面の右下、y = 画面の左下、z = 上。m）。
"""
import math
import os
import sys

import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import parts_steel as T  # noqa: E402
from parts_steel import F, O, Z0, mix, nz, rad, site, smooth  # noqa: E402

from parts_industry import split_layout, turn_site, turned_variants  # noqa: E402

CELL = 768
ORIGIN_Y = 320
S = 79.2
VARIANTS = turned_variants(("summer", "winter"))   # 配置 1〜3 は末尾に _1〜_3
TILES = (S / 2, S / 2, 3, 3)
PIT = (25.0, 47.6, 21.0, 22.6)        # 穴の中心と半径
LANES = (("y", 51.8, 20.0, S + 2), ("x", 60.9, 50.0, S + 2), ("x", 20.0, 6.0, 56.0), ("y", 60.8, 33.0, 40.0))      # ダンプの通り道
BENCH, WIDE, STEPS = 2.7, 4.4, 4      # 段の高さ・奥行き・数
DEPTH = BENCH * STEPS
TH0, TH1 = -16.0, -236.0              # 下りる道の始めと終わりの向き（度。奥の壁を右から左へ）


def inner(x, y):
    """穴の縁から内への距離（外は負）と、中心からの向き（度。道の始めから減る向きに続く値）"""
    dx, dy = x - PIT[0], y - PIT[1]
    a = math.atan2(dy, dx)
    r = (abs(dx / PIT[2]) ** 2.6 + abs(dy / PIT[3]) ** 2.6) ** (1 / 2.6)
    wob = 0.055 * nz(math.cos(a) * 1.8, math.sin(a) * 1.8, 5.0) + 0.018 * nz(x * 0.35, y * 0.35)
    deg = math.degrees(a)
    return (1 - r * (1 + wob)) * 21.5, deg if deg <= 0 else deg - 360


def road(deg):
    """向き deg での道の (縁からの距離, 高さ, 進み 0〜1)"""
    u = max(0.0, min(1.0, (deg - TH0) / (TH1 - TH0)))
    return 1.4 + 15.6 * u, -DEPTH * u, u


def on_road(d, deg):
    if not TH1 - 6 < deg < TH0 + 3:
        return 0.0
    return smooth(2.5, 1.9, abs(d - road(deg)[0]))


def height(x, y):
    d, deg = inner(x, y)
    if d < -0.5:
        return 0.0
    h = -BENCH * sum(smooth(0.3 + WIDE * i, 1.35 + WIDE * i, d) for i in range(STEPS))
    k = on_road(d, deg)
    if k:
        h = h + (road(deg)[1] - h) * k
    return h + 0.16 * nz(x * 0.7, y * 0.7, 9.0) * smooth(0, 1, d)


def build(variant):
    variant, layout = split_layout(variant)
    P = site("iron_mine", S / 2, S / 2)
    m = T.steel_mats(P)
    snow = variant == "winter"
    m["yard"] = F.ground("im_yard", (0.300, 0.205, 0.135), P, dirt=(0.205, 0.090, 0.052), noise_=(2.2, 0.10), big=0.08, blobs=[
        (56, 34, 14, 12, 0.6), (66, 46, 17, 16, 0.85), (34, 14, 16, 12, 0.45), (66, 10, 18, 10, 0.5), (50, 24, 10, 10, 0.4), (62, 66, 12, 10, 0.25)])
    T.worn_soil(m["yard"], P, lines=LANES)
    m["road"] = F.ground("im_road", (0.345, 0.240, 0.160), P, dirt=(0.225, 0.120, 0.075), noise_=(2.6, 0.08), big=0.06, blobs=[(50, 50, 4, 32, 0.5)])
    T.worn_soil(m["road"], P, lines=LANES, amt=0.35)
    if snow:
        T.winter(P, m, ("yard",))
        T.trodden_snow(m, "yard", P, LANES, slush=(0.40, 0.33, 0.27))

    white = tuple(0.96 * T._lin(c) for c in T.SNOW_GROUND)      # まわりの敷地の雪（穴の縁の雪より少し暗い。四角い境を出さない）

    def color(x, y, h, s):
        d, deg = inner(x, y)
        k = on_road(d, deg)
        flat = mix((0.300, 0.165, 0.100), (0.225, 0.092, 0.052), 0.5 + 0.9 * nz(x * 0.16, y * 0.16, 2.0))
        flat = tuple(v * (1 + 0.30 * nz(x * 0.8, y * 0.8, 12.0) + 0.22 * nz(x * 2.1, y * 2.1, 14.0)) for v in flat)          # 砕いた石のむら
        flat = mix(flat, (0.150, 0.055, 0.034), 0.6 * smooth(-DEPTH + 1.2, -DEPTH, h))
        if snow:
            flat = mix(T.SNOW_COLOR, flat, 0.30 + 0.35 * smooth(0.1, 0.5, nz(x * 0.2, y * 0.2, 4.0)) if h < -DEPTH + 0.8 else 0.12 * smooth(0.0, 0.5, nz(x * 0.3, y * 0.3)))
        side = abs(abs(d - road(deg)[0]) - 0.95)                                    # 道の真ん中からの距離 → わだち 2 本
        flat = mix(flat, mix((0.355, 0.235, 0.155), (0.215, 0.120, 0.075), 0.75 * smooth(0.55, 0.2, side) * smooth(-0.5, 0.2, nz(x * 0.4, y * 0.4, 21.0))), 0.85 * k)
        flat = mix(white if snow else (0.300, 0.205, 0.135), flat, smooth(0.0, 5.0 if snow else 2.4, min(x - x0, x1 - x, y - y0, y1 - y)))     # 四角い継ぎ目を見せない
        wall = T.strata(x, y, h)
        return mix(flat, wall, smooth(0.30, 0.62, s))
    x0, x1, y0, y1 = 2.0, 48.4, 22.4, 72.4
    T.terrain(P, height, color, x0, x1, y0, y1, 0.27, "pit")
    k = T.Kit(P, m, "im")
    pit_machines(k, P, m, snow)
    k.flush()
    for b in ((0, S, 0, y0), (0, S, y1, S), (0, x0, y0, y1), (x1, S, y0, y1)):
        k.box("yard", *b, 0, Z0)
    k.box("road", 49.0, 54.6, 22.0, S - 0.02, 0.1, Z0 + 0.02)
    k.box("road", 48.38, 49.02, 37.6, 44.4, 0.1, Z0 + 0.018)
    k.box("road", 54.58, S - 0.02, 58.4, 63.4, 0.1, Z0 + 0.018)
    plant(k, P, m)
    stock(k, P, m)
    camp(k, P, m)
    k.flush()
    bpy.context.scene["tile_ground_z"] = Z0      # 穴は地面より下なので、タイル番号は地面で決める（common.render_tile_ids）
    turn_site(P, layout)
    return P


def pit_machines(k, P, m, snow):
    z = -DEPTH
    T.shovel(k, 21.0, 42.0, z, 150, 1.0)
    T.dumper(k, P, m, 28.6, 41.6, z, (0, 1))
    c = at_road(-104)
    T.dumper(k, P, m, c[0], c[1], c[2] + 0.1, (1, 0))
    c = at_road(-196)
    T.dumper(k, P, m, c[0], c[1], c[2] + 0.1, (0, 1), None)
    k.lathe("water", (27.5, 52.0, Z0 + z + 0.24), ((4.4, 0.0), (0.0, 0.01)), n=40)


def at_road(deg):
    """道の中心の (x, y, 高さ)"""
    d, h, _ = road(deg)
    lo, hi = 0.0, 24.0
    c, s = math.cos(rad(deg)), math.sin(rad(deg))
    for _ in range(40):
        r = (lo + hi) / 2
        if inner(PIT[0] + r * c, PIT[1] + r * s)[0] > d:
            lo = r
        else:
            hi = r
    return PIT[0] + lo * c, PIT[1] + lo * s, h


def plant(k, P, m):
    """砕く建屋（奥）と、右の荒砕きの建屋、貨車へ落とす積み込みの建屋。覆いの付いたコンベヤーでつなぐ"""
    # 荒砕き: ダンプが鉱石を落とす口
    k.box("concrete", 55.0, 66.4, 22.6, 33.4, Z0, Z0 + 1.0)
    T.hall(k, "x", 56.0, 65.6, 23.6, 32.6, 8.2, 2.0, "clad_g", "roof_r", ribs=3.2)
    k.wall("dark", "+y", 32.6, 58.0, 63.4, -0.05, 0.16, Z0 + 1.0, Z0 + 5.6)
    k.wall("crane", "+y", 32.6, 57.5, 63.9, 0.0, 0.34, Z0 + 5.6, Z0 + 6.1)
    k.wall("ore", "+y", 32.6, 58.4, 63.0, 0.0, 0.6, Z0 + 0.9, Z0 + 1.5)
    T.windows(k, "+x", 65.6, 24.2, 32.0, 2, Z0 + 4.2, 1.9, 1.7, lit=(1,))
    O.lamp(k, 60.7, 33.1, Z0 + 6.5, 0.11)
    T.dumper(k, P, m, 60.8, 37.4, 0, (0, 1))
    # 砕く建屋（いちばん高い）
    x0, x1, y0, y1 = 25.0, 40.0, 5.0, 17.0
    T.hall(k, "x", x0, x1, y0, y1, 13.4, 2.8, "clad_g", "roof_r", monitor=(x0 + 2.4, x1 - 2.4, 1.7, 1.5), ribs=3.6)
    T.windows(k, "+y", y1, x0 + 0.6, x1 - 0.6, 4, Z0 + 9.0, 2.2, 2.3, lit=(1, 2))
    T.windows(k, "+y", y1, x0 + 0.6, x1 - 0.6, 4, Z0 + 4.6, 2.2, 2.3, lit=(0, 2, 3), skip=(1,))
    T.windows(k, "+x", x1, y0 + 0.6, y1 - 4.4, 2, Z0 + 4.6, 2.0, 2.3, lit=(0,))
    F.shutter(k, "+y", y1 + 0.09, x0 + 5.5, Z0 + 0.05, 3.6, 3.8)
    O.lamp(k, x0 + 5.5, y1 + 0.5, Z0 + 4.8, 0.11)
    k.box("clad_g", 13.0, 25.05, 7.4, 15.4, Z0, Z0 + 7.4)            # 低い張り出し（選別）
    T.wall_sheet("lean", P, "+y", 15.4, 13.0, 25.0, Z0, Z0 + 7.4, 0.012, 0.95, 0.07, m["clad_g"])
    T.plate("lroof", "x", 12.4, 25.0, 16.0, Z0 + 7.3, 7.0, Z0 + 9.4, 0.0, 0.2, T.slope_mat(m, "roof_r", "x"), P)
    T.roof_sheet("lroofs", "x", 12.41, 24.99, 16.0, Z0 + 7.3, 7.0, Z0 + 9.4, 0.21, 0.95, 0.1, T.slope_mat(m, "roof_r", "x"), P)
    k.sheet("x", 12.4, 25.0, 16.0, Z0 + 7.3, 7.0, Z0 + 9.4, 0.3)
    T.windows(k, "+y", 15.4, 13.4, 24.6, 3, Z0 + 3.4, 2.0, 1.8, lit=(2,))
    # 荒砕き → 砕く建屋
    T.gallery(k, (57.4, 25.2, Z0 + 6.2), (39.4, 11.4, Z0 + 10.4), legs=(0.30, 0.66), roof="roof_r")
    # 積み込みの建屋（線路をまたぐ脚の上の箱）
    bx0, bx1, by0, by1, zf = 56.0, 75.0, 3.4, 13.6, 6.0
    for x in (bx0 + 0.6, (2 * bx0 + bx1) / 3, (bx0 + 2 * bx1) / 3, bx1 - 0.6):
        for y in (by0 + 0.5, by1 - 0.5):
            k.box("truss", x - 0.32, x + 0.32, y - 0.32, y + 0.32, Z0, Z0 + zf)
            k.box("concrete", x - 0.7, x + 0.7, y - 0.7, y + 0.7, Z0, Z0 + 0.6)
    for a, b in ((bx0 + 0.6, (2 * bx0 + bx1) / 3), ((bx0 + 2 * bx1) / 3, bx1 - 0.6)):
        k.bar("truss", (a, by1 - 0.5, Z0 + 0.7), (b, by1 - 0.5, Z0 + zf - 0.3), 0.26)
        k.bar("truss", (b, by1 - 0.5, Z0 + 0.7), (a, by1 - 0.5, Z0 + zf - 0.3), 0.26)
    k.box("truss", bx0 - 0.1, bx1 + 0.1, by0 - 0.1, by1 + 0.1, Z0 + zf - 0.5, Z0 + zf + 0.1)
    for i in range(3):                                               # 底のじょうご
        c = 60.4 + 5.2 * i
        k.frustum("shell_dk", (c - 0.7, c + 0.7, 7.9, 9.3), Z0 + zf - 1.9, (c - 2.0, c + 2.0, 6.0, 11.2), Z0 + zf - 0.4)
    hb = Z0 + zf
    k.box("clad_g", bx0, bx1, by0, by1, hb, hb + 7.2)
    T.wall_sheet("binS", P, "+y", by1, bx0, bx1, hb + 0.1, hb + 7.2, 0.012, 0.95, 0.07, m["clad_g"])
    T.wall_sheet("binE", P, "+x", bx1, by0, by1, hb + 0.1, hb + 7.2, 0.012, 0.95, 0.07, m["clad_g"])
    for x in (bx0, bx1 - 0.3):
        T.gable_wall(k, "clad_g", "x", x, 0.3, by0, by1, hb + 7.19, hb + 9.2)
    T.ridge_roof(k, "x", bx0, bx1, by0, by1, hb + 7.2, hb + 9.2, "roof_r")
    T.windows(k, "+y", by1, bx0 + 0.6, bx1 - 0.6, 5, hb + 3.6, 2.0, 1.9, lit=(0, 2, 3))
    T.windows(k, "+x", bx1, by0 + 0.6, by1 - 0.6, 2, hb + 3.6, 2.0, 1.9, lit=(1,))
    for x in (60.4, 70.8):
        O.lamp(k, x, by1 + 0.2, hb - 0.9, 0.11)
    T.gallery(k, (40.0, 8.4, Z0 + 11.0), (56.2, 8.4, Z0 + 11.0), legs=(0.52,), roof="roof_r")
    T.track(k, "x", 43.0, S - 0.02, 8.6)
    for i, c in enumerate((49.4, 60.5, 71.6)):
        ore_car(k, c, 8.6, i > 0)


def ore_car(k, c, y, full):
    """鉱石を受ける貨車（赤茶の箱。長さ 9.6m）"""
    k.box("wagon", c - 4.8, c + 4.8, y - 1.3, y + 1.3, Z0 + 0.95, Z0 + 1.3)
    k.frustum("rust", (c - 3.6, c + 3.6, y - 1.2, y + 1.2), Z0 + 1.3, (c - 4.5, c + 4.5, y - 1.5, y + 1.5), Z0 + 3.3)
    k.box("wire", c - 4.3, c + 4.3, y - 1.3, y + 1.3, Z0 + 3.28, Z0 + 3.32)
    for u in (-3.0, -1.0, 1.0, 3.0):
        k.bar("frame", (c + u * 0.95, y + 1.24, Z0 + 1.3), (c + u, y + 1.56, Z0 + 3.3), 0.2)
    if full:
        k.frustum("ore", (c - 4.2, c + 4.2, y - 1.25, y + 1.25), Z0 + 3.3, (c - 3.0, c + 3.0, y - 0.4, y + 0.4), Z0 + 4.1)
    for u in (-3.6, -2.2, 2.2, 3.6):
        T.rwheels(k, "x", c + u, y, 0.42)


def stock(k, P, m):
    """鉱石の山と、上から落とす張り出しのコンベヤー"""
    T.pile(P, k, "ore", 66.0, 46.8, 11.0, 10.4, 9.0, 11)
    T.boom(k, (64.0, 14.0, Z0 + 9.6), (66.0, 45.6, Z0 + 11.6), 1.7, None)
    for t in (0.42,):
        y = 14 + 31.6 * t
        x = 64 + 2 * t
        z = Z0 + 9.6 + 2.0 * t
        for o in (-1, 1):
            k.bar("truss", (x + o * 2.3, y - 1.4, Z0), (x + o * 0.9, y, z), 0.32)
            k.bar("truss", (x + o * 2.3, y + 1.4, Z0), (x + o * 0.9, y, z), 0.32)
        k.bar("truss", (x - 1.6, y, Z0 + 4.8), (x + 1.6, y, Z0 + 4.8), 0.24)
    k.box("crane", 64.9, 67.1, 44.6, 46.5, Z0 + 11.3, Z0 + 12.9)
    k.box("ore_dark", 65.6, 66.4, 45.0, 45.8, Z0 + 8.4, Z0 + 11.4)
    O.lamp(k, 66.0, 46.7, Z0 + 11.0, 0.12)
    T.shovel(k, 54.6 + 1.6, 53.6, 0, -22, 0.62)


def camp(k, P, m):
    """手前の修理場と事務所、給水塔、木"""
    T.hall(k, "x", 58.4, 74.6, 66.6, 75.4, 5.6, 1.8, "wall_c", "roof_r", base="brick", base_h=1.0, sheet=False)
    for i in range(3):
        F.shutter(k, "+y", 75.4, 61.4 + 4.9 * i, Z0 + 0.05, 3.7, 3.9)
    T.windows(k, "+x", 74.6, 67.2, 74.8, 2, Z0 + 1.7, 1.9, 1.7, lit=(0, 1), frame="sash_w", sheet=False)
    for i in (0, 2):
        O.lamp(k, 61.4 + 4.9 * i, 75.9, Z0 + 4.9, 0.11)
    T.dumper(k, P, m, 45.2, 75.6, 0, (1, 0), None)
    # 給水塔
    x, y = 7.0, 13.0
    for sx in (-1, 1):
        for sy in (-1, 1):
            k.bar("truss", (x + 1.9 * sx, y + 1.9 * sy, Z0), (x + 1.4 * sx, y + 1.4 * sy, Z0 + 7.6), 0.3)
    k.box("truss", x - 1.8, x + 1.8, y - 1.8, y + 1.8, Z0 + 7.5, Z0 + 7.8)
    k.bar("truss", (x - 1.8, y + 1.75, Z0 + 1.0), (x + 1.6, y + 1.6, Z0 + 6.8), 0.2)
    k.bar("truss", (x + 1.8, y + 1.75, Z0 + 1.0), (x - 1.6, y + 1.6, Z0 + 6.8), 0.2)
    k.lathe("rust", (x, y, 0), ((2.3, Z0 + 7.8), (2.3, Z0 + 11.0)), n=28)
    k.lathe("roof", (x, y, 0), ((2.55, Z0 + 10.9), (0.0, Z0 + 12.2)), n=28)
    if "snow" in m:
        k.lathe("snow", (x, y, 0), ((2.5, Z0 + 11.0), (0.0, Z0 + 12.36)), n=28)
    for i, (x, y, h, r) in enumerate(((3.6, 4.2, 6.6, 2.0), (9.6, 3.4, 5.8, 1.7), (17.0, 3.4, 6.2, 1.9), (2.6, 21.4, 5.6, 1.6), (2.2, 74.8, 5.8, 1.7), (11.4, 76.4, 5.2, 1.6), (20.6, 76.8, 5.6, 1.7), (77.0, 75.6, 5.0, 1.5), (47.0, 3.0, 5.6, 1.7))):
        F.tree(k, P, m, x, y, h, r, 60 + i)
    for i, (x, y, rx, ry) in enumerate(((5, 5, 7, 5.0), (17, 3, 9, 2.6), (2.6, 22, 2.4, 5), (3, 75.4, 6, 3.4), (18, 76.6, 13, 2.2), (77.6, 74, 1.8, 6), (46, 2.4, 8, 2.0), (77, 30, 2.0, 9))):
        O.patch(k, "grass", x, y, rx, ry, i + 3, z=0.024 + 0.003 * i, S=S)
    O.rail(k, [(0.5, 78.7, Z0), (47.0, 78.7, Z0)], h=1.5, gap=6.6, t=0.30, mt="frame")
