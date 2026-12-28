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
    if layout:
        plant_back(k)
        camp_back(k)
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


# ---------- 裏の面（#1431。配置 1〜3 だけで作る。製鉄所の steel_mill.py も使う） ----------
def at(side, p, a, d, z):
    """壁の面 side（位置 p）に沿って a、外へ d、高さ z の点"""
    q = p + (d if side[0] == "+" else -d)
    return (a, q, z) if side[1] == "y" else (q, a, z)


def back_sheet(k, side, p, a0, a1, z0, z1, ribs=None, wall="clad_g"):
    """裏の壁の波板と柱形。窓・戸を付ける面の位置を返す"""
    T.wall_sheet("backs", k.P, side, p, a0, a1, z0, z1, 0.012, 0.95, 0.07, k.m[wall])
    if ribs:
        n = max(1, round((a1 - a0) / ribs))
        for i in range(n + 1):
            a = a0 + 0.18 + (a1 - a0 - 0.36) * i / n
            k.wall("trim", side, p, a - 0.18, a + 0.18, 0, 0.24, z0, z1 - 0.2)
    return p + (T.SHEET_OUT if side[0] == "+" else -T.SHEET_OUT)


def back_monitor(k, axis, m0, m1, bm, mw, zb, zt, lit=()):
    """越屋根の裏の側面のガラスの帯（T.hall の表の側と同じ割り。zb・zt は帯の下と上）"""
    n = max(2, round((m1 - m0) / 3.4))
    side, p, zm = ("-y" if axis == "x" else "-x"), bm - mw, zb + (zt - zb) * 0.55
    for i in range(n):
        p0, p1 = m0 + (m1 - m0) * i / n + 0.22, m0 + (m1 - m0) * (i + 1) / n - 0.22
        k.wall("glass_lo", side, p, p0, p1, 0, 0.03, zb, zm)
        k.wall("glass_hi", side, p, p0, p1, 0, 0.03, zm, zt)
        if i in lit:
            k.wall(F.lit(k, "glass_lo", "warm"), side, p, p0 + 0.14, p1 - 0.14, 0.02, 0.040, zb + 0.14, zm + 0.008)
            k.wall(F.lit(k, "glass_hi", "warm"), side, p, p0 + 0.14, p1 - 0.14, 0.02, 0.040, zm + 0.008, zt - 0.14)


def canopy(k, side, p, a, w, z, d=1.4, lamp=True):
    """戸の上のひさし（斜めの支え 2 本・雪・下の作業灯）"""
    k.wall("roof", side, p, a - w / 2, a + w / 2, -0.05, d, z, z + 0.2)
    k.wall("trim", side, p, a - w / 2 - 0.05, a + w / 2 + 0.05, d - 0.02, d + 0.1, z - 0.06, z + 0.26)
    for e in (a - w / 2 + 0.2, a + w / 2 - 0.2):
        k.bar("truss", at(side, p, e, 0.0, z - 1.0), at(side, p, e, d - 0.2, z), 0.16)
    x0, y0, _ = at(side, p, a - w / 2, 0.0, 0)
    x1, y1, _ = at(side, p, a + w / 2, d, 0)
    k.cap(min(x0, x1), max(x0, x1), min(y0, y1), max(y0, y1), z + 0.2)
    if lamp:
        O.lamp(k, *at(side, p, a, d * 0.6, z - 0.12), 0.11)


def back_door(k, side, p, a, w=1.8, h=2.7, z=None, hood=True):
    """板戸とひさし"""
    z = Z0 + 0.05 if z is None else z
    F.plank_door(k, side, p, a, z, w, h, glass="glass_hi")
    if hood:
        canopy(k, side, p, a, w + 1.2, z + h + 0.45)


def wall_ladder(k, side, p, a, z0, z1):
    x, y, _ = at(side, p, a, 0, 0)
    O.ladder(k, x, y, {"-x": 180, "-y": -90, "+x": 0, "+y": 90}[side], 0.0, z0, z1)


