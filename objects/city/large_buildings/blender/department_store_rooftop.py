"""百貨店（`pak256_department_store_rooftop`。#1052 の案 B。1956 年〜）の Blender モデル。MIT License。

白いタイルの壁と横に連なる窓の 5 階建て。前の角は丸く、屋上は遊園地（観覧車・回転木馬。動かない）、奥に 3 階ぶん高い棟と赤い昇降機の塔。
1 階は 4 つの面とも飾り窓が続き、通りの庇がぐるりと回る。入口は、面ごとに赤い庇、角は丸い面の真ん中。
夜は、飾り窓と入口の戸。変種は「<配置>_<季節>」（parts_large の先頭の説明）。
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import parts_large as B  # noqa: E402
from parts_large import H, S  # noqa: E402

VARIANTS, CELL, ORIGIN_Y, TILES = B.VARIANTS, B.FRAME, B.ORIGIN_Y, B.TILES
PI = math.pi
LO, HI, R = 4.2, 48.6, 11.0         # 建物の外の面と、丸い角の半径
C = HI - R                          # 丸い角の中心
ZF, H1, FH, FLOORS = 0.45, 5.0, 3.9, 4
Z2 = ZF + H1
ZT = Z2 + FLOORS * FH
ZR = ZT + 0.7                       # 屋上の遊園地の床
BACK = (LO, 40.0, LO, 16.5)         # 奥の高い棟
ZB = ZR + 3 * FH
LIFT = (30.5, 38.5, 5.2, 13.5)      # 昇降機の塔
BAYS = (8, 8, 4, 11, 11)            # 1 階の柱間（正面・右・丸い角・裏・左）
DOORS = ((3, 4), (3, 4), (1, 2), (5, 6), (3, 4))
STAIRS = (4.4, 24.0, None, 40.2, 27.6)   # 赤い階段室の位置（面に沿った長さ）


def build(variant):
    k = B.start("department_store_rooftop", variant)
    k.add("tile", (0.70, 0.67, 0.585), rough=0.6, spec=0.25, noise=(1.6, 0.03), streak=(1.0, 0.08, True), grime=(0.12, 0.3, 2.0))
    # 赤い面（rust・red）の雪は、下の色を透かさない（透かすと桃色になる）
    k.add("rust", (0.50, 0.150, 0.075), snow=1.0, bare=0, rough=0.65, spec=0.2, noise=(1.6, 0.04), streak=(1.0, 0.06, True))
    k.add("gblock", (0.33, 0.47, 0.52), rough=0.35, spec=0.35, noise=(1.2, 0.05))
    k.add("red", (0.52, 0.085, 0.06), snow=1.0, lo=0.45, hi=0.70, bare=0, rough=0.6)
    k.add("yellow", (0.68, 0.47, 0.11), rough=0.6)
    k.add("blue", (0.09, 0.20, 0.38), rough=0.6)
    B.ground(k)
    streets(k)
    B.poly(k, "dark", plan(2.0), 0, Z2)
    B.poly(k, "g0", plan(0.5), Z2, ZT)
    faces = [B.Line(k, (LO, HI), (C, HI), (0, 1), (True, False)), B.Line(k, (HI, LO), (HI, C), (1, 0)), B.Arc(k, C, C, R, 0, PI / 2),
             B.Line(k, (LO, LO), (HI, LO), (0, -1)), B.Line(k, (LO, LO), (LO, HI), (-1, 0))]
    for i, f in enumerate(faces):
        walls(k, f, i)
    B.poly(k, "rooft", plan(0.2), ZT, ZR)
    back(k)
    park(k)
    k.flush()
    return k.P


def plan(d, n=14):
    """建物の外形（前の角が丸い四角）を、内へ d 縮めた点の並び"""
    return ([(LO + d, LO + d), (HI - d, LO + d)] + [(C + (R - d) * math.cos(PI / 2 * i / n), C + (R - d) * math.sin(PI / 2 * i / n)) for i in range(n + 1)]
            + [(LO + d, HI - d)])


def streets(k):
    """人の通る所と、道沿いの植え込み"""
    a, b = 2.2, S - 2.2
    for q in ((a, b, a, LO + 0.1), (a, b, HI - 0.1, b), (a, LO + 0.1, LO + 0.1, HI - 0.1), (HI - 0.1, b, LO + 0.1, HI - 0.1), (C, HI - 0.1, C, HI - 0.1)):
        B.walkway(k, *q, h=0.025)
    e = 0.03                                              # 入口から道まで
    for x0, x1, y0, y1 in ((16.4, 25.6, HI, S - e), (HI, S - e, 16.4, 25.6), (23.6, 33.4, e, LO), (e, LO, 15.6, 25.2)):
        B.walkway(k, x0, x1, y0, y1, "path", 0.053)
    B.walkway(k, C + 5.4, S - e, HI + 0.3, S - e, "path", 0.053)
    B.walkway(k, HI + 0.3, S - e, C + 5.4, HI + 0.3, "path", 0.053)
    beds = {"+y": (((3.0, 14.8), (27.4, 41.6)), ()), "+x": (((3.0, 14.8), (27.4, 41.6)), ()),
            "-y": (((3.6, 14.4), (35.2, 47.6)), (18.4, 21.4)), "-x": (((3.6, 14.0), (32.0, 47.6)), (28.6,))}
    B.streetside(k, beds, 130)


def walls(k, f, i):
    """1 つの面: 飾り窓・入口・通りの庇・連なる窓・赤い階段室"""
    nb = BAYS[i]
    B.shops(k, f, ZF, H1 - 1.0, nb, (0.8, 0.0, "tile"), 40 + i, T=1.2, doors=DOORS[i])
    f.box("tile", 0, f.L, -1.8, 0.0, Z2 - 1.0, Z2)
    f.box("rust", 0, f.L, -0.1, 0.12, Z2 - 0.8, Z2 - 0.15)
    f.box("white", 0, f.L, -1.0, 1.1, Z2 - 1.15, Z2 - 0.85)
    bw = f.L / nb
    B.canopy(k, f, "rust", "white", (DOORS[i][0] + 1) * bw, 2 * bw + 0.6, 1.6, Z2 - 1.2, 0.7)
    B.grid(k, f, Z2, FLOORS, FH, 5 if i == 2 else nb, (0.34, 0.0, "steelw"), (2.0, 0.12, "tile"), T=0.35, seed=50 + i, end=0.5 if i == 2 else 1.6,
           endmt="tile", shade=0.2, sill=0.14, head=(1.7, "tile"))
    f.box("steelw", 0, f.L, -0.6, 0.35, ZT + 1.6, ZT + 1.85)
    if STAIRS[i] is None:
        return
    q, top = STAIRS[i], ZT + 6.2                          # 階段室: ガラスブロックの縦の帯と、屋上より高い赤い壁（色の四角の看板）
    f.box("rust", q - 3.4, q + 3.4, -3.0, 0.9, Z2 - 0.7, top)
    f.box("steelw", q - 3.6, q + 3.6, -3.2, 1.1, top, top + 0.4)
    f.box("gblock", q - 2.4, q - 0.5, 0.8, 1.0, Z2 + 0.6, ZT + 5.0)
    for j in range(9):
        z = Z2 + 0.6 + j * (ZT + 4.4 - Z2) / 8
        f.box("steelw", q - 2.55, q - 0.35, 0.8, 1.12, z - 0.17, z + 0.17)
    for j, c in enumerate(("white", "yellow", "white", "teal", "white")):
        z = Z2 + 1.4 + j * 3.9
        f.box(c, q + 0.4, q + 2.7, 0.8, 1.15, z, z + 2.9)


def back(k):
    """奥の高い棟（事務所と催し場）と、丸い印の付いた昇降機の塔"""
    B.core(k, "g0", BACK, ZR, ZB)
    for i, (s, f) in enumerate(B.rect_faces(k, BACK).items()):
        B.grid(k, f, ZR, 3, FH, 9 if s[1] == "y" else 3, (0.34, 0.0, "steelw"), (2.0, 0.12, "tile"), T=0.35, seed=60 + i, end=1.6, endmt="tile",
               shade=0.2, sill=0.14, head=(1.5, "tile"))
        a = f.L / 2 if s == "+x" else 6.0                 # 屋上へ出る戸
        if s in ("+x", "+y"):
            f.box("steelw", a - 1.5, a + 1.5, -0.5, 0.2, ZR, ZR + 2.7)
            f.box("g1", a - 1.2, a + 1.2, 0.0, 0.26, ZR, ZR + 2.4)
            f.box("rust", a - 1.9, a + 1.9, 0.0, 1.3, ZR + 2.7, ZR + 3.0)
    z = ZB + 1.2
    B.roof(k, BACK, z, 0.8, "tile")
    k.box("rust", *LIFT, ZB + 0.5, ZB + 7.4)
    k.box("white", *H.grow(LIFT, 0.2), ZB + 7.4, ZB + 7.8)
    k.box("rooft", *H.grow(LIFT, -0.2), ZB + 7.78, ZB + 7.84)
    for s in H.SIDES:
        p, a0, a1 = H.face(LIFT, s)
        for mt, r, d in (("white", 2.35, 0.14), ("yellow", 1.35, 0.22)):
            k.prism(mt, s, p, [((a0 + a1) / 2 + r * math.cos(PI * i / 14), ZB + 4.3 + r * math.sin(PI * i / 14)) for i in range(28)], -0.05, d)
    H.hvac(k, 7.0, 13.0, 7.0, 10.5, z, z + 2.2, 3)
    k.cap(7.0, 13.0, 7.0, 10.5, z + 2.2, 0.12)
    for x in (17.6, 22.4):
        B.cooling(k, x, 9.0, z)


def park(k):
    """屋上の遊園地"""
    ferris(k, 15.5, 27.0, ZR, 6.2)
    carousel(k, 32.5, 24.5, ZR, 4.0)
    for i, (x0, x1, y0, y1) in enumerate(((8.4, 24.0, 40.8, 45.0), (42.6, 46.4, 8.6, 19.4))):
        B.lawn(k, x0, x1, y0, y1, ZR)
        n = 7
        for j in range(n):                                # 芝の縁の生け垣
            t = (j + 0.5) / n
            x, y = (x0 + 0.8 + (x1 - x0 - 1.6) * t, y0 + 1.4) if i == 0 else (x0 + 1.4, y0 + 0.8 + (y1 - y0 - 1.6) * t)
            B.bush(k, x, y, ZR + 0.3, 1.0, 1.1, 30 * i + j)
    for i, (x, y) in enumerate(((29.0, 41.6), (33.0, 43.6), (37.0, 40.6), (41.0, 37.0), (39.0, 32.0), (43.4, 32.6))):
        parasol(k, x, y, ZR, ("red", "yellow", "teal")[i % 3])
    k.box("yellow", 23.0, 27.6, 34.0, 37.4, ZR, ZR + 2.5)   # 売店
    k.box("red", 22.6, 28.0, 33.6, 37.9, ZR + 2.5, ZR + 2.85)
    for s, p, a0, a1 in (("+y", 37.4, 23.6, 27.0), ("+x", 27.6, 34.6, 36.8), ("-y", 34.0, 23.6, 27.0), ("-x", 23.0, 34.6, 36.8)):
        k.wall("dark", s, p, a0, a1, -0.05, 0.06, ZR + 1.0, ZR + 2.1)


def ferris(k, x, y, z, r, n=10):
    """観覧車（輪は x-z の面）: 輪・車軸・A 形の脚・色のかご"""
    zc, m = z + r + 1.9, 40

    def rim(a, s):
        return (x + r * math.cos(a), y + s, zc + r * math.sin(a))
    for s in (-0.75, 0.75):
        for i in range(m):
            k.bar("steelw", rim(2 * PI * i / m, s), rim(2 * PI * (i + 1) / m, s), 0.26, 0.34)
    for i in range(n):
        q = rim(2 * PI * (i + 0.5) / n, 0)
        k.bar("steelw", (x, y, zc), q, 0.22, 0.22)
        c = ("red", "yellow", "teal", "orange", "blue")[i % 5]
        for mt, w, d, z0, z1 in ((c, 0.72, 0.70, -1.5, -0.72), ("white", 0.62, 0.60, -0.72, -0.35), (c, 0.80, 0.78, -0.35, -0.1)):
            k.box(mt, q[0] - w, q[0] + w, y - d, y + d, q[2] + z0, q[2] + z1)
    for s in (-1.25, 1.25):
        for e in (-1, 1):
            k.bar("alu", (x + e * r * 0.55, y + s, z), (x, y + s, zc), 0.36, 0.36)
    k.bar("red", (x, y - 1.45, zc), (x, y + 1.45, zc), 0.9, 0.9)
    k.box("mech", x - r * 0.7, x + r * 0.7, y - 1.9, y + 1.9, z, z + 0.3)


def carousel(k, x, y, z, r):
    """回転木馬: 台・色の馬・縞のとんがり屋根"""
    k.rod("red", x, y, z, z + 0.4, r, n=24)
    k.rod("canvas", x, y, z + 0.4, z + 2.7, 0.8, n=12)
    for i in range(8):
        px, py = x + (r - 0.8) * math.cos(PI * i / 4), y + (r - 0.8) * math.sin(PI * i / 4)
        k.box(("white", "yellow", "blue", "orange")[i % 4], px - 0.45, px + 0.45, py - 0.3, py + 0.3, z + 0.8, z + 1.7)
    for i in range(12):
        p = [(x + (r + 0.3) * math.cos(PI * j / 6), y + (r + 0.3) * math.sin(PI * j / 6)) for j in (i, i + 1)]
        k.convex(("red", "canvas")[i % 2], [(*p[0], z + 2.7), (*p[1], z + 2.7), (x, y, z + 2.7), (*p[0], z + 3.1), (*p[1], z + 3.1), (x, y, z + 4.7)],
                 [(0, 1, 2), (3, 4, 5), (0, 1, 4, 3), (1, 2, 5, 4), (2, 0, 3, 5)])
    k.rod("yellow", x, y, z + 4.55, z + 5.1, 0.28, n=8)


def parasol(k, x, y, z, c):
    k.rod("steelw", x, y, z, z + 2.3, 0.12, n=8)
    k.rod(c, x, y, z + 1.95, z + 2.65, 1.45, 0.1, 8)
    k.rod("white", x, y, z + 0.65, z + 0.8, 0.8, n=12)
