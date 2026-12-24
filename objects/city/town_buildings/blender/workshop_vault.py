"""かまぼこ屋根の町工場（1950 年〜。pak256_workshop_vault）の Blender モデル。MIT License。#1046。

変種は summer・winter と、向きの番号を付けた summer_<n>・winter_<n>（n = 0〜7。回し方は turns.py）。敷地は site_shop_era.py。
- 波板のかまぼこ屋根の棟と、平らな屋根の事務所。妻に緑の引き戸と半円の窓、裏に鉄の煙突と油のタンク。
- 番号 4〜7 は、大小のかまぼこを L 字に組み、搬入口を 2 つの道へ向ける。入り隅に事務所。
"""
import math

import turns
from common import G, box, cyl
from parts import _make_consistent, bmat, flat_shade_caps, light_inside, mesh_obj, snow_cap, wbox
from parts_facade import base_mats, boards, bricks, entrance_door, turned, win
from parts_industrial import steel_window
from parts_roof_planes import beam, extrude, root, snow_of, winter, winter_touch

CELL = 256
ORIGIN_Y = 192
VARIANTS = turns.variants(("summer", "winter"))

CX, R, Z0 = -2.0, 5.0, 0.55               # かまぼこの中心・半径・立ち上がり
Y0, Y1 = -6.2, 4.6
OX0, OX1, OY0, OY1, OH = CX + R - 0.3, 7.3, -0.6, 4.2, 3.1   # 事務所
STACK, TANK = (4.55, -2.0), (6.5, -4.1)   # 煙突・タンク

# 角の形（番号 4〜7。番号 4 の向き）
CCX, CR, CY0, CY1 = -4.8, 4.7, -8.4, 4.6      # 大きい棟（搬入口は +y）
CCY, CR2, CX1 = -4.2, 4.0, 6.6               # 小さい棟（搬入口は +x）
COX0, COX1, COY0, COY1 = -0.4, 4.8, -0.6, 4.2   # 事務所
CSTACK, CTANK = (0.9, -9.5), (4.4, -10.2)


def build(variant):
    season, n = turns.split(variant)
    P = root("workshop_vault")
    (corner if turns.is_corner(n) else straight)(P, season, n)
    return turns.turn(P, n)


def mats(P):
    """材質（角の形も同じ物を使う）"""
    m = base_mats(P, (0.80, 0.73, 0.57), sash=(0.17, 0.20, 0.19), trim=(0.70, 0.68, 0.61), metal=0.2)
    metal = bmat("galv", (0.40, 0.42, 0.42), P, rough=0.5, spec=0.45, noise=(0.9, 0.08), noise2=(0.35, 0.14, 0.42, 0.60))
    rim = bmat("rim", (0.58, 0.58, 0.55), P, rough=0.5)
    ochre = bmat("endwall", (0.62, 0.395, 0.135), P, rough=0.75, noise=(2.0, 0.07), streak=(1.4, 0.12, True), grime=(0.18, 0.5, 1.8))
    boards(ochre, P, 0.66, 0.80, True, 0.24)
    green = bmat("doorgreen", (0.060, 0.155, 0.110), P, rough=0.6, noise=(3, 0.08))
    greenl = bmat("doorbar", (0.13, 0.28, 0.20), P, rough=0.6)
    iron = bmat("stackiron", (0.115, 0.085, 0.072), P, rough=0.6, noise=(1.5, 0.18))
    band = bmat("stackband", (0.30, 0.28, 0.26), P, rough=0.5)
    tankm = bmat("tank", (0.36, 0.115, 0.065), P, rough=0.6, noise=(1.2, 0.12), streak=(1.4, 0.15, True))
    skyl = bmat("skylight", (0.50, 0.58, 0.58), P, rough=0.3)
    roof = bmat("flatroof", (0.30, 0.285, 0.26), P, rough=0.95, noise=(1.0, 0.07))
    dark = bmat("ventdark", (0.035, 0.035, 0.038), P, rough=0.8)
    brick = bmat("lowbrick", (0.32, 0.125, 0.08), P, rough=0.9, noise=(6, 0.1))
    bricks(brick, P, 0.8, 0.4, 0.14, 1.3)
    return m, metal, rim, ochre, green, greenl, iron, band, tankm, skyl, roof, dark, brick


