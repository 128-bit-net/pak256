"""砂利の道床・まくらぎ・レールの、精細な部品（Blender の中で使う。#954）。MIT License。

AMI の在来線の部品（道床・まくらぎ・レール・汚れの帯）を、pak256 の部品に差し替える。道床の幅・まくらぎの間隔と長さ・
軌間・レールの頭の高さは AMI の値（way.json の dims）をそのまま使う。道床の高さは AMI の BALLAST_H（rail.ballast_h）を読まず、
ここで決める（肩はまくらぎの上面より 0.034 単位下で BALLAST_H の 0.12 とほぼ同じ約 0.118。まくらぎの間は LOOKS の crib で、それより低い）。
dims に rail.ballast_h を足しても、この道床の高さは変わらない。
砂利は、画面で 2〜3px の石を 1 個ずつ立体で並べる（面の明暗と影が本物の形から出る。1px の粒は本体が色を 8 段きざみに落とすと
虫食いの模様になる）。汚れは、石の色を場所ごとの割合で選んで見せる（レールの脇は鉄粉の茶、レールの間は油の黒）。

石の並びはタイルの 1 辺を周期にし、升の中の位置だけで決める。隣の升とつながり、分岐で経路が重なる所でも同じ石が同じ所に出る。
砕石の見た目は LOOKS（way.json の look。省くと standard）、まくらぎの作りは SLEEPERS。どれも形の寸法は同じ。

使い方（線路の描き分け R.TRACK_PROFILES の 1 つ profile に重ねる）:
    Track(R, render, "standard").apply(profile)                  # 道床・まくらぎ・レール
    Track(R, render, "standard").apply(profile, deck=True)       # 高架・橋・坑口の床の上の線路
    Track(R, render, "standard").apply(profile, rail_only=True)  # レールだけ（別の道の上に重ねる）
レールだけを自分で描く物（踏切・跳ね橋）は、交わる線路の look の色を rail_colors(way.json の中身) で受け取る。
"""
import dataclasses
import math
import random

import bmesh
import bpy
from mathutils import Vector

from ami_way_concrete import Nodes, concrete

TILE = 10.0
REACH = TILE / 2 + 1.1  # 石を並べる範囲（升の辺の外。隣の升の石の影が自分の升に落ちるように、切り抜きより広く取る）
SHADE = 0.09  # まくらぎの脇に落ちる影の幅（約 1px。日の当たらない側だけ）
WARM = (1.0, 0.985, 0.93)  # 灰色の石の色合い。空の光が青いので、描いた色が灰色になるように少し暖かくする

# 石の色の種類（部品 1 つが 1 色）: light・mid・dark は上面の砕石、crib はまくらぎの間、slope0・slope1 は肩の斜面、sunny は日の当たる側の斜面、rust は鉄粉、oil は油、soil は縁の土
TONES = ("light", "mid", "dark", "crib", "slope0", "slope1", "sunny", "rust", "oil", "soil")

PLAIN = (1.0, 0.99, 0.965)  # 広いコンクリートの面の色合い（WARM だと、8 段きざみで黄緑に寄る）


def grey(v, tint=WARM):
    return tuple(v * t for t in tint)


FLAT_HEAD_K = 1.8  # 画面で横向きのレールの頭の幅の倍率

SIDE_RGB = (0.155, 0.075, 0.042)  # レールの腹（さび）
HEAD = ("pak256_rail_head", (0.92, 0.91, 0.88), 0.4)  # 車輪で磨かれた頭。踏切・路面軌道のレールの頭（AMI）と同じ色

SLAB_HEAD = ("pak256_rail_head_slab", (0.94, 0.93, 0.90), 0.4, 0.0, 0.20)  # コンクリートの床の上のレールの頭。日陰の向きでも床より明るく写るように、少し光らせる

# 列車の少ない線路の、くすんだレール（頭, 腹）。狭軌の上に標準軌のレールを重ねても、4 本を見分けられる
DULL = ("pak256_rail_head_dull", (0.50, 0.46, 0.40), 0.5), (0.075, 0.042, 0.028)

# まくらぎ。colors は 1 本ごとに変わる 3 色、plate はレールの下の受け板、frost は雪の日の上面（雪が薄く残る）
SLEEPERS = {
    # 濃い茶色の木
    "timber": dict(colors=((0.150, 0.078, 0.038), (0.175, 0.092, 0.046), (0.128, 0.066, 0.032)), plate=(0.030, 0.026, 0.024), shade=(0.055, 0.045, 0.035), frost=(0.300, 0.215, 0.165)),
    # 明るいコンクリート（レールの載る所が高い。今はどの線路も使っていない）
    "concrete": dict(colors=(grey(0.74), grey(0.79), grey(0.69)), plate=(0.060, 0.045, 0.036), shade=(0.045, 0.042, 0.037), frost=grey(0.50)),
}

STONES = dict(light=grey(0.43), mid=grey(0.375), dark=grey(0.32), crib=grey(0.33), slope0=grey(0.235), slope1=grey(0.20), sunny=grey(0.155),
              rust=(0.235, 0.180, 0.130), oil=grey(0.27), soil=grey(0.17))
EARTH = (1.0, 0.985, 0.74)  # 狭軌の砕石の色合い（土ぼこりをかぶった砂利）

