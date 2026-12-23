"""タイル張りの集合住宅（pak256_apartment_tile）: 階段室の塔と開放廊下の棟。Blender モデル。MIT License。

tools/blender/run.py が読む（docs/blender-art.md の「モデルの決まり」）。変種は summer と winter（屋上などに雪）。
今の集合住宅（apartment.py。白い板状の棟・+y のバルコニー・灰色の屋上）と、輪郭と屋上で見分ける:
- 板状の棟 21×10m、5 階建て 15m。壁は茶のタイル。+y は開放廊下（奥へ 1.5m。茶の腰壁の帯、奥は明るい壁に住戸の戸と窓）。
- +y へ 3.6m 張り出した明るい色の階段室の塔（4.6m 幅、高さ 18.6m）。縦長のガラスの帯、足元が玄関、上に円筒の水槽。
- +x の妻は、張り出したバルコニーの列 1 つと、小さい窓の列 1 つ。
- 屋上は緑の防水の面に、物干し場（すのこの床・焦げ茶の柵・竿 2 本の洗濯物。冬は取り込む）、採光窓 2 つ、室外機。
足元の敷地は ground.py。
"""
import bpy

from common import box, cyl
from parts import bmat, flat_shade_caps, light_inside, prism, shrub, slab, snow_cap, snow_mat, wbox
from parts_apartment_2 import balcony_x, materials, snowy_leaves, tree, window
from parts_town_a import glass_doors
from parts_town_b import parapet_ring, roof_unit, wall_pipe

CELL = 256
ORIGIN_Y = 192
VARIANTS = ("summer", "winter")

X0, X1, Y0, Y1 = -10.5, 10.5, -7.0, 3.0    # 棟
FL, NF = 3.0, 5
H = FL * NF                                 # 屋上の面
PAR = 0.6
CD = 1.5                                    # 開放廊下の奥行き
TX0, TX1, TY1, TH = 1.2, 5.8, 6.6, 18.0     # 階段室の塔（y は棟の前の面から TY1 まで）
TC = (TX0 + TX1) / 2
UNITS = (-8.4, -4.2, 0.0, 4.2, 8.4)         # 住戸の中心（+y）
BAL = (-5.6, -1.6)                          # +x のバルコニーの範囲（y）
YARD = (-9.3, -3.1, -5.3, 0.7)               # 物干し場（x0, x1, y0, y1）
GATE = (-5.6, -4.2)                         # 柵の +y の出入口（x）
# 竿ごとの (y, ((洗濯物の x の中心, 幅, 丈, 色), ...))。1px は約 0.2m なので、幅も丈も 0.7m 以上にする
LINES = ((-3.9, ((-7.8, 1.6, 1.3, 2), (-6.4, 0.8, 0.95, 1), (-4.9, 1.7, 1.35, 0))),
         (-1.5, ((-7.6, 1.7, 1.3, 0), (-6.1, 0.8, 1.05, 3), (-4.9, 0.9, 0.9, 2))))
LINE_X = (-8.8, -3.7)                       # 竿の両端の柱（x）
LINE_Z = 2.05                               # 竿の高さ（屋上の面から）
SKY = ((0.3, -4.6), (3.1, -4.6))            # 採光窓の中心
SKW, SKD, SKZ, SKR = 2.0, 1.9, 0.45, 0.6    # 採光窓の幅（x）・奥行き（y）・立ち上がり・屋根の高さ
AC = ((6.2, -4.6), (7.7, -4.6), (6.2, -2.6), (7.7, -2.6))
# 夜に点く窓 {(面, 階, 住戸か列): 灯り}。+x の列は 0 = バルコニーの掃き出し窓、1 = 小さい窓
LIT = {("+y", 1, 0): "warm", ("+y", 2, 1): "warm", ("+y", 4, 0): "warm_dim", ("+y", 3, 4): "warm",
       ("+x", 1, 0): "warm", ("+x", 4, 0): "warm", ("+x", 2, 1): "warm_dim"}
