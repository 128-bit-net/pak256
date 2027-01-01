"""商店の戦前の姿（pak256_shop_prewar。1900〜1949 年）の Blender モデル。MIT License。#1701。

tools/blender/run.py が読む。変種の名前と向きの番号は shop.py と同じ（使うのは 0〜3）。敷地は site_shops_prewar.py。
- 体は shop.py と同じ: 幅 11m（x）× 奥行き 8m（y）、2 階建ての壁 7m、縁の上端 7.5m。クリーム色の壁・赤白の縞の庇・濃い緑の看板も同じ。
- 縁の内側に低い寄棟の瓦屋根（棟 8.8m。縁の奥の角より上へは出ない）と、れんがの煙突 2 本。角の石・帯・軒の歯形・緑の鎧戸。
- 表（+y）: 濃い緑の木の店先（付け柱・腰の鏡板・商品を並べた窓・ガラス入りの木の戸）、店先の果物と野菜の台、腕木の看板。右（+x）: 窓・地下の物置の扉・樽。
  裏（-y）: 瓦の小庇の板戸と灯り・荷の引き戸・木のベランダ・手引きの荷車。左（-x）: 木の外階段・薪・雨水の樽。
- 冬は winter(P)。室外機・巻き上げシャッター・段ボールは置かない。
"""
import parts_old as O
import parts_works_prewar as V
import turns
from common import box, cyl, light_mat
from parts import bmat, decal_mat, flat_shade_caps, slab, snow_cap, wbox
from parts_old import Kit
from parts_roof_planes import beam, ridge_snow, root, snow_of, winter
from parts_town_b import awning, parapet_ring, sign_board

CELL = 256
ORIGIN_Y = 192
VARIANTS = turns.variants(("summer", "winter"))   # <季節>_<配置の番号>。使うのは 0〜3（render_buildings.py の FOUR）

W, D, H, TOP = 11.0, 8.0, 7.0, 7.5
X0, X1, Y0, Y1 = -W / 2, W / 2, -D / 2, D / 2
PAR_T, PAR_OUT = 0.25, 0.03
F1, F2 = 1.25, 4.45                       # 窓の下端（1 階・2 階）
WW, WH = 1.1, 1.5
EAVE, PITCH = (4.95, 3.45, 7.12), 0.5     # 瓦屋根の軒（x・y の半分の幅と高さ）・勾配
DOOR = -1.9                               # 店の戸の中心（敷地の道と同じ）
# 窓: (面, 中心, 下端, 幅, 高さ, 鎧戸, 灯り)
WINS = (("+y", -3.3, F2, WW, WH, True, "warm"), ("+y", 0.0, F2, WW, WH, True, None), ("+y", 3.3, F2, WW, WH, True, None),
        ("+x", -1.85, F1, WW, WH, True, "warm"), ("+x", 1.85, F1, WW, WH, True, None),
        ("+x", -1.85, F2, WW, WH, True, None), ("+x", 1.85, F2, WW, WH, True, None),
        ("-y", -1.35, F1, 1.7, 1.35, False, "warm"), ("-y", -3.42, F2, WW, WH, True, None), ("-y", -0.42, F2, WW, WH, True, None),
        ("-y", 2.6, 3.8, 1.5, 2.1, False, "warm"),
        ("-x", -2.9, F1, 0.9, 1.1, False, None), ("-x", 1.6, F2, WW, WH, True, "warm"))
# 外階段（shop.py と同じ所）: 上り口と踊り場の y・踊り場の端の y・高さ・幅・段の数
ST_Y0, ST_Y1, ST_Y2, ST_Z, ST_W, ST_N = 2.5, -2.1, -3.75, 3.7, 1.2, 15
BALC = (0.95, 4.25, 3.45, 1.1)            # ベランダ（x0, x1, 床の下端, 出）
FACE = {"+y": Y1, "-y": Y0, "+x": X1, "-x": X0}