# 砕石。edge は裾の縁の出入り、crib はまくらぎの間の面の高さ、share は明るい石と中ほどの石の割合、rust・oil・soil は汚れた石の割合、
# bed は石のすき間の下地、toe は裾の縁、weeds は裾の草の株の割合（%）
LOOKS = {
    "standard": dict(sleeper="timber", rail=(HEAD, SIDE_RGB), edge=0.03, crib=0.080, tones=STONES, share=(0.30, 0.45), rust=0.60, oil=0.20, soil=0.25,
                     bed=grey(0.27), toe=grey(0.13), weeds=0),
    # 狭軌: 土の色に寄せた砕石と、縁の草、くすんだレール
    "rural": dict(sleeper="timber", rail=DULL, edge=0.05, crib=0.080,
                  tones={**{n: tuple(v * t for v, t in zip(c, EARTH)) for n, c in STONES.items()}, "rust": (0.235, 0.180, 0.115)},
                  share=(0.25, 0.45), rust=0.60, oil=0.20, soil=0.40, bed=grey(0.25, EARTH), toe=grey(0.12, EARTH), weeds=90),
    # 低速の線路（支線。#1511）: 細い古い砂利の帯と、外に踏み固めた土の路肩。くすんだレール。apron は路肩の色と幅（経路からの距離）、
    # mottle は路肩の色のむら（夏だけ）、bare は雪の日に路肩の雪からのぞく土のまだら（外側・中ほど）、old_ties は古びて色の違うまくらぎ（黒ずみ・白け。夏, 雪）、
    # gravel_end・earth_end は行き止まりで砂利・路肩の土が尽きる所（レールの端から先へ延ばす長さ, その先の丸みの奥行き ÷ 半幅）
    "branch": dict(sleeper="timber", rail=DULL, edge=0.08, crib=0.060,
                   tones={**{n: tuple(v * t for v, t in zip(c, (1.12, 1.06, 0.95))) for n, c in STONES.items()}, "soil": (0.220, 0.140, 0.075)},
                   share=(0.35, 0.45), rust=0.45, oil=0.20, soil=0.30, bed=grey(0.29, (1.0, 0.96, 0.88)), toe=(0.160, 0.105, 0.058), weeds=25,
                   apron=((0.300, 0.195, 0.100), 1.28), mottle=((0.240, 0.150, 0.078), (0.360, 0.250, 0.135)), bare=((0.560, 0.480, 0.410), (0.400, 0.310, 0.235)),
                   frost=(0.170, 0.100, 0.060), old_ties=(((0.100, 0.056, 0.032), (0.137, 0.083, 0.051)), ((0.270, 0.185, 0.115), (0.280, 0.195, 0.135))),
                   gravel_end=(0.25, 1.25), earth_end=(0.50, 1.55)),
    # 高速の線路（スラブ軌道。#1522）: 砕石は無い。暗いコンクリートの路盤の上に、明るい床の板（slab）を並べる。
    # レールは、太めの明るい頭（head_k 倍の幅）の両脇を暗い汚れの帯（stain。茶色に寄せると、床と混ざる画素が灰緑になる）ではさみ、昼の等倍でも床に溶けないようにする。板の目地と締結の列も線路の印。
    # slab は板の色と半幅、joint は目地、base は路盤、rim は路盤の縁。winter は雪の日の色（板の上だけ雪が解けて、ぬれている）。
    # worn はコンクリートのむら（ami_way_concrete.concrete の引数。升の 1 辺が周期なので隣とつながる）
    "slab": dict(sleeper="concrete", rail=(SLAB_HEAD, SIDE_RGB), head_k=1.7, edge=0.0, crib=0.070, weeds=0,
                 slab=(grey(0.42, PLAIN), 0.60), joint=grey(0.045), stain=grey(0.092, PLAIN), base=grey(0.23, PLAIN), rim=grey(0.33, PLAIN), post=grey(0.20), snow_head=SLAB_HEAD,
                 worn=dict(cloud=0.10, cloud_scale=0.8, mottle=0.13, mottle_scale=2.4),
                 winter={"slab": grey(0.36, (1.0, 0.985, 0.985)), "joint": grey(0.035), "stain": grey(0.088, PLAIN), "post": grey(0.18)}),
}


def rail_colors(spec):
    """線路の way.json の中身 spec から、レールの (頭の材質, 腹の色)"""
    return LOOKS[spec.get("look", "standard")]["rail"]


SLAB_RIM = 0.10  # スラブ軌道の路盤の縁の幅
STONE = 0.155  # 石の間隔（画面で 2〜3px）

SNOW = ("pak256_rail_snow", (0.76, 0.76, 0.81), 0.9, 0.0, 0.22)  # 少し光らせて、石の陰の灰色の点を消す
SNOW_HEAD = ("pak256_rail_head_snow", (0.30, 0.30, 0.29), 0.5)  # 雪の中のレールの頭（白い雪の上で読めるように、夏より暗い）

# 石 1 個の元の形（正二十面体）
_G = (1 + math.sqrt(5)) / 2
_ICO = [Vector(v).normalized() for v in ((-1, _G, 0), (1, _G, 0), (-1, -_G, 0), (1, -_G, 0), (0, -1, _G), (0, 1, _G),
                                         (0, -1, -_G), (0, 1, -_G), (_G, 0, -1), (_G, 0, 1), (-_G, 0, -1), (-_G, 0, 1))]
_ICO_FACES = ((0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11), (1, 5, 9), (5, 11, 4), (11, 10, 2), (10, 7, 6), (7, 1, 8),
              (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8), (3, 8, 9), (4, 9, 5), (2, 4, 11), (6, 2, 10), (8, 6, 7), (9, 8, 1))


