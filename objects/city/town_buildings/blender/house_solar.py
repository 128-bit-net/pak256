"""太陽光パネルの大屋根の家（2010 年〜。pak256_house_solar）の Blender モデル。MIT License。#1045。

変種は summer・winter と、向きの番号を付けた summer_<n>・winter_<n>（n = 0〜7。回し方は turns.py）。敷地は site_house_era.py。
- 手前へ下る 1 枚の大屋根いっぱいの太陽光パネル。炭色の金属板と木の壁、ウッドデッキ、玄関の脇の電気自動車と充電の柱。
- 番号 4〜7 は、街角の庭へ下る 2 枚の大屋根が谷で合う L 字。庭はウッドデッキ、車は脇の道へ向ける。
"""
import turns
from common import box
from parts import bmat, shrub, wbox
from parts_corner import outset, poly
from parts_facade import back_door, base_mats, boards, car, entrance_door, garden_tree, panes, solar, turned
from parts_roof_planes import Plane, beam, deck, extrude, poly_top, root, shed_walls, snow_of, winter, winter_touch

CELL = 256
ORIGIN_Y = 192
VARIANTS = turns.variants(("summer", "winter"))

X0, X1, Y0, Y1 = -5.2, 6.0, -4.7, 3.9     # 壁
ZF, ZR = 3.75, 8.4                        # 壁の上端（手前・奥）
K = (ZR - ZF) / (Y1 - Y0)
OF, OB, OS = 0.65, 0.35, 0.45              # 屋根の出（手前・奥・左右）
TREE = (10.3, 6.8, 3.7, 1.5)               # 庭の木（x, y, 高さ, 半径）
LEAVES = (71, 51)                         # 木の葉の種（番号 0・番号 1〜3）。71 は、番号 2 で四角く切れて見える

# 角の形（番号 4〜7。番号 4 の向き）
CO, CI, CF = -7.0, -0.2, 6.4                 # 高い裏の壁・庭の壁・翼の端（x と y で同じ）
CPLAN = [(CO, CO), (CF, CO), (CF, CI), (CI, CI), (CI, CF), (CO, CF)]


def build(variant):
    season, n = turns.split(variant)
    P = root("house_solar")
    (corner if turns.is_corner(n) else straight)(P, season, n)
    return turns.turn(P, n)


def mats(P):
    """材質（角の形も同じ物を使う）"""
    m = base_mats(P, (0.105, 0.112, 0.125), sash=(0.030, 0.032, 0.036), trim=(0.55, 0.56, 0.57), metal=0.3, curtain=(0.62, 0.58, 0.50),
                  rough=0.55, spec=0.4, streak=(1.6, 0.03), grime=(0.08, 0.3, 1.0))
    boards(m["wall"], P, 0.72, 0.62, True, 0.2)
    wood = bmat("cedar", (0.56, 0.285, 0.115), P, rough=0.65, noise=(3, 0.12))
    boards(wood, P, 0.6, 0.72, True, 0.22)
    plank = bmat("deckplank", (0.44, 0.26, 0.135), P, rough=0.75, noise=(3, 0.12))
    boards(plank, P, 0.6, 0.74, True, 0.22)
    roof = bmat("roofmetal", (0.24, 0.25, 0.27), P, rough=0.5, spec=0.4)
    edge = bmat("roofedge", (0.62, 0.63, 0.64), P, rough=0.5)
    door = bmat("door", (0.62, 0.60, 0.55), P, rough=0.5)
    white = bmat("evpost", (0.72, 0.73, 0.74), P, rough=0.4)
    green = bmat("evmark", (0.06, 0.42, 0.16), P, rough=0.5)
    return m, wood, plank, roof, edge, door, white, green


