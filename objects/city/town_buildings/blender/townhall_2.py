"""役場の段 2（pak256_townhall_2。#1652）: 左右対称。正面の中央に時計塔が地面から立ち上がる 5 階建て（5 階は後退）。MIT License。

配置 1〜3 の裏は、中央の張り出し（段 1 の裏と同じ作り）と両側の窓。左の横は、中央の入口とバルコニー。時計塔は 4 面とも時計。
"""
import parts_townhall as T
import turns

CELL, ORIGIN_Y = 512, 320
VARIANTS = turns.variants(("summer", "winter"))
SITE = (0.0, 3.3)      # 敷地: 玄関の中心の x・道の半分の幅
FL = 3.7
# 夜に点く窓 {(窓の組, 面): {(階, 列): 灯り}}。body = 1〜4 階、top = 後退した 5 階、bay = 塔の縦の窓、arch = 塔の丸い頭の窓
LIT = {("body", "+y"): {(0, 0): "warm_dim", (1, 2): "warm", (3, 3): "warm"}, ("body", "+x"): {(0, 3): "warm_dim", (2, 1): "warm", (3, 4): "warm"},
       ("bay", "+y"): {(1, 1): "warm"}, ("arch", "+y"): {(0, 1): "warm"}, ("top", "+x"): {(0, 2): "warm"},
       ("body", "-y"): {(0, 3): "warm_dim", (1, 0): "warm", (3, 2): "warm"}, ("top", "-y"): {(0, 4): "warm"},
       ("body", "-x"): {(0, 0): "warm_dim", (2, 3): "warm", (3, 1): "warm"}, ("top", "-x"): {(0, 1): "warm"}}


def build(variant):
    k = T.Hall("townhall_2", variant, 1652, LIT)
    b, B = T.BASE, (-11.0, 11.0, -8.0, 7.2)
    t = (-3.5, 3.5, 1.0, 8.0)                       # 時計塔
    z1, z4 = b + FL, b + 4 * FL
    k.box(B, 0, b, k.plinth, 0.26)
    k.box(B, b - 0.05, z1, k.wall1)
    k.box(B, z1 - 0.05, z4 + 0.1, k.wall)
    k.corners(B, b, z4 - 0.3)
    k.band(B, z1)
    k.band(B, z1 + 2 * FL, 0.2, 0.12)
    k.cornice(B, z4)
    zr = k.roof(B, z4 + 0.45, floor=k.terrace)
    wing = (-8.45, -5.15, 5.15, 8.45)               # 塔の両脇は 2 列ずつ（間隔 3.3m。段 1 の 3.7m に近く、横の帯に見えない）
    deep = T.spread(B[2] + 0.7, B[3] - 0.7, 5)
    face = {"+y": (B[3], wing), "+x": (B[1], deep), "-y": (B[2], wing), "-x": (B[0], deep)}
    for side in k.sides:
        p, cols = face[side]
        for f in range(4):
            for i, a in enumerate(cols):
                if side == "-x" and i == 2 and f < 2:       # 横の入口とバルコニーの窓
                    continue
                k.window(side, p, a, b + f * FL + 1.05, 1.4, tone=(0, 1, 2, 2)[f], lit=k.light("body", side, f, i))
    # 後退した 5 階
    A = (-8.9, 8.9, -6.4, 5.0)
    z5 = zr + 3.6
    k.box(A, zr - 0.1, z5 + 0.1, k.wall)
    k.corners(A, zr, z5 - 0.3, 0.8, stones=False)
    k.cornice(A, z5, 0.34)
    zt = k.roof(A, z5 + 0.45, 0.6)
    k.seams(A, zt, (-4.6, 4.0))
    deep = T.spread(A[2] + 0.6, A[3] - 0.6, 4)
    face = {"+y": (A[3], (-6.95, -4.65, 4.65, 6.95)), "+x": (A[1], deep), "-y": (A[2], T.spread(A[0] + 0.8, A[1] - 0.8, 6)), "-x": (A[0], deep)}
    for side in k.sides:
        p, cols = face[side]
        for i, a in enumerate(cols):
            k.window(side, p, a, zr + 1.0, 1.3, 1.9, 2, hood=False, lit=k.light("top", side, 0, i))
    # 塔: 1 階は石、2〜4 階は 3 本の縦の窓、5 階の高さに丸い頭の窓
    k.box(t, 0, b + 0.012, k.plinth, 0.26)
    k.box(t, b - 0.05, z1, k.wall1)
    zs = 22.6
    k.box(t, z1 - 0.05, zs, k.wall)
    k.corners(t, b, zs - 0.2, 0.95, T.PIER)
    k.band(t, z1, 0.32, 0.42)
    k.bays("bay", "+y", t[3], t[0] + 0.95, t[1] - 0.95, 3, z1 + 0.15, 3, FL - 0.1, 0.5, top=0.35)
    k.band(t, z4 + 0.42, 0.4, 0.46)
    for i, a in enumerate((-1.35, 1.35)):
        k.arched("+y", t[3], a, 1.5, z4 + 1.7, z4 + 3.6, ny=2, frame=0.26, lit=k.light("arch", "+y", 0, i))
    k.band(t, zs, 0.45, 0.5)
    k.crown(0, 4.5, 3.25, zs + 0.2, 30.1, 3.9, 1.55, belfry=3.1)
    k.porch(0, t[3], 6.0, 4, 3.3, rise=1.15)
    k.shrubs([(x, B[3] + 1.1) for x in (-4.6, 4.6)])
    k.skylight(5.6, -2.6, zt)
    k.skylight(5.6, 1.4, zt)
    k.chimney(-7.4, -2.0, zt)
    k.chimney(7.6, -5.0, zt)
    k.units(((1.6, -4.6), (3.2, -4.6)), zt)
    if k.n:
        zf = [z1 + FL, z1 + 2 * FL]
        k.back_center(B[2], z1, z4, z1 + 1.0, z4 - 1.75, floors=zf, span=(zf[0] + 0.3, zf[1] - 0.3))
        k.pipes("-y", B[2], (-6.8, 6.8), z4 - 0.35)
        c = (B[2] + B[3]) / 2
        k.side_door(B[0], c, z1, balcony=True)
        k.window("-x", B[0], c, z1 + 0.55, 1.4, 2.5, 1)
        k.pipes("-x", B[0], (c - 4.14, c + 4.14), z4 - 0.35)
        k.shrubs([(B[0] - 0.8, c + d) for d in (-6.0, -3.0, 3.0, 6.0)], 0.5, seed=80)
    return k.done()