def build(variant):
    season, n = turns.split(variant)
    P = root("shop_prewar")
    if season == "winter":
        winter(P)
    m = V.materials(P, frame=(0.42, 0.30, 0.175), door=(0.075, 0.155, 0.105), stone=(0.47, 0.43, 0.345))
    m["trim"] = bmat("w_trim", (0.76, 0.71, 0.58), P, rough=0.7, spec=0.2, noise=(4, 0.05))
    m["wall"] = bmat("w_wall", (0.85, 0.70, 0.46), P, rough=0.9, spec=0.15, noise=(2.2, 0.05), bump=(60, 0.12), streak=(1.6, 0.08, True), grime=(0.16, 0.3, 1.4))
    m["dress"] = bmat("w_dress", (0.60, 0.53, 0.41), P, rough=0.88, spec=0.15, noise=(2.5, 0.07), streak=(1.5, 0.12, True))
    m["green"] = bmat("w_green", (0.040, 0.125, 0.080), P, rough=0.5, spec=0.3, noise=(4, 0.08))
    m["green_hi"] = bmat("w_green_hi", (0.085, 0.225, 0.150), P, rough=0.5, spec=0.3, noise=(4, 0.08))
    m["cream"] = bmat("w_cream", (0.74, 0.66, 0.46), P, rough=0.5, noise=(3, 0.04))
    m["gilt"] = bmat("w_gilt", (0.62, 0.41, 0.10), P, rough=0.45, spec=0.4)
    m["varnish"] = bmat("w_varnish", (0.26, 0.105, 0.045), P, rough=0.5, spec=0.3, noise=(4, 0.10))
    m["gut"] = bmat("w_gutter", (0.30, 0.285, 0.24), P, rough=0.6, spec=0.3)
    m["sash"] = bmat("w_sash", (0.43, 0.37, 0.26), P, rough=0.7, spec=0.15, noise=(4, 0.05))      # 窓の枠と桟。壁より明るい白にすると、昼に白い十字が目立つ
    m["cur"] = bmat("w_curtain", (0.27, 0.24, 0.19), P, rough=0.9)
    m["tile"] = O.shades("w_tile", (0.300, 0.130, 0.078), P, (1.0, 0.88, 1.12, (1.06, 1.12, 1.05), 0.94), rough=0.85, spec=0.1, noise=(2.4, 0.08))
    m["butt"] = bmat("w_tilebutt", (0.205, 0.090, 0.056), P, rough=0.88)      # 段の影。暗く太いと、等倍で板張りに見える
    m["chim"] = V.brick("w_brick", (0.36, 0.150, 0.100), P)[0]
    k = Kit(P, "shop")
    shell(P, k, m)
    roof(P, k, m)
    openings(P, k, m)
    front(P, k, m)
    right(P, k, m)
    if n:                                                                   # 番号 0 では見えない
        rear(P, k, m)
        left(P, k, m)
    k.done()
    if season == "winter":
        O.whiten(P, "v_plank", "v_crate", "v_batten", "v_sack", "v_ashlar", "o_tub", "o_slab", "o_bark", "o_ends", "w_produce")
    return turns.turn(P, n)


# ---------- 体 ----------
def shell(P, k, m):
    """壁・石の基礎・角の石・1 階と 2 階の間の帯・軒の帯と歯形・屋上の縁"""
    box("wall", X0, X1, Y0, Y1, 0.25, H, m["wall"], parent=P)
    for s, (a0, a1) in {"+y": (X0, X1), "-y": (X0, X1), "+x": (Y0, Y1), "-x": (Y0, Y1)}.items():
        p, e = FACE[s], 0.05 if s[1] == "y" else 0.0
        O.stones(k, s, p, a0 - e, a1 + e, 0.0, 0.42, m["slab"], 30 + ord(s[0]) + ord(s[1]), row=0.42)
        for i in range(12):                                                 # 角の石。長い石が 2 つの面で互い違いになる
            w = 0.78 if (i % 2 == 0) == (s[1] == "y") else 0.48
            z = 0.44 + 0.505 * i
            for lo, hi in ((a0, a0 + w), (a1 - w, a1)):                     # 角から外へは出さない（輪郭がのこぎりの歯に見える）
                k.wall(m["dress"], s, p, lo, hi, 0.0, 0.015, z, z + 0.45)
        g = 0.10 if s[1] == "y" else 0.0
        k.wall(m["dress"], s, p, a0 - g, a1 + g, 0.0, 0.10, 3.94, 4.12)
        g = 0.16 if s[1] == "y" else 0.0
        k.wall(m["dress"], s, p, a0 - g, a1 + g, 0.0, 0.16, 6.80, 7.0)
        V.dentils(k, m["dress"], s, p, a0 + 0.1, a1 - 0.1, 6.56, d=-0.05, w=0.42, h=0.25, pitch=0.84)
    caps = parapet_ring(P, X0, X1, Y0, Y1, H, TOP, PAR_T, PAR_OUT, m["dress"], m["trim"])
    if snow_of(P):
        for c in caps:
            snow_cap("snowCap", P, *c, TOP, 0.10, snow_of(P), inset=0.02, bevel=0.03)