def invisible():
    """何も写らず、影も落とさない材質（雪の日の草は雪の下）"""
    m = bpy.data.materials.get("pak256_rail_invisible")
    if m is None:
        m = bpy.data.materials.new("pak256_rail_invisible")
        m.use_nodes = True
        nt = m.node_tree
        clear = nt.nodes.new("ShaderNodeBsdfTransparent")
        nt.links.new(clear.outputs[0], next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL").inputs["Surface"])
    return m


def snow_block():
    """スラブ軌道の路盤の雪。上は SNOW と同じで、立った側面は陰にならない雪の色（雪の地面の上に、路盤の縁の細い灰色の線だけが浮くのを防ぐ）"""
    m = bpy.data.materials.get("pak256_rail_snow_block")
    if m is None:
        from sheetlib.core import make_material
        m = make_material(SNOW).copy()
        m.name = "pak256_rail_snow_block"
        nt = m.node_tree
        N = Nodes(nt)
        nor = nt.nodes.new("ShaderNodeSeparateXYZ")
        nt.links.new(nt.nodes.new("ShaderNodeNewGeometry").outputs["Normal"], nor.inputs[0])
        side = N.math("LESS_THAN", nor.outputs[2], 0.5)
        lit = nt.nodes.new("ShaderNodeEmission")
        lit.inputs["Color"].default_value = (0.66, 0.66, 0.72, 1)
        mix = nt.nodes.new("ShaderNodeMixShader")
        out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL").inputs["Surface"]
        top = out.links[0].from_socket
        nt.links.new(side, mix.inputs[0])
        nt.links.new(top, mix.inputs[1])
        nt.links.new(lit.outputs[0], mix.inputs[2])
        nt.links.new(mix.outputs[0], out)
    return m


def _wrap(v):
    return (v + TILE / 2) % TILE - TILE / 2


def _wave(x, y, seed):
    """升の 1 辺を周期にした、なだらかなむら（0〜1）。"""
    rnd = random.Random(seed)
    total = 0.0
    for a, b in ((1, 2), (2, -1), (3, 1), (-1, 3), (4, 3), (3, -4)):
        total += math.sin(2 * math.pi * ((a * x + b * y) / TILE + rnd.random()))
    return min(1.0, max(0.0, 0.5 + total / 5))


def _noise(x, y, n, seed):
    """升の 1 辺を n 個に割った、周期つきのなめらかなむら（0〜1）。_wave より細かい、かたまりの出入りに使う"""
    a, b = (x / TILE + 0.5) * n, (y / TILE + 0.5) * n
    i, j = math.floor(a), math.floor(b)
    s, t = a - i, b - j
    s, t = s * s * (3 - 2 * s), t * t * (3 - 2 * t)
    v = lambda p, q: random.Random((p % n) * 7919 + (q % n) * 104729 + seed * 1299709).random()
    return (v(i, j) * (1 - s) + v(i + 1, j) * s) * (1 - t) + (v(i, j + 1) * (1 - s) + v(i + 1, j + 1) * s) * t


def _over(v, low, high):
    """v が low で 0、high で 1"""
    return min(1.0, max(0.0, (v - low) / (high - low)))


class Ended(list):
    """途中で終わる帯の経路。始点から先は、奥行きが半幅の long 倍の半円（楕円）で閉じる。ragged は先の縁の出入り（1 で半幅の 2 割ほど）"""

    def __init__(self, points, long, ragged):
        super().__init__(points)
        self.long, self.ragged = long, ragged
        self.ahead = (points[0] - points[1]).normalized()  # 先の向き
        self.side = Vector((-self.ahead.y, self.ahead.x))

    def bump(self, a):
        """丸みの向き a（0 と π が両脇、π/2 が先）での、半幅の倍率"""
        return 1 + self.ragged * math.sin(a) * (0.16 * math.sin(3 * a + 0.6) + 0.11 * math.sin(7 * a + 2.0) + 0.06 * math.sin(12 * a))

    def polar(self, x, y):
        """始点より先の点の (半幅の向きの距離, 丸みの向き)。先でなければ None"""
        v = Vector((x - self[0].x, y - self[0].y))
        ahead, across = v.dot(self.ahead) / self.long, v.dot(self.side)
        return (math.hypot(across, ahead), math.atan2(ahead, across)) if ahead > 0 else None

    def way(self, a):
        """丸みの向き a の、始点からの向き（長さは半幅を 1 とする）"""
        return self.side * math.cos(a) + self.ahead * (self.long * math.sin(a))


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
        self.tie = SLEEPERS[self.look["sleeper"]]
        self.avoid = core.AVOID
        self.edge = TILE / 2 + core.CLIP_PAD  # AMI が部品を切る所（升の辺より少し外。床の板の端もここ）
        self.rail = (render.RAIL_IN, render.RAIL_OUT)
        self.top = render.RAIL_Z1
        self.half = R.SLEEPER_LEN / 2
        self.width = R.SLEEPER_W
        self.sleeper_top = R.SLEEPER_Z + R.SLEEPER_H / 2
        self.bottom = render._BALLAST_BOTTOM
        self.crest = render.BALLAST_SHOULDER
        self.points = scatter(STONE, 954)
        self.memo = {}
        self.deck = False  # 高架・橋・坑口の床の上か（apply が入れる）
        self.flush = False  # スラブ軌道の路盤を床と同じ高さにするか（高架・橋。apply が入れる）

    # ---------------------------------------------------------------- 断面
    def surface(self, u):
        """道床の面の高さ（経路の中心からの距離 u）。まくらぎの間は一段低く、まくらぎの端の外は平らで、肩から裾へ落ちる。
        どこも、石の頭がまくらぎの上面より下に来る"""
        for (a, za), (b, zb) in zip(self.stops(), self.stops()[1:]):
            if u <= b:
                return za + (zb - za) * (u - a) / (b - a)
        return 0.0

    def stops(self):
        # 高さは AMI の BALLAST_H を読まずにここで決める（crown は肩。単位は描く道具の 1 単位 = 2.64m）
        crib, crown = self.look["crib"], self.sleeper_top - 0.034
        return [(0.0, crib), (self.half, crib), (self.half + 0.10, crown), (self.crest, crown), (self.bottom, 0.0)]

    def whole(self, path):
        """道床を敷く経路。行き止まりは、AMI の道床（bed_to_edge）と同じく升の端まで延ばす。look に gravel_end があれば、升の途中で丸く尽きる"""
        return self.ended(path, "gravel_end", 1.0) or self.to_edge(path)

    def earth(self, path):
        """路肩の土を敷く経路。行き止まりでは、砂利より先まで延びて丸く尽きる"""
        return self.ended(path, "earth_end", 0.0) or self.to_edge(path)

    def ended(self, path, key, ragged):
        """行き止まりの経路を Ended にする。行き止まりでない経路・床の上・look に key が無いときは None"""
        if self.deck or key not in self.look or len(self.to_edge(path)) == len(path):
            return None
        length, long = self.look[key]
        return Ended([path[0] - (path[1] - path[0]).normalized() * length] + list(path), long, ragged)

    def to_edge(self, path):
        inner = [max(abs(p.x), abs(p.y)) < TILE / 2 - 0.01 for p in (path[0], path[-1])]
        if inner[0] and not inner[1]:
            d = (path[1] - path[0]).normalized()
            # 床の上では、AMI と同じく端の壁の内側の面で止める（先まで延ばすと、壁の外の面の下に砕石がのぞく）
            reach = TILE / 2 - self.R.WALL_W - max(abs(path[0].x), abs(path[0].y)) if self.deck else TILE
            return [path[0] - d * reach] + list(path)
        return list(path)

    @staticmethod
    def offset(path, x, y):
        """点から経路までの距離"""
        tip = path.polar(x, y) if isinstance(path, Ended) else None
        if tip:
            return tip[0] / path.bump(tip[1])
        best = 1e9
        for a, b in zip(path, path[1:]):
            dx, dy = b.x - a.x, b.y - a.y
            t = ((x - a.x) * dx + (y - a.y) * dy) / (dx * dx + dy * dy)
            if -1e-6 <= t <= 1 + 1e-6 or len(path) > 2:
                t = min(1.0, max(0.0, t))
                best = min(best, math.hypot(x - a.x - dx * t, y - a.y - dy * t))
        return best

    @staticmethod
    def cap(line, rings, keep=lambda n: True, count=28):
        """Ended の経路 line の先を閉じる面。rings は (半幅を返す関数（丸みの向き → 半幅）, 高さ) の並び（内から外）。keep は面の外向きで選ぶ"""
        verts, faces, m = [], [], len(rings)
        for i in range(count + 1):
            a = math.pi * i / count
            for radius, z in rings:
                p = line[0] + line.way(a) * (radius(a) * line.bump(a))
                verts.append(Vector((p.x, p.y, z)))
        for i in range(count):
            a = math.pi * (i + 0.5) / count
            if keep(line.side * (math.cos(a) * line.long) + line.ahead * math.sin(a)):
                faces += [(m * i + j, m * i + j + 1, m * (i + 1) + j + 1, m * (i + 1) + j)[::-1] for j in range(m - 1)]
        return verts, faces

    def spots(self, path):
        """まくらぎの (位置, 向き)。AMI の在来線と同じ所"""
        return self.R.along(path, *self.render._sleeper_fit(path, self.render.SLEEPER_PITCH))

    # ---------------------------------------------------------------- 砂利
    def stones(self, path, k):
        """この経路の道床の石を {色の種類: [(頂点, 面), ...]} で返す"""
        others = [p for p, _ in self.avoid]
        ks = [(w - 0.1) / self.bottom for _, w in self.avoid]  # ほかの経路の横幅の倍率（assemble が corridor × 倍率 + 0.1 を入れる）
        key = (tuple((round(p.x, 4), round(p.y, 4)) for q in (path, *others) for p in q), tuple(round(v, 4) for v in (k, *ks)))
        if key in self.memo:
            return self.memo[key]
        look, bed = self.look, self.whole(path)
        beds = list(zip([bed, *map(self.whole, others)], [k, *ks]))
        near_bed = lambda x, y: min(self.offset(b, x, y) / v for b, v in beds)
        ties = [(p.x, p.y, math.cos(a), math.sin(a), self.half * v) for q, v in zip((path, *others), (k, *ks)) for p, a in self.spots(q)]
        rail = sum(self.rail) / 2
        out = {t: [] for t in TONES}
        for x, y, i in self.points:
            own = self.offset(bed, x, y) / k
            if own > self.bottom:
                continue
            u = near_bed(x, y)
            if self.deck and u > self.crest:  # 床の上では裾が床に埋まって斜面が 2px しか見えないので、石を置かず、縁を 1 本の線に見せる
                continue
            rnd = random.Random(i * 7919 + 13)
            r = STONE * rnd.uniform(0.60, 0.74)
            # 裾の出入りは内側へ 1px まで。石の縁は道床の底の幅から出ない
            room = self.bottom - look["edge"] * _wave(x, y, 5) - u
            if room < 0.045:
                continue
            r = min(r, room)
            if self.deck and len(bed) > len(path):  # 床の上の行き止まりでは、道床の端の線から石を出さない
                d = (bed[1] - bed[0]).normalized()
                r = min(r, (x - bed[0].x) * d.x + (y - bed[0].y) * d.y)
            near = 9.0
            for a, b, c, s, half in ties:
                along, across = (x - a) * c + (y - b) * s, abs((y - b) * c - (x - a) * s) - half - 0.03
                lit = -along if self.dark_side(c, s) > 0 else along  # 影の側は、影の幅だけ広く空ける
                near = min(near, max(lit - self.width / 2, -lit - self.width / 2 - SHADE, across))
            r = min(r, near)  # まくらぎの上に重ならない大きさまで縮める
            if r < 0.035:
                continue
            h = rnd.uniform(0.018, 0.026)
            if u < self.half or abs(u - rail) < 0.10:  # まくらぎの間は細かく低い
                r, h = r * 0.86, h * 0.75
            if u > self.crest - 0.10:
                h *= 0.6
            # 行き止まりの先（レールの無い所）の石には、鉄粉と油を付けない（まくらぎが透けて見える）
            bare = len(bed) > len(path) and (path[1].x - path[0].x) * (x - path[0].x) + (path[1].y - path[0].y) * (y - path[0].y) < 0
            tone = self.tone(x, y, u, rail, rnd, bare)
            if tone in ("slope0", "slope1") and self.offset(bed, x - 0.01, y - 0.01) > self.offset(bed, x, y):
                tone = "sunny"  # 光の来る側（影の反対）を向く斜面は明るく写り、上面と区別がつかなくなるので、暗い石にする
            verts, faces = stone(x, y, self.surface(u) - 0.008, r, h, rnd)
            if u + r > self.crest:  # 肩の石は斜面に沿わせる（水平のままだと、奥の縁の輪郭から 1px ずつ突き出る）
                for v in verts:
                    v.z += min(0.0, self.surface(near_bed(v.x, v.y)) - self.surface(u))
            out[tone].append((verts, faces))
        self.memo = {key: out}
        return out

    @staticmethod
    def dark_side(c, s):
        """まくらぎの幅の向き (c, s) のどちら側に影が落ちるか（光は画面の左から来て、影は升の +x・+y の側へ伸びる）"""
        return 1 if c + s >= -1e-6 else -1

    def tone(self, x, y, u, rail, rnd, bare=False):
        look = self.look
        patch = _wave(x, y, 21)
        rust = look["rust"] * max(0.0, 1 - abs(u - rail) / 0.26) * (0.65 + 0.7 * _wave(x, y, 33))
        oil = look["oil"] * max(0.0, 1 - u / 0.27) * (0.35 + 1.3 * patch)
        soil = look["soil"] * max(0.0, (u - self.crest) / (self.bottom - self.crest)) * (0.5 + patch)
        if bare:
            rust = oil = 0.0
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

    def trim_on_deck(self):
        """差し替え: 床の上では、升の外を切り落とす。地上は、隣の升の石の影のために升の外まで作り、はみ出しは絵の持ち分が隠すが、
        橋の端では、升の辺の下に見える床の側面の前に浮いて見える。AMI が部品を手前へずらした後（assemble の後）に切る。
        形を作る所で切ると、ずれの分だけ片側がはみ出し、反対側が足りなくなる。"""
        scope = self.R.track_sheet.__globals__
        assemble = scope["assemble"]

        def trimmed(parts, paths, *args, clip=True, **kw):
            obs = assemble(parts, paths, *args, clip=clip, **kw)
            for ob in obs if clip else ():
                if not ob.get("solid"):  # AMI が切っている
                    continue
                bm = bmesh.new()
                bm.from_mesh(ob.data)
                for axis in (Vector((1, 0, 0)), Vector((0, 1, 0))):
                    for side in (1, -1):
                        bmesh.ops.bisect_plane(bm, geom=[*bm.verts, *bm.edges, *bm.faces], plane_co=axis * (side * self.edge), plane_no=axis * side, clear_outer=True)
                bm.to_mesh(ob.data)
                bm.free()
            return obs
        scope["assemble"] = trimmed

    def stone_shape(self, tone):
        def shape(path, k):
            found = self.stones(path, k)[tone]
            return self.R.merge(found) if found else None
        return shape

    def bed(self, path, k):
        """石の下の面（石のすき間に見える暗い所）"""
        right = [(u * k, max(0.004, z - 0.012)) for u, z in self.stops()[1:-1]] + [((self.bottom - 0.08) * k, 0.012)]
        foot = right[-1][0]
        line = self.whole(path)
        body = self.R.sweep(line, [(-foot, 0.0), (foot, 0.0)] + right[::-1] + [(-u, z) for u, z in right])
        if not isinstance(line, Ended):
            return body
        return self.R.merge([body, self.cap(line, [(lambda a, u=u: u, z) for u, z in [(0.0, right[0][1])] + right])])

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
            if isinstance(bed, Ended):
                rings = [(lambda a: self.crest * k, self.surface(self.crest) - 0.008), (lambda a: (self.bottom - 0.07) * k, 0.018)]
                tip = self.cap(bed, rings, lambda n: (n.x + n.y < -1e-6) == sunny)
                if tip[1]:
                    geo.append(tip)
            return self.R.merge(geo) if geo else None
        return shape

    def toe(self, path, k):
        """裾の土。幅が出入りする薄い帯（地面の草との境を直線にしない）"""
        bed, geo, step = self.whole(path), [], TILE / 90

        def rim(p, n):
            w = _wave(p.x + n.x, p.y + n.y, 5)
            q = Vector((_wrap(p.x + n.x * self.bottom * k), _wrap(p.y + n.y * self.bottom * k)))
            rough = random.Random(int(round(q.x * 40)) * 1009 + int(round(q.y * 40))).random()
            return self.bottom - self.look["edge"] * (0.7 * w + 0.3 * rough)

        # 途中で尽きる帯は、始点から数えて丸い先とすき間なくつなぐ
        for side in (1, -1):
            verts, faces = [], []
            for p, a in self.R.along(bed, step, 0.0 if isinstance(bed, Ended) else self.R.PATH_EXT % step):
                n = Vector((-math.sin(a), math.cos(a))) * side
                reach = rim(p, n)
                for u, z in ((self.bottom - 0.22, 0.002), (reach, 0.002), (reach, 0.012), (self.bottom - 0.22, 0.03)):
                    verts.append(Vector((p.x + n.x * u * k, p.y + n.y * u * k, z)))
            count = len(verts) // 4
            for i in range(count - 1):
                for j in range(4):
                    f = (4 * i + j, 4 * i + (j + 1) % 4, 4 * i + 4 + (j + 1) % 4, 4 * i + 4 + j)
                    faces.append(f if side < 0 else f[::-1])
            geo.append((verts, faces))
        if isinstance(bed, Ended):
            edge = lambda a: rim(bed[0], bed.way(a)) * k
            geo.append(self.cap(bed, [(lambda a: (self.bottom - 0.22) * k, 0.03), (edge, 0.012), (edge, 0.002)]))
        return self.R.merge(geo)

    def rim(self, x, y):
        """路肩の縁の、経路からの距離。所々が欠けて、砂利の裾まで草が入る。(x, y) は縁のあたりの位置で、升の中の位置だけで決まる（隣の升・分岐とそろう）"""
        x, y = _wrap(x), _wrap(y)
        mid, small = _noise(x, y, 13, 3), _noise(x, y, 19, 8)
        out = 1.21 + 0.18 * (_noise(x, y, 11, 5) - 0.5) + 0.12 * (small - 0.5)
        out -= 0.15 * _over(mid, 0.48, 0.70) + 0.10 * _over(small, 0.60, 0.80)
        return min(1.40, max(self.bottom + 0.14, out))  # 欠けても路肩は 1〜2px 残す

    def tip_rim(self, line, a):
        """行き止まりの丸い先の、向き a での路肩の縁。先ほど大きくほどき、深い欠けは入れない（とがった角が残る）"""
        q, front = line[0] + line.way(a) * self.look["apron"][1], math.sin(a)
        edge = self.rim(q.x, q.y)
        edge += front * 0.8 * (1.14 - edge)
        return edge * (1 + front * 0.28 * (_noise(q.x, q.y, 17, 23) - 0.5))

    def on_apron(self, line, k, x, y):
        """点 (x, y) から路肩の縁までの余り（負なら路肩の外）。line は earth の経路"""
        tip = line.polar(x, y) if isinstance(line, Ended) else None
        if tip:
            return self.tip_rim(line, tip[1]) - tip[0]
        near = None
        for a, b in zip(line, line[1:]):
            d = b - a
            t = min(1.0, max(0.0, ((x - a.x) * d.x + (y - a.y) * d.y) / d.length_squared))
            n = Vector((x - a.x - d.x * t, y - a.y - d.y * t))
            if near is None or n.length < near[1].length:
                near = (a + d * t, n)
        p, n = near
        q = p + n.normalized() * (self.look["apron"][1] * k)
        return self.rim(q.x, q.y) - n.length / k

    def apron(self, path, k):
        """道床の下と外の土の帯。縁は rim で出入りする（砂利の薄い支線。#1511）"""
        line, geo, step = self.earth(path), [], TILE / 90
        reach = self.look["apron"][1]
        for side in (1, -1):
            verts, faces = [], []
            for p, a in self.R.along(line, step, 0.0 if isinstance(line, Ended) else self.R.PATH_EXT % step):
                n = Vector((-math.sin(a), math.cos(a))) * side
                edge = self.rim(p.x + n.x * reach * k, p.y + n.y * reach * k)
                for u in (0.0, edge):
                    verts.append(Vector((p.x + n.x * u * k, p.y + n.y * u * k, 0.001)))
            for i in range(len(verts) // 2 - 1):
                f = (2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2)
                faces.append(f if side < 0 else f[::-1])
            geo.append((verts, faces))
        if isinstance(line, Ended):
            geo.append(self.cap(line, [(lambda a: 0.0, 0.001), (lambda a: self.tip_rim(line, a), 0.001)], count=44))
        return self.R.merge(geo)

    def patches(self, seed, share):
        """路肩の土の色のむら（小さな面）。seed で散らし、share は置く割合（0〜1）（#1511）"""
        def shape(path, k):
            bed, soil, geo = self.whole(path), self.earth(path), []
            for x, y, i in scatter_cached(0.24, seed):
                rnd = random.Random(i * 53 + seed)
                if self.offset(bed, x, y) / k <= self.bottom - 0.04 or self.offset(soil, x, y) / k >= self.look["apron"][1] - 0.22:
                    continue
                if rnd.random() > share * 2 * _wave(x, y, seed) or self.on_apron(soil, k, x, y) < 0.13:
                    continue
                r = rnd.uniform(0.06, 0.11)
                ring = [Vector((x + r * math.cos(a) * rnd.uniform(0.6, 1.4), y + r * math.sin(a) * rnd.uniform(0.6, 1.4), 0.004))
                        for a in (j * math.pi / 3 for j in range(6))]
                geo.append((ring, [tuple(range(6))]))
            return self.R.merge(geo) if geo else None
        return shape

    def bare_ground(self, core):
        """雪の日に、路肩の雪からのぞく土のまだら（線路に沿って長い面）。core は中ほどの濃い所。
        路肩の残る所に収まる位置と大きさにし、収まらなければ置かない。升の辺にも掛けない（隣が曲がりだと、そこで切れて見える）"""
        def shape(path, k):
            bed, soil, geo = self.whole(path), self.earth(path), []
            for x, y, i in scatter_cached(0.34, 307):
                rnd = random.Random(i * 41 + 11)
                u, v = self.offset(bed, x, y) / k, self.offset(soil, x, y) / k
                if not self.bottom + 0.02 < u or v > self.look["apron"][1] - 0.20 or rnd.random() > 0.80 * _over(_noise(x, y, 7, 61), 0.25, 0.60):
                    continue
                a, b = min(zip(path, path[1:]), key=lambda s: ((s[0] + s[1]) / 2 - Vector((x, y))).length)
                d = (b - a).normalized()
                if abs(u - v) > 0.01:  # 行き止まりの先は土が広いので、数を減らして丸くする
                    if rnd.random() < 0.65:
                        continue
                    long, wide = rnd.uniform(0.18, 0.30), rnd.uniform(0.14, 0.22)
                else:
                    long, wide = rnd.uniform(0.15, 0.34), rnd.uniform(0.10, 0.15)
                radii = [rnd.uniform(0.65, 1.15) for _ in range(12)]

                def ring(size, move, z):
                    out = []
                    for j, r in enumerate(radii):
                        e, f = long * size * r * math.cos(j * math.pi / 6), wide * size * r * math.sin(j * math.pi / 6) + move
                        out.append(Vector((x + d.x * e - d.y * f, y + d.y * e + d.x * f, z)))
                    return out

                def fits(p):
                    return (max(abs(p.x), abs(p.y)) < TILE / 2 - 0.04 and self.on_apron(soil, k, p.x, p.y) > 0.03
                            and self.offset(bed, p.x, p.y) / k > self.bottom - self.look["edge"])

                # 縮める前に、線路と直角の向きへ少しずらして収まる所を探す
                spot = next(((m, w) for m in (1.0, 0.85, 0.7) for w in (0, 0.04, -0.04, 0.08, -0.08, 0.12, -0.12, 0.16, -0.16) if all(map(fits, ring(m, w, 0.0)))), None)
                if spot:
                    geo.append((ring(spot[0] * 0.58, spot[1], 0.006) if core else ring(*spot, 0.004), [tuple(range(12))]))
            return self.R.merge(geo) if geo else None
        return shape

    def stray(self, path, k):
        """行き止まりの砂利の丸い先から、土へこぼれた石"""
        bed, soil, geo = self.whole(path), self.earth(path), []
        if not isinstance(bed, Ended):
            return None
        for x, y, i in scatter_cached(0.21, 401):
            rnd = random.Random(i * 43 + 3)
            u = self.offset(bed, x, y) / k
            if not bed.polar(x, y) or u < self.bottom - 0.05 or self.on_apron(soil, k, x, y) < 0.16 or rnd.random() > 0.75 - 1.3 * (u - self.bottom):
                continue
            geo.append(stone(x, y, 0.0, rnd.uniform(0.085, 0.120), 0.03, rnd))
        return self.R.merge(geo) if geo else None

    def weeds(self, path, k):
        """裾の草の株（細い三角の葉）"""
        bed, geo = self.whole(path), []
        for x, y, i in scatter_cached(0.34, 77):
            u = self.offset(bed, x, y) / k
            rnd = random.Random(i * 31 + 7)
            if not self.crest - 0.06 < u < self.bottom - 0.05 or rnd.random() > self.look["weeds"] / 100 * (0.3 + 1.4 * _wave(x, y, 5)):
                continue
            z = self.surface(u)
            for _ in range(rnd.randint(7, 11)):
                a, lean, tall = rnd.uniform(0, 2 * math.pi), rnd.uniform(0.02, 0.06), rnd.uniform(0.07, 0.13)
                bx, by = x + rnd.uniform(-0.07, 0.07), y + rnd.uniform(-0.07, 0.07)
                w = 0.055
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
        """まくらぎのうち、色が tone 番目の物。0〜2 は SLEEPERS の 3 色、3・4 は look の old_ties（それぞれ 2 割）"""
        def shape(path, k):
            geo = []
            for p, ang in self.spots(path):
                rnd = self.tie_seed(p)
                color = rnd.choice((0, 0, 1, 1, 2))
                if "old_ties" in self.look:
                    old = random.Random(rnd.random()).random()
                    color = 3 if old < 0.20 else 4 if old < 0.40 else color
                if color != tone:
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
                    a, b = half * rnd.uniform(0.98, 1.0), half * rnd.uniform(0.98, 1.0)
                    w *= rnd.uniform(0.96, 1.0)
                    rows = [(-a, w, z - rnd.uniform(0.0, 0.012)), (b, w, z - rnd.uniform(0.0, 0.012))]
                geo.append(self.prism(p, ang, rows))
            return self.R.merge(geo) if geo else None
        return shape

    def shade(self, path, k):
        """まくらぎの脇と両端の影（石の無い暗いすき間）。奥の端はレールの陰から 2px しか出ないので、端の影で長さを読ませる"""
        geo = []
        for p, ang in self.spots(path):
            c, s = math.cos(ang), math.sin(ang)
            a = self.dark_side(c, s) * (self.width + SHADE) / 2
            geo.append(self.R.box(p.x + a * c, p.y + a * s, self.look["crib"], SHADE, 2 * self.half * k, 0.03, rot=ang))
            for end in (1, -1):
                v = end * (self.half * k + 0.02)
                geo.append(self.R.box(p.x - v * s, p.y + v * c, self.look["crib"] + 0.02, self.width, 0.04, 0.05, rot=ang))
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

    # ---------------------------------------------------------------- 砕石の無い床（スラブ軌道。#1522）
    def slab_base(self, path, k):
        """路盤（平らなコンクリート）。両脇は低い縁。高架・橋では床と同じ高さにして、床とひと続きに見せる（縁も付けない。段があると、雪の日に縁の影が点線で残る）"""
        w, z = self.slab_edge() * k, 0.010 if self.flush else 0.035
        return self.R.sweep(self.whole(path), [(-w, 0.0), (w, 0.0), (w, z), (-w, z)])

    def slab_edge(self):
        """路盤の半幅。砕石の裾（高さ 0）と違って縁が立つので、その高さの分だけ狭くして、奥の輪郭を今の線路とそろえる"""
        return self.bottom - 0.05

    def slab_rim(self, path, k):
        """路盤の両脇の縁（1px の明るい線）"""
        a, b = (self.slab_edge() - SLAB_RIM) * k, self.slab_edge() * k
        return self.R.merge([self.R.sweep(self.whole(path), [(side * u, z) for u, z in ((a, 0.01), (b, 0.01), (b, 0.055), (a, 0.055))][::side]) for side in (1, -1)])

    def slab_deck(self, path, k):
        """レールの載る床の板。上の角は面取りする"""
        w, z, z0 = self.look["slab"][1] * k, self.sleeper_top, 0.0 if self.flush else 0.03
        return self.R.sweep(path, [(-w, z0), (w, z0), (w, z - 0.02), (w - 0.02, z), (-w + 0.02, z), (-w, z - 0.02)])

    def slab_joints(self, path):
        """板の目地の (位置, 向き)。締結 4 組ごとで、締結と締結の間に来る（升の辺から数えるので、隣の升とつながる）"""
        pitch, first = self.render._sleeper_fit(path, self.render.SLEEPER_PITCH)
        # 升の辺の上の締結から数えて 1.5 個目
        s0 = self.R._tile_span(path)[0] if hasattr(self.R, "_tile_span") else self.R.PATH_EXT
        start = s0 + 1.5 * pitch
        return self.R.along(path, 4 * pitch, start % (4 * pitch))

    def slab_joint(self, path, k):
        w = 2 * self.look["slab"][1] * k
        geo = [self.R.box(p.x, p.y, self.sleeper_top - 0.01, 0.15, w, 0.026, rot=a) for p, a in self.slab_joints(path)]
        return self.R.merge(geo) if geo else None

    def slab_post(self, path, k):
        """目地の中央の突起（板を止める丸いコンクリート）"""
        geo = []
        for p, _ in self.slab_joints(path):
            ring = [(p.x + 0.12 * k * math.cos(j * math.pi / 4), p.y + 0.12 * k * math.sin(j * math.pi / 4)) for j in range(8)]
            verts = [Vector((x, y, z)) for z in (self.sleeper_top - 0.02, self.sleeper_top + 0.012) for x, y in ring]
            geo.append((verts, [tuple(range(8))[::-1], tuple(range(8, 16))] + [(j, (j + 1) % 8, 8 + (j + 1) % 8, 8 + j) for j in range(8)]))
        return self.R.merge(geo) if geo else None

    def slab_stain(self, path, k):
        """レールの下の、鉄粉と油の暗い帯。明るい頭の両脇に 1px ずつ見える"""
        m, z, w = sum(self.rail) / 2 * k, self.sleeper_top, 0.115 * k
        return self.R.merge([self.R.sweep(path, [(side * u, h) for u, h in ((m - w, z - 0.01), (m + w, z - 0.01), (m + w, z + 0.002), (m - w, z + 0.002))][::side])
                             for side in (1, -1)])

    def slab_clips(self, path, k):
        """レールの締結。まくらぎと同じ間隔で、画面で 2〜3px の暗い点の列に読ませる"""
        geo = []
        for p, ang in self.spots(path):
            n = Vector((-math.sin(ang), math.cos(ang)))
            for side in (1, -1):
                c = p + n * (side * sum(self.rail) / 2 * k)
                geo.append(self.R.box(c.x, c.y, self.sleeper_top + 0.006, 0.17, 0.33 * k, 0.022, rot=ang))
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
        m, half, z0, z1 = (a + b) / 2, (b - a) / 2 * self.look.get("head_k", 1.0), self.top - 0.024, self.top
        d = path[-1] - path[0]
        # 画面で横向きの経路（曲がりの北と南・斜め）は、横幅が半分に縮んで奥のレールの頭が砂利に紛れるので、頭を太くする（#1585）。スラブは紛れない
        if not self.look.get("slab") and d.x * d.y > 0 and abs(abs(d.x) - abs(d.y)) < 0.01:
            half *= FLAT_HEAD_K
        ring = [(-half, z0), (half, z0), (half, z1 - 0.007), (half - 0.006, z1), (-half + 0.006, z1), (-half, z1 - 0.007)]
        return self.R.merge([self.R.sweep(path, [(side * (m * k + u), z) for u, z in ring][::side]) for side in (1, -1)])

    # ---------------------------------------------------------------- 描き分けへ入れる
    def apply(self, profile, rail_only=False, deck=False, flush=False):
        """profile の部品と材質を差し替える。rail_only はレールだけを残す。deck は高架・橋・坑口の床の上（草を生やさず、升の外を切り落とす）。
        flush は高架・橋の床の上（スラブ軌道の路盤を、床とひと続きにする）。"""
        self.deck, self.flush = deck, flush
        if deck:
            self.trim_on_deck()
        R, look, tie, tag = self.R, self.look, self.tie, f"pak256_rail_{self.name}"
        gone = lambda path, k: None
        old = {p.name: p for p in tuple(R.TRACK_PARTS) + tuple(profile.get("parts", ())) + tuple(R.TRACK_EXTRAS)}
        replace = dict(profile.get("replace") or {})
        parts = {p.name: p for p in profile.get("parts", ())}
        skin, snow = {}, {}

        def swap(name, shape, summer, winter):
            part = dataclasses.replace(replace.get(name) or old[name], material=summer, shape=shape)
            (parts if name in parts else replace)[name] = part
            # 名前で当たる AMI の材質は、部品の材質より先に効くので、名前でも入れる
            skin[name], snow[name] = summer, winter

        for name in ("oil", "rust0", "rust1", "sleeper_rust", "ballast_fill") + (("ballast", "sleeper") if rail_only else ()):
            swap(name, gone, SNOW, SNOW)
        head, side_rgb = look["rail"]
        side = (f"{tag}_side", side_rgb, 0.8)
        swap("railL", self.rail_side(-1), side, side)
        swap("railR", self.rail_side(1), side, side)
        swap("rail_head", self.rail_head, head, look.get("snow_head", SNOW_HEAD))
        new = []
        cold = {n: (f"{tag}_{n}_winter", c, 0.9) for n, c in look.get("winter", {}).items()}  # 雪の日も雪をかぶらせない部品
        if not rail_only and look.get("slab"):
            worn = lambda name, rgb: concrete(f"{tag}_{name}", rgb, **look["worn"])
            swap("ballast", self.slab_base, worn("base", look["base"]), snow_block)
            swap("sleeper", self.slab_deck, worn("deck", look["slab"][0]), worn("deck_winter", look["winter"]["slab"]))
            clip = (f"{tag}_clip", tie["plate"], 0.7)
            # 分岐・十字では、縁と目地を、ほかの線路の路盤・板の上に引かない（corridor。後の経路の物は、先の経路の縁の幅 thick まで含めて削る）
            on_bed, on_deck = dict(corridor=self.slab_edge() - SLAB_RIM, thick=SLAB_RIM), dict(corridor=look["slab"][1], thick=0.01)
            for name, datum, width, shape, summer, winter, options in (
                    ("slab_rim", "bed", "bed", self.slab_rim, worn("rim", look["rim"]), invisible, on_bed),
                    ("slab_stain", "rail", "gauge", self.slab_stain, (f"{tag}_stain", look["stain"], 0.95), cold["stain"], {}),
                    ("slab_joint", "rail", "gauge", self.slab_joint, (f"{tag}_joint", look["joint"], 0.95), cold["joint"], on_deck),
                    ("slab_post", "rail", "gauge", self.slab_post, (f"{tag}_post", look["post"], 0.95), cold["post"], on_deck),
                    ("slab_clip", "rail", "gauge", self.slab_clips, clip, clip, {})):
                if flush and name == "slab_rim":
                    continue
                new.append(R.Part(name, datum, width, summer, shape, **options))
                skin[name], snow[name] = summer, winter
        elif not rail_only:
            wood = [(f"pak256_sleeper_{look['sleeper']}{i}", c, 0.85) for i, c in enumerate(tie["colors"])]
            frost = (f"pak256_sleeper_{self.name}_snow", look.get("frost", tie["frost"]), 0.9)
            plate = ("pak256_rail_plate", tie["plate"], 0.7)
            swap("ballast", self.bed, (f"{tag}_bed", look["bed"], 0.95), SNOW)
            swap("sleeper", self.sleepers(0), wood[0], frost)

            def add(name, datum, width, shape, summer, winter=SNOW, **options):
                new.append(R.Part(name, datum, width, summer, shape, **options))
                skin[name], snow[name] = summer, winter

            for t in TONES:
                add(f"stone_{t}", "bed", "bed", self.stone_shape(t), (f"{tag}_{t}", look["tones"][t], 0.95), solid=True, corridor=self.bottom)
            for name, t in (("slope_shade", "slope1"), ("slope_sunny", "sunny")):
                add(name, "bed", "bed", self.slope(name == "slope_sunny"), (f"{tag}_{name}", look["tones"][t], 0.95), solid=True)
            add("toe", "bed", "bed", self.toe, (f"{tag}_toe", look["toe"], 0.95), solid=True)
            for i in (1, 2):
                add(f"sleeper{i}", "rail", "gauge", self.sleepers(i), wood[i], frost)
            for i, (summer, winter) in enumerate(look.get("old_ties", ()), 3):
                add(f"sleeper{i}", "rail", "gauge", self.sleepers(i), (f"{tag}_tie{i}", summer, 0.85), (f"{tag}_tie{i}_snow", winter, 0.9))
            add("shade", "rail", "gauge", self.shade, (f"pak256_sleeper_{look['sleeper']}_shade", tie["shade"], 0.95))
            add("tie_plate", "rail", "gauge", self.plates, plate, plate)  # 名前は ami_way_deck.py の部品と重ねない（skin は名前で効く）
            if not deck and look.get("apron"):
                add("apron", "bed", "bed", self.apron, (f"{tag}_apron", look["apron"][0], 0.95), SNOW, solid=True)
                for n, (seed, color) in enumerate(zip((133, 139), look["mottle"])):
                    add(f"mottle{n}", "bed", "bed", self.patches(seed, 0.35), (f"{tag}_mottle{n}", color, 0.95), invisible, solid=True)
                for n, color in enumerate(look["bare"]):
                    add(f"bare{n}", "bed", "bed", self.bare_ground(n), invisible, (f"{tag}_bare{n}", color, 0.95), solid=True)
                add("stray", "bed", "bed", self.stray, (f"{tag}_mid", look["tones"]["mid"], 0.95), SNOW, solid=True)
            if not deck and look["weeds"]:
                add("weeds", "bed", "bed", self.weeds, (f"{tag}_weeds", (0.190, 0.290, 0.065), 0.9, 0.0, 0.45), invisible, solid=True)
        profile["parts"] = tuple(parts.values()) + tuple(new)
        profile["replace"] = replace
        profile["skin"] = dict(profile.get("skin") or {}, **skin)
        profile["snow_skin"] = dict(profile.get("snow_skin") or {}, **snow)
        # AMI の手前の道床（AMI #1152）は pak256 の道床に重ねないので、部品ごと外す（#1000）。名前は AMI の表から読む（表が無くなれば描くときに止まる）
        near = tuple(self.render._NEAR_LITS)
        profile["parts"] = tuple(p for p in profile["parts"] if p.name not in near)
        if profile.get("bed_fills"):
            profile["bed_fills"] = {k: v for k, v in profile["bed_fills"].items() if k not in near}


_POINTS = {}


def scatter_cached(spacing, seed):
    key = (spacing, seed)
    if key not in _POINTS:
        _POINTS[key] = scatter(spacing, seed)
    return _POINTS[key]
