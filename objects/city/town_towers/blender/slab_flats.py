"""長い集合住宅（1×3 升、7〜9 階。#1123）の Blender モデル。MIT License。

升の境（x = 26.4・52.8）で 3 つの棟に分け、左は 7 階で屋上を庭にし、中と右は 9 階。通りの側はバルコニー、裏は開いた廊下、両端は縦の窓の列。
1 階は通りの側に店と玄関、両端の壁も店先、裏は戸。れんが色の階段室の塔が 2 本、屋根より高く立つ。
1970 年ごろから建っていてもおかしくない物にする: 屋上は物干し場・換気の煙突・給水槽（太陽光の板は置かない）。部品と座標は parts_towers.py。変種は「<配置>_<季節>」。
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import parts_towers as S  # noqa: E402
from parts_towers import Z0, H, TILE, pane, pick, spread, storefront, walls, win  # noqa: E402

VARIANTS = S.VARIANTS
CELL, ORIGIN_Y = 512, 340
TILES = (3 * TILE / 2, TILE / 2, 3, 1)

YB, YF = 7.6, 18.6
XL, XR = 3.6, 75.6
G1, FH = 4.4, 3.0            # 1 階の高さ・上の階の高さ
PARTS = ((XL, TILE, 7), (TILE, 2 * TILE, 9), (2 * TILE, XR, 9))
SCREEN = ("wood_l", "orange", "wood_l", "yellow")


def top(n):
    return G1 + FH * (n - 1)


def build(variant):
    global TILES
    k, TILES = S.begin("slab_flats", 3, 1, variant)
    k.box("paveB", 0.06, 3 * TILE - 0.06, 0.06, TILE - 0.06, 0, Z0)
    for i, (x0, x1, n) in enumerate(PARTS):
        part(k, i, x0, x1, n)
    ends(k)
    core(k, 26.42, 31.28, YF + 1.7, top(9) + 3.5, front=True)
    core(k, 52.82, 57.68, YF + 1.7, top(9) + 3.5, front=True)
    rear_core(k, 35.6, 39.8)
    roofs(k)
    street(k)
    back(k)
    k.flush()
    return k.P


def part(k, idx, x0, x1, n):
    """1 つの棟: 通りの側はバルコニー、裏は開いた廊下"""
    zt = top(n)
    k.box("stone_d", x0, x1, YB, YF, 0, 0.55)
    k.box("white_w", x0, x1, YB, YF, 0.5, zt)
    ws = walls(k, (x0, x1, YB, YF))
    W, B = ws["+y"], ws["-y"]
    L = x1 - x0
    a = 0.0 if idx == 0 else 4.9                          # 塔の分
    nb = 6 if idx == 0 else 5 if idx == 2 else 6
    bw = (L - a) / nb
    # 1 階: 店と玄関ホール（左の棟は喫茶店、中は店、右は集会室）
    storefront(W, a + 0.3, L - 0.3, Z0 + 0.25, G1 - 0.85, "frame_d", nb * 2, (a + bw * 1.0, a + bw * (nb - 1)), seed=40 + idx, goods=True)
    W.box("white", 0, L, -0.02, 0.35, G1 - 0.85, G1 - 0.02)
    for i in range(nb + 1):
        c = min(L - 0.45, max(a + 0.45, a + i * bw))
        W.box("terra", c - 0.42, c + 0.42, -0.02, 0.32, Z0, G1 - 0.85)
    for i in range(0, nb - 1, 2):
        c = a + bw * (i + 1)
        base, band = (("ivory", "teal"), ("orange", "ivory"), ("navy", "yellow"), ("ivory", "wine"))[(i // 2 + idx) % 4]
        S.sign(W, c - bw * 0.72, c + bw * 0.72, G1 - 0.80, G1 - 0.12, base, band, 0.48)
        S.awning(W, c - bw + 0.5, c + bw - 0.5, G1 - 0.92, 1.30, 0.34, *((("teal", "teal"), ("orange", "ivory"), ("navy", "navy"), ("wine", "wine"))[(i // 2 + idx) % 4]))
    # 上の階: 窓・バルコニー・住戸の境の壁・色の目隠し
    lit = {(f, b) for f in range(n - 1) for b in range(nb) if pick(idx, f, b, 3) < 31}
    for f in range(n - 1):
        z = G1 + FH * f
        for b in range(nb):
            u = a + bw * (b + 0.5)
            win(W, u, z + 0.12, bw - 1.15, 2.25, 2, "alu", None, cur=200 + idx * 97 + f * 13 + b, light="warm" if (f, b) in lit else None, rate=62)
        for b in range(0, nb, 2):
            u0, u1 = a + bw * b + 0.10, min(L, a + bw * (b + 2)) - 0.10
            S.balcony(W, u0, u1, z + 0.02, 1.55, "rail_g" if (b // 2 + f // 2 + idx) % 2 else "white", "white", 1.02, 0.12, True)
            m = (u0 + u1) / 2
            W.box("panel", m - 0.07, m + 0.07, 0.0, 1.42, z + 0.02, z + FH - 0.21)                    # 隣の住戸との仕切り
            r = pick(idx, f, b)
            if r < 46:                                   # 木の縦格子・色の板の目隠し
                q = u0 + 0.12 if r % 2 else u1 - 1.32
                W.box(SCREEN[r % 4], q, q + 1.2, 1.44, 1.60, z + 1.14, z + FH - 0.22)
            if r % 5 == 0 and not k.snowy:
                W.box("leaf1", m + 0.5, m + 1.5, 1.05, 1.38, z + 0.7, z + 1.42)
    for b in sorted({*range(0, nb + 1, 2), nb}):          # 棟を縦に割る白い壁
        c = min(L - 0.12, max(a + 0.12, a + bw * b))
        W.box("white_w", c - 0.12, c + 0.12, 0.002, 1.66, G1 - 0.02, zt + 0.02)
    W.box("white", a - (0.02 if idx == 0 else 0), L + (0.02 if idx == 2 else 0), -0.02, 1.72, zt - 0.20, zt + 0.10)   # 端は壁の面と重ねない
    W.cap(a, L, 0.3, 1.72, zt + 0.10, 0.16, 0.0)
    # 裏: 開いた廊下。戸と小窓
    for f in range(n - 1):
        z = G1 + FH * f
        for b in range(nb + (1 if idx else 0)):
            u = L / (nb + (1 if idx else 0)) * (b + 0.5)
            B.box("frame_w" if (b + f) % 3 else "frame_g", u - 1.25, u - 0.30, 0.0, 0.06, z + 0.02, z + 2.1)
            win(B, u + 0.75, z + 0.95, 1.05, 1.15, 2, "alu", None, cur=300 + f * 7 + b, light="warm" if pick(idx, f, b, 9) < 14 else None)
        S.balcony(B, 0.0, L, z + 0.02, 1.45, "white", "concrete_l", 1.05, 0.12, False)
        B.box("alu", 0, L, 1.31, 1.50, z + 1.06, z + 1.14)
    B.box("white", -(0.02 if idx == 2 else 0), L + (0.02 if idx == 0 else 0), -0.03, 1.62, zt - 0.20, zt + 0.06)
    B.cap(0.0, L, 0.3, 1.6, zt + 0.06, 0.16, 0.0)
    for c in (0.13, L / 2, L - 0.13):          # 両端は、廊下の床・軒の端と同じ面にならない位置
        B.box("white_w", c - 0.14, c + 0.14, 0.002, 1.52, Z0, zt)
    for i, u in enumerate(spread(0.6, L - 0.6, nb)):
        if i % 3 == 1:
            S.door(B, u, Z0 + 0.15, 1.5, 2.2, "frame_d", "alu", light="entrance")
        else:
            win(B, u, 1.35, 1.7, 1.5, 2, "alu", cur=330 + i, light="warm_dim")


def ends(k):
    """両端の壁: れんが色のタイルの帯に、縦の窓の列と小さなバルコニー。左の棟より上の、中の棟の横の壁にも窓"""
    for side, x, n in (("-x", XL, 7), ("+x", XR, 9)):
        zt = top(n)
        W = walls(k, (XL, XR, YB, YF))[side]
        for q0, q1 in ((0.01, 1.5), (W.L / 2 - 1.0, W.L / 2 + 1.0), (W.L - 1.5, W.L - 0.01)):
            W.box("terra", q0, q1, -0.02, 0.14, G1, zt - 0.01)
        W.box("white", 0.012, W.L - 0.012, -0.02, 0.22, G1 - 0.55, G1)
        for f in range(n - 1):
            z = G1 + FH * f
            for i, u in enumerate((W.L * 0.27, W.L * 0.73)):
                win(W, u, z + 0.75, 1.9, 1.55, 2, "alu", "white", cur=350 + f * 3 + i, light="warm" if pick(f, i, len(side), x) < 24 else None)
            W.box("sand", W.L * 0.27 - 0.95, W.L * 0.27 + 0.95, 0.0, 0.07, z - 0.52, z + 0.40)
            W.box("sand", W.L * 0.73 - 0.95, W.L * 0.73 + 0.95, 0.0, 0.07, z - 0.52, z + 0.40)
        storefront(W, 1.6, W.L - 1.6, Z0 + 0.25, G1 - 0.75, "frame_d", 4, (W.L / 2 + 0.02,), seed=60)
        S.awning(W, 1.8, W.L - 1.8, G1 - 0.80, 1.1, 0.4, *(("teal", "ivory") if side == "-x" else ("orange", "ivory")))
    W = walls(k, (TILE, 2 * TILE, YB, YF))["-x"]          # 段の所
    for f in (7, 8):
        z = G1 + FH * (f - 1)
        for i, u in enumerate((W.L * 0.28, W.L * 0.72)):
            win(W, u, z + 0.75, 1.9, 1.55, 2, "alu", cur=380 + f + i, light="warm" if (f, i) == (8, 1) else None)


def core(k, x0, x1, yf, zt, front):
    """通りの側の階段室とエレベーターの塔: れんが色の壁に縦のガラスの帯。足元が玄関"""
    r = (x0, x1, YF - 3.4, yf)
    k.box("terra", *r, 0, zt)
    ws = walls(k, r)
    W, L = ws["+y"], x1 - x0
    W.box("frame_d", L / 2 - 0.95, L / 2 + 0.95, 0.0, 0.06, G1 + 0.4, zt - 1.0)
    n = int((zt - 1.4 - G1) / 1.5)
    for i in range(n):
        z = G1 + 0.55 + i * 1.5
        t = 2 + pick(i, x0) % 3
        pane(W, L / 2 - 0.80, L / 2 + 0.80, z, z + 1.32, 0.10, f"t{t}", f"t{t + 1}", light="warm_dim" if i % 2 == 0 else None)
    for w in (ws["+x"], ws["-x"]):
        for i in range(n // 2):
            z = G1 + 1.0 + i * 3.0
            u = w.L - 0.85 if w is ws["-x"] else 0.85
            w.box("t3", u - 0.35, u + 0.35, 0.0, 0.05, z, z + 1.5)
    S.parapet(k, r, zt, 0.45, "terra", "white")
    H.hvac(k, x0 + 0.9, x0 + 2.4, r[2] + 1.0, r[2] + 2.4, zt + 0.04, zt + 1.2, 1)
    storefront(W, 0.45, L - 0.45, Z0 + 0.12, 3.4, "alu", 1, (L / 2,), seed=1, goods=False, door_w=2.4)
    W.box("white", -0.7, L + 0.7, 0.0, 2.5, 3.50, 3.82)
    W.box("teal", -0.72, L + 0.72, 2.45, 2.55, 3.48, 3.84)
    W.cap(-0.7, L + 0.7, 0.05, 2.45, 3.82, 0.16)
    for q in (-0.45, L + 0.25):
        W.box("alu", q, q + 0.2, 2.1, 2.3, Z0, 3.5)
    W.box("stone_s", 0.0, L, 0.0, 1.2, 0.05, Z0 + 0.12)


def rear_core(k, x0, x1):
    """裏の階段室の塔"""
    r = (x0, x1, YB - 3.0, YB + 1.0)
    zt = top(9) + 2.9
    k.box("terra", *r, 0, zt)
    B, L = walls(k, r)["-y"], x1 - x0
    for f in range(9):
        z = 1.3 + G1 - 3.0 + FH * f if f else 3.0
        B.box("frame_d", 0.8, L - 0.8, 0.0, 0.05, z + 0.4, z + 2.0)
        pane(B, 0.95, L - 0.95, z + 0.52, z + 1.88, 0.08, "t3", "t4", light="warm_dim")
    S.door(B, L / 2, Z0 + 0.12, 1.7, 2.1, "frame_d", "alu", "white", light="entrance")
    S.parapet(k, r, zt, 0.4, "terra", "white")


def roofs(k):
    x0, x1, n = PARTS[0]                                 # 左の棟: 屋上の庭
    z = top(n)
    S.parapet(k, (x0, x1, YB, YF), z, 0.85, "sand", "white")
    z += 0.05
    k.box("decking", x0 + 0.8, x1 - 1.0, YF - 5.2, YF - 0.7, z, z + 0.08)
    k.box("lawn", x0 + 0.8, x1 - 6.2, YB + 0.8, YF - 5.6, z, z + 0.14)
    k.cap(x0 + 0.8, x1 - 6.2, YB + 0.8, YF - 5.6, z + 0.14, 0.18)
    S.planter(k, x0 + 0.6, x1 - 1.0, YF - 1.35, YF - 0.45, z, 0.6, "white", 5, "flower")
    S.planter(k, x0 + 0.5, x0 + 1.4, YB + 0.8, YF - 1.6, z, 0.6, "white", 6)
    for x, b in ((x0 + 5.0, "teal"), (x0 + 9.2, "orange")):
        S.parasol(k, x, YF - 3.3, z + 0.08, 1.35, "ivory", b)
    for i, x in enumerate((x0 + 4.2, x0 + 9.0, x0 + 13.6)):
        k.tree(x, YB + 3.0, z + 3.3, 1.25, 260 + i)
    S.pergola(k, x1 - 9.0, x1 - 2.4, YF - 5.4, YF - 1.6, z, 8, 2.4)
    S.stair_head(k, x1 - 4.6, x1 - 0.8, YB + 0.8, YB + 3.6, z, 2.4, "terra", "-x")
    z = top(9)                                           # 中と右の棟（縁は続けて回し、境に低い壁）
    S.parapet(k, (TILE, XR, YB, YF), z, 0.7, "sand", "white")
    k.box("white_w", 2 * TILE - 0.15, 2 * TILE + 0.15, YB + 0.4, YF - 1.7, z, z + 0.5)
    k.cap(2 * TILE - 0.15, 2 * TILE + 0.15, YB + 0.4, YF - 1.7, z + 0.5, 0.12, 0.0)
    z += 0.05
    for i in (1, 2):
        x0, x1, n = PARTS[i]
        if i == 1:
            k.box("roof_g", x0 + 5.6, x0 + 17.0, YB + 3.6, YF - 1.0, z - 0.03, z + 0.06)     # 物干し場
            S.drying(k, x0 + 6.4, x0 + 16.2, YB + 4.2, YF - 1.4, z + 0.06, 3)
            S.stair_head(k, x0 + 19.4, x0 + 24.6, YB + 3.4, YB + 6.8, z, 2.6, "white_w", "+y")
            for j in range(3):                           # 台所と風呂の換気の煙突
                S.vent_block(k, x0 + 14.8 + j * 3.9, x0 + 17.4 + j * 3.9, YB + 1.7, YB + 2.8, z, 1.5)
            H.hvac(k, x0 + 1.0, x0 + 4.4, YB + 1.2, YB + 3.2, z, z + 1.5, 2)
        else:
            S.stair_head(k, x0 + 8.6, x0 + 13.4, YB + 3.4, YB + 7.4, z, 2.8, "white_w", "+y")
            S.water_house(k, x0 + 15.4, x0 + 20.8, YB + 1.6, YB + 4.8, z, 1.9, 0.7)
            for j in range(2):
                S.vent_block(k, x0 + 2.0 + j * 3.6, x0 + 4.6 + j * 3.6, YB + 1.7, YB + 2.8, z, 1.5)
            for j in range(3):
                S.vent(k, x0 + 1.4, YF - 2.4 - j * 1.9, z)
            for j in range(3):
                H.hvac(k, x0 + 15.4 + j * 2.0, x0 + 16.9 + j * 2.0, YF - 3.4, YF - 2.0, z, z + 1.2, 1)
            k.box("sky", x0 + 6.0, x0 + 8.0, YF - 3.6, YF - 1.4, z, z + 0.45)
            k.cap(x0 + 6.0, x0 + 8.0, YF - 3.6, YF - 1.4, z + 0.45, 0.14)


def street(k):
    W = 3 * TILE
    k.box("clearA", 0.02, W - 0.02, YF - 0.1, 25.5, 0, Z0 + 0.03)
    k.box("clearD", 0.02, W - 0.02, 25.5, 26.38, 0, Z0 + 0.05)
    for x0, x1 in ((0.02, XL), (XR, W - 0.02)):
        k.box("clearA", x0, x1, 4.9, YF - 0.1, 0, Z0 + 0.03)
    for x0, x1 in ((26.4, 31.4), (52.8, 57.8)):          # 玄関の前の色の違う敷石
        k.box("clearC", x0, x1, YF + 1.6, 25.5, 0, Z0 + 0.05)
    for i, (x0, x1) in enumerate(((4.4, 11.6), (15.4, 24.6), (33.6, 41.0), (43.6, 51.0), (60.0, 67.0), (69.4, 75.4))):
        S.planter(k, x0, x1, 23.4, 24.7, Z0, 0.45, "concrete_l", 20 + i, "flower" if i % 2 else None)
    for i, x in enumerate((13.5, 32.6, 42.3, 58.8, 68.2)):
        S.street_tree(k, x, 23.9, 5.6 + 0.3 * (i % 3), 1.55, 270 + i)
    for x in (25.4, 51.9, 77.4):
        S.lamp(k, x, 24.6)
    for x, b in ((7.4, "teal"), (11.2, "teal")):
        S.parasol(k, x, 21.6, Z0, 1.3, "ivory", b)
    for x in (37.0, 47.2, 64.0):
        S.bench(k, x, 22.5)


def back(k):
    """裏: 平面の駐車場・自転車置き場・植え込み"""
    W = 3 * TILE
    k.box("lane", 0.3, W - 0.3, 0.02, 4.9, 0, Z0 + 0.03)
    for x0, x1 in ((0.02, 0.36), (W - 0.36, W - 0.02)):  # 敷地の辺の縁石（舗装の黒い側面を、辺に出さない）
        k.box("clearD", x0, x1, 0.02, 4.9, 0, Z0 + 0.06)
    S.bays(k, 41.4, 11, 2.75, 0.4, 4.8)
    for i, c in enumerate((1, None, 3, 0, None, 2, 5, None, 4, 1, None)):
        if c is not None:
            k.car(42.78 + i * 2.75, 2.6, (0, -1 if i % 3 else 1), c, i % 4 == 0)
    k.box("alu", 6.0, 18.6, 1.0, 3.4, 2.35, 2.5)         # 自転車置き場の屋根
    k.cap(6.0, 18.6, 1.0, 3.4, 2.5)
    for x in (6.4, 12.3, 18.2):
        k.box("steel", x - 0.1, x + 0.1, 3.0, 3.2, Z0, 2.35)
    for i in range(14):
        x = 6.9 + i * 0.85
        k.box(("blue", "red", "frame_d", "teal", "yellow")[pick(i, 4) % 5], x - 0.07, x + 0.07, 1.4, 2.9, Z0 + 0.45, Z0 + 0.80)
        for y in (1.55, 2.75):
            k.box("tyre", x - 0.05, x + 0.05, y - 0.32, y + 0.32, Z0 + 0.03, Z0 + 0.62)
    for i, (x0, x1) in enumerate(((20.6, 26.0), (28.0, 34.0))):
        k.box("soil2", x0, x1, 1.2, 3.8, 0, Z0 + 0.12)
        k.hedge(x0, x1, 1.4, 2.4, 0.9, 90 + i)
        S.street_tree(k, (x0 + x1) / 2, 3.0, 5.0, 1.5, 280 + i, "soil2")
    H.bins(k, 72.8, 2.2, 2)
