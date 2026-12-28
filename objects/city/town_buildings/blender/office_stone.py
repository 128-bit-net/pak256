"""石造りのオフィス（pak256_office_stone）: 石張り、銅の腰折れ屋根と角のドーム。Blender モデル。MIT License。

tools/blender/run.py が読む（docs/blender-art.md の「モデルの決まり」）。変種は summer（夏）と winter（冬。屋根に雪）。動く部品は無い。
- 幅 17m（x）× 奥行き 14m（y）、7 階建て（1 階・2〜6 階・腰折れ屋根の中の 7 階）。軒 21.2m、屋根の上 24.2m、角のドームの先 28.4m。
- 手前の角（+x・+y）は半径 2.9m の丸い塔で、上に緑青の銅のドーム。屋根は緑青の銅の腰折れ屋根に、屋根窓が並ぶ。
- 壁は明るい石。1 階は目地の深い石積みとアーチの窓、2〜5 階は柱型、6 階の下に帯、軒に歯形の飾りの付いた深い蛇腹。
- 冬は、屋根の平らな所・斜面の上の方・ドームの上・蛇腹・屋根窓・煙突に雪。壁と窓は夏と同じ。
- 配置 1〜3 は、配置 0 で見えない裏（-y）と左の横（-x）のうち、画面に見える面だけを back_face で作って回す。
  -y = 馬車の通るアーチの通用門（奥に灯り）・勝手口・中庭の壁のような白い釉薬れんがの帯に小窓と配管、-x = 階段室の高いアーチの明かり取り・横の入口・銅の縦樋。
  蛇腹・屋根の筋・屋根窓も、見える裏の面へ回す。
"""
import math
import random

import turns
from common import cyl, light_mat, mat
from office_brick import BackFlat, fill
from parts import bmat, flat_shade_caps, prism, snow_cap, snow_mat
from parts_office_2 import Arc, Flat, box, new_parent, rect_stack, revolve, ribbon, strut, window
from parts_town_c import column, gable_y

CELL = 256
ORIGIN_Y = 192
VARIANTS = turns.variants(("summer", "winter"))   # <季節>_<配置の番号>。使うのは 0〜3（render_buildings.py の FOUR）

X0, X1, Y0, Y1 = -8.5, 8.5, -7.0, 7.0
T = 0.34                            # 窓の引っ込み（壁の石の厚さ）
BASE = 0.9                          # 基壇の上端
Z2, FL = 5.2, 3.05                  # 2 階の床・階高
ZTOP = Z2 + 5 * FL                  # 壁の上端（蛇腹の下）
ZE = ZTOP + 0.75                    # 蛇腹の上端（屋根の下端）
ZR = ZE + 3.0                       # 屋根の平らな所
TX, TY, TR = 6.2, 4.7, 2.9          # 角の塔の中心・半径
BY = [X0 + 0.45 + 2.5 * (i + 0.5) for i in range(5)]    # +y の柱間
BX = [Y0 + 0.35 + 2.4 * (i + 0.5) for i in range(4)]    # +x の柱間
BT = [0.0, TR * math.pi / 4, TR * math.pi / 2]          # 塔の柱間（弧の長さ）
DOOR = 2                            # 玄関の柱間（+y の中央）
WW, WH, SILL = 1.4, 1.95, 0.6       # 窓の幅・高さ・床からの高さ
SLOPE = (0.35, 1.75)                # 腰折れ屋根の、壁の面からの引っ込み（下・上）
# 夜に点く窓 {(面, 階, 柱間): 灯り}。階は 1 = 2 階。借り手の区画でまとまって点く。白い灯りは、暗いガラスでは昼に打ち消しきれず青黒くなるので使わない
LIT = {("y", 4, 0): "warm", ("y", 4, 1): "warm", ("y", 4, 2): "warm",
       ("y", 2, 3): "warm", ("y", 2, 4): "warm",
       ("y", 1, 0): "warm_dim", ("y", 1, 1): "warm_dim",
       ("t", 5, 0): "warm", ("t", 5, 1): "warm", ("t", 5, 2): "warm",
       ("x", 3, 1): "warm", ("x", 3, 2): "warm", ("x", 3, 3): "warm",
       ("x", 1, 0): "warm_dim", ("x", 1, 1): "warm_dim"}
LIT_DORMER = {("y", 3), ("x", 1), ("-y", 1), ("-y", 4), ("-x", 2)}
# 裏（-y）と左の横（-x）の窓の列と、点く窓 (面, 階, 列)。配置 1〜3 だけ
BACK = {"-y": (-6.9, -4.6, 2.7, 5.0, 7.2), "-x": (-5.5, -3.1, 3.1, 5.5)}
LIT_BACK = {("-y", 1, 0): "warm_dim", ("-y", 2, 2): "warm", ("-y", 2, 3): "warm", ("-y", 3, 0): "warm", ("-y", 3, 1): "warm", ("-y", 4, 4): "warm",
            ("-y", 5, 2): "warm", ("-y", 5, 3): "warm",
            ("-x", 1, 2): "warm_dim", ("-x", 2, 0): "warm", ("-x", 2, 1): "warm", ("-x", 4, 2): "warm", ("-x", 4, 3): "warm", ("-x", 5, 0): "warm"}


def inset(k, z):
    return (X0 + k, X1 - k, Y0 + k, Y1 - k, z)


