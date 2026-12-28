"""役場（pak256_townhall）の Blender モデル。MIT License。

tools/blender/run.py が読む（docs/blender-art.md の「モデルの決まり」）。変種は summer（夏）と winter（冬。屋根に雪）。
- 大きさと位置は Blender にする前の PIL の絵（当時の draw_buildings.py の draw_townhall）と同じ: 幅 22m（x）× 奥行き 16m（y）、3 階建て（階高 4m）、
  基壇 0〜0.6m（壁の外へ 0.26m）、壁 0.6〜12.25m と軒の蛇腹 12.2〜12.55m（出 0.24m）、パラペットの笠木の上 13.2m。中心は原点。平らな屋根。
  屋上の時計塔は今の絵の足跡（5m 角、x −5.14〜−0.14・y −4.61〜0.39）で 18.2m まで、四角錐の屋根（軒の出 0.26m）の頂点 20.2m。
  屋根の軒は瓦の段の浮きの分だけ 0.1m 下げた（18.1m。外接の上を今の絵に合わせる）。
- 壁は石の色の漆喰（むら・縦の面の雨だれ・下の汚れ）。1 階は少し暗い石（基壇の上の段）、1 階と 2 階の間に蛇腹の帯、
  壁の上に軒の蛇腹、角に付け柱。縁はパラペット（笠木。角で箱を重ねない）。
- 窓は今の絵の列（+y は 6 列、+x は 5 列、3 階とも）。大きさは 1.4×2.0m（今の絵は 1.4×1.6m。中心の高さは同じ）。
  引き違いの窓（2 段のガラス）に、上に石の水切り。階ごとにカーテンの色と掛け方の傾きを変え（1 階は事務室のブラインドを上から、
  2 階は議場の暗い赤のカーテンを片側、3 階はまちまち）、窓ごとに種で選ぶ。
- 正面（+y）の玄関は今の絵の戸の柱間（左から 4 つ目、x = +1.83m）: 木の両開きの戸・明かり取り・石の枠。前に 4 本の柱の玄関の
  ポーチ（石の床・3 段の階段・梁・小さなペディメントと屋根）。今の絵の庇（2.4m 出す）の代わり。
- 時計塔: 角に付け柱、中ほどに帯、上に蛇腹、+y と +x の面に時計（暗い縁・淡い文字盤 径 0.9m・針 2 本。字は描かない）。
  屋根は四角錐で、瓦の段を形で作る（段 0.5m・浮き 0.12m）。
  避雷針・旗は描かない（細い）。
- 細部（#1244。add_fittings）: 天窓 2・煙突 2・屋上の継ぎ目 3・2〜3 階の間の帯・角の石積み・旗ざお（旗は掛けない）。
- 夜の灯り（tools/lights.py）は、一部の部屋の窓（LIT）と、時計の文字盤（本社の時計と同じ dial。昼の色は打ち消して変えない。針と縁は光らせない。#1028）。
- 冬は、屋上の面・笠木・室外機・塔の屋根・ポーチの屋根に雪を載せる。壁・窓・柱は夏と同じ。
- 配置 1〜3 は、配置 0 で見えない裏（-y）と左の横（-x）に back の部品を足して回す（配置 0 には足さない）。どちらも左右対称。
  -y = 中央の張り出し（ペディメント・階段室の丸い頭の大窓・垂れ幕 2 枚・柱 2 本の玄関）と両側の窓、-x = 横の入口・2 階の石のバルコニー・窓。
  時計塔の裏の 2 面にも時計（文字盤は点く）。
"""
import random

import bpy

import turns
from common import box, cyl, light_mat, mat
from parts import bmat, decal_mat, flat_shade_caps, light_window, shrub, snow_mat, wbox, window_cur
from parts_industrial import downpipe, steel_window
from parts_town_a import cone
from parts_town_b import parapet_ring, roof_snow, roof_unit
from parts_town_c import clock, column, gable_y, hip_courses, hip_snow, slab_y, window_hood
from store import BackKit

CELL = 256
ORIGIN_Y = 192
VARIANTS = turns.variants(("summer", "winter"))   # <季節>_<配置の番号>。使うのは 0〜3（render_buildings.py の FOUR）

