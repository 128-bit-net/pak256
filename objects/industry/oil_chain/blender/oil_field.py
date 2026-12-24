"""油田の案 A（2x2 タイル。#1073）の Blender モデル。MIT License。

tools/blender/run.py が読む（docs/blender-art.md の「モデルの決まり」）。描くのは render_ideas.py。
変種: summer・winter（コマ 0）と、首振りのコマ <季節>_p1〜p7（1 往復 8 コマ）と、動く部品の無い <季節>_base。
影は動かさない: どの変種も、コマ 0 の動く部品の影だけを落とし、動く部品そのものは影を落とさない。
首を振るポンプ 3 基（どれも 1 つのタイルの中に収め、コマ送りの部品がタイルをまたがないようにする）、奥に貯蔵タンク 3 基と防油堤、
油と水とガスを分ける槽、詰所、積み込みのタンクローリー、低い台に載せた配管。
"""
import os
import sys

import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import parts_oil as O  # noqa: E402
from parts_oil import F, Z0  # noqa: E402
from parts_industry import site  # noqa: E402

CELL = 512
ORIGIN_Y = 256
S = 52.8
VARIANTS = tuple(f"{s}{p}" for s in ("summer", "winter") for p in ("", "_base", *(f"_p{i}" for i in range(1, O.FRAMES))))
TILES = (S / 2, S / 2, 2, 2)

PUMPS = ((12.2, 31.6, 0, 0.10), (12.2, 45.2, 0, 0.62), (38.4, 31.6, 0, 0.36))    # 支柱の足元 x・y、向き、始めの位相（ばらばらに動く）


def build(variant):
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
    moving, shadow, unused = O.Kit(P, m, "ofmv"), O.Kit(P, m, "ofsh"), O.Kit(P, m, "ofno")     # unused は flush しない
    for x, y, rot, ph in PUMPS:
        O.pumpjack(k, x, y, rot, ((ph + (step or 0)) % 1.0), mk=unused if step is None else moving)
        O.pumpjack(unused, x, y, rot, ph, mk=shadow)
        O.lamp(k, x - 6.2, y + 1.5, Z0 + 3.4)
        k.box("frame", x - 6.27, x - 6.13, y + 1.43, y + 1.57, Z0, Z0 + 3.32)
    battery(k)
    treaters(k)
    hut(k)
    piping(k)
    stores(k)
    O.lorry(k, P, m, 41.2, 44.9, (1, 0), cab="lorry2")
    loading(k)
    for i, (x, y, h, r) in enumerate(((3.0, 22.8, 5.6, 1.7), (2.6, 3.0, 6.4, 1.9), (50.4, 50.3, 4.6, 1.4), (6.4, 2.6, 4.8, 1.5))):
        F.tree(k, P, m, x, y, h, r, 21 + i)
    k.flush()
    moving.flush()
    shadow.flush()
    for o in bpy.data.objects:
        if o.name.startswith("ofmv_"):
            o.visible_shadow = False
        elif o.name.startswith("ofsh_"):
            o.visible_camera = False
    return P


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
