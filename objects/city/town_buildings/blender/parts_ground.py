"""街の建物の敷地（舗装・縁石・植え込み・庭の物）の共通の部品。MIT License。

ground.py が読む（bpy が要る。#1010）。座標は「ゲームの座標」（x = 東 = 画面の右下、y = 南 = 画面の左下、z = 上。m）で、升の中心が原点。
- 敷地の端は升の端（H = 13.2m）から 0.9m 内側（EDGE）。玄関・搬入口の道だけ、升の端まで伸ばす。
- 高さのある物は、建物の手前では低くする（高さ 5.94px/m に対して奥行きは 2.4px/m なので、手前 2m に置けるのは高さ 0.8m まで。
  それより高いと、建物の画素が上に載って切れる）。
- 冬は、通る所（舗装・道・荷捌き場）は除雪して雪が斑に残り、土・植え込み・庭の物には雪が載る。
葉の塊・舗装の材質・雪の混ぜ方は、家具店・本社と同じ部品（parts_furniture）を読む。
"""
import math
import os
import random
import sys

import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "objects", "industry", "wood_chain", "blender"))
import parts_furniture as F  # noqa: E402
from common import box, cyl  # noqa: E402
from parts import bmat  # noqa: E402

H = 13.2       # 升の半分
EDGE = 12.3    # 敷地の端


