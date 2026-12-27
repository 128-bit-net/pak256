"""切妻の集合住宅（pak256_apartment_gable）: 雁行・ひな段の 3 棟。Blender モデル。MIT License。

tools/blender/run.py が読む（docs/blender-art.md の「モデルの決まり」）。変種は summer と winter（屋根などに雪）と、
向きの番号を付けた summer_<n>・winter_<n>（n = 0〜7。回し方は turns.py。番号の無い名前は番号 0 と同じ）。
#1373 の前の集合住宅（apartment.py。白い板状の棟・平らな屋上）と、輪郭と屋根で見分ける:
- 奥行き 6m の切妻の棟を 3 つ、手前から 4・5・6 階で並べ、奥へ行くほど +x へ 2.6m ずつずらす（雁行）。
- バルコニーは +x の妻の面から 1.5m 張り出す（白い腰壁）。+y の面は窓。
- 手前の棟の +y に、小さな切妻を載せた階段室が張り出し、足元が玄関。
- 壁は黄みのクリーム、1 階は赤茶のタイル、屋根は赤茶の瓦（戸建てと同じ 0.5m の段）。
- 裏（-y）と裏側の妻（-x）は、番号 1〜3 だけに作る（番号 0 では見えない）: 6 階の棟の裏はバルコニーと窓の列と勝手口、
  妻は棟ごとに違う窓の列、雁行の段の所に細い窓の列。
- 番号 4〜7 は角の形（corner_blocks）: 3 棟を角で折る。角に 6 階の四角い棟（十字の切妻。4 面に妻）、+y の道に沿って 5 階、
  +x の道に沿って 4 階の棟。5 階の棟の前に白い階段室と玄関、4 階の棟には白い帯の階段と 2 つめの玄関。面ごとに窓とバルコニーの並びを変える。
足元の敷地は、番号 0 が ground.py、裏と角の形が site_apartment_2.py。
"""
import bpy

import turns
from common import box
from parts import ac_unit, bmat, light_inside, prism, shrub, snow_cap, snow_mat, wbox
from parts_apartment_2 import balcony_x, gable_roof, gable_snow, materials, side_door, snowy_leaves, tree, wall_column, window
from parts_corner import clip, place
from parts_house import gable_vent
from parts_town_a import glass_doors
from parts_town_b import wall_pipe
from parts_town_c import gable_y, slab_y

CELL = 256
ORIGIN_Y = 192
VARIANTS = turns.variants(("summer", "winter"))

FL = 3.0
D, RH = 6.0, 2.2                    # 1 つの棟の奥行きと、棟の立ち上がり
OV, EAVE, PITCH = 0.45, 0.45, 0.5
BD = 1.5                            # バルコニーの出
# 棟: (x0, x1, y0, 階の数)。手前から奥へ
BLOCKS = ((-10.4, 5.0, 2.4, 4), (-8.0, 7.6, -3.6, 5), (-5.6, 10.2, -9.6, 6))
COLS = (-8.8, -6.1, 0.3, 3.2)       # 手前の棟の +y の窓の列
SX0, SX1, SY = -4.4, -1.2, 9.4      # 階段室（棟の前の面 8.4 から SY まで）
SC = (SX0 + SX1) / 2
SZ, SR = 12.5, 14.0                 # 階段室の軒と棟の高さ
# 夜に点く窓 {(棟, 面, 階, 列): 灯り}
LIT = {(0, "+y", 1, 0): "warm", (0, "+y", 2, 3): "warm", (0, "+y", 3, 1): "warm_dim", (1, "+y", 4, 1): "warm",
       (0, "+x", 1, 0): "warm", (1, "+x", 3, 1): "warm", (2, "+x", 4, 0): "warm", (2, "+x", 1, 1): "warm_dim"}



