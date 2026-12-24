"""駐車場のある平屋の商店（1980 年〜。pak256_shop_convenience）の Blender モデル。MIT License。#1046。

変種は summer・winter と、向きの番号を付けた summer_<n>・winter_<n>（n = 0〜7。回し方は turns.py）。敷地は site_shop_era.py。
- 横に長いガラス張りの店先、乳白に緑青の帯の看板、屋上の空調、前の駐車場の車と立て看板。看板に文字は書かない。
- 番号 4〜7 は、奥の角へ寄せた L 字。入り隅に街角を向く入口、看板の帯は 2 つの道の面に通す。
"""
import turns
from common import box
from parts import bmat, flat_shade_caps, light_inside, snow_cap, wbox
from parts_corner import outset, poly
from parts_facade import base_mats, bricks, car, panes, turned
from parts_roof_planes import edge_band, root, snow_of, winter, winter_touch
from parts_shopfront import badge, disc
from parts_town_b import roof_unit

CELL = 256
ORIGIN_Y = 192
VARIANTS = turns.variants(("summer", "winter"))

X0, X1, Y0, Y1 = -7.2, 7.2, -7.0, 0.8     # 壁
H, TOP = 3.7, 4.55                        # 屋上の面・縁の上端
B0, B1, BO = 2.95, 4.35, 0.75             # 看板の帯の下・上・出
HIGH = (0.14, 0.08, 0.10)                 # 裏の高窓の、枚の縁から光る所までの空き

# 角の形（番号 4〜7。番号 4 の向き）
CO, CI, CF = -10.2, -3.8, 4.4                # 裏の壁・入り隅の壁・翼の端（x と y で同じ）
CLEG = 3.2                                 # 入り隅を 45° に埋める入口の脚
CPLAN = [(CO, CO), (CF, CO), (CF, CI), (CI + CLEG, CI), (CI, CI + CLEG), (CI, CF), (CO, CF)]
CFRONT, CBACK = (1, 2, 3, 4, 5), (6, 0)     # CPLAN の辺の番号: 道の側・裏
CSIGN = {4: (-10.4, 10.9)}                 # 立て看板。番号 4 は入口の正面を空けて左の端へ、5〜7 は街角
CSTREET = (10.7, 10.7)


def build(variant):
    season, n = turns.split(variant)
    P = root("shop_convenience")
    (corner if turns.is_corner(n) else straight)(P, season, n)
    return turns.turn(P, n)


def mats(P):
    """材質（角の形も同じ物を使う）"""
    m = base_mats(P, (0.86, 0.82, 0.72), sash=(0.50, 0.51, 0.52), trim=(0.80, 0.79, 0.75), metal=0.3)
    m["g_lo"] = bmat("shopglass_lo", (0.12, 0.17, 0.20), P, rough=0.08, spec=0.5)
    m["g_hi"] = bmat("shopglass_hi", (0.27, 0.34, 0.38), P, rough=0.08, spec=0.5)
    tile = bmat("walltile", (0.52, 0.335, 0.22), P, rough=0.8, noise=(3, 0.08), grime=(0.12, 0.3, 1.1))
    bricks(tile, P, 0.9, 0.42, 0.10, 1.25)
    cream = bmat("signcream", (0.88, 0.84, 0.72), P, rough=0.4)
    teal = bmat("signteal", (0.022, 0.20, 0.175), P, rough=0.4)             # 看板の色はこの 1 色だけ
    roof = bmat("roofdeck", (0.30, 0.295, 0.28), P, rough=0.95, noise=(0.8, 0.08), noise2=(0.35, 0.10, 0.44, 0.56), bump=(30, 0.15))
    cap = bmat("coping", (0.60, 0.60, 0.58), P, rough=0.5)
    mech = bmat("mech", (0.62, 0.62, 0.59), P, rough=0.5, noise=(2, 0.05))
    dark = bmat("fandark", (0.03, 0.03, 0.033), P, rough=0.7)
    goods = [bmat(f"goods{i}", c, P, rough=0.7) for i, c in enumerate(
        ((0.60, 0.14, 0.08), (0.16, 0.36, 0.44), (0.78, 0.60, 0.20), (0.70, 0.66, 0.58), (0.22, 0.42, 0.18)))]
    return m, tile, cream, teal, roof, cap, mech, dark, goods


