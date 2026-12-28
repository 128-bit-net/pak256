"""植林地（pak256_forest_plantation）の Blender のモデル（#883）。MIT License。

夏（変種 summer）と雪（winter）。3x3 タイル（79.2m 四方）の敷地を 1 枚で描き、tools/blender/cells.py でタイルごとのセルに切る。
選ばれた案 B（伐り出しの場面。docs/records/2026-12-22_forest-plantation-ideas.md）: 奥に育った木、右奥に若木、左手前に苗と
伐った跡（切り株・倒した木・枝の山）、右手前に丸太の積み場・積み込み機・丸太を積むトラック・作業小屋。
部品は parts_forest.py。座標は敷地の北の角が原点。会社の色は無い。夜の灯り（tools/lights.py。#975）は作業小屋の窓だけで、林と積み場は暗い。
雪の変種は、形と場所を変えない（材質に雪を混ぜ、屋根・丸太の山・切り株に雪を足し、棟の笠を置かず、下草を半分にする）。
"""
import math
import os
import random
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import parts_forest as F  # noqa: E402
from parts_forest import SITE, Z0, Mesh, rgb, tint  # noqa: E402
from parts_industry import site, snow_mat  # noqa: E402

from parts_industry import split_layout, turn_site, turned_variants  # noqa: E402

CELL = 768
ORIGIN_Y = 320
VARIANTS = turned_variants(("summer", "winter"))   # 配置 1〜3 は末尾に _1〜_3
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


def arrange(P, mats, snow, layout=0):
    """敷地の全部を並べる。mats: 材質（leaf 立ち木・下草、lying 寝かせた木と枝の山、vc 丸太など、arm 積み込み機の腕、ground 地面）。
    snow: 屋根・丸太の山・切り株に載せる雪の材質（夏は None）。
    layout: 配置の番号（1〜3 のときだけ、小屋と積み込み機の裏の物を足す）"""
    leaf, lying, vc = mats["leaf"], mats["lying"], mats["vc"]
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
    if snow:
        # 土が透ける所: 車輪の跡、機械が動く積み場の踏み跡、木の根元、伐った跡の薄い所
        bare = 0.62 * g.tracks
        yard = g.rect(43.0, 57.0, 50.0, 66.0, soft=2.0, wob=2.0) * F.smooth(F.vnoise(g.x, g.y, 0.22, 97), 0.36, 0.72)
        bare = np.maximum(bare, 0.36 * yard)
        for x, y, _ in old + front:
            bare = np.maximum(bare, 0.5 * g.disc(x, y, 1.1, 0.8, 0.5))
        for x, y, _ in young:
            bare = np.maximum(bare, 0.4 * g.disc(x, y, 0.6, 0.5, 0.4))
        g.snow(bare)
    g.done(P, mats["ground"])

    F.plant(P, trees["old"], old, 11.0, 1, zf=g.height)
    F.plant(P, trees["young"], young, 6.0, 2, 0.2, zf=g.height)
    F.plant(P, trees["seed"], seeds, 2.4, 3, 0.12, zf=g.height)
    F.plant(P, trees["old"], front, 11.0, 4, zf=g.height)

    M, caps, decks, rs = Mesh(), Mesh(), ([], [], []), random.Random(883)
    for x, y in cut:
        r, h = rnd.uniform(0.44, 0.56), rnd.uniform(0.42, 0.62)
        F.stump(M, x, y, r, h, rnd, g.height(x, y))
        F.stump_snow(caps, x, y, r, g.height(x, y) + h, rs)
    y1 = F.log_deck(M, 58.0, 72.0, 53.0, 7, 5, 0.52, 21, tops=decks[0])
    F.deck_stakes(M, (60.2, 69.8), 53.0, y1, 2.5, tint(WOOD, 0.8))
    y1 = F.log_deck(M, 54.0, 67.0, 64.6, 6, 3, 0.52, 22, tops=decks[1])
    F.deck_stakes(M, (56.0, 65.0), 64.6, y1, 1.9, tint(WOOD, 0.8))
    y1 = F.log_deck(M, 52.6, 57.4, 43.9, 5, 3, 0.40, 23, tops=decks[2])                      # 短く切った丸太
    F.deck_stakes(M, (53.6, 56.4), 43.9, y1, 1.5, tint(WOOD, 0.8))
    # 倒して枝を払った丸太（集める前）
    for a, b, r in (((22.0, 49.0, 0.55), (33.0, 49.6, 0.47), 0.36), ((22.5, 63.4, 0.53), (32.5, 64.6, 0.45), 0.34)):
        M.tube(a, b, r, r * 0.8, tint(F.BARK, 1.02), 12, F.CUT)
    M.done("props", vc, P)
    if snow:
        caps.done("sn_stump", snow, P)
        for i, tops in enumerate(decks):
            F.log_snow(f"sn_deck{i}", tops, snow, P, seed=i + 1)
    F.fallen_tree(P, lying, 31.0, 23.2, math.radians(197), 41)
    F.fallen_tree(P, lying, 13.6, 34.2, math.radians(191), 42, 9.5)
    F.brush("brush1", P, lying, 33.4, 57.0, 1.9, 1.7, 1.1, 51)
    F.brush("brush2", P, lying, 26.6, 71.0, 2.8, 1.8, 1.3, 52)
    F.brush("brush3", P, lying, 46.0, 73.6, 2.4, 1.9, 1.2, 53)
    hm = F.hut(P, 62.0, 70.6, 43.6, 50.0, porch=1.6, snow=snow)

    mc = F.machine_mats(P)
    if snow:
        for key, amt in (("body", 0.95), ("cab", 0.95), ("steel", 0.75), ("dark", 0.75), ("track", 0.5)):
            F.snowy(mc[key], P, amt, bare=0.12)
    F.log_truck(P, 39.2, 61.0, math.pi / 2, mc, vc, rows_=2, snow=snow)
    F.loader(P, 49.0, 58.6, math.pi - 0.05, mc, mats["arm"], reach=8.0, tip=4.1, track=math.pi / 2, log_ang=math.pi / 2 + 0.05)
    if layout:
        hut_back(P, hm, vc, snow)
        loader_back(P, mc, snow)

    spots = (verge(rnd, 24, 1, 78, 35.6, 36.4) + verge(rnd, 16, 44, 78, 41.6, 42.6) + verge(rnd, 26, 44, 76, 4, 35) + verge(rnd, 26, 21, 36, 44, 78)
             + verge(rnd, 10, 43, 66, 76, 78) + verge(rnd, 10, 74.5, 77.5, 44, 66) + verge(rnd, 10, 18, 35, 14, 35))
    F.tufts(P, grass, spots[::2] if snow else spots, 5, zf=g.height)      # 冬は半分が雪に埋もれる