# 裏の面（番号 1〜3）。列は (面に沿った位置, 種類, 幅)。種類は parts_apartment_2.wall_column
BACK = ((-3.0, "bal", 3.8), (0.5, "win", 1.4), (2.1, "bath", None), (3.8, "win", 1.5), (7.5, "bal", 3.8))
BACK_DOOR = 3.8                     # 勝手口（-y の 1 階。この列の窓は 2 階から）
ENDS = (((3.9, "win", 1.5), (6.6, "win", 1.2)), ((-2.2, "win", 1.2), (0.9, "bath", None)), ((-8.0, "bath", None), (-5.3, "win", 1.5)))   # 棟ごとの -x の妻
END_DOOR = -2.2                     # 中の棟の -x の通用口
LIT_BACK = {("-y", 0): {1: "warm", 4: "warm_dim"}, ("-y", 1): {3: "warm"}, ("-y", 3): {2: "warm_dim"}, ("-y", 4): {2: "warm", 5: "warm"},
            ("step", 0): {2: "warm"}, ("step", 1): {3: "warm_dim"},
            ("-x", 0, 0): {1: "warm"}, ("-x", 0, 1): {3: "warm_dim"}, ("-x", 1, 0): {2: "warm", 4: "warm_dim"}, ("-x", 2, 1): {1: "warm_dim", 4: "warm"}}

# 角の形（番号 4〜7。番号 4 の向き）
CO, CN, CF = -10.4, 1.6, 7.6        # 妻の面・くぼんだ角（中庭）・道の側の面
CC, CH = 5.4, 3.8                   # 角の棟の中心と、幅の半分（道の側の面は CC + CH）
CP = CC + CH
CR = RH * CH / (D / 2)              # 角の棟の、棟の立ち上がり（勾配は 3 棟で同じ）
FW, FN, FC = 5, 4, 6                # 階の数: +y の棟・+x の棟・角の棟
TX0, TX1, TY = -3.7, -0.5, 8.6     # +y の棟の階段室
TC = (TX0 + TX1) / 2
TZ, TR = FL * FW + 0.2, FL * FW + 1.3   # 階段室の軒と棟（裏から、5 階の棟の屋根の上に出すぎない高さ）
ND = -4.4                           # +x の棟の玄関（y）
WD, NCD, NED = -4.6, -2.6, 2.9      # 通用口: +y の棟の中庭側（x）・+x の棟の中庭側（y）・+x の棟の妻（x）
# 面ごとの列: (面, 壁の位置, 階の数, ((位置, 種類, 幅, 始めの階, {階: 灯り}), ...))
CORNER = (
    ("+y", CF, FW, ((-9.3, "win", 1.3, 0, {1: "warm", 3: "warm_dim"}), (-6.3, "bal", 3.6, 0, {2: "warm"}), (0.6, "bath", None, 0, {}))),
    ("+x", CF, FN, ((-8.3, "bal", 3.4, 0, {1: "warm"}), (-1.0, "win", 1.5, 0, {2: "warm"}))),
    ("+y", CP, FC, ((CC, "bal2", 6.0, 0, {1: "warm", 4: "warm"}),)),
    ("+x", CP, FC, ((3.9, "bal", 3.4, 0, {3: "warm"}), (7.6, "win", 1.5, 0, {1: "warm_dim", 5: "warm"}))),
    ("-x", CO, FW, ((3.0, "win", 1.2, 0, {3: "warm"}), (6.0, "win", 1.5, 0, {1: "warm", 4: "warm_dim"}))),
    ("-y", CO, FN, ((2.9, "win", 1.2, 1, {2: "warm"}), (4.6, "bath", None, 1, {}), (6.3, "win", 1.3, 0, {1: "warm_dim", 3: "warm"}))),
    ("-y", CN, FW, ((-8.3, "bal", 3.4, 0, {2: "warm"}), (WD, "win", 1.4, 1, {4: "warm"}), (-2.9, "bath", None, 1, {}), (-1.1, "win", 1.2, 0, {3: "warm_dim"}))),
    ("-x", CN, FN, ((-8.7, "win", 1.5, 0, {1: "warm"}), (-5.7, "bal", 3.4, 0, {3: "warm"}), (NCD, "bath", None, 1, {}), (-0.8, "win", 1.1, 0, {2: "warm"}))),
    ("-y", CC - CH, FC, ((8.62, "bath", None, 0, {}), (3.4, "win", 1.4, 5, {}), (5.9, "win", 1.4, 5, {5: "warm"}))),
)


