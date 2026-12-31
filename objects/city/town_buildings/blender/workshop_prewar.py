"""町工場の戦前の姿（pak256_workshop_prewar。1900〜1949 年）の Blender モデル。MIT License。#1696。

tools/blender/run.py が読む。変種の名前と向きの番号は workshop.py と同じ（0〜7。turns.py）。敷地は site_works_prewar.py。
- 体は workshop.py と同じ: 平屋、13 × 10m、壁 4.5m、棟 6.1m（棟は x の向き）。角の形（番号 4〜7）の平面と搬入口の位置も同じ。
- 漆喰の壁に黒ずんだ柱と梁、腰は縦板。赤茶の瓦屋根に、炉のれんがの煙突とよろい戸の越屋根。倉庫より低く、壁が明るいので見分けられる。
- 表（+y）: 引き戸（半分開く）・板戸・格子の窓。左の妻（-x）: 格子の窓と、薪の上の高窓。右の妻（+x）: 格子の窓・はしご・砥石の台。
  裏（-y）: 瓦の下屋と材木・板戸・窓。4 つの面はどの番号でも作る。
- 角の形（corner）は、同じ切妻の棟を L 字に組む。長い棟 A の表が +y の道、奥へ伸びる棟 B の引き戸が +x の道を向く。
- 冬は winter(P)。夜の灯り（LIT・CORNER_LIT）は、今の姿より少ない窓と、戸の脇の灯り。
"""
import parts_old as O
import parts_works_prewar as V
import turns
from common import box, cyl
from parts import bmat, decal_mat, wbox
from parts_industrial import gable
from parts_old import Kit
from parts_roof_planes import beam, ridge_snow, root, winter

CELL = 256
ORIGIN_Y = 192
VARIANTS = turns.variants(("summer", "winter"))

W, D, H, RH = 13.0, 10.0, 4.5, 1.6
OV, EAVE = 0.3, 0.35
X0, X1, Y0, Y1 = -W / 2, W / 2, -D / 2, D / 2
SLOPE = RH / (D / 2)
DOOR = (-3.07, 3.5, 3.2)                               # 引き戸の中心 x・幅・高さ（今の搬入口の所）
WAIST = 1.35                                           # 腰板の上端
SHED = (0.3, 4.7, 2.3, 2.55, 3.55)                     # 裏の下屋: x の両端・奥行き・軒の高さ・壁に付く所の高さ
# 夜に点く窓 {(面, 番号): 灯りの名前}
LIT = {("+y", 0): "warm", ("-x", 2): "warm_dim", ("-y", 0): "warm"}

# 角の形（番号 4 の向き。workshop.py と同じ平面）
AX0, AX1, AY0, AY1 = -8.5, 5.5, -3.5, 5.5
BX0, BX1, BY0 = -2.9, 5.1, -10.0
ASH, BSH = -5.0, -6.3                                  # 引き戸の中心（A は x、B は y）
CORNER_LIT = {("+y", 0): "warm", ("+x", 1): "warm_dim", ("-y", 2): "warm_dim", ("-x", 0): "warm", ("-xB", 0): "warm"}


def build(variant):
    season, n = turns.split(variant)
    P = root("workshop_prewar")
    if season == "winter":
        winter(P)
    m = V.materials(P, frame=(0.44, 0.35, 0.225), door=(0.29, 0.175, 0.090), stone=(0.38, 0.35, 0.29))
    m["wall"] = bmat("v_plaster", (0.66, 0.595, 0.455), P, rough=0.92, spec=0.1, noise=(2.0, 0.06), bump=(50, 0.15), noise2=(0.6, 0.05, 0.35, 0.65),
                     streak=(1.5, 0.12, True), grime=(0.16, 1.2, 2.2))
    m["post"] = bmat("v_post", (0.130, 0.085, 0.052), P, rough=0.88, spec=0.12, noise=(3, 0.12))
    m["waist"] = O.wood("v_waist", (0.235, 0.150, 0.088), P, 0.18)
    m["tile"] = O.shades("v_tile", (0.300, 0.130, 0.078), P, (1.0, 0.84, 1.15, (1.08, 1.12, 1.05), 0.92), rough=0.8, spec=0.18, noise=(2.4, 0.12), noise2=(0.5, 0.08, 0.35, 0.65))
    m["butt"] = bmat("v_tilebutt", (0.115, 0.052, 0.035), P, rough=0.88)
    m["chim"] = V.brick("v_brick", (0.36, 0.150, 0.100), P)[0]
    k = Kit(P, "shop")
    (corner if turns.is_corner(n) else straight)(P, k, m)
    k.done()
    if season == "winter":
        O.whiten(P, "v_plank", "v_crate", "v_batten", "v_sack", "v_ashlar", "o_tub", "o_slab", "v_lumber", "o_bark", "o_ends")
    return turns.turn(P, n)


