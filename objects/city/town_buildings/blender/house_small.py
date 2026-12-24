"""小さな戸建て（pak256_house_small）の Blender モデル。MIT License。

tools/blender/run.py が読む（docs/blender-art.md の「モデルの決まり」）。変種は summer（夏）と winter（冬。屋根に雪）と、
向きの番号を付けた summer_<n>・winter_<n>（n = 0〜7。回し方は turns.py。番号の無い名前は番号 0 と同じ）。
夜の灯り（窓の一部・玄関の上の段）は tools/lights.py。
- 大きさと位置は Blender にする前の PIL の絵（当時の draw_buildings.py）と同じ: 幅 9m（x）× 奥行き 7m（y）、2 階建ての壁 6m、棟まで 2.6m。
  中心は (0, 0.02 × 26.4m)。切妻の棟は x の向きで、妻は x の両端。画面の左の面（+y）が表（玄関）、右の面（+x）が妻。
- 冬は、瓦の屋根・棟・煙突の笠に雪を載せる。壁・窓・庇・植え込みは夏と同じ。
  雪は瓦の段の上に 0.1〜0.2m の厚い塊で作り、段の線を浅く残して屋根の形を読ませる。軒先で少し垂れる。
- 裏（-y）の掃き出し窓と濡れ縁・浴室の小窓・排水の管・計器と、裏側の妻（-x）の換気口は、番号 1〜3 だけに作る（番号 0 では見えない）。
- 番号 4〜7 は角の形（L 字。corner_house）: 角を 45° に落とした面に玄関、くぼんだ側は庭（掃き出し窓・濡れ縁・2 階のバルコニー）。
  +x の面と -x の妻に勝手口（番号 5・7 で、手前の面に出入口が見えるように）。
  階数・軒の高さ・軒先の高さ・棟の高さ（8.6m）・色・部品は番号 0〜3 と同じ。棟の奥行きが 6m と浅い分だけ、屋根の勾配が少し急になる。
"""
import random

import bpy

import parts_apartment_2 as A2
import turns
from common import TILE_M, box, cyl
from parts import (ac_unit, bmat, decal_mat, prism, roof_courses, shrub, slab, slope, snow_cap, snow_courses, snow_edge,
                   snow_mat, wbox, window_cur, window_sash)
from parts_corner import C22, S22, gable_roof as gable_roof_apart, outset, place, poly, roof_l
from parts_house import balcony, gable_vent, lit_glass, lit_step, porch, stains, window
from row_house import back_door, meters, open_seed

CELL = 256
ORIGIN_Y = 192
VARIANTS = turns.variants(("summer", "winter"))

W, D, H, RH = 9.0, 7.0, 6.0, 2.6        # 幅・奥行き・壁の高さ・棟の高さ（壁の上から）
OV, EAVE = 0.45, 0.5                    # 妻の側の屋根の出・軒の出
PITCH = 0.5                             # 瓦の段（実物 0.3m を誇張。256 で約 4px）
# カーテンの掛け方。面ごとの種（面・階・窓の整数）で窓ごとに選ぶ
CURTAINS = ("left", "open", "both", "right", "both", "top", "left", "right")
SIDE_ID = {"+y": 1, "-y": 2, "+x": 3, "-x": 4}
# 夜に点く窓 {(面, 階, 窓): 灯り}（見える 9 つのうち 2 つ）。妻の 1 階の奥の台所と、2 階の手前の部屋。
# カーテンが両端だけで、左右のガラスが両方見える窓を選ぶ。表（+y）の窓は、片側だけのカーテン（光る所が等倍で幅 1px の縦線になる）か
# 上だけのカーテン（小さな点になる）なので点けず、表は玄関の段だけが光る（#1004）
LIT = {("+x", 0, 0): "warm", ("+x", 1, 1): "warm_dim"}
# 裏の面と裏側の妻（番号 1〜3）。カーテンが両端だけか、開いた窓
LIT_BACK = {("-y", 1, 1): "warm", ("-x", 1, 0): "warm_dim"}

