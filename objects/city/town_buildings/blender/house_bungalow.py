"""戦後の平屋（1950 年〜。pak256_house_bungalow）の Blender モデル。MIT License。#1045。

変種は summer・winter と、向きの番号を付けた summer_<n>・winter_<n>（n = 0〜7。回し方は turns.py）。敷地は site_house_era.py。
- 低く広い緑の寄棟・深い軒・小さな切妻の玄関・掃き出し窓と縁側。壁 13m × 8.8m、棟まで約 6m。
- 番号 4〜7 は、寄棟を L 字に折り、街角を向く入り隅に 45° の玄関を置く。
"""
import turns
from common import box, cyl
from parts import ac_unit, bmat, light_inside, shrub, snow_cap, wbox
from parts_corner import outset, poly
from parts_facade import back_door, base_mats, boards, entrance_door, garden_tree, panes, turned, win
from parts_roof_planes import beam, extrude, gable, hip, ridge_snow, root, snow_of, tiled, winter, winter_touch

CELL = 256
ORIGIN_Y = 192
VARIANTS = turns.variants(("summer", "winter"))

X0, X1, Y0, Y1 = -6.5, 6.5, -4.8, 4.0     # 壁
H, K, EAVE = 3.45, 0.52, 0.75              # 壁の高さ・勾配・軒の出
DX = -1.5                                 # 玄関の中心
TREE = (-9.2, 4.3, 3.3, 1.5, 21)           # 庭の木（x, y, 高さ, 半径, 葉の種）
LAUNDRY = (3.4, 8.7)                      # 物干しの端

# 角の形（番号 4〜7。番号 4 の向き）
CO, CI, CF = -6.8, 0.2, 6.8                 # 外の壁・入り隅の壁・翼の端（x と y で同じ）
CLEG = 2.0                                 # 入り隅を 45° に埋める玄関の脚
CPLAN = [(CO, CO), (CF, CO), (CF, CI), (CI + CLEG, CI), (CI, CI + CLEG), (CI, CF), (CO, CF)]


def build(variant):
    season, n = turns.split(variant)
    P = root("house_bungalow")
    (corner if turns.is_corner(n) else straight)(P, season, n)
    return turns.turn(P, n)


def mats(P):
    """材質（角の形も同じ物を使う）"""
    m = base_mats(P, (0.86, 0.74, 0.52), sash=(0.30, 0.17, 0.085), trim=(0.62, 0.56, 0.45))
    tile = bmat("greentile", (0.060, 0.125, 0.072), P, rough=0.65, spec=0.3, noise=(2.5, 0.12), bump=(30, 0.25))
    butt = bmat("greenbutt", (0.018, 0.036, 0.022), P, rough=0.8)
    wood = bmat("boards", (0.27, 0.145, 0.070), P, rough=0.75, noise=(3, 0.12))
    boards(wood, P, 0.66, 0.72, True, 0.2)
    post = bmat("post", (0.30, 0.17, 0.085), P, rough=0.6)
    door = bmat("door", (0.36, 0.155, 0.065), P, rough=0.5)
    return m, tile, butt, wood, post, door


