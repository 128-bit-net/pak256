"""管制塔（pak256_airport_tower）のモデル: 細い角の軸に、上へ外に開いたガラスの管制室と薄い庇の屋根を載せた物（#1451）。MIT License。

壁・青緑の帯・庇・窓の色はターミナル（#1450 の terminal/blender/parts_term.py）と同じ値。床は照明塔・舗装の升と同じ apron_full。
会社の色は軸の上の帯と入口の庇の縁（色1）だけ。夜は管制室の窓・入口の戸とその前の床・頂部の赤い障害灯。
モデルは入口を +y に書く。向き 0〜3 は入口（表）が北・西・南・東（ターミナルと同じ番号。裏返しでなく 90 度ずつの回転）。
"""
import math
import random

from common import G, glow_point, light_mat, mat
from parts_airport import PLACE_OPEN, Site, _make_consistent, apron_full, blender_matrix, bmat, mesh_obj, variants, wbox

CELL, ORIGIN_Y = 256, 192
VARIANTS = variants("a")
PLACE_TURN = (((-1, 0), (0, -1)), ((0, -1), (1, 0)), ((1, 0), (0, 1)), ((0, 1), (-1, 0)))
SIDES = ("top", "+x", "-x", "+y", "-y")
O = (0.0, 0.0)
H = 2.0                      # 軸の半分の幅（柱型の面）
WALL = H - 0.16              # 柱型の間の、くぼんだ壁の面
PIER = 0.62                  # 柱型の幅
BAND = (15.75, 16.9)         # 会社の色の帯（上の端は持ち送りに付ける。離すと段の上の面が点線に見える）
PORCH = H + 1.7              # 入口の箱の前の面
SEAMS = (4.15, 6.70, 9.25, 11.80, 14.35)   # 打ち継ぎの目地の高さ（真ん中。階段室の窓の間とそろう）