def stair(k, side, p, a_top, a_bot, z_top, d0=0.3, d1=1.5, z_bot=None):
    """壁に沿う鉄の外階段（段・側板・外の手すり）。a_top の高さ z_top から a_bot の地面へ下りる"""
    z_bot = Z0 if z_bot is None else z_bot
    n = max(4, round((z_top - z_bot) / 0.42))
    for i in range(n):
        u0, u1 = a_bot + (a_top - a_bot) * i / n, a_bot + (a_top - a_bot) * (i + 1) / n
        z = z_bot + (z_top - z_bot) * (i + 1) / n
        k.wall("deck", side, p, min(u0, u1), max(u0, u1), d0, d1, z - 0.16, z)
    for d in (d0, d1):
        k.bar("frame", at(side, p, a_bot, d, z_bot + 0.1), at(side, p, a_top, d, z_top - 0.1), 0.14, 0.32)
    k.bar("guard", at(side, p, a_bot, d1, z_bot + 1.1), at(side, p, a_top, d1, z_top + 1.0), 0.13)
    for i in range(4):
        a, z = a_bot + (a_top - a_bot) * i / 3, z_bot + (z_top - z_bot) * i / 3
        k.bar("guard", at(side, p, a, d1, z), at(side, p, a, d1, z + 1.05), 0.12)


def landing(k, side, p, a0, a1, z, d=1.5, legs=True, open_=()):
    """外階段の踊り場（床・脚・手すり）。open_ に "0"・"1" があれば、その端は手すりを付けない（階段の口）"""
    k.wall("deck", side, p, a0, a1, 0.0, d, z - 0.2, z)
    k.wall("frame", side, p, a0, a1, d - 0.06, d + 0.06, z - 0.36, z + 0.02)
    if legs:
        for a in (a0 + 0.12, a1 - 0.12):
            k.bar("truss", at(side, p, a, d - 0.15, Z0), at(side, p, a, d - 0.15, z - 0.2), 0.24)
    pts = [at(side, p, a0, d - 0.07, z), at(side, p, a1, d - 0.07, z)]
    if "0" not in open_:
        pts.insert(0, at(side, p, a0, 0.1, z))
    if "1" not in open_:
        pts.append(at(side, p, a1, 0.1, z))
    O.rail(k, pts, gap=1.8)


def lean_to(k, side, p, a0, a1, d, h0, h1, wall="brick", roof="roof_r"):
    """壁に寄せ掛けた低い張り出し（h0 = 軒、h1 = 壁の側の高さ）。外の面の位置を返す"""
    P, m, axis = k.P, k.m, "y" if side[1] == "x" else "x"
    s = 1 if side[0] == "+" else -1
    q, r = p + s * d, p + s * (d + 0.4)
    k.wall(wall, side, p, a0, a1, -0.05, d, Z0, Z0 + h0)
    k.convex(wall, [at(side, p, a, u, z) for a in (a0, a1) for u, z in ((-0.05, Z0 + h0 - 0.01), (d, Z0 + h0 - 0.01), (-0.05, Z0 + h1 - 0.02))],
             [(0, 1, 2), (3, 4, 5), (0, 1, 4, 3), (1, 2, 5, 4), (2, 0, 3, 5)])
    ze = Z0 + h0 - (h1 - h0) / d * 0.4 + 0.02
    mt = T.slope_mat(m, roof, axis)
    T.plate("backl", axis, a0 - 0.35, a1 + 0.35, r, ze, p, Z0 + h1, 0.0, 0.18, mt, P)
    T.roof_sheet("backls", axis, a0 - 0.34, a1 + 0.34, r, ze, p, Z0 + h1, 0.19, 0.95, 0.09, mt, P)
    k.sheet(axis, a0 - 0.35, a1 + 0.35, r, ze, p, Z0 + h1, 0.28)
    return q


def drums(k, pts, mts=("rust", "clad_b", "hauler_dk")):
    """ドラム缶（高さ 1.2m に誇張）"""
    for i, (x, y) in enumerate(pts):
        k.rod(mts[i % len(mts)], x, y, Z0, Z0 + 1.2, 0.42, n=14)
        for z in (0.4, 0.8):
            k.rod("shell_dk", x, y, Z0 + z - 0.04, Z0 + z + 0.04, 0.45, n=14)
        k.disc(x, y, Z0 + 1.2, 0.42)