def straight(P, season, n):
    """番号 0〜3 の形（正面 +y）"""
    m, wood, plank, roof, edge, door, white, green = mats(P)
    if season == "winter":
        winter(P)

    box("plinth", X0 - 0.04, X1 + 0.04, Y0 - 0.04, Y1 + 0.04, 0, 0.35, m["stone"], parent=P)
    shed_walls("wall", "x", Y0, Y1, X0, X1, 0.3, ZR, ZF, m["wall"], P)

    # 大屋根: 手前（+y）へ下る 1 枚。縁は明るい金属
    yf, yb = Y1 + OF, Y0 - OB
    zf, zb = ZF - OF * K + 0.14, ZR + OB * K + 0.14
    x0, x1 = X0 - OS, X1 + OS
    pl = deck("roof", [(x0, yf, zf), (x1, yf, zf), (x1, yb, zb), (x0, yb, zb)], roof, P)
    if snow_of(P):                                                           # 雪は屋根の下地に薄く。パネルは頭を出し、所々に雪が残る
        deck("snowroof", [(x0 + 0.05, yf, zf), (x1 - 0.05, yf, zf), (x1 - 0.05, yb, zb), (x0 + 0.05, yb, zb)], snow_of(P), P, 0.05, 0.215)
    for x in (x0, x1):
        beam("verge", (x, yf, zf), (x, yb, zb), 0.14, 0.40, edge, P, -0.03)
    beam("gut", (x0 - 0.07, yf + 0.06, zf), (x1 + 0.07, yf + 0.06, zf), 0.16, 0.36, edge, P, -0.03)
    beam("top", (x0 - 0.07, yb - 0.05, zb), (x1 + 0.07, yb - 0.05, zb), 0.16, 0.40, edge, P)
    w, ln = x1 - x0, pl.ts((x0, yb, zb))[1]
    solar(P, pl, 0.55, w - 0.55, 0.55, ln - 0.6, 7, 5)

    # 表: 左に玄関（木の壁）、右にデッキへの大きな窓
    wbox(P, "+y", Y1, X0 + 0.02, -1.5, 0.0, 0.07, 0.35, ZF - 0.05, wood, name="cedar")
    entrance_door(P, "+y", Y1 + 0.07, -2.6, m, door, z=0.38, frame=m["sash"])
    panes(P, "+y", Y1 + 0.07, -4.75, -4.05, 0.8, 2.8, 1, m)
    panes(P, "+y", Y1, -0.7, 5.3, 0.5, 2.85, 5, m, lit=(1, 3), curtains=(0,), floor=True)
    # 右の面: 屋根の傾きに沿って高くなる縦長の窓と、手前の角の木
    wbox(P, "+x", X1, 2.0, Y1 + 0.0, 0.0, 0.07, 0.35, ZF + 0.0, wood, name="cedar")
    for a, z0, z1, lit in ((0.9, 0.9, 4.4, ()), (-0.9, 0.9, 5.4, (0,)), (-2.7, 0.9, 6.4, ())):
        panes(P, "+x", X1, a - 0.42, a + 0.42, z0, 2.9, 1, m, split=0.7)          # 1 階と 2 階の窓を、間の板で 1 本につなぐ
        wbox(P, "+x", X1, a - 0.54, a + 0.54, -0.03, 0.09, 3.03, 3.27, m["sash"], name="spandrel")
        panes(P, "+x", X1, a - 0.42, a + 0.42, 3.4, z1, 1, m, lit=lit, split=0.4)
    # 裏と左（番号 1〜3 で画面に出る面）: 縦長の窓の列・木の帯と勝手口・株
    bd = 0.4
    wbox(P, "-y", Y0, bd - 1.1, bd + 1.1, -0.02, 0.07, 0.35, ZR - 0.05, wood, name="cedarback")
    back_door(P, "-y", Y0 - 0.07, bd, m, door, 0.35)
    panes(P, "-y", Y0 - 0.07, bd - 0.6, bd + 0.6, 3.9, 5.4, 2, m, lit=(0,), split=0.4)
    for i, c in enumerate((-4.1, -2.1, 2.9, 4.9)):
        panes(P, "-y", Y0, c - 0.45, c + 0.45, 1.0, 2.9, 1, m, lit=(0,) if i == 1 else (), split=0.7)
        wbox(P, "-y", Y0, c - 0.57, c + 0.57, -0.03, 0.09, 3.03, 3.27, m["sash"], name="spandrel")
        panes(P, "-y", Y0, c - 0.45, c + 0.45, 3.4, 5.6, 1, m, lit=(0,) if i == 3 else (), split=0.4)
    wbox(P, "-x", X0, 2.0, Y1, 0.0, 0.07, 0.35, ZF, wood, name="cedar")
    for a, z1, l0, l1 in ((0.9, 4.4, (0,), ()), (-0.9, 5.4, (), ()), (-2.7, 6.4, (), (0,))):
        panes(P, "-x", X0, a - 0.42, a + 0.42, 0.9, 2.9, 1, m, lit=l0, light="warm_dim", split=0.7)
        wbox(P, "-x", X0, a - 0.54, a + 0.54, -0.03, 0.09, 3.03, 3.27, m["sash"], name="spandrel")
        panes(P, "-x", X0, a - 0.42, a + 0.42, 3.4, z1, 1, m, lit=l1, split=0.4)
    for i, (x, y) in enumerate(((-4.1, Y0 - 0.6), (-3.0, Y0 - 0.6), (2.4, Y0 - 0.6), (3.6, Y0 - 0.6), (4.8, Y0 - 0.6), (X0 - 0.65, -3.6), (X0 - 0.65, -1.8),
                                (X0 - 0.65, 0.0))):
        shrub(P, x, y, 0.46, 0.65, m["leaf"], 170 + i)

    # ウッドデッキ（低い台・段・机といす）
    dx0, dx1, dy = -1.1, 5.9, Y1 + 2.7
    box("deck", dx0, dx1, Y1 + 0.02, dy, 0.18, 0.42, plank, parent=P)
    box("deckbase", dx0 + 0.1, dx1 - 0.1, Y1 + 0.05, dy - 0.1, 0.0, 0.18, m["stone"], parent=P)
    box("deckstep", 1.2, 3.4, dy, dy + 0.5, 0.0, 0.21, plank, parent=P)
    box("table", 3.0, 4.4, Y1 + 1.2, Y1 + 2.0, 0.74, 0.83, white, parent=P)
    box("tleg", 3.6, 3.8, Y1 + 1.5, Y1 + 1.7, 0.42, 0.74, white, parent=P)
    for x in (2.15, 4.85):
        box("seat", x, x + 0.5, Y1 + 1.35, Y1 + 1.85, 0.58, 0.68, wood, parent=P)
        box("sleg", x + 0.1, x + 0.4, Y1 + 1.45, Y1 + 1.75, 0.42, 0.58, wood, parent=P)

    # 玄関の左脇の EV と充電の柱
    car(P, -7.9, 5.6, (0.74, 0.76, 0.78), front=1, roof=(0.03, 0.032, 0.036))
    box("ev", -6.35, -6.05, 3.9, 4.15, 0.0, 1.35, white, parent=P)
    box("evm", -6.32, -6.08, 4.14, 4.18, 0.85, 1.2, green, parent=P)
    for i, y in enumerate((-3.6, -2.6, -1.6, 0.0, 1.0)):
        shrub(P, X1 + 0.65, y, 0.46, 0.65, m["leaf"], 160 + i)
    if n:                                       # 番号 1〜3 では、敷地に置くと切れるので建物の側に置く（番号 0 は敷地）
        garden_tree(P, *TREE, LEAVES[1])
    if season == "winter":
        winter_touch(P, "roofedge", "deckplank", "cedar", "evpost")


