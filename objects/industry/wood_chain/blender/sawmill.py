"""製材所（pak256_sawmill）の Blender モデル（#832。#790 の案 B の第 3 版。Astra が書いた物。形と色は選んだ絵のまま、置き場に合わせて部品の道だけ直した）。MIT License。

夏（変種 summer）と雪（winter）。2×2 タイルの敷地を一枚で描き、tools/blender/cells.py でタイルごとのセルに切る。
512×512 のうち上384行を使用する。

第2版からの変更
・集じん機の円錐、支持柱、基礎を見分けやすくする。
・奥の屋根の換気筒を、傘と排気口が読める形にする。
・出荷待ちの板の束に鋼製の結束帯を付ける。

磨き直し（#1242）: 屋根の色違いの板・わだち・おがくずの山・止め杭・煙突の金物・重機と車を足した。
4 向き（#1418）: 配置 1〜3 で見える -x と -y の面の作り込みは back_sides。配置 0 では建物の陰に入る所だけに置く。

配置の座標は敷地の奥の角が原点。単位は m。
共通部品に渡すときに敷地中心を原点に変換する。
夜の灯り（tools/lights.py。#975）は、製材建屋の窓と越屋根の明かり取り、ボイラー室の窓（暖色）、
ボイラー室の戸の上の作業灯（暖色）と、上屋の灯りが当たる手前の板の束（弱い暖色）。
カメラ、光、縮尺、縮小、特別色の処理は共通の道具に任せる。
"""

import math
import os
import sys

import bmesh
import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(
    0,
    os.path.join(
        HERE, "..", "..", "..", "city", "town_buildings", "blender"
    ),
)

sys.path.insert(0, os.path.join(HERE, "..", "..", "blender"))
from common import G, box, cyl, mat
from parts import bmat, light_inside, mesh_obj, snow_mat, wbox
from parts_coal import coal_heap, snowy
from parts_industry import lit_window, split_layout, turn_site, turned_variants, work_lamp
from parts_industrial import (
    downpipe,
    gutter,
    plate,
    roller_shutter,
    roof_sheet,
    steel_door,
    stripe,
)
from parts_town_a import cone, ventilator


CELL = 512
ORIGIN_Y = 256
VARIANTS = turned_variants(("summer", "winter"))   # 配置 1〜3 は末尾に _1〜_3

SITE = 52.8
HALF = SITE / 2
TILES = (HALF, HALF, 2, 2)   # run.py がタイル番号の絵も描く（tools/blender/cells.py）
SNOW_GROUND = (213, 218, 224)  # 雪の地面（今の雪の絵と同じ色。#233。tools の snow_ground_mat（parts_industry.py）と同じ値）
SNOW = {}                      # 冬の変種だけ、屋根の雪の材質を入れる（build が決める）
GROUND = 0.2

GRAVEL = (162, 152, 132)
SAW_CHIMNEY = (45.0, 47.4, 6.0, 8.4, 16.0)

RIB = 0.75
RIB_AMP = 0.08
SLAT = 0.55

MILL = (5.0, 33.0, 7.0, 21.0)
MONITOR = (11.5, 16.5)
MILL_TOP = 7.0
MONITOR_TOP = 8.4

SHED_X = (27.0, 49.0)
SHED_BACK = (27.0, 28.0)
SHED_FRONT = 36.3
SHED_TOP = 4.2

LOG_PILES = (
    (4.0, 19.0, 29.0, 7, 3),
    (4.0, 19.0, 40.0, 8, 3),
)

FRONT_STACKS = (
    (28.0, 41.0, 8.0, 3.4, 2),
    (38.0, 41.0, 8.0, 3.4, 2),
    (28.0, 46.0, 8.0, 3.4, 2),
    (38.0, 46.0, 8.0, 3.4, 2),
)

MILL_LIT = {1: "warm", 2: "warm", 3: "warm", 4: "warm_dim"}   # 夜に点く製材建屋の窓（左からの番号）

CUT_RIM = 0.080
CUT_COLOR = (0.90, 0.660, 0.345)

CYCLONE_X = 35.55
CYCLONE_Y = 17.85
CYCLONE_R = 1.50

DUCT_Y = 19.85
DUCT_Z = 7.76
DUCT_R = 0.30
DUCT_TURN_X = 33.48
DUCT_INLET_Z = 7.63

CONVEYOR_LOG_END = 15.20
ROLLER_R = 0.225
ROLLER_COLOR = (0.365, 0.385, 0.375)

SHED_RIB_AMP = 0.050
SHED_SEAMS = (34.30, 41.30)
SHED_SEAM_WIDTH = 0.24
SHED_SEAM_HEIGHT = 0.085

# 第3版。三つの変更を個別に第2版へ戻せる。
LIGHTER_CYCLONE = True
WIDER_VENTS = True
SHOW_BUNDLE_STRAPS = True

# 結束帯は等倍で約1画素の幅を目安にする。
STRAP_WIDTH = 0.22
STRAP_THICKNESS = 0.032
STRAP_POSITIONS = (0.23, 0.77)

# ここから FORKLIFT までは磨き直し（#1242）の部品の置き場所と色。
# 屋根の色違いの板（材質, 色, 濃さ, x0, x1, y0, y1）。幅は波（RIB）の 3 つ分、長さは斜面の半分か全部。
ROOF_PATCHES = (
    ("roof", "pale", 0.80, 7.09, 9.34, 18.95, 21.4),
    ("roof", "rust", 0.62, 14.59, 16.84, 16.0, 18.95),
    ("roof", "deep", 0.75, 22.09, 24.34, 18.95, 21.4),
    ("roof", "pale", 0.70, 29.59, 31.84, 16.0, 21.4),
    ("roof", "rust", 0.55, 12.34, 14.59, 6.0, 9.2),
    ("upper_roof", "pale", 0.60, 9.34, 11.59, 14.21, 17.0),
    ("upper_roof", "rust", 0.55, 23.59, 25.84, 14.21, 17.0),
    ("upper_roof", "pale", 0.60, 38.62, 40.87, 14.5, 19.4),
    ("shed_roof", "pale", 0.80, 29.09, 31.34, 26.0, 31.7),
    ("shed_roof", "rust", 0.72, 36.59, 38.84, 31.7, 37.0),
    ("shed_roof", "deep", 0.70, 43.34, 45.59, 26.0, 31.7),
)
PATCH_COLORS = {
    "pale": (0.300, 0.315, 0.315),
    "deep": (0.082, 0.092, 0.100),
    "rust": (0.240, 0.125, 0.038),
}

# わだち（中心の x, 曲がりの中心の y, 曲がりの半径, 手前の端の y）。手前の辺から入り、奥で右へ曲がる。
RUTS = ((23.2, 28.7, 4.0),)
RUT_GAUGE = 0.95      # 2 本の筋の、中心からの距離
RUT_HALF = 0.36       # 筋の幅の半分（画面で 3〜4px）
BARK_SPOTS = ((20.6, 38.4, 1.7, 1.1), (20.4, 27.6, 1.5, 0.8), (10.5, 38.4, 3.4, 0.9), (20.7, 47.6, 1.4, 1.6),
              (4.2, 3.4, 2.2, 1.5), (18.6, 4.4, 2.4, 1.0), (2.2, 14.0, 1.0, 2.0))   # この行は裏の庭（#1418）
SAWDUST = (47.0, 21.7, 1.80, 1.40, 1.30)      # おがくずの山（中心の x・y、半径、高さ）
TRUCK = (51.4, 48.6)        # 板の束・フォークリフトとの間に地面が見える所（重なると 1 つの塊に見える）
LOADER = (22.7, 35.0)
FORKLIFT = (48.4, 39.9)

# 設備ごとの比較用。
SHOW_DUST_SYSTEM = True
SHOW_LOG_CONVEYOR = True
SHOW_VENTS = True
SHOW_LADDER = True
SHOW_SHED_SEAMS = True


def u(value):
    """敷地の奥の角を基準にした座標を中心基準に移す。"""
    return value - HALF


def block(P, name, x0, x1, y0, y1, z0, z1, material, bevel=0.0):
    return box(
        name,
        u(x0), u(x1), u(y0), u(y1),
        z0, z1, material,
        bevel=bevel, parent=P,
    )


def group(P, name, height=0.0):
    """材質の座標を変えずに部品をまとめる親。"""
    obj = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(obj)
    obj.parent = P
    obj.location = (0.0, 0.0, height)
    return obj


def cylinder(P, name, x, y, z, radius, length, axis, material, verts=20):
    """円柱の側面だけを滑らかにする。"""
    obj = cyl(
        name, u(x), u(y), z,
        radius, length, axis, material,
        verts=verts, parent=P,
    )
    index = {"x": 0, "y": 1, "z": 2}[axis]
    for face in obj.data.polygons:
        face.use_smooth = abs(face.normal[index]) < 0.5
    return obj


def pipe_x(P, name, x0, x1, y, z, radius, material, verts=20):
    return cylinder(
        P, name, (x0 + x1) / 2, y, z,
        radius, x1 - x0, "x", material, verts,
    )


def pipe_y(P, name, x, y0, y1, z, radius, material, verts=20):
    return cylinder(
        P, name, x, (y0 + y1) / 2, z,
        radius, y1 - y0, "y", material, verts,
    )


def pipe_z(P, name, x, y, z0, z1, radius, material, verts=20):
    return cylinder(
        P, name, x, y, (z0 + z1) / 2,
        radius, z1 - z0, "z", material, verts,
    )


def taper(P, name, x, y, z0, z1, r0, r1, material):
    return cone(
        name, P, u(x), u(y),
        z0, z1, r0, r1, material, verts=32,
    )


def linear_rgb(rgb):
    """0〜255 の sRGB を線形 RGB にする。"""
    def channel(value):
        c = value / 255.0
        if c <= 0.04045:
            return c / 12.92
        return ((c + 0.055) / 1.055) ** 2.4

    return tuple(channel(c) for c in rgb)


