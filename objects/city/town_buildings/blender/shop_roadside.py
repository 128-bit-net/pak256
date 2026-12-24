"""街道沿いの商店（1950 年〜。pak256_shop_roadside）の Blender モデル。MIT License。#1046。

変種は summer・winter と、向きの番号を付けた summer_<n>・winter_<n>（n = 0〜7。回し方は turns.py）。敷地は site_shop_era.py。
- 谷へ下る 2 枚の羽のバタフライ屋根・前へ倒れたショーウィンドウ・青緑の腰壁・星の看板の柱。冬の雪は屋根の谷に厚く溜まる。
- 番号 4〜7 は、裏の角へ下る谷を挟んで、2 枚の羽が 2 つの道へせり上がる L 字。入り隅に 45° の入口。
"""
import math

import turns
from common import G, box
from parts import _make_consistent, ac_unit, bmat, light_inside, mesh_obj, snow_cap, snow_mat, wbox
from parts_corner import outset, poly
from parts_facade import base_mats, bricks, panes, turned
from parts_roof_planes import beam, deck, extrude, grid_sheet, poly_top, root, shed_walls, winter, winter_touch
from parts_shopfront import badge, disc, slanted_glass, star

CELL = 256
ORIGIN_Y = 192
VARIANTS = turns.variants(("summer", "winter"))

X0, X1, Y0, Y1 = -5.6, 5.9, -4.6, 2.8     # 壁
VX, VZ = -1.7, 4.0                     # 屋根の谷
KL, KR = 0.40, 0.29                       # 左・右の羽の勾配
RX0, RX1, RY0, RY1 = -6.9, 7.1, -5.0, 4.25  # 屋根の端
GT = 3.05                                 # ショーウィンドウの上端

# 角の形（番号 4〜7。番号 4 の向き）
CO, CI, CF = -7.4, -1.0, 6.2                 # 裏の壁・入り隅の壁・翼の端（x と y で同じ）
CLEG = 2.8                                 # 入り隅の 45° の入口
CPLAN = [(CO, CO), (CF, CO), (CF, CI), (CI + CLEG, CI), (CI, CI + CLEG), (CI, CF), (CO, CF)]
CZ, CK = 3.4, 0.21                         # 裏の角の屋根の高さ・勾配
CRA, CRB, CRF = CO - 0.45, CI + 1.35, CF + 1.15  # 屋根の端（裏・庭の側・道の側）
CSIGN = {4: (-9.9, 10.6)}                  # 看板。番号 4 は入口の正面を空けて左の端、5〜7 は街角
CSTREET = (10.4, 10.4)


def build(variant):
    season, n = turns.split(variant)
    P = root("shop_roadside")
    (corner if turns.is_corner(n) else straight)(P, season, n)
    return turns.turn(P, n)


def mats(P):
    """材質（角の形も同じ物を使う）"""
    m = base_mats(P, (0.90, 0.84, 0.68), sash=(0.70, 0.70, 0.67), trim=(0.82, 0.81, 0.76), metal=0.2)
    m["g_lo"] = bmat("shopglass_lo", (0.10, 0.15, 0.18), P, rough=0.08, spec=0.5)
    m["g_hi"] = bmat("shopglass_hi", (0.24, 0.32, 0.37), P, rough=0.08, spec=0.5)
    aqua = bmat("aqua", (0.20, 0.50, 0.47), P, rough=0.6, noise=(2.2, 0.05), grime=(0.12, 0.3, 1.1))
    coral = bmat("coral", (0.66, 0.135, 0.075), P, rough=0.5)
    yellow = bmat("yellow", (0.88, 0.58, 0.10), P, rough=0.5)
    roof = bmat("gravelroof", (0.60, 0.56, 0.48), P, rough=0.95, noise=(1.2, 0.07), bump=(20, 0.25))
    batten = bmat("batten", (0.46, 0.43, 0.37), P, rough=0.8)
    white = bmat("fasciawhite", (0.84, 0.83, 0.79), P, rough=0.5)
    flag = bmat("flagstone", (0.42, 0.31, 0.225), P, rough=0.9, noise=(1.5, 0.12), bump=(40, 0.3))
    bricks(flag, P, 1.1, 0.62, 0.22, 1.25)
    steel = bmat("signsteel", (0.52, 0.53, 0.54), P, rough=0.4, metal=0.4)
    goods = [bmat(f"goods{i}", c, P, rough=0.7) for i, c in enumerate(
        ((0.62, 0.13, 0.08), (0.80, 0.62, 0.20), (0.12, 0.33, 0.45), (0.72, 0.66, 0.54), (0.20, 0.38, 0.16)))]
    return m, aqua, coral, yellow, roof, batten, white, flag, steel, goods