# ---------- 角の形（番号 4〜7） ----------
def wall_top(t):
    """庭の壁からの奥行きで決まる、壁の上端"""
    return ZF + (CI - t) * K


def valley_panels(P, pl, tmax):
    """谷で斜めに切れる面の太陽光パネル。段ごとに、谷の手前まで並べる（tmax(s) = 段の下端での軒に沿った長さ）"""
    cell = bmat("pvcell", (0.012, 0.030, 0.095), P, rough=0.22, spec=0.6, noise=(0.5, 0.18))
    frame = bmat("pvframe", (0.30, 0.34, 0.40), P, rough=0.5)
    ln = (CI + OF - CO + OB) * (1 + K * K) ** 0.5
    ns = 5
    ds, dt = (ln - 1.1) / ns, 1.62
    for j in range(ns):
        s = 0.5 + j * ds
        for i in range(int((tmax(s) - 0.5 - 0.35) / dt)):
            t = 0.5 + i * dt
            pl.slab("pv_frame", t, t + dt, s, s + ds, 0.12, 0.20, frame, P)
            pl.slab("pv", t + 0.06, t + dt - 0.06, s + 0.06, s + ds - 0.06, 0.14, 0.24, cell, P)


def corner(P, season, n):
    """番号 4 の向き（+y と +x が道）で作る"""
    m, wood, plank, roof, edge, door, white, green = mats(P)
    if season == "winter":
        winter(P)
    poly("plinth", outset(CPLAN, 0.04), 0, 0.35, m["stone"], P)
    # 壁は谷の線で 2 つに分ける（裏の角で重ねると、同じ平面が黒い画素になる）
    poly_top(P, "wall_a", [(CO, CO), (CF, CO), (CF, CI), (CI, CI)], 0.3, lambda x, y: wall_top(y), m["wall"])
    poly_top(P, "wall_b", [(CO, CO), (CI, CI), (CI, CF), (CO, CF)], 0.3, lambda x, y: wall_top(x), m["wall"])
    # 屋根 2 枚: 庭の側が低い。谷は入り隅から裏の角へ
    a, b, e = CO - OB, CI + OF, CF + OS

    def z(t):
        return wall_top(t) + 0.14
    pa = deck("roof_a", [(e, b, z(b)), (b, b, z(b)), (a, a, z(a)), (e, a, z(a))], roof, P)
    deck("roof_b", [(b, b, z(b)), (b, e, z(b)), (a, e, z(a)), (a, a, z(a))], roof, P)
    if snow_of(P):                                                           # 雪は下地に薄く、谷に厚く。パネルは頭を出し、所々に雪が残る
        d = 0.05
        deck("snow_a", [(e - d, b, z(b)), (b, b, z(b)), (a, a, z(a)), (e - d, a, z(a))], snow_of(P), P, 0.05, 0.215)
        deck("snow_b", [(b, b, z(b)), (b, e - d, z(b)), (a, e - d, z(a)), (a, a, z(a))], snow_of(P), P, 0.05, 0.212)
        beam("snow_valley", (b, b, z(b)), (a, a, z(a)), 0.9, 0.14, snow_of(P), P, 0.22)
    q = 1 / (1 + K * K) ** 0.5
    valley_panels(P, pa, lambda s: e - b + s * q)
    # もう 1 枚は軒の始まりが谷の側なので、鏡にした面で並べる
    pm = Plane((b, e, z(b)), (b, b, z(b)), (a, e, z(a)))
    valley_panels(P, pm, lambda s: e - b + s * q)
    beam("valley", (b, b, z(b)), (a, a, z(a)), 0.42, 0.10, edge, P, 0.05)
    for k, sw in enumerate((False, True)):
        def w(x, y, zz):
            return (y, x, zz) if sw else (x, y, zz)
        beam("verge", w(e, b, z(b)), w(e, a, z(a)), 0.14, 0.40, edge, P, -0.03)
        beam("gut", w(b, b + 0.06, z(b)), w(e + 0.07, b + 0.06, z(b)), 0.16, 0.36 - 0.01 * k, edge, P, -0.03)
        beam("top", w(a - 0.05, a - 0.05, z(a)), w(e + 0.07, a - 0.05, z(a)), 0.16, 0.40 - 0.01 * k, edge, P)

    # 庭の側: デッキへの大きな窓
    for side, lit, cur in (("+y", (1, 3), (4,)), ("+x", (2,), (0,))):
        panes(P, side, CI, 0.5, 5.9, 0.5, 2.85, 5, m, lit=lit, curtains=cur, floor=True)
    # 翼の端（道の側）: 庭の側の木の壁と、屋根に沿って高くなる縦長の窓。+y の端に玄関
    for side, lit in (("+y", 1), ("+x", 0)):
        prof = [(-2.9, 0.35), (CI, 0.35), (CI, ZF - 0.05), (-2.9, wall_top(-2.9) - 0.05)]
        extrude("cedar", prof, "y" if side == "+y" else "x", CF - 0.02, CF + 0.07, wood, P)
        for i, (c, z1) in enumerate(((-4.0, 5.3), (-5.6, 6.2))):
            panes(P, side, CF, c - 0.45, c + 0.45, 0.9, 2.9, 1, m, lit=(0,) if (i, side) == (1, "+x") else (), split=0.7)
            wbox(P, side, CF, c - 0.57, c + 0.57, -0.03, 0.09, 3.03, 3.27, m["sash"], name="spandrel")
            panes(P, side, CF, c - 0.45, c + 0.45, 3.4, z1 - 0.3, 1, m, lit=(0,) if i == lit else (), split=0.4)
    entrance_door(P, "+y", CF + 0.07, -1.5, m, door, z=0.38, frame=m["sash"])
    panes(P, "+x", CF + 0.07, -2.3, -0.8, 1.0, 2.6, 2, m, lit=(1,))
    # 高い裏の 2 面: 縦長の窓の列、木の帯と勝手口
    for side, bd, lits in (("-y", 1.2, (0, 3)), ("-x", 0.4, (1, 2))):
        wbox(P, side, CO, bd - 1.1, bd + 1.1, -0.02, 0.07, 0.35, wall_top(CO) - 0.05, wood, name="cedarback")
        back_door(P, side, CO - 0.07, bd, m, door, 0.35)
        panes(P, side, CO - 0.07, bd - 0.6, bd + 0.6, 3.9, 5.4, 2, m, lit=(0,), split=0.4)
        for i, c in enumerate((-5.4, -3.4, bd - 2.4 if side == "-y" else -1.5, 3.4, 5.2)):
            panes(P, side, CO, c - 0.45, c + 0.45, 1.0, 2.9, 1, m, lit=(0,) if i == lits[0] else (), split=0.7)
            wbox(P, side, CO, c - 0.57, c + 0.57, -0.03, 0.09, 3.03, 3.27, m["sash"], name="spandrel")
            panes(P, side, CO, c - 0.45, c + 0.45, 3.4, 5.6, 1, m, lit=(0,) if i == lits[1] else (), split=0.4)

    # 街角の庭のウッドデッキ（低い台・段・机といす）
    d = 4.6
    box("deck", CI + 0.02, d, CI + 0.02, d, 0.18, 0.42, plank, parent=P)
    box("deckbase", CI + 0.05, d - 0.1, CI + 0.05, d - 0.1, 0.0, 0.18, m["stone"], parent=P)
    box("deckstep", 1.4, 3.6, d, d + 0.5, 0.0, 0.21, plank, parent=P)
    box("deckstep", d, d + 0.5, 1.4, 3.6, 0.0, 0.21, plank, parent=P)
    box("table", 1.9, 3.1, 1.9, 3.1, 0.74, 0.83, white, parent=P)
    box("tleg", 2.4, 2.6, 2.4, 2.6, 0.42, 0.74, white, parent=P)
    for x, y in ((2.5, 1.35), (2.5, 3.65), (1.35, 2.5), (3.65, 2.5)):
        box("seat", x - 0.26, x + 0.26, y - 0.26, y + 0.26, 0.58, 0.68, wood, parent=P)
        box("sleg", x - 0.15, x + 0.15, y - 0.15, y + 0.15, 0.42, 0.58, wood, parent=P)
    # 脇の道の EV と充電の柱
    turned(P, (9.6, -4.6), 90, lambda: car(P, 0, 0, (0.74, 0.76, 0.78), front=1, roof=(0.03, 0.032, 0.036)))
    box("ev", 7.0, 7.25, -3.1, -2.8, 0.0, 1.35, white, parent=P)
    box("evm", 7.24, 7.28, -3.07, -2.83, 0.85, 1.2, green, parent=P)
    for i, (x, y) in enumerate(((-5.8, CF + 0.6), (-4.8, CF + 0.6), (-3.8, CF + 0.6), (-5.4, CO - 0.6), (-3.4, CO - 0.6), (3.4, CO - 0.6), (5.2, CO - 0.6),
                                (CO - 0.6, -5.4), (CO - 0.6, -3.4), (CO - 0.6, 3.4), (CO - 0.6, 5.2))):
        shrub(P, x, y, 0.46, 0.65, m["leaf"], 160 + i)
    garden_tree(P, 9.2, 9.0, 3.7, 1.55, 51)
    if season == "winter":
        winter_touch(P, "roofedge", "deckplank", "cedar", "evpost")
