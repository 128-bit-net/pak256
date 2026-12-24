"""高層の事務所（`pak256_office_tower_curved`。#1052 の案 C。2003 年〜）の Blender モデル。MIT License。

前へふくらむ弧のガラスの塔（8 階）を、奥の L 字の石の棟（窓 9 段）が包む。手前の弧に沿う低層部は店が並び、屋上は木のある庭。
入口は、前の角の広場に面した柱付きの深い庇のほか、弧の両脇、低層部の両端、裏の 2 面にある。どれも庇が付く。
敷地の真ん中の上は弧のガラスの塔の屋上（38.4m）で、512 のセルに入る上限（43m。office_tower_white の説明）より下。一番高い塔屋は 47.1m。
夜は、店先と入口と、階ごとにまばらな窓。変種は「<配置>_<季節>」（parts_large の先頭の説明）。
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import parts_large as B  # noqa: E402
from parts_large import H, S, Z0  # noqa: E402

VARIANTS, CELL, ORIGIN_Y, TILES = B.VARIANTS, B.FRAME, B.ORIGIN_Y, B.TILES
Q = math.pi / 2
O, R, RP = 9.0, 27.0, 38.6          # 弧の中心（x = y）と、塔・低層部の半径
A0, A1, W0, W1 = 5.0, 36.6, 17.0, 12.0   # 石の棟: 外の面・端、左の棟（x）と右の棟（y）の内の面
ZF, ZL = 0.4, 7.4                   # 1 階の床・低層部の屋上
Z1, FH, FLOORS = 8.6, 3.7, 8        # 塔の窓の始まり・階高・弧の塔の階の数
ZT = Z1 + FLOORS * FH
ZS = ZT + FH + 0.8                  # 石の棟の屋上
ZC = 4.3                            # 店先の庇の下端


def build(variant):
    k = B.start("office_tower_curved", variant)
    k.add("lime", (0.565, 0.525, 0.450), rough=0.75, spec=0.2, noise=(2.2, 0.04), streak=(0.9, 0.06, True), grime=(0.10, 0.3, 2.0))
    k.add("fin", (0.66, 0.70, 0.70), rough=0.5)
    for i, c in enumerate(((0.075, 0.165, 0.180), (0.100, 0.205, 0.220), (0.130, 0.250, 0.265), (0.165, 0.300, 0.310))):
        k.m[f"g{i + 4}"] = B.mat(f"lb_g{i + 4}", c, rough=0.2, spec=0.4)
    B.ground(k)
    plaza(k)
    glass_tower(k)
    stone_wings(k)
    podium(k)
    k.flush()
    return k.P


def pt(r, t):
    return (O + r * math.cos(t), O + r * math.sin(t))


def sector(k, mt, r0, r1, z0, z1, t0=0.0, t1=Q, n=18):
    """弧に沿う帯（半径 r0〜r1）"""
    for i in range(n):
        a, b = t0 + (t1 - t0) * i / n, t0 + (t1 - t0) * (i + 1) / n
        B.poly(k, mt, [pt(r0, a), pt(r1, a), pt(r1, b), pt(r0, b)], z0, z1)


def glass_tower(k):
    """弧のガラスの塔。一番上は、ガラスの壁が屋上より高く立ち上がる"""
    def fan(r, n=18):
        return [(O, O)] + [pt(r, Q * i / n) for i in range(n + 1)]
    B.poly(k, "g0", fan(R - 0.5), 0, ZT)
    B.poly(k, "rooft", fan(R - 0.3), ZT - 0.1, ZT + 0.2)
    f, nb = B.Arc(k, O, O, R, 0.0, Q), 20
    f.box("lime", 0, f.L, -0.4, 0.3, ZL - 0.3, Z1)
    B.grid(k, f, Z1, FLOORS, FH, nb, (0.24, 0.05, "fin"), (0.75, 0.38, "fin"), T=0.12, seed=5, shade=0.05, pal=(4, 5, 6, 7), end=0.6,
           light=B.night(FLOORS, nb, 12, 1.0) | B.night(FLOORS, nb, 31, 0.9))
    f.box("g6", 0, f.L, -0.2, 0.05, ZT + 0.6, ZT + 3.3)
    f.box("fin", 0, f.L, -0.35, 0.4, ZT + 3.2, ZT + 3.7)
    f.box("fin", 0, f.L, -0.35, 0.38, ZT - 0.03, ZT + 0.65)
    for i in range(nb + 1):
        a = min(f.L - 0.15, max(0.15, f.L * i / nb))
        f.box("fin", a - 0.12, a + 0.12, -0.3, 0.1, ZT + 0.5, ZT + 3.3)
    for x, y in ((O + 14.0, O + 9.0), (O + 12.0, O + 14.5)):
        B.cooling(k, x, y, ZT + 0.2, 1.9, 2.6)


def stone_wings(k):
    """奥の 2 面を包む L 字の石の棟。裏の 2 面は、1 階が店先と入口、2 階から上が窓"""
    wings = ((A0, W0, A0, A1), (W0 - 0.1, A1, A0, W1))
    for r in wings:
        B.core(k, "dark", r, 0, 5.4, 1.4)
        B.core(k, "g0", r, 5.4, ZS - 0.5, 0.6)
    L = B.Line
    faces = ((L(k, (A0, A0), (A1, A0), (0, -1)), 8, True), (L(k, (A0, A0), (A0, A1), (-1, 0)), 8, True), (L(k, (A0, A1), (W0, A1), (0, 1)), 3, False),
             (L(k, (A1, A0), (A1, W1), (1, 0)), 2, False), (L(k, (W0, W1), (W0, A1), (1, 0)), 6, False), (L(k, (W0, W1), (A1, W1), (0, 1)), 5, False))
    for i, (f, nb, street) in enumerate(faces):
        n = FLOORS + 1
        B.grid(k, f, Z1, n, FH, nb, (1.5, 0.0, "lime"), (1.5, -0.08, "lime"), T=0.45, seed=8 + i, shade=0.12, end=1.7, mull=(0.25, -0.3, "fin"), head=(1.0, "lime"),
               light=B.night(n, nb, 60 + i, 0.9))
        if i > 3:                                         # 弧の塔の屋上より上だけが見える面
            continue
        if street:
            bw = f.L / nb
            B.shops(k, f, ZF, 4.9, nb, (1.3, 0.05, "lime"), 80 + i, doors=(3, 4))
            f.box("lime", 0, f.L, -1.2, 0.1, 5.3, 5.8)
            B.canopy(k, f, "fin", "alu", f.L / 2, 2 * bw + 1.4, 1.65, ZC, 0.6)
            for c in (1.5 * bw, f.L - 1.5 * bw):
                B.canopy(k, f, "fin", "alu", c, 3 * bw - 0.6, 1.1, ZC + 0.03, 0.45)
        else:                                             # 棟の端: 低層部の外に見える細い所にも窓
            B.grid(k, f, ZF, 1, 5.4, nb, (1.5, 0.05, "lime"), (0.8, 0.0, "lime"), T=0.5, seed=90 + i, shade=0, end=1.7, pal=(1, 2), mull=(0.25, -0.3, "fin"),
                   light={(0, j): "warm_dim" for j in range(nb)})
        B.grid(k, f, 5.8, 1, Z1 - 5.8, nb, (1.5, 0.0, "lime"), (0.7, -0.08, "lime"), T=0.45, seed=100 + i, shade=0.1, end=1.7, mull=(0.25, -0.3, "fin"),
               light=B.night(1, nb, 110 + i, 1.0))
    for r in ((A0, W0, A0, A1), (W0, A1, A0, W1)):
        k.box("rooft", *H.grow(r, -0.1), ZS - 0.4, ZS)
    k.box("rooft", W0 - 0.1, W0 + 0.1, A0 + 0.1, W1 - 0.1, ZS - 0.4, ZS)
    for f, _, _ in faces:                                 # 胸壁
        f.box("lime", 0, f.L, -0.5, 0.12, ZS - 0.5, ZS + 0.7)
        f.box("lime", 0, f.L, -0.6, 0.24, ZS + 0.7, ZS + 0.9)
    room = (6.4, 15.4, 6.4, 18.0)                         # 塔屋。4 面によろい戸
    B.penthouse(k, room, ZS, 4.0, "lime", "fin", False)
    for s in H.SIDES:
        p, a0, a1 = H.face(room, s)
        n = 3 if s[1] == "y" else 4
        for a in H.spread(a0 + 0.4, a1 - 0.4, n):
            k.wall("dark", s, p, a - 1.05, a + 1.05, -0.05, 0.08, ZS + 1.0, ZS + 3.0)
    H.hvac(k, 7.4, 13.4, 23.0, 26.6, ZS, ZS + 1.9, 3)
    k.cap(7.4, 13.4, 23.0, 26.6, ZS + 1.9, 0.12)
    H.hvac(k, 23.0, 29.0, 6.8, 10.0, ZS, ZS + 1.8, 3)
    k.cap(23.0, 29.0, 6.8, 10.0, ZS + 1.8, 0.12)


def podium(k):
    """手前の弧に沿う低層部: 店先と通りの庇、木のある屋上の庭"""
    sector(k, "dark", R - 0.3, RP - 1.7, 0, ZL - 0.8, 0.06, Q - 0.06)
    sector(k, "rooft", R - 0.3, RP - 0.3, ZL - 0.8, ZL, 0.004, Q - 0.004)
    f = B.Arc(k, O, O, RP, 0.002, Q - 0.002)              # 端の面が、下の ends の壁と同じ平面にならないように
    ends = [B.Line(k, (A1 + 0.05, O), (O + RP, O), (0, -1), (False, True)), B.Line(k, (O, A1 + 0.05), (O, O + RP), (-1, 0), (False, True))]
    for i, (g, nb, doors) in enumerate(((f, 14, (2, 6, 7, 11)), (ends[0], 3, (1,)), (ends[1], 3, (1,)))):
        B.shops(k, g, ZF, 4.9, nb, (0.7, 0.0, "lime"), 9 + i, doors=doors)
        g.box("lime", 0, g.L, -1.0, 0.1, 5.3, ZL + 0.8)
        g.box("fin", 0, g.L, -1.1, 0.25, ZL + 0.6, ZL + 0.86)
        g.box("fin", 0, g.L, -0.3, 1.6 if i == 0 else 1.55, ZC, ZC + 0.5)
        g.box("alu", 0, g.L, -0.3, 1.7 if i == 0 else 1.65, ZC + 0.15, ZC + 0.33)
    a = f.L / 2                                           # 正面の深い庇と柱
    f.box("lime", a - 5.4, a + 5.4, -0.2, 3.6, ZC + 0.75, ZC + 1.5)
    f.box("fin", a - 5.5, a + 5.5, -0.2, 3.7, ZC + 0.98, ZC + 1.27)
    for e in (-4.6, 4.6):
        x, y, _ = f.pt(a + e, 3.0, 0)
        k.rod("lime", x, y, 0, ZC + 0.8, 0.42, n=16)
    sector(k, "kerb", R + 3.4, RP - 2.2, ZL, ZL + 0.35, 0.05, Q - 0.05)   # 屋上の庭
    sector(k, "lawn", R + 3.75, RP - 2.55, ZL + 0.3, ZL + 0.42, 0.06, Q - 0.06)
    for i in range(6):
        for j in range(3):
            x, y = pt(R + 6.4 + 0.9 * (j % 2), Q * (i + 0.22 + 0.2 * j) / 6)
            B.bush(k, x, y, ZL + 0.3, 1.4, 1.8, 5 * i + j)
        x, y = pt(R + 6.2, Q * (i + 0.85) / 6)
        B.tree(k, x, y, 4.4, 1.6, 40 + i, ZL + 0.3)


def plaza(k):
    """人の通る所と、前の角の広場、裏の植え込み"""
    e = 0.03
    sector(k, "porch", RP - 1.5, RP + 2.7, 0, Z0 + 0.025)
    B.poly(k, "path", [pt(RP + 0.5, Q * 0.38), (S - e, 37.0), (S - e, S - e), (37.0, S - e), pt(RP + 0.5, Q * 0.62)], 0, Z0 + 0.06)
    c = O + (RP - 1) * math.sin(Q * 2.5 / 14)             # 弧の両脇の入口から道まで
    for q in ((44.0, S - e, c - 1.9, c + 1.9), (c - 1.9, c + 1.9, 44.0, S - e)):
        B.walkway(k, *q, "path", 0.053)
    for q in ((2.2, A0 + 0.1, 2.2, A1), (A0 + 0.1, A1, 2.2, A0 + 0.1), (A1, 48.6, 5.4, O + 0.1), (5.4, O + 0.1, A1, 48.6)):   # 裏
        B.walkway(k, *q, h=0.02)
    for q in ((16.6, 25.0, e, A0), (e, A0, 16.6, 25.0), (40.3, 44.3, e, O), (e, O, 40.3, 44.3)):
        B.walkway(k, *q, "path", 0.053)
    front, rear = (((3.6, 16.6), (23.8, 35.4)), (39.2,)), (((3.6, 14.8), (28.4, 38.6), (46.0, 50.4)), (26.6,))
    B.streetside(k, {"+y": front, "+x": front, "-y": rear, "-x": rear}, 250)
    k.rod("kerb", 43.8, 43.8, 0, Z0 + 0.5, 3.1, n=40)
    k.rod("lawn", 43.8, 43.8, 0, Z0 + 0.56, 2.7, n=40)
    for i in range(7):                                    # 低い株（入口を隠さない）
        r = 1.6 if i else 0.0
        B.bush(k, 43.8 + r * math.cos(i * math.pi / 3), 43.8 + r * math.sin(i * math.pi / 3), Z0 + 0.4, 0.95, 1.5 if i else 2.0, 83 + i)
    B.street_trees(k, ((45.4, 50.4), (50.4, 45.4), (47.0, 4.4), (4.4, 47.0)), 80, 5.4, 1.6)