# 角の形（番号 4〜7。L 字）。道の側の面・妻の面・棟の奥行きの半分・棟の交点・くぼんだ角（庭）。x と y で同じ
CE, CO, CHALF = 4.6, -5.0, 3.0
CJ, CN = CE - CHALF, CE - 2 * CHALF
CCUT = CE - 2 * CHALF * S22 / (S22 + C22)   # 45° に落とした角の、+y の面・+x の面の端
CBAY = (CCUT - CO) / 3                  # 柱間（約 2.6m。番号 0 の表は約 2.8m）
CBAYS = [CO + CBAY * (i + 0.5) for i in range(3)]
CDOOR = 1                               # +x の面の、勝手口のある柱間
CBACK = CJ - 1.3                        # -x の妻の勝手口（番号 0 の -x と同じ、中心から 1.3m）
CYARD = -3.3                            # 庭の側の窓の中心
CEAVE = EAVE * (RH / (D / 2)) / (RH / CHALF)    # 軒の出。勾配が急な分だけ短くして、軒先の高さをそろえる
# 夜の灯り（どの番号も、見える面に 2〜3 部屋と玄関か勝手口の段）
LIT_CORNER = {("+y", 1, 0): "warm", ("+x", 1, 2): "warm_dim", ("-x", 1, 1): "warm_dim", ("-y", 1, 0): "warm", ("yard-y", 1): "warm"}


def build(variant):
    season, n = turns.split(variant)
    P = bpy.data.objects.new("house", None)
    bpy.context.scene.collection.objects.link(P)
    (corner_house if turns.is_corner(n) else straight_house)(P, season, n)
    return turns.turn(P, n)


def roof(P, x0, x1, y0, y1, ym, ze, zr, mats, brick, stone):
    """番号 0 の屋根と煙突（妻の端で同じ平面が重なる、元からの形。物を作る順も変えない。順が変わると、描いた絵の画素が 1 段ずれる）"""
    tile, butt, fas, gut = mats
    # 屋根: 2 枚の板と、その上の瓦の段（下端が 0.14m 浮いたくさび。段の下端の面と上面の下端 0.1m を暗く）
    slab("roofA", x0 - OV, x1 + OV, y0 - EAVE, ym, ze, zr, 0.14, tile, P)
    slab("roofB", x0 - OV, x1 + OV, ym, y1 + EAVE, zr, ze, 0.14, tile, P)
    roof_courses("crsA", P, x0 - OV, x1 + OV, y0 - EAVE, ze, ym, zr, 0.06, PITCH, 0.14, tile, butt, 0.1)
    roof_courses("crsB", P, x0 - OV, x1 + OV, y1 + EAVE, ze, ym, zr, 0.06, PITCH, 0.14, tile, butt, 0.1)
    box("ridge", x0 - OV, x1 + OV, ym - 0.2, ym + 0.2, H + RH - 0.02, H + RH + 0.24, tile, bevel=0.06, parent=P)
    chimney(P, x0 + 1.4, ym - 0.9, brick, stone)

    # 軒: 鼻隠し（0.22m）・軒樋（半径 0.12m に誇張）・縦樋（角 0.14m に誇張）・破風板（0.3m）
    for sgn, ye in ((-1, y0 - EAVE), (1, y1 + EAVE)):
        box("fascia", x0 - OV, x1 + OV, min(ye, ye - 0.06 * sgn), max(ye, ye - 0.06 * sgn), ze - 0.2, ze + 0.06, fas, parent=P)
        cyl("gut", 0, ye + 0.1 * sgn, ze - 0.12, 0.12, W + 2 * OV, "x", gut, verts=12, parent=P)
        # 縦樋は壁に沿わせ（壁から 0.03〜0.17m）、上で軒樋へ横に渡す
        yw = y1 if sgn > 0 else y0
        for xd in (x0 + 0.25, x1 - 0.25):
            box("dsp", xd - 0.07, xd + 0.07, min(yw + 0.03 * sgn, yw + 0.17 * sgn), max(yw + 0.03 * sgn, yw + 0.17 * sgn),
                0.3, ze - 0.36, gut, parent=P)
            box("dsp2", xd - 0.07, xd + 0.07, min(ye + 0.1 * sgn, yw), max(ye + 0.1 * sgn, yw),
                ze - 0.5, ze - 0.36, gut, parent=P)
    for xe in (x0 - OV - 0.02, x1 + OV - 0.06):
        for (ya_, za_, yb_, zb_) in ((y0 - EAVE, ze, ym, zr), (ym, zr, y1 + EAVE, ze)):
            slab("verge", xe, xe + 0.08, ya_, yb_, za_ - 0.12, zb_ - 0.12, 0.3, fas, P)


