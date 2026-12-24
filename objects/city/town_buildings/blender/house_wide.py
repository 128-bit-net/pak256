"""やや大きな戸建て（pak256_house_wide）の Blender モデル。MIT License。

tools/blender/run.py が読む（docs/blender-art.md の「モデルの決まり」）。変種は summer（夏）と winter（冬。屋根に雪）と、
向きの番号を付けた summer_<n>・winter_<n>（n = 0〜7。回し方は turns.py。番号の無い名前は番号 0 と同じ）。
夜の灯り（窓の一部・玄関の上の段）は tools/lights.py。
- 大きさと位置は Blender にする前の PIL の絵（当時の draw_buildings.py の draw_house_wide）と同じ: 幅 12m（x）× 奥行き 9m（y）、2 階建ての壁 6m、
  棟まで 3.0m、中心は原点。切妻の棟は y の向きで、妻は画面の左の面（+y。玄関のある表）。画面の右の面（+x）は軒の側。
- 部品は戸建て（house_small.py）と同じ作り（parts.py・parts_house.py）。屋根はスレート（今の絵の青灰）を瓦と同じ 0.5m の段で。
  違い: 妻の側が表で、玄関（深い庇・袖壁）は妻の中央。妻の上に換気口。軒の側の 2 階にバルコニー（腰壁）、その下に室外機。
- 部品は「棟が x の向き」の座標（局所）で作り、親を 90° 回す。局所の -x の面 = ゲームの +y（画面の左）、
  局所の +y の面 = ゲームの +x（画面の右）、局所の x = ゲームの -y。材質の模様は親（建物の原点）で取るので、回しても面をまたいでつながる。
- 冬は、屋根の雪だけ変える（瓦の段と同じ 0.5m ごとの塊・軒先の垂れ・棟）。壁・窓・庇・バルコニー・植え込みは夏と同じ。
- 裏の妻（局所の +x）と裏の軒の側（局所の -y）の窓・勝手口・濡れ縁などと、裏庭の木は、番号 1〜3 だけに作る（番号 0 では見えない）。
- 番号 4〜7 は角の形（corner_house）: 番号 0 と同じ大きな切妻が +y を向き、低い切妻の翼が +x へ出る。2 つの間のくぼんだ角が玄関のポーチで、
  上は角のバルコニー（番号 0 の腰壁と同じ部品）。軒の高さ・棟の高さ（9m）・色・窓は番号 0 と同じ。小さな戸建ての角の形（同じ高さの 2 つの棟を隅棟でつなぎ、
  角を 45° に落とす）とは、妻が 2 つの道を向くことと、棟の高さが違うことで見分ける。
"""
import math

import bpy

import parts_apartment_2 as A2
import turns
from common import box
from house_small import bath_window, garden_window, pipe
from parts import ac_unit, bmat, prism, shrub, wbox
from parts_corner import gable_roof as gable_roof_apart, outset, place, poly
from parts_facade import garden_tree
from parts_house import balcony, gable_roof, gable_vent, lit_step, porch, roof_snow, stains, window
from parts_ground import F
from row_house import back_door, meters, open_seed

CELL = 256
ORIGIN_Y = 192
VARIANTS = turns.variants(("summer", "winter"))

# 局所の座標（棟が x の向き）: WL = 棟の向きの長さ（ゲームの奥行き 9m）、DL = 軒から軒（ゲームの幅 12m）
WL, DL, H, RH = 9.0, 12.0, 6.0, 3.0
OV, EAVE = 0.45, 0.5                    # 妻の側の屋根の出・軒の出
PITCH = 0.5                             # 瓦（スレート）の段（256 で約 4px に誇張）
WIN_W, WIN_H = 1.4, 1.5                 # 窓（今の絵は 1.4×1.6m）
FLOORS = (0.95, 3.75)                   # 窓の下端（1 階・2 階）
# 夜に点く窓 {(局所の面, 階, 窓): 灯り}（見える 9 つのうち 3 つ）。1 階の左の部屋と、2 階の手前の角の部屋（表の右と、角を回った軒の側の手前）
LIT = {("-x", 0, 0): "warm", ("-x", 1, 2): "warm", ("+y", 1, 0): "warm_dim"}
# 裏の面（番号 1〜3）
LIT_BACK = {("+x", 1, 0): "warm", ("+x", 0, 2): "warm_dim", ("-y", 1, 1): "warm"}
TREE = (-8.6, -8.8, 3.7, 1.55, 31)      # 裏庭の木（番号 1〜7。ゲームの座標の x, y, 高さ, 半径, 葉の種）。番号 0 の木は敷地（ground.py）にある

