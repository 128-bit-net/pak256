"""やや大きな戸建て（pak256_house_wide）の Blender モデル。MIT License。

tools/blender/run.py が読む（docs/blender-art.md の「モデルの決まり」）。変種は summer（夏）と winter（冬。屋根に雪）。
夜の灯り（窓の一部・玄関の上の段）は tools/lights.py。
- 大きさと位置は Blender にする前の PIL の絵（当時の draw_buildings.py の draw_house_wide）と同じ: 幅 12m（x）× 奥行き 9m（y）、2 階建ての壁 6m、
  棟まで 3.0m、中心は原点。切妻の棟は y の向きで、妻は画面の左の面（+y。玄関のある表）。画面の右の面（+x）は軒の側。
- 部品は戸建て（house_small.py）と同じ作り（parts.py・parts_house.py）。屋根はスレート（今の絵の青灰）を瓦と同じ 0.5m の段で。
  違い: 妻の側が表で、玄関（深い庇・袖壁）は妻の中央。妻の上に換気口。軒の側の 2 階にバルコニー（腰壁）、その下に室外機。
- 部品は「棟が x の向き」の座標（局所）で作り、親を 90° 回す。局所の -x の面 = ゲームの +y（画面の左）、
  局所の +y の面 = ゲームの +x（画面の右）、局所の x = ゲームの -y。材質の模様は親（建物の原点）で取るので、回しても面をまたいでつながる。
- 冬は、屋根の雪だけ変える（瓦の段と同じ 0.5m ごとの塊・軒先の垂れ・棟）。壁・窓・庇・バルコニー・植え込みは夏と同じ。
"""
import math

import bpy

from common import box
from parts import ac_unit, bmat, prism, shrub
from parts_house import balcony, gable_roof, gable_vent, porch, roof_snow, stains, window

CELL = 256
ORIGIN_Y = 192
VARIANTS = ("summer", "winter")

# 局所の座標（棟が x の向き）: WL = 棟の向きの長さ（ゲームの奥行き 9m）、DL = 軒から軒（ゲームの幅 12m）
WL, DL, H, RH = 9.0, 12.0, 6.0, 3.0
OV, EAVE = 0.45, 0.5                    # 妻の側の屋根の出・軒の出
PITCH = 0.5                             # 瓦（スレート）の段（256 で約 4px に誇張）
WIN_W, WIN_H = 1.4, 1.5                 # 窓（今の絵は 1.4×1.6m）
FLOORS = (0.95, 3.75)                   # 窓の下端（1 階・2 階）
# 夜に点く窓 {(局所の面, 階, 窓): 灯り}（見える 9 つのうち 3 つ）。1 階の左の部屋と、2 階の手前の角の部屋（表の右と、角を回った軒の側の手前）
LIT = {("-x", 0, 0): "warm", ("-x", 1, 2): "warm_dim", ("+y", 1, 0): "warm_dim"}


def build(variant):
    P = bpy.data.objects.new("house_wide", None)
    bpy.context.scene.collection.objects.link(P)
    P.rotation_euler = (0.0, 0.0, math.radians(90))   # 局所の棟（x）をゲームの y の向きへ
    x0, x1, y0, y1 = -WL / 2, WL / 2, -DL / 2, DL / 2

    # 材質。色は今の絵の壁 (214,214,200)・屋根 (74,88,104) に寄せた。汚れは地面から 0.4〜1.4m だけ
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
    wood = bmat("door", (0.22, 0.11, 0.05), P, rough=0.55, noise=(20, 0.15))
    dark = bmat("ventdark", (0.04, 0.04, 0.045), P, rough=0.8)

    # 基礎・壁・妻
    box("plinth", x0 - 0.04, x1 + 0.04, y0 - 0.04, y1 + 0.04, 0, 0.45, m["stone"], parent=P)
    box("wall", x0, x1, y0, y1, 0.4, H, m["wall"], parent=P)
    prism("gable", x0, x1, y0, y1, H, H + RH, m["wall"], P)

    # 屋根: 板・段・棟・軒・破風板。縦樋は軒の側の両端
    ym, ze, zr = gable_roof(P, x0, x1, y0, y1, H, RH, OV, EAVE, PITCH, slate, butt, fas, gut, (x0 + 0.25, x1 - 0.25))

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
    porch(P, "-x", x0, 0.0, m, wood, wing=-1, lit=True)
    gable_vent(P, "-x", x0, 0.0, H + 1.25, m["trim"], dark)

    # バルコニー（軒の側の 2 階、奥の窓の前。出 0.9m・腰壁 1.0m）
    balcony(P, "+y", y1, 0.45, 4.05, 0.9, 3.0, m["trim"], m["wall"], m["trim"])

    # 染みと補修跡（縦の面だけ）
    stains(P, wins, (("-x", x0, -2.0, 2.6, 3.5, 0.5), ("-x", x0, 5.2, 1.0, 2.1, 0.3), ("+y", y1, -0.6, 1.2, 2.6, 0.55)))

    # 庭: 室外機はバルコニーの下、植え込みは表の窓の下と軒の側の手前の窓の下
    acb = bmat("acbody", (0.70, 0.70, 0.67), P, rough=0.5)
    acf = bmat("acfan", (0.06, 0.06, 0.06), P, rough=0.8)
    ac_unit(P, "+y", y1, 0.4, acb, acf)
    leaf = bmat("leaf", (0.07, 0.15, 0.045), P, rough=0.9, noise=(8, 0.25), bump=(25, 0.6))
    for i, (a, r) in enumerate(((-4.6, 0.55), (-3.4, 0.45), (3.4, 0.5), (4.6, 0.55))):
        shrub(P, x0 - 0.55, a, r, 0.85, leaf, 40 + i)
    for j, (sx, r) in enumerate(((-2.9, 0.5), (-1.7, 0.45))):
        shrub(P, sx, y1 + 0.55, r, 0.8, leaf, 50 + j)

    if variant == "winter":
        roof_snow(P, x0, x1, y0, y1, OV, EAVE, PITCH, ym, ze, zr)
    return P
