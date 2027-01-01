"""小さい無人駅の低くて狭いホーム（#1698）の Blender モデルが共有する部品。MIT License。bpy の中だけで読み込む。

a = 土盛りに野石の縁、c = 板張り（杭と根太の上）。
線路の側の端（c = 2.1m）は今の駅と同じで、線路と反対の側を詰める。向きと前後の層は parts_platform.py と同じ（手前の床は奥の絵、上の物は手前の絵）。
灯は南・東の端の升、駅名の板は北・西の端の升にだけ置く（1 升だけなら両方）。列の端は下り斜路で地面に下りる。
土の色は頂点の色で決め、どの模様も升の 1 辺（26.4m）で一周するので、隣の升と切れない。会社の色は駅名の板の上の縁（色1）だけ。
"""
import math
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import parts_platform as P  # noqa: E402
import parts_rail_old as W  # noqa: E402
from common import light_mat  # noqa: E402
from parts import SNOW_COLOR, bmat, mesh_obj  # noqa: E402

D, SN, T = P.D, P.SN, P.D.T
TILE, C0 = D.TILE, D.PLATFORM_C[0]
VARIANTS = SN.with_snow(P.R.VARIANTS)
# 案ごとの (床の高さ, 床の奥の端の c, 裾の端の c)
SIZE = {"a": (0.60, 7.0, 8.4), "c": (0.72, 7.7, 7.7)}
RAMP = (T - 3.1, T - 0.25)       # 列の端の斜路の、上の端と下の端の a
SIGN_A, LAMP_A = -8.4, 8.4       # 1 升だけのときに離れて見えるよう、斜路の手前まで寄せる
UNRED = (0.975, 1.030, 0.965)     # 灯の下の床の色に掛ける値。床の光の打ち消し（lights.ground_glow）の丸めで、昼に赤みへ寄る分を先に戻す
PLANKS = 32                      # 1 升の板の数。1 枚が画面で横 4・縦 2 画素ちょうどなので、等倍でも 1/2 でも縞がうならない
EARTH, WORN, DAMP = (0.268, 0.214, 0.118), (0.405, 0.342, 0.215), (0.205, 0.164, 0.088)
GRASS, DRY = (0.120, 0.180, 0.050), (0.190, 0.155, 0.085)      # DRY = 雪の日に斜面に出る枯れ草


