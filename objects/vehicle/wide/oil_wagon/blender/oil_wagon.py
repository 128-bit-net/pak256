"""広軌の石油のタンク車（pak256_wide_oil_wagon。#1771）の Blender モデル。MIT License。

tools/blender/run.py が読む（docs/blender-art.md の「モデルの決まり」）。変種は向き（V.DIRECTIONS）。積み荷は胴の中で見えないので、行は 1 つ。
標準軌のタンク車（長い胴 1 つと、真ん中のドーム・手すり）を大きくした物に見えないように、形を変える:
- 太く短い胴を前後に 2 つ載せ、それぞれの上に太いドーム。2 つのドームを、胴の間をまたぐ渡り板でつなぐ。胴の間に両側のはしご。
- 胴は受け台と 2 本の締め帯で台枠に留める。2 軸台車 2 つ・魚腹形の側ばりは広軌の混載貨車と同じ部品。
会社の色1 は胴の真ん中（締め帯の間）だけ。胴の両端・ドーム・台枠は黒に近い灰（docs/player-color.md。標準軌と同じ考え）。
外接枠は draw_wide.py の OIL_ROWS の箱と ±2px。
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

# 実物の大きさ（draw_wide.py の辞書と同じ値。HEIGHT_M はドームのふたの上、FLOOR_M は台枠の下面）
REAL_LENGTH_M = 16.5
WIDTH_M = 2.78
HEIGHT_M = 4.4
FLOOR_M = 1.0
BOGIE_WIDTH_M = 2.4
GEAR = (0.48, 0.83, 1.2, 1.0)    # 車輪の半径・横の位置・台車の半幅・軸距の半分
SILL_TOP = 1.32                  # 台枠の上
RY, RZ, ZC = 1.24, 1.22, 2.66    # 胴の横・縦の半径と、中心の高さ
TANK = (0.55, 7.6)               # 前の胴の、車両の端からの範囲
HOOP = 1.65                      # 締め帯の、胴の端からの位置
N = 44


def shell(name, P, m, prof):
    """x の向きの回転体。prof = ((x, 半径の割合), ...)"""
    pts = [G(x, RY * q * math.cos(2 * math.pi * j / N), ZC + RZ * q * math.sin(2 * math.pi * j / N)) for x, q in prof for j in range(N)]
    fs = [(i * N + j, i * N + (j + 1) % N, (i + 1) * N + (j + 1) % N, (i + 1) * N + j) for i in range(len(prof) - 1) for j in range(N)]
    return mesh(name, pts, fs, m, P, smooth=range(len(fs)))


def roundness(N_, L_, obj, v):
    """胴の会社の色の段: 上を向く面ほど明るく、下を向く面ほど暗い（標準軌のタンク車と同じ）"""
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


def tank(P, m, tag, x0, x1):
    """胴 1 つ（x0 > x1）: 皿形の両端・締め帯 2 本・受け台・ドーム"""
    def cap(x, d):
        return [(x, 0.0), (x + d * 0.04, 0.42), (x + d * 0.13, 0.74), (x + d * 0.25, 0.92), (x + d * 0.40, 1.0)]
    h0, h1 = x0 - HOOP, x1 + HOOP
    shell(f"tank{tag}f", P, m["tank"], cap(x0, -1) + [(h0, 1.0)])
    shell(f"tank{tag}r", P, m["tank"], [(h1, 1.0)] + cap(x1, 1)[::-1])
    shell(f"tank{tag}m", P, m["co"], [(h0, 1.0), (h1, 1.0)])
    for x in (h0, h1):
        shell(f"hoop{tag}{x:.2f}", P, m["band"], [(x + 0.105, 1.0), (x + 0.1, 1.02), (x - 0.1, 1.02), (x - 0.105, 1.0)])
        box(f"saddle{tag}{x:.2f}", x - 0.25, x + 0.25, -1.1, 1.1, SILL_TOP - 0.03, ZC - 0.62, m["sill"], parent=P)
    c = (x0 + x1) / 2
    top = ZC + RZ
    cyl(f"dome{tag}", c, 0, (top - 0.2 + HEIGHT_M - 0.16) / 2, 0.78, HEIGHT_M - 0.16 - top + 0.2, "z", m["tank"], verts=32, parent=P)
    cyl(f"domer{tag}", c, 0, HEIGHT_M - 0.15, 0.84, 0.15, "z", m["band"], verts=32, parent=P)
    cyl(f"domet{tag}", c, 0, HEIGHT_M - 0.06, 0.5, 0.12, "z", m["tank"], verts=24, parent=P)
    return c


def build(variant):
    P = place("wide_tank_wagon", variant)
    L = length_m(REAL_LENGTH_M)
    hw = WIDTH_M / 2
    m = gear_materials("woilw")
    m.update(dark_gear("woilw"))
    m["tank"] = mat("woilw_tank", lin((74, 76, 80), 1.0), rough=0.42, spec=0.45, noise=(1.6, 0.05))
    m["band"] = mat("woilw_band", lin((128, 131, 134), 1.0), rough=0.5, metal=0.2)
    m["rail"] = mat("woilw_rail", lin((126, 129, 130), 1.0), rough=0.5)
    m["walk"] = mat("woilw_walk", lin((122, 96, 66), 1.0), rough=0.85)
    m["co"] = player_zone(mat("woilw_co", PLAYER_UNDER, rough=0.42, spec=0.45), step=4, shade=False, extra=roundness)
    running_gear(P, m, L, FLOOR_M, GEAR)
    # 台枠: 両側の側ばり・両端の幅の広いはり・床
    for s in (-1, 1):
        box(f"sole{s}", -L + 0.06, -0.06, *side_y(s, hw - 0.04, -0.2, 0.0), FLOOR_M, SILL_TOP, m["sill"], parent=P)
    for tag, a, b in (("f", -0.4, -0.03), ("r", -L + 0.03, -L + 0.4)):
        box(f"head{tag}", a, b, -hw + 0.01, hw - 0.01, FLOOR_M - 0.01, SILL_TOP + 0.02, m["sill"], bevel=0.02, parent=P)
    box("deck", -L + 0.2, -0.2, -hw + 0.2, hw - 0.2, FLOOR_M + 0.1, SILL_TOP - 0.06, m["frame"], parent=P)
    c0 = tank(P, m, "a", -TANK[0], -TANK[1])
    c1 = tank(P, m, "b", -L + TANK[1], -L + TANK[0])
    # ドームをつなぐ渡り板と、胴の間のはしご
    top = ZC + RZ
    c = -L / 2
    box("walk", c1 + 0.8, c0 - 0.8, -0.34, 0.34, top + 0.06, top + 0.2, m["walk"], parent=P)
    for s in (-1, 1):
        for x in (c - 0.3, c + 0.3):
            box(f"lad{s}{x:.2f}", x - 0.075, x + 0.075, *side_y(s, 1.0, 0.0, 0.12), SILL_TOP - 0.05, top + 0.05, m["rail"], parent=P)
        for k in range(5):
            z = SILL_TOP + 0.3 + 0.48 * k
            box(f"rung{s}{k}", c - 0.25, c + 0.25, *side_y(s, 1.0, 0.01, 0.11), z - 0.07, z + 0.07, m["rail"], parent=P)
    box("ladtop", c - 0.375, c + 0.375, -1.12, 1.12, top - 0.02, top + 0.1, m["walk"], parent=P)
    gap.trim_ends(P, L)
    return P
