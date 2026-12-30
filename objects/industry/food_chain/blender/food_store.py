"""食料品店（1960 年から。2x2 タイル。#1606）の Blender モデル「弓なりの大屋根」。MIT License。

間口いっぱいの弓なりの屋根が前へ張り出し、正面は半月形のガラス。張り出しの下に野菜と果物の台。手前が駐車場、右に低い荷受けの棟、角に大きなりんごの柱。
看板は食べ物の形の印だけ（文字・会社の名前は入れない）。座標は敷地の北の角が原点（x = 画面の右下、y = 画面の左下、z = 上。m）。

変種は夏（summer）と雪（winter）の 4 向き（_1〜_3）。精細化の案は、土台との差分を ASPECTS の観点ごとに持ち、
"summer-n_roof1-n_back2_2" のような名前で組み合わせて描く（parts_food_store.py の Variants・split）。
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import parts_food_store as D  # noqa: E402
from parts_food_store import B, F, N, Q, T, S, Z0  # noqa: E402,F401

CELL, ORIGIN_Y = 512, 288
ASPECTS = ("n_roof", "n_sign", "n_stand", "n_lot", "n_back")
VARIANTS = D.Variants(ASPECTS)
TILES = (S / 2, S / 2, 2, 2)
X0, X1, Y0, Y1, H, RISE, OUT = 3.4, 38.6, 5.0, 28.6, 4.4, 4.9, 4.4
XM, YF = (X0 + X1) / 2, Y1 + OUT              # YF = 張り出しの前の縁
E0, E1, SEG = X0 - 1.2, X1 + 1.2, 26           # 屋根の左右の端と、弧の分け方
BAY = 1.85                                    # 屋根の板の継ぎ目の間隔
WALK = 35.0                                   # 店の前の歩道の手前の縁
POLE = (43.0, 47.4)


def arc(x, lift=0.0, rise=RISE):
    """弓なりの屋根の下の面の高さ（軒の高さは rise によらず H）"""
    r = ((E1 - E0) ** 2 / 4 + rise ** 2) / (2 * rise)
    return H + rise - r + (r * r - (x - XM) ** 2) ** 0.5 + lift


def build(variant):
    season, layout, pick = D.split(variant)
    P = D.site("food_store", S / 2, S / 2)
    m = D.mats(P, "fn_", (0.36, 0.050, 0.032))
    D.modern(m, P)
    D.asphalt(m, P, [(24, 38.0, 24, 3.0, 0.55), (45, 25, 4, 18, 0.4)])
    vault_mat(m, P)
    for key, c in (("block", (0.500, 0.475, 0.410)), ("fascia", (0.640, 0.610, 0.530))):
        m[key] = D.bmat("fn_" + key, c, P, rough=0.75, spec=0.2, noise=(1.2, 0.04), noise2=(0.3, 0.05, 0.35, 0.65), streak=(1.0, 0.08, True))
    m["vault_rib"] = D.bmat("fn_rib", (0.270, 0.275, 0.265), P, rough=0.6, spec=0.3)
    m["skylight"] = D.bmat("fn_skylight", (0.190, 0.262, 0.300), P, rough=0.35, spec=0.35, noise=(0.8, 0.06))
    if season == "winter":
        D.seed_winter(P, m, ("asphalt", "paving"))
        T.trodden_snow(m, "asphalt", P, (("x", 38.0, -2.0, 46.0), ("y", 46.6, 20.0, S + 2)))
        T.trodden_snow(m, "paving", P, (("x", 34.2, -2.0, 42.0),))
        for key in ("block", "unit"):
            F.snowy(m[key], P, 0.9)
    k = D.Kit(P, m, "fn")
    k.box("asphalt", D.KERB_IN, S - D.KERB_IN, D.KERB_IN, S - D.KERB_IN, 0, Z0)
    k.box("paving", 0.6, 40.6, Y1 - 2, WALK, 0.1, Z0 + 0.12)
    k.box("coping", 0.6, 40.6, WALK, WALK + 0.25, 0.1, Z0 + 0.13)
    street_edge(k)
    roof = pick.get("n_roof", 0)
    rise = 3.3 if roof == 2 else RISE
    shell(k, rise)
    (roof_bands, roof_vent, roof_steps)[roof](k)
    (sign_pole, sign_apple, sign_tower)[pick.get("n_sign", 0)](k, P, m, rise)
    (stands_eaves, stands_awning, stands_islands)[pick.get("n_stand", 0)](k)
    side_walls(k)
    (rear_plain, rear_dock, rear_marks)[pick.get("n_back", 0)](k, P, m)
    service(k, P, m)
    (lot_row, lot_terrace, lot_islands)[pick.get("n_lot", 0)](k, P, m)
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
    x0, x1 = 45.2, S - D.KERB
    k.box("paving", D.KERB_IN, x0, 50.2, S - 0.5, 0.1, Z0 + 0.06)
    D.kerb(k, (x0, x1))
    k.box("asphalt", x0, x1, S - 0.6, S, 0.0, Z0 + 0.02)


# ---------- 建物 ----------
def rib(k, mt, y0, y1, lo, hi, rise=RISE, half=None):
    """弓なりに沿った帯。half があれば、真ん中から half m の内側だけ"""
    q = [E0 + (E1 - E0) * i / SEG for i in range(SEG + 1)]
    for a, b in zip(q, q[1:]):
        if half is None or abs((a + b) / 2 - XM) < half:
            k.convex(mt, [(x, y, arc(x, d, rise)) for y in (y0, y1) for x, d in ((a, lo), (b, lo), (b, hi), (a, hi))], F.QUADS)


def roof(k, y0, y1, rise=RISE, back=False):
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


# ---------- 観点 n_roof: 屋根の形 ----------
def roof_bands(k):
    """土台: 1 枚の弓なりの屋根。明かり取りの帯 3 本（夜は点けない）"""
    roof(k, Y0 - 0.8, YF, back=True)
    n = round((YF - Y0 + 0.8) / BAY)
    w = (YF - Y0 + 0.8) / n
    for i in (3, 7, 11):
        y = Y0 - 0.8 + w * i
        rib(k, "vault_rib", y + 0.12, y + w - 0.12, 0.28, 0.44, half=6.8)
        rib(k, "skylight", y + 0.26, y + w - 0.26, 0.30, 0.49, half=6.8)


def roof_vent(k):
    """案 1: 明かり取りの帯の代わりに、頂に沿って前後へ続く換気の越屋根（よろい戸と、小さな弓なりの屋根）"""
    roof(k, Y0 - 0.8, YF, back=True)
    y0, y1, w, z0, z1 = 8.0, 28.4, 2.7, H + RISE - 0.3, H + RISE + 1.35
    k.box("fascia", XM - w, XM + w, y0, y1, z0, z1)
    n = 9
    for i in range(n):
        y = y0 + (y1 - y0) * (i + 0.5) / n
        for sd, p in (("+x", XM + w), ("-x", XM - w)):
            k.wall("unit_d", sd, p, y - 0.85, y + 0.85, 0, 0.04, z0 + 0.65, z1 - 0.18)
            k.wall("unit", sd, p, y - 0.85, y + 0.85, 0, 0.09, z0 + 0.98, z0 + 1.10)
    for sd, p in (("+y", y1), ("-y", y0)):
        k.wall("glass_hi", sd, p, XM - w + 0.4, XM + w - 0.4, 0, 0.04, z0 + 0.65, z1 - 0.1)
    e, m = w + 0.4, 10
    q = [XM - e + 2 * e * i / m for i in range(m + 1)]
    seams = [("vault_rib", y0 + (y1 - y0) * i / 11 - 0.07, y0 + (y1 - y0) * i / 11 + 0.07, 0.12, 0.24) for i in range(1, 11)]
    top = [z1 + 0.75 * (1 - ((x - XM) / e) ** 2) for x in q]
    for i in range(m):
        for mt, a, b, lo, hi in (*seams, ("vault", y0 - 0.3, y1 + 0.3, -0.05, 0.14), ("joinery", y1 + 0.28, y1 + 0.5, -0.2, 0.22), ("joinery", y0 - 0.5, y0 - 0.28, -0.2, 0.22)) + (
                (("snow", y0 - 0.2, y1 + 0.2, 0.12, 0.30),) if "snow" in k.m and 0 < i < m - 1 else ()):
            k.convex(mt, [(x, y, z + d) for y in (a, b) for x, z, d in ((q[i], top[i], lo), (q[i + 1], top[i + 1], lo), (q[i + 1], top[i + 1], hi), (q[i], top[i], hi))], F.QUADS)
        for sd, y in (("+y", y1 - 0.2), ("-y", y0)):
            k.convex("fascia", [(x, yy, z) for yy in (y, y + 0.2) for x, z in ((q[i], z1 - 0.02), (q[i + 1], z1 - 0.02), (q[i + 1], top[i + 1]), (q[i], top[i]))], F.QUADS)


def roof_steps(k):
    """案 2: 前後 2 枚の弓なりの屋根。奥が高く、段の間が三日月の高窓になる"""
    parts = ((Y0 - 0.8, 17.4, RISE), (17.4, YF, 3.3))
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


# ---------- 観点 n_sign: 印 ----------
def big_roundel(k, rise):
    r = 1.9 if rise > 4 else 1.45
    D.roundel(k, "apple", "+y", YF - 0.6, XM, H + rise * 0.47, r, "joinery")


def bed(k, P, m, r=1.9):
    x, y = POLE
    k.rod("coping", x, y, 0.1, Z0 + 0.45, r, n=28)
    k.rod("soil", x, y, 0.1, Z0 + 0.5, r - 0.3, n=28)
    F.hedge(P, m, x - r + 0.6, x + r - 0.6, y - 0.5, y + 0.5, 0.7, 5)


def sign_pole(k, P, m, rise):
    """土台: ガラスの真ん中の丸い看板と、角の柱の上の大きなりんご"""
    big_roundel(k, rise)
    bed(k, P, m)
    k.rod("fascia", *POLE, Z0, 6.4, 0.24, n=16)
    D.big_apple(k, *POLE, 6.2, 2.7)
    k.disc(*POLE, 6.2 + 0.82 * 2.7, 0.75, 0.12)


def sign_apple(k, P, m, rise):
    """案 1: 屋根の前の縁の頂に立つ、大きな立体のりんご。角の柱は無くし、丸い植え込みの木にする"""
    y, z = YF - 1.5, H + rise + 0.25
    k.box("joinery", XM - 1.5, XM + 1.5, y - 1.0, y + 1.0, z - 0.2, z + 0.45)
    k.box("fascia", XM - 1.65, XM + 1.65, y - 1.15, y + 1.15, z + 0.40, z + 0.58)
    D.big_apple(k, XM, y, z + 0.5, 3.9)
    k.disc(XM, y, z + 0.5 + 0.82 * 3.9, 1.1, 0.15)
    bed(k, P, m)
    F.tree(k, P, m, *POLE, 5.4, 1.7, 23)


def sign_tower(k, P, m, rise):
    """案 2: 角に、食べ物の印を縦に 3 つ並べた四角い塔。正面のガラスには横長の看板"""
    D.board(k, "+y", YF - 0.6, XM - 5.2, XM + 5.2, H + 0.4, H + 3.2, ("carrot", "apple", "bread"), rim="joinery")
    bed(k, P, m)
    (x, y), w, h = POLE, 1.15, 8.6
    k.box("joinery", x - w, x + w, y - w, y + w, Z0, h)
    k.box("fascia", x - w - 0.12, x + w + 0.12, y - w - 0.12, y + w + 0.12, h, h + 0.25)
    k.cap(x - w - 0.1, x + w + 0.1, y - w - 0.1, y + w + 0.1, h + 0.25, 0.16)
    for sd, p, a in (("+y", y + w, x), ("-y", y - w, x), ("+x", x + w, y), ("-x", x - w, y)):
        k.wall("frame", sd, p, a - w + 0.2, a + w - 0.2, 0, 0.06, 2.2, h - 0.25)
        q = p + (0.06 if sd[0] == "+" else -0.06)
        for i, (nm, s) in enumerate((("bread", 1.05), ("carrot", 1.5), ("apple", 1.55))):
            D.mark(k, nm, sd, q, a, 2.55 + 1.98 * i, s, 0.06)


# ---------- 観点 n_stand: 売り台 ----------
ROWS = ((X0 + 0.4, 9.4, D.FRUIT), (10.2, 16.6, D.VEG), (25.4, 31.8, D.MIX), (32.6, X1 - 0.4, D.FRUIT))


def stands_eaves(k):
    """土台: 張り出しの下、窓の前のひな壇の台 4 つ"""
    for a, b, kd in ROWS:
        D.stand(k, (a + b) / 2, Y1 + 0.5, b - a, 0, kd, 3)
    D.trolleys(k, 26.4, 33.4, 5, 1)


def stands_awning(k):
    """案 1: 張り出しの前の縁に縞の低い日よけを足し、台を歩道の側へ出す"""
    for a, b in ((X0 + 0.6, 16.9), (25.1, X1 - 0.6)):
        D.awning(k, "+y", YF - 0.25, a, b, 3.75, 2.0, 0.75, "aw_leaf")
        k.wall("fascia", "+y", YF - 0.45, a, b, 0, 0.25, 3.62, 3.84)
    for a, b, kd in ROWS:
        D.stand(k, (a + b) / 2, YF - 0.35, b - a - 0.4, 0, kd, 3, deep=0.72)
        D.stand(k, (a + b) / 2, Y1 + 0.5, b - a, 0, kd, 2)
    D.trolleys(k, 18.8, 32.9, 4, 1)


def stands_islands(k):
    """案 2: 歩道を広げ、日傘の付いた島の台と、地面の大きな木箱を前に並べる"""
    k.box("paving", 0.6, 40.6, WALK - 0.1, 36.9, 0.1, Z0 + 0.12)
    k.box("coping", 0.6, 40.6, 36.9, 37.15, 0.1, Z0 + 0.13)
    for a, b, kd in (ROWS[0], ROWS[3]):
        D.stand(k, (a + b) / 2, Y1 + 0.5, b - a, 0, kd, 3)
    for x, a, kd in ((5.8, "aw_leaf", D.FRUIT), (13.8, "aw_canvas", D.VEG), (28.2, "aw_leaf", D.MIX), (36.2, "aw_canvas", D.FRUIT)):
        D.parasol(k, x, 34.9, 1.95, 2.35, 0.8, a, "aw_w" if a == "aw_leaf" else a)
        if "snow" in k.m:
            k.rod("snow", x, 34.9, Z0 + 2.75, Z0 + 3.28, 1.1, 0.05, 16)
        D.stand(k, x, 34.9, 3.4, 0, kd, 2, deep=0.75)
        D.stand(k, x, 34.9, 3.4, 2, kd[2:] + kd[:2], 2, deep=0.75)
    D.low_bins(k, 9.8, 34.3, 2, ("cabbage", "orange"))
    D.low_bins(k, 32.2, 34.3, 2, ("potato", "apple"))
    D.trolleys(k, 18.6, 33.6, 4, 1)


# ---------- 左右と裏の面 ----------
def side_walls(k):
    k.wall("frame", "+x", X1, Y0, Y1, 0, 0.12, H - 0.3, H)
    F.window(k, "+x", X1, 25.4, 1.2, 4.0, 2.2, 4, 1, frame="frame", sill="frame")
    T.light_window(k, "+x", X1, 25.4, 1.2, 4.0, 2.2, 1, "warm_dim", frame="frame", nx=4)
    D.board(k, "-x", X0, 9.0, 20.0, 1.3, 3.8, ("apple", "carrot", "bread", "fish"), rim="fascia")
    F.window(k, "-x", X0, 24.4, 1.0, 5.4, 2.6, 5, 1, frame="frame", sill="frame")
    T.light_window(k, "-x", X0, 24.4, 1.0, 5.4, 2.6, 1, "warm_dim", frame="frame", nx=5)
    D.doors(k, "-x", X0, 6.8, 1.4, 2.6)


def rear_plain(k, P, m):
    """土台: 明るい半月の壁に丸い看板。窓 3 つと、荷の巻き上げ戸 2 つ"""
    crescent(k, "-y", Y0, "fascia", RISE, False)
    D.roundel(k, "apple", "-y", Y0 - 0.12, XM, 6.7, 1.7, "joinery")
    for i, c in enumerate((8.6, 14.6, 20.6)):
        B.back_window(k, "-y", Y0, c, 2.0, 4.0, 1.4, "warm_dim" if i == 1 else None, 4, 1)
    for c in (27.0, 32.6):
        F.shutter(k, "-y", Y0, c, Z0, 3.4, 3.0)
    N.canopy(k, "-y", Y0, 24.6, 35.0, 1.6, 4.0, "joinery", "fascia")
    D.crates(k, 21.0, 2.6, 1)
    N.condenser(k, "-y", Y0, 5.4, Z0)
    N.condenser(k, "-y", Y0, 11.6, Z0)


def rear_dock(k, P, m):
    """案 1: 右の半分を荷台にする。戸口 3 つ・長いひさし・横付けの配送車。半月の壁は横長の高窓"""
    crescent(k, "-y", Y0, "fascia", RISE, False)
    for c in (13.0, 21.0, 29.0):
        F.window(k, "-y", Y0 - 0.02, c, 5.2, 6.0, 1.5, 5, 1, frame="frame", sill="frame")
    z = 1.2
    k.box("concrete", 17.6, 37.4, 3.0, Y0, 0.1, z - 0.13)
    k.box("coping", 17.5, 37.5, 2.9, Y0, z - 0.13, z)
    for i in range(7):
        k.wall("dark", "-y", 3.0, 18.6 + 2.9 * i, 19.1 + 2.9 * i, 0, 0.16, 0.45, z - 0.2)
    for c in (20.4, 27.4, 34.4):
        F.shutter(k, "-y", Y0, c, z, 3.6, 2.55)
    N.canopy(k, "-y", Y0, 17.8, 37.2, 2.3, 4.15, "joinery", "fascia")
    for x, w, h in ((23.8, 1.5, 1.2), (30.8, 1.6, 1.35), (31.9, 1.0, 0.9)):
        N.crate4(k, x, 4.0, w, 1.2, h, z, snow=False)
    D.delivery(k, P, m, 27.6, 1.75, (-1, 0))
    for c in (7.4, 13.0):
        B.back_window(k, "-y", Y0, c, 2.0, 4.0, 1.4, "warm_dim" if c > 10 else None, 4, 1)
    N.condenser(k, "-y", Y0, 10.2, Z0)
    N.bin_(k, 15.6, 3.6)


def rear_marks(k, P, m):
    """案 2: 半月の壁いっぱいに、大きな食べ物の印を 5 つ並べる。左の壁ぎわに植え込み"""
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
    x0, x1, y0, y1, h = X1 + 0.9, 50.4, 5.0, 17.0, 4.9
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


# ---------- 観点 n_lot: 手前の駐車場 ----------
W, CY = 3.96, 44.3


def cars(k, P, m, x0, spots):
    for i, c, d in spots:
        F.car(P, m, x0 + W * (i + 0.5), CY, (0, d), f"car{c}", wagon=c in (1, 4))


def marks_road(k):
    if "snow" in k.m:
        return
    N.zebra(k, 18.0, 24.0, 37.3, 40.6, 6)
    N.arrow(k, 31.0, 38.9, -1)


def lot_row(k, P, m):
    """土台: 1 列 9 台の駐車の枠と、手前の植え込み・木 3 本"""
    N.stalls(k, 3.4, 9, W, 41.0, 47.4)
    cars(k, P, m, 3.4, ((1, 2, 1), (2, 5, 1), (4, 1, -1), (7, 3, 1), (8, 0, -1)))
    marks_road(k)
    N.planter(k, P, m, 2.4, 40.2, 48.2, 50.0, 8, ((8.0, 49.1, 5.2, 1.6), (20.0, 49.1, 5.4, 1.6), (32.0, 49.1, 5.2, 1.6)))


def lot_terrace(k, P, m):
    """案 1: 左の 3 分の 1 を、日傘と食卓と木のある休み場にする。枠は 6 台"""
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


def lot_islands(k, P, m):
    """案 2: 3 台ずつの間に、木の植わった島。端に、買い物車の置き場（弓なりの小屋根）"""
    for j, x0 in enumerate((11.4, 25.9)):
        N.stalls(k, x0, 3, W, 41.0, 47.4)
        cars(k, P, m, x0, (((0, 2, 1), (2, 5, 1)), ((0, 1, -1), (1, 3, 1)))[j])
        x = x0 - 2.1
        N.planter(k, P, m, x, x + 1.8, 41.0, 48.0, 14 + j, ((x + 0.9, 43.4, 5.3, 1.5),))
    x0, x1, y0, y1 = 2.6, 8.2, 41.6, 46.8                                     # 買い物車の置き場
    k.box("paving", x0 - 0.4, x1 + 0.4, 41.0, 47.6, 0.1, Z0 + 0.10)
    for i in range(3):
        D.trolleys(k, x0 + 1.0 + 1.8 * i, y0 + 1.2, 4, 0)
    for x in (x0, x1):
        for y in (y0 + 0.2, y1 - 0.2):
            k.box("fascia", x - 0.11, x + 0.11, y - 0.11, y + 0.11, Z0, 2.7)
    n = 10
    q = [x0 - 0.4 + (x1 - x0 + 0.8) * i / n for i in range(n + 1)]
    zz = [2.65 + 1.0 * (1 - ((x - (x0 + x1) / 2) / (0.4 + (x1 - x0) / 2)) ** 2) for x in q]
    for i in range(n):
        for mt, a, b, lo, hi in (("vault", y0, y1, 0.0, 0.14), ("joinery", y1 - 0.02, y1 + 0.18, -0.12, 0.2), ("joinery", y0 - 0.18, y0 + 0.02, -0.12, 0.2)) + (
                (("snow", y0 + 0.1, y1 - 0.1, 0.12, 0.26),) if "snow" in k.m and 0 < i < n - 1 else ()):
            k.convex(mt, [(x, y, z + d) for y in (a, b) for x, z, d in ((q[i], zz[i], lo), (q[i + 1], zz[i + 1], lo), (q[i + 1], zz[i + 1], hi), (q[i], zz[i], hi))], F.QUADS)
    marks_road(k)
    N.planter(k, P, m, 2.4, 40.2, 48.4, 50.0, 8)