LIT_STAIR = (1, 3)                          # 塔のガラスの帯の、灯る段


def build(variant):
    P = bpy.data.objects.new("apartment_tile", None)
    bpy.context.scene.collection.objects.link(P)
    m = materials(P, "aa")
    tile = bmat("aa_tile", (0.27, 0.145, 0.085), P, rough=0.75, spec=0.25, noise=(1.1, 0.07), streak=(1.2, 0.08, True),
                grime=(0.15, 0.4, 1.4))
    band = bmat("aa_band", (0.16, 0.085, 0.05), P, rough=0.8, noise=(1.1, 0.06))
    pale = bmat("aa_pale", (0.76, 0.70, 0.57), P, rough=0.9, spec=0.15, noise=(2.0, 0.04), streak=(1.3, 0.07, True),
                grime=(0.12, 0.4, 1.4))
    cap = bmat("aa_cap", (0.60, 0.57, 0.50), P, rough=0.5, noise=(2, 0.05))
    roofm = bmat("aa_roof", (0.125, 0.215, 0.165), P, rough=0.85, noise=(0.8, 0.08), noise2=(0.35, 0.09, 0.44, 0.56))
    doors = (bmat("aa_door0", (0.05, 0.17, 0.19), P, rough=0.5), bmat("aa_door1", (0.05, 0.17, 0.19), P, rough=0.5))
    steel = bmat("aa_steel", (0.62, 0.65, 0.66), P, rough=0.45, metal=0.2, noise=(2, 0.04))
    yb = Y1 - CD

    # ---------- 棟 ----------
    box("plinth", X0 - 0.04, X1 + 0.04, Y0 - 0.04, Y1 + 0.04, 0, 0.35, m["conc"], parent=P)
    box("core", X0, X1, Y0, yb - 0.1, 0.3, H, tile, parent=P)
    box("back", X0 + 0.3, X1 - 0.3, yb - 0.12, yb, 0.36, H - 0.3, pale, parent=P)   # 廊下の奥の明るい壁
    for ex0, ex1 in ((X0, X0 + 0.35), (X1 - 0.35, X1)):
        box("bend", ex0, ex1, yb - 0.1, Y1, 0.3, H, tile, parent=P)
    for f in range(NF):
        zf = FL * f + (0.36 if f == 0 else 0.0)
        if f:
            box("slab", X0 + 0.35, X1 - 0.35, yb, Y1 - 0.03, zf - 0.25, zf, pale, parent=P)
        top = FL * f + 1.1
        box("para", X0 + 0.35, X1 - 0.35, Y1 - 0.15, Y1 - 0.012, zf - (0.25 if f else 0.02), top, tile, parent=P)
        box("rail", X0 + 0.35, X1 - 0.35, Y1 - 0.2, Y1 + 0.05, top, top + 0.14, cap, parent=P)
        for i, a in enumerate(UNITS):
            if TX0 - 0.6 < a < TX1:
                continue
            wbox(P, "+y", yb, a - 1.55, a - 0.45, -0.02, 0.05, zf, zf + 2.25, m["trim"], name="dframe")
            wbox(P, "+y", yb, a - 1.43, a - 0.57, -0.02, 0.08, zf, zf + 2.12, doors[i % 2], name="door")
            window(P, m, "+y", yb, a + 0.85, zf + 0.6, 1.7, 1.5, 100 + 10 * f + i, LIT.get(("+y", f, i)))
    box("lintel", X0 + 0.35, X1 - 0.35, yb, Y1 - 0.012, H - 0.35, H, tile, parent=P)

    # +x の妻: バルコニーの列と小さい窓の列、階の境の目地
    for f in range(NF):
        zf = FL * f
        if f:
            wbox(P, "+x", X1, Y0 + 0.03, Y1 - 0.03, -0.02, 0.03, zf - 0.22, zf - 0.02, band, name="joint")
            balcony_x(P, X1, *BAL, 1.45, zf + 0.02, pale, pale, cap)
        window(P, m, "+x", X1, sum(BAL) / 2, zf + (0.2 if f else 0.75), 2.4, 2.1 if f else 1.6, 200 + f,
               LIT.get(("+x", f, 0)), 0.1 if f else 0.0)
        window(P, m, "+x", X1, 0.9, zf + 0.95, 1.4, 1.5, 220 + f, LIT.get(("+x", f, 1)))
    wall_pipe(P, "+x", X1, Y0 + 0.4, 0.35, H - 0.1, cap)

    # 屋上
    caps = parapet_ring(P, X0, X1, Y0, Y1, H, H + PAR, 0.28, 0.02, tile, cap, cap_h=0.12)
    zr = H + 0.08
    box("roofin", X0 + 0.26, X1 - 0.26, Y0 + 0.26, Y1 - 0.26, H - 0.02, zr, roofm, parent=P)
    drying_yard(P, m, zr, variant != "winter")
    for x, y in SKY:
        skylight(P, m, x, y, zr)
    flat = []
    for x, y in AC:
        roof_unit(P, x, y, zr, m["unit"], m["fan"], flat)

    # ---------- 階段室の塔 ----------
    box("tplinth", TX0 - 0.05, TX1 + 0.05, Y1 - 0.1, TY1 + 0.05, 0, 0.33, m["conc"], parent=P)
    box("tower", TX0, TX1, Y1 - 1.0, TY1, 0.3, TH, pale, parent=P)
    tcaps = parapet_ring(P, TX0, TX1, Y1 - 1.0, TY1, TH, TH + 0.55, 0.28, 0.02, pale, cap, cap_h=0.12)
    box("troof", TX0 + 0.26, TX1 - 0.26, Y1 - 0.74, TY1 - 0.26, TH - 0.02, TH + 0.08, roofm, parent=P)
    # 縦長のガラスの帯（茶のタイルの縁）。段ごとに方立で割る
    gw, z0, z1, n = 1.7, 4.0, 16.9, 6
    wbox(P, "+y", TY1, TC - gw / 2 - 0.45, TC + gw / 2 + 0.45, -0.02, 0.06, z0 - 0.4, z1 + 0.4, tile, name="gframe")
    ph = (z1 - z0) / n
    for k in range(n):
        za, zb = z0 + ph * k, z0 + ph * (k + 1)
        before = set(P.children)
        wbox(P, "+y", TY1, TC - gw / 2, TC + gw / 2, -0.02, 0.075, za, za + ph * 0.6, m["g_lo"], name="sg")
        wbox(P, "+y", TY1, TC - gw / 2, TC + gw / 2, -0.02, 0.075, za + ph * 0.6, zb, m["g_hi"], name="sg")
        if k in LIT_STAIR:
            light_inside(P, before, "+y", TC - gw / 2 + 0.26, TC + gw / 2 - 0.26, za + 0.4, zb - 0.4,
                         {m["g_lo"]: "warm_dim", m["g_hi"]: "warm_dim"})
        wbox(P, "+y", TY1, TC - gw / 2, TC + gw / 2, -0.02, 0.12, za - 0.11, za + 0.11, m["trim"], name="smull")
    # 塔の +x の面の小窓（踊り場ごと）
    for k in range(5):
        z = 3.6 + 3.0 * k
        wbox(P, "+x", TX1, 4.75, 5.75, -0.02, 0.07, z - 0.12, z + 1.12, m["trim"], name="lframe")
        wbox(P, "+x", TX1, 4.88, 5.62, -0.02, 0.09, z, z + 1.0, m["g_lo"], name="lglass")
    # 玄関
    before = set(P.children)
    glass_doors(P, "+y", TY1, TC, 1.9, 2.3, m["dark"], m["g_hi"], m["dark"])
    light_inside(P, before, "+y", TC - 0.7, TC + 0.7, 0.3, 1.85, {m["g_hi"]: "warm_dim"})
    wbox(P, "+y", TY1, TC - 1.9, TC + 1.9, -0.02, 1.5, 2.65, 2.95, tile, name="canopy")
    wbox(P, "+y", TY1, TC - 1.93, TC + 1.93, -0.02, 1.53, 2.95, 3.05, cap, name="canopytop")
    for s in (-1.65, 1.65):
        wbox(P, "+y", TY1, TC + s - 0.12, TC + s + 0.12, 1.1, 1.34, 0.0, 2.65, m["trim"], name="post")
    wbox(P, "+y", TY1, TC - 1.5, TC + 1.5, 0.0, 1.45, 0.0, 0.15, m["conc"], name="step")
    # 塔の上の水槽
    ty = (Y1 - 1.0 + TY1) / 2
    box("tankbase", TC - 1.15, TC + 1.15, ty - 1.15, ty + 1.15, TH + 0.06, TH + 0.45, m["conc"], parent=P)
    flat += [cyl("tank", TC, ty, TH + 1.4, 1.1, 1.9, "z", steel, verts=32, parent=P),
             cyl("tankrim", TC, ty, TH + 2.4, 1.17, 0.16, "z", cap, verts=32, parent=P)]
    flat_shade_caps(flat)

    # 前庭の植え込みと木
    for i, x in enumerate((-9.6, -8.3, -7.0, -5.7, -4.4, -3.1, -1.8, -0.5, 7.4, 8.7, 9.9)):
        shrub(P, x, Y1 + 0.75, 0.6, 0.85, m["leaf0"], 80 + i)
    tree(P, m, 9.9, 7.6, 4.6, 1.6, 21)

    if variant == "winter":
        add_snow(P, m, caps, tcaps, zr, ty)
    return P


