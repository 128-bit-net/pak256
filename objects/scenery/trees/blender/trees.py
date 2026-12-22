"""木 8 種の Blender のモデル（#896）。MIT License。tools/blender/run.py が読む。

変種の名前は <種>_<見た目>_<age>（zelkova_summer_4 など）。高さ・樹冠の幅・見た目の並びは ../draw_trees.py の SPECIES。
ケヤキ・スギ・ヤシは #884 の案 A（docs/records/2026-12-22_tree-ideas/tree_ideas.py）の形、ほかの 5 種は同じ作り（ヤシの葉と針葉樹の雪の色は、ゲームで見て案から変えた）。
- 広葉樹とカサマツ: 樹冠の楕円体の表面に葉の塊を並べ、葉の房で覆う。針葉樹: 枝 1 本ずつの房を段に並べる。ヤシ: 羽の形の葉。
- 秋・春は葉の色だけを替える。落葉樹の冬・雪は、葉の代わりに、夏の樹冠と同じ楕円体の中へ枝を広げる。
- 雪は、上を向く所の色を雪の色へ寄せる（冬は少なめ、雪は多め）。形は夏と同じ。
"""
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.dirname(HERE)]
from draw_trees import AGES, PX_H, PX_W, SPECIES  # noqa: E402
from parts_tree import THIN, Tree, leaf_mat, lerp, ramp, rgb, unit  # noqa: E402

CELL = 256
ORIGIN_Y = 192
VARIANTS = tuple(f"{s}_{look}_{a}" for s, v in SPECIES.items() for look in v["looks"] for a in range(AGES))
SEED = {"zelkova": 884, "cedar": 894, "palm": 904, "birch": 914, "pine": 924, "kapok": 934, "acacia": 944, "spruce": 954}

# 葉の色（暗・明・樹冠の奥の芯）。sRGB
LEAF = {
    "zelkova": {"summer": ((44, 84, 40), (110, 154, 68), (34, 56, 32)),
                "autumn": ((112, 56, 34), (190, 108, 54), (80, 46, 30)),
                "spring": ((78, 120, 50), (158, 196, 94), (58, 88, 40))},
    "birch": {"summer": ((62, 104, 46), (138, 176, 82), (48, 76, 38)),
              "autumn": ((156, 112, 32), (226, 186, 70), (112, 80, 30)),
              "spring": ((96, 138, 58), (176, 208, 110), (74, 104, 48))},
    "pine": {"summer": ((34, 72, 42), (92, 134, 68), (26, 48, 32))},
    "kapok": {"summer": ((26, 66, 38), (76, 122, 60), (20, 42, 28))},
    "acacia": {"summer": ((72, 90, 42), (142, 152, 78), (54, 62, 34))},
}
OTHER = {"zelkova": ((132, 92, 38), (206, 156, 70)), "birch": ((140, 116, 40), (208, 192, 88))}      # 秋: 塊ごとに混ぜる、もう 1 組の色（黄みの葉）
# 雪（量, 雪が載り始める上向きの度合い, 全部載る度合い）
SNOW = {
    "bare": {"winter": (0.62, 0.05, 0.75), "snow": (0.95, 0.05, 0.55)},
    "conifer": {"winter": (0.96, 0.0, 0.5), "snow": (0.96, 0.0, 0.5)},
    "leafy": {"snow": (0.90, 0.10, 0.75)},
}
# 針葉樹の雪の色（線形）: 光の側の枝・陰の側の枝。1 色だと、雪の地面より暗い灰色の木に見える。陰の側は緑と青みを残す
CONIFER_SNOW = (np.array((0.96, 0.98, 1.0)), np.array((0.40, 0.56, 0.53)))
# ヤシの葉の色（暗・明）。夏は熱帯の地面から浮く明るい黄緑
PALM_LEAF = {"summer": ((48, 112, 38), (114, 184, 66)), "snow": ((36, 88, 40), (104, 156, 68))}


def shell(T, n, centre, radii, low, jit=0.12):
    """楕円体の表面に、ほぼ等しい間隔で n 個の点を置く（low は下の端。-1 で全部）"""
    out = []
    off = T.rnd.uniform(0, 6.28)
    for i in range(n):
        z = 1 - (i + 0.5) * (1 - low) / n
        a = off + i * 2.399963
        h = math.sqrt(max(0.0, 1 - z * z))
        d = np.array((h * math.cos(a), h * math.sin(a), z)) + [T.rnd.uniform(-jit, jit) for _ in range(3)]
        out.append(centre + np.asarray(radii) * d)
    return out