def porch(P, m, tile, butt, post, door, dx, y1):
    """玄関（+y の面。壁は y1、中心は dx）"""
    # 玄関: 小さな切妻の庇を 2 本の柱で支える
    entrance_door(P, "+y", y1 + 0.05, dx - 0.2, m, door, z=0.40, w=1.15, frame=m["trim"])
    ph = 2.95
    gable("porch", "y", dx, 1.35, y1 - 2.4, y1 + 1.05, ph, 0.62, 0.0, 0.15, 0.25, tile, butt, m["trim"], P)
    extrude("pgable", [(dx - 1.33, ph - 0.02), (dx + 1.33, ph - 0.02), (dx, ph + 0.79)], "y", y1 + 0.85, y1 + 1.0, m["wall"], P)
    # 庇は浅く、右の柱は戸を隠さない所に。柱の表に門灯、段の前に明るい踏み石
    pale = bmat("palestone", (0.60, 0.565, 0.48), P, rough=0.9, noise=(3, 0.06))
    lamp = bmat("porchlamp", (0.86, 0.80, 0.62), P, rough=0.4)
    for s in (-1, 1):
        x = dx + s * 1.24
        box("post", x - 0.1, x + 0.1, y1 + 0.76, y1 + 0.96, 0.0, ph - 0.05, post, parent=P)
        before = set(P.children)
        wbox(P, "+y", y1 + 0.96, x - 0.19, x + 0.19, 0.0, 0.2, 1.62, 2.12, lamp, name="lamp")
        light_inside(P, before, "+y", x - 0.13, x + 0.13, 1.68, 2.06, {lamp: "warm"})
        wbox(P, "+y", y1 + 0.96, x - 0.24, x + 0.24, 0.0, 0.25, 2.12, 2.22, post, name="lampcap")
    box("stoop", dx - 1.45, dx + 1.45, y1 + 0.02, y1 + 2.3, 0.0, 0.16, pale, parent=P)


def laundry(P, at, deg=0):
    """物干し（夏だけ。冬は柱と竿だけが雪の上に細い点で残るので、丸ごと外す）。at から +x へ 7.2m（deg 回す）"""
    def make():
        pole = bmat("dryer", (0.45, 0.43, 0.40), P, rough=0.5)
        for x in (0.0, 7.2):
            cyl("pole", x, 0.0, 1.05, 0.09, 2.1, "z", pole, verts=8, parent=P)
            box("polearm", x - 0.06, x + 0.06, -0.5, 0.5, 1.95, 2.05, pole, parent=P)
        box("polebar", 0.0, 7.2, -0.03, 0.03, 1.98, 2.04, pole, parent=P)
        for i, (x, w, h, c) in enumerate(((0.6, 1.5, 1.25, (0.80, 0.80, 0.77)), (2.4, 1.0, 0.9, (0.20, 0.33, 0.52)),
                                          (3.7, 1.6, 1.3, (0.82, 0.80, 0.72)), (5.6, 1.0, 0.95, (0.62, 0.20, 0.16)))):
            box("cloth", x, x + w, -0.04, 0.04, 1.98 - h, 1.98, bmat(f"cloth{i}", c, P, rough=0.95), parent=P)
    turned(P, at, deg, make)