def chimney(P, x, y, brick, stone):
    """煙突（0.8m 角）と笠。(x, y) は -x・-y の側の角"""
    box("chim", x, x + 0.8, y, y + 0.8, H + 0.4, H + RH + 1.5, brick, parent=P)
    box("chimcap", x - 0.1, x + 0.9, y - 0.1, y + 0.9, H + RH + 1.4, H + RH + 1.6, stone, parent=P)


def straight_house(P, season, n):
    """番号 0〜3 の形（正面 +y）。番号 0 の画素を変えないよう、足した裏の部品と、重なる面をずらした屋根は番号 1〜3 だけ"""
    back = n > 0
    cx, cy = 0.0, 0.02 * TILE_M
    x0, x1, y0, y1 = cx - W / 2, cx + W / 2, cy - D / 2, cy + D / 2
    ym = (y0 + y1) / 2
    drop = EAVE * RH / (D / 2)          # 軒の出の分だけ軒先が下がる
    ze = H - drop                       # 軒先の高さ（斜面の中心線）
    zr = H + RH + 0.06                  # 棟の高さ（斜面の中心線）

    # 材質。色は今の絵の壁 (232,226,208)・屋根 (128,78,62) に寄せた。汚れは地面から 0.4〜1.4m だけ
    plaster = bmat("plaster", (0.95, 0.86, 0.66), P, rough=0.92, spec=0.15, noise=(2.2, 0.06), bump=(60, 0.12),
                   streak=(1.6, 0.07), grime=(0.18, 0.4, 1.4))
    stone = bmat("plinth", (0.30, 0.29, 0.27), P, rough=0.95, noise=(6, 0.1), bump=(60, 0.3))
    tile = bmat("rooftile", (0.24, 0.083, 0.048), P, rough=0.7, spec=0.25, noise=(2.5, 0.10), bump=(30, 0.25))
    white = bmat("trim", (0.75, 0.74, 0.70), P, rough=0.55)
    wood = bmat("door", (0.22, 0.11, 0.05), P, rough=0.55, noise=(20, 0.15))
    brick = bmat("chimney", (0.30, 0.1, 0.07), P, rough=0.9, bump=(80, 0.4), noise=(10, 0.12))

    # 基礎・壁・妻
    box("plinth", x0 - 0.04, x1 + 0.04, y0 - 0.04, y1 + 0.04, 0, 0.44 if back else 0.45, stone, parent=P)
    box("wall", x0, x1, y0, y1, 0.4, H, plaster, parent=P)
    prism("gable1", x0, x1, y0, y1, H, H + RH, plaster, P)

    mats = (tile, bmat("tilebutt", (0.09, 0.03, 0.02), P, rough=0.8), bmat("fascia", (0.62, 0.60, 0.56), P, rough=0.6),
            bmat("gutter", (0.30, 0.28, 0.26), P, rough=0.5, spec=0.4))
    if back:
        gable_roof_apart(P, x0, x1, y0, y1, H, RH, OV, EAVE, PITCH, mats, (x0 + 0.25, x1 - 0.25))
        chimney(P, x0 + 1.4, ym - 0.9, brick, stone)
    else:
        roof(P, x0, x1, y0, y1, ym, ze, zr, mats, brick, stone)

    # 窓: 引き違い（アルミの枠・下の濃いガラス・上の空の映り）に、窓ごとのカーテン
    sash = bmat("sash", (0.42, 0.42, 0.40), P, rough=0.35, metal=0.6)
    g_lo = bmat("hglass_lo", (0.05, 0.075, 0.10), P, rough=0.08, spec=0.5)
    g_hi = bmat("hglass_hi", (0.16, 0.21, 0.27), P, rough=0.08, spec=0.5)
    curtain = bmat("curtain", (0.62, 0.56, 0.44), P, rough=0.9)

    def win(side, p, a, zb, i, fl, lit=None):
        kind = CURTAINS[random.Random(1000 * SIDE_ID[side] + 10 * fl + i).randrange(len(CURTAINS))]
        before = set(P.children)
        window_cur(P, side, p, a, zb, 1.2, 1.5, sash, g_lo, g_hi, white, kind, curtain)
        if lit:
            lit_glass(P, before, side, a, zb, 1.2, 1.5, g_lo, g_hi, sash, kind, lit)

    wins = []   # (面, 壁の位置, 面に沿った位置, 下端)。窓の下の染みを付けるため
    for fl, zb in enumerate((0.95, 3.65)):
        for i, a in enumerate((x0 + W * 0.2, x0 + W * 0.52, x0 + W * 0.82)):
            if fl == 0 and i == 0:
                continue        # 1 階の左は玄関
            win("+y", y1, a, zb, i + fl, fl, LIT.get(("+y", fl, i)))
            wins.append(("+y", y1, a, zb))
        for i, a in enumerate((x0 + W * 0.25, x0 + W * 0.75)):
            if back and fl == 0 and i == 1:
                continue        # 1 階の右は掃き出し窓（back_side）
            win("-y", y0, a, zb, i + fl, fl, LIT_BACK.get(("-y", fl, i)) if back else None)
            if back:
                wins.append(("-y", y0, a, zb))
        for i, a in enumerate((cy - 1.7, cy + 1.7)):
            win("+x", x1, a, zb, i + fl, fl, LIT.get(("+x", fl, i)))
            wins.append(("+x", x1, a, zb))
            if fl == 0:
                continue        # -x の 1 階は勝手口と小窓（下）
            win("-x", x0, a, zb, i + fl + 1, fl, LIT_BACK.get(("-x", fl, i)) if back else None)
            wins.append(("-x", x0, a, zb))

    # 裏（-x の妻）の 1 階: 勝手口（0.8×2.0m の戸・白い枠・0.5m の小庇・踏み台）と、浴室の高い小窓（0.6×0.5m）
    ad = cy - 1.3
    wbox(P, "-x", x0, ad - 0.5, ad + 0.5, -0.02, 0.08, 0.45, 2.55, white)
    wbox(P, "-x", x0, ad - 0.4, ad + 0.4, -0.06, 0.1, 0.5, 2.45, bmat("backdoor", (0.16, 0.14, 0.12), P, rough=0.4, metal=0.5))
    wbox(P, "-x", x0, ad - 0.06, ad + 0.06, -0.06, 0.12, 1.6, 2.3, g_hi)
    wbox(P, "-x", x0, ad - 0.7, ad + 0.7, -0.02, 0.55, 2.7, 2.84, white)
    wbox(P, "-x", x0, ad - 0.55, ad + 0.55, 0.0, 0.5, 0.0, 0.3, stone)
    window_sash(P, "-x", x0, cy + 1.7, 1.9, 0.6, 0.5, sash, g_hi, g_hi, white)
    wins.append(("-x", x0, cy + 1.7, 1.9))

    # 窓の下の染み（水切りから下へ、縦の筋）と補修跡（明るい斑）。壁から 0.006〜0.012m 浮かせた半透明の薄い板
    stain = decal_mat("stain", (0.42, 0.37, 0.30), 0.42, 0.0, streaky=0.55)
    repair = decal_mat("repair", (0.97, 0.93, 0.83), 0.5, 0.5)
    hw = 0.61 if back else 0.62         # 0.62 は玄関の枠の横の面と重なる
    for side, p, a, zb in wins:
        wbox(P, side, p, a - hw, a + hw, 0.006, 0.012, max(0.5, zb - 1.1), zb - 0.19, stain, name="stain")
    for side, p, a, z0, z1, hw in (("+y", y1, x0 + W * 0.36, 2.55, 3.4, 0.55), ("+x", x1, cy + 0.1, 1.1, 2.5, 0.6),
                                   ("-x", x0, cy + 0.4, 3.0, 4.3, 0.55), ("+y", y1, x0 + W * 0.95, 1.0, 2.0, 0.25)):
        wbox(P, side, p, a - hw, a + hw, 0.006, 0.012, z0, z1, repair, name="repair")

    # 玄関: 戸 1.0×2.1m・枠・縦長の明かり取り・2 段の階段・深い庇（0.9m）・袖壁（厚さ 0.16m、地面から庇の下面まで）
    dx = x0 + W * 0.2
    wbox(P, "+y", y1, dx - 0.62, dx + 0.62, -0.02, 0.08, 0.45, 2.75, white)
    wbox(P, "+y", y1, dx - 0.5, dx + 0.5, -0.06, 0.1, 0.5, 2.62, wood)
    wbox(P, "+y", y1, dx + 0.12, dx + 0.32, -0.06, 0.12, 0.8, 2.35, g_hi)
    wbox(P, "+y", y1, dx - 0.9, dx + 0.9, 0.0, 1.0, 0.0, 0.25, stone)
    before = set(P.children)
    wbox(P, "+y", y1, dx - 0.75, dx + 0.75, 0.0, 0.6, 0.25, 0.45, stone)
    lit_step(P, before, "+y", y1, dx, stone)
    wbox(P, "+y", y1, dx - 0.85, dx + 0.85, -0.02, 0.9, 2.9, 3.06, white)
    # 袖壁は、戸を隠さない側（カメラから遠い側）。番号 3 だけ右
    wa = dx - 1.02 if turns.near_end(n, "+y") >= 0 else dx + 0.86
    wbox(P, "+y", y1, wa, wa + 0.16, 0.0, 0.95, 0.0, 2.9, plaster, name="wing")

    # 庭: 室外機を妻の両側に対で、正面の窓の下と妻の前に低い植え込み
    acb = bmat("acbody", (0.70, 0.70, 0.67), P, rough=0.5)
    acf = bmat("acfan", (0.06, 0.06, 0.06), P, rough=0.8)
    ac_unit(P, "+x", x1, cy - 2.6, acb, acf)
    ac_unit(P, "-x", x0, cy - 2.6, acb, acf)
    leaf = bmat("leaf", (0.07, 0.15, 0.045), P, rough=0.9, noise=(8, 0.25), bump=(25, 0.6))
    for i, (sx, r) in enumerate(((x0 + W * 0.52, 0.55), (x0 + W * 0.67, 0.45), (x0 + W * 0.82, 0.55))):
        shrub(P, sx, y1 + 0.55, r, 0.85, leaf, 10 + i)
    for j, sy in enumerate((cy + 0.0, cy + 2.6)):
        shrub(P, x1 + 0.55, sy, 0.5, 0.8, leaf, 20 + j)
        shrub(P, x0 - 0.55, sy, 0.5, 0.8, leaf, 30 + j)

    if back:
        m = {"wall": plaster, "stone": stone, "trim": white, "sash": sash, "g_lo": g_lo, "g_hi": g_hi, "curtain": curtain, "wood": deck_mat(P),
             "dark": bmat("ventdark", (0.04, 0.04, 0.045), P, rough=0.8), "acb": acb, "acf": acf, "leaf": leaf, "gut": mats[3]}
        back_side(P, m, x0, y0, cy)
    if season == "winter":
        if back:
            snow = A2.gable_snow(P, x0, x1, y0, y1, OV, EAVE, PITCH, ym, ze, zr)
            snow_cap("snowChim", P, x0 + 1.3, x0 + 2.3, ym - 1.0, ym, H + RH + 1.6, 0.14, snow)
        else:
            add_snow(P, x0, x1, y0, y1, ym, ze, zr)


