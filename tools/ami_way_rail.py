"""砂利の道床・まくらぎ・レールの、精細な部品（Blender の中で使う。#954）。MIT License。

AMI の在来線の部品（道床・まくらぎ・レール・汚れの帯）を、pak256 の部品に差し替える。道床の幅と高さ・まくらぎの間隔と長さ・
軌間・レールの頭の高さは AMI の値（way.json の dims）をそのまま使う。
砂利は、画面で 2〜3px の石を 1 個ずつ立体で並べる（面の明暗と影が本物の形から出る。1px の粒は本体が色を 8 段きざみに落とすと
虫食いの模様になる）。汚れは、石の色を場所ごとの割合で選んで見せる（レールの脇は鉄粉の茶、レールの間は油の黒）。

石の並びはタイルの 1 辺を周期にし、升の中の位置だけで決める。隣の升とつながり、分岐で経路が重なる所でも同じ石が同じ所に出る。
見た目の案は LOOKS。way.json の look で選ぶ（どの案も形の寸法は同じ）。
"""
import dataclasses
import math
import random

from mathutils import Vector

TILE = 10.0
REACH = TILE / 2 + 1.1  # 石を並べる範囲（升の辺の外。隣の升の石の影が自分の升に落ちるように、切り抜きより広く取る）
SHADE = 0.09  # まくらぎの脇に落ちる影の幅（約 1px。日の当たらない側だけ）
WARM = (1.0, 0.985, 0.93)  # 灰色の石の色合い。空の光が青いので、描いた色が灰色になるように少し暖かくする

# 石の色の種類（部品 1 つが 1 色）: light・mid・dark は上面の砕石、crib はまくらぎの間、slope0・slope1 は肩の斜面、sunny は日の当たる側の斜面、rust は鉄粉、oil は油、soil は縁の土
TONES = ("light", "mid", "dark", "crib", "slope0", "slope1", "sunny", "rust", "oil", "soil")


def grey(v, tint=WARM):
    return tuple(v * t for t in tint)


LOOKS = {
    # A: 濃い茶色の木まくらぎと、明るい砕石
    "timber": dict(
        edge=0.05, crib=0.080,
        tones=dict(light=grey(0.43), mid=grey(0.375), dark=grey(0.32), crib=grey(0.36), slope0=grey(0.235), slope1=grey(0.20), sunny=grey(0.155), rust=(0.30, 0.225, 0.155), oil=grey(0.27), soil=(0.20, 0.165, 0.11)),
        share=(0.30, 0.45), rust=0.25, oil=0.20, soil=0.25, bed=grey(0.27), toe=(0.15, 0.125, 0.08), shade=(0.055, 0.045, 0.035),
        sleeper="timber", wood=((0.150, 0.078, 0.038), (0.175, 0.092, 0.046), (0.128, 0.066, 0.032)), side=(0.155, 0.075, 0.042), plate=(0.030, 0.026, 0.024), weeds=0),
    # B: 明るいコンクリートのまくらぎと、中ほどの明るさの砕石。整った肩
    "concrete": dict(
        edge=0.03, crib=0.076,
        tones=dict(light=grey(0.275), mid=grey(0.235), dark=grey(0.195), crib=grey(0.150), slope0=grey(0.150), slope1=grey(0.128), sunny=grey(0.095), rust=(0.185, 0.125, 0.080), oil=grey(0.105), soil=(0.17, 0.145, 0.10)),
        share=(0.30, 0.45), rust=0.30, oil=0.20, soil=0.08, bed=grey(0.125), toe=(0.15, 0.13, 0.095), shade=(0.045, 0.042, 0.037),
        sleeper="concrete", wood=(grey(0.74), grey(0.79), grey(0.69)), side=(0.145, 0.075, 0.045), plate=(0.060, 0.045, 0.036), weeds=0),
    # C: 使い込んだ線路。色のあせた木まくらぎ、油と鉄粉で暗い砕石、縁の草
    "aged": dict(
        edge=0.07, crib=0.076,
        tones=dict(light=grey(0.200, (1.0, 0.955, 0.81)), mid=grey(0.170, (1.0, 0.955, 0.81)), dark=grey(0.142, (1.0, 0.95, 0.80)), crib=(0.088, 0.074, 0.054),
                   slope0=grey(0.112, (1.0, 0.95, 0.80)), slope1=grey(0.092, (1.0, 0.95, 0.80)), sunny=grey(0.075, (1.0, 0.95, 0.80)), rust=(0.135, 0.078, 0.040), oil=(0.055, 0.050, 0.041), soil=(0.150, 0.118, 0.068)),
        share=(0.25, 0.45), rust=0.70, oil=0.60, soil=0.45, bed=(0.075, 0.065, 0.049), toe=(0.140, 0.112, 0.064), shade=(0.028, 0.024, 0.018),
        sleeper="timber", wood=((0.440, 0.385, 0.270), (0.490, 0.432, 0.305), (0.395, 0.343, 0.238)), side=(0.165, 0.072, 0.036), plate=(0.060, 0.035, 0.022), weeds=55),
}