def zr(x):
    """屋根の下の面の高さ"""
    return VZ + (VX - x) * KL if x < VX else VZ + (x - VX) * KR


def roof_snow(P, snow):
    """屋根の雪。谷に厚く（約 0.75m）溜まり、羽の先へ薄く（約 0.16m）なる。縁の白い帯は見せる"""
    xs = [RX0 + 0.12] + [VX + d for d in (-4.2, -3.2, -2.4, -1.7, -1.1, -0.6, -0.2, 0.2, 0.6, 1.1, 1.7, 2.4, 3.2, 4.4, 5.6, 7.2)] + [RX1 - 0.12]

    def top(x):
        d = abs(x - VX)
        return zr(x) + 0.42 + 0.60 * math.exp(-(d / 1.6) ** 2)

    for dy, dz in ((0.08, -0.10), (0.26, 0.0)):                              # 縁は 1 段低くして丸く見せる
        v, f = [], []
        for x in xs:
            v += [G(x, y, z) for z in (zr(x) + 0.12, top(x) + dz) for y in (RY0 + dy, RY1 - dy)]
        for k in range(len(xs) - 1):
            a, b = 4 * k, 4 * k + 4
            f += [(a, b, b + 1, a + 1), (a + 2, a + 3, b + 3, b + 2), (a, a + 2, b + 2, b), (a + 1, b + 1, b + 3, a + 3)]
        n = 4 * len(xs) - 4
        f += [(0, 1, 3, 2), (n, n + 2, n + 3, n + 1)]
        _make_consistent(mesh_obj("snowroof", v, f, snow, P))


def sign(P, m, aqua, coral, yellow, white, flag, steel, sx, sy):
    # 看板の柱: 2 本の鉄柱、珊瑚色の横長の板、青緑の円に黄色い星
    for x in (sx - 0.55, sx + 0.55):
        box("pole", x - 0.12, x + 0.12, sy - 0.12, sy + 0.12, 0.0, 7.4, steel, parent=P)
    box("polebase", sx - 1.0, sx + 1.0, sy - 0.5, sy + 0.5, 0.0, 0.45, flag, parent=P)
    extrude("board", [(sx - 1.75, 4.55), (sx + 1.35, 4.25), (sx + 1.75, 5.55), (sx - 1.35, 5.75)], "y", sy - 0.2, sy + 0.2, coral, P)
    for z, w in ((5.18, 2.0), (4.80, 1.3)):
        wbox(P, "+y", sy + 0.2, sx - w / 2, sx + w / 2, -0.02, 0.05, z - 0.09, z + 0.09, white, name="boardline")
    badge(P, "disc_rim", disc(1.42), "+y", sx, 7.15, sy - 0.24, sy + 0.24, white)
    badge(P, "disc", disc(1.24), "+y", sx, 7.15, sy - 0.2, sy + 0.28, aqua)
    badge(P, "star", star(1.12, 0.48), "+y", sx, 7.15, sy + 0.1, sy + 0.36, yellow, "warm", 0.42)


def sign_back(P, m, aqua, yellow, sx, sy):
    """看板の裏（-y の面）の円と星。どの番号でも、画面に見える面に星がある"""
    def make():
        badge(P, "disc", disc(1.24), "+y", 0.0, 7.15, 0.2, 0.28, aqua)
        badge(P, "star", star(1.12, 0.48), "+y", 0.0, 7.15, 0.1, 0.36, yellow, "warm", 0.42)
    turned(P, (sx, sy), 180, make)


