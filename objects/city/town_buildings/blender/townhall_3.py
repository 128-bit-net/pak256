"""役場の段 3（pak256_townhall_3。#1652）: 左右対称。3 階建ての石の基壇の上に、段を追って細くなる中央の塔。MIT License。

配置 1〜3 の裏は、基壇の中央の張り出し（段 1 の裏と同じ作り）と両側の窓。左の横は、中央の入口と石の庇。塔は 4 面とも同じ。
"""
import parts_townhall as T
import turns

CELL, ORIGIN_Y = 512, 320
VARIANTS = turns.variants(("summer", "winter"))
SITE = (0.0, 4.7)
FL = 3.9
# 夜に点く窓 {(窓の組, 面): {(階, 列): 灯り}}。base = 基壇の 1 階、hall = 基壇の丸い頭の窓、mid = 2 段目、high = 3 段目。
# 縦の窓は、上下に続けて点けない（光る板に見える）
LIT = {("base", "+y"): {(0, 6): "warm_dim"}, ("base", "+x"): {(0, 1): "warm_dim", (0, 4): "warm_dim"},
       ("hall", "+y"): {(0, 1): "warm"}, ("hall", "+x"): {(0, 3): "warm"},
       ("mid", "+y"): {(0, 4): "warm", (1, 1): "warm", (2, 3): "warm"}, ("mid", "+x"): {(0, 2): "warm", (2, 1): "warm"},
       ("high", "+y"): {(0, 0): "warm", (2, 1): "warm"}, ("high", "+x"): {(1, 2): "warm"},
       ("base", "-y"): {(0, 0): "warm_dim", (0, 5): "warm_dim"}, ("base", "-x"): {(0, 0): "warm_dim", (0, 4): "warm_dim"},
       ("hall", "-y"): {(0, 6): "warm"}, ("hall", "-x"): {(0, 1): "warm"},
       ("mid", "-y"): {(0, 1): "warm", (1, 4): "warm", (2, 2): "warm"}, ("mid", "-x"): {(1, 0): "warm", (2, 2): "warm"},
       ("high", "-y"): {(0, 2): "warm", (1, 0): "warm"}, ("high", "-x"): {(2, 1): "warm"}}


def faces(r):
    return {"+y": (r[3], r[0], r[1]), "+x": (r[1], r[2], r[3]), "-y": (r[2], r[0], r[1]), "-x": (r[0], r[2], r[3])}


def build(variant):
    k = T.Hall("townhall_3", variant, 1654, LIT)
    b, B = T.BASE, (-11.0, 11.0, -8.6, 7.8)
    z1, z3 = b + FL, b + 3 * FL
    k.box(B, 0, b, k.plinth, 0.26)
    k.box(B, b - 0.05, z1, k.wall1)
    k.box(B, z1 - 0.05, z3 + 0.1, k.wall)
    k.corners(B, b, z3 - 0.3, 1.0)
    k.band(B, z1, 0.34, 0.2)
    k.cornice(B, z3, 0.44)
    zr = k.roof(B, z3 + 0.45, floor=k.terrace)
    wide, deep = [3.0 * i for i in range(-3, 4)], T.spread(B[2] + 0.5, B[3] - 0.5, 5)
    for side in k.sides:
        p = faces(B)[side][0]
        for i, a in enumerate(wide if side[1] == "y" else deep):
            if side == "-y" and abs(a) < 5:                 # 裏の中央の張り出し
                continue
            low = side[1] == "x" or abs(a) > 5              # 正面の中央はポーチの屋根の上から
            if low and not (side == "+y" and a == -6) and not (side == "-x" and i == 2):    # 正面の -6 はポーチに隠れて細く残る
                k.window(side, p, a, b + 1.15, 1.5, 2.0, 0, lit=k.light("base", side, 0, i))
            k.arched(side, p, a, 1.6, z1 + (1.0 if low else 2.2), z1 + 5.6, ny=3, frame=0.28, lit=k.light("hall", side, 0, i))
    # 2 段目（3 層）
    cy = -1.4
    A = (-8.0, 8.0, cy - 6.0, cy + 6.0)
    f2 = 3.6
    zA = zr + 0.5 + 3 * f2 + 0.3
    k.box(A, zr - 0.1, zA + 0.1, k.wall)
    k.box(A, zr - 0.05, zr + 0.5, k.trim, 0.36)
    k.corners(A, zr + 0.45, zA - 0.3, 1.2, T.PIER, stones=False)
    for side in k.sides:
        p, a0, a1 = faces(A)[side]
        k.bays("mid", side, p, a0 + 1.2, a1 - 1.2, 6 if side[1] == "y" else 4, zr + 0.5, 3, f2, 0.75, top=0.3)
    k.cornice(A, zA, 0.55)
    zq = k.roof(A, zA + 0.45, 0.6, floor=k.terrace)
    k.pedestal(A, zA + 0.45, 1.5)
    # 3 段目（塔の胴、3 層）
    h = 5.0
    C = (-h, h, cy - h, cy + h)
    zC = zq + 0.4 + 3 * f2 + 0.3
    k.box(C, zq - 0.1, zC + 0.1, k.wall)
    k.box(C, zq - 0.05, zq + 0.4, k.trim, 0.36)
    k.corners(C, zq + 0.35, zC - 0.3, 1.3, T.PIER, stones=False)
    for side in k.sides:
        p, a0, a1 = faces(C)[side]
        k.bays("high", side, p, a0 + 1.3, a1 - 1.3, 3, zq + 0.4, 3, f2, 0.75, top=0.3)
    k.cornice(C, zC, 0.55)
    zd = k.roof(C, zC + 0.45, 0.35)
    # 頂: 鐘の階と時計
    k.crown(0, cy, 3.9, zd, zd + 8.6, 4.8, 1.85, belfry=3.7, corner=0.9)
    k.porch(0, B[3], 8.6, 6, 4.0, rise=1.4, doors=3, r=0.29)
    k.shrubs([(x, B[3] + 0.9) for x in (-6.2, 6.2)])
    gardens = [(-7.2, -1.6, 5.4, 6.7), (1.6, 7.2, 5.4, 6.7), (8.9, 10.1, -6.0, -1.6), (8.9, 10.1, 0.2, 4.2)]
    if k.n:
        gardens += [(-10.1, -8.9, -6.0, -1.6), (-10.1, -8.9, 0.2, 4.2)]
        k.back_center(B[2], z1, z3, z1 + 1.0, z3 - 2.0, floors=(z1 + FL,), span=(z1 + 1.0, z1 + FL - 0.3))
        k.pipes("-y", B[2], (-7.5, 7.5), z3 - 0.35)
        c = deep[2]
        k.side_door(B[0], c, z1, balcony=False)
        k.shrubs([(B[0] - 0.8, c + d) for d in (-6.2, -3.1, 3.1, 6.2)], 0.5, seed=80)
    for g in gardens:
        k.garden(g, zr)
    return k.done()