def build(variant):
    season, n = turns.split(variant)
    P = bpy.data.objects.new("apartment_gable", None)
    bpy.context.scene.collection.objects.link(P)
    m, winter = all_materials(P), season == "winter"
    if turns.is_corner(n):
        corner_blocks(P, m, winter)
    else:
        straight_blocks(P, m, winter, n)
    return turns.turn(P, n)


def all_materials(P):
    """材質。番号 0 の絵が変わらないよう、作る順も変えない"""
    m = materials(P, "ab")
    wall = bmat("ab_wall", (0.82, 0.66, 0.40), P, rough=0.92, spec=0.15, noise=(2.0, 0.05), streak=(1.4, 0.07, True))
    base = bmat("ab_base", (0.43, 0.22, 0.13), P, rough=0.8, spec=0.2, noise=(1.2, 0.06), grime=(0.15, 0.4, 1.4))
    white = bmat("ab_white", (0.78, 0.76, 0.70), P, rough=0.8, noise=(2, 0.03), streak=(1.2, 0.06, True))
    tile = bmat("ab_tile", (0.34, 0.115, 0.06), P, rough=0.65, spec=0.25, noise=(1.6, 0.12), bump=(30, 0.2))
    butt = bmat("ab_butt", (0.20, 0.068, 0.038), P, rough=0.8)
    gut = bmat("ab_gut", (0.42, 0.40, 0.36), P, rough=0.5)
    m.update(wall=wall, base=base, white=white, tile=tile, butt=butt, gut=gut, pale=white, cap=m["trim"], doors=(m["dark"],))
    return m


def straight_blocks(P, m, winter, layout):
    """番号 0〜3 の形（正面 +y）。番号 0 の画素を変えないよう、裏の部品は番号 1〜3 だけに足す"""
    wall, base, white, tile, butt, gut = (m[k] for k in ("wall", "base", "white", "tile", "butt", "gut"))
    roofs = []

    for b, (x0, x1, y0, nf) in enumerate(BLOCKS):
        y1, h = y0 + D, FL * nf
        box("plinth", x0 - 0.04, x1 + 0.04, y0, y1 + 0.04, 0, 0.35 + 0.02 * b, m["conc"], parent=P)
        box("ground", x0, x1, y0, y1, 0.3, FL - 0.1, base, parent=P)
        box("wall", x0, x1, y0, y1, FL - 0.1, h, wall, parent=P)
        prism("gable", x0, x1, y0, y1, h, h + RH, wall, P)
        # 1 階の上の白い帯（見える +y と +x の面。角で重ねない）
        wbox(P, "+y", y1, x0, x1 + 0.07, -0.02, 0.07, FL - 0.2, FL + 0.05, white, name="belt")
        wbox(P, "+x", x1, y0, y1 - 0.03, -0.02, 0.07, FL - 0.2, FL + 0.05, white, name="belt")
        roofs.append((x0, x1, y0, y1, *gable_roof(P, x0, x1, y0, y1, h, RH, OV, EAVE, PITCH, tile, butt, white, gut,
                                                  (x1 - 0.25,))))
        ym = (y0 + y1) / 2
        gable_vent(P, "+x", x1, ym, h + 0.75, m["trim"], m["fan"])
        # +x: 2 枚の掃き出し窓と、張り出したバルコニー
        for f in range(nf):
            zf = FL * f
            for j, a in enumerate((ym - 1.35, ym + 1.35)):
                window(P, m, "+x", x1, a, zf + (0.2 if f else 0.85), 1.9, 2.1 if f else 1.5, 1000 + 100 * b + 10 * f + j,
                       LIT.get((b, "+x", f, j)), 0.1 if f else 0.0)
            if f:
                balcony_x(P, x1, y0 + 0.35, y1 - 0.45, BD, zf + 0.08, white, white, m["trim"])
        # +y: 手前の棟は 4 列。奥の棟は、手前の棟から出た所（右の列）と、屋根の上に出る最上階
        if b == 0:
            spots = [(f, i, a) for f in range(nf) for i, a in enumerate(COLS)]
        else:
            top = [(nf - 1, i, x0 + 2.0 + 2.9 * i) for i in range(4)]
            spots = top + [(f, 5, x1 - 1.35) for f in range(nf)]
        for f, i, a in spots:
            window(P, m, "+y", y1, a, FL * f + 0.95, 1.2 if i == 5 else 1.5, 1.5, 2000 + 100 * b + 10 * f + i,
                   LIT.get((b, "+y", f, i)))

    yf = BLOCKS[0][2] + D
    o, sl = stair_tower(P, m, SX0, SX1, yf, SY, SZ, SR, 3, (1,))

    # 窓の下の植え込みと、雁行でできた手前の角の庭木
    for i, x in enumerate((-9.6, -8.4, -7.2, -6.0, -0.2, 1.0, 2.2, 3.4)):
        shrub(P, x, yf + 0.75, 0.6, 0.85, m["leaf0"], 60 + i)
    tree(P, m, 9.9, 6.6, 4.8, 1.7, 21)
    if layout:
        back_side(P, m, winter)
    if winter:
        add_snow(P, m, roofs, o, sl, yf)