def arc(P, name, cx, z0, y0, y1, r0, r1, a0, a1, m, seg=40):
    """かまぼこの弧の帯（軸は y の向き）。角は +x の水平から反時計回り（度）。r0〜r1 が厚さ"""
    v, f = [], []
    for i in range(seg + 1):
        t = math.radians(a0 + (a1 - a0) * i / seg)
        for r, y in ((r0, y0), (r1, y0), (r1, y1), (r0, y1)):
            v.append(G(cx + r * math.cos(t), y, z0 + r * math.sin(t)))
        if i:
            b = 4 * i
            f += [(b - 4 + j, b - 4 + (j + 1) % 4, b + (j + 1) % 4, b + j) for j in range(4)]
    f += [(0, 1, 2, 3), (4 * seg + 3, 4 * seg + 2, 4 * seg + 1, 4 * seg)]
    o = mesh_obj(name, v, f, m, P)
    _make_consistent(o)
    return o


def vault(P, name, cx, z0, y0, y1, r, m, period=0.8, amp=0.09, seg=56, per=8):
    """波板のかまぼこ屋根。波の筋は弧に沿い、波は棟の向き（y）に並ぶ"""
    ny = round((y1 - y0) / period * per)
    v, f = [], []
    for j in range(ny + 1):
        y = y0 + (y1 - y0) * j / ny
        q = r + amp * (0.5 + 0.5 * math.sin(2 * math.pi * (y - y0) / period))
        v += [G(cx + q * math.cos(math.pi * i / seg), y, z0 + q * math.sin(math.pi * i / seg)) for i in range(seg + 1)]
    for j in range(ny):
        for i in range(seg):
            a = j * (seg + 1) + i
            f.append((a, a + 1, a + seg + 2, a + seg + 1))
    o = mesh_obj(name, v, f, m, P)
    for p in o.data.polygons:
        p.use_smooth = True
    return o


def leaf_door(P, a0, a1, z1, m_leaf, m_bar, Y1=Y1):
    """引き戸 1 枚（板・枠・筋かい）"""
    p, z0 = Y1, 0.08
    wbox(P, "+y", p, a0 + 0.02, a1 - 0.02, 0.05, 0.16, z0, z1 - 0.02, m_leaf, name="leaf")
    for b0, b1, c0, c1 in ((a0, a1, z0, z0 + 0.22), (a0, a1, z1 - 0.22, z1), (a0, a0 + 0.2, z0 + 0.22, z1 - 0.22), (a1 - 0.2, a1, z0 + 0.22, z1 - 0.22)):
        wbox(P, "+y", p, b0, b1, 0.15, 0.22, c0, c1, m_bar, name="leafbar")
    beam("brace", (a0 + 0.2, p + 0.18, z0 + 0.25), (a1 - 0.2, p + 0.18, z1 - 0.25), 0.07, 0.2, m_bar, P)


