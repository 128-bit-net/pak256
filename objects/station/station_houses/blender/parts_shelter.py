"""山里の無人駅の待合（#1489）の部品: 板張り・板葺きの屋根・野石の台・土の坂・踏み跡・草・脇の小物。MIT License。bpy の中だけで読み込む。

座標は駅舎と同じ（parts_house_station.py）。敷地は舗装せず、下の草の地面を見せる。だから地面の影は、影だけを落とした灰の地面の絵から作る
（変種 ref = 何も無い灰の地面、r<向き>_shadow = 物を写さず影だけを落とした地面。tools/blender/shadow.py）。
"""
import math
import os
import random
import sys

import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "..", "..", "..", "scenery", "decor")]
import palette  # noqa: E402
import parts_house_station as H  # noqa: E402
from common import G, cyl, mat  # noqa: E402
from parts import bmat, mesh_obj  # noqa: E402

F = H.parts_ground.F
E, PZ = H.E, H.PZ
VARIANTS = H.VARIANTS + ("ref",) + tuple(f"r{i}_shadow" for i in range(4))

HX = 2.5                          # 小屋の幅の半分
YF, YB = -10.9, -7.9              # 小屋の開いた側・裏の壁
TX0, TX1, TY1 = -4.1, 4.2, -7.1   # 台の左右の端と裏の端（-y の端は升の辺で、ホームの縁に接する）
WALK = 3.35                       # 小屋の脇の通り道の中心の x（裏の坂と踏み跡がつながる）


def lin(rgb, k=1.0):
    """palette の色（光を付ける前の sRGB）→ 線形の色。"""
    return tuple(k * (((v / 255 + 0.055) / 1.055) ** 2.4) for v in rgb)