# ---------- 回した向き（配置 1〜3）だけで見える裏の面（#1431）。配置 0 では作らない ----------
def drum(P, x, y, m, band, snow, h=1.05, r=0.42):
    """ドラム缶・雨水の樽"""
    F.cyl("bdrum", x, y, Z0 + h / 2 - 0.05, r, h + 0.1, "z", m, verts=18, parent=P)
    for z in (0.3, 0.7):
        F.cyl("bband", x, y, Z0 + h * z, r + 0.03, 0.07, "z", band, verts=18, parent=P)
    if snow:
        F.cyl("bsnow", x, y, Z0 + h + 0.05, r - 0.04, 0.12, "z", snow, verts=18, parent=P)


def hut_back(P, m, vc, snow):
    """作業小屋の裏: -y に裏口・窓・薪の山・雨水の樽、-x の妻に窓と長い道具"""
    x0, x1, y0, yw, ze = 62.0, 70.6, 43.6, 48.4, 2.75
    ym = (y0 + yw) / 2
    F.lit_window(P, "warm", "-x", x0, ym, 1.35, 1.7, 1.0, 2, 1, m["frame"], m["g_lo"], m["g_hi"], m["frame"], inset=(0.12, 0.1, 0.12))
    F.lit_window(P, "warm", "-y", y0, 68.9, 1.2, 1.5, 0.95, 2, 1, m["frame"], m["g_lo"], m["g_hi"], m["frame"], inset=(0.12, 0.1, 0.12))
    for side, p, ends in (("-x", x0, (y0, yw)), ("-y", y0, (x0, x1))):       # 角の柱
        for i, a in enumerate(ends):
            F.wbox(P, side, p, a - (0.2 if i else 0.04), a + (0.04 if i else 0.2), -0.1, 0.05, 0.56, ze - 0.02, m["post"], name="bcorner")
    F.wbox(P, "-y", y0, 66.0, 67.24, -0.02, 0.15, 0.50, 2.2, m["frame"], name="bdf")
    F.wbox(P, "-y", y0, 66.12, 67.12, -0.02, 0.18, 0.48, 2.08, m["door"], name="bdoor")
    F.box("bstep", 65.8, 67.44, y0 - 0.75, y0 - 0.1, 0.05, 0.38, m["stone"], parent=P)
    # 薪の山（軒の下。木口が -y を向く）
    M, rnd = Mesh(), random.Random(1431)
    for lv in range(5):
        for i in range(10 - lv % 2):
            x, z = 62.65 + 0.3 * i + 0.15 * (lv % 2), Z0 + 0.22 + 0.26 * lv
            r = rnd.uniform(0.125, 0.15)
            M.tube((x, y0 - 0.95 + rnd.uniform(-0.04, 0.04), z), (x, y0 - 0.16, z), r, r, tint(F.BARK, rnd.uniform(0.85, 1.15)), 9, tint(F.CUT, rnd.uniform(0.85, 1.05)))
    for x in (62.4, 65.55):
        M.box(x - 0.07, x + 0.07, y0 - 0.9, y0 - 0.75, 0.05, 1.75, tint(WOOD, 0.8))
    # 妻の壁に掛けた鳶口・のこぎりの柄と、根元の丸太の腰掛け
    for y, z1 in ((44.25, 2.45), (44.6, 2.3)):
        M.bar((x0 - 0.30, y, 0.2), (x0 - 0.09, y, z1), 0.09, 0.09, tint(WOOD, 1.25))
    M.tube((x0 - 0.75, 45.2, Z0 + 0.3), (x0 - 0.75, 47.4, Z0 + 0.3), 0.3, 0.28, tint(F.BARK, 1.05), 12, F.CUT)
    M.done("bprops", vc, P)
    if snow:
        F.box("bwsnow", 62.5, 65.45, y0 - 0.93, y0 - 0.45, Z0 + 1.36, Z0 + 1.50, snow, bevel=0.05, parent=P)
    drum(P, 70.0, y0 - 0.62, m["post"], m["ridge"], snow, 1.0)


