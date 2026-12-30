"""食料品店（1960 年から。2x2 タイル。#1606）の Blender モデル「弓なりの大屋根」。MIT License。

間口いっぱいの弓なりの屋根が前後 2 枚の段になり、前の 1 枚が張り出して、正面は半月形のガラス。張り出しの先に縞の日よけと、野菜と果物の台。
手前が駐車場と、日傘の休み場。右に低い荷受けの棟、角に大きなりんごの柱。裏の半月の壁に食べ物の印 5 つ。
看板は食べ物の形の印だけ（文字・会社の名前は入れない）。座標は敷地の北の角が原点（x = 画面の右下、y = 画面の左下、z = 上。m）。

変種は夏（summer）と雪（winter）の 4 向き（_1〜_3）。描くのは render_food_store.py。
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import parts_food_store as D  # noqa: E402
from parts_food_store import B, F, N, T, S, Z0  # noqa: E402

CELL, ORIGIN_Y = 512, 288
VARIANTS = D.turned_variants(("summer", "winter"))   # 配置 1〜3 は末尾に _1〜_3
TILES = (S / 2, S / 2, 2, 2)
X0, X1, Y0, Y1, H, OUT = 3.4, 38.6, 5.0, 28.6, 4.4, 4.4
RISE, RISE_F = 4.9, 3.3        # 弓の高さ: 奥の屋根・前の屋根
XM, YF = (X0 + X1) / 2, Y1 + OUT              # YF = 張り出しの前の縁
E0, E1, SEG = X0 - 1.2, X1 + 1.2, 26           # 屋根の左右の端と、弧の分け方
BAY = 1.85                                    # 屋根の板の継ぎ目の間隔
WALK = 35.0                                   # 店の前の歩道の手前の縁
POLE = (43.0, 47.4)
LANE = (36.4, 41.0)                           # 駐車場の車の通り道（y）。冬は除雪してある
GATE = (45.2, S - D.KERB)                     # 手前の通りへの車の出入り口（x）


def arc(x, lift, rise):
    """弓なりの屋根の下の面の高さ（軒の高さは rise によらず H）"""
    r = ((E1 - E0) ** 2 / 4 + rise ** 2) / (2 * rise)
    return H + rise - r + (r * r - (x - XM) ** 2) ** 0.5 + lift


def build(variant):
    season, layout = D.split_layout(variant)
    P = D.site("food_store", S / 2, S / 2)
    m = D.mats(P, "fn_", (0.36, 0.050, 0.032))
    D.modern(m, P)
    D.asphalt(m, P, [(24, 38.0, 24, 3.0, 0.55), (45, 25, 4, 18, 0.4)])
    vault_mat(m, P)
    for key, c in (("block", (0.500, 0.475, 0.410)), ("fascia", (0.640, 0.610, 0.530))):
        m[key] = D.bmat("fn_" + key, c, P, rough=0.75, spec=0.2, noise=(1.2, 0.04), noise2=(0.3, 0.05, 0.35, 0.65), streak=(1.0, 0.08, True))
    m["vault_rib"] = D.bmat("fn_rib", (0.270, 0.275, 0.265), P, rough=0.6, spec=0.3)
    m["aw_mist"] = D.bmat("fn_mist", (0.345, 0.375, 0.250), P, rough=0.9, spec=0.08)      # 日よけの淡い方の縞（屋根の赤い縁と競わない、くすんだ緑）
    m["lane"] = m["asphalt"]                                                   # 冬も雪の無い、除雪した車の通り道
    if season == "winter":
        D.seed_winter(P, m, ("asphalt", "paving"))
        T.trodden_snow(m, "asphalt", P, (("y", 43.2, 18.0, LANE[0] + 2), ("y", 48.4, 20.0, LANE[0] + 2)))
        T.trodden_snow(m, "paving", P, (("x", 34.2, -2.0, 42.0),))
        for key in ("block", "unit"):
            F.snowy(m[key], P, 0.9)
    k = D.Kit(P, m, "fn")
    k.box("asphalt", D.KERB_IN, S - D.KERB_IN, D.KERB_IN, S - D.KERB_IN, 0, Z0)
    if season == "winter":
        k.box("lane", 13.9, GATE[1], *LANE, 0.1, Z0 + 0.01)
        k.box("lane", *GATE, LANE[1], S - 0.6, 0.1, Z0 + 0.01)
    k.box("paving", 0.6, 40.6, Y1 - 2, WALK, 0.1, Z0 + 0.12)
    k.box("coping", 0.6, 40.6, WALK, WALK + 0.25, 0.1, Z0 + 0.13)
    street_edge(k)
    shell(k, RISE_F)
    roof_steps(k)
    sign_pole(k, P, m)
    stands_awning(k)
    side_walls(k)
    rear_marks(k, P, m)
    service(k, P, m)
    lot_terrace(k, P, m)
    k.flush()
    D.turn_site(P, layout)
    return P


def vault_mat(m, P):
    """弓なりの屋根の板: 灰色。継ぎ目の間の 1 枚ずつの色の違いと、軒へ流れた汚れ"""
    m["vault"] = D.bmat("fn_vault", (0.375, 0.385, 0.372), P, rough=0.6, spec=0.28, noise=(0.9, 0.03))
    w = T.Wear(m["vault"], P)
    w.mul(w.ramp(w.cell(w.x, w.op("SUBTRACT", w.y, Y0 - 0.8), 7.2, BAY, 3.0, 0.37), 0.0, 1.0, 0.92, 1.07))
    side = w.op("ABSOLUTE", w.op("SUBTRACT", w.x, XM))
    w.mul(w.ramp(side, 6.0, 18.0, 1.03, 0.88))
    w.blend((0.215, 0.205, 0.180), w.op("MULTIPLY", w.ramp(w.noise(0.05, 0.75, detail=3, seed=5.0), 0.50, 0.66, 0.0, 0.42), w.ramp(side, 2.0, 15.0, 0.25, 1.0)))
    w.done()


def street_edge(k):
    """手前の通りの歩道と縁石（街の建物の歩道とつなぐ）。車の出入り口だけ切る"""
    x0, x1 = GATE
    k.box("paving", D.KERB_IN, x0, 50.2, S - 0.5, 0.1, Z0 + 0.06)
    D.kerb(k, (x0, x1))
    k.box("lane", x0, x1, S - 0.6, S, 0.0, Z0 + 0.02)


# ---------- 建物 ----------
def rib(k, mt, y0, y1, lo, hi, rise, half=None):
    """弓なりに沿った帯。half があれば、真ん中から half m の内側だけ"""
    q = [E0 + (E1 - E0) * i / SEG for i in range(SEG + 1)]
    for a, b in zip(q, q[1:]):
        if half is None or abs((a + b) / 2 - XM) < half:
            k.convex(mt, [(x, y, arc(x, d, rise)) for y in (y0, y1) for x, d in ((a, lo), (b, lo), (b, hi), (a, hi))], F.QUADS)


def roof(k, y0, y1, rise, back=False):
    """屋根 1 枚: 板・継ぎ目・前と後ろの赤い縁。雪は継ぎ目の頭と縁と軒を残して積もる"""
    rib(k, "vault", y0, y1, 0.0, 0.30, rise)
    n = round((y1 - y0) / BAY)
    for i in range(1, n):
        y = y0 + (y1 - y0) * i / n
        rib(k, "vault_rib", y - 0.07, y + 0.07, 0.28, 0.42, rise)
    if "snow" in k.m:
        rib(k, "snow", y0 + 0.05, y1 - 0.35, 0.28, 0.385, rise, 16.6)
        rib(k, "snow", y0 + 0.05, y1 - 0.35, 0.36, 0.47, rise, 9.0)
    rib(k, "joinery", y1 - 0.02, y1 + 0.30, -0.35, 0.44, rise)
    if back:
        rib(k, "joinery", y0 - 0.30, y0 + 0.02, -0.25, 0.44, rise)


def crescent(k, side, p, mt, rise, lights=True):
    """屋根の下の半月形の面と、縦の桟"""
    n = 24
    xs = [X0 + (X1 - X0) * i / n for i in range(n + 1)]
    k.prism(mt, side, p, [(X1, H), (X0, H)] + [(x, arc(x, -0.1, rise)) for x in xs], -0.3, 0.0)
    w = (X1 - X0) / 12
    for i in range(12):
        a, b = X0 + w * i, X0 + w * (i + 1)
        if i:
            k.wall("frame", side, p, a - 0.10, a + 0.10, 0, 0.12, H, arc(a, -0.1, rise))
        top = min(arc(a, -0.1, rise), arc(b, -0.1, rise))
        if lights and top - H > 1.1:
            k.wall(F.lit(k, mt, "warm_dim"), side, p, a + 0.28, b - 0.28, 0, 0.015, H + 0.3, top - 0.35)


def shell(k, rise):
    """売り場の壁・正面の窓・半月形のガラス・張り出しの柱"""
    k.box("brick", X0, X1, Y0, Y1 - 1.45, Z0, H)
    D.shopfront(k, "+y", Y1, X0, X1, 0.75, 3.7, H, "brick", (("w", 6), ("w", 6), ("d", 5.4), ("w", 6), ("w", 6)), seed=1, panes=4)
    k.wall("joinery", "+y", Y1, X0, X1, 0, 0.18, 3.95, 4.55)
    p = YF - 0.7
    crescent(k, "+y", p, "glass_hi", rise)
    z = H + rise * 0.42
    e = next(x for x in range(1, 40) if arc(X0 + 0.45 * x, -0.1, rise) > z + 0.3) * 0.45
    k.wall("frame", "+y", p, X0 + e, X1 - e, 0, 0.10, z - 0.08, z + 0.08)
    for x in (X0 - 0.4, X0 + 8.5, X1 - 8.5, X1 + 0.4):
        k.bar("fascia", (x, YF - 0.5, Z0), (x, YF - 0.5, arc(x, 0, rise) + 0.05), 0.42)
    k.wall("joinery", "+y", p, X0, X1, -0.3, 0.14, H - 0.35, H + 0.05)


# ---------- 屋根 ----------


def roof_steps(k):
    """前後 2 枚の弓なりの屋根。奥が高く、段の間が三日月の高窓になる（夜は点けない）"""
    parts = ((Y0 - 0.8, 17.4, RISE), (17.4, YF, RISE_F))
    for i, (y0, y1, rise) in enumerate(parts):
        roof(k, y0, y1, rise, back=i == 0)
    q = [E0 + (E1 - E0) * i / SEG for i in range(SEG + 1)]
    for (_, y, hi), (_, _, lo) in zip(parts, parts[1:]):                        # 前の屋根の後ろの端は、奥の屋根の下に入れて隙間を作らない
        for a, b in zip(q, q[1:]):
            z = [(a, arc(a, 0.2, lo)), (b, arc(b, 0.2, lo)), (b, arc(b, 0.0, hi)), (a, arc(a, 0.0, hi))]
            if min(z[2][1] - z[1][1], z[3][1] - z[0][1]) > 0.02:
                k.convex("glass_hi", [(x, yy, v) for yy in (y - 0.4, y - 0.1) for x, v in z], F.QUADS)
        for i in range(-6, 7):                                                 # 高窓の縦の桟
            x = XM + 1.9 * i
            k.box("frame", x - 0.09, x + 0.09, y - 0.3, y, arc(x, 0.2, lo), arc(x, 0.0, hi))


# ---------- 印 ----------
def sign_pole(k, P, m):
    """ガラスの真ん中の丸い看板と、角の植え込みの柱の上の大きなりんご"""
    D.roundel(k, "apple", "+y", YF - 0.6, XM, H + RISE_F * 0.47, 1.45, "joinery")
    (x, y), r = POLE, 1.9
    k.rod("coping", x, y, 0.1, Z0 + 0.45, r, n=28)
    k.rod("soil", x, y, 0.1, Z0 + 0.5, r - 0.3, n=28)
    F.hedge(P, m, x - r + 0.6, x + r - 0.6, y - 0.5, y + 0.5, 0.7, 5)

    k.rod("fascia", *POLE, Z0, 6.4, 0.24, n=16)
    D.big_apple(k, *POLE, 6.2, 2.7)
    k.disc(*POLE, 6.2 + 0.82 * 2.7, 0.75, 0.12)


# ---------- 売り台 ----------
ROWS = ((X0 + 0.4, 9.4, D.FRUIT), (10.2, 16.6, D.VEG), (25.4, 31.8, D.MIX), (32.6, X1 - 0.4, D.FRUIT))


def stands_awning(k):
    """張り出しの前の縁の、縞の低い日よけと、歩道の側へ出した台。奥の窓の前にも台"""
    for a, b in ((X0 + 0.6, 16.9), (25.1, X1 - 0.6)):
        D.awning(k, "+y", YF - 0.25, a, b, 3.75, 2.0, 0.75, "aw_leaf", "aw_mist", 1.3)
        k.wall("fascia", "+y", YF - 0.45, a, b, 0, 0.25, 3.62, 3.84)
    for a, b, kd in ROWS:
        D.stand(k, (a + b) / 2, YF - 0.35, b - a - 0.4, 0, kd, 3, deep=0.72)
        D.stand(k, (a + b) / 2, Y1 + 0.5, b - a, 0, kd, 2)
    D.trolleys(k, 18.8, 32.9, 4, 1)


# ---------- 左右と裏の面 ----------
def side_walls(k):
    k.wall("frame", "+x", X1, Y0, Y1, 0, 0.12, H - 0.3, H)
    F.window(k, "+x", X1, 25.4, 1.2, 4.0, 2.2, 4, 1, frame="frame", sill="frame")
    T.light_window(k, "+x", X1, 25.4, 1.2, 4.0, 2.2, 1, "warm_dim", frame="frame", nx=4)
    D.board(k, "-x", X0, 9.0, 20.0, 1.3, 3.8, ("apple", "carrot", "bread", "fish"), rim="fascia")
    F.window(k, "-x", X0, 24.4, 1.0, 5.4, 2.6, 5, 1, frame="frame", sill="frame")
    T.light_window(k, "-x", X0, 24.4, 1.0, 5.4, 2.6, 1, "warm_dim", frame="frame", nx=5)
    D.doors(k, "-x", X0, 6.8, 1.4, 2.6)


def rear_marks(k, P, m):
    """半月の壁いっぱいに、大きな食べ物の印を 5 つ並べる。左の壁ぎわに植え込み"""
    crescent(k, "-y", Y0, "fascia", RISE, False)
    k.wall("joinery", "-y", Y0, X0, X1, 0, 0.16, H - 0.1, H + 0.3)
    for nm, x, h in (("carrot", XM - 10.6, 1.45), ("fish", XM - 6.0, 2.5), ("apple", XM, 3.3), ("bread", XM + 6.0, 2.5), ("carrot", XM + 10.6, 1.45)):
        D.mark(k, nm, "-y", Y0 - 0.12, x, H + 0.5, h, 0.08)
    for i, c in enumerate((8.6, 14.6, 20.6)):
        B.back_window(k, "-y", Y0, c, 2.0, 4.0, 1.4, "warm_dim" if i == 1 else None, 4, 1)
    for c in (27.0, 32.6):
        F.shutter(k, "-y", Y0, c, Z0, 3.4, 3.0)
    N.canopy(k, "-y", Y0, 24.6, 35.0, 1.6, 4.0, "joinery", "fascia")
    N.planter(k, P, m, 4.0, 22.6, 2.4, 4.0, 15)
    N.condenser(k, "-y", Y0, 23.4, Z0)


def service(k, P, m):
    """右の低い荷受けの棟と、配送の箱車"""
    x1, y0, y1, h = 50.4, 5.0, 17.0, 4.9
    k.box("block", X1, x1, y0, y1, Z0, h)
    k.box("brick", X1, x1 + 0.08, y0 - 0.08, y1 + 0.08, Z0, 1.05)
    for i in range(1, 4):                                                      # 壁の板の継ぎ目
        k.wall("fascia", "+x", x1, y0 + 3.0 * i - 0.08, y0 + 3.0 * i + 0.08, 0, 0.05, 1.05, h)
        k.wall("fascia", "-y", y0, X1 + 3.0 * i - 0.08, X1 + 3.0 * i + 0.08, 0, 0.05, 1.05, h)
    N.parapet(k, X1 + 0.4, x1, y0, y1, h - 0.1, h + 0.55, "block", "fascia")
    k.box("rooftop", X1 + 0.8, x1 - 0.4, y0 + 0.4, y1 - 0.4, h - 0.05, h + 0.05)
    k.cap(X1 + 0.8, x1 - 0.4, y0 + 0.4, y1 - 0.4, h + 0.05, 0.12, 0.0)
    N.hvac(k, 42.6, 47.6, 7.0, 10.4, h, h + 1.7, 2, 0)
    k.cap(42.7, 47.5, 7.1, 7.8, h + 1.7, 0.1)
    for c in (43.0, 47.6):
        F.shutter(k, "+y", y1 + 0.08, c, Z0, 3.2, 3.1)
    N.canopy(k, "+y", y1, X1 + 1.2, 50.0, 1.8, 4.0, "joinery", "fascia")
    F.window(k, "+x", x1, 11.0, 2.2, 4.6, 1.4, 4, 1, frame="frame", sill="frame")
    F.window(k, "-y", y0, 44.6, 2.2, 5.0, 1.4, 5, 1, frame="frame", sill="frame")
    D.delivery(k, P, m, 43.2, 23.4, (0, 1))
    D.crates(k, 47.6, 19.8, 2)
    D.low_bins(k, 48.2, 23.6, 2, ("potato", "cabbage"), 1)


# ---------- 手前の駐車場 ----------
W, CY = 3.96, 44.3


def cars(k, P, m, x0, spots):
    for i, c, d in spots:
        F.car(P, m, x0 + W * (i + 0.5), CY, (0, d), f"car{c}", wagon=c in (1, 4))


def marks_road(k):
    """通り道の横断歩道と矢印（冬も除雪してあるので見える）"""
    N.zebra(k, 18.0, 24.0, 37.3, 40.6, 6)
    N.arrow(k, 31.0, 38.9, -1)


def lot_terrace(k, P, m):
    """左の 3 分の 1 が、日傘と食卓と木のある休み場。右に駐車の枠 6 台"""
    k.box("paving", 0.6, 13.6, WALK + 0.2, 50.2, 0.1, Z0 + 0.12)
    k.box("coping", 13.6, 13.85, WALK + 0.2, 50.2, 0.1, Z0 + 0.13)
    for x, y, a in ((4.4, 39.4, "aw_leaf"), (9.8, 41.6, "aw_canvas"), (4.6, 45.4, "aw_leaf")):
        D.parasol(k, x, y, 1.75, 2.35, 0.75, a, "aw_w" if a == "aw_leaf" else a)
        if "snow" in k.m:
            k.rod("snow", x, y, Z0 + 2.72, Z0 + 3.24, 1.0, 0.05, 16)
        k.rod("fascia", x, y, Z0 + 0.7, Z0 + 0.86, 0.72, n=16)
        for u, v in ((1.15, 0), (-1.15, 0), (0, 1.15), (0, -1.15)):
            k.rod("wood_hi", x + u, y + v, Z0 + 0.1, Z0 + 0.56, 0.27, n=10)
    N.planter(k, P, m, 9.6, 12.4, 45.0, 47.8, 9, ((11.0, 46.4, 5.6, 1.7),))
    N.planter(k, P, m, 1.0, 2.2, 37.0, 48.0, 12)
    N.stalls(k, 16.2, 6, W, 41.0, 47.4)
    cars(k, P, m, 16.2, ((0, 2, 1), (1, 5, 1), (3, 1, -1), (5, 3, 1)))
    marks_road(k)
    N.planter(k, P, m, 15.6, 40.2, 48.2, 50.0, 8, ((20.0, 49.1, 5.2, 1.6), (32.0, 49.1, 5.4, 1.6)))
    for x, y in ((3.2, 49.4), (26.1, 48.9), (36.8, 48.9)):
        D.lot_lamp(k, x, y, ("asphalt", "lane", "paving"))
