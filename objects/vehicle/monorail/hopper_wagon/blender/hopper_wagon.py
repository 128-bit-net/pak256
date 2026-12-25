"""モノレールの石炭のホッパー車（#1174）の Blender モデル。MIT License。tools/blender/run.py が読む（docs/blender-art.md の「モデルの決まり」）。

コンテナの貨車（../../container_wagon/blender/）と同じ台車・台枠の上に、上の開いた鋼のホッパー（両端が斜め）。
石炭と鉄鉱石（同じ分類 2）を運ぶ。長さはコンテナの貨車と同じ length 9。
鉄鉱石の色は産業の鉱石の山（objects/industry/steel_chain/blender/parts_steel.py の ORE。#1185）と同じ赤茶。
- 変種は "<行>_<向き>"。行は空（empty）・石炭の山（Kohle）・鉄鉱石の山（Eisenerz）。灯りは置かない。
- 会社の色1: ホッパーの壁の外の面（線路の石炭車と同じ）・台枠・台車の覆い。縁と縦の補強は暗い鋼。
"""
import os
import sys

import gap
import vehicles as V
from common import box, mat, player_paint
from road_vehicle_parts import lin, mound
from vehicle_parts import hull, side_y

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.append(os.path.join(HERE, "..", "..", "container_wagon", "blender"))
import parts_cargo as C  # noqa: E402
from container_wagon import BOGIE_X, frame  # noqa: E402

CELL = 256
ORIGIN_Y = 192
ROWS = ("empty", "Kohle", "Eisenerz")
VARIANTS = tuple(f"{r}_{d}" for r in ROWS for d in V.DIRECTIONS)

REAL_LENGTH_M = 15.0
L = V.length_units(REAL_LENGTH_M) * V.M_PER_UNIT
END = 0.0                    # ホッパーの上の端の、車両の端からの距離
SLOPE = 1.35                 # 端の壁の下が内へ入る長さ
HW = 1.38                    # ホッパーの外の半幅
Z0, Z1 = C.DECK, 4.25        # ホッパーの下の端と上の端
WALL = 0.14


def body(P, m):
    x_top = (-END, -L + END)
    x_bot = (-END - SLOPE, -L + END + SLOPE)
    for s in (-1, 1):
        ya, yb = side_y(s, HW, -WALL, 0.0)
        hull(f"side{s}", [(x, y, z) for y in (ya, yb) for x, z in
                          ((x_top[0], Z1), (x_top[1], Z1), (x_bot[0], Z0), (x_bot[1], Z0))], m["pc"], P)
        y0, y1 = side_y(s, HW, -0.20, 0.05)                                       # 上の縁
        box(f"rim{s}", x_top[1] - 0.02, x_top[0] + 0.02, y0, y1, Z1 - 0.02, Z1 + 0.16, m["rib"], bevel=0.02, parent=P)
        y0, y1 = side_y(s, HW, 0.0, 0.055)                                        # 縦の補強
        n = 5
        for i in range(n):
            x = x_bot[0] - 0.12 + (x_bot[1] - x_bot[0] + 0.24) * i / (n - 1)
            box(f"rib{s}{i}", x - 0.13, x + 0.13, y0, y1, Z0, Z1, m["rib"], parent=P)
    for k, (xt, xb, d) in enumerate(((x_top[0], x_bot[0], -1), (x_top[1], x_bot[1], 1))):    # 斜めの端の壁
        hull(f"end{k}", [(x + off, y, z) for x, z in ((xt, Z1 - 0.01), (xb, Z0 + 0.01)) for off in (d * 0.01, d * (0.01 + WALL * 1.6))
                         for y in (-HW + WALL, HW - WALL)], m["pc"], P)
        y = HW - WALL
        box(f"erim{k}", min(xt, xt + d * 0.3), max(xt, xt + d * 0.3), -y, y, Z1 - 0.03, Z1 + 0.14, m["rib"], bevel=0.02, parent=P)
    box("inside", x_bot[1] + 0.02, x_bot[0] - 0.02, -HW + WALL, HW - WALL, Z0, Z0 + 0.35, m["inside"], parent=P)


def build(variant):
    load, direction = variant.split("_")
    P = C.car(direction)
    m = C.materials()
    m["rib"] = mat("mh_rib", lin((88, 88, 92), 1.0), rough=0.65, noise=(4.0, 0.06))
    m["inside"] = mat("mh_inside", lin((66, 62, 60), 1.0), rough=0.8, noise=(6.0, 0.12))
    m["coal"] = mat("mh_coal", (0.006, 0.006, 0.007), rough=0.5, spec=0.35, noise=(30.0, 0.5), bump=(25, 0.8))   # 線路の石炭車と同じ
    m["ore"] = mat("mh_ore", (0.235, 0.075, 0.036), rough=0.95, spec=0.08, noise=(30.0, 0.45), bump=(25, 0.8))
    C.channel(P, L)
    for i, x in enumerate((BOGIE_X, L - BOGIE_X)):
        C.bogie(P, m, i, -x)
    frame(P, m)
    body(P, m)
    gap.trim_ends(P, L)
    player_paint(P, {m["pc"]: 0, m["pc2"]: -1})
    if load != "empty":      # 山は壁の内に置き、端の壁の内の面が見えない所まで伸ばす。中央をわずかに高くする
        mound("heap", -END - 0.04 - V.GAP_TRIM_M, -L + END + 0.04 + V.GAP_TRIM_M, HW - WALL - 0.01,
              Z1 - 0.6, Z1 + 0.12, Z1 + 0.76, ((-0.55, 0.45, 0.82), (0.0, 0.45, 1.0), (0.55, 0.45, 0.82)),
              m["coal" if load == "Kohle" else "ore"], P, lumps=0.07)
    return P