W, D = 22.0, 16.0                       # 幅（x）・奥行き（y）
FL = 4.0                                # 階高
BASE = 0.6                              # 基壇の上端（1 階の床）
PLINTH_OUT = 0.26                       # 基壇の出（今の絵の 0.01 タイル。左右の外接を決める）
WALL_TOP = 12.25                        # 壁の上端（軒の蛇腹の下）
CORNICE = (12.2, 12.55, 0.24)           # 軒の蛇腹（下・上・出）。出は基壇より小さく（外接を変えない）
TOP = 13.2                              # 屋上の縁（笠木の上）
PAR_T = 0.3                             # パラペットの厚さ
ZR = 12.68                              # 屋上の防水の面
WIN_W, WIN_H = 1.4, 2.0                 # 窓（今の絵は 1.4×1.6m。中心の高さは今の絵と同じ）
COLS_Y = [-W / 2 + W / 6 * (i + 0.5) for i in range(6)]    # +y の窓の列（今の絵）
COLS_X = [-D / 2 + D / 5 * (i + 0.5) for i in range(5)]    # +x の窓の列（今の絵）
DOOR_COL = 3                            # 玄関の柱間（今の絵の戸: 左から 4 つ目）
TOWER = (-5.14, -0.14, -4.61, 0.39)     # 時計塔の足跡（今の絵）
TOWER_TOP = 18.2                        # 塔の壁の上端（今の絵の屋根の軒）
ROOF_OV = 0.26                          # 塔の屋根の軒の出（今の絵の 0.01 タイル）
ROOF_DROP = 0.1                         # 塔の屋根の軒を壁の上端より下げる（瓦の段の浮きの分。外接の上を今の絵に合わせる）
ROOF_RISE = 2.0 + ROOF_DROP             # 塔の屋根の高さ（頂点は今の絵の 20.2m）
CLOCK_Z, CLOCK_R = 16.5, 0.9            # 時計の中心の高さ・文字盤の半径（径 1.8m、256 で約 10×12px。時計として一番はっきり読めた。半径 0.45m は丸い通気口にも見えた）
UNITS = ((5.0, -5.2), (6.6, -5.2))      # 屋上の室外機
# 屋上と壁の細部（#1244）。煙突は、上の奥の角が屋上の縁の奥の線を越えない位置に置く（輪郭を変えない）
SKYLIGHTS = ((3.4, 2.4), (7.2, 2.4))    # 天窓の中心
SKY_W, SKY_D, SKY_H = 2.0, 1.4, 0.5     # 天窓の幅（x）・奥行き（y）・立ち上がり
CHIMNEYS = ((-8.6, -0.5), (9.6, 0.6))   # 煙突の中心
CHIM_W, CHIM_H = 0.9, 1.6               # 煙突の幅・屋上からの高さ
POLE = (1.83, 7.0, 4.0, 0.15)           # 旗ざお（x・y・高さ・半径）。玄関の真上、屋上の縁のすぐ内側。先が塔に掛からない高さ
SEAMS = (-6.7, -0.7, 5.3)               # 屋上の防水の継ぎ目（x）
# 階ごとのカーテン: (材質の番号, 掛け方の並び)。1 階 = 事務室（ブラインドを上から）、2 階 = 議場（厚いカーテンを両側）、3 階 = まちまち
FLOORS = {0: (0, ("top", "top", "open", "top", "left")),
          1: (1, ("left", "right", "left", "right", "open")),
          2: (2, ("left", "open", "both", "right", "top", "open"))}
SIDE_ID = {"+y": 1, "+x": 3}
# 夜に点く窓 {(面, 階, 窓): 灯り}（32 のうち 7。夜の役所で、残っている部屋だけ）: 3 階の角の部屋（表の 2 つと、角を回った横の 1 つ）、
# 2 階の表の 1 部屋、1 階の玄関の脇の 1 つと横の当直の部屋の 2 つ。カーテン・ブラインドの無い（open の）窓だけを選ぶ。
# 右端の窓は warm_dim（本体の縮小は front の右端の列を落とすことがあり、強い灯りだと打ち消した紫の下の色が出る）
LIT = {("+y", 2, 4): "warm", ("+y", 2, 5): "warm", ("+x", 2, 4): "warm",
       ("+y", 1, 2): "warm",
       ("+y", 0, 1): "warm_dim", ("+x", 0, 3): "warm_dim", ("+x", 0, 4): "warm_dim"}