def materials(P):
    """建物と設備の模様を共通の親の座標で取る。"""
    m = {}

    def add(key, color, **kwargs):
        m[key] = bmat("saw_b_" + key, color, P, **kwargs)

    add(
        "gravel", linear_rgb(GRAVEL),
        rough=0.95, spec=0.12,
        noise=(3.8, 0.08),
        noise2=(0.34, 0.045, 0.34, 0.66),
        bump=(18.0, 0.20),
    )
    add(
        "concrete", (0.30, 0.29, 0.27),
        rough=0.92, spec=0.16,
        noise=(5.0, 0.07), bump=(55, 0.18),
    )
    add(
        "coping", (0.42, 0.40, 0.36),
        rough=0.80, spec=0.24, noise=(3, 0.05),
    )

    # 木調の縦羽目。
    add(
        "wall", (0.46, 0.255, 0.115),
        rough=0.84, spec=0.18,
        noise=(1.6, 0.055),
        noise2=(0.48, 0.035, 0.35, 0.65),
        bump=(38, 0.10),
    )
    stripe(m["wall"], P, "xy", 1.0, 0.065)

    add(
        "post", (0.29, 0.155, 0.074),
        rough=0.80, spec=0.18, noise=(2.2, 0.055),
    )
    add(
        "brick", (0.385, 0.145, 0.090),
        rough=0.92, spec=0.12,
        noise=(2.2, 0.07),
        noise2=(0.6, 0.045, 0.35, 0.65),
        bump=(70, 0.22),
    )
    add(
        "chimney", (0.235, 0.205, 0.18),
        rough=0.90, spec=0.14,
        noise=(2.8, 0.06), bump=(65, 0.18),
        zgrad=(12.4, 15.7, 1.0, 0.36),
    )

    add(
        "roof", (0.14, 0.155, 0.175),
        rough=0.57, spec=0.38, noise=(0.9, 0.07),
    )
    add(
        "upper_roof", (0.10, 0.112, 0.128),
        rough=0.58, spec=0.36, noise=(0.9, 0.065),
    )
    add(
        "shed_roof", (0.21, 0.235, 0.25),
        rough=0.60, spec=0.34, noise=(1.0, 0.065),
    )
    add(
        "shed_wall", (0.235, 0.255, 0.28),
        rough=0.75, spec=0.24, noise=(1.5, 0.06),
    )
    add(
        "shed_seam", (0.275, 0.295, 0.305),
        rough=0.60, spec=0.31, noise=(1.0, 0.035),
    )

    add(
        "trim", (0.30, 0.31, 0.32),
        rough=0.5, spec=0.4,
    )
    add(
        "steel", (0.185, 0.205, 0.22),
        rough=0.54, metal=0.25, noise=(3.0, 0.035),
    )
    add(
        "sash", (0.17, 0.21, 0.20),
        rough=0.45, metal=0.4,
    )
    add(
        "glass_lo", (0.05, 0.075, 0.10),
        rough=0.08, spec=0.5,
    )
    add(
        "glass_hi", (0.16, 0.21, 0.27),
        rough=0.08, spec=0.5,
    )
    add(
        "mill_glass_lo", (0.095, 0.145, 0.195),
        rough=0.08, spec=0.5,
    )
    add(
        "mill_glass_hi", (0.215, 0.295, 0.365),
        rough=0.08, spec=0.5,
    )
    add(
        "sky", (0.30, 0.42, 0.48),
        rough=0.35, spec=0.4, noise=(4, 0.045),
    )
    add(
        "shutter", (0.115, 0.135, 0.16),
        rough=0.48, spec=0.42, noise=(3, 0.045),
    )
    add(
        "door", (0.145, 0.18, 0.18),
        rough=0.5, metal=0.25,
    )

    m["dark"] = mat(
        "saw_b_dark", (0.02, 0.02, 0.022), rough=0.75,
    )

    # 樹皮と木口。
    m["bark"] = tuple(
        bmat(
            f"saw_b_bark_{i}", color, P,
            rough=0.92, spec=0.12,
            noise=(2.8, 0.11), bump=(28, 0.24),
        )
        for i, color in enumerate((
            (0.205, 0.102, 0.043),
            (0.245, 0.128, 0.054),
            (0.175, 0.085, 0.037),
        ))
    )
    add(
        "cut", CUT_COLOR,
        rough=0.87, spec=0.15, noise=(2.5, 0.075),
    )

    # 製材した板と桟。
    m["lumber"] = tuple(
        bmat(
            f"saw_b_lumber_{i}", color, P,
            rough=0.80, spec=0.18,
            noise=(1.6, 0.055), bump=(35, 0.065),
        )
        for i, color in enumerate((
            (0.72, 0.475, 0.205),
            (0.65, 0.405, 0.165),
            (0.78, 0.535, 0.245),
        ))
    )
    add(
        "sticker", (0.34, 0.202, 0.085),
        rough=0.86, spec=0.15, noise=(2.5, 0.06),
    )

    # 亜鉛めっき鋼板と塗装した鋼製の架台。
    add(
        "duct", (0.37, 0.405, 0.415),
        rough=0.48, metal=0.28, spec=0.34,
        noise=(1.8, 0.045),
    )
    add(
        "duct_band", (0.225, 0.255, 0.265),
        rough=0.50, metal=0.30, spec=0.34,
    )
    add(
        "cyclone", (0.275, 0.355, 0.355),
        rough=0.54, metal=0.22, spec=0.32,
        noise=(1.4, 0.055),
        noise2=(0.55, 0.035, 0.34, 0.66),
    )
    add(
        "machine", (0.105, 0.205, 0.195),
        rough=0.56, metal=0.20, spec=0.32,
        noise=(2.5, 0.04),
    )
    add(
        "frame", (0.105, 0.135, 0.145),
        rough=0.56, metal=0.25, spec=0.32,
    )
    add(
        "roller", ROLLER_COLOR,
        rough=0.50, metal=0.33, spec=0.35,
        noise=(3.0, 0.035),
    )
    add(
        "ladder", (0.42, 0.405, 0.335),
        rough=0.55, metal=0.20, spec=0.32,
    )

    # 第3版。影の中でも胴、円錐、柱を区別できる明度にする。
    if LIGHTER_CYCLONE:
        add(
            "hopper", (0.355, 0.445, 0.435),
            rough=0.56, metal=0.20, spec=0.30,
            noise=(1.4, 0.04),
        )
        add(
            "cyclone_column", (0.205, 0.275, 0.270),
            rough=0.60, metal=0.21, spec=0.30,
            noise=(2.0, 0.035),
        )
    else:
        m["hopper"] = m["cyclone"]
        m["cyclone_column"] = m["frame"]

    # 第3版。換気筒の傘は屋根より明るい鋼板。
    if WIDER_VENTS:
        add(
            "vent_cap", (0.415, 0.435, 0.430),
            rough=0.52, metal=0.25, spec=0.32,
            noise=(1.8, 0.035),
        )
        add(
            "vent_opening", (0.052, 0.065, 0.068),
            rough=0.82, spec=0.12,
        )

    # 第3版。出荷用の鋼製結束帯。
    if SHOW_BUNDLE_STRAPS:
        add(
            "strap", (0.115, 0.190, 0.170),
            rough=0.63, metal=0.17, spec=0.26,
        )

    return m


def sheet(P, name, x0, x1, ye, ze, yh, zh, material, amp=RIB_AMP):
    """波の山の上端を指定した高さに合わせる。棟は x 向き。"""
    dy = abs(yh - ye)
    dz = zh - ze
    nz = dy / math.hypot(dy, dz)
    offset = (0.03 + amp) * nz

    plate(
        name + "_base", "x", u(x0), u(x1),
        u(ye), ze - offset, u(yh), zh - offset,
        -0.12, 0.02, material, P,
    )
    if SNOW:  # 冬: 波の山の上に雪の板（端と棟から少し引く。同じ平面で重ねない）
        ln = math.hypot(dy, dz)
        plate(
            name + "_snow", "x", u(x0) + 0.05, u(x1) - 0.05,
            u(ye), ze - offset, u(yh), zh - offset,
            offset - 0.015, offset + 0.09, SNOW["roof"], P,
            s0=0.09, s1=ln - 0.06,
        )
    roof_sheet(
        name + "_wave", "x", u(x0), u(x1),
        u(ye), ze - offset, u(yh), zh - offset,
        0.03, RIB, amp, material, P,
        over=0.0,
    )


def window(P, m, side, wall, center, z, width, height, nx=2, ny=2, lit=None):
    lit_window(
        P, lit, side, u(wall), u(center), z,
        width, height, nx, ny,
        m["sash"], m["glass_lo"], m["glass_hi"], m["coping"],
    )


def monitor_roof(P, m):
    """越屋根。壁と波板の間に隙間を残さない。"""
    x0, x1 = MILL[:2]
    my0, my1 = MONITOR
    ridge = (my0 + my1) / 2

    for name, wall_y, eave_y, inset in (
        ("monitor_back", my0, my0 - 0.15, 0.01),
        ("monitor_front", my1, my1 + 0.15, 0.0),
    ):
        span = abs(ridge - eave_y)
        wall_z = 8.26 + 0.10 * abs(wall_y - eave_y) / span

        plate(
            name + "_wall_top", "x", u(x0), u(x1),
            u(wall_y), wall_z - 0.19,
            u(ridge), 8.36 - 0.19,
            -0.22, 0.0, m["wall"], P,
        )
        sheet(
            P, name, x0 - 0.18 + inset, x1 + 0.18 - inset,
            eave_y, 8.26, ridge, 8.36, m["upper_roof"],
        )

    block(
        P, "monitor_ridge",
        x0 - 0.16, x1 + 0.16,
        ridge - 0.21, ridge + 0.21,
        8.20, MONITOR_TOP, m["trim"], bevel=0.025,
    )
    block(
        P, "monitor_fascia",
        x0 - 0.17, x1 + 0.17,
        my1 + 0.095, my1 + 0.17,
        8.02, 8.21, m["trim"],
    )


def mill(P, doors, m):
    """製材建屋。木調の壁、六枚の窓、越屋根、妻の搬入口。"""
    x0, x1, y0, y1 = MILL
    my0, my1 = MONITOR

    block(
        P, "mill_foundation",
        x0 - 0.04, x1 + 0.04, y0 - 0.04, y1 + 0.04,
        GROUND, 0.55, m["concrete"],
    )
    block(
        P, "mill_wall", x0, x1, y0, y1,
        0.50, 6.58, m["wall"],
    )

    for side, ya, yb in (
        ("back", y0, my0),
        ("front", y1, my1),
    ):
        plate(
            "mill_upper_wall_" + side, "x",
            u(x0), u(x1), u(ya), 6.48, u(yb), 6.80,
            -0.33, 0.035, m["wall"], P,
        )

    block(
        P, "monitor_wall", x0 + 0.02, x1 - 0.02, my0, my1,
        6.45, 8.00, m["wall"],
    )

    for i in range(6):
        lit_window(
            P, MILL_LIT.get(i), "+y", u(y1), u(9.0 + 4.0 * i), 2.20,
            2.32, 2.12, 2, 2,
            m["sash"], m["mill_glass_lo"],
            m["mill_glass_hi"], m["coping"],
        )

    for x in (5.32, 11.0, 15.0, 19.0, 23.0, 27.0, 32.68):
        block(
            P, "mill_pilaster",
            x - 0.28, x + 0.28, y1 - 0.025, y1 + 0.14,
            0.54, 6.43, m["post"],
        )

    block(
        P, "mill_band",
        x0, x1 + 0.08, y1 - 0.02, y1 + 0.08,
        4.86, 5.12, m["post"],
    )
    block(
        P, "mill_side_band",
        x1 - 0.02, x1 + 0.07, y0, y1 - 0.01,
        4.87, 5.11, m["post"],
    )

    roller_shutter(
        doors, "+x", u(x1), u(14.0),
        4.8, 4.0,
        m["shutter"], m["steel"], m["steel"], m["dark"],
        period=SLAT, amp=0.05,
    )

    steel_door(
        doors, "+x", u(x1), u(8.75),
        0.95, 2.15, m["sash"], m["door"], m["glass_hi"],
        hood=m["trim"], step=m["concrete"],
    )

    for name, ye, yh in (
        ("mill_back", y0 - 0.20, my0 + 0.06),
        ("mill_front", y1 + 0.20, my1 - 0.06),
    ):
        sheet(
            P, name, x0 - 0.16, x1 + 0.16,
            ye, MILL_TOP - 0.32, yh, MILL_TOP, m["roof"],
        )

    block(
        P, "mill_fascia",
        x0 - 0.15, x1 + 0.15, y1 + 0.13, y1 + 0.23,
        6.34, 6.59, m["trim"],
    )
    gutter(
        "x", u(x0 - 0.14), u(x1 + 0.14),
        u(y1 + 0.30), 6.43, m["trim"], P,
    )

    for x in (5.85, 32.15):
        downpipe(
            P, "+y", u(y1), u(x),
            GROUND, 6.46, m["trim"], 0.32,
        )

    lit_window(
        P, "warm_dim", "+y", u(my1), u(19.0), 7.17,
        26.4, 0.72, 18, 1,
        m["sash"], m["sky"], m["sky"], inset=(0.15, 0.08, 0.08),
    )
    lit_window(
        P, "warm_dim", "+x", u(x1), u(14.0), 7.17,
        3.65, 0.72, 3, 1,
        m["sash"], m["sky"], m["sky"], inset=(0.15, 0.08, 0.08),
    )

    monitor_roof(P, m)