def sign_snow(P, snow, sx, sy):
    """看板の台・板・円の上の雪"""
    snow_cap("snowBase", P, sx - 1.0, sx + 1.0, sy - 0.5, sy + 0.5, 0.45, 0.12, snow)
    for t0, t1, r in ((60, 120, 1.42),):                              # 看板の円の上
        extrude("snowDisc", [(sx + (r + d) * math.cos(math.radians(t)), 7.15 + (r + d) * math.sin(math.radians(t)))
                             for d, ts in ((-0.02, range(t0, t1 + 1, 10)), (0.14, range(t1 - 6, t0 + 5, -12))) for t in ts],
                "y", sy - 0.24, sy + 0.24, snow, P)
    beam("snowBoard", (sx - 1.3, sy, 5.80), (sx + 1.7, sy, 5.62), 0.38, 0.12, snow, P)


def straight(P, season, n):
    """番号 0〜3 の形（正面 +y）"""
    m, aqua, coral, yellow, roof, batten, white, flag, steel, goods = mats(P)

    # 壁: 谷を挟む 2 つの台形
    box("plinth", X0 - 0.04, X1 + 0.04, Y0 - 0.04, Y1 + 0.04, 0, 0.3, m["stone"], parent=P)
    shed_walls("wall_l", "y", X0, VX, Y0, Y1, 0.25, zr(X0), zr(VX), m["wall"], P)
    shed_walls("wall_r", "y", VX, X1, Y0, Y1, 0.25, zr(VX), zr(X1), m["wall"], P)
    wbox(P, "+x", X1, Y0 + 0.02, Y1 - 1.25, -0.02, 0.06, 0.3, 3.0, aqua, name="aqua")

    # 屋根: 谷から両側へ上がる 2 枚。縁は厚い白の帯と、下の細い珊瑚色の線
    for nm, xe in (("l", RX0), ("r", RX1)):
        ze = zr(xe) + 0.14
        zv = VZ + 0.14
        pl = deck("roof_" + nm, [(VX, RY0, zv), (VX, RY1, zv), (xe, RY1, ze), (xe, RY0, ze)], roof, P, -0.12, 0.10)
        w, ln = RY1 - RY0, pl.ts((xe, RY0, ze))[1]
        for i in range(1, 6):                # 谷へ流れる桟（1.5m ごと）
            pl.slab("batten", w * i / 6 - 0.09, w * i / 6 + 0.09, 0.3, ln - 0.1, 0.09, 0.22, batten, P)
        for y, s in ((RY0, -1), (RY1, 1)):
            beam("fas", (VX, y, zv), (xe, y, ze), 0.14, 0.46, white, P)
            beam("fasline", (VX, y + 0.05 * s, zv - 0.31), (xe, y + 0.05 * s, ze - 0.31), 0.18, 0.18, coral, P)
        beam("fas_e", (xe, RY0 - 0.08, ze), (xe, RY1 + 0.08, ze), 0.16, 0.48, white, P)
        beam("fasline_e", (xe, RY0 - 0.14, ze - 0.32), (xe, RY1 + 0.14, ze - 0.32), 0.2, 0.18, coral, P)
    beam("valley", (VX, RY0 + 0.1, VZ + 0.22), (VX, RY1 - 0.1, VZ + 0.22), 0.5, 0.08, m["gut"], P)

    # 屋根の右の羽の奥: 冷房の箱（台で水平に）と排気の筒
    box("rt_unit", 2.0, 3.7, -3.9, -2.4, zr(2.0) + 0.1, zr(3.7) + 1.15, m["trim"], parent=P)
    box("rt_grille", 2.25, 3.45, -2.42, -2.36, zr(3.7) + 0.42, zr(3.7) + 0.95, m["g_lo"], parent=P)
    box("rt_grille", 3.68, 3.74, -3.65, -2.65, zr(3.7) + 0.42, zr(3.7) + 0.95, m["g_lo"], parent=P)

    # 店先: 左に倒れたガラス、その右に縦の戸口、右の端に石積みの袖
    slanted_glass(P, X0 + 0.15, 1.0, Y1, 0.5, Y1 + 0.95, GT, 5, m, white, goods, lit=(0, 1, 2, 3, 4))
    box("sill", X0 + 0.05, 1.05, Y1 - 0.05, Y1 + 0.16, 0.0, 0.5, flag, parent=P)
    box("head", X0 + 0.05, 3.55, Y1 - 0.05, Y1 + 1.05, GT, GT + 0.2, coral, parent=P)
    panes(P, "+y", Y1, 1.3, 3.3, 0.32, GT - 0.15, 2, m, lit=(0, 1), split=0.62)
    for a in (2.12, 2.48):
        wbox(P, "+y", Y1, a - 0.05, a + 0.05, 0.05, 0.14, 1.1, 1.9, yellow, name="pull")
    b2 = set(P.children)
    wbox(P, "+y", Y1, 1.1, 3.5, 0.0, 1.2, 0.0, 0.2, m["stone"], name="step")
    light_inside(P, b2, "+y", 1.5, 3.1, None, None, {m["stone"]: "floor"}, Y1 + 0.25, Y1 + 0.95)
    box("pier", 3.6, X1 + 0.16, Y1 - 1.2, Y1 + 0.35, 0.0, zr(3.6) - 0.02, flag, parent=P)

    # 店先の上の高窓: 屋根の傾きに沿う台形のガラス
    for i, (a, b) in enumerate(((-5.3, -3.7), (-3.5, -2.2), (0.0, 1.6), (1.8, 3.4))):
        lo = GT + 0.42
        prof = [(a, lo), (b, lo), (b, zr(b) - 0.22), (a, zr(a) - 0.22)]
        if min(zr(a), zr(b)) - 0.22 - lo < 0.15:
            continue
        extrude("cl_fr", [(a - 0.12, lo - 0.1), (b + 0.12, lo - 0.1), (b + 0.12, zr(b) - 0.12), (a - 0.12, zr(a) - 0.12)], "y", Y1 - 0.05, Y1 + 0.05, m["sash"], P)
        extrude("cl_gl", prof, "y", Y1 - 0.05, Y1 + 0.07, m["g_hi"], P)

    # 右の面: 横長の高窓・勝手口・室外機
    panes(P, "+x", X1 + 0.06, -3.9, -0.2, 1.75, 2.65, 4, m, lit=(2,), split=0.5)
    wbox(P, "+x", X1 + 0.06, 0.3, 1.3, -0.02, 0.06, 0.3, 2.55, white, name="bdoor_f")
    wbox(P, "+x", X1 + 0.06, 0.4, 1.2, -0.02, 0.09, 0.3, 2.45, coral, name="bdoor")
    ac_unit(P, "+x", X1 + 0.06, -3.2, m["trim"], m["g_lo"])
    # 裏と左（番号 1〜3 で画面に出る面）: 青緑の腰壁・横長の高窓・珊瑚色の勝手口・室外機
    wbox(P, "-y", Y0, X0 + 0.02, X1 - 0.02, -0.02, 0.06, 0.3, 1.5, aqua, name="aquab")
    panes(P, "-y", Y0, X0 + 0.7, -1.1, 1.75, 2.65, 4, m, lit=(1,), split=0.5)
    panes(P, "-y", Y0, 2.2, X1 - 0.6, 1.75, 2.85, 3, m, lit=(2,), split=0.5)
    wbox(P, "-x", X0, Y0 + 0.02, Y1 - 0.3, -0.02, 0.06, 0.3, 3.0, aqua, name="aqua")
    panes(P, "-x", X0 - 0.06, Y0 + 0.7, -0.6, 1.65, 2.65, 3, m, lit=(1,), split=0.5)
    panes(P, "-x", X0, Y0 + 0.7, Y1 - 0.8, 3.75, 4.75, 5, m, lit=(3,), light="warm_dim", split=0.45)
    for side, p, a in (("-y", Y0, 0.6), ("-x", X0 - 0.06, 1.0)):
        wbox(P, side, p, a - 0.6, a + 0.6, -0.02, 0.10, 0.3, 2.6, white, name="bdoor_f")
        wbox(P, side, p, a - 0.46, a + 0.46, -0.03, 0.13, 0.3, 2.48, coral, name="bdoor")
        wbox(P, side, p, a - 0.8, a + 0.8, 0.0, 0.9, 0.0, 0.27, m["stone"], name="bstep")
    for a in (-2.4, 3.6):
        ac_unit(P, "-y", Y0 - 0.06, a, m["trim"], m["g_lo"])
    # 張り出した屋根を支える細い柱（V 字）
    for x in (5.0, 6.6):
        beam("vpost", (5.8, RY1 - 0.35, 0.0), (x, RY1 - 0.35, zr(x) - 0.02), 0.16, 0.16, white, P)

    sx, sy = -8.9, 7.6                    # 影が屋根に落ちない所
    sign(P, m, aqua, coral, yellow, white, flag, steel, sx, sy)
    sign_back(P, m, aqua, yellow, sx, sy)
    if season == "winter":
        snow = snow_mat(P)
        roof_snow(P, snow)
        snow_cap("snowUnit", P, 2.0, 3.7, -3.9, -2.4, zr(3.7) + 1.13, 0.2, snow)
        sign_snow(P, snow, sx, sy)


