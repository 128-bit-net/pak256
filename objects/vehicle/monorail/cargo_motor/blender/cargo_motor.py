"""モノレールの貨物の動力車（#1114）の Blender モデル。MIT License。tools/blender/run.py が読む（docs/blender-art.md の「モデルの決まり」）。

前が運転室、後ろが機械室の短い車（length 6）。コンテナの貨車（container_wagon）を引く。変種は 8 方向（V.DIRECTIONS）。
部品（台車・材質）は ../../container_wagon/blender/parts_cargo.py。
- 会社の色1: 車体の側面と前後。戸・機械室のよろい戸の面・台車の覆いは 2 段下。車体の下の端の細い帯と屋根は灰。
- 夜の灯り: 前の端の前照灯と、後ろの端の尾灯だけ（docs/player-color.md。窓は光らせない）。灯りは腰の高さに置く（中間に入っても隣の車両に隠れる）。
- 高さは旅客の車両の屋根の機器と同じ（上端 5.0m × 1.2 = 6.0m）。連結のすき間は gap.trim_ends。
"""
import os
import sys

import gap
import vehicles as V
from common import box, cyl, player_paint
from vehicle_parts import hull

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.append(os.path.join(HERE, "..", "..", "container_wagon", "blender"))
import parts_cargo as C  # noqa: E402

CELL = 256
ORIGIN_Y = 192
VARIANTS = ("s", "w", "sw", "se", "n", "e", "ne", "nw")   # V.DIRECTIONS（dat の emptyimage の順）

REAL_LENGTH_M = 10.0
L = V.length_units(REAL_LENGTH_M) * V.M_PER_UNIT   # 描く長さ 9.9m（length 6）
HW, FLOOR = C.HW, C.FLOOR
X0, X1 = -L + C.XE, -C.XE                          # 車体の後ろ・前の面
NOSE_Z, NOSE_D = 3.12, 0.62                        # 前の窓の傾きの始まる高さと、上の端での後退
TOP = 4.50                                         # 車体の肩
ROOF_UP = 0.22                                     # 屋根の盛り上がり
BOGIE_X = 2.20                                     # 台車の中心の、車両の端からの距離
SILL = 0.26                                        # 車体の下の端の灰の帯の高さ
LAMP_Y, LAMP_Z = (0.84, 1.20), 2.62                # 灯りの y（片側）と下端
LOUVER = (-4.60, 1.60, 1.16)                       # 機械室のよろい戸: 先頭の中心の x・間隔（真横で 11px）・幅
FAN_X = (-4.38, -6.12, -7.86)                      # 屋根の放熱器の中心


def slope(z):
    """前の傾いた面の、高さ z での x。"""
    return X1 - NOSE_D * max(0.0, z - NOSE_Z) / (TOP - NOSE_Z)


def lamps(P, m, x, sgn):
    """端の面の灯（暗い囲いの中）。前の端は前照灯、後ろの端は尾灯。"""
    y0, y1 = LAMP_Y
    for s in (-1, 1):
        a, b = sorted((s * y0, s * y1))
        xa, xb = sorted((x - sgn * 0.02, x + sgn * 0.018))
        box(f"lbox{sgn}{s}", xa, xb, a - 0.08, b + 0.08, LAMP_Z - 0.08, LAMP_Z + 0.36, m["dark"], parent=P)
        xa, xb = sorted((x - sgn * 0.01, x + sgn * 0.026))
        box(f"lamp{sgn}{s}", xa, xb, a, b, LAMP_Z, LAMP_Z + 0.28, m["lamp"] if sgn > 0 else m["tail"], parent=P)


def shell(P, m):
    """車体（前の上が斜め）・下の端の灰の帯・屋根。"""
    prof = ((X1, FLOOR), (X1, NOSE_Z), (X1 - NOSE_D, TOP), (X0 + 0.16, TOP), (X0, TOP - 0.45), (X0, FLOOR))
    hull("body", [(x, y, z) for x, z in prof for y in (-HW, HW)], m["pc"], P)
    box("sillband", X0 - 0.010, X1 + 0.010, -HW - 0.010, HW + 0.010, FLOOR - 0.02, FLOOR + SILL, m["light"], parent=P)
    low = ((X1 - NOSE_D + 0.05, HW + 0.02, TOP - 0.06), (X0 + 0.14, HW + 0.02, TOP - 0.06))       # 屋根は車体の肩に 1px かぶる
    up = ((X1 - NOSE_D - 0.18, HW - 0.24, TOP + ROOF_UP), (X0 + 0.38, HW - 0.24, TOP + ROOF_UP))
    pts = low + tuple((x, y, z + 0.07) for x, y, z in low) + up
    hull("roof", [(x, s * y, z) for x, y, z in pts for s in (-1, 1)], m["roof"], P)


