"""再開発の塔（3×3 升。#1123）の Blender モデル。3 階建ての L 字の低層部の上に、事務所の塔と住宅の塔。足元の広場は手前。MIT License。

1990 年ごろの街の中心の建物: 生成りの石と赤い御影石の低層部、角の丸いガラスに石の軸を通した事務所の塔（11 階）、れんが色の板とバルコニーの住宅の塔（9 階＋引っ込んだ最上階）。
低層部の外の面は、店・ガラスの張り出し・石の門（吹き抜けの大窓と庇の入口）・旗を下げた石の壁・角の円い塔を並べ替えて作り、4 つの外の面のどれにも入口がある（facade の PLAN）。
塔は 512 のセルに入る 43.5m まで。部品と座標は parts_towers.py。変種は「<配置>_<季節>」。
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import parts_towers as S  # noqa: E402
from parts_towers import Z0, H, TILE, pane, pick, spread, storefront, walls, win  # noqa: E402

VARIANTS = S.VARIANTS
CELL, ORIGIN_Y = 768, 520
TILES = (1.5 * TILE, 1.5 * TILE, 3, 3)

U = 3 * TILE
P0, P1 = 3.4, 75.8           # 低層部の外の面
W1, N1, S1 = 30.6, 34.0, 64.0   # 西の翼の内の面・北の翼の内の面・西の翼の手前の面
FL = (5.2, 4.4, 4.2)         # 低層部の階の高さ
ZP = sum(FL) + Z0            # 低層部の屋上
FO, FR = 3.7, 3.15           # 事務所・住宅の階の高さ
DR, DI = 4.4, 3.0            # 角の円い塔の半径と、中心の角からの引き
DU = DI + math.sqrt(DR ** 2 - DI ** 2) + 0.05   # 円い塔が壁から離れる所（角からの長さ）
AR = 6.5                     # 吹き抜けの弧の半径
PY = 1.7                     # 吹き抜けの両脇の石の柱の幅

# 低層部の外の面の区切り: (種類, 幅の比, 種類ごとの値)。左から（外から見て）
PLAN = {
    "-x": (("shops", 11.0, 2), ("glass", 8.4), ("shops", 5.5, 1), ("gate", 8.8), ("flags", 6.4), ("shops", 5.5, 1), ("glass", 8.4)),
    "-y": (("shops", 11.0, 2), ("flags", 6.4), ("shops", 11.0, 2), ("gate", 8.8), ("glass", 8.4), ("shops", 11.0, 2), ("flags", 6.4), ("shops", 5.5, 1)),
    "+y": (("shops", 6.0, 1), ("glass", 8.4), ("shops", 6.0, 1)),
    "+x": (("shops", 5.4, 1), ("gate", 8.8), ("shops", 5.4, 1), ("flags", 4.8)),
    "in_x": (("shops", 5.4, 1), ("flags", 5.6), ("shops", 10.8, 2)),
    "in_y": (("shops", 5.4, 1), ("glass", 9.0), ("shops", 5.4, 1), ("flags", 5.6), ("shops", 5.4, 1)),
}
SIGNS = (("teal", "ivory"), ("ivory", "wine"), ("orange", "ivory"), ("navy", "yellow"), ("ivory", "green"), ("wine", "ivory"))
CLOTH = (("teal", "ivory"), ("wine", "wine"), ("orange", "ivory"), ("green", "green"), ("navy", "ivory"))


def build(variant):
    global TILES
    k, TILES = S.begin("twin_towers", 3, 3, variant, extra)
    k.box("paveB", 0.06, U - 0.06, 0.06, U - 0.06, 0, Z0)
    podium(k)
    office(k, 6.4, 23.6, 6.2, 24.4, 7)
    flats(k, 54.6, 73.4, 6.4, 24.6, 6)
    podium_roof(k)
    plaza(k)
    sides(k)
    k.flush()
    return k.P


def extra(m, add):
    for i, c in enumerate(((0.050, 0.120, 0.165), (0.066, 0.150, 0.200), (0.090, 0.190, 0.245), (0.125, 0.240, 0.300), (0.175, 0.305, 0.365), (0.245, 0.385, 0.440), (0.330, 0.470, 0.520))):
        add(f"s{i}", c, rough=0.10, spec=0.5)
    add("fin", (0.72, 0.73, 0.72), rough=0.5, spec=0.35)
    add("blind_l", (0.40, 0.46, 0.48), rough=0.7, spec=0.2)


# ---------- 低層部の外の面 ----------
def ground_shop(k, W, a, b, seed, door=False, cloth=None, sign=True):
    """1 階の 1 間: 赤い御影石の柱・店先・看板・布の庇"""
    for q in (a, b - 0.5):
        W.box("granite", q, q + 0.5, -0.02, 0.34, 0, FL[0] - 0.35)
    storefront(W, a + 0.5, b - 0.5, Z0 + 0.05, 3.95, "frame_d", max(2, round((b - a - 1.0) / 1.5)), ((a + b) / 2,) if door else (), seed=seed, door_w=2.2)
    if sign:
        base, band = SIGNS[pick(seed, 7) % len(SIGNS)]
        S.sign(W, a + 0.75, b - 0.75, 3.98, 4.72, base, band, 0.30)
    if cloth is not None:
        S.awning(W, a + 0.45, b - 0.45, 3.92, 1.25, 0.50, *CLOTH[cloth % len(CLOTH)], stripe=0.9)


def shops(k, W, a, b, seed, n=1):
    """店の上に、2 階は 3 枚割りの大きい窓、3 階は縦長の窓 4 つ。柱と赤い石の帯で 1 間ずつ区切る"""
    w = (b - a) / n
    for i in range(n):
        p, q = a + w * i, a + w * (i + 1)
        sd = seed * 7 + i
        ground_shop(k, W, p, q, sd, door=(seed + i) % 2 == 0, cloth=sd if (seed + i) % 3 != 1 else None)
        for u in (p, q - 0.5):
            W.box("lime", u, u + 0.5, -0.02, 0.28, FL[0] + 0.25, ZP - 1.1)
        c = (p + q) / 2
        win(W, c, 6.05, w - 1.7, 2.95, 3, "frame_d", "lime", "s1", "s3", light="warm" if pick(sd, 11) < 34 else None, bar=0.16)
        W.box("granite", p + 0.7, q - 0.7, -0.02, 0.10, 9.36, 9.82)
        for j, u in enumerate(spread(p + 0.62, q - 0.62, 4)):
            win(W, u, 10.35, (w - 1.24) / 4 - 0.52, 2.1, 1, "frame_d", None, "s1", "s3", light="warm_dim" if pick(sd, 12) < 26 and j % 3 != 1 else None, fw=0.08)


def glass(k, W, a, b, seed):
    """2・3 階を通したガラスの張り出し（下は続いた店先）"""
    n = 2
    for i in range(n):
        ground_shop(k, W, a + (b - a) * i / n, a + (b - a) * (i + 1) / n, seed * 7 + i, door=i == 0, sign=False)
    D, p, q, z0, z1 = 1.25, a + 0.45, b - 0.45, 5.62, 12.75
    W.box("frame_d", p, q, 0.0, D, z0 - 0.02, z1)
    W.box("fin", p - 0.14, q + 0.14, 0.0, D + 0.22, z0 - 0.42, z0)
    W.box("fin", p - 0.14, q + 0.14, 0.0, D + 0.22, z1, z1 + 0.36)
    W.cap(p - 0.14, q + 0.14, 0.3, D + 0.22, z1 + 0.36, 0.15)
    front, left, right = W.sub(p, q, D), S.Wall(k, W.at(p, 0.3), W.at(p, D - 0.012)), S.Wall(k, W.at(q, D - 0.012), W.at(q, 0.3))
    for u0, u1 in ((p - 0.18, p + 0.08), (q - 0.08, q + 0.18)):      # 出隅の枠
        W.box("fin", u0, u1, D - 0.2, D + 0.18, z0 - 0.01, z1 + 0.01)
    rows = 4
    for f, (X, m) in enumerate(((front, max(3, round((q - p) / 1.35))), (left, 1), (right, 1))):
        for i in range(m):
            u0, u1 = X.L * i / m + 0.08, X.L * (i + 1) / m - 0.08
            for r in range(rows):
                za, zb = z0 + (z1 - z0) * r / rows + 0.10, z0 + (z1 - z0) * (r + 1) / rows - 0.10
                t = min(5, 2 + r // 2 + pick(seed, i, r, f) % 2)
                pane(X, u0, u1, za, zb, 0.06, f"s{t}", f"s{t + 1}", light=("warm" if r < 2 else "warm_dim") if pick(seed, i // 2, r // 2, 4) < 52 else None)
        for i in range(m + 1):
            u = X.L * i / m
            X.box("fin", max(0, u - 0.08), min(X.L, u + 0.08), 0.0, 0.17, z0, z1)
        for r in range(1, rows):                         # 階の境は太く、間の桟は細く
            z, e = z0 + (z1 - z0) * r / rows, 0.16 if r == 2 else 0.09
            X.box("fin", 0, X.L, 0.0, 0.14, z - e, z + e)


def gate(k, W, a, b, seed):
    """石の門: 屋上より高い赤い御影石の額に、3 階分の半円の大窓。足元に庇と両開きの戸"""
    D, c, r, zs = 1.1, (a + b) / 2, (b - a) / 2 - 1.75, 9.7
    W.box("granite", a, b, -0.7, D, 0, ZP + 1.3)
    W.box("lime", a - 0.14, b + 0.14, -0.84, D + 0.14, ZP + 1.3, ZP + 1.62)
    W.cap(a - 0.14, b + 0.14, -0.84, D + 0.14, ZP + 1.62, 0.15)
    W.box("granite", c - r - 0.2, c + r + 0.2, -0.6, D - 0.02, ZP + 1.6, ZP + 2.35)
    W.box("lime", c - r - 0.34, c + r + 0.34, -0.74, D + 0.10, ZP + 2.35, ZP + 2.65)
    W.cap(c - r - 0.34, c + r + 0.34, -0.74, D + 0.10, ZP + 2.65, 0.15)
    for z in (5.0, 12.75):                               # 左右の柱に回る石の帯
        for q0, q1 in ((a - 0.02, c - r - 0.42), (c + r + 0.42, b + 0.02)):
            W.box("lime", q0, q1, D - 0.1, D + 0.08, z, z + 0.42)
    h = zs - Z0 + r
    W.prism("lime", H.arch_pts(c, Z0 + 0.02, 2 * r, h, 0.46, 16), D - 0.1, D + 0.12)
    W.prism("frame_d", H.arch_pts(c, Z0 + 0.03, 2 * r, h, 0.0, 16), D - 0.1, D + 0.15)
    W.prism("s3", H.arch_pts(c, 4.5, 2 * r, zs - 4.5 + r, -0.14, 16), D - 0.1, D + 0.17)
    n, m = 4, 6
    zt = zs + r
    for i in range(n):
        u0, u1 = c - r + 2 * r * i / n, c - r + 2 * r * (i + 1) / n
        e = max(abs(u0 - c), abs(u1 - c))
        for j in range(m):
            za, zb = 4.7 + (zt - 4.7) * j / m, 4.7 + (zt - 4.7) * (j + 1) / m
            lim = zs + math.sqrt(max(0.0, r * r - (e - 0.1) ** 2))
            if za + 1.0 < lim and pick(seed, i, j) < 84:
                W.box(k.lit("s4" if j > 2 else "s3", "entrance" if j < 3 else "warm"), u0 + 0.24, u1 - 0.24, D, D + 0.185, za + 0.18, min(zb - 0.16, lim - 0.25))
    for i in range(1, n):
        u = c - r + 2 * r * i / n
        W.box("fin", u - 0.09, u + 0.09, D, D + 0.25, 4.6, zs + math.sqrt(max(0.0, r * r - (u - c) ** 2)) - 0.05)
    for j in range(1, m):
        z = 4.7 + (zt - 4.7) * j / m
        e = r if z < zs else math.sqrt(max(0.0, r * r - (z - zs) ** 2))
        W.box("fin", c - e + 0.05, c + e - 0.05, D, D + 0.23, z - 0.08, z + 0.08)
    # 戸（4 枚）と庇
    for i in range(4):
        u0, u1 = c - r + 0.1 + (2 * r - 0.2) * i / 4, c - r + 0.1 + (2 * r - 0.2) * (i + 1) / 4
        W.box("ivory", u0, u1, D, D + 0.18, Z0, 3.45)
        pane(W.sub(u0, u1, D + 0.18), 0.14, u1 - u0 - 0.14, Z0 + 0.25, 3.25, 0.02, "shop_lo", "shop_hi", light="entrance")
    W.box("fin", c - r - 0.9, c + r + 0.9, D - 0.1, D + 1.85, 3.72, 4.12)
    W.box("teal", c - r - 0.95, c + r + 0.95, D + 1.80, D + 1.92, 3.66, 4.18)
    W.cap(c - r - 0.9, c + r + 0.9, D + 0.1, D + 1.80, 4.12, 0.16)
    W.box("stone_s", c - r - 0.5, c + r + 0.5, D - 0.1, D + 1.3, 0.05, Z0 + 0.12)


def flags(k, W, a, b, seed):
    """窓の無い石の壁に、縦長の旗（字は無い。色と丸い印だけ）"""
    n = 1 if b - a < 7.5 else 2
    for i in range(n):
        ground_shop(k, W, a + (b - a) * i / n, a + (b - a) * (i + 1) / n, seed * 7 + 3 + i, cloth=seed)
    for z in (7.35, 11.05):
        W.box("lime_d", a + 0.02, b - 0.02, -0.02, 0.09, z, z + 0.30)
    m = max(2, round((b - a) / 2.2))
    for i, u in enumerate(spread(a + 0.35, b - 0.35, m)):
        c, e = (("teal", "ivory"), ("wine", "ivory"), ("orange", "ivory"), ("navy", "yellow"))[(seed + i) % 4]
        W.box("alu", u - 0.78, u + 0.78, 0.0, 0.42, 12.30, 12.46)
        W.box(c, u - 0.66, u + 0.66, 0.16, 0.30, 6.35, 12.32)
        W.prism(e, [(u + 0.42 * math.cos(2 * math.pi * j / 12), 10.9 + 0.42 * math.sin(2 * math.pi * j / 12)) for j in range(12)], 0.26, 0.34)
        W.box(e, u - 0.655, u + 0.655, 0.26, 0.335, 7.0, 7.45)


KINDS = {"shops": shops, "glass": glass, "gate": gate, "flags": flags}


def facade(k, W, u0, u1, plan, seed):
    s = (u1 - u0) / sum(q[1] for q in plan)
    u = u0
    for i, (kind, w, *o) in enumerate(plan):
        KINDS[kind](k, W, u, u + w * s, seed * 10 + i, *o)
        u += w * s
    e0, e1 = max(0, u0 - 0.3), min(W.L, u1 + 0.3)        # 円い塔のある端は、塔の胴の中で止める
    W.box("lime", e0, e1, -0.02, 0.40, FL[0] - 0.36, FL[0] + 0.26)           # 1 階の上の石の帯と、屋上の下の赤い蛇腹
    W.cap(u0, u1, 0.05, 0.40, FL[0] + 0.26, 0.10, 0.0)
    W.box("granite", e0, e1, -0.02, 0.36, ZP - 1.08, ZP - 0.42)


def podium(k):
    for i, r in enumerate(((P0, W1, P0, S1), (W1, P1, P0, N1))):
        k.box("lime", *r, 0, ZP)
        k.box("kick", r[0] - 0.04 * (i == 0), r[1] + 0.04, r[2] - 0.04, r[3] + 0.04, 0, Z0 + 0.3 - 0.01 * i)   # 店先の腰（出 0.10）と同じ平面にしない
    q = lambda a, b: S.Wall(k, a, b)  # noqa: E731
    L = S1 - P0
    facade(k, q((P0, P0), (P0, S1)), 0.3, L - DU, PLAN["-x"], 1)
    facade(k, q((P1, P0), (P0, P0)), 0.3, P1 - P0 - 0.3, PLAN["-y"], 2)
    facade(k, q((P0, S1), (W1, S1)), DU, W1 - P0 - 0.3, PLAN["+y"], 3)
    facade(k, q((P1, N1), (P1, P0)), DU, N1 - P0 - 0.3, PLAN["+x"], 4)
    facade(k, q((W1, S1), (W1, N1 + AR + PY)), 0.3, S1 - N1 - AR - PY, PLAN["in_x"], 5)
    facade(k, q((W1 + AR + PY, N1), (P1, N1)), 0.0, P1 - W1 - AR - PY - DU, PLAN["in_y"], 6)
    for x, y, sx, sy in ((W1, S1, 1, 1), (P0, P0, -1, -1), (P1, P0, 1, -1)):   # 出隅の石の柱
        r = (*sorted((x - sx * 0.62, x + sx * 0.42)), *sorted((y - sy * 0.62, y + sy * 0.42)))
        k.box("granite", *r, 0, FL[0] - 0.4)
        k.box("lime", *r, FL[0] - 0.4, ZP + 0.02)
    drum(k, P0 + DI, S1 - DI, 0.75 * math.pi)
    drum(k, P1 - DI, N1 - DI, 0.25 * math.pi)
    atrium(k)


def drum(k, cx, cy, face):
    """角の円い塔: ガラスの胴と、緑青の浅い円錐の屋根。face は戸の向き（x から y へのラジアン）"""
    n, R = 24, DR
    k.rod("lime", cx, cy, 0, ZP + 1.0, R - 0.04, n=48)
    k.rod("kick", cx, cy, 0, Z0 + 0.35, R + 0.12, n=48)
    for i in range(n):
        t0, t1 = face + 2 * math.pi * (i - 0.5) / n, face + 2 * math.pi * (i + 0.5) / n
        W = S.Wall(k, (cx + R * math.cos(t1), cy + R * math.sin(t1)), (cx + R * math.cos(t0), cy + R * math.sin(t0)))
        door = i in (0, 1, n - 1)
        W.box("ivory" if door else "frame_d", 0, W.L, -0.1, 0.03, Z0, 4.0)
        pane(W, 0.13 if door else 0.10, W.L - (0.13 if door else 0.10), Z0 + (0.25 if door else 0.55), 3.1 if door else 3.75, 0.07, "shop_lo", "shop_hi", light="entrance")
        if i % 3 == 1:
            W.box("granite", -0.24, 0.24, -0.1, 0.26, 0, 4.0)
        for z0, z1, f in ((5.75, 9.05, 0), (10.0, 12.65, 1)):
            W.box("frame_d", 0, W.L, -0.1, 0.03, z0, z1)
            t = 2 + f + pick(i, f, 3) % 2
            pane(W, 0.10, W.L - 0.10, z0 + 0.1, z1 - 0.1, 0.07, f"s{t}", f"s{t + 2}", light="warm" if pick(i // 2, f, 6) < 46 else None)
            W.box("fin", -0.09, 0.09, -0.1, 0.20, z0, z1)
    for mt, z0, z1, d in (("ivory", 3.98, 4.80, 0.55), ("teal", 4.20, 4.58, 0.62), ("lime", 4.80, 5.72, 0.30), ("granite", 9.10, 9.95, 0.12), ("granite", 12.70, 13.40, 0.24), ("lime", 13.40, 13.90, 0.46), ("lime", 13.9, ZP + 1.0, 0.16), ("copper_d", ZP + 0.98, ZP + 1.18, 0.62)):
        k.rod(mt, cx, cy, z0, z1, R + d, n=48)
    k.rod("copper", cx, cy, ZP + 1.18, ZP + 3.35, R + 0.56, 0.42, 24)
    for i in range(12):                                  # 屋根の板の継ぎ目
        t = face + math.pi * (i + 0.5) / 6
        k.bar("copper_d", (cx + (R + 0.45) * math.cos(t), cy + (R + 0.45) * math.sin(t), ZP + 1.24), (cx + 0.4 * math.cos(t), cy + 0.4 * math.sin(t), ZP + 3.36), 0.16)
    k.rod("lime", cx, cy, ZP + 3.3, ZP + 3.75, 0.5, n=12)
    k.rod("brass", cx, cy, ZP + 3.75, ZP + 4.6, 0.26, 0.06, 8)
    if k.snowy:
        k.rod("snow", cx, cy, ZP + 1.48, ZP + 3.55, R - 0.05, 0.40, 24)


def atrium(k):
    """折れ目の、曲がったガラスの吹き抜け（主な入口）と、両脇の石の柱"""
    c, r, n = (W1 + AR, N1 + AR), AR, 9
    pts = [(c[0] - r * math.sin(math.pi / 2 * i / n), c[1] - r * math.cos(math.pi / 2 * i / n)) for i in range(n + 1)]   # 北の翼 → 西の翼（へこんだ弧）
    zt = ZP + 2.6
    for i in range(n):
        a, b = pts[i + 1], pts[i]
        W = S.Wall(k, a, b)
        k.poly("panel", [a, b, (W1 - 0.2, N1 - 0.2)], 0, zt - 0.45)
        W.box("frame_d", 0, W.L, 0.0, 0.06, Z0, zt - 0.5)
        m = 7
        for j in range(m):
            z0, z1 = Z0 + 0.3 + (zt - 1.0 - Z0) * j / m, Z0 + 0.3 + (zt - 1.0 - Z0) * (j + 1) / m
            t = min(5, 2 + j // 2 + (pick(i, j) % 2))
            pane(W, 0.07, W.L - 0.07, z0 + 0.10, z1 - 0.10, 0.11, f"s{t}", f"s{t + 1}", light="entrance" if j == 0 else "warm" if j > 1 and pick(i // 2, j, 5) < 62 else None)
        for j in range(1, m):
            z = Z0 + 0.3 + (zt - 1.0 - Z0) * j / m
            W.box("fin", 0, W.L, 0.0, 0.18, z - 0.10, z + 0.10)
        W.box("fin", -0.10, 0.10, 0.0, 0.40, Z0, zt - 0.5)
    def arc(d):
        """弧の内側へ d m 寄せた並び"""
        return [(c[0] - (r - d) * math.sin(math.pi / 2 * i / n), c[1] - (r - d) * math.cos(math.pi / 2 * i / n)) for i in range(n + 1)]
    ring, lip, edge = arc(2.0), arc(0.45), arc(0.40)
    for i in range(n):                                   # 屋根の縁と、入口の上の庇
        k.poly("fin", [ring[i], ring[i + 1], pts[i + 1], pts[i]], 4.3, 4.65)
        k.poly("granite", [lip[i], lip[i + 1], pts[i + 1], pts[i]], zt - 0.52, zt - 0.02)
        k.poly("fin", [pts[i], pts[i + 1], (W1 - 0.6, N1 - 0.6)], zt - 0.5, zt - 0.10)
        if k.snowy:
            k.poly("snow", [ring[i], ring[i + 1], pts[i + 1], pts[i]], 4.63, 4.80)
            k.poly("snow", [edge[i], edge[i + 1], (W1 - 0.6, N1 - 0.6)], zt - 0.12, zt + 0.10)
    for r in ((W1 + AR - 0.15, W1 + AR + PY, N1 - 0.9, N1 + 0.75), (W1 - 0.9, W1 + 0.75, N1 + AR - 0.15, N1 + AR + PY)):
        k.box("granite", *r, 0, zt + 0.7)
        for z in (5.0, 9.4, ZP + 0.1):
            k.box("lime", *H.grow(r, 0.07), z, z + 0.45)
        k.box("lime", *H.grow(r, 0.16), zt + 0.7, zt + 1.05)
        k.cap(*H.grow(r, 0.16), zt + 1.05, 0.15)


# ---------- 事務所の塔 ----------
def rounded(x0, x1, y0, y1, r, n=5):
    """角の丸い矩形（上から見て、画面の時計回りに Wall の外が外になる並び）"""
    out = []
    for cx, cy, a0 in ((x1 - r, y1 - r, 0.0), (x0 + r, y1 - r, math.pi / 2), (x0 + r, y0 + r, math.pi), (x1 - r, y0 + r, 3 * math.pi / 2)):
        out += [(cx + r * math.cos(a0 + math.pi / 2 * i / n), cy + r * math.sin(a0 + math.pi / 2 * i / n)) for i in range(n + 1)]
    return out


def office(k, x0, x1, y0, y1, floors):
    z0, zt = ZP, ZP + FO * floors + 0.5
    pts = rounded(x0, x1, y0, y1, 4.2)
    k.poly("frame_d", rounded(x0 + 0.05, x1 - 0.05, y0 + 0.05, y1 - 0.05, 4.2), z0 - 0.2, zt)
    m = len(pts)
    for i in range(m):
        W = S.Wall(k, pts[(i + 1) % m], pts[i])
        n = max(1, round(W.L / 1.55))
        flat = W.L > 6
        s0, s1 = W.L / 2 - 1.75, W.L / 2 + 1.75          # 平らな面の真ん中は、石の軸
        cols = [(s0 * j / 2, s0 * (j + 1) / 2) for j in range(2)] + [(s1 + s0 * j / 2, s1 + s0 * (j + 1) / 2) for j in range(2)] if flat else [(W.L * j / n, W.L * (j + 1) / n) for j in range(n)]
        for j, (u0, u1) in enumerate(cols):
            for f in range(floors):
                z = z0 + 0.4 + FO * f
                r = pick(i, j, f)
                tone = min(5, max(0, round(1.0 + 3.2 * f / floors + (r % 5 - 2) * 0.3)))
                lit = "warm" if pick(i // 2, j // 2, f, 21) < 24 and r < 92 else None
                pane(W, u0 + 0.05, u1 - 0.05, z + 0.95, z + FO - 0.32, 0.07, f"s{tone}", f"s{tone + 1}", 0.55, lit)
                W.box("s0", u0 + 0.05, u1 - 0.05, 0.0, 0.06, z + 0.06, z + 0.84)
                if not lit and pick(i // 2, j // 2, f, 8) < 15:
                    W.box("blind_l", u0 + 0.09, u1 - 0.09, 0.0, 0.085, z + 1.9, z + FO - 0.34)
            if n > 1 or i % 2 == 0:
                W.box("fin", u0 - 0.10, u0 + 0.10, 0.0, 0.48, z0 + 0.3, zt + 1.6)
        for f in range(floors + 1):
            z = z0 + 0.4 + FO * f - 0.30
            W.box("fin", 0, W.L, 0.0, 0.16, z, z + 0.34)
        W.box("fin", -0.02, W.L + 0.02, -0.10, 0.52, zt + 1.6, zt + 1.95)
        W.box("s4", 0, W.L, -0.05, 0.05, zt - 0.2, zt + 1.6)
        W.cap(0, W.L, -0.12, 0.54, zt + 1.95, 0.13, 0.0)
        if flat:                                         # 石の軸: 両脇の柱・赤い石の腰・階ごとの窓 2 つ。屋上の縁より少し高い
            W.box("lime", s0, s1, -0.45, 0.72, z0 - 0.1, zt + 2.35)
            W.box("granite", s0 - 0.12, s1 + 0.12, -0.57, 0.84, zt + 1.55, zt + 2.0)
            W.box("lime", s0 - 0.12, s1 + 0.12, -0.57, 0.84, zt + 2.35, zt + 2.62)
            W.cap(s0 - 0.12, s1 + 0.12, -0.57, 0.84, zt + 2.62, 0.14)
            X = W.sub(s0, s1, 0.72)
            for f in range(floors):
                z = z0 + 0.4 + FO * f
                for j, u in enumerate((X.L / 2 - 0.72, X.L / 2 + 0.72)):
                    win(X, u, z + 1.0, 1.02, 2.15, 1, "frame_d", None, "s1", "s3", light="warm" if pick(i, f, 31) < 24 else None, fw=0.07)
                X.box("granite", X.L / 2 - 1.3, X.L / 2 + 1.3, 0.0, 0.07, z + 0.12, z + 0.70)
    k.poly("deck", rounded(x0 + 0.2, x1 - 0.2, y0 + 0.2, y1 - 0.2, 4.0), zt - 0.1, zt + 0.06)
    if k.snowy:
        k.poly("snow", rounded(x0 + 0.2, x1 - 0.2, y0 + 0.2, y1 - 0.2, 4.0), zt + 0.03, zt + 0.28)
    xm, ym = (x0 + x1) / 2, (y0 + y1) / 2
    k.box("panel", xm - 4.4, xm + 2.6, ym - 4.6, ym + 2.0, zt, zt + 2.9)
    k.box("fin", xm - 4.6, xm + 2.8, ym - 4.8, ym + 2.2, zt + 2.9, zt + 3.1)
    k.cap(xm - 4.6, xm + 2.8, ym - 4.8, ym + 2.2, zt + 3.1, 0.18)
    for W in walls(k, (xm - 4.4, xm + 2.6, ym - 4.6, ym + 2.0)).values():
        for u in spread(0.3, W.L - 0.3, 4):
            W.box("unit_d", u - 0.55, u + 0.55, 0.0, 0.06, zt + 0.7, zt + 2.3)
    for j in range(2):                                   # 冷却塔
        x, y = xm + 5.1, ym - 4.2 + j * 4.2
        k.rod("unit", x, y, zt, zt + 1.9, 1.55, n=24)
        k.rod("alu", x, y, zt + 1.9, zt + 2.08, 1.65, n=24)
        k.rod("dark", x, y, zt + 2.0, zt + 2.12, 1.12, n=24)
    H.hvac(k, xm - 4.4, xm + 1.8, ym + 3.4, ym + 6.0, zt + 0.06, zt + 1.7, 2)


# ---------- 住宅の塔 ----------
def flats(k, x0, x1, y0, y1, floors):
    """れんが色の板の壁と、角を回るバルコニー。上の階は引っ込めて庭にする"""
    z0, zt = ZP, ZP + FR * floors + 0.3
    k.box("terra", x0, x1, y0, y1, z0 - 0.2, zt)
    for si, (side, W) in enumerate(walls(k, (x0, x1, y0, y1)).items()):
        L = W.L
        n = 5
        w = L / n
        for f in range(floors):
            z = z0 + 0.3 + FR * f
            for i, u in enumerate(spread(0, L, n)):
                corner = i == n - 1 if side in ("+y", "-y") else i == 0          # 角を回るバルコニーの側
                light = "warm" if pick(si, f, i, 2) < 24 else None
                cur = 700 + si * 41 + f * 5 + i
                if corner:
                    win(W, u, z + 0.10, w - 0.9, 2.45, 3, "frame_d", None, cur=cur, light=light)
                elif (i + f // 2) % 2:
                    win(W, u, z + 0.65, w - 1.6, 1.85, 2, "frame_d", "fin", cur=cur, light=light)
                else:
                    win(W, u, z + 0.10, w - 1.6, 2.4, 2, "frame_d", None, cur=cur, light=light)
                    S.balcony(W, u - w / 2 + 0.35, u + w / 2 - 0.35, z + 0.02, 1.0, "rail_g", "fin", 1.0, 0.10, True)
            W.box("fin", 0, L, -0.02, 0.12, z - 0.28, z + 0.02)
    for x, y, sx, sy in ((x1, y1, 1, 1), (x0, y0, -1, -1)):                      # 角のバルコニー（手前の角と奥の角）
        for f in range(floors):
            z = z0 + 0.3 + FR * f
            w = (x1 - x0) / 5 - 0.15
            o = 1.55
            xs, ys = sorted((x - sx * w, x + sx * o)), sorted((y - sy * w, y + sy * o))
            k.box("fin", xs[0], xs[1], *sorted((y, y + sy * o)), z - 0.24, z)
            k.box("fin", *sorted((x, x + sx * o)), *sorted((y - sy * w, y)), z - 0.236, z - 0.004)
            k.box("rail_g", xs[0], xs[1], *sorted((y + sy * (o - 0.12), y + sy * o)), z, z + 1.0)
            k.box("rail_g", *sorted((x + sx * (o - 0.12), x + sx * o)), *sorted((y - sy * w, y + sy * (o - 0.13))), z, z + 1.0)
            k.box("fin", xs[0], xs[1], *sorted((y + sy * (o - 0.16), y + sy * (o + 0.03))), z + 1.0, z + 1.1)
            k.box("fin", *sorted((x + sx * (o - 0.16), x + sx * (o + 0.03))), *sorted((y - sy * w, y + sy * (o - 0.17))), z + 1.0, z + 1.1)
            k.cap(xs[0], xs[1], *sorted((y + sy * (o - 0.16), y + sy * (o + 0.03))), z + 1.1, 0.10, 0.0)
            k.cap(*sorted((x + sx * (o - 0.16), x + sx * (o + 0.03))), *sorted((y - sy * w, y + sy * (o - 0.17))), z + 1.1, 0.10, 0.0)
    S.parapet(k, (x0, x1, y0, y1), zt, 0.75, "terra", "fin", deck="decking")
    a, b, c, d = x0 + 2.4, x1 - 3.2, y0 + 2.4, y1 - 3.4                          # 引っ込んだ最上階
    zu = zt + 3.3
    k.box("fin", a, b, c, d, zt, zu)
    for si, W in enumerate(walls(k, (a, b, c, d)).values()):
        for i, u in enumerate(spread(0.3, W.L - 0.3, 5)):
            win(W, u, zt + 0.25, (W.L - 0.6) / 5 - 0.5, 2.5, 2, "frame_d", None, "s2", "s4", cur=790 + si * 7 + i, light="warm" if (si + i) % 4 == 0 else None)
    k.box("fin", a - 1.0, b + 1.0, c - 1.0, d + 1.0, zu, zu + 0.32)
    k.box("roof_g", a - 0.6, b + 0.6, c - 0.6, d + 0.6, zu + 0.3, zu + 0.37)
    zu += 0.37
    k.cap(a - 1.0, b + 1.0, c - 1.0, d + 1.0, zu - 0.02, 0.2)
    S.stair_head(k, b - 4.2, b - 0.8, c + 0.8, c + 4.4, zu, 2.5, "terra", "+y")  # 屋上: 階段室・角形の給水槽・換気の筒・空調
    S.water_house(k, a + 1.2, a + 5.6, c + 1.0, c + 4.2, zu, 1.8, 0.6)
    for i in range(4):
        S.vent(k, a + 1.2 + i * 1.9, d - 1.4, zu)
    H.hvac(k, b - 3.6, b - 0.9, d - 3.2, d - 0.8, zu, zu + 1.4, 1)
    for i, q in enumerate(((x0 + 0.5, x0 + 1.4, y0 + 2, y1 - 2), (x0 + 2, x1 - 2, y1 - 1.4, y1 - 0.5), (x1 - 1.4, x1 - 0.5, y0 + 2, y1 - 2), (x0 + 2, x1 - 2, y0 + 0.5, y0 + 1.4))):
        S.planter(k, *q, zt + 0.04, 0.5, "wood_l", 800 + i, "flower" if i % 2 else None)


# ---------- 低層部の屋上 ----------
def podium_roof(k):
    z = ZP
    k.box("deck", P0 + 0.3, P1 - 0.3, P0 + 0.3, N1 - 0.3, z - 0.1, z + 0.05)
    k.box("deck", P0 + 0.3, W1 - 0.3, N1 - 0.31, S1 - 0.3, z - 0.1, z + 0.05)
    k.cap(P0 + 0.3, P1 - 0.3, P0 + 0.3, N1 - 0.3, z + 0.05, 0.2, 0.0)
    k.cap(P0 + 0.3, W1 - 0.3, N1 - 0.5, S1 - 0.3, z + 0.049, 0.2, 0.0)
    e = DU - 0.3                                         # 円い塔のある角は、塔の中で止める
    for a, b in (((P0, P0), (P0, S1 - e)), ((P1, P0), (P0 + 0.4, P0)), ((P0 + e, S1), (W1, S1)), ((P1, N1 - e), (P1, P0 + 0.4)), ((W1, S1 - 0.4), (W1, N1 + AR)), ((W1 + AR, N1), (P1 - e, N1))):
        W = S.Wall(k, a, b)
        W.box("lime", 0, W.L, -0.35, 0.05, z - 0.42, z + 0.85)
        W.box("white", -0.02, W.L + 0.02, -0.45, 0.46, z + 0.85, z + 1.06)
        W.cap(0, W.L, -0.45, 0.46, z + 1.06, 0.13, 0.0)
    z += 0.05
    # 西の翼: 庭（芝・木・遊歩道・つる棚・席）
    k.box("decking", P0 + 1.4, W1 - 1.4, 27.6, 62.4, z - 0.05, z + 0.07)
    k.cap(P0 + 1.4, W1 - 1.4, 27.6, 62.4, z + 0.07, 0.16)
    for q in ((6.2, 16.4, 29.4, 41.0), (6.2, 16.4, 44.4, 55.6), (20.0, 28.2, 43.8, 50.4)):
        k.box("wood_l", *H.grow(q, 0.22), z, z + 0.36)
        k.box("lawn", *q, z, z + 0.44)
        k.cap(*q, z + 0.44, 0.16)
    for i, (x, y) in enumerate(((8.6, 32.2), (13.8, 38.0), (8.8, 47.2), (14.0, 51.2), (24.2, 47.2))):
        k.tree(x, y, z + 4.0 + 0.3 * (i % 3), 1.65, 820 + i)
    for i, (x, y) in enumerate(((15.0, 59.4), (20.4, 55.2), (25.6, 54.0), (20.0, 60.4), (26.0, 59.2))):
        S.parasol(k, x, y, z + 0.07, 1.4, "ivory", ("teal", "orange")[i % 2])
    S.pergola(k, 19.0, 28.8, 30.4, 40.9, z)
    S.planter(k, 17.8, 18.9, 30, 41, z, 0.5, "fin", 831, "flower")
    # 北の翼: 天窓の列・設備・住宅の庭
    for i in range(4):
        y = 7.6 + i * 6.2
        S.skylight(k, 33.6, 47.0, y - 2.1, y + 2.1, z)
    for j in range(3):
        H.hvac(k, 49.4, 52.4, 6.4 + j * 4.4, 9.4 + j * 4.4, z, z + 1.7, 1)
    for i, q in enumerate(((38.6, 51.6, N1 - 2.0, N1 - 1.0), (54.6, 67.0, N1 - 2.0, N1 - 1.0))):
        S.planter(k, *q, z, 0.55, "fin", 840 + i, "flower")
    k.box("decking", 54.0, 67.6, 27.0, 31.6, z - 0.05, z + 0.07)
    k.cap(54.0, 67.6, 27.0, 31.6, z + 0.07, 0.16)
    for i, x in enumerate((56.6, 60.8, 65.0)):
        S.parasol(k, x, 29.6, z + 0.07, 1.3, "ivory", "wine" if i % 2 else "teal")


# ---------- 広場 ----------
def plaza(k):
    k.box("clearA", 0.02, U - 0.02, S1, U - 0.02, 0, Z0 + 0.03)
    k.box("clearA", W1 - 0.1, U - 0.02, N1 - 0.1, S1, 0, Z0 + 0.03)
    for i in range(6):                                   # 敷石の帯の格子
        v = 35.4 + i * 8.3
        k.box("clearC", W1 + 0.6, 77.25, v - 0.35, v + 0.35, 0, Z0 + 0.050)
        k.box("clearC", v - 0.35, v + 0.35, N1 + 0.6, 77.25, 0, Z0 + 0.044)
    cx, cy = 55.4, 57.0
    k.rod("clearC", cx, cy, 0, Z0 + 0.07, 11.6, n=56)
    k.rod("clearD", cx, cy, 0, Z0 + 0.09, 10.6, n=56)
    # 浅い水盤と、輪の彫刻
    k.rod("stone_d", cx, cy, 0, Z0 + 0.30, 7.0, n=48)
    k.rod("lime", cx, cy, 0, Z0 + 0.42, 6.9, n=48)
    k.rod("water" if not k.snowy else "snow", cx, cy, 0, Z0 + 0.46, 6.3, n=48)
    k.rod("concrete_l", cx, cy, 0, Z0 + 0.95, 1.9, 1.5, n=24)
    n, R = 40, 2.7
    k.rod("fin", cx, cy, Z0 + 0.8, Z0 + 0.95 + R * 0.32, 0.45, 0.30, n=12)
    for i in range(n):                                   # 傾いた 2 つの輪（橙と白）
        for mt, tilt, rr, turn in (("orange", 0.25, R, 0.75), ("fin", -0.35, R * 0.68, 2.2)):
            def pt(t):
                u, v = rr * math.cos(t), rr * math.sin(t)
                return cx + math.cos(turn) * u + math.sin(tilt) * v * 0.4, cy + math.sin(turn) * u - math.sin(tilt) * v * 0.4, Z0 + 0.8 + R + v
            k.bar(mt, pt(2 * math.pi * i / n), pt(2 * math.pi * (i + 1.15) / n), 0.55, 0.42)
    if not k.snowy:
        for i in range(12):
            t = 2 * math.pi * i / 12
            x, y = cx + 4.5 * math.cos(t), cy + 4.5 * math.sin(t)
            k.rod("foam", x, y, Z0 + 0.4, Z0 + 1.7, 0.22, 0.10, n=6)
            k.rod("foam", x, y, Z0 + 0.4, Z0 + 0.50, 0.55, n=10)
    # 並木の植え込み
    for i, q in enumerate(((35.0, 45.0, 67.6, 70.2), (35.0, 45.0, 73.4, 76.0), (66.6, 69.2, 39.4, 47.4), (72.6, 75.2, 39.4, 47.4), (66.0, 75.6, 67.0, 69.6), (66.0, 75.6, 73.0, 75.6))):
        k.box("stone", *q, 0, Z0 + 0.42)
        k.box("lawn", *H.grow(q, -0.28), 0, Z0 + 0.5)
        k.cap(*H.grow(q, -0.28), Z0 + 0.5, 0.14)
        along = q[1] - q[0] > q[3] - q[2]
        for j in range(3):
            t = (j + 0.5) / 3
            x, y = (q[0] + (q[1] - q[0]) * t, (q[2] + q[3]) / 2) if along else ((q[0] + q[1]) / 2, q[2] + (q[3] - q[2]) * t)
            k.tree(x, y, 6.0 + 0.4 * ((i + j) % 3), 1.65, 850 + i * 3 + j)
    for x, y, ax in ((43.0, 57.0, "y"), (67.8, 57.0, "y"), (55.4, 44.6, "x"), (55.4, 69.4, "x"), (40.0, 65.8, "x")):
        S.bench(k, x, y, 2.6, ax)
    for i, (x, y) in enumerate(((35.0, 47.4), (35.0, 52.0), (35.0, 56.6), (38.6, 49.8), (38.6, 54.4), (47.6, 38.4), (52.2, 38.4), (56.8, 38.4), (50.0, 42.0), (54.6, 42.0))):
        S.parasol(k, x, y, Z0, 1.45, "ivory", "teal" if i < 5 else "orange")
    for x, y in ((46.8, 47.4), (64.2, 48.0), (46.4, 66.0), (64.0, 66.4), (32.4, 76.4), (77.0, 34.6)):
        S.lamp(k, x, y, 4.8)
    kiosk(k, 73.8, 58.4)
    kiosk(k, 57.0, 74.6, "orange")


def kiosk(k, x, y, cloth="teal", r=1.55):
    """広場の八角の売店: 腰・窓・縞のとんがり屋根"""
    n = 8
    k.rod("granite", x, y, 0, Z0 + 1.0, r + 0.08, n=n)
    k.rod("frame_d", x, y, Z0 + 1.0, Z0 + 2.5, r, n=n)
    p = [(x + r * math.cos(2 * math.pi * i / n), y + r * math.sin(2 * math.pi * i / n)) for i in range(n)]
    for i in range(n):
        W = S.Wall(k, p[(i + 1) % n], p[i])
        pane(W, 0.12, W.L - 0.12, Z0 + 1.1, Z0 + 2.4, 0.05, "shop_lo", "shop_hi", light="entrance")
        a, b = ((x + (r + 0.75) * math.cos(2 * math.pi * (i + j) / n), y + (r + 0.75) * math.sin(2 * math.pi * (i + j) / n)) for j in (0, 1))
        k.convex(cloth if i % 2 else "ivory", [(x, y, Z0 + 4.0), (*a, Z0 + 2.75), (*b, Z0 + 2.75), (x, y, Z0 + 3.5), (*a, Z0 + 2.40), (*b, Z0 + 2.40)],
                 [(0, 1, 2), (3, 4, 5), (0, 1, 4, 3), (1, 2, 5, 4), (2, 0, 3, 5)])
    k.rod("brass", x, y, Z0 + 3.9, Z0 + 4.5, 0.22, 0.08, 8)
    if k.snowy:
        k.rod("snow", x, y, Z0 + 3.12, Z0 + 4.22, r + 0.15, 0.12, n)


def sides(k):
    """外の歩道"""
    k.box("clearA", 0.02, P0, 0.02, S1, 0, Z0 + 0.03)
    k.box("clearA", P0, U - 0.02, 0.02, P0, 0, Z0 + 0.03)
    k.box("clearA", P1, U - 0.02, P0, N1 - 0.1, 0, Z0 + 0.03)
    for i, v in enumerate((6.6, 14.6, 23.4, 42.4, 50.6)):       # 門・円い塔の前を空ける
        S.street_tree(k, 1.6, v, 4.9, 1.2, 880 + i)
    for i, v in enumerate((9.0, 22.4, 48.8, 61.4, 72.0)):
        S.street_tree(k, v, 1.6, 4.9, 1.2, 890 + i)
    for i, v in enumerate((6.0, 11.0, 26.0)):
        S.street_tree(k, U - 1.6, v, 4.9, 1.2, 895 + i)
    for i, x in enumerate((8.0, 19.0, 28.6)):
        S.street_tree(k, x, 74.6, 5.8, 1.7, 900 + i)
        if i < 2:
            S.planter(k, x + 3.0, x + 7.4, 74.0, 75.2, Z0, 0.5, "stone", 905 + i, "flower")
    for v in (19.0, 46.6):
        S.lamp(k, 1.1, v, 4.2)
        S.lamp(k, v, 1.1, 4.2)
    S.lamp(k, U - 1.1, 23.4, 4.2)
    S.bench(k, 13.0, 70.2)
    S.bench(k, 22.0, 70.2)