def build(variant):
    variant, n = turns.split(variant)
    P = bpy.data.objects.new("townhall", None)
    bpy.context.scene.collection.objects.link(P)
    x0, x1, y0, y1 = -W / 2, W / 2, -D / 2, D / 2

    # 材質。色は今の絵の壁 (206,198,180)・基壇 (150,146,138)・縁 (186,178,162)・屋上 (120,118,112)・塔の屋根 (64,78,88)・
    # 戸 (92,62,44) に寄せた。汚れは地面から 0.6〜1.6m だけ、雨だれは縦の面だけ
    wall = bmat("th_wall", (0.68, 0.62, 0.50), P, rough=0.9, spec=0.15, noise=(2.2, 0.05), bump=(60, 0.1),
                streak=(1.4, 0.07, True), grime=(0.12, 0.6, 1.6))
    wall1 = bmat("th_wall1", (0.60, 0.56, 0.47), P, rough=0.9, spec=0.15, noise=(2.5, 0.06), bump=(70, 0.15),
                 streak=(1.4, 0.07, True), grime=(0.15, 0.6, 1.6))
    trim = bmat("th_trim", (0.62, 0.58, 0.49), P, rough=0.8, spec=0.2, noise=(2, 0.05), streak=(0.9, 0.18, True))
    plinth = bmat("th_plinth", (0.33, 0.32, 0.29), P, rough=0.95, noise=(6, 0.1), bump=(60, 0.3))
    roofm = bmat("th_roof", (0.17, 0.165, 0.15), P, rough=0.85, noise=(0.8, 0.10), bump=(40, 0.15),
                 noise2=(0.35, 0.14, 0.44, 0.56))
    slate = bmat("th_slate", (0.056, 0.083, 0.105), P, rough=0.6, spec=0.3, noise=(2.5, 0.08), bump=(30, 0.2))
    butt = bmat("th_slatebutt", (0.018, 0.025, 0.032), P, rough=0.8)
    sash = bmat("th_sash", (0.42, 0.42, 0.40), P, rough=0.35, metal=0.6)
    g_lo = bmat("th_glass_lo", (0.05, 0.075, 0.10), P, rough=0.08, spec=0.5)
    g_hi = bmat("th_glass_hi", (0.16, 0.21, 0.27), P, rough=0.08, spec=0.5)
    sill = bmat("th_sill", (0.66, 0.63, 0.55), P, rough=0.6)
    curtains = (bmat("th_blind", (0.50, 0.50, 0.47), P, rough=0.8),
                bmat("th_curtain_red", (0.26, 0.10, 0.075), P, rough=0.9),
                bmat("th_curtain", (0.62, 0.56, 0.44), P, rough=0.9),
                bmat("th_curtain2", (0.55, 0.57, 0.56), P, rough=0.9))
    wood = bmat("th_door", (0.17, 0.085, 0.045), P, rough=0.55, noise=(20, 0.15))
    gut = bmat("th_gutter", (0.36, 0.35, 0.34), P, rough=0.5, spec=0.4)
    mech = bmat("th_mech", (0.60, 0.60, 0.57), P, rough=0.5, noise=(2, 0.05))
    dark = mat("th_dark", (0.02, 0.02, 0.022), rough=0.7)

    # 基壇・1 階の石の壁・2〜3 階の壁・角の付け柱・蛇腹（1〜2 階の間）・軒の蛇腹・パラペット・屋上の面
    box("plinth", x0 - PLINTH_OUT, x1 + PLINTH_OUT, y0 - PLINTH_OUT, y1 + PLINTH_OUT, 0, BASE, plinth, parent=P)
    box("wall1", x0, x1, y0, y1, BASE - 0.05, BASE + FL, wall1, parent=P)
    box("wall", x0, x1, y0, y1, BASE + FL - 0.05, WALL_TOP, wall, parent=P)
    for (cx_, cy_) in ((x0, y0), (x1, y0), (x1, y1), (x0, y1)):
        sx, sy = (1 if cx_ > 0 else -1), (1 if cy_ > 0 else -1)
        box("quoin", min(cx_ - sx * 0.7, cx_ + sx * 0.08), max(cx_ - sx * 0.7, cx_ + sx * 0.08),
            min(cy_ - sy * 0.7, cy_ + sy * 0.08), max(cy_ - sy * 0.7, cy_ + sy * 0.08), BASE - 0.02, CORNICE[0] + 0.02,
            trim, parent=P)
    zb1 = BASE + FL - 0.12
    box("string", x0 - 0.14, x1 + 0.14, y0 - 0.14, y1 + 0.14, zb1, zb1 + 0.24, trim, parent=P)
    zc0, zc1, co = CORNICE
    box("cornice", x0 - co, x1 + co, y0 - co, y1 + co, zc0, zc1, trim, parent=P)
    caps = parapet_ring(P, x0, x1, y0, y1, zc1 - 0.02, TOP, PAR_T, 0.0, wall, trim, cap_h=0.1, cap_out=0.06)
    ri = PAR_T - 0.01
    box("roof", x0 + ri, x1 - ri, y0 + ri, y1 - ri, zc1 - 0.05, ZR, roofm, parent=P)

    # 窓: 今の絵の列。中心の高さは今の絵（各階の床 + 2.2m）。上に石の水切り
    wins = []
    for side, p, cols in (("+y", y1, COLS_Y), ("+x", x1, COLS_X)):
        for fl in range(3):
            ci, kinds = FLOORS[fl]
            zb = BASE + fl * FL + 2.2 - WIN_H / 2
            for i, a in enumerate(cols):
                if side == "+y" and fl == 0 and i == DOOR_COL:
                    continue
                rnd = random.Random(7000 + 100 * SIDE_ID[side] + 10 * fl + i)
                kind = kinds[rnd.randrange(len(kinds))]
                cm = curtains[ci] if ci != 2 else curtains[2 + rnd.randrange(2)]
                lit = LIT.get((side, fl, i))
                before = set(P.children)
                window_cur(P, side, p, a, zb, WIN_W, WIN_H, sash, g_lo, g_hi, sill, kind, cm)
                if lit:
                    light_window(P, before, side, a, zb, WIN_W, WIN_H, kind, {g_lo: lit, g_hi: lit})
                window_hood(P, side, p, a, zb + WIN_H + 0.12, WIN_W, trim)
                wins.append((side, p, a, zb, fl))

    # 窓の下の染み（+x の 2〜3 階の半分の窓。縦の面だけ）
    stain = decal_mat("th_stain", (0.38, 0.34, 0.28), 0.36, 0.0, streaky=0.55)
    rs = random.Random(695)
    for side, p, a, zb, fl in wins:
        if side == "+x" and fl > 0 and rs.random() < 0.5:
            wbox(P, side, p, a - 0.75, a + 0.75, 0.006, 0.012, zb - 1.3, zb - 0.2, stain, name="stain")

    # 玄関（+y、今の絵の戸の柱間）: 石の枠・木の両開きの戸（中央の召し合わせ）・上の明かり取り
    ea = COLS_Y[DOOR_COL]
    wbox(P, "+y", y1, ea - 1.35, ea + 1.35, -0.02, 0.1, BASE, BASE + 3.1, trim, name="doorframe")
    # 戸もポーチの床も光らせない（戸は暗い茶色を打ち消しきれず昼に灰色に寄り、床は柱で切れて点線に見え、昼は石に緑の染みが出た）
    wbox(P, "+y", y1, ea - 1.1, ea + 1.1, -0.06, 0.12, BASE, BASE + 2.4, wood, name="door")
    wbox(P, "+y", y1, ea - 0.05, ea + 0.05, -0.06, 0.14, BASE, BASE + 2.4, dark, name="doormeet")
    wbox(P, "+y", y1, ea - 1.1, ea + 1.1, -0.06, 0.12, BASE + 2.4, BASE + 2.52, trim, name="doortr")
    wbox(P, "+y", y1, ea - 1.1, ea + 1.1, -0.06, 0.11, BASE + 2.52, BASE + 2.95, g_hi, name="doorlight")

    # 玄関のポーチ: 石の床（基壇の高さ）・3 段の階段・4 本の柱・梁・ペディメントと屋根
    px0, px1 = ea - 2.7, ea + 2.7
    py1 = y1 + 2.4                      # 梁の前の面（今の絵の庇の出 2.4m）
    box("porchfloor", px0 + 0.1, px1 - 0.1, y1 + PLINTH_OUT, py1 + 0.1, 0, BASE, plinth, parent=P)
    for k in range(3):
        h = BASE * (3 - k) / 4
        box("porchstep", px0 + 0.1 - 0.05 * k, px1 - 0.1 + 0.05 * k, py1 + 0.1 + 0.35 * k - 0.02, py1 + 0.1 + 0.35 * (k + 1),
            0, h, plinth, parent=P)
    zcol = BASE + 3.1
    flat = []
    for xc in (ea - 2.2, ea - 0.75, ea + 0.75, ea + 2.2):
        flat.append(column(P, xc, py1 - 0.4, BASE, zcol, 0.26, trim, trim))
    box("porchbeam", px0, px1, y1 - 0.02, py1, zcol, zcol + 0.6, trim, parent=P)
    zp = zcol + 0.6
    run = (px1 - px0) / 2
    gable_y("pediment", P, px0 + 0.06, px1 - 0.06, y1 - 0.02, py1 - 0.06, zp, zp + 1.0 - 0.06 / run, trim)
    ov, th = 0.12, 0.14
    k = 1.0 / run
    slab_y("porchroofL", P, px0 - ov, zp - ov * k + 0.02, ea, zp + 1.0 + 0.02, y1 - 0.02, py1 + ov, th, slate)
    slab_y("porchroofR", P, px1 + ov, zp - ov * k + 0.02, ea, zp + 1.0 + 0.02, y1 - 0.02, py1 + ov, th, slate)

    # 植え込み（ポーチの両脇、窓の下）
    leaf = bmat("th_leaf", (0.07, 0.15, 0.045), P, rough=0.9, noise=(8, 0.25), bump=(25, 0.6))
    for j, xs in enumerate((ea - 4.6, ea + 4.6)):        # 柱の後ろに隠れない位置（左の柱の左 2.4m）
        shrub(P, xs, y1 + PLINTH_OUT + 0.5, 0.55, 0.85, leaf, 60 + j)

    # 縦樋（+x の奥の窓の列の間、屋上の縁から。窓の枠・水切りに重ねない）
    downpipe(P, "+x", x1, -4.8, BASE, zc0, gut, 0.17)

    # 時計塔: 壁・角の付け柱・中ほどの帯・上の蛇腹・時計（+y と +x）・四角錐の屋根（瓦の段を形で）
    tx0, tx1, ty0, ty1 = TOWER
    tcx, tcy = (tx0 + tx1) / 2, (ty0 + ty1) / 2
    box("tower", tx0, tx1, ty0, ty1, ZR - 0.05, TOWER_TOP - 0.4, wall, parent=P)
    for (cx_, cy_) in ((tx0, ty0), (tx1, ty0), (tx1, ty1), (tx0, ty1)):
        sx, sy = (1 if cx_ > tcx else -1), (1 if cy_ > tcy else -1)
        box("tquoin", min(cx_ - sx * 0.45, cx_ + sx * 0.07), max(cx_ - sx * 0.45, cx_ + sx * 0.07),
            min(cy_ - sy * 0.45, cy_ + sy * 0.07), max(cy_ - sy * 0.45, cy_ + sy * 0.07), ZR, TOWER_TOP - 0.4,
            trim, parent=P)
    box("tband", tx0 - 0.12, tx1 + 0.12, ty0 - 0.12, ty1 + 0.12, 15.0, 15.22, trim, parent=P)
    box("tcornice", tx0 - 0.2, tx1 + 0.2, ty0 - 0.2, ty1 + 0.2, TOWER_TOP - 0.42, TOWER_TOP - ROOF_DROP - 0.01, trim, parent=P)
    dial = light_mat(bmat("th_dial", (0.80, 0.78, 0.68), P, rough=0.5, spec=0.3), "dial")
    bronze = bmat("th_bronze", (0.06, 0.055, 0.05), P, rough=0.5, metal=0.3)
    clock(P, "+y", ty1, tcx, CLOCK_Z, CLOCK_R, bronze, dial, bronze, ring=0.08)
    clock(P, "+x", tx1, tcy, CLOCK_Z, CLOCK_R, bronze, dial, bronze, ring=0.08)
    h_eave = (tx1 - tx0) / 2 + ROOF_OV
    hip_courses("troof", P, tcx, tcy, h_eave, TOWER_TOP - ROOF_DROP, ROOF_RISE, 0.5, 0.12, 0.1, slate, butt)

    # 屋上の室外機（塔の右奥。少なめ）
    for (ux, uy) in UNITS:
        roof_unit(P, ux, uy, ZR, mech, dark, flat)
    flat_shade_caps(flat)

    add_fittings(P, dict(wall=wall, trim=trim))

    if n:
        back(P, x0, y0, variant == "winter", dict(wall=wall, wall1=wall1, trim=trim, plinth=plinth, slate=slate, sash=sash, g_lo=g_lo, g_hi=g_hi,
                                                  sill=sill, curtains=curtains, wood=wood, gut=gut, dark=dark, leaf=leaf, dial=dial, bronze=bronze))

    if variant == "winter":
        snow = snow_mat(P)
        roof_snow(P, x0, x1, y0, y1, 0.0, PAR_T, ZR, caps, TOP, snow_mat(P, "snow_roof", drift=True), snow,
                  UNITS, ZR + 0.75, dark)
        hip_snow("troofSnow", P, tcx, tcy, h_eave - 0.02, TOWER_TOP - ROOF_DROP, ROOF_RISE, 0.5, 0.02, 0.12, 0.03, 0.03, snow)
        # ポーチの屋根の雪（斜面の上 0.12〜0.3m の板）
        slab_y("porchSnowL", P, px0 - ov + 0.02, zp - ov * k + 0.02 + th, ea, zp + 1.0 + 0.02 + th, y1 + 0.02, py1 + ov - 0.02,
               0.16, snow)
        slab_y("porchSnowR", P, px1 + ov - 0.02, zp - ov * k + 0.02 + th, ea, zp + 1.0 + 0.02 + th, y1 + 0.02, py1 + ov - 0.02,
               0.16, snow)
    return turns.turn(P, n)


