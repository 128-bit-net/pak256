"""店の列（3×1 升。#1052）の Blender モデル。3 階建ての 7 軒が壁を接して並び、1 階が店先、上が住まい。MIT License。

軒ごとに壁の色・窓・庇・屋根を変え、升の境（x = 26.4・52.8）を軒の境に合わせる。長い 2 面（+y の通りの側・−y の裏の側）は両方とも店先で、
裏の側は日よけと看板を少なめにする。両端の妻（−x・+x）にも店先・入口・窓を付ける。部品と座標は parts_blocks.py。
元の案は docs/records/2026-12-24_town-shapes-ideas/row_shops.py。
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import parts_blocks as S  # noqa: E402
from parts_blocks import Z0, H, TILE, spread, storefront, walls, win  # noqa: E402

VARIANTS = S.VARIANTS
CELL, ORIGIN_Y = 512, 320
TILES = (3 * TILE / 2, TILE / 2, 3, 1)

YF, YB = 18.8, 7.0          # 通りの側の壁・裏の壁
Z1, Z2, Z3 = 4.4, 7.5, 10.5   # 2 階の床・3 階の床・壁の上端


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
    pavement(k)
    street(k)
    back_street(k)
    k.flush()
    return k.P


# ---------- 共通 ----------
def shop(k, W, u0, u1, frame, doors, panes, seed, board=None, band=None, fabric=None, wood=None, light="entrance", ext=(0.0, 0.0)):
    """1 階: 両脇の柱・店先・看板の板（board が None なら、木か石の帯だけ）・庇。ext: 建物の角で、柱と帯を左・右へ伸ばす長さ（隣の面の壁と端がそろわないように）"""
    pier = wood or "stone"
    for q0, q1 in ((u0 - ext[0], u0 + 0.5), (u1 - 0.5, u1 + ext[1])):
        W.box(pier, q0, q1, -0.05, 0.16, 0.0, Z1 - 0.95)
    storefront(W, u0 + 0.5, u1 - 0.5, Z0 + 0.05, Z1 - 0.95, frame, panes, doors, seed=seed, light=light)
    W.box(pier, u0 - ext[0], u1 + ext[1], -0.05, 0.14, Z1 - 0.95, Z1)
    if board:
        S.sign(W, u0 + 0.35, u1 - 0.35, Z1 - 0.86, Z1 - 0.08, board, band, 0.24)
    else:
        W.box(frame, u0 + 0.35, u1 - 0.35, 0.0, 0.20, Z1 - 0.72, Z1 - 0.26)
    if fabric:
        S.awning(W, u0 + 0.45, u1 - 0.45, Z1 - 0.95, a=fabric[0], b=fabric[1], stripe=fabric[2] if len(fabric) > 2 else 1.0)


def body(k, x0, x1, mt, zt=Z3, yb=YB, yf=YF):
    k.box("stone_d", x0 + 0.02, x1 - 0.02, yb - 0.08, yf + 0.06, 0, Z0 + 0.35)
    k.box(mt, x0, x1, yb, yf, 0, zt)
    return walls(k, (x0, x1, yb, yf))


def rear(W, us, seed, frame="sash_w", lit=(), balconies=(), zs=(Z1, Z2), w=1.3, h=1.65, lintel="wstone", boxes=()):
    """裏の側の 2・3 階: 窓・縦樋。balconies = (階, u0, u1) の並び: 鉢を並べたバルコニー。boxes: 窓の下に花の箱を置く階"""
    for j, z in enumerate(zs):
        own = [b for b in balconies if b[0] == j]
        for i, u in enumerate(us):
            light = "warm" if (j, i) in lit else None
            if any(a < u < b for _, a, b in own):
                win(W, u, z + 0.15, 1.6, 2.2, 2, 1, frame, sill=None, cur=seed + 7 * i + j, light=light)
            else:
                win(W, u, z + 0.80, w, h, 2, 2, frame, lintel=lintel, cur=seed + 7 * i + j + 3, light=light)
                if j in boxes:
                    S.flower_box(W, u, z + 0.62, w + 0.35)
        for _, a, b in own:
            S.balcony(W, a, b, z + 0.02, 1.15, "rail_g", "coping", 0.95, 0.10, True)
            for n, u in enumerate(spread(a + 0.3, b - 0.3, max(2, round((b - a) / 1.6)))):
                if (n + seed) % 3:
                    W.box("terra", u - 0.24, u + 0.24, 0.55, 0.95, z, z + 0.75)
                    W.box("leaf1" if n % 2 else "leaf0", u - 0.36, u + 0.36, 0.46, 1.02, z + 0.70, z + 1.40)
    S.pipe(W, 0.26, Z0, zs[-1] + 2.6)


def roof_units(k, x, y, z, n=2):
    for i in range(n):
        H.hvac(k, x + i * 1.75, x + i * 1.75 + 1.4, y, y + 1.2, z, z + 1.15, 1)


# ---------- 7 軒 ----------
def unit_cafe(k, x0, x1):
    """左の角の喫茶店: クリーム色の漆喰、緑のよろい戸、赤と白の庇、屋上の庭"""
    ws = body(k, x0, x1, "cream")
    F_, W_ = ws["+y"], ws["-x"]
    L = F_.L
    shop(k, F_, 0, L, "frame_g", (L / 2,), 5, 1, "ivory", "green", ("red", "ivory", 0.95), ext=(0.12, 0.0))
    n = W_.L
    shop(k, W_, n - 7.6, n, "frame_g", (), 4, 2, "ivory", "green", ("red", "ivory", 0.95))
    for j, z in enumerate((Z1, Z2)):
        for i, u in enumerate(spread(0.4, L - 0.4, 4)):
            win(F_, u, z + 0.80, 1.15, 1.75, 2, 2, cur=11 + i + 9 * j, light="warm" if (j, i) in ((0, 1), (1, 3)) else None)
            S.shutters(F_, u, z + 0.80, 1.15, 1.75, "frame_g")
            if j == 0:
                S.flower_box(F_, u, z + 0.62, 1.5)
        for i, u in enumerate(spread(0.4, n - 0.4, 4)):
            win(W_, u, z + 0.80, 1.15, 1.75, 2, 2, cur=31 + i + 9 * j, light="warm" if (j, i) in ((0, 2), (1, 0)) else None)
            S.shutters(W_, u, z + 0.80, 1.15, 1.75, "frame_g", 0.45)
    S.door(W_, 2.1, Z0 + 0.15, 1.15, 2.2, "frame_g", canopy="copper", light="entrance")
    for W in (F_, W_):
        W.box("wstone", 0, W.L, -0.02, 0.12, Z2 - 0.10, Z2 + 0.14)
        S.brackets(W, 0.1, W.L - 0.1, Z3 - 0.28)
    k.box("wstone", x0 - 0.30, x1 - 0.01, YB - 0.30, YF + 0.30, Z3 - 0.28, Z3)
    S.parapet(k, (x0, x1, YB, YF), Z3, 0.75, "cream", "wstone", deck="roof_l")
    shop(k, ws["-y"], 0, L, "frame_g", (L * 0.36,), 6, 44, "ivory", "green", ext=(0.0, 0.12))
    rear(ws["-y"], spread(0.4, L - 0.4, 4), 3, lit={(0, 1)}, boxes=(1,))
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
    ws = body(k, x0, x1, "redbrick", 10.2)
    W, B, L = ws["+y"], ws["-y"], x1 - x0
    zr = 14.9
    for w in (W, B):
        w.prism("redbrick", [(0.01, 10.2), (L - 0.01, 10.2), (L / 2, zr - 0.1)], -0.45, 0.0)
        for s in (-1, 1):                                # 破風の笠石
            e = L / 2 + s * (L / 2 + 0.25)
            w.prism("wstone", [(e, 10.02), (e, 10.40), (L / 2, zr + 0.42), (L / 2, zr + 0.0)], -0.50, 0.14 - 0.01 * s)
            q = sorted((L / 2 + s * (L / 2 - 0.35), L / 2 + s * (L / 2 + 0.25)))
            w.box("wstone", *q, -0.52, 0.20, 9.75, 10.35)
        w.box("wstone", L / 2 - 0.42, L / 2 + 0.42, -0.52, 0.18, zr - 0.05, zr + 0.75)
        w.cap(L / 2 - 0.42, L / 2 + 0.42, -0.52, 0.18, zr + 0.75, 0.16)
    S.gable_y(k, "tile_s", x0, x1, YB + 0.35, YF - 0.35, 10.2, zr, over=0.05, end=0.0, pitch=0.66)
    shop(k, W, 0, L, "frame_d", (L * 0.24,), 6, 5, "wine", "yellow", ("green", "green"))
    for j, z in enumerate((Z1, Z2 - 0.1)):
        for i, u in enumerate(spread(0.5, L - 0.5, 4)):
            win(W, u, z + 0.75, 1.35, 1.55, 2, 2, arch=0.30, lintel="wstone", cur=50 + i + 5 * j, light="warm" if (j, i) in ((0, 3), (1, 1)) else None)
        W.box("wstone", 0.0, L, -0.02, 0.10, z - 0.02 if j else z + 0.02, z + 0.22)
    c, zc = L / 2, 12.10
    W.prism("wstone", [(c + 0.92 * math.cos(math.pi * i / 8), zc + 0.92 * math.sin(math.pi * i / 8)) for i in range(16)], -0.05, 0.08)
    W.prism("glass_hi", [(c + 0.62 * math.cos(math.pi * i / 8), zc + 0.62 * math.sin(math.pi * i / 8)) for i in range(16)], -0.05, 0.10)
    W.box("sash_w", c - 0.06, c + 0.06, 0.0, 0.13, zc - 0.6, zc + 0.6)
    W.box("sash_w", c - 0.6, c + 0.6, 0.0, 0.13, zc - 0.06, zc + 0.06)
    for s in (-1, 1):
        win(W, c + s * 2.6, 10.80, 0.85, 1.0, 1, 1, lintel="wstone", cur=None)
    shop(k, B, 0, L, "frame_d", (L * 0.74,), 6, 47, None, None, ("green", "ivory", 1.05))
    rear(B, spread(0.5, L - 0.5, 4), 8, lit={(1, 2)}, zs=(Z1, Z2 - 0.1), w=1.35, h=1.75, balconies=((0, 3.4, L - 3.4),))
    win(B, L / 2, 11.0, 1.5, 1.5, 2, 2, lintel="wstone")
    k.box("redbrick", x1 - 3.7, x1 - 2.6, YB + 2.6, YB + 3.9, 11.3, 14.9)
    k.box("wstone", x1 - 3.85, x1 - 2.45, YB + 2.45, YB + 4.05, 14.9, 15.15)
    for i in (0, 1):
        k.rod("terra", x1 - 3.15, YB + 2.95 + i * 0.6, 15.15, 15.60, 0.22, 0.17, 8)
    k.cap(x1 - 3.85, x1 - 2.45, YB + 2.45, YB + 4.05, 15.15, 0.12)


def unit_mint(k, x0, x1):
    """薄緑のタイルの細い店: 2・3 階を通す出窓 2 つ、黄色い看板、屋上に水槽"""
    zt = 11.2
    ws = body(k, x0, x1, "mint", zt)
    W, L = ws["+y"], x1 - x0
    shop(k, W, 0, L, "frame_b", (L * 0.68,), 4, 9, "yellow", "navy")
    W.box("alu", 0.2, L - 0.2, 0.0, 1.05, Z1 - 1.12, Z1 - 0.95)
    W.cap(0.2, L - 0.2, 0.26, 1.05, Z1 - 0.95)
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
    S.parapet(k, (x0, x1, YB, YF), zt, 0.55, "mint", "wstone", deck="roof_g")
    S.tank(k, x0 + 2.4, YB + 3.0, zt + 0.04, 1.1, 1.7, 0.6)
    roof_units(k, x0 + 4.7, YB + 2.0, zt + 0.04)
    S.skylight(k, x0 + 2.2, x0 + 6.4, YF - 5.4, YF - 2.8, zt + 0.04)
    B = ws["-y"]
    shop(k, B, 0, L, "frame_b", (L * 0.32,), 4, 51, "navy", "yellow")
    rear(B, spread(0.4, L - 0.4, 3), 12, lit={(1, 0)}, w=1.7, lintel=None)
    B.box("ivory", 0.02, L - 0.02, -0.02, 0.10, Z2 - 0.16, Z2 + 0.16)


def unit_tile(k, x0, x1):
    """白い漆喰に赤い瓦（棟は通りと平行）と屋根窓。青い縞の庇の果物屋"""
    ze, zr = 10.15, 14.1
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
    shop(k, B, 0, L, "white", (L * 0.68,), 4, 55)
    rear(B, spread(0.3, L - 0.3, 3), 15, lit={(0, 2)}, zs=(Z1, Z2 - 0.1), h=1.5, frame="frame_b", lintel=None, balconies=((1, 0.7, L - 3.1),), boxes=(0,))
    D = B.sub(0, L, -1.55)
    S.dormer(k, D, L / 2, ze + 0.95, 1.85, 1.65, 2.8, "tile_r", "white_w", cur=57)
    k.box("white_w", x0 + 1.2, x0 + 2.2, YB + 3.0, YB + 4.1, 11.7, 14.6)
    k.box("coping", x0 + 1.05, x0 + 2.35, YB + 2.85, YB + 4.25, 14.6, 14.82)
    k.cap(x0 + 1.05, x0 + 2.35, YB + 2.85, YB + 4.25, 14.82, 0.12)


def unit_book(k, x0, x1):
    """砂色のれんがの店: 3 連の縦長の窓を白い付け柱で割り、上に段のついた飾りの壁。木の店先"""
    zt = 10.85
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
    S.parapet(k, (x0, x1, YB, YF), zt, 0.65, "sand", "wstone", deck="roof_l")
    W.box("sand", L * 0.28, L * 0.72, -0.34, 0.06, zt + 0.55, zt + 1.55)
    W.box("wstone", L * 0.28 - 0.12, L * 0.72 + 0.12, -0.42, 0.16, zt + 1.55, zt + 1.75)
    W.cap(L * 0.28 - 0.12, L * 0.72 + 0.12, -0.42, 0.16, zt + 1.75)
    c = L / 2
    W.prism("wstone", [(c + 0.40 * math.cos(math.pi * i / 6), zt + 1.0 + 0.40 * math.sin(math.pi * i / 6)) for i in range(12)], 0.0, 0.14)
    B = ws["-y"]
    shop(k, B, 0, L, "frame_w", (L / 2,), 5, 61, "wine", "ivory", None, "frame_w")
    rear(B, spread(0.5, L - 0.5, 3), 22, lit={(1, 1)}, frame="frame_d", w=1.45)
    B.box("wstone", 0.02, L - 0.02, -0.02, 0.12, Z2 - 0.14, Z2 + 0.14)
    B.box("wstone", 0.02, L - 0.02, -0.02, 0.24, zt - 0.35, zt - 0.02)
    k.box("decking", x0 + 0.9, x1 - 0.9, YF - 6.9, YF - 2.0, zt, zt + 0.12)        # 屋上の庭（読書のテラス）
    S.planter(k, x0 + 0.9, x1 - 0.9, YF - 1.9, YF - 1.0, zt + 0.1, 0.55, "wood_l", 63, "flower")
    S.planter(k, x0 + 0.9, x0 + 1.8, YF - 6.8, YF - 2.4, zt + 0.1, 0.55, "wood_l", 65)
    S.parasol(k, x0 + 4.0, YF - 4.4, zt + 0.12, 1.3, "wine", "ivory")
    k.box("wood_l", x1 - 2.2, x1 - 1.5, YF - 5.6, YF - 3.2, zt + 0.1, zt + 0.6)
    S.stair_head(k, x0 + 0.9, x0 + 3.5, YB + 0.9, YB + 3.4, zt + 0.04, 2.2, "sand", "+x")
    roof_units(k, x0 + 5.2, YB + 1.6, zt + 0.04, 1)


def unit_mansard(k, x0, x1):
    """青灰の漆喰: 3 階が急なスレートの屋根の中（屋根窓 3 つ）。2 階に通しのバルコニー"""
    ze = 7.75
    ws = body(k, x0, x1, "bluegrey", ze)
    W, B, L = ws["+y"], ws["-y"], x1 - x0
    shop(k, W, 0, L, "white", (L * 0.36,), 5, 27, "ivory", "teal", ("teal", "ivory", 0.95))
    for i, u in enumerate(spread(0.4, L - 0.4, 4)):
        win(W, u, Z1 + 0.15, 1.35, 2.35, 2, 2, sill=None, lintel="wstone", cur=130 + i, light="warm" if i == 2 else None)
    S.balcony(W, 0.6, L - 0.6, Z1 + 0.10, 0.95, "rail_g", "wstone", 0.95, 0.10, True)
    for q in (0.01, L - 0.56):
        W.box("wstone", q, q + 0.55, 0.0, 0.14, Z1, ze)
    k.box("wstone", x0 + 0.01, x1 - 0.01, YB - 0.35, YF + 0.35, ze, ze + 0.32)
    k.cap(x0 + 0.01, x1 - 0.01, YF - 0.05, YF + 0.35, ze + 0.32, 0.12, 0.0)
    zt, q = 11.3, 1.5
    zb = ze + 0.32
    S.courses(k, "tile_s", (x0, YF + 0.05, zb), (x1, YF + 0.05, zb), (x1, YF - q, zt), (x0, YF - q, zt), 0.6)
    S.courses(k, "tile_s", (x0, YB - 0.05, zb), (x1, YB - 0.05, zb), (x1, YB + q, zt), (x0, YB + q, zt), 0.6)
    for w in (ws["+x"], ws["-x"]):                       # 隣との境の壁
        w.prism("bluegrey", [(0.05, ze), (w.L - 0.05, ze), (w.L - q + 0.02, zt + 0.45), (q - 0.02, zt + 0.45)], -0.42, 0.012)
        w.box("wstone", q - 0.15, w.L - q + 0.15, -0.48, 0.05, zt + 0.45, zt + 0.60)
        w.cap(q - 0.15, w.L - q + 0.15, -0.48, 0.05, zt + 0.60, 0.12)
    k.box("tile_s", x0 + 0.42, x1 - 0.42, YB + q - 0.1, YF - q + 0.1, zb, zt)
    k.box("trim", x0 + 0.42, x1 - 0.42, YB + q - 0.22, YF - q + 0.22, zt - 0.06, zt + 0.16)
    k.box("zinc", x0 + 0.44, x1 - 0.44, YB + q + 0.1, YF - q - 0.1, zt, zt + 0.20)
    k.cap(x0 + 0.44, x1 - 0.44, YB + q - 0.2, YF - q + 0.2, zt + 0.18, 0.20)
    D = W.sub(0, L, -0.18)
    for i, u in enumerate(spread(0.5, L - 0.5, 3)):
        S.dormer(k, D, u, zb + 0.35, 1.9, 1.95, 1.6, "tile_s", "white", light="warm" if i == 0 else None, cur=140 + i)
    D = B.sub(0, L, -0.18)
    for i, u in enumerate(spread(0.5, L - 0.5, 3)):
        S.dormer(k, D, u, zb + 0.35, 1.9, 1.95, 1.6, "tile_s", "white", cur=150 + i)
    shop(k, B, 0, L, "white", (L * 0.62,), 5, 67, "teal", "ivory")
    rear(B, spread(0.4, L - 0.4, 4), 28, lit={(0, 3)}, zs=(Z1,), w=1.35, h=1.95)
    for i in range(1, 8):                                # 亜鉛の板の継ぎ目
        c = x0 + 0.44 + (x1 - x0 - 0.88) * i / 8
        k.box("alu", c - 0.05, c + 0.05, YB + q + 0.12, YF - q - 0.12, zt + 0.1, zt + 0.27)
    S.skylight(k, x0 + 2.2, x0 + 7.4, YF - 5.6, YF - 3.2, zt + 0.2, 5, 0.8)
    roof_units(k, x0 + 2.6, YB + 2.2, zt + 0.2)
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
    shop(k, E, 4.3, 9.3, "frame_b", (), 3, 34, "ivory", "wine", ("orange", "ivory", 0.95))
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
                w.box(k.lit("shop_lo", "entrance"), 0.10, w.L - 0.10, 0.0, 0.03, 0.85, 2.2)
                w.box(k.lit("shop_hi", "entrance"), 0.10, w.L - 0.10, 0.0, 0.03, 2.2, Z1 - 1.05)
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
        k.rod("copper_d", cx, cy, zb + 4.05 * f0 - 0.02, zb + 4.05 * f0 + 0.10, r0 + 0.10, n=n)
        k.rod("copper", cx, cy, zb + 4.05 * f0 + 0.10, zb + 4.05 * f1 + 0.02, r0 + 0.10, r1, n=n)
        if k.snowy and i < 5:
            k.rod("snow", cx, cy, zb + 4.05 * f0 + 0.30, zb + 4.05 * f1 + 0.10, r0 * 0.92 + 0.12, r1 + 0.06, n=n)
    k.rod("brass", cx, cy, zb + 3.95, zb + 4.75, 0.18, 0.08, 8)
    for j, z in enumerate((Z1, Z2)):
        for i, u in enumerate(spread(0.4, L - 4.4, 3)):
            win(F_, u, z + 0.75, 1.3, 1.75, 2, 2, lintel="wstone", cur=170 + i + 4 * j, light="warm" if (j, i) == (0, 1) else None)
        for i, u in enumerate((5.2, 7.4, 9.8)):
            win(E, u, z + 0.75, 1.3, 1.75, 2, 2, lintel="wstone", cur=180 + i + 4 * j, light="warm" if (j, i) == (1, 1) else None)
    S.door(E, 10.55, Z0 + 0.15, 1.05, 2.1, "frame_b", canopy="copper", light="entrance")
    for W in (F_, E):
        W.box("wstone", 0, W.L, -0.02, 0.12, Z2 - 0.12, Z2 + 0.12)
    S.brackets(F_, 0.1, L - 4.0, Z3 - 0.30)
    S.brackets(E, 4.0, E.L - 0.1, Z3 - 0.30)
    k.box("wstone", x0 + 0.01, x1 + 0.30, YB - 0.30, YF + 0.30, Z3 - 0.30, Z3)
    S.parapet(k, (x0, x1, YB, YF), Z3, 0.70, "rose", "wstone", deck="roof_t")
    B = ws["-y"]
    shop(k, B, 0, L, "frame_b", (L * 0.28,), 6, 71, "ivory", "wine", ("orange", "ivory", 0.95), ext=(0.12, 0.0))
    rear(B, spread(0.4, L - 0.4, 4), 37, lit={(0, 0)}, balconies=((1, 0.7, L / 2 - 0.1),))
    S.stair_head(k, x0 + 0.9, x0 + 3.7, YB + 0.9, YB + 3.5, Z3 + 0.04, 2.3, "rose", "+x")
    roof_units(k, x0 + 5.0, YB + 1.8, Z3 + 0.04, 2)
    S.planter(k, x0 + 1.0, x0 + 6.2, YF - 2.0, YF - 0.9, Z3 + 0.04, 0.5, "wood_l", 41, "flower")


# ---------- 外 ----------
def pavement(k):
    """四方の舗装: 明るい敷石・れんがの帯（街路樹の列）・縁石の帯。升の端まで届かせる"""
    W = 3 * TILE
    for z, mt, r in ((0.03, "clearA", (0.02, W - 0.02, YF - 0.1, 22.9)), (0.03, "clearC", (0.02, W - 0.02, 22.9, 25.3)), (0.05, "clearD", (0.02, W - 0.02, 25.3, TILE - 0.02)),
                     (0.03, "clearA", (0.02, W - 0.02, 3.5, YB + 0.1)), (0.03, "clearC", (0.02, W - 0.02, 1.1, 3.5)), (0.05, "clearD", (0.02, W - 0.02, 0.02, 1.1)),
                     (0.03, "clearA", (0.02, 2.2, YB + 0.1, YF - 0.1)), (0.03, "clearA", (W - 2.9, W - 0.02, YB + 0.1, YF - 0.1))):
        k.box(mt, *r, 0, Z0 + z)


def bed(k, x0, x1, y0, y1, seed):
    """街路樹の間の植え込み（石の縁・低い刈り込み・花）"""
    k.box("stone", x0, x1, y0, y1, 0, Z0 + 0.28)
    k.box("soil2", x0 + 0.15, x1 - 0.15, y0 + 0.15, y1 - 0.15, 0, Z0 + 0.32)
    k.hedge(x0 + 0.2, x1 - 0.2, y0 + 0.2, y1 - 0.2, 0.75, seed)
    if not k.snowy:
        for i, x in enumerate(spread(x0 + 0.3, x1 - 0.3, max(2, round((x1 - x0) / 0.8)))):
            y = (y0 + y1) / 2 + (0.22 if i % 2 else -0.22)
            k.box("flower" if i % 2 else "flower2", x - 0.18, x + 0.18, y - 0.18, y + 0.18, Z0 + 0.6, Z0 + 0.98)


def street(k):
    """通りの側: 街路樹・植え込み・街灯・ベンチ・広告塔・店の前の台とパラソル"""
    for i, x in enumerate((7.9, 20.2, 32.6, 46.6, 59.0, 71.4)):
        S.street_tree(k, x, 24.1, 5.0 + 0.3 * (i % 3), 1.45 + 0.1 * (i % 2), 201 + i)
    for x in (14.2, 39.6, 65.0):
        S.lamp(k, x, 24.6, 4.4)
    for i, (a, b) in enumerate(((9.6, 12.8), (22.2, 25.6), (34.6, 37.8), (48.6, 51.8), (54.0, 57.0), (67.0, 69.6))):
        bed(k, a, b, 23.5, 24.7, 80 + i)
    for x in (17.2, 43.0, 62.0):
        S.bench(k, x, 24.1)
    S.poster_column(k, 28.6, 23.9)
    for x in (3.6, 8.0, 12.2):
        S.parasol(k, x, 21.4, Z0, 1.3, "ivory", "red")
    S.crates(k, 38.8, 43.0, 20.2, 21.3, 3)
    S.crates(k, 17.6, 25.6, 20.2, 21.3, 9)
    for x in (53.4, 63.0, 44.4, 51.2):
        S.planter(k, x, x + 1.0, 19.6, 20.6, Z0, 0.55, "copper" if x > 52 else "wood_l", int(x), "flower")
    for x in (26.9, 34.0):
        S.planter(k, x, x + 0.9, 19.6, 20.5, Z0, 0.5, "wood_l", int(x) + 3)
    for y in (12.6, 15.6):                               # 右の端の横
        S.planter(k, 3 * TILE - 1.5, 3 * TILE - 0.5, y - 0.8, y + 0.8, Z0, 0.5, "stone", int(y), "flower")


def back_street(k):
    """裏の側: 通りの側より物を少なくした歩道"""
    for i, x in enumerate((5.0, 23.0, 41.0, 56.6, 73.6)):
        S.street_tree(k, x, 2.3, 4.7 + 0.3 * (i % 3), 1.4 + 0.1 * (i % 2), 230 + i)
    for x in (14.2, 47.6, 65.0):
        S.lamp(k, x, 1.8, 4.4)
    for i, (a, b) in enumerate(((8.0, 11.4), (28.6, 32.0), (59.4, 62.8))):
        bed(k, a, b, 1.7, 2.9, 90 + i)
    for x in (18.6, 36.6, 51.8, 69.4):
        S.bench(k, x, 2.4)
    S.crates(k, 14.8, 18.6, 4.8, 5.8, 21)
    for x in (13.0, 34.6, 43.4, 64.2):
        S.planter(k, x, x + 1.0, 5.3, 6.2, Z0, 0.55, "wood_l", int(x) + 7, "flower")