# 角の形（番号 4 の向き。ゲームの座標）。主屋（棟は y の向き）と、+x へ出る翼（棟は x の向き）
CX0, CX1, CY0, CY1 = -6.6, 4.2, -4.6, 4.4
CWX, CWY0, CWY1 = 7.4, -3.8, 2.4        # 翼の先・奥・手前（奥は、軒樋が主屋の妻の壁から出ない位置）。ポーチは CX1〜CWX × CWY1〜CY1
CXM, CHALF = (CX0 + CX1) / 2, (CX1 - CX0) / 2
CPITCH = RH / CHALF
CWRH = (CWY1 - CWY0) / 2 * CPITCH       # 翼の棟の高さ（主屋と同じ勾配）
CEAVE = 0.45
CDOOR = 4.95                            # 玄関の戸（翼の +y の壁。番号 4 で角の柱に隠れない位置）
CPATH = 5.5                             # 段と道の中心
CFLOOR = 0.45                           # ポーチの床
CSLAB = 2.9                             # バルコニーの床の下面
LIT_CORNER = {("+y", 1, 0): "warm", ("+y", 0, 2): "warm", ("wing+y", 1, 0): "warm_dim", ("+x", 1, 1): "warm", ("+x", 0, 0): "warm_dim",
              ("-y", 1, 0): "warm", ("-y", 0, 2): "warm_dim", ("-x", 1, 2): "warm_dim", ("-x", 0, 0): "warm"}


def build(variant):
    season, n = turns.split(variant)
    P = bpy.data.objects.new("house_wide", None)
    bpy.context.scene.collection.objects.link(P)
    if turns.is_corner(n):
        corner_house(P, season)
        return turns.turn(P, n)
    straight_house(P, season, n)
    P.rotation_euler = (0.0, 0.0, math.radians(90 * (1 + n)))   # 局所の棟（x）をゲームの y の向きへ（番号 0）。番号ごとに +90°
    return P


def materials(P):
    """材質。色は今の絵の壁 (214,214,200)・屋根 (74,88,104) に寄せた。汚れは地面から 0.4〜1.4m だけ。(部品の材質, 屋根の材質 4 つ)"""
    m = {
        "wall": bmat("plaster", (0.75, 0.74, 0.62), P, rough=0.92, spec=0.15, noise=(2.2, 0.06), bump=(60, 0.12),
                     streak=(1.6, 0.07), grime=(0.18, 0.4, 1.4)),
        "stone": bmat("plinth", (0.30, 0.29, 0.27), P, rough=0.95, noise=(6, 0.1), bump=(60, 0.3)),
        "trim": bmat("trim", (0.75, 0.74, 0.70), P, rough=0.55),
        "sash": bmat("sash", (0.42, 0.42, 0.40), P, rough=0.35, metal=0.6),
        "g_lo": bmat("hglass_lo", (0.05, 0.075, 0.10), P, rough=0.08, spec=0.5),
        "g_hi": bmat("hglass_hi", (0.16, 0.21, 0.27), P, rough=0.08, spec=0.5),
        "curtain": bmat("curtain", (0.62, 0.56, 0.44), P, rough=0.9),
    }
    slate = bmat("slate", (0.075, 0.10, 0.145), P, rough=0.6, spec=0.3, noise=(2.5, 0.10), bump=(30, 0.25))
    butt = bmat("slatebutt", (0.022, 0.028, 0.038), P, rough=0.8)
    fas = bmat("fascia", (0.62, 0.60, 0.56), P, rough=0.6)
    gut = bmat("gutter", (0.30, 0.28, 0.26), P, rough=0.5, spec=0.4)
    m["door"] = bmat("door", (0.22, 0.11, 0.05), P, rough=0.55, noise=(20, 0.15))
    m["dark"] = bmat("ventdark", (0.04, 0.04, 0.045), P, rough=0.8)
    m["gut"] = gut
    return m, (slate, butt, fas, gut)