# ---------- 配置 1〜3 の裏（-y）と左の横（-x） ----------
# 点く窓 {(面, 階, 列): 灯り}
BACK_LIT = {("-y", 2, 0): "warm", ("-y", 1, 3): "warm", ("-y", 0, 2): "warm_dim",
            ("-x", 2, 1): "warm", ("-x", 1, 3): "warm", ("-x", 0, 0): "warm_dim"}


def back(P, x0, y0, winter, m):
    """役場の裏と横。窓の乱数は自分の物を使う（配置 0 の窓の引き順を変えない）"""
    navy = bmat("th_navy", (0.045, 0.085, 0.21), P, rough=0.8, noise=(3, 0.08))
    gold = bmat("th_gold", (0.60, 0.42, 0.10), P, rough=0.6)
    pane = mat("th_pane", (0.11, 0.16, 0.20), rough=0.2, spec=0.3)
    pot = bmat("th_plantpot", (0.40, 0.17, 0.09), P, rough=0.9)
    k = BackKit(P, x0, y0, navy, m["dark"], m["plinth"], winter)
    put, trim = k.put, m["trim"]
    rnd = random.Random(1432)
    F0, F1, F2 = BASE, BASE + FL, BASE + 2 * FL         # 各階の床

    def window(side, a, fl, i, h=WIN_H, dz=0.0):
        lit = BACK_LIT.get((side, fl, i))
        ci, kinds = FLOORS[fl]
        kind = kinds[rnd.randrange(len(kinds))]
        cm = m["curtains"][ci if ci != 2 else 2 + rnd.randrange(2)]
        if lit:
            kind = "open"
        zb = BASE + fl * FL + 2.2 - WIN_H / 2 + dz
        before = set(P.children)
        window_cur(P, side, k.face[side], a, zb, WIN_W, h, m["sash"], m["g_lo"], m["g_hi"], m["sill"], kind, cm)
        if lit:
            light_window(P, before, side, a, zb, WIN_W, h, kind, {m["g_lo"]: lit, m["g_hi"]: lit})
        window_hood(P, side, k.face[side], a, zb + h + 0.12, WIN_W, trim)

    def entrance(side, d, w, h):
        """石の枠・木の両開きの戸・点く明かり取り。d は壁からの出"""
        put(side, -w - 0.28, w + 0.28, d - 0.1, d + 0.1, F0, F0 + h + 0.75, trim, "doorframe")
        put(side, -w, w, d - 0.1, d + 0.13, F0, F0 + h, m["wood"], "door")
        put(side, -0.07, 0.07, d - 0.1, d + 0.15, F0, F0 + h, m["dark"], "doormeet")
        put(side, -w + 0.1, w - 0.1, d - 0.1, d + 0.13, F0 + h + 0.12, F0 + h + 0.58, light_mat(pane, "warm"), "doorlight")

    # ---- 裏: 両側の窓
    for i, a in enumerate((COLS_Y[0], COLS_Y[1], COLS_Y[4], COLS_Y[5])):
        for fl in range(3):
            window("-y", a, fl, i)
    # 中央の張り出し: 基壇・壁・帯・蛇腹・角の石・ペディメント
    B, o = 3.2, 0.6                                     # 張り出しの半分の幅・出
    zc0, zc1, co = CORNICE
    put("-y", -B - 0.26, B + 0.26, 0.0, o + 0.26, 0.0, BASE, m["plinth"], "plinth")
    put("-y", -B, B, -0.05, o, BASE - 0.05, F1, m["wall1"], "wall1")
    put("-y", -B, B, -0.05, o, F1 - 0.05, zc0 + 0.05, m["wall"], "wall")
    for s in (-1, 1):
        put("-y", min(s * (B - 0.55), s * (B + 0.08)), max(s * (B - 0.55), s * (B + 0.08)), 0.0, o + 0.08, BASE, zc0 + 0.02, trim, "quoin")
    put("-y", -B - 0.14, B + 0.14, 0.0, o + 0.14, F1 - 0.12, F1 + 0.12, trim, "string")
    put("-y", -B - co, B + co, 0.0, o + co, zc0, zc1, trim, "cornice")
    zr = zc1 + 1.5
    gable_y("bped", P, -B, B, y0 - o, y0 + PAR_T, zc1 - 0.02, zr, m["wall"])
    kk = (zr - zc1) / B
    ov = co + 0.04
    for s in (-1, 1):
        slab_y("bpedroof", P, s * (B + ov), zc1 - ov * kk + 0.02, 0.0, zr + 0.02, y0 - o - co, y0 + PAR_T + 0.1, 0.22, m["slate"])
        if k.snow:
            slab_y("snowPed", P, s * (B + ov - 0.04), zc1 - ov * kk + 0.24, 0.0, zr + 0.24, y0 - o - co + 0.05, y0 + PAR_T + 0.05, 0.14, k.snow)
    # 階段室の大窓（丸い頭）
    pb, z0, z1, hw = y0 - o, F1 + 1.0, F2 + 2.05, 0.95
    objs = [cyl("archframe", 0, pb - 0.02, z1, hw + 0.28, 0.16, "y", trim, verts=32, parent=P),
            cyl("archglass", 0, pb - 0.06, z1, hw - 0.02, 0.14, "y", light_mat(pane, "warm"), verts=32, parent=P)]
    objs.append(cyl("pedmark", 0, y0 - o - 0.03, zc1 + 0.6, 0.36, 0.1, "y", gold, verts=24, parent=P))     # 妻の丸い飾り
    flat_shade_caps(objs)
    put("-y", -0.05, 0.05, o, o + 0.17, z1, z1 + hw, m["sash"], "archmull")
    for a in (-hw - 0.28, hw + 0.06):
        put("-y", a, a + 0.22, o - 0.05, o + 0.12, z0 - 0.1, z1, trim, "stairjamb")
    before = set(P.children)
    steel_window(P, "-y", pb, 0.0, z0, 2 * hw, z1 - z0, 2, 4, m["sash"], m["g_lo"], m["g_hi"], m["sill"])
    light_window(P, before, "-y", 0.0, z0, 2 * hw, z1 - z0 + 0.1, "open", {m["g_lo"]: "warm", m["g_hi"]: "warm", m["sash"]: "floor"})
    # 垂れ幕（無地の紺に金の縁）
    for a in (-2.0, 2.0):
        put("-y", a - 0.55, a + 0.55, o, o + 0.3, F2 + 2.35, F2 + 2.55, k.frame, "bannerrod")
        put("-y", a - 0.45, a + 0.45, o + 0.1, o + 0.2, F1 + 1.3, F2 + 2.4, navy, "banner")
        put("-y", a - 0.45, a + 0.45, o + 0.1, o + 0.22, F1 + 1.3, F1 + 1.6, gold, "bannerhem")
        put("-y", a - 0.22, a + 0.22, o + 0.1, o + 0.22, F2 + 0.6, F2 + 1.15, gold, "bannermark")
    # 裏の玄関: 戸・柱 2 本・平らな屋根・石段
    entrance("-y", o, 1.05, 2.3)
    put("-y", -2.3, 2.3, o + 0.2, o + 1.9, 0.0, BASE - 0.01, m["plinth"], "porchfloor")
    for j in range(2):
        put("-y", -2.0, 2.0, o + 1.88, o + 2.3 + 0.4 * j, 0.0, 0.4 - 0.2 * j, m["plinth"], "porchstep")
    flat_shade_caps([column(P, a, pb - 1.5, BASE, F0 + 3.15, 0.25, trim, trim) for a in (-1.85, 1.85)])
    put("-y", -2.35, 2.35, o - 0.02, o + 1.95, F0 + 3.15, F0 + 3.6, trim, "porchbeam", white=True)
    # 鉢の刈り込み（玄関の両脇）
    for a in (-3.1, 3.1):
        box("pot", a - 0.45, a + 0.45, y0 - 2.75, y0 - 1.85, 0.0, 0.6, pot, parent=P)
        cone("topiary", P, a, y0 - 2.3, 0.55, 2.5, 0.62, 0.08, m["leaf"], verts=16)
        if k.snow:
            cone("snowTopiary", P, a, y0 - 2.3, 1.65, 2.58, 0.36, 0.08, k.snow, verts=16)
    for a in (-7.33, 7.33):
        put("-y", a - 0.12, a + 0.12, 0.03, 0.27, BASE, zc0, m["gut"], "dsp")

    # ---- 左の横: 窓と、中央の入口・バルコニー
    for i, a in enumerate(COLS_X):
        for fl in range(3):
            if i != 2 or fl == 2:
                window("-x", a, fl, i)
    entrance("-x", 0.0, 0.85, 2.2)
    put("-x", -1.5, 1.5, 0.2, 0.85, 0.0, BASE - 0.01, m["plinth"], "sidestep")
    put("-x", -1.5, 1.5, 0.83, 1.25, 0.0, 0.3, m["plinth"], "sidestep")
    window("-x", 0.0, 1, 2, h=2.5, dz=-0.5)
    zb = F1 - 0.12                                      # バルコニーの床の下
    for a in (-1.45, 1.1):
        put("-x", a, a + 0.35, 0.0, 0.75, zb - 0.6, zb, trim, "bracket")
    put("-x", -1.75, 1.75, 0.0, 1.05, zb, zb + 0.28, trim, "balcony")
    for j in range(6):
        a = -1.65 + 0.61 * j
        put("-x", a, a + 0.25, 0.78, 1.0, zb + 0.28, zb + 0.95, trim, "baluster")
    for a in (-1.75, 1.5):
        put("-x", a, a + 0.25, 0.0, 1.0, zb + 0.28, zb + 0.95, trim, "balconyside")
    put("-x", -1.8, 1.8, 0.72, 1.08, zb + 0.95, zb + 1.13, trim, "balconyrail", white=True)
    for a in (-4.8, 4.8):
        put("-x", a - 0.12, a + 0.12, 0.03, 0.27, BASE, zc0, m["gut"], "dsp")
    for j, a in enumerate((-6.4, -3.2, 3.2, 6.4)):
        shrub(P, x0 - 0.8, a, 0.5, 0.95, m["leaf"], 80 + j)
        if k.snow:
            shrub(P, x0 - 0.8, a, 0.36, 1.12, k.snow, 80 + j)

    # ---- 時計塔の裏の 2 面の時計
    tx0, tx1, ty0, ty1 = TOWER
    clock(P, "-y", ty0, (tx0 + tx1) / 2, CLOCK_Z, CLOCK_R, m["bronze"], m["dial"], m["bronze"], ring=0.08)
    clock(P, "-x", tx0, (ty0 + ty1) / 2, CLOCK_Z, CLOCK_R, m["bronze"], m["dial"], m["bronze"], ring=0.08)