def build(variant):
    variant, n = turns.split(variant)
    P = new_parent("office_stone")
    stone = bmat("a_stone", (0.63, 0.575, 0.465), P, rough=0.9, spec=0.15, noise=(1.2, 0.05), streak=(1.1, 0.12, True))
    span = bmat("a_span", (0.53, 0.48, 0.385), P, rough=0.9, spec=0.15, noise=(1.2, 0.05), streak=(1.1, 0.12, True))
    trim = bmat("a_trim", (0.70, 0.65, 0.54), P, rough=0.8, spec=0.2, noise=(1.5, 0.04), streak=(0.9, 0.15, True))
    rust = bmat("a_rust", (0.50, 0.455, 0.37), P, rough=0.9, spec=0.15, noise=(1.0, 0.07), grime=(0.2, 0.8, 2.4))
    joint = bmat("a_joint", (0.24, 0.215, 0.175), P, rough=0.95)
    plinth = bmat("a_plinth", (0.25, 0.245, 0.23), P, rough=0.8, noise=(2.0, 0.08))
    copper = bmat("a_copper", (0.165, 0.35, 0.275), P, rough=0.65, spec=0.3, noise=(0.9, 0.12), streak=(1.0, 0.22, True))
    rib = bmat("a_rib", (0.25, 0.47, 0.375), P, rough=0.6, spec=0.3)
    deck = bmat("a_deck", (0.40, 0.345, 0.245), P, rough=0.85, noise=(0.7, 0.10))
    frame = bmat("a_frame", (0.10, 0.125, 0.115), P, rough=0.5)
    g_lo = [mat(f"a_glo{i}", c, rough=0.08, spec=0.5) for i, c in enumerate(((0.085, 0.115, 0.145), (0.10, 0.135, 0.17)))]
    g_hi = [mat(f"a_ghi{i}", c, rough=0.08, spec=0.5) for i, c in enumerate(((0.135, 0.18, 0.225), (0.16, 0.21, 0.26)))]
    shade = bmat("a_shade", (0.56, 0.50, 0.37), P, rough=0.9)
    wood = bmat("a_wood", (0.15, 0.07, 0.035), P, rough=0.5)
    brass = mat("a_brass", (0.45, 0.30, 0.09), rough=0.35, metal=0.4)
    dark = mat("a_dark", (0.02, 0.02, 0.022), rough=0.7)
    pot = bmat("a_pot", (0.42, 0.17, 0.09), P, rough=0.8)
    flat = []

    fy, fx, ft = Flat(P, "+y", Y1), Flat(P, "+x", X1), Arc(P, TX, TY, TR)
    q = TR * math.pi / 180          # 塔の 1 度の弧の長さ
    # (名前, 面, 柱間, 端 a0, 端 a1)。+x の面の端は +y の壁の厚さの内側で止める
    faces = (("y", fy, BY, X0, 4.9), ("x", fx, BX, Y0, 3.4), ("t", ft, BT, -44 * q, 134 * q))

    # 芯と基壇
    # 塔の所の角は円筒だけにする（箱の角が塔の丸い面から突き出さないように、2 つの箱に分けて角を空ける）
    # back は裏の 2 面（-x・-y）のはみ出し。1 つの数か、面ごとの組
    def notched(name, o, z0, z1, m, back=0.0):
        bx, by = back if isinstance(back, tuple) else (back, back)
        box(name, X0 - bx, X1 + o, Y0 - by, TY, z0, z1, m, parent=P)
        box(name, X0 - bx, TX, TY, Y1 + o, z0, z1, m, parent=P)
    backs = tuple(side for side in turns.seen(n) if side[0] == "-")      # 画面に見える裏の面（配置 0 では無い）
    cut = tuple(T if side in backs else 0.0 for side in ("-x", "-y"))     # 見える裏の面は、窓の引っ込みの分だけ芯を下げて壁を組む
    notched("core", -T, 0.1, ZTOP + 0.1, joint, tuple(-c for c in cut))
    flat.append(cyl("tcore", TX, TY, ZTOP / 2, TR - T, ZTOP, "z", joint, verts=48, parent=P))
    notched("plinth", 0.16, 0, BASE, plinth, 0.16)
    flat.append(cyl("tplinth", TX, TY, (BASE + 0.02) / 2, TR + 0.18, BASE + 0.02, "z", plinth, verts=48, parent=P))

    rnd = random.Random(1025)
    for key, f, bays, a0, a1 in faces:
        # 1 階: 目地の深い石積み。平らな面はアーチの窓、塔は四角い窓
        gw, zs, gt = (1.7, 3.25, Z2 - 0.55) if key != "t" else (1.45, 4.15, Z2 - 0.55)
        edges = [a0] + [e for b in bays for e in (b - gw / 2, b + gw / 2)] + [a1]
        for i in range(0, len(edges), 2):
            f.box("gjoint", edges[i] + 0.02, edges[i + 1] - 0.02, -T, -0.10, BASE, zs - 0.02, joint)
            nc = 4 if key != "t" else 5
            ch = (zs - BASE) / nc
            for k in range(nc):
                f.box("course", edges[i], edges[i + 1], -T, 0.0, BASE + k * ch + (0.0 if k == 0 else 0.13), BASE + (k + 1) * ch, rust)
        for b0, b1 in zip([a0] + [(b + c) / 2 for b, c in zip(bays, bays[1:])], [(b + c) / 2 for b, c in zip(bays, bays[1:])] + [a1]):
            if key == "t":
                f.box("ghead", b0, b1, -T, 0.0, zs + 0.13, gt, rust)
                f.box("gjoint", b0, b1, -T, -0.10, zs, zs + 0.13, joint)
        if key != "t":
            half = (bays[1] - bays[0]) / 2
            for b in bays:
                f.arch("garch", b, half, gw, zs, gt, -T, 0.0, rust)
                f.box("key", b - 0.2, b + 0.2, -0.1, 0.10, zs + gw / 2 - 0.08, gt, trim)
            f.box("gend", a0, bays[0] - half, -T, 0.0, zs, gt, rust)
            f.box("gend", bays[-1] + half, a1, -T, 0.0, zs, gt, rust)
        for i, b in enumerate(bays):
            if key == "y" and i == DOOR:
                continue
            top = zs + gw / 2 if key != "t" else zs
            window(f, b, BASE + 0.35, gw, top - BASE - 0.35, T, frame, g_lo[i % 2], g_hi[i % 2], rail=0.64, mulls=0,
                   lit="warm_dim" if "+" + key == turns.seen(n)[1] else "warm")
            f.box("gsill", b - gw / 2, b + gw / 2, -T, 0.08, BASE, BASE + 0.35, trim)

        # 2〜6 階: 柱型（全高）と腰壁
        edges = [a0] + [e for b in bays for e in (b - WW / 2, b + WW / 2)] + [a1]
        for i in range(0, len(edges), 2):
            f.box("pier", edges[i], edges[i + 1], -T, 0.0, Z2 - 0.1, ZTOP, stone)
        zband = Z2 + 4 * FL
        for c in [(b + c) / 2 for b, c in zip(bays, bays[1:])] + ([X0 + 0.45] if key == "y" else [Y0 + 0.4] if key == "x" else []):
            hw = 0.33
            f.box("pil", c - hw, c + hw, -0.05, 0.16, Z2 + 0.02, zband - 0.12, trim)
            f.box("pilbase", c - hw - 0.1, c + hw + 0.1, -0.05, 0.22, Z2 + 0.01, Z2 + 0.4, trim)
            f.box("pilcap", c - hw - 0.1, c + hw + 0.1, -0.05, 0.24, zband - 0.5, zband - 0.11, trim)
        for i, b in enumerate(bays):
            for fl in range(1, 6):
                zf = Z2 + (fl - 1) * FL
                zw = zf + SILL
                zn = ZTOP if fl == 5 else zf + FL + SILL
                if fl == 1:
                    f.box("span", b - WW / 2, b + WW / 2, -T, -0.07, Z2 - 0.1, zw, span)
                f.box("span", b - WW / 2, b + WW / 2, -T, -0.07, zw + WH, zn, span)
                f.box("sill", b - WW / 2 - 0.1, b + WW / 2 + 0.1, -T, 0.12, zw - 0.17, zw + 0.01, trim)
                lit = LIT.get((key, fl, i))
                sh = shade if lit is None and rnd.random() < 0.42 else None
                gi = rnd.randrange(2)
                window(f, b, zw, WW, WH, T, frame, g_lo[gi], g_hi[gi], shade=sh, shade_h=rnd.choice((0.28, 0.42, 0.55)), lit=lit,
                       mulls=0 if lit else 1)      # 幅の狭い窓は、桟が光る面を 2 本の線に割る

    # 帯: 1 階の上・6 階の下・蛇腹（3 段）と歯形の飾り。塔の輪は 0.015m ずらして、上の面を重ねない
    def band(name, z0, z1, o, m=trim):
        notched(name, o, z0, z1, m, tuple(o if side in backs else 0.02 for side in ("-x", "-y")))
        flat.append(cyl(name + "T", TX, TY, (z0 + z1) / 2, TR + o + 0.02, z1 - z0 + 0.03, "z", m, verts=48, parent=P))
    band("string1", Z2 - 0.55, Z2, 0.26)
    band("string2", zband - 0.1, zband + 0.2, 0.22)
    band("cor1", ZTOP - 0.12, ZTOP + 0.15, 0.2)
    band("cor2", ZTOP + 0.15, ZTOP + 0.45, 0.26, span)
    band("cor3", ZTOP + 0.45, ZE, 0.75)
    for f, a, a1 in ((fy, X0 + 0.2, 4.0), (fx, Y0 + 0.2, 2.6), (ft, -36 * q, 128 * q)):
        while a + 0.42 < a1:
            f.box("dentil", a, a + 0.42, 0.1, 0.62, ZTOP + 0.16, ZTOP + 0.47, trim)
            a += 0.86

    for side in backs:
        back_face(P, side, cut[1], dict(stone=stone, span=span, trim=trim, rust=rust, joint=joint, frame=frame, lo=g_lo, hi=g_hi, shade=shade, wood=wood, dark=dark,
                                   copper=rib), snow_mat(P) if variant == "winter" else None)

    # 玄関: 両脇の丸い柱・梁・上の石の手すり。木の戸の上に半円の明かり取り
    ea = BY[DOOR]
    fy.box("doorglass", ea - 0.85, ea + 0.85, -T - 0.05, -T + 0.04, 3.05, 4.1, light_mat(g_lo[1], "entrance"))
    fy.box("door", ea - 0.85, ea + 0.85, -T - 0.05, -T + 0.06, 0.3, 2.95, wood)
    fy.box("doorhead", ea - 0.85, ea + 0.85, -T, -T + 0.14, 2.92, 3.07, trim)
    for s in (-0.42, 0.42):
        fy.box("doorpane", ea + s - 0.24, ea + s + 0.24, -T, -T + 0.08, 1.4, 2.7, light_mat(g_lo[1], "entrance"))
    fy.box("doormeet", ea - 0.05, ea + 0.05, -T, -T + 0.10, 0.4, 2.92, dark)
    py = Y1 + 1.35
    for s in (-1.55, 1.55):
        flat.append(column(P, ea + s, py - 0.42, 0.45, 4.15, 0.3, trim, trim))
    box("porch", ea - 2.1, ea + 2.1, Y1 + 0.03, py, 4.15, 4.75, trim, parent=P)
    box("porchcap", ea - 2.25, ea + 2.25, Y1 + 0.03, py + 0.15, 4.75, 4.97, trim, parent=P)
    box("nameplate", ea - 1.3, ea + 1.3, py, py + 0.05, 4.27, 4.63, brass, parent=P)
    for u0, u1, v0, v1 in ((ea - 2.1, ea + 2.1, py - 0.22, py), (ea - 2.1, ea - 1.88, Y1 + 0.3, py - 0.22), (ea + 1.88, ea + 2.1, Y1 + 0.3, py - 0.22)):
        box("balcony", u0, u1, v0, v1, 4.97, 5.65, stone, parent=P)
    box("step1", ea - 2.3, ea + 2.3, Y1 + 0.17, py + 0.1, 0, 0.45, rust, parent=P)
    box("step2", ea - 2.45, ea + 2.45, Y1 + 0.17, py + 0.55, 0, 0.23, rust, parent=P)

    # 腰折れ屋根（緑青の銅。縦の筋）と、上の平らな所
    k0, k1 = SLOPE
    rect_stack("mansard", P, (inset(k0, ZE - 0.05), inset(k1, ZR)), copper)
    rise = ZR - ZE
    for i in range(12):
        a = X0 + 1.95 + i * 1.25
        if a < X1 - 2:
            strut("rib", P, (a, Y1 - k0, ZE), (a, Y1 - k1, ZR), (1, 0, 0), 0.16, (0, rise, k1 - k0), 0.09, rib)
        a = Y0 + 1.95 + i * 1.2
        if a < Y1 - 2:
            strut("rib", P, (X1 - k0, a, ZE), (X1 - k1, a, ZR), (0, 1, 0), 0.16, (rise, 0, k1 - k0), 0.09, rib)
    for i in range(13):
        a = X0 + 1.95 + i * 1.25
        if "-y" in backs and a < X1 - 1.8:
            strut("rib", P, (a, Y0 + k0, ZE), (a, Y0 + k1, ZR), (1, 0, 0), 0.16, (0, -rise, k1 - k0), 0.09, rib)
        a = Y0 + 1.95 + i * 1.2
        if "-x" in backs and a < Y1 - 1.8:
            strut("rib", P, (X0 + k0, a, ZE), (X0 + k1, a, ZR), (0, 1, 0), 0.16, (-rise, 0, k1 - k0), 0.09, rib)
    kx0, kx1, ky0, ky1, _ = inset(k1, 0)
    curbs = ((kx0 - .12, kx1 + .12, ky0 - .12, ky0 + .25), (kx0 - .12, kx1 + .12, ky1 - .25, ky1 + .12),
             (kx0 - .12, kx0 + .25, ky0 + .25, ky1 - .25), (kx1 - .25, kx1 + .12, ky0 + .25, ky1 - .25))
    for c in curbs:
        box("curb", *c, ZR - 0.12, ZR + 0.3, rib, parent=P)
    box("deck", kx0 + 0.2, kx1 - 0.2, ky0 + 0.2, ky1 - 0.2, ZR - 0.1, ZR + 0.05, deck, parent=P)

    # 屋根窓（7 階）。石の前面・銅の小さな切妻
    dz0, dz1, hw = ZE + 0.35, ZE + 1.95, 0.72
    dormers = [("y", i, b) for i, b in enumerate(BY)] + [("x", i, b) for i, b in enumerate(BX)]
    dormers += [(side, i, b) for side in backs for i, b in enumerate((-6.9, -4.6, -1.0, 2.7, 5.0) if side == "-y" else (-4.3, 0.0, 4.3))]
    for key, i, b in dormers:
        f = {"y": fy, "x": fx, "-y": BackFlat(P, "+y", Y0), "-x": BackFlat(P, "+x", X0)}[key]
        for u0, u1 in ((b - hw, b - 0.45), (b + 0.45, b + hw)):
            f.box("djamb", u0, u1, -1.5, -0.22, ZE - 0.02, dz1, trim)
        f.box("dsill", b - 0.45, b + 0.45, -1.5, -0.22, ZE - 0.02, dz0, trim)
        f.box("dhead", b - 0.45, b + 0.45, -1.5, -0.23, dz1 - 0.12, dz1, trim)
        window(f, b, dz0, 0.9, dz1 - 0.12 - dz0, 0.4, frame, g_lo[0], g_hi[0], lit="warm_dim" if (key, i) in LIT_DORMER else None, mulls=0)
        if key == "y":
            gable_y("dgable", P, b - hw - 0.18, b + hw + 0.18, Y1 - 1.75, Y1 - 0.08, dz1, dz1 + 0.62, rib)
        elif key == "-y":
            gable_y("dgable", P, b - hw - 0.18, b + hw + 0.18, Y0 + 0.08, Y0 + 1.75, dz1, dz1 + 0.62, rib)
        else:
            u0, u1 = (X1 - 1.75, X1 - 0.08) if key == "x" else (X0 + 0.08, X0 + 1.75)
            prism("dgable", u0, u1, b - hw - 0.18, b + hw + 0.18, dz1, dz1 + 0.62, rib, P)

    # 塔の上: 丸い胴（小窓）・蛇腹・ドームと骨・頂きの飾り
    zd = ZE + 1.75
    flat.append(cyl("drum", TX, TY, (ZE + zd) / 2, TR - 0.1, zd - ZE + 0.1, "z", stone, verts=48, parent=P))
    fd = Arc(P, TX, TY, TR - 0.1)
    for deg in range(-60, 160, 35):
        c = math.radians(deg) * fd.R
        fd.box("ocframe", c - 0.5, c + 0.5, -0.05, 0.05, ZE + 0.4, ZE + 1.5, trim)
        fd.box("oculus", c - 0.33, c + 0.33, -0.05, 0.08, ZE + 0.55, ZE + 1.38, g_lo[0])
    flat.append(cyl("drumcap", TX, TY, zd + 0.13, TR + 0.28, 0.3, "z", trim, verts=48, parent=P))
    zd += 0.27
    rd, hd = TR - 0.02, 3.35
    prof = [(rd * math.cos(t) ** 0.9, zd + hd * math.sin(t)) for t in (math.radians(d) for d in range(0, 85, 7))]
    revolve("dome", P, TX, TY, prof + [(0.0, zd + hd)], copper)
    for j in range(12):
        t = math.radians(j * 30 + 15)
        ct, st = math.cos(t), math.sin(t)
        line = []
        for i, (r, z) in enumerate(prof):
            (r0, z0), (r1, z1) = prof[max(0, i - 1)], prof[min(len(prof) - 1, i + 1)]
            line.append(((TX + r * ct, TY + r * st, z), (ct * (z1 - z0), st * (z1 - z0), r0 - r1)))
        ribbon("domerib", P, line, (-st, ct, 0), 0.17, 0.07, rib)
    zt = zd + hd
    flat.append(cyl("lantern", TX, TY, zt + 0.2, 0.55, 0.75, "z", trim, verts=16, parent=P))
    revolve("lanterntop", P, TX, TY, ((0.72, zt + 0.57), (0.5, zt + 0.85), (0.16, zt + 1.05), (0.12, zt + 1.75), (0.0, zt + 1.85)), rib, n=16)

    # 平らな所の物: 石の煙突 2 つ・階段の小屋・明かり取り
    stacks = ((-5.6, -3.2, -4.4, -3.3), (1.4, 3.8, -4.4, -3.3))
    for x0, x1, y0, y1 in stacks:
        box("stack", x0, x1, y0, y1, ZR, ZR + 2.2, stone, parent=P)
        box("stackcap", x0 - 0.15, x1 + 0.15, y0 - 0.15, y1 + 0.15, ZR + 2.2, ZR + 2.45, trim, parent=P)
        for k in range(3):
            flat.append(cyl("pot", x0 + 0.4 + k * 0.8, (y0 + y1) / 2, ZR + 2.75, 0.22, 0.7, "z", pot, verts=12, parent=P))
    box("hut", -2.0, 0.6, -3.6, -1.2, ZR, ZR + 1.9, stone, parent=P)
    box("hutcap", -2.15, 0.75, -3.75, -1.05, ZR + 1.9, ZR + 2.1, rib, parent=P)
    box("hutdoor", -1.2, -0.3, -1.25, -1.15, ZR, ZR + 1.5, dark, parent=P)
    box("skybase", -4.9, -1.1, 1.0, 3.2, ZR, ZR + 0.4, trim, parent=P)
    prism("skylight", -4.75, -1.25, 1.15, 3.05, ZR + 0.4, ZR + 1.15, g_hi[1], P)
    for k in range(4):
        for y, s in ((3.05, 1), (1.15, -1)):
            x = -4.7 + k * 1.13
            strut("skybar", P, (x, y, ZR + 0.4), (x, 2.1 + s * 0.08, ZR + 1.09), (1, 0, 0), 0.13, (0, s * 0.75, 0.95), 0.05, frame)
    flat_shade_caps(flat)

    if variant == "winter":
        add_snow(P, snow_mat(P), snow_mat(P, "snow_roof", drift=True), curbs, stacks, dormers, prof, zt, zd, dz1, hw, ea, py, backs)
    return turns.turn(P, n)


