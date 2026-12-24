"""百貨店（`pak256_department_store_corner`。#1052 の案 A。1932 年〜）の Blender モデル。MIT License。

淡い茶色の石張りの 5 階建て。前の角に、段々に細る八角の塔（銅の屋根、頂 44.2m）。2 つの正面の真ん中は前へ出た棟で、縦長の大窓が 3 つ並ぶ。
1 階は 4 つの面とも飾り窓と赤い布の庇が続く。入口は、塔の角・2 つの正面の真ん中・裏の 2 面に 2 か所ずつで、赤い平らな庇が付く。屋上は庭園と回転木馬。
夜は、飾り窓と入口の戸。変種は「<配置>_<季節>」（parts_large の先頭の説明）。
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import parts_large as B  # noqa: E402
from parts_large import S, Z0  # noqa: E402

VARIANTS, CELL, ORIGIN_Y, TILES = B.VARIANTS, B.FRAME, B.ORIGIN_Y, B.TILES
LO, HI, CUT = 4.2, 48.6, 9.0        # 建物の外の面と、角の塔のために欠く長さ
C = HI - CUT
ZF, H1, FH, FLOORS = 0.5, 6.2, 4.0, 4
Z2 = ZF + H1
ZT = Z2 + FLOORS * FH
ZR = ZT + 1.3                       # 屋上の庭の床
TX = HI - CUT / 2 - 0.4             # 塔の中心（x = y）
TW, TQ = CUT + 1.0, 2.6             # 塔の幅と、八角の角を落とす長さ
FRONT, REAR = 7, 9                  # 1 つの面の柱間（正面の 2 つ・裏の 2 つ）
DOORS = {"+y": (3,), "+x": (3,), "-y": (2, 6), "-x": (2, 6)}


def build(variant):
    k = B.start("department_store_corner", variant)
    k.add("tc", (0.585, 0.475, 0.345), rough=0.85, spec=0.15, noise=(2.0, 0.05), streak=(1.1, 0.10, True), grime=(0.15, 0.3, 2.5))
    k.add("tc_d", (0.43, 0.335, 0.235), rough=0.85, spec=0.15, noise=(2.0, 0.05), streak=(1.1, 0.10, True))
    # 赤い面の雪は、下の色を透かさない（透かすと桃色になる）
    k.add("red", (0.52, 0.085, 0.06), snow=1.0, lo=0.45, hi=0.70, bare=0, rough=0.6)
    k.add("yellow", (0.68, 0.47, 0.11), rough=0.6)
    k.add("blue", (0.09, 0.20, 0.38), rough=0.6)
    k.add("spire", (0.17, 0.36, 0.29), rough=0.7, noise=(1.4, 0.08), streak=(1.0, 0.10, True), snow=0.88, lo=0.16, hi=0.40)   # 急な屋根にも雪を載せる
    k.add("tileroof", (0.33, 0.20, 0.14), rough=0.9, noise=(1.5, 0.08))
    B.ground(k)
    streets(k)
    B.poly(k, "dark", plan(1.3), 0, Z2)
    B.poly(k, "g0", plan(0.8), Z2, ZT)
    B.poly(k, "rooft" if k.snowy else "tileroof", plan(0.3), ZT, ZR)
    faces = {"+y": B.Line(k, (LO, HI), (C, HI), (0, 1), (True, False)), "+x": B.Line(k, (HI, LO), (HI, C), (1, 0)),
             "-y": B.Line(k, (LO, LO), (HI, LO), (0, -1)), "-x": B.Line(k, (LO, LO), (LO, HI), (-1, 0))}
    for i, (s, f) in enumerate(faces.items()):
        walls(k, f, s, i)
        if s[0] == "+":
            pavilion(k, f)
    # 塔との取り合い
    k.box("tc", C - 1.0, C + 1.7, HI - 2.0, HI + 0.43, 0, ZT + 1.6)
    k.box("tc", HI - 2.0, HI + 0.4, C - 1.0, C + 1.7, 0, ZT + 1.57)
    k.box("wstone", C - 0.3, C + 1.9, HI - 0.5, HI + 0.6, ZT + 1.38, ZT + 2.16)
    k.box("wstone", HI - 0.5, HI + 0.57, C - 0.3, C + 1.9, ZT + 1.41, ZT + 2.13)
    corner_tower(k)
    garden(k)
    k.flush()
    return k.P


def plan(d):
    """建物の外形（塔の角を欠いた四角）を、内へ d 縮めた点の並び"""
    return [(LO + d, LO + d), (HI - d, LO + d), (HI - d, C), (C, HI - d), (LO + d, HI - d)]


def streets(k):
    """人の通る所と、道沿いの植え込み"""
    a, b, e = 2.2, S - 2.2, 0.03
    for q in ((a, 41.0, HI - 0.1, b), (HI - 0.1, b, a, 41.0), (a, HI - 0.1, a, LO + 0.1), (a, LO + 0.1, LO + 0.1, HI - 0.1)):
        B.walkway(k, *q, h=0.025)
    for q in ((18.4, 25.4, HI, S - e), (HI, S - e, 18.4, 25.4), (13.3, 19.7, e, LO), (33.1, 39.5, e, LO), (e, LO, 13.3, 19.7), (e, LO, 33.1, 39.5)):   # 入口から道まで
        B.walkway(k, *q, "path", 0.053)
    B.poly(k, "path", [(41.0, HI - 0.6), (HI - 0.6, 41.0), (S - e, 41.0), (S - e, S - e), (41.0, S - e)], 0, Z0 + 0.06)   # 塔の角
    front, rear = (((3.0, 17.2), (26.6, 38.0)), (39.6,)), (((3.6, 12.2), (23.6, 32.0), (40.6, 47.6)), (21.6,))
    B.streetside(k, {"+y": front, "+x": front, "-y": rear, "-x": rear}, 160)


def walls(k, f, s, i):
    """1 つの面: 飾り窓と布の庇・入口・柱型の間の窓・柱型の頭の並ぶ軒"""
    nb = FRONT if s[0] == "+" else REAR
    bw = f.L / nb
    B.shops(k, f, ZF, H1 - 0.9, nb, (1.5, 0.12, "tc"), 20 + i, doors=DOORS[s], awnings=(("red",), 1.1, 4.3))
    f.box("tc", 0, f.L, -1.0, 0.25, Z2 - 0.9, Z2 + 0.1)
    f.box("wstone", 0, f.L, -0.4, 0.45, Z2 - 0.35, Z2 + 0.05)
    for j in DOORS[s]:
        B.canopy(k, f, "red", "brass", (j + 0.5) * bw, bw + 0.9, 1.65, 4.3, 0.65)
    B.grid(k, f, Z2, FLOORS, FH, nb, (1.5, 0.45, "tc"), (1.25, -0.1, "tc_d"), T=0.7, seed=30 + i, mull=(0.45, 0.05, "tc"), end=1.8, shade=0.10, head=(1.7, "tc"))
    f.box("wstone", 0, f.L, -0.4, 0.75, ZT + 1.35, ZT + 1.75)
    for j in range(nb + 1):                               # 柱型の頭
        a = min(f.L - 1.0, max(1.0, j * bw))
        f.box("wstone", a - 0.6, a + 0.6, -0.3, 0.65, ZT + 0.1, ZT + 2.5)
    f.box("tc", 0, f.L, -0.45, 0.1, ZT + 1.7, ZT + 2.2)


def pavilion(k, f):
    """正面の真ん中の、前へ出た棟: 3 階ぶんの縦長の大窓 3 つと、段々の破風"""
    a, top = f.L / 2, ZT + 1.4
    f.box("tc", a - 8.4, a + 8.4, -0.5, 1.1, Z2 - 0.4, ZT + 3.4)
    f.box("wstone", a - 8.7, a + 8.7, -0.7, 1.45, ZT + 3.4, ZT + 3.9)
    f.box("tc", a - 5.4, a + 5.4, -0.4, 1.0, ZT + 3.9, ZT + 5.4)
    f.box("wstone", a - 5.7, a + 5.7, -0.6, 1.35, ZT + 5.4, ZT + 5.9)
    f.box("wstone", a - 8.7, a + 8.7, 0.2, 1.4, Z2 - 0.45, Z2 + 0.2)
    for j in (-1, 0, 1):
        q = a + j * 5.0
        f.box("tc_d", q - 1.9, q + 1.9, 1.0, 1.16, Z2 + 0.8, top + 0.3)
        f.box("g1", q - 1.6, q + 1.6, 1.1, 1.2, Z2 + 1.1, Z2 + 3 * FH)
        f.box("g2", q - 1.6, q + 1.6, 1.1, 1.2, Z2 + 3 * FH, top)
        for u in (-0.55, 0.55):
            f.box("wstone", q + u - 0.14, q + u + 0.14, 1.1, 1.36, Z2 + 1.1, top)
        for fl in (1, 2, 3):
            f.box("tc_d", q - 1.6, q + 1.6, 1.1, 1.3, Z2 + fl * FH - 0.1, Z2 + fl * FH + 0.7)
    for j in (-1.5, -0.5, 0.5, 1.5):
        q = a + j * 5.0
        f.box("tc", q - 0.42, q + 0.42, 1.0, 1.75, Z2 + 0.23, ZT + 2.6)
        f.box("wstone", q - 0.55, q + 0.55, 1.0, 1.9, ZT + 2.3, ZT + 3.0)
    f.box("wstone", a - 1.9, a + 1.9, 0.9, 1.25, ZT + 3.95, ZT + 5.3)
    f.box("copper", a - 1.4, a + 1.4, 1.2, 1.4, ZT + 4.2, ZT + 5.05)


def octa(w, q, d=0.0):
    """塔の八角（幅 w、角を q 落とす）を、外へ d 広げた点の並び"""
    a = w / 2 + d
    b = a - q - d * (2 - math.sqrt(2))
    return [(TX + x, TX + y) for x, y in ((-b, -a), (b, -a), (a, -b), (a, b), (b, a), (-b, a), (-a, b), (-a, -b))]


def octa_faces(k, w, q):
    o = octa(w, q)
    for i in range(8):
        p0, p1 = o[i], o[(i + 1) % 8]
        n = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
        yield i, B.Line(k, p0, p1, ((p1[1] - p0[1]) / n, -(p1[0] - p0[0]) / n), (False, False))


def corner_tower(k):
    """角の塔: 八角の平面で、上へ段々に細る。1 階は、角の面が入口、両隣が飾り窓"""
    def band(mt, w, q, d, z0, z1):
        B.poly(k, mt, octa(w, q, d), z0, z1)
    h = 5.4                                               # 1 階の壁の上端（ここまでは中を引っ込める）
    band("dark", TW, TQ, -1.3, 0, h)
    band("tc", TW, TQ, 0, h, ZT + 2.9)
    for i, f in octa_faces(k, TW, TQ):
        if i in (2, 3, 4):
            door = i == 3
            B.shops(k, f, ZF, h - ZF, 1, (0.7 if door else 1.0, 0.1, "tc"), 60 + i, doors=(0,) if door else (), T=0.9)
        else:
            f.box("tc", 0, f.L, -1.4, 0, 0, h)
        n = 3 if f.L > 4.5 else 2
        for j in range(n):
            a = f.L * (j + 0.5) / n
            f.box("g2", a - 0.62, a + 0.62, -0.1, 0.02, Z2 + 1.0, ZT + 1.2)
            for fl in range(1, 5):
                f.box("tc_d", a - 0.62, a + 0.62, 0, 0.12, Z2 + fl * FH - 0.2, Z2 + fl * FH + 0.75)
        for j in range(n + 1):
            a = min(f.L - 0.3, max(0.3, f.L * j / n))
            f.box("tc", a - 0.32, a + 0.32, -0.1, 0.5, Z2 + 0.17, ZT + 2.35)
    band("red", TW, TQ, 1.65, 4.3, 4.95)                  # 塔を巻く赤い庇
    band("brass", TW, TQ, 1.75, 4.5, 4.75)
    band("wstone", TW, TQ, 0.6, Z2 - 0.5, Z2 + 0.23)
    band("wstone", TW, TQ, 0.65, ZT + 2.3, ZT + 2.93)
    z = ZT + 2.9
    for w, q, hh, n in ((8.4, 2.2, 6.4, 2), (6.6, 1.8, 4.6, 1), (4.8, 1.3, 3.0, 1)):
        band("tc", w, q, 0, z, z + hh)
        for i, f in octa_faces(k, w, q):
            for j in range(n):
                a = f.L * (j + 0.5) / n
                f.box("g2", a - 0.38, a + 0.38, -0.05, 0.05, z + 0.6, z + hh - 0.5)
        band("wstone", w, q, 0.35, z + hh - 0.3, z + hh + 0.15)
        z += hh
    o, z1 = octa(5.2, 1.45), z + 3.4
    k.convex("spire", [(*p, z + 0.12) for p in o] + [(TX + (x - TX) * 0.12, TX + (y - TX) * 0.12, z1) for x, y in o],
             [tuple(range(8)), tuple(range(8, 16))] + [(i, (i + 1) % 8, 8 + (i + 1) % 8, 8 + i) for i in range(8)])
    k.rod("brass", TX, TX, z1 - 0.2, z1 + 1.2, 0.3, 0.12, 8)


def garden(k):
    """屋上の庭園: 塔屋・芝の花壇・回転木馬・噴水・つる棚・日傘・水槽"""
    B.penthouse(k, (7.0, 14.5, 7.0, 13.5), ZR, 4.2, "tc", "wstone")
    B.penthouse(k, (28.0, 33.5, 6.6, 12.0), ZR, 3.4, "tc", "wstone")
    for q in ((17.0, 26.0, 7.0, 13.0), (7.0, 13.5, 17.0, 27.0), (7.0, 13.5, 30.5, 38.5)):
        B.lawn(k, *q, ZR)
    for i, (x, y) in enumerate(((19, 9), (22, 11), (24.5, 8.6), (9, 19), (11.4, 22), (9.2, 25), (9.2, 33), (11.4, 36))):
        B.bush(k, x, y, ZR + 0.3, 1.25, 1.9, i)
    B.carousel(k, 20.5, 22.5, ZR, 4.0)
    for mt, z0, z1, r0, r1 in (("kerb", 0.0, 0.45, 3.4, 3.4), ("water", 0.4, 0.5, 2.9, 2.9), ("wstone", 0.0, 1.3, 0.8, 0.5)):
        k.rod(mt, 20.0, 36.5, ZR + z0, ZR + z1, r0, r1, n=32)
    for j in range(6):                                    # つる棚
        x = 30.0 + j * 2.4
        k.box("steelw", x, x + 0.45, 17.0, 23.0, ZR + 2.7, ZR + 3.0)
        for y in (17.6, 22.2):
            k.box("steelw", x + 0.05, x + 0.4, y, y + 0.4, ZR, ZR + 2.7)
    for y in (17.57, 22.17):
        k.box("steelw", 29.6, 42.8, y, y + 0.46, ZR + 2.45, ZR + 2.75)
    for i, (x, y) in enumerate(((29.5, 31.0), (33.6, 28.6), (32.6, 34.4), (28.5, 41.0), (33.5, 41.0))):
        B.parasol(k, x, y, ZR, ("red", "yellow", "canvas")[i % 3])
    for x in (38.5, 43.0):                                # 水槽
        k.box("steelw", x - 1.36, x + 1.36, 7.64, 10.36, ZR, ZR + 0.7)
        k.rod("mech", x, 9.0, ZR + 0.7, ZR + 3.3, 1.7, n=24)
        k.rod("alu", x, 9.0, ZR + 3.3, ZR + 3.7, 1.82, 0.3, 24)
