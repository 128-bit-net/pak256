"""崖の縁の柵（Fence の 6 枚）のモデル。MIT License。

tools/blender/run.py が読む（決まりは docs/blender-art.md の「モデルの決まり」）。描くのは render_fence.py。
変種の名前は <種類>_<置く辺>。種類は natural（0〜2 番。木の柵）と built（3〜5 番。建物の升に出る、石の低い壁と鉄の手すり）、
置く辺は left（南西→北西）・back（北西→北東）・both（両方）。座標はゲームの座標（x = 東、y = 南、z = 上。m）。
"""
import random

from common import box, mat

VARIANTS = ("natural_left", "natural_back", "natural_both", "built_left", "built_back", "built_both")
TILE = 26.4                 # 升の 1 辺（m）
HALF = TILE / 2
# 柵は地面より先に描かれ（本体の grund_t::display_boden）、升の菱形の中に入った画素は地面の絵に隠れる。
# そのため、足元が升の辺に来るように、縁の外（画面の上の側）に置く（値は内側が正。m）
WOOD_IN = -0.45             # 木の柵: 柱の一番内側の面（0.45m）が辺
STONE_IN = -0.55            # 石の壁: 手前の面（0.70m + 石の出入り 0.03m）が辺の約 1px 内側（辺ちょうどだと、ゲームで壁の下に地面の色が 1px 出た）


def lin(*rgb):
    """画面の色（0〜255）→ Blender の線形の色。"""
    return tuple((v / 255 / 12.92) if v / 255 <= 0.04045 else ((v / 255 + 0.055) / 1.055) ** 2.4 for v in rgb)


def run(kind):
    """柵の置き方: (向き, 始め, 終わり) の並び。向き left は x が一定（南西→北西の辺）、back は y が一定（北西→北東の辺）。
    片方だけの柵は、隣の升の分まで続けて描いてから、升の列で切る（つなぎ目が隣の絵と画素で合う）。"""
    return {"left": [("left", -1, 2)], "back": [("back", -1, 2)], "both": [("left", 0, 2), ("back", 0, 2)]}[kind]


def place(side, inner, s0, s1, z0, z1, t0, t1, m, bevel=0.0, name="p"):
    """辺に沿った位置 s（升の角 0〜TILE）と、縁から内側への位置 t（m）で箱を置く。奥の辺だけ 0.02m 上げて、角で同じ面が重ならないようにする。"""
    if side == "back":
        z0, z1 = z0 + 0.02, z1 + 0.02
    a0, a1, b0, b1 = s0 - HALF, s1 - HALF, inner + t0 - HALF, inner + t1 - HALF
    if side == "left":
        return box(name, b0, b1, a0, a1, z0, z1, m, bevel=bevel)
    return box(name, a0, a1, b0, b1, z0, z1, m, bevel=bevel)


def grain(name, colour):
    """木目のある材（木目は長い辺に沿う。x と y のどちらに長くても同じ見え方になるよう、高さの向きだけ細かくする）。"""
    m = mat(name, lin(*colour), rough=0.85, spec=0.2, noise=(1.0, 0.22))
    nz = next(n for n in m.node_tree.nodes if n.type == "TEX_NOISE")
    tc = next(n for n in m.node_tree.nodes if n.type == "TEX_COORD")
    mp = m.node_tree.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (0.5, 0.5, 6.0)
    m.node_tree.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    m.node_tree.links.new(mp.outputs["Vector"], nz.inputs["Vector"])
    return m