def back_face(P, side, cy, m, snow):
    """配置 1〜3 で見える裏（-y）か左の横（-x）の 1 面の壁。乱数は自分の物を使う（配置 0 の窓の引き順を変えない）"""
    glazed = bmat("a_bglazed", (0.66, 0.69, 0.66), P, rough=0.35, spec=0.4, noise=(1.5, 0.05), streak=(1.0, 0.14, True))      # 白い釉薬れんが
    pipe = bmat("a_bpipe", (0.20, 0.215, 0.205), P, rough=0.6)
    door = bmat("a_bdoor", (0.075, 0.165, 0.13), P, rough=0.6, noise=(2.0, 0.08))
    zinc = bmat("a_bzinc", (0.42, 0.44, 0.43), P, rough=0.5, noise=(3.0, 0.08))
    inside = mat("a_binside", (0.17, 0.13, 0.08), rough=0.9)
    rear = side == "-y"
    f = BackFlat(P, "+y", Y0) if rear else BackFlat(P, "+x", X0)
    a0, a1 = (X0, X1 - T) if rear else (Y0 + cy, Y1 - T)
    rnd = random.Random(1432 + rear)
    zband = Z2 + 4 * FL
    cols = BACK[side]
    S0, S1 = -3.1, 1.1                       # -y の白い帯
    SW, SZ0, SZ1 = 2.2, Z2 + 1.0, zband - 1.75      # -x の階段室の明かり取り（幅・下端・アーチの付け根）

    def put(name, u0, u1, d0, d1, z0, z1, mt, white=False):
        f.box(name, u0, u1, d0, d1, z0, z1, mt)
        if white and snow:
            f.box("snowBack", u0 + 0.04, u1 - 0.04, max(d0, 0) + 0.04, d1 - 0.04, z1, z1 + 0.12, snow)

    # ---- 2〜6 階 ----
    wins = [(i, b, fl, Z2 + (fl - 1) * FL + SILL, WW, WH) for i, b in enumerate(cols) for fl in range(1, 6)]
    if not rear:
        wins.append((9, 0.0, 5, zband + SILL, WW, WH))
    holes = [(b - w / 2, b + w / 2, z, z + h) for _, b, _, z, w, h in wins]
    if rear:
        small = [(b, fl, Z2 + (fl - 1) * FL + 1.15) for b in (-2.3, 0.3) for fl in range(1, 6)]
        holes += [(b - 0.45, b + 0.45, z, z + 1.35) for b, _, z in small]
        fill(f, "bwall", a0, S0, Z2 - 0.1, ZTOP, holes, -T, 0.0, m["stone"])
        fill(f, "bglazed", S0, S1, Z2 - 0.1, ZTOP, holes, -T, 0.0, glazed)
        fill(f, "bwall", S1, a1, Z2 - 0.1, ZTOP, holes, -T, 0.0, m["stone"])
    else:
        holes += [(-SW / 2, SW / 2, SZ0, SZ1), (-SW / 2 - 0.2, SW / 2 + 0.2, SZ1, SZ1 + SW / 2 + 0.2)]
        fill(f, "bwall", a0, a1, Z2 - 0.1, ZTOP, holes, -T, 0.0, m["stone"])
    for i, b, fl, z, w, h in wins:
        lit = LIT_BACK.get((side, fl, i))
        sh = m["shade"] if rnd.random() < 0.42 and lit is None else None
        gi = rnd.randrange(2)
        window(f, b, z, w, h, T, m["frame"], m["lo"][gi], m["hi"][gi], shade=sh, shade_h=rnd.choice((0.28, 0.42, 0.55)), lit=lit, mulls=0 if lit else 1)
        put("bsill", b - w / 2 - 0.12, b + w / 2 + 0.12, -T, 0.14, z - 0.18, z + 0.01, m["trim"])
        put("bhead", b - w / 2 - 0.12, b + w / 2 + 0.12, -0.1, 0.07, z + h, z + h + 0.26, m["trim"])
    # 角の柱型と、蛇腹の歯形
    for u0, u1 in ((a0, a0 + 0.6), (a1 - 0.3, a1 + T)):
        put("bpil", u0, u1, 0.0, 0.14, Z2, zband - 0.1, m["trim"])
        put("bpil", u0, u1, 0.0, 0.14, zband + 0.2, ZTOP - 0.12, m["trim"])
    u = a0 + 0.2
    while u + 0.42 < a1:
        put("bdentil", u, u + 0.42, 0.1, 0.62, ZTOP + 0.16, ZTOP + 0.47, m["trim"])
        u += 0.86

    def doorway(c, w, z1, mt):
        """石の枠の戸口: 戸・点く欄間・小さな庇・石段"""
        for s in (-1, 1):
            v = sorted((c + s * w / 2, c + s * (w / 2 + 0.3)))
            put("bjamb", *v, -T, 0.2, BASE, z1 + 0.8, m["trim"])
        put("bdoor", c - w / 2, c + w / 2, -T, -0.2, BASE, z1, mt)
        put("bmeet", c - 0.05, c + 0.05, -0.2, -0.15, BASE, z1, m["dark"])
        put("bdoorhead", c - w / 2, c + w / 2, -T, -0.08, z1, z1 + 0.14, m["trim"])
        put("btransom", c - w / 2, c + w / 2, -T, -0.18, z1 + 0.14, z1 + 0.8, light_mat(m["lo"][1], "warm"))
        put("bhood", c - w / 2 - 0.55, c + w / 2 + 0.55, 0.0, 0.95, z1 + 0.8, z1 + 1.05, m["trim"], white=True)
        put("bstep", c - w / 2 - 0.3, c + w / 2 + 0.3, 0.16, 0.85, 0.0, BASE, m["rust"])
        put("bstep", c - w / 2 - 0.3, c + w / 2 + 0.3, 0.85, 1.3, 0.0, BASE / 2, m["rust"])

    # ---- 1 階: 目地の深い石積み ----
    gt, zs = Z2 - 0.55, 2.95
    if rear:
        gate, gw, dc, dw, dz, bars = 4.7, 2.9, -0.4, 1.2, 3.0, (-6.9, -4.6, 1.9, 7.35)
        big = [(gate - gw / 2, gate + gw / 2, BASE, zs), (gate - gw / 2 - 0.3, gate + gw / 2 + 0.3, zs, gt)]
    else:
        dc, dw, dz, bars, big = 0.0, 1.7, 3.0, cols, []
    bw = 1.2
    ghole = big + [(dc - dw / 2, dc + dw / 2, BASE, dz + 0.8)] + [(b - bw / 2, b + bw / 2, 1.75, 3.85) for b in bars]
    fill(f, "bjoint", a0, a1, BASE, gt, ghole, -T, -0.10, m["joint"])
    ch = (gt - BASE) / 6
    for k in range(6):
        fill(f, "bcourse", a0, a1, BASE + k * ch + (0.13 if k else 0.0), BASE + (k + 1) * ch, ghole, -0.10, 0.0, m["rust"])
    for k, b in enumerate(bars):
        window(f, b, 1.75, bw, 2.1, T, m["frame"], m["lo"][k % 2], m["hi"][k % 2], lit="warm_dim" if k % 2 else None, mulls=0)
        put("bsill", b - bw / 2 - 0.1, b + bw / 2 + 0.1, -T, 0.1, 1.56, 1.76, m["trim"])
        for v in (0.0,) if k % 2 else (-0.3, 0.0, 0.3):      # 点く窓は格子を 1 本にする（灯りを細い筋に割らない）
            put("bbar", b + v - 0.04, b + v + 0.04, -0.1, -0.02, 1.76, 3.85, m["frame"])
    doorway(dc, dw, dz, door if rear else m["wood"])

    if rear:
        # 馬車の通る通用門: 石のアーチ・奥の灯り・鉄の門扉
        r = gw / 2
        f.arch("bgatearch", gate, r + 0.3, gw, zs, gt, -T, 0.0, m["rust"])
        put("binside", gate - r, gate + r, -T, -T + 0.03, BASE, zs + 0.1, light_mat(inside, "warm"))
        put("binside", gate - r, gate + r, -T, -T + 0.03, zs + 0.1, gt, inside)
        put("bkey", gate - 0.25, gate + 0.25, -0.1, 0.16, zs + r - 0.1, gt + 0.02, m["trim"])
        for s in (-1, 1):
            v = sorted((gate + s * r, gate + s * (r + 0.35)))
            put("bjamb", *v, 0.0, 0.14, BASE, zs, m["trim"])
        for k in range(7):
            v = gate - r + 0.08 + k * (gw - 0.16) / 6
            put("bgatebar", v - 0.06, v + 0.06, -0.2, -0.1, BASE, zs, m["frame"])
        for z in (BASE + 0.05, BASE + 0.85, zs - 0.12):
            put("bgaterail", gate - r, gate + r, -0.22, -0.08, z, z + 0.16, m["frame"])
        put("bramp", gate - r - 0.1, gate + r + 0.1, 0.16, 1.1, 0.0, BASE * 0.66, m["rust"])
        put("bramp", gate - r - 0.1, gate + r + 0.1, 1.1, 2.0, 0.0, BASE * 0.33, m["rust"])
        # 白い帯: 手洗いの小窓と、太い 2 本の配管・階ごとの枝
        for k, (b, fl, z) in enumerate(small):
            g = light_mat(m["lo"][1], "warm") if k in (1, 4, 5, 8) else m["hi"][k % 2]
            put("bglass", b - 0.45, b + 0.45, -T, -T + 0.06, z, z + 1.35, g)
            put("bmull", b - 0.45, b + 0.45, -T, -T + 0.1, z + 0.62, z + 0.72, m["frame"])
            put("bsill", b - 0.52, b + 0.52, -T, 0.1, z - 0.15, z + 0.01, m["trim"])
        for u, zp in ((-1.35, ZTOP - 0.5), (-0.65, zband + 1.2)):
            put("bpipe", u - 0.14, u + 0.14, 0.05, 0.34, Z2, zp, pipe)
        for fl in range(1, 6):
            z = Z2 + (fl - 1) * FL + 0.55
            put("bbranch", -2.6, -1.35, 0.05, 0.26, z, z + 0.2, pipe)
            if fl < 5:
                put("bbranch", -0.65, 0.6, 0.05, 0.26, z + 0.25, z + 0.45, pipe)
            put("bclamp", -1.6, -0.4, 0.0, 0.38, z + 1.5, z + 1.64, zinc)
        # 灰の缶
        for k in range(3):
            cyl("bcan", -3.6 + 0.85 * k, Y0 - 0.75, 0.55, 0.34, 1.1, "z", zinc, verts=14, parent=P)
            cyl("bcanlid", -3.6 + 0.85 * k, Y0 - 0.75, 1.14, 0.39, 0.12, "z", snow or pipe, verts=14, parent=P)
        return

    # 階段室の明かり取り: 3 階分の高さのアーチの窓。石の枠、踊り場ごとの桟
    r = SW / 2
    f.arch("bstairarch", 0.0, r + 0.2, SW, SZ1, SZ1 + r + 0.2, -T, 0.0, m["stone"])
    rows = 6
    h = (SZ1 - SZ0) / rows
    for k in range(rows):
        z = SZ0 + k * h
        g = m["lo"][k % 2]
        for s in (-1, 1):
            v = sorted((s * 0.08, s * (r - 0.1)))
            put("bglass", *v, -T, -T + 0.05, z + 0.1, z + h - 0.1, light_mat(g, "warm" if k in (1, 2, 4) else "warm_dim"))
        put("bstairrail", -r, r, -T, -T + 0.16, z - 0.1, z + 0.1, m["frame"])
    put("bglass", -r, r, -T, -T + 0.05, SZ1, SZ1 + r + 0.05, m["hi"][1])
    put("bstairrail", -r, r, -T, -T + 0.16, SZ1 - 0.1, SZ1 + 0.1, m["frame"])
    put("bstairmull", -0.08, 0.08, -T, -T + 0.14, SZ0, SZ1 + r, m["frame"])
    for s in (-1, 1):
        put("bstairframe", *sorted((s * r, s * (r + 0.35))), -0.05, 0.16, SZ0, SZ1, m["trim"])
        put("bstairframe", *sorted((s * (r - 0.05), s * (r + 0.45))), -0.05, 0.22, SZ1 - 0.05, SZ1 + 0.25, m["trim"])
        put("bstairjamb", *sorted((s * (r - 0.1), s * r)), -T, -T + 0.16, SZ0, SZ1, m["frame"])
    put("bstairsill", -r - 0.5, r + 0.5, -T, 0.3, SZ0 - 0.28, SZ0, m["trim"], white=True)
    put("bkey", -0.24, 0.24, -0.1, 0.2, SZ1 + r - 0.1, SZ1 + r + 0.55, m["trim"])
    # 銅の縦樋（緑青）
    for u in (-1.85 - 0.1, 1.95):
        put("bpipe", u - 0.14, u + 0.14, 0.05, 0.34, 0.5, ZTOP - 0.5, m["copper"])
        put("bhopper", u - 0.32, u + 0.32, 0.0, 0.5, ZTOP - 0.75, ZTOP - 0.2, m["copper"])