def straight_house(P, season, n):
    """番号 0〜3 の形（局所の座標）。番号 0 の画素を変えないよう、足した裏の部品と、重なる面をずらした屋根は番号 1〜3 だけ"""
    back = n > 0
    x0, x1, y0, y1 = -WL / 2, WL / 2, -DL / 2, DL / 2

    m, roof = materials(P)
    slate, butt, fas, gut = roof
    wood, dark = m["door"], m["dark"]

    # 基礎・壁・妻
    box("plinth", x0 - 0.04, x1 + 0.04, y0 - 0.04, y1 + 0.04, 0, 0.44 if back else 0.45, m["stone"], parent=P)
    box("wall", x0, x1, y0, y1, 0.4, H, m["wall"], parent=P)
    prism("gable", x0, x1, y0, y1, H, H + RH, m["wall"], P)

    # 屋根: 板・段・棟・軒・破風板。縦樋は軒の側の両端
    ds = (x0 + 0.25, x1 - 0.25)
    if back:
        ym, ze, zr = gable_roof_apart(P, x0, x1, y0, y1, H, RH, OV, EAVE, PITCH, roof, ds)
    else:
        ym, ze, zr = gable_roof(P, x0, x1, y0, y1, H, RH, OV, EAVE, PITCH, slate, butt, fas, gut, ds)

    wins = []   # (面, 壁の位置, 面に沿った位置, 下端, 幅)。窓の下の染みを付ける
    # 表（局所の -x = ゲームの +y）: 1 階は左右に 2 つ（中央は玄関）、2 階は 3 つ。今の絵の 12m を 3 つに割った位置
    for fl, zb in enumerate(FLOORS):
        for i, a in enumerate((-4.0, 0.0, 4.0)):
            if fl == 0 and i == 1:
                continue
            window(P, "-x", x0, a, zb, WIN_W, WIN_H, m, 4000 + 10 * fl + i, LIT.get(("-x", fl, i)))
            wins.append(("-x", x0, a, zb, WIN_W))
    # 軒の側（局所の +y = ゲームの +x）: 各階 2 つ。2 階の奥（局所の x = +2.25）はバルコニーへの掃き出し窓
    for fl, zb in enumerate(FLOORS):
        for i, a in enumerate((-2.25, 2.25)):
            if fl == 1 and i == 1:
                # 腰壁（1.0m）の上に出るのは窓の上の半分だけ。下の濃いガラスが腰壁の上に細く出ると、日陰で黒い穴に見えたので、
                # この窓はガラスを全部明るい側（空の映り）にする
                window(P, "+y", y1, a, 3.1, 1.6, 2.0, dict(m, g_lo=m["g_hi"]), 1000 + 10 * fl + i)
                continue
            window(P, "+y", y1, a, zb, WIN_W, WIN_H, m, 1000 + 10 * fl + i, LIT.get(("+y", fl, i)))
            wins.append(("+y", y1, a, zb, WIN_W))

    # 玄関（妻の中央）と、妻の上の換気口
    # 袖壁は、戸を隠さない側（カメラから遠い側）。局所の -x の面の y は、ゲームの +y の面の x と同じ向き
    porch(P, "-x", x0, 0.0, m, wood, wing=-1 if turns.near_end(n, "+y") >= 0 else 1, lit=True)
    gable_vent(P, "-x", x0, 0.0, H + 1.25, m["trim"], dark)

    # バルコニー（軒の側の 2 階、奥の窓の前。出 0.9m・腰壁 1.0m）
    balcony(P, "+y", y1, 0.45, 4.05, 0.9, 3.0, m["trim"], m["wall"], m["trim"])

    # 染みと補修跡（縦の面だけ）
    stains(P, wins, (("-x", x0, -2.0, 2.6, 3.5, 0.5), ("-x", x0, 5.2, 1.0, 2.1, 0.3), ("+y", y1, -0.6, 1.2, 2.6, 0.55)))

    # 庭: 室外機はバルコニーの下、植え込みは表の窓の下と軒の側の手前の窓の下
    acb = bmat("acbody", (0.70, 0.70, 0.67), P, rough=0.5)
    acf = bmat("acfan", (0.06, 0.06, 0.06), P, rough=0.8)
    m.update(acb=acb, acf=acf)
    ac_unit(P, "+y", y1, 0.4, acb, acf)
    leaf = bmat("leaf", (0.07, 0.15, 0.045), P, rough=0.9, noise=(8, 0.25), bump=(25, 0.6))
    for i, (a, r) in enumerate(((-4.6, 0.55), (-3.4, 0.45), (3.4, 0.5), (4.6, 0.55))):
        shrub(P, x0 - 0.55, a, r, 0.85, leaf, 40 + i)
    for j, (sx, r) in enumerate(((-2.9, 0.5), (-1.7, 0.45))):
        shrub(P, sx, y1 + 0.55, r, 0.8, leaf, 50 + j)

    if back:
        m["leaf"] = leaf
        back_side(P, m, x1, y0)
        tx, ty, *size = TREE
        garden_tree(P, -ty, tx, *size)          # ゲームの (x, y) = 局所の (-y, x)
    if season == "winter":
        if back:
            A2.gable_snow(P, x0, x1, y0, y1, OV, EAVE, PITCH, ym, ze, zr)
            snow_on_tree(P)
        else:
            roof_snow(P, x0, x1, y0, y1, OV, EAVE, PITCH, ym, ze, zr)