def loader_back(P, mc, snow):
    """積み込み機のそばの燃料: ドラム缶 3 本と受けの箱"""
    F.box("bpallet", 51.9, 54.3, 60.9, 62.4, 0.05, Z0 + 0.14, mc["track"], parent=P)
    for x, y, key in ((52.45, 61.9, "cab"), (53.45, 61.9, "cab"), (52.95, 61.3, "steel")):
        drum(P, x, y, mc[key], mc["dark"], snow, 1.15)


def build(variant):
    variant, layout = split_layout(variant)
    P = site("forest", SITE / 2, SITE / 2)
    winter = variant == "winter"

    def leaves(name):
        return F.vc_mat(name, vary=0.10, warm=0.07, rough=0.85, spec=0.15)

    def wood(name):
        return F.vc_mat(name, rough=0.88, spec=0.14, noise=(5.0, 0.10), P=P)
    m = {"leaf": leaves("leaf"), "vc": wood("vcol")}
    m["lying"], m["arm"] = (leaves("leaf_lying"), wood("vcol_arm")) if winter else (m["leaf"], m["vc"])
    if winter:
        m["ground"] = F.vc_mat("ground", rough=0.9, spec=0.2, noise=(3.8, 0.03), bump=(14.0, 0.12), P=P)       # snow_ground_mat と同じ値
        F.snowy(m["leaf"], P, 0.96, 0.24, 0.55, scale=0.9, bare=0.35, band=(0.36, 0.56), weight=(0.34, 0.70))
        F.snowy(m["lying"], P, 0.92, 0.20, 0.55, scale=1.3, bare=0.6, band=(0.40, 0.58), weight=(0.06, 0.30))   # 向きがばらばらなので、面の向きで載せる
        F.snowy(m["vc"], P, 0.92, 0.45, 0.80)
        F.snowy(m["arm"], P, 0.55, 0.70, 0.95)      # 動いている腕は薄い雪
    else:
        m["ground"] = F.vc_mat("ground", rough=0.96, spec=0.08, noise=(3.0, 0.08), bump=(9.0, 0.35), P=P)
    arrange(P, m, snow_mat(P, "fp_snow", drift=True) if winter else None, layout)
    turn_site(P, layout)
    return P
