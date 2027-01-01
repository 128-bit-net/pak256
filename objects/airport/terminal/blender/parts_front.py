"""空港のターミナルの表の歩道（#1778）: 舗装・升の縁・歩道に置く物。MIT License。bpy の中だけで読み込む。

s は parts_term.Term。座標はモデルの座標（m。parts_term.py）。y の帯は表から順に、縁（-13.2〜-11.8）・置く物（-11.0〜-8.2）・濃い平板の列（-8.25〜-6.6）・建物の前を横に歩く筋（-6.6〜庇の下）。
どの升もこの帯を守るので、ウイング・本館・端の広場が横につながる。平板 1.65m は升を割り切り、升の境は必ず目地に当たる。
舗装は低い（0.05m）。高くすると、升の境に舗装の側面が 1 画素の暗い点線で出る。
"""
import math
import random

import parts_furniture as F
from common import cyl

T = 13.2
Z = 0.05                                         # 舗装の面
SLAB = 1.65
BASE, SWEPT = (0.422, 0.422, 0.382), (0.420, 0.420, 0.415)   # 駅前広場の舗装と同じ（道路の歩道の平均に合う色）。冬は雪かきの後の床
BAND = 0.80                                      # 濃い平板の明るさ（面 = 1）
ROW = (-8.25, -6.6)                              # 濃い平板の列
BED = (-11.0, -8.85)                             # 植え込みの y


def materials(s):
    rgb = SWEPT if s.winter else BASE
    out = {}
    for key, k in (("fwalk", 1.0), ("fband", BAND)):
        out[key] = F.ground("t_" + key, tuple(c * k for c in rgb), s.P, panel=(SLAB, SLAB), var=0.03, joint=0.70, noise_=(2.0, 0.02), big=0.015)
        if s.winter:
            F.snowy(out[key], s.P, 0.45, scale=0.35, bare=0.95, band=(0.46, 0.60))
        wrap(out[key], s.P, s.half)
    return out


def wrap(m, P, half):
    """舗装のむらと雪の斑を、升の幅で一周させる（x を、周の長さが 1 升の筒に巻く。模様の大きさは変わらない）。
    巻かないと、升の境の両側で別の所の斑を読み、とくに冬に、境で明るさが段になる。"""
    N, L = m.node_tree.nodes, m.node_tree.links
    r = T / math.pi
    tc = N.new("ShaderNodeTexCoord")
    tc.object = P
    sep, com = N.new("ShaderNodeSeparateXYZ"), N.new("ShaderNodeCombineXYZ")
    L.new(tc.outputs["Object"], sep.inputs[0])

    def op(kind, a, *c):
        n = N.new("ShaderNodeMath")
        n.operation = kind
        L.new(a, n.inputs[0])
        for i, v in enumerate(c, 1):
            n.inputs[i].default_value = v
        return n.outputs[0]
    ang = op("MULTIPLY_ADD", sep.outputs["X"], 1 / r, half / r)
    L.new(op("MULTIPLY", op("SINE", ang), r), com.inputs["X"])
    L.new(sep.outputs["Y"], com.inputs["Y"])
    L.new(op("MULTIPLY", op("COSINE", ang), r), com.inputs["Z"])
    for n in [n for n in N if n.type == "TEX_NOISE"]:
        L.new(com.outputs[0], n.inputs["Vector"])


def walk(s, back, openings, paths):
    """ひと続きの歩道（y = 升の縁〜back）と濃い平板の筋（横の列と、縦の筋 paths = (x0, x1, y0, y1)）・道の側の縁の植え込みと、その切れ目（口）の車止め。openings = 口の (中心, 半分の幅)。"""
    W = s.half
    s.flat(-W, W, -T, back, Z, "fwalk")
    s.flat(-W, W, *ROW, Z + 0.012, "fband")
    for p in paths:
        s.flat(*p, Z + 0.012, "fband")
    for c, h in openings:
        n = round(2 * h / 1.5)
        for i in range(n):
            bollard(s, c - h + (i + 0.5) * 2 * h / n, -12.5)
    xs = [-W] + [x for c, h in sorted(openings) for x in (c - h, c + h)] + [W]
    for i, (a, b) in enumerate(zip(xs[::2], xs[1::2])):
        hedge(s, a, b, i)


