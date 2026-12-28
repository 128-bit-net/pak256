"""油田（2x2 タイル。#1087。案 A は #1073）の Blender モデル。MIT License。

tools/blender/run.py が読む（docs/blender-art.md の「モデルの決まり」）。描くのは render_oil_field.py。
変種: summer・winter（コマ 0）と、首振りのコマ <季節>_p1〜p7（1 往復 8 コマ）と、動く部品の無い <季節>_base。
影は動かさない: どの変種も、コマ 0 の動く部品の影だけを落とし、動く部品そのものは影を落とさない。
首を振るポンプ 3 基（どれも 1 つのタイルの中に収め、コマ送りの部品がタイルをまたがないようにする）、奥に貯蔵タンク 3 基と防油堤、
油と水とガスを分ける槽、詰所、積み込みのタンクローリー、低い台に載せた配管。
4 向き（#1430）: 配置 1〜3 で見える -x と -y の面の作り込みは back_sides。配置 0 では置かない。
"""
import math
import os
import sys

import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import parts_oil as O  # noqa: E402
from parts_oil import F, Z0  # noqa: E402
from parts_industry import site, split_layout, turn_site, turned_variants  # noqa: E402

CELL = 512
ORIGIN_Y = 256
S = 52.8
VARIANTS = turned_variants((
    "summer", "summer_base", "summer_p1", "summer_p2", "summer_p3", "summer_p4", "summer_p5", "summer_p6", "summer_p7",
    "winter", "winter_base", "winter_p1", "winter_p2", "winter_p3", "winter_p4", "winter_p5", "winter_p6", "winter_p7",
))   # コマの数は parts_oil.FRAMES = 8 に合わせて字面で書く（FRAMES を変えたらここも直す）
TILES = (S / 2, S / 2, 2, 2)

PUMPS = ((12.2, 31.6, 0, 0.10), (12.2, 45.2, 0, 0.62), (38.4, 31.6, 0, 0.36))    # 支柱の足元 x・y、向き、始めの位相（ばらばらに動く）
# ポンプの作業灯の位置（支柱の足元から）。配置 1・3 は、画面で動く重りに重ならないよう、電動機の後ろへ離す（重なると motion.split が止める）
PUMP_LAMP = {0: (-6.2, 1.5), 1: (-7.3, -0.9), 2: (-6.2, 1.5), 3: (-7.3, -0.9)}


def build(variant):
    variant, layout = split_layout(variant)
    season, _, part = variant.partition("_")
    step = None if part == "base" else int(part[1:] or 0) / O.FRAMES
    P = site("oil_field", S / 2, S / 2)
    m = O.oil_mats(P)
    blobs = [(x + 4.3, y, 3.6, 3.0, 0.62) for x, y, _, _ in PUMPS] + [(x - 4, y, 4.4, 2.6, 0.42) for x, y, _, _ in PUMPS] + [(43, 45, 7, 4, 0.35), (22, 20, 16, 2.6, 0.3)]
    m["yard"] = F.ground("of_yard", (0.335, 0.275, 0.195), P, blobs=blobs, dirt=(0.085, 0.068, 0.050), noise_=(1.6, 0.10), big=0.10)
    m["lane"] = F.ground("of_lane", (0.415, 0.375, 0.305), P, blobs=[(47, 30, 3.4, 26, 0.28), (32, 38.4, 22, 2.4, 0.28)], dirt=(0.235, 0.200, 0.155), noise_=(2.6, 0.10), big=0.06)
    m["pad"] = F.ground("of_pad", (0.37, 0.355, 0.325), P, panel=(3.0, 3.0), var=0.05, joint=0.80)
    if season == "winter":
        O.winter(P, m, ("yard", "pad"))
    k = O.Kit(P, m, "of")
    ground(k)
    moving, unused = O.Kit(P, m, "ofmv"), O.Kit(P, m, "ofno")     # unused は flush しない
    for x, y, rot, ph in PUMPS:
        O.pumpjack(k, x, y, rot, ((ph + (step or 0)) % 1.0), mk=unused if step is None else moving)
        lamp_post(k, x + PUMP_LAMP[layout][0], y + PUMP_LAMP[layout][1])
    battery(k)
    treaters(k)
    hut(k)
    piping(k)
    stores(k)
    if layout:                                 # 配置 0 では見えないので置かない（今の絵と画素まで同じにする）
        back_sides(k)
    O.lorry(k, P, m, 41.2, 44.9, (1, 0), cab="lorry2")
    loading(k)
    for i, (x, y, h, r) in enumerate(((3.0, 22.8, 5.6, 1.7), (2.6, 3.0, 6.4, 1.9), (50.4, 50.3, 4.6, 1.4), (6.4, 2.6, 4.8, 1.5))):
        F.tree(k, P, m, x, y, h, r, 21 + i)
    k.flush()
    moving.flush()
    for o in bpy.data.objects:
        if o.name.startswith("ofmv_"):   # 動く部品は影を落とさない（影が動くと地面の画素がコマごとに変わる。影だけの写しは、重なって黒くなる）
            o.visible_shadow = False
    return turn_site(P, layout)