def door_light(P, side, p, c, m):
    """裏口の庇の上の小さな灯りと、踏み段に落ちる明かり（踏み段は幅 1.8m 以上・奥行き 1m・高さ 0.2m）"""
    b = set(P.children)
    wbox(P, side, p, c - 0.42, c + 0.42, 0.04, 0.22, 2.90, 3.20, m["trim"], name="backlamp")
    light_inside(P, b, side, c - 0.38, c + 0.38, 2.92, 3.18, {m["trim"]: "warm"})
    b = set(P.children)
    wbox(P, side, p, c - 0.45, c + 0.45, 0.3, 0.9, 0.19, 0.215, m["stone"], name="bstepglow")
    light_inside(P, b, side, c - 0.42, c + 0.42, None, None, {m["stone"]: "floor"})


def straight(P, season, n):
    """番号 0〜3 の形（正面 +y）"""
    m, tile, cream, teal, roof, cap, mech, dark, goods = mats(P)
    if season == "winter":
        winter(P)

    box("plinth", X0 - 0.04, X1 + 0.04, Y0 - 0.04, Y1 + 0.04, 0, 0.22, m["stone"], parent=P)
    box("wall", X0, X1, Y0, Y1, 0.2, H, m["wall"], parent=P)
    box("dado", X0 - 0.06, X1 + 0.06, Y0 - 0.06, Y1 - 0.3, 0.22, 1.35, tile, parent=P)
    # 屋上: 面・縁
    t = 0.28
    box("roofdeck", X0 + t, X1 - t, Y0 + t, Y1 - t, H - 0.02, H + 0.06, roof, parent=P)
    for a0, a1, b0, b1 in ((X0, X1, Y0, Y0 + t), (X0, X0 + t, Y0 + t, Y1 - t), (X1 - t, X1, Y0 + t, Y1 - t), (X0, X1, Y1 - t, Y1)):
        box("parapet", a0, a1, b0, b1, H, TOP - 0.12, m["wall"], parent=P)
    for a0, a1, b0, b1 in ((X0 - 0.06, X1 + 0.06, Y0 - 0.06, Y0 + t + 0.04), (X0 - 0.06, X0 + t + 0.04, Y0 + t + 0.04, Y1 - t),
                           (X1 - t - 0.04, X1 + 0.06, Y0 + t + 0.04, Y1 - 2.65)):
        box("coping", a0, a1, b0, b1, TOP - 0.12, TOP, cap, parent=P)

    # 看板の帯: 正面いっぱいと、右の角を回った所。乳白の地に深い緑青の帯を 1 本
    xr = X1 + 0.42
    parts = ((X0 - 0.15, xr, Y1 - t, Y1 + BO), (X1 - t, xr, Y1 - 2.6, Y1 - t - 0.01))
    for i, (a0, a1, b0, b1) in enumerate(parts):
        box("sign", a0 + (0.02 if i else 0), a1, b0 + (0 if i else 0.02), b1, B0, TOP - 0.02, cream, parent=P)
        box("signcap", a0 - 0.05, a1 + 0.05, b0 - (0 if i == 0 else 0.05), b1 + (0.05 if i == 0 else 0), TOP - 0.03, TOP + 0.08, cap, parent=P)
    for z0, z1, mt, d in ((3.28, 4.16, teal, 0.05),):
        wbox(P, "+y", Y1 + BO, X0 - 0.15, xr + d, -0.02, d, z0, z1, mt, name="band")
        wbox(P, "+x", xr, Y1 - 2.6, Y1 + BO - 0.02, -0.02, d, z0, z1, mt, name="band")
    # 印: 入口の上の乳白の板に、緑青の円を 1 つ（夜は中央だけ光る）
    DC = 0.6
    wbox(P, "+y", Y1 + BO, DC - 1.7, DC + 1.7, 0.0, 0.10, 3.04, TOP + 0.62, cream, name="logo")
    wbox(P, "+y", Y1 + BO, DC - 1.7, DC + 1.7, -0.35, 0.0, TOP + 0.08, TOP + 0.62, cream, name="logoback")
    badge(P, "logodisc", disc(0.78), "+y", DC, 4.12, Y1 + BO + 0.05, Y1 + BO + 0.16, teal, "warm", 0.3)

    # ガラスの店先: 戸の左右に 4 枚ずつ。下の方に棚の商品
    gz0, gz1 = 0.45, 2.75
    # 光るのは張り紙の無い枚だけ（全部光らせると、1/4 の縮小で店先が 1 本の光の帯になる）
    for a0, a1, n, lit, k in ((-6.9, -0.7, 5, (0, 1, 3), 0), (1.9, 5.1, 3, (1,), 3)):
        panes(P, "+y", Y1, a0, a1, gz0, gz1, n, m, lit=lit, split=0.55)
        d = (a1 - a0) / n
        for i in set(range(n)) - set(lit):                               # 張り紙
            c = a0 + (i + 0.5) * d
            wbox(P, "+y", Y1, c - 0.42, c + 0.42, 0.005, 0.035, 1.3, 2.35, cream, name="poster")
            wbox(P, "+y", Y1, c - 0.36, c + 0.36, 0.03, 0.045, 1.85, 2.2, (goods[1], goods[3])[i % 2], name="posterin")
        for i in range(n):
            for j, (u0, u1) in enumerate(((0.16, 0.46), (0.54, 0.86))):
                g0 = a0 + (i + u0) * d
                wbox(P, "+y", Y1, g0, a0 + (i + u1) * d, 0.005, 0.03, gz0 + 0.02, gz0 + 0.42 + 0.18 * ((i + j) % 2), goods[(2 * i + j + k) % 5], name="goods")
    panes(P, "+y", Y1, -0.45, 1.65, 0.12, 2.75, 2, m, lit=(0, 1), split=0.6)
    b = set(P.children)
    wbox(P, "+y", Y1, X0, X1, 0.0, 1.55, 0.0, 0.14, m["stone"], name="step")
    light_inside(P, b, "+y", -0.3, 1.5, None, None, {m["stone"]: "floor"}, Y1 + 0.55, Y1 + 1.25)
    # 右の端: 自動販売機 2 台。灰皿の代わりにごみ箱 2 つ
    for a, mt in ((5.65, teal), (6.6, m["trim"])):
        wbox(P, "+y", Y1, a - 0.42, a + 0.42, 0.05, 0.72, 0.14, 2.1, mt, name="vend")
        b = set(P.children)
        wbox(P, "+y", Y1, a - 0.3, a + 0.3, 0.70, 0.76, 1.1, 1.95, m["g_hi"], name="vendwin")
        light_inside(P, b, "+y", a - 0.2, a + 0.2, 1.2, 1.85, {m["g_hi"]: "warm_dim"})
    # 右の面: 横長の高窓・勝手口・室外機 2 台
    panes(P, "+x", X1, -5.9, -3.3, 1.9, 2.75, 3, m, lit=(1,), split=0.5)
    wbox(P, "+x", X1, -2.55, -1.35, -0.02, 0.10, 0.2, 2.45, m["sash"], name="bdoor_f")
    wbox(P, "+x", X1, -2.45, -1.45, -0.02, 0.13, 0.2, 2.35, mech, name="bdoor")
    for y in (-5.4, -4.2):
        wbox(P, "+x", X1, y - 0.45, y + 0.45, 0.14, 0.56, 0.0, 1.15, mech, name="acb")
        wbox(P, "+x", X1, y - 0.27, y + 0.27, 0.55, 0.59, 0.25, 0.85, dark, name="acf")

    # 裏と左（番号 1〜3 で画面に出る面）: 緑青の細い帯・横長の高窓・搬入口・勝手口・室外機・管
    wbox(P, "-y", Y0, X0 - 0.05, X1 + 0.05, -0.05, 0.05, 3.28, 3.75, teal, name="bandback")
    wbox(P, "-x", X0, Y0 + 0.05, Y1 - t, -0.05, 0.05, 3.28, 3.75, teal, name="bandback")
    wbox(P, "-x", X0 - 0.15, Y1 - t, Y1 + BO + 0.05, -0.02, 0.05, 3.28, 4.16, teal, name="bandend")
    for side, p, a0, a1, n, lit in (("-y", Y0, -6.4, -2.8, 3, (0,)), ("-y", Y0, 5.0, 6.6, 2, (1,)), ("-x", X0, -6.0, -3.4, 3, (1,)), ("-x", X0, -0.9, 0.3, 1, ())):
        panes(P, side, p, a0, a1, 1.9, 2.75, n, m, lit=lit, split=0.5, pad=HIGH)
    for side, p, w0, w1 in (("-y", Y0, -1.6, 0.8), ("-x", X0, -2.7, -1.5)):
        wbox(P, side, p, w0 - 0.12, w1 + 0.12, -0.02, 0.10, 0.2, 2.62, m["sash"], name="bdoor_f")
        wbox(P, side, p, w0, w1, -0.02, 0.13, 0.2, 2.5, mech, name="bdoor")
        wbox(P, side, p, w0 - 0.3, w1 + 0.3, -0.02, 0.8, 2.72, 2.86, cap, name="bcanopy")
        wbox(P, side, p, w0 - 0.3, w1 + 0.3, 0.0, 1.0, 0.0, 0.2, m["stone"], name="bstep")
        door_light(P, side, p, (w0 + w1) / 2, m)
    for x in (2.4, 3.6):
        wbox(P, "-y", Y0, x - 0.45, x + 0.45, 0.14, 0.56, 0.0, 1.15, mech, name="acb")
        wbox(P, "-y", Y0, x - 0.27, x + 0.27, 0.55, 0.59, 0.25, 0.85, dark, name="acf")
    wbox(P, "-y", Y0, 1.45, 1.65, 0.02, 0.22, 0.2, H - 0.5, cap, name="pipe")

    # 屋上の空調: 室外機 3 台・大きな機械・風の管
    fl = []
    for x in (-4.6, -3.2, -1.8):
        roof_unit(P, x, -4.6, H + 0.06, mech, dark, fl)
    flat_shade_caps(fl)
    box("rtu", 2.2, 4.8, -5.4, -3.6, H + 0.06, H + 1.35, mech, parent=P)
    box("rtu_l", 2.5, 4.5, -3.62, -3.56, H + 0.35, H + 1.05, dark, parent=P)
    box("rtu_x", 4.78, 4.84, -5.1, -3.9, H + 0.35, H + 1.05, dark, parent=P)
    box("duct", 0.6, 2.2, -4.8, -4.2, H + 0.06, H + 0.62, cap, parent=P)

    # 立て看板: 1 本の柱の上の箱（どちらの道からも見える）
    sx, sy = -10.4, 7.6
    box("pole", sx - 0.17, sx + 0.17, sy - 0.17, sy + 0.17, 0.0, 5.3, m["sash"], parent=P)
    box("polebase", sx - 0.6, sx + 0.6, sy - 0.6, sy + 0.6, 0.0, 0.3, m["stone"], parent=P)
    box("psign", sx - 1.35, sx + 1.35, sy - 0.32, sy + 0.32, 5.2, 7.8, cream, parent=P)
    wbox(P, "+y", sy + 0.32, sx - 1.35, sx + 1.35, -0.02, 0.05, 5.2, 5.75, teal, name="psband")
    wbox(P, "+x", sx + 1.35, sy - 0.32, sy + 0.35, -0.02, 0.05, 5.2, 5.75, teal, name="psband")
    badge(P, "pdisc", disc(0.85), "+y", sx, 6.8, sy + 0.28, sy + 0.38, teal, "warm", 0.33)
    wbox(P, "-y", sy - 0.32, sx - 1.35, sx + 1.35, -0.02, 0.05, 5.2, 5.75, teal, name="psband")
    wbox(P, "-x", sx - 1.35, sy - 0.32, sy + 0.32, -0.02, 0.05, 5.2, 5.75, teal, name="psband")
    turned(P, (sx, sy), 180, lambda: badge(P, "pdisc", disc(0.85), "+y", 0.0, 6.8, 0.28, 0.38, teal, "warm", 0.33))

    # 駐車した車 2 台（店を向く）
    car(P, -3.3, 6.0, (0.10, 0.25, 0.42), front=-1)
    car(P, 5.4, 6.1, (0.70, 0.69, 0.65), front=-1)
    if season == "winter":
        snow_cap("snowTop", P, X0 + t, X1 - t, Y0 + t, Y1 - t, H + 0.05, 0.26, snow_of(P), inset=0.0, bevel=0.0)
        snow_cap("snowUnit", P, 2.2, 4.8, -5.4, -3.6, H + 1.35, 0.18, snow_of(P))
        snow_cap("snowSign", P, sx - 1.35, sx + 1.35, sy - 0.32, sy + 0.32, 7.8, 0.16, snow_of(P))
        winter_touch(P, "coping", "signcream")