def hedge(s, a, b, i):
    """低い生け垣の帯。升の端では止めの縁石を置かず、株の間もそろえて、隣の升の帯へ続ける。"""
    y0, y1 = -T, -11.8
    for p, q in ((y0, y0 + 0.24), (y1 - 0.24, y1)):
        s.b(a, b, p, q, 0.0, 0.30, "tkerb", name="edge")
    s.b(a, b, y0 + 0.24, y1 - 0.24, 0.0, 0.22, "soil", name="edgesoil")
    lo, hi = a, b
    if a > -s.half + 0.01:
        s.b(a, a + 0.24, y0, y1, 0.0, 0.31, "tkerb", name="edge")
        lo = a + 0.3
    if b < s.half - 0.01:
        s.b(b - 0.24, b, y0, y1, 0.0, 0.31, "tkerb", name="edge")
        hi = b - 0.3
    rnd = random.Random(31 + i)
    n = round((hi - lo) / 0.64)
    for k in range(n):
        s.bush(lo + (k + 0.5) * (hi - lo) / n, (y0 + y1) / 2 + rnd.uniform(-0.04, 0.04), rnd.uniform(0.42, 0.47), rnd.uniform(0.72, 0.90))


def shrubs(s, x0, x1, y0, y1, seed, trees=(), h=(0.7, 1.05), top=0.42, flowers=False):
    """石の縁の植え込み（駅前広場の植え込みと同じ作り）。trees = (x, y, 高さ, 葉の半径, 種)。flowers = 道の側の 1 列を花にする（冬は葉だけ）。"""
    s.kerb((x0, x1, y0, y1), 0.32, top)
    s.b(x0 + 0.28, x1 - 0.28, y0 + 0.28, y1 - 0.28, 0.0, top - 0.10, "soil", name="bedsoil")
    rnd = random.Random(seed)
    if flowers:                                  # 色は 1.2〜2.2m のまとまりで替える（1 株ずつ混ぜると点の雑音に見える）
        x, kind = x0 + 0.6, seed
        while x < x1 - 0.5:
            end = x + rnd.uniform(1.2, 2.2)
            while x < min(end, x1 - 0.5):
                F.foliage(s.P, s.m["veg" if s.winter else ("red", "yel")[kind % 2]], x, y0 + 0.58, top + 0.06, 0.32, rnd.randrange(999), 0.8)
                x += 0.52
            kind += 1
        y0 += 0.5
    nx, ny = (max(1, round((q - p - 0.7) / 0.98)) for p, q in ((x0, x1), (y0, y1)))
    for i in range(nx):
        for j in range(ny):
            x = x0 + 0.35 + (i + 0.5) * (x1 - x0 - 0.7) / nx + rnd.uniform(-0.10, 0.10)
            y = y0 + 0.35 + (j + 0.5) * (y1 - y0 - 0.7) / ny + rnd.uniform(-0.08, 0.08)
            if all((x - t[0]) ** 2 + (y - t[1]) ** 2 > 0.36 for t in trees):
                s.bush(x, y, rnd.uniform(0.50, 0.64), rnd.uniform(*h))
    for t in trees:
        s.tree(*t)


# ---- 歩道に置く物（term_a.py の PLAN_* が名前で呼ぶ） ----
def bed(s, x0, x1, seed, trees=(), flowers=False):
    shrubs(s, x0, x1, *BED, seed, [(x, sum(BED) / 2, h, r, n) for x, h, r, n in trees], flowers=flowers)


def tree(s, x, h, r, seed, y=-9.75):
    """舗装の中の木（四角い縁と土）。"""
    s.b(x - 0.95, x + 0.95, y - 0.95, y + 0.95, 0.0, 0.17, "tkerb", name="treekerb")
    s.b(x - 0.7, x + 0.7, y - 0.7, y + 0.7, 0.1, 0.2, "soil", name="treesoil")
    s.tree(x, y, h, r, seed)


def seat(s, x, y):
    """背もたれの無いベンチ。"""
    for d in (-0.21, 0.21):
        s.b(x - 1.2, x + 1.2, y + d - 0.18, y + d + 0.18, Z + 0.42, Z + 0.55, "wood", name="seat")
    for e in (-0.85, 0.85):
        s.b(x + e - 0.09, x + e + 0.09, y - 0.32, y + 0.32, Z, Z + 0.42, "iron", name="seatleg")


