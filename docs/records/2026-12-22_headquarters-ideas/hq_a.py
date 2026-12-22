"""本社の案 A「同じ敷地で育つ」（#906）の Blender モデル。MIT License。

3 段とも 2x2 タイル（52.8m 四方）。変種 1・2・3 が段（hq_level 0・1・2）。
- 1: 煉瓦の 2 階建ての事務所と、広い前庭（門・並木・花壇）。
- 2: 事務所の裏に、煉瓦の 4 階建ての社屋を足す。前庭の右は車寄せ。
- 3: 社屋を、30m の棟・中層の棟・低層の広間に建て替えて、敷地いっぱいにする。煉瓦の事務所は手前に残す。
どの段も、手前の左に同じ煉瓦の事務所・同じ場所の木と旗があり、同じ会社の建物が育ったと読める。
tools/blender/run.py が読む形（CELL・ORIGIN_Y・VARIANTS・TILES・build）。描くのは render_ideas.py。
座標は敷地の北の角が原点（x = 画面の右下、y = 画面の左下、z = 上。m）。正面は +y。
"""
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import parts_hq as H  # noqa: E402
from parts_furniture import car, foliage, ground, hedge, tree, window  # noqa: E402
from parts_hq import Kit, Z0, band, bed, emblem, flag, grow, hvac, lamp, parapet, slates, spread, steps  # noqa: E402
from parts_industry import site  # noqa: E402

S = 52.8
CELL = 512
ORIGIN_Y = 320
VARIANTS = ("1", "2", "3")
TILES = (S / 2, S / 2, 2, 2)

OFFICE = (5.0, 21.0, 25.0, 36.0)      # 煉瓦の事務所（3 段とも同じ場所）
XD = 13.0                             # その玄関の中心


def build(variant):
    P = site("hq_a", S / 2, S / 2)
    m = H.materials(P)
    m["paving"] = ground("ha_paving", (0.36, 0.335, 0.295), P, panel=(1.65, 1.65), var=0.06, joint=0.80)
    m["gravel"] = ground("ha_gravel", (0.40, 0.355, 0.275), P, noise_=(5.0, 0.10), big=0.06)
    k = Kit(P, m, "hq_a")
    {"1": stage1, "2": stage2, "3": stage3}[variant](k, P, m)
    k.flush()
    return P


