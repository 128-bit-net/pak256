"""タイル張りの集合住宅（pak256_apartment_tile）: 階段室の塔と開放廊下の棟。Blender モデル。MIT License。

tools/blender/run.py が読む（docs/blender-art.md の「モデルの決まり」）。変種は summer と winter（屋上などに雪）と、
向きの番号を付けた summer_<n>・winter_<n>（n = 0〜7。回し方は turns.py。番号の無い名前は番号 0 と同じ）。
今の集合住宅（apartment.py。白い板状の棟・+y のバルコニー・灰色の屋上）と、輪郭と屋上で見分ける:
- 板状の棟 21×10m、5 階建て 15m。壁は茶のタイル。+y は開放廊下（奥へ 1.5m。茶の腰壁の帯、奥は明るい壁に住戸の戸と窓）。
- +y へ 3.6m 張り出した明るい色の階段室の塔（4.6m 幅、高さ 18.6m）。縦長のガラスの帯、足元が玄関、上に円筒の水槽。
- +x の妻は、張り出したバルコニーの列 1 つと、小さい窓の列 1 つ。
- 屋上は緑の防水の面に、物干し場（すのこの床・焦げ茶の柵・竿 2 本の洗濯物。冬は取り込む）、採光窓 2 つ、室外機。
- 裏（-y）と裏側の妻（-x）は、番号 1〜3 だけに作る（番号 0 では見えない）: バルコニーと窓の列、勝手口、浴室の小窓、縦の管、室外機、計器。
  塔の裏と横にも、踊り場の小窓と、屋上へ出る戸。
- 番号 4〜7 は角の形（L 字。corner_block）: +y は開放廊下、+x と中庭の側はバルコニーの列、端の妻は窓の列。角に、45° の面を持つ階段室の塔。
  階高・屋上の縁の高さ・材質・部品の寸法は番号 0 と同じ。塔だけは低い（番号 4 で、塔の後ろに 2 つの棟のつながる所を見せる）。
  1 階の出入口を 6 つの面に置く（どの番号でも、手前の 2 面に戸が見える）。
足元の敷地は、番号 0 が ground.py、裏と角の形が site_apartment.py。
"""
import math

import bpy

import turns
from common import G, box, cyl
from parts import (_make_consistent, ac_unit, bmat, flat_shade_caps, light_inside, mesh_obj, prism, shrub, slab, snow_cap, snow_mat, wbox)
from parts_apartment_2 import balcony_x, materials, snowy_leaves, tree, window
from parts_corner import outset, place, poly
from parts_house import lit_step
from parts_town_a import glass_doors
from parts_town_b import parapet_ring, roof_unit, wall_pipe

CELL = 256
ORIGIN_Y = 192
VARIANTS = turns.variants(("summer", "winter"))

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

# 裏の面（番号 1〜3）
BACK_BAL = (-8.3, 0.0, 8.3)                 # -y のバルコニーの列（中心の x）
BACK_BAY = (-4.15, 4.15)                    # その間の、窓・管・浴室の小窓の列。1 階は勝手口と室外機
END_COLS, END_MID = (-5.2, -0.4), -2.8      # -x の窓の列と、間の小窓の列（1 階は勝手口）
LIT_BACK = {("-y", 1, 0): "warm", ("-y", 3, 1): "warm_dim", ("-y", 4, 2): "warm", ("bay", 2, 1): "warm",
            ("-x", 2, 0): "warm", ("-x", 3, 1): "warm_dim", ("-x", 1, 1): "warm"}
BAL_CUT = 0.5                               # バルコニーの腰壁に隠れる、掃き出し窓の下の高さ（光らせない）

