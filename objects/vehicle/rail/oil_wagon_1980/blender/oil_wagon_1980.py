"""標準軌の大型タンク車の案 A（#1791。1980 年）の Blender モデル。MIT License。

tools/blender/run.py が読む（docs/blender-art.md の「モデルの決まり」）。変種は向き（V.DIRECTIONS）。積み荷は胴の中で見えないので、行は 1 つ。
腹の下がった胴: 台枠を通さず、台車の間で胴が地面の近くまで太くなる（上の縁はまっすぐ）。ドームは無く、上に低い弁の箱。両端は手すりの付いた台。
前のタンク車（細い胴 1 本・ドームと通路・通しの台枠）と、広軌のタンク車（太く短い胴 2 つ）の両方と輪郭で分かれる。
会社の色1 は胴の真ん中の帯だけ。胴のほかは明るい灰。
"""
import math

import gap
import vehicles as V
from common import G, PLAYER_UNDER, box, cyl, mat, player_zone
from road_vehicle_parts import lin
from vehicle_parts import mesh, side_y
from wagon_parts import bogie, dark_gear, ends, gear_materials, length_m, place

CELL = 512
ORIGIN_Y = 320
VARIANTS = ("s", "w", "sw", "se", "n", "e", "ne", "nw")

# 実物の大きさ（HEIGHT_M は弁の箱の上、FLOOR_M は端の台の下面）
REAL_LENGTH_M = 16.5
WIDTH_M = 2.6
HEIGHT_M = 4.1
FLOOR_M = 0.95
BOGIE_WIDTH_M = 2.0
WHEEL_R, WHEEL_Y, HALF_WB = 0.43, 0.72, 0.85
BOGIE_X = 2.5             # 台車の中心の、車両の端からの位置
TOP = 3.75                # 胴の上の縁
LOW = (1.3, 0.5)          # 胴の下の縁（台車の上・真ん中）
RY = 1.24                 # 胴の横の半径
NECK = (4.1, 5.5)         # 胴が太くなる所の、車両の端からの位置
BAND = 6.2                # 会社の色の帯の端の、車両の端からの位置
N = 44


def roundness(N_, L_, obj, v):
    """胴の会社の色の段: 上を向く面ほど明るく、下を向く面ほど暗い（前のタンク車と同じ）"""
    sep = N_.new("ShaderNodeSeparateXYZ")
    L_.new(obj, sep.inputs["Vector"])
    mr = N_.new("ShaderNodeMapRange")
    for key, val in (("From Min", LOW[1]), ("From Max", TOP), ("To Min", -2.4), ("To Max", 2.4)):
        mr.inputs[key].default_value = val
    L_.new(sep.outputs["Z"], mr.inputs["Value"])
    ad = N_.new("ShaderNodeMath")
    ad.operation = "ADD"
    L_.new(v, ad.inputs[0])
    L_.new(mr.outputs[0], ad.inputs[1])
    return ad.outputs[0]


def shell(name, P, m, prof, grow=0.0):
    """x の向きの筒。prof = ((x, 横の半径, 下の z, 上の z), ...)。grow は外へ太らせる量"""
    pts = []
    for x, ry, zb, zt in prof:
        zc, rz = (zb + zt) / 2, (zt - zb) / 2
        pts += [G(x, (ry + grow) * math.cos(2 * math.pi * j / N), zc + (rz + grow) * math.sin(2 * math.pi * j / N)) for j in range(N)]
    fs = [(i * N + j, i * N + (j + 1) % N, (i + 1) * N + (j + 1) % N, (i + 1) * N + j) for i in range(len(prof) - 1) for j in range(N)]
    return mesh(name, pts, fs, m, P, smooth=range(len(fs)))


def ladder(P, m, tag, s, xc, y, z0, z1):
    """側面のはしご（縦の棒 2 本と段）"""
    for x in (xc - 0.27, xc + 0.27):
        box(f"lad{tag}{s}{x:.2f}", x - 0.07, x + 0.07, *side_y(s, y, 0.0, 0.1), z0, z1, m["rail"], parent=P)
    n = int((z1 - z0) / 0.45)
    for k in range(n):
        z = z0 + 0.3 + 0.45 * k
        box(f"rung{tag}{s}{k}", xc - 0.22, xc + 0.22, *side_y(s, y, 0.01, 0.09), z - 0.06, z + 0.06, m["rail"], parent=P)