# ---------- 部品 ----------
def skin(k, m, s, p, a0, a1, posts, seed):
    """壁 1 面の石の基礎・腰の縦板・柱（posts = 中心の並び）と梁"""
    O.stones(k, s, p, a0 - 0.08, a1 + 0.08, 0.0, 0.42, m["slab"], seed, row=0.42)
    k.wall(m["gap"], s, p, a0, a1, 0.0, 0.02, 0.4, WAIST)
    O.boards_v(k, s, p, a0, a1, 0.42, O.flat(WAIST), m["waist"], seed + 10, pitch=0.62, gap=0.1)
    k.wall(m["post"], s, p, a0 - 0.05, a1 + 0.05, 0.0, 0.15, WAIST - 0.02, WAIST + 0.2)
    k.wall(m["post"], s, p, a0 - 0.05, a1 + 0.05, 0.0, 0.14, H - 0.28, H + 0.02)
    for c in posts:
        k.wall(m["post"], s, p, c - 0.14, c + 0.14, 0.0, 0.13, 0.4, H)


def roof(P, m, nm, axis, c, half, a0, a1, seed):
    return O.gable(nm, axis, c, half, a0, a1, H, SLOPE_OF[nm], OV, EAVE, m["tile"], m["butt"], m["tile"][1], m["post"], P, seed, pitch=0.6, col=0.75, lip=0.13, strip=0.12)


SLOPE_OF = {"roof": SLOPE, "roofA": RH / ((AY1 - AY0) / 2), "roofB": RH / ((AY1 - AY0) / 2)}   # 角の形は 2 つの棟で同じ勾配（谷が 45° になる）


def truss(k, m, s, p, c, half, rise):
    """妻の三角の束と斜めの材"""
    q, r = half / 5.0, rise / 1.6
    k.face(m["post"], s, p, [(c - 0.14, H), (c + 0.14, H), (c + 0.14, H + rise - 0.2), (c - 0.14, H + rise - 0.2)], 0.0, 0.13)
    for g in (-1, 1):
        k.face(m["post"], s, p, [(c + g * 2.6 * q, H), (c + g * 2.95 * q, H), (c + g * 0.25, H + 1.25 * r), (c + g * 0.1, H + 1.05 * r)], 0.0, 0.12)


def stains(P, s, p, *cs):
    stain = decal_mat("v_stain", (0.30, 0.24, 0.16), 0.35, 0.0, streaky=0.55)
    for a in cs:
        wbox(P, s, p, a - 0.8, a + 0.8, 0.006, 0.012, WAIST + 0.2, 1.75, stain, name="stain")


def big_door(k, m, s, p, a, w, seed, open_, tuck=False):
    """石の敷居と、引き戸 2 枚"""
    h = DOOR[2]
    k.wall(m["post"], s, p, a - w / 2 - 0.22, a + w / 2 + 0.22, 0.0, 0.10, 0.0, h + 0.25)
    V.sliding_pair(k, m, s, p, a, w, 0.1, h, m["door"], seed, open_, goods=True, tuck=tuck)
    k.wall(m["ashlar"], s, p, a - w / 2, a + w / 2, 0.0, 0.5, 0.0, 0.1)


def trestle(P, m, x, y):
    """馬（作業台の脚）に載せた丸太"""
    for dx in (-1.2, 1.2):
        for d in (-0.42, 0.42):
            beam("trestle", (x + dx, y + d * 1.2, 0.0), (x + dx, y - d * 0.5, 0.85), 0.16, 0.16, m["batten"], P)
    cyl("trunk", x, y, 1.05, 0.30, 3.9, "x", m["bark"], verts=14, parent=P)
    for dx in (-1.96, 1.96):
        cyl("trunkend", x + dx, y, 1.05, 0.26, 0.04, "x", m["ends"][0], verts=14, parent=P)