def straight(P, season, n):
    """番号 0〜3 の形（正面 +y）"""
    m, tile, butt, wood, post, door = mats(P)
    if season == "winter":
        winter(P)

    # 基礎・腰までの板張り・漆喰
    box("plinth", X0 - 0.04, X1 + 0.04, Y0 - 0.04, Y1 + 0.04, 0, 0.35, m["stone"], parent=P)
    box("wall", X0, X1, Y0, Y1, 0.3, H, m["wall"], parent=P)
    box("wains", X0 - 0.05, X1 + 0.05, Y0 - 0.05, Y1 + 0.05, 0.35, 1.0, wood, parent=P)
    zr = hip("roof", X0, X1, Y0, Y1, H, K, EAVE, tile, butt, m["trim"], P)

    porch(P, m, tile, butt, post, door, DX, Y1)

    # 表: 左に引き違いの窓、右に縁側の付いた 4 枚の掃き出し窓。右の面: 窓 2 つ
    win(P, "+y", Y1 + 0.05, -4.7, 1.1, 2.0, 1.4, m, "both", "warm")
    panes(P, "+y", Y1 + 0.05, 1.2, 5.8, 0.55, 2.55, 4, m, lit=(1,), curtains=(0, 3), floor=True)
    wbox(P, "+y", Y1 + 0.05, 0.9, 6.1, 0.02, 1.0, 0.24, 0.40, post, name="engawa")
    for a in (1.1, 3.5, 5.9):
        wbox(P, "+y", Y1 + 0.05, a - 0.1, a + 0.1, 0.75, 0.95, 0.0, 0.24, m["stone"], name="eleg")
    for a, k, lit in ((2.0, "both", None), (-2.4, "open", "warm_dim")):
        win(P, "+x", X1 + 0.05, a, 1.1, 1.8, 1.4, m, k, lit)
    # 裏と左（番号 1〜3 で画面に出る面）: 窓・勝手口・室外機・株
    for a, k, lit in ((-2.8, "open", "warm_dim"), (0.6, "both", None), (2.8, "right", None)):
        win(P, "-x", X0 - 0.05, a, 1.05, 1.5, 1.2, m, k, lit)
    for a, w, k, lit in ((-4.6, 1.8, "both", None), (-1.9, 1.5, "open", "warm"), (2.6, 1.1, "right", None), (4.8, 1.5, "open", "warm_dim")):
        win(P, "-y", Y0 - 0.05, a, 1.05, w, 1.3, m, k, lit)
    back_door(P, "-y", Y0 - 0.05, 0.6, m, door, 0.35)
    ac_unit(P, "-y", Y0 - 0.05, 3.7, m["trim"], m["g_lo"])
    for i, (x, y) in enumerate(((-5.6, Y0 - 0.75), (-4.2, Y0 - 0.75), (-2.6, Y0 - 0.75), (X0 - 0.75, -3.4), (X0 - 0.75, -0.2), (X0 - 0.75, 1.0))):
        shrub(P, x, y, 0.47, 0.7, m["leaf"], 75 + i)

    # 低い煙突（棟の少し後ろ）と、窓の下の株
    box("chim", 2.0, 2.9, -2.1, -1.3, zr - 1.4, zr + 0.65, m["wall"], parent=P)
    box("chimcap", 1.9, 3.0, -2.2, -1.2, zr + 0.65, zr + 0.85, m["stone"], parent=P)
    for i, (x, r) in enumerate(((-5.6, 0.5), (-4.6, 0.45), (-3.6, 0.5))):
        shrub(P, x, Y1 + 0.75, r, 0.75, m["leaf"], 60 + i)
    for i, y in enumerate((-3.2, -2.1, 1.3, 2.5)):
        shrub(P, X1 + 0.75, y, 0.48, 0.7, m["leaf"], 70 + i)
    if n:                                       # 番号 1〜3 では、敷地に置くと切れるので建物の側に置く（番号 0 は敷地）
        garden_tree(P, *TREE)
        if season != "winter":
            laundry(P, LAUNDRY)
    if season == "winter":
        snow_cap("snowChim", P, 1.9, 3.0, -2.2, -1.2, zr + 0.84, 0.16, snow_of(P))
        winter_touch(P)


# ---------- 角の形（番号 4〜7） ----------
def hip_l(P, tile, butt, trim):
    """L 字の寄棟。出た角と翼の端は隅棟、入り隅は谷。棟の高さを返す"""
    a, b, f = CO - EAVE, CI + EAVE, CF + EAVE
    ze, r = H - EAVE * K, (b - a) / 2
    c, zr = a + r, ze + r * K

    def e(x, y):
        return (x, y, ze)

    top, rx, ry = (c, c, zr), (f - r, c, zr), (c, f - r, zr)
    for i, pts in enumerate(([e(a, a), e(f, a), rx, top], [e(f, a), e(f, b), rx], [e(f, b), e(b, b), top, rx],
                             [e(b, b), e(b, f), ry, top], [e(b, f), e(a, f), ry], [e(a, f), e(a, a), top, ry])):
        tiled(f"roof{i}", pts, tile, butt, P)
    for p, q in ((e(a, a), top), (e(f, a), rx), (e(f, b), rx), (e(b, f), ry), (e(a, f), ry)):
        beam("roof_hip", p, q, 0.36, 0.26, tile, P, 0.12)
        ridge_snow(p, q, P)
    beam("roof_valley", e(b, b), top, 0.34, 0.10, butt, P, 0.13)
    beam("roof_ridge", top, rx, 0.44, 0.26, tile, P, 0.16)
    beam("roof_ridge", top, ry, 0.44, 0.255, tile, P, 0.16)
    ridge_snow(top, rx, P, 0.34)
    ridge_snow(top, ry, P, 0.335)
    g, z = 0.08, ze - 0.08
    ring = [(a - g, a - g), (f + g, a - g), (f + g, b + g), (b + g, b + g), (b + g, f + g), (a - g, f + g)]
    for p, q in zip(ring, ring[1:] + ring[:1]):
        beam("roof_gut", (*p, z), (*q, z), 0.2, 0.2, trim, P)
    return zr