def drying_yard(P, m, z, laundry):
    """屋上の物干し場: すのこの床、柵（+y に出入口）、竿 2 本。laundry: 洗濯物を掛ける（冬は竿だけ）"""
    x0, x1, y0, y1 = YARD
    deck = bmat("aa_deck", (0.36, 0.27, 0.18), P, rough=0.9, noise=(1.2, 0.08))
    wood = bmat("aa_fence", (0.17, 0.12, 0.085), P, rough=0.85)
    cloth = [bmat(f"aa_cloth{i}", c, P, rough=0.95, spec=0.1) for i, c in enumerate(
        ((0.80, 0.77, 0.69), (0.58, 0.25, 0.19), (0.70, 0.52, 0.27), (0.62, 0.46, 0.42)))]
    box("deck", x0 + 0.1, x1 - 0.1, y0 + 0.1, y1 - 0.1, z - 0.03, z + 0.07, deck, parent=P)
    # 柵: 0.14m の柱と手すりだけ（中の桟まで入れると、1/2 で洗濯物と混ざる）。白い笠木・雪と分かれる濃い色
    runs = (("x", y0, x0, x1), ("x", y1, x0, GATE[0]), ("x", y1, GATE[1], x1), ("y", x0, y0, y1), ("y", x1, y0, y1))
    posts = set()
    for ax, c, a0, a1 in runs:
        n = max(1, round((a1 - a0) / 1.4))
        for i in range(n + 1):
            a = round(a0 + (a1 - a0) * i / n, 3)
            posts.add((a, c) if ax == "x" else (c, a))
        e = 0.09 if ax == "x" else -0.09        # 角は x の向きの手すりを通す
        r = (a0 - e, a1 + e, c - 0.09, c + 0.09) if ax == "x" else (c - 0.09, c + 0.09, a0 - e, a1 + e)
        box("yrail", *r, z + 1.0, z + 1.13, wood, parent=P)
    for x, y in sorted(posts):
        box("ypost", x - 0.07, x + 0.07, y - 0.07, y + 0.07, z - 0.02, z + 1.02, wood, parent=P)
    for y, items in LINES:
        for x in LINE_X:
            box("lpost", x - 0.08, x + 0.08, y - 0.08, y + 0.08, z + 0.04, z + LINE_Z + 0.12, wood, parent=P)
        box("lpole", LINE_X[0], LINE_X[1], y - 0.05, y + 0.05, z + LINE_Z - 0.05, z + LINE_Z + 0.05, wood, parent=P)
        for x, w, h, c in items if laundry else ():
            box("cloth", x - w / 2, x + w / 2, y - 0.08, y + 0.08, z + LINE_Z + 0.08 - h, z + LINE_Z + 0.08, cloth[c], parent=P)