class Site:
    """1 つの建物の敷地。材質は名前で選ぶ（self.m）。物はすべて親 P の下に作る。"""

    def __init__(self, winter):
        self.P = P = bpy.data.objects.new("site", None)
        bpy.context.scene.collection.objects.link(P)
        self.winter, self.n = winter, 0
        self.m = m = {
            "soil": bmat("s_soil", (0.135, 0.098, 0.060), P, rough=0.96, spec=0.1, noise=(3, 0.18), bump=(20, 0.5)),
            "conc": F.ground("s_conc", (0.36, 0.345, 0.31), P, panel=(1.65, 1.65), var=0.04, joint=0.86),
            # 荷捌き場・工場の構内: 少し暗いコンクリートの大きい板と、中央の車の汚れ
            "yard": F.ground("s_yard", (0.30, 0.29, 0.265), P, panel=(3.3, 3.3), var=0.05, joint=0.80,
                             blobs=((-7.3, 10.2, 2.6, 2.6, 0.35), (0.0, 9.6, 2.4, 2.0, 0.30), (7.3, 9.8, 2.4, 2.0, 0.30))),
            "gravel": bmat("s_gravel", (0.33, 0.30, 0.245), P, rough=0.95, spec=0.1, noise=(5.0, 0.16), noise2=(0.6, 0.07, 0.35, 0.65), bump=(30, 0.6)),
            "pave": F.ground("s_pave", (0.375, 0.345, 0.295), P, panel=(1.65, 1.65), var=0.06, joint=0.80),      # 本社の前庭と同じ
            "walk": F.ground("s_walk", (0.50, 0.455, 0.375), P, panel=(0.825, 0.825), var=0.05, joint=0.86),     # 本社の玄関の道と同じ
            "slab": bmat("s_slab", (0.47, 0.45, 0.40), P, rough=0.9, noise=(3, 0.08)),
            "kerb": bmat("s_kerb", (0.50, 0.48, 0.43), P, rough=0.85, noise=(2.5, 0.05)),
            "line": bmat("s_line", (0.62, 0.61, 0.56), P, rough=0.8, noise=(4, 0.12)),
            "wood": bmat("s_wood", (0.27, 0.145, 0.07), P, rough=0.7, noise=(3, 0.1)),
            "pallet": bmat("s_pallet", (0.42, 0.29, 0.155), P, rough=0.85, noise=(4, 0.12)),
            "iron": bmat("s_iron", (0.05, 0.055, 0.06), P, rough=0.5),
            "trunk": bmat("s_trunk", (0.15, 0.10, 0.062), P, rough=0.95),
            "leaf0": bmat("s_leaf0", (0.095, 0.185, 0.050), P, rough=0.9, spec=0.12, noise=(1.6, 0.22), bump=(5, 0.6)),
            "leaf1": bmat("s_leaf1", (0.125, 0.225, 0.062), P, rough=0.9, spec=0.12, noise=(1.6, 0.22), bump=(5, 0.6)),
            "veg": bmat("s_veg", (0.13, 0.24, 0.06), P, rough=0.9, noise=(3, 0.2)),
            "red": bmat("s_red", (0.60, 0.115, 0.115), P, rough=0.9, noise=(5, 0.25)),
            "yel": bmat("s_yel", (0.72, 0.62, 0.30), P, rough=0.9, noise=(5, 0.2)),
        }
        if winter:
            F.snowy(m["soil"], P, 0.95, scale=0.8, bare=0.25)
            F.snowy(m["gravel"], P, 0.85, scale=0.5, bare=0.8, band=(0.45, 0.58))
            F.snowy(m["pave"], P, 0.90, scale=0.30, bare=0.85, band=(0.42, 0.54))
            F.snowy(m["yard"], P, 0.90, scale=0.30, bare=0.85, band=(0.44, 0.56))
            F.snowy(m["conc"], P, 0.85, scale=0.5, bare=0.9, band=(0.45, 0.58))
            for k in ("wood", "kerb", "pallet"):
                F.snowy(m[k], P, 0.8)
            for k in ("leaf0", "leaf1", "veg"):
                F.snowy(m[k], P, 0.95, 0.05, 0.55, scale=1.0, bare=0.30, band=(0.36, 0.56))

    # ---------- 面 ----------
    def box(self, mt, x0, x1, y0, y1, z1, z0=0.0, bevel=0.0):
        return box("site_" + mt, x0, x1, y0, y1, z0, z1, self.m[mt], bevel=bevel, parent=self.P)

    def ring(self, mt, r, out, z):
        """建物の矩形 r = (x0, x1, y0, y1) の外側の帯。out は幅（1 つか、-x・+x・-y・+y の 4 つ）。角は重ねない"""
        x0, x1, y0, y1 = r
        a, b, c, d = out if isinstance(out, tuple) else (out,) * 4
        self.box(mt, x0 - a, x1 + b, y0 - c, y0 + 0.3, z)
        self.box(mt, x0 - a, x1 + b, y1 - 0.3, y1 + d, z)
        self.box(mt, x0 - a, x0 + 0.3, y0 + 0.3, y1 - 0.3, z)
        self.box(mt, x1 - 0.3, x1 + b, y0 + 0.3, y1 - 0.3, z)

    def kerb(self, r, w=0.34, z=0.12, gaps=()):
        """矩形 r の内側に沿う縁石。gaps = ((面, a0, a1), ...) は開ける所"""
        x0, x1, y0, y1 = r
        for side, a, a1 in (("-y", x0, x1), ("+y", x0, x1), ("-x", y0 + w, y1 - w), ("+x", y0 + w, y1 - w)):
            for c0, c1 in [*sorted((g[1], g[2]) for g in gaps if g[0] == side), (a1, a1)]:
                if c0 > a:
                    if side[1] == "y":
                        y = y0 if side[0] == "-" else y1 - w
                        self.box("kerb", a, c0, y, y + w, z)
                    else:
                        x = x0 if side[0] == "-" else x1 - w
                        self.box("kerb", x, x + w, a, c0, z)
                a = c1

    def steps(self, x, y0, y1, w=1.5, d=1.0, pitch=1.52):
        """踏み石（+y へ並ぶ。すき間は 0.5m。これより狭いと、すき間が点々に見える）"""
        y = y0
        while y + d < y1:
            self.box("slab", x - w / 2, x + w / 2, y, y + d, 0.05)
            y += pitch

    # ---------- 植え込み ----------
    def bush(self, x, y, r, h, i=None):
        self.n += 1
        F.foliage(self.P, self.m[f"leaf{(self.n if i is None else i) % 2}"], x, y, h * 0.42, r, 40 + self.n, h / r * 0.55)

    def hedge(self, x0, x1, y0, y1, h=0.85):
        w = min(x1 - x0, y1 - y0)
        n = max(1, round(max(x1 - x0, y1 - y0) / (w * 0.75)))
        for i in range(n):
            t = (i + 0.5) / n
            x, y = (x0 + (x1 - x0) * t, (y0 + y1) / 2) if x1 - x0 > y1 - y0 else ((x0 + x1) / 2, y0 + (y1 - y0) * t)
            self.bush(x, y, w / 2 * 1.05, h, i)

    def flowers(self, x0, x1, y0, y1, seed=1):
        """花の列。冬は花の無い株だけ"""
        rnd = random.Random(seed)
        self.box("soil", x0, x1, y0, y1, 0.08)
        nx, ny = max(1, int((x1 - x0) / 0.55)), max(1, int((y1 - y0) / 0.55))
        for i in range(nx):
            for j in range(ny):
                key = rnd.choice(("red", "yel", "veg"))
                x, y = x0 + (i + 0.5) * (x1 - x0) / nx, y0 + (j + 0.5) * (y1 - y0) / ny
                F.foliage(self.P, self.m["veg" if self.winter else key], x, y, 0.2, 0.26, seed * 50 + i * 7 + j, 0.8)

    def planter(self, x0, x1, y0, y1, flowers=0.0, z=0.3, seed=5):
        """縁石で囲んだ植え込み。flowers: 手前（+y の側）に並べる花の幅（冬は土だけ）"""
        self.kerb((x0, x1, y0, y1), 0.34, z)
        self.box("soil", x0 + 0.3, x1 - 0.3, y0 + 0.3, y1 - 0.3, z - 0.1)
        self.hedge(x0 + 0.4, x1 - 0.4, y0 + 0.3, y1 - 0.35 - flowers)
        if flowers and not self.winter:
            self.flowers(x0 + 0.4, x1 - 0.4, y1 - 0.35 - flowers, y1 - 0.35, seed)

    def tree(self, x, y, h, r, seed):
        """庭の低い木"""
        cyl("trunk", x, y, h * 0.35, 0.16, h * 0.7, "z", self.m["trunk"], verts=8, parent=self.P)
        rnd = random.Random(seed)
        F.foliage(self.P, self.m["leaf0"], x, y, h - r * 0.85, r * 0.92, seed)
        for i in range(4):
            a = 1.6 * i + rnd.random()
            F.foliage(self.P, self.m[f"leaf{i % 2}"], x + 0.5 * r * math.cos(a), y + 0.5 * r * math.sin(a),
                      h - r * (1.0 + 0.4 * rnd.random()), r * 0.62, seed * 7 + i)

    # ---------- 置いた物 ----------
    def bench(self, x, y):
        self.box("wood", x - 0.9, x + 0.9, y - 0.25, y + 0.25, 0.5, 0.38)
        for s in (-0.7, 0.7):
            self.box("iron", x + s - 0.1, x + s + 0.1, y - 0.1, y + 0.1, 0.38)

    def pallets(self, x, y, n, w=1.2):
        """重ねた木のパレット（1 枚 0.22m。256 で段が読める厚さ）"""
        for i in range(n):
            self.box("pallet", x - w / 2, x + w / 2, y - w / 2, y + w / 2, 0.24 * i + 0.24, 0.24 * i + 0.08)
            self.box("iron", x - w / 2 + 0.1, x + w / 2 - 0.1, y - w / 2 + 0.1, y + w / 2 - 0.1, 0.24 * i + 0.08, 0.24 * i)
