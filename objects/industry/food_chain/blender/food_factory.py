"""食品工場（3x3 タイル、1 辺 79.2m。#1605）の Blender モデル。MIT License。

1870 年からの煉瓦の工場。奥に円い煉瓦のサイロ 4 本と運搬の廊下、緑の屋根の昇降機の塔、手前に切妻の缶詰の棟と荷台、
左に煙突のあるボイラー室と事務所、右の奥に穀物の荷受けの上屋。看板は麦の穂と缶の印だけ（文字・会社の名前は入れない）。
座標は敷地の北の角が原点（x = 画面の右下、y = 画面の左下、z = 上。m）。描くのは同じフォルダの render_food_factory.py。

変種は夏（summer）と雪（winter）の 4 向き（_1〜_3）。配置 1〜3 では、手前に来る裏の面（back_*）も作り込む。
雪の変種は、形と場所を変えずに、上を向く面へ雪を足す（winter と、Kit の cap・disc。夏には何も置かない）。車の通り道は雪が踏まれて薄い。
夜の灯り（tools/lights.py）: 塔・缶詰の棟・事務所の窓の一部（LIT_*）、荷受けの屋根・荷台のひさし・戸口の作業灯、煙突の口の赤い灯。
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import parts_food as D  # noqa: E402
from parts_food import B, F, O, S, T, Z0, bmat, site  # noqa: E402

from parts_industry import split_layout, turn_site, turned_variants  # noqa: E402

CELL = 768
ORIGIN_Y = 320
VARIANTS = turned_variants(("summer", "winter"))   # 配置 1〜3 は末尾に _1〜_3
TILES = (S / 2, S / 2, 3, 3)
STACK = (9.3, 11.7, 33.3, 35.7, 28.0)   # 煙突の口の x0, x1, y0, y1 と高さ（煙を出す所。表の chimney と同じ値にする）
LANES = (("x", 60.0, 14.0, S + 2), ("y", 74.6, 18.0, 62.0))
SILO_R, SILO_H, SILO_Y = 4.6, 17.0, 12.5
SILO_X = tuple(12.0 + 9.5 * i for i in range(4))
HALL = (26.0, 68.0, 30.0, 47.0, 9.6, 5.2)
OFFICE = (7.0, 21.0, 55.0, 66.0, 7.0)
BOILER = (13.0, 21.0, 28.0, 41.0, 6.4)
INTAKE = (54.4, 74.6, 7.0, 18.6, 5.6)
TOWER = (45.6, 52.6, 8.8, 16.2, 23.0)
FRONT = ((1, 1), (-1, 1), (-1, -1), (1, -1))        # 配置ごとの、画面の手前に来る角の向き（敷地の x, y）

# 夜に灯る窓: 面 → {(階, 左からの番号): 灯りの名前}
LIT_HALL = {
    "+y": {(0, 1): "warm", (0, 2): "warm", (1, 1): "warm", (1, 2): "warm", (1, 3): "warm_dim", (1, 6): "warm", (1, 7): "warm", (1, 9): "warm_dim"},
    "+x": {(0, 1): "warm", (0, 2): "warm", (1, 2): "warm_dim"},
    "-y": {(0, 3): "warm", (0, 4): "warm", (1, 1): "warm_dim", (1, 3): "warm", (1, 4): "warm", (1, 7): "warm", (1, 8): "warm_dim"},
    "-x": {(0, 1): "warm", (0, 2): "warm", (1, 1): "warm_dim"},
}
LIT_OFFICE = {
    "+y": {(1, 1): "warm", (1, 2): "warm", (0, 4): "warm_dim"},
    "+x": {(1, 1): "warm_dim", (0, 2): "warm"},
    "-y": {(1, 0): "warm", (1, 1): "warm", (0, 4): "warm_dim"},
    "-x": {(1, 2): "warm", (0, 1): "warm_dim"},
}


class Kit(D.Kit):
    """back = True（配置 1〜3）なら、木箱の枠を裏の 2 面にも付ける（F.crate は表の 2 面だけ）"""
    back = False

    def box(self, mt, x0, x1, y0, y1, z0, z1):
        super().box(mt, x0, x1, y0, y1, z0, z1)
        if self.back and mt == "crate":
            t = 0.2
            for side, p, a0, a1 in (("-y", y0, x0, x1), ("-x", x0, y0, y1)):
                for b in (z0, z1 - t):
                    self.wall("crate_hi", side, p, a0, a1, 0, 0.05, b, b + t)
                for a in (a0, a1 - t) if a1 - a0 < 2 else (a0, (a0 + a1 - t) / 2, a1 - t):
                    self.wall("crate_hi", side, p, a, a + t, 0, 0.04, z0 + t, z1 - t)


def build(variant):
    season, layout = split_layout(variant)
    P = site("food_factory", S / 2, S / 2)
    m = D.food_mats(P, LANES)
    materials(P, m)
    if season == "winter":
        winter(P, m)
    k = Kit(P, m, "fa")
    k.back = layout > 0
    D.ground(k, ((4, 76, 6, 3), (3, 5, 4, 5), (22, 77, 12, 1.8), (76, 3, 3, 3)))
    silos(k)
    tower(k)
    intake(k, P, m)
    hall(k)
    boiler(k, FRONT[layout])
    office(k, P, m)
    yard(k, P, m)
    if layout:
        back_silos(k)
        back_intake(k)
        back_hall(k)
        back_boiler(k)
        back_office(k)
        back_yard(k, P, m)
    k.flush()
    turn_site(P, layout)
    return P


def silos(k):
    r, h, y = SILO_R, SILO_H, SILO_Y
    k.box("concrete", 6.6, 46.4, 7.2, 17.8, Z0, Z0 + 0.5)
    for i, x in enumerate(SILO_X):
        k.lathe("stone", (x, y, 0), ((r + 0.25, Z0 + 0.4), (r + 0.25, Z0 + 1.5), (r, Z0 + 1.6)), n=44)
        k.lathe("silo", (x, y, 0), ((r, Z0 + 1.5), (r, Z0 + h - 1.2)), n=44)
        courses(k, x, y, i)
        k.lathe("brick_hi", (x, y, 0), ((r, Z0 + h - 1.3), (r + 0.22, Z0 + h - 1.0), (r + 0.22, Z0 + h - 0.4)), n=44)
        k.lathe("stone", (x, y, 0), ((r + 0.22, Z0 + h - 0.4), (r + 0.4, Z0 + h - 0.35), (r + 0.4, Z0 + h)), n=44)
        k.lathe("slate", (x, y, 0), ((r + 0.4, Z0 + h), (2.0, Z0 + h + 1.6), (0, Z0 + h + 1.7)), n=44)
        if "snow" in k.m:
            k.lathe("snow", (x, y, 0), ((r + 0.33, Z0 + h - 0.02), (r + 0.26, Z0 + h + 0.2), (2.0, Z0 + h + 1.82), (0, Z0 + h + 1.92)), n=44)
        k.box("door", x - 0.8, x + 0.8, y + r - 0.3, y + r + 0.35, Z0 + 0.5, Z0 + 2.8)
    # サイロの上を渡る運搬の廊下
    z = Z0 + h + 0.7
    k.box("render", 8.5, 46.0, y - 1.9, y + 1.9, z, z + 3.0)
    k.box("frame", 8.4, 46.0, y - 2.0, y + 2.0, z - 0.05, z + 0.3)
    for i in range(12):
        F.window(k, "+y", y + 1.9, 10.4 + 3.05 * i, z + 0.95, 1.5, 1.3, 2, 1, frame="joinery", sill=None)
    T.gable_wall(k, "render", "x", 8.5, 0.3, y - 1.9, y + 1.9, z + 2.99, z + 4.3)
    B.gable_roof(k, "x", 8.5, 45.6, y - 1.9, y + 1.9, z + 3.0, z + 4.3, "slate", over=0.45, end=0.35)


def courses(k, x, y, i):
    """胴の飾り: 明るい煉瓦の帯 3 本と、はしごか点検口（煉瓦の並びは材質）"""
    r = SILO_R
    for j in range(3):
        z = Z0 + 4.4 + 3.5 * j
        k.lathe("silo_band", (x, y, 0), ((r, z - 0.3), (r + 0.1, z - 0.27), (r + 0.1, z + 0.27), (r, z + 0.3)), n=44)
    if i % 2 == 0:
        O.ladder(k, x, y, 62, r + 0.06, Z0 + 0.6, Z0 + SILO_H, mt="iron", w=0.75)
    else:
        for z in (Z0 + 6.0, Z0 + 9.5):
            k.rbox("stone", x, y, 62, r - 0.1, r + 0.12, -0.62, 0.62, z - 0.75, z + 0.75)
            k.rbox("joinery", x, y, 62, r - 0.1, r + 0.17, -0.42, 0.42, z - 0.55, z + 0.55)


def tower(k):
    """昇降機の塔"""
    x0, x1, y0, y1, H = TOWER
    D.walls(k, x0, x1, y0, y1, H, (5.6, 11.2, 16.8), mt="render")
    for side, p, a in (("+y", y1, (x0 + x1) / 2), ("+x", x1, (y0 + y1) / 2)):
        tower_face(k, side, p, a, {12.6: "warm", 18.4: "warm_dim"} if side == "+y" else {7.0: "warm", 12.6: "warm_dim"})
    D.pyramid(k, x0, x1, y0, y1, Z0 + H, 4.0, tip=0.6)      # 飾りの先は、配置 1 で 256 のセルに収まる高さ


def tower_face(k, side, p, a, light, zs=(7.0, 12.6)):
    """塔の壁の面 1 つ: 窓と角の柱。light は、窓の下端の高さ → 灯りの名前"""
    x0, x1, y0, y1, H = TOWER
    for z in zs:
        D.arch(k, side, p, a, Z0 + z, 1.9, 2.4, light=light.get(z))
    D.piers(k, side, p, *((x0, x1) if side[1] == "y" else (y0, y1)), 1, Z0 + 0.8, Z0 + H - 0.8, w=0.9)
    for s in (-1.15, 1.15):
        D.arch(k, side, p, a + s, Z0 + 18.4, 1.35, 2.0, 2, 2, light=light.get(18.4))


def intake(k, P, m):
    """荷受けの上屋: 穀物を下ろす"""
    x0, x1, y0, y1, h = INTAKE
    k.box("floor", x0, x1, y0, y1, Z0, Z0 + 0.12)
    k.box("brick", x0, x1, y0, y0 + 0.4, Z0, Z0 + h)
    k.box("brick", x0, x0 + 0.4, y0 + 0.4, y1 - 1.0, Z0, Z0 + h)             # 塔の側の壁（開いていると、裏の向きで暗い穴に見える）
    k.wall("stone", "-x", x0, y0, y1 - 1.0, 0.0, 0.14, Z0, Z0 + 0.8)
    k.box("brick", TOWER[1] - 0.1, x0 + 0.1, y0 + 0.3, y0 + 0.8, Z0, Z0 + 3.4)      # 塔との間をふさぐ塀
    k.box("stone", TOWER[1] - 0.1, x0 + 0.1, y0 + 0.2, y0 + 0.9, Z0 + 3.4, Z0 + 3.65)
    k.cap(TOWER[1], x0, y0 + 0.2, y0 + 0.9, Z0 + 3.65)
    for i in range(4):
        x = x0 + 0.5 + (x1 - x0 - 1.0) * i / 3
        k.box("stone", x - 0.5, x + 0.5, y1 - 0.9, y1 + 0.1, Z0, Z0 + 0.7)
        k.box("wood", x - 0.24, x + 0.24, y1 - 0.64, y1 - 0.16, Z0 + 0.6, Z0 + h)
        for s in (-1, 1):
            if x0 < x + s * 1.5 < x1:
                k.bar("wood", (x, y1 - 0.4, Z0 + h - 1.6), (x + s * 1.5, y1 - 0.4, Z0 + h - 0.1), 0.24)
    k.box("wood", x1 - 0.74, x1 - 0.26, y0 + 3.76, y0 + 4.24, Z0, Z0 + h)
    k.box("wood", x0, x1, y1 - 0.6, y1 - 0.2, Z0 + h - 0.35, Z0 + h + 0.05)
    k.box("wood", x1 - 0.7, x1 - 0.3, y0, y1, Z0 + h - 0.35, Z0 + h + 0.05)
    T.gable_wall(k, "wood_hi", "x", x1 - 0.5, 0.25, y0, y1, Z0 + h, Z0 + h + 3.4)
    B.gable_roof(k, "x", x0, x1, y0, y1, Z0 + h + 0.05, Z0 + h + 3.4, "slate", over=0.8, end=0.5)
    for i in range(4):                                                       # 屋根の下の作業灯（柱の手前の面。軒に隠れない高さ）
        O.lamp(k, x0 + 0.5 + (x1 - x0 - 1.0) * i / 3, y1 - 0.02, Z0 + h - 1.8, 0.12)
    O.lamp(k, x1 - 0.18, (y0 + y1) / 2 + 1.5, Z0 + h - 0.32, 0.12)
    bins(k)
    cart(k, P, m, 69.0, 26.2, "sack")
    D.sacks(k, 58.6, 25.0, 3, 2, 3, seed=11)


def bins(k):
    """板の仕切りの升 2 つに、低くならした穀物。雪は屋根の外に出た所だけ"""
    ye = INTAKE[3] + 0.9
    y0, y1 = 13.6, 22.6
    for i, (x0, x1) in enumerate(((55.4, 64.4), (64.7, 73.7))):
        k.box("grain", x0 + 0.2, x1 - 0.2, y0 + 0.2, y1 - 0.2, Z0, Z0 + 0.95)
        D.heap(k, (x0 + x1) / 2, (y0 + y1) / 2 - 0.3, 3.9, 1.5 - 0.3 * i, Z0 + 0.93, 0.95, 5 + i)
        for q in ((x0, x0 + 0.2, y0, y1, 1.6), (x1 - 0.2, x1, y0, y1, 1.6), (x0, x1, y0, y0 + 0.2, 1.6), (x0, x1, y1 - 0.2, y1, 1.15)):
            k.box("wood_hi", *q[:4], Z0, Z0 + q[4])
            if q[3] > ye:
                k.cap(q[0], q[1], max(q[2], ye), q[3], Z0 + q[4], 0.1, 0.0)
        for j in range(4):
            a = x0 + 0.2 + (x1 - x0 - 0.4) * j / 3
            k.box("wood", a - 0.17, a + 0.17, y1 - 0.02, y1 + 0.18, Z0, Z0 + 1.35)
            b = y0 + 0.2 + (y1 - y0 - 0.4) * j / 3
            k.box("wood", x1 - 0.02, x1 + 0.16, b - 0.17, b + 0.17, Z0, Z0 + 1.8)


def cart(k, P, m, x, y, load):
    """手で引く 2 輪の荷車（家具工場・建材店と同じ物）に、袋か木箱"""
    F.handcart(k, P, m, x, y, load=False)
    if load == "sack":
        D.sacks(k, x - 1.3, y - 0.46, 2, 1, 2, Z0 + 1.01, 4)
    else:
        F.crate(k, x - 0.3, y, 1.7, 1.2, 1.1, Z0 + 1.01)


def barrel(k, x, y):
    k.rod("wood_hi", x, y, Z0, Z0 + 1.15, 0.46, n=14)
    for z in (0.18, 0.82):
        k.rod("iron", x, y, Z0 + z, Z0 + z + 0.14, 0.49, n=14)
    k.disc(x, y, Z0 + 1.15, 0.47)


def hall(k):
    """缶詰の棟（2 階建て・切妻・蒸気の抜ける越屋根）と荷台"""
    x0, x1, y0, y1, h, rise = HALL
    D.gabled(k, "x", x0, x1, y0, y1, h, rise, (4.7,))
    D.rows(k, "+y", y1, x0, x1, 11, (1.7, 5.7), 2.1, 2.0, skip={(0, i) for i in range(3, 10)}, top=Z0 + h - 0.8, light=LIT_HALL["+y"])
    D.rows(k, "+x", x1, y0, y1, 4, (1.7, 5.7), 2.3, 2.0, top=Z0 + h - 0.8, light=LIT_HALL["+x"])
    ym = (y0 + y1) / 2
    disc(k, "stone", "+x", x1, ym, Z0 + h + 1.95, 1.95, 0.12)
    disc(k, "cream", "+x", x1, ym, Z0 + h + 1.95, 1.65, 0.17)
    D.ear(k, "wood", "+x", x1, ym, Z0 + h + 0.6, 2.6, 0.17, 0.24)
    # 越屋根（よろい戸）
    zr = Z0 + h + rise
    k.box("joinery", 33.0, 61.0, ym - 1.7, ym + 1.7, zr - 1.4, zr + 1.3)
    louvres(k, "+y", ym + 1.7, zr)
    T.gable_wall(k, "joinery", "x", 60.7, 0.3, ym - 1.7, ym + 1.7, zr + 1.29, zr + 2.4)
    B.gable_roof(k, "x", 33.0, 61.0, ym - 1.7, ym + 1.7, zr + 1.3, zr + 2.4, "slate", over=0.5, end=0.4)
    # 荷台
    z = D.dock(k, 37.0, 65.0, y1 + 0.3, y1 + 5.2)
    for x in (40.0, 47.4, 54.6, 61.8):
        F.shutter(k, "+y", y1 + 0.05, x, z, 3.3, 2.7, slat="joinery_hi", slat2="joinery", rail="frame")
    k.cap(36.9, 65.1, y1 + 3.75, y1 + 5.32, z, 0.1)                          # 荷台の雪は、ひさしの外の縁だけ
    D.canopy(k, 37.0, 65.0, y1 + 0.02, y1 + 3.6, Z0 + 5.4, posts=5)
    for x in (40.6, 47.4, 54.6, 61.4):                                       # ひさしの鼻先の作業灯
        O.lamp(k, x, y1 + 3.86, Z0 + 4.6, 0.12)
    for x, n in ((43.6, 2), (51.0, 2), (58.2, 3)):
        D.cans(k, x, y1 + 4.0, n, 2, z)
    D.sacks(k, 62.0, y1 + 3.2, 2, 2, 3, z, 5, dry=True)
    sign(k, y1)


def disc(k, mt, side, p, a, z, r, d):
    k.prism(mt, side, p, D.bow(a, z, r, r, 16) + D.bow(a, z, -r, -r, 16)[1:-1], -0.05, d)


def louvres(k, side, p, zr):
    for i in range(14):
        k.wall("frame", side, p, 33.2 + 2.0 * i, 33.45 + 2.0 * i, 0, 0.1, zr - 1.1, zr + 1.3)
    k.wall("frame", side, p, 33.0, 61.0, 0, 0.08, zr + 0.15, zr + 0.4)


def sign(k, y1):
    """ひさしの上の、麦の穂の板と立体の缶。裏の 2 向き（配置 2・3）で屋根の向こうにのぞかないよう、
    越屋根（x = 33〜61m）の陰に入る所（壁ぎわの x = 42〜50m）に、上の端を Z0 + 8m ほどまでに抑えて置く"""
    p, z, a0, a1 = y1 + 0.9, Z0 + 5.2, 42.2, 46.4
    k.wall("wood", "+y", p, a0, a1, 0, 0.24, z, z + 2.9)
    k.wall("cream", "+y", p, a0 + 0.25, a1 - 0.25, 0, 0.3, z + 0.25, z + 2.65)
    D.ear(k, "wood", "+y", p, (a0 + a1) / 2, z + 0.33, 2.1, 0.3, 0.38)
    k.cap(a0, a1, p, p + 0.3, z + 2.9, 0.12, 0.0)
    for x in (a0 + 0.5, a1 - 0.5):
        k.bar("steel", (x, p, z + 2.2), (x, y1 + 0.1, z + 2.2), 0.16)
    D.big_can(k, 48.7, y1 + 1.75, Z0 + 5.45, 1.4, 2.5)


def boiler(k, front):
    """ボイラー室と煙突。front は画面の手前に来る角の向き（煙突の赤い灯を置く側）"""
    x0, x1, y0, y1, h = BOILER
    x, y, z1 = (STACK[0] + STACK[1]) / 2, (STACK[2] + STACK[3]) / 2, STACK[4]
    r1 = (STACK[1] - STACK[0]) / 2
    D.walls(k, x0, x1, y0, y1, h)
    k.box("roof", x0 + 0.1, x1 - 0.1, y0 + 0.1, y1 - 0.1, Z0 + h, Z0 + h + 0.12)
    k.cap(x0 + 0.1, x1 - 0.1, y0 + 0.1, y1 - 0.1, Z0 + h + 0.12, 0.14)
    k.box("trim", 15.4, 18.6, 31.6, 37.4, Z0 + h, Z0 + h + 1.2)
    k.frustum("sky", (15.5, 18.5, 31.7, 37.3), Z0 + h + 1.2, (16.8, 17.2, 32.2, 36.8), Z0 + h + 2.1)
    D.rows(k, "+x", x1, y0, y1, 3, (1.5,), 2.3, 2.6, top=Z0 + h - 0.8)
    D.rows(k, "+y", y1, x0, x1, 2, (1.5,), 2.3, 2.6, top=Z0 + h - 0.8)
    k.box("brick", x - 2.3, x + 2.3, y - 2.3, y + 2.3, Z0, Z0 + 4.6)
    k.box("stone", x - 2.5, x + 2.5, y - 2.5, y + 2.5, Z0 + 4.6, Z0 + 5.0)
    chimney(k, x, y, z1, 1.75, r1, Z0 + 5.0)
    O.beacon(k, x + front[0] * r1 * 0.78, y + front[1] * r1 * 0.78, z1 - 0.45, 0.17)       # ほかの 28m 以上の煙突と同じ赤い灯


def chimney(k, x, y, z1, r0, r1, z0):
    """煙突（T.chimney と同じ外形）。黒い帯の代わりに、材質 shaft が上の約 7m を煤でぼかす"""
    def rr(z):
        return r0 + (r1 - r0) * (z - z0) / (z1 - z0)
    k.lathe("shaft", (x, y, 0), ((r0 + 0.35, z0), (r0 + 0.35, z0 + 1.6), (rr(z0 + 1.6), z0 + 1.9), (rr(z1 - 1.0), z1 - 1.0)), n=28)
    k.lathe("shaft", (x, y, 0), ((rr(z1), z1 - 1.0), (r1 + 0.22, z1 - 0.8), (r1 + 0.22, z1), (r1 - 0.28, z1), (r1 - 0.28, z1 - 0.5)), n=28)
    k.lathe("dark", (x, y, 0), ((r1 - 0.28, z1 - 0.4), (0, z1 - 0.4)), n=20)
    z = z0 + 5
    while z < z1 - 3.8:
        k.lathe("shell_dk", (x, y, 0), ((rr(z), z - 0.1), (rr(z) + 0.06, z - 0.07), (rr(z) + 0.06, z + 0.07), (rr(z), z + 0.1)), n=28)
        z += 4.2


def office(k, P, m):
    x0, x1, y0, y1, h = OFFICE
    D.walls(k, x0, x1, y0, y1, h, (3.5,))
    B.hip(k, x0, x1, y0, y1, Z0 + h, 3.6, "slate")
    D.rows(k, "+y", y1, x0, x1, 5, (1.3, 4.3), 1.45, 1.5, skip={(0, 2)}, pier=False, ny=2, light=LIT_OFFICE["+y"])
    D.rows(k, "+x", x1, y0, y1, 4, (1.3, 4.3), 1.45, 1.5, pier=False, ny=2, light=LIT_OFFICE["+x"])
    F.plank_door(k, "+y", y1 + 0.12, 14.0, Z0 + 0.4, 1.7, 2.3, "joinery", "stone", "glass_hi")
    k.box("stone", 12.4, 15.6, y1, y1 + 1.4, Z0 + 3.2, Z0 + 3.45)
    k.cap(12.4, 15.6, y1 + 0.15, y1 + 1.4, Z0 + 3.45)
    k.box("stone", 12.4, 15.6, y1 + 0.1, y1 + 1.5, Z0, Z0 + 0.35)
    B.stack(k, 8.6, 10.0, 57.4, 58.6, Z0 + h, Z0 + h + 4.2)
    F.hedge(P, m, 7.0, 12.0, y1 + 0.7, y1 + 1.8, 1.0, 3)
    F.hedge(P, m, 16.0, 21.0, y1 + 0.7, y1 + 1.8, 1.0, 4)


def yard(k, P, m):
    D.crates(k, ((30.5, 53.5, 2.4, 2.2, 2.2), (33.2, 53.8, 2.0, 2.0, 1.5), (30.8, 56.6, 2.2, 2.0, 1.4)))
    D.cans(k, 40.0, 68.0, 3, 2)
    D.cans(k, 44.0, 68.2, 3, 2)
    D.cans(k, 40.4, 71.2, 3, 2)
    D.crates(k, ((48.6, 68.4, 2.6, 2.4, 2.2), (51.8, 68.2, 2.4, 2.4, 2.2), (50.0, 71.6, 2.4, 2.2, 1.5)))
    D.sacks(k, 58.0, 67.4, 4, 3, 4, seed=7)
    D.sacks(k, 65.4, 67.8, 3, 3, 3, seed=8)
    cart(k, P, m, 32.0, 63.6, "crate")
    for x, y in ((73.0, 41.0), (74.1, 41.2), (73.4, 42.2), (74.5, 42.4)):
        barrel(k, x, y)
    D.cans(k, 36.6, 71.4, 3, 2)
    garden(k, P, m)
    D.fence(k, "x", 0.6, 46.0, 78.4)
    D.fence(k, "x", 58.0, 78.7, 78.4)
    D.fence(k, "y", 0.6, 52.0, 78.4)
    D.fence(k, "y", 64.0, 78.0, 78.4)
    D.fence(k, "x", 0.6, 77.9, 0.9)                                    # 奥の 2 辺（回すと手前に来る）
    D.fence(k, "y", 1.6, 77.9, 0.9)
    for x in (46.6, 57.4):
        D.gate(k, "x", x, 78.2)
    for y in (52.6, 63.4):
        D.gate(k, "y", y, 78.2)
    D.trees(k, P, m, ((3.6, 72.0, 7.4, 2.3), (27.0, 74.6, 6.6, 2.0), (3.4, 48.0, 7.0, 2.1), (75.0, 74.6, 6.4, 2.0), (3.6, 22.0, 6.6, 2.0)))


def bed(k, P, m, x0, x1, y0, y1, seed, flowers=True):
    """石の縁の植え込み（芝・奥の生け垣・手前の花）"""
    k.box("stone", x0, x1, y0, y1, Z0, Z0 + 0.22)
    k.box("grass", x0 + 0.35, x1 - 0.35, y0 + 0.35, y1 - 0.35, Z0, Z0 + 0.28)
    F.hedge(P, m, x0 + 0.6, x1 - 0.6, y0 + 0.5, y0 + 1.6, 1.0, seed)
    if flowers and "snow" not in k.m:                                  # 花は夏だけ
        n = int((x1 - x0 - 1.6) / 0.8)
        for i in range(n):
            a = x0 + 1.0 + 0.8 * i
            k.rod("bloom" if i % 3 else "frame", a, y1 - 0.95, Z0 + 0.25, Z0 + 0.62, 0.3, 0.2, 8)


def garden(k, P, m):
    """門の両脇と事務所の前を植え込みで区切る"""
    bed(k, P, m, 23.0, 35.0, 67.6, 72.4, 31)
    bed(k, P, m, 23.0, 45.4, 74.4, 77.4, 32, False)
    bed(k, P, m, 58.8, 73.0, 73.4, 77.4, 33)
    bed(k, P, m, 73.4, 77.4, 65.4, 70.4, 34)
    D.trees(k, P, m, ((38.0, 76.0, 6.2, 1.9),))


# ---------- 材質 ----------
def materials(P, m):
    def add(key, color, **kw):
        m[key] = bmat("fo_" + key, color, P, **kw)
    m["floor"] = m["concrete"].copy()                                  # 屋根の下の床（冬も雪を混ぜないので、名前を分ける）
    # サイロの胴: 筒に沿った短い煉瓦（幅 1.0m・高さ 0.55m ≒ 7 × 3px）を半分ずつずらして積む。焼き色の差は小さく
    add("silo_band", (0.590, 0.330, 0.225), rough=0.92, spec=0.12, noise=(2.2, 0.06))
    w = T.Wear(m["silo"], P)
    u = w.op("SUBTRACT", w.op("MODULO", w.op("SUBTRACT", w.x, SILO_X[0] - 4.75), 9.5), 4.75)
    a = w.op("MULTIPLY", w.op("ARCTAN2", w.op("SUBTRACT", w.y, SILO_Y), u), SILO_R)
    w.mul(w.ramp(w.cell(w.z, w.op("ADD", a, 40.0), 0.55, 1.0, 7.0, 0.5), 0.0, 1.0, 0.86, 1.08))
    w.done()
    # 穀物: 落ち着いた麦の色。2px ほどの粒の塊と、斜面を流れた筋
    add("wheat", (0.530, 0.368, 0.165), rough=0.95, spec=0.08, noise=(1.6, 0.08), bump=(16, 0.7))
    m["grain"] = m["wheat"]
    w = T.Wear(m["grain"], P)
    w.mul(w.ramp(w.noise(3.2, 3.2, detail=2, seed=3.0), 0.36, 0.64, 0.80, 1.14))
    w.mul(w.ramp(w.noise(0.6, 0.6, detail=3, seed=9.0), 0.38, 0.62, 0.90, 1.06))
    w.done()
    # 煙突の胴: 口から下へ約 7m、煤でぼかす
    m["shaft"] = m["stackbrick"].copy()
    w = T.Wear(m["shaft"], P)
    z1 = STACK[4]
    f = w.op("ADD", w.z, w.op("MULTIPLY", w.op("SUBTRACT", w.noise(1.3, 0.12, w.op("ADD", w.x, w.y), w.z, 3, 4.0), 0.5), 7.0))
    w.blend((0.062, 0.050, 0.046), w.ramp(f, z1 - 7.0, z1 + 1.0, 0.0, 0.72))
    w.done()


def winter(P, m):
    """冬の材質。敷地と草は雪の地面（車の通り道は踏まれて薄い）、細かい物は上を向く面に雪を混ぜる"""
    T.winter(P, m, ("yard", "grass"))
    T.trodden_snow(m, "yard", P, LANES)
    for key, amt in (("stone", 0.9), ("brick_hi", 0.8), ("silo_band", 0.8), ("shaft", 0.6), ("sack", 0.92), ("sack_hi", 0.92), ("tin_hi", 0.85), ("crate_hi", 0.8)):
        F.snowy(m[key], P, amt)
    F.snowy(m["copper"], P, 0.9, 0.50, 0.70, scale=0.9, bare=0.55, band=(0.40, 0.56))      # 塔の急な屋根は、緑がのぞく
    w = T.Wear(m["grain"], P)                                          # 穀物は、屋根の外に出た所だけ
    w.blend(F.SNOW_COLOR, w.ramp(w.op("ADD", w.y, w.op("MULTIPLY", w.noise(1.1, 1.1, seed=2.0), 1.6)), 20.4, 21.2, 0.0, 0.92))
    w.done()


# ---------- 回した向き（配置 1〜3）で手前に来る裏の面。配置 0 では作らない ----------
def hood(k, side, p, a, w, z, out=1.4, drop=0.35, lamp=True):
    """戸口の上の小さなひさし（石板の色の板・鼻隠し・腕木）。lamp: 鼻先の作業灯"""
    s = 1 if side[0] == "+" else -1

    def at(u, d, h):
        return (u, p + s * d, h) if side[1] == "y" else (p + s * d, u, h)
    k.convex("slate_dk", [at(u, d, h) for u in (a - w / 2, a + w / 2) for d, h in ((0.0, z), (out, z - drop), (out, z - drop + 0.2), (0.0, z + 0.2))], F.QUADS)
    k.wall("frame", side, p, a - w / 2 - 0.05, a + w / 2 + 0.05, out + 0.005, out + 0.15, z - drop - 0.12, z - drop + 0.28)
    for u in (a - w / 2 + 0.25, a + w / 2 - 0.25):
        k.bar("iron", at(u, out - 0.2, z - drop), at(u, 0.05, z - drop - 0.95), 0.15)
    if "snow" in k.m:
        k.convex("snow", [at(u, d, h) for u in (a - w / 2 + 0.05, a + w / 2 - 0.05) for d, h in ((0.0, z + 0.15), (out + 0.1, z - drop + 0.15), (out + 0.04, z - drop + 0.38), (0.0, z + 0.4))], F.QUADS)
    if lamp:
        O.lamp(k, *at(a, out + 0.24, z - drop + 0.02), 0.12)


def pipes(k, side, p, xs, z1):
    for a in xs:
        k.wall("iron", side, p, a - 0.11, a + 0.11, 0.1, 0.34, Z0, z1)


def back_silos(k):
    r, y = SILO_R, SILO_Y
    for i, x in enumerate(SILO_X):
        k.box("stone", x - 1.05, x + 1.05, y - r - 0.32, y - r + 0.3, Z0 + 0.5, Z0 + 3.1)
        k.box("door", x - 0.8, x + 0.8, y - r - 0.4, y - r + 0.3, Z0 + 0.5, Z0 + 2.8)
        if i % 2 == 0:
            O.ladder(k, x, y, 292, r + 0.05, Z0 + 0.6, Z0 + SILO_H, mt="iron", w=0.75)
        for z in (Z0 + 6.9, Z0 + 10.0):                                # 中を見る小窓（石の枠）
            k.rbox("stone", x, y, 262, r - 0.1, r + 0.13, -0.6, 0.6, z - 0.75, z + 0.75)
            k.rbox("joinery", x, y, 262, r - 0.1, r + 0.18, -0.4, 0.4, z - 0.55, z + 0.55)
    # 運搬の廊下
    z = Z0 + SILO_H + 0.7
    for i in range(12):
        F.window(k, "-y", y - 1.9, 10.4 + 3.05 * i, z + 0.95, 1.5, 1.3, 2, 1, frame="joinery", sill=None)
    F.window(k, "-x", 8.5, y, z + 0.95, 1.7, 1.5, 2, 1, frame="joinery", sill=None)
    # 塔: 裏の面にも同じ窓と、下の戸
    x0, x1, y0, y1, H = TOWER
    a = (x0 + x1) / 2
    tower_face(k, "-y", y0, a, {7.0: "warm", 12.6: "warm"})
    F.plank_door(k, "-y", y0 - 0.14, a, Z0 + 0.1, 2.4, 3.0, "joinery", "stone", "glass_hi")
    hood(k, "-y", y0, a, 3.6, Z0 + 4.2)
    D.piers(k, "-x", x0, y0, y1, 1, Z0 + 0.8, Z0 + H - 0.8, w=0.9)
    for z in (3.0, 7.6, 12.6):                                         # サイロの脇に見える細い壁の窓
        D.arch(k, "-x", x0, 14.2, Z0 + z, 1.4, 2.0, 2, 2, light="warm_dim" if z == 7.6 else None)


def back_intake(k):
    x0, x1, y0, y1, h = INTAKE
    k.wall("stone", "-y", y0, x0 - 0.1, x1 + 0.1, 0.0, 0.14, Z0, Z0 + 0.8)
    k.wall("brick_hi", "-y", y0, x0, x1, 0.0, 0.18, Z0 + h - 0.6, Z0 + h - 0.15)
    D.piers(k, "-y", y0, x0, x1, 4, Z0 + 0.8, Z0 + h - 0.6)
    w = (x1 - x0) / 4
    for i in (0, 2, 3):
        D.arch(k, "-y", y0, x0 + w * (i + 0.5), Z0 + 1.7, 2.3, 2.0)
    F.plank_door(k, "-y", y0 - 0.1, x0 + 1.5 * w, Z0 + 0.1, 3.2, 3.3, "joinery", "stone", "glass_hi")
    hood(k, "-y", y0, x0 + 1.5 * w, 4.4, Z0 + 4.7)
    # 開いた端（-x）: 妻の板・柱・梁
    T.gable_wall(k, "wood_hi", "x", x0 + 0.25, 0.25, y0, y1, Z0 + h, Z0 + h + 3.4)
    k.box("wood", x0 + 0.3, x0 + 0.7, y0, y1, Z0 + h - 0.35, Z0 + h + 0.05)
    k.box("wood", x0 + 0.26, x0 + 0.74, y0 + 3.76, y0 + 4.24, Z0, Z0 + h)


def back_hall(k):
    x0, x1, y0, y1, h, rise = HALL
    n, w = 11, (x1 - x0) / 11
    doors = (2, 5, 8)
    D.rows(k, "-y", y0, x0, x1, n, (1.7, 5.7), 2.1, 2.0, skip={(0, i) for i in doors}, top=Z0 + h - 0.8, light=LIT_HALL["-y"])
    for i in doors:
        a = x0 + w * (i + 0.5)
        F.plank_door(k, "-y", y0 - 0.14, a, Z0 + 0.1, 2.5, 3.0, "joinery", "stone", "glass_hi")
        hood(k, "-y", y0, a, 3.6, Z0 + 4.3, lamp=i != 5)
    pipes(k, "-y", y0 - 0.2, (x0 + 0.35, x0 + 4 * w, x0 + 7 * w, x1 - 0.35), Z0 + h - 0.3)
    D.rows(k, "-x", x0, y0, y1, 4, (1.7, 5.7), 2.3, 2.0, top=Z0 + h - 0.8, light=LIT_HALL["-x"])
    ym = (y0 + y1) / 2
    for mt, r, d in (("brick_hi", 1.75, 0.09), ("sash_w", 1.45, 0.12), ("glass_hi", 1.25, 0.14)):
        disc(k, mt, "-x", x0, ym, Z0 + h + 1.95, r, d)
    k.wall("sash_w", "-x", x0, ym - 0.07, ym + 0.07, 0.0, 0.18, Z0 + h + 0.7, Z0 + h + 3.2)
    k.wall("sash_w", "-x", x0, ym - 1.25, ym + 1.25, 0.0, 0.18, Z0 + h + 1.88, Z0 + h + 2.02)
    zr = Z0 + h + rise
    louvres(k, "-y", ym - 1.7, zr)
    T.gable_wall(k, "joinery", "x", 33.0, 0.3, ym - 1.7, ym + 1.7, zr + 1.29, zr + 2.4)


def back_boiler(k):
    x0, x1, y0, y1, h = BOILER
    D.rows(k, "-x", x0, y0, y1, 3, (1.5,), 2.3, 2.6, skip={(0, 1)}, top=Z0 + h - 0.8)
    D.rows(k, "-y", y0, x0, x1, 2, (1.5,), 2.3, 2.6, skip={(0, 1)}, top=Z0 + h - 0.8)
    F.plank_door(k, "-y", y0 - 0.14, 19.0, Z0 + 0.1, 2.3, 3.0, "joinery", "stone", "glass_hi")
    hood(k, "-y", y0, 19.0, 3.4, Z0 + 4.4)
    x, y = (STACK[0] + STACK[1]) / 2, (STACK[2] + STACK[3]) / 2
    k.wall("stone", "-x", x - 2.3, y - 0.85, y + 0.85, 0.0, 0.12, Z0, Z0 + 2.2)      # 煙突の掃除口
    k.wall("iron", "-x", x - 2.3, y - 0.6, y + 0.6, 0.0, 0.18, Z0 + 0.3, Z0 + 1.9)


def back_office(k):
    x0, x1, y0, y1, h = OFFICE
    D.rows(k, "-x", x0, y0, y1, 4, (1.3, 4.3), 1.45, 1.5, pier=False, ny=2, light=LIT_OFFICE["-x"])
    D.rows(k, "-y", y0, x0, x1, 5, (1.3, 4.3), 1.45, 1.5, skip={(0, 3)}, pier=False, ny=2, light=LIT_OFFICE["-y"])
    a = x0 + (x1 - x0) * 0.7
    F.plank_door(k, "-y", y0 - 0.12, a, Z0 + 0.2, 1.5, 2.3, "joinery", "stone", "glass_hi")
    k.box("stone", a - 1.1, a + 1.1, y0 - 1.2, y0 - 0.1, Z0, Z0 + 0.2)
    hood(k, "-y", y0, a, 2.6, Z0 + 3.3, 1.1, lamp=False)
    pipes(k, "-y", y0, (x0 + 0.3,), Z0 + h - 0.3)
    pipes(k, "-x", x0, (y0 + 0.3, y1 - 0.3), Z0 + h - 0.3)


def back_yard(k, P, m):
    """奥の建物の裏の通路（配置 0 では建物に隠れる所だけに置く）"""
    for i, (x, rx) in enumerate(((14.0, 6.0), (31.0, 8.0), (62.0, 7.0))):
        O.patch(k, "grass", x, 2.2, rx, 1.3, 20 + i, z=0.026 + 0.003 * i, S=S)
    F.hedge(P, m, 20.0, 29.0, 2.0, 3.1, 1.0, 41)
    F.hedge(P, m, 64.0, 72.0, 2.0, 3.1, 1.0, 42)
    D.crates(k, ((40.6, 4.2, 2.2, 2.0, 1.9), (43.0, 4.4, 1.9, 1.9, 1.3), (57.0, 3.8, 2.0, 2.0, 1.6)))
    for x, y in ((37.4, 4.0), (38.5, 4.2), (37.9, 5.1), (53.6, 4.2), (54.6, 3.6)):
        barrel(k, x, y)
    D.sacks(k, 24.0, 4.4, 3, 2, 3, seed=9)
