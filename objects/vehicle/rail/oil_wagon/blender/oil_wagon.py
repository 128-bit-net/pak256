"""石油のタンク車（pak256_oil_wagon。標準軌・2 軸ボギー。#1087）の Blender モデル。MIT License。

tools/blender/run.py が読む（docs/blender-art.md の「モデルの決まり」）。変種は向き（V.DIRECTIONS）。積み荷は胴の中で見えないので、行は 1 つ。
- 大きさ: 長さは長物車・混載貨車と同じ 13.2m（length 8）。幅 2.4m・高さ 3.2m（ふたの上まで）を、線路の車両の倍率（幅 1.40・高さ 1.20）で描く。
- 形: 鋼の台枠の上に、両端が皿形の円筒。上の真ん中にドームと通路・手すり、両側にはしご、胴に帯 4 本、下に受け台。台車・端ばりは今の貨車の部品
  （tools/blender/wagon_parts.py）。連結のすき間（gap.trim_ends）も今の貨車と同じ。
- 会社の色: 胴の側面の広い帯（真ん中の室）だけを色1 にし、胴の両端と上は黒に近い灰のまま（油の貨車らしい色を残す。
  全部を塗ると会社の色の塊に見えるという #1012 の決まりに沿う）。曲がった面なので common.player_zone で段を画素ごとに決める。
- 灯りは無い（今の貨車と同じ）。
"""
import math

import gap
import vehicles as V
from common import G, PLAYER_UNDER, box, cyl, mat, player_zone
from road_vehicle_parts import lin
from vehicle_parts import mesh, side_y
from wagon_parts import dark_gear, gear_materials, length_m, place, running_gear

CELL = 512
ORIGIN_Y = 320
VARIANTS = ("s", "w", "sw", "se", "n", "e", "ne", "nw")

# 実物の大きさ（draw_trains.py の辞書と同じ値。HEIGHT_M は手すりの上。FLOOR_M は台枠の下面）
REAL_LENGTH_M = 13.2
WIDTH_M = 2.4
HEIGHT_M = 3.6
FLOOR_M = 0.92
BOGIE_WIDTH_M = 2.0

LEN = REAL_LENGTH_M
HW = WIDTH_M / 2
FLOOR = FLOOR_M                         # 台枠の下面
GEAR = (0.43, 0.72, 1.0, 0.85)       # 車輪の半径・横の位置・台車の半幅・軸距の半分
RY, RZ, ZC = 1.13, 1.05, 2.22        # 胴の横・縦の半径と、中心の高さ
N = 44


def shell(name, P, m, prof, ry=RY, rz=RZ, zc=ZC):
    """x の向きの回転体。prof = ((x, 半径の割合), ...)"""
    pts = [G(x, ry * q * math.cos(2 * math.pi * j / N), zc + rz * q * math.sin(2 * math.pi * j / N)) for x, q in prof for j in range(N)]
    fs = [(i * N + j, i * N + (j + 1) % N, (i + 1) * N + (j + 1) % N, (i + 1) * N + j) for i in range(len(prof) - 1) for j in range(N)]
    return mesh(name, pts, fs, m, P, smooth=range(len(fs)))