# ---------- 3 段で共有する物 ----------
def office(k):
    """煉瓦の事務所（16 × 11m、2 階建て、軒 8.8m・棟 12.4m）。石の帯・縦長の窓・寄棟のスレート屋根・煙突"""
    x0, x1, y0, y1 = OFFICE
    zf, ze = 0.9, 8.8
    k.box("stone_d", x0 - 0.18, x1 + 0.18, y0 - 0.18, y1 + 0.18, 0, zf)
    k.box("brick", x0, x1, y0, y1, zf - 0.02, ze)
    for z, h, d in ((4.55, 0.38, 0.12), (ze - 0.62, 0.30, 0.10)):
        band(k, "stone", x0, x1, y0, y1, z, z + h, d)
    for x in (x0, x1):                                   # 角の石
        for y in (y0, y1):
            k.box("stone", x - 0.42 * (x == x1) - 0.09 * (x == x0), x + 0.42 * (x == x0) + 0.09 * (x == x1),
                  y - 0.42 * (y == y1) - 0.09 * (y == y0), y + 0.42 * (y == y0) + 0.09 * (y == y1), zf, ze - 0.64)
    xs = spread(x0 + 0.5, x1 - 0.5, 5)
    for side, p, aa in (("+y", y1, xs), ("+x", x1, spread(y0 + 0.4, y1 - 0.4, 3))):
        for i, a in enumerate(aa):
            for fl, (z, h) in enumerate(((1.55, 2.25), (5.45, 2.05))):
                if side == "+y" and i == 2 and fl == 0:
                    continue
                window(k, side, p, a, z, 1.35, h, 2, 2, frame="sash_w", sill="stone", lintel="stone", fw=0.14, bar=0.10)
                H.curtained(k, side, p, a, z, 1.35, h, i * 5 + fl * 3 + (side == "+x") * 11)
    # 玄関: 石の枠・両開きの戸・段・会社の色の庇と、上の印
    k.wall("stone", "+y", y1, XD - 1.75, XD + 1.75, -0.05, 0.28, zf - 0.02, 4.3)
    k.wall("dark", "+y", y1, XD - 1.15, XD + 1.15, 0.0, 0.31, zf, 3.75)
    for s in (-1, 1):
        lo, hi = sorted((XD + s * 0.05, XD + s * 1.05))
        k.wall("wood", "+y", y1, lo, hi, 0.0, 0.36, zf + 0.04, 3.05)
        k.wall("glass_hi", "+y", y1, lo + 0.2, hi - 0.2, 0.0, 0.39, 1.95, 2.8)
    k.wall("glass_hi", "+y", y1, XD - 1.05, XD + 1.05, 0.0, 0.36, 3.15, 3.68)
    steps(k, "+y", y1 + 0.15, XD, 3.6, 3, zf - Z0)
    k.wall("c1", "+y", y1, XD - 2.5, XD + 2.5, 0.0, 2.1, 4.02, 4.42)
    k.wall("stone", "+y", y1, XD - 2.35, XD + 2.35, 0.0, 1.95, 3.86, 4.02)
    # 正面の破風: 玄関の上だけ軒から立ち上げて、印を付ける（印は軒の帯より上）
    hw, zs, za = 3.0, ze + 1.35, ze + 3.35
    k.prism("brick", "+y", y1, [(XD - hw, ze - 0.4), (XD + hw, ze - 0.4), (XD + hw, zs), (XD, za), (XD - hw, zs)], -3.2, 0.16)
    for s in (-1, 1):
        a, b = (XD + s * (hw + 0.4), zs - 0.08), (XD, za + 0.19)
        q = [a, b, (b[0], b[1] + 0.40), (a[0], a[1] + 0.40)]
        q = q if s < 0 else [q[1], q[0], q[3], q[2]]
        k.prism("slate", "+y", y1, q, -3.3, -0.12)       # 屋根の面はスレート、手前の縁だけ会社の色
        k.prism("c1", "+y", y1, q, -0.12, 0.32)
    emblem(k, "+y", y1 + 0.16, XD, ze + 0.68, 1.75)
    r = grow((x0, x1, y0, y1), 0.75)
    H.eaves(k, r, ze, 0.42)
    slates(k, grow(r, -0.12), ze + 0.42, (x0 + 5.0, x1 - 5.0, 30.35, 30.65), 12.4, 7)
    k.box("trim", x0 + 4.9, x1 - 4.9, 30.28, 30.72, 12.36, 12.58)
    for x in (x0 + 2.4, x1 - 2.4):
        k.box("brick", x - 0.55, x + 0.55, 28.6, 29.9, 9.6, 13.2)
        k.box("stone", x - 0.72, x + 0.72, 28.43, 30.07, 13.2, 13.5)
        k.box("dark", x - 0.3, x + 0.3, 28.85, 29.65, 13.5, 13.62)


def big_tree(k, P, m, stage):
    """前庭の木。段が進むと大きくなる"""
    h, r = ((7.0, 2.3), (8.6, 2.9), (10.0, 3.4))[stage - 1]
    tree(k, P, m, 26.0, 44.6, h, r, 4)


def base(k, top):
    k.box(top, *H.clip(S), 0.0, Z0)


def wall_gate(k, x_open, x0=0.7, x1=S - 0.7, y=S - 0.9):
    """前の通りに沿った低い煉瓦の塀と門柱。x_open は門の開く範囲の並び"""
    edges = [x0] + [v for o in x_open for v in o] + [x1]
    for a, b in zip(edges[::2], edges[1::2]):
        k.box("brick", a, b, y - 0.22, y + 0.22, 0, 1.15)
        k.box("stone", a - 0.05, b + 0.05, y - 0.32, y + 0.32, 1.15, 1.35)
    for o in x_open:
        for x in o:
            k.box("brick", x - 0.55, x + 0.55, y - 0.55, y + 0.55, 0, 2.3)
            k.box("stone", x - 0.72, x + 0.72, y - 0.72, y + 0.72, 2.3, 2.6)
            k.box("stone", x - 0.38, x + 0.38, y - 0.38, y + 0.38, 2.6, 2.95)