def lamp_post(k, x, y, h=3.4):
    """作業灯の細い柱"""
    O.lamp(k, x, y, Z0 + h)
    k.box("frame", x - 0.07, x + 0.07, y - 0.07, y + 0.07, Z0, Z0 + h - 0.08)


def ground(k):
    k.box("yard", 0, S, 0, S, 0, Z0)
    # 砂利の作業道: 手前の右の辺から入り、ポンプの間を奥へ
    k.box("lane", 45.0, 50.0, 0.03, 36.38, 0.1, Z0 + 0.02)
    k.box("lane", 0.03, S - 0.03, 36.4, 40.6, 0.1, Z0 + 0.02)
    k.box("pad", 34.0, 48.6, 42.0, 48.0, 0.1, Z0 + 0.03)
    for i, (x, y, rx, ry) in enumerate(((3, 14, 3.4, 5.5), (2.5, 28, 3.0, 3.6), (25.4, 47.6, 4.2, 3.6), (25.6, 29.6, 2.8, 3.4), (51.6, 46, 1.6, 6.0), (3.0, 50.8, 5.0, 2.2), (22, 51.8, 8, 1.4), (43, 51.6, 7, 1.6), (6, 2.0, 7, 2.2), (31, 1.2, 8, 1.4))):
        O.patch(k, "grass", x, y, rx, ry, i + 1, z=0.010 + 0.004 * i, S=S)


def battery(k):
    """貯蔵タンク 3 基（円すい屋根）と防油堤。左の 1 基は背が高い"""
    O.dike(k, 5.6, 41.4, 5.0, 19.0)
    O.cone_tank(k, 12.6, 12.0, 4.9, 8.4, stair=(150, 60))
    O.cone_tank(k, 24.0, 12.0, 4.4, 6.6, body="rust", stair=None)
    O.cone_tank(k, 34.6, 12.0, 4.4, 6.6, stair=None)
    # 屋根をつなぐ通路（中のタンクと右のタンクは、左の階段から渡る）
    for a, b, z0, z1 in ((17.0, 19.9, Z0 + 8.3, Z0 + 6.75), (28.1, 30.5, Z0 + 6.7, Z0 + 6.7)):
        k.bar("deck", (a, 14.2, z0), (b, 14.2, z1), 0.9, 0.16)
        O.rail(k, [(a, 14.65, z0), (b, 14.65, z1)], gap=1.6)


