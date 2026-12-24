"""瓦屋根の塔のオフィス（pak256_office_campanile。#1052）の Blender モデル。MIT License。

蜂蜜色のテラコッタの塔: 縦の柱型、最上階のアーチの列、深い軒、赤い瓦の寄棟屋根と望楼。頂 39.2m。
共通の部品・変種・セルは parts_office_tall.py。
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import parts_office_tall as Q  # noqa: E402
from parts_office_tall import B, H  # noqa: E402

CELL, ORIGIN_Y, VARIANTS = Q.CELL, Q.ORIGIN_Y, Q.VARIANTS
R, NB, FL, N = 7.2, 4, 3.15, 6
ZF, Z2 = 0.45, 5.5


def build(variant):
    k = Q.start("office_campanile", variant)
    st = dict(rough=0.65, spec=0.25)
    k.add("terra", (0.545, 0.405, 0.240), noise=(1.4, 0.05), streak=(1.0, 0.10, True), **st)
    k.add("terra_d", (0.370, 0.250, 0.138), noise=(1.4, 0.05), streak=(1.0, 0.08, True), **st)
    k.add("cream", (0.69, 0.575, 0.400), noise=(1.6, 0.04), streak=(0.9, 0.10, True), **st)
    k.add("tbase", (0.40, 0.285, 0.165), noise=(1.2, 0.06), grime=(0.2, 0.4, 2.2), **st)
    k.add("tile", (0.315, 0.132, 0.082), rough=0.8, spec=0.15, noise=(1.5, 0.12), lo=0.3, hi=0.6)
    k.add("tile_d", (0.145, 0.058, 0.038), rough=0.9)
    k.add("green", (0.055, 0.19, 0.125), rough=0.6)
    r = Q.sq(R)
    zs = Z2 + N * FL                    # アーチの階の床
    za, zc = zs + 0.7, zs + 4.7         # アーチの階の窓台・壁の上端
    cut = 2.9 if k.corner else 0.0
    Q.ground_core(k, r, cut, Z2)
    B.core(k, "dark", r, Z2 - 0.4, zc, 1.0)
    if cut:
        Q.corner_door(k, r, cut, ZF, 2.75, Z2 - 0.75, "tbase", "brass", "green", "cream")
    k.box("stone_d", *H.grow(r, 0.2), 0, ZF)
    for i, f in enumerate(B.rect_faces(k, r).values()):
        bw = f.L / NB
        near = cut and i < 2                # 角の入口に接する 2 つの面は、店先だけにする
        doors = () if near else (1, 2) if i == 0 else (1,)
        gn, ga = (3, f.L - cut) if near else (NB, f.L)
        B.shops(k, f, ZF, Z2 - 0.75 - ZF, gn, (1.0, 0.12, "tbase"), 11 + i, T=0.9, doors=doors, awnings=(("green",), 0.8, 3.45), light="warm", a1=ga)
        f.box("terra", 0, f.L, -1.0, 0.1, Z2 - 0.8, Z2)
        f.box("cream", 0, f.L, -0.3, 0.42, Z2 - 0.5, Z2)
        if near:
            pass
        elif i == 0:
            B.canopy(k, f, "green", "brass", f.L / 2, 2 * bw - 0.3, 2.0, 3.6, 0.55)
        else:
            B.canopy(k, f, "green", "brass", 1.5 * bw, bw - 0.4, 1.4, 3.6, 0.5)
        B.grid(k, f, Z2, N, FL, NB, (0.64, 0.26, "terra"), (0.95, 0.0, "terra_d"), T=0.4, seed=20 + i, end=1.3, shade=0.14,
               mull=(0.24, -0.05, "cream"), light=Q.night(N, NB, 33 + i, 1.0, runs=(2, 3, 3)))
        # アーチの階
        f.box("terra", 0, f.L, -0.9, 0.1, zs, za)
        f.box("cream", 0, f.L, -0.3, 0.45, zs - 0.05, zs + 0.45)
        w, sp = 2.3, za + 1.75
        for j in range(NB):
            a = (j + 0.5) * bw
            Q.arch_glass(k, f, f"g{(j * 2 + i) % 3}", a, w, za, sp, -0.6, "warm" if (i + 2 * j) % 5 else None)
            f.box("terra", a - 0.17, a + 0.17, -0.6, -0.42, za, sp + w / 2 - 0.05)
            Q.arch(k, f, "terra", a, w, bw / 2 - (0.02 if j in (0, NB - 1) else 0), sp, zc, -0.9, 0.1)
            for s in (-1, 1):               # 迫りの起点の淡い石
                f.box("cream", a + s * (w / 2 + 0.29) - 0.35, a + s * (w / 2 + 0.29) + 0.35, -0.5, 0.26, sp - 0.35, sp + 0.05)
        for j in range(NB + 1):
            c0, c1 = max(0, j * bw - (bw - w) / 2), min(f.L, j * bw + (bw - w) / 2)
            f.box("terra", c0, c1, -0.9, 0.1, za, sp)
        # 軒: 帯・持ち送り・深い庇
        f.box("cream", 0, f.L, -0.4, 0.35, zc - 0.05, zc + 0.4)
        f.box("terra_d", 0, f.L, -0.4, 0.2, zc + 0.4, zc + 1.0)
        n = 11
        for j in range(n):
            a = 0.3 + (f.L - 0.6) * j / (n - 1)
            f.box("cream", a - 0.3, a + 0.3, 0.1, 1.05, zc + 0.42, zc + 1.0)
    zr = zc + 1.0
    k.box("cream", *H.grow(r, 1.4), zr, zr + 0.42)
    k.box("terra_d", *H.grow(r, 1.15), zr + 0.4, zr + 0.6)
    top = Q.sq(2.6)
    zt = zr + 3.9
    Q.courses(k, "tile", "tile_d", H.grow(r, 1.0), zr + 0.6, top, zt, 7)
    for sx in (-1, 1):                     # 隅の棟瓦
        for sy in (-1, 1):
            k.bar("tile", (sx * (R + 1.0), sy * (R + 1.0), zr + 0.75), (sx * 2.6, sy * 2.6, zt + 0.1), 0.42, 0.34)
    # 望楼
    b = Q.sq(2.15)
    k.box("cream", *H.grow(b, 0.3), zt - 0.9, zt + 0.15)
    zb = zt + 2.5
    B.core(k, "dark", b, zt - 0.5, zb, 0.6)
    for i, f in enumerate(B.rect_faces(k, b).values()):
        Q.arch_glass(k, f, "g1", f.L / 2, 1.9, zt + 0.1, zt + 1.1, -0.35, "warm_dim")
        f.box("terra", 0, f.L / 2 - 0.95, -0.6, 0, zt, zt + 1.1)
        f.box("terra", f.L / 2 + 0.95, f.L, -0.6, 0, zt, zt + 1.1)
        Q.arch(k, f, "terra", f.L / 2, 1.9, f.L / 2 - 0.02, zt + 1.1, zb, -0.6, 0)
    k.box("cream", *H.grow(b, 0.5), zb, zb + 0.3)
    Q.courses(k, "tile", "tile_d", H.grow(b, 0.3), zb + 0.3, Q.sq(0.2), zb + 2.0, 3)
    k.rod("brass", 0, 0, zb + 1.9, zb + 2.7, 0.36, 0.14, 10)
    k.flush()
    return k.P