def skylight(P, m, x, y, z):
    """屋上の採光窓: 立ち上がりの上に、切妻のガラス（棟は x の向き、片側 2 枚）"""
    glass = bmat("aa_skyglass", (0.30, 0.36, 0.35), P, rough=0.2)
    x0, x1, y0, y1 = x - SKW / 2, x + SKW / 2, y - SKD / 2, y + SKD / 2
    z0, z1 = z + SKZ, z + SKZ + SKR
    box("skycurb", x0 - 0.06, x1 + 0.06, y0 - 0.06, y1 + 0.06, z - 0.02, z0, m["unit"], parent=P)
    prism("skyframe", x0, x1, y0, y1, z0, z1, m["trim"], P)
    pw = SKW / 2
    d = 0.12 * SKR / (SKD / 2)      # 縁を 0.12m 残すための、斜面の高さの差
    for i in range(2):
        a0, a1 = x0 + pw * i + 0.09, x0 + pw * (i + 1) - 0.09
        slab("skyglass", a0, a1, y0 + 0.12, y - 0.12, z0 + d, z1 - d, 0.06, glass, P)
        slab("skyglass", a0, a1, y + 0.12, y1 - 0.12, z1 - d, z0 + d, 0.06, glass, P)


def add_snow(P, m, caps, tcaps, zr, ty):
    snow, drift = snow_mat(P), snow_mat(P, "snow_roof", drift=True)
    box("snowRoof", X0 + 0.24, X1 - 0.24, Y0 + 0.24, Y1 - 0.24, zr - 0.02, zr + 0.22, drift, parent=P)
    box("snowT", TX0 + 0.24, TX1 - 0.24, Y1 - 0.76, TY1 - 0.24, TH, TH + 0.3, drift, parent=P)
    for cs, z in ((caps, H + PAR), (tcaps, TH + 0.55)):
        for c in cs:
            snow_cap("snowPar", P, *c, z, 0.10, snow, inset=0.02, bevel=0.03)
    for x, y in SKY:        # 採光窓の雪は、下の縁にガラスをのぞかせる
        z0, z1 = zr + SKZ, zr + SKZ + SKR
        slab("snowSky", x - SKW / 2 + 0.04, x + SKW / 2 - 0.04, y - SKD / 2 + 0.3, y, z0 + 0.36, z1 + 0.17, 0.14, snow, P)
        slab("snowSky", x - SKW / 2 + 0.055, x + SKW / 2 - 0.055, y, y + SKD / 2 - 0.3, z1 + 0.17, z0 + 0.36, 0.14, snow, P)
    for x, y in AC:
        snow_cap("snowUnit", P, x - 0.5, x + 0.5, y - 0.4, y + 0.4, zr + 0.79, 0.12, snow)
    o = cyl("snowTank", TC, ty, TH + 2.56, 1.08, 0.18, "z", snow, verts=32, parent=P)
    flat_shade_caps([o])
    snow_cap("snowCanopy", P, TC - 1.93, TC + 1.93, TY1 + 0.03, TY1 + 1.53, 3.05, 0.13, snow, inset=0.04)
    snowy_leaves(P, m)