def treaters(k):
    """分離槽（縦 2 本）と、加熱して水を分ける横の槽、小さな煙突"""
    k.box("concrete", 26.6, 41.2, 20.6, 26.6, Z0, Z0 + 0.25)
    for x, h in ((28.6, 5.4), (31.4, 4.6)):
        k.lathe("clad", (x, 22.6, Z0), ((0.75, 0.2), (0.75, 1.0), (0.95, 1.02), (0.95, h - 0.4), (0.7, h - 0.12), (0.0, h)), n=22)
        k.lathe("clad_seam", (x, 22.6, Z0), ((0.94, h * 0.5 - 0.09), (1.02, h * 0.5 - 0.07), (1.02, h * 0.5 + 0.07), (0.94, h * 0.5 + 0.09)), n=22)
        O.valve(k, x, 23.9, Z0 + 1.1, 0.14, 0.32)
        k.tube("pipe", ((x, 23.4, Z0 + 1.1), (x, 25.4, Z0 + 1.1), (x, 25.4, Z0 + 0.5)), 0.14)
    O.exchanger(k, 33.6, 40.6, 22.9, Z0 + 1.9, 1.15)
    k.lathe("clad_seam", (39.4, 22.9, Z0 + 2.9), ((0.34, 0.0), (0.34, 3.6), (0.52, 3.62), (0.52, 3.9), (0.0, 4.2)), n=16)
    k.tube("pipe_y", ((28.6, 22.6, Z0 + 5.3), (28.6, 22.6, Z0 + 5.9), (35.4, 22.6, Z0 + 5.9), (35.4, 22.6, Z0 + 2.9)), 0.14)


def hut(k):
    """詰所（波板の屋根、窓に灯り）"""
    x0, x1, y0, y1 = 20.0, 24.6, 22.4, 26.0
    O.shed(k, x0, x1, y0, y1, 2.9, 1.0)
    F.window(k, "+y", y1, x0 + 3.2, Z0 + 1.15, 1.5, 1.2, 2, 1, frame="sash_w")
    F.light_window(k, "+y", y1, x0 + 3.2, Z0 + 1.15, 1.5, 1.2, 1, "warm", frame="sash_w")
    F.window(k, "+x", x1, y0 + 1.9, Z0 + 1.15, 1.7, 1.2, 2, 1, frame="sash_w")
    F.light_window(k, "+x", x1, y0 + 1.9, Z0 + 1.15, 1.7, 1.2, 1, "warm_dim", frame="sash_w")
    k.wall("door", "+y", y1, x0 + 0.7, x0 + 1.7, 0, 0.1, Z0 + 0.3, Z0 + 2.4)
    k.wall("concrete", "+y", y1, x0 + 0.5, x0 + 1.9, 0, 0.8, Z0, Z0 + 0.3)


def buried(k, pts, r=0.17, mt="pipe"):
    """低い台の管。両の端は、曲がって地面へ入る（道の下をくぐる）"""
    O.sleeper_pipes(k, pts, r, mt)
    for (ax, ay), (bx, by) in ((pts[1], pts[0]), (pts[-2], pts[-1])):
        d = ((bx > ax) - (bx < ax), (by > ay) - (by < ay))
        k.tube(mt, ((bx - 0.05 * d[0], by - 0.05 * d[1], Z0 + 0.55), (bx + 0.45 * d[0], by + 0.45 * d[1], Z0 + 0.55), (bx + 0.45 * d[0], by + 0.45 * d[1], Z0 - 0.1)), r)


