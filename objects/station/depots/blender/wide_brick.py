"""広軌の 1900 年の車庫（pak256_wide_rail_depot_1900）のモデル: れんが造りの機関庫（#1771 の案 A）。MIT License。
石の輪のアーチの戸口・段の付いた妻・スレートの屋根に、横の 3 つの小さい切妻と、棟の煙出しの小屋 3 つ・れんがの煙突を載せる。
会社の色は戸・横の切妻の破風板・軒の鼻隠し。入口の寸法は今の広軌の車庫（wide.py）と同じで、庫の幅は 0.2m 広い。"""
import copy
import math

import bpy

from parts_depot import (CELL, E, FOOT, ORIGIN_Y, VARIANTS, Depot, arched_window, bmat, door, ellipse, extrude_xz, extrude_yz, rake)  # noqa: F401
from parts_depot_old import OLD, SLATES, DepotKit, leaf, old_inside

W, T = 12.70, 0.42
DW, DH = door("wide", "rail")
XK, ZE, ZK, ZR = 4.35, 4.70, 7.92, 8.06     # 屋根の折れ目の半幅と、軒・折れ目・棟の高さ（口の高さを中でも空けるため、棟の近くだけ傾きをゆるくする）
HA, ZS, RISE = 4.70, 6.90, 1.40             # 戸口の半幅・アーチの起点・アーチの高さ（幅 DW・高さ DH の四角が中に入る）
XP, ZP = 5.75, 9.00                         # 妻の高い所の半幅・頂
GY, GH, GZ = (-8.3, 0.0, 8.3), 3.15, 7.05   # 横の小さい切妻の中心・半幅・棟


def roof_z(x):
    x = abs(x)
    return ZK + (ZR - ZK) * (1 - x / XK) if x < XK else ZE + (ZK - ZE) * (W - x) / (W - XK)


def roofline(up=0.0):
    return [(W, ZE + up), (XK, ZK + up), (0, ZR + up), (-XK, ZK + up), (-W, ZE + up)]


def parapet(up=0.0):
    """妻の壁の上の縁（中央が 1 段高い）。"""
    right = [(W, 5.30 + up), (XP, 7.85 + up), (XP, 8.42 + up)]
    return right + [(0, ZP + up)] + [(-x, z) for x, z in reversed(right)]


def materials(sc, k):
    P, wet = sc.P, dict(rough=0.9, spec=0.15, streak=(1.5, 0.22, True))
    k.M["brick"] = OLD.bricks(bmat("wb_brick", (0.315, 0.120, 0.078), P, noise=(1.3, 0.12), grime=(0.34, 0.2, 2.2), **wet), P, 0.9, 0.42, 0.15, 1.4)
    k.M["pier"] = OLD.bricks(bmat("wb_pier", (0.385, 0.155, 0.100), P, noise=(1.3, 0.10), grime=(0.30, 0.2, 2.2), **wet), P, 0.9, 0.42, 0.12, 1.35)
    k.M["cap"] = bmat("wb_cap", (0.40, 0.41, 0.43) if sc.winter else (0.25, 0.25, 0.26), P, rough=0.8, spec=0.2, noise=(1.6, 0.08))
    k.M["soot"] = bmat("wb_soot", (0.050, 0.047, 0.045), P, rough=0.9, spec=0.1, noise=(2.0, 0.15))
    sc.M.update({"o_" + n: k.M[n] for n in ("brick", "pier", "cap", "soot")})


