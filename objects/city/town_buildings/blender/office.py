"""オフィスビル（pak256_office）の Blender モデル。MIT License。

tools/blender/run.py が読む（docs/blender-art.md の「モデルの決まり」）。変種は summer（夏）と winter（冬。屋上に雪）に冷却塔の羽根のコマ _p0〜_p3 を付けた名前。夜の灯り（窓・入口・社名の板・足元）は tools/lights.py。
- 大きさは Blender にする前の PIL の絵（当時の draw_buildings.py）と同じ: 幅 16m（x）× 奥行き 14m（y）、7 階建て 22.4m。中心は原点。
- 外壁はカーテンウォール（深い方立・不透明のスパンドレル・窓ごとに色のばらつくガラス・階ごとに続いたブラインド）。
  1 階は石張りの柱と高いガラスのロビー、正面（+y）の中央に入口と庇。最上階の上は笠木の帯とパラペット。屋上に塔屋・機械室・冷却塔・室外機。
- 冬は、屋上の面・パラペットの上・屋上の設備の上に雪を載せる。冷却塔と室外機のファンの口は暗く残す（設備を読ませる）。
  壁・窓・庇は夏と同じ。
"""
import math
import random

import bpy

from common import box, cyl, light_mat, mat, pivot
from parts import M_dark, bmat, flat_shade_caps, snow_cap, snow_mat, wbox

CELL = 256
ORIGIN_Y = 192
PHASES = 4              # 冷却塔の羽根の回るコマ数（3 枚羽根なので 30° ずつ 4 コマで 1 周と同じに見える）
VARIANTS = ("summer_p0", "summer_p1", "summer_p2", "summer_p3", "winter_p0", "winter_p1", "winter_p2", "winter_p3")   # 季節 x 羽根のコマ

W, D, H = 16.0, 14.0, 22.4
BASE_TOP = 1.0          # 基礎の石の上端
FLOOR = 3.2             # 階高
NFL = 6                 # 階の数（1 階はロビー、窓帯は 2〜6 階）


def build(variant):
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

    lit = lit_windows(faces)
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
    add_fan(zr + (2.37 if season == "winter" else 2.27), phase)
    return P


def lit_windows(faces):
    """点く窓 {(面, 階, 柱間): 灯り}。階の中の 2〜4 窓の続いた区画（借り手）が点き、区画ごとに灯りを 1 つ選ぶ。
    白は明るい面（+y）だけ。暗い面の白は昼に打ち消しきれず、紫に寄って縮小で目立った（#938）。"""
    rg = random.Random(938)
    lit = {}
    for side, _, _, _, nb in faces:
        for fl in range(1, NFL):
            if rg.random() < 0.55:
                n_ = rg.choice((2, 3, 4))
                s_ = rg.randrange(0, nb - n_ + 1)
                name = rg.choice(("white", "white", "white", "warm_dim", "warm", "warm_bright"))
                for i in range(s_, s_ + n_):
                    lit[(side, fl, i)] = "warm" if name == "white" and side != "+y" else name
    # 見える 2 面に 1 区画ずつ足して、上の階の 2 割ほどを点ける（抽選だけでは少なく見えた）
    for side, fl, s_, name in (("+y", 3, 2, "warm"), ("+x", 3, 1, "warm_dim")):
        for i in range(s_, s_ + 2):
            lit[(side, fl, i)] = name
    return lit


def add_fan(z, phase):
    """冷却塔の羽根 3 枚。phase ごとに 30° 回す。"""
    blade = mat("o_blade", (0.45, 0.46, 0.47), rough=0.5)
    for k in range(3):
        a = math.radians(phase * 30 + k * 120)
        e = pivot(f"fan{k}", (5.0, -4.0, z), (math.cos(a), math.sin(a)))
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
