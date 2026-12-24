"""油田の案 B（3x3 タイル。#1073）の Blender モデル。MIT License。

tools/blender/run.py が読む（docs/blender-art.md の「モデルの決まり」）。描くのは render_ideas.py。変種は summer・winter。
木の掘削やぐら（高さ 25m）と動力の小屋・泥水の池を奥に、木の桶のタンクと鋼のタンク、首を振るポンプ 3 基、草の多い空き地。
登場年（pak128 の油田は 1828）に寄せて、木の物を増やした案。
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import parts_oil as O  # noqa: E402
from parts_oil import F, Z0  # noqa: E402
from parts_industry import site  # noqa: E402
import oil_field as A  # noqa: E402

CELL = 768
ORIGIN_Y = 320
S = 79.2
VARIANTS = ("summer", "winter")
TILES = (S / 2, S / 2, 3, 3)
PUMPS = ((12.4, 38.0, 0, 0.10), (38.8, 44.6, 0, 0.40), (12.4, 63.8, 0, 0.66))


def build(variant):
    P = site("oil_field_b", S / 2, S / 2)
    m = O.oil_mats(P)
    blobs = [(x + 4.3, y, 3.8, 3.0, 0.62) for x, y, _, _ in PUMPS] + [(x - 4, y, 4.6, 2.6, 0.42) for x, y, _, _ in PUMPS] + [(40, 14, 11, 10, 0.45), (66, 60, 9, 6, 0.35), (54, 14, 7, 7, 0.35)]
    m["yard"] = F.ground("ob_yard", (0.335, 0.275, 0.195), P, blobs=blobs, dirt=(0.085, 0.068, 0.050), noise_=(1.6, 0.10), big=0.10)
    m["lane"] = F.ground("ob_lane", (0.405, 0.360, 0.285), P, blobs=[(30, 53.4, 50, 2.2, 0.3), (53.5, 40, 2.4, 50, 0.3)], dirt=(0.235, 0.200, 0.155), noise_=(2.6, 0.10), big=0.06)
    m["pad"] = m["lane"]
    m["mud"] = O.bmat("ob_mud", (0.150, 0.125, 0.092), P, rough=0.22, spec=0.55, noise=(0.8, 0.10))
    if variant == "winter":
        O.winter(P, m, ("yard",))
    k = O.Kit(P, m, "ob")
    k.box("yard", 0, S, 0, S, 0, Z0)
    k.box("lane", 0.03, S - 0.03, 51.2, 55.6, 0.1, Z0 + 0.02)
    k.box("lane", 51.4, 55.6, 24.6, 51.18, 0.1, Z0 + 0.02)
    k.box("lane", 51.4, 55.6, 55.62, S - 0.03, 0.1, Z0 + 0.02)
    k.box("lane", 58.0, 74.0, 55.62, 66.0, 0.1, Z0 + 0.02)
    for i, (x, y, rx, ry) in enumerate(((4, 26, 5, 8), (3, 48, 3.4, 4), (26.5, 34, 5, 6), (28, 66, 7, 9), (44, 70, 6, 9), (12, 74.6, 13, 5), (5, 5, 6, 6), (22, 3, 8, 3.4), (73, 32, 6, 7),
                                        (76, 74, 4, 6), (64, 75, 8, 4), (30, 27, 7, 3), (60, 2.6, 9, 3), (45, 33, 5, 4), (76.6, 14, 2.6, 8))):
        O.patch(k, "grass", x, y, rx, ry, i + 11, z=0.009 + 0.0007 * i, S=S)
    drilling(k)
    # 木の桶のタンク 2 基と、鋼のタンク 2 基
    for x, y in ((9.6, 13.4), (19.4, 13.4)):
        O.stave_tank(k, x, y, 3.9, 5.2)
    k.tube("pipe", ((9.6, 17.0, Z0 + 0.6), (9.6, 19.4, Z0 + 0.6), (23.6, 19.4, Z0 + 0.6), (23.6, 23.0, Z0 + 0.6)), 0.17)
    k.tube("pipe", ((19.4, 17.0, Z0 + 0.6), (19.4, 19.4, Z0 + 0.6)), 0.17)
    for x in (9.6, 19.4):
        O.valve(k, x, 18.3, Z0 + 0.6, 0.17, 0.42)
    O.dike(k, 59.0, 77.4, 36.0, 50.0, mt="yard" if variant == "winter" else "soil", h=0.8, t=0.9)
    O.cone_tank(k, 64.6, 43.0, 4.2, 6.6, stair=(150, 50), body="rust")
    O.cone_tank(k, 73.2, 43.0, 3.2, 6.6, stair=None, rings=2)
    for x, y, rot, ph in PUMPS:
        O.pumpjack(k, x, y, rot, ph, s=1.06)
        O.lamp(k, x - 6.6, y + 1.7, Z0 + 3.5)
        k.box("post", x - 6.68, x - 6.52, y + 1.62, y + 1.78, Z0, Z0 + 3.42)
    b = A.buried
    b(k, ((16.9, 39.4), (16.9, 41.6), (27.0, 41.6), (27.0, 22.6), (24.6, 22.6)))
    b(k, ((43.3, 46.0), (43.3, 48.6), (49.4, 48.6), (49.4, 47.4)))
    b(k, ((16.9, 65.2), (16.9, 67.6), (23.0, 67.6), (23.0, 56.8)))
    b(k, ((57.6, 47.0), (57.6, 53.0 - 2.6)))
    b(k, ((61.8, 48.8), (61.8, 50.8)))
    # 小屋・ローリー・管の束
    A_hut(k)
    O.lorry(k, P, m, 66.4, 60.2, (1, 0), cab="lorry")
    k.box("coping", 65.4, 66.8, 63.4, 64.8, Z0, Z0 + 0.4)
    k.tube("pipe", ((66.1, 64.1, Z0 + 0.3), (66.1, 64.1, Z0 + 4.3), (66.1, 60.5, Z0 + 4.3), (66.1, 60.5, Z0 + 3.2)), 0.16)
    O.lamp(k, 66.1, 63.7, Z0 + 4.52)
    for i, (x, y, h, r) in enumerate(((3.4, 3.4, 6.4, 1.9), (26.4, 3.0, 5.8, 1.8), (3.0, 29.2, 6.2, 1.9), (30.0, 71.4, 5.6, 1.8), (34.4, 74.4, 6.6, 2.1), (75.8, 30.4, 5.6, 1.7), (76.0, 75.8, 5.2, 1.6), (4.0, 75.6, 5.8, 1.8), (28.2, 35.2, 5.0, 1.6))):
        F.tree(k, P, m, x, y, h, r, 60 + i)
    k.flush()
    return P


def drilling(k):
    """やぐら・動力の小屋（低い煙突）・管の台・泥水の池"""
    O.derrick(k, 39.8, 13.6)
    O.shed(k, 47.0, 59.0, 9.4, 17.8, 4.4, 1.7, wall="crate")
    for i in range(16):
        a = 47.0 + 12.0 * i / 16
        k.wall("post", "+y", 17.8, a, a + 0.12, 0, 0.05, Z0 + 0.3, Z0 + 4.4)
    F.window(k, "+y", 17.8, 50.4, Z0 + 1.5, 1.8, 1.5, 2, 2, frame="sash_w")
    F.light_window(k, "+y", 17.8, 50.4, Z0 + 1.5, 1.8, 1.5, 2, "warm", frame="sash_w")
    F.window(k, "+y", 17.8, 56.4, Z0 + 1.5, 1.8, 1.5, 2, 2, frame="sash_w")
    F.plank_door(k, "+x", 59.0, 13.6, Z0, 3.0, 3.0, leaf="post", frame="trunk")
    k.lathe("rust", (55.6, 12.0, Z0 + 5.0), ((0.5, 0.0), (0.5, 5.2), (0.66, 5.3), (0.66, 5.7), (0.36, 5.7), (0.36, 5.3), (0.0, 5.3)), n=18)
    k.box("frame", 43.8, 47.0, 13.2, 14.0, Z0 + 2.4, Z0 + 3.0)
    O.lamp(k, 38.2, 17.90, Z0 + 4.55)
    O.lamp(k, 44.10, 11.6, Z0 + 4.55)
    for x in (36.6, 43.0):                # 管を引き上げる斜めの台
        k.bar("trunk", (x, 18.3, Z0 + 2.0), (x, 25.4, Z0 + 0.2), 0.3)
    for lv, n in ((0, 9), (1, 8), (2, 7)):
        for i in range(n):
            k.lathe("pipe" if (i + lv) % 3 else "rust", (35.4 + 0.15 * ((i * 7 + lv) % 3), 26.2 + 0.17 * lv + 0.34 * i, Z0 + 0.47 + 0.295 * lv), ((0.09, 0.0), (0.17, 0.0), (0.17, 8.8), (0.0, 8.8)), axis="x", n=10)
    for x in (37.0, 42.6):
        k.box("post", x - 0.15, x + 0.15, 25.9, 29.4, Z0, Z0 + 0.3)
    # 泥水の池（土の低い縁）
    k.box("mud", 27.8, 33.4, 8.4, 19.6, 0.1, Z0 + 0.10)
    O.dike(k, 27.0, 34.2, 7.6, 20.4, h=0.65, t=0.85, mt="yard")


def A_hut(k):
    x0, x1, y0, y1 = 31.0, 38.0, 58.6, 63.4
    O.shed(k, x0, x1, y0, y1, 3.0, 1.3, wall="wall_c", roof="rust")
    for a, lit in ((x0 + 1.5, None), (x1 - 1.5, "warm")):
        F.window(k, "+y", y1, a, Z0 + 1.2, 1.5, 1.3, 2, 1, frame="sash_w")
        if lit:
            F.light_window(k, "+y", y1, a, Z0 + 1.2, 1.5, 1.3, 1, lit, frame="sash_w")
    k.wall("door", "+y", y1, (x0 + x1) / 2 - 0.55, (x0 + x1) / 2 + 0.55, 0, 0.1, Z0 + 0.3, Z0 + 2.5)
    k.wall("concrete", "+y", y1, (x0 + x1) / 2 - 0.8, (x0 + x1) / 2 + 0.8, 0, 0.8, Z0, Z0 + 0.3)
    F.window(k, "+x", x1, (y0 + y1) / 2, Z0 + 1.2, 1.6, 1.3, 2, 1, frame="sash_w")
    for i, (x, y) in enumerate(((39.4, 62.6), (39.4, 61.8), (40.2, 62.2), (39.4, 61.0))):
        k.lathe(("pipe_r", "lorry2", "pump_hi", "lorry2")[i], (x, y, Z0), ((0.33, 0.0), (0.33, 0.95), (0.27, 0.95), (0.27, 0.91), (0.0, 0.91)), n=16)