STONE = 0.155  # 石の間隔（画面で 2〜3px）

HEAD_RGB = (0.60, 0.60, 0.575)
SNOW = ("pak256_rail_snow", (0.945, 0.945, 1.0), 0.9)

# 石 1 個の元の形（正二十面体）
_G = (1 + math.sqrt(5)) / 2
_ICO = [Vector(v).normalized() for v in ((-1, _G, 0), (1, _G, 0), (-1, -_G, 0), (1, -_G, 0), (0, -1, _G), (0, 1, _G),
                                         (0, -1, -_G), (0, 1, -_G), (_G, 0, -1), (_G, 0, 1), (-_G, 0, -1), (-_G, 0, 1))]
_ICO_FACES = ((0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11), (1, 5, 9), (5, 11, 4), (11, 10, 2), (10, 7, 6), (7, 1, 8),
              (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8), (3, 8, 9), (4, 9, 5), (2, 4, 11), (6, 2, 10), (8, 6, 7), (9, 8, 1))


def _wrap(v):
    return (v + TILE / 2) % TILE - TILE / 2


def _wave(x, y, seed):
    """升の 1 辺を周期にした、なだらかなむら（0〜1）。"""
    rnd = random.Random(seed)
    total = 0.0
    for a, b in ((1, 2), (2, -1), (3, 1), (-1, 3), (4, 3), (3, -4)):
        total += math.sin(2 * math.pi * ((a * x + b * y) / TILE + rnd.random()))
    return min(1.0, max(0.0, 0.5 + total / 5))


def scatter(spacing, seed):
    """升に spacing 以上離して散らした点 (x, y, 種)。升の 1 辺を周期にして、辺をまたいでも離れている。"""
    rnd = random.Random(seed)
    n = int(TILE / spacing)
    cells, points = {}, []
    for i in range(int(14 * (TILE / spacing) ** 2)):
        x, y = rnd.uniform(-TILE / 2, TILE / 2), rnd.uniform(-TILE / 2, TILE / 2)
        cx, cy = int((x + TILE / 2) / TILE * n) % n, int((y + TILE / 2) / TILE * n) % n
        near = (q for dx in (-1, 0, 1) for dy in (-1, 0, 1) for q in cells.get(((cx + dx) % n, (cy + dy) % n), ()))
        if all(_wrap(x - a) ** 2 + _wrap(y - b) ** 2 >= spacing ** 2 for a, b in near):
            cells.setdefault((cx, cy), []).append((x, y))
            points.append((x, y, i))
    # 升の外の、隣の升の石
    return [(x + dx, y + dy, i) for x, y, i in points for dx in (-TILE, 0, TILE) for dy in (-TILE, 0, TILE)
            if max(abs(x + dx), abs(y + dy)) <= REACH]