def stair_tower(P, m, x0, x1, yf, ys, sz, sr, windows, lit):
    """階段室と玄関: 棟の +y の面 yf から ys まで張り出し、軒 sz・棟 sr の小さな切妻を載せる。lit = 灯る踊り場の窓。(軒の出, 勾配) を返す"""
    sc = (x0 + x1) / 2
    box("splinth", x0 - 0.05, x1 + 0.05, yf - 0.1, ys + 0.05, 0, 0.33, m["conc"], parent=P)
    box("sbase", x0, x1, yf - 0.1, ys, 0.3, FL, m["base"], parent=P)
    box("stair", x0, x1, yf - 0.1, ys, FL, sz, m["white"], parent=P)
    gable_y("sgable", P, x0, x1, yf - 2.0, ys, sz, sr, m["white"])
    o, sl = 0.35, (sr - sz) / (sc - x0)
    for sx in (-1, 1):
        xe = sc + sx * (sc - x0 + o)
        slab_y("sroof", P, xe, sz - o * sl + 0.02, sc, sr + 0.02, yf - 2.6, ys + 0.4, 0.22, m["tile"])
        slab_y("sverge", P, xe, sz - o * sl - 0.14 - 0.012 * sx, sc, sr - 0.14 - 0.012 * sx, ys + 0.36, ys + 0.46 + 0.012 * sx, 0.32, m["white"])   # 破風板
    for k in range(windows):   # 踊り場の窓
        z = 4.2 + 3.0 * k
        before = set(P.children)
        wbox(P, "+y", ys, sc - 0.9, sc + 0.9, -0.02, 0.07, z - 0.14, z + 1.74, m["sash"], name="sframe")
        wbox(P, "+y", ys, sc - 0.76, sc + 0.76, -0.02, 0.09, z, z + 1.0, m["g_lo"], name="sglass")
        wbox(P, "+y", ys, sc - 0.76, sc + 0.76, -0.02, 0.09, z + 1.0, z + 1.6, m["g_hi"], name="sglass")
        if k in lit:
            light_inside(P, before, "+y", sc - 0.5, sc + 0.5, z + 0.17, z + 1.33, {m["g_lo"]: "warm_dim", m["g_hi"]: "warm_dim"})
    before = set(P.children)
    glass_doors(P, "+y", ys, sc, 1.7, 2.25, m["dark"], m["g_hi"], m["dark"])
    light_inside(P, before, "+y", sc - 0.6, sc + 0.6, 0.3, 1.8, {m["g_hi"]: "warm_dim"})
    wbox(P, "+y", ys, sc - 1.7, sc + 1.7, -0.02, 1.3, 2.6, 2.85, m["white"], name="canopy")
    wbox(P, "+y", ys, sc - 1.3, sc + 1.3, 0.0, 1.2, 0.0, 0.15, m["conc"], name="step")
    return o, sl