def roof(P, k, m):
    """縁の内側の寄棟の瓦屋根（軒の外は鉛の樋の面）と煙突"""
    i = PAR_T - PAR_OUT - 0.01
    box("gutter", X0 + i, X1 - i, Y0 + i, Y1 - i, H - 0.05, H + 0.06, snow_of(P) or m["lead"], parent=P)
    a, b, ze = EAVE
    zr = ze + b * PITCH
    r = (a - b, 0.0, zr)
    l_ = (b - a, 0.0, zr)
    c = ((-a, -b, ze), (a, -b, ze), (a, b, ze), (-a, b, ze))
    for j, pts in enumerate(([c[0], c[1], r, l_], [c[1], c[2], r], [c[2], c[3], l_, r], [c[3], c[0], l_])):
        O.patch_roof(f"roof{j}", pts, m["tile"], m["butt"], P, 11 + j, pitch=0.38, col=0.42, lip=0.07, strip=0.10)
    for q, t in zip(c, (l_, r, r, l_)):
        beam("hip", q, t, 0.34, 0.24, m["tile"][1], P, 0.14)
        ridge_snow(q, t, P)
    beam("ridge", l_, r, 0.44, 0.26, m["tile"][1], P, 0.16)
    ridge_snow(l_, r, P, 0.34)
    V.stack(P, k, m["chim"], m, -3.5, -1.7, 1.5, 0.95, 7.2, 9.55, 2)
    V.stack(P, k, m["chim"], m, 3.9, 0.9, 0.95, 0.95, 7.2, 9.1, 1)


def openings(P, k, m):
    """窓・鎧戸・石のまぐさ・カーテン・窓の下の染み"""
    stain = decal_mat("w_stain", (0.40, 0.34, 0.26), 0.40, 0.0, streaky=0.55)
    for s, a, z, w, h, shut, lit in WINS:
        p = FACE[s]
        O.window(k, {**m, "trim": m["sash"]}, s, p, a, z, w, h, (m["green"], m["green_hi"]) if shut else None, lit=lit)
        k.wall(m["dress"], s, p, a - w / 2 - 0.28, a + w / 2 + 0.28, 0.0, 0.17, z + h + 0.15, z + h + 0.38)
        if not lit:
            for e in (-1, 1):
                k.wall(m["cur"], s, p, *sorted((a + e * w / 2, a + e * (w / 2 - 0.20))), 0.0, 0.157, z + 0.1, z + h)
        if z == F2 and s != "+y" or s == "+x":
            wbox(P, s, p, a - 0.7, a + 0.7, 0.006, 0.012, z - 1.0 if z > 2 else 0.45, z - 0.25, stain, name="stain")


def pipe(k, m, s, p, a, z0):
    """細い縦樋（壁に近い灰。黒くて太いと、窓より先に目に入る）"""
    k.wall(m["gut"], s, p, a - 0.07, a + 0.07, 0.02, 0.17, z0, H - 0.75)
    k.wall(m["gut"], s, p, a - 0.17, a + 0.17, 0.0, 0.28, H - 0.85, H - 0.55)


