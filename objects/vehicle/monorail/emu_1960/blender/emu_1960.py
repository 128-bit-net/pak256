"""跨座式モノレールの旅客車の 2 代目（1960 年。#1808）の Blender モデル。MIT License。tools/blender/run.py が読む（docs/blender-art.md の「モデルの決まり」）。

共有の部品は ../../monorail/blender/parts_monorail.py。幅・高さ・床・桁の切り欠きは 1930 年の車両と同じ。前後同形。
- 前面: 平面でも横から見ても丸い鼻。小さい窓 2 枚と、真ん中の丸い前照灯 1 つ。尾灯は後ろの端の左右。
- 会社の色: 窓のすぐ下の細い帯だけ（1 周）。帯の下は車体と同じ淡い灰（1930 年の車両は床まで塗る）。
- 側面: 小窓 7 枚の並びと、両端寄りの細い戸。屋根: 丸く高い屋根に小さい通風器 6 つ。裾: 台車の所に丸い上端の開口（中に案内の車輪）。
"""
import os
import sys
from math import cos, pi, sin

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.append(os.path.join(HERE, "..", "..", "monorail", "blender"))
import gap  # noqa: E402
import parts_monorail as K  # noqa: E402
import vehicles as V  # noqa: E402
from common import cyl  # noqa: E402

CELL = 256
ORIGIN_Y = 192
VARIANTS = ("s", "w", "sw", "se", "n", "e", "ne", "nw")   # V.DIRECTIONS

L = V.length_units(15.0) * V.M_PER_UNIT
SILL, HEAD = 3.20, 4.25                  # 会社の色の帯の上の端・前の窓の上の端
BAND_LO = 2.60                           # 会社の色の帯の下の端（約 4px の帯。縮小 1/2 でも 2px 残る）
EAVE, RISE, ROOF_N = 4.40, 0.60, 2.5     # 屋根の肩・盛り上がり・断面の指数（1930 年より丸い）
BOW, NOSE_N = 1.28, 2.2                  # 端の丸みの深さと指数
BACK = ((3.30, 0.03), (HEAD, 0.28), (EAVE, 0.36))   # 端の後退（上ほど丸く下がる）
ROOF_BACK = (0.52, 0.74, 1.02, 1.40, 2.05)          # 屋根の断面の段ごとの端の後退（端を丸い頭にする）
SKIRT_FLAT = 0.72                        # 裾の端の面を平らにする所（半幅に対する割合）
WIN = (0.90, 1.333, 7, 3.32, 4.18)        # 側窓: 幅・間隔・枚数・下端・上端
DOOR = (5.25, 0.98)                      # 戸の中心の u・幅
VENTS = (1.00, 2.90, 4.80)               # 通風器の中心の u（前後対称）
BOGIE = 4.35                             # 裾の開口の中心の u


def rows():
    out = [(K.FLOOR, K.SHW, 0.10, BOW), (BAND_LO, K.SHW, 0.0, BOW), (SILL, K.SHW, 0.0, BOW)]
    out += [(z, K.SHW, b, BOW) for z, b in BACK]
    for (z, hw), b in zip(K.superellipse(EAVE, RISE, ROOF_N, K.SHW), ROOF_BACK):
        out.append((z, hw, b, BOW * hw / K.SHW))
    return out


def pick(where, at, z):
    if where == "top" or z > EAVE:
        return "roof"
    if z < SILL:
        return "pc" if z > BAND_LO else "body"
    if where == "end" and 3.30 < z < HEAD and abs(at) < 0.82:
        return "body" if abs(at) < 0.07 else ("dark" if abs(at) > 0.72 else "glass")
    return "body"


def build(variant):
    P, m = K.car(variant), K.materials()
    sh = K.Shell(L, rows(), NOSE_N, sides=(1.25,))
    sh.build(P, m, pick)
    sh.skirt(P, m, ((0.0, 0.0), (1.5, 0.0)), flat=SKIRT_FLAT)
    for sgn in (1, -1):
        x = -sh.depth(0.0, 2.74) if sgn > 0 else -L + sh.depth(0.0, 2.74)
        cyl(f"lring{sgn}", x, 0.0, 2.74, 0.39, 0.08, "x", m["gap"], parent=P)
        sh.lamp(P, f"lamp{sgn}", sgn, [(0.24 * cos(k * pi / 6), 2.74 + 0.24 * sin(k * pi / 6)) for k in range(12)], 0.07, m["lamp_lit"] if sgn > 0 else m["lamp"])
        if sgn < 0:
            for s in (-1, 1):
                a, b = sorted((s * 0.52, s * 0.80))
                sh.lamp(P, f"tail{s}", sgn, ((a, 2.18), (b, 2.18), (b, 2.52), (a, 2.52)), 0.03, m["tail_lit"])
    gap.trim_ends(P, L)

    S = K.Side(P, m, L)
    w, pitch, n, z0, z1 = WIN
    for s in (-1, 1):
        for i in range(n):
            u = (i - (n - 1) / 2) * pitch * 0.985
            S.window(s, u - w / 2 + 0.08, u + w / 2 - 0.08, z0, z1)
        for e in (-1, 1):
            a, b = e * DOOR[0] - DOOR[1] / 2, e * DOOR[0] + DOOR[1] / 2
            S.plate("doorlo", s, a, b, K.FLOOR + 0.03, BAND_LO, -0.01, 0.018, "door_up")
            S.plate("door", s, a, b, BAND_LO, SILL, -0.01, 0.018, "door")
            S.plate("doorup", s, a, b, SILL, EAVE - 0.02, -0.01, 0.018, "door_up")
            S.plate("dwin", s, a + 0.16, b - 0.16, z0, z1, -0.005, 0.026, "glass")
            c = e * BOGIE
            S.skirt_plate("well", s, c - 1.25, c + 1.25, K.MR.FOOT_H, 1.10, 0.008, "gap")     # 台車の開口（上の角を段で丸める）
            S.skirt_plate("wellt", s, c - 0.95, c + 0.95, 1.10, 1.32, 0.008, "gap")
            for k in (-1, 1):
                v = c + k * 0.58
                S.skirt_plate("tyre", s, v - 0.36, v + 0.36, 0.36, 1.04, 0.016, "tire")
                S.skirt_plate("hub", s, v - 0.15, v + 0.15, 0.56, 0.84, 0.024, "equip")
        S.lid(s, -1.9, 1.9, 0.55, 1.45)
    for i, c in enumerate(VENTS):
        for e in (-1, 1):
            S.roof_box(f"vent{i}{e}", e * c - 0.42, e * c + 0.42, 0.44, 4.90, 5.20, "equip", 0.12, 0.12)
            S.roof_plate(f"ventcap{i}{e}", e * c - 0.20, e * c + 0.20, -0.22, 0.22, 5.20, "grille")
    return K.finish(P, m)