def grindstone(P, k, m, x, y):
    """足踏みの砥石: 木の台と石の輪（輪の面は +x・-x を向く）"""
    for dy in (-0.42, 0.42):
        k.box(m["batten"], x - 0.32, x + 0.32, y + dy - 0.08, y + dy + 0.08, 0.0, 0.72)
    k.box(m["batten"], x - 0.38, x - 0.24, y - 0.7, y + 0.7, 0.66, 0.82)
    k.box(m["batten"], x + 0.24, x + 0.38, y - 0.7, y + 0.7, 0.66, 0.82)
    cyl("grind", x, y, 0.86, 0.52, 0.22, "x", m["ashlar"], verts=20, parent=P)
    cyl("grindhub", x, y, 0.86, 0.11, 0.9, "x", m["iron"], verts=10, parent=P)


# ---------- 番号 0〜3 ----------
def straight(P, k, m):
    box("wall", X0, X1, Y0, Y1, 0.25, H, m["wall"], parent=P)
    gable("gable", "x", X0, X1, Y0, Y1, H, H + RH, m["wall"], P)
    ex, ey = (X0 + 0.12, X1 - 0.12), (Y0 + 0.12, Y1 - 0.12)
    skin(k, m, "+y", Y1, X0, X1, (*ex, -0.95, 1.0, 3.6), 30)
    skin(k, m, "-y", Y0, X0, X1, (*ex, -3.65, -1.35, 0.1, 4.75), 31)
    skin(k, m, "+x", X1, Y0, Y1, (*ey, -1.75, 1.75), 32)
    skin(k, m, "-x", X0, Y0, Y1, (*ey, -1.75, 1.75), 33)
    zr = roof(P, m, "roof", "x", 0.0, D / 2, X0, X1, 4)
    V.stack(P, k, m["chim"], m, -3.6, -1.7, 1.15, 1.15, 4.8, 8.0, 1)                       # 炉の煙突（今の町工場には無い。棟より約 2m 高い）
    V.monitor(P, k, m, "x", 0.0, 0.9, 4.1, 0.78, zr - 0.35, zr + 0.74, m["tile"], m["butt"], 51)
    # 表
    big_door(k, m, "+y", Y1, DOOR[0], DOOR[1], 12, 0.75)
    V.plank_door(k, m, "+y", Y1, 0.03, 1.0, 2.2, mats=m["door"])
    for i, a in enumerate((2.3, 5.0)):
        V.lattice(k, m, "+y", Y1, a, 1.95, 1.9, 1.35, 4, 2, LIT.get(("+y", i)))
    O.lantern(k, m, "+y", Y1, -0.95, 2.75, "warm")
    # 妻
    for s, p in (("-x", X0), ("+x", X1)):
        truss(k, m, s, p, 0.0, D / 2, RH)
        for i, a in enumerate((-3.35, 3.35)):
            V.lattice(k, m, s, p, a, 2.0, 1.7, 1.35, 3, 2, LIT.get((s, i)))
        V.lattice(k, m, s, p, 0.0, 2.95, 1.9, 0.75, 4, 1, LIT.get((s, 2)))
        stains(P, s, p, -3.35, 3.35)
    O.ladder(k, m["frame"], "+x", X1, -1.55, 1.55, 1.75, d=0.16)
    rear(P, k, m)
    yard(P, k, m)


