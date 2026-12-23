"""商店（pak256_shop）の Blender モデル。MIT License。

tools/blender/run.py が読む（docs/blender-art.md の「モデルの決まり」）。変種は summer（夏）と winter（冬。屋上に雪）。
夜の灯り（店先・1 階の窓・2 階の一部）は tools/lights.py。
- 大きさと位置は Blender にする前の PIL の絵（当時の draw_buildings.py の draw_shop）と同じ: 幅 11m（x）× 奥行き 8m（y）、2 階建ての壁 7m、
  屋上の縁まで 7.5m。中心は原点。平らな屋根。画面の左の面（+y）が店先（ショーウィンドウ・ガラスの戸・縞の庇・看板・2 階の窓）、
  右の面（+x）が横の面（1・2 階の窓・室外機・縦樋）。
- 縞の庇は布（赤白 9 本、1 本 1.1m = 256 で約 5px）。出 1.1m・下がり 0.55m、縞ごとに布がふくらみ、前の垂れの下端は縞ごとの弧。
- 1 階の店先は、腰・方立で 5 枚に割ったガラス・両開きのガラスの戸。ガラスの奥に商品の塊（3px 以上）を置く。
- 2 階は住まい（戸建てと同じ引き違いの窓に、窓ごとのカーテン）。屋上は縁（パラペット・笠木）・防水の面・室外機 2 台・点検口。
- 冬は、屋上の面・笠木・室外機・点検口の上に雪を載せる。壁・窓・庇・看板は夏と同じ（庇は布の斜面で雪が滑る）。
"""
import random

import bpy

from common import box, mat
from parts import ac_unit, bmat, decal_mat, flat_shade_caps, light_inside, light_window, snow_cap, snow_mat, wbox, window_cur
from parts_town_b import awning, parapet_ring, roof_snow, roof_unit, sign_board, storefront, wall_pipe

CELL = 256
ORIGIN_Y = 192
VARIANTS = ("summer", "winter")

W, D, H, TOP = 11.0, 8.0, 7.0, 7.5     # 幅（x）・奥行き（y）・壁の高さ・屋上の縁の上端
PAR_T, PAR_OUT = 0.25, 0.03            # 屋上の縁の厚さ・壁の外への出
ZR = H + 0.06                          # 屋上の防水の面
UNITS = ((1.6, -2.4), (3.0, -2.4))     # 屋上の室外機
HATCH = (-3.6, -2.4, -2.9, -1.7)       # 屋上の点検口（x0, x1, y0, y1）
HATCH_H = 0.8                          # 点検口の高さ（0.55m は冬に雪から 0.3m しか出ず、灰の L 字の形に見えた）
# カーテンの掛け方（house_small.py と同じ並び）。窓ごとに、面・階・窓の整数の種で選ぶ
CURTAINS = ("left", "open", "both", "right", "both", "top", "left", "right")
# 夜に点く窓 {(面, 階, 窓): 灯り}。1 階は店なので全部、2 階は住まいなので、カーテンの無い 1 つ（5 つのうち。ほかは光る所が等倍で幅 1px の縦線になる。#1004）。
# カーテンは光らせない（明るい面に灯りを重ねると、縮小で青緑に寄る）
LIT = {("+x", 0, 0): "warm", ("+x", 0, 1): "warm", ("+y", 1, 0): "warm"}


