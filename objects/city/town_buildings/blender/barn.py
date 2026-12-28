"""納屋（pak256_barn）の Blender モデル。MIT License。#1488。

tools/blender/run.py が読む（docs/blender-art.md の「モデルの決まり」）。変種は summer・winter と、向きの番号を付けた summer_<n>・winter_<n>
（n = 0〜3。回し方は turns.py。番号の無い名前は番号 0 と同じ）。夜の灯りは tools/lights.py。
- 銀色にあせた縦板張りの母屋 8.6 × 10m（棟は y の向き。棟の高さ約 7.6m）+ 右の差し掛け 3.6 × 9m（柱だけで開いている）。屋根は錆の浮いた波板。
  正面（+y）の妻に大戸（片側が開く）と荷上げの口。裏（-y）に板戸。
- 庭の高さのある物（荷車・樽・干し草）もここで作る（farmhouse.py と同じ訳）。土の庭・小道・柵は site_old.py。
"""
import random

import parts_old as O
import turns
from common import box, cyl
from parts import bmat
from parts_old import Kit
from parts_roof_planes import extrude, root, winter

# 描き方の案（0 = 見本、1 = 案 A、2 = 案 B）。比べた絵は #1488
PICKS = O.picks("barn", path=0, edge=0, bright=0, back=0, night=0, snow=0, roof=0, props=0, fit=0)

CELL, ORIGIN_Y = 256, 192
VARIANTS = ("summer", "winter") + tuple(f"{s}_{n}" for n in range(4) for s in ("summer", "winter"))
X0, X1, Y0, Y1, H, K = -6.4, 2.2, -6.2, 3.8, 4.7, 0.68
XM, HALF = (X0 + X1) / 2, (X1 - X0) / 2
LX, LY0, LY1 = 6.0, -5.8, 3.3                    # 差し掛けの柱の列・奥行き


def build(variant):
    season, n = turns.split(variant)
    P = root("barn")
    if season == "winter":
        winter(P)
    hall(P)
    yard_things(P)
    if season == "winter":
        O.whiten(P, "o_slab", "o_stone", "o_tub", "o_bark", "y_rail", *(("o_ends", "o_trim", "o_beam", "o_hay", "o_bale") if PICKS["snow"] else ()))
    return turns.turn(P, n)


def roof_kw(P, metal, rib):
    """波板の並べ方。1: 錆を縦の列にまとめ、軒ほど濃くする。2: 明るい亜鉛の板で、段を細かくする"""
    kw = {"pitch": 1.95, "snow_pitch": 1.95, "col": 0.95, "lip": 0.05, "strip": 0.09, "seam": (rib, 0.13, 0.06)}
    if PICKS["roof"] == 1:
        dice = random.Random(5)
        rust = [dice.random() for _ in range(40)]

        def choose(i, n, j, rnd):
            q = rust[j + 1]
            if q < 0.16 or (q < 0.42 and i == 0):
                return metal[5 if i == 0 else 4]
            return rnd.choice((metal[0], metal[1], metal[2], metal[3], metal[6]))
        kw["choose"] = choose
    elif PICKS["roof"] == 2:
        zinc = O.shades("o_zinc", (0.36, 0.36, 0.35), P, (1.0, 0.9, 1.12, (1.0, 0.85, 0.72)), rough=0.6, spec=0.3, noise=(1.5, 0.12))
        kw.update(pitch=1.3, snow_pitch=1.3, choose=lambda i, n, j, rnd: rnd.choice(zinc))
    return kw