def bench(s, x, y, back=-1):
    """背もたれのあるベンチ。back = 背の側（-1 = 道の側。建物を向いて座る）。"""
    def bar(d0, d1, z0, z1, m, name, x0=-1.35, x1=1.35):
        s.b(x + x0, x + x1, *sorted((y + back * d0, y + back * d1)), Z + z0, Z + z1, m, name=name)
    bar(-0.30, 0.02, 0.42, 0.55, "wood", "seat")
    bar(0.06, 0.36, 0.42, 0.55, "wood", "seat")
    bar(0.38, 0.50, 0.64, 0.80, "wood", "seatback")
    bar(0.38, 0.50, 0.88, 1.05, "wood", "seatback")
    for e in (-1.05, 1.05):
        bar(-0.25, 0.36, 0.0, 0.42, "iron", "seatleg", e - 0.08, e + 0.08)
        bar(0.42, 0.52, 0.0, 1.0, "iron", "seatpost", e - 0.08, e + 0.08)
    if s.winter:
        bar(0.36, 0.52, 1.03, 1.13, "snow", "seatsnow")


def lamp(s, x, y, arms=((1, 0), (-1, 0))):
    s.lamp(x, y, Z, h=4.2, arms=arms)


def litter(s, x, y):
    """くず入れ。"""
    cyl("bin", x, y, Z + 0.45, 0.34, 0.90, "z", s.m["post"], verts=20, parent=s.P)
    cyl("bintop", x, y, Z + 0.94, 0.40, 0.10, "z", s.m["snow" if s.winter else "unit"], verts=20, parent=s.P)


def tub(s, x, y, w, seed):
    """コンクリートの鉢植え。"""
    s.b(x - w / 2, x + w / 2, y - 0.62, y + 0.62, 0.0, 0.66, "concrete", bevel=0.05, name="tub")
    s.b(x - w / 2 + 0.15, x + w / 2 - 0.15, y - 0.47, y + 0.47, 0.5, 0.69, "soil", name="tubsoil")
    n = max(1, round(w / 0.8))
    for i in range(n):
        F.foliage(s.P, s.m[f"leaf{(seed + i) % 2}"], x - w / 2 + 0.1 + (i + 0.5) * (w - 0.2) / n, y, 0.92, 0.50, seed + i, 0.85)


def bollard(s, x, y):
    """車止め。"""
    s.b(x - 0.15, x + 0.15, y - 0.15, y + 0.15, 0.0, 0.85, "post", name="bollard")
    s.b(x - 0.17, x + 0.17, y - 0.17, y + 0.17, 0.85, 1.0, "snow" if s.winter else "tframe", name="bollardcap")


def carts(s, x, y, n):
    """重ねて並べた手荷物の台車（x から +x へ n 台）と、両側の低い柵。"""
    p, x1 = 0.46, x + 0.46 * (n - 1)
    s.b(x - 0.45, x1 + 0.15, y - 0.30, y + 0.30, Z + 0.20, Z + 0.33, "unit", name="cartbed")
    for i in range(n):
        c = x + i * p
        s.b(c - 0.06, c + 0.06, y - 0.34, y + 0.34, Z + 0.30, Z + 0.88, "unit", name="cartback")
        s.b(c - 0.02, c + 0.14, y - 0.40, y + 0.40, Z + 0.88, Z + 1.02, "blue", name="carthandle")
        s.b(c - 0.30, c - 0.14, y - 0.32, y + 0.32, Z, Z + 0.18, "dark", name="cartwheel")
    for d in (-0.72, 0.72):
        s.b(x - 0.7, x1 + 0.5, y + d - 0.06, y + d + 0.06, Z + 0.52, Z + 0.66, "post", name="cartrail")
        for c in (x - 0.64, x1 + 0.44):
            s.b(c - 0.07, c + 0.07, y + d - 0.07, y + d + 0.07, 0.0, Z + 0.66, "post", name="cartpost")


def board(s, x, y):
    """案内板。文字は入れず、色の面だけ（地図のような区画）。"""
    for e in (-1.0, 1.0):
        s.b(x + e - 0.08, x + e + 0.08, y - 0.08, y + 0.08, 0.0, 2.35, "post", name="boardpost")
    s.b(x - 0.94, x + 0.94, y - 0.07, y + 0.07, 0.75, 2.25, "tframe", name="board")
    for side, p in (("-y", y - 0.07), ("+y", y + 0.07)):
        for a0, a1, z0, z1, m in ((-0.80, 0.80, 1.98, 2.14, "blue"), (-0.80, 0.10, 0.90, 1.86, "teal"), (0.24, 0.80, 1.42, 1.86, "unit"), (0.24, 0.80, 0.90, 1.28, "teal")):
            s.on(side, p, x + a0, x + a1, 0.0, 0.03, z0, z1, m, "boardface")
    s.b(x - 1.15, x + 1.15, y - 0.22, y + 0.22, 2.35, 2.47, "snow" if s.winter else "post", name="boardcap")