class Shelter(H.House):
    def __init__(self, variant):
        self.shadow, self.icon = variant.endswith("_shadow"), variant == "icon"
        super().__init__(variant.removesuffix("_shadow"))
        if self.icon:
            self.rot = 2                  # 道具の絵は、開いた側（ベンチと掲示板）を手前に向ける
        self.rnd = random.Random(1489)
        tones = self.tones
        earth = lin(palette.EARTH, 1.45)
        tones("earth", earth, (0.86, 1.0, 1.22), snow=0.9, rough=0.97, spec=0.06, noise=(2.6, 0.16), noise2=(0.7, 0.10, 0.35, 0.65), bump=(14, 0.5))
        tones("verge", tuple(0.5 * a + 0.5 * b for a, b in zip(earth, (0.150, 0.225, 0.066))), (0.92, 1.0, 1.1), snow=0.95, rough=0.97, spec=0.05, noise=(2.2, 0.22))
        tones("trod", (0.40, 0.44, 0.48), (0.78, 1.0, 1.15), snow=0.58, rough=0.97, spec=0.06, noise=(2.6, 0.10))     # 冬の踏み跡（踏まれた雪の淡い影）
        tones("grit", (0.375, 0.325, 0.245), (0.88, 1.0, 1.10), snow=0.85, rough=0.97, spec=0.06, noise=(4.0, 0.15), noise2=(0.8, 0.10, 0.35, 0.65), bump=(26, 0.6))
        tones("rock", (0.31, 0.295, 0.255), (0.72, 0.95, 1.2), snow=0.9, rough=0.95, spec=0.1, noise=(3.0, 0.12), bump=(9, 0.4))
        tones("log", (0.215, 0.145, 0.085), (0.78, 1.0, 1.2), snow=0.9, rough=0.9, spec=0.1, noise=(3.0, 0.14))
        tones("bench", (0.80, 0.53, 0.26), (0.9, 1.0, 1.08), rough=0.75, spec=0.2, noise=(3.0, 0.08))
        tones("rail", (0.300, 0.235, 0.165), (0.85, 1.0, 1.15), snow=0.9, rough=0.92, spec=0.1, noise=(4.0, 0.15))
        tones("ends", (0.52, 0.375, 0.21), (0.72, 1.0, 1.15), snow=0.9, rough=0.92, spec=0.06, noise=(5.0, 0.15))
        tones("blade", (0.30, 0.27, 0.19) if self.winter else (0.165, 0.270, 0.075), (0.80, 1.0, 1.25), snow=0.55, rough=0.9, spec=0.08)
        tones("bush", (0.125, 0.225, 0.062), (0.85, 1.0, 1.2), snow=0.95, rough=0.92, spec=0.08, noise=(1.8, 0.25), bump=(6, 0.7))
        self.m["gap"] = mat("x_gap", (0.045, 0.032, 0.022), rough=0.95, spec=0.05)
        self.m["paper"] = mat("x_paper", (0.66, 0.63, 0.54), rough=0.85)
        self.m["paper2"] = mat("x_paper2", (0.55, 0.50, 0.36), rough=0.85)

    def tones(self, key, color, spread=(0.82, 1.0, 1.16), snow=0.0, **kw):
        """同じ材質の明るさ違いを key0・key1・key2 に作る。snow は冬に上向きの面へ混ぜる雪の量。"""
        for i, k in enumerate(spread):
            self.m[f"{key}{i}"] = bmat(f"x_{key}{i}", tuple(c * k for c in color), self.P, **kw)
            if self.winter and snow:
                F.snowy(self.m[f"{key}{i}"], self.P, snow)

    def next_tone(self, last):
        return self.rnd.choice([k for k in range(3) if k != last])

    # ---- 板 ----
    def boards(self, side, p, a0, a1, z0, top, key, w=0.62, gap=0.09, d=0.06):
        """縦の板張り。top(a) = 上端の高さ。板ごとに色を変え、すき間に暗い下地を見せる。"""
        n, last = 2 * max(1, round((a1 - a0) / w / 2)), -1
        lo, hi = (p, p + d) if side[0] == "+" else (p - d, p)
        for i in range(n):
            c0, c1 = a0 + (a1 - a0) * i / n + gap / 2, a0 + (a1 - a0) * (i + 1) / n - gap / 2
            last = self.next_tone(last)
            self.ext(side[1], [(c0, z0), (c1, z0), (c1, top(c1)), (c0, top(c0))], lo, hi, f"{key}{last}", "board")

    def laps(self, side, p, z0, z1, span, key, pitch=0.42, d=0.05):
        """横の下見板。span(z) = その高さの (a0, a1)。段の間に影の線が出る。"""
        n, last = max(1, round((z1 - z0) / pitch)), -1
        lo, hi = (p, p + d) if side[0] == "+" else (p - d, p)
        for i in range(n):
            q0, q1 = z0 + (z1 - z0) * i / n, z0 + (z1 - z0) * (i + 1) / n
            (l0, r0), (l1, r1) = span(q0), span(q1 - 0.05)
            last = self.next_tone(last)
            self.ext(side[1], [(l0, q0), (r0, q0), (r1, q1 - 0.05), (l1, q1 - 0.05)], lo, hi, f"{key}{last}", "lap")

    # ---- 屋根 ----
    def roof(self, eave, ridge, p0, p1, key, pitch=0.75, seg=0.62, lip=0.12, base=0.12, strip=0.15, upright=False):
        """板で葺いた斜面（棟は y の向き。eave・ridge は (x, z)）。段の下端に暗い帯（材質 butt）を置いて、段の影を 1 画素で見せる。
        upright: 棟から軒まで通しの板を縦に並べ、継ぎ目を目板で押さえる。"""
        (qa, za), (qb, zb) = eave, ridge
        ln = math.hypot(qb - qa, zb - za)
        uq, uz = (qb - qa) / ln, (zb - za) / ln
        nq, nz = (-uz, uq) if uq > 0 else (uz, -uq)
        rnd = self.rnd

        def at(s, n):
            return qa + uq * s + nq * n, za + uz * s + nz * n
        self.at = at
        self.ext("y", [at(0, 0), at(ln, 0), at(ln, base), at(0, base)], p0 + 0.02, p1 - 0.02, "gap", "roofbase")
        self.ext("y", [at(-0.05, -0.10), at(0.10, -0.10), at(0.10, base), at(-0.05, base)], p0 + 0.02, p1 - 0.02, "butt", "eaveboard")   # 軒先の影
        if self.winter:
            self.ext("y", [at(-0.06, base - 0.03), at(-0.12, base + 0.10), at(0.10, base + 0.28), at(ln, base + 0.28), at(ln, base - 0.03)], p0 - 0.03, p1 + 0.03, "snow", "roofsnow")
            return
        if upright:
            n, last = round((p1 - p0) / 0.72), -1
            for i in range(n):
                c0, c1 = p0 + (p1 - p0) * i / n, p0 + (p1 - p0) * (i + 1) / n
                last = self.next_tone(last)
                e = rnd.uniform(-0.10, 0.02)
                self.ext("y", [at(e, base - 0.01), at(e, base + 0.05), at(ln, base + 0.05), at(ln, base - 0.01)], c0, c1, f"{key}{last}", "plank")
                if i:
                    self.ext("y", [at(-0.04, base), at(-0.04, base + 0.13), at(ln, base + 0.13), at(ln, base)], c0 - 0.08, c0 + 0.08, "butt", "batten")
            return
        n = max(1, round(ln / pitch))
        for i in range(n):
            s0, s1 = ln * i / n - (0.05 if i == 0 else 0), ln * (i + 1) / n
            k, off = max(1, round((p1 - p0) / seg)), 0.5 * (i % 2)
            cuts = [p0] + [p0 + (p1 - p0) * (j + off) / k for j in range(1 - (i % 2), k) if 0 < j + off < k] + [p1]
            for c0, c1 in zip(cuts, cuts[1:]):
                up = base + lip + rnd.uniform(-0.015, 0.015)
                self.ext("y", [at(s0 + strip, base - 0.01), at(s0 + strip, up), at(s1, base + 0.02), at(s1, base - 0.01)], c0, c1, f"{key}{rnd.choice((0, 1, 1, 2))}", "tile")
            self.ext("y", [at(s0, base - 0.01), at(s0, base + lip - 0.03), at(s0 + strip, base + lip - 0.03), at(s0 + strip, base - 0.01)], p0 + 0.01, p1 - 0.01, "butt", "course")

    # ---- 台・坂・踏み跡 ----
    def terrace(self):
        """ホームと同じ高さの、土と砂利の小さい台。3 方は野石積み。-y の面はホームの縁に接するので、上の砂利を升の辺まで通し、石の頭も出さない。"""
        b, r = self.b, self.rnd
        x0, x1, y0, y1, w = TX0, TX1, -E, TY1, 0.22
        b(x0 + 0.1, x1 - 0.1, y0 + 0.02, y1 - 0.1, 0.0, PZ - 0.03, "gap", name="fill")
        b(x0 + w, x1 - w, y0, y1 - w, PZ - 0.10, PZ, "grit1", name="top")
        for k in range(26):                                   # 踏まれて色の違う所と、散った砂利
            self.patch(r.uniform(x0 + 0.7, x1 - 0.7), r.uniform(y0 + 0.7, y1 - 0.6), r.uniform(0.16, 0.55), PZ + 0.006 + 0.0004 * k, f"grit{r.choice((0, 2))}")
        for side, p, a0, a1 in (("+y", y1 - w, x0, x1), ("-x", x0 + w, y0, y1 - w), ("+x", x1 - w, y0, y1 - w), ("-y", y0 + w, x0 + w, x1 - w)):
            hidden = side == "-y"
            for i in range(3):
                h0, h1 = PZ * i / 3 + (0.03 if i else 0), PZ * (i + 1) / 3 - 0.02
                if i == 2:
                    h1 = PZ - 0.10 if hidden else PZ
                a = a0
                while a < a1 - 0.05:
                    step = r.uniform(0.42, 0.85)
                    e = a1 if a1 - a - step < 0.3 else a + step
                    edge = side[1] == "x" and a == a0         # ホームの縁に触れる石: すき間を空けず、頭をそろえる
                    out = w + (0.0 if hidden else r.uniform(-0.03, 0.10))
                    self.on(side, p, a + (0.0 if edge else 0.03), e - 0.03, -0.05, out, h0, h1 + (r.uniform(0.015, 0.07) if i == 2 and not hidden and not edge else 0.0),
                            f"rock{r.choice((0, 1, 1, 2))}", "stone")
                    a = e

    def patch(self, x, y, rad, z, m):
        """地面の上の不定形の薄い面。"""
        n, r = 11, self.rnd
        v = [G(x + rad * r.uniform(0.65, 1.15) * math.cos(6.2832 * i / n), y + rad * r.uniform(0.65, 1.15) * math.sin(6.2832 * i / n), z) for i in range(n)]
        return mesh_obj("patch", v, [tuple(reversed(range(n)))], self.m[m], self.P)

    def ramp(self):
        """台から裏の地面へ下りる土の坂。下り切った y を返す。"""
        r, x, y = self.rnd, WALK, TY1
        y1 = y + 3.6
        self.ext("x", [(y - 0.3, 0.0), (y - 0.3, PZ + 0.012), (y, PZ + 0.012), (y + 1.8, 0.50), (y1, 0.03), (y1, 0.0)], x - 0.70, x + 0.70, "earth2", "ramp")
        self.ext("x", [(y - 0.02, 0.0), (y - 0.02, PZ - 0.08), (y + 1.8, 0.40), (y1 - 0.2, 0.0)], x - 0.98, x + 0.98, "earth0", "rampside")
        for i in range(8):
            for sx in (-1, 1):
                yy = y + 0.25 + 0.42 * i + r.uniform(-0.1, 0.1)
                self.stone(x + sx * r.uniform(0.80, 0.98), yy, r.uniform(0.13, 0.22), max(0.0, PZ * (1 - (yy - y) / 3.5)) - 0.05)
        return y1

    def trail(self, y0, bend=-0.8, seed=5, half=0.56, core=0.30, verge=0.17, flare=0.42, wob=0.09, worn="earth2", green=0, tufts=5):
        """坂の下から +y の升の端まで必ず届く、土の踏み跡（幅は 2 × (half + verge)）。縁は草と土の中間の色でなじませ、升の端の手前 4.5m から flare だけ広げて終える。
        green = 踏み跡の中に残る草の斑の数、tufts = 道端の草むらの数。冬は _snowtrail（踏まれた雪の途切れ途切れの淡い影）に替え、縁と道端の草は雪に埋める。
        影の変種には置かない（地面に貼り付く薄い面が、影の絵では縁に沿う暗い線になる）。"""
        if self.shadow:
            return
        r = random.Random(seed)
        end = y0 + 3.4 if self.icon else E                    # 道具の絵は小屋を大きく見せるため、道を短く切る
        n = 72
        ys = [y0 - 0.25 + (end - y0 + 0.25) * i / n for i in range(n + 1)]

        def mid(y):
            t = (y - y0) / (E - y0)
            u = max(0.0, min(1.0, t))
            u = u * u * (3 - 2 * u)
            return WALK * (1 - u) + bend * 0.9 * math.sin(math.pi * 2 * max(0.0, t)) * (1 - t)

        def wide(y):
            q = max(0.0, min(1.0, (y - (E - 4.5)) / 4.5))
            return 0.16 * max(0.0, 1 - (y - y0) / 1.6) + 0.06 * math.sin(1.1 * y + seed) + flare * q * q
        layers = ((half + verge, wob * 1.5, 0.022, "verge1"), (half, wob, 0.032, "earth1"), (core, wob, 0.042, worn))
        if self.winter:
            self._snowtrail(r, mid, wide, y0, end, half)
            layers = ()
        for hw, wb, z, m in layers:
            k = hw / (half + verge)
            v = []
            for y in ys:
                f = wide(y) * k
                v += [G(mid(y) - hw - f - r.uniform(-wb, wb), y, z), G(mid(y) + hw + f + r.uniform(-wb, wb), y, z)]
            mesh_obj("trail", v, [(2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1) for i in range(n)], self.m[m], self.P)
        for k in range(0 if self.winter else 14):             # 真ん中のくぼみ
            y = r.uniform(y0 + 0.5, end - 0.8)
            self.patch(mid(y) + r.uniform(-0.25, 0.25), y, r.uniform(0.12, 0.25), 0.050 + 0.0003 * k, "earth0")
        for k in range(0 if self.winter else green):          # 踏み残された草
            y = r.uniform(y0 + 0.8, end - 0.5)
            self.patch(mid(y) + r.gauss(0, 0.28), y, r.uniform(0.16, 0.34), 0.056 + 0.0003 * k, f"verge{r.randrange(3)}")
        for k in range(0 if self.winter else 1 if self.icon else tufts):
            y = y0 + 0.9 + (end - y0 - 3.4) * (k + r.uniform(0.1, 0.9)) / max(1, tufts)
            self.tuft(mid(y) + r.choice((-1, 1)) * r.uniform(1.0, 1.5), y, r.uniform(0.25, 0.42), r.uniform(0.16, 0.30))
        self.mid = mid

    def _snowtrail(self, r, mid, wide, y0, end, half):
        """冬の踏み跡: 両端の細い、長さの違う淡い影をすき間を空けて並べ、中に踏み込んだくぼみを散らす。最後の 1 つは必ず升の端まで届く。"""
        y, k = y0 - 0.2, 0
        while y < end - 0.4:
            y1 = y + r.uniform(1.3, 4.6)
            if end - y1 < 1.6:
                y1 = end
            n, side, v = 8, r.uniform(-0.12, 0.12), []
            for i in range(n + 1):
                t = i / n
                yy = y + (y1 - y) * t
                taper = min(1.0, 0.30 + 2.6 * t, 1.0 if y1 == end else 0.30 + 2.6 * (1 - t))
                hw = (half * 0.95 + 0.8 * wide(yy)) * taper
                v += [G(mid(yy) + side - hw - r.uniform(-0.12, 0.12), yy, 0.030), G(mid(yy) + side + hw + r.uniform(-0.12, 0.12), yy, 0.030)]
            mesh_obj("trail", v, [(2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1) for i in range(n)], self.m["trod2"], self.P)
            for _ in range(max(1, round((y1 - y) / 1.1))):
                yy, k = r.uniform(y + 0.35, y1 - 0.35), k + 1
                self.patch(mid(yy) + side + r.uniform(-0.18, 0.18), yy, r.uniform(0.22, 0.36), 0.040 + 0.0003 * k, "trod1")
            y = y1 + r.uniform(0.45, 1.1)

    # ---- 草と小物 ----
    def stone(self, x, y, r, z=0.0):
        rr = self.rnd
        F.foliage(self.P, self.m[f"rock{rr.choice((1, 1, 2))}"], x, y, z + r * 0.3, r, rr.randrange(999), 0.7)

    def tuft(self, x, y, rad, h, z=0.0):
        """草むら（細い葉の束。葉ごとに 3 色。影の変種には置かない）。"""
        r = self.rnd
        if self.shadow:
            return None
        v, f, mi = [], [], []
        for i in range(int(12 + 60 * rad)):
            a, d = r.uniform(0, 6.2832), rad * math.sqrt(r.random())
            bx, by = x + d * math.cos(a), y + d * math.sin(a)
            hh = h * r.uniform(0.6, 1.1) * (1 - 0.45 * d / max(rad, 0.01))
            tx, ty = bx + 0.45 * d * math.cos(a) + r.uniform(-0.08, 0.08), by + 0.45 * d * math.sin(a) + r.uniform(-0.08, 0.08)
            t, w, k = r.uniform(0, 3.1416), r.uniform(0.06, 0.10), len(v)
            for j in range(3):
                q = t + 2.0944 * j
                v.append(G(bx + w * math.cos(q), by + w * math.sin(q), z - 0.02))
            v.append(G(tx, ty, z + hh))
            tone = r.choice((0, 1, 1, 2))
            for j in range(3):
                f.append((k + (j + 1) % 3, k + j, k + 3))
                mi.append(tone)
        o = mesh_obj("tuft", v, f, self.m["blade0"], self.P)
        o.data.materials.append(self.m["blade1"])
        o.data.materials.append(self.m["blade2"])
        o.data.polygons.foreach_set("material_index", mi)
        return o

    def skirt(self, density=1.0):
        """台の足元の草（野石と地面の境をなじませる）。坂の前は空ける。"""
        r = self.rnd
        for side, a0, a1 in (("+y", TX0, WALK - 1.35), ("-x", -E + 0.6, TY1), ("+x", -E + 0.6, TY1)):
            for _ in range(round((a1 - a0) * 1.25 * density)):
                a, d = r.uniform(a0, a1), r.uniform(0.20, 0.55)
                x, y = (a, TY1 + d) if side == "+y" else ((TX0 - d if side == "-x" else TX1 + d), a)
                self.tuft(x, y, r.uniform(0.22, 0.42), r.uniform(0.28, 0.58))

    def bush(self, x, y, rad, seed):
        """低い丸い茂み（高さは rad の 1.3 倍ほど）。"""
        r = random.Random(seed)
        F.foliage(self.P, self.m["bush1"], x, y, rad * 0.45, rad, seed, 0.8)
        for i in range(4):
            a = 1.571 * i + r.uniform(-0.4, 0.4)
            F.foliage(self.P, self.m[f"bush{r.choice((0, 1, 2))}"], x + rad * 0.72 * math.cos(a), y + rad * 0.72 * math.sin(a), rad * 0.30, rad * r.uniform(0.5, 0.68), seed * 7 + i, 0.8)
        for i in range(3):
            a = r.uniform(0, 6.28)
            self.tuft(x + rad * 1.35 * math.cos(a), y + rad * 1.35 * math.sin(a), 0.32, 0.35)

    def fence(self, x, ys, h=1.0):
        """古い柵の一部（y の向き。杭と 2 段の横木。端の横木は片方が落ちて地面に付く）。"""
        r = self.rnd
        for i, y in enumerate(ys):
            hh = h + r.uniform(-0.08, 0.12)
            self.b(x - 0.11, x + 0.11, y - 0.11, y + 0.11, 0.0, hh, f"rail{i % 3}", name="post")
            self.tuft(x + r.uniform(-0.2, 0.2), y + 0.15, 0.28, 0.35)
            self.snowcap(x - 0.13, x + 0.13, y - 0.13, y + 0.13, hh, 0.10, 0.0)
        for i, (a, c) in enumerate(zip(ys, ys[1:])):
            for j, z in enumerate((0.42, 0.80)):
                z1 = 0.08 if i == len(ys) - 2 and j else z + r.uniform(-0.05, 0.05)
                self.ext("x", [(a, z * h), (c, z1), (c, z1 + 0.15), (a, z * h + 0.15)], x + 0.07, x + 0.17, f"rail{(i + j) % 3}", "rail")

    def woodpile(self, x0, x1, y, rows=4, r0=0.17):
        """台の野石に寄せて積んだ薪（丸太の木口が +y を向く）。下の段ほど長い。"""
        r, z = self.rnd, r0
        n = round((x1 - x0) / (2 * r0))
        for i in range(rows):
            for k in range(n - i):
                x = x0 + r0 * (1 + i) + 2 * r0 * k
                out = r.uniform(-0.05, 0.05)
                cyl("log", x, y, z, r0 * r.uniform(0.92, 1.0), 0.95, "y", self.m[f"log{r.choice((0, 1, 2))}"], verts=10, parent=self.P)
                cyl("cut", x, y + 0.475 + out, z, r0 * 0.82, 0.10, "y", self.m[f"ends{r.choice((0, 1, 1, 2))}"], verts=10, parent=self.P)
            z += 1.74 * r0
        self.snowcap(x0 + 0.5, x1 - 0.5, y - 0.45, y + 0.42, z - 0.05, 0.14, 0.0)

    def stump(self, x, y):
        """薪割りの台と、散った割り木。"""
        cyl("stump", x, y, 0.24, 0.36, 0.48, "z", self.m["log1"], verts=14, parent=self.P)
        cyl("stumptop", x, y, 0.49, 0.31, 0.03, "z", self.m["ends1"], verts=14, parent=self.P)
        for dx, dy, ax in ((0.75, 0.25, "x"), (-0.35, 0.72, "y"), (0.55, -0.55, "y")):
            cyl("split", x + dx, y + dy, 0.10, 0.11, 0.6, ax, self.m["ends0"], verts=6, parent=self.P)

    def cart(self, x, y):
        """手で引く荷車（x の向き。荷台・側板・2 輪・梶棒。梶棒の先は地面に下ろす）。"""
        b = self.b
        b(x - 1.15, x + 1.15, y - 0.55, y + 0.55, 0.66, 0.80, "rail1", name="bed")
        for q in (-0.55, 0.55):
            b(x - 1.15, x + 1.15, y + q - 0.06, y + q + 0.06, 0.80, 1.10, "rail2", name="side")
            self.ext("y", [(x - 2.55, 0.10), (x - 1.1, 0.66), (x - 1.1, 0.80), (x - 2.55, 0.24)], y + q * 0.7 - 0.06, y + q * 0.7 + 0.06, "rail0", "shaft")
            for rr, d, m in ((0.58, 0.11, "log0"), (0.43, 0.14, "rail1"), (0.13, 0.20, "iron")):
                o = cyl("wheel", x + 0.15, y + q * 1.36, 0.58, rr, d, "y", self.m[m], verts=20, parent=self.P)
                o.data.polygons.foreach_set("use_smooth", [False] * len(o.data.polygons))
        b(x + 1.05, x + 1.17, y - 0.55, y + 0.55, 0.80, 1.10, "rail1", name="tail")
        self.snowcap(x - 1.1, x + 1.05, y - 0.5, y + 0.5, 0.80, 0.20, 0.0)

    def bench(self, y, x0=-1.75, x1=1.75):
        """線路を向く長いベンチ（座板・背もたれ）。"""
        b, z = self.b, PZ
        for k in range(2):
            b(x0, x1, y - 0.38 + 0.33 * k, y - 0.08 + 0.33 * k, z + 0.42, z + 0.52, f"bench{1 + k}", name="seat")
        b(x0, x1, y + 0.27, y + 0.36, z + 0.64, z + 1.06, "bench2", name="back")
        for x in (x0 + 0.2, 0.0, x1 - 0.2):
            b(x - 0.06, x + 0.06, y - 0.2, y + 0.33, z, z + 0.42, "log0", name="leg")
            b(x - 0.05, x + 0.05, y + 0.30, y + 0.38, z, z + 0.95, "log0", name="legback")

    def board(self, x=-3.45, y=-11.75, frame="log1"):
        """掲示板（文字は入れない。貼り紙だけ）。上の横木も木の色。"""
        b, z = self.b, PZ
        for sx in (-0.62, 0.62):
            b(x + sx - 0.075, x + sx + 0.075, y - 0.075, y + 0.075, z - 0.05, z + 2.02, frame, name="signpost")
        b(x - 0.56, x + 0.56, y - 0.05, y + 0.05, z + 0.82, z + 1.80, "bench0", name="signpanel")
        for c0, c1, q0, q1, m in ((-0.46, -0.06, 1.12, 1.70, "paper"), (0.04, 0.46, 1.30, 1.70, "paper2"), (0.08, 0.40, 0.92, 1.22, "paper")):
            b(x + c0, x + c1, y - 0.075, y - 0.045, z + q0, z + q1, m, name="sheet")
        b(x - 0.76, x + 0.76, y - 0.17, y + 0.17, z + 1.98, z + 2.10, frame, name="signcap")
        b(x - 0.54, x + 0.54, y - 0.07, y + 0.07, z + 1.80, z + 1.98, "rail2", name="signrail")
        self.snowcap(x - 0.80, x + 0.80, y - 0.21, y + 0.21, z + 2.10, 0.16, 0.0)

    # ---- 仕上げ ----
    def done(self):
        P = self.finish()
        if self.shadow:
            for o in P.children_recursive:
                o.visible_camera = False
            plane()
        return P


def plane():
    """影を受ける灰の地面。"""
    e = 40
    return mesh_obj("shadowground", [G(-e, e, 0), G(e, e, 0), G(e, -e, 0), G(-e, -e, 0)], [(0, 1, 2, 3)], mat("x_plane", (0.5, 0.5, 0.5), rough=1.0, spec=0.0), None)


def begin(variant):
    """変種の場面を始める。ref（影の基準の地面だけ）なら None。"""
    if variant == "ref":
        plane()
        return None
    return Shelter(variant)
