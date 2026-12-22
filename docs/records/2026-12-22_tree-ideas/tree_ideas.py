"""木 3 種（ケヤキ・スギ・ヤシ）の案 A・B のモデル（#884）。MIT License。tools/blender/run.py が読む。

変種の名前は <種>_<案>_<age>。案 A = 葉の房が見える作り、案 B = 塊を大きくまとめた作り。
高さと樹冠の幅は docs/trees.md の表の値（画面の px は 今の絵・検査と同じ 高さ 1m = 5.9px、横 1m = 6.9px）。
"""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from parts_tree import Tree, leaf_mat, lerp, rgb, unit  # noqa: E402

CELL = 256
ORIGIN_Y = 192
SPECIES = {"zelkova": (18.0, 13.0), "cedar": (24.0, 7.0), "palm": (14.0, 8.0)}
VARIANTS = tuple(f"{s}_{p}_{a}" for s in SPECIES for p in "ab" for a in range(5))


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


# ---------- ケヤキ: 低い所で分かれて扇に広がる枝と、丸い樹冠 ----------
def zelkova(T, plan, k):
    bark = rgb(118, 96, 78)
    c = np.array((0, 0, 11.3)) * k
    R = np.array((4.9, 4.9, 4.4)) * k
    r = 0.52 * k + 0.10
    fork = np.array((0, 0, 4.6)) * k
    T.limb([(0, 0, 0), (0.02 * k, 0, 2.2 * k), fork, (0, 0, 9 * k)], r, r * 0.45, bark)
    for i in range(6):
        a = 2 * math.pi * i / 6 + 0.35
        e = c + R * (0.72 * math.cos(a), 0.72 * math.sin(a), -0.12)
        T.limb([fork - (0, 0, 0.8 * k), lerp(fork, e, 0.5) + (0, 0, 0.5 * k), e], r * 0.55, r * 0.22, bark, 7)
    if plan == "a":
        dark, light = rgb(44, 84, 40), rgb(110, 154, 68)
        n = (12, 18, 26, 34, 42)[round(k * 5) - 1]
        m = []
        for p in shell(T, n, c, R, -0.72):
            s = T.rnd.uniform(1.45, 1.95) * k * (42 / n) ** 0.42
            m.append((p, (s, s, s * 0.78), T.rnd.uniform(0.93, 1.07)))
        T.blob(c, R * 0.8, rgb(34, 56, 32))
        T.foliage(m, max(0.50, 0.82 * k), 1.5, dark, light, soft=0.86, centre=c, whole=0.2, core=0.94, fill=0.7, depth=0.07, calm=True)
    else:
        dark, light = rgb(34, 72, 38), rgb(98, 144, 64)
        m = [(c - (0, 0, 0.3 * k), R * (0.74, 0.74, 0.80), 0.92)]
        for a, h, z, q in ((-45, 0.62, -0.20, 3.3), (30, 0.66, -0.24, 3.0), (105, 0.66, -0.16, 3.2), (180, 0.66, -0.20, 3.1), (250, 0.66, -0.28, 3.0), (150, 0.26, 0.52, 3.5), (-20, 0.42, 0.40, 3.0)):
            m.append((c + R * (h * math.cos(math.radians(a)), h * math.sin(math.radians(a)), z), np.array((q, q, q * 0.80)) * k, 1.0))
        T.foliage(m, max(0.46, 0.66 * k), 1.7, dark, light, soft=0.92, centre=c, whole=0.12, vary=0.07, hang=0.3, out=0.08, core=0.965, fill=0.9, depth=0.03, calm=True)
    return r