def build(variant):
    P = bpy.data.objects.new("shop", None)
    bpy.context.scene.collection.objects.link(P)
    x0, x1, y0, y1 = -W / 2, W / 2, -D / 2, D / 2

    # 材質。色は今の絵の壁 (226,208,176)・縁 (190,176,150)・屋上 (132,126,118)・庇 (196,64,52)/(236,228,214) に寄せた。
    # 汚れは地面から 0.3〜1.3m だけ、雨だれは縦の面だけ
    wall = bmat("s_wall", (0.85, 0.70, 0.46), P, rough=0.9, spec=0.15, noise=(2.2, 0.05), bump=(60, 0.12),
                streak=(1.6, 0.07, True), grime=(0.16, 0.3, 1.3))
    band = bmat("s_band", (0.55, 0.47, 0.33), P, rough=0.85, spec=0.2, noise=(2.2, 0.05), streak=(1.6, 0.10, True))
    cap = bmat("s_cap", (0.52, 0.51, 0.48), P, rough=0.6, noise=(2, 0.05))
    stone = bmat("s_plinth", (0.30, 0.29, 0.27), P, rough=0.95, noise=(6, 0.1), bump=(60, 0.3))
    roofm = bmat("s_roof", (0.19, 0.18, 0.16), P, rough=0.85, noise=(0.8, 0.10), bump=(40, 0.15),
                 noise2=(0.35, 0.16, 0.44, 0.56))
    red = bmat("s_awn_red", (0.52, 0.05, 0.035), P, rough=0.85, spec=0.2, noise=(3, 0.04))
    cloth = bmat("s_awn_white", (0.78, 0.74, 0.64), P, rough=0.85, spec=0.2, noise=(3, 0.04))
    alu = bmat("s_alu", (0.45, 0.46, 0.47), P, rough=0.35, metal=0.6)
    kick = bmat("s_kick", (0.10, 0.095, 0.09), P, rough=0.6, noise=(8, 0.08))
    glasses = ((bmat("s_glass_lo", (0.05, 0.075, 0.10), P, rough=0.08, spec=0.5),
                bmat("s_glass_hi", (0.16, 0.21, 0.27), P, rough=0.08, spec=0.5)),
               (bmat("s_glass_lo2", (0.07, 0.085, 0.10), P, rough=0.08, spec=0.5),
                bmat("s_glass_hi2", (0.19, 0.24, 0.29), P, rough=0.08, spec=0.5)))
    goods = [bmat(f"s_goods{i}", c, P, rough=0.7, noise=(12, 0.15)) for i, c in enumerate(
        ((0.30, 0.10, 0.06), (0.08, 0.16, 0.26), (0.40, 0.33, 0.12), (0.10, 0.22, 0.11), (0.45, 0.42, 0.38)))]
    signm = bmat("s_sign", (0.75, 0.74, 0.70), P, rough=0.4)
    signband = mat("s_signband", (0.03, 0.12, 0.07), rough=0.4)
    trim = bmat("s_trim", (0.75, 0.74, 0.70), P, rough=0.55)
    sash = bmat("s_sash", (0.42, 0.42, 0.40), P, rough=0.35, metal=0.6)
    curtain = bmat("s_curtain", (0.62, 0.56, 0.44), P, rough=0.9)
    gut = bmat("s_gutter", (0.40, 0.39, 0.37), P, rough=0.5, spec=0.4)
    mech = bmat("s_mech", (0.62, 0.62, 0.59), P, rough=0.5, noise=(2, 0.05))
    dark = mat("s_dark", (0.02, 0.02, 0.022), rough=0.7)

    # 基礎・壁・屋上の縁・屋上の面
    box("plinth", x0 - 0.04, x1 + 0.04, y0 - 0.04, y1 + 0.04, 0, 0.3, stone, parent=P)
    box("wall", x0, x1, y0, y1, 0.25, H, wall, parent=P)
    caps = parapet_ring(P, x0, x1, y0, y1, H, TOP, PAR_T, PAR_OUT, band, cap)
    ri = PAR_T - PAR_OUT - 0.01        # 屋上の面は縁の内面へ 0.01m 食い込ませる
    box("roof", x0 + ri, x1 - ri, y0 + ri, y1 - ri, H - 0.05, ZR, roofm, parent=P)

    # 店先（+y）: 腰 0.3m・ガラス 5 枚・両開きのガラスの戸（今の絵の戸の位置 x −2.3〜−0.5 に近い枠）
    # 店先のガラスは庇の影に入るので、2 階の窓より明るい組（窓と同じ組だと黒い帯になり、戸・方立が読めなかった）
    shop_glass = ((bmat("s_sglass_lo", (0.11, 0.14, 0.17), P, rough=0.08, spec=0.5),
                   bmat("s_sglass_hi", (0.25, 0.31, 0.36), P, rough=0.08, spec=0.5)),
                  (bmat("s_sglass_lo2", (0.13, 0.15, 0.16), P, rough=0.08, spec=0.5),
                   bmat("s_sglass_hi2", (0.27, 0.32, 0.36), P, rough=0.08, spec=0.5)))
    before = set(P.children)
    storefront(P, "+y", y1, -4.7, 4.7, 0.31, 2.5, alu, shop_glass, kick, 5, doors=((-1.88, 1.64, 2.0),),
               goods=goods, seed=691)
    # 夜は店先を全部点ける（商品は一番薄い灯りで形と色を残す）。庇の垂れの弧に接する所（高さ 1.2m から上）と、端に接する所は光らせない。
    # 入口の段は、庇の下に見える幅が 2px しか無く、灯りが点の並びに見えるので光らせない
    light_inside(P, before, "+y", -4.5, 4.5, 0.66, 1.2,
                 {**{m: "warm" for g in shop_glass for m in g}, **{m: "floor" for m in goods}})
    wbox(P, "+y", y1, -2.85, -0.91, 0.0, 0.45, 0.0, 0.3, stone, name="step")
    awning(P, "+y", y1, -4.97, 4.97, 3.05, 1.1, 0.55, 9, red, cloth, bulge=0.07, valance=0.22, scallop=0.12)
    sign_board(P, "+y", y1, -3.6, 3.6, 3.15, 4.05, signm, signband, out=0.15, inset=(0.45, 0.22))

    # 窓: 2 階の表に 3 つ、横（+x）に 1・2 階で 2 つずつ。戸建てと同じ引き違い（1.4×1.5m）に窓ごとのカーテン
    def win(side, p, a, zb, seed, lit=None):
        kind = CURTAINS[random.Random(seed).randrange(len(CURTAINS))]
        before = set(P.children)
        window_cur(P, side, p, a, zb, 1.4, 1.5, sash, glasses[0][0], glasses[0][1], trim, kind, curtain)
        if lit:
            light_window(P, before, side, a, zb, 1.4, 1.5, kind, {**{m: lit for m in glasses[0]}, sash: "floor"})   # 縦の桟は弱く（消すと縦線 2 本に見える。#1004）

    wins = []
    for i, a in enumerate((-3.67, 0.0, 3.67)):
        win("+y", y1, a, 4.45, 6910 + i, LIT.get(("+y", 1, i)))
        wins.append(("+y", y1, a, 4.45))
    for fl, zb in enumerate((1.45, 4.45)):
        for i, a in enumerate((-2.0, 2.0)):
            win("+x", x1, a, zb, 6920 + 10 * fl + i, LIT.get(("+x", fl, i)))
            wins.append(("+x", x1, a, zb))

    # 窓の下の染み（水切りから下へ、縦の筋）と補修跡。壁から 0.006〜0.012m 浮かせた半透明の薄い板（縦の面だけ）
    stain = decal_mat("s_stain", (0.40, 0.34, 0.26), 0.40, 0.0, streaky=0.55)
    repair = decal_mat("s_repair", (0.97, 0.90, 0.76), 0.45, 0.45)
    for side, p, a, zb in wins:
        if side == "+y":
            continue            # 表の 2 階の下は看板（染みは看板に隠れる）
        wbox(P, side, p, a - 0.72, a + 0.72, 0.006, 0.012, max(0.4, zb - 1.1), zb - 0.19, stain, name="stain")
    for side, p, a, z0, z1, hw in (("+x", x1, 0.1, 2.9, 3.8, 0.5), ("+y", y1, -4.95, 4.9, 6.0, 0.28)):
        wbox(P, side, p, a - hw, a + hw, 0.006, 0.012, z0, z1, repair, name="repair")

    # 縦樋（屋上の縁の排水口から）と、横の面の室外機
    wall_pipe(P, "+y", y1, 5.22, 0.25, H - 0.45, gut)
    wall_pipe(P, "+x", x1, -3.72, 0.25, H - 0.45, gut)
    ac_unit(P, "+x", x1, 0.0, mech, dark)

    # 屋上: 室外機 2 台と点検口
    flat = []
    for (ux, uy) in UNITS:
        roof_unit(P, ux, uy, ZR, mech, dark, flat)
    hx0, hx1, hy0, hy1 = HATCH
    box("hatch", hx0, hx1, hy0, hy1, ZR, ZR + HATCH_H, mech, parent=P)
    box("hatchlid", hx0 - 0.05, hx1 + 0.05, hy0 - 0.05, hy1 + 0.05, ZR + HATCH_H, ZR + HATCH_H + 0.07, cap, parent=P)
    flat_shade_caps(flat)

    if variant == "winter":
        roof_snow(P, x0, x1, y0, y1, PAR_OUT, PAR_T, ZR, caps, TOP, snow_mat(P, "snow_roof", drift=True), snow_mat(P),
                  UNITS, ZR + 0.75, dark)
        snow_cap("snowHatch", P, hx0 - 0.05, hx1 + 0.05, hy0 - 0.05, hy1 + 0.05, ZR + HATCH_H + 0.07, 0.12, snow_mat(P),
                 inset=0.04)
    return P