class Tower(Site):
    def __init__(self, variant):
        super().__init__(variant, PLACE_TURN)
        if self.icon:                       # 道具の絵は入口の見える側から
            self.turn = (self.turn[0], blender_matrix(PLACE_OPEN[0]))
        P = self.P
        self.M.update(
            plaster=bmat("t_plaster", (0.66, 0.635, 0.565), P, rough=0.8, spec=0.2, noise=(1.0, 0.03), streak=(1.1, 0.06, True), grime=(0.16, 0.2, 1.4)),
            teal=bmat("t_teal", (0.145, 0.235, 0.250), P, rough=0.55, spec=0.35, noise=(1.4, 0.06)),
            tbase=bmat("t_base", (0.25, 0.245, 0.23), P, rough=0.9, noise=(2.0, 0.08)),
            tcoping=bmat("t_coping", (0.61, 0.60, 0.56), P, rough=0.7, spec=0.25, noise=(1.5, 0.03)),
            slabtop=bmat("t_slabtop", (0.47, 0.465, 0.44), P, rough=0.85, noise=(1.8, 0.05)),
            unit=bmat("t_unit", (0.53, 0.54, 0.54), P, rough=0.55, spec=0.3, noise=(2.0, 0.05)),
            unit2=mat("t_unit2", (0.33, 0.35, 0.365), rough=0.55, spec=0.3),
            grille=mat("t_grille", (0.085, 0.09, 0.095), rough=0.7),
            tframe=mat("t_frame", (0.70, 0.70, 0.67), rough=0.6),
            mull=mat("t_mull", (0.30, 0.325, 0.335), rough=0.5, spec=0.4),
            dframe=mat("t_dframe", (0.13, 0.14, 0.145), rough=0.5, spec=0.4),
            g0=mat("t_g0", (0.045, 0.080, 0.115), rough=0.1), g1=mat("t_g1", (0.065, 0.105, 0.145), rough=0.1),
            g2=mat("t_g2", (0.100, 0.150, 0.195), rough=0.12), g3=mat("t_g3", (0.165, 0.230, 0.285), rough=0.15),
            seam=bmat("t_seam", (0.53, 0.51, 0.455), P, rough=0.9, spec=0.15, noise=(1.2, 0.03)),
            sill_desk=mat("t_desk", (0.15, 0.145, 0.13), rough=0.7), papers=mat("t_paper", (0.22, 0.21, 0.18), rough=0.7),
            beacon=mat("t_beacon", (0.60, 0.03, 0.02), rough=0.5),
        )
        apron_full(self)

    def on(self, side, p, a0, a1, d0, d1, z0, z1, m, name="w"):
        """壁の面 side（位置 p）に付ける箱。a = 面に沿った座標、d = 外への深さ。"""
        return wbox(self.P, side, p, a0, a1, d0, d1, z0, z1, self.M[m] if isinstance(m, str) else m, name=name)

    def square(self, name, z0, z1, r0, r1, m):
        """軸を中心にした四角い筒（半分の幅が、下で r0・上で r1）。"""
        v = [G(x * r, y * r, z) for z, r in ((z0, r0), (z1, r1)) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        o = mesh_obj(name, v, [(0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], self.M[m], self.P)
        _make_consistent(o)
        return o

    # ---- 管制室（外へ開いた 4 面のガラス）----
    CAB = (19.88, 23.2, 3.25, 4.1)          # ガラスの下と上の高さ・下と上の半分の幅
    PANES, SPLIT = 3, 0.60                  # 1 面の窓の数・下の濃いガラスの割合

    def pane_box(self, i, t0, t1, z0, z1, d0, d1, m, name="pane", lean=0.0):
        """面 i（0〜3）の傾いたガラスに沿う板。t = 面の横の割合（0〜1）、d = 面から外への出、lean = 上の辺を横へずらす割合。"""
        ca, cb, ra, rb = self.CAB
        c, s = ((1, 0), (0, 1), (-1, 0), (0, -1))[i]

        def at(t, z, d):
            r = ra + (rb - ra) * (z - ca) / (cb - ca)
            u = (2 * t - 1) * r
            return G(c * (r + d) - s * u, s * (r + d) + c * u, z)
        v = [at(t, z, d) for d in (d0, d1) for t, z in ((t0, z0), (t1, z0), (t1 + lean, z1), (t0 + lean, z1))]
        o = mesh_obj(name, v, [(0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)],
                     self.M[m] if isinstance(m, str) else m, self.P)
        _make_consistent(o)
        return o

    def glass(self, i):
        """面 i のガラス: 下を濃く・上を明るく、窓ごとに色を揺らす（ターミナルの glaze と同じ）。下の端に机、その上に手元の灯り（夜は部屋より明るい）。"""
        z0, z1 = self.CAB[:2]
        n, zm = self.PANES, z0 + (z1 - z0) * self.SPLIT
        rnd = random.Random(1451 + i)
        for j in range(n):
            lo, hi = rnd.choice(("g0", "g0", "g1", "g1", "g2")), rnd.choice(("g2", "g3", "g3"))
            a, b = j / n, (j + 1) / n
            self.pane_box(i, a, b, z0, zm, -0.2, 0.0, self.lit(lo, "glow"))
            self.pane_box(i, a, b, zm, z1, -0.2, 0.0, self.lit(hi, "glow"))
            self.pane_box(i, a, b, z0, z0 + 0.62, -0.1, 0.012, self.lit("sill_desk", "glow"), "desk")
            c = a + (0.62 if j % 2 else 0.40) / n
            self.pane_box(i, c - 0.075, c + 0.075, z0 + 0.62, z0 + 1.42, -0.1, 0.014, self.lit("papers", "warm_bright"), "desklamp")

    def cab(self):
        z0, z1, r0, r1 = self.CAB
        w, p = 0.075 / (r0 + r1), 0.12 / (r0 + r1)      # 方立・角の柱の半分の幅（面の幅の割合）
        for i in range(4):
            self.glass(i)
            for j in range(1, self.PANES):
                t = j / self.PANES
                self.pane_box(i, t - w, t + w, z0, z1, -0.05, 0.08, "mull", "mull")
            self.pane_box(i, 0.0, p, z0, z1, -0.05, 0.10, "tframe", "post")
            self.pane_box(i, 1 - p, 1.0, z0, z1, -0.05, 0.10, "tframe", "post")

    # ---- 軸 ----
    def shaft(self):
        B, on = self.B, self.on
        B(-H - 0.2, H + 0.2, -H - 0.2, H + 0.2, 0, 0.5, "tbase", name="plinth")
        B(-WALL, WALL, -WALL, WALL, 0.3, 17.0, "plaster", name="shaft")
        for x in (-1, 1):
            for y in (-1, 1):
                B(*sorted((x * H, x * (H - PIER))), *sorted((y * H, y * (H - PIER))), 0.4, 17.0, "plaster", name="pier")
        for side, p in (("+y", WALL), ("-y", -WALL)):          # 階段室の縦の窓: ガラスと青緑の板を交互に
            on(side, p, -0.80, 0.80, -0.02, 0.05, 4.3, 14.6, "teal", "stair")
            for k in range(4):
                z = 4.5 + k * 2.55
                on(side, p, -0.66, 0.66, 0.0, 0.08, z, z + 1.0, "g1", "stairglass")
                on(side, p, -0.66, 0.66, 0.0, 0.08, z + 1.0, z + 1.7, "g3", "stairglass")
        # 打ち継ぎの目地: 面の中の細い筋。軸の輪郭から出さず、角の手前で止める
        for side, sg in (("+y", 1), ("-y", -1), ("+x", 1), ("-x", -1)):
            for z in SEAMS:
                on(side, sg * WALL, PIER - H, H - PIER, -0.05, 0.012, z - 0.12, z + 0.12, "seam", "seam")
                for a0, a1 in ((-H + 0.14, PIER - H), (H - PIER, H - 0.14)):
                    on(side, sg * H, a0, a1, -0.05, 0.012, z - 0.12, z + 0.12, "seam", "seam")
        # 裏の通用口。入口の無い向きでも、縦の窓の下に戸と庇が見える
        on("-y", -WALL, -0.62, 0.62, 0.0, 0.10, 0.4, 2.75, "tframe", "backframe")
        on("-y", -WALL, -0.48, 0.48, 0.0, 0.14, 0.5, 2.6, "teal", "backdoor")
        on("-y", -WALL, -1.0, 1.0, 0.0, 0.8, 2.95, 3.2, "unit2", "backhood")
        # 両脇の壁の配管（裏寄りに 1 本ずつ。どの向きでも片方が見える）
        for side, p in (("+x", WALL), ("-x", -WALL)):
            on(side, p, -0.95, -0.63, 0.0, 0.30, 0.5, 15.8, "unit2", "pipe")
            for z in (4.2, 8.0, 11.8):
                on(side, p, -1.12, -0.46, 0.0, 0.36, z, z + 0.3, "unit", "clip")
        self.company(self.square("band", *BAND, H + 0.07, H + 0.07, "under"), faces=SIDES)

    def head(self):
        """持ち送り・青緑の腰・管制室・薄い屋根・障害灯・屋根の上の物。"""
        self.square("flare", 16.88, 18.3, H + 0.07, 3.35, "plaster")
        self.square("slab", 18.3, 18.65, 3.5, 3.5, "tcoping")
        self.square("waist", 18.6, 19.65, 3.28, 3.28, "teal")
        self.square("sill", 19.62, 19.9, 3.42, 3.48, "tcoping")
        self.cab()
        self.square("cabhead", 23.15, 23.55, 4.2, 4.25, "plaster")
        self.square("eave", 23.5, 23.85, 4.75, 4.75, "tcoping")
        self.square("roof", 23.8, 23.9, 4.4, 4.4, "slabtop")
        self.B(-1.35, 1.35, -1.35, 1.35, 23.85, 24.75, "plaster", name="house")
        self.B(-1.5, 1.5, -1.5, 1.5, 24.75, 24.95, "tcoping", name="housetop")
        self.C(0, 0, 25.52, 0.17, 1.24, "z", "steel_lt", verts=12, name="mast")
        self.C(0, 0, 26.16, 0.40, 0.12, "z", "steel", verts=16, name="beaconfoot")
        self.C(0, 0, 26.53, 0.36, 0.64, "z", self.lit("beacon", "tail"), verts=16, name="beacon")
        self.cap(-4.75, 4.75, -4.75, 4.75, 23.9, 0.2, inset=0.12)
        self.cap(-1.5, 1.5, -1.5, 1.5, 24.95, 0.2)
        self.roof()

    def roof(self):
        """屋根の縁の低い立ち上がり・白い丸い覆い・横木 2 段のアンテナの柱。真ん中の障害灯を、どの向きでも隠さない。"""
        r, w, z0, z1 = 4.45, 0.3, 23.84, 24.45
        for sg in (-1, 1):
            for x0, x1, y0, y1 in ((-r, r, *sorted((sg * r, sg * (r - w)))), (*sorted((sg * r, sg * (r - w))), -r + w, r - w)):
                self.B(x0, x1, y0, y1, z0, z1, "tcoping", name="upstand")
                self.cap(x0, x1, y0, y1, z1, 0.16, inset=0.0)
        x, y = 2.7, -2.7
        self.C(x, y, 24.25, 0.62, 0.8, "z", "unit2", name="domefoot")
        self.ball(x, y, 25.3, 1.0, "white", "dome")
        if self.winter:                       # 覆いの上の雪（縁は覆いの中へ潜らせる）
            self.ball(x, y, 25.3, 1.0, "snow", "sn_dome", rings=5, swell=0.14)
        x, y = -2.7, 2.7
        self.B(x - 0.4, x + 0.4, y - 0.4, y + 0.4, 23.85, 24.3, "unit2", name="arrayfoot")
        self.C(x, y, 25.6, 0.16, 3.0, "z", "steel_lt", verts=12, name="arraymast")
        for z in (26.0, 26.9):
            self.B(x - 1.0, x + 1.0, y - 0.13, y + 0.13, z, z + 0.26, "steel_lt", name="arm")

    def ball(self, x, y, z, r, m, name, rings=12, swell=0.0, n=24, k=12):
        """球の、上から rings 段（全部で k 段）。swell = てっぺんの膨らみ（下の縁へ向けて減り、縁では面の少し下に入る）。"""
        v = []
        for j in range(rings + 1):
            q, t = r + (swell * (1 - (j / rings) ** 2) - 0.03 if swell else 0.0), math.pi * j / k
            v += [G(x + q * math.sin(t) * math.cos(2 * math.pi * i / n), y + q * math.sin(t) * math.sin(2 * math.pi * i / n), z + q * math.cos(t)) for i in range(n)]
        o = mesh_obj(name, v, [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in range(rings) for i in range(n)], self.M[m], self.P)
        for p in o.data.polygons:
            p.use_smooth = True

    def foot(self):
        """入口の箱と庇・空調の箱・入口の前の床の光。"""
        B, on = self.B, self.on
        B(-1.75, 1.75, H - 0.2, PORCH, 0, 3.0, "plaster", name="porch")
        on("+y", PORCH, -1.16, 1.16, -0.1, 0.05, 0.0, 2.46, "dframe", "doorframe")
        for a in (-1.0, 0.0):
            on("+y", PORCH, a + (0.07 if a else 0.02), a + (0.93 if a else 0.98), 0.0, 0.09, 0.12, 2.3, self.lit("g1", "entrance"), "leaf")
        B(-2.15, 2.15, H - 0.05, PORCH + 0.8, 3.0, 3.2, "tcoping", name="canopy")
        self.pc(-2.15, 2.15, PORCH + 0.8, PORCH + 0.98, 2.9, 3.24, faces=("+y",), name="fascia")
        self.cap(-2.15, 2.15, H, PORCH + 0.8, 3.2, 0.18)
        self.cap(-1.0, 1.0, -WALL - 0.8, -H, 3.2, 0.16, inset=0.0)
        x, y, z = -H - 1.6, 0.6, 1.7          # 空調の箱（中心と高さ）
        B(x - 0.85, x + 0.85, y - 1.2, y + 1.2, 0, z, "unit", bevel=0.05, name="ahu")
        for side, p, a, half in (("+y", y + 1.2, x, 0.61), ("-y", y - 1.2, x, 0.61), ("+x", x + 0.85, y, 0.77), ("-x", x - 0.85, y, 0.77)):
            on(side, p, a - half, a + half, -0.02, 0.03, 0.35, z - 0.3, "grille", "grille")
        self.C(x, y, z + 0.07, 0.70, 0.18, "z", "unit2", name="fanrim")
        self.C(x, y, z + 0.09, 0.58, 0.20, "z", "grille", name="fan")
        if not self.icon:
            glow_point(0.0, PORCH + 1.5, 0.05, parent=self.P, radius=3.2)


def build(variant):
    s = Tower(variant)
    s.shaft()
    s.head()
    s.foot()
    return s.finish()
