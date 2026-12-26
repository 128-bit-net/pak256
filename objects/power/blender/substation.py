"""変電所（屋外の敷地と 4 本の引き込み柱。#1275）。変種は <source か dest>_<off か on>_<季節>。MIT License。
どの辺から電線が来ても、辺の高さ（電線 3 本と一番上の線）で受ける。引き下げ線は描かない（draw_power.py が画素で引く）。
発電側 = 黄（変圧器 2 台と小屋・上向きの三角の板）、受電側 = 青（変圧器 1 台・遮断器・配電盤の箱・下向きの三角の板）。
動いている時は表示灯が緑で、窓と作業灯が点く。"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from power_kit import L, beam, insulator, snow  # noqa: E402
from common import box, cyl, light_mat, mat  # noqa: E402

CELL = 256
VARIANTS = L.PARTS["substations"][1]
E = L.ENTRY
S = L.S
WIRE = L.EDGE / L.HZ


class Site:
    def __init__(self, src, on, winter):
        self.src, self.on, self.winter = src, on, winter
        self.steel = mat("steel", (0.44, 0.47, 0.50), rough=0.5, noise=(1.2, 0.06))
        self.dark = mat("dark", (0.10, 0.11, 0.12), rough=0.6)
        self.con = mat("concrete", (0.46, 0.45, 0.42), rough=0.9, noise=(0.6, 0.08))
        self.accent = mat("accent", (0.80, 0.50, 0.04) if src else (0.05, 0.28, 0.55), rough=0.45)
        self.accent2 = mat("accent2", (0.55, 0.33, 0.03) if src else (0.03, 0.17, 0.36), rough=0.5)
        self.tank = mat("tank", (0.33, 0.40, 0.38), rough=0.5, noise=(0.8, 0.06), grime=0.2, height=3.0)
        self.fin = mat("fin", (0.22, 0.28, 0.27), rough=0.5)
        self.ins = mat("ins", (0.17, 0.06, 0.035), rough=0.25)
        self.white = mat("white", (0.78, 0.78, 0.74), rough=0.5)
        self.glass = mat("glass", (0.05, 0.07, 0.09), rough=0.15)
        self.lens = mat("lens", (0.05, 0.10, 0.06), rough=0.3)

    def cap(self, x0, x1, y0, y1, z, h=0.22, inset=0.05):
        if self.winter:
            box("snowcap", x0 + inset, x1 - inset, y0 + inset, y1 - inset, z, z + h, snow(), 0.08)

    def yard(self, r=11.6):
        g = snow() if self.winter else mat("gravel", (0.36, 0.34, 0.31), rough=0.95, noise=(2.2, 0.20), bump=(9.0, 0.5))
        k = mat("kerb", (0.52, 0.51, 0.47), rough=0.9)
        box("kerb", -r - 0.3, r + 0.3, -r - 0.3, r + 0.3, -0.05, 0.12, k if not self.winter else snow())
        box("yard", -r, r, -r, r, -0.04, 0.17, g)

    def fence(self, r=11.45):
        z = 1.75
        n = 8
        for side in "NESW":
            for i in range(n + 1):
                a = -r + 2 * r * i / n
                p = {"N": (a, -r), "S": (a, r), "E": (r, a), "W": (-r, a)}[side]
                if i < n or side in "NS":
                    beam((*p, 0.1), (*p, z), 0.2, self.steel)
            q = {"N": ((-r, -r), (r, -r)), "S": ((-r, r), (r, r)), "E": ((r, -r), (r, r)), "W": ((-r, -r), (-r, r))}[side]
            for h in (0.7, z - 0.08):
                beam((*q[0], h), (*q[1], h), 0.18, self.steel)

    def bushing(self, x, y, z, h=1.5):
        insulator(x, y, z, z + h, self.ins, 0.24)

    def transformer(self, x, y):
        """変圧器（中心 x・y）: タンク・放熱器の板・油の筒・がいし 3 本。寸法とがいしの頂部は power_layout"""
        w, d, h = (L.TRANSFORMER[k] for k in "wdh")
        box("plinth", x - w - 0.7, x + w + 0.7, y - d - 1.2, y + d + 1.2, 0, 0.4, self.con, 0.05)
        box("tank", x - w, x + w, y - d, y + d, 0.4, h, self.tank, 0.12)
        box("lid", x - w - 0.12, x + w + 0.12, y - d - 0.12, y + d + 0.12, h, h + 0.18, self.fin)
        n = 6
        for i in range(n):          # 南と東の面の放熱器（2px の板と 2px のすき間）
            a = x - w + 0.35 + i * (2 * w - 0.7) / (n - 1)
            box("fin", a - 0.17, a + 0.17, y + d, y + d + 0.75, 0.75, h - 0.25, self.tank)
        box("band", x + w, x + w + 0.06, y - d * 0.55, y + d * 0.55, 1.2, h - 0.5, self.accent)
        cyl("oil", x - w * 0.15, y - d * 0.45, h + 1.15, 0.5, 2 * w * 0.85, "x", self.tank, 20)
        for s in (-1, 1):
            beam((x - w * 0.15 + s * w * 0.55, y - d * 0.45, h), (x - w * 0.15 + s * w * 0.55, y - d * 0.45, h + 0.8), 0.24, self.fin)
        for px, py, pz in L.bushings(x, y):
            self.bushing(px, py, pz - 1.5)
        self.cap(x - w, x + w, y - d, y - d * 0.05, h + 0.18)
        if self.winter:
            cyl("s", x - w * 0.15, y - d * 0.45, h + 1.32, 0.42, 2 * w * 0.8, "x", snow(), 20)

    def breaker(self, x, y):
        """遮断器（台の上の箱とがいし 2 本）"""
        for q in (-0.55, 0.55):
            beam((x + q, y, 0), (x + q, y, 1.3), 0.26, self.steel)
        box("brk", x - 0.95, x + 0.95, y - 0.5, y + 0.5, 1.2, 2.2, self.tank, 0.06)
        for q in (-0.6, 0.6):
            self.bushing(x + q, y, 2.2, 1.3)

    def cabinets(self, x0, y, n, w=1.35, d=1.5, h=2.5):
        """配電盤の箱の列（戸の合わせ目と通風口）"""
        for i in range(n):
            a = x0 + i * w
            box("cab", a + 0.03, a + w - 0.03, y - d / 2, y + d / 2, 0.15, h, self.white, 0.05)
            box("vent", a + 0.3, a + w - 0.3, y + d / 2, y + d / 2 + 0.05, h - 0.85, h - 0.45, self.dark)
            box("stripe", a + 0.03, a + w - 0.03, y + d / 2, y + d / 2 + 0.06, 0.3, 0.75, self.accent)
        box("cabroof", x0 - 0.15, x0 + n * w + 0.15, y - d / 2 - 0.15, y + d / 2 + 0.2, h, h + 0.16, self.accent2)
        self.cap(x0 - 0.1, x0 + n * w + 0.1, y - d / 2 - 0.1, y + d / 2 + 0.15, h + 0.16)

    def hut(self, x, y, w, d, h=3.2):
        """制御の小屋（窓は動いている時だけ灯る）"""
        wall = mat("hutwall", (0.62, 0.58, 0.50), rough=0.85, noise=(0.7, 0.05), grime=0.2, height=3)
        box("hut", x - w, x + w, y - d, y + d, 0, h, wall)
        box("hutroof", x - w - 0.3, x + w + 0.3, y - d - 0.3, y + d + 0.3, h, h + 0.3, self.accent2, 0.03)
        gl = light_mat(self.glass, "window") if self.on else self.glass
        for a in (-0.45, 0.45):
            box("win", x + a * w - 0.55, x + a * w + 0.55, y + d, y + d + 0.05, 1.3, 2.4, gl)
        box("door", x + w, x + w + 0.05, y - 0.5, y + 0.5, 0.1, 2.3, self.accent)
        self.cap(x - w - 0.3, x + w + 0.3, y - d - 0.3, y + d + 0.3, h + 0.3, 0.3)

    def status(self, x, y, h=5.0):
        """表示灯の柱: 動いている時は緑、止まっている時は暗いレンズ"""
        beam((x, y, 0), (x, y, h), 0.32, self.dark)
        box("lamphead", x - 0.48, x + 0.48, y - 0.48, y + 0.48, h, h + 1.15, self.dark, 0.08)
        lens = light_mat(self.lens, "tail") if self.on else self.lens   # tail（赤）は、render_power.py が後で緑に替える
        box("lensS", x - 0.36, x + 0.36, y + 0.48, y + 0.56, h + 0.18, h + 0.98, lens)
        box("lensE", x + 0.48, x + 0.56, y - 0.36, y + 0.36, h + 0.18, h + 0.98, lens)
        self.cap(x - 0.5, x + 0.5, y - 0.5, y + 0.5, h + 1.15, 0.2, 0)

    def flood(self, x, y, h=5.6):
        beam((x, y, 0), (x, y, h), 0.28, self.steel)
        box("fl", x - 0.35, x + 0.35, y - 0.2, y + 0.35, h - 0.1, h + 0.3, light_mat(mat("fl", (0.074,) * 3), "worklamp") if self.on else mat("fl", (0.074,) * 3))

    def sign(self, side, a, p, z=0.9):
        """三角の板。発電側 = 黄の地に上向き、受電側 = 青の地に下向き。side は S（画面の左の面）か E"""
        w, h = 1.25, 2.3
        def slab(a0, a1, z0, z1, o0, o1, m):
            if side == "S":
                box("sign", a0, a1, p + o0, p + o1, z0, z1, m)
            else:
                box("sign", p + o0, p + o1, a0, a1, z0, z1, m)
        slab(a - w, a + w, z, z + h, 0, 0.12, self.accent)
        n = 6
        ink = self.dark if self.src else self.white
        for i in range(n):
            f = (1 - (i + 0.5) / n) if self.src else (i + 0.5) / n
            slab(a - 0.95 * f, a + 0.95 * f, z + 0.35 + 1.6 * i / n, z + 0.35 + 1.6 * (i + 1) / n + 0.01, 0.12, 0.17, ink)


def entry(s, dx, dy):
    """1 辺の引き込み柱: 腕と、電線 3 本・一番上の線を辺で受けるがいし。"""
    x, y = dx * E, dy * E
    beam((x, y, 0), (x, y, 8.95), 0.55, s.steel, 0.36, sides=12)
    t = (-dy * S * 1.15, dx * S * 1.15)
    beam((x - t[0], y - t[1], WIRE - 0.05), (x + t[0], y + t[1], WIRE - 0.05), 0.3, s.steel)
    box("foot", x - 0.6, x + 0.6, y - 0.6, y + 0.6, 0, 0.35, s.con if not s.winter else snow(), 0.05)
    if s.winter:
        beam((x - t[0], y - t[1], WIRE + 0.18), (x + t[0], y + t[1], WIRE + 0.18), 0.24, snow())
    for i in (-1, 0, 1):
        p = (x - dy * i * S, y + dx * i * S)
        beam((*p, WIRE), (p[0] + dx * 0.85, p[1] + dy * 0.85, WIRE), 0.36, s.ins, sides=10)
    top = L.TOP_EDGE / L.HZ
    beam((x, y, top), (x + dx * 0.85, y + dy * 0.85, top), 0.3, s.steel, sides=10)


def build(variant):
    role, st, season = variant.split("_")
    s = Site(role == "source", st == "on", season == "winter")
    s.yard()
    s.fence()
    for x, y in L.TRANSFORMERS[role]:
        s.transformer(x, y)
    if s.src:
        s.hut(-6.8, 7.2, 2.6, 1.7)
    else:
        s.cabinets(-7.4, 6.4, 6)
        for y in (-7.6, -4.6, -1.6):
            s.breaker(-7.0, y)
    s.status(8.6, 8.2)
    s.flood(-9.2, -9.0)
    s.sign("E", 4.4, 11.6)
    for d in L.STEP.values():
        entry(s, *d)