# ---------- 表（+y） ----------
def pane(k, m, glass, goods, a0, a1, items):
    """店の窓 1 枚: ガラス（下・上）と、並べた商品 items = ((位置 0〜1, 幅, 高さ, 色の番号), ...)。内側だけが夜に光る"""
    z0, zm, z1 = 0.99, 2.05, 2.8
    k.wall(glass[0], "+y", Y1, a0, a1, 0.0, 0.075, z0, zm)
    k.wall(glass[1], "+y", Y1, a0, a1, 0.0, 0.075, zm, z1)
    k.wall(light_mat(glass[0], "warm"), "+y", Y1, a0 + 0.22, a1 - 0.22, 0.0, 0.08, 1.12, 1.86)
    for t, w, h, c in items:
        q = a0 + 0.24 + (a1 - a0 - 0.48) * t
        k.wall(light_mat(goods[c], "floor"), "+y", Y1, q - w / 2, q + w / 2, 0.0, 0.088, 1.12, 1.12 + h)


def front(P, k, m):
    """木の店先・縞の庇・看板・店先の台"""
    s, y = "+y", Y1
    glass = (bmat("w_sglass_lo", (0.15, 0.165, 0.165), P, rough=0.1, spec=0.5), bmat("w_sglass_hi", (0.27, 0.32, 0.35), P, rough=0.1, spec=0.5))
    goods = [bmat(f"w_goods{i}", c, P, rough=0.7, noise=(12, 0.12)) for i, c in enumerate(
        ((0.42, 0.11, 0.06), (0.10, 0.20, 0.30), (0.52, 0.36, 0.11), (0.12, 0.25, 0.12), (0.58, 0.52, 0.40)))]
    k.wall(m["green"], s, y, -4.72, 4.72, 0.0, 0.06, 0.2, 3.35)
    bays = [(-4.55, -3.05, (0.24, 0.5, 0.52, 2), (0.76, 0.45, 0.34, 0))]
    w = (4.55 + 0.75) / 3
    rows = (((0.2, 0.5, 0.36, 4), (0.72, 0.6, 0.58, 1)), ((0.26, 0.55, 0.6, 0), (0.78, 0.48, 0.38, 2)), ((0.22, 0.48, 0.42, 3), (0.72, 0.62, 0.55, 4)))
    bays += [(-0.75 + w * i + 0.06, -0.75 + w * (i + 1) - 0.06, *rows[i]) for i in range(3)]
    for a0, a1, *items in bays:
        k.wall(m["green_hi"], s, y, a0 + 0.14, a1 - 0.14, 0.0, 0.10, 0.44, 0.78)          # 腰の鏡板
        pane(k, m, glass, goods, a0, a1, items)
    for a0, a1 in ((-4.7, -2.9), (-0.9, 4.7)):
        k.wall(m["cream"], s, y, a0, a1, 0.0, 0.26, 0.86, 0.98)                           # 窓の台
    for a in (-4.68, -2.92, -0.88, 4.68):                                                 # 付け柱
        k.wall(m["green"], s, y, a - 0.15, a + 0.15, 0.0, 0.28, 0.15, 3.35)
        k.wall(m["green_hi"], s, y, a - 0.19, a + 0.19, 0.0, 0.33, 0.15, 0.55)
    # 両開きの木の戸（上半分はガラス）・石の段
    k.wall(m["void"], s, y, DOOR - 0.84, DOOR + 0.84, 0.0, 0.07, 0.28, 2.9)
    for e in (-1, 1):
        lo, hi = sorted((DOOR + e * 0.03, DOOR + e * 0.80))
        k.wall(m["varnish"], s, y, lo, hi, 0.0, 0.12, 0.28, 2.5)
        k.wall(light_mat(glass[1], "entrance"), s, y, lo + 0.17, hi - 0.17, 0.0, 0.135, 1.12, 2.3)
    k.wall(m["ashlar"], s, y, DOOR - 1.0, DOOR + 1.0, 0.0, 0.95, 0.0, 0.27)
    awning(P, s, y, -4.97, 4.97, 3.36, 1.1, 0.55, 9, bmat("w_awn_red", (0.52, 0.05, 0.035), P, rough=0.85, spec=0.2, noise=(3, 0.04)),
           bmat("w_awn_white", (0.78, 0.74, 0.64), P, rough=0.85, spec=0.2, noise=(3, 0.04)), bulge=0.07, valance=0.22, scallop=0.12)
    sign_board(P, s, y, -4.75, 4.75, 3.38, 3.95, m["cream"], m["green"], out=0.18, inset=(0.2, 0.12))
    k.wall(m["dress"], s, y, -4.95, 4.95, 0.0, 0.30, 3.95, 4.11)
    # 腕木の看板（2 階の窓の間）: 緑の板に金の丸
    a = 1.65
    k.wall(m["iron"], s, y, a - 0.06, a + 0.06, 0.0, 1.15, 5.72, 5.84)
    k.wall(m["green"], s, y, a - 0.07, a + 0.07, 0.25, 1.1, 4.88, 5.66)
    for e in (-1, 1):
        flat_shade_caps([cyl("disc", a + e * 0.08, y + 0.675, 5.27, 0.30, 0.04, "x", m["gilt"], verts=16, parent=P)])
    # 店先の台に、果物と野菜の木箱
    k.box(m["batten"], 0.35, 3.85, y + 0.42, y + 1.12, 0.10, 0.36)
    for i, c in enumerate(((0.50, 0.075, 0.035), (0.17, 0.30, 0.075), (0.58, 0.33, 0.05), (0.40, 0.29, 0.15))):
        x = 0.42 + 0.86 * i
        k.box(m["crate"][i % 3], x, x + 0.78, y + 0.44, y + 1.14, 0.36, 0.60)
        k.box(bmat(f"w_produce{i}", c, P, rough=0.75, noise=(9, 0.35), bump=(6, 0.8)), x + 0.09, x + 0.69, y + 0.52, y + 1.06, 0.6, 0.68)
    O.barrel(P, m, -3.85, y + 0.62, 0.40, 0.95)