def masses(T, k, points, lo, hi, squash):
    """葉の塊（中心・半径・明るさ）の並び"""
    out = []
    for p in points:
        s = T.rnd.uniform(lo, hi) * k
        out.append((p, (s, s, s * squash), T.rnd.uniform(0.93, 1.07)))
    return out


def other(species, look):
    return [rgb(*c) for c in OTHER[species]] if look == "autumn" else None


def leaf(species, look):
    p = LEAF[species]
    return [rgb(*c) for c in p.get(look, p["summer"])]


# ---------- ケヤキ: 低い所で分かれて扇に広がる枝と、丸い樹冠 ----------
def zelkova(T, k, look):
    bark = rgb(118, 96, 78)
    c = np.array((0, 0, 11.3)) * k
    R = np.array((4.9, 4.9, 4.4)) * k
    r = 0.52 * k + 0.10
    fork = np.array((0, 0, 4.6)) * k
    age = round(k * 5) - 1
    if look in ("winter", "snow"):
        T.limb([(0, 0, 0), (0.02 * k, 0, 2.2 * k), fork], r, r * 0.72, bark)
        n = (3, 5, 6, 7, 7)[age]
        prim = [np.array((0.52 * math.cos(a), 0.52 * math.sin(a), -0.10)) for a in [2 * math.pi * i / n + 0.35 for i in range(n)]] + [np.array((0.05, 0.05, 0.35))]
        T.twigs(c, R * (1.42, 1.42, 1.22), [fork - (0, 0, (0.8 - 0.25 * (i % 3)) * k) for i in range(n)] + [fork - (0, 0, 0.2 * k)], prim,
                (0, 6, 13, 18, 21)[age], (8, 13, 24, 34, 42)[age], max(THIN * 1.3, r * 0.44), bark, cap=1.15 if look == "snow" else 0.0)
        return r
    T.limb([(0, 0, 0), (0.02 * k, 0, 2.2 * k), fork, (0, 0, 9 * k)], r, r * 0.45, bark)
    for i in range(6):
        a = 2 * math.pi * i / 6 + 0.35
        e = c + R * (0.72 * math.cos(a), 0.72 * math.sin(a), -0.12)
        T.limb([fork - (0, 0, 0.8 * k), lerp(fork, e, 0.5) + (0, 0, 0.5 * k), e], r * 0.55, r * 0.22, bark, 7)
    dark, light, core = leaf("zelkova", look)
    n = (12, 18, 26, 34, 42)[age]
    m = []
    for p in shell(T, n, c, R, -0.72):
        s = T.rnd.uniform(1.45, 1.95) * k * (42 / n) ** 0.42
        m.append((p, (s, s, s * 0.78), T.rnd.uniform(0.93, 1.07)))
    T.blob(c, R * 0.8, core)
    T.foliage(m, max(0.50, 0.82 * k), 1.5, dark, light, soft=0.86, centre=c, whole=0.2, core=0.94, fill=0.7, depth=0.07, calm=True,
              other=other("zelkova", look))
    return r


