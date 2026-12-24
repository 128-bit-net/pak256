"""案 A: 通りに沿う 3 階建ての店の列（1×3。#1071）の Blender モデル。1 階が店先、上が住まい。MIT License。

7 軒が壁を接して並ぶ。軒ごとに壁の色・窓・庇・屋根を変え、升の境（x = 26.4・52.8）を軒の境に合わせる。両端の店は角を回って横にも店先を出す。
裏（−y）は勝手口・台所の張り出し・物干しのあるバルコニー・裏庭と通路。部品と座標は parts_shapes.py。
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import parts_shapes as S  # noqa: E402
from parts_shapes import Z0, H, TILE, spread, storefront, walls, win  # noqa: E402

VARIANTS = S.VARIANTS
CELL, ORIGIN_Y = 512, 320
TILES = (3 * TILE / 2, TILE / 2, 3, 1)
SITE = (3, 1)

YF, YB = 18.8, 7.0          # 通りの側の壁・裏の壁
Z1, Z2, Z3 = 4.1, 7.25, 10.3   # 2 階の床・3 階の床・壁の上端


def build(variant):
    global TILES
    k, TILES = S.begin("row_shops", 3, 1, variant)
    k.box("paveB", 0.06, 3 * TILE - 0.06, 0.06, TILE - 0.06, 0, Z0)
    unit_cafe(k, 1.9, 13.9)
    unit_gable(k, 13.9, 26.4)
    unit_mint(k, 26.4, 35.0)
    unit_tile(k, 35.0, 43.8)
    unit_book(k, 43.8, 52.8)
    unit_mansard(k, 52.8, 64.6)
    unit_corner(k, 64.6, 76.6)
    street(k)
    back(k)
    k.flush()
    return k.P


# ---------- 共通 ----------
def shop(k, W, u0, u1, frame, doors, panes, seed, board, band, fabric=None, wood=None, light="entrance"):
    """1 階: 両脇の柱・店先・看板の板・庇"""
    pier = wood or "stone"
    for q in (u0, u1 - 0.5):
        W.box(pier, q, q + 0.5, -0.05, 0.16, 0.0, Z1 - 0.95)
    storefront(W, u0 + 0.5, u1 - 0.5, Z0 + 0.05, Z1 - 0.95, frame, panes, doors, seed=seed, light=light)
    W.box(pier, u0, u1, -0.05, 0.14, Z1 - 0.95, Z1)
    S.sign(W, u0 + 0.35, u1 - 0.35, Z1 - 0.86, Z1 - 0.08, board, band, 0.24)
    if fabric:
        S.awning(W, u0 + 0.45, u1 - 0.45, Z1 - 0.95, 1.20, 0.50, *fabric)


def body(k, x0, x1, mt, zt=Z3, yb=YB, yf=YF):
    k.box("stone_d", x0 + 0.02, x1 - 0.02, yb - 0.08, yf + 0.06, 0, Z0 + 0.35)
    k.box(mt, x0, x1, yb, yf, 0, zt)
    return walls(k, (x0, x1, yb, yf))


def rear(k, W, us, seed, frame="sash_w", lit=(), balcony=None, door_u=None, zs=(Z1, Z2), w=1.3, leaf="door"):
    """裏の壁: 勝手口・台所の窓・上の階の窓・縦樋。balcony = (u0, u1): 物干しのあるバルコニー（2・3 階）"""
    d = door_u if door_u is not None else us[0]
    S.door(W, d, Z0 + 0.15, 1.0, 2.05, leaf=leaf, canopy="white", light="entrance")
    for i, u in enumerate(us):
        if abs(u - d) > 1.4:
            win(W, u, 1.35, w, 1.35, 2, 1, frame, cur=seed + i)
    for j, z in enumerate(zs):
        for i, u in enumerate(us):
            light = "warm" if (j, i) in lit else None
            if balcony and balcony[0] < u < balcony[1]:
                win(W, u, z + 0.15, 1.7, 2.1, 2, 1, frame, sill=None, cur=seed + 7 * i + j, light=light)
            else:
                win(W, u, z + 0.95, w, 1.5, 2, 1, frame, cur=seed + 7 * i + j + 3, light=light)
        if balcony:
            S.balcony(W, *balcony, z + 0.02, 1.35, "white", "coping")
            a, b = balcony
            for n, c in enumerate(("ivory", "blue", "ivory", "red", "yellow")[: int((b - a) / 0.9)]):       # 干した布（腰壁の上に見える）
                if (n + j + seed) % 3:
                    q = a + 0.35 + n * 0.85
                    W.box(c, q, q + 0.62, 0.93, 0.99, z + 0.75, z + 1.80)
            W.box("steel", a + 0.1, b - 0.1, 0.92, 1.0, z + 1.75, z + 1.85)
    S.pipe(W, 0.35, Z0, zs[-1] + 2.6)


def roof_units(k, x, y, z, n=2):
    for i in range(n):
        H.hvac(k, x + i * 1.75, x + i * 1.75 + 1.4, y, y + 1.2, z, z + 1.15, 1)


# ---------- 7 軒 ----------
def unit_cafe(k, x0, x1):
    """左の角の喫茶店: クリーム色の漆喰、緑のよろい戸、赤と白の庇、屋上の庭"""
    ws = body(k, x0, x1, "cream")
    F_, W_ = ws["+y"], ws["-x"]
    L = F_.L
    shop(k, F_, 0, L, "frame_g", (L / 2,), 5, 1, "ivory", "green", ("red", "ivory", 0.95))
    n = W_.L
    shop(k, W_, n - 7.6, n, "frame_g", (), 3, 2, "ivory", "green", ("red", "ivory", 0.95))
    for j, z in enumerate((Z1, Z2)):
        for i, u in enumerate(spread(0.4, L - 0.4, 4)):
            win(F_, u, z + 0.80, 1.15, 1.75, 2, 2, cur=11 + i + 9 * j, light="warm" if (j, i) in ((0, 1), (1, 3)) else None)
            S.shutters(F_, u, z + 0.80, 1.15, 1.75, "frame_g")
            if j == 0:
                S.flower_box(F_, u, z + 0.62, 1.5)
        for i, u in enumerate(spread(0.4, n - 0.4, 4)):
            win(W_, u, z + 0.80, 1.15, 1.75, 2, 2, cur=31 + i + 9 * j, light="warm" if (j, i) in ((0, 2), (1, 0)) else None)
            S.shutters(W_, u, z + 0.80, 1.15, 1.75, "frame_g", 0.45)
    win(W_, 1.9, 1.35, 1.3, 1.4, 2, 1, cur=5)
    for W in (F_, W_):
        W.box("wstone", 0, W.L, -0.02, 0.12, Z2 - 0.10, Z2 + 0.14)
    k.box("wstone", x0 - 0.30, x1 - 0.01, YB - 0.30, YF + 0.30, Z3 - 0.28, Z3)
    S.parapet(k, (x0, x1, YB, YF), Z3, 0.75, "cream", "wstone")
    rear(k, ws["-y"], spread(0.3, L - 0.3, 4), 3, lit={(0, 1)}, door_u=1.8)
    # 屋上の庭: 板の床・パラソル・植え込み・つる棚
    k.box("decking", x0 + 0.6, x0 + 7.2, YF - 7.4, YF - 0.6, Z3, Z3 + 0.10)
    S.planter(k, x0 + 0.5, x0 + 7.2, YF - 1.35, YF - 0.45, Z3 + 0.1, 0.55, "wood_l", 3, "flower")
    S.planter(k, x0 + 0.5, x0 + 1.4, YF - 7.2, YF - 1.6, Z3 + 0.1, 0.55, "wood_l", 4)
    S.parasol(k, x0 + 3.6, YF - 3.4, Z3 + 0.1, 1.4, "ivory", "orange")
    for x in (x0 + 2.0, x0 + 7.0):
        for y in (YF - 7.2, YF - 5.2):
            k.box("wood_l", x - 0.09, x + 0.09, y - 0.09, y + 0.09, Z3, Z3 + 2.3)
    for i in range(7):
        y = YF - 7.4 + i * 0.40
        k.box("wood_l", x0 + 1.6, x0 + 7.4, y - 0.08, y + 0.08, Z3 + 2.3, Z3 + 2.46)
    for x in (x0 + 2.0, x0 + 7.0):
        k.box("wood_l", x - 0.08, x + 0.08, YF - 7.5, YF - 4.9, Z3 + 2.2, Z3 + 2.32)
    S.stair_head(k, x1 - 3.9, x1 - 1.0, YB + 1.0, YB + 3.8, Z3 + 0.04, 2.3, "cream", "-x")


def unit_gable(k, x0, x1):
    """赤れんがの切妻（妻が通りを向く）。白い石のまぐさ、三角の破風に丸窓"""
    ws = body(k, x0, x1, "redbrick", 9.9)
    W, B, L = ws["+y"], ws["-y"], x1 - x0
    zr = 14.6
    for w in (W, B):
        w.prism("redbrick", [(0.01, 9.9), (L - 0.01, 9.9), (L / 2, zr - 0.1)], -0.45, 0.0)
        for s in (-1, 1):                                # 破風の笠石
            e = L / 2 + s * (L / 2 + 0.25)
            w.prism("wstone", [(e, 9.72), (e, 10.10), (L / 2, zr + 0.42), (L / 2, zr + 0.0)], -0.50, 0.14 - 0.01 * s)
            q = sorted((L / 2 + s * (L / 2 - 0.35), L / 2 + s * (L / 2 + 0.25)))
            w.box("wstone", *q, -0.52, 0.20, 9.45, 10.05)
        w.box("wstone", L / 2 - 0.42, L / 2 + 0.42, -0.52, 0.18, zr - 0.05, zr + 0.75)
        w.cap(L / 2 - 0.42, L / 2 + 0.42, -0.52, 0.18, zr + 0.75, 0.16)
    S.gable_y(k, "tile_s", x0, x1, YB + 0.35, YF - 0.35, 9.9, zr, over=0.05, end=0.0, pitch=0.66)
    shop(k, W, 0, L, "frame_d", (L * 0.24,), 6, 5, "wine", "yellow", None, "stone")
    S.awning(W, 0.45, L - 0.45, Z1 - 0.95, 1.20, 0.50, "green", "green")
    for j, z in enumerate((Z1, Z2 - 0.1)):
        for i, u in enumerate(spread(0.5, L - 0.5, 4)):
            win(W, u, z + 0.75, 1.35, 1.55, 2, 2, arch=0.30, lintel="wstone", cur=50 + i + 5 * j, light="warm" if (j, i) in ((0, 3), (1, 1)) else None)
        W.box("wstone", 0.0, L, -0.02, 0.10, z - 0.02 if j else z + 0.02, z + 0.22)
    c, zc = L / 2, 11.75
    W.prism("wstone", [(c + 0.92 * math.cos(math.pi * i / 8), zc + 0.92 * math.sin(math.pi * i / 8)) for i in range(16)], -0.05, 0.08)
    W.prism("glass_hi", [(c + 0.62 * math.cos(math.pi * i / 8), zc + 0.62 * math.sin(math.pi * i / 8)) for i in range(16)], -0.05, 0.10)
    W.box("sash_w", c - 0.06, c + 0.06, 0.0, 0.13, zc - 0.6, zc + 0.6)
    W.box("sash_w", c - 0.6, c + 0.6, 0.0, 0.13, zc - 0.06, zc + 0.06)
    for s in (-1, 1):
        win(W, c + s * 2.6, 10.25, 0.85, 1.0, 1, 1, lintel="wstone", cur=None)
    rear(k, B, spread(0.4, L - 0.4, 4), 8, lit={(1, 2)}, balcony=(4.2, L - 0.5), zs=(Z1, Z2 - 0.1))
    win(B, L / 2, 10.9, 1.2, 1.2, 2, 1, lintel="wstone")
    k.box("redbrick", x1 - 3.7, x1 - 2.6, YB + 2.6, YB + 3.9, 11.0, 14.7)
    k.box("wstone", x1 - 3.85, x1 - 2.45, YB + 2.45, YB + 4.05, 14.7, 14.95)
    for i in (0, 1):
        k.rod("terra", x1 - 3.15, YB + 2.95 + i * 0.6, 14.95, 15.45, 0.22, 0.17, 8)
    k.cap(x1 - 3.85, x1 - 2.45, YB + 2.45, YB + 4.05, 14.95, 0.12)


def unit_mint(k, x0, x1):
    """薄緑のタイルの細い店: 2・3 階を通す出窓 2 つ、黄色い看板、屋上に水槽"""
    zt = 11.0
    ws = body(k, x0, x1, "mint", zt)
    W, L = ws["+y"], x1 - x0
    shop(k, W, 0, L, "alu", (L * 0.72,), 4, 9, "yellow", "navy")
    W.box("alu", 0.2, L - 0.2, 0.0, 1.45, Z1 - 1.14, Z1 - 0.95)
    W.cap(0.2, L - 0.2, 0.26, 1.45, Z1 - 0.95)
    for i, u in enumerate(spread(0.25, L - 0.25, 2)):
        W.box("ivory", u - 1.6, u + 1.6, 0.0, 0.80, Z1 + 0.35, Z2 + 2.85)
        O = W.sub(u - 1.6, u + 1.6, 0.80)
        for j, z in enumerate((Z1, Z2)):
            win(O, 1.6, z + 0.85, 2.6, 1.75, 3, 1, sill=None, cur=70 + i + 3 * j, light="warm" if (j, i) in ((1, 0),) else None)
            for side in (S.Wall(k, W.at(u + 1.6, 0.8), W.at(u + 1.6, 0.0)), S.Wall(k, W.at(u - 1.6, 0.0), W.at(u - 1.6, 0.8))):
                side.box("glass_lo", 0.14, 0.66, 0.0, 0.03, z + 0.85, z + 2.6)
        O.box("mint", 0.0, 3.2, -0.02, 0.05, Z2 - 0.20, Z2 + 0.45)
        W.box("wstone", u - 1.75, u + 1.75, 0.0, 0.95, Z2 + 2.85, Z2 + 3.05)
        W.cap(u - 1.75, u + 1.75, 0.0, 0.95, Z2 + 3.05, 0.16)
        W.box("wstone", u - 1.7, u + 1.7, 0.0, 0.88, Z1 + 0.18, Z1 + 0.36)
    S.blade_sign(W, L - 0.28, Z1 + 0.6, Z2 + 2.2, 0.95, "yellow", "navy")
    S.parapet(k, (x0, x1, YB, YF), zt, 0.55, "mint", "wstone")
    S.tank(k, x0 + 2.4, YB + 3.0, zt + 0.04, 1.1, 1.7, 0.6)
    roof_units(k, x0 + 4.7, YB + 2.0, zt + 0.04)
    k.box("sky", x0 + 2.4, x0 + 6.2, YF - 5.2, YF - 3.0, zt, zt + 0.45)
    k.cap(x0 + 2.4, x0 + 6.2, YF - 5.2, YF - 3.0, zt + 0.45, 0.14)
    rear(k, ws["-y"], spread(0.3, L - 0.3, 3), 12, lit={(1, 0)}, leaf="frame_b", door_u=1.7)


def unit_tile(k, x0, x1):
    """白い漆喰に赤い瓦（棟は通りと平行）と屋根窓。青い縞の庇の果物屋"""
    ze, zr = 9.9, 13.9
    ws = body(k, x0, x1, "white_w", ze)
    W, B, L = ws["+y"], ws["-y"], x1 - x0
    for w in (ws["+x"], ws["-x"]):
        w.prism("white_w", [(0, ze - 0.02), (w.L, ze - 0.02), (w.L / 2, zr - 0.1)], -0.4, 0.0)
    S.gable_x(k, "tile_r", x0, x1, YB, YF, ze, zr, over=0.55, end=0.02, pitch=0.66)
    shop(k, W, 0, L, "white", (L * 0.30,), 4, 14, "ivory", "blue", ("blue", "ivory", 0.95))
    for j, z in enumerate((Z1, Z2 - 0.1)):
        for i, u in enumerate(spread(0.3, L - 0.3, 3)):
            win(W, u, z + 0.80, 1.25, 1.6, 2, 2, frame="frame_b", cur=90 + i + 4 * j, light="warm" if (j, i) in ((0, 2), (1, 0)) else None)
            if j == 1:
                S.flower_box(W, u, z + 0.62, 1.6, "flower")
    W.box("wstone", 0, L, -0.02, 0.10, Z2 - 0.18, Z2 + 0.04)
    D = W.sub(0, L, -1.55)
    for u in spread(0.6, L - 0.6, 2):
        S.dormer(k, D, u, ze + 0.95, 1.85, 1.65, 2.8, "tile_r", "white_w", cur=int(u))
    rear(k, B, spread(0.3, L - 0.3, 3), 15, lit={(0, 2)}, balcony=(0.7, L - 3.1), door_u=L - 1.7, zs=(Z1, Z2 - 0.1), frame="frame_b")
    k.box("white_w", x0 + 1.2, x0 + 2.2, YB + 3.0, YB + 4.1, 11.5, 14.4)
    k.box("coping", x0 + 1.05, x0 + 2.35, YB + 2.85, YB + 4.25, 14.4, 14.62)
    k.cap(x0 + 1.05, x0 + 2.35, YB + 2.85, YB + 4.25, 14.62, 0.12)


def unit_book(k, x0, x1):
    """砂色のれんがの店: 3 連の縦長の窓を白い付け柱で割り、上に段のついた飾りの壁。木の店先"""
    zt = 10.6
    ws = body(k, x0, x1, "sand", zt)
    W, L = ws["+y"], x1 - x0
    shop(k, W, 0, L, "frame_w", (L / 2,), 5, 21, "navy", "yellow", ("wine", "wine"), "frame_w")
    us = spread(0.55, L - 0.55, 3)
    for i, u in enumerate(us):
        for j, z in enumerate((Z1, Z2)):
            win(W, u, z + 0.65, 1.55, 1.75 if j == 0 else 1.55, 2, 2, "frame_d", sill="wstone" if j == 0 else None, arch=0.0 if j == 0 else 0.55, cur=110 + i + 4 * j,
                light="warm" if (j, i) in ((0, 0), (1, 2)) else None)
        W.box("terra", u - 0.78, u + 0.78, 0.0, 0.08, Z2 + 0.02, Z2 + 0.45)
    for u in (0.35, *[(us[i] + us[i + 1]) / 2 for i in range(2)], L - 0.35):
        W.box("wstone", u - 0.24, u + 0.24, 0.0, 0.20, Z1 + 0.15, zt - 0.35)
        W.box("wstone", u - 0.34, u + 0.34, 0.0, 0.28, zt - 0.75, zt - 0.35)
    W.box("wstone", 0.01, L - 0.01, -0.02, 0.40, zt - 0.35, zt + 0.01)
    W.cap(0, L, 0.02, 0.40, zt, 0.12, 0.0)
    S.parapet(k, (x0, x1, YB, YF), zt, 0.65, "sand", "wstone")
    W.box("sand", L * 0.28, L * 0.72, -0.34, 0.06, zt + 0.55, zt + 1.55)
    W.box("wstone", L * 0.28 - 0.12, L * 0.72 + 0.12, -0.42, 0.16, zt + 1.55, zt + 1.75)
    W.cap(L * 0.28 - 0.12, L * 0.72 + 0.12, -0.42, 0.16, zt + 1.75)
    c = L / 2
    W.prism("wstone", [(c + 0.40 * math.cos(math.pi * i / 6), zt + 1.0 + 0.40 * math.sin(math.pi * i / 6)) for i in range(12)], 0.0, 0.14)
    rear(k, ws["-y"], spread(0.3, L - 0.3, 3), 22, lit={(1, 1)}, frame="frame_d", door_u=1.8)
    S.solar(k, x0 + 1.0, x1 - 1.0, YB + 4.3, YF - 2.2, zt + 0.04, 3, 3)
    S.stair_head(k, x0 + 0.9, x0 + 3.5, YB + 0.9, YB + 3.4, zt + 0.04, 2.2, "sand", "+x")
    roof_units(k, x0 + 5.2, YB + 1.6, zt + 0.04, 1)


def unit_mansard(k, x0, x1):
    """青灰の漆喰: 3 階が急なスレートの屋根の中（屋根窓 3 つ）。2 階に通しのバルコニー"""
    ze = 7.5
    ws = body(k, x0, x1, "bluegrey", ze)
    W, B, L = ws["+y"], ws["-y"], x1 - x0
    r = (x0, x1, YB, YF)
    shop(k, W, 0, L, "white", (L * 0.36,), 5, 27, "ivory", "teal", ("teal", "ivory", 0.95))
    for i, u in enumerate(spread(0.4, L - 0.4, 4)):
        win(W, u, Z1 + 0.15, 1.35, 2.35, 2, 2, sill=None, lintel="wstone", cur=130 + i, light="warm" if i == 2 else None)
    S.balcony(W, 0.6, L - 0.6, Z1 + 0.10, 0.95, "rail_g", "wstone", 0.95, 0.10, True)
    for q in (0.01, L - 0.56):
        W.box("wstone", q, q + 0.55, 0.0, 0.14, Z1, ze)
    k.box("wstone", x0 + 0.01, x1 - 0.01, YB - 0.35, YF + 0.35, ze, ze + 0.32)
    k.cap(x0 + 0.01, x1 - 0.01, YF - 0.05, YF + 0.35, ze + 0.32, 0.12, 0.0)
    zt, q = 11.1, 1.5
    zb = ze + 0.32
    S.courses(k, "tile_s", (x0, YF + 0.05, zb), (x1, YF + 0.05, zb), (x1, YF - q, zt), (x0, YF - q, zt), 0.6)
    S.courses(k, "tile_s", (x0, YB - 0.05, zb), (x1, YB - 0.05, zb), (x1, YB + q, zt), (x0, YB + q, zt), 0.6)
    for w in (ws["+x"], ws["-x"]):                       # 隣との境の壁
        w.prism("bluegrey", [(0.05, ze), (w.L - 0.05, ze), (w.L - q + 0.02, zt + 0.45), (q - 0.02, zt + 0.45)], -0.42, 0.012)
        w.box("wstone", q - 0.15, w.L - q + 0.15, -0.48, 0.05, zt + 0.45, zt + 0.60)
        w.cap(q - 0.15, w.L - q + 0.15, -0.48, 0.05, zt + 0.60, 0.12)
    k.box("tile_s", x0 + 0.42, x1 - 0.42, YB + q - 0.1, YF - q + 0.1, zb, zt)
    k.box("trim", x0 + 0.42, x1 - 0.42, YB + q - 0.22, YF - q + 0.22, zt - 0.06, zt + 0.16)
    k.box("deck", x0 + 0.44, x1 - 0.44, YB + q + 0.1, YF - q - 0.1, zt, zt + 0.20)
    k.cap(x0 + 0.44, x1 - 0.44, YB + q - 0.2, YF - q + 0.2, zt + 0.18, 0.20)
    D = W.sub(0, L, -0.18)
    for i, u in enumerate(spread(0.5, L - 0.5, 3)):
        S.dormer(k, D, u, zb + 0.35, 1.9, 1.95, 1.6, "tile_s", "white", light="warm" if i == 0 else None, cur=140 + i)
    D = B.sub(0, L, -0.18)
    for i, u in enumerate(spread(0.5, L - 0.5, 3)):
        S.dormer(k, D, u, zb + 0.35, 1.9, 1.95, 1.6, "tile_s", "white", cur=150 + i)
    rear(k, B, spread(0.4, L - 0.4, 4), 28, lit={(0, 3)}, balcony=(0.8, 5.8), zs=(Z1,), door_u=L - 2.0)
    roof_units(k, x0 + 3.0, YB + 4.2, zt + 0.2)
    k.box("bluegrey", x1 - 2.8, x1 - 1.5, YB + 4.0, YB + 5.4, zt, zt + 1.7)
    k.box("wstone", x1 - 2.95, x1 - 1.35, YB + 3.85, YB + 5.55, zt + 1.7, zt + 1.92)
    for i in (0, 1):
        k.rod("terra", x1 - 2.15, YB + 4.4 + i * 0.6, zt + 1.92, zt + 2.4, 0.22, 0.17, 8)


def unit_corner(k, x0, x1):
    """右の角の店: ばら色の壁、角に円い塔と緑青の屋根、横（+x）にも店先"""
    ws = body(k, x0, x1, "rose", Z3)
    F_, E, L = ws["+y"], ws["+x"], x1 - x0
    r, cx, cy = 2.75, x1 - 1.5, YF - 1.5
    shop(k, F_, 0, L - 3.6, "frame_b", (L * 0.33,), 4, 33, "ivory", "wine", ("orange", "ivory", 0.95))
    shop(k, E, 4.2, 9.0, "frame_b", (), 3, 34, "ivory", "wine", ("orange", "ivory", 0.95))
    n = 20
    for z0, z1, rr, mt in ((0, 0.65, r + 0.10, "stone_d"), (0.6, Z3 + 0.9, r, "rose"), (Z1 - 0.95, Z1 - 0.05, r + 0.16, "ivory"), (Z1 - 0.62, Z1 - 0.36, r + 0.20, "wine"), (Z2 - 0.12, Z2 + 0.14, r + 0.14, "wstone"),
                           (Z3 + 0.55, Z3 + 0.95, r + 0.30, "wstone")):
        k.rod(mt, cx, cy, z0, z1, rr, n=n)
    p = S.disc_poly(cx, cy, r + 0.005, n, math.pi / n)
    for i in range(n):                                   # 円い塔の窓: 画面から見える向きと裏の、壁に埋まらない面だけ
        a, b = p[(i + 1) % n], p[i]
        mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
        if mx < x1 - 0.2 and my < YF - 0.2:
            continue
        w = S.Wall(k, a, b)
        if mx < x1 + 0.1 and my > YF or mx > x1 or my > YF:
            if i % 2 == 0:
                w.box(k.lit("shop_lo", "entrance"), 0.10, w.L - 0.10, 0.0, 0.03, 0.85, 2.1)
                w.box(k.lit("shop_hi", "entrance"), 0.10, w.L - 0.10, 0.0, 0.03, 2.1, Z1 - 1.05)
                for j, z in enumerate((Z1, Z2)):
                    win(w, w.L / 2, z + 0.75, w.L - 0.22, 1.75, 1, 2, sill=None, fw=0.09, light="warm" if (i // 2 + j) % 5 == 0 else None)
            else:
                w.box(k.lit("shop_hi", "entrance"), 0.10, w.L - 0.10, 0.0, 0.03, 0.85, Z1 - 1.05)
                for z in (Z1, Z2):
                    w.box("wstone", w.L / 2 - 0.16, w.L / 2 + 0.16, 0.0, 0.07, z + 0.35, z + 2.75)
    zb = Z3 + 0.95
    for i in range(6):                                   # 反りのある円錐の屋根（緑青）
        f0, f1 = i / 6, (i + 1) / 6
        r0, r1 = (r + 0.36) * (1 - f0) ** 1.25 + 0.05, (r + 0.36) * (1 - f1) ** 1.25 + 0.05
        k.rod("copper_d", cx, cy, zb + 4.3 * f0 - 0.02, zb + 4.3 * f0 + 0.10, r0 + 0.10, n=n)
        k.rod("copper", cx, cy, zb + 4.3 * f0 + 0.10, zb + 4.3 * f1 + 0.02, r0 + 0.10, r1, n=n)
        if k.snowy and i < 5:
            k.rod("snow", cx, cy, zb + 4.3 * f0 + 0.30, zb + 4.3 * f1 + 0.10, r0 * 0.92 + 0.12, r1 + 0.06, n=n)
    k.rod("brass", cx, cy, zb + 4.2, zb + 5.0, 0.18, 0.08, 8)
    for j, z in enumerate((Z1, Z2)):
        for i, u in enumerate(spread(0.4, L - 4.4, 3)):
            win(F_, u, z + 0.75, 1.3, 1.75, 2, 2, lintel="wstone", cur=170 + i + 4 * j, light="warm" if (j, i) == (0, 1) else None)
        for i, u in enumerate((5.2, 7.4, 9.8)):
            win(E, u, z + 0.75, 1.3, 1.75, 2, 2, lintel="wstone", cur=180 + i + 4 * j, light="warm" if (j, i) == (1, 1) else None)
    S.door(E, 10.3, Z0 + 0.15, 1.05, 2.1, "frame_b", canopy="copper", light="entrance")
    for W in (F_, E):
        W.box("wstone", 0, W.L, -0.02, 0.12, Z2 - 0.12, Z2 + 0.12)
    k.box("wstone", x0 + 0.01, x1 + 0.30, YB - 0.30, YF + 0.30, Z3 - 0.30, Z3)
    S.parapet(k, (x0, x1, YB, YF), Z3, 0.70, "rose", "wstone")
    rear(k, ws["-y"], spread(0.4, L - 0.4, 4), 37, lit={(0, 0)}, balcony=(4.0, L - 0.7), door_u=1.6)
    S.stair_head(k, x0 + 0.9, x0 + 3.7, YB + 0.9, YB + 3.5, Z3 + 0.04, 2.3, "rose", "+x")
    roof_units(k, x0 + 5.0, YB + 1.8, Z3 + 0.04, 2)
    S.planter(k, x0 + 1.0, x0 + 6.2, YF - 2.0, YF - 0.9, Z3 + 0.04, 0.5, "wood_l", 41, "flower")


# ---------- 外 ----------
def street(k):
    """通りの側の歩道: 明るい敷石・縁の帯・街路樹・街灯・ベンチ・店の前の台とパラソル"""
    W = 3 * TILE
    k.box("clearA", 0.02, W - 0.02, YF - 0.1, 25.4, 0, Z0 + 0.03)
    k.box("clearD", 0.02, W - 0.02, 25.4, 26.38, 0, Z0 + 0.05)
    k.box("clearA", 0.02, 2.2, YB - 1.0, YF - 0.1, 0, Z0 + 0.03)
    k.box("clearA", W - 2.9, W - 0.02, YB - 1.0, YF - 0.1, 0, Z0 + 0.03)
    for i, x in enumerate((7.9, 20.2, 32.6, 46.6, 59.0, 71.4)):
        S.street_tree(k, x, 24.0, 5.0 + 0.3 * (i % 3), 1.45 + 0.1 * (i % 2), 201 + i)
    for x in (14.2, 39.6, 65.0):
        S.lamp(k, x, 24.6, 4.2)
    for x in (17.2, 43.0, 62.0):
        S.bench(k, x, 24.3)
    for x, b in ((4.0, "red"), (11.6, "red")):
        S.parasol(k, x, 22.4, Z0, 1.35, "ivory", b)
    S.crates(k, 38.8, 43.0, 20.55, 21.7, 3)
    S.crates(k, 16.0, 24.8, 20.45, 21.3, 9)
    for x in (54.0, 63.2):
        S.planter(k, x, x + 1.1, 20.6, 21.7, Z0, 0.55, "copper", int(x), "flower")
    for x in (27.0, 34.0, 52.0):
        S.planter(k, x - 0.1, x + 0.9, 20.7, 21.7, Z0, 0.5, "wood_l", int(x) + 3)


def back(k):
    """裏: 通路（車が通る）・台所の張り出し・ごみ箱・植え込み・社用車"""
    W = 3 * TILE
    k.box("lane", 0.02, W - 0.02, 0.02, 3.2, 0, Z0 + 0.03)
    for x0, x1, mt in ((7.6, 13.0, "cream"), (28.0, 33.8, "white_w"), (45.8, 52.0, "sand"), (72.2, 76.0, "rose")):
        k.box(mt, x0, x1, 4.4, YB, 0, 3.0)
        S.parapet(k, (x0, x1, 4.4, YB + 0.25), 3.0, 0.28, mt, "coping", 0.22)
        B = walls(k, (x0, x1, 4.4, YB))["-y"]
        win(B, B.L * 0.68, 1.1, 1.3, 1.2, 2, 1)
        S.door(B, B.L * 0.24, Z0 + 0.1, 0.95, 2.0, "door", light="entrance", step=False)
    H.bins(k, 16.6, 4.6, 3)
    H.bins(k, 55.0, 4.6, 2)
    for i, (x0, x1) in enumerate(((22.0, 25.6), (36.0, 39.6), (58.4, 63.4), (2.4, 6.6))):
        k.box("soil2", x0, x1, 4.2, 5.4, 0, Z0 + 0.10)
        k.hedge(x0, x1, 4.2, 5.4, 0.9, 80 + i)
    S.street_tree(k, 41.6, 4.9, 4.6, 1.35, 230, "soil2")
    S.street_tree(k, 67.4, 4.9, 4.8, 1.4, 233, "soil2")
    k.car(19.6, 1.6, (1, 0), 4, True)
    k.car(49.0, 1.6, (1, 0), 1)
    k.car(70.0, 1.6, (-1, 0), 2)