def build(variant):
    sc = Depot(variant)
    k = DepotKit(sc, "NS")
    materials(sc, k)
    sc.door_half, sc.door_h = HA, DH
    sc.far_from = DW / 2      # 手前の絵を奥と分ける境（#1793）。アーチの戸口（半幅 HA）は、車両の通る幅より広い
    old_inside(sc, bmat("wb_lime", (0.50, 0.46, 0.38), sc.P, rough=0.9, spec=0.15, noise=(1.0, 0.07), streak=(1.0, 0.16, True), grime=(0.3, 0.3, 2.6)))

    # ---- 床と中 ----
    sc.floor()
    sc.pit(-4.45, -2.0, 11.7)
    for x, y, rx, ry, q in ((-6.8, 10.4, 1.0, 0.7, 0.3), (-8.2, 6.6, 0.9, 0.8, 1.4)):
        sc.stain(x, y, rx, ry, k=q)
    sc.inside(ZE, w=W - T, y0=-W + T, y1=W - T, windows=False, crane=False, power=7.0)
    for o in [o for o in sc.P.children if o.name.split(".")[0] == "tube"]:      # 蛍光灯は 1900 年に無い
        bpy.data.objects.remove(o, do_unlink=True)
    for y in (9.4, 6.9):
        sc.wheelset(-7.2, y, "y", r=0.85)
    if sc.near:                            # 奥の妻の内側の、軒より上
        extrude_xz(sc, "innergable", roofline(-0.12), -W + T, -W + T + 0.06, "inner")
    sc.B(-W, -W + T, -W + T, W - T, FOOT, ZE - 0.1, "o_brick", name="wallfar")

    # ---- 妻 ----
    sc.at("back")
    extrude_xz(sc, "wallback", [(-W, FOOT), (W, FOOT)] + (roofline(-0.10) if sc.near else parapet(-0.1)), -W, -W + T, "o_brick")
    if not sc.near:
        back(sc)
    sc.at("entry")
    arch = [(-HA, FOOT)] + [(x, z) for x, z in reversed(ellipse(0, ZS, HA, RISE, 0, math.pi, 32))] + [(HA, FOOT)]
    extrude_xz(sc, "entrywall", [(-W, FOOT)] + arch + [(W, FOOT)] + (parapet(-0.1) if sc.near else roofline(-0.10)), W - T, W, "o_brick")
    if sc.near:
        entry(sc)
    sc.at("near")
    a, b = (-W, -W + T) if sc.near else (W - T, W)      # 奥の妻の、屋根より上に見える所
    extrude_xz(sc, "farparapet", roofline(-0.08) + list(reversed(parapet(-0.1))), a, b, "o_brick")
    coping(sc, *(("-y", -W) if sc.near else ("+y", W)), 0.04)

    side(sc)
    roof(sc, k)
    return sc.finish()


def coping(sc, side, p, d):
    """妻の石の笠。低い所と高い所は別の帯にする。"""
    top = parapet()
    for part in (top[:2], top[2:5], top[5:]):
        rake(sc, side, p, part, -T - 0.05, d, 0.30, "o_stone", "rake")
        if sc.winter:
            rake(sc, side, p, [(x, z + 0.12) for x, z in part], -T - 0.02, d - 0.03, 0.14, "snow", "sn")
    for s in (-1, 1):                       # 段の所の石
        sc.on(side, p, *sorted((s * (XP - 0.45), s * (XP + 0.16))), -T - 0.06, d + 0.02, 7.55, 8.50, "o_stone", "kneeler")


def pier(sc, side, p, a, w, top):
    sc.on(side, p, a - w / 2, a + w / 2, 0.0, 0.24, FOOT, top, "o_pier", "pier")
    sc.on(side, p, a - w / 2 - 0.07, a + w / 2 + 0.07, 0.0, 0.32, FOOT, 0.70, "o_stone", "pierfoot")
    sc.on(side, p, a - w / 2 - 0.07, a + w / 2 + 0.07, 0.0, 0.33, top - 0.02, top + 0.26, "o_stone", "piercap")


def entry(sc):
    on, p = sc.on, W
    for s in (-1, 1):
        on("+y", p, *sorted((s * (HA + 0.5), s * W)), 0.0, 0.16, FOOT, 0.60, "o_stone", "plinth")
        on("+y", p, *sorted((s * (HA - 0.012), s * (HA + 0.55))), -0.3, 0.28, FOOT, ZS, "o_pier", "jamb")
        for z in (FOOT, 2.1, 4.3, ZS - 0.42):                 # 戸口の角の石
            on("+y", p, *sorted((s * (HA - 0.024), s * (HA + 0.66))), -0.32, 0.34, z, z + (1.0 if z < 0 else 0.44), "o_stone", "quoin")
        pier(sc, "+y", p, s * (W - 0.42), 0.84, 4.55)
        a, b = sorted((s * (HA + 0.74), s * (HA + 3.05)))
        leaf(sc, "+y", p + 0.12, a, b, 0.16, 6.05, 4, brace=s, lights=True)
        for z in (1.35, 3.6):
            on("+y", p, *sorted((s * (HA + 0.5), s * (HA + 1.5))), 0.3, 0.42, z, z + 0.16, "o_iron", "hinge")
        arched_window(sc, "+y", p, s * 9.75, 1.35, 1.9, 2.0, frame="o_cream", bars=1, rim="o_stone", lit=True)
        sc.lamp("+y", p, s * 9.75, 5.15)
    # アーチの中の、屋根の端を隠す暗い板（アーチの形がはっきり見えるように）
    extrude_xz(sc, "archdark", [(x, max(z, DH + 0.03)) for x, z in ellipse(0, ZS, HA + 0.1, RISE + 0.1, math.radians(28), math.radians(152), 24)],
               p - T - 0.10, p - T - 0.03, "o_soot")
    n = 17                                 # アーチの輪の石
    for i in range(n):
        a0, a1 = math.pi * i / n, math.pi * (i + 1) / n
        key = i == n // 2
        out = (HA + 0.56, RISE + (0.42 if key else 0.33))
        pts = ellipse(0, ZS, HA - 0.012, RISE - 0.012, a0, a1, 3) + list(reversed(ellipse(0, ZS, *out, a0, a1, 3)))
        extrude_xz(sc, "voussoir", pts, p - T - 0.02, p + (0.36 if key else 0.26), "o_stone")
    coping(sc, "+y", p, 0.24)


