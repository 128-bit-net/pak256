"""道路の信号機・一方通行の標識・私道の門の Blender モデル（#1278）。MIT License。部品は parts_signal.py の Head、位置と並びは ../road_sign_layout.py。

変種の名前は `<形>-<物>-<行>-<列>`（行・列はシートのセル）と `<形>-<物>-icon`（道具の絵の元）。形は信号機の灯器の案で、v = 縦型、h = 横型。
一方通行の標識と私道の門は、形の案で変わらない。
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
STYLES = ("v", "h")
SPECS = {s["key"]: s for s in L.SIGNS}
VARIANTS = tuple(f"{style}-{key}-{row}-{col}" for style in STYLES for key, s in SPECS.items() for row, col, _ in L.cells(s)) + tuple(
    f"{style}-{key}-icon" for style in STYLES for key in SPECS)

NORMAL = {"n": (0, -1), "s": (0, 1), "w": (-1, 0), "e": (1, 0)}   # 辺の外を向く向き（ゲームの座標）
FOOT_R = 0.5          # 丸い土台の半径。斜めの道でも舗装（中心から 6.36m）に入らない
FOOT_Z = 0.25
POLE_R = 0.2

# 信号機の灯器
LAMP_R = 0.54
LAMP_STEP = 1.2
CASE_W = 1.44         # 灯の並びと直交する幅
CASE_L = 3 * LAMP_STEP + 0.2
RIM = 0.17            # 背板の明るい縁
HEAD_Z = {"v": 3.0, "h": 4.7}   # 灯器の下の端

# 一方通行の板（正方形）。青と矢印の形は線路の一方通行の標識とそろえる。矢印の値は板の一辺を 1 とした大きさ
PLATE = 2.6
PLATE_TOP = 5.0
BLUE = (24, 88, 200)
ARROW_L, ARROW_T, ARROW_HEAD_W, ARROW_HEAD_L = 0.76, 0.22, 0.62, 0.40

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

def traffic_light(p, style, lit, z0=None):
    """3 灯の信号機。縦型は上から赤・黄・緑、横型は運転する人から見て左から赤・黄・緑。lit は点ける灯の色の集まり。"""
    M, z0 = p.M, HEAD_Z[style] if z0 is None else z0
    w, h = (CASE_W, CASE_L) if style == "v" else (CASE_L, CASE_W)
    x0, x1, z1 = -w / 2, w / 2, z0 + h
    cz = (z0 + z1) / 2
    p.stand(z1 - 0.2)
    p.pipe(0, 0, 0.26, z1 - 0.2, z1 - 0.06, M["steel_dk"], name="post_cap")
    for z in ((z0 + 0.45, z1 - 0.75) if style == "v" else (cz,)):   # 柱に留める腕金
        p.box(-0.3, 0.3, -0.28, 0.3, z - 0.11, z + 0.11, M["steel_dk"], name="clamp")
    if style == "h":
        p.box(x0 + 0.3, x1 - 0.3, 0.2, 0.3, cz - 0.12, cz + 0.12, M["steel_dk"], name="bar")
    # 背板: 前は白い縁。裏は黒い面に灰の縁（暗い舗装に溶けないように輪郭を出す。灯に見える明るさにはしない）
    p.prism(rounded(x0 - RIM, x1 + RIM, z0 - RIM, z1 + RIM, 0.34), 0.30, 0.38, M["rear_rim"], name="plate_rear")
    p.prism(rounded(x0, x1, z0, z1, 0.24), 0.27, 0.30, M["black"], name="plate_rear_in")
    p.prism(rounded(x0 - RIM, x1 + RIM, z0 - RIM, z1 + RIM, 0.34), 0.38, 0.42, M["white"], name="plate_rim")
    p.prism(rounded(x0, x1, z0, z1, 0.24), 0.42, 0.56, M["black"], name="case")
    for i, c in enumerate("RYG"):
        s = LAMP_STEP * (1 - i)
        x, z = (0, cz + s) if style == "v" else (-s, cz)
        p.disc(x, z, LAMP_R, 0.56, 0.59, M[("lit" if c in lit else "off") + c], name="lens")
        p.prism(arc(x, z, LAMP_R + 0.12, 15, 165) + arc(x, z, LAMP_R + 0.01, 165, 15), 0.56, 0.78, M["edge"], name="hood")
        p.box(x - 0.36, x + 0.36, 0.24, 0.27, z - 0.4, z + 0.4, M["edge"], name="door")   # 裏の点検の扉
    p.box(-0.24, 0.24, 0.12, 0.36, 1.1, 1.75, M["cabinet"], bevel=0.03, name="button_box")   # 歩行者の押しボタンの箱


# ---- 一方通行 ----

def oneway(p, arrow, upright=False, low=0.0):
    """白い矢印の青い正方形の板（両面）。arrow は矢印の x の符号。upright なら z の符号（+ が奥へ、− が手前へ）。"""
    M, half = p.M, PLATE / 2
    cz = PLATE_TOP - low - half
    p.stand(cz - half + 0.1)

    def q(s, t):   # s = 矢印の向き、t = その横（板の一辺を 1 とした値）
        s, t = s * PLATE, t * PLATE
        return (t, cz + arrow * s) if upright else (arrow * s, cz + t)

    def board(inset):
        a = half - inset
        return rounded(-a, a, cz - a, cz + a, 0.24 - inset / 2)

    p.prism(board(0.0), -0.09, 0.09, M["board"], name="plate_rim")
    p.prism(board(0.13), -0.11, 0.11, M["blue"], name="plate")
    tip, shaft, wing = ARROW_L / 2, ARROW_T / 2, ARROW_HEAD_W / 2
    neck = tip - ARROW_HEAD_L
    p.prism([q(-tip, -shaft), q(neck, -shaft), q(neck, -wing), q(tip, 0), q(neck, wing), q(neck, shaft), q(-tip, shaft)],
            -0.13, 0.13, M["board"], name="arrow")


def oneway_cell(what):
    kind, i = what
    if kind == "straight":
        name = L.DIRS[i][0]
        u, v = L.straight_pos(i)
        go = NORMAL[L.OPPOSITE[name]]
        normal = (1, 0) if L.DIRS[i][1] == "NS" else (0, 1)
    else:
        _, out, other = L.DIAGONALS[i]
        u, v = L.diagonal_pos(i)
        a, b = L.S.EDGES[out], L.S.EDGES[other]
        go = (b[0] - a[0], b[1] - a[1])
        normal = (1, 1)   # 画面の正面。横に走る曲がり（nw・se）では道と平行、縦に走る曲がり（ne・sw）では道と直角
    p = Post((u - 0.5) * L.TILE_M, (v - 0.5) * L.TILE_M, normal)
    if kind == "diagonal":   # 日の当たり方が弱い向きなので、白を少し多めに起こして直線の板とそろえる
        p.M["board"] = mat("board_diagonal", linear((232, 232, 227), 1 / SUNLIT), rough=0.5, spec=0.2, emit=((1.0, 1.0, 0.97), 0.28))
    along = go[0] * p.right[0] + go[1] * p.right[1]
    if abs(along) > 1e-6:
        oneway(p, 1 if along > 0 else -1)
    else:   # 道と平行の板は真横になって見えないので、板を画面の正面へ向けて「奥へ・手前へ」の矢印
        oneway(p, -1 if go[0] + go[1] > 0 else 1, upright=True)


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

def icon(style, kind):
    """道具の絵の元。柱を短く、門は道の幅を詰めて、48px で読める大きさにする。"""
    if kind == "light":
        traffic_light(Post(0, 0, (0, 1)), style, "RYG", z0=1.9)
    elif kind == "oneway":
        oneway(Post(0, 0, (0, 1)), -1, low=1.7)
    else:
        p = Post(0, 0, (0, 1))
        for s in (-1, 1):
            pillar(p, s * 2.6)
        leaf(p, -2.15, 4.3, 1, True)


def build(variant):
    style, key, *at = variant.split("-")
    spec = SPECS[key]
    kind = spec["kind"]
    if at == ["icon"]:
        icon(style, kind)
        return
    what = next(w for row, col, w in L.cells(spec) if (row, col) == (int(at[0]), int(at[1])))
    if kind == "light":
        group, number = what
        for corner, arm in L.LIGHT_POSTS[number]:
            u, v = L.CORNERS[corner]
            p = Post((u - 0.5) * L.TILE_M, (v - 0.5) * L.TILE_M, NORMAL[arm])
            traffic_light(p, style, L.lamp(group, arm))
    elif kind == "oneway":
        oneway_cell(what)
    else:
        gate(*what)