def stair_snow(P, x0, x1, yf, ys, sz, sr, o, sl, snow):
    sc = (x0 + x1) / 2
    for sx in (-1, 1):
        xe = sc + sx * (sc - x0 + o - 0.03)
        slab_y("snowStair", P, xe, sz - (o - 0.03) * sl + 0.22, sc, sr + 0.22, yf - 2.5, ys + 0.37, 0.24, snow)
    snow_cap("snowCanopy", P, sc - 1.7, sc + 1.7, ys + 0.02, ys + 1.3, 2.85, 0.13, snow, inset=0.04)


def add_snow(P, m, roofs, o, sl, yf):
    for x0, x1, y0, y1, ym, ze, zr in roofs:
        snow = gable_snow(P, x0, x1, y0, y1, OV, EAVE, PITCH, ym, ze, zr)
    stair_snow(P, SX0, SX1, yf, SY, SZ, SR, o, sl, snow)
    for x0, x1, y0, nf in BLOCKS:   # バルコニーの笠木の上
        for f in range(1, nf):
            z = FL * f + 0.08 + 1.05 + 0.12
            box("snowRail", x1 + BD - 0.15, x1 + BD + 0.01, y0 + 0.36, y0 + D - 0.46, z - 0.01, z + 0.07, snow, parent=P)
    snowy_leaves(P, m)


# ---------- 番号 1〜3 の裏 ----------
def back_side(P, m, winter):
    """裏の面（-y）、雁行の段の所の細い面、裏側の妻（-x）"""
    x0, x1, y0, nf = BLOCKS[2]
    belt(P, m, "-y", y0, x0, x1)
    for i, (a, kind, w) in enumerate(BACK):
        wall_column(P, m, "-y", y0, a, kind, range(1 if a == BACK_DOOR else 0, nf), 300 + 10 * i, LIT_BACK.get(("-y", i)), w, winter=winter)
    side_door(P, m, "-y", y0, BACK_DOOR, winter=winter)
    ac_unit(P, "-y", y0, 2.1, m["unit"], m["fan"])
    wall_pipe(P, "-y", y0, x1 - 0.25, 0.35, FL * nf - 0.75, m["gut"])
    for b in (0, 1):   # 1 つ奥の棟から出た所
        bx0, _, by0, bf = BLOCKS[b]
        belt(P, m, "-y", by0, bx0, BLOCKS[b + 1][0] - 0.1)
        wall_column(P, m, "-y", by0, (bx0 + BLOCKS[b + 1][0]) / 2 - 0.1, "win", range(bf), 360 + 10 * b, LIT_BACK.get(("step", b)), 1.1)
    for b, (bx0, _, by0, bf) in enumerate(BLOCKS):
        ym = by0 + D / 2
        belt(P, m, "-x", bx0, by0, by0 + D)
        gable_vent(P, "-x", bx0, ym, FL * bf + 0.75, m["trim"], m["fan"])
        for i, (a, kind, w) in enumerate(ENDS[b]):
            wall_column(P, m, "-x", bx0, a, kind, range(1 if a == END_DOOR else 0, bf), 400 + 20 * b + 10 * i, LIT_BACK.get(("-x", b, i)), w)
        wall_pipe(P, "-x", bx0, by0 + (0.3 if b else D - 0.3), 0.35, FL * bf - 0.75, m["gut"])
    side_door(P, m, "-x", BLOCKS[1][0], END_DOOR, winter=winter)
    for i, x in enumerate((-4.6, -3.4, -2.2, -1.0, 0.2, 6.4, 7.6, 8.8)):
        shrub(P, x, y0 - 0.7, 0.55, 0.8, m["leaf0"], 110 + i)
    for i, y in enumerate((3.4, 4.6, 5.8, 7.0)):
        shrub(P, BLOCKS[0][0] - 0.7, y, 0.55, 0.8, m["leaf0"], 120 + i)
    tree(P, m, -9.7, -7.4, 4.6, 1.6, 27)