def hall(P, M, cx, r, ya, yb, sky=(-4.6, -1.6, 1.4), vents=(-3.6, -0.4, 2.6), dh=3.35, dw=2.15):
    """かまぼこの棟（棟は y の向き。搬入口は yb の妻）"""
    m, metal, rim, ochre, green, greenl, iron, band, tankm, skyl, roof, dark, brick = M
    fl = []
    # かまぼこ: 低いれんがの立ち上がり・波板・妻の壁・妻の縁
    box("plinth", cx - r - 0.12, cx + r + 0.12, ya - 0.02, yb - 0.12, 0, Z0, brick, parent=P)
    vault(P, "vault", cx, Z0, ya - 0.15, yb + 0.12, r, metal)
    n = 40
    half = [(cx + (r - 0.04) * math.cos(math.pi * i / n), Z0 + (r - 0.04) * math.sin(math.pi * i / n)) for i in range(n + 1)]
    extrude("endwall", [(cx - r + 0.04, 0.02), *reversed(half), (cx + r - 0.04, 0.02)], "y", ya + 0.02, yb, ochre, P)
    for y0, y1 in ((yb + 0.02, yb + 0.3), (ya - 0.3, ya - 0.02)):
        arc(P, "rim", cx, Z0, y0, y1, r - 0.16, r + 0.18, 0, 180, rim)
        for s in (-1, 1):
            box("rimleg", cx + s * (r + 0.01) - 0.17, cx + s * (r + 0.01) + 0.17, y0, y1, 0.0, Z0, rim, parent=P)
    # 明かり取り（波板の間の淡い帯）を右の斜面に 3 つ、棟に換気の筒 3 つ
    for y in sky:
        arc(P, "skyl", cx, Z0, y - 0.55, y + 0.55, r, r + 0.13, 38, 62, skyl, 10)
    for y in vents:
        fl.append(cyl("vent", cx, y, Z0 + r + 0.32, 0.34, 0.62, "z", rim, verts=16, parent=P))
        fl.append(cyl("ventcap", cx, y, Z0 + r + 0.72, 0.52, 0.18, "z", band, verts=16, parent=P))

    # 妻: 大きな搬入口（左右の引き戸。少し開いた暗い隙間）・レール・半円の窓・電灯の笠
    wbox(P, "+y", yb, cx - dw, cx + dw, -0.02, 0.04, 0.05, dh, dark, name="opening")
    leaf_door(P, cx - dw - 0.75, cx - 0.35, dh, green, greenl, yb)
    leaf_door(P, cx + 0.35, cx + dw + 0.75, dh, green, greenl, yb)
    b = set(P.children)
    wbox(P, "+y", yb, cx - 0.35, cx + 0.35, -0.02, 0.05, 0.05, dh, m["g_lo"], name="inside")
    light_inside(P, b, "+y", cx - 0.24, cx + 0.24, 0.25, dh - 0.5, {m["g_lo"]: "warm_dim"})
    wbox(P, "+y", yb, cx - dw - 1.0, cx + dw + 1.0, 0.04, 0.26, dh + 0.02, dh + 0.24, m["sash"], name="rail")
    q = 1.45
    fan = [(cx + q * math.cos(math.pi * i / 16), dh + 0.5 + q * 0.82 * math.sin(math.pi * i / 16)) for i in range(17)]
    fr = [(cx + (q + 0.16) * math.cos(math.pi * i / 16), dh + 0.4 + (q + 0.16) * 0.86 * math.sin(math.pi * i / 16)) for i in range(17)]
    extrude("fan_f", list(reversed(fr)), "y", yb - 0.03, yb + 0.06, m["sash"], P)
    b = set(P.children)
    extrude("fan_g", list(reversed(fan)), "y", yb - 0.03, yb + 0.08, m["g_hi"], P)
    light_inside(P, b, "+y", cx - 0.36, cx + 0.36, dh + 0.63, dh + 1.4, {m["g_hi"]: "warm"})
    for a in (-0.5, 0.5):
        wbox(P, "+y", yb, cx + a - 0.06, cx + a + 0.06, 0.0, 0.13, dh + 0.5, dh + 1.6, m["sash"], name="fan_b")
    wbox(P, "+y", yb, cx - 1.4, cx + 1.4, 0.0, 0.12, dh + 0.41, dh + 0.55, m["sash"], name="fan_s")
    flat_shade_caps(fl)


def hall_snow(P, cx, r, ya, yb):
    """波板の丸い屋根の雪: 頂に厚く、肩で薄くなって切れる（急な裾には残らない）"""
    for a, d, e in ((34, 0.10, 0.02), (48, 0.17, 0.10), (62, 0.24, 0.18)):
        arc(P, "snowarc", cx, Z0, ya - 0.12 + e, yb + 0.10 - e, r + 0.02, r + 0.10 + d, a, 180 - a, snow_of(P), 28)


def back_wall(P, M, cx, y, dx=-2.0):
    """裏の妻: 鉄の窓（左の 2 列が灯る）・通用口・戸の上の電灯。cx = 窓の中心、dx = 窓から通用口まで"""
    m, metal, rim, ochre, green, greenl, iron, band, tankm, skyl, roof, dark, brick = M
    b = set(P.children)
    steel_window(P, "-y", y, cx, 1.3, 3.0, 1.5, 4, 2, m["sash"], m["g_lo"], m["g_hi"])
    light_inside(P, b, "-y", cx - 1.45, cx - 0.05, 1.55, 2.4, {m["g_lo"]: "warm_dim", m["g_hi"]: "warm_dim"})
    a = cx + dx
    wbox(P, "-y", y, a - 0.6, a + 0.6, -0.02, 0.08, 0.05, 2.35, rim, name="bdoor_f")
    wbox(P, "-y", y, a - 0.46, a + 0.46, -0.03, 0.12, 0.05, 2.2, green, name="bdoor")
    b = set(P.children)
    wbox(P, "-y", y, a - 0.36, a + 0.36, 0.0, 0.2, 2.5, 2.92, m["g_hi"], name="blamp")
    light_inside(P, b, "-y", a - 0.34, a + 0.34, 2.52, 2.9, {m["g_hi"]: "warm"})
    wbox(P, "-y", y, a - 0.5, a + 0.5, -0.02, 0.36, 2.92, 3.04, m["sash"], name="blampcap")