def piping(k):
    """井戸から分離槽へ、分離槽からタンクへ、タンクから積み込み場へ"""
    buried(k, ((16.5, 32.9), (16.5, 34.6), (26.0, 34.6), (26.0, 25.4), (28.0, 25.4)))
    buried(k, ((16.5, 46.5), (16.5, 48.8), (22.2, 48.8), (22.2, 41.6)))
    buried(k, ((24.8, 35.4), (24.8, 27.6), (25.4, 27.6)))
    buried(k, ((41.2, 30.2), (41.2, 28.0), (35.0, 28.0), (35.0, 25.0)))
    for y, mt in ((17.5, "pipe"), (18.05, "pipe_g")):
        k.tube(mt, ((7.4, y, Z0 + 0.6), (40.6, y, Z0 + 0.6)), 0.18)
    for x in (12.6, 24.0, 34.6):
        k.tube("pipe", ((x, 16.2, Z0 + 0.6), (x, 17.5, Z0 + 0.6)), 0.18)
        O.valve(k, x, 16.9, Z0 + 0.6, 0.18, 0.42)
    k.tube("pipe_g", ((39.6, 18.05, Z0 + 0.6), (39.6, 18.05, Z0 + 1.35), (39.6, 19.8, Z0 + 1.35), (39.6, 19.8, Z0 + 0.55), (43.9, 19.8, Z0 + 0.55)), 0.18)   # 堤をまたぐ
    buried(k, ((43.4, 19.8), (43.9, 19.8), (43.9, 35.6)), 0.18, "pipe_g")
    buried(k, ((31.8, 41.4), (31.8, 49.6), (39.4, 49.6), (39.4, 49.0)), 0.18, "pipe_g")


def stores(k):
    """掘った管の束（受け木の上）と、油の缶"""
    for x in (25.4, 29.6):
        k.box("post", x - 0.15, x + 0.15, 43.6, 46.6, Z0, Z0 + 0.3)
    for lv, n in ((0, 8), (1, 7), (2, 6)):
        for i in range(n):
            k.lathe("pipe" if (i + lv) % 3 else "rust", (23.6 + 0.15 * ((i * 7 + lv) % 3), 43.9 + 0.17 * lv + 0.34 * i, Z0 + 0.47 + 0.295 * lv), ((0.09, 0.0), (0.17, 0.0), (0.17, 7.4), (0.0, 7.4)), axis="x", n=10)
    for i, (x, y) in enumerate(((19.0, 24.0), (19.0, 24.8), (18.2, 24.4), (19.0, 25.6), (18.2, 25.2))):
        mt = ("lorry2", "pipe_r", "lorry2", "pump_hi", "pipe_r")[i]
        k.lathe(mt, (x, y, Z0), ((0.33, 0.0), (0.33, 0.95), (0.27, 0.95), (0.27, 0.91), (0.0, 0.91)), n=16)


def loading(k):
    """積み込みの腕（道の脇の柱から、ローリーの上へ）"""
    for x in (39.0,):
        k.box("coping", x - 0.7, x + 0.7, 47.4, 48.8, Z0, Z0 + 0.4)
        k.tube("pipe", ((x, 48.1, Z0 + 0.3), (x, 48.1, Z0 + 4.3), (x, 45.2, Z0 + 4.3), (x, 45.2, Z0 + 3.2)), 0.16)
        k.tube("pipe_g", ((x + 0.7, 48.1, Z0 + 0.3), (x + 0.7, 48.1, Z0 + 2.4), (x, 48.1, Z0 + 2.4)), 0.14)
        O.valve(k, x + 0.7, 48.1, Z0 + 1.5, 0.15, 0.34)
        O.lamp(k, x, 47.7, Z0 + 4.52)
    k.box("frame", 34.6, 35.6, 48.0, 49.0, Z0, Z0 + 1.3)
    k.wall("guard", "+y", 49.0, 34.8, 35.4, 0, 0.06, Z0 + 0.6, Z0 + 1.1)


# ---------- 裏の面（配置 1〜3 で見える -x と -y。#1430） ----------
def back_sides(k):
    """配置 1〜3 で見える裏の面の物をまとめて置く。どの配置でも同じ形にする（配置 0 では陰に入る）。"""
    hut_back(k)
    tanks_back(k)
    treaters_back(k)
    transfer_yard(k)