# ---------- シラカバ: 白い幹がてっぺんまで通り、細長い樹冠 ----------
def birch(T, k, look):
    age = round(k * 5) - 1
    white, mark, twig = rgb(214, 210, 200), rgb(66, 60, 56), rgb(112, 92, 80)
    H = 14.0 * k
    c = np.array((0, 0, 8.7)) * k
    R = np.array((1.45, 1.45, 4.3)) * k
    r = 0.20 * k + 0.12
    bare = look in ("winter", "snow")
    top = H * (0.97 if bare else 0.80)
    # 幹: 細かい輪に分け、ところどころを黒い筋にする（画面で 1px 強の高さ）
    n = max(5, int(top / 0.22))
    path = [np.array((0.10 * k * math.sin(3.0 * i / n), 0.10 * k * math.sin(3.0 * i / n), top * i / n)) for i in range(n + 1)]
    step = max(4, int(1.15 / 0.22))
    mark_at = step // 2 + 1
    for i in range(n):
        z = i / n
        ra, rb = lerp(r, max(0.09, r * 0.35), z), lerp(r, max(0.09, r * 0.35), z + 1 / n)
        dark = i > 1 and z < 0.75 and i == mark_at
        if dark:
            mark_at = i + T.rnd.randint(step - 2, step + 3)
        T.limb([path[i], path[i + 1]], ra, rb, mark if dark else lerp(white, twig, max(0.0, z - 0.7) * 2.2), 8)
    if bare:
        m = (4, 6, 8, 10, 12)[age]
        start, prim = [], []
        for i in range(m):
            t = i / m
            a = i * 2.4 + 0.5
            w = 0.95 * math.sqrt(max(0.05, 1 - (1.5 * t - 0.62) ** 2))
            s = path[int(n * lerp(0.26, 0.80, t))]
            start.append(s)
            prim.append(np.array((w * math.cos(a), w * math.sin(a), (s[2] - c[2]) / R[2] + 0.62 - 0.2 * t)))
        T.twigs(c, R * (1.72, 1.72, 1.0), start, prim, 0, (3, 6, 12, 20, 30)[age], THIN, twig, cap=1.05 if look == "snow" else 0.0, lift=-0.02, droop=0.09, tip=0.10)
        return r
    dark, light, core = leaf("birch", look)
    m = (8, 13, 18, 24, 30)[age]
    pts = []
    for p in shell(T, m, c, R, -0.9, 0.10):
        q = (p[2] - c[2]) / R[2]
        p[:2] *= 1.0 - 0.30 * max(0.0, q)        # 上がすぼむ
        pts.append(p)
    T.blob(c, R * 0.82, core)
    T.foliage(masses(T, k * (30 / m) ** 0.42, pts, 0.75, 1.02, 1.15), max(0.44, 0.66 * k), 1.5, dark, light, soft=0.84, centre=c, whole=0.25, core=0.94, fill=0.7, depth=0.07,
              hang=0.7, calm=True, other=other("birch", look))
    return r


# ---------- カサマツ: 長い幹の先で枝が開き、平たい傘の樹冠 ----------
def pine(T, k, look):
    age = round(k * 5) - 1
    bark = rgb(142, 104, 80)
    r = 0.34 * k + 0.10
    lean = np.array((0.5, 0.5, 0)) * k            # 画面の右へ少し傾く
    c = np.array((0, 0, 13.4)) * k + lean
    R = np.array((4.0, 4.0, 1.15)) * k
    fork = np.array((0, 0, 9.2)) * k + lean * 0.7
    T.limb([(0, 0, 0), lean * 0.15 + (0, 0, 3.5 * k), lean * 0.45 + (0, 0, 6.6 * k), fork], r, r * 0.68, bark)
    for i in range(6):
        a = 2 * math.pi * i / 6 + 0.2
        e = c + R * (0.70 * math.cos(a), 0.70 * math.sin(a), -0.25)
        T.limb([fork - (0, 0, 0.4 * k), lerp(fork, e, 0.5) - (0, 0, 0.10 * k), e], r * 0.48, max(0.09, r * 0.24), bark, 7)
    dark, light, core = leaf("pine", look)
    n = (10, 15, 21, 27, 34)[age]
    T.blob(c, R * (0.88, 0.88, 0.62), core)
    pts = shell(T, n, c, R, -0.45, 0.10)
    T.foliage(masses(T, k * (34 / n) ** 0.42, pts, 1.0, 1.4, 0.60), max(0.46, 0.70 * k), 1.5, dark, light, soft=0.86, centre=c - (0, 0, 2.0 * k), whole=0.2, low=-0.55,
              core=0.94, fill=0.7, depth=0.07, hang=0.05, calm=True)
    return r