# ---------- 1 段目: 煉瓦の事務所と広い前庭 ----------
def stage1(k, P, m):
    base(k, "lawn")
    office(k)
    # 門から玄関への道と、花壇を回る車寄せ・庭の小道
    k.box("gravel", XD - 2.6, XD + 2.6, 36.0, S - 0.05, 0, Z0 + 0.05)
    k.box("gravel", 2.6, 23.6, 38.2, 42.4, 0, Z0 + 0.04)
    k.box("gravel", 21.4, 24.0, 27.6, 42.38, 0, Z0 + 0.045)
    k.box("gravel", 23.9, 37.3, 27.6, 30.2, 0, Z0 + 0.04)
    k.box("gravel", 36.0, 38.6, 28.9, 42.4, 0, Z0 + 0.035)
    k.box("gravel", 23.5, 38.6, 39.8, 42.36, 0, Z0 + 0.03)
    k.rod("gravel", 37.3, 28.9, 0, Z0 + 0.055, 6.2, n=40)
    H.round_bed(k, 37.3, 28.9, 3.6, "flower2")
    k.rod("stone", 37.3, 28.9, 0, Z0 + 0.55, 2.3, n=32)
    k.rod("water", 37.3, 28.9, 0, Z0 + 0.57, 1.95, n=32)
    k.rod("stone", 37.3, 28.9, 0, Z0 + 1.3, 0.45, 0.3, 12)
    k.rod("stone", 37.3, 28.9, Z0 + 1.3, Z0 + 1.55, 0.5, 1.05, 20)
    wall_gate(k, [(XD - 3.0, XD + 3.0)])
    for x0, x1 in ((2.6, 9.4), (16.6, 21.0)):
        bed(k, x0, x1, 44.2, 46.4, "flower2")
    flag(k, 20.0, 49.2, 9.0)
    big_tree(k, P, m, 1)
    for i, (x, y, h, r) in enumerate(((4.4, 19.5, 6.4, 2.2), (9.8, 14.6, 7.2, 2.5), (16.2, 18.6, 6.2, 2.1), (29.0, 9.0, 7.6, 2.6), (44.6, 9.4, 7.0, 2.5),
                                      (47.6, 17.6, 6.4, 2.2), (47.4, 38.4, 6.6, 2.3), (30.0, 35.2, 5.8, 2.0), (46.6, 47.0, 6.2, 2.1), (4.4, 9.0, 6.2, 2.2))):
        tree(k, P, m, x, y, h, r, 20 + i)
    for i, (x0, x1, y0, y1) in enumerate(((5.4, 10.0, 36.5, 37.6), (16.0, 20.6, 36.5, 37.6), (25.4, 34.6, 31.0, 32.1), (40.0, 49.2, 31.0, 32.1),
                                          (25.4, 34.6, 25.6, 26.7), (40.0, 49.2, 25.6, 26.7))):
        hedge(P, m, x0, x1, y0, y1, 0.95, 40 + i)
    for x in (31.2, 43.4):
        H.bench(k, x, 27.0 + 3.4)
    for x, y in ((9.6, 43.4), (16.4, 43.4), (34.9, 38.9)):
        lamp(k, x, y, 3.6)