def add_snow(P, x0, x1, y0, y1, ym, ze, zr):
    """屋根の雪。瓦の段（斜面の中心線から 0.06〜0.20m）を覆う塊を、段と同じ 0.5m ごとに作る。
    塊の上面は中心線から 0.30m（段の下端）〜 0.26m（段の上端）。段の下端が 0.04m 高いので、雪の上にも段の線が浅く残る。"""
    snow = snow_mat(P)
    nb, depth, lip = 0.05, 0.21, 0.04
    over = 0.10          # 軒の先へ出す長さ（斜面に沿って）
    xs0, xs1 = x0 - OV + 0.02, x1 + OV - 0.02     # 妻の側は屋根の端から 0.02m 内側（はみ出さない）
    snow_courses("snowA", P, xs0, xs1, y0 - EAVE, ze, ym, zr, nb, depth, PITCH, lip, over, snow)
    snow_courses("snowB", P, xs0, xs1, y1 + EAVE, ze, ym, zr, nb, depth, PITCH, lip, over, snow)
    # 軒先の垂れ: 雪の塊の軒の側の下の角に沿う、上下につぶれた丸い棒
    for name, ya in (("snowEaveA", y0 - EAVE), ("snowEaveB", y1 + EAVE)):
        _, uy, uz, ny, nz = slope(ya, ze, ym, zr)
        s, n = -over + 0.04, nb + 0.08
        snow_edge(name, P, xs0, xs1, ya + uy * s + ny * n, ze + uz * s + nz * n, 0.10, snow)
    # 棟: 両側の塊の間を丸い塊で埋める（棟の厚みが読めるよう、上面より少し盛る）
    box("snowRidge", xs0, xs1, ym - 0.32, ym + 0.32, zr - 0.1, zr + 0.42, snow, bevel=0.14, parent=P, seg=3)
    # 煙突の笠
    snow_cap("snowChim", P, x0 + 1.3, x0 + 2.3, ym - 1.0, ym, H + RH + 1.6, 0.14, snow)


