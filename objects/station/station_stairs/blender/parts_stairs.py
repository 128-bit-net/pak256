"""高架の駅の階段と入口（#1693）の Blender モデルが共有する部品。MIT License。bpy の中だけで読み込む。

座標と敷地の部品は駅舎（station_houses/blender/parts_house_station.py）と同じ。寸法は ../stairs_layout.py。
変種は <std|mono|low>_r<向き> と、その雪（_snow）、それぞれの舗装だけの絵（_bare。影を升の縁で消すのに使う）、道具の絵の元（<std|mono|low>-icon。大きく描く名前の決まりは tools/blender/iconsize.py）。
床は、駅前広場の部品（station_plaza/blender/parts_plaza.py の paving_mat）と同じ舗装を升の縁まで敷く（隣の升と目地・色・雪のむらがつながる）。
等倍で 1m は横 4.8px・高さ 5.9px。手すりと縁は 0.18m（1px）より細くしない。
"""
import math
import os
import random
import sys

from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, ".."), os.path.join(HERE, "..", "..", "station_houses", "blender"), os.path.join(HERE, "..", "..", "station_plaza", "blender")]
import parts_house_station as H  # noqa: E402
import parts_plaza as PL  # noqa: E402
import stairs_layout as L  # noqa: E402
from common import G, cyl, light_mat, mat  # noqa: E402
from parts import bmat  # noqa: E402

V = H.V
E = L.T
VARIANTS = tuple(f"{r}{v}" for r in L.RAILS for v in [f"_r{i}{w}{b}" for b in ("", "_bare") for w in ("", "_snow") for i in range(L.LAYOUTS)] + ["-icon"])
ICON_ROT = 1                     # 道具の絵の向き（段が手前を向く）