def boiler_house(P, doors, m):
    """端材や木くずを燃料にする煉瓦のボイラー室。"""
    x0, x1, y0, y1 = 38.0, 48.0, 10.0, 19.0

    block(
        P, "boiler_foundation",
        x0 - 0.04, x1 + 0.04, y0 - 0.04, y1 + 0.04,
        GROUND, 0.53, m["concrete"],
    )
    block(
        P, "boiler_wall", x0, x1, y0, y1,
        0.48, 4.62, m["brick"],
    )
    plate(
        "boiler_upper_wall", "x", u(x0), u(x1),
        u(y1), 4.58, u(y0), 4.79,
        -0.32, 0.035, m["brick"], P,
    )

    for x in (38.30, 43.0, 47.70):
        block(
            P, "boiler_pilaster",
            x - 0.26, x + 0.26, y1 - 0.02, y1 + 0.14,
            0.51, 4.48, m["brick"],
        )

    block(
        P, "boiler_band",
        x0, x1 + 0.06, y1 - 0.02, y1 + 0.08,
        3.87, 4.10, m["coping"],
    )

    steel_door(
        doors, "+y", u(y1), u(40.4),
        1.15, 2.30,
        m["sash"], m["door"], m["glass_hi"],
        hood=m["trim"], step=m["concrete"],
    )
    window(P, m, "+y", y1, 45.35, 1.74, 2.15, 1.6, lit="warm")
    window(P, m, "+x", x1, 14.50, 2.02, 3.6, 1.35, 3, 1, lit="warm")

    sheet(
        P, "boiler_roof",
        x0 - 0.13, x1 + 0.13,
        y1 + 0.14, 4.79, y0 - 0.14, 5.0,
        m["upper_roof"],
    )
    block(
        P, "boiler_fascia",
        x0 - 0.12, x1 + 0.12, y1 + 0.075, y1 + 0.17,
        4.47, 4.72, m["trim"],
    )


def chimney(P, m):
    """中心、基壇の外寸、煙の出る上端を固定する。"""
    x0, x1, y0, y1, top = SAW_CHIMNEY
    cx = (x0 + x1) / 2
    cy = (y0 + y1) / 2

    block(
        P, "chimney_foot",
        x0, x1, y0, y1, GROUND, 0.84,
        m["concrete"], bevel=0.045,
    )
    block(
        P, "boiler_flue",
        cx - 0.63, cx + 0.63, cy + 0.65, 10.12,
        GROUND, 1.78, m["brick"],
    )
    block(
        P, "boiler_flue_cap",
        cx - 0.70, cx + 0.70, cy + 0.63, 10.08,
        1.74, 1.92, m["coping"],
    )

    z0, z1 = 0.77, top - 0.29
    r0, r1 = 1.19, 0.97

    taper(
        P, "chimney_body", cx, cy,
        z0, z1, r0, r1, m["chimney"],
    )

    def radius(z):
        return r0 + (r1 - r0) * (z - z0) / (z1 - z0)

    taper(
        P, "chimney_band", cx, cy,
        10.85, 11.10,
        radius(10.85) + 0.055,
        radius(11.10) + 0.055,
        m["coping"],
    )
    taper(
        P, "chimney_cap", cx, cy,
        top - 0.36, top - 0.02,
        1.12, 1.12, m["sooty"],
    )
    taper(
        P, "chimney_mouth", cx, cy,
        top - 0.055, top,
        0.76, 0.76, m["dark"],
    )

    for z in (5.60, 13.30):
        taper(
            P, "chimney_hoop", cx, cy,
            z, z + 0.24, radius(z) + 0.06, radius(z + 0.24) + 0.06,
            m["iron"],
        )
    chimney_ladder(P, m, cx, cy, radius)


def log(P, m, x0, x1, y, z, radius, bark):
    """横向きの丸太。木口の外周に樹皮を残す。"""
    pipe_x(P, "log_bark", x0, x1, y, z, radius, bark)
    pipe_x(
        P, "log_cut",
        x1 - 0.025, x1 + 0.028,
        y, z, radius - CUT_RIM, m["cut"],
    )


def log_pile(P, m, x0, x1, y0, count, rows):
    """三角積み。上段を下段の二本に接する高さへ置く。"""
    pitch = 1.10
    radius = 0.54
    rise = math.sqrt((2 * radius) ** 2 - (pitch / 2) ** 2)

    for level in range(rows):
        for i in range(count - level):
            y = y0 + radius + pitch * (i + level / 2)
            z = GROUND + radius + rise * level
            k = (i * 7 + level * 5 + count) % 5

            end = x1 + (k - 2) * 0.045
            start = x0 + ((i + 2 * level) % 3) * 0.045
            bark = m["bark"][(i + 2 * level + count) % 3]

            log(P, m, start, end, y, z, radius, bark)


def lumber_stack(
    P, m, x, y, length, width, layers, index,
    spacer_h=0.20, gap=0.025, strips=3,
):
    """桟を挟んで積んだ板の束。一段の高さは桟込みで0.9m。"""
    pitch = 0.90
    strip_width = (width - gap * (strips - 1)) / strips

    for level in range(layers):
        base = GROUND + level * pitch
        bottom = base + spacer_h
        top = base + pitch

        for fraction in (0.17, 0.50, 0.83):
            sx = x + length * fraction
            block(
                P, "lumber_sticker",
                sx - 0.13, sx + 0.13,
                y + 0.035, y + width - 0.035,
                base, bottom + 0.012, m["sticker"],
            )

        for j in range(strips):
            ya = y + j * (strip_width + gap)
            color = m["lumber"][(index + level + j) % 3]

            block(
                P, "lumber_bundle",
                x, x + length, ya, ya + strip_width,
                bottom, top, color, bevel=0.016,
            )


def bundle_straps(P, m, x, y, length, width, layers, spacer_h):
    """出荷待ちの束を二本の鋼帯でまとめる。

    板の長手方向と直角に巻く。
    最下段の桟の上を通し、地面との間に空きを残す。
    帯の位置は桟の位置から外す。
    """
    t = STRAP_THICKNESS
    half = STRAP_WIDTH / 2
    bottom = GROUND + spacer_h
    top = GROUND + layers * 0.90
    rear = y
    front = y + width

    for fraction in STRAP_POSITIONS:
        cx = x + length * fraction
        xa, xb = cx - half, cx + half

        # 上面。板の面に少し埋めて浮きを防ぐ。
        block(
            P, "strap_top",
            xa, xb,
            rear - t, front + t,
            top - 0.012, top + t,
            m["strap"],
        )

        # 手前と奥の側面。段の間も連続して巻く。
        block(
            P, "strap_front",
            xa + 0.008, xb - 0.008,
            front - 0.012, front + t - 0.008,
            bottom - 0.012, top + 0.012,
            m["strap"],
        )
        block(
            P, "strap_rear",
            xa + 0.008, xb - 0.008,
            rear - t + 0.008, rear + 0.012,
            bottom - 0.012, top + 0.012,
            m["strap"],
        )

        # 下面。最下段の板のすぐ下で帯を閉じる。
        block(
            P, "strap_bottom",
            xa, xb,
            rear - t, front + t,
            bottom - t, bottom + 0.012,
            m["strap"],
        )


def shipping_stack(P, m, x, y, length, width, layers, index):
    """出荷待ちの板。第2版の板と桟の寸法を維持する。"""
    spacer_h = 0.27

    lumber_stack(
        P, m, x, y, length, width, layers,
        index=index,
        spacer_h=spacer_h, gap=0.115, strips=4,
    )

    if SHOW_BUNDLE_STRAPS:
        bundle_straps(
            P, m, x, y, length, width, layers, spacer_h,
        )


def shed_roof_seams(P, m, ye, ze, yh, zh):
    """柱の通りに合わせ、屋根の流れ方向に押さえ金物を置く。"""
    half = SHED_SEAM_WIDTH / 2
    y_front = ye - 0.055
    y_back = yh + 0.12

    def roof_z(y):
        return ze + (zh - ze) * (y - ye) / (yh - ye)

    z_front = roof_z(y_front)
    z_back = roof_z(y_back)
    y_join = yh + 2.80
    z_join = roof_z(y_join)

    height = SHED_SEAM_HEIGHT
    depth = 2.0 * SHED_RIB_AMP + 0.035

    for x in SHED_SEAMS:
        plate(
            "shed_seam_front", "x",
            u(x - half), u(x + half),
            u(y_front), z_front + height,
            u(y_join), z_join + height,
            -(depth + height), 0.0,
            m["shed_seam"], P,
        )

        plate(
            "shed_seam_back", "x",
            u(x - half + 0.008), u(x + half - 0.008),
            u(y_join), z_join + height,
            u(y_back), min(z_back + 0.003, SHED_TOP),
            -(depth + height), 0.0,
            m["shed_seam"], P,
        )


def drying_shed(P, m):
    """奥壁と前の四本の柱で支える開放した乾燥上屋。"""
    x0, x1 = SHED_X
    y0, y1 = SHED_BACK
    front = SHED_FRONT

    block(
        P, "shed_back",
        x0, x1, y0, y1, GROUND, 4.00, m["shed_wall"],
    )

    for x in (27.30, 34.30, 41.30, 48.70):
        block(
            P, "shed_foot",
            x - 0.32, x + 0.32,
            front - 0.32, front + 0.32,
            GROUND, 0.54, m["concrete"], bevel=0.025,
        )
        block(
            P, "shed_post",
            x - 0.17, x + 0.17,
            front - 0.17, front + 0.17,
            0.50, 3.65, m["steel"],
        )

    block(
        P, "shed_front_beam",
        x0, x1, front - 0.20, front + 0.20,
        3.42, 3.69, m["steel"],
    )

    ye = front + 0.25
    ze = 3.86
    yh = y0 - 0.12
    zh = SHED_TOP

    sheet(
        P, "drying_roof",
        x0 - 0.16, x1 + 0.16,
        ye, ze, yh, zh,
        m["shed_roof"], amp=SHED_RIB_AMP,
    )

    if SHOW_SHED_SEAMS:
        shed_roof_seams(P, m, ye, ze, yh, zh)

    block(
        P, "shed_fascia",
        x0 - 0.15, x1 + 0.15,
        front + 0.17, front + 0.28,
        3.58, 3.79, m["trim"],
    )

    for j, y in enumerate((29.0, 33.0)):
        for i, x in enumerate((28.0, 35.0, 42.0)):
            before = set(P.children)
            lumber_stack(
                P, m, x, y, 5.6, 2.8,
                3 - ((i + j) % 2), index=i + 3 * j,
            )
            if j:   # 手前の束の +y の面だけ、上屋の作業灯が当たる
                light_inside(
                    P, before, "+y", u(x) - 1, u(x) + 7, 0.0, 5.0,
                    {c: "floor" for c in m["lumber"]}, u(y + 2.8) - 0.03, u(y + 2.8) + 0.05,
                )


# ---------- 案Bの設備 ----------

def mill_front_roof_z(y):
    """製材建屋の手前側の波板の山の高さ。"""
    return 6.68 + (21.20 - y) * 0.32 / (21.20 - 16.44)