def build(variant):
    P = place("tank_wagon_1980", variant)
    L = length_m(REAL_LENGTH_M)
    p = "oilna"
    m = gear_materials(p)
    m.update(dark_gear(p))
    m["tank"] = mat(p + "_tank", lin((168, 172, 174), 1.0), rough=0.42, spec=0.45, noise=(1.6, 0.05))
    m["band"] = mat(p + "_band", lin((92, 95, 99), 1.0), rough=0.5)
    m["rail"] = mat(p + "_rail", lin((70, 72, 75), 1.0), rough=0.5)
    m["walk"] = mat(p + "_walk", lin((58, 60, 63), 1.0), rough=0.8)
    m["co"] = player_zone(mat(p + "_co", PLAYER_UNDER, rough=0.42, spec=0.45), step=4, shade=False, extra=roundness)
    for k, xc in enumerate((-BOGIE_X, -L + BOGIE_X)):
        bogie(P, m, k, xc, HALF_WB, WHEEL_Y, WHEEL_R, BOGIE_WIDTH_M / 2, FLOOR_M)
    ends(P, m, L, 0.5, FLOOR_M - 0.05, FLOOR_M + 0.11)
    thin, fat = (RY - 0.06, LOW[0], TOP), (RY, LOW[1], TOP)
    zc, rz = (LOW[0] + TOP) / 2, (TOP - LOW[0]) / 2
    for tag, sg, x in (("f", -1, 0.0), ("r", 1, -L)):
        prof = [(x + sg * (0.75 + d), thin[0] * q, zc - rz * q, zc + rz * q) for d, q in ((0.0, 0.0), (0.03, 0.42), (0.1, 0.74), (0.2, 0.92), (0.35, 1.0))]
        for t in range(7):   # なめらかに太くなる首
            u = t / 6
            f = u * u * (3 - 2 * u)
            prof.append((x + sg * (NECK[0] + (NECK[1] - NECK[0]) * u), *(a + (b - a) * f for a, b in zip(thin, fat))))
        shell(f"tank{tag}", P, m["tank"], prof + [(x + sg * BAND, *fat)])
        for d, sec in ((NECK[0] - 0.1, thin), (BAND, fat)):
            shell(f"hoop{tag}{d:.1f}", P, m["band"], [(x + sg * (d - 0.09), *sec), (x + sg * (d + 0.09), *sec)], grow=0.03)
        # 端の台・胴を受ける台・手すり・はしご
        a, b = sorted((x + sg * 0.03, x + sg * 3.9))
        box(f"stub{tag}", a, b, -0.8, 0.8, FLOOR_M, FLOOR_M + 0.25, m["sill"], parent=P)
        a, b = sorted((x + sg * 0.03, x + sg * 1.5))
        box(f"plat{tag}", a, b, -WIDTH_M / 2 + 0.02, WIDTH_M / 2 - 0.02, FLOOR_M + 0.01, FLOOR_M + 0.27, m["sill"], parent=P)
        a, b = sorted((x + sg * (BOGIE_X - 0.5), x + sg * (BOGIE_X + 0.5)))
        box(f"saddle{tag}", a, b, -1.0, 1.0, FLOOR_M + 0.2, 1.95, m["sill"], parent=P)
        a, b = sorted((x + sg * 0.06, x + sg * 0.22))
        box(f"hrail{tag}", a, b, -WIDTH_M / 2 + 0.03, WIDTH_M / 2 - 0.03, 2.05, 2.2, m["rail"], parent=P)
        for y in (-1.19, 1.19):
            box(f"hpost{tag}{y}", a + 0.005, b - 0.005, y - 0.07, y + 0.07, FLOOR_M + 0.2, 2.06, m["rail"], parent=P)
        for s in (-1, 1):
            ladder(P, m, tag, s, x + sg * 1.95, RY - 0.05, FLOOR_M + 0.27, 3.0)
    shell("tankm", P, m["co"], [(-BAND, *fat), (-L + BAND, *fat)])
    # 上の真ん中: 低い弁の箱と、その前後の踏み板
    c = -L / 2
    box("walk", c - 1.7, c + 1.7, -0.55, 0.55, TOP - 0.1, TOP + 0.06, m["walk"], parent=P)
    cyl("valve", c, 0, TOP + 0.17, 0.46, 0.3, "z", m["band"], verts=28, parent=P)
    cyl("valvet", c, 0, TOP + 0.33, 0.38, 0.04, "z", m["tank"], verts=28, parent=P)
    box("sump", c - 0.45, c + 0.45, -0.4, 0.4, 0.28, 0.6, m["frame"], parent=P)   # 腹の下の排出弁
    gap.trim_ends(P, L)
    return P