def wood(kind):
    """木の柵。柱 6 本（4.4m おき）と、横板 2 段。"""
    boards = [grain(f"board{i}", c) for i, c in enumerate(((150, 112, 72), (136, 100, 64), (164, 126, 84)))]
    posts = [grain(f"fpost{i}", c) for i, c in enumerate(((122, 90, 58), (134, 100, 66)))]
    rnd = random.Random(931)
    n, bay = 6, TILE / 6
    jit = [[rnd.uniform(-0.07, 0.07) for _ in range(4)] for _ in range(n)]
    pick = [[rnd.randrange(3) for _ in range(2)] for _ in range(n)]
    for side, u0, u1 in run(kind):
        for k in range(u0 * n, u1 * n):
            i, s = k % n, (k + 0.5) * bay
            place(side, WOOD_IN, s - 0.21, s + 0.21, 0, 2.55 + jit[i][0], 0, 0.42, posts[i % 2], bevel=0.05)
            for lv, z in enumerate((0.75, 1.72)):
                dz = jit[i][1 + lv]
                b0 = WOOD_IN if kind == "both" and k == 0 else s           # 角の柱から始める
                place(side, WOOD_IN, b0, s + bay, z + dz, z + 0.46 + dz, 0.42, 0.58, boards[pick[i][lv]])
        if kind == "both" and side == "left":
            place(side, WOOD_IN, WOOD_IN, WOOD_IN + 0.45, 0, 2.6, 0, 0.45, posts[0], bevel=0.05)


def stone(kind):
    """石の低い壁（2 段と笠石）に、鉄の手すり。"""
    stones = [mat(f"stone{i}", lin(*c), rough=0.9, spec=0.2, noise=(1.6, 0.10), bump=(5, 0.4))
              for i, c in enumerate(((152, 146, 132), (134, 128, 116), (166, 160, 146), (144, 134, 118)))]
    cap = mat("cap", lin(178, 174, 162), rough=0.85, spec=0.2, noise=(1.2, 0.06))
    gap = mat("gap", lin(84, 80, 72), rough=1)
    iron = mat("iron", lin(50, 56, 60), rough=0.5, metal=0.0)
    rnd = random.Random(17)
    rows = []
    for _ in range(2):                                # 升で一回りする石の並び
        n = 15
        w = [rnd.uniform(0.75, 1.3) for _ in range(n)]
        cut = [0.0]
        for v in w:
            cut.append(cut[-1] + v / sum(w) * TILE)
        shift = rnd.uniform(0, 1.5)
        rows.append([(a + shift, b + shift, rnd.randrange(4), rnd.uniform(-0.03, 0.03)) for a, b in zip(cut, cut[1:])])
    for side, u0, u1 in run(kind):
        corner = kind == "both"
        lo = STONE_IN if corner else -TILE
        place(side, STONE_IN, lo, u1 * TILE, 0, 1.2, 0.06, 0.60, gap)
        for r, row in enumerate(rows):
            for t in range(u0 - 1, u1):
                for a, b, c, e in row:
                    a_, b_ = max(a + t * TILE + 0.05, lo), b + t * TILE - 0.05
                    if b_ - a_ > 0.25:
                        place(side, STONE_IN, a_, b_, 0.02 + r * 0.62, 0.58 + r * 0.62, 0.0, 0.70 + e, stones[c], bevel=0.05)
        for t in range(u0 * 8, u1 * 8):               # 笠石は 3.3m ずつ
            a, b = t * 3.3 + 0.04, (t + 1) * 3.3 - 0.04
            if corner and t == 0:
                a = STONE_IN - 0.08                   # 角の笠石は外の面まで伸ばす
            place(side, STONE_IN, max(a, STONE_IN - 0.08) if corner else a, b, 1.22, 1.44, -0.08, 0.80, cap, bevel=0.03)
        for k in range(u0 * 6, u1 * 6):
            s = (k + 0.5) * 4.4
            place(side, STONE_IN, s - 0.15, s + 0.15, 1.44, 2.62, 0.2, 0.5, iron)
        place(side, STONE_IN, lo + 0.2, u1 * TILE, 2.55, 2.83, 0.17, 0.53, iron)
        place(side, STONE_IN, lo + 0.2, u1 * TILE, 1.92, 2.12, 0.25, 0.45, iron)


def build(variant):
    kind, edge = variant.split("_")
    {"natural": wood, "built": stone}[kind](edge)