def cyclone(k, x, y, zi, wall_y, r=1.35):
    """裏の壁に付く集じん器（円すいの底の筒・脚・壁から来る管・上の排気の筒）。zi = 管の高さ"""
    k.box("concrete", x - r - 0.3, x + r + 0.3, y - r - 0.3, y + r + 0.3, Z0, Z0 + 0.3)
    k.lathe("gas", (x, y, 0), ((0.3, Z0 + 1.6), (r, zi - 3.4), (r, zi + 0.7), (0.0, zi + 1.0)), n=26)
    for z in (zi - 3.4, zi + 0.5):
        k.lathe("shell_dk", (x, y, 0), ((r - 0.02, z - 0.13), (r + 0.1, z - 0.1), (r + 0.1, z + 0.1), (r - 0.02, z + 0.13)), n=26)
    for sx in (-1, 1):
        for sy in (-1, 1):
            k.bar("truss", (x + sx * r * 0.85, y + sy * r * 0.85, Z0 + 0.2), (x + sx * r * 0.75, y + sy * r * 0.75, zi - 3.0), 0.24)
    k.tube("gas", ((x + 0.3, wall_y + 0.2, zi), (x + 0.3, y, zi)), 0.55, 14)
    k.rod("clad", x, y, zi + 0.8, zi + 2.4, 0.42, n=14)
    k.disc(x, y, zi + 2.4, 0.42)
    k.box("ore_dark", x - 0.7, x + 0.7, y - 0.7, y + 0.7, Z0 + 0.3, Z0 + 1.0)