# ---------- パンヤ: 板根のある太い幹と、広く暗い樹冠 ----------
def kapok(T, k, look):
    age = round(k * 5) - 1
    bark = rgb(150, 136, 118)
    r = 0.62 * k + 0.10
    c = np.array((0, 0, 16.6)) * k
    R = np.array((4.5, 4.5, 3.3)) * k
    fork = np.array((0, 0, 11.6)) * k
    T.limb([(0, 0, 0), (0, 0, 0.9 * k), (0, 0, 3.0 * k), (0, 0, 7.5 * k), fork, (0, 0, 15 * k)], r, r * 0.52, bark, 11)
    for i in range(5 if age > 1 else 0):           # 板根（若木には無い）
        a = 2 * math.pi * i / 5 - math.pi / 4       # 1 枚をカメラへ向ける
        d = np.array((math.cos(a), math.sin(a), 0))
        T.limb([d * r * 1.35 + (0, 0, 0.05 * k), d * r * 1.05 + (0, 0, 0.9 * k), d * r * 0.55 + (0, 0, 2.6 * k)], r * 0.28, r * 0.28, bark, 7)
    for i in range(6):
        a = 2 * math.pi * i / 6 + 0.15
        e = c + R * (0.74 * math.cos(a), 0.74 * math.sin(a), -0.35)
        T.limb([fork - (0, 0, 0.6 * k), lerp(fork, e, 0.55) + (0, 0, 0.1 * k), e], r * 0.44, r * 0.18, bark, 7)
    dark, light, core = leaf("kapok", look)
    n = (11, 16, 23, 30, 37)[age]
    pts = []
    for p in shell(T, n, c, R, -0.62, 0.10):        # 高さを 3 段の方へ少し寄せて、水平に広がる枝の段に見せる
        q = (p[2] - c[2]) / R[2]
        p[2] = c[2] + R[2] * lerp(q, min((-0.45, 0.22, 0.85), key=lambda v: abs(v - q)), 0.45)
        pts.append(p)
    T.blob(c, R * (0.80, 0.80, 0.80), core)
    T.foliage(masses(T, k * (37 / n) ** 0.42, pts, 1.25, 2.0, 0.62), max(0.50, 0.80 * k), 1.5, dark, light, soft=0.86, centre=c, whole=0.15, core=0.94, fill=0.7, depth=0.07, hang=0.25, calm=True)
    return r * (1.3 if age > 1 else 1.0)


# ---------- アカシア: 低い所で分かれる幹と、薄く平たい樹冠 ----------
def acacia(T, k, look):
    age = round(k * 5) - 1
    bark = rgb(120, 98, 76)
    r = 0.24 * k + 0.11
    lean = np.array((-0.25, -0.25, 0)) * k
    c = np.array((0, 0, 6.75)) * k + lean
    R = np.array((4.15, 4.15, 0.62)) * k
    fork = np.array((0, 0, 1.7)) * k

    def oval(d):
        """樹冠を、画面の奥行き（X − Y）の向きに 0.62 倍に縮める（円のままだと、手前の葉が低い幹を隠す）"""
        q = (d[0] - d[1]) * 0.19
        return c + (d[0] - q, d[1] + q, d[2])
    T.limb([(0, 0, 0), (0.02 * k, 0, 0.9 * k), fork], r, r * 0.85, bark)
    n = (3, 4, 5, 6, 6)[age]
    for i in range(n):
        a = 2 * math.pi * i / n + 0.55
        q = 0.60 if i % 2 else 0.74
        e = oval(R * (q * math.cos(a), q * math.sin(a), -0.3))
        T.limb([fork - (0, 0, 0.25 * k), lerp(fork, e, 0.45) + (0, 0, 0.45 * k), e], r * 0.62, max(0.10, r * 0.34), bark, 7)
    dark, light, core = leaf("acacia", look)
    m = (9, 14, 20, 28, 36)[age]
    pts = []
    off = T.rnd.uniform(0, 6.28)
    for i in range(m):                              # 円板に散らす（ところどころ 1 段高い）
        h = math.sqrt((i + 0.5) / m)
        a = off + i * 2.399963
        pts.append(oval(R * (h * math.cos(a), h * math.sin(a), 0.55 * (1 - h * h) + T.rnd.choice((-0.35, 0.0, 0.45)))))
    for i in range(5):
        T.blob(oval(R * (0.5 * math.cos(1.26 * i), 0.5 * math.sin(1.26 * i), -0.1)), R * (0.42, 0.42, 0.62), core)
    T.foliage(masses(T, k * (36 / m) ** 0.42, pts, 0.85, 1.20, 0.46), max(0.42, 0.58 * k), 1.6, dark, light, soft=0.84, centre=c - (0, 0, 2.5 * k), whole=0.25, low=-0.35,
              core=0.94, fill=0.7, depth=0.07, hang=0.0, calm=True)
    return r


