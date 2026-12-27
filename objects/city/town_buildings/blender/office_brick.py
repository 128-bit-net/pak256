"""れんがのオフィス（pak256_office_brick）: 赤れんが、段違いの屋上と水槽。Blender モデル。MIT License。

tools/blender/run.py が読む（docs/blender-art.md の「モデルの決まり」）。変種は summer（夏）と winter（冬。屋上に雪）。動く部品は無い。
- 幅 16m（x）× 奥行き 15m（y）。手前は 5 階（縁 18.0m）、奥の左の塔屋は 7 階（10.6 × 8.6m、縁 24.2m）の段違い。塔の上に木の水槽（先 27.7m）。
- 壁は濃い赤茶のれんが。縦の柱型が屋上の縁より上へ突き出し、淡い石の帽子を載せる。柱型の間は 3 枚続きの窓。1 階は淡い石張り。
- 5 階の屋上は素焼きのタイルのテラス（明かり取り・植木鉢・室外機）。
- 冬は、2 段の屋上・縁・柱型の帽子・水槽・明かり取りに雪。壁と窓は夏と同じ。
"""
import random

import turns
from common import cyl, light_mat, mat
from parts import bmat, flat_shade_caps, prism, snow_cap, snow_mat
from parts_office_2 import Flat, box, new_parent, revolve, strut, window
from parts_town_b import roof_unit

CELL = 256
ORIGIN_Y = 192
VARIANTS = turns.variants(("summer", "winter"))   # <季節>_<配置の番号>。使うのは 0〜3（render_buildings.py の FOUR）

X0, X1, Y0, Y1 = -8.0, 8.0, -7.5, 7.5
TX1, TY1 = 2.6, 1.1                 # 塔の +x・+y の面
T = 0.36                            # 窓の引っ込み
Z2, FL = 4.5, 3.1                   # 2 階の床・階高
ZA = Z2 + 4 * FL                    # 5 階の屋上（テラス）の床
ZB = ZA + 2 * FL                    # 塔の屋上の床
PAR = 1.0                           # 縁の高さ
PW = 1.1                            # 柱型の幅
TANK = (-3.2, -3.6, 1.55)           # 水槽の中心・半径
UNITS = ((5.2, -5.4), (5.2, -3.9))
POTS = ((-6.6, 6.2), (1.3, 6.2), (6.6, 6.2), (6.6, 1.2))
# 夜に点く窓 {(面, 階, 柱間): 灯り}。階は 1 = 2 階、5・6 = 塔。3 枚続きの窓が 1 区画。白い灯りは、暗いガラスでは昼に打ち消しきれず青黒くなるので使わない
LIT = {("y", 3, 0): "warm", ("y", 3, 1): "warm", ("y", 1, 2): "warm", ("x", 2, 1): "warm", ("x", 2, 2): "warm_dim",
       ("x", 4, 0): "warm_dim", ("ty", 6, 1): "warm", ("tx", 6, 0): "warm", ("tx", 6, 1): "warm"}


def bays_of(a0, a1, n):
    """a0〜a1 を n 個の柱間に割る。両端と間に幅 PW の柱型。[(窓の左, 右)]"""
    w = (a1 - a0 - PW * (n + 1)) / n
    return [(a0 + PW + i * (w + PW), a0 + PW + i * (w + PW) + w) for i in range(n)]