def mill_back_roof_z(y):
    """製材建屋の奥側の波板の山の高さ。"""
    return 6.68 + (y - 6.80) * 0.32 / (11.56 - 6.80)


def wide_vent(P, m, x, y, roof_z):
    """第3版の換気筒。低い筒、暗い排気口、張り出した傘。

    屋根からの突出を0.745mに収める。
    傘、排気口、筒の接続部を少し重ねる。
    """
    # 水切り。屋根の波の谷より下まで差し込む。
    pipe_z(
        P, "vent_flashing", x, y,
        roof_z - 0.22, roof_z + 0.075,
        0.65, m["duct_band"], verts=24,
    )

    # 筒の側面。
    pipe_z(
        P, "vent_barrel", x, y,
        roof_z + 0.035, roof_z + 0.385,
        0.49, m["duct"], verts=24,
    )

    # 傘の下の暗い排気口。
    pipe_z(
        P, "vent_opening", x, y,
        roof_z + 0.355, roof_z + 0.565,
        0.425, m["vent_opening"], verts=24,
    )

    # 雨よけの傘。屋根の波板と違う輪郭を作る。
    taper(
        P, "vent_cap", x, y,
        roof_z + 0.535, roof_z + 0.745,
        0.75, 0.235, m["vent_cap"],
    )


def roof_vents(P, m):
    """集じん管と反対の斜面に換気筒を三本置く。"""
    Q = group(P, "roof_ventilation")

    for x in (9.20, 17.20, 25.20):
        y = 9.20
        roof_z = mill_back_roof_z(y)

        if WIDER_VENTS:
            wide_vent(Q, m, x, y, roof_z)
        else:
            pipe_z(
                Q, "vent_flashing", x, y,
                roof_z - 0.20, roof_z + 0.065,
                0.57, m["duct_band"],
            )
            ventilator(
                Q, u(x), u(y), roof_z - 0.055,
                m["duct"], m["trim"], m["dark"],
                r=0.38, h=0.80,
            )


def dust_return(P, m):
    """妻側で主管を奥へ曲げ、集じん機入口に接続する。"""
    x = DUCT_TURN_X
    y = DUCT_Y
    cy = CYCLONE_Y
    z = DUCT_Z
    iz = DUCT_INLET_Z
    r = DUCT_R

    block(
        P, "dust_turn_front",
        x - 0.34, x + 0.34,
        y - 0.34, y + 0.34,
        z - 0.34, z + 0.34,
        m["duct"], bevel=0.105,
    )

    pipe_y(
        P, "dust_return",
        x, cy + 0.08, y - 0.08,
        z, r, m["duct"], verts=24,
    )

    block(
        P, "dust_turn_back",
        x - 0.34, x + 0.34,
        cy - 0.34, cy + 0.34,
        min(z, iz) - 0.34, max(z, iz) + 0.34,
        m["duct"], bevel=0.095,
    )

    pipe_x(
        P, "dust_inlet_pipe",
        x + 0.08, CYCLONE_X - 1.22,
        cy, iz, r, m["duct"], verts=24,
    )


def dust_header(P, m):
    """軒寄りに置く集じん主管と三本の吸い込み口。"""
    y = DUCT_Y
    z = DUCT_Z
    r = DUCT_R
    roof_z = mill_front_roof_z(y)

    pipe_x(
        P, "dust_header",
        12.08, DUCT_TURN_X - 0.06,
        y, z, r, m["duct"], verts=24,
    )

    for x in (12.30, 20.30, 28.30):
        block(
            P, "dust_socket",
            x - 0.49, x + 0.49,
            y - 0.48, y + 0.48,
            roof_z - 0.21, roof_z + 0.09,
            m["duct_band"], bevel=0.035,
        )
        pipe_z(
            P, "dust_branch", x, y,
            roof_z - 0.12, z + 0.015,
            0.265, m["duct"],
        )
        pipe_x(
            P, "dust_joint",
            x - 0.19, x + 0.19,
            y, z, r + 0.055, m["duct_band"],
        )

    for x in (16.30, 24.30):
        block(
            P, "duct_support_foot",
            x - 0.29, x + 0.29,
            y - 0.41, y + 0.41,
            roof_z - 0.18, roof_z + 0.05, m["steel"],
        )
        block(
            P, "duct_support",
            x - 0.105, x + 0.105,
            y - 0.105, y + 0.105,
            roof_z, z - r + 0.075, m["frame"],
        )
        block(
            P, "duct_saddle",
            x - 0.20, x + 0.20,
            y - 0.33, y + 0.33,
            z - r - 0.075, z - r + 0.055, m["steel"],
        )

    block(
        P, "duct_end_bracket",
        32.50, 32.90, y - 0.27, y + 0.27,
        roof_z - 0.19, z - r + 0.075, m["steel"],
    )

    dust_return(P, m)


def cyclone_frame(P, m):
    """集じん機の胴を四本の鋼柱と四辺の梁で受ける。

    第3版では柱の太さを保ち、材質と脚元の基礎を調整する。
    """
    cx, cy = CYCLONE_X, CYCLONE_Y
    d = 1.23
    w = 0.135
    foot = 0.39 if LIGHTER_CYCLONE else 0.30

    for x in (cx - d, cx + d):
        for y in (cy - d, cy + d):
            block(
                P, "cyclone_foot",
                x - foot, x + foot, y - foot, y + foot,
                GROUND, 0.53, m["concrete"], bevel=0.025,
            )
            block(
                P, "cyclone_column",
                x - w, x + w, y - w, y + w,
                0.49, 5.67, m["cyclone_column"],
            )

    for y in (cy - d, cy + d):
        block(
            P, "cyclone_crossbeam",
            cx - d - 0.17, cx + d + 0.17,
            y - 0.16, y + 0.16,
            5.38, 5.72, m["machine"],
        )

    for x in (cx - d, cx + d):
        block(
            P, "cyclone_sidebeam",
            x - 0.16, x + 0.16,
            cy - d + 0.16, cy + d - 0.16,
            5.38, 5.72, m["machine"],
        )

    for y in (cy - 0.83, cy + 0.83):
        block(
            P, "cyclone_bearing",
            cx - d - 0.04, cx + d + 0.04,
            y - 0.12, y + 0.12,
            5.48, 5.76, m["steel"],
        )


def cyclone_body(P, m):
    """木くずを分離する集じん機。円錐、胴、ふた、排気口。"""
    cx, cy, r = CYCLONE_X, CYCLONE_Y, CYCLONE_R

    # 第3版。影に入る円錐には少し明るい鋼板を使う。
    taper(
        P, "cyclone_hopper", cx, cy,
        3.38, 5.78, 0.34, r, m["hopper"],
    )
    pipe_z(
        P, "cyclone_barrel", cx, cy,
        5.73, 8.08, r, m["cyclone"], verts=32,
    )

    for z in (5.72, 7.96):
        pipe_z(
            P, "cyclone_ring", cx, cy,
            z - 0.10, z + 0.10,
            r + 0.07, m["duct_band"], verts=32,
        )

    taper(
        P, "cyclone_lid", cx, cy,
        8.03, 8.28, r + 0.035, 0.53, m["duct"],
    )
    pipe_z(
        P, "cyclone_exhaust", cx, cy,
        8.20, 8.72, 0.44, m["duct"], verts=24,
    )
    pipe_z(
        P, "cyclone_exhaust_gap", cx, cy,
        8.69, 8.84, 0.37, m["dark"], verts=24,
    )
    taper(
        P, "cyclone_exhaust_cap", cx, cy,
        8.81, 9.02, 0.66, 0.23, m["trim"],
    )

    block(
        P, "cyclone_inlet",
        cx - 1.74, cx - 1.10,
        cy - 0.39, cy + 0.39,
        DUCT_INLET_Z - 0.37, DUCT_INLET_Z + 0.37,
        m["duct"], bevel=0.045,
    )


def chip_conveyor(P, m):
    """分離した木くずを密閉した搬送樋でボイラー室に送る。"""
    cx, cy = CYCLONE_X, CYCLONE_Y

    block(
        P, "chip_valve",
        cx - 0.49, cx + 0.49,
        cy - 0.46, cy + 0.46,
        2.84, 3.47, m["machine"], bevel=0.07,
    )
    pipe_y(
        P, "chip_valve_motor", cx,
        cy + 0.36, cy + 0.84, 3.14,
        0.25, m["steel"],
    )

    block(
        P, "chip_trough",
        cx - 0.35, 38.16,
        cy - 0.39, cy + 0.39,
        2.38, 2.91, m["machine"], bevel=0.045,
    )
    block(
        P, "chip_trough_cover",
        cx - 0.38, 38.13,
        cy - 0.435, cy + 0.435,
        2.88, 3.02, m["duct"], bevel=0.025,
    )
    block(
        P, "chip_wall_socket",
        37.85, 38.12,
        cy - 0.56, cy + 0.56,
        2.25, 3.15, m["steel"],
    )

    x = cx + 1.23
    block(
        P, "chip_support",
        x - 0.14, x + 0.14,
        cy - 1.27, cy + 1.27,
        2.14, 2.43, m["frame"],
    )


def dust_system(P, m):
    """製材建屋からボイラー室までの集じん設備一式。"""
    Q = group(P, "dust_collection")
    dust_header(Q, m)
    cyclone_frame(Q, m)
    cyclone_body(Q, m)
    chip_conveyor(Q, m)


def log_conveyor(P, m):
    """丸太置き場と製材建屋の間に置く受け渡し用ローラー台。"""
    Q = group(P, "log_conveyor")

    x0, x1 = 5.50, 20.70
    cy = 24.30
    half_width = 1.04
    roller_z = 1.19
    roller_r = ROLLER_R

    for y in (cy - half_width, cy + half_width):
        block(
            Q, "log_conveyor_rail",
            x0, x1, y - 0.14, y + 0.14,
            0.83, 1.31, m["machine"], bevel=0.025,
        )

    for x in (6.20, 10.80, 15.40, 20.00):
        for y in (cy - half_width, cy + half_width):
            block(
                Q, "log_conveyor_foot",
                x - 0.28, x + 0.28,
                y - 0.25, y + 0.25,
                GROUND, 0.40, m["concrete"],
            )
            block(
                Q, "log_conveyor_leg",
                x - 0.13, x + 0.13,
                y - 0.12, y + 0.12,
                0.36, 0.92, m["frame"],
            )

        block(
            Q, "log_conveyor_beam",
            x - 0.13, x + 0.13,
            cy - half_width - 0.03, cy + half_width + 0.03,
            0.71, 0.92, m["steel"],
        )

    for i in range(13):
        x = x0 + 0.40 + i * 1.20
        pipe_y(
            Q, "log_roller", x,
            cy - half_width - 0.025, cy + half_width + 0.025,
            roller_z, roller_r, m["roller"], verts=16,
        )

    radius = 0.46
    log(
        Q, m, 6.35, CONVEYOR_LOG_END, cy,
        roller_z + roller_r + radius - 0.012,
        radius, m["bark"][1],
    )

    block(
        Q, "log_conveyor_drive",
        19.00, 20.35,
        cy + 1.08, cy + 1.66,
        0.70, 1.34, m["machine"], bevel=0.055,
    )
    pipe_x(
        Q, "log_conveyor_motor",
        18.38, 19.08,
        cy + 1.36, 1.01,
        0.24, m["steel"], verts=16,
    )