# ---------- 裏の部品（番号 1〜7） ----------
def deck_mat(P):
    return bmat("deck", (0.27, 0.145, 0.07), P, rough=0.7, noise=(3, 0.1))


def garden_window(P, m, side, p, a, seed, canopy=True):
    """庭へ出る掃き出し窓（1.7×2.0m）と、木の濡れ縁（出 0.9m）・踏み石。canopy: 小さな庇（バルコニーの下では付けない）"""
    window(P, side, p, a, 0.62, 1.7, 2.0, dict(m, g_lo=m["g_hi"]), seed)
    wbox(P, side, p, a - 1.15, a + 1.15, 0.05, 0.95, 0.24, 0.4, m["wood"], name="deck")
    for s in (-0.95, 0.95):
        wbox(P, side, p, a + s - 0.08, a + s + 0.08, 0.7, 0.86, 0.0, 0.24, m["wood"], name="deckleg")
    wbox(P, side, p, a - 0.5, a + 0.5, 1.02, 1.5, 0.0, 0.18, m["stone"], name="deckstep")
    if canopy:
        wbox(P, side, p, a - 1.1, a + 1.1, -0.02, 0.7, 2.86, 3.0, m["trim"], name="gwcanopy")


def bath_window(P, m, side, p, a, z):
    """浴室・洗面の小窓（0.6×0.6m。すりガラスの明るい面だけ）"""
    window_sash(P, side, p, a, z, 0.6, 0.6, m["sash"], m["g_hi"], m["g_hi"], m["trim"])


