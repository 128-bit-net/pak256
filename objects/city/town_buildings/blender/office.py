"""オフィスビル（pak256_office）の Blender モデル。MIT License。

tools/blender/run.py が読む（docs/blender-art.md の「モデルの決まり」）。変種は summer（夏）と winter（冬。屋上に雪）に冷却塔の羽根のコマ _p0〜_p3 を付けた名前。夜の灯り（窓・入口・社名の板・足元）は tools/lights.py。
- 大きさは Blender にする前の PIL の絵（当時の draw_buildings.py）と同じ: 幅 16m（x）× 奥行き 14m（y）、7 階建て 22.4m。中心は原点。
- 外壁はカーテンウォール（深い方立・不透明のスパンドレル・窓ごとに色のばらつくガラス・階ごとに続いたブラインド）。
  1 階は石張りの柱と高いガラスのロビー、正面（+y）の中央に入口と庇。最上階の上は笠木の帯とパラペット。屋上に塔屋・機械室・冷却塔・室外機。
- 冬は、屋上の面・パラペットの上・屋上の設備の上に雪を載せる。冷却塔と室外機のファンの口は暗く残す（設備を読ませる）。
  壁・窓・庇は夏と同じ。
- 配置 1〜3 は、配置 0 で見えない裏（-y）と左の横（-x）に back の部品を足して回す。配置 0 には足さない（影も出さない）。
  -y = 荷捌きの台と 2 つの巻き上げ戸（1 つは半開き）・通用口・ごみ箱・便所の小窓の並ぶ壁と太い排気ダクト、-x = 鉄の避難階段・通用口・室外機・縦の配管。
"""
import math
import random

import bpy

from common import box, cyl, light_mat, mat, pivot
import turns
from parts import M_dark, bmat, flat_shade_caps, slab, snow_cap, snow_mat, wbox

CELL = 256
ORIGIN_Y = 192
PHASES = 4              # 冷却塔の羽根の回るコマ数（3 枚羽根なので 30° ずつ 4 コマで 1 周と同じに見える）
VARIANTS = turns.variants(("summer_p0", "summer_p1", "summer_p2", "summer_p3", "winter_p0", "winter_p1", "winter_p2", "winter_p3"))   # 季節 x 羽根のコマ。<名前>_<配置の番号>（使うのは 0〜3）

W, D, H = 16.0, 14.0, 22.4
BASE_TOP = 1.0          # 基礎の石の上端
FLOOR = 3.2             # 階高
NFL = 6                 # 階の数（1 階はロビー、窓帯は 2〜6 階）