# ---------- 屋上と壁の細部（#1244） ----------
def add_fittings(P, m):
    """天窓 2・煙突 2・屋上の継ぎ目 3・2〜3 階の間の帯 1・角の石積み 4・旗ざお 1（旗は掛けない）"""
    x0, x1, y0, y1 = -W / 2, W / 2, -D / 2, D / 2

    # 2〜3 階の間の帯（1〜2 階の間の帯より細く浅い）
    zb = BASE + 2 * FL - 0.1
    box("string2", x0 - 0.11, x1 + 0.11, y0 - 0.11, y1 + 0.11, zb, zb + 0.2, m["trim"], parent=P)

    # 角の石積み: 付け柱の面に、少し暗い石を 1 つおきに（高さ 0.7m、間 0.55m）。付け柱より 0.015m だけ出す（輪郭を変えない）
    block = bmat("th_block", tuple(0.8 * c for c in (0.62, 0.58, 0.49)), P, rough=0.85, spec=0.2, noise=(2, 0.05))
    for sx in (-1, 1):
        for sy in (-1, 1):
            xs, ys = sorted((sx * (W / 2 - 0.69), sx * (W / 2 + 0.095))), sorted((sy * (D / 2 - 0.69), sy * (D / 2 + 0.095)))
            for f in range(3):
                for k in range(3):
                    z = BASE + f * FL + 0.25 + 1.25 * k
                    if z + 0.7 < CORNICE[0]:
                        box("block", *xs, *ys, z, z + 0.7, block, parent=P)

    # 屋上の継ぎ目: 防水の面と同じむらで、色だけ薄く暗い帯
    seam = bmat("th_seam", tuple(0.8 * c for c in (0.17, 0.165, 0.15)), P, rough=0.85, noise=(0.8, 0.10), noise2=(0.35, 0.14, 0.44, 0.56))
    for x in SEAMS:
        box("seam", x - 0.12, x + 0.12, y0 + PAR_T, y1 - PAR_T, ZR - 0.01, ZR + 0.012, seam, parent=P)

    # 天窓: 立ち上がりと枠の上に、ガラスを 1 枚。冬もガラスは出したまま（下の部屋の熱で雪が残らない。雪を載せると暗い帯だけが残り、天窓に見えない）
    glass = bmat("th_skyglass", (0.13, 0.17, 0.20), P, rough=0.25)
    for x, y in SKYLIGHTS:
        a0, a1, b0, b1, z = x - SKY_W / 2, x + SKY_W / 2, y - SKY_D / 2, y + SKY_D / 2, ZR + SKY_H
        box("skycurb", a0, a1, b0, b1, ZR - 0.01, z, m["trim"], parent=P)
        box("skyglass", a0 + 0.2, a1 - 0.2, b0 + 0.2, b1 - 0.2, z - 0.1, z + 0.03, glass, parent=P)

    # 煙突: 壁と同じ漆喰の角柱・笠石・口
    pot = bmat("th_pot", (0.06, 0.06, 0.06), P, rough=0.8)
    r = CHIM_W / 2
    for x, y in CHIMNEYS:
        box("chimney", x - r, x + r, y - r, y + r, ZR - 0.01, ZR + CHIM_H - 0.2, m["wall"], parent=P)
        box("chimcap", x - r - 0.1, x + r + 0.1, y - r - 0.1, y + r + 0.1, ZR + CHIM_H - 0.21, ZR + CHIM_H, m["trim"], parent=P)
        box("chimpot", x - 0.28, x + 0.28, y - 0.28, y + 0.28, ZR + CHIM_H - 0.01, ZR + CHIM_H + 0.03, pot, parent=P)

    # 旗ざお: 台と丸い棒
    px, py, ph, pr = POLE
    pole = bmat("th_pole", (0.50, 0.50, 0.48), P, rough=0.5)
    box("polebase", px - 0.35, px + 0.35, py - 0.35, py + 0.35, ZR - 0.01, ZR + 0.4, m["trim"], parent=P)
    rod = cyl("pole", px, py, ZR + 0.4 + (ph - 0.4) / 2, pr, ph - 0.4, "z", pole, verts=16, parent=P)
    rod.visible_shadow = False      # 影は屋上を横切る 1px の線になるので落とさない
    flat_shade_caps([rod])
