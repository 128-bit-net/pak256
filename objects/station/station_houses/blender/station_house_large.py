"""大きい駅舎（pak256_station_house_large。#1086。1×2 = 線路に沿って 2 升、時計・庇・店）の Blender モデル。MIT License。

れんがと石の駅舎。真ん中に、半円の大窓を持つかまぼこ屋根の広間、両脇に 2 階建てでない低い翼（店 4 軒と待合・切符売り場）。
会社の色: 広間の屋根の弧の縁・庇の縁・翼の屋上の帯・店の日よけ = 色1、駅名の板 = 色2。
2 升を 1 枚に描き（512 のセル、敷地の中心が原点）、render_houses.py が tools/blender/cells.py で升に切る。
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import parts_house_station as H  # noqa: E402

VARIANTS, CELL, ORIGIN_Y = H.VARIANTS, 512, 320
TILES = None                               # build が、向きごとに決める（run.py が build の後に読む）
E, PZ, W = H.E, H.PZ, 26.4                  # W = 敷地の半分の長さ（線路に沿う向き）
HX, HY0, HY1 = 8.4, -9.6, 1.6               # 広間（半幅、線路の側・駅前の側の壁）
SPRING, RAD = PZ + 6.6, 7.4                 # 弧の始まりの高さ・壁の弧の半径
WX, WY0, WY1, WH = 22.6, -9.0, -0.4, PZ + 4.9   # 翼


def arc(r, n=36, a0=0.0, a1=math.pi, cz=SPRING):
    return [(r * math.cos(a0 + (a1 - a0) * i / n), cz + r * math.sin(a0 + (a1 - a0) * i / n)) for i in range(n + 1)]


def ring(s, r0, r1, y0, y1, m, name, n=36, a0=0.0, a1=math.pi):
    """弧の帯（1 区間ずつの凸の物）。"""
    out = []
    p, q = arc(r0, n, a0, a1), arc(r1, n, a0, a1)
    for i in range(n):
        out.append(s.ext("y", [p[i], q[i], q[i + 1], p[i + 1]], y0, y1, m, name))
    return out


def hall_front(s, side, p):
    """広間の妻の壁の面: 石の弧・半円の大窓（放射の桟）・時計。side は "+y"（駅前）か "-y"（線路）。"""
    sg = 1 if side == "+y" else -1
    on = s.on

    def Y(d0, d1):
        return sorted((p + sg * d0, p + sg * d1))

    r = 5.5
    cz = SPRING - 0.4
    pts = [(r * math.cos(math.pi * i / 28), cz + r * math.sin(math.pi * i / 28)) for i in range(29)]
    inner = [(x * 0.52, cz + (z - cz) * 0.52) for x, z in pts]
    s.ext("y", pts, *Y(-0.1, 0.02), H.light_mat(s.m["glass_hi"], "warm"), "fanglass")
    s.ext("y", inner, *Y(-0.1, 0.035), H.light_mat(s.m["glass"], "warm"), "fanglass_in")
    n = 28
    for i in range(n):                            # 窓の石の縁と、内の弧の桟
        for r0, r1, d, m in ((r, r + 0.62, 0.22, "stone"), (r * 0.52 - 0.07, r * 0.52 + 0.09, 0.09, "frame"), (r - 0.16, r + 0.02, 0.13, "frame")):
            a, b = math.pi * i / n, math.pi * (i + 1) / n
            q = [(k * math.cos(t), cz + k * math.sin(t)) for k, t in ((r0, a), (r1, a), (r1, b), (r0, b))]
            s.ext("y", q, *Y(-0.02, d), m, "fanring")
    for i in range(1, 8):                         # 放射の桟
        t = math.pi * i / 8
        dx, dz = math.cos(t), math.sin(t)
        w = 0.075
        q = [(dx * k0 - dz * w * k1, cz + dz * k0 + dx * w * k1) for k0, k1 in ((r * 0.52, -1), (r, -1), (r, 1), (r * 0.52, 1))]
        s.ext("y", q, *Y(-0.02, 0.10), "frame", "fanbar")
    for x in (-1.45, 0.0, 1.45):
        s.b(x - 0.07, x + 0.07, *Y(-0.02, 0.10), cz, cz + math.sqrt((r * 0.52) ** 2 - x * x), "frame", name="fanbar_in")
    on(side, p, -r - 0.75, r + 0.75, 0.0, 0.34, cz - 0.42, cz + 0.06, "stone", "fansill")
    # 時計（弧の頂の石の丸の上）
    zc = cz + r + 0.05
    y = p + sg * 0.26
    H.cyl("clockstone", 0, y, zc, 1.42, 0.42, "y", s.m["stone"], verts=36, parent=s.P)
    H.cyl("clockrim", 0, y + sg * 0.05, zc, 1.16, 0.42, "y", s.m["dark"], verts=36, parent=s.P)
    H.cyl("clockface", 0, y + sg * 0.09, zc, 0.96, 0.42, "y", H.light_mat(s.m["white"], "dial"), verts=36, parent=s.P)
    yh = sorted((y + sg * 0.30, y + sg * 0.33))
    s.b(-0.08, 0.08, *yh, zc - 0.08, zc + 0.74, "dark", name="hand_m")
    s.b(*sorted((-0.04 * sg, 0.58 * sg)), *yh, zc - 0.09, zc + 0.08, "dark", name="hand_h")
    # 角の石の柱型
    for x in (-HX + 0.45, HX - 0.45):
        on(side, p, x - 0.62, x + 0.62, 0.0, 0.3, PZ, SPRING - 0.2, "stone", "pilaster")
        on(side, p, x - 0.8, x + 0.8, 0.0, 0.45, SPRING - 0.2, SPRING + 0.35, "stone", "capital")
    for x in (-6.35, 6.35):
        on(side, p, x - 0.1, x + 0.1, 0.0, 0.12, PZ, PZ + 0.1, "stone", "foot")


def shop(s, side, p, a, w, k):
    """店 1 軒: 大きい窓と戸・売り物・会社の色と白の縞の日よけ・小さい看板。"""
    m = s.m
    pal = [(H.light_mat(m["glass"], "entrance"), H.light_mat(m["glass_hi"], "entrance"))]
    goods = [m[("red", "yel", "blue", "wood")[k % 4]], m[("yel", "green", "red", "white")[k % 4]], m[("wood", "red", "yel", "green")[k % 4]]]
    H.TB.storefront(s.P, side, p, a - w / 2, a + w / 2, PZ, PZ + 2.55, m["frame"], pal, m["door"], 4,
                    doors=((a + (w / 8 if k % 2 else -w / 8), w / 4 - 0.1, 2.2),), goods=goods, seed=40 + k, kick_h=0.45)
    o = H.TB.awning(s.P, side, p + (0.02 if side[0] == "+" else -0.02), a - w / 2 - 0.25, a + w / 2 + 0.25, PZ + 3.35, 1.5, 0.62, 7, m["under"], m["white"])
    s.company(o, only="h_under")


def wing(s, sg):
    b, on = s.b, s.on
    x0, x1 = sorted((sg * (HX - 0.05), sg * WX))
    b(x0, x1, WY0, WY1, PZ - 0.05, WH, "brick", name="wing")
    b(*((x0, x1 + 0.07) if sg > 0 else (x0 - 0.07, x1)), WY0 - 0.07, WY1 + 0.07, PZ - 0.04, PZ + 0.42, "stone", name="wingdado")
    # 屋上: 石の軒蛇腹・会社の色の帯・腰壁・床
    q0, q1 = (x0, x1 + 0.3) if sg > 0 else (x0 - 0.3, x1)
    b(q0, q1, WY0 - 0.3, WY1 + 0.3, WH - 0.75, WH - 0.40, "stone", name="cornice")
    s.company(b(q0 + (0 if sg > 0 else 0.12), q1 - (0.12 if sg > 0 else 0), WY0 - 0.18, WY1 + 0.18, WH - 0.40, WH + 0.12, "under", name="band"), only="h_under")
    t = 0.4
    for r in ((x0, x1, WY0, WY0 + t), (x0, x1, WY1 - t, WY1), (*sorted((sg * WX, sg * (WX - t))), WY0 + t, WY1 - t)):
        b(*r, WH + 0.10, WH + 0.75, "stone", name="parapet")
    b(x0, x1, WY0 + t, WY1 - t, WH + 0.05, WH + 0.18, "soffit" if s.winter else "metal", name="roofdeck")
    if s.winter:
        b(x0 + 0.05, x1 - 0.05, WY0 + t - 0.05, WY1 - t + 0.05, WH + 0.16, WH + 0.42, "snow", bevel=0.08, name="roofsnow")
        for r in ((x0, x1, WY0, WY0 + t), (x0, x1, WY1 - t, WY1)):
            s.snowcap(*r, WH + 0.75, 0.16, 0.02)
        s.snowcap(*sorted((sg * WX, sg * (WX - t))), WY0 + t, WY1 - t, WH + 0.75, 0.16, 0.02)
    # 天窓と換気の箱
    cx = sg * 15.6
    ym = (WY0 + WY1) / 2
    b(cx - 3.0, cx + 3.0, ym - 1.3, ym + 1.3, WH + 0.1, WH + 0.62, "stone", name="skylightbase")
    for k in (-1, 1):
        s.ext("x", [(ym + k * 1.2, WH + 0.6), (ym, WH + 1.5), (ym, WH + 0.6)], cx - 2.85, cx + 2.85, "glass_hi", "skylight")
        for i in range(5):
            x = cx - 2.8 + i * 1.4
            s.ext("x", [(ym + k * 1.28, WH + 0.62), (ym, WH + 1.58), (ym, WH + 1.42), (ym + k * 1.1, WH + 0.6)], x - 0.08, x + 0.08, "frame", "skylightbar")
    if s.winter:
        s.ext("x", [(ym - 0.75, WH + 1.02), (ym, WH + 1.72), (ym + 0.75, WH + 1.02), (ym, WH + 1.45)], cx - 2.7, cx + 2.7, "snow", "skylightsnow")
    ux = sg * 20.4
    b(ux - 0.8, ux + 0.8, ym - 0.9, ym + 0.9, WH + 0.15, WH + 1.25, "white", bevel=0.05, name="unit")
    b(ux - 0.5, ux + 0.5, ym - 0.55, ym + 0.55, WH + 1.25, WH + 1.30, "dark", name="unitfan")
    # 駅前の側: 店 2 軒と石の柱型
    ks = (0, 1) if sg < 0 else (2, 3)
    for k, a in zip(ks, sorted((sg * 12.0, sg * 18.9))):
        shop(s, "+y", WY1, a, 5.3, k)
    for a in (sg * 8.95, sg * 15.45, sg * 22.15):
        on("+y", WY1, a - 0.42, a + 0.42, 0.0, 0.2, PZ, WH - 0.75, "stone", "pilaster")
        on("-y", WY0, a - 0.42, a + 0.42, 0.0, 0.2, PZ, WH - 0.75, "stone", "pilaster")
    # 線路の側: 窓と戸
    for a in (sg * 10.9, sg * 13.4, sg * 17.6, sg * 20.0):
        s.window("-y", WY0, a, PZ + 1.05, 1.35, 2.0, lit="warm" if abs(a) in (10.9, 17.6) else None, mull=1)
    # 端の面
    side = "+x" if sg > 0 else "-x"
    for y in (-7.3, -4.7, -2.1):
        s.window(side, sg * WX, y, PZ + 1.05, 1.35, 2.0, lit="warm" if y == -4.7 else None, mull=1)
    for y in (WY0 + 0.42, WY1 - 0.42):
        on(side, sg * WX, y - 0.42, y + 0.42, 0.0, 0.2, PZ, WH - 0.75, "stone", "pilaster")


def build(variant):
    global TILES
    TILES = H.tiles("station_house_large", variant)
    s = H.House(variant)
    b, on = s.b, s.on
    # ---- 敷地 ----
    s.box("pave", -W, W, -9.2, E, 0.05)
    b(-W, W, -E, -8.6, 0.0, PZ - 0.16, "floor_side", name="apronbody")
    b(-W, W, -E, -8.6, PZ - 0.16, PZ, "floor", name="apron")
    b(-WX - 0.6, WX + 0.6, -8.6, WY1 + 1.9, 0.0, PZ - 0.02, "plinth", name="plinth")
    b(-WX - 0.6, WX + 0.6, WY1 + 0.1, WY1 + 1.86, PZ - 0.03, PZ, "slab", name="terrace")
    for sg in (-1, 1):
        b(*sorted((sg * (WX + 0.6), sg * W)), -9.0, -8.64, PZ - 0.02, PZ + 0.16, "kerb", name="apronkerb")
        if s.winter:
            b(*sorted((sg * (WX + 0.7), sg * W)), -10.2, -9.05, PZ - 0.02, PZ + 0.24, "snow", bevel=0.1, name="snowbank")
        for i in range(2):                                      # 翼の前の長い段
            b(*sorted((sg * 9.4, sg * (WX + 0.3))), WY1 + 1.9 + 0.5 * i, WY1 + 2.4 + 0.5 * i, 0.0, PZ - 0.3 * (i + 1), "slab", name="wingstep")
    # ---- 広間 ----
    b(-HX, HX, HY0, HY1, PZ - 0.05, SPRING, "brick", name="hall")
    s.ext("y", arc(RAD + 0.4), HY0, HY1, "brick", "hallgable")
    b(-HX - 0.07, HX + 0.07, HY0 - 0.07, HY1 + 0.07, PZ - 0.04, PZ + 0.75, "stone", name="halldado")
    # かまぼこ屋根: 金属の板と、弧に沿う筋、棟の換気
    r0 = RAD + 0.45
    n = 40
    outer, inner = arc(r0 + 0.32, n), arc(r0, n)
    for i in range(n):
        s.ext("y", [inner[i], outer[i], outer[i + 1], inner[i + 1]], HY0 - 0.45, HY1 + 0.45, "metal", "vault")
    if not s.winter:
        y = HY0 + 0.4
        while y < HY1:
            ring(s, r0 + 0.30, r0 + 0.42, y - 0.13, y + 0.13, "rib", "vaultrib", 30)
            y += 1.2
    else:
        # 雪は弧の足元の軒まで掛ける（途中で切ると、裾に屋根の灰の帯が残る。#1086）。厚みは、急になる足元ほど薄い
        def skin(t, up):
            r = r0 + 0.32 + up
            return r * math.cos(t), SPRING + r * math.sin(t)

        ts = [math.pi * i / n for i in range(n + 1)]
        for t0, t1 in zip(ts, ts[1:]):
            s.ext("y", [skin(t0, -0.05), skin(t0, 0.07 + 0.22 * math.sin(t0)), skin(t1, 0.07 + 0.22 * math.sin(t1)), skin(t1, -0.05)], HY0 - 0.42, HY1 + 0.42, "snow", "vaultsnow")
        for sg in (-1, 1):                                      # 足元の軒に落ちてたまった雪
            b(*sorted((sg * (r0 + 0.1), sg * (HX + 0.26))), HY0 - 0.24, HY1 + 0.24, SPRING + 0.1, SPRING + 0.42, "snow", bevel=0.1, name="eavesnow")
    for y0, y1 in ((HY0 - 0.75, HY0 - 0.43), (HY1 + 0.43, HY1 + 0.75)):   # 弧の縁（会社の色1）
        for o in ring(s, r0 - 0.12, r0 + 0.52, y0, y1, "under", "vaultrim"):
            s.company(o)
    for sg in (-1, 1):                                          # 弧の足元の軒（雨どいの石の帯）
        b(*sorted((sg * (HX - 0.4), sg * (HX + 0.28))), HY0 - 0.28, HY1 + 0.28, SPRING - 0.35, SPRING + 0.12, "stone", name="hallcornice")
    zr = SPRING + r0 + 0.3
    b(-0.8, 0.8, HY0 + 1.5, HY1 - 1.5, zr - 0.35, zr + 0.55, "rib", name="ridgevent")
    b(-1.05, 1.05, HY0 + 1.3, HY1 - 1.3, zr + 0.55, zr + 0.72, "metal", name="ridgeventcap")
    s.snowcap(-1.05, 1.05, HY0 + 1.3, HY1 - 1.3, zr + 0.72, 0.2)
    hall_front(s, "+y", HY1)
    hall_front(s, "-y", HY0)
    # 入口: 戸 3 つ・庇・駅名・段
    for a in (-4.1, 0.0, 4.1):
        s.doors("+y", HY1, a, PZ, 2.9, 2.4, 2)
    z0, z1 = PZ + 3.45, PZ + 3.75
    s.canopy(-7.9, 7.9, HY1 + 0.32, HY1 + 4.3, z0, z1)
    s.sign("+y", HY1 + 4.3, -3.6, 3.6, z0 - 0.1, z1 + 0.95, 0.2)
    for x in (-7.2, -2.5, 2.5, 7.2):
        H.TC.column(s.P, x, HY1 + 3.7, 0.0, z0 - 0.05, 0.27, s.m["stone"], s.m["stone"])
    b(-8.3, 8.3, HY1 - 0.1, HY1 + 3.0, 0.0, PZ, "slab", name="porchfloor")
    for i in range(3):
        b(-7.9, 7.9, HY1 + (3.0 if i == 0 else 2.98 + 0.42 * i), HY1 + 3.40 + 0.42 * i, 0.0, PZ - 0.225 * (i + 1), "slab", name="step")
    # 翼
    wing(s, -1)
    wing(s, 1)
    # ---- 線路の側の庇・改札 ----
    s.canopy(-WX + 0.6, WX - 0.6, -E + 0.5, WY0 - 0.32, *H.D.CANOPY_Z)
    for k in range(8):
        x = -20.3 + 5.8 * k
        b(x - 0.15, x + 0.15, -E + 1.1, -E + 1.4, PZ, 3.54, "post", name="railpost")
        b(x - 0.27, x + 0.27, -E + 0.98, -E + 1.52, PZ, PZ + 0.14, "kerb", name="railpostbase")
    on("-y", HY0, -4.6, 4.6, 0.0, 0.08, PZ, PZ + 2.6, "dark", "gatehole")
    on("-y", HY0, -4.6, 4.6, 0.03, 0.11, PZ + 1.5, PZ + 2.55, H.light_mat(s.m["glass"], "entrance"), "gatelight")
    for k in range(7):
        x = -4.5 + 1.5 * k
        b(x - 0.16, x + 0.16, HY0 - 1.0, HY0 - 0.1, PZ, PZ + 1.05, "blue", name="gate")
        b(x - 0.18, x + 0.18, HY0 - 1.02, HY0 - 0.08, PZ + 1.05, PZ + 1.15, "white", name="gatetop")
    # ---- 駅前の広場 ----
    s.box("walk", -7.6, 7.6, HY1 + 4.6, E, 0.07)
    for sg in (-1, 1):
        s.planter(*sorted((sg * 9.4, sg * 15.2)), 6.4, 8.8, 0.6, seed=3 + sg)
        s.tree(sg * 24.4, 5.2, 5.6, 1.9, 22 + sg)
        s.tree(sg * 19.8, 8.4, 5.0, 1.8, 35 + sg)
        s.planter(*sorted((sg * 18.4, sg * 21.2)), 7.0, 9.8, 0.0, seed=12 + sg)
        s.bench(sg * 11.0, 10.2)
        s.bench(sg * 14.0, 10.2)
        s.lamp(sg * 8.4, 10.8)
        s.lamp(sg * 16.8, 10.8)
        s.box("line", *sorted((sg * 8.6, sg * W)), 11.75, 11.95, 0.07)
    return s.finish()