# 角の形（番号 4〜7。番号 4 の向き。x と y で同じ）
CO, CN, CE = -10.0, 0.5, 7.5                # 妻の面・くぼんだ角（中庭）・道の側の面
CT0, CT1, CTL = 4.4, 9.0, 2.6               # 塔の範囲と、45° に落とした角の辺
CTP = (2 * CT1 - CTL) / math.sqrt(2)        # 塔の 45° の面（升の中心から）
CTH = 16.5                                  # 塔の屋根。屋上の縁からの出は番号 0 の約半分
CUNITS = (-7.7, -3.1, 1.5)                  # +y の住戸の中心
CGAP = (-4.95, -3.25)                       # +y の廊下の 1 階の出入口（腰壁を開ける x の範囲）
CBAL, CMID = (-6.9, 1.2), -2.85             # +x のバルコニーの列（中心の y）と、間の窓の列（1 階は出入口）
CYARD = (-7.65, -3.3)                       # 中庭の側のバルコニーの列（隅で、直角の相手と重ならない位置）
CENDS = {"-y": ((2.3, 5.7), 4.0), "-x": ((1.55, 4.95), 3.25)}   # 妻の窓の列と、1 階の通用口
LIT_CORNER = {("+y", 1, 0): "warm", ("+y", 2, 1): "warm", ("+y", 3, 2): "warm_dim", ("+x", 4, 0): "warm", ("+x", 2, 1): "warm_dim", ("mid", 1): "warm",
              ("-y", 1, 0): "warm", ("-y", 3, 1): "warm_dim", ("-x", 2, 0): "warm_dim", ("-x", 3, 1): "warm", ("-x", 4, 0): "warm",
              ("yard-y", 2, 1): "warm", ("yard-y", 4, 0): "warm_dim", ("yard-x", 3, 1): "warm_dim", ("yard-x", 1, 0): "warm"}


def build(variant):
    season, n = turns.split(variant)
    P = bpy.data.objects.new("apartment_tile", None)
    bpy.context.scene.collection.objects.link(P)
    m, winter = all_materials(P), season == "winter"
    if turns.is_corner(n):
        corner_block(P, m, winter)
    else:
        straight_block(P, m, winter, n)
    return turns.turn(P, n)


def all_materials(P):
    """材質。番号 0 の絵が変わらないよう、作る順も変えない"""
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
    m.update(tile=tile, band=band, pale=pale, cap=cap, roof=roofm, doors=doors, steel=steel)
    return m


def straight_block(P, m, winter, layout):
    """番号 0〜3 の形（正面 +y）。番号 0 の画素を変えないよう、裏の部品は番号 1〜3 だけに足す"""
    tile, band, pale, cap, roofm, doors, steel = (m[k] for k in ("tile", "band", "pale", "cap", "roof", "doors", "steel"))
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
    drying_yard(P, m, zr, not winter)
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

    if layout:
        back_side(P, m, winter)
    if winter:
        add_snow(P, m, caps, tcaps, zr, ty)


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
    snow_on_roof(P, SKY, AC, zr, snow)
    o = cyl("snowTank", TC, ty, TH + 2.56, 1.08, 0.18, "z", snow, verts=32, parent=P)
    flat_shade_caps([o])
    snow_cap("snowCanopy", P, TC - 1.93, TC + 1.93, TY1 + 0.03, TY1 + 1.53, 3.05, 0.13, snow, inset=0.04)
    snowy_leaves(P, m)


def snow_on_roof(P, skies, units, zr, snow):
    """屋上の採光窓と室外機の雪"""
    for x, y in skies:      # 採光窓の雪は、下の縁にガラスをのぞかせる
        z0, z1 = zr + SKZ, zr + SKZ + SKR
        slab("snowSky", x - SKW / 2 + 0.04, x + SKW / 2 - 0.04, y - SKD / 2 + 0.3, y, z0 + 0.36, z1 + 0.17, 0.14, snow, P)
        slab("snowSky", x - SKW / 2 + 0.055, x + SKW / 2 - 0.055, y, y + SKD / 2 - 0.3, z1 + 0.17, z0 + 0.36, 0.14, snow, P)
    for x, y in units:
        snow_cap("snowUnit", P, x - 0.5, x + 0.5, y - 0.4, y + 0.4, zr + 0.79, 0.12, snow)


# ---------- 番号 1〜7 の部品 ----------
def ring(name, pts, d_in, d_out, z0, z1, m, P):
    """多角形の縁に沿う帯（屋上の縁・笠木・その雪）"""
    a, b, n = outset(pts, d_out), outset(pts, -d_in), len(pts)
    v = [G(x, y, z) for q in (a, b) for z in (z0, z1) for x, y in q]
    f = []
    for i in range(n):
        j = (i + 1) % n
        f += [(i, j, n + j, n + i), (2 * n + i, 3 * n + i, 3 * n + j, 2 * n + j), (n + i, n + j, 3 * n + j, 3 * n + i), (i, 2 * n + i, 2 * n + j, j)]
    _make_consistent(mesh_obj(name, v, f, m, P))