def hall(P):
    bright, fit, back, night = PICKS["bright"], PICKS["fit"], PICKS["back"], PICKS["night"]
    m = O.base_mats(P, (1.0, 1.8, 2.6)[bright])
    st = O.stone("o_stone", tuple(c * (1.0, 1.15, 1.3)[bright] for c in (0.25, 0.235, 0.205)), P)
    bd = O.wood("o_board", (0.265, 0.222, 0.172), P, 0.24, k=(1.0, 1.28, 1.6)[bright])
    door = O.wood("o_door", (0.125, 0.175, 0.150) if fit == 2 else (0.185, 0.128, 0.080), P, 0.16, k=(1.0, 1.2, 1.4)[bright])
    metal = O.shades("o_metal", (0.27, 0.262, 0.245), P, (1.0, 1.0, 0.86, 1.15, (1.0, 0.72, 0.52), (0.86, 0.50, 0.32), 0.93), rough=0.65, spec=0.3,
                     noise=(1.5, 0.14), noise2=(0.6, 0.09, 0.4, 0.6))
    rib = bmat("o_rib", (0.165, 0.145, 0.125), P, rough=0.7, spec=0.2)
    lap = bmat("o_lap", (0.150, 0.118, 0.092), P, rough=0.85)
    zr = H + HALF * K
    box("core", X0, X1, Y0, Y1, 0, H, m["gap"], parent=P)
    extrude("coregable", [(X0, H - 0.01), (X1, H - 0.01), (XM, zr - 0.02)], "y", Y0, Y1, m["gap"], P)
    k = Kit(P, "walls")
    top = O.gable_top(XM, HALF, H, K)
    for i, (s, p, a0, a1) in enumerate((("+y", Y1, X0, X1), ("-y", Y0, X0, X1), ("+x", X1, Y0, Y1), ("-x", X0, Y0, Y1))):
        O.stones(k, s, p, a0 - 0.06, a1 + 0.06, 0, 0.5, st, 10 + i, row=0.45)
        gab = s[1] == "y"
        O.boards_v(k, s, p, a0, a1, 0.5, top if gab else O.flat(H), bd, 20 + i, mid=XM if gab else None)

    # 正面: 大きい引き戸（片側が開き、中に干し草）と、上の荷上げの口
    d0, d1 = XM - 1.9, XM + 1.9
    O.sliding(k, m, "+y", Y1, d0, d1, 3.3, door, 41, 0.45)
    k.wall(m["beam"], "+y", Y1, X0 - 0.05, X1 + 0.05, 0, 0.15, H - 0.15, H + 0.08)
    k.wall(m["trim"], "+y", Y1, XM - 0.85, XM + 0.85, 0, 0.13, H + 0.45, H + 1.95)
    k.wall(m["void"], "+y", Y1, XM - 0.65, XM + 0.65, 0, 0.15, H + 0.6, H + 1.8)
    k.wall(m["hay"], "+y", Y1, XM - 0.65, XM + 0.65, 0, 0.17, H + 0.6, H + 0.98)
    k.box(m["beam"], XM - 0.11, XM + 0.11, Y1, Y1 + 0.95, zr - 0.75, zr - 0.52)     # 滑車の梁
    O.plank_leaf(k, m, "-y", Y0, XM - 1.0, XM + 1.0, 0.1, 2.6, door, 44)
    for y in (-3.6, 1.2):
        O.window(k, m, "-x", X0, y, 2.0, 1.0, 0.9)
    if fit == 1:                                                         # 大戸の筋交いと枠・四隅の見切りを、あせた白木で
        c = d0 + (d1 - d0) * 0.45
        t = m["trim"]
        for z in (0.2, 3.02):
            k.wall(t, "+y", Y1, c + 0.05, d1 - 0.05, 0, 0.32, z, z + 0.24)
        for a in (c + 0.05, d1 - 0.29):
            k.wall(t, "+y", Y1, a, a + 0.24, 0, 0.32, 0.2, 3.26)
        k.face(t, "+y", Y1, [(c + 0.2, 0.4), (c + 0.5, 0.4), (d1 - 0.2, 3.05), (d1 - 0.5, 3.05)], 0, 0.30)
        for x in (X0, X1):
            for y in (Y0, Y1):
                k.box(t, x - 0.15, x + 0.15, y - 0.15, y + 0.15, 0.45, H)
    elif fit == 2:                                                       # 荷上げの口に吊った干し草の束と、大戸のレール
        k.box(m["iron"], XM - 0.04, XM + 0.04, Y1 + 0.72, Y1 + 0.80, H + 0.55, zr - 0.75)
        k.box(m["hay"], XM - 0.4, XM + 0.4, Y1 + 0.42, Y1 + 1.02, H - 0.1, H + 0.55)
        k.wall(m["iron"], "+y", Y1, d0 - 0.2, X1 - 0.1, 0, 0.42, 3.42, 3.58)
    if back:                                                             # 裏: 戸の前の石段、妻の小窓、左の壁に掛けたはしご
        k.wall(m["slab"][0], "-y", Y0, XM - 1.15, XM + 1.15, 0, 0.8, 0, 0.13)
        O.window(k, m, "-y", Y0, XM, H + 0.7, 0.9, 0.85)
        k.wall(m["beam"], "-y", Y0, X0 - 0.05, X1 + 0.05, 0, 0.15, H - 0.15, H + 0.08)
        O.ladder(k, m["trim"], "-x", X0, -4.2, 1.8, 3.35)
    if night:                                                            # 軒の灯りは、表と裏の戸の脇に 1 つずつ（どの向きでも 1 つだけ見える）
        O.lantern(k, m, "+y", Y1, d1 + 0.95, 2.55)
        O.lantern(k, m, "-y", Y0, XM + 1.75, 2.45)
        if night == 2:                                                   # 開いた大戸の中も弱く光る
            k.wall(O.light_mat(m["void"], "floor"), "+y", Y1, d0 + 0.15, d0 + 1.55, 0, 0.145, 0.3, 2.6)

    # 差し掛け: 柱・桁・奥の板壁
    zi, zo = 4.05, 2.75
    kl = (zi - zo) / (LX + 0.45 - X1)
    for y in (LY0 + 0.15, -2.75, 0.25, LY1 - 0.15):
        k.box(m["trim"], LX - 0.14, LX + 0.14, y - 0.14, y + 0.14, 0.2, zo + 0.1)
        k.box(m["slab"][1], LX - 0.27, LX + 0.27, y - 0.27, y + 0.27, 0, 0.22)
    k.box(m["beam"], LX - 0.13, LX + 0.13, LY0, LY1, zo - 0.12, zo + 0.14)
    k.box(m["beam"], X1, LX, LY1 - 0.27, LY1 - 0.05, zo - 0.12, zo + 0.12)
    slope = lambda x: zi - (x - X1) * kl - 0.1                           # noqa: E731
    k.face(m["gap"], "-y", LY0 + 0.02, [(X1, 0), (LX, 0), (LX, slope(LX)), (X1, slope(X1))], -0.05, 0.0)
    O.boards_v(k, "-y", LY0, X1, LX, 0.1, slope, bd, 51)
    O.boards_v(k, "+y", LY0 + 0.02, X1, LX, 0.1, slope, bd, 52)
    k.done()
    kw = roof_kw(P, metal, rib)
    O.shed("leanroof", [(LX + 0.45, LY0 - 0.4, zo), (LX + 0.45, LY1 + 0.4, zo), (X1 + 0.02, LY1 + 0.4, zi), (X1 + 0.02, LY0 - 0.4, zi)],
           metal, lap, m["beam"], P, 8, **{**kw, **({"pitch": 2.2, "snow_pitch": 2.2} if PICKS["roof"] < 2 else {})})
    O.gable("roof", "y", XM, HALF, Y0, Y1, H, K, 0.6, 0.45, metal, lap, metal[2], m["beam"], P, 3, **kw)