# ---------- 角の形（番号 4〜7） ----------
def corner_zr(t):
    """屋根の下の面の高さ（t = x と y の大きい方）"""
    return CZ + (t - CO) * CK


def front(P, sg, m, aqua, coral, white, flag, goods, lit):
    """庭に向いた店先（入り隅を原点に、+y の面。sg = 伸びる向き）: 倒れたガラス・石の袖・高窓・V 字の柱"""
    def r(a, b):
        return sorted((sg * a, sg * b))
    a0, a1 = r(CLEG + 0.15, 5.65)
    slanted_glass(P, a0, a1, 0.0, 0.5, 0.85, GT, 3, m, white, goods, lit=lit)
    box("sill", a0 - 0.1, a1 + 0.1, -0.05, 0.16, 0.0, 0.5, flag, parent=P)
    box("head", a0 - 0.1, a1 + 0.1, -0.05, 0.95, GT, GT + 0.2, coral, parent=P)
    b0, b1 = r(5.75, CF - CI + 0.16)
    box("pier", b0, b1, -1.2, 0.35, 0.0, corner_zr(CI + 5.75) - 0.02, flag, parent=P)
    for u, v in ((CLEG + 0.2, 4.1), (4.35, 5.55)):
        lo = GT + 0.42
        fr = [(sg * (u - 0.1), lo - 0.1), (sg * (v + 0.1), lo - 0.1), (sg * (v + 0.1), corner_zr(CI + v) - 0.12), (sg * (u - 0.1), corner_zr(CI + u) - 0.12)]
        gl = [(sg * u, lo), (sg * v, lo), (sg * v, corner_zr(CI + v) - 0.24), (sg * u, corner_zr(CI + u) - 0.24)]
        extrude("cl_fr", fr, "y", -0.05, 0.05, m["sash"], P)
        extrude("cl_gl", gl, "y", -0.05, 0.07, m["g_hi"], P)
    for x in (6.9, 8.1):
        beam("vpost", (sg * 7.5, 0.95, 0.0), (sg * x, 0.95, corner_zr(CI + x) - 0.02), 0.16, 0.16, white, P)