def snow_on_tree(P):
    """冬: 庭の木の葉だけに雪を混ぜる（建物の植え込みは、番号 0 と同じく夏のまま）"""
    for k in ("s_leaf0", "s_leaf1"):
        F.snowy(bpy.data.materials[k], P, 0.95, 0.05, 0.55, scale=1.0, bare=0.30, band=(0.36, 0.56))


def room(P, m, wins, side, p, a, fl, seed, lit=None, w=WIN_W):
    """窓 1 つ（番号 0 と同じ大きさ。灯す窓は、左右のガラスが見えるカーテンの掛け方を選ぶ）"""
    window(P, side, p, a, FLOORS[fl], w, WIN_H, m, open_seed(seed) if lit else seed, lit)
    wins.append((side, p, a, FLOORS[fl], w))


# ---------- 裏の部品（番号 1〜3。局所の座標） ----------
def back_side(P, m, x1, y0):
    """裏の妻（局所の +x）: 居間の掃き出し窓と濡れ縁・勝手口・台所の窓・室外機。裏の軒の側（局所の -y）: 窓・浴室の小窓・計器"""
    m["wood"] = bmat("deck", (0.27, 0.145, 0.07), P, rough=0.7, noise=(3, 0.1))
    wins = []
    for i, a in enumerate((-4.0, 0.0, 4.0)):
        room(P, m, wins, "+x", x1, a, 1, 5010 + i, LIT_BACK.get(("+x", 1, i)))
    room(P, m, wins, "+x", x1, 4.0, 0, 5002, LIT_BACK["+x", 0, 2])
    garden_window(P, m, "+x", x1, -3.6, 5018)
    back_door(P, m, "+x", x1, 1.1, m["door"], lit=True)
    ac_unit(P, "+x", x1, -1.4, m["acb"], m["acf"])
    gable_vent(P, "+x", x1, 0.0, H + 1.25, m["trim"], m["dark"])
    pipe(P, m, "+x", x1, 2.45)
    for i, a in enumerate((-2.25, 2.25)):
        room(P, m, wins, "-y", y0, a, 1, 6010 + i, LIT_BACK.get(("-y", 1, i)))
    room(P, m, wins, "-y", y0, -2.25, 0, 6000)
    for z in (1.8, 4.4):
        bath_window(P, m, "-y", y0, 0.0, z)
        wins.append(("-y", y0, 0.0, z, 0.6))
    room(P, m, wins, "-y", y0, 2.25, 0, 6001)
    meters(P, m, "-y", y0, 3.7)
    stains(P, wins, (("+x", x1, 2.1, 2.9, 3.5, 0.3), ("+x", x1, -5.2, 2.6, 3.6, 0.4), ("-y", y0, -3.6, 2.5, 3.6, 0.45)))
    for i, (a, r) in enumerate(((3.4, 0.5), (4.6, 0.55))):
        shrub(P, x1 + 0.55, a, r, 0.85, m["leaf"], 60 + i)
    for i, (a, r) in enumerate(((-2.9, 0.5), (-1.7, 0.45), (1.8, 0.45), (2.8, 0.5))):
        shrub(P, a, y0 - 0.55, r, 0.8, m["leaf"], 64 + i)


# ---------- 角の形（番号 4〜7） ----------
def drain(P, side, p, a, ze, gut):
    """縦樋（軒の出 CEAVE の軒樋から、壁に沿って下ろす）"""
    wbox(P, side, p, a - 0.07, a + 0.07, 0.03, 0.17, 0.3, ze - 0.36, gut, name="dsp")
    wbox(P, side, p, a - 0.085, a + 0.085, 0.01, CEAVE + 0.1, ze - 0.5, ze - 0.34, gut, name="dsp2")