# ---------- 右（+x） ----------
def right(P, k, m):
    """縦樋・地下の物置の斜めの扉・樽と木箱"""
    s, x = "+x", X1
    pipe(k, m, s, x, 0.0, 0.3)
    for y in (1.12, 1.87):                                                  # 扉 2 枚
        q = ((x, 0.72), (x + 1.25, 0.28), (x + 1.25, 0.0), (x, 0.0))
        k.prism(m["ashlar"], [(a, 1.0, z - 0.05 if z else 0.0) for a, z in q], [(a, 2.7, z - 0.05 if z else 0.0) for a, z in q])
        k.prism(m["green"], [(a, y, z + 0.02 if z else 0.1) for a, z in q], [(a, y + 0.71, z + 0.02 if z else 0.1) for a, z in q])
    O.barrel(P, m, x + 0.6, -3.1, 0.42, 1.0)
    V.crate(P, k, m, x + 0.62, -2.0, 0.0, 0.95, 0.72, 1)


# ---------- 裏（-y） ----------
def rear(P, k, m):
    """板戸と瓦の小庇・荷の引き戸・木のベランダ・荷"""
    s, y = "-y", Y0
    V.plank_door(k, m, s, y, -3.85, 1.0, 2.15, mats=m["door"])
    V.bracket_hood(P, k, m, s, y, -3.85, 1.9, 2.85, 1.0, m["tile"], m["butt"], drop=0.45)
    O.lantern(k, m, s, y, -2.72, 2.15, "warm")
    x0, x1, z, d = BALC
    V.sliding_pair(k, m, s, y, 2.6, 2.7, 0.15, 2.65, m["door"], 21, 0.6, goods=True)
    k.wall(m["ashlar"], s, y, 0.4, 4.0, 0.0, 0.7, 0.0, 0.16)
    k.wall(m["plank"][0], s, y, x0, x1, 0.0, d, z, z + 0.16)
    k.wall(m["frame"], s, y, x0 - 0.04, x1 + 0.04, d - 0.06, d + 0.08, z - 0.08, z + 0.2)
    for a in (x0 + 0.15, x1 - 0.15):                                        # 腕木
        k.wall(m["frame"], s, y, a - 0.11, a + 0.11, 0.0, d - 0.06, z - 0.22, z)
        beam("brace", (a, y - 0.05, z - 1.0), (a, y - d + 0.12, z - 0.12), 0.18, 0.18, m["frame"], P)
    for a0, a1, d0, d1 in ((x0, x1, d - 0.1, d + 0.06), (x0, x0 + 0.14, 0.0, d - 0.1), (x1 - 0.14, x1, 0.0, d - 0.1)):
        k.wall(m["trim"], s, y, a0, a1, d0, d1, z + 0.98, z + 1.12)
    n = 7
    for i in range(n):                                                      # 手すり子（2px の間を空ける）
        a = x0 + 0.1 + (x1 - x0 - 0.2) * i / (n - 1)
        k.wall(m["trim"], s, y, a - 0.09, a + 0.09, d - 0.07, d + 0.03, z + 0.16, z + 1.0)
    O.cap(P, x0 + 0.05, x1 - 0.05, y - d + 0.1, y - 0.15, z + 0.16, 0.12)
    pipe(k, m, s, y, 4.56, 0.3)
    V.crate(P, k, m, -2.0, y - 0.72, 0.0, 1.0, 0.8, 0)
    V.crate(P, k, m, -0.85, y - 0.68, 0.0, 0.85, 0.65, 2)
    O.barrel(P, m, 4.85, y - 0.62, 0.42, 1.0)
    V.wagon(P, k, m, 2.5, -7.6, "x", 2.4, 1.25, "sacks", -1)