def hut_back(k):
    """詰所の裏: -y に裏口・窓・室外機、-x の妻に窓・配電盤・換気口"""
    x0, y0 = 20.0, 22.4
    # 裏口（上がり段・ひさしの外の作業灯）
    k.wall("sash_w", "-y", y0, x0 + 1.30, x0 + 2.50, 0, 0.07, Z0 + 0.3, Z0 + 2.42)
    k.wall("door", "-y", y0, x0 + 1.42, x0 + 2.38, 0, 0.12, Z0 + 0.3, Z0 + 2.3)
    k.wall("glass_hi", "-y", y0, x0 + 1.66, x0 + 2.14, 0, 0.14, Z0 + 1.45, Z0 + 2.05)
    k.wall("concrete", "-y", y0, x0 + 1.2, x0 + 2.6, 0, 0.9, Z0, Z0 + 0.3)
    k.wall("frame", "-y", y0, x0 + 1.84, x0 + 1.96, 0, 0.52, Z0 + 2.5, Z0 + 2.6)
    O.lamp(k, x0 + 1.9, y0 - 0.5, Z0 + 2.42)
    for side, p, a in (("-y", y0, x0 + 3.5), ("-x", x0, y0 + 0.98)):
        F.window(k, side, p, a, Z0 + 1.15, 1.3, 1.2, 2, 1, frame="sash_w")
        F.light_window(k, side, p, a, Z0 + 1.15, 1.3, 1.2, 1, "warm" if side == "-y" else "warm_dim", frame="sash_w")
    # 室外機
    k.wall("tank", "-y", y0, x0 + 0.1, x0 + 1.05, 0.12, 0.62, Z0 + 0.15, Z0 + 1.15)
    k.lathe("wire", (x0 + 0.57, y0 - 0.66, Z0 + 0.65), ((0.0, 0.0), (0.36, 0.0), (0.36, 0.05), (0.0, 0.05)), axis="y", n=16)
    k.cap(x0 + 0.1, x0 + 1.05, y0 - 0.62, y0 - 0.12, Z0 + 1.15)
    # 配電盤と、軒へ上がる電線の管
    k.wall("steel", "-x", x0, y0 + 2.15, y0 + 2.85, 0, 0.28, Z0 + 0.95, Z0 + 2.0)
    k.wall("guard", "-x", x0, y0 + 2.36, y0 + 2.64, 0.28, 0.31, Z0 + 1.45, Z0 + 1.75)
    k.wall("pipe", "-x", x0, y0 + 2.43, y0 + 2.57, 0, 0.14, Z0 + 2.0, Z0 + 2.95)
    k.wall("steel", "-x", x0, y0 + 1.4, y0 + 2.2, 0, 0.07, Z0 + 2.72, Z0 + 3.2)


def polar(cx, cy, ang, r):
    return cx + r * math.cos(math.radians(ang)), cy + r * math.sin(math.radians(ang))


def cage_ladder(k, x, y, ang, r, h):
    """タンクの裏の、かごの付いたはしご（かごは屋根の縁より下で止める）"""
    O.ladder(k, x, y, ang, r, Z0 + 0.1, Z0 + h - 0.15)
    cx, cy = polar(x, y, ang, r + 0.2)
    z, top = Z0 + 2.4, Z0 + h - 0.75
    n = max(1, round((top - z) / 1.0))
    for i in range(n + 1):
        zi = z + (top - z) * i / n
        k.arc("guard", cx, cy, 0.50, 0.60, zi - 0.06, zi + 0.06, ang - 90, ang + 90, 30)
    for d in (-55, 0, 55):
        k.rbox("guard", cx, cy, ang + d, 0.60, 0.68, -0.05, 0.05, z, top)


