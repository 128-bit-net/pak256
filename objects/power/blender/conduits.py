"""地下の送電線（トンネルの中の道。#1275）。コンクリートの溝に電線を 3 本敷き、升の中央に接続の箱を置く。MIT License。
変種: `t_<向き>` = 平らな升（向きは n・e・s・w の組、`-` は none）、`p_<ns|ew>` = 箱の無い直線、`u<段>_<上がった側>` = 坂。季節は無い。"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from power_kit import L, beam, hexa  # noqa: E402
from common import box, mat  # noqa: E402

CELL = 256
VARIANTS = L.PARTS["conduits"][1]
HALF = 1.7      # 溝の半幅（m）
GAP = 0.85      # 電線の間（m）


def build(variant):
    kind, what = variant.split("_")
    con = mat("concrete", (0.44, 0.43, 0.40), rough=0.9, noise=(0.7, 0.08))
    curb = mat("curb", (0.56, 0.55, 0.51), rough=0.9, noise=(0.7, 0.05))
    cable = mat("cable", (0.055, 0.06, 0.065), rough=0.5)
    band = mat("band", (0.75, 0.42, 0.04), rough=0.5)
    lid = mat("lid", (0.36, 0.40, 0.40), rough=0.5, noise=(1.0, 0.05))
    level = int(kind[1]) if kind[0] == "u" else 0
    up = L.STEP[what] if level else (0, 0)

    def z_at(x, y):
        return level * L.LEVEL / L.HZ * (0.5 + (x * up[0] + y * up[1]) / L.TILE) if level else 0.0

    def slab(d, r0, r1, a0, a1, z0, z1, m):
        """辺 d の向きへ r0〜r1（m）、横 a0〜a1 の板。地面の傾きに沿わせる。"""
        dx, dy = L.STEP[d]
        ps = [(r * dx - a * dy, r * dy + a * dx) for r, a in ((r0, a0), (r1, a0), (r1, a1), (r0, a1))]
        hexa("slab", [(x, y, z_at(x, y) + z0) for x, y in ps], [(x, y, z_at(x, y) + z1) for x, y in ps], m)

    dirs = what if kind != "u" else {"n": "ns", "s": "ns", "e": "ew", "w": "ew"}[what]
    dirs = "" if dirs == "none" else dirs
    end = L.HALF + 0.05
    for d in dirs:
        slab(d, 0, end, -HALF, HALF, -0.05, 0.12, con)
        for s in (-1, 1):
            slab(d, 0, end, *sorted((s * (HALF - 0.4), s * HALF)), -0.05, 0.42, curb)
        dx, dy = L.STEP[d]
        for i in (-1, 0, 1):
            a = i * GAP
            p, q = ((r * dx - a * dy, r * dy + a * dx) for r in (0, end))
            beam((*p, z_at(*p) + 0.34), (*q, z_at(*q) + 0.34), 0.44, cable, sides=10)
        for r in (4.4, 8.8) if kind != "p" else (0.0, 4.4, 8.8):     # 電線を押さえる黄色の帯
            slab(d, r - 0.18, r + 0.18, -HALF + 0.4, HALF - 0.4, 0.3, 0.62, band)
    if kind == "t":        # 接続の箱
        r = 2.5
        box("joint", -r, r, -r, r, -0.05, 1.25, curb, 0.06)
        box("lid", -r + 0.35, r - 0.35, -r + 0.35, r - 0.35, 1.25, 1.42, lid, 0.04)
        box("band", -r - 0.04, r + 0.04, -r - 0.04, r + 0.04, 0.85, 1.05, band)