def corner(P, season, n):
    """番号 4 の向き（+y と +x が道）で作る"""
    m, tile, butt, wood, post, door = mats(P)
    if season == "winter":
        winter(P)
    poly("plinth", outset(CPLAN, 0.04), 0, 0.35, m["stone"], P)
    poly("wall", CPLAN, 0.3, H, m["wall"], P)
    poly("wains", outset(CPLAN, 0.05), 0.35, 1.0, wood, P)
    zr = hip_l(P, tile, butt, m["trim"])
    turned(P, (CI, CI), 45, lambda: porch(P, m, tile, butt, post, door, 0.0, CLEG / 2 ** 0.5))

    # 庭に向いた 2 つの面: 掃き出し窓と縁側
    for side, lit, cur in (("+y", (1,), (2,)), ("+x", (0,), (2,))):
        panes(P, side, CI + 0.05, 3.1, 6.3, 0.55, 2.55, 3, m, lit=lit, curtains=cur, floor=True)
        wbox(P, side, CI + 0.05, 2.9, 6.6, 0.02, 1.0, 0.24, 0.40, post, name="engawa")
        for a in (3.1, 4.8, 6.4):
            wbox(P, side, CI + 0.05, a - 0.1, a + 0.1, 0.75, 0.95, 0.0, 0.24, m["stone"], name="eleg")
    # 翼の端（道の側）: 窓 2 つずつ
    for side, lits in (("+y", ("warm", None)), ("+x", (None, "warm_dim"))):
        for a, k, lit in zip((-5.1, -1.5), ("both", "open"), lits):
            win(P, side, CF + 0.05, a, 1.1, 1.8, 1.4, m, k, lit)
    # 裏の 2 つの面: 窓 3 つ、台所の勝手口、室外機、計器
    for side, lits, bd in (("-y", ("warm", None, None), 0.0), ("-x", (None, None, "warm_dim"), 1.4)):
        for a, k, lit in zip((-5.2, bd - 2.6, 5.0), ("open", "right", "both"), lits):
            win(P, side, CO - 0.05, a, 1.1, 1.6, 1.3, m, k, lit)
        back_door(P, side, CO - 0.05, bd, m, door)
        ac_unit(P, side, CO - 0.05, bd + 1.6, m["trim"], m["g_lo"])
    box("chim", 2.2, 3.1, -4.7, -3.9, zr - 1.4, zr + 0.65, m["wall"], parent=P)
    box("chimcap", 2.1, 3.2, -4.8, -3.8, zr + 0.65, zr + 0.85, m["stone"], parent=P)
    for i, (x, y) in enumerate(((-6.0, CF + 0.75), (-5.0, CF + 0.75), (-1.6, CF + 0.75), (-0.7, CF + 0.75), (CF + 0.75, -5.8), (CF + 0.75, -3.0),
                                (CF + 0.75, -2.0),
                                (-3.6, CO - 0.7), (6.0, CO - 0.7), (CO - 0.7, -3.8), (CO - 0.7, 6.0))):
        shrub(P, x, y, 0.48, 0.72, m["leaf"], 60 + i)
    if season != "winter":                                               # 冬は柱と竿だけが雪の上に細い点で残るので、丸ごと外す
        laundry(P, (10.6, -7.6), -90)
    garden_tree(P, 9.6, -10.3, 3.3, 1.4, 21)
    if season == "winter":
        snow_cap("snowChim", P, 2.1, 3.2, -4.8, -3.8, zr + 0.84, 0.16, snow_of(P))
        winter_touch(P)
