"""穀物の農場の絵（2x2 タイル。#1604）。丸い石の倉 2 本と 2 棟で、円い脱穀場のある中庭を囲む。MIT License。

tools/blender/run.py が読む（docs/blender-art.md の「モデルの決まり」）。描くのは render_grain_farm.py。
変種は夏（summer）と雪（winter）の 4 向き（_1〜_3）。どの向きでも同じ物を回すだけで、裏の面も作ってある。
座標は敷地の中心が原点（x = 画面の右下、y = 左下。配置 0）。正面（門）は +y。
雪の変種は、形と場所を変えずに、屋根へ雪の板を足し、上を向く面へ雪を混ぜる。屋根の下の俵と袋には載せない。
夜の灯り（tools/lights.py）: 窓の一部（LIT。1 向きに 3〜4 か所）と、荷の戸の上の作業灯（work_light。1 向きに 2 つ）。
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from parts_grain import RK, body, bushes, louvre, mats, mix, mound, platform, ridge_vent, ruts, sacks, tiles, tree  # noqa: E402
import parts_old as O  # noqa: E402
from common import box, cyl  # noqa: E402
from palette import EARTH, EARTH_LIGHT, GRASS  # noqa: E402
from parts import bmat, snow_mat  # noqa: E402
from parts_corner import poly  # noqa: E402
from parts_ground import F  # noqa: E402
from parts_industry import SNOW_GROUND, split_layout, turn_site, turned_variants, weather, work_lamp  # noqa: E402
from parts_old import Kit  # noqa: E402
from parts_roof_planes import beam, root, snow_of  # noqa: E402

S = 26.4
CELL = 512
ORIGIN_Y = 256
VARIANTS = turned_variants(("summer", "winter"))   # 配置 1〜3 は末尾に _1〜_3
TILES = (S, S, 2, 2)
SILOS = ((-13.4, -20.6), (-20.6, -13.4))
SR, SH = 3.9, 12.4                                 # 倉の半径と胴の高さ
NORTH = (-8.6, 18.6, -22.4, -13.4, 5.3, .70)       # x0, x1, y0, y1, 軒の高さ, 屋根の勾配
WEST = (-22.6, -14.0, -8.6, 20.6, 4.6, .70)
FX, FY, FR = 3.0, 4.6, 7.4                         # 脱穀場の中心と半径
TRACKS = ((6, 20, 4, 8, .95), (4, 4, 13, 12, .75), (6, -8, 14, 3, .65), (-16, -16, 8, 8, .6), (-11, 6, 3, 13, .7))   # 庭の踏み固めた所の楕円 (x, y, rx, ry, 量)

# 夜に灯る窓: (棟, 面, 左からの番号) → 灯りの名前
LIT = {("north", "+y", 4): "warm", ("north", "+x", 0): "warm", ("north", "+x", 1): "warm",
       ("north", "-y", 2): "warm", ("north", "-y", 3): "warm", ("west", "-x", 2): "warm", ("west", "-x", 3): "warm"}


def build(variant):
    season, layout = split_layout(variant)
    P = root("grain_farm")
    m = mats(P)
    extra_mats(P, m)
    dry = dict(m)
    if season == "winter":
        winter(P, m)
    tile, butt = tiles(P, "c_slate", (0.170, 0.190, 0.215), (1.0, 1.04, .88, 1.13, (1.10, 1.02, .93), (.92, 1.0, 1.05)))
    butt = bmat("c_slate_edge", (0.122, 0.137, 0.156), P, rough=.9)     # 瓦の段の影も弱める
    brick = O.shades("c_block", (0.515, 0.388, 0.248), P, (1.0, .95, 1.05, (1.04, .97, .90), (.96, .99, 1.02)), rough=.93, spec=.1, noise=(3, .07), streak=(1.4, .10))
    for q in tile + m["roofcone"]:                          # 石板: 広い斑の古び（苔と日焼け）
        weather(q, P, (0.215, 0.205, 0.150), .42, scale=.30, lo=.46, hi=.68)
    for q in brick:                                         # 石の壁: 雨の筋と、地面の跳ね返り
        weather(q, P, (0.285, 0.205, 0.130), .16, scale=.35, streak=.26, low=.34, low_h=2.2)
    ground(P, m)
    for i, (x, y) in enumerate(SILOS):
        store(P, m, x, y, brick, 3 + 2 * i, i)
    lane(P, m)
    beam("gangway", (-15.0, -18.4, 11.0), (-18.4, -15.0, 11.0), 1.5, .35, m["deck"][0], P)
    north(P, m, brick, tile, butt)
    west(P, m, dry, brick, tile, butt)
    floor(P, m)
    court(P, m, dry, tile, butt)
    turn_site(P, layout)
    return P


def extra_mats(P, m):
    """木箱・明るい石・円すいの屋根と、地面"""
    m["crate"] = O.shades("c_crate", (0.46, 0.315, 0.170), P, (1.0, .88, 1.1), rough=.9, spec=.1, noise=(3, .1))
    m["crate_hi"] = bmat("c_crate_hi", (0.60, 0.44, 0.255), P, rough=.9, spec=.1)
    m["pale"] = O.shades("c_pale", (0.60, 0.545, 0.445), P, (1.0, .94, 1.06, .97), rough=.95, spec=.1, noise=(2.5, .06))
    m["roofcone"] = O.shades("c_cone", (0.180, 0.200, 0.225), P, (1.0, 1.03, .96, 1.06, (1.05, 1.01, .96)), rough=.88, spec=.15, noise=(2.5, .06))
    m["cone_lip"] = bmat("c_cone_lip", (0.135, 0.150, 0.170), P, rough=.9)
    m["dirt"] = F.ground("g_dirt", O.albedo(mix(EARTH, EARTH_LIGHT, .30)), P, blobs=TRACKS, dirt=O.albedo(mix(EARTH_LIGHT, (172, 153, 120), .55)), noise_=(1.5, .11), big=.09)
    m["bank"] = bmat("c_bank", tuple(1.02 * c for c in O.albedo((88, 118, 56))), P, rough=.97, spec=.05, noise=(2.6, .20), bump=(14, .7))
    m["turf2"] = bmat("c_turf2", tuple(1.18 * c for c in O.albedo(GRASS)), P, rough=.95, spec=.05, noise=(2.2, .16), bump=(12, .6))


def winter(P, m):
    """冬の材質。屋根の雪（P["snow"]。parts_old の屋根が見る）を用意し、外の物の材質を、上を向く面に雪を混ぜた写しに替える"""
    P["snow"] = snow_mat(P, "gf_snow", drift=True)

    def dust(key, amt, **kw):
        def one(q):
            c = q.copy()
            F.snowy(c, P, amt, **kw)
            return c
        m[key] = [one(q) for q in m[key]] if isinstance(m[key], (list, tuple)) else one(m[key])
    # 庭は雪の地面に替え、人と車の通る所だけ、踏まれて土の混ざった色に寄せる
    m["dirt"] = F.ground("gf_snow_yard", tuple(.86 * c for c in O.albedo(SNOW_GROUND)), P, blobs=[(x, y, rx, ry, .85 * k) for x, y, rx, ry, k in TRACKS],
                         dirt=O.albedo((166, 157, 143)), noise_=(1.5, .03), big=.03)
    dust("rut", .62, scale=.5, bare=.5, band=(.40, .60))
    dust("bank", .95, scale=.6, bare=.15)
    for key in ("flag", "mortar"):                          # 脱穀場は人が使うので、所々で石がのぞく
        dust(key, .86, scale=.40, bare=.75, band=(.42, .56))
    for key in ("stone", "pale", "deck", "trim", "beam", "crate", "crate_hi", "sack", "straw", "strawb"):
        dust(key, .92, bare=.15)
    dust("grain", .80, lo=.66, hi=.86, scale=.9, bare=.6, band=(.40, .58))
    for key in ("turf", "turf2"):
        dust(key, .93, lo=.15, hi=.65, scale=1.0, bare=.30, band=(.36, .56))
    for q in ("leaf0", "leaf1"):
        F.snowy(m["leafsite"].m[q], P, .95, .05, .55, scale=1.0, bare=.30, band=(.36, .56))


def work_light(P, m, side, p, a, z):
    """荷の戸の上の作業灯: 壁からの腕木・暗い笠・灯具（p = 壁の面、a = 横の位置）"""
    k = Kit(P, "lamparm")
    k.wall(m["iron"], side, p, a - .06, a + .06, 0, .62, z + .18, z + .28)
    k.wall(m["iron"], side, p, a - .20, a + .20, .36, .66, z + .10, z + .19)
    k.done()
    d = p + (.65 if side[0] == "+" else -.65)
    work_lamp(P, *((a, d) if side[1] == "y" else (d, a)), z)


# ---------- 地面 ----------
def rim_line(r, seed, amp, step=.5):
    """正方形の縁に沿う点（四隅は小さく丸い）。amp = 内側へのゆらぎ"""
    rnd = random.Random(seed)
    ph = [rnd.uniform(0, 6.28) for _ in range(3)]
    n, out = int(8 * r / step), []
    for i in range(n):
        u = 6.2832 * i / n
        c, s = math.cos(u), math.sin(u)
        d = 1 / (abs(c) ** 40 + abs(s) ** 40) ** (1 / 40)
        t = u * r
        q = r - amp * (.5 + .22 * math.sin(.45 * t + ph[0]) + .16 * math.sin(1.1 * t + ph[1]) + .12 * rnd.random())
        out.append((c * d * q, s * d * q))
    return out


def ground(P, m):
    """土の庭と、升の辺まで届く草の畦（隣の畑の縁と、まっすぐな線でつながる）"""
    rnd = random.Random(11)
    poly("bank", rim_line(26.34, 1, .16), -.02, .03, m["bank"], P)
    rim = rim_line(24.9, 4, 1.5)
    poly("dirt", rim, 0, .06, m["dirt"], P)
    side = [(26.3 - .3 * i, rnd.uniform(-.25, .25)) for i in range(12)]
    poly("gate", [(1.9 + q, y) for y, q in side] + [(10.1 + q, y) for y, q in side[::-1]], 0, .068, m["dirt"], P)
    ruts(P, m, [(6, 27), (6, 20), (12.6, 12.5), (14.6, 3), (12, -5.5)], seed=2)
    n = 330
    for i in range(n):                                     # 畦の草: 辺に沿って途切れずに並べ、背は不ぞろい
        a = -26 + 52 * ((i % (n // 4)) + rnd.random()) / (n // 4)
        d = rnd.choice((25.75, 25.4, 25.0, 24.5)) + rnd.uniform(-.2, .15)
        x, y = ((a, d), (d, a), (a, -d), (-d, a))[i * 4 // n]
        if (1.2 < x < 10.8 and y > 20) or max(abs(x), abs(y)) > 25.95:
            continue
        F.foliage(P, m[rnd.choice(("turf", "turf2", "turf2"))], x, y, .05, rnd.choice((.3, .38, .46, .6)), 700 + i, .5)


def crates(P, m, spec, z=.05):
    """木箱 (x, y, 幅, 奥行き, 高さ, 底の高さ)。4 面に枠"""
    k = Kit(P, "crates")
    for i, (x, y, w, d, h, b) in enumerate(spec):
        x0, x1, y0, y1, z0, z1 = x - w / 2, x + w / 2, y - d / 2, y + d / 2, z + b, z + b + h
        k.box(m["crate"][i % 3], x0, x1, y0, y1, z0, z1)
        for s, p, a0, a1 in (("+y", y1, x0, x1), ("+x", x1, y0, y1), ("-y", y0, x0, x1), ("-x", x0, y0, y1)):
            for q in (z0, z1 - .2):
                k.wall(m["crate_hi"], s, p, a0, a1, 0, .06, q, q + .2)
            for a in (a0, a1 - .2):
                k.wall(m["crate_hi"], s, p, a, a + .2, 0, .05, z0, z1)
    k.done()


def wallrun(P, m, side, p, a0, a1, seed, h=1.1, w=.62):
    """低い石垣。4 面とも石を積む。side "x" = x に沿う（y = p）"""
    k = Kit(P, "drywall")
    X0, X1, Y0, Y1 = (a0, a1, p - w / 2, p + w / 2) if side == "x" else (p - w / 2, p + w / 2, a0, a1)
    k.box(m["mortar"], X0 + .03, X1 - .03, Y0 + .03, Y1 - .03, 0, h - .1)
    for i, (s, q, b0, b1) in enumerate((("+y", Y1 - .03, X0, X1), ("+x", X1 - .03, Y0, Y1), ("-y", Y0 + .03, X0, X1), ("-x", X0 + .03, Y0, Y1))):
        O.stones(k, s, q, b0, b1, 0, h - .08, m["stone"], seed + i, row=.42)
    rnd = random.Random(seed)
    a, end = a0, a1
    while a < end - .1:
        b = min(end, a + rnd.uniform(.9, 1.5))
        b = end if end - b < .5 else b
        c = (a + .03, b - .03, Y0 - .08, Y1 + .08) if side == "x" else (X0 - .08, X1 + .08, a + .03, b - .03)
        k.box(m["stone"][rnd.choice((1, 3, 5))], *c, h - .1, h + .1 + rnd.uniform(0, .06))
        a = b
    k.done()


def lane(P, m):
    """2 本の倉の間から中庭へ出る、明るい敷石の通路（日陰でも暗く沈まない）"""
    k = Kit(P, "lane")
    rnd = random.Random(8)
    c = math.sqrt(.5)
    for i in range(12):                                    # t = 対角線に沿う向き、w = 横
        for j in range(4):
            t0, w0 = -30.2 + 1.35 * i, -2.7 + 1.35 * j
            q = [(c * (t + w), c * (t - w)) for t, w in ((t0, w0), (t0 + 1.28, w0), (t0 + 1.28, w0 + 1.28), (t0, w0 + 1.28))]
            mid = (sum(p[0] for p in q) / 4, sum(p[1] for p in q) / 4)
            if i in (0, 10, 11) and rnd.random() < (.35, .35, .6)[max(0, i - 9)] or min(math.dist(mid, s) for s in SILOS) < SR + .4:
                continue
            k.prism(rnd.choice(m["pale" if 2 < i < 9 else "flag"]), [(*p, 0) for p in q], [(*p, .11) for p in q])   # 日なたの端は脱穀場と同じ石
    k.done()


# ---------- 倉 ----------
def store(P, m, x, y, block, seed, i):
    """丸い石の倉。屋根は急な円すい（食品工場の平たいサイロの頭・鉄の帯と違う形）"""
    rnd = random.Random(seed)
    n, h, r = 26, SH, SR
    for q in range(28):                                     # 倉の足元の明るい敷石
        for lo, hi in ((r + .1, r + 1.15),):
            u0, u1 = 6.2832 * q / 28 + .02, 6.2832 * (q + 1) / 28 - .02
            pts = [(x + a * math.cos(u), y + a * math.sin(u)) for a, u in ((lo, u0), (hi, u0), (hi, u1), (lo, u1))]
            if max(abs(c) for p in pts for c in p) < 25.6:
                poly("apron", pts, 0, .13 + .004 * i, m["pale"][q % 4], P)
    cyl("silocore", x, y, h / 2, r - .03, h, "z", m["joint"], verts=48, parent=P)
    k = Kit(P, "store")
    at = lambda q, u, z: (x + q * math.cos(u), y + q * math.sin(u), z)   # noqa: E731

    def ring(mt, r0, r1, u0, u1, z0, z1):
        k.prism(mt, [at(r0, u, z) for u, z in ((u0, z0), (u1, z0), (u1, z1), (u0, z1))], [at(r1, u, z) for u, z in ((u0, z0), (u1, z0), (u1, z1), (u0, z1))])
    nz = round(h / .78)
    for a in range(nz):
        z0, z1 = h * a / nz, h * (a + 1) / nz - .07
        for j in range(n):
            u = 6.2832 * (j + .5 * (a % 2)) / n
            ring(rnd.choice(m["stone"]) if a < 2 else rnd.choice(block), r - .3, r + .04 + .05 * rnd.random(), u + .012, u + 6.2832 / n - .012, z0, z1)
    for j in range(24):                                     # 軒の下の、明るい切り石の帯
        u = 6.2832 * j / 24
        ring(m["pale"][j % 4], r - .2, r + .22, u + .01, u + .2518, h - .75, h - .1)
    # 屋根: 段の影を弱くした石板
    e, nt, H = r + .6, 8, 4.0
    for a in range(nt):
        r0, r1 = e * (1 - a / nt), max(.02, e * (1 - (a + 1) / nt))
        z0, z1 = h - .15 + H * a / nt, h - .15 + H * (a + 1) / nt
        c = max(8, round(6.2832 * r0 / 1.3))
        for j in range(c):
            u0, u1 = 6.2832 * (j + .5 * (a % 2)) / c, 6.2832 * (j + 1 + .5 * (a % 2)) / c
            mt = rnd.choice(m["roofcone"])
            k.prism(mt, [at(r0, u0, z0 - .3), at(r0, u1, z0 - .3), at(r1, u1, z1 - .3), at(r1, u0, z1 - .3)], [at(r0, u0, z0 + .045), at(r0, u1, z0 + .045), at(r1, u1, z1), at(r1, u0, z1)])
    k.done()
    cyl("eave", x, y, h - .2, e - .04, .2, "z", m["cone_lip"], verts=48, parent=P)
    zt = h - .15 + H
    cyl("vent", x, y, zt - .15, .55, 1.0, "z", m["deck"][1], verts=14, parent=P)
    for q, (a, b) in enumerate(((.82, .22), (.5, .22), (.22, .25))):
        cyl("cap", x, y, zt + .42 + .2 * q, a, b, "z", m["roofcone"][0], verts=16, parent=P)
    if snow_of(P):
        cone_snow(P, x, y, e, h - .15, H, nt)
    # 荷の口（どの向きでも見えるよう 4 面）: 地面の小さな戸と、上の小窓
    k = Kit(P, "ports")
    for s, a, p in (("+y", x, y + r), ("+x", y, x + r), ("-y", x, y - r), ("-x", y, x - r)):
        k.wall(m["trim"], s, p, a - .95, a + .95, -.5, .22, 0, 2.7)
        k.wall(m["door"][0], s, p, a - .7, a + .7, -.5, .28, .12, 2.45)
        k.wall(m["door"][2], s, p, a - .7, a + .7, -.5, .34, 1.15, 1.4)
        k.wall(m["trim"], s, p, a - .72, a + .72, -.5, .20, 7.5, 9.2)
        k.wall(m["void"], s, p, a - .46, a + .46, -.5, .24, 7.75, 8.95)
    k.done()


def cone_snow(P, x, y, e, z, H, nt, n=48):
    """冬: 円すいの屋根の雪。石板の段が浅く残る。頭の笠にも載せる"""
    k = Kit(P, "snow_cone")
    at = lambda q, j, zz: (x + q * math.cos(6.2832 * j / n), y + q * math.sin(6.2832 * j / n), zz)   # noqa: E731
    for a in range(nt):
        r0, r1 = e * (1 - a / nt) - .04, max(.02, e * (1 - (a + 1) / nt) - .04)
        z0, z1 = z + H * a / nt, z + H * (a + 1) / nt
        for j in range(n):
            k.prism(snow_of(P), [at(r0, j, z0), at(r0, j + 1, z0), at(r1, j + 1, z1), at(r1, j, z1)],
                    [at(r0, j, z0 + .30), at(r0, j + 1, z0 + .30), at(r1, j + 1, z1 + .22), at(r1, j, z1 + .22)])
    k.done()
    for zz, r in ((.60, .74), (.80, .44), (1.02, .20)):
        cyl("snow_cap", x, y, z + H + zz, r, .16, "z", snow_of(P), verts=16, parent=P)


# ---------- 棟 ----------
def shell(k, m, brick, s, p, a0, a1, H, seed):
    O.stones(k, s, p, a0 - .06, a1 + .06, 0, .9, m["stone"], seed, row=.45)
    n = round((H - .9) / .55)
    O.stones(k, s, p, a0, a1, .9, H, brick, seed + 1, row=(H - .9) / n, gap=.05, ln=(1.0, 1.7))


def gable_wall(k, brick, side, p, c, half, H, K, seed):
    rnd = random.Random(seed)
    n = round(half * K / .55)
    for i in range(n):
        z0, z1 = H + half * K * i / n, H + half * K * (i + 1) / n
        w0, w1 = half * (1 - i / n), half * (1 - (i + 1) / n)
        q = max(1, round(2 * w0 / 1.5))
        for j in range(q):
            a, b = j / q, (j + 1) / q
            k.face(rnd.choice(brick), side, p, [(c - w0 + 2 * w0 * a + .03, z0), (c - w0 + 2 * w0 * b - .03, z0), (c - w1 + 2 * w1 * b - .02, z1 - .05), (c - w1 + 2 * w1 * a + .02, z1 - .05)], 0, .07)


def four(k, m, brick, x0, x1, y0, y1, H, K, axis, seed):
    """4 面の石の壁・隅石・妻"""
    for i, (s, p, a0, a1) in enumerate((("+y", y1, x0, x1), ("+x", x1, y0, y1), ("-y", y0, x0, x1), ("-x", x0, y0, y1))):
        shell(k, m, brick, s, p, a0, a1, H, seed + 3 * i)
        if s[1] == axis:
            c, half = ((x0 + x1) / 2, (x1 - x0) / 2) if axis == "y" else ((y0 + y1) / 2, (y1 - y0) / 2)
            gable_wall(k, brick, s, p, c, half, H, K, seed + 20 + i)
        else:
            k.wall(m["trim"], s, p, a0, a1, 0, .2, H - .3, H)
    for x in (x0, x1):
        for y in (y0, y1):
            for i in range(5):
                a, b = (.62, .4) if i % 2 else (.4, .62)
                z0, z1 = .9 + (H - .9) * i / 5, .9 + (H - .9) * (i + 1) / 5 - .06
                sx, sy = (1 if x == x1 else -1), (1 if y == y1 else -1)
                k.box(m["pale"][i % 4], *sorted((x + .14 * sx, x - a * sx)), *sorted((y + .14 * sy, y - b * sy)), z0, z1)


def vent4(P, m, x, y, z, tile, butt):
    ridge_vent(P, m, x, y, z, tile, butt, 1.0, 1.25, 1.4)
    k = Kit(P, "ventback")
    louvre(k, m, "-y", y - 1.0, x, z + .35, 1.7, .75)
    louvre(k, m, "-x", x - 1.25, y, z + .35, 1.35, .75)
    k.done()


def porch(P, m, brick, tile, butt, side, p, c, half, depth, H, K, seed):
    """壁から張り出す切妻の荷口。side の外へ depth"""
    g = 1 if side[0] == "+" else -1
    lo, hi = sorted((p - g * 1.0, p + g * depth))
    q = p + g * depth
    ax = side[1]
    b = (c - half, c + half, lo, hi) if ax == "y" else (lo, hi, c - half, c + half)
    body(P, {**m, "gap": m["joint"]}, *b, H, ax, K)
    k = Kit(P, "porch")
    shell(k, m, brick, side, q, c - half, c + half, H, seed)
    gable_wall(k, brick, side, q, c, half, H, K, seed + 3)
    for s, e in (("+" + "yx"[ax == "y"], c + half), ("-" + "yx"[ax == "y"], c - half)):
        shell(k, m, brick, s, e, *sorted((p, q)), H, seed + 5)
    O.sliding(k, m, side, q, c - half * .62, c + half * .62, min(3.7, H - .5), m["door"], seed, .45)
    louvre(k, m, side, q, c, H + .15, 1.1, .8)
    k.done()
    work_light(P, m, side, q, c, min(3.7, H - .5) + .3)
    O.gable("porchroof", ax, c, half, lo, hi, H, K, .5, .5, tile, butt, tile[2], m["trim"], P, seed, **RK)


def bales(P, m, side, p, c, seed, cols=3, z=.04):
    rnd = random.Random(seed)
    g = 1 if side[0] == "+" else -1
    for r in range(3):
        for j in range(cols):
            if r == 2 and rnd.random() < .45:
                continue
            a = c + 1.12 * (j - (cols - 1) / 2) + rnd.uniform(-.05, .05)
            lo, hi = sorted((p - g * .1, p + g * (.78 - .12 * r)))
            b = (a - .54, a + .54, lo, hi) if side[1] == "y" else (lo, hi, a - .54, a + .54)
            box("bale", *b, z + .66 * r, z + .64 + .66 * r, rnd.choice((m["straw"][0], m["straw"][1], m["strawb"])), bevel=.12, parent=P)


def north(P, m, brick, tile, butt):
    """荷積み場の棟: 荷積み台と、真ん中の 2 階の切妻（荷を吊り上げる）。裏に切妻の荷口"""
    x0, x1, y0, y1, H, K = NORTH
    ym, half = (y0 + y1) / 2, (y1 - y0) / 2
    zr = body(P, {**m, "gap": m["joint"]}, x0, x1, y0, y1, H, "x", K)
    k = Kit(P, "north")
    four(k, m, brick, x0, x1, y0, y1, H, K, "x", 20)
    for i, c in enumerate((-5.4, -.2, 5.0, 10.2, 15.2)):
        if i in (1, 3):
            k.wall(m["trim"], "+y", y1, c - 1.75, c + 1.75, 0, .2, 1.1, 4.3)
            k.wall(m["void"], "+y", y1, c - 1.45, c + 1.45, 0, .23, 1.1, 4.0)
        elif i != 2:                                        # 真ん中は、張り出した切妻の戸
            O.window(k, m, "+y", y1, c, 2.2, 1.4, 1.5, lit=LIT.get(("north", "+y", i)))
    for i, c in enumerate((-5.6, -1.4, 11.4, 15.6)):        # 裏（-y）: 荷口の両側に窓。左の妻（-x）: 荷の戸
        O.window(k, m, "-y", y0, c, 2.0, 1.4, 1.5, lit=LIT.get(("north", "-y", i)))
    for s, p in (("+x", x1), ("-x", x0)):
        louvre(k, m, s, p, ym, 5.6, 1.2, 1.2)
    for i, a in enumerate((ym - 2.4, ym + 2.4)):
        O.window(k, m, "+x", x1, a, 2.0, 1.4, 1.5, lit=LIT.get(("north", "+x", i)))
    O.sliding(k, m, "-x", x0, ym - 1.4, ym + 1.4, 3.5, m["door"], 67, 0.0)
    k.done()
    O.gable("nroof", "x", ym, half, x0, x1, H, K, .55, .6, tile, butt, tile[2], m["trim"], P, 3, **RK)
    for x in (-2.5, 12.5):
        vent4(P, m, x, ym, zr, tile, butt)
    platform(P, m, -3.0, 13.2, y1, y1 + 3.2, 1.1, 6)
    box("platend", -3.08, -2.9, y1, y1 + 3.2, .76, 1.0, m["trim"], parent=P)
    sacks(P, m, 1.0, y1 + 1.5, 2, 2, 3, 3, 1.1)
    sacks(P, m, 11.9, y1 + 1.5, 2, 2, 3, 8, 1.1)
    crates(P, m, [(-1.6, y1 + 1.5, 1.4, 1.4, 1.2, 0), (9.2, y1 + 2.0, 1.1, 1.1, 1.0, 0)], 1.1)
    # 真ん中の 2 階の切妻
    c, hf, d, G_ = 5.0, 3.1, 1.3, 6.6
    q = y1 + d
    body(P, {**m, "gap": m["joint"]}, c - hf, c + hf, ym, q, G_, "y", .85)
    k = Kit(P, "cross")
    shell(k, m, brick, "+y", q, c - hf, c + hf, G_, 81)
    gable_wall(k, brick, "+y", q, c, hf, G_, .85, 82)
    for s, e in (("+x", c + hf), ("-x", c - hf)):
        shell(k, m, brick, s, e, ym, q, G_, 85)
    for e in (c - hf, c + hf):
        for i in range(9):
            w = .75 if i % 2 else .5
            k.wall(m["pale"][i % 4], "+y", q, *sorted((e, e + (w if e < c else -w))), 0, .16, .9 + .63 * i, 1.47 + .63 * i)
    O.sliding(k, m, "+y", q, c - 1.5, c + 1.5, 3.7, m["door"], 86, 0.0, z0=1.1)
    k.wall(m["trim"], "+y", q, c - 1.15, c + 1.15, 0, .18, 4.9, 7.3)
    k.wall(m["void"], "+y", q, c - .85, c + .85, 0, .22, 5.1, 7.05)
    k.done()
    O.gable("crossroof", "y", c, hf, ym, q, G_, .85, .55, .5, tile, butt, tile[2], m["trim"], P, 87, **RK)
    beam("hoist", (c, q, 8.1), (c, q + 1.7, 8.1), .3, .34, m["beam"], P)
    beam("rope", (c, q + 1.45, 8.0), (c, q + 1.45, 5.6), .1, .1, m["trim"], P)
    sacks(P, m, c, q + 1.45, 1, 1, 1, 4, 5.1)
    work_light(P, m, "+y", q, c, 4.0)
    porch(P, m, brick, tile, butt, "-y", y0, 5.0, 3.0, 2.3, 4.6, .8, 91)
    sacks(P, m, 10.4, y0 - 1.1, 2, 2, 2, 14, .05)
    crates(P, m, [(-.2, y0 - 1.1, 1.5, 1.4, 1.3, 0)])


def west(P, m, dry, brick, tile, butt):
    """俵と袋の置き場の棟。中庭の側に 4 つの開いた口。裏に切妻の荷口。dry = 屋根の下の物の、雪の無い材質"""
    x0, x1, y0, y1, H, K = WEST
    xm, half = (x0 + x1) / 2, (x1 - x0) / 2
    body(P, {**m, "gap": m["joint"]}, x0, x1, y0, y1, H, "y", K)
    k = Kit(P, "west")
    four(k, m, brick, x0, x1, y0, y1, H, K, "y", 50)
    for i, c in enumerate((-5.6, -.7, 4.2, 9.1)):
        k.wall(m["trim"], "+x", x1, c - 2.1, c + 2.1, 0, .2, 0, 3.7)
        k.wall(m["void"], "+x", x1, c - 1.8, c + 1.8, 0, .23, 0, 3.4)
        if i == 2:
            sacks(P, dry, x1 + .75, c, 1, 3, 3, 71, .04, "y")
        else:
            bales(P, dry, "+x", x1, c, 70 + i)
    O.sliding(k, m, "+x", x1, 13.6, 16.8, 3.4, m["door"], 63, 0.0)
    O.sliding(k, m, "+y", y1, xm - 1.6, xm + 1.6, 3.3, m["door"], 64, .4)
    louvre(k, m, "+y", y1, xm, 5.2, 1.3, 1.2)
    louvre(k, m, "-y", y0, xm, 5.2, 1.3, 1.2)
    O.window(k, m, "-y", y0, xm, 1.8, 1.4, 1.5)
    for i, c in enumerate((-5.2, -.8, 12.8, 17.2)):         # 裏（-x）: 荷口の両側に窓
        O.window(k, m, "-x", x0, c, 1.8, 1.4, 1.4, lit=LIT.get(("west", "-x", i)))
    k.done()
    O.gable("wroof", "y", xm, half, y0, y1, H, K, .55, .6, tile, butt, tile[2], m["trim"], P, 13, **RK)
    work_light(P, m, "+x", x1, 15.2, 3.7)
    porch(P, m, brick, tile, butt, "-x", x0, 6.0, 2.9, 2.2, 4.1, .8, 95)
    crates(P, m, [(x0 - 1.1, 1.2, 1.4, 1.5, 1.3, 0)])
    sacks(P, m, x0 - 1.1, 11.2, 2, 2, 2, 15, .05, "y")


# ---------- 中庭 ----------
def floor(P, m):
    """円い脱穀場。穀物は小さい山 1 つ"""
    cx, cy, R = FX, FY, FR
    poly("floor", [(cx + (R + .1) * math.cos(6.2832 * i / 60), cy + (R + .1) * math.sin(6.2832 * i / 60)) for i in range(60)], 0, .10, m["mortar"], P)
    k = Kit(P, "ring")
    rnd = random.Random(2)
    for i, (r0, r1) in enumerate(((R - .7, R), (R - 2.0, R - .7), (R - 3.3, R - 2.0), (R - 4.6, R - 3.3), (R - 5.9, R - 4.6), (.02, R - 5.9))):
        n = max(8, round(6.2832 * r1 / 1.7))
        for j in range(n):
            u0, u1 = 6.2832 * j / n + .06 / r1, 6.2832 * (j + 1) / n - .06 / r1
            pts = [(cx + a * math.cos(u), cy + a * math.sin(u)) for a, u in ((r0 + .05, u0), (r1 - .05, u0), (r1 - .05, u1), (r0 + .05, u1))]
            k.prism(m["stone"][5] if i == 0 else rnd.choice(m["flag"]), [(*p, 0) for p in pts], [(*p, .30 if i == 0 else .15) for p in pts])
    k.done()
    mound(P, m["grain"], cx - 1.2, cy - 1.2, 2.3, 2.1, 1.5, 3, .14)
    sacks(P, m, cx + 2.6, cy - 2.4, 2, 2, 2, 21, .15)
    sacks(P, m, cx + 1.9, cy + 1.3, 1, 2, 1, 22, .15)


def court(P, m, dry, tile, butt):
    """石垣と門・木・置いた荷と、柱だけの屋根の下の俵と袋（dry = 雪の無い材質）"""
    for a0, a1, s in ((-12.0, 1.6, 5), (10.4, 23.5, 7)):
        wallrun(P, m, "x", 23.2, a0, a1, s)
    wallrun(P, m, "y", 23.2, -9.0, 22.9, 9)
    for x in (1.9, 10.1):
        box("gatepost", x - .5, x + .5, 22.7, 23.7, 0, 2.0, m["stone"][1], bevel=.06, parent=P)
        box("gatecap", x - .65, x + .65, 22.55, 23.85, 2.0, 2.3, m["pale"][0], bevel=.06, parent=P)
    tree(m, 20.4, -4.6, 6.4, 2.5, 5)
    bushes(m, ((-24.2, -7, .8), (-24.0, 22.6, .8), (-6.2, -24.2, .7), (24.6, -11.5, .8), (-24.3, -24.2, 1.0), (20.5, -24.3, .9), (24.3, -20.5, .8)))
    sacks(P, m, -10.6, 18.2, 3, 2, 3, 31, .05)
    crates(P, m, [(-7.6, 18.6, 1.6, 1.5, 1.4, 0), (-7.5, 16.7, 1.4, 1.4, 1.2, 0)])
    # 柱だけの屋根
    x0, x1, y0, y1, H = 14.8, 21.4, 5.0, 20.6, 3.7
    xm = (x0 + x1) / 2
    for i in range(4):
        y = y0 + .3 + (y1 - y0 - .6) * i / 3
        for x in (x0 + .2, x1 - .2):
            beam("bpost", (x, y, 0), (x, y, H), .38, .38, m["trim"], P)
        beam("tie", (x0, y, H - .1), (x1, y, H - .1), .26, .3, m["trim"], P)
    for x in (x0 + .2, x1 - .2):
        beam("bplate", (x, y0, H), (x, y1, H), .3, .32, m["trim"], P)
    O.gable("broof", "y", xm, (x1 - x0) / 2, y0, y1, H, .62, .6, .6, tile, butt, tile[2], m["trim"], P, 47, **RK)
    for i, y in enumerate((7.6, 12.8)):
        for r in range(3):
            for a in range(3):
                for b in range(3):
                    box("bale", xm - 2.1 + 1.4 * a, xm - .76 + 1.4 * a, y - 1.65 + 1.1 * b, y - .6 + 1.1 * b, .05 + .7 * r, .73 + .7 * r, dry["straw"][(a + b + r) % 3], bevel=.12, parent=P)
    sacks(P, dry, xm, 18.0, 4, 4, 4, 48, .05)