def front(P, m):
    """前の窓（傾いた面に沿う暗い枠の中に、ガラス 2 枚。上の端は空の映る明るい帯）。"""
    def slant(name, z0, z1, y0, y1, d0, d1, mt):
        hull(name, [(slope(z) + d, y, z) for z in (z0, z1) for d in (d0, d1) for y in (y0, y1)], mt, P)
    slant("fwin", NOSE_Z + 0.06, TOP - 0.14, -HW + 0.14, HW - 0.14, -0.05, 0.012, m["dark"])
    for s in (-1, 1):
        a, b = sorted((s * 0.08, s * (HW - 0.25)))
        slant(f"fglass{s}", NOSE_Z + 0.17, 4.06, a, b, -0.04, 0.024, m["glass"])
        slant(f"fsky{s}", 4.06, TOP - 0.25, a, b, -0.03, 0.024, m["glass_hi"])


def rear(P, m):
    """後ろの面: 機械室へ入る戸と小窓。"""
    box("rdoor", X0 - 0.012, X0 + 0.02, -0.46, 0.46, FLOOR + SILL + 0.02, 3.98, m["pc2"], parent=P)
    box("rwin", X0 - 0.020, X0 + 0.01, -0.30, 0.30, 3.16, 3.80, m["glass"], parent=P)


def sides(P, m):
    """側面: 運転室の窓と戸。"""
    for s in (-1, 1):
        def plate(name, xa, xb, za, zb, d0, d1, mt, s=s):
            C.side_box(P, f"{name}{s}", s, xa, xb, za, zb, HW, d0, d1, mt)
        plate("cwin", -1.66, -0.80, 3.20, 4.22, -0.030, 0.010, m["dark"])
        plate("cglass", -1.57, -0.89, 3.29, 4.13, -0.020, 0.018, m["glass"])
        plate("cdoor", -2.94, -1.98, FLOOR + SILL + 0.02, 4.30, -0.030, 0.012, m["pc2"])
        plate("dwin", -2.76, -2.16, 3.29, 4.13, -0.020, 0.020, m["glass"])


def louvers(P, m):
    """機械室のよろい戸 3 枚（会社の色の 2 段下の面に、太い灰の線 2 本）。"""
    for s in (-1, 1):
        def plate(name, xa, xb, za, zb, d0, d1, mt, s=s):
            C.side_box(P, f"{name}{s}", s, xa, xb, za, zb, HW, d0, d1, mt)
        for k in range(3):
            xa = LOUVER[0] - k * LOUVER[1]
            plate(f"lv{k}", xa - LOUVER[2] / 2, xa + LOUVER[2] / 2, 2.80, 4.12, -0.030, 0.012, m["pc2"])
            for j, z in enumerate((3.04, 3.60)):
                plate(f"lvb{k}{j}", xa - LOUVER[2] / 2 + 0.12, xa + LOUVER[2] / 2 - 0.12, z, z + 0.28, -0.020, 0.026, m["frame"])


def roof_gear(P, m):
    """屋根の放熱器 3 つ（低い箱の上に、暗い円の送風機）。運転室の上は空ける。"""
    z = TOP + ROOF_UP
    for k, x in enumerate(FAN_X):
        box(f"rbox{k}", x - 0.72, x + 0.72, -0.78, 0.78, z - 0.04, z + 0.20, m["equip"], bevel=0.04, parent=P)
        cyl(f"rfan{k}", x, 0.0, z + 0.205, 0.50, 0.03, "z", m["gap"], verts=24, parent=P)
        cyl(f"rhub{k}", x, 0.0, z + 0.215, 0.15, 0.04, "z", m["equip"], verts=12, parent=P)


def build(variant):
    P = C.car(variant)
    m = C.materials()
    C.channel(P, L)
    for i, x in enumerate((BOGIE_X, L - BOGIE_X)):
        C.bogie(P, m, i, -x, half=1.6)
    box("belly", -L + 3.7, -3.7, -HW + 0.05, HW - 0.05, 1.66, FLOOR + 0.02, m["gap"], parent=P)
    shell(P, m)
    front(P, m)
    rear(P, m)
    sides(P, m)
    lamps(P, m, X1, 1)
    lamps(P, m, X0, -1)
    gap.trim_ends(P, L)
    louvers(P, m)              # 間隔のそろった並びは、縮めた後に置く（真ん中をまたぐ物だけ動かず、間隔が乱れる）
    roof_gear(P, m)
    player_paint(P, {m["pc"]: 0, m["pc2"]: -2})
    return P
