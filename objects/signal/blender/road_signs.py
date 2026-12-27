"""道路の信号機・標識 4 種・私道の門の Blender モデル（#1278）。MIT License。部品は parts_signal.py の Head、位置と並びは ../road_sign_layout.py。

変種の名前は `<物>-<行>-<列>`（行・列はシートのセル）と `<物>-icon`（道具の絵の元）。
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import road_sign_layout as L  # noqa: E402
from common import mat  # noqa: E402
from parts_signal import SUNLIT, Head, arc, linear, materials  # noqa: E402

CELL = 256
ORIGIN_Y = 192
SPECS = {s["key"]: s for s in L.SIGNS}
VARIANTS = tuple(f"{key}-{row}-{col}" for key, s in SPECS.items() for row, col, _ in L.cells(s)) + tuple(f"{key}-icon" for key in SPECS)

NORMAL = {"n": (0, -1), "s": (0, 1), "w": (-1, 0), "e": (1, 0)}   # 辺の外を向く向き（ゲームの座標）
FOOT_R = 0.5          # 丸い土台の半径。斜めの道でも舗装（中心から 6.36m）に入らない
FOOT_Z = 0.25
POLE_R = 0.2

# 信号機の灯器
LAMP_R = 0.54
LAMP_STEP = 1.2
CASE_W = 1.44
CASE_H = 3 * LAMP_STEP + 0.2
RIM = 0.17            # 背板の明るい縁
HEAD_Z = 3.0          # 灯器の下の端

# 標識の板（正方形。最低速度だけ丸）。一方通行の青と矢印の形は線路の一方通行の標識とそろえる。矢印の値は板の一辺を 1 とした大きさ
PLATE = 2.6
PLATE_TOP = 5.0
BLUE = (24, 88, 200)
ARROW_L, ARROW_T, ARROW_HEAD_W, ARROW_HEAD_L = 0.76, 0.22, 0.62, 0.40

GREEN = (18, 142, 74)     # 停留所の選択の、空いた方へ入る矢印
DISC_R = 1.6              # 最低速度の丸い板の半径
DIGIT_W, DIGIT_H, DIGIT_GAP = 1.0, 1.4, 0.24
STROKE_X, STROKE_Z = 0.26, 0.28   # 数字の縦の線・横の線の太さ（直線の絵で 1.3px・1.7px）

# 私道の門
PILLAR = 0.45         # 門柱の半幅
PILLAR_Z = 2.0
LEAF_Z = 1.25         # 扉の上の端
STRIPES = 6


class Post(Head):
    """足元 (gx, gy) に立つ物。normal は面の向き（ゲームの座標の単位の向き）で、x はその面を正面から見た右、d は面の側が +。"""

    def __init__(self, gx, gy, normal):
        self.o = (gx, gy)
        k = math.hypot(*normal)
        self.n = (normal[0] / k, normal[1] / k)
        self.right = (self.n[1], -self.n[0])
        self.M = materials()
        self.M["blue"] = mat("blue", linear(BLUE, 1 / SUNLIT), rough=0.5, spec=0.1, emit=(linear(BLUE), 0.10))
        self.M["green"] = mat("green", linear(GREEN, 1 / SUNLIT), rough=0.5, spec=0.1, emit=(linear(GREEN), 0.10))
        self.M["rear_rim"] = mat("rear_rim", linear((146, 150, 156), 1 / SUNLIT), rough=0.6, spec=0.1, emit=(linear((146, 150, 156)), 0.12))
        self.M["stone"] = mat("stone", linear((170, 160, 144), 1 / SUNLIT), rough=0.9, spec=0.1, noise=(3, 0.12), bump=(9, 0.2))
        self.M["cap"] = mat("cap", linear((206, 202, 192), 1 / SUNLIT), rough=0.85, spec=0.1, noise=(3, 0.06))

    def _v(self, x, d, z):
        return (x * self.right[0] + d * self.n[0], -(x * self.right[1] + d * self.n[1]), z)

    def stand(self, top):
        self.pipe(0, 0, FOOT_R, 0, FOOT_Z, self.M["concrete"], name="foot")
        self.pipe(0, 0, 0.3, FOOT_Z, FOOT_Z + 0.35, self.M["steel_dk"], name="sleeve")
        self.pipe(0, 0, POLE_R, FOOT_Z + 0.35, top, self.M["steel_lt"], name="post")


def rounded(x0, x1, z0, z1, r):
    return (arc(x1 - r, z1 - r, r, 0, 90, 6) + arc(x0 + r, z1 - r, r, 90, 180, 6)
            + arc(x0 + r, z0 + r, r, 180, 270, 6) + arc(x1 - r, z0 + r, r, 270, 360, 6))


# ---- 信号機 ----

def traffic_light(p, lit, z0=HEAD_Z):
    """縦型の 3 灯の信号機（上から赤・黄・緑）。lit は点ける灯の色の集まり。"""
    M, x0, x1, z1 = p.M, -CASE_W / 2, CASE_W / 2, z0 + CASE_H
    p.stand(z1 - 0.2)
    p.pipe(0, 0, 0.26, z1 - 0.2, z1 - 0.06, M["steel_dk"], name="post_cap")
    for z in (z0 + 0.45, z1 - 0.75):   # 柱に留める腕金
        p.box(-0.3, 0.3, -0.28, 0.3, z - 0.11, z + 0.11, M["steel_dk"], name="clamp")
    # 背板: 前は白い縁。裏は黒い面に灰の縁（暗い舗装に溶けないように輪郭を出す。灯に見える明るさにはしない）
    p.prism(rounded(x0 - RIM, x1 + RIM, z0 - RIM, z1 + RIM, 0.34), 0.30, 0.38, M["rear_rim"], name="plate_rear")
    p.prism(rounded(x0, x1, z0, z1, 0.24), 0.27, 0.30, M["black"], name="plate_rear_in")
    p.prism(rounded(x0 - RIM, x1 + RIM, z0 - RIM, z1 + RIM, 0.34), 0.38, 0.42, M["white"], name="plate_rim")
    p.prism(rounded(x0, x1, z0, z1, 0.24), 0.42, 0.56, M["black"], name="case")
    for i, c in enumerate("RYG"):
        z = (z0 + z1) / 2 + LAMP_STEP * (1 - i)
        p.disc(0, z, LAMP_R, 0.56, 0.59, M[("lit" if c in lit else "off") + c], name="lens")
        p.prism(arc(0, z, LAMP_R + 0.12, 15, 165) + arc(0, z, LAMP_R + 0.01, 165, 15), 0.56, 0.78, M["edge"], name="hood")
        p.box(-0.36, 0.36, 0.24, 0.27, z - 0.4, z + 0.4, M["edge"], name="door")   # 裏の点検の扉
    p.box(-0.24, 0.24, 0.12, 0.36, 1.1, 1.75, M["cabinet"], bevel=0.03, name="button_box")   # 歩行者の押しボタンの箱


# ---- 標識 ----

class Board:
    """柱の上の板。絵は、面の右 x（正面から見て）と上 z（板の一辺を 1、中心を 0 とした値）で書く。板は両面で、裏は左右が反転する。"""

    def __init__(self, p, low):
        self.p = p
        self.cz = PLATE_TOP - low - PLATE / 2
        self.layer = 0

    def q(self, x, z):
        return x * PLATE, self.cz + z * PLATE

    def plate(self, rim, face, inset=0.13):
        """正方形の板: 縁の色と地の色。"""
        self.p.stand(self.cz - PLATE / 2 + 0.1)
        for m, i, d, name in ((rim, 0.0, 0.09, "plate_rim"), (face, inset, 0.11, "plate")):
            a = PLATE / 2 - i
            self.p.prism(rounded(-a, a, self.cz - a, self.cz + a, 0.24 - i / 2), -d, d, self.p.M[m], name=name)

    def shape(self, pts, m, name):
        """絵の多角形。重なる物どうしが同じ平面にならないように、1 枚ごとに少しずつ厚くする。"""
        d = 0.13 + 0.006 * self.layer
        self.layer += 1
        self.p.prism([self.q(*c) for c in pts], -d, d, self.p.M[m], name=name)

    def line(self, a, b, w, m, name="line"):
        k = math.dist(a, b)
        ns, nt = -(b[1] - a[1]) / k * w / 2, (b[0] - a[0]) / k * w / 2
        self.shape([(a[0] + ns, a[1] + nt), (b[0] + ns, b[1] + nt), (b[0] - ns, b[1] - nt), (a[0] - ns, a[1] - nt)], m, name)


def oneway(b, way):
    """表（走ってくる車が見る面）は青地に白い矢印、裏は赤地に白い横棒（進入禁止。線路の一方通行の標識と同じ読み方）。
    way は矢印の向き: "up" はまっすぐ進め、"right"・"left" は画面を横に走る斜めの道で、進む側を指す。"""
    p, cz = b.p, b.cz
    a = PLATE / 2 - 0.13
    p.stand(cz - PLATE / 2 + 0.1)
    p.prism(rounded(-PLATE / 2, PLATE / 2, cz - PLATE / 2, cz + PLATE / 2, 0.24), -0.09, 0.09, p.M["board"], name="plate_rim")
    for m, d0, d1 in (("blue", 0.0, 0.11), ("red", -0.11, 0.0)):
        p.prism(rounded(-a, a, cz - a, cz + a, 0.175), d0, d1, p.M[m], name="plate")
    tip, shaft, wing = ARROW_L / 2, ARROW_T / 2, ARROW_HEAD_W / 2
    neck = tip - ARROW_HEAD_L
    at = {"up": lambda s, t: (t * PLATE, cz + s * PLATE), "right": lambda s, t: (s * PLATE, cz + t * PLATE),
          "left": lambda s, t: (-s * PLATE, cz + t * PLATE)}[way]
    arrow = [(-tip, -shaft), (neck, -shaft), (neck, -wing), (tip, 0), (neck, wing), (neck, shaft), (-tip, shaft)]
    p.prism([at(*c) for c in arrow], 0.11, 0.13, p.M["board"], name="arrow")
    w, h = 0.33 * PLATE, 0.11 * PLATE
    p.prism([(-w, cz - h), (w, cz - h), (w, cz + h), (-w, cz + h)], -0.13, -0.11, p.M["board"], name="bar")


def choose(b):
    """停留所の選択: 白地に黒い縁（選択の終わりと対）。緑の矢印が、前のふさがったのりば（黒い四角）の手前で横へ折れて、隣の空いたのりばへ入る。
    板の中は等倍で 11px ほどしか無いので、斜めの線は使わず、直角の線 1 本にして、四角との間を 3px ほど空ける。"""
    b.plate("black", "board")
    free, turn = 0.18, -0.30   # 空いた側の高さ、折れる所
    w, h = 0.085, 0.07         # 縦の線・横の線の太さの半分（どちらも等倍で 2px）
    b.shape([(0.06, -0.40), (0.40, -0.40), (0.40, -0.13), (0.06, -0.13)], "black", "taken")
    b.shape([(turn - w, -0.40), (turn + w, -0.40), (turn + w, free - h), (0.04, free - h), (0.04, free - 0.22), (0.42, free),
             (0.04, free + 0.22), (0.04, free + h), (turn - w, free + h)], "green", "arrow")


def end_of_choose(b):
    """選択の終わり: 白地に黒い ×（線路の選択の終わりの標識と同じ絵）。"""
    b.plate("black", "board")
    for s in (1, -1):
        b.line((-0.33, -0.33 * s), (0.33, 0.33 * s), 0.13, "black", "cross")


def min_speed(b, digits):
    """最低速度: 白い縁の青い丸に、白い数字と下線。数字は 0 と 6 だけ。表と裏の両方から正しく読めるように、面ごとに書く。"""
    p, M, cz = b.p, b.p.M, b.cz
    p.stand(cz - DISC_R + 0.2)
    p.disc(0, cz, DISC_R, -0.09, 0.09, M["board"], name="plate_rim")
    p.disc(0, cz, DISC_R - 0.14, -0.11, 0.11, M["blue"], name="plate")
    z0, z1 = cz + 0.15 - DIGIT_H / 2, cz + 0.15 + DIGIT_H / 2
    hole = (DIGIT_H - 3 * STROKE_Z) / 2
    for f in (1, -1):
        def put(pts, a, c, m, name):
            p.prism([(f * x, z) for x, z in pts], *sorted((f * a, f * c)), M[m], name=name)

        for i, digit in enumerate(digits):
            x0 = (i - len(digits) / 2) * (DIGIT_W + DIGIT_GAP) + DIGIT_GAP / 2
            x1 = x0 + DIGIT_W
            put(rounded(x0, x1, z0, z1, 0.3), 0.11, 0.13, "board", "digit")
            i0, i1 = x0 + STROKE_X, x1 - STROKE_X
            if digit == "0":
                put(rounded(i0, i1, z0 + STROKE_Z, z1 - STROKE_Z, 0.14), 0.13, 0.14, "blue", "hole")
            else:
                put(rounded(i0, i1, z0 + STROKE_Z, z0 + STROKE_Z + hole, 0.08), 0.13, 0.14, "blue", "hole")
                top = z1 - STROKE_Z
                put([(i0, top - hole), (x1 + 0.02, top - hole), (x1 + 0.02, top), (i0, top)], 0.13, 0.14, "blue", "gap")
        put([(-0.8, cz - 1.02), (0.8, cz - 1.02), (0.8, cz - 0.80), (-0.8, cz - 0.80)], 0.11, 0.13, "board", "underline")


def sign(spec, p, way="up", low=0.0):
    b = Board(p, low)
    if spec["kind"] == "min_speed":
        min_speed(b, str(spec["min_speed"]))
    elif spec["kind"] == "oneway":
        oneway(b, way)
    else:
        {"choose": choose, "end_of_choose": end_of_choose}[spec["kind"]](b)


def facing(go):
    """進む向き go の車の方へ向ける板の面の向き。画面を横に走る斜めの道は、道と直角にすると板が真横になって見えないので、
    画面の手前へ 45 度振る。戻りは (面の向き, 矢印の向き)。"""
    k = math.hypot(*go)
    g = (go[0] / k, go[1] / k)
    front = (1 / 2 ** 0.5, 1 / 2 ** 0.5)
    if abs(g[0] * front[0] + g[1] * front[1]) > 0.5:
        return (-g[0], -g[1]), "up"
    n = (front[0] - g[0], front[1] - g[1])
    right = (n[1], -n[0])   # その面を正面から見た右（Post と同じ）
    return n, "right" if g[0] * right[0] + g[1] * right[1] > 0 else "left"


def sign_cell(spec, what):
    """板の正面を、走ってくる車の方へ向ける（道と直角。facing）。
    進む向きは、一方通行は通れる向き（向き i の逆）、停留所の選択などは向き i。"""
    kind, i = what
    if kind == "straight":
        u, v = L.straight_pos(i)
        go = NORMAL[L.DIRS[i][0]]
    else:
        _, out, other = L.DIAGONALS[i]
        u, v = L.diagonal_pos(i)
        a, b = L.S.EDGES[other], L.S.EDGES[out]
        go = (b[0] - a[0], b[1] - a[1])
    if spec["kind"] == "oneway":
        go = (-go[0], -go[1])
    normal, way = facing(go)
    p = Post((u - 0.5) * L.TILE_M, (v - 0.5) * L.TILE_M, normal)
    if kind == "diagonal":   # 日の当たり方が弱い向きがあるので、白を少し多めに起こして直線の板とそろえる
        p.M["board"] = mat("board_diagonal", linear((232, 232, 227), 1 / SUNLIT), rough=0.5, spec=0.2, emit=((1.0, 1.0, 0.97), 0.28))
    sign(spec, p, way)


# ---- 私道の門 ----

def pillar(p, x):
    M, h = p.M, PILLAR
    p.box(x - h - 0.08, x + h + 0.08, -h - 0.08, h + 0.08, 0, 0.3, M["concrete"], name="plinth")
    p.box(x - h, x + h, -h, h, 0.3, PILLAR_Z - 0.24, M["stone"], bevel=0.03, name="pillar")
    p.box(x - h - 0.1, x + h + 0.1, -h - 0.1, h + 0.1, PILLAR_Z - 0.24, PILLAR_Z, M["cap"], bevel=0.05, name="pillar_cap")


def leaf(p, x0, length, side, sign, first="red"):
    """扉 1 枚。x0 が蝶番、side の向きへ length。上のはりは赤白（蝶番の側が first）、下は鋼の枠と縦の桟。sign なら中ほどに進入禁止の丸い板。"""
    M = p.M

    def bar(a, b, d, z0, z1, m, name):
        lo, hi = sorted((x0 + side * a, x0 + side * b))
        p.box(lo, hi, -d, d, z0, z1, m, name=name)

    n = max(2, round(STRIPES * length / 9.2))
    for i in range(n):
        bar(length * i / n, length * (i + 1) / n, 0.11, LEAF_Z - 0.4, LEAF_Z, M[("red", "board")[(i + (first != "red")) % 2]], "beam")
    bar(0, length, 0.08, 0.25, 0.43, M["steel_dk"], "rail")
    for i in range(n + 1):
        a = min(max(length * i / n, 0.1), length - 0.1)
        bar(a - 0.1, a + 0.1, 0.07, 0.43, LEAF_Z - 0.4, M["steel_dk"], "stile")
    if sign:
        x, z = x0 + side * length * 0.52, 1.35
        p.disc(x, z, 0.95, -0.15, 0.15, M["board"], name="sign_rim")
        p.disc(x, z, 0.83, -0.17, 0.17, M["red"], name="sign")
        p.box(x - 0.56, x + 0.56, -0.19, 0.19, z - 0.17, z + 0.17, M["board"], name="sign_bar")


def gate(axis, is_open, post=L.GATE_POST_M):
    """道の両側の門柱と 2 枚の開き戸。閉は道を横切って中央で合わさり、開は奥へ 90 度開いて、車道の外の縁に沿う。"""
    across = Post(0, 0, (0, 1) if axis == "ns" else (1, 0))
    for s in (-1, 1):
        pillar(across, s * post)
    if not is_open:
        for s in (-1, 1):
            hinge = post - PILLAR
            leaf(across, s * hinge, hinge - 0.08, -s, True, "red" if s < 0 else "board")   # 中央で同じ色が続かないように
        return
    for s in (-1, 1):
        c = s * (post - PILLAR + 0.12)
        p = Post(c, 0, (1, 0)) if axis == "ns" else Post(0, c, (0, 1))
        side = 1 if axis == "ns" else -1   # どちらも画面の奥（北・西）へ
        leaf(p, side * PILLAR, post - PILLAR - 0.08, side, False, "red" if s < 0 else "board")


# ---- 変種 ----

def icon(spec):
    """道具の絵の元。柱を短く、門は道の幅を詰めて、48px で読める大きさにする。"""
    p, kind = Post(0, 0, (0, 1)), spec["kind"]
    if kind == "light":
        traffic_light(p, "RYG", z0=1.9)
    elif kind == "private":
        for s in (-1, 1):
            pillar(p, s * 2.6)
        leaf(p, -2.15, 4.3, 1, True)
    else:
        sign(spec, p, "left" if kind == "oneway" else "up", low=1.7)


def build(variant):
    key, *at = variant.split("-")
    spec = SPECS[key]
    if at == ["icon"]:
        icon(spec)
        return
    what = next(w for row, col, w in L.cells(spec) if (row, col) == (int(at[0]), int(at[1])))
    if spec["kind"] == "light":
        group, number = what
        for corner, arm in L.LIGHT_POSTS[number]:
            u, v = L.CORNERS[corner]
            p = Post((u - 0.5) * L.TILE_M, (v - 0.5) * L.TILE_M, NORMAL[arm])
            traffic_light(p, L.lamp(group, arm))
    elif spec["kind"] == "private":
        gate(*what)
    else:
        sign_cell(spec, what)
