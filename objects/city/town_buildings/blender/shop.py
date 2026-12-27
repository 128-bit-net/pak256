"""商店（pak256_shop）の Blender モデル。MIT License。

tools/blender/run.py が読む（docs/blender-art.md の「モデルの決まり」）。変種は summer（夏）と winter（冬。屋上に雪）。
夜の灯り（店先・1 階の窓・2 階の一部）は tools/lights.py。
- 大きさと位置は Blender にする前の PIL の絵（当時の draw_buildings.py の draw_shop）と同じ: 幅 11m（x）× 奥行き 8m（y）、2 階建ての壁 7m、
  屋上の縁まで 7.5m。中心は原点。平らな屋根。画面の左の面（+y）が店先（ショーウィンドウ・ガラスの戸・縞の庇・看板・2 階の窓）、
  右の面（+x）が横の面（1・2 階の窓・室外機・縦樋）。
- 縞の庇は布（赤白 9 本、1 本 1.1m = 256 で約 5px）。出 1.1m・下がり 0.55m、縞ごとに布がふくらみ、前の垂れの下端は縞ごとの弧。
- 1 階の店先は、腰・方立で 5 枚に割ったガラス・両開きのガラスの戸。ガラスの奥に商品の塊（3px 以上）を置く。
- 2 階は住まい（戸建てと同じ引き違いの窓に、窓ごとのカーテン）。屋上は縁（パラペット・笠木）・防水の面・室外機 2 台・点検口。
- 配置 1〜3 は、配置 0 で見えない裏（-y）と左の横（-x）に back の部品を足して回す。配置 0 には足さない（影も出さない）。
  -y = 裏口・作業場の窓・搬入のシャッター・その上のベランダ、-x = 2 階の住まいの玄関へ上がる鉄の外階段。
- 冬は、屋上の面・笠木・室外機・点検口の上に雪を載せる。壁・窓・庇・看板は夏と同じ（庇は布の斜面で雪が滑る）。
"""
import random
from types import SimpleNamespace

import bpy

import turns
from common import box, mat
from parts import ac_unit, bmat, decal_mat, flat_shade_caps, light_inside, light_window, slab, snow_cap, snow_mat, wbox, window_cur
from parts_town_b import awning, parapet_ring, roof_snow, roof_unit, sign_board, storefront, wall_pipe

CELL = 256
ORIGIN_Y = 192
VARIANTS = turns.variants(("summer", "winter"))   # <季節>_<配置の番号>。使うのは 0〜3（render_buildings.py の FOUR）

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
# 裏（-y）と左の横（-x）の窓: (面, 中心, 下端, 幅, 高さ, カーテン, 灯り)。配置 1〜3 だけ。灯りは、どの配置でも配置 0 と同じくらいになる数だけ点ける
BACK_WINS = (("-y", -1.65, 1.35, 2.2, 1.3, "open", "warm"),      # 作業場
             ("-y", -4.0, 4.45, 1.4, 1.5, "both", None),
             ("-y", -1.35, 4.45, 1.4, 1.5, "open", "warm"),
             ("-y", 2.4, 3.75, 2.4, 2.0, "both", "warm"),        # ベランダの掃き出し窓
             ("-x", -2.9, 1.3, 1.2, 1.1, "open", "warm"),        # 踊り場の下の物置
             ("-x", 1.75, 4.45, 1.4, 1.5, "open", "warm"))
# 外階段（-x の面に沿って、+y の端から -y の端の踊り場へ上がる）: 上り口と踊り場の y・踊り場の端の y・高さ・幅・段の数
ST_Y0, ST_Y1, ST_Y2, ST_Z, ST_W, ST_N = 2.5, -2.1, -3.75, 3.7, 1.2, 15
BALC = (0.6, 4.2, 3.5, 1.05)           # ベランダ（x0, x1, 床の下端, 出）


def build(variant):
    variant, layout = turns.split(variant)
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

    if layout:
        back(P, x0, y0, SimpleNamespace(
            alu=alu, sash=sash, glass=glasses[0], trim=trim, curtain=curtain, stone=stone, gut=gut, mech=mech, dark=dark, red=red,
            cap=cap, goods=goods, stain=stain, snow=snow_mat(P) if variant == "winter" else None))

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
    return turns.turn(P, layout)


