"""跨座式モノレールの無人運転の旅客車（2015 年。#1808）の Blender モデル。MIT License。tools/blender/run.py が読む（docs/blender-art.md の「モデルの決まり」）。

共有の部品は ../../monorail/blender/parts_monorail.py。幅・高さ・床・桁の切り欠きは 1930 年の車両と同じ。前後同形。
- 前面: 運転台が無い。床の近くから屋根の縁まで、側面へ回り込む丸い大きなガラス（展望の窓）。灯りは角に沿う細い線。
- 側面: 背の高い連続窓と、下まで透ける戸。屋根: 冷房の箱は全長の平らな覆いの中。裾: 蓋の無い滑らかな面。
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.append(os.path.join(HERE, "..", "..", "monorail", "blender"))
import gap  # noqa: E402
import parts_monorail as K  # noqa: E402
import vehicles as V  # noqa: E402

CELL = 256
ORIGIN_Y = 192
VARIANTS = ("s", "w", "sw", "se", "n", "e", "ne", "nw")   # V.DIRECTIONS

L = V.length_units(15.0) * V.M_PER_UNIT
SILL = 2.86                              # 会社の色の面の上の端 = ガラスの下端
HEAD = 4.58                              # ガラスの上端
BOW, NOSE_N = 1.05, 2.7
WRAP = 1.75                              # 前のガラスが側面へ回り込む所（端からの距離）
WINDOWS = ((-5.45, -4.35), (-2.45, -0.12), (0.12, 2.45), (4.35, 5.45))
DOOR = (3.40, 1.60)
COVER = (5.55, 1.20, 5.17)               # 屋根の覆い: 半分の長さ・半幅・上端
BOTTOM = ((0.0, 0.30), (0.70, 0.0), (1.9, 0.0))


def rows():
    out = [(K.FLOOR, K.SHW, 0.12, BOW), (2.35, K.SHW, 0.0, BOW), (SILL, K.SHW, 0.0, BOW), (3.45, K.SHW, 0.04, BOW)]
    out += [(3.95, K.SHW, 0.14, BOW), (4.30, K.SHW, 0.28, BOW), (HEAD, K.SHW, 0.46, BOW)]
    for (z, hw), b in zip(K.superellipse(HEAD, 0.42, 2.8, K.SHW), (0.60, 0.76, 0.94, 1.15, 1.40)):
        out.append((z, hw, b, BOW * hw / K.SHW))
    return out


def pick(where, at, z):
    if where == "top" or z > HEAD:
        return "roof"
    if z < SILL:
        return "pc"
    if where == "end" or at < WRAP:
        return "glass_hi" if z > 4.30 else "glass"
    return "dark"


def build(variant):
    P, m = K.car(variant), K.materials()
    sh = K.Shell(L, rows(), NOSE_N, sides=(WRAP,))
    sh.build(P, m, pick)
    sh.skirt(P, m, BOTTOM)
    for sgn in (1, -1):
        for s in (-1, 1):
            a, b = sorted((s * 0.46, s * 0.96))                                  # 丸い端の内寄り（平らな灯りが輪郭から出ない）
            sh.lamp(P, f"lamp{sgn}{s}", sgn, ((a, 2.42), (b, 2.42), (b, 2.70), (a, 2.70)), 0.012, m["lamp_lit"] if sgn > 0 else m["tail_lit"])
    gap.trim_ends(P, L)

    S = K.Side(P, m, L)
    for s in (-1, 1):
        for a, b in WINDOWS:
            S.window(s, a, b, SILL + 0.10, HEAD - 0.10, frame=0)
        for e in (-1, 1):
            c, h = e * DOOR[0], DOOR[1] / 2
            S.plate("door", s, c - h, c + h, K.FLOOR + 0.03, HEAD, -0.01, 0.016, "door_up")
            for k in (-1, 1):                                                       # 下まで透ける両開きの戸
                a, b = sorted((c + k * 0.06, c + k * (h - 0.14)))
                S.plate("dwin", s, a, b, 2.30, HEAD - 0.14, -0.005, 0.024, "glass")
            S.skirt_plate("joint", s, e * 2.3 - 0.07, e * 2.3 + 0.07, K.MR.FOOT_H, K.FLOOR - 0.02, 0.006, "gap")
    u, hw, top = COVER
    S.roof_box("cover", -u, u, hw, 4.90, top, "roof", 0.70, 0.16)
    for i, c in enumerate((-3.1, 0.0, 3.1)):
        S.roof_plate(f"slot{i}", c - 1.15, c + 1.15, -0.34, 0.34, top, "equip")      # 覆いと同じ面の送風口
    return K.finish(P, m)