def corner_roofs(P, m, roof, winter):
    """主屋（棟 9m）と翼（同じ勾配で低い棟）の切妻。翼の屋根の奥は、主屋の屋根の下に隠す（谷は 2 つの面の交わり）"""
    def gable(x0, x1, half, rh):
        got = A2.gable_roof(P, x0, x1, -half, half, H, rh, OV, CEAVE, PITCH, *roof, ())
        prism("gable", x0, x1, -half, half, H, H + rh, m["wall"], P)
        if winter:
            A2.gable_snow(P, x0, x1, -half, half, OV, CEAVE, PITCH, *got)
        return got[1]

    before = set(P.children)
    ze = gable(-CY1, -CY0, CHALF, RH)
    place(P, before, (CXM, 0.0), 90)            # 局所の x = ゲームの -y
    before = set(P.children)
    gable(0.6, CWX, (CWY1 - CWY0) / 2, CWRH)
    place(P, before, (0.0, (CWY0 + CWY1) / 2))
    for side, p, a in (("-x", CX0, CY1 - 0.25), ("-x", CX0, CY0 + 0.25), ("+x", CX1, CY0 + 0.25), ("-y", CWY0, CWX - 0.25)):
        drain(P, side, p, a, ze, roof[3])


def corner_porch(P, m):
    """くぼんだ角の玄関: 2 本の道へ下りる段・戸・角の柱と、上の角のバルコニー（番号 0 と同じ腰壁と笠木）"""
    stone, trim = m["stone"], m["trim"]
    before = set(P.children)
    box("porch_floor", CX1 + 0.02, CWX + 0.1, CWY1 + 0.02, CY1 + 0.1, 0.0, CFLOOR, stone, parent=P)
    lit_step(P, before, "+y", CWY1, CDOOR, stone)
    box("porch_step", CPATH - 1.0, CPATH + 1.0, CY1 + 0.1, CY1 + 0.5, 0.0, 0.23, stone, parent=P)
    box("porch_step", CWX + 0.1, CWX + 0.55, CWY1 + 0.15, CY1 - 0.35, 0.0, 0.23, stone, parent=P)
    wbox(P, "+y", CWY1, CDOOR - 0.62, CDOOR + 0.62, -0.02, 0.08, CFLOOR, 2.75, trim)
    wbox(P, "+y", CWY1, CDOOR - 0.5, CDOOR + 0.5, -0.06, 0.1, CFLOOR + 0.05, 2.62, m["door"])
    wbox(P, "+y", CWY1, CDOOR + 0.12, CDOOR + 0.32, -0.06, 0.12, 0.8, 2.35, m["g_hi"])
    x, y = CWX - 0.14, CY1 - 0.26
    box("post", x - 0.12, x + 0.12, y - 0.12, y + 0.12, CFLOOR - 0.02, CSLAB + 0.02, trim, parent=P)
    t, z = 0.12, CSLAB + 0.2
    box("balc_slab", CX1 + 0.01, CWX + 0.03, CWY1 + 0.01, CY1 + 0.03, CSLAB, z, trim, parent=P)
    box("balc_front", CX1 + 0.01, CWX, CY1 - t, CY1, z - 0.02, z + 0.9, m["wall"], parent=P)
    box("balc_side", CWX - t, CWX, CWY1 + 0.01, CY1 - t - 0.01, z - 0.02, z + 0.9, m["wall"], parent=P)
    box("balc_cap", CX1 + 0.01, CWX + 0.02, CY1 - t - 0.02, CY1 + 0.02, z + 0.9, z + 0.96, trim, parent=P)
    box("balc_cap", CWX - t - 0.02, CWX + 0.02, CWY1 + 0.01, CY1 - t - 0.03, z + 0.9, z + 0.96, trim, parent=P)