def back(sc):
    """入口の反対の妻（向き 2・3 で手前に来る）: 大きいアーチの窓 3 つと、両脇の戸。"""
    on, p = sc.on, -W
    on("-y", p, -W, W, 0.0, 0.16, FOOT, 0.60, "o_stone", "plinth")
    for a, w, top in ((-W + 0.42, 0.84, 4.55), (-XP + 0.1, 0.9, 7.0), (XP - 0.1, 0.9, 7.0), (W - 0.42, 0.84, 4.55)):
        pier(sc, "-y", p, a, w, top)
    for a, w, z, h in ((-3.35, 2.1, 1.5, 3.2), (0.0, 2.7, 1.5, 3.9), (3.35, 2.1, 1.5, 3.2)):
        arched_window(sc, "-y", p, a, z, w, h, frame="o_cream", rim="o_stone", lit=a == 0)
    for s in (-1, 1):
        leaf(sc, "-y", p - 0.04, s * 9.0 - 1.62, s * 9.0 - 0.02, 0.16, 3.7, 3, brace=1)
        leaf(sc, "-y", p - 0.04, s * 9.0 + 0.02, s * 9.0 + 1.62, 0.16, 3.7, 3, brace=-1)
        on("-y", p, s * 9.0 - 1.95, s * 9.0 + 1.95, 0.0, 0.26, 3.74, 4.14, "o_stone", "lintel")
        sc.lamp("-y", p, s * 9.0, 4.65)
    on("-y", p, -XP + 0.55, XP - 0.55, 0.0, 0.16, 7.42, 7.68, "o_stone", "string")
    coping(sc, "-y", p, 0.24)


def side(sc):
    """+x の壁: 大きいアーチの窓のある小さい切妻 3 つ（中央は戸）。"""
    on, p = sc.on, W
    pts = [(-W + T, FOOT), (W - T, FOOT), (W - T, ZE)]
    for y in reversed(GY):
        pts += [(y + GH, ZE), (y, GZ - 0.12), (y - GH, ZE)]
    extrude_yz(sc, "wallnear", pts + [(-W + T, ZE)], W - T, W, "o_brick")
    d = 2.05
    for a, b in ((-W, -d), (d, W)):
        on("+x", p, a, b, 0.0, 0.16, FOOT, 0.60, "o_stone", "plinth")
    on("+x", p, -d, d, 0.0, 0.34, FOOT, 0.14, "o_stone", "doorsill")
    for a in (-W + 0.42, -4.15, 4.15, W - 0.42):
        pier(sc, "+x", p, a, 0.9, ZE - 0.55)
    for y in GY:
        if y:
            arched_window(sc, "+x", p, y, 1.35, 3.1, 2.15, frame="o_cream", rim="o_stone", lit=y > 0)
            on("+x", p, y - 0.35, y + 0.35, 0.0, 0.12, 5.55, 6.15, "o_stone", "plaque")
        else:
            on("+x", p, -d, d, 0.0, 0.14, 0.1, 4.02, "o_stone", "doorframe")
            leaf(sc, "+x", p + 0.06, -1.75, -0.02, 0.15, 3.85, 3, brace=1)
            leaf(sc, "+x", p + 0.06, 0.02, 1.75, 0.15, 3.85, 3, brace=-1)
            arched_window(sc, "+x", p, 0.0, 4.28, 2.3, 0.1, frame="o_cream", rim="o_stone")