def rear(P, k, m):
    """裏（-y）: 瓦の下屋（下に材木と炭俵）・板戸・窓"""
    s, p = "-y", Y0
    V.lattice(k, m, s, p, -5.0, 1.95, 1.9, 1.35, 4, 2, LIT.get((s, 0)))
    V.plank_door(k, m, s, p, -2.5, 1.0, 2.2, mats=m["door"])
    V.lattice(k, m, s, p, 5.6, 1.95, 0.95, 1.35, 2, 2)
    x0, x1, d, z0, z1 = SHED
    yo = p - d
    for x in (x0 + 0.12, (x0 + x1) / 2, x1 - 0.12):
        k.box(m["post"], x - 0.12, x + 0.12, yo + 0.18, yo + 0.42, 0.0, z0)
        k.box(m["slab"][1], x - 0.24, x + 0.24, yo + 0.06, yo + 0.54, 0.0, 0.16)
    k.box(m["post"], x0 - 0.1, x1 + 0.1, yo + 0.2, yo + 0.4, z0 - 0.26, z0 - 0.02)
    O.shed("leanto", [(x0 - 0.25, yo, z0), (x1 + 0.25, yo, z0), (x1 + 0.25, p, z1), (x0 - 0.25, p, z1)], m["tile"], m["butt"], m["post"], P, 81,
           pitch=0.6, col=0.75, lip=0.12, strip=0.12)
    V.lumber(P, k, m, x0 + 0.35, x1 - 1.55, yo + 0.65, p - 0.35, 0.0, 4, 15)
    V.sacks(P, m, x1 - 0.8, p - 0.95, 0.0, 3, "x", 9)
    O.barrel(P, m, -1.1, p - 0.7, 0.46, 1.1)
    V.crate(P, k, m, -4.6, p - 0.8, 0.0, 1.05, 0.9, 1)
    V.crate(P, k, m, -5.8, p - 0.75, 0.0, 0.9, 0.7, 0)


def yard(P, k, m):
    """外の物: 薪・材木・丸太を載せた台・砥石・樽・木箱"""
    O.logs(P, m, X0 - 1.15, X0 - 0.2, -1.55, 1.55, 0.0, 6, 6, r=0.19, axis="x", face=-1, thick=True)
    V.lumber(P, k, m, -10.4, -8.4, -4.6, -0.9, 0.0, 4, 5, "y")
    for y in (2.5, 3.5):
        O.barrel(P, m, X0 - 0.75, y, 0.46, 1.1)
    trestle(P, m, 2.8, 7.6)
    V.crate(P, k, m, -7.35, 4.6, 0.0, 1.0, 0.85, 0)
    V.crate(P, k, m, 5.6, 6.3, 0.0, 1.05, 0.9, 1)
    grindstone(P, k, m, X1 + 1.0, 0.0)
    O.barrel(P, m, X1 + 0.75, -2.2, 0.46, 1.1)
    V.crate(P, k, m, X1 + 0.8, 3.2, 0.0, 1.0, 0.85, 2)