def belt(P, m, side, p, a0, a1):
    """1 階の上の白い帯"""
    wbox(P, side, p, a0 - 0.04, a1 + 0.04, -0.02, 0.07, FL - 0.2, FL + 0.05, m["white"], name="belt")


# ---------- 角の形（番号 4〜7） ----------
def corner_blocks(P, m, winter):
    """角で折った 3 棟。番号 4 の向き（+y と +x が道）で作る"""
    snow = snow_mat(P) if winter else None
    for x0, x1, y0, y1, nf in ((CO, CN, CN, CF, FW), (CN, CF, CO, CN, FN), (CN, CP, CN, CP, FC)):
        h, e = FL * nf, 0.04
        box("plinth", x0 - e, x1 + e, y0 - e, y1 + e, 0, 0.35 + 0.02 * (nf - 4), m["conc"], parent=P)
        box("ground", x0, x1, y0, y1, 0.3, FL - 0.1, m["base"], parent=P)
        box("wall", x0, x1, y0, y1, FL - 0.1, h, m["wall"], parent=P)
    belts = (("+y", CF, CO, CN), ("+x", CF, CO, CN), ("+y", CP, CN, CP), ("+x", CP, CN, CP), ("-x", CO, CN, CF), ("-y", CO, CN, CF),
             ("-y", CN, CO, CN), ("-x", CN, CO, CN), ("-y", CN, CF, CP), ("-x", CN, CF, CP))
    for side, p, a0, a1 in belts:
        belt(P, m, side, p, a0, a1)
    corner_roofs(P, m, snow)
    for k, (side, p, nf, cols) in enumerate(CORNER):
        for i, (a, kind, w, first, lit) in enumerate(cols):
            wall_column(P, m, side, p, a, kind, range(first, nf), 500 + 50 * k + 10 * i, lit, w, winter=winter)
    gable_vent(P, "-x", CO, (CN + CF) / 2, FL * FW + 0.75, m["trim"], m["fan"])
    gable_vent(P, "-y", CO, (CN + CF) / 2, FL * FN + 0.75, m["trim"], m["fan"])
    for side, p in (("+x", CP), ("+y", CP), ("-x", CN), ("-y", CN)):
        gable_vent(P, side, p, CC, FL * FC + 0.95, m["trim"], m["fan"])
    wall_pipe(P, "+x", CP, CN + 0.25, 0.35, FL * FC - 0.75, m["gut"])
    # 出入口: 5 階の棟の階段室（番号 0 と同じ形）、4 階の棟の白い帯の階段、通用口 3 つ
    o, sl = stair_tower(P, m, TX0, TX1, CF, TY, TZ, TR, 4, (1, 3))
    stair_strip(P, m, winter)
    side_door(P, m, "-y", CN, WD, winter=winter)
    side_door(P, m, "-x", CN, NCD, winter=winter)
    side_door(P, m, "-y", CO, NED, winter=winter)
    ac_unit(P, "-y", CO, 4.6, m["unit"], m["fan"])
    ac_unit(P, "-y", CN, -2.9, m["unit"], m["fan"])
    for i, x in enumerate((-9.6, -8.4, -7.2, -6.0, -4.8, 0.4)):
        shrub(P, x, CF + 0.75, 0.6, 0.85, m["leaf0"], 60 + i)
    for i, y in enumerate((-9.6, -8.4, -7.2, -1.6, -0.4)):
        shrub(P, CF + 0.75, y, 0.6, 0.85, m["leaf0"], 70 + i)
    for i, y in enumerate((2.6, 3.8, 5.0, 6.2)):
        shrub(P, CO - 0.7, y, 0.55, 0.8, m["leaf0"], 80 + i)
    tree(P, m, -7.4, -7.4, 4.6, 1.7, 23)
    if winter:
        stair_snow(P, TX0, TX1, CF, TY, TZ, TR, o, sl, snow)
        snowy_leaves(P, m)