def smooth(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


def mix(p, q, t):
    return tuple(x + (y - x) * t for x, y in zip(p, q))


def noise(a, c, cell, seed):
    """0〜1 のなめらかなむら。a の向きは升で一周する。"""
    n = round(TILE / cell)
    u, v = (a + T) / TILE * n, c / cell
    i, j = math.floor(u), math.floor(v)
    fu, fv = smooth(u - i), smooth(v - j)

    def h(p, q):
        x = math.sin((p % n) * 127.1 + q * 311.7 + seed * 74.7) * 43758.5453
        return x - math.floor(x)
    return (h(i, j) * (1 - fu) + h(i + 1, j) * fu) * (1 - fv) + (h(i, j + 1) * (1 - fu) + h(i + 1, j + 1) * fu) * fv


class Halt:
    def __init__(self, s, kind):
        self.s, self.kind = s, kind
        self.k = k = W.RailKit(s)
        self.z, self.back, self.foot = SIZE[kind]
        self.rnd = random.Random(1698)
        tones = self.tones
        tones("rock", (0.370, 0.350, 0.300), (0.74, 0.95, 1.18), rough=0.95, spec=0.1, noise=(3.0, 0.12), bump=(9, 0.4))
        tones("log", (0.165, 0.107, 0.064), (0.78, 1.0, 1.25), rough=0.92, spec=0.1, noise=(3.0, 0.12))
        tones("plank", (0.385, 0.312, 0.190), (0.86, 0.95, 1.04, 1.13), rough=0.92, spec=0.1, noise=(3.0, 0.10))
        tones("blade", (0.160, 0.240, 0.068), (0.88, 1.0, 1.14), rough=0.9, spec=0.08)
        tones("lampplank", tuple(x * u for x, u in zip((0.385, 0.312, 0.190), UNRED)), (0.86, 0.95, 1.04, 1.13), rough=0.92, spec=0.1, noise=(3.0, 0.10))
        k.M["gap"] = bmat("h_gap", (0.150, 0.118, 0.070), s.P, rough=0.97, spec=0.05)      # 板のすき間。真っ暗にすると縞がちらつく
        k.M["signwhite"] = bmat("h_signwhite", (0.700, 0.690, 0.640), s.P, rough=0.85, spec=0.1)
        k.M["signink"] = bmat("h_signink", (0.120, 0.110, 0.100), s.P, rough=0.9, spec=0.1)
        k.M["stake"] = bmat("h_stake", (0.400, 0.300, 0.190), s.P, rough=0.92, spec=0.1, noise=(3.0, 0.10))
        k.M["shade"] = bmat("h_shade", (0.040, 0.032, 0.024), s.P, rough=0.97, spec=0.05)
        self.a0 = -RAMP[0] if s.north else -T
        self.a1 = RAMP[0] if s.south else T
        self.lap = 0.0 if s.south else s.lap

    def tones(self, key, color, spread, **kw):
        for i, f in enumerate(spread):
            self.k.M[f"{key}{i}"] = bmat(f"h_{key}{i}", tuple(f * v for v in color), self.s.P, **kw)

    def level(self, a):
        """斜路で下がる割合（1 = 床の高さ）。"""
        over = max(a - RAMP[0] if self.s.south else 0.0, -a - RAMP[0] if self.s.north else 0.0)
        return 1.0 - max(0.0, min(1.0, over / (RAMP[1] - RAMP[0])))

    # ---- 土 ----
    def height(self, a, c):
        q = self.level(a)
        q = 0.35 * q + 0.65 * smooth(q)
        w = self.foot - self.back
        if w:
            q *= 1 - smooth((c - self.back - 0.25 * (noise(a, 0.0, 1.65, 3) - 0.5)) / (w - 0.5 * noise(a, 0.0, 1.1, 5)))
        return self.z * q + (0.05 * (noise(a, c, 0.66, 1) - 0.5) * smooth(q * 2) if q else 0.0)

    def color(self, a, c):
        """土の色: 踏み固めた淡い筋が 2 本、くねって離れたり合わさったりし、間と縁は湿った土と大きなむら。裏の斜面は草。雪の日は歩く所だけ土が出る。"""
        n = 0.6 * noise(a, c, 1.2, 7) + 0.4 * noise(a, c, 0.44, 9)
        wide = noise(a, c, 3.3, 21)
        edge = self.back - 0.5
        mid = C0 + 2.25 + 1.3 * (noise(a, 0.0, 6.6, 15) - 0.5)
        gap = 0.45 + 0.75 * noise(a, 0.0, 4.4, 17)
        worn = max(1 - smooth((abs(c - mid - s * gap) - 0.20) / (0.55 + 0.3 * n)) for s in (-1, 1))
        v = mix(EARTH, DAMP, 0.70 * smooth((wide + 0.5 * (n - 0.5) - 0.50) / 0.25))
        v = mix(v, WORN, worn * (0.45 + 0.45 * smooth((n - 0.25) / 0.4)))
        v = tuple(x * (0.92 + 0.16 * noise(a, c, 0.3, 11)) for x in v)
        if self.s.south:
            v = mix(v, tuple(x * u for x, u in zip(v, UNRED)), smooth((3.2 - math.hypot(a - LAMP_A, c - self.back + 1.35)) / 0.6))
        slope = smooth((c - self.back + 0.35) / 0.7)
        green = smooth((max(smooth((c - edge) / 0.9) * 0.5, slope) + 0.5 * (n - 0.5) - 0.25) / 0.45)
        v = mix(v, tuple(x * (0.90 + 0.20 * noise(a, c, 0.66, 13)) for x in GRASS), green)
        if self.s.snow:
            # 斜面の裾は、風で雪の薄い所に枯れ草が帯で出る（地面の雪との境になる）
            bare = smooth((c - self.back - 0.25 + 0.3 * (n - 0.5)) / 0.3) * (0.86 + 0.14 * smooth((n - 0.35) / 0.2))
            v = mix(v, DRY, slope)
            far = smooth((c - edge + 1.0 + 1.2 * (n - 0.5)) / 0.6) * (1 - bare)
            v = mix(v, SNOW_COLOR, max(far, 0.5 * smooth((n - 0.55) / 0.2) * (1 - self.level(a)) * (1 - slope)))
        return v

    def soil(self):
        s, k = self.s, self.k
        m = bmat("h_soil", (1.0, 1.0, 1.0), s.P, rough=0.97, spec=0.05, noise=(5.0, 0.10), bump=(20, 0.5))
        N, L = m.node_tree.nodes, m.node_tree.links
        at = N.new("ShaderNodeAttribute")
        at.attribute_name = "soil"
        ends = [x.to_socket for x in L if x.from_node.type == "RGB"]
        assert ends
        for to in ends:
            L.new(at.outputs["Color"], to)          # 元のつなぎは置き換わる
        _, vec, w = SN._ring(N, L, s.P)
        for n in [n for n in N if n.type == "TEX_NOISE"]:
            SN._wrap(n, L, vec, w)
        c0, c1 = C0 + 0.18, self.foot
        na, nc = 176, round((c1 - c0) / 0.15)
        aa = [-T + TILE * i / na for i in range(na + 1)] + ([T + self.lap] if self.lap else [])
        pts, cols = [], []
        for a in aa:
            pts.append((a, c0, 0.0))
            cols.append((*EARTH, 1.0))
            for j in range(nc + 1):
                c = c0 + (c1 - c0) * j / nc
                pts.append((a, c, max(0.008, self.height(a, c))))
                cols.append((*self.color(a, c), 1.0))
        q, faces = nc + 2, []
        for i in range(len(aa) - 1):
            for j in range(q - 1):
                f = (i * q + j, (i + 1) * q + j, (i + 1) * q + j + 1, i * q + j + 1)
                if max(pts[n][2] for n in f) > 0.03:
                    faces.append(f)
        o = mesh_obj("soil", [k.g(p) for p in pts], faces, m, s.P)
        if o.data.polygons[len(faces) // 2].normal.z < 0:
            o.data.flip_normals()
        layer = o.data.color_attributes.new("soil", "FLOAT_COLOR", "POINT")
        for d, v in zip(layer.data, cols):
            d.color = v
        for p in o.data.polygons:
            p.use_smooth = True

    def bank(self, c0, c1, lift=0.0, far=True):
        """線路と反対の縁に寄せた雪。"""
        s = self.s
        if not s.snow:
            return
        end = (-T + 1.0 if s.north else -T, T - 1.0 if s.south else T + s.lap)
        SN.sheet(s.P, end, (c0, c1), lambda a, c: (*self.k.xy(a, c), (self.height(a, c) if self.kind != "c" else self.z * self.level(a)) + lift), 0.17,
                 (s.north, s.south, True, far), edge=0.5, sway=0.45, step=0.15, name="snowbank")

    # ---- 草 ----
    def tuft(self, a, c, z, rad, h):
        r, v, f, mi = self.rnd, [], [], []
        for _ in range(int(8 + 34 * rad)):
            t, d = r.uniform(0, 6.2832), rad * math.sqrt(r.random())
            x, y = a + d * math.cos(t), c + d * math.sin(t)
            hh, q, n = h * r.uniform(0.6, 1.1) * (1 - 0.45 * d / rad), r.uniform(0, 2.1), len(v)
            w = r.uniform(0.09, 0.15)
            v += [self.k.g((x + w * math.cos(q + 2.0944 * j), y + w * math.sin(q + 2.0944 * j), z)) for j in range(3)]
            v.append(self.k.g((x + 0.4 * d * math.cos(t), y + 0.4 * d * math.sin(t), z + hh)))
            f += [(n + (j + 1) % 3, n + j, n + 3) for j in range(3)]
            mi += [r.choice((0, 1, 1, 2))] * 3
        o = mesh_obj("tuft", v, f, self.k.M["blade0"], self.s.P)
        for i in (1, 2):
            o.data.materials.append(self.k.M[f"blade{i}"])
        o.data.polygons.foreach_set("material_index", mi)

    def tufts(self, n, c0, c1, ground=False, size=(0.16, 0.34)):
        """a の向きに、間隔をばらつかせて n 個。ground は地面に置く物（斜路の先まで）、ほかは床の高さ。"""
        for i in range(n):
            a = -T + TILE * (i + self.rnd.uniform(0.15, 0.85)) / n
            c, rad, h = self.rnd.uniform(c0, c1), self.rnd.uniform(*size), self.rnd.uniform(0.14, 0.30)
            skip, big = self.rnd.random() < 0.3, self.rnd.random() < 0.3
            if skip or (self.level(a) < 0.3 and not ground):
                continue
            if big:
                rad, h = rad * 1.7, h * 1.15
            self.tuft(a, c, 0.0 if ground else max(0.0, self.height(a, c)) - 0.01, rad, h)

    # ---- 縁 ----
    def stones(self):
        """線路の側の野石の縁。大きさ・高さ・出をまちまちにし、斜路では低くなる。"""
        r, a, last = self.rnd, -T, -1
        while a < T - 0.01:
            b = a + r.uniform(0.75, 1.45)
            if T - b < 0.7:
                b = T
            out, deep, up = r.uniform(0.0, 0.10), r.uniform(0.50, 0.78), r.uniform(0.0, 0.08)
            tone = r.choice([i for i in range(3) if i != last])
            last = tone
            q = self.level((a + b) / 2)
            h = self.z * q + up
            split, cut = r.random() < 0.35, r.uniform(0.42, 0.55)
            if q > 0.12:
                e = b + (self.lap if b == T else -0.05)
                if h > 0.5 and split:                             # 2 段に積んだ所
                    m = h * cut
                    self.k.B(a, e, C0 + out, C0 + deep, 0.0, m - 0.03, f"rock{(tone + 1) % 3}", bevel=0.06, name="stone")
                    self.k.B(a, e, C0 + out * 0.5 + 0.03, C0 + deep, m, h, f"rock{tone}", bevel=0.07, name="stone")
                else:
                    self.k.B(a, e, C0 + out, C0 + deep, 0.0, h, f"rock{tone}", bevel=0.08, name="stone")
            a = b
        self.k.B(self.a0, self.a1, C0 + 0.16, C0 + 0.3, 0.0, self.z - 0.08, "shade", name="stoneback")

    # ---- 板張り ----
    def plank(self, a, tone):
        """a の位置の板の材質の名前。灯の下だけ、赤みを戻した色にする。"""
        return f"{'lampplank' if self.s.south and abs(a - LAMP_A) < 2.9 else 'plank'}{tone}"

    def deck(self):
        k, z, s = self.k, self.z, self.s
        n, th = PLANKS, 0.11
        w = TILE / n
        c0 = C0 + 0.42                                            # 線路の側の縁は、長い板を 1 本通す
        for i in range(n):
            p, q = max(self.a0, -T + i * w), min(self.a1, -T + (i + 1) * w)
            if q - p < 0.12:
                continue
            d = 0.05 * ((i * 5) % 3)
            v = noise(-T + i * w, 0.0, 3.3, 31) * 3.0 + (i * 7 % 5 - 2) * 0.22      # 色は数枚ごとにゆっくり変える（1 枚おきの濃淡は縞に見える）
            tone = max(0, min(3, round(v)))
            k.B(p, q + self.lap if i == n - 1 else q - 0.06, c0, self.back - d, z - th, z, self.plank((p + q) / 2, tone), name="plank")
        end = self.a1 + self.lap
        for i in range(-3, 3):
            p, q = max(self.a0, i * TILE / 6), min(self.a1, (i + 1) * TILE / 6)
            k.B(p, q + self.lap if q == T else q - 0.05, C0, c0 - 0.05, z - th - 0.05, z + 0.03, f"plank{2 + i % 2}", name="nosing")
        k.B(self.a0, end, C0 + 0.3, self.back - 0.35, z - th - 0.06, z - 0.03, "gap", name="underdeck")
        k.B(self.a0, end, C0 + 0.5, self.back - 0.5, 0.0, z - th - 0.05, "shade", name="undershade")      # 床下の陰
        for c in (C0 + 0.20, self.back - 0.24):                                    # 根太と杭
            k.B(self.a0, end, c - 0.10, c + 0.10, z - th - 0.21, z - th - 0.005, "log1", name="joist")
            for i in range(-5, 5):
                a = (i + 0.5) * TILE / 10
                if self.a0 < a < self.a1:
                    k.B(a - 0.20, a + 0.20, c - 0.15, c + 0.15, 0.0, z - th - 0.01, "stake", name="pile")
        for on, e, f in ((s.north, -RAMP[0], -RAMP[1]), (s.south, *RAMP)):         # 斜路: 斜めの側板に横板を並べる
            if not on:
                continue
            g, m = 1 if f > e else -1, 4

            def at(t):
                return e + (f - e) * t, z + (0.10 - z) * t
            k.across([(e, 0.0), (e, z - th), (f, 0.02), (f, 0.0)], C0 + 0.12, self.back - 0.22, "log0", "rampside")
            for i in range(m):
                (p, zp), (q, zq) = at(i / m), at((i + 1) / m)
                q -= 0.08 * g
                k.across([(p, zp - 0.10), (p, zp), (q, zq), (q, zq - 0.09)], C0 + 0.02, self.back - 0.05 * (i % 3), self.plank((p + q) / 2, (i * 2 + 1) % 4), "rampplank")

    # ---- 上の物 ----
    def lamp(self, a, c):
        """丸太の柱の腕に下げた、小さい角形の灯。"""
        k, z, arm = self.k, self.z, 0.80
        h = 2.95
        k.B(a - 0.11, a + 0.11, c - 0.11, c + 0.11, z - 0.02, z + h, "timber", name="lamppost")
        k.B(a - 0.08, a + 0.08, c - arm - 0.12, c + 0.22, z + h - 0.24, z + h - 0.08, "timber", name="lamparm")
        k.beam((a, c - 0.05, z + h - 0.85), (a, c - 0.58, z + h - 0.22), 0.11, 0.12, "timber", name="lampbrace")
        q = c - arm
        k.B(a - 0.27, a + 0.27, q - 0.27, q + 0.27, z + h - 0.42, z + h - 0.27, "iron", name="lampcap")
        k.B(a - 0.20, a + 0.20, q - 0.20, q + 0.20, z + h - 0.86, z + h - 0.42, light_mat(k.M["lamp"], "lamp"), name="lampglass")
        k.cap(a - 0.27, a + 0.27, q - 0.27, q + 0.27, z + h - 0.27, 0.6, 0.0)
        self.s.glow(a, q, z)

    def board(self, a, c):
        """小さい木の駅名の板。白い地で、上の縁だけが会社の色1（色2 は初めの会社で黄色い看板に見える）。"""
        k, z = self.k, self.z
        half, top = 0.95, z + 1.75
        for q in (-half + 0.12, half - 0.12):
            k.B(a + q - 0.09, a + q + 0.09, c - 0.07, c + 0.07, z - 0.02, top - 0.1, "timber", name="signpost")
        k.B(a - half, a + half, c - 0.09, c + 0.09, top - 0.80, top - 0.13, "signwhite", name="signpanel")
        k.B(a - half + 0.38, a + half - 0.38, c - 0.105, c + 0.105, top - 0.56, top - 0.40, "signink", name="signtext")
        k.PB(a - half - 0.03, a + half + 0.03, c - 0.095, c + 0.095, top - 0.12, top, name="signrim")
        k.cap(a - half - 0.06, a + half + 0.06, c - 0.10, c + 0.10, top, 0.4, 0.0)

    def floor(self):
        if self.kind == "c":
            self.deck()
            self.bank(self.back - 1.7, self.back - 0.05, 0.02, far=False)
            if not self.s.snow:
                self.tufts(14, self.back + 0.05, self.back + 0.30, ground=True, size=(0.22, 0.38))
            return
        self.soil()
        self.stones()
        self.bank(self.back - 1.1, self.back + 0.40)
        if not self.s.snow:
            self.tufts(6, self.back - 0.55, self.back - 0.25, size=(0.22, 0.36))
            self.tufts(16, self.foot - 0.45, self.foot + 0.05, ground=True, size=(0.25, 0.42))

    def fixtures(self):
        c = self.back - 0.55
        if self.s.south:
            self.lamp(LAMP_A, c)
        if self.s.north:
            self.board(SIGN_A, c)


def build_halt(kind, variant):
    s = P.OneSide(variant)
    far = s.one_far
    s.at(far, "b")
    h = Halt(s, kind)
    h.floor()
    if not far:
        s.at(False, "f", 0.3)
    h.fixtures()
    return s.finish()