def build(variant):
    P = place("tank_wagon", variant)
    L = length_m(LEN)
    m = gear_materials("oilw")
    m.update(dark_gear("oilw"))
    m["tank"] = mat("oilw_tank", lin((74, 76, 80), 1.0), rough=0.42, spec=0.45, noise=(1.6, 0.05))
    m["band"] = mat("oilw_band", lin((128, 131, 134), 1.0), rough=0.5, metal=0.2)
    m["rail"] = mat("oilw_rail", lin((126, 129, 130), 1.0), rough=0.5)
    m["walk"] = mat("oilw_walk", lin((58, 60, 63), 1.0), rough=0.8)
    m["co"] = player_zone(mat("oilw_co", PLAYER_UNDER, rough=0.42, spec=0.45), step=4, shade=False, extra=roundness)
    running_gear(P, m, L, FLOOR, GEAR)
    # 台枠: 両側の側ばりと、端の幅の広いはり
    for s in (-1, 1):
        y0, y1 = side_y(s, HW - 0.04, -0.16, 0.0)
        box(f"sole{s}", -L + 0.06, -0.06, y0, y1, FLOOR, FLOOR + 0.27, m["sill"], parent=P)
    for tag, a, b in (("f", -0.36, -0.03), ("r", -L + 0.03, -L + 0.36)):
        box(f"head{tag}", a, b, -HW + 0.02, HW - 0.02, FLOOR - 0.02, FLOOR + 0.29, m["sill"], bevel=0.02, parent=P)
    box("deck", -L + 0.2, -0.2, -HW + 0.2, HW - 0.2, FLOOR + 0.10, FLOOR + 0.22, m["frame"], parent=P)
    # 胴（両端は暗い灰、真ん中の広い帯が会社の色）
    e = 0.62
    xs = (-e, -L + e)
    cap = lambda x, d: [(x, 0.0), (x + d * 0.05, 0.42), (x + d * 0.16, 0.74), (x + d * 0.30, 0.92), (x + d * 0.46, 1.0)]  # noqa: E731
    b0, b1 = -2.75, -L + 2.75
    shell("tankf", P, m["tank"], cap(xs[0], -1) + [(b0, 1.0)])
    shell("tankr", P, m["tank"], [(b1, 1.0)] + cap(xs[1], 1)[::-1])
    shell("tankm", P, m["co"], [(b0, 1.0), (b1, 1.0)])
    for x in (-1.35, b0, b1, -L + 1.35):
        shell(f"hoop{x:.2f}", P, m["band"], [(x + 0.075, 1.0), (x + 0.07, 1.02), (x - 0.07, 1.02), (x - 0.075, 1.0)])
    for x in (-1.7, -4.4, -L + 4.4, -L + 1.7):      # 受け台
        box(f"saddle{x:.1f}", x - 0.16, x + 0.16, -0.95, 0.95, FLOOR + 0.2, ZC - 0.62, m["sill"], parent=P)
    # ドーム・通路・手すり・はしご（真ん中。前後対称）
    c = -L / 2
    top = ZC + RZ
    cyl("dome", c, 0, top + 0.10, 0.62, 0.62, "z", m["tank"], verts=30, parent=P)
    cyl("domer", c, 0, top + 0.40, 0.66, 0.08, "z", m["band"], verts=30, parent=P)
    cyl("domet", c, 0, top + 0.47, 0.42, 0.10, "z", m["tank"], verts=24, parent=P)
    for s in (-1, 1):
        y0, y1 = sorted((s * 0.62, s * 1.02))
        box(f"walk{s}", c - 1.5, c + 1.5, y0, y1, top - 0.30, top - 0.20, m["walk"], parent=P)
        y0, y1 = sorted((s * 0.92, s * 1.05))
        box(f"hrail{s}", c - 1.5, c + 1.5, y0, y1, top + 0.30, top + 0.44, m["rail"], parent=P)
        for x in (c - 1.44, c, c + 1.44):
            box(f"hpost{s}{x:.1f}", x - 0.08, x + 0.08, y0 + 0.005, y1 - 0.005, top - 0.28, top + 0.30, m["rail"], parent=P)
        y0, y1 = side_y(s, RY, 0.02, 0.09)
        for x in (c - 0.30, c + 0.30):
            box(f"lad{s}{x:.1f}", x - 0.055, x + 0.055, y0, y1, FLOOR + 0.2, top - 0.22, m["rail"], parent=P)
        for k in range(5):
            z = FLOOR + 0.48 + 0.40 * k
            box(f"rung{s}{k}", c - 0.25, c + 0.25, y0 + 0.01, y1 - 0.01, z - 0.045, z + 0.045, m["rail"], parent=P)
    gap.trim_ends(P, L)
    return P


def roundness(N_, L_, obj, v):
    """胴の会社の色の段: 上を向く面ほど明るく（6）、横は 4、下を向く面は 2（横にした円柱を、縦に 4〜5 段に分ける）"""
    sep = N_.new("ShaderNodeSeparateXYZ")
    L_.new(obj, sep.inputs["Vector"])
    mr = N_.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value = ZC - RZ
    mr.inputs["From Max"].default_value = ZC + RZ
    mr.inputs["To Min"].default_value = -2.4
    mr.inputs["To Max"].default_value = 2.4
    L_.new(sep.outputs["Z"], mr.inputs["Value"])
    ad = N_.new("ShaderNodeMath")
    ad.operation = "ADD"
    L_.new(v, ad.inputs[0])
    L_.new(mr.outputs[0], ad.inputs[1])
    return ad.outputs[0]
