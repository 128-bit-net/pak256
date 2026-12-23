"""切妻の集合住宅（pak256_apartment_gable）: 雁行・ひな段の 3 棟。Blender モデル。MIT License。

tools/blender/run.py が読む（docs/blender-art.md の「モデルの決まり」）。変種は summer と winter（屋根などに雪）。
今の集合住宅（apartment.py。白い板状の棟・平らな屋上）と、輪郭と屋根で見分ける:
- 奥行き 6m の切妻の棟を 3 つ、手前から 4・5・6 階で並べ、奥へ行くほど +x へ 2.6m ずつずらす（雁行）。
- バルコニーは +x の妻の面から 1.5m 張り出す（白い腰壁）。+y の面は窓。
- 手前の棟の +y に、小さな切妻を載せた階段室が張り出し、足元が玄関。
- 壁は黄みのクリーム、1 階は赤茶のタイル、屋根は赤茶の瓦（戸建てと同じ 0.5m の段）。
足元の敷地は ground.py。
"""
import bpy

from common import box
from parts import bmat, light_inside, prism, shrub, snow_cap, wbox
from parts_apartment_2 import balcony_x, gable_roof, gable_snow, materials, snowy_leaves, tree, window
from parts_house import gable_vent
from parts_town_a import glass_doors
from parts_town_c import gable_y, slab_y

CELL = 256
ORIGIN_Y = 192
VARIANTS = ("summer", "winter")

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


def build(variant):
    P = bpy.data.objects.new("apartment_gable", None)
    bpy.context.scene.collection.objects.link(P)
    m = materials(P, "ab")
    wall = bmat("ab_wall", (0.82, 0.66, 0.40), P, rough=0.92, spec=0.15, noise=(2.0, 0.05), streak=(1.4, 0.07, True))
    base = bmat("ab_base", (0.43, 0.22, 0.13), P, rough=0.8, spec=0.2, noise=(1.2, 0.06), grime=(0.15, 0.4, 1.4))
    white = bmat("ab_white", (0.78, 0.76, 0.70), P, rough=0.8, noise=(2, 0.03), streak=(1.2, 0.06, True))
    tile = bmat("ab_tile", (0.34, 0.115, 0.06), P, rough=0.65, spec=0.25, noise=(1.6, 0.12), bump=(30, 0.2))
    butt = bmat("ab_butt", (0.20, 0.068, 0.038), P, rough=0.8)
    gut = bmat("ab_gut", (0.42, 0.40, 0.36), P, rough=0.5)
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

    # ---------- 階段室と玄関（手前の棟の +y） ----------
    yf = BLOCKS[0][2] + D
    box("splinth", SX0 - 0.05, SX1 + 0.05, yf - 0.1, SY + 0.05, 0, 0.33, m["conc"], parent=P)
    box("sbase", SX0, SX1, yf - 0.1, SY, 0.3, FL, base, parent=P)
    box("stair", SX0, SX1, yf - 0.1, SY, FL, SZ, white, parent=P)
    gable_y("sgable", P, SX0, SX1, yf - 2.0, SY, SZ, SR, white)
    o, sl = 0.35, (SR - SZ) / (SC - SX0)
    for sx in (-1, 1):
        xe = SC + sx * (SC - SX0 + o)
        slab_y("sroof", P, xe, SZ - o * sl + 0.02, SC, SR + 0.02, yf - 2.6, SY + 0.4, 0.22, tile)
        slab_y("sverge", P, xe, SZ - o * sl - 0.14 - 0.012 * sx, SC, SR - 0.14 - 0.012 * sx, SY + 0.36, SY + 0.46 + 0.012 * sx, 0.32, white)   # 破風板
    for k in range(3):   # 踊り場の窓
        z = 4.2 + 3.0 * k
        before = set(P.children)
        wbox(P, "+y", SY, SC - 0.9, SC + 0.9, -0.02, 0.07, z - 0.14, z + 1.74, m["sash"], name="sframe")
        wbox(P, "+y", SY, SC - 0.76, SC + 0.76, -0.02, 0.09, z, z + 1.0, m["g_lo"], name="sglass")
        wbox(P, "+y", SY, SC - 0.76, SC + 0.76, -0.02, 0.09, z + 1.0, z + 1.6, m["g_hi"], name="sglass")
        if k == 1:
            light_inside(P, before, "+y", SC - 0.5, SC + 0.5, z + 0.17, z + 1.33, {m["g_lo"]: "warm_dim", m["g_hi"]: "warm_dim"})
    before = set(P.children)
    glass_doors(P, "+y", SY, SC, 1.7, 2.25, m["dark"], m["g_hi"], m["dark"])
    light_inside(P, before, "+y", SC - 0.6, SC + 0.6, 0.3, 1.8, {m["g_hi"]: "warm_dim"})
    wbox(P, "+y", SY, SC - 1.7, SC + 1.7, -0.02, 1.3, 2.6, 2.85, white, name="canopy")
    wbox(P, "+y", SY, SC - 1.3, SC + 1.3, 0.0, 1.2, 0.0, 0.15, m["conc"], name="step")

    # 窓の下の植え込みと、雁行でできた手前の角の庭木
    for i, x in enumerate((-9.6, -8.4, -7.2, -6.0, -0.2, 1.0, 2.2, 3.4)):
        shrub(P, x, yf + 0.75, 0.6, 0.85, m["leaf0"], 60 + i)
    tree(P, m, 9.9, 6.6, 4.8, 1.7, 21)
    if variant == "winter":
        add_snow(P, m, roofs, o, sl, yf)
    return P


def add_snow(P, m, roofs, o, sl, yf):
    for x0, x1, y0, y1, ym, ze, zr in roofs:
        snow = gable_snow(P, x0, x1, y0, y1, OV, EAVE, PITCH, ym, ze, zr)
    for sx in (-1, 1):
        xe = SC + sx * (SC - SX0 + o - 0.03)
        slab_y("snowStair", P, xe, SZ - (o - 0.03) * sl + 0.22, SC, SR + 0.22, yf - 2.5, SY + 0.37, 0.24, snow)
    snow_cap("snowCanopy", P, SC - 1.7, SC + 1.7, SY + 0.02, SY + 1.3, 2.85, 0.13, snow, inset=0.04)
    for x0, x1, y0, nf in BLOCKS:   # バルコニーの笠木の上
        for f in range(1, nf):
            z = FL * f + 0.08 + 1.05 + 0.12
            box("snowRail", x1 + BD - 0.15, x1 + BD + 0.01, y0 + 0.36, y0 + D - 0.46, z - 0.01, z + 0.07, snow, parent=P)
    snowy_leaves(P, m)