# ---------- 2 段目: 裏に社屋を足す ----------
def stage2(k, P, m):
    base(k, "paving")
    office(k)
    x0, x1, y0, y1 = 9.0, 47.0, 7.0, 21.0
    zf, fl, n = 1.0, 3.75, 4
    zt = zf + fl * n
    k.box("stone_d", x0 - 0.15, x1 + 0.15, y0 - 0.15, y1 + 0.15, 0, zf)
    k.box("brick", x0, x1, y0, y1, zf - 0.02, zt + 0.3)
    faces = (("+y", y1, x0, x1, 11), ("+x", x1, y0, y1, 4))
    for side, p, a0, a1, nb in faces:
        w = (a1 - a0) / nb
        for i, a in enumerate(spread(a0, a1, nb)):
            for f in range(n):
                z = zf + f * fl
                if side == "+y" and f == 0 and 6 <= i <= 8:
                    continue
                window(k, side, p, a, z + 0.95, w - 1.35, 2.15, 3, 2, frame="sash_w", sill="stone", fw=0.12, bar=0.09)
                H.curtained(k, side, p, a, z + 0.95, w - 1.35, 2.15, i * 3 + f * 7 + (side == "+x") * 5)
        for i in range(nb + 1):                          # 煉瓦の付け柱（最上階まで通す）
            a = a0 + w * i
            k.wall("brick_hi", side, p, max(a0, a - 0.45), min(a1, a + 0.45), -0.05, 0.32, zf, zt - 0.35)
    for z, h, d in ((zf + fl - 0.05, 0.42, 0.40), (zt - 0.40, 0.72, 0.42)):
        band(k, "stone", x0, x1, y0, y1, z, z + h, d)
    # 屋上: 会社の色の縁・塔屋・空調・会社の印の看板
    k.box("deck", x0 + 0.05, x1 - 0.05, y0 + 0.05, y1 - 0.05, zt + 0.25, zt + 0.42)
    parapet(k, grow((x0, x1, y0, y1), 0.42), zt + 0.32, zt + 1.22, "stone", "c1", t=0.5, out=0.10, cap_h=0.52)
    zr = zt + 0.42
    k.box("brick", 13.0, 19.0, 9.4, 14.0, zr - 0.02, zr + 2.9)
    band(k, "stone", 13.0, 19.0, 9.4, 14.0, zr + 2.9, zr + 3.15, 0.18)
    k.wall("door", "+x", 19.0, 11.0, 12.2, -0.05, 0.05, zr, zr + 2.1)
    k.wall("glass_lo", "+y", 14.0, 14.6, 17.4, -0.05, 0.05, zr + 1.0, zr + 2.1)
    hvac(k, 23.0, 27.4, 10.0, 12.2, zr, zr + 1.6, 2)
    hvac(k, 39.6, 44.0, 9.4, 11.6, zr, zr + 1.6, 2)
    for x in (31.2, 33.4, 35.6):                         # 看板の骨組み（印は、屋上の手前の縁に立てる）
        k.bar("iron", (x, 17.6, zr), (x, 17.6, zr + 5.4), 0.22)
        k.bar("iron", (x, 15.2, zr), (x, 17.5, zr + 4.6), 0.18)
    k.box("iron", 30.4, 36.4, 17.45, 17.75, zr + 0.8, zr + 1.0)
    emblem(k, "+y", 17.70, 33.4, zr + 1.75, 4.2)
    # 新しい玄関（右の庭に面する）
    xe = x0 + (x1 - x0) / 11 * 7.5
    k.wall("stone", "+y", y1, xe - 5.0, xe + 5.0, -0.05, 0.42, zf - 0.02, zf + fl - 0.1)
    for i, a in enumerate(spread(xe - 4.5, xe + 4.5, 5)):
        k.wall("glass_lo", "+y", y1, a - 0.75, a + 0.75, 0.0, 0.46, zf, zf + 2.1)
        k.wall("glass_hi", "+y", y1, a - 0.75, a + 0.75, 0.0, 0.46, zf + 2.2, zf + 3.0)
    steps(k, "+y", y1 + 0.3, xe, 9.6, 3, zf - Z0)
    k.wall("c1", "+y", y1, xe - 5.6, xe + 5.6, 0.0, 3.4, zf + 3.22, zf + 3.74)
    for s in (-1, 1):
        k.rod("stone", xe + s * 4.9, y1 + 2.9, Z0 - 0.02, zf + 3.24, 0.26, n=14)
    # 渡り廊下（事務所の裏と社屋）
    k.box("brick", 10.6, 15.4, 20.9, 25.1, 0, 6.6)
    k.box("stone", 10.45, 15.55, 21.35, 24.2, 6.6, 6.85)
    # 庭と車寄せ
    k.box("asphalt", 23.6, 50.6, 28.4, 35.2, 0, Z0 + 0.04)
    k.box("asphalt", 41.0, 47.4, 35.18, S - 0.05, 0, Z0 + 0.035)
    for i in range(6):
        k.box("line", 24.6 + i * 2.7, 24.8 + i * 2.7, 30.2, 35.0, 0, Z0 + 0.06)
    for x, c in ((26.05, 3), (31.45, 1), (34.15, 0)):
        car(P, m, x, 32.8, (0, -1), f"car{c}")
    car(P, m, 45.6, 41.6, (0, -1), "car4")
    bed(k, 22.6, 39.8, 37.0, 50.2)
    bed(k, 1.6, 9.2, 40.0, 50.2)
    bed(k, 48.4, 51.6, 37.0, 50.2)
    H.round_bed(k, 32.6, 43.6, 2.6, "flower2", 0.48)
    wall_gate(k, [(XD - 3.0, XD + 3.0), (40.4, 48.0)])
    for i in range(2):
        flag(k, 17.4 + i * 3.4, 49.0, 9.6)
    big_tree(k, P, m, 2)
    for i, (x, y, h, r) in enumerate(((5.0, 45.2, 6.8, 2.3), (37.0, 40.2, 6.2, 2.1), (36.6, 47.6, 6.0, 2.0), (50.0, 41.0, 5.4, 1.6), (50.0, 47.0, 5.4, 1.6),
                                      (4.0, 12.0, 8.4, 2.6), (4.0, 19.4, 7.4, 2.4))):
        tree(k, P, m, x, y, h, r, 60 + i)
    for i, r in enumerate(((5.4, 10.0, 36.5, 37.6), (16.0, 20.6, 36.5, 37.6), (22.0, 28.6, 21.9, 23.0), (41.6, 46.8, 21.9, 23.0))):
        hedge(P, m, *r, 0.95, 80 + i)
    for x, y in ((9.6, 43.4), (16.4, 43.4), (40.2, 36.2), (22.2, 36.2)):
        lamp(k, x, y)