def plant_back(k):
    """砕く建屋・選別の張り出し・荒砕き・積み込みの建屋の、-x と -y の面"""
    # 砕く建屋の -y: 上の窓・外階段と 2 階の戸・荷の戸・集じん器
    x0, x1, y0, y1 = 25.0, 40.0, 5.0, 17.0
    zr = Z0 + 13.4 + 2.8
    q = back_sheet(k, "-y", y0, x0, x1, Z0 + 1.4, Z0 + 13.4, ribs=3.6)
    T.windows(k, "-y", q, x0 + 0.6, x1 - 0.6, 4, Z0 + 9.0, 2.2, 2.3, lit=(0, 2), skip=(3,), sheet=False)
    T.windows(k, "-y", q, x0 + 0.6, x1 - 0.6, 4, Z0 + 4.8, 2.2, 2.3, lit=(1,), skip=(2, 3), sheet=False)
    F.shutter(k, "-y", q, 26.9, Z0 + 0.05, 2.6, 3.2)
    O.lamp(k, 26.9, y0 - 0.65, Z0 + 4.0, 0.11)
    landing(k, "-y", y0, 33.0, 36.0, Z0 + 4.4, open_=("0",))
    stair(k, "-y", y0, 33.0, 28.9, Z0 + 4.4)
    back_door(k, "-y", q, 34.5, 1.6, 2.5, Z0 + 4.4)
    cyclone(k, 38.0, 2.4, Z0 + 9.4, y0)
    # -x: 張り出しの屋根の上の窓と、妻の換気の口
    q = back_sheet(k, "-x", x0, y0, y1, Z0 + 1.4, Z0 + 13.4)
    T.windows(k, "-x", q, y0 + 0.6, y1 - 0.6, 3, Z0 + 10.3, 2.2, 2.2, lit=(1, 2), sheet=False)
    louver(k, "-x", x0, 11.0, Z0 + 13.6, 2.2, 1.3)
    louver(k, "-x", q, 6.2, Z0 + 3.0, 1.3, 1.6)
    back_monitor(k, "x", x0 + 2.4, x1 - 2.4, 11.0, 1.7, zr - 2.8 / 6.0 * 1.7 + 0.45, zr + 1.5 - 0.35, (1,))
    # 選別の張り出し: 屋根の下のすき間をふさぎ、-y に窓、-x に大きな戸
    k.convex("clad_g", [(x, y, z) for x in (13.0, 25.0) for y, z in ((15.4, Z0 + 7.35), (7.4, Z0 + 7.35), (7.4, Z0 + 9.27))], [(0, 1, 2), (3, 4, 5), (0, 1, 4, 3), (1, 2, 5, 4), (2, 0, 3, 5)])
    q = back_sheet(k, "-y", 7.4, 13.0, 25.0, Z0, Z0 + 9.2, ribs=4.0)
    T.windows(k, "-y", q, 13.3, 24.7, 3, Z0 + 4.8, 2.2, 2.2, lit=(0,), sheet=False)
    back_door(k, "-y", q, 19.0)
    q = back_sheet(k, "-x", 13.0, 7.4, 15.4, Z0, Z0 + 7.3)
    F.shutter(k, "-x", q, 10.4, Z0 + 0.05, 3.4, 3.7)
    canopy(k, "-x", q, 10.4, 4.4, Z0 + 4.5)
    T.windows(k, "-x", q, 12.6, 15.2, 1, Z0 + 2.4, 1.7, 1.9, lit=(0,), sheet=False)
    # 給水塔の裏の筋かいと、張り出しへ行く水の管
    k.bar("truss", (5.25, 11.2, Z0 + 1.0), (5.4, 14.6, Z0 + 6.8), 0.2)
    k.bar("truss", (5.25, 14.8, Z0 + 1.0), (5.4, 11.4, Z0 + 6.8), 0.2)
    k.bar("truss", (5.2, 11.25, Z0 + 1.0), (8.6, 11.4, Z0 + 6.8), 0.2)
    k.bar("truss", (8.8, 11.25, Z0 + 1.0), (5.4, 11.4, Z0 + 6.8), 0.2)
    k.tube("pipe", ((7.0, 13.0, Z0 + 7.6), (7.0, 13.0, Z0 + 0.7), (13.1, 13.0, Z0 + 0.7)), 0.24, 10)
    # 積み込みの建屋の -y: 床の高さの通路・戸・窓・外階段、脚の筋かい
    bx0, bx1, by0, by1, hb = 56.0, 75.0, 3.4, 13.6, Z0 + 6.0
    q = back_sheet(k, "-y", by0, bx0, bx1, hb + 0.1, hb + 7.2, ribs=3.8)
    T.windows(k, "-y", q, bx0 + 0.6, bx1 - 0.6, 5, hb + 3.6, 2.0, 1.9, lit=(2, 4), skip=(1, 3), sheet=False)
    for a in (61.94, 69.06):
        back_door(k, "-y", q, a, 1.6, 2.6, hb + 0.02)
    landing(k, "-y", by0, bx0, bx1, hb, 1.4, legs=False, open_=("0",))
    stair(k, "-y", by0, bx0, 50.0, hb, 0.2, 1.4)
    for a in (bx0 + 0.6, (2 * bx0 + bx1) / 3, (bx0 + 2 * bx1) / 3, bx1 - 0.6):
        k.bar("truss", (a, by0 + 0.3, hb - 1.7), (a, by0 - 1.2, hb - 0.25), 0.2)
    for a, b in ((bx0 + 0.6, (2 * bx0 + bx1) / 3), ((bx0 + 2 * bx1) / 3, bx1 - 0.6)):
        k.bar("truss", (a, by0 + 0.5, Z0 + 0.7), (b, by0 + 0.5, hb - 0.3), 0.26)
        k.bar("truss", (b, by0 + 0.5, Z0 + 0.7), (a, by0 + 0.5, hb - 0.3), 0.26)
    for x in (60.4, 70.8):
        O.lamp(k, x, by0 - 0.6, hb - 0.5, 0.11)
    q = back_sheet(k, "-x", bx0, by0, by1, hb + 0.1, hb + 7.2)
    for y, on in ((5.2, (0,)), (11.9, ())):
        T.windows(k, "-x", q, y - 1.0, y + 1.0, 1, hb + 3.6, 1.8, 1.9, lit=on, sheet=False)
    louver(k, "-x", bx0, 8.5, hb + 7.3, 1.7, 0.9)
    # 荒砕きの建屋: -y に窓と戸、-x に戸と窓（コンベヤーの出る角はよける）
    q = back_sheet(k, "-y", 23.6, 56.0, 65.6, Z0 + 1.4, Z0 + 8.2, ribs=3.2)
    T.windows(k, "-y", q, 59.4, 65.4, 2, Z0 + 4.6, 1.9, 1.9, lit=(1,), sheet=False)
    back_door(k, "-y", q, 62.4, 1.7, 2.4, Z0 + 1.0, hood=False)
    k.box("concrete", 61.2, 63.6, 21.6, 22.7, Z0, Z0 + 0.5)
    q = back_sheet(k, "-x", 56.0, 23.6, 32.6, Z0 + 1.4, Z0 + 8.2)
    T.windows(k, "-x", q, 26.8, 32.2, 2, Z0 + 4.4, 1.9, 1.9, lit=(0,), sheet=False)
    k.box("frame", 54.1, 54.9, 27.0, 30.4, Z0, Z0 + 2.0)                     # 電気の箱
    k.cap(54.1, 54.9, 27.0, 30.4, Z0 + 2.0)
    # 敷地の奥の置き物
    drums(k, ((43.0, 4.6), (44.0, 4.2), (43.4, 3.5)))
    T.bundle(k, "rust", 14.4, 22.4, 5.4, Z0 + 0.05, 0.26, 4, "x")