def tanks_back(k):
    """タンクの裏: はしご・液面計の目盛り板・立ち上がりの管・人の入る穴と、3 基をつなぐ受け入れの管"""
    for (x, y, r, h), lad, gauge, riser, mt in (((12.6, 12.0, 4.9, 8.4), 246, 224, 202, "pipe_r"), ((24.0, 12.0, 4.4, 6.6), 214, 238, 252, "pipe"), ((34.6, 12.0, 4.4, 6.6), 262, 226, 200, "pipe_g")):
        cage_ladder(k, x, y, lad, r, h)
        # 液面計: 白い板と赤い目盛り
        k.rbox("cream", x, y, gauge, r + 0.06, r + 0.16, -0.26, 0.26, Z0 + 1.7, Z0 + h - 0.6)
        for i in range(int(h - 2.6)):
            k.rbox("valve", x, y, gauge, r + 0.16, r + 0.19, -0.26, 0.04, Z0 + 2.2 + i, Z0 + 2.42 + i)
        k.rbox("tank_seam", x, y, gauge, r - 0.1, r + 0.14, -0.5, 0.5, Z0 + 0.35, Z0 + 1.35)
        k.rbox("frame", x, y, gauge, r + 0.14, r + 0.20, -0.3, 0.3, Z0 + 0.55, Z0 + 1.15)
        # 立ち上がりの管（上の縁の下で胴へ入る）
        a, b = polar(x, y, riser, r + 0.45), polar(x, y, riser, r - 0.1)
        k.tube(mt, ((*a, Z0 + 0.1), (*a, Z0 + h - 1.1), (*b, Z0 + h - 1.1)), 0.18)
        for z in (Z0 + h * 0.3, Z0 + h * 0.62):
            k.rbox("frame", x, y, riser, r, r + 0.66, -0.24, 0.24, z - 0.08, z + 0.08)
    k.tube("pipe", ((8.6, 6.2, Z0 + 0.6), (32.6, 6.2, Z0 + 0.6)), 0.18)
    for x, y in ((12.6, 7.1), (24.0, 7.6), (32.5, 8.1)):
        k.tube("pipe", ((x, 6.2, Z0 + 0.6), (x, y + 0.1, Z0 + 0.6)), 0.18)
        O.valve(k, x, 6.7, Z0 + 0.6, 0.18, 0.42)


def treaters_back(k):
    """分離槽の裏: はしご・液面計・計器盤、横の槽の裏の送り出しポンプ"""
    O.ladder(k, 31.4, 22.6, 228, 0.95, Z0 + 0.3, Z0 + 3.9, w=0.5)
    k.rbox("cream", 28.6, 22.6, 228, 1.0, 1.16, -0.17, 0.17, Z0 + 1.4, Z0 + 3.6)
    for i in range(3):
        k.rbox("valve", 28.6, 22.6, 228, 1.16, 1.19, -0.17, 0.17, Z0 + 1.7 + 0.7 * i, Z0 + 1.9 + 0.7 * i)
    # 計器盤と作業灯
    k.box("steel", 28.9, 30.3, 20.75, 21.1, Z0 + 0.25, Z0 + 1.85)
    k.wall("cream", "-y", 20.75, 29.05, 30.15, 0, 0.04, Z0 + 1.1, Z0 + 1.7)
    for a in (29.33, 29.87):
        k.wall("wire", "-y", 20.75, a - 0.15, a + 0.15, 0.04, 0.07, Z0 + 1.25, Z0 + 1.55)
    k.cap(28.9, 30.3, 20.75, 21.1, Z0 + 1.85, t=0.1)
    lamp_post(k, 30.8, 20.95, 2.9)
    pump_set(k, 34.6, 21.2, Z0 + 0.25)
    k.tube("pipe_g", ((36.5, 21.2, Z0 + 0.8), (37.6, 21.2, Z0 + 0.8), (37.6, 22.2, Z0 + 0.8), (37.6, 22.2, Z0 + 1.3)), 0.15)