def corner_roofs(P, m, snow):
    """屋根: 2 つの翼は切妻（角の棟の壁で切る）、角の棟は十字の切妻（4 つの妻を、対角線の谷で切り合わせる）"""
    mats = (m["tile"], m["butt"], m["white"], m["gut"])
    ln, mid = CN - CO, (CN + CF) / 2

    def wing(h, ds):
        """棟が x の向きで、x = 0 で角の棟の壁に着く翼"""
        before = set(P.children)
        got = gable_roof(P, -ln, 0, -D / 2, D / 2, h, RH, OV, EAVE, PITCH, *mats, ds)
        prism("gable", -ln, 0, -D / 2, D / 2, h, h + RH, m["wall"], P)
        if snow:
            gable_snow(P, -ln, 0, -D / 2, D / 2, OV, EAVE, PITCH, *got)
        for o in [o for o in P.children if o not in before]:   # 集合の順は起動のたびに違う。切ると作るメッシュの名前が変わる（#1183）
            clip(o, (0.03, 0), (1, 0))
        return before

    place(P, wing(FL * FW, (0.25 - ln,)), (CN, mid), 0)
    place(P, wing(FL * FN, (0.25 - ln,)), (mid, CN), -90)
    h = FL * FC
    prism("gable", CN, CP, CN, CP, h, h + CR, m["wall"], P)
    gable_y("gable", P, CN, CP, CN, CP, h, h + CR, m["wall"])
    for deg in (0, 90, 180, 270):
        before = set(P.children)
        got = gable_roof(P, 0, CH, -CH, CH, h, CR, OV, EAVE, PITCH, *mats, ())
        if snow:
            gable_snow(P, 0, CH, -CH, CH, OV, EAVE, PITCH, *got)
        for o in [o for o in P.children if o not in before]:   # 集合の順は起動のたびに違う。切ると作るメッシュの名前が変わる（#1183）
            if clip(o, (-0.02, 0), (-1, 1)):
                clip(o, (-0.02, 0), (-1, -1))
        place(P, before, (CC, CC), deg)


def stair_strip(P, m, winter):
    """4 階の棟の +x の、壁に付いた白い帯の階段: 踊り場の窓と、庇のある玄関"""
    wbox(P, "+x", CF, ND - 1.35, ND + 1.35, -0.02, 0.12, 0.3, FL * FN - 0.45, m["white"], name="strip")
    p = CF + 0.12
    for k in range(3):
        z = 4.0 + 3.0 * k - (0.5 if k == 2 else 0.0)
        before = set(P.children)
        wbox(P, "+x", p, ND - 0.84, ND + 0.84, -0.02, 0.07, z - 0.14, z + 1.44, m["sash"], name="sframe")
        wbox(P, "+x", p, ND - 0.7, ND + 0.7, -0.02, 0.09, z, z + 0.8, m["g_lo"], name="sglass")
        wbox(P, "+x", p, ND - 0.7, ND + 0.7, -0.02, 0.09, z + 0.8, z + 1.3, m["g_hi"], name="sglass")
        if k == 1:
            light_inside(P, before, "+x", ND - 0.45, ND + 0.45, z + 0.17, z + 1.1, {m["g_lo"]: "warm_dim", m["g_hi"]: "warm_dim"})
    before = set(P.children)
    glass_doors(P, "+x", p, ND, 1.6, 2.25, m["dark"], m["g_hi"], m["dark"])
    light_inside(P, before, "+x", ND - 0.55, ND + 0.55, 0.3, 1.8, {m["g_hi"]: "warm_dim"})
    wbox(P, "+x", p, ND - 1.35, ND + 1.35, -0.02, 1.2, 2.6, 2.85, m["tile"], name="canopy")
    wbox(P, "+x", p, ND - 1.1, ND + 1.1, 0.0, 1.1, 0.0, 0.15, m["conc"], name="step")
    if winter:
        wbox(P, "+x", p, ND - 1.31, ND + 1.31, 0.02, 1.16, 2.85, 2.98, snow_mat(P), name="snowCanopy")