def stack(P, M, fx, fy):
    m, metal, rim, ochre, green, greenl, iron, band, tankm, skyl, roof, dark, brick = M
    fl = []
    # 鉄の煙突（かまぼこの右の奥の地面から立つ）: 台・筒・帯・笠
    box("stackbase", fx - 0.6, fx + 0.6, fy - 0.6, fy + 0.6, 0.0, 1.0, brick, parent=P)
    st = 11.0                              # 筒の上端。かまぼこの輪郭より上へ抜ける高さ
    fl.append(cyl("stack", fx, fy, (0.95 + st) / 2, 0.34, st - 0.95, "z", iron, verts=20, parent=P))
    for z in (3.6, 6.2, 8.8):
        fl.append(cyl("stackband", fx, fy, z, 0.42, 0.2, "z", band, verts=20, parent=P))
    fl.append(cyl("stackcap", fx, fy, st + 0.25, 0.56, 0.14, "z", band, verts=20, parent=P))
    for s in (-1, 1):
        box("capleg", fx + s * 0.26 - 0.05, fx + s * 0.26 + 0.05, fy - 0.05, fy + 0.05, st - 0.05, st + 0.2, band, parent=P)
    flat_shade_caps(fl)


def tank(P, M, tx, ty):
    m, metal, rim, ochre, green, greenl, iron, band, tankm, skyl, roof, dark, brick = M
    # 立てた油のタンク（4 本の脚の上）
    for a in (-0.75, 0.75):
        for c in (-0.75, 0.75):
            box("tleg", tx + a - 0.1, tx + a + 0.1, ty + c - 0.1, ty + c + 0.1, 0.0, 1.3, band, parent=P)
    flat_shade_caps([cyl("tank", tx, ty, 2.75, 1.2, 2.9, "z", tankm, verts=28, parent=P)])
    # 円錐の蓋・注ぎ口・はしご（帯を巻くと木の樽に見えるので付けない）
    n = 28
    ring = [(tx + 1.3 * math.cos(2 * math.pi * i / n), ty + 1.3 * math.sin(2 * math.pi * i / n), 4.18) for i in range(n)]
    lid = mesh_obj("tanklid", [G(*p) for p in ring] + [G(tx, ty, 4.75)], [(i, (i + 1) % n, n) for i in range(n)], rim, P)
    _make_consistent(lid)
    cyl("tankcap", tx, ty, 4.75, 0.2, 0.3, "z", band, verts=12, parent=P)
    for s in (-0.22, 0.22):
        box("ladder", tx + 1.22, tx + 1.32, ty + s - 0.05, ty + s + 0.05, 0.0, 4.2, rim, parent=P)
    for i in range(6):
        box("rung", tx + 1.23, tx + 1.31, ty - 0.17, ty + 0.17, 0.5 + 0.6 * i, 0.62 + 0.6 * i, rim, parent=P)


def tank_snow(P, tx, ty):
    n = 28
    ring = [(tx + 1.2 * math.cos(2 * math.pi * i / n), ty + 1.2 * math.sin(2 * math.pi * i / n), 4.34) for i in range(n)]
    _make_consistent(mesh_obj("snowlid", [G(*p) for p in ring] + [G(tx, ty, 4.92)], [(i, (i + 1) % n, n) for i in range(n)], snow_of(P), P))