def pump_set(k, x, y, z):
    """送り出しのポンプ（x の向きに、電動機・覆い・渦巻きの胴）。長さ 2.0m"""
    k.box("frame", x, x + 2.0, y - 0.36, y + 0.36, z, z + 0.16)
    k.lathe("pump", (x + 0.05, y, z + 0.56), ((0.0, 0.0), (0.34, 0.03), (0.38, 0.1), (0.38, 0.88), (0.34, 0.95), (0.0, 0.98)), axis="x", n=16)
    k.box("guard", x + 1.03, x + 1.35, y - 0.2, y + 0.2, z + 0.16, z + 0.74)
    k.lathe("valve", (x + 1.35, y, z + 0.56), ((0.0, 0.0), (0.42, 0.02), (0.42, 0.42), (0.0, 0.46)), axis="x", n=16)


def transfer_yard(k):
    """防油堤の裏（-y と -x の外）: 移し替えのポンプ 2 台、堤をまたぐ階段、消火の箱、油の缶、薬液の角形の容器、作業灯"""
    k.box("concrete", 14.4, 20.2, 2.3, 4.5, Z0, Z0 + 0.22)
    for x in (14.8, 17.6):
        pump_set(k, x, 3.2, Z0 + 0.22)
        k.tube("pipe_g", ((x + 1.57, 3.2, Z0 + 0.9), (x + 1.57, 3.2, Z0 + 1.6), (x + 1.57, 6.2, Z0 + 1.6), (x + 1.57, 6.2, Z0 + 0.6)), 0.17)
        O.valve(k, x + 1.57, 4.2, Z0 + 1.6, 0.17, 0.4)
    # 堤をまたぐ階段と手すり
    for i, (a, b) in enumerate(((3.5, 3.95), (3.95, 4.4), (4.4, 6.0), (6.0, 6.45), (6.45, 6.9))):
        k.box("deck", 26.2, 27.3, a, b, Z0 if i != 2 else Z0 + 0.92, Z0 + (0.36, 0.72, 1.06, 0.72, 0.36)[i])
    for x in (26.27, 27.23):
        O.rail(k, [(x, 3.6, Z0 + 0.3), (x, 4.45, Z0 + 1.05), (x, 5.95, Z0 + 1.05)], h=0.95, gap=1.6)
    # 消火の箱（赤い箱に白い帯）
    k.box("valve", 28.0, 29.3, 3.7, 4.4, Z0 + 0.12, Z0 + 1.45)
    k.box("cream", 27.98, 29.32, 3.68, 4.42, Z0 + 0.72, Z0 + 0.92)
    k.box("wire", 28.1, 29.2, 3.8, 4.3, Z0, Z0 + 0.12)
    k.cap(28.0, 29.3, 3.7, 4.4, Z0 + 1.45)
    # 荷台の上の油の缶
    k.box("post", 7.3, 9.6, 3.0, 4.65, Z0, Z0 + 0.16)
    for i, (x, y) in enumerate(((7.7, 3.4), (8.45, 3.4), (9.2, 3.4), (7.7, 4.2), (8.45, 4.2))):
        k.lathe(("lorry2", "pipe_r", "lorry2", "pump_hi", "lorry2")[i], (x, y, Z0 + 0.16), ((0.35, 0.0), (0.35, 0.98), (0.29, 0.98), (0.29, 0.94), (0.0, 0.94)), n=16)
        k.disc(x, y, Z0 + 1.1, 0.33, t=0.09)
    # 薬液の角形の容器（白い箱に、かごの帯）
    for y in (6.0, 7.7):
        k.box("post", 3.1, 4.4, y, y + 1.3, Z0, Z0 + 0.18)
        k.box("ball", 3.16, 4.34, y + 0.06, y + 1.24, Z0 + 0.18, Z0 + 1.3)
        for z in (0.45, 0.95):
            k.box("frame", 3.1, 4.4, y, y + 1.3, Z0 + z, Z0 + z + 0.1)
        k.cap(3.1, 4.4, y, y + 1.3, Z0 + 1.3)
    for x, y in ((21.2, 4.4), (10.9, 4.4)):
        lamp_post(k, x, y)