def corner_house(P, season):
    """角の戸建て。番号 4 の向き（+y と +x が道）で作る"""
    m, roof = materials(P)
    m.update(acb=bmat("acbody", (0.70, 0.70, 0.67), P, rough=0.5), acf=bmat("acfan", (0.06, 0.06, 0.06), P, rough=0.8),
             leaf=bmat("leaf", (0.07, 0.15, 0.045), P, rough=0.9, noise=(8, 0.25), bump=(25, 0.6)),
             wood=bmat("deck", (0.27, 0.145, 0.07), P, rough=0.7, noise=(3, 0.1)))
    winter = season == "winter"
    plan = [(CX0, CY0), (CX1, CY0), (CX1, CWY0), (CWX, CWY0), (CWX, CWY1), (CX1, CWY1), (CX1, CY1), (CX0, CY1)]
    poly("plinth", outset(plan, 0.04), 0, 0.44, m["stone"], P)
    poly("wall", plan, 0.4, H, m["wall"], P)
    corner_roofs(P, m, roof, winter)
    corner_porch(P, m)

    wins = []

    def rooms(side, p, places, seed, key=None):
        """places: (階, 窓の番号, 位置) の並び"""
        for fl, i, a in places:
            room(P, m, wins, side, p, a, fl, seed + 10 * fl + i, LIT_CORNER.get((key or side, fl, i)))

    # 道の側: 主屋の妻（+y）は番号 0 の表と同じ 3 列、翼の妻（+x）は 2 列
    front = [CXM + a for a in (-3.6, 0.0, 3.6)]
    wc = (CWY0 + CWY1) / 2
    rooms("+y", CY1, [(fl, i, a) for fl in (0, 1) for i, a in enumerate(front)], 1000)
    rooms("+x", CWX, [(fl, i, wc + a) for fl in (0, 1) for i, a in enumerate((-1.6, 1.6))], 1300)
    # ポーチの上: 翼の窓と、バルコニーへの掃き出し窓（ガラスは明るい側だけ。番号 0 と同じ）。ポーチの奥は小窓
    rooms("+y", CWY1, [(1, 0, 5.75)], 1600, "wing+y")
    pale = dict(m, g_lo=m["g_hi"])
    window(P, "+x", CX1, 3.35, 3.2, 1.2, 1.95, pale, 1011)
    # 裏の妻（-y）と翼の裏
    rooms("-y", CY0, [(1, 0, front[0]), (1, 1, front[1]), (1, 2, front[2]), (0, 2, front[2])], 2300)
    garden_window(P, m, "-y", CY0, front[0] + 0.3, 5018)
    back_door(P, m, "-y", CY0, 0.0, m["door"], lit=True)
    ac_unit(P, "-y", CY0, -2.0, m["acb"], m["acf"])
    rooms("-y", CWY0, [(1, 5, 5.9), (0, 5, 5.9)], 2300)
    # 軒の側（-x）
    rooms("-x", CX0, [(1, 0, -2.9), (1, 2, 2.7), (0, 0, -2.9), (0, 2, 2.7)], 2600)
    for z in (1.8, 4.4):
        bath_window(P, m, "-x", CX0, -0.1, z)
        wins.append(("-x", CX0, -0.1, z, 0.6))
    meters(P, m, "-x", CX0, 1.15)
    pipe(P, m, "-x", CX0, -1.1)
    for side, p, a, z in (("+y", CY1, CXM, H + 1.25), ("-y", CY0, CXM, H + 1.25), ("+x", CWX, wc, H + 0.55)):
        gable_vent(P, side, p, a, z, m["trim"], m["dark"])
    stains(P, wins, (("+y", CY1, CXM - 1.8, 2.6, 3.5, 0.5), ("+y", CY1, 3.75, 1.0, 2.1, 0.3), ("+x", CWX, wc, 2.7, 3.7, 0.5),
                     ("-y", CY0, 0.6, 3.2, 4.2, 0.4), ("-x", CX0, 1.2, 2.8, 3.9, 0.45)))
    for i, (x, y) in enumerate(((front[0] - 0.6, CY1 + 0.55), (front[0] + 0.6, CY1 + 0.55), (front[1] - 0.5, CY1 + 0.55), (front[1] + 0.6, CY1 + 0.55),
                                (front[2], CY1 + 0.55), (CWX + 0.55, wc - 2.2), (CWX + 0.55, wc - 1.1), (CWX + 0.55, wc + 1.2),
                                (front[2] - 0.6, CY0 - 0.55), (front[2] + 0.6, CY0 - 0.55), (5.4, CWY0 - 0.55), (6.5, CWY0 - 0.55),
                                (CX0 - 0.55, -3.5), (CX0 - 0.55, -2.3), (CX0 - 0.55, 2.2), (CX0 - 0.55, 3.3))):
        shrub(P, x, y, 0.55 - 0.1 * (i % 2), 0.85, m["leaf"], 70 + i)
    garden_tree(P, *TREE)
    if winter:
        snow_on_tree(P)