def pipe(P, m, side, p, a, z1=5.0):
    """排水の管: 壁に沿う縦の管と、2 階の受けの箱"""
    wbox(P, side, p, a - 0.08, a + 0.08, 0.03, 0.18, 0.3, z1, m["gut"], name="pipe")
    wbox(P, side, p, a - 0.16, a + 0.16, 0.02, 0.24, 3.3, 3.6, m["gut"], name="pipebox")


def back_side(P, m, x0, y0, cy):
    """番号 1〜3 で足す、裏の面（-y）と裏側の妻（-x）の部品。-x の勝手口と窓は番号 0 と共通（straight_house）"""
    garden_window(P, m, "-y", y0, x0 + W * 0.75, 5012)
    bath_window(P, m, "-y", y0, -0.2, 4.3)
    bath_window(P, m, "-y", y0, -0.2, 1.75)
    pipe(P, m, "-y", y0, -0.95)
    ac_unit(P, "-y", y0, -0.2, m["acb"], m["acf"])
    for i, (sx, r) in enumerate(((x0 + W * 0.17, 0.5), (x0 + W * 0.31, 0.45))):
        shrub(P, sx, y0 - 0.55, r, 0.8, m["leaf"], 40 + i)
    gable_vent(P, "-x", x0, cy, H + 0.7, m["trim"], m["dark"])
    meters(P, m, "-x", x0, cy + 0.1)
    stains(P, (("-y", y0, -0.2, 4.3, 0.6), ("-y", y0, -0.2, 1.75, 0.6)),
           (("-y", y0, x0 + W * 0.62, 3.2, 4.4, 0.4), ("-y", y0, x0 + W * 0.08, 2.4, 3.2, 0.3)))