# ---------- 角の形（番号 4〜7） ----------
def glass(P, side, p, a0, a1, n, lit, k, m, cream, goods):
    """番号 0 と同じ店先のガラス（光らない枚に張り紙、下に商品）"""
    gz0, gz1 = 0.45, 2.75
    panes(P, side, p, a0, a1, gz0, gz1, n, m, lit=lit, split=0.55)
    d = (a1 - a0) / n
    for i in range(n):
        if i not in lit:
            c = a0 + (i + 0.5) * d
            wbox(P, side, p, c - 0.42, c + 0.42, 0.005, 0.035, 1.3, 2.35, cream, name="poster")
            wbox(P, side, p, c - 0.36, c + 0.36, 0.03, 0.045, 1.85, 2.2, (goods[1], goods[3])[i % 2], name="posterin")
        for j, (u0, u1) in enumerate(((0.16, 0.46), (0.54, 0.86))):
            wbox(P, side, p, a0 + (i + u0) * d, a0 + (i + u1) * d, 0.005, 0.03, gz0 + 0.02, gz0 + 0.42 + 0.18 * ((i + j) % 2), goods[(2 * i + j + k) % 5], name="goods")


def corner(P, season, n):
    """番号 4 の向き（+y と +x が道）で作る"""
    m, tile, cream, teal, roof, cap, mech, dark, goods = mats(P)
    if season == "winter":
        winter(P)
    poly("plinth", outset(CPLAN, 0.04), 0, 0.22, m["stone"], P)
    poly("wall", CPLAN, 0.2, H, m["wall"], P)
    edge_band(P, "dado", CPLAN, (5, 6, 0, 1), -0.1, 0.06, 0.22, 1.35, tile)
    # 屋上: 面・縁
    box("roofdeck", CO + 0.1, CF - 0.1, CO + 0.1, CI - 0.1, H - 0.02, H + 0.06, roof, parent=P)
    box("roofdeck", CO + 0.1, CI - 0.1, CI - 0.1, CF - 0.1, H - 0.02, H + 0.06, roof, parent=P)
    poly("roofdeck", [(CI - 0.1, CI - 0.1), (CI + CLEG, CI - 0.1), (CI - 0.1, CI + CLEG)], H - 0.02, H + 0.06, roof, P)
    edge_band(P, "parapet", CPLAN, CBACK, -0.28, 0.0, H, TOP - 0.12, m["wall"])
    edge_band(P, "coping", CPLAN, CBACK, -0.32, 0.06, TOP - 0.12, TOP, cap)
    # 看板の帯: 道の側の面すべて。緑青の帯を 1 本。裏の壁にも同じ高さの細い線
    edge_band(P, "sign", CPLAN, CFRONT, -0.28, BO, B0, TOP - 0.02, cream)
    edge_band(P, "signcap", CPLAN, CFRONT, -0.32, BO + 0.05, TOP - 0.03, TOP + 0.08, cap)
    edge_band(P, "band", CPLAN, CFRONT, BO - 0.02, BO + 0.05, 3.28, 4.16, teal)
    edge_band(P, "bandback", CPLAN, CBACK, -0.05, 0.05, 3.28, 3.75, teal)
    for side in ("-y", "-x"):                                            # 帯の切り口（裏から見える端）
        wbox(P, side, CO - BO, CF + 0.02, CF + BO + 0.05, -0.02, 0.05, 3.28, 4.16, teal, name="bandend")

    # 入口（街角の向き）: ガラスの戸 2 枚と脇のガラス、段、印の板
    w = CLEG / 2 ** 0.5

    def entry():
        panes(P, "+y", w, -1.95, -1.1, 0.3, 2.75, 1, m, split=0.6)
        panes(P, "+y", w, 1.1, 1.95, 0.3, 2.75, 1, m, split=0.6)
        panes(P, "+y", w, -0.95, 0.95, 0.16, 2.75, 2, m, lit=(0, 1), split=0.6)
        b = set(P.children)
        # 前を少し広げる（真横を向く側面は、番号 4 で黒い 1 画素の線になる）
        poly("step", [(-2.3, w), (2.3, w), (2.45, w + 1.6), (-2.45, w + 1.6)], 0.0, 0.15, m["stone"], P)
        light_inside(P, b, "+y", -0.9, 0.9, None, None, {m["stone"]: "floor"}, w + 0.55, w + 1.25)
        wbox(P, "+y", w + BO, -1.6, 1.6, 0.0, 0.10, 3.04, TOP + 0.62, cream, name="logo")
        wbox(P, "+y", w + BO, -1.6, 1.6, -0.35, 0.0, TOP + 0.08, TOP + 0.62, cream, name="logoback")
        badge(P, "logodisc", disc(0.78), "+y", 0.0, 4.12, w + BO + 0.05, w + BO + 0.16, teal, "warm", 0.3)
    turned(P, (CI, CI), 45, entry)

    # 店先: 入口の両側
    glass(P, "+y", CI, CI + CLEG + 0.5, 2.9, 2, (0,), 0, m, cream, goods)
    glass(P, "+x", CI, CI + CLEG + 0.5, CF - 0.3, 3, (0, 2), 2, m, cream, goods)
    a = 3.65
    wbox(P, "+y", CI, a - 0.42, a + 0.42, 0.05, 0.72, 0.0, 2.1, teal, name="vend")
    b = set(P.children)
    wbox(P, "+y", CI, a - 0.3, a + 0.3, 0.70, 0.76, 1.1, 1.95, m["g_hi"], name="vendwin")
    light_inside(P, b, "+y", a - 0.2, a + 0.2, 1.2, 1.85, {m["g_hi"]: "warm_dim"})
    # 翼の端（道の側）: 横長の窓
    for side, lit in (("+x", (1,)), ("+y", (2,))):
        panes(P, side, CF + 0.0, CO + 0.9, CI - 0.9, 1.55, 2.7, 4, m, lit=lit, split=0.5)
    # 裏の 2 つの面: 高窓・勝手口と搬入口・室外機・管
    for side, lit in (("-y", (0,)), ("-x", (2,))):
        panes(P, side, CO, -8.9, -5.3, 1.9, 2.75, 3, m, lit=lit, split=0.5, pad=HIGH)
        for y in (-0.2, 1.0):
            wbox(P, side, CO, y - 0.45, y + 0.45, 0.14, 0.56, 0.0, 1.15, mech, name="acb")
            wbox(P, side, CO, y - 0.27, y + 0.27, 0.55, 0.59, 0.25, 0.85, dark, name="acf")
        wbox(P, side, CO, -1.05, -0.85, 0.02, 0.22, 0.2, H - 0.5, cap, name="pipe")
    for side, w0, w1 in (("-y", -3.6, -2.4), ("-x", -4.4, -2.0)):         # 勝手口・搬入口
        wbox(P, side, CO, w0 - 0.12, w1 + 0.12, -0.02, 0.10, 0.2, 2.62, m["sash"], name="bdoor_f")
        wbox(P, side, CO, w0, w1, -0.02, 0.13, 0.2, 2.5, mech, name="bdoor")
        wbox(P, side, CO, w0 - 0.3, w1 + 0.3, -0.02, 0.8, 2.72, 2.86, cap, name="bcanopy")
        wbox(P, side, CO, w0 - 0.3, w1 + 0.3, 0.0, 1.0, 0.0, 0.2, m["stone"], name="bstep")
        door_light(P, side, CO, (w0 + w1) / 2, m)
        panes(P, side, CO, 2.0, 3.6, 1.9, 2.75, 2, m, lit=(1,) if side == "-y" else (), split=0.5, pad=HIGH)

    # 屋上の空調
    fl = []
    for y in (-1.6, -0.2, 1.2):
        roof_unit(P, -7.6, y, H + 0.06, mech, dark, fl)
    flat_shade_caps(fl)
    box("rtu", -0.6, 2.0, -8.4, -6.6, H + 0.06, H + 1.35, mech, parent=P)
    for a0, a1, b0, b1 in ((-0.3, 1.7, -6.62, -6.56), (-0.3, 1.7, -8.44, -8.38), (1.98, 2.04, -8.1, -6.9)):
        box("rtu_g", a0, a1, b0, b1, H + 0.35, H + 1.05, dark, parent=P)
    box("duct", -2.2, -0.6, -7.8, -7.2, H + 0.06, H + 0.62, cap, parent=P)

    sx, sy = CSIGN.get(n, CSTREET)
    # 立て看板: 番号 0 と同じ板。印は表と裏（+y か -y のどちらかは、どの番号でも画面に見える）
    box("pole", sx - 0.17, sx + 0.17, sy - 0.17, sy + 0.17, 0.0, 5.3, m["sash"], parent=P)
    box("polebase", sx - 0.6, sx + 0.6, sy - 0.6, sy + 0.6, 0.0, 0.42, m["stone"], parent=P)
    box("psign", sx - 1.35, sx + 1.35, sy - 0.32, sy + 0.32, 5.2, 7.8, cream, parent=P)
    box("psband", sx - 1.4, sx + 1.4, sy - 0.37, sy + 0.37, 5.19, 5.75, teal, parent=P)
    for deg in (0, 180):
        turned(P, (sx, sy), deg, lambda: badge(P, "pdisc", disc(0.85), "+y", 0.0, 6.8, 0.28, 0.38, teal, "warm", 0.33))

    # 駐車した車 2 台
    car(P, 7.75, 2.1, (0.10, 0.25, 0.42), front=-1)
    turned(P, (2.3, 7.75), -90, lambda: car(P, 0, 0, (0.70, 0.69, 0.65), front=1))
    if season == "winter":
        t, z = 0.28, H + 0.05
        for r in ((CO + t, CF - t, CO + t, CI - t), (CO + t, CI - t, CI - t, CF - t)):
            snow_cap("snowTop", P, *r, z, 0.26, snow_of(P), inset=0.0, bevel=0.0)
        poly("snowTop", [(CI - t, CI - t), (CI + CLEG - 0.08, CI - t), (CI - t, CI + CLEG - 0.08)], z, z + 0.26, snow_of(P), P)
        snow_cap("snowUnit", P, -0.6, 2.0, -8.4, -6.6, H + 1.35, 0.18, snow_of(P))
        snow_cap("snowSign", P, sx - 1.35, sx + 1.35, sy - 0.32, sy + 0.32, 7.8, 0.16, snow_of(P))
        winter_touch(P, "coping", "signcream")
