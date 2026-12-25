"""モノレールのタンク車（#1174）の Blender モデル。MIT License。tools/blender/run.py が読む（docs/blender-art.md の「モデルの決まり」）。

コンテナの貨車（../../container_wagon/blender/）と同じ台車・台枠の上に、両端が皿形の円筒。原油とガソリン（同じ分類 3）を運ぶ。
長さはコンテナの貨車と同じ length 9。変種は向き。積み荷は胴の中で見えないので、行は 1 つ。
- 会社の色1: 胴の真ん中の帯（線路のタンク車と同じ。両端と上は暗い灰）・台枠・台車の覆い。灯りは置かない。
"""
import math
import os
import sys

import gap
import vehicles as V
from common import G, PLAYER_UNDER, box, cyl, mat, player_paint, player_zone
from road_vehicle_parts import lin
from vehicle_parts import mesh, side_y

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.append(os.path.join(HERE, "..", "..", "container_wagon", "blender"))
import parts_cargo as C  # noqa: E402
from container_wagon import BOGIE_X, frame  # noqa: E402

CELL = 256
ORIGIN_Y = 192
VARIANTS = ("s", "w", "sw", "se", "n", "e", "ne", "nw")

REAL_LENGTH_M = 15.0
L = V.length_units(REAL_LENGTH_M) * V.M_PER_UNIT
RY, RZ, ZC = 1.28, 1.08, 3.52      # 胴の横・縦の半径と、中心の高さ（上のドームまで描いた高さ 6m に収める）
END = 0.0                          # 胴の端の、車両の端からの距離
N = 44


def shell(name, P, m, prof):
    """x の向きの回転体。prof = ((x, 半径の割合), ...)"""
    pts = [G(x, RY * q * math.cos(2 * math.pi * j / N), ZC + RZ * q * math.sin(2 * math.pi * j / N)) for x, q in prof for j in range(N)]
    fs = [(i * N + j, i * N + (j + 1) % N, (i + 1) * N + (j + 1) % N, (i + 1) * N + j) for i in range(len(prof) - 1) for j in range(N)]
    return mesh(name, pts, fs, m, P, smooth=range(len(fs)))


def roundness(N_, L_, obj, v):
    """胴の会社の色の段: 上を向く面ほど明るい（線路のタンク車と同じ）"""
    sep = N_.new("ShaderNodeSeparateXYZ")
    L_.new(obj, sep.inputs["Vector"])
    mr = N_.new("ShaderNodeMapRange")
    for key, val in (("From Min", ZC - RZ), ("From Max", ZC + RZ), ("To Min", -2.4), ("To Max", 2.4)):
        mr.inputs[key].default_value = val
    L_.new(sep.outputs["Z"], mr.inputs["Value"])
    ad = N_.new("ShaderNodeMath")
    ad.operation = "ADD"
    L_.new(v, ad.inputs[0])
    L_.new(mr.outputs[0], ad.inputs[1])
    return ad.outputs[0]


def tank(P, m):
    cap = lambda x, d: [(x, 0.0), (x + d * 0.06, 0.45), (x + d * 0.18, 0.76), (x + d * 0.34, 0.93), (x + d * 0.52, 1.0)]  # noqa: E731
    b0, b1 = -3.9, -L + 3.9
    shell("tankf", P, m["tank"], cap(-END, -1) + [(b0, 1.0)])
    shell("tankr", P, m["tank"], [(b1, 1.0)] + cap(-L + END, 1)[::-1])
    shell("tankm", P, m["co"], [(b0, 1.0), (b1, 1.0)])
    for x in (-2.0, b0, b1, -L + 2.0):
        shell(f"hoop{x:.2f}", P, m["band"], [(x + 0.11, 1.0), (x + 0.10, 1.022), (x - 0.10, 1.022), (x - 0.11, 1.0)])
    for x in (-2.0, -5.0, -L + 5.0, -L + 2.0):      # 受け台（台枠の上）
        box(f"saddle{x:.1f}", x - 0.22, x + 0.22, -1.05, 1.05, C.DECK - 0.04, ZC - 0.62, m["sill"], parent=P)
    c, top = -L / 2, ZC + RZ
    cyl("dome", c, 0, top + 0.08, 0.66, 0.50, "z", m["tank"], verts=30, parent=P)
    cyl("domer", c, 0, top + 0.30, 0.72, 0.09, "z", m["band"], verts=30, parent=P)
    for s in (-1, 1):
        y0, y1 = sorted((s * 0.55, s * 0.98))
        box(f"walk{s}", c - 2.1, c + 2.1, y0, y1, top - 0.22, top - 0.12, m["walk"], parent=P)
        y0, y1 = side_y(s, RY, 0.02, 0.10)
        for x in (c - 0.34, c + 0.34):               # はしご
            box(f"lad{s}{x:.1f}", x - 0.07, x + 0.07, y0, y1, C.DECK - 0.02, top - 0.15, m["rail"], parent=P)


def build(variant):
    P = C.car(variant)
    m = C.materials()
    m["tank"] = mat("mt_tank", lin((96, 99, 104), 1.0), rough=0.42, spec=0.45, noise=(1.6, 0.05))
    m["band"] = mat("mt_band", lin((150, 153, 156), 1.0), rough=0.5, metal=0.2)
    m["rail"] = mat("mt_rail", lin((150, 153, 154), 1.0), rough=0.5)
    m["walk"] = mat("mt_walk", lin((60, 62, 66), 1.0), rough=0.8)
    m["sill"] = mat("mt_sill", lin((62, 60, 60), 1.0), rough=0.65, noise=(4.0, 0.08))
    m["co"] = player_zone(mat("mt_co", PLAYER_UNDER, rough=0.42, spec=0.45), step=4, shade=False, extra=roundness)
    C.channel(P, L)
    for i, x in enumerate((BOGIE_X, L - BOGIE_X)):
        C.bogie(P, m, i, -x)
    frame(P, m)
    tank(P, m)
    gap.trim_ends(P, L)
    player_paint(P, {m["pc"]: 0, m["pc2"]: -1})
    return P