def balcony(P, m, side, p, a, zf, w=4.0, depth=1.35, rail=1.05):
    """張り出すバルコニー（parts_apartment_2.balcony_x の、面を選べる形）"""
    a0, a1, t = a - w / 2, a + w / 2, 0.14
    wbox(P, side, p, a0 - 0.03, a1 + 0.03, -0.02, depth + 0.03, zf - 0.22, zf, m["pale"], name="bslab")
    wbox(P, side, p, a0, a1, depth - t, depth, zf, zf + rail, m["pale"], name="bfront")
    wbox(P, side, p, a0 - 0.03, a1 + 0.03, depth - t - 0.03, depth + 0.03, zf + rail, zf + rail + 0.12, m["cap"], name="bcap")
    for s0, s1 in ((a0, a0 + t), (a1 - t, a1)):
        wbox(P, side, p, s0, s1, 0.0, depth - t, zf, zf + rail, m["pale"], name="bside")
        wbox(P, side, p, s0 - 0.03, s1 + 0.03, 0.0, depth - t - 0.03, zf + rail, zf + rail + 0.12, m["cap"], name="bcap")


def balcony_column(P, m, side, p, a, seed, lit, ground=True):
    """バルコニーと掃き出し窓の列。lit: {階: 灯り}。ground: 1 階に窓を置く"""
    for f in range(0 if ground else 1, NF):
        z = FL * f
        if f:
            balcony(P, m, side, p, a, z + 0.02)
        window(P, m, side, p, a, z + (0.2 if f else 0.75), 2.4, 2.1 if f else 1.6, seed + f, lit.get(f), BAL_CUT if f else 0.0)


def window_column(P, m, side, p, a, seed, lit, first=0):
    for f in range(first, NF):
        window(P, m, side, p, a, FL * f + 0.95, 1.4, 1.5, seed + f, lit.get(f))


def bath_column(P, m, side, p, a):
    """2 階から上の、浴室の小窓（すりガラスの明るい面だけ。0.8×0.8m）"""
    for f in range(1, NF):
        z = FL * f + 1.5
        wbox(P, side, p, a - 0.52, a + 0.52, -0.02, 0.07, z - 0.12, z + 0.92, m["trim"], name="lframe")
        wbox(P, side, p, a - 0.4, a + 0.4, -0.02, 0.09, z, z + 0.8, m["g_hi"], name="lglass")


def joints(P, m, side, p, a0, a1):
    """階の境の目地"""
    for f in range(1, NF):
        wbox(P, side, p, a0 + 0.03, a1 - 0.03, -0.02, 0.03, FL * f - 0.22, FL * f - 0.02, m["band"], name="joint")


def side_door(P, m, side, p, a, canopy=(1.8, 1.0), winter=False, lit=False):
    """1 階の出入口: 青緑の戸・白い枠・明かり取り・踏み段と、タイルの壁と分かれる明るい庇（幅, 出）。canopy=None は庇なし（上がバルコニー）"""
    wbox(P, side, p, a - 0.72, a + 0.72, -0.02, 0.06, 0.2, 2.52, m["trim"], name="sdframe")
    wbox(P, side, p, a - 0.55, a + 0.55, -0.02, 0.09, 0.21, 2.36, m["doors"][0], name="sdoor")
    wbox(P, side, p, a - 0.3, a + 0.3, -0.02, 0.11, 1.35, 2.1, m["g_hi"], name="sdglass")
    before = set(P.children)
    wbox(P, side, p, a - 0.95, a + 0.95, 0.0, 0.95, 0.0, 0.2, m["conc"], name="sdstep")
    if lit:
        lit_step(P, before, side, p, a, m["conc"])
    if canopy:
        w, d = canopy
        wbox(P, side, p, a - w / 2, a + w / 2, -0.02, d, 2.68, 2.92, m["cap"], name="sdcanopy")
        if winter:
            wbox(P, side, p, a - w / 2 + 0.04, a + w / 2 - 0.04, 0.0, d - 0.04, 2.92, 3.03, snow_mat(P), name="snowCanopy")