def back(P, x0, y0, m):
    """配置 1〜3 で見える裏（-y）と左の横（-x）。小物は 3px 以上（壁に沿って 0.65m、高さ 0.5m）にする"""
    steel = bmat("s_steel", (0.085, 0.135, 0.135), P, rough=0.5, spec=0.4, noise=(3, 0.08))      # 階段・手すり・裏口の戸
    shut = bmat("s_shutter", (0.40, 0.43, 0.44), P, rough=0.5, spec=0.4, noise=(2, 0.05), streak=(1.6, 0.10, True))
    groove = bmat("s_groove", (0.20, 0.215, 0.22), P, rough=0.7)
    door = bmat("s_door", (0.25, 0.115, 0.05), P, rough=0.6, noise=(4, 0.08))                    # 住まいの玄関
    carton = bmat("s_carton", (0.42, 0.27, 0.13), P, rough=0.9, noise=(4, 0.10))
    crate = bmat("s_crate", (0.55, 0.32, 0.035), P, rough=0.6, noise=(4, 0.08))
    face = {"-y": y0, "-x": x0}

    def put(side, a0, a1, d0, d1, z0, z1, mt, name, snow=False):
        wbox(P, side, face[side], a0, a1, d0, d1, z0, z1, mt, name=name)
        if snow and m.snow:
            wbox(P, side, face[side], a0 + 0.03, a1 - 0.03, d0 + 0.03, d1 - 0.03, z1, z1 + 0.09, m.snow, name="snowBack")

    for side, a, zb, w, h, kind, lit in BACK_WINS:
        before = set(P.children)
        window_cur(P, side, face[side], a, zb, w, h, m.sash, *m.glass, m.trim, kind, m.curtain)
        if lit:
            light_window(P, before, side, a, zb, w, h, kind, {**{g: lit for g in m.glass}, m.sash: "floor"})
        if zb > 4:          # 2 階の窓の下の染み（ベランダの窓の下は床で隠れる）
            put(side, a - 0.72, a + 0.72, 0.006, 0.012, zb - 1.1, zb - 0.19, m.stain, "stain")

    def leaf(side, a, z, mt):
        """片開きの戸（0.95×2.0m）: 明るい枠・戸・上のガラス"""
        put(side, a - 0.62, a + 0.62, -0.04, 0.05, z, z + 2.15, m.trim, "bframe")
        put(side, a - 0.48, a + 0.48, 0.0, 0.08, z, z + 2.0, mt, "bdoor")
        put(side, a - 0.28, a + 0.28, 0.0, 0.09, z + 1.15, z + 1.75, m.glass[1], "bpane")

    # 裏（-y）: 裏口と小さい庇・段、作業場の窓の脇の室外機と配管、搬入のシャッター、段ボールとビールケース
    leaf("-y", -4.0, 0.3, steel)
    put("-y", -4.75, -3.25, 0.0, 0.85, 0.0, 0.28, m.stone, "bstep")
    put("-y", -4.85, -3.15, 0.0, 0.9, 2.62, 2.76, m.red, "bcanopy", snow=True)
    ac_unit(P, "-y", y0, 0.25, m.mech, m.dark)
    put("-y", 0.18, 0.32, 0.02, 0.14, 0.62, 3.3, m.gut, "duct")
    sx, sw, sh = 2.4, 1.35, 2.55
    put("-y", sx - sw, sx + sw, -0.04, 0.03, 0.3, sh, shut, "shutter")
    for z in (0.95, 1.79):
        put("-y", sx - sw, sx + sw, 0.0, 0.035, z, z + 0.14, groove, "groove")
    for e in (sx - sw - 0.14, sx + sw):
        put("-y", e, e + 0.14, -0.04, 0.1, 0.05, sh, m.alu, "sjamb")
    put("-y", sx - sw - 0.14, sx + sw + 0.14, -0.04, 0.26, sh, sh + 0.36, m.alu, "sbox")
    put("-y", sx - sw - 0.1, sx + sw + 0.1, 0.0, 0.7, 0.0, 0.3, m.stone, "dock")
    put("-y", 4.2, 4.95, 0.12, 0.8, 0.0, 0.62, carton, "carton", snow=True)
    put("-y", 4.28, 4.88, 0.95, 1.5, 0.0, 0.5, crate, "crate", snow=True)
    wall_pipe(P, "-y", y0, -5.25, 0.25, H - 0.45, m.gut)
    wall_pipe(P, "-y", y0, 5.25, 0.25, H - 0.45, m.gut)
    # ベランダ（シャッターの庇を兼ねる）: 床・明るい腰壁・笠木
    b0, b1, bz, bd = BALC
    put("-y", b0, b1, -0.02, bd, bz, bz + 0.16, m.cap, "bslab")
    put("-y", b0 + 0.04, b1 - 0.04, bd - 0.12, bd - 0.03, bz + 0.16, bz + 0.92, m.trim, "bpanel")
    for e in (b0 + 0.04, b1 - 0.12):
        put("-y", e, e + 0.08, 0.0, bd - 0.12, bz + 0.16, bz + 0.92, m.trim, "bpanelside")
    put("-y", b0, b1, bd - 0.17, bd + 0.02, bz + 0.92, bz + 1.02, steel, "brail")
    for e in (b0, b1 - 0.16):
        put("-y", e, e + 0.16, 0.0, bd - 0.17, bz + 0.92, bz + 1.02, steel, "brailside")

    # 左の横（-x）: 外階段。段は厚みを重ねて斜めの板に見せる（1 段 1.5px）
    run, rise = (ST_Y0 - ST_Y1) / ST_N, ST_Z / ST_N
    for i in range(ST_N - 1):
        z = rise * (i + 1)
        put("-x", ST_Y0 - run * (i + 1), ST_Y0 - run * i, 0.1, ST_W - 0.09, max(0.0, z - 0.3), z, m.cap, "tread")
    put("-x", ST_Y2, ST_Y1, 0.0, ST_W - 0.09, ST_Z - 0.16, ST_Z, m.cap, "landing")
    out = x0 - ST_W
    slab("stringer", out, out + 0.09, ST_Y0 + 0.05, ST_Y1, 0.05, ST_Z - 0.1, 0.3, steel, P)
    slab("handrail", out, out + 0.09, ST_Y0, ST_Y1, 1.05, ST_Z + 0.95, 0.12, steel, P)
    put("-x", ST_Y2, ST_Y1, ST_W - 0.09, ST_W, ST_Z - 0.26, ST_Z + 0.02, steel, "lbeam")
    put("-x", ST_Y2, ST_Y1, ST_W - 0.09, ST_W, ST_Z + 0.9, ST_Z + 1.02, steel, "lrail")
    put("-x", ST_Y2, ST_Y2 + 0.09, 0.0, ST_W - 0.09, ST_Z + 0.9, ST_Z + 1.02, steel, "lrailend")
    put("-x", ST_Y2, ST_Y2 + 0.09, 0.0, ST_W - 0.09, ST_Z - 0.26, ST_Z - 0.17, steel, "lbeamend")
    for k in range(4):      # 手すりの柱
        y = ST_Y0 - 0.1 - (ST_Y0 - ST_Y1 - 0.1) * k / 3
        z = ST_Z * (ST_Y0 - y) / (ST_Y0 - ST_Y1)
        put("-x", y - 0.05, y + 0.05, ST_W - 0.085, ST_W - 0.005, z, z + 1.0, steel, "rpost")
    put("-x", ST_Y2 + 0.005, ST_Y2 + 0.13, ST_W - 0.12, ST_W - 0.005, 0.0, ST_Z + 0.95, steel, "lpost")
    put("-x", ST_Y1 - 0.13, ST_Y1 - 0.005, ST_W - 0.12, ST_W - 0.095, 0.0, ST_Z - 0.2, steel, "lpost")
    leaf("-x", -2.9, ST_Z, door)
    put("-x", -3.7, -2.1, 0.0, 0.7, ST_Z + 2.3, ST_Z + 2.44, m.red, "lcanopy", snow=True)
    put("-x", -1.55, -0.85, 0.15, 0.85, 0.0, 0.6, crate, "crate")          # 階段の下のビールケース
    put("-x", -1.5, -0.9, 0.2, 0.8, 0.6, 1.1, m.goods[0], "crate")
    put("-x", -0.7, 0.0, 0.15, 0.85, 0.0, 0.65, carton, "carton")
    put("-x", 2.85, 3.45, 0.0, 0.2, 1.25, 2.0, m.mech, "meter")            # メーターの箱と引き込みの管
    put("-x", 3.08, 3.22, 0.02, 0.12, 2.0, 3.6, m.gut, "conduit")
    wall_pipe(P, "-x", x0, 3.75, 0.25, H - 0.45, m.gut)