# ---------- 角の形（番号 4〜7） ----------
def corner_materials(P):
    """材質（名前と値は straight_house と同じ）"""
    return {
        "wall": bmat("plaster", (0.95, 0.86, 0.66), P, rough=0.92, spec=0.15, noise=(2.2, 0.06), bump=(60, 0.12),
                     streak=(1.6, 0.07), grime=(0.18, 0.4, 1.4)),
        "stone": bmat("plinth", (0.30, 0.29, 0.27), P, rough=0.95, noise=(6, 0.1), bump=(60, 0.3)),
        "trim": bmat("trim", (0.75, 0.74, 0.70), P, rough=0.55),
        "door": bmat("door", (0.22, 0.11, 0.05), P, rough=0.55, noise=(20, 0.15)),
        "door2": bmat("backdoor", (0.16, 0.14, 0.12), P, rough=0.4, metal=0.5),
        "brick": bmat("chimney", (0.30, 0.1, 0.07), P, rough=0.9, bump=(80, 0.4), noise=(10, 0.12)),
        "sash": bmat("sash", (0.42, 0.42, 0.40), P, rough=0.35, metal=0.6),
        "g_lo": bmat("hglass_lo", (0.05, 0.075, 0.10), P, rough=0.08, spec=0.5),
        "g_hi": bmat("hglass_hi", (0.16, 0.21, 0.27), P, rough=0.08, spec=0.5),
        "curtain": bmat("curtain", (0.62, 0.56, 0.44), P, rough=0.9),
        "dark": bmat("ventdark", (0.04, 0.04, 0.045), P, rough=0.8),
        "acb": bmat("acbody", (0.70, 0.70, 0.67), P, rough=0.5),
        "acf": bmat("acfan", (0.06, 0.06, 0.06), P, rough=0.8),
        "leaf": bmat("leaf", (0.07, 0.15, 0.045), P, rough=0.9, noise=(8, 0.25), bump=(25, 0.6)),
        "wood": deck_mat(P),
        "gut": bmat("gutter", (0.30, 0.28, 0.26), P, rough=0.5, spec=0.4),
        "roof": (bmat("rooftile", (0.24, 0.083, 0.048), P, rough=0.7, spec=0.25, noise=(2.5, 0.10), bump=(30, 0.25)),
                 bmat("tilebutt", (0.09, 0.03, 0.02), P, rough=0.8),
                 bmat("fascia", (0.62, 0.60, 0.56), P, rough=0.6),
                 bmat("gutter", (0.30, 0.28, 0.26), P, rough=0.5, spec=0.4)),
    }