def add_snow(P, snow, drift, curbs, stacks, dormers, prof, zt, zd, dz1, hw, ea, py, backs=()):
    k0, k1 = SLOPE
    kx0, kx1, ky0, ky1, _ = inset(k1, 0)
    box("snowDeck", kx0 + 0.22, kx1 - 0.22, ky0 + 0.22, ky1 - 0.22, ZR, ZR + 0.24, drift, parent=P)
    for c in curbs:
        snow_cap("snowCurb", P, *c, ZR + 0.3, 0.1, snow, inset=0.02, bevel=0.03)
    # 斜面は急なので、上の 6 割だけに残る（下は銅の緑が見える）
    zl = ZE + 1.25
    kl = k0 + (k1 - k0) * (zl - ZE) / (ZR - ZE)
    rect_stack("snowSlope", P, (inset(kl - 0.02, zl), inset(kl - 0.17, zl + 0.12), inset(k1 - 0.15, ZR - 0.14)), snow)
    # 蛇腹の上（屋根の裾まで）と、塔の輪・ドームの上の方
    o = 0.75
    box("snowCorY", X0 + 0.1, TX - 2.6, Y1 - k0 - 0.1, Y1 + o - 0.08, ZE - 0.02, ZE + 0.11, snow, bevel=0.04, parent=P)
    box("snowCorX", X1 - k0 - 0.1, X1 + o - 0.08, Y0 + 0.1, TY - 2.6, ZE - 0.02, ZE + 0.11, snow, bevel=0.04, parent=P)
    if "-y" in backs:
        box("snowCorBack", X0 - (o - 0.08 if "-x" in backs else 0.0), X1 + o - 0.08, Y0 - o + 0.08, Y0 + k0 + 0.1, ZE - 0.02, ZE + 0.11, snow, bevel=0.04, parent=P)
    if "-x" in backs:
        box("snowCorBack", X0 - o + 0.08, X0 + k0 + 0.1, Y0 + (k0 + 0.1 if "-y" in backs else 0.0), Y1 + o - 0.08, ZE - 0.02, ZE + 0.11, snow, bevel=0.04, parent=P)
    revolve("snowCorT", P, TX, TY, ((TR + o - 0.06, ZE), (TR + o - 0.1, ZE + 0.13), (TR - 0.2, ZE + 0.14)), snow)
    revolve("snowDrum", P, TX, TY, ((TR + 0.24, zd), (TR + 0.2, zd + 0.12), (TR - 0.3, zd + 0.13)), snow)
    top = [(r + 0.12, z + 0.11) for r, z in prof if z > zd + 1.5]
    revolve("snowDome", P, TX, TY, [(top[0][0] - 0.09, top[0][1] - 0.12)] + top + [(0.0, zt + 0.12)], snow)
    revolve("snowLantern", P, TX, TY, ((0.7, zt + 0.64), (0.52, zt + 0.95), (0.2, zt + 1.12), (0.0, zt + 1.13)), snow, n=16)
    # 屋根窓・ポーチ・煙突・小屋・明かり取り
    h = 0.62
    for key, _, b in dormers:
        w = hw + 0.16
        if key == "y":
            gable_y("snowDormer", P, b - w, b + w, Y1 - 1.7, Y1 - 0.12, dz1 + 0.1, dz1 + h + 0.17, snow)
        elif key == "-y":
            gable_y("snowDormer", P, b - w, b + w, Y0 + 0.12, Y0 + 1.7, dz1 + 0.1, dz1 + h + 0.17, snow)
        else:
            u0, u1 = (X1 - 1.7, X1 - 0.12) if key == "x" else (X0 + 0.12, X0 + 1.7)
            prism("snowDormer", u0, u1, b - w, b + w, dz1 + 0.1, dz1 + h + 0.17, snow, P)
    snow_cap("snowPorch", P, ea - 1.86, ea + 1.86, Y1 + 0.3, py - 0.24, 4.97, 0.2, snow)
    for x0, x1, y0, y1 in stacks:
        snow_cap("snowStack", P, x0 - 0.15, x1 + 0.15, y0 - 0.15, y1 + 0.15, ZR + 2.45, 0.14, snow)
    snow_cap("snowHut", P, -2.15, 0.75, -3.75, -1.05, ZR + 2.1, 0.17, snow)
    prism("snowSky", -4.7, -1.3, 1.25, 2.95, ZR + 0.62, ZR + 1.3, snow, P)