def entry(P, m, coral, yellow):
    w = CLEG / 2 ** 0.5
    panes(P, "+y", w, -1.75, -1.05, 0.32, GT - 0.15, 1, m, split=0.62)
    panes(P, "+y", w, 1.05, 1.75, 0.32, GT - 0.15, 1, m, split=0.62)
    panes(P, "+y", w, -0.93, 0.93, 0.32, GT - 0.15, 2, m, lit=(0, 1), split=0.62)
    for a in (-0.18, 0.18):
        wbox(P, "+y", w, a - 0.05, a + 0.05, 0.05, 0.14, 1.1, 1.9, yellow, name="pull")
    box("canopy", -2.0, 2.0, w - 0.1, w + 1.15, GT + 0.0, GT + 0.22, coral, parent=P)
    b = set(P.children)
    wbox(P, "+y", w, -1.7, 1.7, 0.0, 1.3, 0.0, 0.2, m["stone"], name="step")
    light_inside(P, b, "+y", -0.8, 0.8, None, None, {m["stone"]: "floor"}, w + 0.3, w + 1.0)


def corner(P, season, n):
    """番号 4 の向き（+y と +x が道）で作る"""
    m, aqua, coral, yellow, roof, batten, white, flag, steel, goods = mats(P)
    poly("plinth", outset(CPLAN, 0.04), 0, 0.3, m["stone"], P)
    poly_top(P, "wall_a", [(CO, CO), (CF, CO), (CF, CI), (CI, CI)], 0.25, lambda x, y: corner_zr(x), m["wall"])
    poly_top(P, "wall_b", [(CO, CO), (CI, CI), (CI, CF), (CO, CF)], 0.25, lambda x, y: corner_zr(y), m["wall"])
    h = CI + CLEG / 2
    poly_top(P, "wall_c", [(CI - 0.1, CI - 0.1), (CI + CLEG, CI - 0.1), (CI + CLEG, CI), (h, h)], 0.25, lambda x, y: corner_zr(max(x, y)) - 0.02, m["wall"])
    poly_top(P, "wall_d", [(CI - 0.1, CI - 0.1), (h, h), (CI, CI + CLEG), (CI - 0.1, CI + CLEG)], 0.25, lambda x, y: corner_zr(max(x, y)) - 0.02, m["wall"])

    # 屋根 2 枚: 谷は裏の角 → 入り隅。縁は厚い白の帯と細い珊瑚色の線
    def z(t):
        return corner_zr(t) + 0.14
    for k, sw in enumerate((False, True)):
        def w(x, y, zz):
            return (y, x, zz) if sw else (x, y, zz)
        deck("roof", [w(CRA, CRA, z(CRA)), w(CRF, CRA, z(CRF)), w(CRF, CRB, z(CRF)), w(CRB, CRB, z(CRB))], roof, P, -0.12, 0.10)
        for i in range(1, 6):
            y = CRA + (CRB - CRA) * i / 6
            beam("batten", w(y + 0.45, y, z(y + 0.45)), w(CRF - 0.1, y, z(CRF - 0.1)), 0.18, 0.13, batten, P, 0.155)
        d = 0.006 * k
        for p, q, s in (((CRA, CRA), (CRF, CRA), -1), ((CRB, CRB), (CRF, CRB), 1)):
            beam("fas", w(*p, z(p[0]) - d), w(*q, z(q[0]) - d), 0.14, 0.46, white, P)
            beam("fasline", w(p[0], p[1] + 0.05 * s, z(p[0]) - 0.31 - d), w(q[0], q[1] + 0.05 * s, z(q[0]) - 0.31 - d), 0.18, 0.18, coral, P)
        beam("fas_e", w(CRF, CRA - 0.08, z(CRF)), w(CRF, CRB + 0.08, z(CRF)), 0.16, 0.48, white, P)
        beam("fasline_e", w(CRF, CRA - 0.14, z(CRF) - 0.32), w(CRF, CRB + 0.14, z(CRF) - 0.32), 0.2, 0.18, coral, P)
    beam("valley", (CRA + 0.2, CRA + 0.2, z(CRA + 0.2)), (CRB - 0.1, CRB - 0.1, z(CRB - 0.1)), 0.5, 0.08, m["gut"], P, 0.13)
    x0, x1, y0, y1 = 2.6, 4.3, -5.3, -3.8                                # 冷房の箱
    box("rt_unit", x0, x1, y0, y1, corner_zr(x0) + 0.1, corner_zr(x1) + 1.15, m["trim"], parent=P)
    g0, g1 = corner_zr(x1) + 0.42, corner_zr(x1) + 0.95
    for a in ((x0 + 0.25, x1 - 0.25, y1 - 0.02, y1 + 0.04), (x0 + 0.25, x1 - 0.25, y0 - 0.04, y0 + 0.02),
              (x1 - 0.02, x1 + 0.04, y0 + 0.25, y1 - 0.25), (x0 - 0.04, x0 + 0.02, y0 + 0.25, y1 - 0.25)):
        box("rt_grille", *a, g0, g1, m["g_lo"], parent=P)

    turned(P, (CI, CI), 0, lambda: front(P, 1, m, aqua, coral, white, flag, goods, (0, 1, 2)))
    turned(P, (CI, CI), 90, lambda: front(P, -1, m, aqua, coral, white, flag, goods, (0, 2)))
    turned(P, (CI, CI), 45, lambda: entry(P, m, coral, yellow))
    # 翼の端（道の側）: 青緑の腰壁・横長の窓・珊瑚色の戸・上の高窓
    for side, lit in (("+x", 2), ("+y", 0)):
        wbox(P, side, CF, CO + 0.02, CI - 1.25, -0.02, 0.06, 0.3, 3.0, aqua, name="aqua")
        panes(P, side, CF + 0.06, CO + 0.6, -4.1, 1.65, 2.65, 3, m, lit=(lit,), split=0.5)
        wbox(P, side, CF + 0.06, -3.6, -2.6, -0.02, 0.06, 0.3, 2.55, white, name="bdoor_f")
        wbox(P, side, CF + 0.06, -3.5, -2.7, -0.02, 0.09, 0.3, 2.45, coral, name="bdoor")
        panes(P, side, CF, CO + 0.7, CI - 0.8, 4.0, 5.1, 5, m, lit=(3,) if side == "+y" else (), split=0.45)
    # 裏の 2 面: 青緑の腰壁・高窓・勝手口・室外機
    for side, bd, lit in (("-y", 0.6, 1), ("-x", -0.8, 0)):
        wbox(P, side, CO, CO + 0.02, CF - 0.02, -0.02, 0.06, 0.3, 1.5, aqua, name="aquab")
        panes(P, side, CO, CO + 0.8, bd - 1.6, 1.75, 2.65, 4, m, lit=(lit,), split=0.5)
        panes(P, side, CO, bd + 1.6, CF - 0.7, 1.75, 2.85, 3, m, lit=(2,) if side == "-x" else (), split=0.5)
        wbox(P, side, CO, bd - 0.6, bd + 0.6, -0.02, 0.10, 0.3, 2.6, white, name="bdoor_f")
        wbox(P, side, CO, bd - 0.46, bd + 0.46, -0.03, 0.13, 0.3, 2.48, coral, name="bdoor")
        wbox(P, side, CO, bd - 0.8, bd + 0.8, 0.0, 0.9, 0.0, 0.27, m["stone"], name="bstep")
        ac_unit(P, side, CO - 0.06, bd - 2.6, m["trim"], m["g_lo"])
        ac_unit(P, side, CO - 0.06, bd + 2.4, m["trim"], m["g_lo"])

    sx, sy = CSIGN.get(n, CSTREET)
    sign(P, m, aqua, coral, yellow, white, flag, steel, sx, sy)
    sign_back(P, m, aqua, yellow, sx, sy)
    if season == "winter":
        snow = winter(P)
        for sw in (False, True):
            def at(u, v, sw=sw):
                y = CRA + 0.08 + (CRB - CRA - 0.16) * v
                x = y + (CRF - 0.05 - y) * u ** 1.5
                d = (x - y) / 2 ** 0.5                                   # 谷からの隔たり
                edge = min(v, 1 - v, 1 - u) < 0.001
                zz = corner_zr(x) + 0.42 + 0.60 * math.exp(-(d / 1.6) ** 2) - (0.02 if edge else 0)
                return (y, x, corner_zr(x) + 0.12, zz) if sw else (x, y, corner_zr(x) + 0.12, zz)
            grid_sheet(P, "snowroof", 16, 18, at, snow)
        snow_cap("snowUnit", P, x0, x1, y0, y1, corner_zr(x1) + 1.13, 0.2, snow)
        sign_snow(P, snow, sx, sy)
        winter_touch(P)