def corner_house(P, season, n):
    """角に沿う L 字の戸建て。番号 4 の向き（+y と +x が道）で作る（n は使わない。どの番号も同じ形を回す）"""
    m = corner_materials(P)
    winter = season == "winter"
    floors = (0.95, 3.65)
    plan = [(CO, CN), (CN, CN), (CN, CO), (CE, CO), (CE, CCUT), (CCUT, CE), (CO, CE)]
    poly("plinth", outset(plan, 0.04), 0, 0.44, m["stone"], P)
    poly("wall", plan, 0.4, H, m["wall"], P)
    roof_l(P, CJ, CHALF, H, RH, CJ - CO, OV, CEAVE, PITCH, m["roof"], m["wall"], (CO - CJ + 0.25, CCUT - CJ - 0.2), winter)
    chimney(P, CO + 1.4, CJ - 0.9, m["brick"], m["stone"])
    if winter:
        snow_cap("snowChim", P, CO + 1.3, CO + 2.3, CJ - 1.0, CJ, H + RH + 1.6, 0.14, snow_mat(P))

    wins = []

    def room(side, p, a, fl, seed):
        lit = LIT_CORNER.get((side, fl, seed % 10))
        window(P, side, p, a, floors[fl], 1.2, 1.5, m, open_seed(seed) if lit else seed, lit)
        wins.append((side, p, a, floors[fl], 1.2))

    # 道の側の 2 面: 窓は番号 0 の表と同じ大きさ。+x の 1 階の中央は勝手口
    for k, side in enumerate(("+y", "+x")):
        for fl in range(2):
            for i, a in enumerate(CBAYS):
                if k == 0 or fl or i != CDOOR:
                    room(side, CE, a, fl, 1000 + 300 * k + 10 * fl + i)
        for i, a in enumerate(CBAYS):
            if k == 0 or i != CDOOR:
                q = (a, CE + 0.55)
                shrub(P, *(q[::-1] if k else q), 0.55 - 0.1 * (i == 1), 0.85, m["leaf"], 10 + 5 * k + i)
    back_door(P, m, "+x", CE, CBAYS[CDOOR], m["door2"], lit=True)
    ac_unit(P, "+x", CE, CBAYS[CDOOR] + 1.25, m["acb"], m["acf"])
    # -x の妻: 1 階は勝手口と浴室の小窓（番号 0 の -x と同じ並び）、2 階は窓 2 つ
    # -y の妻: 1・2 階とも窓 2 つ
    for i, a in enumerate((CJ - 1.7, CJ + 1.7)):
        room("-x", CO, a, 1, 2010 + i)
        for fl in range(2):
            room("-y", CO, a, fl, 2300 + 10 * fl + i)
    back_door(P, m, "-x", CO, CBACK, m["door2"], lit=True)
    bath_window(P, m, "-x", CO, CJ + 1.7, 1.8)
    wins.append(("-x", CO, CJ + 1.7, 1.8, 0.6))
    for side in ("-x", "-y"):
        gable_vent(P, side, CO, CJ, H + 0.7, m["trim"], m["dark"])
    meters(P, m, "-x", CO, CJ + 0.3)
    ac_unit(P, "-y", CO, CJ, m["acb"], m["acf"])
    shrub(P, CO - 0.55, CJ + 1.9, 0.5, 0.8, m["leaf"], 30)
    for i, a in enumerate((CJ - 1.7, CJ + 1.9)):
        shrub(P, a, CO - 0.55, 0.5, 0.8, m["leaf"], 31 + i)
    # 庭の側の 2 面（ガラスは明るい側だけ。art-style.md の 2.6）: -y の壁は掃き出し窓と 2 階のバルコニー、-x の壁は台所の窓・管・室外機
    pale = dict(m, g_lo=m["g_hi"])
    garden_window(P, m, "-y", CN, CYARD, 5018, canopy=False)
    before = set(P.children)
    window(P, "-y", CN, CYARD, 3.2, 1.5, 1.95, pale, 5012)
    # 腰壁に隠れる下の 0.5m は光らせない（5012 はカーテンの開いた窓）
    lit_glass(P, before, "-y", CYARD, 3.7, 1.5, 1.45, m["g_hi"], m["g_hi"], m["sash"], "open", LIT_CORNER["yard-y", 1])
    balcony(P, "-y", CN, CYARD - 1.3, CYARD + 1.3, 1.0, 3.0, m["trim"], m["wall"], m["trim"])
    for fl in range(2):
        window(P, "-x", CN, CYARD, floors[fl], 1.2, 1.5, pale, 3000 + 7 * fl)
        wins.append(("-x", CN, CYARD, floors[fl], 1.2))
    pipe(P, m, "-x", CN, CYARD + 1.05)
    ac_unit(P, "-x", CN, CYARD, m["acb"], m["acf"])
    stains(P, wins, (("+y", CE, CBAYS[1] + 1.3, 2.5, 3.4, 0.4), ("+x", CE, CBAYS[1] + 1.3, 3.2, 4.4, 0.35), ("-x", CO, CJ, 3.0, 4.3, 0.5),
                     ("-y", CO, CJ + 0.1, 2.6, 3.8, 0.45)))

    # 45° に落とした面: 玄関（番号 0 と同じ戸・階段・庇。袖壁の代わりに 2 本の柱）と、2 階の窓
    before = set(P.children)
    porch(P, "+y", CHALF, 0.0, m, m["door"], wing=0, canopy=(1.08, 1.1), lit=True)
    wbox(P, "+y", CHALF, -1.12, 1.12, 1.01, 1.15, 2.84, 3.12, m["trim"], name="canopyedge")
    for s in (-1, 1):
        wbox(P, "+y", CHALF, s * 0.96 - 0.09, s * 0.96 + 0.09, 0.84, 1.03, 0.0, 2.92, m["trim"], name="post")
    window(P, "+y", CHALF, 0.0, floors[1], 1.4, 1.5, m, 5016)
    stains(P, (("+y", CHALF, 0.0, floors[1], 1.4),), ())
    place(P, before, (CJ, CJ), 45)