# ---------- スギ・トウヒ: まっすぐな幹と、枝の房の段 ----------
def conifer(T, k, look, H0, r, zb, bark, ci, ct, prof, core, layers, most, width, rise, droop, tip_w):
    """core: 奥の暗い芯の半径（m）、zb: 枝の始まる高さ（H の倍率）、prof(s): 枝の長さ（s は 0 下〜1 上）、most: 一番下の段の枝の数、width: 房の幅の足し分"""
    H = H0 * k
    zb = H * zb
    edge = {"winter": 0.20, "snow": 0.62}.get(look, 0.12)
    T.limb([(0, 0, 0), (0, 0, H * 0.4), (0, 0, H * 0.85)], r, r * 0.3, bark)
    n = 10
    ring = [(math.cos(2 * math.pi * i / n) * core * k, math.sin(2 * math.pi * i / n) * core * k, zb + 0.3) for i in range(n)] + [(0, 0, H * 0.94)]
    T.add(ring, [(i, (i + 1) % n, n) for i in range(n)], [ci * 0.75] * (n + 1), up=[0.5] * (n + 1), load=[0.10] * (n + 1))
    for i in range(layers):
        s = i / layers
        z = zb + (H * 0.955 - zb) * s ** 0.97
        ln = prof(s) + 0.10 * k
        per = max(5, round(most * (0.5 + 0.5 * (1 - s))))
        off = T.rnd.uniform(0, 6.3)
        for j in range(per):
            g, q = T.rnd.uniform(0.9, 1.1), T.rnd.uniform(0.86, 1.10)
            full = 0.1 if look == "winter" and T.srnd.random() < 0.45 else 1.0      # 冬は、雪の少ない枝を混ぜて緑を残す
            phi = off + 2 * math.pi * (j + T.rnd.uniform(-0.18, 0.18)) / per
            T.white = lerp(*CONIFER_SNOW, ramp(math.cos(phi - math.pi / 4), -0.15, 0.65))      # 画面の右を向く枝ほど陰の色
            T.bough(phi, z + T.rnd.uniform(-0.2, 0.2) * H / layers, 0.05, ln * q,
                    2 * math.pi * ln * 0.62 / per + width * k, rise + 0.5 * s, droop, ci * g, ct * g, 4, 0.8, edge, full)
    T.white = CONIFER_SNOW[0]
    n = 7
    tip_w = max(tip_w, 0.20 / k) if k < 0.7 else tip_w            # 若木の梢が、縮めて途切れない太さ
    tip = [(math.cos(6.2832 * i / n) * tip_w * k, math.sin(6.2832 * i / n) * tip_w * k, H * 0.895) for i in range(n)] + [(0, 0, H)]
    T.add(tip, [(i, (i + 1) % n, n) for i in range(n)], [lerp(ci, ct, 0.7)] * n + [ct], up=[0.4] * (n + 1))
    return r


def cedar(T, k, look):
    def prof(s):         # 下がわずかにすぼむ細い円錐
        return 3.3 * k * ((1 - s) ** 0.72) * (0.86 + 0.14 * min(1.0, s / 0.12))
    return conifer(T, k, look, 24.0, 0.36 * k + 0.10, 0.13, rgb(134, 98, 72), rgb(28, 56, 38), rgb(76, 116, 68), prof, 1.5,
                   max(6, round(17 * k ** 0.6)), 10, 0.35, 0.12, 0.50, 0.34)


def spruce(T, k, look):
    def prof(s):         # 裾の広い、まっすぐな円錐
        return 2.4 * k * (1 - s) ** 0.90
    return conifer(T, k, look, 12.0, 0.20 * k + 0.12, 0.18, rgb(112, 86, 68), rgb(22, 50, 42), rgb(62, 104, 80), prof, 1.1,
                   max(6, round(15 * k ** 0.6)), 11, 0.18, 0.10, 0.34, 0.20)