def back_side(P, m, winter):
    """番号 1〜3 の裏の面（-y）と裏側の妻（-x）"""
    joints(P, m, "-y", Y0, X0, X1)
    for i, a in enumerate(BACK_BAL):
        balcony_column(P, m, "-y", Y0, a, 300 + 10 * i, {f: LIT_BACK.get(("-y", f, i)) for f in range(NF)})
    for i, a in enumerate(BACK_BAY):
        window_column(P, m, "-y", Y0, a - 0.95, 340 + 10 * i, {f: LIT_BACK.get(("bay", f, i)) for f in range(NF)}, first=1)
        bath_column(P, m, "-y", Y0, a + 1.1)
        side_door(P, m, "-y", Y0, a - 0.95, winter=winter, lit=i == 0)
        wall_pipe(P, "-y", Y0, a + 0.22, 0.35, H - 0.1, m["cap"])
        ac_unit(P, "-y", Y0, a + 1.1, m["unit"], m["fan"])
    joints(P, m, "-x", X0, Y0, Y1)
    for i, a in enumerate(END_COLS):
        window_column(P, m, "-x", X0, a, 360 + 10 * i, {f: LIT_BACK.get(("-x", f, i)) for f in range(NF)})
    bath_column(P, m, "-x", X0, END_MID)
    side_door(P, m, "-x", X0, END_MID, winter=winter)
    wall_pipe(P, "-x", X0, Y1 - 0.45, 0.35, H - 0.1, m["cap"])
    wbox(P, "-x", X0, 1.0, 1.7, 0.0, 0.2, 1.05, 1.95, m["unit"], name="meter")
    wbox(P, "-x", X0, 1.16, 1.54, 0.0, 0.22, 1.5, 1.8, m["fan"], name="meterwin")
    # 塔: -x の面に踊り場の小窓（+x の面と同じ）、屋上に出た裏の面に戸と小窓
    for k in range(5):
        z = 3.6 + 3.0 * k
        wbox(P, "-x", TX0, 4.75, 5.75, -0.02, 0.07, z - 0.12, z + 1.12, m["trim"], name="lframe")
        wbox(P, "-x", TX0, 4.88, 5.62, -0.02, 0.09, z, z + 1.0, m["g_lo"], name="lglass")
    yt, zr = Y1 - 1.0, H + 0.08
    wbox(P, "-y", yt, TC - 1.5, TC - 0.3, -0.02, 0.06, zr, zr + 2.2, m["trim"], name="rdframe")
    wbox(P, "-y", yt, TC - 1.36, TC - 0.44, -0.02, 0.09, zr, zr + 2.06, m["doors"][0], name="rdoor")
    wbox(P, "-y", yt, TC + 0.5, TC + 1.5, -0.02, 0.07, zr + 0.98, zr + 2.2, m["trim"], name="lframe")
    wbox(P, "-y", yt, TC + 0.63, TC + 1.37, -0.02, 0.09, zr + 1.1, zr + 2.08, m["g_lo"], name="lglass")
    for i, x in enumerate((-9.6, -8.3, -7.0, -1.3, 0.0, 1.3, 7.0, 8.3, 9.6)):
        shrub(P, x, Y0 - 0.65, 0.5, 0.75, m["leaf0"], 110 + i)
    for i, y in enumerate((-5.9, -4.6, -0.9, 0.4)):
        shrub(P, X0 - 0.65, y, 0.5, 0.75, m["leaf0"], 120 + i)


# ---------- 角の形（番号 4〜7） ----------
def corner_plan(y1=CE):
    return [(CO, CN), (CN, CN), (CN, CO), (CE, CO), (CE, y1), (CO, y1)]