def bales(P, x, y, layers, seed, thick):
    """四角い干し草の束の山。layers = 段ごとの (x の並びの数, y の並びの数)"""
    rnd = random.Random(seed)
    ms = O.shades("o_bale", (0.50, 0.365, 0.135), P, (1.0, 0.86, 1.14), rough=0.95, spec=0.05, noise=(5, 0.2), bump=(12, 0.8))
    w, d, h = 1.15, 0.75, 0.62
    for j, (nx, ny) in enumerate(layers):
        for a in range(nx):
            for b in range(ny):
                cx, cy = x + (a - (nx - 1) / 2) * w, y + (b - (ny - 1) / 2) * d
                box("bale", cx - w / 2 + 0.05, cx + w / 2 - 0.05, cy - d / 2 + 0.04, cy + d / 2 - 0.04, j * h, (j + 1) * h - 0.05, rnd.choice(ms), bevel=0.06, parent=P)
                if thick and (j == len(layers) - 1):
                    O.cap(P, cx - w / 2, cx + w / 2, cy - d / 2, cy + d / 2, (j + 1) * h - 0.05, 0.18)


def yard_things(P):
    m, thick, props, back = O.base_mats(P), PICKS["snow"] == 2, PICKS["props"], PICKS["back"]
    # 差し掛けの中: 干し草・薪
    under = {**m, "hay": bmat("o_dryhay", (0.50, 0.365, 0.135), P, rough=0.95, spec=0.05, noise=(5, 0.25), bump=(12, 0.9))}   # 屋根の下は雪が載らない
    O.heap(P, under["hay"], 4.0, 1.4, 1.35, 2.1, 6)
    O.heap(P, under["hay"], 4.3, -0.7, 1.15, 1.6, 9)
    O.logs(P, m, 4.5, 5.6, -5.5, -2.6, 0.0, 5, 6, axis="x")
    # 荷車（荷台・側板・2 輪・梶棒）
    k = Kit(P, "cart")
    w, b = bmat("y_rail", (0.27, 0.215, 0.155), P, rough=0.92, spec=0.1, noise=(4, 0.15)), m["beam"]
    x, y = 5.6, 8.0
    k.box(w, x - 1.5, x + 1.5, y - 0.75, y + 0.75, 0.75, 0.92)
    for q in (-0.75, 0.75):
        k.box(b, x - 1.5, x + 1.5, y + q - 0.07, y + q + 0.07, 0.92, 1.3)
        k.box(b, x - 3.0, x - 1.5, y + q * 0.7 - 0.07, y + q * 0.7 + 0.07, 0.72, 0.86)
    k.box(m["bark"], x - 2.9, x - 2.75, y - 0.1, y + 0.1, 0, 0.72)
    k.done()
    for q in (-0.92, 0.92):
        for r, d, mt in ((0.68, 0.12, b), (0.5, 0.15, w), (0.16, 0.2, m["iron"])):
            o = cyl("wheel", x + 0.2, y + q, 0.68, r, d, "y", mt, verts=20, parent=P)
            for f in o.data.polygons:
                f.use_smooth = abs(f.normal.y) < 0.5
    O.heap(P, m["hay"], x + 0.3, y, 1.2, 1.5, 12, 0.95)
    O.barrel(P, m, -7.9, 5.4, 0.45, 0.95, thick=thick)
    O.barrel(P, m, -8.7, 6.4, 0.42, 0.65, thick=thick)
    if back == 1:                                                        # 裏の壁際: 薪の山と樽
        O.logs(P, m, X0 + 0.1, XM - 1.3, Y0 - 1.05, Y0 - 0.15, 0.0, 4, 15, face=-1, thick=thick)
        O.barrel(P, m, X1 - 0.4, Y0 - 0.65, 0.45, 1.0, thick=thick)
    elif back == 2:                                                      # 裏の壁際: 干し草の束と、立てかけた荷車の輪
        bales(P, X0 + 1.3, Y0 - 0.95, ((2, 2), (2, 1), (1, 1)), 18, thick)
        for r, d, mt in ((0.72, 0.12, b), (0.52, 0.15, w), (0.16, 0.2, m["iron"])):
            cyl("wheel", X1 - 0.3, Y0 - 0.32, 0.74, r, d, "y", mt, verts=20, parent=P)
    if props == 1:                                                       # 左の壁の前の、石の水飲み場と牛乳の缶
        k = Kit(P, "trough")
        x, y0, y1 = -8.4, -2.6, 0.4
        k.box(m["slab"][1], x - 0.5, x + 0.5, y0, y1, 0, 0.62)
        k.box(bmat("o_water", (0.10, 0.15, 0.17), P, rough=0.1), x - 0.34, x + 0.34, y0 + 0.16, y1 - 0.16, 0.62, 0.64)
        k.done()
        can = bmat("o_can", (0.40, 0.41, 0.40), P, rough=0.45, spec=0.5)
        for i in range(3):
            cyl("can", -8.6 + 0.35 * (i % 2), 1.5 + 0.62 * i, 0.36, 0.27, 0.72, "z", can, verts=14, parent=P)
            cyl("can", -8.6 + 0.35 * (i % 2), 1.5 + 0.62 * i, 0.82, 0.16, 0.22, "z", can, verts=14, parent=P)
    elif props == 2:                                                     # 左の壁の前の、干し草の束の山
        bales(P, -8.3, 0.4, ((2, 4), (2, 3), (1, 2)), 28, thick)