def louver(k, side, p, a, z, w, h):
    """換気の口（枠と、斜めの羽根に見える横の帯）"""
    k.wall("trim", side, p, a - w / 2 - 0.14, a + w / 2 + 0.14, -0.05, 0.12, z - 0.14, z + h + 0.14)
    k.wall("dark", side, p, a - w / 2, a + w / 2, -0.05, 0.14, z, z + h)
    n = max(2, round(h / 0.45))
    for i in range(n):
        c = z + h * (i + 0.5) / n
        k.wall("clad", side, p, a - w / 2, a + w / 2, 0.0, 0.2, c - 0.09, c + 0.09)


def camp_back(k):
    """修理場の -y と -x: 窓・戸・道具置きの張り出し・燃料のタンク・ドラム缶と古タイヤ"""
    x0, x1, y0, y1 = 58.4, 74.6, 66.6, 75.4
    T.windows(k, "-y", y0, 64.4, x1 - 0.4, 3, Z0 + 1.9, 2.0, 1.8, lit=(0, 2), frame="sash_w", sheet=False)
    q = lean_to(k, "-y", y0, x0 + 0.6, 63.6, 2.2, 2.7, 4.0, "wall_c")
    F.plank_door(k, "-y", q, 60.2, Z0 + 0.05, 1.5, 2.1)
    T.windows(k, "-y", q, 61.4, 63.4, 1, Z0 + 1.1, 1.3, 1.1, frame="sash_w", sheet=False)
    back_door(k, "-x", x0, 69.2, 1.7, 2.6)
    T.windows(k, "-x", x0, 71.4, 75.0, 1, Z0 + 1.9, 2.0, 1.8, lit=(0,), frame="sash_w", sheet=False)
    k.rod("clad", 72.4, 68.4, Z0 + 5.6, Z0 + 8.0, 0.3, n=12)                 # ストーブの煙出し
    k.lathe("trim", (72.4, 68.4, 0), ((0.5, Z0 + 8.0), (0.0, Z0 + 8.4)), n=12)
    for i, (x, y, n) in enumerate(((66.2, 65.4, 3), (68.0, 65.3, 2))):       # 古タイヤの山
        for j in range(n):
            k.lathe("tyre", (x, y, Z0 + 0.42 * j), ((0.35, 0.0), (0.82, 0.03), (0.88, 0.2), (0.82, 0.37), (0.35, 0.4), (0.35, 0.0)), n=22)
        k.disc(x, y, Z0 + 0.42 * n, 0.8)
    drums(k, ((71.4, 65.7), (72.4, 65.5), (73.3, 65.8), (72.0, 64.7)))