def corner_block(P, m, winter):
    """角に沿う L 字の棟。番号 4 の向き（+y と +x が道）で作る"""
    poly("plinth", outset(corner_plan(), 0.04), 0, 0.35, m["conc"], P)
    poly("core", corner_plan(CE - CD - 0.1), 0.3, H, m["tile"], P)
    corner_gallery(P, m, winter)
    corner_walls(P, m, winter)
    flat = []
    corner_tower(P, m, winter, flat)
    corner_roof(P, m, winter, flat)
    flat_shade_caps(flat)
    # 建物の際の植え込みと、中庭の木（建物と前後するので、敷地でなく建物の側に置く）
    for i in range(10):
        x = -9.4 + 1.35 * i
        if not CGAP[0] - 0.9 < x < CGAP[1] + 0.9:
            shrub(P, x, CE + 0.75, 0.6, 0.85, m["leaf0"], 80 + i)
    for k, (side, (cols, _)) in enumerate(CENDS.items()):
        for i, a in enumerate(cols):
            shrub(P, *((a, CO - 0.65) if side == "-y" else (CO - 0.65, a)), 0.55, 0.8, m["leaf0"], 95 + 2 * k + i)
    tree(P, m, -7.9, -7.9, 4.4, 1.7, 23)
    if winter:
        snowy_leaves(P, m)


def corner_gallery(P, m, winter):
    """+y の開放廊下（番号 0 と同じ作り）。1 階の CGAP だけ腰壁を開け、柱のある明るい庇と踏み段を付ける"""
    yb, x0, x1 = CE - CD, CO + 0.35, CT0 + 0.1
    box("back", CO + 0.3, x1, yb - 0.12, yb, 0.36, H - 0.3, m["pale"], parent=P)
    box("bend", CO, x0, yb - 0.1, CE, 0.3, H, m["tile"], parent=P)
    for f in range(NF):
        zf, top = FL * f + (0.36 if f == 0 else 0.0), FL * f + 1.1
        if f:
            box("slab", x0, x1, yb, CE - 0.03, zf - 0.25, zf, m["pale"], parent=P)
        for a0, a1 in ((x0, x1),) if f else ((x0, CGAP[0]), (CGAP[1], x1)):
            box("para", a0, a1, CE - 0.15, CE - 0.012, zf - (0.25 if f else 0.02), top, m["tile"], parent=P)
            box("rail", a0, a1, CE - 0.2, CE + 0.05, top, top + 0.14, m["cap"], parent=P)
        for i, a in enumerate(CUNITS):
            wbox(P, "+y", yb, a - 1.55, a - 0.45, -0.02, 0.05, zf, zf + 2.25, m["trim"], name="dframe")
            wbox(P, "+y", yb, a - 1.43, a - 0.57, -0.02, 0.08, zf, zf + 2.12, m["doors"][i % 2], name="door")
            window(P, m, "+y", yb, a + 0.85, zf + 0.6, 1.7, 1.5, 100 + 10 * f + i, LIT_CORNER.get(("+y", f, i)))
    box("lintel", x0, x1, yb, CE - 0.012, H - 0.35, H, m["tile"], parent=P)
    g0, g1 = CGAP
    wbox(P, "+y", CE, g0 - 0.35, g1 + 0.35, -0.02, 1.2, 2.42, 2.66, m["cap"], name="gcanopy")
    for a in (g0 - 0.12, g1 + 0.12):
        wbox(P, "+y", CE, a - 0.1, a + 0.1, 0.85, 1.05, 0.0, 2.42, m["trim"], name="gpost")
    wbox(P, "+y", CE, g0, g1, -0.1, 1.05, 0.0, 0.2, m["conc"], name="gstep")
    if winter:
        wbox(P, "+y", CE, g0 - 0.31, g1 + 0.31, 0.06, 1.16, 2.66, 2.77, snow_mat(P), name="snowCanopy")


