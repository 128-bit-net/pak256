"""跨座式モノレールの旅客車の 3 代目（1985 年。#1808）の Blender モデル。MIT License。tools/blender/run.py が読む（docs/blender-art.md の「モデルの決まり」）。

共有の部品は ../../monorail/blender/parts_monorail.py。幅・高さ・床・桁の切り欠きは 1930 年の車両と同じ。前後同形。
- 前面: 平らな面が腰から上で斜めに倒れ、大きな一枚窓。角は立てる。灯りは横長の四角。
- 側面: 端から端まで続く暗い窓の帯（戸の窓も帯の中）。屋根: 角を落とした平らな屋根に、低く長い冷房の箱 1 つ。裾: 台車の間を斜めに切り上げる。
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
SILL = 3.10                              # 会社の色の面の上の端
GLASS = (3.00, 4.56)                     # 前の窓の下端・上端
EAVE = 4.66
SLANT = 0.95                             # 前の窓の上の端での後退
BOW, NOSE_N = 0.16, 7.0
BAND = (3.18, 4.34)                      # 側面の窓の帯の下端・上端
BAND_U = 6.25                            # 帯の端の u
WINDOWS = ((-6.10, -4.55), (-2.40, -0.90), (-0.73, 0.73), (0.90, 2.40), (4.55, 6.10))
DOOR = (3.47, 1.56)                      # 戸の中心の u・幅（両開き）
AC = (4.70, 0.86, 5.20)                  # 冷房の箱: 半分の長さ・半幅・上端
CUT = ((0.0, 0.0), (4.55, 0.0), (5.25, 0.80), (7.0, 0.80))   # 裾の下端（端からの距離, 高さ）


def rows():
    def back(z):
        return SLANT * (z - GLASS[0]) / (GLASS[1] - GLASS[0])
    out = [(K.FLOOR, K.SHW, 0.14, BOW), (2.40, K.SHW, 0.0, BOW), (GLASS[0], K.SHW, 0.0, BOW), (SILL, K.SHW, back(SILL), BOW)]
    out += [(4.20, K.SHW, back(4.20), BOW), (GLASS[1], K.SHW, SLANT, BOW), (EAVE, K.SHW, SLANT + 0.06, BOW)]
    out += [(4.86, K.SHW - 0.10, SLANT + 0.20, BOW), (4.98, K.SHW - 0.38, SLANT + 0.42, BOW)]
    return out


def pick(where, at, z):
    if where == "top" or z > EAVE:
        return "roof"
    if where == "end" and GLASS[0] < z < GLASS[1]:
        if abs(at) > 0.955:
            return "body" if z > SILL else "pc"
        return "dark" if abs(at) > 0.90 else ("glass_hi" if z > 4.20 else "glass")
    return "pc" if z < SILL else "body"


def build(variant):
    P, m = K.car(variant), K.materials()
    sh = K.Shell(L, rows(), NOSE_N, sides=(1.6,))
    sh.build(P, m, pick)
    sh.skirt(P, m, CUT)
    for sgn in (1, -1):
        for s in (-1, 1):
            a, b = sorted((s * 0.66, s * 1.34))
            sh.panel(P, f"lbox{sgn}{s}", sgn, a, b, 2.46, 2.86, 0.012, m["dark"])
            a, b = sorted((s * 0.74, s * 1.26))
            sh.lamp(P, f"lamp{sgn}{s}", sgn, ((a, 2.53), (b, 2.53), (b, 2.79), (a, 2.79)), 0.022, m["lamp_lit"] if sgn > 0 else m["lamp"])
            if sgn < 0:
                sh.lamp(P, f"tail{s}", sgn, ((a, 2.12), (b, 2.12), (b, 2.40), (a, 2.40)), 0.022, m["tail_lit"])
    gap.trim_ends(P, L)

    S = K.Side(P, m, L)
    for s in (-1, 1):
        S.plate("band", s, -BAND_U, BAND_U, *BAND, -0.03, 0.006, "dark")
        for a, b in WINDOWS:
            S.window(s, a, b, BAND[0] + 0.10, BAND[1] - 0.08, frame=0)
        for e in (-1, 1):
            c, h = e * DOOR[0], DOOR[1] / 2
            S.plate("door", s, c - h, c + h, K.FLOOR + 0.03, BAND[0], -0.01, 0.018, "door")
            for k in (-1, 1):
                S.plate("post", s, c + k * h - 0.08, c + k * h + 0.08, BAND[0], BAND[1] + 0.16, -0.01, 0.020, "door_up")   # 戸の縁
            S.plate("dtop", s, c - h + 0.08, c + h - 0.08, BAND[1], BAND[1] + 0.16, -0.01, 0.020, "door_up")
            S.plate("dwin", s, c - h + 0.16, c + h - 0.16, BAND[0] + 0.02, BAND[1] - 0.06, -0.01, 0.014, "glass")
            S.lid(s, *sorted((e * 3.1, e * 5.9)), 0.50, 1.50)
        S.skirt_plate("line", s, -2.0, 2.0, 1.36, 1.52, 0.008, "gap")          # 切り上げた裾の継ぎ目
    u, hw, top = AC
    S.roof_box("ac", -u, u, hw, 4.94, top, "equip", 0.35, 0.10)
    for i in range(4):
        c = (i - 1.5) * 2.1
        S.roof_plate(f"fan{i}", c - 0.72, c + 0.72, -0.52, 0.52, top, "grille")
    return K.finish(P, m)