# ---------- 左（-x） ----------
def left(P, k, m):
    """木の外階段・2 階の板戸と瓦の小庇・階段の下の薪・雨水の樽"""
    s, x = "-x", X0
    tread = m["plank"][0]
    run, rise = (ST_Y0 - ST_Y1) / ST_N, ST_Z / ST_N
    for i in range(ST_N - 1):
        z = rise * (i + 1)
        k.wall(tread, s, x, ST_Y0 - run * (i + 1), ST_Y0 - run * i, 0.1, ST_W - 0.09, max(0.0, z - 0.28), z)
    k.wall(tread, s, x, ST_Y2, ST_Y1, 0.0, ST_W - 0.09, ST_Z - 0.16, ST_Z)
    out = x - ST_W
    slab("stringer", out, out + 0.12, ST_Y0 + 0.05, ST_Y1, 0.05, ST_Z - 0.1, 0.34, m["frame"], P)
    slab("handrail", out, out + 0.12, ST_Y0, ST_Y1, 1.05, ST_Z + 0.95, 0.15, m["frame"], P)
    for z0, z1 in ((ST_Z - 0.28, ST_Z + 0.02), (ST_Z + 0.88, ST_Z + 1.03)):
        k.wall(m["frame"], s, x, ST_Y2, ST_Y1, ST_W - 0.12, ST_W, z0, z1)
        k.wall(m["frame"], s, x, ST_Y2, ST_Y2 + 0.12, 0.0, ST_W - 0.12, z0, z1)
    for i in range(5):                                                      # 手すりの柱
        y = ST_Y0 - 0.1 - (ST_Y0 - ST_Y1 - 0.15) * i / 4
        z = ST_Z * (ST_Y0 - y) / (ST_Y0 - ST_Y1)
        k.wall(m["frame"], s, x, y - 0.08, y + 0.08, ST_W - 0.11, ST_W - 0.01, z, z + 1.0)
    for y in (ST_Y2, ST_Y1 - 0.2):
        k.wall(m["frame"], s, x, y, y + 0.2, ST_W - 0.2, ST_W + 0.01, 0.0, ST_Z + (1.0 if y == ST_Y2 else -0.1))
    a = -2.95
    k.wall(m["trim"], s, x, a - 0.66, a + 0.66, 0.0, 0.12, ST_Z, ST_Z + 2.2)
    O.boards_v(k, s, x - 0.12, a - 0.5, a + 0.5, ST_Z, O.flat(ST_Z + 2.05), m["door"], 5, pitch=0.36, gap=0.05)
    k.wall(m["glass_hi"], s, x, a - 0.27, a + 0.27, 0.0, 0.23, ST_Z + 1.3, ST_Z + 1.8)
    V.bracket_hood(P, k, m, s, x, a, 1.5, 6.05, 0.85, m["tile"], m["butt"], drop=0.38)
    O.logs(P, m, x - 0.95, x - 0.1, -1.95, 0.15, 0.0, 4, 6, r=0.19, axis="x", face=-1)
    pipe(k, m, s, x, 3.08, 1.1)
    O.barrel(P, m, x - 0.6, 3.3, 0.44, 1.1)