# ---------- 3 段目: 敷地いっぱいの高い本社 ----------
def curtain(k, side, p, a0, a1, z0, floors, fl, nb, seed, pier="white", pw=0.62, pd=0.42, sp="unit_d"):
    """高い棟の外壁: 通しの白い柱の間に、階ごとのガラスと、暗い床の帯"""
    rnd = random.Random(seed)
    w = (a1 - a0) / nb
    for f in range(floors):
        z = z0 + f * fl
        blind = rnd.randrange(nb) if rnd.random() < 0.6 else -9
        for i, a in enumerate(spread(a0, a1, nb)):
            k.wall(f"cw{rnd.randrange(4)}", side, p, a - w / 2 + 0.02, a + w / 2 - 0.02, -0.1, 0.05, z + 0.75, z + fl)
            if blind <= i < blind + 2:
                k.wall("blind", side, p, a - w / 2 + 0.05, a + w / 2 - 0.05, 0.0, 0.08, z + 0.75 + (fl - 0.75) * 0.45, z + fl)
            k.wall("trim", side, p, a - 0.05, a + 0.05, 0.0, 0.12, z + 0.75, z + fl)
        k.wall(sp, side, p, a0, a1, -0.1, 0.10, z, z + 0.75)
    for i in range(nb + 1):
        a = a0 + w * i
        k.wall(pier, side, p, max(a0, a - pw / 2), min(a1, a + pw / 2), -0.1, pd, z0, z0 + floors * fl)


def corner(k, mt, x, y, z0, z1, d, w=0.5):
    """+y の面と +x の面の角の柱（2 面の柱の間の欠けを埋める）"""
    k.box(mt, x - w, x + d, y - w, y + d, z0, z1)