def roof(sc, k):
    y0, y1 = -W + T - 0.02, W - T + 0.02
    R = W + 0.22                                # 軒の先
    ze = roof_z(W) - 0.22 * (ZK - ZE) / (W - XK)
    for s in (-1, 1):
        k.along([(s * R, ze), (s * XK, ZK), (s * XK, ZK - 0.1), (s * R, ze - 0.1)], y0, y1, "soffit", "roofdeck")
        k.slates(y0, y1, s * R, ze, s * XK, ZK, pitch=0.68, col=1.05, tones=SLATES)
        k.slates(y0, y1, s * XK, ZK, 0.0, ZR, pitch=0.68, col=1.05, tones=SLATES)
    k.gable_under(y0, y1, -XK, XK, ZK, ZR)
    k.along([(-0.34, ZR - 0.06), (-0.28, ZR + 0.15), (0.28, ZR + 0.15), (0.34, ZR - 0.06)], y0, y1, "cap", "ridge")
    # 横の小さい切妻（大きい屋根に差し込む）
    c = copy.copy(k)
    c.axis = "EW"
    xi = W - (GZ - ZE) / (ZK - ZE) * (W - XK) - 0.2
    edges = [-W + 0.1] + [v for y in GY for v in (y - GH - 0.12, y + GH + 0.12)] + [W - 0.1]
    for a, b in zip(edges[::2], edges[1::2]):   # 軒の鼻隠し（切妻の間だけ）
        k.PB(a, b, R - 0.06, R + 0.08, ze - 0.30, ze + 0.10, name="fascia")
    for y in GY:
        c.gable_under(xi, W + 0.28, y - GH - 0.2, y + GH + 0.2, ZE - 0.1, GZ)
        for s in (-1, 1):
            c.slates(xi, W + 0.24, y + s * (GH + 0.2), ZE - 0.1, y, GZ, pitch=0.66, col=1.05, tones=SLATES)
        c.barge(W + 0.40, y - GH - 0.2, y + GH + 0.2, ZE - 0.1, GZ, h=0.48, paint=(False, 0))
        c.along([(y - 0.24, GZ), (y - 0.18, GZ + 0.2), (y + 0.18, GZ + 0.2), (y + 0.24, GZ)], xi, W + 0.24, "cap", "ridge")
        c.blanket(xi, W + 0.34, y - GH - 0.26, y + GH + 0.26, y, ZE - 0.1, GZ, GH + 0.2, 5, th=0.16)
    # 大きい屋根の雪（外の斜面は、棟まで延ばした面の一部）
    half, top = R, ze + (ZK - ze) / (R - XK) * R
    k.blanket(y0, y1, XK, R + 0.05, 0.0, ze, top, half, 14)
    k.blanket(y0, y1, -R - 0.05, -XK, 0.0, ze, top, half, 14)
    k.blanket(y0, y1, -XK - 0.05, XK + 0.05, 0.0, ZK, ZR, XK, 6, th=0.16)
    for y in (-10.5, -4.15, 4.15, 10.5):
        k.rooflight(R, ze, XK, ZK, y, 2.5, 6.7, 8.7)
    for y in (-7.6, 0.0, 7.6):
        smoke_house(sc, k, y)
    for x in (-8.9, 8.9):
        for y in (-4.15, 4.15):
            chimney(sc, x, y)


def hip(k, a0, a1, c, h, z0, z1, m, name):
    """寄棟の小さい屋根。"""
    r = h * 0.9
    k.solid(name, [(a0, c - h, z0), (a1, c - h, z0), (a1, c + h, z0), (a0, c + h, z0), (a0 + r, c, z1), (a1 - r, c, z1)],
            [(3, 2, 1, 0), (0, 1, 5, 4), (2, 3, 4, 5), (1, 2, 5), (3, 0, 4)], m)


def smoke_house(sc, k, y):
    """棟の煙出しの小屋（がらりとスレートの寄棟）。"""
    h, l, z0, z1 = 1.35, 1.95, ZR - 0.35, 8.74
    sc.B(-h, h, y - l, y + l, z0, z1, "o_soot", name="smokebox")
    for side, p, e in (("+x", h, l), ("+y", y + l, h), ("-y", y - l, h)):
        m = y if side == "+x" else 0.0
        for q in (-e + 0.11, 0.0, e - 0.11) if side == "+x" else (-e + 0.11, e - 0.11):
            sc.on(side, p, m + q - 0.11, m + q + 0.11, 0.0, 0.10, z0, z1, "o_cream", "smokepost")
        sc.on(side, p, m - e, m + e, 0.0, 0.07, ZR + 0.34, ZR + 0.46, "o_cream", "louvre")
    hip(k, y - l - 0.16, y + l + 0.16, 0.0, h + 0.16, z1 - 0.04, 9.05, "lead", "smokeroof")
    if sc.winter:
        hip(k, y - l - 0.12, y + l + 0.12, 0.0, h + 0.12, z1 + 0.05, 9.14, sc.M["snow"], "smokesnow")


def chimney(sc, x, y):
    z = roof_z(x)
    sc.B(x - 0.52, x + 0.52, y - 0.52, y + 0.52, z - 0.5, 8.35, "o_pier", name="chimney")
    sc.B(x - 0.62, x + 0.62, y - 0.62, y + 0.62, z - 0.4, z + 0.42, "o_lead", name="flashing")
    sc.B(x - 0.66, x + 0.66, y - 0.66, y + 0.66, 8.10, 8.42, "o_stone", name="chimneycap")
    for d in (-0.26, 0.26):
        sc.C(x, y + d, 8.66, 0.19, 0.5, "z", "o_dockbrick", verts=12, name="pot")
    sc.cap(x - 0.66, x + 0.66, y - 0.66, y + 0.66, 8.42, 0.12)