def stone(x, y, z, r, h, rnd):
    """角ばった石 1 個。r は半径、h は z から上の高さ。"""
    turn, long = rnd.uniform(0, 2 * math.pi), rnd.uniform(0.82, 1.22)
    c, s = math.cos(turn), math.sin(turn)
    verts = []
    for v in _ICO:
        k = rnd.uniform(0.82, 1.12)
        a, b = v.x * r * long * k, v.y * r / long * k
        verts.append(Vector((x + a * c - b * s, y + a * s + b * c, z + v.z * h * k)))
    return verts, _ICO_FACES


class Track:
    """線路 1 種類の部品を作る。R は AMI の sheetlib、render は AMI の render.py、look は LOOKS の名前。"""

    def __init__(self, R, render, look):
        if look not in LOOKS:
            raise SystemExit(f"[ami_way] look は {'・'.join(LOOKS)}: {look}")
        from sheetlib import core
        self.R, self.render, self.name, self.look = R, render, look, LOOKS[look]
        self.avoid = core.AVOID
        self.rail = (render.RAIL_IN, render.RAIL_OUT)
        self.top = render.RAIL_Z1
        self.half = R.SLEEPER_LEN / 2
        self.width = R.SLEEPER_W
        self.sleeper_top = R.SLEEPER_Z + R.SLEEPER_H / 2
        self.bottom = render._BALLAST_BOTTOM
        self.crest = render.BALLAST_SHOULDER
        self.points = scatter(STONE, 954)
        self.memo = {}

    # ---------------------------------------------------------------- 断面
    def surface(self, u):
        """道床の面の高さ（経路の中心からの距離 u）。まくらぎの間は一段低く、まくらぎの端の外は平らで、肩から裾へ落ちる。
        どこも、石の頭がまくらぎの上面より下に来る"""
        for (a, za), (b, zb) in zip(self.stops(), self.stops()[1:]):
            if u <= b:
                return za + (zb - za) * (u - a) / (b - a)
        return 0.0

    def stops(self):
        crib, crown = self.look["crib"], self.sleeper_top - 0.034
        return [(0.0, crib), (self.half, crib), (self.half + 0.10, crown), (self.crest, crown), (self.bottom, 0.0)]

    def whole(self, path):
        """道床を敷く経路。行き止まりは、AMI の道床（bed_to_edge）と同じく升の端まで延ばす"""
        inner = [max(abs(p.x), abs(p.y)) < TILE / 2 - 0.01 for p in (path[0], path[-1])]
        if inner[0] and not inner[1]:
            d = (path[1] - path[0]).normalized()
            return [path[0] - d * TILE] + list(path)
        return list(path)

    @staticmethod
    def offset(path, x, y):
        """点から経路までの距離"""
        best = 1e9
        for a, b in zip(path, path[1:]):
            dx, dy = b.x - a.x, b.y - a.y
            t = ((x - a.x) * dx + (y - a.y) * dy) / (dx * dx + dy * dy)
            if -1e-6 <= t <= 1 + 1e-6 or len(path) > 2:
                t = min(1.0, max(0.0, t))
                best = min(best, math.hypot(x - a.x - dx * t, y - a.y - dy * t))
        return best

    def spots(self, path):
        """まくらぎの (位置, 向き)。AMI の在来線と同じ所"""
        return self.R.along(path, *self.render._sleeper_fit(path, self.render.SLEEPER_PITCH))

    # ---------------------------------------------------------------- 砂利
    def stones(self, path, k):
        """この経路の道床の石を {色の種類: [(頂点, 面), ...]} で返す"""
        others = [p for p, _ in self.avoid]
        key = (tuple((round(p.x, 4), round(p.y, 4)) for q in (path, *others) for p in q), round(k, 4))
        if key in self.memo:
            return self.memo[key]
        look, bed = self.look, self.whole(path)
        beds = [self.whole(p) for p in others]
        ties = [(p.x, p.y, math.cos(a), math.sin(a)) for q in (path, *others) for p, a in self.spots(q)]
        rail = sum(self.rail) / 2
        out = {t: [] for t in TONES}
        for x, y, i in self.points:
            own = self.offset(bed, x, y) / k
            if own > self.bottom:
                continue
            u = min([own] + [self.offset(b, x, y) / k for b in beds])
            rnd = random.Random(i * 7919 + 13)
            r = STONE * rnd.uniform(0.60, 0.74)
            # 裾の出入りは内側へ 1px まで。石の縁は道床の底の幅から出ない
            room = self.bottom - look["edge"] * _wave(x, y, 5) - u
            if room < 0.045:
                continue
            r = min(r, room)
            near = 9.0
            for a, b, c, s in ties:
                along, across = (x - a) * c + (y - b) * s, abs((y - b) * c - (x - a) * s) - self.half * k
                lit = -along if self.dark_side(c, s) > 0 else along  # 影の側は、影の幅だけ広く空ける
                near = min(near, max(lit - self.width / 2, -lit - self.width / 2 - SHADE, across))
            r = min(r, near)  # まくらぎの上に重ならない大きさまで縮める
            if r < 0.035:
                continue
            h = rnd.uniform(0.018, 0.026)
            if u < self.half or abs(u - rail) < 0.10:  # まくらぎの間は細かく低い
                r, h = r * 0.86, h * 0.75
            if u > self.crest:
                h *= 0.7
            tone = self.tone(x, y, u, rail, rnd)
            if tone in ("slope0", "slope1") and self.offset(bed, x - 0.01, y - 0.01) > self.offset(bed, x, y):
                tone = "sunny"  # 光の来る側（影の反対）を向く斜面は明るく写り、上面と区別がつかなくなるので、暗い石にする
            out[tone].append(stone(x, y, self.surface(u) - 0.008, r, h, rnd))
        self.memo = {key: out}
        return out

    @staticmethod
    def dark_side(c, s):
        """まくらぎの幅の向き (c, s) のどちら側に影が落ちるか（光は画面の左から来て、影は升の +x・+y の側へ伸びる）"""
        return 1 if c + s >= -1e-6 else -1

    def tone(self, x, y, u, rail, rnd):
        look = self.look
        patch = _wave(x, y, 21)
        rust = look["rust"] * max(0.0, 1 - abs(u - rail) / 0.26) * (0.65 + 0.7 * _wave(x, y, 33))
        oil = look["oil"] * max(0.0, 1 - u / 0.27) * (0.35 + 1.3 * patch)
        soil = look["soil"] * max(0.0, (u - self.crest) / (self.bottom - self.crest)) * (0.5 + patch)
        v = rnd.random()
        for name, share in (("oil", oil), ("rust", rust), ("soil", soil)):
            if v < share:
                return name
            v -= share
        v = rnd.random()
        if u > self.crest:
            return "slope0" if v < 0.5 else "slope1"
        if u < self.half:
            return "crib"
        light, mid = look["share"]
        return "light" if v < light else "mid" if v < light + mid else "dark"

    def stone_shape(self, tone):
        def shape(path, k):
            found = self.stones(path, k)[tone]
            return self.R.merge(found) if found else None
        return shape

    def bed(self, path, k):
        """石の下の面（石のすき間に見える暗い所）"""
        right = [(u * k, max(0.004, z - 0.012)) for u, z in self.stops()[1:-1]] + [((self.bottom - 0.08) * k, 0.012)]
        foot = right[-1][0]
        return self.R.sweep(self.whole(path), [(-foot, 0.0), (foot, 0.0)] + right[::-1] + [(-u, z) for u, z in right])

    def slope(self, sunny):
        """肩の斜面の下地。上面より暗くして、上面・斜面・地面の 3 つの帯に分ける。光の来る側（sunny）と反対側で材質を変える"""
        def shape(path, k):
            bed, geo = self.whole(path), []
            d = bed[-1] - bed[0]
            for side in (1, -1):
                if (side * (d.y - d.x) < -1e-6) != sunny:  # sweep の横の向き (d.y, -d.x)が、影の側 (+x, +y) の反対か
                    continue
                a, b = self.crest * k, (self.bottom - 0.07) * k
                z = self.surface(self.crest) - 0.008
                ring = [(a, z - 0.03), (b, 0.004), (b, 0.018), (a, z)]
                geo.append(self.R.sweep(bed, [(side * u, h) for u, h in ring][::side]))
            return self.R.merge(geo) if geo else None
        return shape

    def toe(self, path, k):
        """裾の土。幅が出入りする薄い帯（地面の草との境を直線にしない）"""
        bed, geo, step = self.whole(path), [], TILE / 90
        for side in (1, -1):
            verts, faces = [], []
            for p, a in self.R.along(bed, step, self.R.PATH_EXT % step):
                n = Vector((-math.sin(a), math.cos(a))) * side
                w = _wave(p.x + n.x, p.y + n.y, 5)
                q = Vector((_wrap(p.x + n.x * self.bottom * k), _wrap(p.y + n.y * self.bottom * k)))
                rough = random.Random(int(round(q.x * 40)) * 1009 + int(round(q.y * 40))).random()
                reach = self.bottom - self.look["edge"] * (0.7 * w + 0.3 * rough)
                for u, z in ((self.bottom - 0.22, 0.002), (reach, 0.002), (reach, 0.012), (self.bottom - 0.22, 0.03)):
                    verts.append(Vector((p.x + n.x * u * k, p.y + n.y * u * k, z)))
            count = len(verts) // 4
            for i in range(count - 1):
                for j in range(4):
                    f = (4 * i + j, 4 * i + (j + 1) % 4, 4 * i + 4 + (j + 1) % 4, 4 * i + 4 + j)
                    faces.append(f if side < 0 else f[::-1])
            geo.append((verts, faces))
        return self.R.merge(geo)

    def weeds(self, path, k):
        """裾の草の株（細い三角の葉）"""
        bed, geo = self.whole(path), []
        for x, y, i in scatter_cached(0.42, 77):
            u = self.offset(bed, x, y) / k
            rnd = random.Random(i * 31 + 7)
            if not self.crest + 0.03 < u < self.bottom - 0.06 or rnd.random() > self.look["weeds"] / 100 * (0.3 + 1.4 * _wave(x, y, 5)):
                continue
            z = self.surface(u)
            for _ in range(rnd.randint(7, 11)):
                a, lean, tall = rnd.uniform(0, 2 * math.pi), rnd.uniform(0.02, 0.06), rnd.uniform(0.06, 0.11)
                bx, by = x + rnd.uniform(-0.07, 0.07), y + rnd.uniform(-0.07, 0.07)
                w = 0.045
                geo.append(([Vector((bx - w * math.sin(a), by + w * math.cos(a), z)), Vector((bx + w * math.sin(a), by - w * math.cos(a), z)),
                             Vector((bx + lean * math.cos(a), by + lean * math.sin(a), z + tall))], [(0, 1, 2)]))
        return self.R.merge(geo) if geo else None

    # ---------------------------------------------------------------- まくらぎ
    def tie_seed(self, p):
        """まくらぎ 1 本ごとの乱数。隣の升の同じ所と同じ値"""
        return random.Random(int(round(_wrap(p.x + 1e-4) * 50)) * 7001 + int(round(_wrap(p.y + 1e-4) * 50)))

    def prism(self, p, ang, rows):
        """まくらぎの形。rows は長さ方向の (位置, 半幅, 上面の高さ) の並び。上の角は面取りする"""
        c, s = math.cos(ang), math.sin(ang)
        verts, faces, low = [], [], 0.03
        for v, w, z in rows:
            for a, h in ((-w, low), (w, low), (w, z - 0.018), (w - 0.022, z), (-w + 0.022, z), (-w, z - 0.018)):
                verts.append(Vector((p.x + a * c - v * s, p.y + a * s + v * c, h)))
        for i in range(len(rows) - 1):
            faces += [(6 * i + j, 6 * i + 6 + j, 6 * i + 6 + (j + 1) % 6, 6 * i + (j + 1) % 6) for j in range(6)]
        last = 6 * (len(rows) - 1)
        faces += [tuple(range(6)), tuple(last + j for j in range(6))[::-1]]
        return verts, faces

    def sleepers(self, tone):
        """まくらぎのうち、色が tone 番目の物"""
        def shape(path, k):
            geo = []
            for p, ang in self.spots(path):
                rnd = self.tie_seed(p)
                if rnd.choice((0, 0, 1, 1, 2)) != tone:
                    continue
                w, half, z = self.width / 2, self.half * k, self.sleeper_top
                if self.look["sleeper"] == "concrete":
                    # レールの載る所が高く、中ほどは細くて低い
                    seat, mid = sum(self.rail) / 2 * k, 0.026
                    rows = [(-half, w - 0.012, z - 0.022), (-seat - 0.11, w, z), (-seat + 0.09, w, z), (-0.10 * k, w - 0.028, z - mid),
                            (0.10 * k, w - 0.028, z - mid), (seat - 0.09, w, z), (seat + 0.11, w, z), (half, w - 0.012, z - 0.022)]
                else:
                    # 木は 1 本ずつ、長さ・向き・沈みが少し違う
                    ang += math.radians(rnd.uniform(-1.0, 1.0))
                    a, b = half * rnd.uniform(0.95, 1.0), half * rnd.uniform(0.95, 1.0)
                    w *= rnd.uniform(0.96, 1.0)
                    rows = [(-a, w, z - rnd.uniform(0.0, 0.012)), (b, w, z - rnd.uniform(0.0, 0.012))]
                geo.append(self.prism(p, ang, rows))
            return self.R.merge(geo) if geo else None
        return shape

    def shade(self, path, k):
        """まくらぎの脇の影（日の当たらない側の、石の無い暗いすき間）"""
        geo = []
        for p, ang in self.spots(path):
            c, s = math.cos(ang), math.sin(ang)
            a = self.dark_side(c, s) * (self.width + SHADE) / 2
            geo.append(self.R.box(p.x + a * c, p.y + a * s, self.look["crib"], SHADE, 2 * self.half * k, 0.03, rot=ang))
        return self.R.merge(geo)

    def plates(self, path, k):
        """レールとまくらぎの間の受け板（タイプレート）。画面で約 2px の暗い点に読ませる（締結の金具は 1px に満たないので描かない）"""
        geo = []
        for p, ang in self.spots(path):
            n = Vector((-math.sin(ang), math.cos(ang)))
            for side in (1, -1):
                c = p + (n * (side * sum(self.rail) / 2 * k))
                geo.append(self.R.box(c.x, c.y, self.sleeper_top + 0.004, 0.15, 0.15, 0.014, rot=ang))
        return self.R.merge(geo)

    # ---------------------------------------------------------------- レール
    def rail_side(self, side):
        """レールの底と腹（さび色）。頭の下まで"""
        def shape(path, k):
            a, b = self.rail
            m, z0, z1 = (a + b) / 2, self.sleeper_top + 0.002, self.top
            foot, web, neck = 0.030, 0.010, z1 - 0.024
            right = [(foot, z0), (foot, z0 + 0.010), (web, z0 + 0.022), (web, neck - 0.006), ((b - a) / 2, neck)]
            ring = [(m * k + u, z) for u, z in right] + [(m * k - u, z) for u, z in right[::-1]]
            return self.R.sweep(path, [(side * u, z) for u, z in ring][::side])
        return shape

    def rail_head(self, path, k):
        """車輪で磨かれた頭。上の面と、その両脇の肩"""
        a, b = self.rail
        m, half, z0, z1 = (a + b) / 2, (b - a) / 2, self.top - 0.024, self.top
        ring = [(-half, z0), (half, z0), (half, z1 - 0.007), (half - 0.006, z1), (-half + 0.006, z1), (-half, z1 - 0.007)]
        return self.R.merge([self.R.sweep(path, [(side * (m * k + u), z) for u, z in ring][::side]) for side in (1, -1)])

    # ---------------------------------------------------------------- 描き分けへ入れる
    def apply(self, profile):
        """profile の部品と材質を差し替える"""
        R, look, tag = self.R, self.look, f"pak256_rail_{self.name}"
        gone = lambda path, k: None
        old = {p.name: p for p in tuple(R.TRACK_PARTS) + tuple(profile.get("parts", ())) + tuple(R.TRACK_EXTRAS)}
        replace = dict(profile.get("replace") or {})
        parts = {p.name: p for p in profile.get("parts", ())}

        def swap(name, material, shape):
            part = dataclasses.replace(replace.get(name) or old[name], material=material, shape=shape)
            (parts if name in parts else replace)[name] = part

        for name in ("oil", "rust0", "rust1", "sleeper_rust", "ballast_fill"):
            swap(name, SNOW, gone)
        swap("ballast", (f"{tag}_bed", look["bed"], 0.95), self.bed)
        swap("sleeper", (f"{tag}_sleeper0", look["wood"][0], 0.85), self.sleepers(0))
        side = (f"{tag}_side", look["side"], 0.8)
        swap("railL", side, self.rail_side(-1))
        swap("railR", side, self.rail_side(1))
        swap("rail_head", (f"{tag}_head", HEAD_RGB, 0.35), self.rail_head)
        new = [R.Part(f"stone_{t}", "bed", "bed", (f"{tag}_{t}", look["tones"][t], 0.95), self.stone_shape(t), solid=True, corridor=self.bottom)
               for t in TONES]
        new += [R.Part(n, "bed", "bed", (f"{tag}_{n}", look["tones"][t], 0.95), self.slope(n == "slope_sunny"), solid=True)
                for n, t in (("slope_shade", "slope1"), ("slope_sunny", "sunny"))]
        new.append(R.Part("toe", "bed", "bed", (f"{tag}_toe", look["toe"], 0.95), self.toe, solid=True))
        new += [R.Part(f"sleeper{i}", "rail", "gauge", (f"{tag}_sleeper{i}", look["wood"][i], 0.85), self.sleepers(i)) for i in (1, 2)]
        new.append(R.Part("shade", "rail", "gauge", (f"{tag}_shade", look["shade"], 0.95), self.shade))
        new.append(R.Part("plate", "rail", "gauge", (f"{tag}_plate", look["plate"], 0.7), self.plates))
        if look["weeds"]:
            new.append(R.Part("weeds", "bed", "bed", (f"{tag}_weeds", (0.135, 0.180, 0.050), 0.9, 0.0, 0.45), self.weeds, solid=True))
        profile["parts"] = tuple(parts.values()) + tuple(new)
        profile["replace"] = replace
        mine = {p.name for p in new} | {"ballast", "ballast_fill", "sleeper", "railL", "railR", "rail_head"}
        # 名前で当たる AMI と weathering の材質（夏）は、部品の材質より先に効くので外す
        profile["skin"] = {n: m for n, m in {p.name: p.material for p in new + list(replace.values()) + list(parts.values())}.items() if n in mine}
        profile["snow_skin"] = dict(profile.get("snow_skin") or {}, **{p.name: SNOW for p in new})


_POINTS = {}


def scatter_cached(spacing, seed):
    key = (spacing, seed)
    if key not in _POINTS:
        _POINTS[key] = scatter(spacing, seed)
    return _POINTS[key]