def build(variant):
    variant, n = turns.split(variant)
    season, _, phase = variant.partition("_p")   # 起動のロゴの場面（logo_scene.py）は季節だけで呼ぶ（コマ 0）
    phase = int(phase or 0)
    P = bpy.data.objects.new("office", None)
    bpy.context.scene.collection.objects.link(P)
    x0, x1, y0, y1 = -W / 2, W / 2, -D / 2, D / 2

    # 材質。汚れは縦の面だけの雨だれ（笠木・石）と、屋上の水の染み
    stone = bmat("o_stone", (0.30, 0.29, 0.28), P, rough=0.6, noise=(3, 0.08), bump=(80, 0.2), streak=(0.9, 0.22, True),
                 zgrad=(0.0, 0.6, 0.8, 1.0))
    pan = bmat("o_panel", (0.13, 0.17, 0.21), P, rough=0.45, metal=0.3, noise=(1.5, 0.05), grime=(0.12, 1.0, 6.0))
    alu = bmat("o_alu", (0.50, 0.52, 0.55), P, rough=0.4, metal=0.8)
    cap = bmat("o_cap", (0.42, 0.42, 0.40), P, rough=0.5, noise=(2, 0.05), streak=(0.9, 0.3, True))
    roofm = bmat("o_roof", (0.15, 0.145, 0.13), P, rough=0.85, noise=(0.8, 0.10), bump=(40, 0.15),
                 noise2=(0.35, 0.16, 0.44, 0.56))
    # ガラスの色の組（面・階・窓のばらつき用）。今の絵のガラス (186,214,232) と壁 (118,140,160) の間
    gpal = [mat("o_glass", (0.16, 0.26, 0.34), rough=0.1, spec=0.3),
            mat("o_glass2", (0.21, 0.32, 0.4), rough=0.1, spec=0.3),
            mat("o_glass3", (0.14, 0.22, 0.30), rough=0.1, spec=0.3),
            mat("o_glass4", (0.19, 0.28, 0.35), rough=0.1, spec=0.3)]
    dark = M_dark()
    blind = mat("o_blind", (0.42, 0.43, 0.42), rough=0.8)
    spand = bmat("o_spand", (0.09, 0.12, 0.15), P, rough=0.35, metal=0.2, spec=0.5, grime=(0.1, 1.0, 6.0))

    # 基礎・壁の芯。1 階は 0.3m 内側の暗い箱（ロビーの奥）、外の箱は 2 階の床から上
    box("base", x0 - 0.1, x1 + 0.1, y0 - 0.1, y1 + 0.1, 0, BASE_TOP, stone, parent=P)
    box("core", x0, x1, y0, y1, BASE_TOP + FLOOR, H, pan, parent=P)
    box("lobbycore", x0 + 0.3, x1 - 0.3, y0 + 0.3, y1 - 0.3, BASE_TOP, BASE_TOP + FLOOR, dark, parent=P)
    box("roofskin", x0 + 0.01, x1 - 0.01, y0 + 0.01, y1 - 0.01, H - 0.05, H + 0.02, roofm, parent=P)

    faces = (("+y", y1, x0, W, 8), ("-y", y0, x0, W, 8), ("+x", x1, y0, D, 7), ("-x", x0, y0, D, 7))
    # ブラインド: 4 割の階で、3〜4 窓の続いた塊（借り手の区画）が下ろす（全体で約 17%）。1 階（fl=0）の分も引く
    rg = random.Random(672)
    groups = {}
    for side, _, _, _, nb in faces:
        for fl in range(NFL):
            if rg.random() < 0.4:
                n_ = rg.choice((3, 4))
                s_ = rg.randrange(0, nb - n_ + 1)
                groups[(side, fl)] = (s_, s_ + n_, rg.choice((0.5, 0.7)))

    lit = lit_windows(faces, n)
    rnd = random.Random(670)
    for side, p, a_start, length, nb in faces:
        fvar = rnd.randrange(4)
        for fl in range(1, NFL):
            zb = BASE_TOP + fl * FLOOR + 0.55
            zs = BASE_TOP + fl * FLOOR + 2.62
            for i in range(nb):
                a = a_start + (i + 0.5) * length / nb
                g = gpal[(fvar + (fl * 3 + i * 5 + rnd.randrange(3)) // 3) % 4]
                # 試作の初めのブラインドの抽選。結果は使わないが、乱数を同じ回数引いて、後の窓のガラスの色をそろえる
                if rnd.random() < 0.35:
                    rnd.choice((0.3, 0.5, 0.7))
                if (side, fl, i) in lit:
                    g = light_mat(g, lit[(side, fl, i)])
                g0, g1, gh = groups.get((side, fl), (-1, -1, 0.5))
                if g0 <= i < g1:
                    # ブラインドを下ろした窓: 上から 50% か 70% を明るい灰に
                    bh = 2.0 * gh
                    wbox(P, side, p, a - 0.88, a + 0.88, -0.05, 0.05, zb, zb + 2.0 - bh, g)
                    shade = light_mat(blind, lit[(side, fl, i)]) if (side, fl, i) in lit else blind   # 点く窓はブラインドも光る
                    wbox(P, side, p, a - 0.88, a + 0.88, -0.05, 0.05, zb + 2.0 - bh, zb + 2.0, shade)
                else:
                    wbox(P, side, p, a - 0.88, a + 0.88, -0.05, 0.05, zb, zb + 2.0, g)
            # スパンドレル（不透明の濃いガラスの帯）と床の線（アルミ）
            wbox(P, side, p, a_start, a_start + length, -0.02, 0.06, zb + 2.0, zb + 2.0 + 1.2, spand, name="sp")
            wbox(P, side, p, a_start, a_start + length, -0.02, 0.12, zs, zs + 0.14, alu)
        # 方立は深く（0.35m）して、横から光が当たって縦のリズムを出す。角は太く
        for i in range(nb + 1):
            a = a_start + i * length / nb
            wd = 0.16 if 0 < i < nb else 0.3
            wbox(P, side, p, a - wd / 2, a + wd / 2, -0.02, 0.35, BASE_TOP + FLOOR, H, alu)
        # 1 階: 引っ込んだ高いガラス（2.8m）と、2 柱間ごとの石張りの柱、上に床の帯
        for i in range(nb):
            a = a_start + (i + 0.5) * length / nb
            wbox(P, side, p, a - 0.95, a + 0.95, -0.32, -0.26, BASE_TOP + 0.05, BASE_TOP + 2.95, light_mat(gpal[(i + fvar) % 2], "warm"))
        for i in range(0, nb + 1, 2 if nb % 2 == 0 else 1):
            a = a_start + i * length / nb
            if nb % 2 == 1 and i not in (0, nb) and i % 2:
                continue
            wbox(P, side, p, a - 0.45, a + 0.45, -0.31, 0.12, BASE_TOP, BASE_TOP + FLOOR, stone, name="col")
        wbox(P, side, p, a_start, a_start + length, -0.31, 0.18, BASE_TOP + 2.95, BASE_TOP + 3.4, cap, name="band1")

    # 最上階の上（20.2〜22.4m）の帯と、パラペット（縁の 4 枚の壁、厚さ 0.35m。角で箱を重ねない）・屋上の防水の面
    ztop = BASE_TOP + NFL * FLOOR
    box("attic", x0 - 0.02, x1 + 0.02, y0 - 0.02, y1 + 0.02, ztop + 0.1, H, spand, parent=P)
    t_ = 0.35
    parapets = ((x0 - 0.25, x1 + 0.25, y0 - 0.25, y0 - 0.25 + t_), (x0 - 0.25, x1 + 0.25, y1 + 0.25 - t_, y1 + 0.25),
                (x0 - 0.25, x0 - 0.25 + t_, y0 - 0.25 + t_, y1 + 0.25 - t_), (x1 + 0.25 - t_, x1 + 0.25, y0 - 0.25 + t_, y1 + 0.25 - t_))
    for (ax0, ax1, ay0, ay1) in parapets:
        box("parapet", ax0, ax1, ay0, ay1, H, H + 0.6, cap, parent=P)
    box("roofin", x0 - 0.2, x1 + 0.2, y0 - 0.2, y1 + 0.2, H, H + 0.08, roofm, parent=P)
    zr = H + 0.08       # 屋上の面

    # 入口（+y の中央、引っ込んだ面に）・庇・社名の板・入口の前の段
    wbox(P, "+y", y1, -1.6, 1.6, -0.32, -0.23, BASE_TOP, BASE_TOP + 2.6, dark)
    wbox(P, "+y", y1, -1.5, 1.5, -0.32, -0.2, BASE_TOP, BASE_TOP + 2.5, light_mat(gpal[3], "entrance"))
    wbox(P, "+y", y1, -0.04, 0.04, -0.32, -0.17, BASE_TOP, BASE_TOP + 2.5, alu)
    wbox(P, "+y", y1, -3.0, 3.0, -0.31, 2.6, BASE_TOP + 2.9, BASE_TOP + 3.25, cap, name="canopy")
    # 看板は方立（0.35m 出る）の前に出す。壁に付けると、看板の線が方立で切れて読めない（#1010）
    sign = bmat("o_sign", (0.75, 0.74, 0.70), P, rough=0.4)
    wbox(P, "+y", y1, -2.2, 2.2, -0.02, 0.48, BASE_TOP + 3.45, BASE_TOP + 4.05, light_mat(sign, "white"))
    wbox(P, "+y", y1, -1.8, 1.8, 0.48, 0.51, BASE_TOP + 3.6, BASE_TOP + 3.9, mat("o_signtxt", (0.05, 0.12, 0.30), rough=0.4))
    wbox(P, "+y", y1, -2.4, 2.4, 0.1, 1.4, 0.0, 0.5, stone)   # 入口の段。光らせない（段の上の面が全部見え、黄色い板になる。#1210）

    if n:
        back(P, n, x0, y0, stone, cap, alu, dark, snow_mat(P) if season == "winter" else None)

    # 屋上の設備
    mech = bmat("o_mech", (0.52, 0.51, 0.48), P, rough=0.7, noise=(2, 0.06), grime=(0.15, zr, zr + 1.0))
    steel = bmat("o_steelg", (0.40, 0.44, 0.44), P, rough=0.6, metal=0.0)   # 冷却塔は FRP（金属にすると球のように光る）
    # 塔屋（階段・エレベーター）: 扉と通気口を +y・+x・-x に
    box("penthouse", -6.0, -2.0, -5.5, -1.5, zr, zr + 2.5, mech, parent=P)
    box("pent_cap", -6.1, -1.9, -5.6, -1.4, zr + 2.5, zr + 2.7, cap, parent=P)
    wbox(P, "+y", -1.5, -4.6, -3.6, -0.02, 0.05, zr, zr + 2.0, dark)
    wbox(P, "+x", -2.0, -4.5, -2.5, -0.02, 0.05, zr + 1.4, zr + 2.1, dark)
    wbox(P, "-x", -6.0, -4.5, -2.5, -0.02, 0.05, zr + 1.4, zr + 2.1, dark)
    # 機械室（ルーバーの面を +y と +x に）
    box("mech", -1.0, 3.6, -5.5, -1.5, zr, zr + 2.0, mech, parent=P)
    for i in range(4):
        box("louv", -0.6 + i * 1.1, -0.0 + i * 1.1, -1.5, -1.42, zr + 0.4, zr + 1.7, dark, parent=P)
    for j in range(3):
        box("louvx", 3.6, 3.68, -5.0 + j * 1.2, -4.3 + j * 1.2, zr + 0.4, zr + 1.7, dark, parent=P)
    # 冷却塔（丸い胴、上に暗いファンの口）と、室外機 3 台の列（ファンの口が上）
    flat = [cyl("ct", 5.0, -4.0, zr + 1.1, 1.3, 2.2, "z", steel, verts=20, parent=P),
            cyl("ctfan", 5.0, -4.0, zr + 2.22, 0.95, 0.06, "z", dark, verts=20, parent=P)]
    cus = [-0.5 + i * 1.6 for i in range(3)]
    for xx in cus:
        box("cu", xx - 0.65, xx + 0.65, 1.0, 2.6, zr, zr + 1.0, mech, parent=P)
        flat.append(cyl("cufan", xx, 1.8, zr + 1.02, 0.5, 0.04, "z", dark, verts=16, parent=P))
    flat_shade_caps(flat)

    if season == "winter":
        add_snow(P, x0, x1, y0, y1, zr, parapets, cus, dark)
    add_fan(P, zr + (2.37 if season == "winter" else 2.27), phase)
    return turns.turn(P, n)


def back(P, n, x0, y0, stone, cap, alu, dark, snow):
    """配置 1〜3 で見える裏（-y）と左の横（-x）。1 階のガラスと窓の一部を壁で覆って、その前に置く（窓の乱数は変えない）"""
    conc = bmat("o_bwall", (0.36, 0.35, 0.325), P, rough=0.85, spec=0.2, noise=(1.5, 0.06), streak=(1.2, 0.16, True))
    steel = bmat("o_bsteel", (0.07, 0.115, 0.12), P, rough=0.5, spec=0.4, noise=(3, 0.08))        # 避難階段・通用口の戸
    tread = bmat("o_btread", (0.36, 0.38, 0.38), P, rough=0.7, noise=(3, 0.06))
    shut = bmat("o_bshut", (0.50, 0.53, 0.54), P, rough=0.5, spec=0.4, noise=(2, 0.05), streak=(1.6, 0.10, True))
    groove = bmat("o_bgroove", (0.24, 0.26, 0.27), P, rough=0.7)
    duct = bmat("o_bduct", (0.56, 0.58, 0.58), P, rough=0.5, spec=0.4, noise=(1.5, 0.05), streak=(1.2, 0.10, True))
    unit = bmat("o_bunit", (0.55, 0.55, 0.52), P, rough=0.6, noise=(2, 0.05))
    yellow = bmat("o_byellow", (0.60, 0.38, 0.03), P, rough=0.6, noise=(4, 0.08))
    carton = bmat("o_bcarton", (0.42, 0.27, 0.13), P, rough=0.9, noise=(4, 0.10))
    bins = [bmat(f"o_bbin{i}", c, P, rough=0.6, noise=(4, 0.08)) for i, c in enumerate(((0.05, 0.17, 0.09), (0.05, 0.12, 0.26), (0.05, 0.17, 0.09)))]
    pane = mat("o_bpane", (0.11, 0.16, 0.20), rough=0.2, spec=0.3)
    inside = mat("o_binside", (0.13, 0.105, 0.075), rough=0.9)
    face = {"-y": y0, "-x": x0}
    top = BASE_TOP + NFL * FLOOR + 0.1      # 窓の階の上端（上の帯は四方につながったまま残す）

    def put(side, a0, a1, d0, d1, z0, z1, mt, name, white=False):
        wbox(P, side, face[side], a0, a1, d0, d1, z0, z1, mt, name=name)
        if white and snow:
            wbox(P, side, face[side], a0 + 0.04, a1 - 0.04, max(d0, 0) + 0.04, d1 - 0.04, z1, z1 + 0.1, snow, name="snowBack")

    def leaf(side, a, z, d, w=0.6, h=2.1, lit="warm"):
        """片開きの戸: 明るい枠・濃い戸・点くガラス"""
        put(side, a - w - 0.16, a + w + 0.16, d - 0.1, d + 0.05, z, z + h + 0.16, alu, "bframe")
        put(side, a - w, a + w, d, d + 0.09, z, z + h, steel, "bdoor")
        put(side, a - w * 0.6, a + w * 0.6, d, d + 0.12, z + h * 0.5, z + h * 0.88, light_mat(pane, lit), "bpane")

    def service_door(side, a):
        """通用口: 戸・小さな庇・2 段の石段"""
        leaf(side, a, BASE_TOP, -0.12)
        put(side, a - 1.1, a + 1.1, -0.2, 0.95, BASE_TOP + 2.6, BASE_TOP + 2.78, steel, "bcanopy", white=True)
        put(side, a - 0.95, a + 0.95, 0.0, 0.9, 0.0, BASE_TOP, stone, "bstep")
        put(side, a - 0.95, a + 0.95, 0.9, 1.35, 0.0, BASE_TOP / 2, stone, "bstep")

    # ---- 裏（-y）----
    for a in (-6.0, -2.0, 2.0, 6.0):
        put("-y", a - 1.6, a + 1.6, -0.3, -0.18, BASE_TOP, BASE_TOP + 2.96, conc, "bpanel")
    # 荷捌きの台と 2 つの巻き上げ戸。右の戸は半分開いて、中の灯りと荷が見える
    for a, zo in ((-6.0, BASE_TOP), (-2.0, BASE_TOP + 1.45)):
        zt = BASE_TOP + 2.75
        if zo > BASE_TOP:
            put("-y", a - 1.35, a + 1.35, -0.18, -0.13, BASE_TOP, zo, light_mat(inside, "warm_bright"), "binside")
            put("-y", a - 1.1, a - 0.25, -0.12, 0.3, BASE_TOP, BASE_TOP + 0.75, carton, "bcarton")
        put("-y", a - 1.35, a + 1.35, -0.18, -0.06, zo, zt, shut, "bshutter")
        z = zo + 0.5
        while z < zt - 0.2:
            put("-y", a - 1.35, a + 1.35, -0.1, -0.05, z, z + 0.13, groove, "bgroove")
            z += 0.62
        for e in (a - 1.55, a + 1.35):
            put("-y", e, e + 0.2, -0.18, 0.02, BASE_TOP, zt, yellow, "bjamb")
    put("-y", -7.75, -0.25, 0.0, 1.5, 0.0, BASE_TOP - 0.02, stone, "bdock")
    put("-y", -7.75, -0.25, 1.5, 1.58, BASE_TOP - 0.3, BASE_TOP, yellow, "bdockedge")
    for a in (-7.0, -5.0, -3.0, -1.0):
        put("-y", a - 0.2, a + 0.2, 1.5, 1.7, 0.15, BASE_TOP - 0.3, dark, "bbumper")
    if "-y" in turns.seen(n):       # 配置 1 では、角の陰から庇の端だけが浮いて見える
        put("-y", -7.9, -0.1, -0.2, 1.3, BASE_TOP + 2.98, BASE_TOP + 3.22, steel, "bcanopy", white=True)
    service_door("-y", 1.9)
    # ごみ置き場: ふた付きの箱 3 つ。後ろの壁に換気の口
    put("-y", 4.7, 7.3, -0.18, -0.1, BASE_TOP + 1.2, BASE_TOP + 2.6, dark, "blouver")
    for k in range(3):
        z = BASE_TOP + 1.36 + 0.42 * k
        put("-y", 4.7, 7.3, -0.12, -0.04, z, z + 0.2, unit, "blouver")
    for k, m in enumerate(bins):
        a = 4.45 + 1.12 * k
        put("-y", a, a + 0.96, 0.4, 1.35, 0.12, 1.15, m, "bbin")
        put("-y", a - 0.04, a + 1.0, 0.35, 1.42, 1.15, 1.3, dark if k == 1 else tread, "bbinlid", white=True)
    # 便所と機械の縦の壁（窓 2 つ分の幅）: 階ごとの小窓 2 つと、太い排気ダクト
    put("-y", 2.0, 6.0, -0.02, 0.38, BASE_TOP + 3.4, top, conc, "bcore")
    for fl in range(1, NFL):
        z = BASE_TOP + fl * FLOOR
        put("-y", 2.0, 6.0, 0.3, 0.42, z + 2.62, z + 2.76, cap, "bcoreline")
        for k, a in enumerate((2.7, 3.7)):
            g = light_mat(pane, "warm") if (fl, k) in ((1, 0), (2, 1), (4, 0), (4, 1), (5, 1)) else pane
            put("-y", a - 0.4, a + 0.4, 0.3, 0.41, z + 1.05, z + 2.15, alu, "bwinframe")
            put("-y", a - 0.29, a + 0.29, 0.3, 0.44, z + 1.16, z + 2.04, g, "bwin")
    put("-y", 4.65, 5.55, 0.38, 1.0, BASE_TOP + 3.7, top + 0.9, duct, "bduct")
    put("-y", 4.65, 5.55, -0.02, 0.38, top, top + 0.9, duct, "bduct")            # 上の曲がり（屋上の下で壁へ入る）
    for fl in range(1, NFL + 1):
        z = BASE_TOP + fl * FLOOR + 0.9
        if z < top + 0.6:
            put("-y", 4.55, 5.65, 0.38, 1.08, z, z + 0.16, groove, "bflange")
    put("-y", 4.4, 5.8, 0.38, 1.2, BASE_TOP + 3.42, BASE_TOP + 4.3, unit, "bfanbox")

    # ---- 左の横（-x）----
    for a0, a1 in ((-2.6, 0.6), (1.4, 4.6), (5.4, 6.6)):
        put("-x", a0, a1, -0.3, -0.18, BASE_TOP, BASE_TOP + 2.96, conc, "bpanel")
    put("-x", -5.0, 1.0, -0.02, 0.38, BASE_TOP + 3.4, top, conc, "bcore")
    # 避難階段: 階ごとに向きの変わる鉄の階段。両端に踊り場、踊り場ごとに戸
    ends = ((-4.9, -3.55), (-0.45, 0.9))      # 踊り場の y
    di, do = 0.38, 1.42
    xo = x0 - do
    prev_z, prev = 0.0, 1
    for fl in range(1, NFL):
        z, e = BASE_TOP + fl * FLOOR, 1 - prev
        ya, yb = (ends[1][0], ends[0][1]) if e == 0 else (ends[0][1], ends[1][0])
        slab("bflight", xo + 0.09, x0 - di, ya, yb, prev_z, z, 0.2, tread, P)
        slab("bstringer", xo, xo + 0.1, ya, yb, prev_z, z, 0.36, steel, P)
        slab("bhandrail", xo, xo + 0.1, ya, yb, prev_z + 1.05, z + 1.05, 0.15, steel, P)
        l0, l1 = ends[e]
        put("-x", l0, l1, di, do - 0.1, z - 0.14, z + 0.02, tread, "blanding", white=True)
        put("-x", l0, l1, do - 0.1, do, z - 0.24, z + 0.06, steel, "blandedge")
        put("-x", l0, l1, do - 0.1, do, z + 0.96, z + 1.11, steel, "blandrail")
        s0 = l0 if e == 0 else l1 - 0.1
        put("-x", s0, s0 + 0.1, di, do - 0.1, z - 0.24, z + 0.06, steel, "blandedge")
        put("-x", s0, s0 + 0.1, di, do - 0.1, z + 0.96, z + 1.11, steel, "blandrail")
        leaf("-x", (l0 + l1) / 2, z + 0.03, 0.4, w=0.45, h=2.0, lit="warm" if fl % 2 else "warm_dim")
        prev_z, prev = z, e
    for a, fl in ((ends[0][0], NFL - 1), (ends[1][1] - 0.14, NFL - 2)):     # 柱は、その端の一番上の踊り場の手すりまで
        put("-x", a, a + 0.14, do - 0.12, do + 0.02, 0.0, BASE_TOP + fl * FLOOR + 1.1, steel, "bpost")
    service_door("-x", 2.7)
    # 室外機 2 台（2 段）と、上へ行く配管 2 本
    for z in (0.15, 1.35):
        put("-x", 4.75, 6.35, 0.3, 1.05, z, z + 1.1, unit, "bac", white=z > 1)
        for a in (5.15, 5.95):
            put("-x", a - 0.27, a + 0.27, 1.05, 1.08, z + 0.25, z + 0.85, dark, "bacfan")
    for a, zt in ((5.0, top + 1.2), (5.42, BASE_TOP + 4 * FLOOR)):
        put("-x", a - 0.12, a + 0.12, 0.35, 0.6, 2.4, zt, duct, "bpipe")
        put("-x", a - 0.12, a + 0.12, 0.0, 0.35, zt - 0.24, zt, duct, "bpipe")
    for fl in range(2, NFL):
        z = BASE_TOP + fl * FLOOR - 0.3
        put("-x", 4.8, 5.62 if fl < 5 else 5.2, 0.35, 0.66, z, z + 0.14, groove, "bclamp")


def lit_windows(faces, n=0):
    """点く窓 {(面, 階, 柱間): 灯り}。階の中の 2〜4 窓の続いた区画（借り手）が点き、区画ごとに灯りを 1 つ選ぶ。
    n は配置の番号。見える面は配置ごとに変わる（turns.seen）。白は画面の左の明るい面だけ。暗い面の白は昼に打ち消しきれず、紫に寄って縮小で目立った（#938）。"""
    left, right = turns.seen(n)
    rg = random.Random(938)
    lit = {}
    for side, _, _, _, nb in faces:
        for fl in range(1, NFL):
            if rg.random() < 0.55:
                n_ = rg.choice((2, 3, 4))
                s_ = rg.randrange(0, nb - n_ + 1)
                name = rg.choice(("white", "white", "white", "warm_dim", "warm", "warm_bright"))
                for i in range(s_, s_ + n_):
                    lit[(side, fl, i)] = "warm" if name == "white" and side != left else name
    # 見える 2 面に 1 区画ずつ足して、上の階の 2 割ほどを点ける（抽選だけでは少なく見えた）
    for side, fl, s_, name in ((left, 3, 2, "warm"), (right, 3, 1, "warm_dim")):
        s_ = 4 if side == "-x" else s_      # 避難階段の壁に隠れない柱間
        for i in range(s_, s_ + 2):
            lit[(side, fl, i)] = name
    return lit


def add_fan(P, z, phase):
    """冷却塔の羽根 3 枚。phase ごとに 30° 回す。"""
    blade = mat("o_blade", (0.45, 0.46, 0.47), rough=0.5)
    for k in range(3):
        a = math.radians(phase * 30 + k * 120)
        e = pivot(f"fan{k}", (5.0, -4.0, z), (math.cos(a), math.sin(a)))
        e.parent = P   # 建物と一緒に回す
        box("blade", 0.1, 0.9, -0.16, 0.16, 0.0, 0.03, blade, parent=e)


def add_snow(P, x0, x1, y0, y1, zr, parapets, cus, dark):
    """屋上の雪。屋上の面（パラペットの内側）に 0.25m、パラペット・塔屋・機械室・室外機・冷却塔の上に薄い塊。
    冷却塔と室外機のファンの口は、暖かい空気で雪が解けた暗い円として雪の上に残す。"""
    snow = snow_mat(P)
    # 屋上の面: パラペットの内面（x0 + 0.1 など）へ 0.02m 食い込ませる（面を重ねない）
    box("snowRoof", x0 + 0.08, x1 - 0.08, y0 + 0.08, y1 - 0.08, zr - 0.02, zr + 0.25, snow_mat(P, "snow_roof", drift=True), parent=P)
    for (ax0, ax1, ay0, ay1) in parapets:
        snow_cap("snowParapet", P, ax0, ax1, ay0, ay1, H + 0.6, 0.10, snow)
    snow_cap("snowPent", P, -6.1, -1.9, -5.6, -1.4, zr + 2.7, 0.15, snow, inset=0.05)
    snow_cap("snowMech", P, -1.0, 3.6, -5.5, -1.5, zr + 2.0, 0.15, snow, inset=0.05)
    flat = [cyl("snowCt", 5.0, -4.0, zr + 2.26, 1.25, 0.12, "z", snow, verts=20, parent=P),
            cyl("snowCtFan", 5.0, -4.0, zr + 2.335, 0.9, 0.03, "z", dark, verts=20, parent=P)]
    for xx in cus:
        snow_cap("snowCu", P, xx - 0.65, xx + 0.65, 1.0, 2.6, zr + 1.0, 0.10, snow, inset=0.04)
        flat.append(cyl("snowCuFan", xx, 1.8, zr + 1.115, 0.42, 0.03, "z", dark, verts=16, parent=P))
    flat_shade_caps(flat)