def build(variant):
    variant, n = turns.split(variant)
    P = new_parent("office_brick")
    winter = variant == "winter"
    brick = bmat("b_brick", (0.225, 0.072, 0.052), P, rough=0.85, spec=0.2, noise=(1.3, 0.10), streak=(1.1, 0.12, True))
    pierm = bmat("b_pier", (0.275, 0.088, 0.060), P, rough=0.85, spec=0.2, noise=(1.3, 0.09), streak=(1.1, 0.12, True))
    span = bmat("b_span", (0.155, 0.052, 0.040), P, rough=0.85, spec=0.2, noise=(1.3, 0.08))
    trim = bmat("b_trim", (0.66, 0.60, 0.47), P, rough=0.8, spec=0.2, noise=(1.4, 0.05), streak=(0.9, 0.16, True))
    base = bmat("b_base", (0.55, 0.50, 0.395), P, rough=0.85, spec=0.2, noise=(1.2, 0.06), grime=(0.2, 0.6, 2.0))
    plinth = bmat("b_plinth", (0.20, 0.195, 0.19), P, rough=0.8, noise=(2.0, 0.08))
    tile = bmat("b_tile", (0.40, 0.215, 0.13), P, rough=0.9, noise=(0.7, 0.10))
    roofm = bmat("b_roof", (0.17, 0.165, 0.15), P, rough=0.85, noise=(0.8, 0.10))
    frame = bmat("b_frame", (0.42, 0.40, 0.33), P, rough=0.5)
    iron = bmat("b_iron", (0.09, 0.115, 0.105), P, rough=0.5)
    g_lo = [mat(f"b_glo{i}", c, rough=0.08, spec=0.5) for i, c in enumerate(((0.085, 0.115, 0.145), (0.10, 0.135, 0.17)))]
    g_hi = [mat(f"b_ghi{i}", c, rough=0.08, spec=0.5) for i, c in enumerate(((0.135, 0.18, 0.225), (0.16, 0.21, 0.26)))]
    shade = bmat("b_shade", (0.50, 0.47, 0.38), P, rough=0.9)
    wood = bmat("b_wood", (0.33, 0.185, 0.095), P, rough=0.85, noise=(1.0, 0.12), streak=(2.2, 0.25, True))
    hoop = bmat("b_hoop", (0.10, 0.075, 0.055), P, rough=0.6)
    lid = bmat("b_lid", (0.20, 0.245, 0.235), P, rough=0.7)
    mech = bmat("b_mech", (0.52, 0.52, 0.49), P, rough=0.6)
    clay = bmat("b_clay", (0.62, 0.56, 0.44), P, rough=0.8)
    leaf = bmat("b_leaf", (0.10, 0.20, 0.055), P, rough=0.9, noise=(1.6, 0.2))
    dark = mat("b_dark", (0.02, 0.02, 0.022), rough=0.7)
    brass = mat("b_brass", (0.45, 0.30, 0.09), rough=0.35, metal=0.4)
    snow = snow_mat(P) if winter else None
    flat = []

    fy, fx, fty, ftx = Flat(P, "+y", Y1), Flat(P, "+x", X1), Flat(P, "+y", TY1), Flat(P, "+x", TX1)
    box("plinth", X0 - 0.12, X1 + 0.30, Y0 - 0.12, Y1 + 0.30, 0, 0.6, plinth, parent=P)
    box("core", X0, X1 - T, Y0, Y1 - T, 0.1, ZA - 0.05, brick, parent=P)
    box("tcore", X0 + 0.02, TX1 - T, Y0 + 0.02, TY1 - T, ZA - 0.2, ZB - 0.05, brick, parent=P)
    # 屋上の床。塔の足元には掛けない
    box("terrace", X0 + 0.2, X1 - 0.2, Y0 + 0.2, Y1 - 0.2, ZA - 0.1, ZA + 0.06, tile, parent=P)
    box("troof", X0 + 0.2, TX1 - 0.2, Y0 + 0.2, TY1 - 0.2, ZB - 0.1, ZB + 0.06, roofm, parent=P)

    rnd = random.Random(1026)
    # (名前, 面, a0, a1, 柱間の数, 初めの階, 終わりの階, 縁の床の高さ)。+x の面は、+y の壁の厚さの内側で止める
    for key, f, a0, a1, n, f0, f1, ztop in (("y", fy, X0, X1, 3, 1, 4, ZA), ("x", fx, Y0, Y1 - T, 3, 1, 4, ZA),
                                            ("ty", fty, X0, TX1, 2, 5, 6, ZB), ("tx", ftx, Y0, TY1 - T, 2, 5, 6, ZB)):
        zlow = Z2 if f0 == 1 else ZA
        full1 = a1 + (T if key in ("x", "tx") else 0.0)      # 柱型の割り付けは面の全幅で
        bays = bays_of(a0, full1, n)
        cs = [a0 + PW / 2] + [(b[1] + c[0]) / 2 for b, c in zip(bays, bays[1:])] + [full1 - PW / 2]
        # 柱型: 壁の面までの芯と、0.24m 出た縦の帯。縁より 0.55m 上へ出て、石の帽子
        for j, c in enumerate(cs):
            last = j == len(cs) - 1
            f.box("wallpier", c - PW / 2, min(c + PW / 2, a1), -T, 0.0, zlow, ztop + PAR - 0.15, brick)
            hw = PW / 2 - 0.13
            c1 = full1 + 0.22 if last else c + hw            # 手前の角の柱型は角まで
            if last and key in ("x", "tx"):
                c1 = full1 - 0.01
            c0 = c - hw if j else a0 + 0.02
            f.box("pil", c0, c1, -0.3, 0.24, zlow, ztop + PAR + 0.45, pierm)
            if not (last and key in ("x", "tx")):
                back = -1.06 if last else -0.42     # 手前の角の帽子は、+x の面の柱型の上まで覆う
                f.box("pilcap", c0 - 0.08, c1 + 0.08, back, 0.34, ztop + PAR + 0.45, ztop + PAR + 0.75, trim)
                if winter:
                    f.box("snowPil", c0 - 0.04, c1 + 0.04, back + 0.04, 0.30, ztop + PAR + 0.75, ztop + PAR + 0.88, snow)
        for i, (b0, b1) in enumerate(bays):
            w, c = b1 - b0, (b0 + b1) / 2
            for fl in range(f0, f1 + 1):
                zf = Z2 + (fl - 1) * FL
                zw, wh = zf + 0.75, 1.85
                zn = zf + FL + 0.75 if fl < f1 else ztop + PAR - 0.15
                if fl == f0:
                    f.box("span", b0, b1, -T, -0.10, zlow, zw, span)
                f.box("span", b0, b1, -T, -0.10 if fl < f1 else -0.03, zw + wh, zn, span if fl < f1 else brick)
                f.box("sill", b0, b1, -T, 0.07, zw - 0.18, zw + 0.01, trim)
                if fl == f1:
                    f.box("lintel", b0, b1, -0.2, 0.05, zw + wh + 0.02, zw + wh + 0.3, trim)
                    f.box("panel", c - 0.55, c + 0.55, -0.2, 0.04, ztop + 0.12, ztop + 0.6, trim)
                lit = LIT.get((key, fl, i))
                sh = shade if lit is None and rnd.random() < 0.4 else None
                gi = rnd.randrange(2)
                window(f, c, zw, w, wh, T, frame, g_lo[gi], g_hi[gi], shade=sh, shade_h=rnd.choice((0.3, 0.45)), lit=lit, mulls=2, rail=0.62)
            # 縁の笠石（柱型の間）
            f.box("coping", b0, b1, -0.42, 0.10, ztop + PAR - 0.15, ztop + PAR + 0.05, trim)
            if winter:
                f.box("snowCop", b0 + 0.02, b1 - 0.02, -0.38, 0.06, ztop + PAR + 0.05, ztop + PAR + 0.15, snow)

    # 見えない裏の 2 面の縁（内側が見える）
    def back_parapet(x0, x1, y0, y1, z):
        for r in ((x0, x1, y0, y0 + 0.4), (x0, x0 + 0.4, y0 + 0.4, y1)):
            box("bpar", *r, z - 0.1, z + PAR - 0.13, brick, parent=P)
            c = (r[0] - 0.05, r[1] + 0.02, r[2] - 0.05, r[3] + 0.02)
            if r[1] - r[0] < 1:
                c = (r[0] - 0.05, r[1] + 0.02, r[2] + 0.02, r[3])
            box("bcop", *c, z + PAR - 0.13, z + PAR + 0.07, trim, parent=P)
            if winter:
                snow_cap("snowBack", P, *c, z + PAR + 0.07, 0.1, snow, inset=0.02, bevel=0.03)
    back_parapet(X0, TX1 - 0.45, Y0, TY1 - 0.45, ZB)
    box("bpar", TX1 + 0.02, X1 - 0.45, Y0, Y0 + 0.4, ZA - 0.1, ZA + PAR - 0.13, brick, parent=P)
    box("bcop", TX1 + 0.02, X1 - 0.45, Y0 - 0.05, Y0 + 0.42, ZA + PAR - 0.13, ZA + PAR + 0.07, trim, parent=P)
    box("bpar", X0, X0 + 0.4, TY1 + 0.02, Y1 - 0.45, ZA - 0.1, ZA + PAR - 0.13, brick, parent=P)
    box("bcop", X0 - 0.05, X0 + 0.42, TY1 + 0.02, Y1 - 0.45, ZA + PAR - 0.13, ZA + PAR + 0.07, trim, parent=P)

    # 1 階: 淡い石張りと広い窓。上に石の帯
    for key, f, a0, a1 in (("y", fy, X0, X1), ("x", fx, Y0, Y1 - T)):
        full1 = Y1 if key == "x" else X1
        bays = bays_of(a0, full1, 3)
        edges = [a0] + [e for b in bays for e in b] + [a1]
        for i in range(0, len(edges), 2):
            f.box("gpier", edges[i], edges[i + 1], -T, 0.12, 0.6, Z2 - 0.5, base)
        for i, (b0, b1) in enumerate(bays):
            if key == "y" and i == 1:
                continue
            f.box("gsill", b0, b1, -T, 0.05, 0.6, 1.15, base)
            window(f, (b0 + b1) / 2, 1.15, b1 - b0, Z2 - 0.5 - 1.15, T, iron, g_lo[i % 2], g_hi[i % 2],
                   lit="warm" if key == "y" else "warm_dim", mulls=2, rail=0.72)
    box("gband", X0 - 0.02, X1 + 0.30, Y0 - 0.02, Y1 + 0.30, Z2 - 0.5, Z2 + 0.02, trim, parent=P)

    # 玄関（+y の中央の柱間）: 2 階まで届く石の門・ガラスの戸・鉄の庇
    b0, b1 = bays_of(X0, X1, 3)[1]
    c = (b0 + b1) / 2
    for s in (-1, 1):
        u = sorted((c + s * 1.45, c + s * 2.35))
        fy.box("portal", *u, 0.10, 0.62, 0.02, 5.9, trim)
        u = sorted((c + s * 1.55, c + s * 2.2))
        fy.box("portalcap", *u, 0.10, 0.55, 5.9, 6.25, trim)
    fy.box("portaltop", c - 1.45, c + 1.45, 0.10, 0.52, 4.0, 5.55, trim)
    fy.box("name", c - 1.15, c + 1.15, 0.50, 0.56, 4.55, 5.1, brass)
    fy.box("doorback", b0, b1, -T, -T + 0.05, 0.3, Z2 - 0.5, dark)
    for s in (-1, 1):
        u = sorted((c + s * 0.09, c + s * 1.3))
        fy.box("doorglass", *u, -T, -T + 0.09, 0.62, 2.85, light_mat(g_lo[1], "entrance"))
        fy.box("fanlight", *u, -T, -T + 0.08, 3.05, 3.85, light_mat(g_lo[1], "entrance"))
    fy.box("canopy", c - 1.75, c + 1.75, 0.15, 1.75, 3.15, 3.42, iron)
    fy.box("canopyedge", c - 1.8, c + 1.8, 1.75, 1.83, 3.10, 3.50, brass)
    fy.box("step", c - 2.5, c + 2.5, 0.32, 1.3, 0, 0.3, base)
    if winter:
        fy.box("snowCanopy", c - 1.7, c + 1.7, 0.64, 1.72, 3.42, 3.56, snow)

    # テラス: 明かり取り・塔への戸・鉢・室外機
    sx0, sx1, sy0, sy1 = -5.2, -0.4, 2.9, 5.1
    box("skybase", sx0, sx1, sy0, sy1, ZA, ZA + 0.5, trim, parent=P)
    prism("skylight", sx0 + 0.15, sx1 - 0.15, sy0 + 0.12, sy1 - 0.12, ZA + 0.5, ZA + 1.4, g_hi[1], P)
    ym, hy = (sy0 + sy1) / 2, (sy1 - sy0) / 2 - 0.12
    for k in range(5):
        x = sx0 + 0.25 + k * (sx1 - sx0 - 0.5) / 4
        for s in (1, -1):
            strut("skybar", P, (x, ym + s * hy, ZA + 0.5), (x, ym + s * 0.09, ZA + 1.32), (1, 0, 0), 0.14, (0, s * 0.9, hy), 0.05, frame)
    for x, y in POTS:
        box("pot", x - 0.55, x + 0.55, y - 0.55, y + 0.55, ZA, ZA + 0.6, clay, parent=P)
        revolve("bush", P, x, y, ((0.5, ZA + 0.55), (0.72, ZA + 0.95), (0.55, ZA + 1.4), (0.0, ZA + 1.6)), leaf, n=10)
        if winter:
            revolve("snowBush", P, x, y, ((0.66, ZA + 1.12), (0.6, ZA + 1.42), (0.0, ZA + 1.72)), snow, n=10)
    for u in UNITS:
        roof_unit(P, *u, ZA + 0.06, mech, dark, flat)

    # 塔の屋上: 階段の小屋・れんがの煙突・木の水槽（鉄の脚・たが・浅い円錐のふた）
    zb = ZB + 0.06
    box("hut", -0.6, 1.7, -6.6, -4.2, zb, zb + 2.1, brick, parent=P)
    box("hutcap", -0.75, 1.85, -6.75, -4.05, zb + 2.1, zb + 2.3, trim, parent=P)
    box("hutdoor", 0.1, 1.0, -4.22, -4.13, zb, zb + 1.7, dark, parent=P)
    tx, ty, tr = TANK
    for sx in (-1, 1):
        for sy in (-1, 1):
            box("leg", tx + sx * 1.0 - 0.13, tx + sx * 1.0 + 0.13, ty + sy * 1.0 - 0.13, ty + sy * 1.0 + 0.13, zb, zb + 1.1, iron, parent=P)
    box("tankbed", tx - 1.35, tx + 1.35, ty - 1.35, ty + 1.35, zb + 1.05, zb + 1.25, iron, parent=P)
    flat.append(cyl("tank", tx, ty, zb + 2.4, tr, 2.3, "z", wood, verts=32, parent=P))
    for z in (1.5, 2.3, 3.1):
        flat.append(cyl("hoop", tx, ty, zb + z, tr + 0.05, 0.16, "z", hoop, verts=32, parent=P))
    revolve("lid", P, tx, ty, ((tr + 0.2, zb + 3.5), (tr + 0.2, zb + 3.6), (0.0, zb + 4.5)), lid, n=24)
    flat_shade_caps(flat)

    if winter:
        fans = []
        drift = snow_mat(P, "snow_roof", drift=True)
        box("snowTerrace", X0 + 0.38, X1 - T, TY1 + 0.02, Y1 - T, ZA, ZA + 0.26, drift, parent=P)
        box("snowTerrace2", TX1 + 0.02, X1 - T, Y0 + 0.38, TY1 + 0.02, ZA, ZA + 0.26, drift, parent=P)
        box("snowTroof", X0 + 0.38, TX1 - T, Y0 + 0.38, TY1 - T, ZB, ZB + 0.28, drift, parent=P)
        snow_cap("snowB1", P, TX1 + 0.3, X1 - 0.5, Y0 - 0.05, Y0 + 0.42, ZA + PAR + 0.07, 0.1, snow, inset=0.02, bevel=0.03)
        snow_cap("snowB2", P, X0 - 0.05, X0 + 0.42, TY1 + 0.3, Y1 - 0.5, ZA + PAR + 0.07, 0.1, snow, inset=0.02, bevel=0.03)
        snow_cap("snowHut", P, -0.75, 1.85, -6.75, -4.05, zb + 2.3, 0.16, snow)
        revolve("snowLid", P, tx, ty, ((tr + 0.16, zb + 3.62), (tr + 0.1, zb + 3.78), (0.0, zb + 4.63)), snow, n=24)
        prism("snowSky", sx0 + 0.2, sx1 - 0.2, sy0 + 0.25, sy1 - 0.25, ZA + 0.72, ZA + 1.55, snow, P)
        for x, y in UNITS:
            snow_cap("snowUnit", P, x - 0.5, x + 0.5, y - 0.4, y + 0.4, ZA + 0.81, 0.1, snow)
            fans.append(cyl("snowFan", x, y, ZA + 0.925, 0.27, 0.03, "z", dark, verts=16, parent=P))
        flat_shade_caps(fans)
    return turns.turn(P, n)