def corner_walls(P, m, winter):
    """+x・妻の 2 面・中庭の 2 面"""
    def lit(*key):
        return {f: LIT_CORNER.get((key[0], f, *key[1:])) for f in range(NF)}

    # +x（道の側）: バルコニーの列 2 つの間に、窓の列と 1 階の出入口
    joints(P, m, "+x", CE, CO, CT0)
    for i, a in enumerate(CBAL):
        balcony_column(P, m, "+x", CE, a, 200 + 10 * i, lit("+x", i))
    window_column(P, m, "+x", CE, CMID, 420, lit("mid"), first=1)
    side_door(P, m, "+x", CE, CMID, (2.3, 1.1), winter, lit=True)
    wall_pipe(P, "+x", CE, CO + 0.4, 0.35, H - 0.1, m["cap"])
    # 妻: 窓の列 2 つと、間の 1 階に通用口
    for k, (side, (cols, door)) in enumerate(CENDS.items()):
        joints(P, m, side, CO, CN, CE)
        for i, a in enumerate(cols):
            window_column(P, m, side, CO, a, 460 + 40 * k + 10 * i, lit(side, i))
        side_door(P, m, side, CO, door, winter=winter)
        wall_pipe(P, side, CO, CN + 0.4 if side == "-y" else CE - 0.4, 0.35, H - 0.1, m["cap"])
    # 中庭: バルコニーの列 2 つ。端の列の 1 階は、中庭へ出る戸と窓。ガラスは明るい側だけ（art-style.md の 2.6）
    light = dict(m, g_lo=m["g_hi"])
    for k, side in enumerate(("-y", "-x")):
        joints(P, m, side, CN, CO, CN)
        for i, a in enumerate(CYARD):
            balcony_column(P, light, side, CN, a, 240 + 40 * k + 10 * i, lit("yard" + side, i), ground=i > 0)
        side_door(P, m, side, CN, CYARD[0] - 0.85, None)
        window(P, light, side, CN, CYARD[0] + 1.05, 0.95, 1.3, 1.4, 290 + k)