# ---------- スギ: まっすぐな幹と細い円錐 ----------
def cedar(T, plan, k):
    bark = rgb(134, 98, 72)
    H, r = 24.0 * k, 0.36 * k + 0.10
    zb = H * 0.13
    T.limb([(0, 0, 0), (0, 0, H * 0.4), (0, 0, H * 0.85)], r, r * 0.3, bark)
    prof = lambda s: 3.3 * k * ((1 - s) ** 0.72) * (0.86 + 0.14 * min(1.0, s / 0.12))   # noqa: E731  下がわずかにすぼむ細い円錐
    if plan == "a":
        ci, ct = rgb(28, 56, 38), rgb(76, 116, 68)
        n = 10
        ring = [(math.cos(2 * math.pi * i / n) * 1.5 * k, math.sin(2 * math.pi * i / n) * 1.5 * k, zb + 0.3) for i in range(n)] + [(0, 0, H * 0.94)]
        T.add(ring, [(i, (i + 1) % n, n) for i in range(n)], [ci * 0.75] * (n + 1))
        layers = max(6, round(17 * k ** 0.6))
        for i in range(layers):
            s = i / layers
            z = zb + (H * 0.955 - zb) * s ** 0.97
            ln = prof(s) + 0.10 * k
            per = max(5, round(10 * (0.5 + 0.5 * (1 - s))))
            off = T.rnd.uniform(0, 6.3)
            for j in range(per):
                g, q = T.rnd.uniform(0.9, 1.1), T.rnd.uniform(0.86, 1.10)
                T.bough(off + 2 * math.pi * (j + T.rnd.uniform(-0.18, 0.18)) / per, z + T.rnd.uniform(-0.2, 0.2) * H / layers, 0.05, ln * q,
                        2 * math.pi * ln * 0.62 / per + 0.35 * k, 0.12 + 0.5 * s, 0.50, ci * g, ct * g, 4, 0.8)
        n = 7
        tip = [(math.cos(6.2832 * i / n) * 0.34 * k, math.sin(6.2832 * i / n) * 0.34 * k, H * 0.895) for i in range(n)] + [(0, 0, H)]
        T.add(tip, [(i, (i + 1) % n, n) for i in range(n)], [lerp(ci, ct, 0.7)] * n + [ct])
    else:
        dark, light = rgb(32, 64, 42), rgb(78, 118, 68)
        m = []
        tiers = 7
        for i in range(tiers):
            s = i / tiers
            z = zb + 1.6 * k + (H * 0.90 - zb - 1.6 * k) * s
            rad = prof(s)
            cnt = 5 if i < 4 else 4 if i < 6 else 3
            for j in range(cnt):
                a = 2 * math.pi * (j + 0.5 * (i % 2)) / cnt + 0.4 + T.rnd.uniform(-0.15, 0.15)
                q = rad * 0.58
                m.append(((math.cos(a) * rad * 0.46, math.sin(a) * rad * 0.46, z + T.rnd.uniform(-0.3, 0.3) * k), (q, q, max(q * 1.15, 1.5 * k)), T.rnd.uniform(0.97, 1.03)))
        m.append(((0, 0, H * 0.92), (0.62 * k, 0.62 * k, 1.9 * k), 1.0))
        T.blob((0, 0, zb + (H * 0.8 - zb) / 2), (1.5 * k, 1.5 * k, (H * 0.8 - zb) / 2), dark * 0.7)
        T.foliage(m, max(0.46, 0.62 * k), 1.7, dark, light, soft=0.92, vary=0.07, hang=0.5, out=0.08, core=0.96, fill=0.8, depth=0.04, calm=True)
    return r