def straight(P, season, n):
    """番号 0〜3 の形（正面 +y）"""
    M = mats(P)
    m, metal, rim, ochre, green, greenl, iron, band, tankm, skyl, roof, dark, brick = M

    hall(P, M, CX, R, Y0, Y1)

    # 事務所: 平らな屋根の小さな棟。表に戸と窓、右に窓 2 つ
    box("o_plinth", OX0, OX1 + 0.05, OY0 - 0.05, OY1 + 0.05, 0, 0.4, m["stone"], parent=P)
    box("o_wall", OX0, OX1, OY0, OY1, 0.35, OH, m["wall"], parent=P)
    box("o_dado", OX0, OX1 + 0.06, OY0 - 0.06, OY1 + 0.06, 0.4, 1.0, brick, parent=P)
    box("o_roof", OX0 + 0.35, OX1 + 0.45, OY0 - 0.4, OY1 + 0.7, OH, OH + 0.26, m["trim"], parent=P)
    box("o_rooft", OX0 + 0.5, OX1 + 0.28, OY0 - 0.23, OY1 + 0.53, OH + 0.2, OH + 0.30, roof, parent=P)
    entrance_door(P, "+y", OY1 + 0.06, 4.25, m, green, z=0.3, w=0.95, h=2.0, steps=0.8)
    win(P, "+y", OY1 + 0.06, 6.1, 1.2, 1.45, 1.25, m, "open", "warm")
    for y, k, lit in ((2.9, "both", None), (0.7, "open", "warm_dim")):
        win(P, "+x", OX1 + 0.06, y, 1.2, 1.4, 1.25, m, k, lit)
    back_wall(P, M, CX + 0.9, Y0 + 0.02, -2.9)                            # 裏の妻（番号 2・3 で画面に出る）
    for y in (-4.2, -0.8, 2.6):                                          # 左の斜面の明かり取り（番号 1・2 で画面に出る）
        arc(P, "skyl", CX, Z0, y - 0.55, y + 0.55, R, R + 0.13, 118, 142, skyl, 10)

    stack(P, M, *STACK)
    tank(P, M, *TANK)
    if season == "winter":
        snow = winter(P)
        hall_snow(P, CX, R, Y0, Y1)
        tank_snow(P, *TANK)
        snow_cap("snowOffice", P, OX0 + 0.75, OX1 + 0.45, OY0 - 0.4, OY1 + 0.7, OH + 0.24, 0.24, snow)
        winter_touch(P)


# ---------- 角の形（番号 4〜7） ----------
def corner(P, season, n):
    """番号 4 の向き（+y と +x が道）で作る"""
    M = mats(P)
    m, metal, rim, ochre, green, greenl, iron, band, tankm, skyl, roof, dark, brick = M
    hall(P, M, CCX, CR, CY0, CY1, sky=(2.0,), vents=(-6.6, -1.6, 2.4), dh=3.2)
    for y in (-6.2, -2.0, 2.2):                                          # 左の斜面の明かり取り
        arc(P, "skyl", CCX, Z0, y - 0.55, y + 0.55, CR, CR + 0.13, 118, 142, skyl, 10)
    x2 = CCX + 0.4

    def small():
        hall(P, M, 0.0, CR2, x2, CX1, sky=(2.0, 4.8), vents=(1.6, 4.8), dh=2.55, dw=1.75)
        arc(P, "skyl", 0.0, Z0, 5.25, 6.0, CR2, CR2 + 0.13, 118, 142, skyl, 10)
    old = set(P.children)
    turned(P, (0.0, CCY), 90, small)
    for o in set(P.children) - old:                                       # 立ち上がりの上の面を、大きい棟の物と重ねない
        if o.name.startswith("plinth"):
            o.location.z -= 0.02
    # 事務所（入り隅）: 表に戸と窓、右に窓 2 つ
    box("o_plinth", COX0, COX1 + 0.05, COY0 - 0.05, COY1 + 0.05, 0, 0.4, m["stone"], parent=P)
    box("o_wall", COX0, COX1, COY0, COY1, 0.35, OH, m["wall"], parent=P)
    box("o_dado", COX0, COX1 + 0.06, COY0 - 0.06, COY1 + 0.06, 0.4, 1.0, brick, parent=P)
    box("o_roof", COX0 + 0.35, COX1 + 0.5, COY0 + 0.2, COY1 + 0.7, OH, OH + 0.26, m["trim"], parent=P)
    box("o_rooft", COX0 + 0.5, COX1 + 0.33, COY0 + 0.35, COY1 + 0.53, OH + 0.2, OH + 0.30, roof, parent=P)
    entrance_door(P, "+y", COY1 + 0.06, 1.3, m, green, z=0.3, w=0.95, h=2.0, steps=0.8)
    win(P, "+y", COY1 + 0.06, 3.4, 1.2, 1.6, 1.25, m, "open", "warm")
    for y, k, lit in ((3.0, "both", None), (1.0, "open", "warm_dim")):
        win(P, "+x", COX1 + 0.06, y, 1.2, 1.4, 1.25, m, k, lit)
    back_wall(P, M, CCX + 0.9, CY0 + 0.02, -2.9)
    stack(P, M, *CSTACK)
    tank(P, M, *CTANK)
    if season == "winter":
        snow = winter(P)
        hall_snow(P, CCX, CR, CY0, CY1)
        turned(P, (0.0, CCY), 90, lambda: hall_snow(P, 0.0, CR2, x2, CX1))
        tank_snow(P, *CTANK)
        snow_cap("snowOffice", P, COX0 + 0.75, COX1 + 0.5, COY0 + 0.2, COY1 + 0.7, OH + 0.24, 0.24, snow)
        winter_touch(P)