class Stairs(H.House):
    def __init__(self, variant):
        rail, turn = variant.replace("-", "_").split("_", 1)
        self.icon = turn == "icon"
        self.bare = turn.endswith("_bare")
        super().__init__(turn.removesuffix("_bare"))
        if self.icon:
            self.rot = ICON_ROT
        self.back = {0: ("-x", "-y"), 1: ("+x", "-y"), 2: ("+x", "+y"), 3: ("-x", "+y")}[self.rot]   # 画面の奥を向く側
        self.rnd = random.Random(1693)
        self.Z, self.end = L.RAILS[rail]["floor"], L.RAILS[rail]["end"]
        self.foot, self.top, self.walk, self.flip = L.FOOT_X, L.TOP_X, L.WALK_X, False
        self.low = rail == "low"
        if self.low:
            o = L.LOW[self.rot]
            self.end, self.flip = L.LOW_ICON_END if self.icon else o["end"], o["flip"]
            self.foot, self.top, self.walk = o["walk"] - L.LOW_RUN, o["walk"], (o["walk"], o["walk"] + L.WALK_X[1] - L.WALK_X[0])
        if self.flip:                                         # 裏返すと、画面の奥を向く x の側が入れ替わる
            self.back = tuple({"-x": "+x", "+x": "-x"}.get(k, k) for k in self.back)
        self.closed = self.low and self.rot > 1          # 通路の終わりを壁で閉じる（駅が手前の向きは、ホームの床の下に見える）
        self.steps, self.mid = L.steps(self.Z, self.foot, self.top)
        self.line = L.slope(self.Z, self.foot, self.top)
        P = self.P
        self.m.update(
            conc2=bmat("t_conc", (0.47, 0.455, 0.415), P, rough=0.92, spec=0.12, noise=(1.2, 0.06), streak=(1.1, 0.16, True), grime=(0.22, 0.0, 2.5)),
            tread=bmat("t_tread", (0.50, 0.505, 0.51) if self.winter else (0.66, 0.64, 0.58), P, rough=0.9, spec=0.1, noise=(2.0, 0.05)),
            riser=mat("t_riser", (0.17, 0.165, 0.155), rough=0.95, spec=0.05),
            steel=bmat("t_steel", (0.115, 0.185, 0.175), P, rough=0.55, spec=0.35, noise=(1.2, 0.08)),
            steel_lt=bmat("t_steel_lt", (0.19, 0.285, 0.27), P, rough=0.55, spec=0.35, noise=(1.2, 0.06)),
            rail=mat("t_rail", (0.60, 0.61, 0.60), rough=0.4, spec=0.5),
            cream=bmat("t_cream", (0.66, 0.62, 0.50), P, rough=0.75, spec=0.2, noise=(1.0, 0.04), streak=(1.2, 0.10, True)),
            silver=bmat("t_silver", (0.56, 0.575, 0.59), P, rough=0.5, spec=0.4, noise=(1.0, 0.04)),
            pane=mat("t_pane", (0.095, 0.165, 0.205), rough=0.12, spec=0.6),
            pane_hi=mat("t_pane_hi", (0.24, 0.35, 0.40), rough=0.12, spec=0.6),
            rack=mat("t_rack", (0.52, 0.53, 0.53), rough=0.5),
            tyre=mat("t_tyre", (0.075, 0.078, 0.082), rough=0.8),
            spokes=mat("t_spokes", (0.44, 0.45, 0.45), rough=0.7),
            bike_red=mat("t_bike_red", (0.52, 0.075, 0.055), rough=0.5),
            bike_blue=mat("t_bike_blue", (0.075, 0.20, 0.42), rough=0.5),
            bike_cream=mat("t_bike_cream", (0.70, 0.62, 0.42), rough=0.5),
            snow_lo=bmat("t_snow_lo", (0.60, 0.635, 0.69), P, rough=0.9, spec=0.2),      # 雪の下の桟が透けて見える筋
        )

    def lit(self, m, name):
        """材質 m に夜の灯り name（tools/lights.py）の印を付けた写し。"""
        return light_mat(self.m[m], name)

    # ---- 形 ----
    def beam(self, p0, p1, w, m, h=None, name="beam"):
        """2 点を結ぶ角材（断面 w × h）。"""
        p, q = Vector(G(*p0)), Vector(G(*p1))
        d = (q - p).normalized()
        side = d.cross(Vector((0, 0, 1)))
        side = (side.normalized() if side.length > 1e-4 else Vector((1, 0, 0))) * w / 2
        up = side.cross(d).normalized() * (h or w) / 2
        v = [tuple(e + s * side + t * up) for e in (p, q) for s, t in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        f = [(0, 1, 2, 3), (7, 6, 5, 4)] + [(i, (i + 1) % 4, 4 + (i + 1) % 4, 4 + i) for i in range(4)]
        return V.solid(name, v, f, self.m[m], self.P)

    def cross(self, a, b, c, d, w, m):
        """四角 a-b（下）・c-d（上。c は a の上）の筋かい。"""
        self.beam(a, d, w, m, name="brace")
        self.beam(b, c, w, m, name="brace")

    def band(self, pts, lo, hi, y0, y1, m, name="band"):
        """折れ線 pts [(x, z)] に沿う、上下 lo〜hi の帯。"""
        return self.ext("y", [(x, z + lo) for x, z in pts] + [(x, z + hi) for x, z in reversed(pts)], y0, y1, m, name)

    def nose(self, x):
        """x の所の、段の鼻の線の高さ。"""
        for (x0, z0), (x1, z1) in zip(self.line, self.line[1:]):
            if x <= x1:
                return z0 + (z1 - z0) * (x - x0) / (x1 - x0)
        return self.line[-1][1]

    def up(self, t):
        """上り口 0 〜 踊り場 1 の x。"""
        return self.foot + (self.top - self.foot) * t

    # ---- 階段 ----
    def flight(self, body, tread, riser, depth=0.75, solid=True, open_to=None):
        """段。踏み面は明るい板、蹴上げは暗い面、側面は段の形の見える「ささら」。solid = False なら、下の見える板の段。
        open_to = 屋根の無い段の終わりの x（省くと全部）。冬はそこまでの段の両脇に、除雪して寄せた雪を残す（真ん中は通る所）。"""
        y0, y1 = L.STAIR_Y
        st, rise = self.steps, self.steps[0][2]
        if solid:
            top = [(st[0][0], 0.0)]
            for x0, x1, z in st:
                top += [(x0, z - 0.06), (x1, z - 0.06)]
            x1, z1 = st[-1][1], st[-1][2]
            low = [(x1, z1 - depth - 0.35)] + [(x, z - depth - rise) for x, z in reversed(self.line[1:3])] + [(self.foot + depth + 0.5, 0.0)]
            self.ext("y", top + low, y0 + 0.06, y1 - 0.06, body, "flight")
        for x0, x1, z in st + [(self.top, self.top + 0.3, self.Z)]:
            self.b(x0 - 0.10, x1, y0, y1, z - 0.15, z + (0.0 if x0 < self.top else 0.012), tread, name="tread")
            if solid:
                self.b(x0 - 0.03, x0 + 0.05, y0 + 0.1, y1 - 0.1, z - rise, z - 0.15, riser, name="riser")
            if self.winter and x0 < self.top and (open_to is None or x1 < open_to + 0.3):
                for q, sg in ((y0 + 0.02, 1), (y1 - 0.02, -1)):
                    w = self.rnd.uniform(0.44, 0.66)
                    self.b(x0 - 0.06, x1, *sorted((q, q + sg * w)), z - 0.02, z + self.rnd.uniform(0.13, 0.20), "snow", bevel=0.05, name="stepsnow")

    def handrail(self, y, m, post, top=1.05, w=0.18, every=3, mid=True):
        """段に沿う手すり。"""
        self.band(self.line, top - w, top, y - w / 2, y + w / 2, m, "handrail")
        if mid:
            self.band(self.line, 0.50, 0.62, y - 0.06, y + 0.06, m, "midrail")
        for i, (x0, x1, z) in enumerate(self.steps):
            if i % every == 0:
                x = x0 + 0.25
                self.b(x - 0.08, x + 0.08, y - 0.08, y + 0.08, z - 0.05, self.nose(x) + top - w, post, name="railpost")

    # ---- 敷地 ----
    def paving(self, heaps=()):
        """駅前広場の部品と同じ無地の舗装を、升の縁まで敷く（親の下に置かず、ゲームの座標のまま。向きの違う升とも目地がつながる）。
        升の外へはみ出す分は render_stairs.py が切る。heaps = 冬に雪を寄せる所 (x, y, 半幅 x, 半幅 y)。道具の絵は階段のまわりだけに敷く。"""
        e = E + PL.D.PAD
        r = [(*((self.foot - 1.8, E) if self.low else (-E, 8.0)), -E, -5.0)] if self.icon else [(-e, e, -e, e)]
        if self.flip:
            heaps = [(-x, y, hx, hy) for x, y, hx, hy in heaps]
        for _ in range(self.rot):
            r = [(y0, y1, -x1, -x0) for x0, x1, y0, y1 in r]
            heaps = [(y, -x, hy, hx) for x, y, hx, hy in heaps]
        V.fast_box("paving", *r[0], 0.0, PL.D.PAVE_Z, PL.paving_mat(False, self.winter, self.rot, heaps))

    def bed(self, x0, x1, y0, y1, trees=(), seed=3):
        """石の縁の植え込み（駅前広場の部品の planter と同じ作り）。trees = (x, y, 高さ, 樹冠の半径, 種)。"""
        z, rnd = PL.D.PAVE_Z, random.Random(seed)
        self.kerb((x0, x1, y0, y1), 0.38, z + 0.40)
        self.box("soil", x0 + 0.3, x1 - 0.3, y0 + 0.3, y1 - 0.3, z + 0.28)
        for t in trees:
            self.tree(*t)
        nx, ny = max(1, round((x1 - x0 - 0.6) / 1.0)), max(1, round((y1 - y0 - 0.6) / 1.0))
        for i in range(nx):
            for j in range(ny):
                x = (x0 + x1) / 2 + (i - (nx - 1) / 2) * (x1 - x0 - 0.7) / nx + rnd.uniform(-0.12, 0.12)
                y = (y0 + y1) / 2 + (j - (ny - 1) / 2) * (y1 - y0 - 0.7) / ny + rnd.uniform(-0.1, 0.1)
                if all(math.hypot(x - t[0], y - t[1]) > 0.55 for t in trees):
                    self.bush(x, y, rnd.uniform(0.58, 0.76), rnd.uniform(0.75, 1.15))

    def cycles(self, x, y, n=3, pitch=1.5):
        """自転車置き場: 間を空けて止めた n 台（車輪は淡い輻を見せ、車体の色を太く）と、低い鋼の輪止め。等倍で 1 台ずつ読める。"""
        z, b = PL.D.PAVE_Z, self.b
        b(x - 0.75, x + pitch * (n - 1) + 0.75, y - 1.02, y - 0.90, z + 0.42, z + 0.56, "rack", name="rackbar")
        for i in range(n + 1):
            a = x + pitch * (i - 0.5)
            b(a - 0.07, a + 0.07, y - 1.02, y - 0.90, z, z + 0.5, "rack", name="rackleg")
        for i in range(n):
            a, c = x + pitch * i, ("bike_red", "bike_cream", "bike_blue")[i % 3]
            for d in (-0.56, 0.56):
                for r, w, m in ((0.37, 0.10, "tyre"), (0.25, 0.14, "spokes")):
                    o = cyl("wheel", a, y + d, z + 0.37, r, w, "x", self.m[m], verts=18, parent=self.P)
                    o.data.polygons.foreach_set("use_smooth", [False] * len(o.data.polygons))
            k = 0.15
            for p, q in (((a, y - 0.56, z + 0.40), (a, y - 0.16, z + 0.80)), ((a, y - 0.16, z + 0.80), (a, y + 0.42, z + 0.84)),
                         ((a, y - 0.10, z + 0.36), (a, y + 0.42, z + 0.80)), ((a, y - 0.18, z + 0.84), (a, y - 0.06, z + 0.36)), ((a, y + 0.56, z + 0.40), (a, y + 0.40, z + 0.98))):
                self.beam(p, q, k, c, name="bikeframe")
            b(a - 0.27, a + 0.27, y + 0.34, y + 0.44, z + 0.96, z + 1.06, "tyre", name="bar")
            b(a - 0.11, a + 0.11, y - 0.36, y - 0.06, z + 0.88, z + 0.99, "snow" if self.winter else "tyre", name="saddle")

    def street(self, x, y):
        """街灯（駅舎と同じ物。頭と足元の舗装が夜に灯る）。"""
        self.lamp(x, y, PL.D.PAVE_Z, 3.9, arms=((-1, 0),))
        if self.winter:
            self.b(x - 1.02, x + 0.1, y - 0.14, y + 0.14, PL.D.PAVE_Z + 4.04, PL.D.PAVE_Z + 4.15, "snow", name="lampsnow")

    def face_sign(self, side, p, a0, a1, z0, z1, out=0.22):
        """案内板: 会社の色の細い枠・白い面・階段の絵の記号（文字は入れない）。裏の面は灰。枠は板の厚みの全部を通す（前の面だけだと、上の縁が 1px 未満になり点線に見える）。"""
        f = 0.2
        self.on(side, p, a0 + 0.02, a1 - 0.02, 0.0, out - 0.02, z0 + 0.02, z1 - 0.02, "metal", "signback")
        for c0, c1, q0, q1 in ((a0, a1, z0, z0 + f), (a0, a1, z1 - f, z1), (a0, a0 + f, z0 + f, z1 - f), (a1 - f, a1, z0 + f, z1 - f)):
            self.company(self.on(side, p, c0, c1, -0.02, out + 0.05, q0, q1, "under", "signframe"))
        self.on(side, p, a0 + f, a1 - f, out, out + 0.04, z0 + f, z1 - f, "white", "signface")
        c, w, h = (a0 + a1) / 2, min(a1 - a0, 2.6) * 0.15, (z1 - z0 - 2 * f) / 3
        for i in range(3):
            self.on(side, p, c + w * (i - 1.5), c + w * 1.5, out + 0.04, out + 0.07, z0 + f + h * (i + 0.12), z0 + f + h * (i + 0.88), "blue", "signmark")

    def done(self):
        P = self.finish()
        if self.flip:
            P.scale.x *= -1
        if self.bare:                                         # 舗装（親の下に無い）だけを描く
            for o in P.children_recursive:
                o.hide_render = True
        return P


def begin(variant):
    """変種の場面を始める。"""
    return Stairs(variant)