# ---------- ヤシ: 曲がった細い幹と、垂れる羽の形の葉 ----------
def palm(T, plan, k):
    bark = rgb(150, 128, 98)
    H = 12.4 * k
    r = 0.26 * k + 0.09
    bend = np.array((0.75, 0.75)) * k       # 画面の右へ曲がる
    path = [(bend[0] * t ** 2, bend[1] * t ** 2, H * t) for t in [i / 14 for i in range(15)]]
    T.limb(path, r * 1.15, r * 0.75, bark)
    top = np.array(path[-1])

    def frond(a, ln, rise, droop, w, dark, light, leaflets, g):
        """中の軸に沿って、左右に垂れる葉。leaflets が真なら 1 枚ずつの小葉、偽なら 1 枚の広い面（縁だけ切れ込む）"""
        d = np.array((math.cos(a), math.sin(a), 0))
        s = np.array((-math.sin(a), math.cos(a), 0))
        P = lambda t: top + d * ln * (t * 1.02 - 0.10 * t * t) + np.array((0, 0, ln * (rise * t - droop * t * t)))   # noqa: E731
        n = 11 if leaflets else 8
        mid = []
        for i in range(n + 1):
            t = i / n
            tan = unit(P(min(1, t + 0.02)) - P(max(0, t - 0.02)))
            mid.append((t, P(t), tan, unit(np.cross(tan, s)) if np.cross(tan, s)[2] > 0 else -unit(np.cross(tan, s))))
        up0 = np.array((0, 0, 1.0))
        for side in (-1, 1):
            if leaflets:
                for i in range(1, n):
                    t, p, tan, up = mid[i]
                    wl = w * (math.sin(math.pi * (0.10 + 0.84 * t)) ** 0.6)
                    hw = ln / n * 0.46
                    e = p + s * side * wl * 0.86 + tan * wl * 0.50 - up0 * wl * 0.42
                    c0, c1 = lerp(dark, light, 0.3 + 0.4 * t) * g, lerp(dark, light, 0.6 + 0.4 * t) * g
                    nn = unit(up + s * side * 0.45 + d * 0.35)
                    T.card([p - tan * hw, e, p + tan * hw * 1.5], [(0, 1, 2)], [c0, c1, c0], [nn] * 3)
            pts, cols, nrm, faces = [], [], [], []
            for i, (t, p, tan, up) in enumerate(mid):
                wl = w * (math.sin(math.pi * (0.06 + 0.92 * t)) ** 0.65) * (0.42 if leaflets else (1.0 if i % 2 else 0.80))
                pts += [p, p + s * side * wl * 0.9 - up0 * wl * 0.42 + tan * wl * 0.25]
                cols += [lerp(dark, light, 0.35 + 0.4 * t) * g, lerp(dark, light, 0.55 + 0.45 * t) * g]
                nrm += [unit(up + d * 0.3 + s * side * 0.12), unit(up + s * side * 0.5 + d * 0.3)]
                if i:
                    b = (i - 1) * 2
                    faces.append((b, b + 1, b + 3, b + 2))
            T.card(pts, faces, cols, nrm)
    if plan == "a":
        dark, light = rgb(36, 88, 40), rgb(104, 156, 68)
        rings = ((7, 4.0, 0.05, 0.62, 0.72, 0.80), (7, 4.3, 0.42, 0.66, 0.80, 0.95), (5, 3.9, 0.85, 0.72, 0.76, 1.06))
    else:
        dark, light = rgb(36, 84, 40), rgb(98, 148, 66)
        rings = ((8, 4.1, 0.02, 0.74, 0.98, 0.78), (7, 4.2, 0.55, 0.80, 1.02, 1.02))
    off = 0.2
    for n, ln, rise, droop, w, g in rings:
        off += 0.42
        for i in range(n):
            a = off + 2 * math.pi * (i + T.rnd.uniform(-0.12, 0.12)) / n
            frond(a, ln * k * T.rnd.uniform(0.94, 1.04), rise, droop, max(w * k, 0.35), dark, light, plan == "a", g * T.rnd.uniform(0.97, 1.03))
    T.blob(top - (0, 0, 0.15 * k), (0.55 * k, 0.55 * k, 0.5 * k), rgb(92, 84, 48))
    return r * 1.15


def build(variant):
    s, plan, age = variant.split("_")
    k = (int(age) + 1) / 5
    T = Tree(884 + "zcp".index(s[0]) * 10)
    r = {"zelkova": zelkova, "cedar": cedar, "palm": palm}[s](T, plan, k)
    h, w = SPECIES[s]
    T.fit(h * k * 5.9 + (1.6 if variant.startswith("cedar_a") else 0.3), w * k * 6.9 + 0.6 + 0.2 * k, r)     # 端の半透明を切る分だけ大きくする（スギの案 A は梢が細いので多め）
    T.done(variant, leaf_mat())
