"""製材所（pak256_sawmill）の Blender モデル（#832。#790 の案 B の第 3 版。Astra が書いた物。形と色は選んだ絵のまま、置き場に合わせて部品の道だけ直した）。MIT License。

夏（変種 summer）と雪（winter）。2×2 タイルの敷地を一枚で描き、tools/blender/cells.py でタイルごとのセルに切る。
512×512 のうち上384行を使用する。

第2版からの変更
・集じん機の円錐、支持柱、基礎を見分けやすくする。
・奥の屋根の換気筒を、傘と排気口が読める形にする。
・出荷待ちの板の束に鋼製の結束帯を付ける。

配置の座標は敷地の奥の角が原点。単位は m。
共通部品に渡すときに敷地中心を原点に変換する。
夜の灯り（tools/lights.py。#975）は、製材建屋の窓と越屋根の明かり取り、ボイラー室の窓（暖色）、
上屋の柱・建屋の壁・搬入口の作業灯（白）と、上屋の灯りが当たる手前の板の束（弱い暖色）。
カメラ、光、縮尺、縮小、特別色の処理は共通の道具に任せる。
"""

import math
import os
import sys

import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(
    0,
    os.path.join(
        HERE, "..", "..", "..", "city", "town_buildings", "blender"
    ),
)

sys.path.insert(0, os.path.join(HERE, "..", "..", "blender"))
from common import box, cyl, mat
from parts import bmat, light_inside, snow_mat
from parts_industry import lit_window, work_lamp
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
VARIANTS = ("summer", "winter")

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
        zgrad=(13.6, 15.8, 1.0, 0.78),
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
        1.12, 1.12, m["coping"],
    )
    taper(
        P, "chimney_mouth", cx, cy,
        top - 0.055, top,
        0.76, 0.76, m["dark"],
    )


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
    """夜の作業灯: 乾燥の上屋の柱の上・丸太の受け渡し台を照らす建屋の壁・搬入口の上"""
    for x in (27.60, 34.30, 41.30, 48.40):
        work_lamp(P, u(x), u(SHED_FRONT + 0.30), 3.40)
    for x in (11.0, 19.0, 27.0):
        work_lamp(P, u(x), u(MILL[3] + 0.23), 5.45)
    work_lamp(P, u(MILL[1] + 0.12), u(14.0), 5.55)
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


def build(variant):
    if variant not in VARIANTS:
        raise ValueError(f"変種が無い: {variant}")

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

    return P
