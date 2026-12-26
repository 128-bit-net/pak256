"""送電線の鉄塔（細い鉄骨の塔。#1275）。変種は <高さ>_<腕の向き>_<季節>（道具の絵の元だけ `icon`）。MIT License。
高さ: m = 普通、r1・r2 = 橋の上り口（1 段・2 段ぶん高い）。電線は描かない（draw_power.py が画素で引く）。
腕の向き: x = 南北の線（腕は東西）、y = 東西の線、d1 = 曲がり（南東・北西）、d2 = 曲がり（北東・南西）、c = T 字・十字。"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from power_kit import L, beam, heap, insulator, snow  # noqa: E402
from common import box, cyl, mat  # noqa: E402

CELL = 256
DIRS = {"x": [(1, 0)], "y": [(0, 1)], "d1": [(1, 1)], "d2": [(1, -1)], "c": [(1, 0), (0, 1)]}
VARIANTS = (*L.PARTS["masts"][1], "icon")
S = L.S


def lattice(o, winter, extra=0.0):
    """四角い鉄骨の塔。根元 2.24m 角 → 上 0.72m 角、腕の高さ 9.05m（extra だけ高い）。"""
    st = mat("steel", (0.40, 0.43, 0.46), rough=0.5, metal=0.0, spec=0.5, noise=(1.2, 0.08))
    dk = mat("steel_dark", (0.22, 0.24, 0.26), rough=0.6)
    con = mat("concrete", (0.42, 0.41, 0.38), rough=0.9)
    ins = mat("ins_brown", (0.16, 0.055, 0.03), rough=0.25)
    top, b0, b1 = 9.0 + extra, 1.12 + 0.05 * extra, 0.36
    hold = L.HOLD / L.HZ + extra
    for sx, sy in ((1, 1), (1, -1), (-1, -1), (-1, 1)):
        near = (sx, sy) != (-1, -1)
        beam((sx * b0, sy * b0, 0), (sx * b1, sy * b1, top), 0.27 if near else 0.2, st if near else dk)
        box("foot", sx * b0 - 0.28, sx * b0 + 0.28, sy * b0 - 0.28, sy * b0 + 0.28, 0, 0.35, con)
        if winter:
            heap(sx * b0, sy * b0, 0.6, 0.5)
        beam((sx * b1, sy * b1, top), (0, 0, top + 0.75), 0.2, st)
    zs = [0.35, 2.7, 4.8, 6.6, 8.1]
    if extra:
        n = round(extra / 2.7)
        zs = [0.35 + (extra + 2.35) * i / (n + 1) for i in range(n + 1)] + [z + extra for z in zs[1:]]
    for i, (z0, z1) in enumerate(zip(zs, zs[1:])):
        a, b = (b0 + (b1 - b0) * z / top for z in (z0, z1))
        f = 1 if i % 2 else -1
        beam((f * a, a, z0), (-f * b, b, z1), 0.21, st)       # 南の面（画面の左）
        beam((a, -f * a, z0), (b, f * b, z1), 0.21, dk)       # 東の面（画面の右）
        beam((-b, b, z1), (b, b, z1), 0.19, st)
        beam((b, b, z1), (b, -b, z1), 0.19, dk)
    zarm = 9.05 + extra
    for dx, dy in DIRS[o]:
        for s in (-1, 1):
            tip = (s * S * dx, s * S * dy)
            u = (s * b1 * dx, s * b1 * dy)
            ln = math.hypot(dx, dy)
            for w in (-1, 1):   # 上から見て三角の腕
                off = (-dy / ln * w * b1 * 0.8, dx / ln * w * b1 * 0.8)
                beam((u[0] + off[0], u[1] + off[1], zarm), (*tip, zarm), 0.2, st)
            beam((*(v * 0.8 for v in u), zarm - 0.95), (*tip, zarm - 0.05), 0.17, dk)
            insulator(*tip, zarm - 0.1, hold - 0.1, ins)
            if winter:
                beam((*u, zarm + 0.16), (*tip, zarm + 0.16), 0.24, snow())
    beam((0, 0, hold - 0.05), (0, 0, zarm), 0.4, ins, sides=10)
    cyl("tip", 0, 0, top + 0.6, 0.16, 0.7, "z", st, 10)
    if winter:
        heap(0, 0, 0.3, 0.2, top + 0.9)


def build(variant):
    if variant == "icon":
        variant = "m_x_summer"
    kind, o, season = variant.split("_")
    lattice(o, season == "winter", {"m": 0, "r1": 1, "r2": 2}[kind] * L.LEVEL / L.HZ)