# ---------- ヤシ: 曲がった細い幹と、垂れる羽の形の葉 ----------
def palm(T, k, look):
    bark = rgb(150, 128, 98)
    H = 12.4 * k
    r = 0.26 * k + 0.09
    bend = np.array((0.75, 0.75)) * k       # 画面の右へ曲がる
    path = [(bend[0] * t ** 2, bend[1] * t ** 2, H * t) for t in [i / 14 for i in range(15)]]
    T.limb(path, r * 1.15, r * 0.75, bark)
    top = np.array(path[-1])

    def frond(a, ln, rise, droop, w, dark, light, g):
        """中の軸に沿って、左右に垂れる小葉"""
        d = np.array((math.cos(a), math.sin(a), 0))
        s = np.array((-math.sin(a), math.cos(a), 0))

        def P(t):
            return top + d * ln * (t * 1.02 - 0.10 * t * t) + np.array((0, 0, ln * (rise * t - droop * t * t)))
        n = 11
        mid = []
        for i in range(n + 1):
            t = i / n
            tan = unit(P(min(1, t + 0.02)) - P(max(0, t - 0.02)))
            mid.append((t, P(t), tan, unit(np.cross(tan, s)) if np.cross(tan, s)[2] > 0 else -unit(np.cross(tan, s))))
        up0 = np.array((0, 0, 1.0))
        for side in (-1, 1):
            for i in range(1, n):
                t, p, tan, up = mid[i]
                wl = w * (math.sin(math.pi * (0.10 + 0.84 * t)) ** 0.6)
                hw = ln / n * 0.46
                e = p + s * side * wl * 0.86 + tan * wl * 0.50 - up0 * wl * 0.42
                c0, c1 = lerp(dark, light, 0.3 + 0.4 * t) * g, lerp(dark, light, 0.6 + 0.4 * t) * g
                nn = unit(up + s * side * 0.45 + d * 0.35)
                T.card([p - tan * hw, e, p + tan * hw * 1.5], [(0, 1, 2)], [c0, c1, c0], [nn] * 3, load=[0.9, 0.25, 0.9])
            pts, cols, nrm, faces = [], [], [], []
            for i, (t, p, tan, up) in enumerate(mid):
                wl = w * (math.sin(math.pi * (0.06 + 0.92 * t)) ** 0.65) * 0.42
                pts += [p, p + s * side * wl * 0.9 - up0 * wl * 0.42 + tan * wl * 0.25]
                cols += [lerp(dark, light, 0.35 + 0.4 * t) * g, lerp(dark, light, 0.55 + 0.45 * t) * g]
                nrm += [unit(up + d * 0.3 + s * side * 0.12), unit(up + s * side * 0.5 + d * 0.3)]
                if i:
                    b = (i - 1) * 2
                    faces.append((b, b + 1, b + 3, b + 2))
            T.card(pts, faces, cols, nrm, load=[0.95, 0.6] * len(mid))
    dark, light = (rgb(*c) for c in PALM_LEAF[look])
    off = 0.2
    for n, ln, rise, droop, w, g in ((7, 4.0, 0.05, 0.62, 0.72, 0.80), (7, 4.3, 0.42, 0.66, 0.80, 0.95), (5, 3.9, 0.85, 0.72, 0.76, 1.06)):
        off += 0.42
        for i in range(n):
            a = off + 2 * math.pi * (i + T.rnd.uniform(-0.12, 0.12)) / n
            frond(a, ln * k * T.rnd.uniform(0.94, 1.04), rise, droop, max(w * k, 0.35), dark, light, g * T.rnd.uniform(0.97, 1.03))
    T.blob(top - (0, 0, 0.15 * k), (0.55 * k, 0.55 * k, 0.5 * k), rgb(92, 84, 48))
    return r * 1.15


MODEL = {"zelkova": zelkova, "cedar": cedar, "birch": birch, "pine": pine, "palm": palm, "kapok": kapok, "acacia": acacia, "spruce": spruce}


def build(variant):
    s, look, age = variant.split("_")
    spec = SPECIES[s]
    k = (int(age) + 1) / AGES
    kind = "conifer" if s in ("cedar", "spruce") else "bare" if spec["deciduous"] else "leafy"
    T = Tree(SEED[s], SNOW[kind].get(look))
    r = MODEL[s](T, k, look)
    T.fit(spec["height"] * k * PX_H, spec["width"] * k * PX_W, r, (1.6 if kind == "conifer" else 0.3, 0.6 + 0.2 * k))
    T.done(variant, leaf_mat())