def corner_tower(P, m, winter, flat):
    """階段室の塔: 角を 45° に落とした五角形。45° の面にガラスの帯と玄関（寸法は番号 0 と同じ）、両脇に踊り場の小窓、上に水槽"""
    tw = [(CT0, CT0), (CT1, CT0), (CT1, CT1 - CTL), (CT1 - CTL, CT1), (CT0, CT1)]
    poly("tplinth", outset(tw, 0.05), 0, 0.33, m["conc"], P)
    poly("tower", tw, 0.3, CTH, m["pale"], P)
    ring("tparapet", tw, 0.26, 0.02, CTH - 0.01, CTH + 0.43, m["pale"], P)
    ring("tcoping", tw, 0.29, 0.08, CTH + 0.43, CTH + 0.55, m["cap"], P)
    poly("troof", outset(tw, -0.25), CTH - 0.02, CTH + 0.08, m["roof"], P)
    before = set(P.children)
    gw, z0, ph, n = 1.7, 4.0, 2.15, 5
    wbox(P, "+y", CTP, -gw / 2 - 0.45, gw / 2 + 0.45, -0.02, 0.06, z0 - 0.4, z0 + ph * n + 0.4, m["tile"], name="gframe")
    for k in range(n):
        za, zb = z0 + ph * k, z0 + ph * (k + 1)
        glass = set(P.children)
        wbox(P, "+y", CTP, -gw / 2, gw / 2, -0.02, 0.075, za, za + ph * 0.6, m["g_lo"], name="sg")
        wbox(P, "+y", CTP, -gw / 2, gw / 2, -0.02, 0.075, za + ph * 0.6, zb, m["g_hi"], name="sg")
        if k in LIT_STAIR:
            light_inside(P, glass, "+y", -gw / 2 + 0.26, gw / 2 - 0.26, za + 0.4, zb - 0.4, {m["g_lo"]: "warm_dim", m["g_hi"]: "warm_dim"})
        wbox(P, "+y", CTP, -gw / 2, gw / 2, -0.02, 0.12, za - 0.11, za + 0.11, m["trim"], name="smull")
    glass = set(P.children)
    glass_doors(P, "+y", CTP, 0.0, 1.9, 2.3, m["dark"], m["g_hi"], m["dark"])
    light_inside(P, glass, "+y", -0.7, 0.7, 0.3, 1.85, {m["g_hi"]: "warm_dim"})
    wbox(P, "+y", CTP, -1.9, 1.9, -0.02, 1.5, 2.65, 2.95, m["tile"], name="canopy")
    wbox(P, "+y", CTP, -1.93, 1.93, -0.02, 1.53, 2.95, 3.05, m["band"], name="canopytop")   # 番号 5・7 で横から見て、塔の壁と分かれる色
    for s in (-1.65, 1.65):
        wbox(P, "+y", CTP, s - 0.12, s + 0.12, 1.1, 1.34, 0.0, 2.65, m["trim"], name="post")
    wbox(P, "+y", CTP, -1.5, 1.5, 0.0, 1.45, 0.0, 0.15, m["conc"], name="step")
    if winter:
        wbox(P, "+y", CTP, -1.89, 1.89, 0.03, 1.49, 3.05, 3.18, snow_mat(P), name="snowCanopy")
    place(P, before, (0, 0), 45)
    a, zr = (CT0 + CT1 - CTL) / 2 + 0.2, H + 0.08
    for side in ("+x", "+y"):
        for k in range(4):
            z = 3.6 + 3.0 * k
            wbox(P, side, CT1, a - 0.5, a + 0.5, -0.02, 0.07, z - 0.12, z + 1.12, m["trim"], name="lframe")
            wbox(P, side, CT1, a - 0.37, a + 0.37, -0.02, 0.09, z, z + 1.0, m["g_lo"], name="lglass")
    # 屋上へ出る低い戸と、裏の小窓
    wbox(P, "-x", CT0, 5.45, 6.55, -0.02, 0.06, zr, zr + 1.5, m["trim"], name="rdframe")
    wbox(P, "-x", CT0, 5.58, 6.42, -0.02, 0.09, zr, zr + 1.38, m["doors"][0], name="rdoor")
    wbox(P, "-y", CT0, 5.5, 6.5, -0.02, 0.07, zr + 0.5, zr + 1.5, m["trim"], name="lframe")
    wbox(P, "-y", CT0, 5.63, 6.37, -0.02, 0.09, zr + 0.62, zr + 1.38, m["g_lo"], name="lglass")
    c = (CT0 + CT1) / 2 - 0.25
    box("tankbase", c - 1.15, c + 1.15, c - 1.15, c + 1.15, CTH + 0.06, CTH + 0.45, m["conc"], parent=P)
    flat += [cyl("tank", c, c, CTH + 1.4, 1.1, 1.9, "z", m["steel"], verts=32, parent=P),
             cyl("tankrim", c, c, CTH + 2.4, 1.17, 0.16, "z", m["cap"], verts=32, parent=P)]
    if winter:
        poly("snowT", outset(tw, -0.24), CTH, CTH + 0.3, snow_mat(P, "snow_roof", drift=True), P)
        ring("snowPar", tw, 0.27, 0.06, CTH + 0.55, CTH + 0.65, snow_mat(P), P)
        flat.append(cyl("snowTank", c, c, CTH + 2.56, 1.08, 0.18, "z", snow_mat(P), verts=32, parent=P))


def corner_roof(P, m, winter, flat):
    """屋上: 縁と笠木、物干し場は +y の棟、採光窓と室外機は +x の棟"""
    zr, plan = H + 0.08, corner_plan()
    skies, units = ((4.0, -8.0), (4.0, -5.3)), ((3.0, -2.6), (4.6, -2.6), (3.0, -0.8), (4.6, -0.8))
    ring("parapet", plan, 0.26, 0.02, H - 0.01, H + PAR - 0.12, m["tile"], P)
    ring("coping", plan, 0.29, 0.08, H + PAR - 0.12, H + PAR, m["cap"], P)
    poly("roofin", outset(plan, -0.25), H - 0.02, zr, m["roof"], P)
    before = set(P.children)
    drying_yard(P, m, zr, not winter)
    place(P, before, (0.4, 6.3))
    for x, y in skies:
        skylight(P, m, x, y, zr)
    for x, y in units:
        roof_unit(P, x, y, zr, m["unit"], m["fan"], flat)
    if winter:
        poly("snowRoof", outset(plan, -0.24), zr - 0.02, zr + 0.22, snow_mat(P, "snow_roof", drift=True), P)
        ring("snowPar", plan, 0.27, 0.06, H + PAR, H + PAR + 0.1, snow_mat(P), P)
        snow_on_roof(P, skies, units, zr, snow_mat(P))