def stage3(k, P, m):
    base(k, "paving")
    office(k)
    # 高い棟（15m 角、屋上 29.0m。手前の 11m 角だけ 32.7m まで上げる）
    tx0, tx1, ty0, ty1 = 10.5, 25.5, 9.5, 24.5             # 柱と帯の出（0.66m）も、奥の升 (0, 0) の中に収める
    zt, fl = 29.0, 3.6
    z1 = zt - 7 * fl                                     # 1 階の上（4.0m）
    k.box("unit_d", tx0, tx1, ty0, ty1, 0, zt)
    k.box("stone_d", tx0 - 0.3, tx1 + 0.3, ty0 - 0.3, ty1 + 0.3, 0, 0.8)
    curtain(k, "+y", ty1, tx0 + 3.4, tx1, z1, 7, fl, 5, 5)
    curtain(k, "+x", tx1, ty0, ty1, z1, 7, fl, 6, 6)
    corner(k, "white", tx1, ty1, 0.8, zt - 0.2, 0.46)
    k.box("white", tx0 - 0.12, tx1 + 0.49, ty0 - 0.12, ty1 + 0.49, zt - 0.22, zt + 0.06)
    k.box("brick", tx0 - 0.1, tx0 + 3.42, ty1 - 5.0, ty1 + 0.55, 0, zt + 0.45)      # 煉瓦の階段室（事務所の壁の色を引き継ぐ）
    for f in range(1, 8):
        k.wall("glass_lo", "+y", ty1 + 0.55, tx0 + 1.2, tx0 + 2.2, -0.1, 0.03, z1 + (f - 1) * fl + 1.0, z1 + (f - 1) * fl + 2.9)
    k.box("deck", tx0 + 0.02, tx1 - 0.02, ty0 + 0.02, ty1 - 0.02, zt - 0.1, zt + 0.08)
    parapet(k, (tx0, tx1, ty0, ty1), zt, zt + 0.55, "white", "white", t=0.5, out=0.12)
    ux0, uy0, zu = 14.5, 13.4, 32.7
    k.box("unit_d", ux0, tx1 + 0.30, uy0, ty1 + 0.30, zt, zu - 0.7)
    k.box("c1", ux0 - 0.02, tx1 + 0.52, uy0 - 0.02, ty1 + 0.52, zt + 0.62, zu - 0.35)     # 最上部の会社の色の帯
    k.box("white", ux0 - 0.10, tx1 + 0.66, uy0 - 0.10, ty1 + 0.66, zu - 0.35, zu)
    k.box("white", ux0 - 0.06, tx1 + 0.60, uy0 - 0.06, ty1 + 0.60, zt + 0.30, zt + 0.62)
    k.box("deck", ux0 + 0.35, tx1 + 0.2, uy0 + 0.35, ty1 + 0.2, zu - 0.1, zu + 0.03)
    for side, p, a in (("+y", ty1 + 0.52, (ux0 + tx1) / 2 + 0.25), ("+x", tx1 + 0.52, (uy0 + ty1) / 2 + 0.25)):
        for v in (0.0, 1.0):                            # 帯の上の印（右上がりの白い 2 本）
            f = (lambda u: a - 1.6 + u) if side == "+y" else (lambda u: a + 1.6 - u)
            z = zt + 0.86 + v
            k.prism("white", side, p, [(f(0), z), (f(3.2), z + 0.42), (f(3.2), z + 1.02), (f(0), z + 0.60)], -0.05, 0.10)
    hvac(k, 16.1, 20.9, 14.8, 17.4, zu, zu + 1.3, 3)
    k.box("white", 21.8, 24.6, 14.8, 18.6, zu - 0.05, zu + 1.5)
    k.wall("unit_d", "+y", 18.6, 22.6, 23.8, -0.05, 0.05, zu + 0.05, zu + 1.3)
    k.box("unit", 16.6, 18.0, 20.4, 22.6, zu, zu + 0.5)
    hvac(k, 11.6, 13.8, 10.8, 14.4, zt + 0.08, zt + 1.3, 1)
    # 中層の棟（右奥。5 階、18.6m）
    mx0, mx1, my0, my1, zm = 25.5, 50.0, 8.6, 22.6, 18.4
    k.box("unit_d", mx0, mx1, my0, my1, 0, zm)
    k.box("stone_d", mx0, mx1 + 0.3, my0 - 0.3, my1 + 0.3, 0, 0.78)
    curtain(k, "+y", my1, mx0, mx1, z1, 4, fl, 8, 11, "stone", 0.8, 0.40)
    curtain(k, "+x", mx1, my0, my1, z1, 4, fl, 5, 12, "stone", 0.8, 0.40)
    corner(k, "stone", mx1, my1, 0.8, zm, 0.44)
    k.box("stone", mx1 - 0.2, mx1 + 0.12, my0, my1, 0.8, z1 + 0.1)          # 1 階（石の壁に窓）
    for a in spread(my0, my1, 5):
        window(k, "+x", mx1 + 0.12, a, 1.5, 1.7, 1.9, 2, 1, frame="sash", sill="stone")
    k.box("deck", mx0 + 0.05, mx1 - 0.05, my0 + 0.05, my1 - 0.05, zm - 0.1, zm + 0.1)
    parapet(k, (mx0 + 0.45, mx1 + 0.42, my0, my1 + 0.42), zm, zm + 0.95, "stone", "c1", t=0.5, out=0.10, cap_h=0.52)
    hvac(k, 30.0, 36.4, 10.6, 13.6, zm + 0.1, zm + 1.9, 3)
    hvac(k, 39.0, 43.2, 10.6, 13.2, zm + 0.1, zm + 1.7, 2)
    k.box("stone", 45.2, 48.6, 10.4, 15.0, zm + 0.05, zm + 2.8)
    band(k, "white", 45.2, 48.6, 10.4, 15.0, zm + 2.8, zm + 3.0, 0.15)
    k.wall("unit_d", "+y", 15.0, 46.2, 47.4, -0.05, 0.05, zm + 0.1, zm + 2.2)
    # 低層の広間（右手前。2 階、9.4m。屋上は庭）
    lx0, lx1, ly0, ly1, zl = 29.4, 50.4, 22.9, 42.6, 9.0
    k.box("brick", lx0, lx1, ly0, ly1, 0, zl)
    k.box("stone_d", lx0 - 0.2, lx1 + 0.2, ly0, ly1 + 0.2, 0, 0.6)
    for side, p, a0, a1, nb in (("+y", ly1, lx0, lx1, 6), ("+x", lx1, ly0, ly1, 6)):
        w = (a1 - a0) / nb
        for i, a in enumerate(spread(a0, a1, nb)):
            for z, h in ((0.6, 3.5), (4.9, 3.0)):
                k.wall(f"cw{(i * 3 + int(z)) % 4}", side, p, a - w / 2 + 0.5, a + w / 2 - 0.5, -0.1, 0.03, z, z + h)
                for c in (-1, 0, 1):
                    k.wall("sash_w", side, p, a + c * (w - 1.1) / 3 - 0.06 + (c == 0) * 0.0, a + c * (w - 1.1) / 3 + 0.06, 0.0, 0.09, z, z + h + 0.012)
                k.wall("sash_w", side, p, a - w / 2 + 0.5, a + w / 2 - 0.5, 0.0, 0.075, z + h * 0.68, z + h * 0.68 + 0.12)
        for i in range(nb + 1):
            a = a0 + w * i
            k.wall("brick_hi", side, p, max(a0, a - 0.5), min(a1, a + 0.5), -0.05, 0.36, 0.6, zl - 0.4)
    corner(k, "brick_hi", lx1, ly1, 0.6, zl - 0.4, 0.40)
    band(k, "stone", lx0, lx1, ly0 + 0.5, ly1, 4.15, 4.65, 0.42)
    band(k, "stone", lx0, lx1, ly0 + 0.5, ly1, zl - 0.55, zl + 0.02, 0.44)
    k.box("paving", lx0 + 0.1, lx1 - 0.1, ly0 + 0.1, ly1 - 0.1, zl - 0.05, zl + 0.12)
    parapet(k, grow((lx0, lx1, ly0 + 0.5, ly1), 0.42), zl, zl + 0.95, "stone", "c1", t=0.45, out=0.08, cap_h=0.42)
    for a0, a1, b0, b1 in ((31.0, 38.6, 26.0, 32.6), (41.2, 48.8, 26.0, 32.6), (31.0, 38.6, 35.4, 41.0), (41.2, 48.8, 35.4, 41.0)):
        k.box("stone", a0, a1, b0, b1, zl, zl + 0.42)
        k.box("lawn", a0 + 0.3, a1 - 0.3, b0 + 0.3, b1 - 0.3, zl, zl + 0.50)
    for i, (x, y, r) in enumerate(((32.8, 28.0, 1.2), (36.6, 30.6, 1.0), (43.2, 27.6, 1.0), (46.8, 30.4, 1.3), (33.0, 38.6, 1.1), (46.6, 38.8, 1.2), (43.0, 37.0, 0.9))):
        foliage(P, m[f"leaf{i % 2}"], x, y, zl + 0.45 + r * 0.7, r, 130 + i)
    # 正面の玄関（広間の +y の面）: 会社の色の大きな庇
    xe = (lx0 + lx1) / 2
    k.wall("dark", "+y", ly1, xe - 3.2, xe + 3.2, 0.0, 0.40, 0.62, 3.9)
    for a in spread(xe - 3.0, xe + 3.0, 4):
        k.wall("glass_hi", "+y", ly1, a - 0.66, a + 0.66, 0.0, 0.46, 0.66, 3.7)
    steps(k, "+y", ly1 + 0.2, xe, 8.0, 2, 0.4)
    k.wall("c1", "+y", ly1, xe - 6.4, xe + 6.4, 0.0, 4.4, 4.22, 4.80)
    for s in (-1, 1):
        k.rod("pole", xe + s * 5.6, ly1 + 3.7, Z0 - 0.02, 4.24, 0.24, n=14)
    # 事務所と新しい棟の間のガラスの広間
    k.box("glass_lo", 21.0, 29.3, 25.6, 34.0, 0, 5.6)
    k.box("white", 20.98, 29.38, 25.0, 34.2, 5.6, 5.95)
    for x in (22.2, 24.2, 26.2, 28.2):
        k.box("sky", x - 0.75, x + 0.75, 26.4, 33.0, 5.9, 6.05)
    for x in spread(21.0, 29.4, 5):
        k.wall("white", "+y", 34.0, x - 0.09, x + 0.09, -0.02, 0.12, Z0, 5.62)
    k.wall("dark", "+y", 34.0, 24.0, 26.4, -0.02, 0.06, Z0, 2.6)
    # 広場
    k.box("asphalt", 30.6, S - 0.05, 47.4, S - 0.05, 0, Z0 + 0.04)
    for x, c in ((36.4, 3), (43.4, 1)):
        car(P, m, x, 49.8, (1, 0), f"car{c}")
    bed(k, 1.4, 9.4, 40.4, 47.0)
    bed(k, 17.0, 21.8, 40.4, 47.0)
    for y in (41.4, 45.2):
        k.box("flower", 17.7, 21.1, y, y + 0.9, 0, Z0 + 0.42)
    H.round_bed(k, 26.0, 44.6, 2.9)
    big_tree(k, P, m, 3)
    tree(k, P, m, 4.6, 43.8, 7.6, 2.6, 64)
    for x in (14.4, 17.8, 21.2):
        flag(k, x, 50.0, 10.4)
    k.box("brick", 2.0, 9.6, 49.4, 50.3, 0, 1.9)          # 社名の代わりに印を付けた低い壁
    k.box("stone", 1.8, 9.8, 49.2, 50.5, 1.9, 2.15)
    emblem(k, "+y", 50.3, 4.2, 0.55, 1.1)
    k.wall("c1", "+y", 50.3, 5.4, 9.0, 0.0, 0.09, 0.85, 1.3)
    for i, r in enumerate(((5.4, 10.0, 36.5, 37.6), (16.0, 20.6, 36.5, 37.6))):
        hedge(P, m, *r, 0.95, 80 + i)
    for i, y in enumerate((26.6, 32.6, 38.6)):
        tree(k, P, m, 51.35, y, 4.8, 0.95, 90 + i)
    for i, (x, y) in enumerate(((5.0, 5.0), (5.4, 12.6), (5.0, 19.6))):
        tree(k, P, m, x, y, 9.0, 2.7, 100 + i)
    for x, y in ((9.9, 39.4), (16.2, 39.4), (29.6, 45.6)):
        lamp(k, x, y)
