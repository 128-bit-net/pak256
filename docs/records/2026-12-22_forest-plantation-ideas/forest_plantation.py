"""植林地（pak256_forest_plantation）の Blender のモデルの案 2 つ（#867）。MIT License。

tools/blender/run.py が読む形（CELL・ORIGIN_Y・VARIANTS・TILES・build）。描くのは同じフォルダの render_ideas.py。
敷地は 3x3 タイル（79.2m 四方）を 1 枚で描く。夏だけ。会社の色・夜の灯りは無い。座標は敷地の北の角が原点（部品は parts_forest.py）。

案 A（変種 a）: 今の絵の並びのまま。育った木・若木・苗の区画がそろった植林地。
案 B（変種 b）: 伐り出しの場面。育った木の手前を伐った跡（切り株・倒した木・枝の山）、丸太の積み場、積み込み機とトラック。
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import parts_forest as F  # noqa: E402
from parts_forest import SITE, Z0, Mesh, rgb, tint  # noqa: E402
from parts_industry import site  # noqa: E402

CELL = 768
ORIGIN_Y = 320
VARIANTS = ("a", "b")
TILES = (SITE / 2, SITE / 2, 3, 3)

SOIL = rgb(134, 112, 80)
LITTER = rgb(118, 88, 60)       # 針葉の積もった林の床
GRASS = rgb(112, 122, 68)
GRAVEL = rgb(164, 153, 131)
RUT = rgb(116, 100, 78)
TILTH = rgb(116, 92, 64)        # 耕した土
WOOD = rgb(140, 108, 76)


def base_ground(seed):
    g = F.Ground(SOIL, seed)
    g.patches(GRASS, 0.42, 0.66, 0.75, 0.16, seed + 3)
    g.patches(rgb(150, 130, 94), 0.55, 0.72, 0.5, 0.3, seed + 5)
    g.z += 0.05 * g.w2
    return g


def verge(rnd, n, x0, x1, y0, y1):
    return [(rnd.uniform(x0, x1), rnd.uniform(y0, y1)) for _ in range(n)]


def build_a(P, leaf, vc, gm):
    trees, grass = F.tree_set(leaf), F.tuft_set(leaf)
    old = F.rows(5.0, 5.0, 5, 5, 6.6, 11.0)
    young = F.rows(45.0, 4.5, 7, 7, 4.9, 6.0)
    seeds = F.rows(5.0, 46.6, 8, 7, 4.1, 2.7)
    front = F.rows(47.0, 68.0, 5, 2, 6.6, 9.0)

    g = base_ground(867)
    g.paint(g.rect(0.8, 35.2, 0.8, 35.2) * 0.92, LITTER)
    g.paint(g.rect(43.2, 77.6, 1.6, 36.0) * 0.8, GRASS)
    g.paint(g.rect(44.0, 77.0, 65.0, 78.4) * 0.85, LITTER)
    # 苗の区画: 草地に、列ごとの耕した帯（少し盛る）
    g.paint(g.rect(2.0, 36.0, 43.6, 74.4) * 0.8, rgb(124, 132, 74))
    for j in range(7):
        k = g.rect(2.6, 35.6, 46.6 + j * 4.1 - 0.95, 46.6 + j * 4.1 + 0.95, soft=0.45, wob=0.35)
        g.paint(k * 0.95, TILTH)
        g.z += 0.16 * k
    for x, y, _ in young:
        g.paint(g.disc(x, y, 1.0) * 0.8, TILTH)
    g.paint(g.rect(44.5, 76.0, 43.5, 64.0, soft=1.2, wob=1.6) * 0.75, rgb(148, 128, 96))   # 小屋と丸太の作業場
    for x0, x1, y0, y1 in ((60.0, 73.0, 45.6, 52.9), (60.0, 73.0, 56.6, 62.9)):
        g.patches(rgb(112, 80, 56), 0.36, 0.62, 0.8, 0.8, 91, g.rect(x0 - 1.0, x1 + 1.6, y0 - 0.8, y1 + 1.4, soft=1.2, wob=1.0))
    g.road([(-3, 39.0), (83, 39.0)], 2.5, GRAVEL, RUT, crown=GRASS)
    g.road([(39.0, 40.0), (39.0, 83)], 2.4, GRAVEL, RUT, crown=GRASS, fade=3.0)
    g.done(P, gm)

    F.plant(P, trees["old"], old, 11.0, 1, zf=g.height)
    F.plant(P, trees["young"], young, 6.0, 2, 0.2, zf=g.height)
    F.plant(P, trees["seed"], seeds, 2.4, 3, 0.12, zf=g.height)
    F.plant(P, trees["old"], front, 11.0, 4, zf=g.height)

    hm = F.hut(P, 46.0, 55.0, 45.0, 52.0)
    del hm
    M = Mesh()
    y1 = F.log_deck(M, 60.0, 73.0, 45.6, 7, 4, 0.52, 21)
    F.deck_stakes(M, (62.0, 71.0), 45.6, y1, 2.0, tint(WOOD, 0.8))
    y1 = F.log_deck(M, 60.0, 73.0, 56.6, 6, 2, 0.52, 22)
    F.deck_stakes(M, (62.0, 71.0), 56.6, y1, 1.5, tint(WOOD, 0.8))
    F.firewood(M, 47.0, 51.2, 55.2, Z0, 1.3)
    F.handcart(M, 50.5, 60.5, WOOD)
    F.rail_fence(M, [(2.2, 75.4), (35.4, 75.4), (35.4, 43.6)], WOOD)
    M.done("props", vc, P)

    rnd = random.Random(77)
    spots = (verge(rnd, 26, 1, 78, 35.6, 36.4) + verge(rnd, 22, 42, 78, 41.6, 42.6) + verge(rnd, 14, 35.9, 36.5, 44, 78)
             + verge(rnd, 14, 41.6, 42.6, 44, 78) + verge(rnd, 26, 44, 76, 4, 35) + verge(rnd, 10, 56, 59, 45, 63) + verge(rnd, 12, 45, 76, 76.4, 78)
             + verge(rnd, 10, 74.5, 77.5, 44, 66))
    F.tufts(P, grass, spots, 5, zf=g.height)


def build_b(P, leaf, vc, gm):
    trees, grass = F.tree_set(leaf), F.tuft_set(leaf)
    grid = [(i, j, 5.0 + i * 6.6, 5.0 + j * 6.6) for j in range(5) for i in range(5)]
    old = [(x, y, 11.0 * (1 - 0.08 * ((i + 2 * j) % 3))) for i, j, x, y in grid if i + j <= 4]
    cut = [(x, y) for i, j, x, y in grid if 4 < i + j < 8]      # 手前の角は集材の道
    young = F.rows(45.0, 4.5, 7, 7, 4.9, 6.0)
    seeds = F.rows(5.0, 46.6, 4, 7, 4.1, 2.7)
    front = [(75.2, 75.2, 9.0), (68.4, 75.8, 8.3), (75.8, 68.4, 8.6)]
    rnd = random.Random(31)
    cut += [(22.5, 45.5), (28.5, 46.5), (24.0, 52.5), (31.5, 53.0), (22.8, 59.5), (29.5, 60.5), (24.5, 67.0), (31.8, 67.5), (23.0, 74.0), (30.0, 74.5),
            (15.0, 28.2), (28.0, 17.2), (21.4, 22.6), (33.6, 12.6), (27.4, 57.0), (34.0, 63.2), (33.8, 72.0), (20.8, 55.6)]

    g = base_ground(868)
    g.paint(g.rect(0.8, 35.2, 0.8, 35.2) * 0.85, LITTER)
    g.paint(g.rect(43.2, 77.6, 1.6, 36.0) * 0.8, GRASS)
    g.paint(g.rect(1.6, 19.6, 43.6, 74.4) * 0.8, rgb(124, 132, 74))
    for j in range(7):
        k = g.rect(2.6, 19.2, 46.6 + j * 4.1 - 0.95, 46.6 + j * 4.1 + 0.95, soft=0.45, wob=0.35)
        g.paint(k * 0.95, TILTH)
        g.z += 0.16 * k
    g.paint(g.rect(20.6, 35.6, 43.0, 78.0, wob=1.6) * 0.7, rgb(142, 112, 76))
    g.paint(g.rect(42.0, 77.0, 43.0, 72.0, soft=1.4, wob=2.0) * 0.85, rgb(146, 122, 90))      # 積み場の踏み固めた土
    for x, y in cut:
        g.paint(g.disc(x + 0.4, y + 0.3, 1.2, 0.9, 1.1) * 0.42, rgb(172, 140, 98))     # おがくず
    skid = [(20.0, 26.5), (27.0, 28.5), (32.5, 33.0), (37.0, 39.5), (43.0, 47.0), (50.0, 54.0)]
    g.road(skid, 1.9, rgb(136, 112, 82), rgb(96, 76, 54), gauge=1.1, amt=0.55, deep=0.1, fade=5.0)
    for x0, x1, y0, y1 in ((58.0, 72.0, 53.0, 60.3), (54.0, 67.0, 64.6, 70.9), (52.6, 57.4, 43.9, 47.9)):
        g.patches(rgb(112, 80, 56), 0.36, 0.62, 0.8, 0.8, 91, g.rect(x0 - 1.0, x1 + 1.6, y0 - 0.8, y1 + 1.4, soft=1.2, wob=1.0))
    g.road([(-3, 39.0), (83, 39.0)], 2.5, GRAVEL, RUT, crown=GRASS)
    g.road([(39.0, 40.0), (39.0, 83)], 2.6, GRAVEL, RUT, fade=3.0)
    g.done(P, gm)

    F.plant(P, trees["old"], old, 11.0, 1, zf=g.height)
    F.plant(P, trees["young"], young, 6.0, 2, 0.2, zf=g.height)
    F.plant(P, trees["seed"], seeds, 2.4, 3, 0.12, zf=g.height)
    F.plant(P, trees["old"], front, 11.0, 4, zf=g.height)

    M = Mesh()
    for x, y in cut:
        F.stump(M, x, y, rnd.uniform(0.44, 0.56), rnd.uniform(0.42, 0.62), rnd, g.height(x, y))
    y1 = F.log_deck(M, 58.0, 72.0, 53.0, 7, 5, 0.52, 21)
    F.deck_stakes(M, (60.2, 69.8), 53.0, y1, 2.5, tint(WOOD, 0.8))
    y1 = F.log_deck(M, 54.0, 67.0, 64.6, 6, 3, 0.52, 22)
    F.deck_stakes(M, (56.0, 65.0), 64.6, y1, 1.9, tint(WOOD, 0.8))
    y1 = F.log_deck(M, 52.6, 57.4, 43.9, 5, 3, 0.40, 23)                      # 短く切った丸太
    F.deck_stakes(M, (53.6, 56.4), 43.9, y1, 1.5, tint(WOOD, 0.8))
    # 倒して枝を払った丸太（集める前）
    for a, b, r in (((22.0, 49.0, 0.55), (33.0, 49.6, 0.55), 0.36), ((22.5, 63.4, 0.55), (32.5, 64.6, 0.55), 0.34)):
        M.tube(a, b, r, r * 0.8, tint(F.BARK, 1.02), 12, F.CUT)
    M.done("props", vc, P)
    F.fallen_tree(P, leaf, 31.0, 23.2, math.radians(197), 41)
    F.fallen_tree(P, leaf, 13.6, 34.2, math.radians(191), 42, 9.5)
    F.brush("brush1", P, leaf, 33.4, 57.0, 1.9, 1.7, 1.1, 51)
    F.brush("brush2", P, leaf, 26.6, 71.0, 2.8, 1.8, 1.3, 52)
    F.brush("brush3", P, leaf, 46.0, 73.6, 2.4, 1.9, 1.2, 53)
    F.hut(P, 62.0, 70.6, 43.6, 50.0, porch=1.6)

    mc = F.machine_mats(P)
    F.log_truck(P, 39.2, 61.0, math.pi / 2, mc, vc, rows_=2)
    F.loader(P, 49.0, 58.6, math.pi - 0.05, mc, vc, reach=8.0, tip=3.9, track=math.pi / 2, log_ang=math.pi / 2 + 0.05)

    spots = (verge(rnd, 24, 1, 78, 35.6, 36.4) + verge(rnd, 16, 44, 78, 41.6, 42.6) + verge(rnd, 26, 44, 76, 4, 35) + verge(rnd, 26, 21, 36, 44, 78)
             + verge(rnd, 10, 43, 66, 76, 78) + verge(rnd, 10, 74.5, 77.5, 44, 66) + verge(rnd, 10, 18, 35, 14, 35))
    F.tufts(P, grass, spots, 5, zf=g.height)


def build(variant):
    P = site("forest", SITE / 2, SITE / 2)
    leaf = F.vc_mat("leaf", vary=0.10, warm=0.07, rough=0.85, spec=0.15)
    vc = F.vc_mat("vcol", rough=0.88, spec=0.14, noise=(5.0, 0.10), P=P)
    gm = F.vc_mat("ground", rough=0.96, spec=0.08, noise=(3.0, 0.08), bump=(9.0, 0.35), P=P)
    {"a": build_a, "b": build_b}[variant](P, leaf, vc, gm)