def boiler_ladder(P, m):
    """ボイラー室の壁に固定した点検はしご。軒の下で止める。"""
    Q = group(P, "boiler_ladder")
    cx = 42.12
    wall_y = 19.0
    y = wall_y + 0.34
    half_width = 0.40

    for x in (cx - half_width, cx + half_width):
        block(
            Q, "ladder_side",
            x - 0.075, x + 0.075,
            y - 0.075, y + 0.075,
            0.34, 4.56, m["ladder"],
        )
        for z in (0.68, 2.34, 4.15):
            block(
                Q, "ladder_bracket",
                x - 0.065, x + 0.065,
                wall_y - 0.025, y + 0.035,
                z - 0.075, z + 0.075, m["steel"],
            )

    for i in range(8):
        z = 0.57 + i * 0.54
        pipe_x(
            Q, "ladder_rung",
            cx - half_width - 0.025,
            cx + half_width + 0.025,
            y, z, 0.065, m["ladder"], verts=12,
        )


def lamps(P):
    """夜の作業灯: ボイラー室の戸の上の 1 つだけ（製材の建屋の搬入口の上は、手前の設備に隠れて見えない）。軒や上屋の柱に並べない（縮小で点線になった。#1004）"""
    work_lamp(P, u(40.4), u(19.12), 3.35)


def snow_caps(P):
    """冬: 野外の丸太の山の上の段と、出荷待ちの板の束の上に雪を載せる（屋根の雪は sheet が足す）。
    乾燥の上屋の中の束は屋根の下なので載せない。設備の細い所（梯子・配管・煙突）にも載せない。"""
    snow = SNOW["roof"]
    pitch, radius = 1.10, 0.54
    rise = math.sqrt((2 * radius) ** 2 - (pitch / 2) ** 2)
    for x0, x1, y0, count, rows in LOG_PILES:
        top = GROUND + radius + rise * (rows - 1) + radius
        first = y0 + radius + pitch * (rows - 1) / 2
        last = first + pitch * (count - rows)
        block(
            P, "snow_logs", x0 + 0.25, x1 - 0.25, first - 0.2, last + 0.2,
            top - 0.10, top + 0.09, snow, bevel=0.03,
        )
    for x, y, length, width, layers in FRONT_STACKS:
        top = GROUND + layers * 0.90
        block(
            P, "snow_stack", x + 0.06, x + length - 0.06, y + 0.06, y + width - 0.06,
            top - 0.03, top + 0.15, snow, bevel=0.03,
        )


# ---------- 磨き直しの部品（#1242） ----------

class Tint:
    """材質の基本色に、敷地の座標（m。奥の角が原点）で決めた模様を重ねる。面を足さないので、同じ平面の重なりが起きない。"""

    def __init__(self, material, P):
        self.N, self.L = material.node_tree.nodes, material.node_tree.links
        self.out = next(n for n in self.N if n.type == "BSDF_PRINCIPLED").inputs["Base Color"]
        link = next(k for k in self.L if k.to_socket == self.out)
        self.cur = link.from_socket
        self.L.remove(link)
        tc = self.N.new("ShaderNodeTexCoord")
        tc.object = P
        sep = self.N.new("ShaderNodeSeparateXYZ")
        self.L.new(tc.outputs["Object"], sep.inputs[0])
        self.x = self.op("ADD", sep.outputs["X"], HALF)
        self.y = self.op("SUBTRACT", HALF, sep.outputs["Y"])

    def _set(self, socket, v):
        if isinstance(v, (int, float)):
            socket.default_value = v
        else:
            self.L.new(v, socket)

    def op(self, kind, *values):
        n = self.N.new("ShaderNodeMath")
        n.operation = kind
        for i, v in enumerate(values):
            self._set(n.inputs[i], v)
        return n.outputs[0]

    def ramp(self, v, f0, f1, t0=0.0, t1=1.0):
        """v の f0〜f1 を t0〜t1 にする（外は端の値）"""
        n = self.N.new("ShaderNodeMapRange")
        n.clamp = True
        for key, q in (("From Min", f0), ("From Max", f1), ("To Min", t0), ("To Max", t1)):
            n.inputs[key].default_value = q
        self.L.new(v, n.inputs["Value"])
        return n.outputs[0]

    def noise(self, sx, sy, seed=0.0, detail=3):
        """x・y の向きの細かさ（1/m）を分けたむら"""
        c = self.N.new("ShaderNodeCombineXYZ")
        self.L.new(self.op("MULTIPLY", self.x, sx), c.inputs[0])
        self.L.new(self.op("MULTIPLY", self.y, sy), c.inputs[1])
        c.inputs[2].default_value = seed
        n = self.N.new("ShaderNodeTexNoise")
        n.inputs["Scale"].default_value = 1.0
        n.inputs["Detail"].default_value = detail
        self.L.new(c.outputs[0], n.inputs["Vector"])
        return n.outputs["Fac"]

    def blend(self, color, factor):
        n = self.N.new("ShaderNodeMix")
        n.data_type = "RGBA"
        self._set(n.inputs["Factor"], factor)
        self.L.new(self.cur, n.inputs["A"])
        n.inputs["B"].default_value = (*color, 1)
        self.cur = n.outputs["Result"]

    def inside(self, v, a, b, soft):
        """v が a〜b の中なら 1"""
        return self.op("MULTIPLY", self.ramp(v, a - soft, a + soft), self.ramp(v, b - soft, b + soft, 1.0, 0.0))

    def spot(self, x, y, rx, ry):
        """楕円の中心で 0、縁で 1 になる距離"""
        a = self.op("DIVIDE", self.op("SUBTRACT", self.x, x), rx)
        b = self.op("DIVIDE", self.op("SUBTRACT", self.y, y), ry)
        return self.op("SQRT", self.op("ADD", self.op("MULTIPLY", a, a), self.op("MULTIPLY", b, b)))

    def done(self):
        self.L.new(self.cur, self.out)


def wear(P, m, winter):
    """屋根の色違いの板と、庭のわだち・樹皮くず。どれも材質の色だけで描く（冬の屋根は雪の板が上に載って隠れる）。"""
    for key in ("roof", "upper_roof", "shed_roof"):
        t = Tint(m[key], P)
        for name, color, amount, x0, x1, y0, y1 in ROOF_PATCHES:
            if name != key:
                continue
            f = t.op("MULTIPLY", t.inside(t.x, x0, x1, 0.02), t.inside(t.y, y0, y1, 0.02))
            if color == "rust":     # 錆は流れの向きに伸びるむら
                f = t.op("MULTIPLY", f, t.ramp(t.noise(1.5, 0.25, 3.0), 0.36, 0.58, 0.45, 1.0))
            t.blend(PATCH_COLORS[color], t.op("MULTIPLY", f, amount))
        t.done()

    t = Tint(m["gravel"], P)
    for cx, cy, r in RUTS:
        # 角を丸めた道の中心からの距離。手前は y の向き、奥は右（x の向き）へ曲がる
        qx = t.op("MAXIMUM", t.op("SUBTRACT", cx + r, t.x), 0.0)
        qy = t.op("MAXIMUM", t.op("SUBTRACT", cy, t.y), 0.0)
        d = t.op("SUBTRACT", t.op("SQRT", t.op("ADD", t.op("MULTIPLY", qx, qx), t.op("MULTIPLY", qy, qy))), r)
        d = t.op("ADD", d, t.ramp(t.noise(0.10, 0.10, 41.0, 1), 0.3, 0.7, -0.35, 0.35))
        side = t.op("ABSOLUTE", t.op("SUBTRACT", t.op("ABSOLUTE", d), RUT_GAUGE))
        f = t.op("MULTIPLY", t.ramp(side, RUT_HALF - 0.12, RUT_HALF + 0.12, 1.0, 0.0), t.ramp(t.noise(0.45, 0.45, 43.0), 0.38, 0.55, 0.55, 1.0))
        t.blend((0.40, 0.375, 0.335) if winter else (0.185, 0.150, 0.102), t.op("MULTIPLY", f, 0.80))
    if not winter:
        for i, (x, y, rx, ry) in enumerate(BARK_SPOTS):
            f = t.op("SUBTRACT", t.noise(1.7, 1.7, 51.0 + i, 2), t.op("MULTIPLY", t.spot(x, y, rx, ry), 0.22))
            t.blend((0.150, 0.082, 0.040), t.op("MULTIPLY", t.ramp(f, 0.34, 0.40), 0.80))
        x, y, rx, ry, _ = SAWDUST
        t.blend((0.56, 0.42, 0.235), t.ramp(t.op("ADD", t.spot(x, y, rx, ry), t.noise(1.1, 1.1, 61.0)), 1.45, 1.95, 0.75, 0.0))
    t.done()

    def add(key, color, **kwargs):
        m[key] = bmat("saw_b_" + key, color, P, **kwargs)

    add("iron", (0.060, 0.058, 0.058), rough=0.7, spec=0.25)
    add("sooty", (0.235, 0.218, 0.195), rough=0.85, spec=0.2, noise=(2.0, 0.12))
    add("sawdust", (0.70, 0.500, 0.250), rough=0.95, spec=0.08, noise=(2.2, 0.10), bump=(14, 0.35))
    add("chips", (0.255, 0.140, 0.068), rough=0.95, spec=0.08, noise=(2.6, 0.13), bump=(12, 0.40))
    add("bark_hi", (0.40, 0.225, 0.100), rough=0.9, spec=0.12, noise=(2.8, 0.10))
    add("stake", (0.275, 0.265, 0.240), rough=0.65, spec=0.25, noise=(1.8, 0.06))
    add("tyre", (0.030, 0.030, 0.031), rough=0.85, spec=0.15)
    add("hub", (0.26, 0.26, 0.25), rough=0.6, spec=0.3)
    add("cab_glass", (0.055, 0.085, 0.105), rough=0.15, spec=0.5)
    add("truck", (0.060, 0.175, 0.085), rough=0.5, spec=0.35, noise=(1.6, 0.04))
    add("loader", (0.62, 0.360, 0.045), rough=0.55, spec=0.3, noise=(1.6, 0.05))
    add("loader_dk", (0.36, 0.205, 0.040), rough=0.6, spec=0.28)
    add("fork", (0.56, 0.175, 0.045), rough=0.5, spec=0.35, noise=(1.6, 0.04))
    add("lamp_glass", (0.72, 0.70, 0.60), rough=0.4, spec=0.4)
    if winter:
        for key in ("sawdust", "chips"):
            snowy(m[key], P, 0.85, 0.35, 0.75, scale=0.6, bare=0.95, band=(0.44, 0.56))


def rig(P, name, x, y, turn):
    """車と重機の親。中では u = 前、v = 右手（ゲームの向き）、z = 地面からの高さ。turn は前の向き（度。0 = x、90 = y）。"""
    R = group(P, name, GROUND)
    R.location = G(u(x), u(y), GROUND)
    R.rotation_euler = (0.0, 0.0, -math.radians(turn))
    return R