# ---------- 角の形（番号 4〜7） ----------
def corner(P, k, m):
    """番号 4 の向き（+y と +x が道）で作る"""
    q = SLOPE_OF["roofA"]
    ya, xb = (AY0 + AY1) / 2, (BX0 + BX1) / 2
    rb = q * (BX1 - BX0) / 2                             # B の棟の立ち上がり（A より 0.18m 低い）
    yv = ya - (RH - rb) / q                              # B の棟が A の裏の斜面に当たる所
    box("wallA", AX0, AX1, AY0, AY1, 0.25, H, m["wall"], parent=P)
    box("wallB", BX0, BX1, BY0, AY0 + 0.3, 0.25, H - 0.005, m["wall"], parent=P)
    gable("gableA", "x", AX0, AX1, AY0, AY1, H, H + RH, m["wall"], P)
    gable("gableB", "y", BY0, AY0, BX0, BX1, H, H + rb, m["wall"], P)
    skin(k, m, "+y", AY1, AX0, AX1, (AX0 + 0.12, -2.8, -0.85, 2.2, AX1 - 0.12), 30)
    skin(k, m, "+x", AX1, AY0, AY1, (AY0 + 0.12, -0.25, 2.2, AY1 - 0.12), 31)
    skin(k, m, "-x", AX0, AY0, AY1, (AY0 + 0.12, -0.25, 2.2, AY1 - 0.12), 32)
    skin(k, m, "-y", AY0, AX0, BX0, (AX0 + 0.12, -5.5, BX0 - 0.2), 33)
    skin(k, m, "+x", BX1, BY0, AY0, (BY0 + 0.12, AY0 - 0.2), 34)
    skin(k, m, "-x", BX0, BY0, AY0, (BY0 + 0.12, -6.1, AY0 - 0.2), 35)
    skin(k, m, "-y", BY0, BX0, BX1, (BX0 + 0.12, -0.15, 2.35, BX1 - 0.12), 36)
    zr = roof(P, m, "roofA", "x", ya, (AY1 - AY0) / 2, AX0, AX1, 4)
    zb = roof(P, m, "roofB", "y", xb, (BX1 - BX0) / 2, BY0, yv - OV, 7)
    beam("roofB_ridge2", (xb, yv - 0.1, zb + 0.14), (xb, yv + 0.62, zb + 0.14), 0.5, 0.24, m["tile"][1], P)   # B の棟の瓦を A の斜面に当たる所まで
    ridge_snow((xb, yv - 0.2, zb), (xb, yv + 0.5, zb), P, 0.34)
    ze, yj = H - q * EAVE, AY0 - EAVE
    for x in (BX0 - EAVE, BX1 + EAVE):                   # 谷の板
        beam("valley", (x, yj, ze), (xb, yv, zb), 0.32, 0.08, m["butt"], P, 0.13)
    V.stack(P, k, m["chim"], m, -6.4, -0.7, 1.15, 1.15, 4.8, 8.0, 1)
    V.monitor(P, k, m, "x", ya, -4.7, -1.5, 0.78, zr - 0.35, zr + 0.74, m["tile"], m["butt"], 51)
    # A の表（+y）
    big_door(k, m, "+y", AY1, ASH, DOOR[1], 12, 0.75)
    V.plank_door(k, m, "+y", AY1, -1.83, 1.0, 2.2, mats=m["door"])
    for i, a in enumerate((0.68, 3.8)):
        V.lattice(k, m, "+y", AY1, a, 1.95, 1.9, 1.35, 4, 2, CORNER_LIT.get(("+y", i)))
    O.lantern(k, m, "+y", AY1, -0.85, 2.75, "warm")
    # A の両端の妻
    for s, p in (("+x", AX1), ("-x", AX0)):
        truss(k, m, s, p, ya, (AY1 - AY0) / 2, RH)
        for i, a in enumerate((-1.75, 3.75)):
            V.lattice(k, m, s, p, a, 2.0, 1.7, 1.35, 3, 2, CORNER_LIT.get((s, i)))
        V.lattice(k, m, s, p, 0.98, 2.95, 1.7, 0.75, 4, 1)
        stains(P, s, p, -1.75, 3.75)
    # B: +x の引き戸と窓、-y の妻、中庭の側の窓
    big_door(k, m, "+x", BX1, BSH, 3.0, 22, 0.8, tuck=True)
    V.lattice(k, m, "+x", BX1, -8.95, 1.95, 0.95, 1.35, 2, 2)
    truss(k, m, "-y", BY0, xb, (BX1 - BX0) / 2, rb)
    for i, a in ((2, -1.5), (3, 3.7)):
        V.lattice(k, m, "-y", BY0, a, 2.0, 1.6, 1.35, 3, 2, CORNER_LIT.get(("-y", i)))
    V.lattice(k, m, "-y", BY0, 1.1, 2.95, 1.7, 0.75, 4, 1)
    stains(P, "-y", BY0, -1.5, 3.7)
    V.lattice(k, m, "-x", BX0, -8.0, 1.95, 1.9, 1.35, 4, 2, CORNER_LIT.get(("-xB", 0)))
    V.lattice(k, m, "-x", BX0, -4.95, 1.95, 1.1, 1.35, 2, 2)
    # A の裏（中庭の側）
    V.lattice(k, m, "-y", AY0, -7.0, 1.95, 1.7, 1.35, 3, 2)
    V.plank_door(k, m, "-y", AY0, -4.4, 1.0, 2.2, mats=m["door"])
    # 外の物
    O.logs(P, m, AX0 - 1.15, AX0 - 0.2, -0.55, 2.55, 0.0, 6, 6, r=0.19, axis="x", face=-1, thick=True)
    V.lumber(P, k, m, -8.6, -4.7, -9.4, -7.6, 0.0, 4, 5)
    trestle(P, m, 3.0, 8.2)
    for x, y in ((AX1 + 0.75, 1.0), (AX1 + 0.75, 2.0), (AX0 - 0.75, 3.6)):
        O.barrel(P, m, x, y, 0.46, 1.1)
    grindstone(P, k, m, 8.3, 0.6)
    V.crate(P, k, m, AX1 + 0.8, -2.0, 0.0, 1.05, 0.9, 1)
    V.crate(P, k, m, BX1 + 0.8, -9.3, 0.0, 1.0, 0.85, 0)
    V.crate(P, k, m, 1.1, BY0 - 0.6, 0.0, 0.85, 0.75, 2)
    V.crate(P, k, m, -3.75, -5.0, 0.0, 1.0, 0.85, 0)