def profile(R, name, points, v0, v1, material):
    """横から見た形 (u, z) を v0〜v1 の厚さで押し出す。"""
    n = len(points)
    verts = [G(a, v, b) for v in (v0, v1) for a, b in points]
    faces = [tuple(range(n)), tuple(range(n, 2 * n))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
    obj = mesh_obj(name, verts, faces, material, R)
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bm.to_mesh(obj.data)
    bm.free()
    return obj


def arm(R, name, a, b, width, v0, v1, material):
    """a から b へ渡す腕。a・b は (u, z)、width は横から見た太さ。"""
    du, dz = b[0] - a[0], b[1] - a[1]
    k = width / 2 / math.hypot(du, dz)
    n = (-dz * k, du * k)
    return profile(R, name, [(a[0] + n[0], a[1] + n[1]), (b[0] + n[0], b[1] + n[1]), (b[0] - n[0], b[1] - n[1]), (a[0] - n[0], a[1] - n[1])], v0, v1, material)


def wheel(R, m, a, v, r, width):
    s = 1 if v > 0 else -1
    cyl("wheel", a, v, r, r, width, "y", m["tyre"], verts=20, parent=R)
    cyl("wheel_hub", a, v + s * width / 2, r, r * 0.52, 0.05, "y", m["hub"], verts=14, parent=R)


def snow_top(R, a0, a1, v0, v1, z, h=0.11):
    """冬: 車と重機の上の面に雪を載せる。"""
    if SNOW:
        box("snow_top", a0 + 0.05, a1 - 0.05, v0 + 0.05, v1 - 0.05, z - 0.02, z + h, SNOW["roof"], bevel=0.03, parent=R)


def lumber_truck(P, m):
    """板の束を積んだトラック（長さ 6.8m・幅 2.3m・高さ 2.6m）。鼻のある運転台で、鉄鋼の産業の平らな荷台のトラックと同じ縮尺。"""
    R = rig(P, "lumber_truck", *TRUCK, 90)
    b = lambda name, *a, **kw: box(name, *a[:6], m[a[6]], parent=R, **kw)
    b("truck_frame", -3.25, 3.05, -0.50, 0.50, 0.52, 0.86, "iron")
    for v in (-0.88, 0.88):
        wheel(R, m, 2.35, v, 0.46, 0.30)
        wheel(R, m, -2.05, v, 0.48, 0.46)
        box("truck_fender", 1.72, 2.98, v - 0.24, v + 0.24, 0.90, 1.02, m["truck"], bevel=0.04, parent=R)
    b("truck_sill", -3.36, 1.02, -1.10, 1.10, 0.88, 0.99, "iron")
    b("truck_deck", -3.40, 1.06, -1.15, 1.15, 0.97, 1.13, "post")
    b("truck_head", 1.00, 1.12, -1.08, 1.08, 1.10, 2.10, "post")
    profile(R, "truck_cab", [(1.18, 0.62), (2.22, 0.62), (2.22, 1.62), (2.06, 2.50), (1.18, 2.50)], -1.02, 1.02, m["truck"])
    b("truck_roof", 1.12, 2.16, -1.06, 1.06, 2.48, 2.61, "truck", bevel=0.04)
    profile(R, "truck_screen", [(2.215, 1.72), (2.265, 1.72), (2.145, 2.38), (2.095, 2.38)], -0.84, 0.84, m["cab_glass"])
    for v in (-1.035, 1.035):
        b("truck_window", 1.36, 1.98, v - 0.03, v + 0.03, 1.68, 2.32, "cab_glass")
    b("truck_hood", 2.18, 3.28, -0.58, 0.58, 0.78, 1.60, "truck", bevel=0.09)
    b("truck_grille", 3.24, 3.33, -0.42, 0.42, 0.84, 1.48, "hub")
    b("truck_bumper", 3.28, 3.42, -0.98, 0.98, 0.50, 0.68, "iron")
    for v in (-0.78, 0.78):
        cyl("truck_lamp", 3.04, v, 1.16, 0.16, 0.22, "x", m["lamp_glass"], verts=14, parent=R)
    # 積み荷: 前後 2 束 × 2 段
    for level, z in enumerate((1.12, 1.76)):
        for j, (a0, a1) in enumerate(((-3.34, -1.26), (-1.16, 0.92))):
            for a in (a0 + 0.40, a1 - 0.40):
                box("truck_sticker", a - 0.09, a + 0.09, -0.96, 0.96, z - 0.01, z + 0.13, m["sticker"], parent=R)
                box("truck_strap", a - 0.075, a + 0.075, -1.03, 1.03, z + 0.14, z + 0.655, m["strap"], parent=R)
            for i in range(4):
                v = -1.0 + 0.505 * i
                box("truck_board", a0, a1, v, v + 0.485, z + 0.12, z + 0.635, m["lumber"][(i + j + 2 * level) % 3], bevel=0.015, parent=R)
    snow_top(R, 1.14, 2.14, -1.04, 1.04, 2.61)
    snow_top(R, 2.26, 3.22, -0.54, 0.54, 1.60, 0.08)
    snow_top(R, -3.32, 0.90, -0.98, 0.98, 2.41)


def forklift(P, m):
    """板の束を運ぶフォークリフト（車体 1.9m、爪の先まで 3.2m、高さ 2.4m）。"""
    R = rig(P, "forklift", *FORKLIFT, 0)
    b = lambda name, *a, **kw: box(name, *a[:6], m[a[6]], parent=R, **kw)
    m.update({"load%d" % i: m["lumber"][(2 * i) % 3] for i in range(3)})
    b("fork_body", -1.25, 0.62, -0.68, 0.68, 0.36, 1.10, "fork", bevel=0.05)
    b("fork_weight", -1.38, -0.62, -0.64, 0.64, 0.42, 1.38, "fork", bevel=0.07)
    b("fork_seat", -0.52, -0.02, -0.34, 0.34, 1.06, 1.50, "iron")
    for a in (-0.86, 0.48):
        for v in (-0.58, 0.58):
            b("fork_post", a - 0.07, a + 0.07, v - 0.07, v + 0.07, 1.05, 2.28, "iron")
    b("fork_guard", -1.00, 0.62, -0.70, 0.70, 2.26, 2.42, "fork", bevel=0.03)
    for v in (-0.40, 0.40):
        b("fork_mast", 0.74, 0.92, v - 0.10, v + 0.10, 0.12, 2.62, "steel")
        b("fork_tine", 0.86, 1.98, v - 0.08, v + 0.08, 0.50, 0.60, "steel")
    b("fork_carriage", 0.90, 1.00, -0.60, 0.60, 0.44, 1.16, "iron")
    for a, r in ((0.42, 0.36), (-0.92, 0.31)):
        for v in (-0.62, 0.62):
            wheel(R, m, a, v, r, 0.24)
    for i in range(3):
        z = 0.595 + 0.30 * i
        b("fork_load", 1.02, 2.00, -1.25 + 0.02 * i, 1.25 - 0.02 * i, z, z + 0.29, "load%d" % i)
    snow_top(R, -0.98, 0.60, -0.68, 0.68, 2.42)


def log_loader(P, m):
    """丸太をつかむ重機（履帯 3.0m・幅 2.3m・運転台の上まで 2.9m）。腕を丸太の山の上へ伸ばし、短い丸太を 1 本つかむ。"""
    R = rig(P, "log_loader", *LOADER, 180)
    b = lambda name, *a, **kw: box(name, *a[:6], m[a[6]], parent=R, **kw)
    for v in (-0.88, 0.88):
        profile(R, "loader_track", [(-1.50, 0.34), (-1.22, 0.0), (1.22, 0.0), (1.50, 0.34), (1.30, 0.74), (-1.30, 0.74)], v - 0.27, v + 0.27, m["tyre"])
        b("loader_track_frame", -0.95, 0.95, v - 0.30, v + 0.30, 0.24, 0.48, "steel")
    b("loader_base", -0.75, 0.75, -0.62, 0.62, 0.40, 0.92, "iron")
    b("loader_deck", -1.35, 1.10, -1.08, 1.08, 0.90, 1.62, "loader", bevel=0.05)
    b("loader_engine", -1.50, -0.30, -1.02, 1.02, 1.00, 2.02, "loader", bevel=0.08)
    b("loader_grille", -1.54, -1.46, -0.70, 0.70, 1.20, 1.78, "iron")
    b("loader_cab", -0.18, 1.02, -1.04, -0.06, 1.58, 2.74, "loader")
    b("loader_glass_side", -0.04, 0.88, -1.075, -1.00, 1.86, 2.58, "cab_glass")
    b("loader_glass_back", -0.215, -0.14, -0.94, -0.16, 2.08, 2.58, "cab_glass")
    b("loader_roof", -0.26, 1.10, -1.10, 0.0, 2.72, 2.86, "loader_dk", bevel=0.03)
    arm(R, "loader_boom", (0.45, 1.50), (2.15, 4.80), 0.42, 0.22, 0.58, m["loader"])
    arm(R, "loader_ram", (0.95, 1.55), (1.80, 3.50), 0.18, 0.30, 0.50, m["hub"])
    arm(R, "loader_stick", (1.92, 4.86), (4.75, 4.74), 0.36, 0.25, 0.55, m["loader_dk"])
    b("loader_hanger", 4.52, 4.74, 0.30, 0.50, 4.28, 4.72, "iron")
    for a, side in ((4.63, -1), (4.63, 1)):
        c = 0.40 + side * 0.36
        b("loader_claw", a - 0.19, a + 0.19, c - 0.09, c + 0.09, 3.52, 4.24, "iron")
    b("loader_claw_top", 4.40, 4.86, -0.06, 0.86, 4.20, 4.34, "iron")
    cyl("loader_log", 4.45, 0.40, 3.86, 0.30, 3.60, "x", m["bark_hi"], verts=18, parent=R)
    cyl("loader_log_cut", 2.65, 0.40, 3.86, 0.24, 0.05, "x", m["cut"], verts=18, parent=R)
    snow_top(R, -1.44, -0.36, -0.96, 0.96, 2.02)
    snow_top(R, -0.24, 1.08, -1.08, -0.02, 2.86)


def log_infeed(P, m):
    """丸太の投入口: 受け台の先の空きから、壁の下の口へ渡す斜めの台。上の窓（夜の灯り）には掛けない。"""
    x0, x1, wall = 15.75, 18.25, MILL[3]
    block(P, "infeed_dark", x0, x1, wall - 0.03, wall + 0.05, 0.58, 1.86, m["dark"])
    for a in (x0 - 0.20, x1):
        block(P, "infeed_jamb", a, a + 0.20, wall - 0.02, wall + 0.20, 0.56, 1.84, m["duct"])
    block(P, "infeed_lintel", x0 - 0.28, x1 + 0.28, wall - 0.02, wall + 0.42, 1.82, 1.98, m["duct"])
    for x in (16.15, 17.00, 17.85):
        obj = profile(P, "infeed_skid", [(-0.0, 0.74), (2.06, 1.08), (2.06, 1.28), (0.0, 0.94)], -0.10, 0.10, m["machine"])
        obj.location = G(u(x), u(wall + 0.02), 0.0)
        obj.rotation_euler = (0.0, 0.0, -math.radians(90))
        block(P, "infeed_leg", x - 0.08, x + 0.08, wall + 1.10, wall + 1.26, GROUND, 1.00, m["frame"])
    log(P, m, 15.95, 18.00, 22.55, 1.58, 0.34, m["bark_hi"])


def sawdust_heap(P, m):
    """ボイラー室の前に置く、燃料のおがくずの山（径 3.4m・高さ 1.3m）。"""
    cx, cy, rx, ry, h = SAWDUST

    def height(x, y):
        a, b = (x - u(cx)) / rx, (y - u(cy)) / ry
        angle = math.atan2(b, a)
        r = math.hypot(a, b) * (1 + 0.07 * math.sin(3 * angle + 0.6) + 0.04 * math.sin(5 * angle))
        return h * (1.06 - math.sqrt(r * r + 0.018)) + 0.05 * math.sin(3.1 * x) * math.sin(3.7 * y)

    obj = coal_heap(P, "sawdust_heap", height, u(cx - rx - 0.4), u(cx + rx + 0.4), u(cy - ry - 0.4), u(cy + ry + 0.4), GROUND, 0.12, m["sawdust"])
    obj.data.shade_smooth()


def log_stakes(P, m):
    """丸太の山の手前の止め杭。山ごとに 3 本。奥の杭は山に隠れ、先だけ出すと離れた点に見えるので置かない。"""
    for x0, x1, y0, count, _ in LOG_PILES:
        y1 = y0 + 1.10 * (count - 1) + 1.08
        y, top = y1 + 0.20, GROUND + 2.10
        for x in (x0 + 2.4, (x0 + x1) / 2, x1 - 2.4):
            block(P, "log_stake", x - 0.16, x + 0.16, y - 0.16, y + 0.16, GROUND, top, m["stake"])
            if SNOW:
                block(P, "snow_stake", x - 0.13, x + 0.13, y - 0.13, y + 0.13, top - 0.02, top + 0.09, SNOW["roof"])


def boiler_roof_vents(P, m):
    """ボイラー室の屋根の、逃がし管 1 本と換気の箱 1 つ。"""
    def roof_z(y):
        return 4.79 + (19.14 - y) * 0.21 / 9.28

    x, y = 40.6, 12.4
    z = roof_z(y)
    pipe_z(P, "boiler_pipe_foot", x, y, z - 0.20, z + 0.12, 0.46, m["duct_band"])
    pipe_z(P, "boiler_pipe", x, y, z, z + 1.45, 0.25, m["duct"])
    taper(P, "boiler_pipe_cap", x, y, z + 1.42, z + 1.66, 0.50, 0.12, m["vent_cap"])

    x, y = 44.6, 15.4
    z = roof_z(y)
    block(P, "boiler_vent_curb", x - 0.85, x + 0.85, y - 0.72, y + 0.72, z - 0.22, z + 0.16, m["duct_band"])
    block(P, "boiler_vent", x - 0.70, x + 0.70, y - 0.58, y + 0.58, z + 0.10, z + 0.86, m["duct"])
    block(P, "boiler_vent_slot", x - 0.52, x + 0.52, y + 0.55, y + 0.61, z + 0.36, z + 0.64, m["duct_band"])
    block(P, "boiler_vent_lid", x - 0.82, x + 0.82, y - 0.70, y + 0.70, z + 0.84, z + 0.98, m["vent_cap"], bevel=0.03)
    if SNOW:
        block(P, "snow_vent", x - 0.76, x + 0.76, y - 0.64, y + 0.64, z + 0.96, z + 1.09, SNOW["roof"], bevel=0.03)


def chimney_ladder(P, m, cx, cy, radius):
    """煙突の手前の面に付けた鉄のはしご。煙道の上から笠の下まで。輪郭に掛からないよう、画面の正面の少し左へ向ける。"""
    R = rig(P, "chimney_ladder", cx, cy, 62)
    z0, z1 = 2.30 - GROUND, 15.30 - GROUND

    def out(z):
        return radius(z + GROUND) + 0.17

    for v in (-0.30, 0.30):
        profile(R, "chimney_rail", [(out(z0) - 0.06, z0), (out(z0) + 0.06, z0), (out(z1) + 0.06, z1), (out(z1) - 0.06, z1)], v - 0.065, v + 0.065, m["ladder"])
    for i in range(14):
        z = z0 + 0.45 + (z1 - z0 - 0.75) * i / 13
        cyl("chimney_rung", out(z), 0.0, z, 0.065, 0.62, "y", m["ladder"], verts=10, parent=R)


# ---------- 裏の面（-x と -y。#1418） ----------
# 配置 0 で見えない範囲: 視線は x・y へ同じだけ進み、1m ごとに 0.82m 上がる。壁から d m 離れた高さ z の物は、z + 0.82d が軒（製材建屋 6.6m、
# ボイラー室 4.9m、上屋 4.1m）より低く、+x・+y の端から d m 以上内側なら隠れる。影は +x・-y へ、高さ 1m ごとに 0.84m ずつ伸びる。

def cap_snow(P, x0, x1, y0, y1, z, h=0.12):
    """冬: 裏の物の上の面に雪を載せる。"""
    if SNOW:
        block(P, "snow_back", x0 + 0.05, x1 - 0.05, y0 + 0.05, y1 - 0.05, z - 0.03, z + h, SNOW["roof"], bevel=0.03)


def sliding_door(P, m, side, wall, center, width, height, lit=None):
    """二枚の引き戸。上のレール、縁の枠、戸の上半分の明かり窓（lit は夜の灯り。小さい窓は点に見えるので点けない）。"""
    p, c, z0 = u(wall), u(center), GROUND
    half = width / 2
    wbox(P, side, p, c - half - 0.45, c + half + 0.45, -0.02, 0.30, z0 + height, z0 + height + 0.24, m["steel"], name="slide_rail")
    for s, d in ((-1, 0.10), (1, 0.16)):
        a0, a1 = sorted((c + s * 0.04, c + s * half))
        z1 = z0 + height
        wbox(P, side, p, a0, a1, -0.02, d, z0 + 0.06, z1, m["machine"], name="slide_leaf")
        for b0, b1 in ((a0, a0 + 0.20), (a1 - 0.20, a1)):
            wbox(P, side, p, b0, b1, 0.0, d + 0.05, z0 + 0.05, z1 - 0.01, m["duct"], name="slide_stile")
        for q in (z0 + 0.05, z0 + height * 0.46, z1 - 0.23):
            wbox(P, side, p, a0 + 0.20, a1 - 0.20, 0.0, d + 0.04, q, q + 0.20, m["duct"], name="slide_bar")
        g0 = z0 + height * 0.46 + 0.42
        outer = p + (d if side in ("+x", "+y") else -d)
        lit_window(P, lit, side, outer, (a0 + a1) / 2, g0, half - 1.05, z1 - 0.45 - g0, 1, 1,
                   m["sash"], m["mill_glass_lo"], m["mill_glass_hi"], inset=(0.12, 0.10, 0.10))


def canopy(P, m, side, wall, a0, a1, depth, z):
    """戸の上の鋼板の庇と、両端の方杖。"""
    lo, hi = wall - depth, wall + 0.02
    if side == "-y":
        block(P, "canopy", a0, a1, lo, hi, z, z + 0.16, m["duct"], bevel=0.02)
        block(P, "canopy_edge", a0 - 0.03, a1 + 0.03, lo - 0.05, lo + 0.05, z - 0.12, z + 0.18, m["trim"])
        cap_snow(P, a0, a1, lo + 0.05, hi, z + 0.16)
    else:
        block(P, "canopy", lo, hi, a0, a1, z, z + 0.16, m["duct"], bevel=0.02)
        block(P, "canopy_edge", lo - 0.05, lo + 0.05, a0 - 0.03, a1 + 0.03, z - 0.12, z + 0.18, m["trim"])
        cap_snow(P, lo + 0.05, hi, a0, a1, z + 0.16)


def mill_back(P, doors, m):
    """製材建屋の長い裏の壁（-y）。表と同じ付け柱と帯に、製品の引き戸・窓・通用口・電気盤・壁の集じん管を付ける。"""
    x0, x1, y0, _ = MILL
    for x in (5.36, 11.0, 15.0, 23.0, 27.0, 32.30):
        block(P, "back_pilaster", x - 0.28, x + 0.28, y0 - 0.14, y0 + 0.025, 0.54, 6.38, m["post"])
    block(P, "back_band", x0 + 0.03, x1 - 0.12, y0 - 0.08, y0 + 0.02, 4.86, 5.12, m["post"])
    gutter("x", u(x0 - 0.10), u(x1 - 0.20), u(y0 - 0.28), 6.38, m["trim"], P)
    for x in (11.52, 27.52):
        downpipe(P, "-y", u(y0), u(x), GROUND, 6.40, m["trim"], 0.30)

    for x in (13.2, 30.0):
        lit_window(P, "warm", "-y", u(y0), u(x), 2.20, 2.60, 2.12, 2, 2,
                   m["sash"], m["mill_glass_lo"], m["mill_glass_hi"], m["coping"])

    sliding_door(P, m, "-y", y0, 19.0, 5.4, 3.75, lit="warm_dim")
    canopy(P, m, "-y", y0, 15.7, 22.3, 1.55, 4.42)

    steel_door(doors, "-y", u(y0), u(24.75), 1.15, 2.30, m["sash"], m["door"], m["glass_hi"], hood=m["trim"], step=m["concrete"])
    work_lamp(P, u(24.75), u(y0 - 0.12), 3.35)
    block(P, "switch_box", 25.80, 26.55, y0 - 0.32, y0 + 0.02, 1.00, 2.35, m["hub"], bevel=0.03)
    block(P, "switch_label", 26.02, 26.33, y0 - 0.345, y0 - 0.30, 1.72, 2.02, m["loader"])


def wall_dust(P, m):
    """裏の壁に沿う集じん管と、削りくずを受ける箱（四本脚と漏斗）。"""
    Q = group(P, "back_dust")
    y, z, r = 6.36, 5.52, 0.27
    xa, xb = 7.90, 24.60
    pipe_x(Q, "back_duct", xa, xb, y, z, r, m["duct"], verts=24)
    for x in (11.0, 16.0, 21.0):
        pipe_x(Q, "back_duct_joint", x - 0.17, x + 0.17, y, z, r + 0.055, m["duct_band"])
        block(Q, "back_duct_bracket", x - 0.09, x + 0.09, y, 7.02, z - 0.10, z + 0.10, m["steel"])
    for x in (xa, xb):
        block(Q, "back_duct_elbow", x - 0.33, x + 0.33, y - 0.33, y + 0.33, z - 0.33, z + 0.33, m["duct"], bevel=0.10)
    pipe_y(Q, "back_duct_wall", xb, y + 0.1, 7.03, z, r, m["duct"], verts=24)
    pipe_z(Q, "back_duct_drop", xa, y, 3.85, z - 0.1, r, m["duct"], verts=24)

    bx0, bx1, by0, by1 = 6.50, 9.30, 4.50, 6.74
    cx, cy = (bx0 + bx1) / 2, (by0 + by1) / 2
    for x in (bx0 + 0.18, bx1 - 0.18):
        for yy in (by0 + 0.18, by1 - 0.18):
            block(Q, "bin_foot", x - 0.32, x + 0.32, yy - 0.30, yy + 0.30, GROUND, 0.46, m["concrete"])
            block(Q, "bin_leg", x - 0.13, x + 0.13, yy - 0.13, yy + 0.13, 0.42, 1.98, m["cyclone_column"])
    taper(Q, "bin_hopper", cx, cy, 0.86, 1.96, 0.36, 1.05, m["hopper"])
    block(Q, "bin_body", bx0, bx1, by0, by1, 1.92, 3.78, m["cyclone"], bevel=0.04)
    block(Q, "bin_belt", bx0 - 0.06, bx1 + 0.06, by0 - 0.06, by1 + 0.06, 1.86, 2.10, m["machine"])
    for x in (bx0 + 0.93, bx1 - 0.93):
        block(Q, "bin_rib", x - 0.08, x + 0.08, by0 - 0.07, by0 + 0.02, 2.08, 3.74, m["duct_band"])
    block(Q, "bin_lid", bx0 - 0.09, bx1 + 0.09, by0 - 0.09, by1 + 0.07, 3.76, 3.94, m["duct"], bevel=0.03)
    cap_snow(Q, bx0, bx1, by0, y - 0.36, 3.94)
    # 漏斗の下にこぼれた、おがくず
    small_heap(P, "bin_heap", (cx, cy - 0.15, 1.15, 0.95, 0.62), m["sawdust"])


def small_heap(P, name, place, material):
    """小さい山（中心の x・y、半径、高さ）。"""
    cx, cy, rx, ry, h = place

    def height(x, y):
        a, b = (x - u(cx)) / rx, (y - u(cy)) / ry
        angle = math.atan2(b, a)
        r = math.hypot(a, b) * (1 + 0.08 * math.sin(3 * angle + 1.9) + 0.04 * math.sin(5 * angle + 0.7))
        return h * (1.06 - math.sqrt(r * r + 0.018)) + 0.04 * h * math.sin(3.3 * x) * math.sin(3.9 * y)

    obj = coal_heap(P, name, height, u(cx - rx * 1.25), u(cx + rx * 1.25), u(cy - ry * 1.25), u(cy + ry * 1.25), GROUND, 0.12, material)
    obj.data.shade_smooth()


def mill_gable(P, m):
    """製材建屋の妻の裏（-x）。資材の引き戸と、目立て室へ上がる外階段。"""
    x0, _, y0, y1 = MILL
    for y in (7.36, 12.75, 20.40):
        block(P, "gable_pilaster", x0 - 0.14, x0 + 0.04, y - 0.28, y + 0.28, 0.54, 6.38, m["post"])
    block(P, "gable_band", x0 - 0.07, x0 + 0.02, y0 + 0.03, y1 - 0.25, 4.87, 5.11, m["post"])
    lit_window(P, "warm_dim", "-x", u(x0 + 0.02), u(14.0), 7.17, 3.65, 0.66, 3, 1, m["sash"], m["sky"], m["sky"], inset=(0.15, 0.08, 0.08))

    sliding_door(P, m, "-x", x0, 10.05, 4.0, 3.55)
    canopy(P, m, "-x", x0, 7.75, 12.35, 1.35, 4.22)
    lit_window(P, "warm", "-x", u(x0), u(18.15), 2.85, 2.60, 1.75, 2, 1,
               m["sash"], m["mill_glass_lo"], m["mill_glass_hi"], m["coping"])

    # 外階段: 手前から上がり、踊り場から 2 階の戸へ入る
    top = 3.20
    R = rig(P, "gable_stair", x0 - 0.62, 0.0, 90)     # u = 敷地の y、v = 壁の外の向き
    ya, yb = 19.30, 15.20
    slope = top / (ya - yb)
    for v in (-0.50, 0.50):
        profile(R, "stair_string", [(ya + 0.12, 0.0), (ya - 0.28, 0.0), (yb, top - 0.32), (yb, top), (ya, 0.10)], v - 0.06, v + 0.06, m["machine"])
    n = 8
    for i in range(n):
        yy = ya - (i + 0.5) * (ya - yb) / n
        z = (ya - yy) * slope
        box("stair_tread", yy - 0.20, yy + 0.20, -0.46, 0.46, z - 0.08, z + 0.05, m["duct"], parent=R)
    box("stair_landing", 13.25, yb + 0.02, -0.60, 0.60, top - 0.14, top + 0.04, m["duct"], parent=R)
    for yy in (13.42, yb - 0.14):
        box("stair_leg", yy - 0.10, yy + 0.10, 0.38, 0.58, 0.0, top - 0.12, m["machine"], parent=R)
    rail = 1.02
    profile(R, "stair_rail", [(ya, 0.10 + rail), (yb, top + rail), (yb, top + rail + 0.14), (ya, 0.24 + rail)], 0.44, 0.56, m["ladder"])
    box("landing_rail", 13.25, yb, 0.44, 0.56, top + rail, top + rail + 0.14, m["ladder"], parent=R)
    box("landing_rail_end", 13.25, 13.37, -0.56, 0.44, top + rail, top + rail + 0.13, m["ladder"], parent=R)
    for yy, z in ((ya - 0.08, 0.05), ((ya + yb) / 2, top / 2), (yb - 0.02, top), (13.31, top)):
        box("rail_post", yy - 0.06, yy + 0.06, 0.445, 0.555, z, z + rail + 0.06, m["ladder"], parent=R)
    if SNOW:
        box("snow_landing", 13.40, yb - 0.10, -0.55, 0.40, top + 0.02, top + 0.13, SNOW["roof"], bevel=0.03, parent=R)

    loft = group(P, "loft_door", GROUND + top - 0.12)
    steel_door(loft, "-x", u(x0), u(14.20), 1.10, 2.15, m["sash"], m["door"], m["glass_hi"], hood=m["trim"])


def boiler_back(P, m):
    """ボイラー室の裏（-y と -x）。窓、蒸気の管、灰の箱。"""
    x0, _, y0, _ = 38.0, 48.0, 10.0, 19.0
    for x in (38.34, 43.35):
        block(P, "boiler_back_pilaster", x - 0.26, x + 0.26, y0 - 0.14, y0 + 0.02, 0.51, 4.48, m["brick"])
    block(P, "boiler_back_band", x0 + 0.03, 47.70, y0 - 0.08, y0 + 0.02, 3.87, 4.10, m["coping"])
    window(P, m, "-y", y0, 40.85, 1.74, 2.70, 1.6, lit="warm")
    window(P, m, "-x", x0, 13.40, 1.90, 2.60, 1.5)

    x, y = 44.45, y0 - 0.34
    pipe_z(P, "steam_pipe", x, y, 0.60, 3.40, 0.19, m["duct"])
    block(P, "steam_valve", x - 0.34, x + 0.34, y - 0.30, y0 + 0.02, 0.50, 1.10, m["machine"], bevel=0.04)
    block(P, "steam_elbow", x - 0.25, x + 0.25, y - 0.25, y0 + 0.02, 3.20, 3.68, m["duct"], bevel=0.07)

    block(P, "ash_box", 38.55, 40.25, 8.05, 9.35, GROUND + 0.10, 1.28, m["steel"], bevel=0.03)
    block(P, "ash_rim", 38.48, 40.32, 7.98, 9.42, 1.18, 1.34, m["duct_band"])
    block(P, "ash_fill", 38.66, 40.14, 8.16, 9.24, 1.26, 1.42, SNOW["roof"] if SNOW else m["hub"], bevel=0.05)


def shed_back_side(P, doors, m):
    """乾燥の上屋の裏の壁（-y）。柱の筋、通風のよろい板、窓、通用口、壁際の板の束。"""
    y0 = SHED_BACK[0]
    x0, x1 = SHED_X
    for x in (27.35, 34.30, 41.30, 48.30):
        block(P, "shed_back_post", x - 0.20, x + 0.20, y0 - 0.12, y0 + 0.02, GROUND, 3.92, m["steel"])
    block(P, "shed_back_plinth", x0 + 0.02, x1 - 0.15, y0 - 0.07, y0 + 0.02, GROUND, 0.62, m["concrete"])
    block(P, "shed_back_rail", x0 + 0.02, x1 - 0.15, y0 - 0.08, y0 + 0.02, 3.50, 3.74, m["trim"])

    cx, w = 30.80, 4.20
    block(P, "louvre_back", cx - w / 2, cx + w / 2, y0 - 0.03, y0 + 0.02, 1.66, 3.26, m["dark"])
    for q in (1.62, 2.18, 2.74):
        block(P, "louvre_slat", cx - w / 2, cx + w / 2, y0 - 0.13, y0 + 0.01, q, q + 0.40, m["duct"])
    for x in (cx - w / 2, cx + w / 2):
        block(P, "louvre_frame", x - 0.10, x + 0.10, y0 - 0.16, y0 + 0.02, 1.54, 3.34, m["trim"])
    block(P, "louvre_head", cx - w / 2 - 0.12, cx + w / 2 + 0.12, y0 - 0.18, y0 + 0.02, 3.24, 3.38, m["trim"])

    window(P, m, "-y", y0, 37.80, 1.85, 3.80, 1.30, 3, 1, lit="warm_dim")
    steel_door(doors, "-y", u(y0), u(44.80), 1.15, 2.25, m["sash"], m["door"], m["glass_hi"], hood=m["trim"], step=m["concrete"])
    lumber_stack(P, m, 28.7, 25.35, 4.3, 1.35, 1, index=2)
    cap_snow(P, 28.7, 33.0, 25.35, 26.70, GROUND + 0.90)


def back_yard(P, m):
    """裏の庭に積んだ物: 板の束、短い丸太、樹皮の山。"""
    for x, y, length, layers, index in ((11.9, 1.7, 4.2, 2, 1), (21.9, 2.1, 3.9, 1, 3)):
        shipping_stack(P, m, x, y, length, 2.3, layers, index=index)
        cap_snow(P, x, x + length, y, y + 2.3, GROUND + 0.90 * layers, 0.15)

    r = 0.43
    rise = r * math.sqrt(3.0)
    for level in range(2):
        for i in range(3 - level):
            x = 1.25 + 0.88 * (i + level / 2)
            z = GROUND + r + rise * level
            a, b = 13.0 + 0.10 * ((i + level) % 2), 16.6 - 0.12 * (i % 2)
            pipe_y(P, "short_log", x, a, b, z, r, m["bark"][(i + level) % 3])
            for e in (a, b):
                pipe_y(P, "short_log_cut", x, e - 0.028, e + 0.028, z, r - 0.07, m["cut"])
    if SNOW:
        block(P, "snow_short_logs", 1.55, 2.70, 13.25, 16.35, GROUND + 2 * r + rise - 0.10, GROUND + 2 * r + rise + 0.09, SNOW["roof"], bevel=0.03)

    small_heap(P, "bark_heap", (3.1, 3.3, 2.1, 1.9, 1.55), m["chips"])


def back_sides(P, doors, m):
    """配置 1〜3 で見える裏の面の物をまとめて置く。どの配置でも同じ形にする（配置 0 では陰に入る）。"""
    mill_back(P, doors, m)
    wall_dust(P, m)
    mill_gable(P, m)
    boiler_back(P, m)
    shed_back_side(P, doors, m)
    back_yard(P, m)


def build(variant):
    if variant not in VARIANTS:
        raise ValueError(f"変種が無い: {variant}")
    variant, layout = split_layout(variant)

    P = bpy.data.objects.new("pak256_sawmill_b", None)
    bpy.context.scene.collection.objects.link(P)

    m = materials(P)
    SNOW.clear()
    if variant == "winter":
        SNOW["roof"] = snow_mat(P, "saw_b_snow", drift=True)
        m["gravel"] = bmat(
            "saw_b_snow_ground", linear_rgb(SNOW_GROUND), P,
            rough=0.9, spec=0.2, noise=(3.8, 0.03), bump=(14.0, 0.12),
        )

    wear(P, m, variant == "winter")

    # 共通の戸の部品は足元が0m。砂利の上面まで持ち上げる。
    doors = group(P, "entrances", GROUND)

    block(
        P, "gravel",
        0.0, SITE, 0.0, SITE,
        0.0, GROUND, m["gravel"],
    )

    mill(P, doors, m)
    boiler_house(P, doors, m)
    chimney(P, m)
    lamps(P)

    for pile in LOG_PILES:
        log_pile(P, m, *pile)

    drying_shed(P, m)

    for i, stack in enumerate(FRONT_STACKS):
        shipping_stack(P, m, *stack, index=6 + i)

    if SNOW:
        snow_caps(P)

    if SHOW_DUST_SYSTEM:
        dust_system(P, m)

    if SHOW_LOG_CONVEYOR:
        log_conveyor(P, m)

    if SHOW_VENTS:
        roof_vents(P, m)

    if SHOW_LADDER:
        boiler_ladder(P, m)

    sawdust_heap(P, m)
    log_stakes(P, m)
    boiler_roof_vents(P, m)
    log_infeed(P, m)
    log_loader(P, m)
    forklift(P, m)
    lumber_truck(P, m)
    back_sides(P, doors, m)

    return turn_site(P, layout)
