"""石炭火力発電所（pak256_coal_kraftwerk）の Blender モデル（#831。#790 で選んだ案 B）。MIT License。

tools/blender/run.py が読む（docs/blender-art.md の「モデルの決まり」）。描くのは render_coal_power_plant.py。
- 敷地は 3x3 タイル（79.2m 四方）を 1 枚の絵で描き（CELL = 768、原点 = 敷地の中心の地面 (384, 320)）、tools/blender/cells.py で
  タイルごとのセルに切る（`TILES` を持つと run.py がタイル番号の絵も描く）。
- 建物の足跡・高さ・煙突の位置は、前の仮の絵（draw_industry.py の scene_plant）のまま:
  ボイラー棟 x 8〜32・y 8〜28・20m、タービン棟 x 8〜52・y 31〜51・14m、煙突の中心 (42, 14)・口 28m（smoketile・smokeoffset が決まっている）、
  石炭の搬入棟 x 56〜72・y 8〜26・8m、開閉所 x 58〜72・y 40〜50、石炭置き場 x 58.2〜74.2・y 54〜70・7m（道に載らないよう、仮の絵より 2.2m 右。#859）。
- 作り: 街の工場（factory.py）とそろえた煉瓦のボイラー棟とタービン棟に、電気集じん器と煙道・石炭のコンベヤーの覆い・配管の橋・梯子・
  換気筒・油のタンク 2 基を足した（案 B）。案 A・C との比べは docs/records/2026-12-21_industry-ideas/。
- 夜の灯り（tools/lights.py。#975）: 建屋の窓の一部（LIT_*）、構内の作業灯（暖色。work_lights）、煙突の頭と中ほどの赤い灯（beacons）。
"""
import math
import os
import random
import sys

import bpy
from mathutils import Vector, noise

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "blender"))
from parts_coal import coal_heap, coal_materials, coal_snow, face_points, foot_points, pile_lumps  # noqa: E402
from parts_industry import (G, beam, bmat, box, cyl, decal_mat, dust_mat, fence, gantry, ground_mat, ladder, lit_window,  # noqa: E402
                         mat, ruts, seg_cyl, site, snow_ground_mat, snow_mat, tank, transformer, wbox, weather, work_lamp_mat)
from parts_industrial import gable, plate, roller_shutter, roof_sheet, steel_door, wall_sheet  # noqa: E402
from parts_town_a import cone, ventilator  # noqa: E402
from parts_town_b import parapet_ring  # noqa: E402
from common import light_mat  # noqa: E402
from parts import snow_cap  # noqa: E402

CELL = 768
ORIGIN_Y = 320
VARIANTS = ("summer", "winter")   # 夏と雪。雪の変種は、夏の経路を変えない（地面の材質を替え、雪の物を足し、棟の笠を置かない）
TILES = (79.2 / 2, 79.2 / 2, 3, 3)   # run.py がタイル番号の絵も描く（tools/blender/cells.py）

S = 79.2
BOILER = (8.0, 32.0, 8.0, 28.0, 20.0)
TURBINE = (8.0, 52.0, 31.0, 51.0, 14.0)
CHIM = (42.0, 14.0, 2.1, 1.45, 28.0)        # 中心 x・y・下の半径・上の半径・口の高さ（今の絵の 4m 角の幅に合わせた）
COALHOUSE = (56.0, 72.0, 8.0, 26.0, 8.0)
SWITCH = (58.0, 72.0, 40.0, 50.0)
YARD = (58.2, 74.2, 54.0, 70.0, 7.0)         # 囲いの外（x0 - 0.6）を構内の道（x 53.0〜57.4）に載せない
OFFICE = (12.0, 26.0, 61.0, 71.0, 7.4)

# 夜に点く窓（73 のうち 26。夜通し動く施設なので街の建物より多い）。作業している階に見えるよう、同じ階で 2〜4 枚続ける。
# 鍵は (面, 段, 左からの番号)。段は下から 0
LIT_BOILER = {("+y", 1, 2): "warm", ("+y", 1, 3): "warm", ("+y", 1, 4): "warm", ("+y", 1, 5): "warm_dim",
              ("+y", 2, 0): "warm_dim", ("+y", 2, 1): "warm", ("+y", 2, 2): "warm_dim",
              ("+x", 0, 3): "warm", ("+x", 0, 4): "warm", ("+x", 1, 3): "warm", ("+x", 1, 4): "warm", ("+x", 1, 0): "warm", ("+x", 1, 1): "warm"}
LIT_TURBINE = {("+y", 1, 2): "warm_dim", ("+y", 1, 3): "warm", ("+y", 1, 4): "warm", ("+x", 1, 2): "warm_dim", ("+y", 0, 6): "warm_dim", ("+x", 0, 0): "warm"}
LIT_OFFICE = {("+y", 1, 2): "warm_dim", ("+y", 1, 3): "warm", ("+y", 1, 4): "warm", ("+y", 0, 0): "warm_dim", ("+y", 0, 1): "warm_dim",
              ("+x", 1, 0): "warm_dim", ("+x", 1, 1): "warm"}


def build(variant):
    winter = variant == "winter"
    worn = False   # 案 c（汚れ）は採らなかった
    extra = True   # 案 B（設備を足した作り）
    P = site("plant", S / 2, S / 2)

    # ---- 材質（街の工場と同じ節点。c は汚れを足す） ----
    brick = bmat("p_brick", (0.48, 0.20, 0.13), P, rough=0.92, spec=0.12, noise=(2.2, 0.07), bump=(90, 0.35),
                 noise2=(0.6, 0.05, 0.35, 0.65), streak=(1.4, 0.08, True), grime=(0.16, 0.3, 1.3))
    cbrick = bmat("p_chimney", (0.40, 0.14, 0.09), P, rough=0.92, spec=0.12, noise=(3.0, 0.08), bump=(90, 0.35),
                  zgrad=(16.0, 27.6, 1.0, 0.22) if worn else (22.0, 27.6, 1.0, 0.6))
    panel = bmat("p_panel", (0.56, 0.54, 0.48), P, rough=0.85, spec=0.2, noise=(1.5, 0.05), bump=(50, 0.2),
                 noise2=(0.5, 0.04, 0.35, 0.65), streak=(1.2, 0.06, True), grime=(0.14, 0.3, 1.2))
    steel = bmat("p_steel", (0.21, 0.23, 0.25), P, rough=0.55, spec=0.4, metal=0.2, noise=(1.0, 0.05))
    conc = bmat("p_conc", (0.32, 0.31, 0.29), P, rough=0.95, noise=(6, 0.1), bump=(60, 0.3))
    coping = bmat("p_coping", (0.42, 0.40, 0.36), P, rough=0.8, noise=(3, 0.06), streak=(1.2, 0.2, True))
    roofm = bmat("p_roof", (0.11, 0.115, 0.122), P, rough=0.6, spec=0.35, noise=(0.9, 0.08))
    flat = bmat("p_flat", (0.17, 0.17, 0.17), P, rough=0.9, noise=(0.5, 0.06), noise2=(0.15, 0.08, 0.4, 0.6))
    sash = bmat("p_sash", (0.17, 0.21, 0.20), P, rough=0.45, metal=0.4)
    g_lo = bmat("p_glass_lo", (0.05, 0.075, 0.10), P, rough=0.08, spec=0.5)
    g_hi = bmat("p_glass_hi", (0.16, 0.21, 0.27), P, rough=0.08, spec=0.5)
    shut = bmat("p_shutter", (0.13, 0.15, 0.17), P, rough=0.45, spec=0.45, noise=(3, 0.05))
    rail = bmat("p_rail", (0.20, 0.21, 0.22), P, rough=0.5, metal=0.3)
    leaf = bmat("p_door", (0.12, 0.15, 0.15), P, rough=0.45, metal=0.3, noise=(8, 0.05))
    clad = bmat("p_clad", (0.25, 0.27, 0.29), P, rough=0.5, spec=0.4, metal=0.15, noise=(1.2, 0.05))
    coal = coal_materials("p_", P)   # 炭鉱と同じ石炭（#881）
    gravel = bmat("p_gravel", (0.30, 0.28, 0.25), P, rough=0.95, noise=(9, 0.15), bump=(30, 0.4))
    plaster = bmat("p_office", (0.62, 0.58, 0.50), P, rough=0.85, noise=(1.5, 0.04), streak=(1.2, 0.05, True),
                   grime=(0.12, 0.3, 1.2))
    trgreen = bmat("p_trans", (0.16, 0.20, 0.17), P, rough=0.5, spec=0.4, metal=0.2)
    porcelain = mat("p_porc", (0.40, 0.25, 0.18), rough=0.3)
    dark = mat("p_dark", (0.02, 0.02, 0.022), rough=0.7)
    ground = ground_mat("p_ground", (0.36, 0.35, 0.33), P, worn=worn,
                        dust=((0.06, 0.06, 0.065), 0.25) if worn else None)
    if winter:   # 雪: 地面と変電所の砂利が雪に覆われる（道は除雪されて舗装のまま）
        ground = gravel = snow_ground_mat(P, "p_snow_ground")
        coal_snow(coal, P)
    if worn:
        weather(brick, P, (0.10, 0.07, 0.06), 0.35, streak=0.55, low=0.3)
        weather(coping, P, (0.12, 0.11, 0.10), 0.5, scale=0.5, streak=0.5)
        weather(cbrick, P, (0.03, 0.03, 0.03), 0.3, streak=0.4)
        weather(panel, P, (0.22, 0.20, 0.17), 0.35, streak=0.45, low=0.35)
        weather(clad, P, (0.24, 0.11, 0.05), 0.5, scale=0.5, streak=0.55, low=0.5, low_h=2.5)
        weather(roofm, P, (0.20, 0.10, 0.05), 0.45, scale=0.4)
        weather(steel, P, (0.24, 0.11, 0.05), 0.45, scale=0.6, streak=0.4)
        weather(flat, P, (0.05, 0.05, 0.05), 0.3, scale=0.2)
        weather(plaster, P, (0.30, 0.28, 0.24), 0.3, streak=0.4, low=0.3)

    # ---- 地面（舗装） ----
    box("ground", 0, S, 0, S, 0, 0.2, ground, parent=P)
    # 構内の道（アスファルト。舗装の広い面を割る）: 手前の入口 → 搬入棟の前の広場、タービン棟の前を横切る道
    asphalt = ground_mat("p_asphalt", (0.10, 0.10, 0.105), P, worn=worn)
    for rx in ((53.0, 57.4, 37.0, S), (52.6, 75.0, 26.6, 37.0), (0.0, 53.0, 53.0, 57.4)):
        box("road", *rx, 0.2, 0.23, asphalt, parent=P)
    line = bmat("p_line", (0.55, 0.54, 0.50), P, rough=0.8, noise=(2, 0.08))
    for k in range(9):
        y = 40.0 + k * 4.4
        box("dash", 55.05, 55.35, y, y + 2.0, 0.23, 0.245, line, parent=P)

    boiler_house(P, brick, conc, coping, flat, sash, g_lo, g_hi)
    turbine_hall(P, panel, conc, coping, roofm, sash, g_lo, g_hi, shut, rail, dark, leaf, extra, winter)
    chimney(P, cbrick, conc, coping, dark)
    coal_house(P, clad, conc, roofm, shut, rail, dark, steel)
    switchyard(P, gravel, steel, trgreen, porcelain, dark)
    coal_yard(P, coal, winter)
    # 石炭置き場の縁の擁壁（低いコンクリート。山の裾を受ける）
    x0, x1, y0, y1, _ = YARD
    for bx in ((x0 - 0.6, x0, y0 - 0.6, y1 + 0.6), (x0, x1, y1, y1 + 0.6), (x1, x1 + 0.6, y0 - 0.6, y1 + 0.6)):
        box("yardwall", *bx, 0.2, 1.4, conc, parent=P)
    office(P, plaster, conc, coping, flat, sash, g_lo, g_hi, leaf)

    if extra:
        equipment(P, steel, clad, conc, dark, rail, trgreen)
    beacons(P)
    work_lights(P)
    if worn:
        grime_marks(P)
    if winter:
        add_snow(P, snow_mat(P, "p_snow", drift=True))
    return P


def boiler_house(P, brick, conc, coping, flat, sash, g_lo, g_hi):
    x0, x1, y0, y1, H = BOILER
    box("b_plinth", x0 - 0.04, x1 + 0.04, y0 - 0.04, y1 + 0.04, 0.2, 0.7, conc, parent=P)
    box("b_wall", x0, x1, y0, y1, 0.65, H - 1.0, brick, parent=P)
    box("b_roof", x0 + 0.2, x1 - 0.2, y0 + 0.2, y1 - 0.2, H - 1.0, H - 0.9, flat, parent=P)
    # 屋上の換気の越屋根（ボイラーの熱を抜く。屋根の広い面を割る）
    box("b_monitor", x0 + 5.0, x1 - 5.0, y0 + 8.4, y1 - 8.4, H - 0.9, H + 0.6, brick, parent=P)
    box("b_moncap", x0 + 4.8, x1 - 4.8, y0 + 8.2, y1 - 8.2, H + 0.6, H + 0.85, coping, parent=P)
    for k in range(5):
        a = x0 + 6.4 + k * 2.8
        wbox(P, "+y", y1 - 8.4, a - 0.8, a + 0.8, -0.05, 0.02, H - 0.6, H + 0.35, flat, name="louver")
    parapet_ring(P, x0, x1, y0, y1, H - 1.0, H, 0.35, 0.0, brick, coping, cap_h=0.18, cap_out=0.06)
    # 付け柱（4m ごと）と帯（2 本）。手前の角は +y を +x の出まで伸ばす
    for side, p, a0, a1 in (("+y", y1, x0, x1), ("+x", x1, y0, y1)):
        n = round((a1 - a0) / 4)
        for k in range(n + 1):
            a = a0 + (a1 - a0) * k / n
            lo, hi = max(a0, a - 0.35), min(a1 + (0.14 if side == "+y" and k == n else 0), a + 0.35)
            wbox(P, side, p, lo, hi, 0.0, 0.14, 0.7, H - 1.02, brick, name="pil")
        for zb in (9.2, 15.6):
            wbox(P, side, p, a0, a1 + (0.1 if side == "+y" else 0), 0.0, 0.1, zb, zb + 0.3, coping, name="band")
        # 縦長の鋼製の窓（柱の間に 1 つずつ、帯の間に 2 段）
        for k in range(n):
            a = a0 + (a1 - a0) * (k + 0.5) / n
            lit_window(P, LIT_BOILER.get((side, 0, k)), side, p, a, 2.6, 2.0, 5.6, 2, 4, sash, g_lo, g_hi, coping)
            lit_window(P, LIT_BOILER.get((side, 1, k)), side, p, a, 10.2, 2.0, 4.6, 2, 3, sash, g_lo, g_hi, coping)
            if (side, k) != ("+x", 2):   # コンベヤーが壁に入る所には窓を置かない（#881）
                lit_window(P, LIT_BOILER.get((side, 2, k)), side, p, a, 16.3, 2.0, 1.8, 2, 1, sash, g_lo, g_hi)


def turbine_hall(P, panel, conc, coping, roofm, sash, g_lo, g_hi, shut, rail, dark, leaf, extra, winter=False):
    x0, x1, y0, y1, H = TURBINE
    rise = 1.4
    box("t_plinth", x0 - 0.04, x1 + 0.04, y0 - 0.04, y1 + 0.04, 0.2, 0.7, conc, parent=P)
    box("t_wall", x0, x1, y0, y1, 0.65, H, panel, parent=P)
    ym = (y0 + y1) / 2
    gable("t_gable", "x", x0, x1, y0, y1, H, H + rise, panel, P)
    for bE in (y0, y1):
        plate("t_roofbase", "x", x0 - 0.15, x1 + 0.15, bE + (-0.3 if bE == y0 else 0.3), H - 0.03, ym, H + rise, 0.0, 0.1, roofm, P)
        roof_sheet("t_roof", "x", x0 - 0.15, x1 + 0.15, bE + (-0.3 if bE == y0 else 0.3), H - 0.03, ym, H + rise, 0.11,
                   0.75, 0.08, roofm, P)
    if not winter:   # 雪では、棟の笠が雪の板の間から点線のように出るので置かない（2 枚の雪の板が棟で交わる）
        box("t_ridge", x0 - 0.2, x1 + 0.2, ym - 0.35, ym + 0.35, H + rise + 0.05, H + rise + 0.25, rail, parent=P)
    # 付け柱 5.5m ごと（+y）・5m ごと（+x）と、上の帯。窓は柱の間の横長の帯（明かり取り）と、下の窓
    bays = {"+y": (y1, x0, x1, 8), "+x": (x1, y0, y1, 4)}
    for side, (p, a0, a1, n) in bays.items():
        for k in range(n + 1):
            a = a0 + (a1 - a0) * k / n
            lo, hi = max(a0, a - 0.3), min(a1 + (0.14 if side == "+y" and k == n else 0), a + 0.3)
            wbox(P, side, p, lo, hi, 0.0, 0.14, 0.7, H - 0.02, panel, name="tpil")
        wbox(P, side, p, a0, a1 + (0.1 if side == "+y" else 0), 0.0, 0.1, 5.6, 5.9, coping, name="tband")
        for k in range(n):
            a = a0 + (a1 - a0) * (k + 0.5) / n
            w = (a1 - a0) / n - 1.3
            lit_window(P, LIT_TURBINE.get((side, 1, k)), side, p, a, 7.4, w, 4.8, 4, 2, sash, g_lo, g_hi, coping)
            if (side, k) not in (("+x", 2), ("+y", 0)):   # 巻き上げ戸と、+y の左端の扉の区画には 1 階の窓を置かない
                lit_window(P, LIT_TURBINE.get((side, 0, k)), side, p, a, 2.2, min(w, 2.6), 2.2, 2, 2, sash, g_lo, g_hi, coping)
    # 搬入口（+x の面。機器を入れる大きな巻き上げ戸）
    roller_shutter(P, "+x", x1, y0 + 2.5 * (y1 - y0) / 4, 4.0, 5.0, shut, rail, rail, dark, period=0.55, amp=0.05)
    steel_door(P, "+y", y1, x0 + 2.75, 0.9, 2.1, sash, leaf, g_hi, hood=coping, step=conc)
    if extra:
        for vx in (14.0, 25.0, 36.0, 47.0):
            ventilator(P, vx, ym - 2.6, H + rise * 0.6 - 0.1, rail, coping, dark)


def chimney(P, cbrick, conc, coping, dark):
    cx, cy, r0, r1, top = CHIM
    box("c_base", cx - 3.0, cx + 3.0, cy - 3.0, cy + 3.0, 0.2, 4.0, conc, parent=P)
    box("c_basecap", cx - 3.1, cx + 3.1, cy - 3.1, cy + 3.1, 4.0, 4.25, conc, parent=P)
    zc0, zc1 = 4.2, top - 0.5
    cone("c_shaft", P, cx, cy, zc0, zc1, r0, r1, cbrick, verts=40)
    cone("c_cap", P, cx, cy, top - 0.55, top, r1 + 0.15, r1 + 0.15, coping, verts=40)
    cone("c_mouth", P, cx, cy, top - 0.05, top + 0.005, r1 - 0.3, r1 - 0.3, dark, verts=40)

    def rad(z):
        return r0 + (r1 - r0) * (z - zc0) / (zc1 - zc0)
    for zb in (12.0, 20.0):
        cone("c_band", P, cx, cy, zb, zb + 0.3, rad(zb) + 0.06, rad(zb + 0.3) + 0.06, coping, verts=40)


def beacons(P):
    """煙突の赤い灯（航空障害灯）。口の縁と中ほどの帯の、画面で見える側に置く（輪郭の外へは出さない）。昼も赤いので、1 つ 2〜3px に抑える。
    中ほどは 1 つ（2 つだと、1/8 の縮小でつながって赤い帯になった。口の縁も、真ん中を足した 3 つだと左右とつながって赤い輪になった。#1004）"""
    red = light_mat(mat("p_beacon", (0.75, 0.02, 0.015), rough=0.4), "tail")
    cx, cy, r0, r1, top = CHIM
    for z, r, angles in ((top - 0.42, r1 + 0.15, (-8, 98)), (20.36, 1.70, (45,))):
        for q in angles:
            x, y = cx + r * math.cos(math.radians(q)), cy + r * math.sin(math.radians(q))
            box("beacon", x - 0.15, x + 0.15, y - 0.15, y + 0.15, z, z + 0.26, red, parent=P)


def work_lights(P):
    """構内の作業灯（parts_industry.work_lamp と同じ灯具。worklamp は 1 点でも映った画素を灯りにするので、約 2px に見えるよう 0.2m にする）。機械と搬入の動線に沿って置く: コンベヤーの覆いの側面・搬入口の上・開閉所の門形"""
    lamp = work_lamp_mat()
    for x in (50.0, 40.0):      # コンベヤーの覆い（傾き 10 / 24.4）の +y の側面の上寄り
        z = 7.4 + (56.4 - x) * 10.0 / 24.4 + 1.7
        box("worklamp", x - 0.09, x + 0.09, 19.28, 19.42, z, z + 0.16, lamp, parent=P)
    for x in (COALHOUSE[0] + 4.5, COALHOUSE[0] + 11.5):      # 搬入棟の戸の上
        wbox(P, "+y", COALHOUSE[3], x - 0.09, x + 0.09, 0.0, 0.24, 5.75, 5.91, lamp, name="worklamp")
    wbox(P, "+x", TURBINE[1], 43.41, 43.59, 0.0, 0.24, 6.0, 6.16, lamp, name="worklamp")      # タービン棟の搬入口の上
    for x in (SWITCH[0] + 1.5, SWITCH[0] + 12.5):      # 開閉所の門形の手前のけた
        box("worklamp", x - 0.09, x + 0.09, 43.3, 43.5, 6.5, 6.66, lamp, parent=P)


def coal_house(P, clad, conc, roofm, shut, rail, dark, steel):
    x0, x1, y0, y1, H = COALHOUSE
    rise = 1.5
    doors, dw, dh = (x0 + 4.5, x0 + 11.5), 4.2, 4.8     # +y の面の搬入口 2 つ（石炭の車が入る）の中心と、幅・高さ
    # 基礎。+y の面は戸の所を空ける（外へ出た基礎と波板が、巻き上げ戸を突き抜けないように。#881）
    box("h_plinth", x0 - 0.04, x1 + 0.04, y0 - 0.04, y1 - 0.02, 0.2, 0.9, conc, parent=P)
    edges = [x0 - 0.04] + [d + s * (dw / 2 + 0.1) for d in doors for s in (-1, 1)] + [x1 + 0.04]
    for a, b in zip(edges[::2], edges[1::2]):
        wbox(P, "+y", y1, a, b, -0.02, 0.04, 0.2, 0.9, conc, name="h_plinthY")
    box("h_wall", x0, x1, y0, y1, 0.85, H, clad, parent=P)
    sheet = wall_sheet("h_sheetY", P, "+y", y1, x0, x1, 0.9, H - 0.05, 0.01, 0.6, 0.07, clad)
    for v in sheet.data.vertices:     # 戸の幅の波板は、下の端を巻き取りの箱の中まで上げる（境はガイドレールの裏に隠れる）
        if v.co.z < 1.0 and any(abs(v.co.x - d) < dw / 2 + 0.1 for d in doors):
            v.co.z = dh + 0.3
    wall_sheet("h_sheetX", P, "+x", x1, y0, y1, 0.9, H - 0.05, 0.01, 0.6, 0.07, clad)
    ym = (y0 + y1) / 2
    gable("h_gable", "x", x0, x1, y0, y1, H, H + rise, clad, P)
    for bE in (y0, y1):
        plate("h_roofbase", "x", x0 - 0.2, x1 + 0.2, bE + (-0.35 if bE == y0 else 0.35), H - 0.03, ym, H + rise, 0.0, 0.1, roofm, P)
        roof_sheet("h_roof", "x", x0 - 0.2, x1 + 0.2, bE + (-0.35 if bE == y0 else 0.35), H - 0.03, ym, H + rise, 0.11,
                   0.75, 0.08, roofm, P)
    # 隅の柱（角の見切り）と、搬入口の巻き上げ戸
    for side, p, a in (("+y", y1, x1 - 0.1), ("+y", y1, x0 + 0.1), ("+x", x1, y0 + 0.1)):
        wbox(P, side, p, a - 0.18, a + 0.18, 0.0, 0.16, 0.9, H, steel, name="corner")
    for a in doors:
        roller_shutter(P, "+y", y1, a, dw, dh, shut, rail, rail, dark, period=0.55, amp=0.05)


def switchyard(P, gravel, steel, trgreen, porc, dark):
    x0, x1, y0, y1 = SWITCH
    box("s_gravel", x0, x1, y0, y1, 0.2, 0.3, gravel, parent=P)
    transformer(P, x0 + 4.0, y0 + 6.0, trgreen, trgreen, porc, dark)
    transformer(P, x0 + 10.0, y0 + 6.0, trgreen, trgreen, porc, dark)
    gantry(P, [x0 + 1.5, x0 + 7.0, x0 + 12.5], y0 + 1.2, y0 + 3.0, 7.0, steel, t=1.7)
    fence(P, x0, x1, y0, y1, 2.0, steel, t=1.8, gap=8.0, bottom=False)   # 細い材を減らす（等倍で 2px 未満の線にしない）


def yard_z(x, y):
    """石炭置き場の山の高さ（地面から）。炭鉱の山（coal_mine.py の pile_z）と同じ作り: 斜面に、崩れた筋と塊のむらを足す。
    形は擁壁の内側いっぱいの、角の丸い四角い山。擁壁のある 3 辺は壁に 0.9m ほど寄りかかり、壁の無い奥（-y）は地面まで下りる"""
    x0, x1, y0, y1, h = YARD
    u, v = (x - (x0 + x1) / 2) / ((x1 - x0) / 2), (y - (y0 + y1) / 2) / ((y1 - y0) / 2)
    a = math.atan2(v, u)
    r = (abs(u) ** 3.2 + abs(v) ** 3.2) ** (1 / 3.2) / (1 + 0.05 * noise.noise(Vector((math.cos(a) * 1.6, math.sin(a) * 1.6, 4.0))))
    gully = noise.noise(Vector((math.cos(a) * 4.5, math.sin(a) * 4.5, 1.7))) * 0.6 * math.sin(math.pi * min(1, r))
    raw = h * (1.62 - (1.49 + (0.15 * min(1.0, -v * 1.5) if v < 0 else 0.0)) * r) + gully     # 斜面。頂は h でならす（前の絵とかさをそろえる、広めの頂）
    k = 1.6
    t = max(0.0, min(1.0, 0.5 + 0.5 * (raw - h) / k))
    z = raw + (h - raw) * t - k * t * (1 - t) * 0.5
    lump = noise.noise(Vector((x * 0.9, y * 0.9, 2.0))) * 0.30 + noise.noise(Vector((x * 2.1, y * 2.1, 5.0))) * 0.20
    return z + lump * max(0.0, min(1.0, (1.1 - r) * 5))


def coal_yard(P, coal, winter):
    """石炭置き場の山と塊（擁壁の内側だけ。構内の道にはこぼさない）"""
    x0, x1, y0, y1, _ = YARD
    coal_heap(P, "coalpile", yard_z, x0, x1, y0, y1, 0.2, 0.26, coal["coal"])
    rnd = random.Random(881)
    area = (x0 + 0.5, x1 - 0.5, y0 + 0.5, y1 - 0.5)
    pile_lumps(P, coal, foot_points(rnd, yard_z, *area, 0.2, 24), face_points(rnd, yard_z, *area, 0.2, 250), winter)


def office(P, plaster, conc, coping, flat, sash, g_lo, g_hi, leaf):
    x0, x1, y0, y1, H = OFFICE
    box("o_plinth", x0 - 0.04, x1 + 0.04, y0 - 0.04, y1 + 0.04, 0.2, 0.6, conc, parent=P)
    box("o_wall", x0, x1, y0, y1, 0.55, H - 0.6, plaster, parent=P)
    box("o_roof", x0 + 0.2, x1 - 0.2, y0 + 0.2, y1 - 0.2, H - 0.6, H - 0.52, flat, parent=P)
    parapet_ring(P, x0, x1, y0, y1, H - 0.6, H, 0.25, 0.0, plaster, coping, cap_h=0.1, cap_out=0.04)
    for k in range(6):
        a = x0 + 1.5 + k * 2.2
        for row, z in enumerate((1.3, 4.3)):
            if not (k == 2 and z < 2):
                lit_window(P, LIT_OFFICE.get(("+y", row, k)), "+y", y1, a, z, 1.4, 1.5, 2, 1, sash, g_lo, g_hi, coping)
    for k in range(4):
        a = y0 + 1.6 + k * 2.3
        for row, z in enumerate((1.3, 4.3)):
            lit_window(P, LIT_OFFICE.get(("+x", row, k)), "+x", x1, a, z, 1.4, 1.5, 2, 1, sash, g_lo, g_hi, coping)
    steel_door(P, "+y", y1, x0 + 1.5 + 2 * 2.2, 1.6, 2.2, sash, leaf, g_hi, hood=coping, step=conc)


def equipment(P, steel, clad, conc, dark, rail, trgreen):
    """案 b の設備: 電気集じん器と煙道、石炭のコンベヤーの覆い、配管の橋、梯子、油のタンク"""
    # 電気集じん器（ボイラー棟と煙突の間。脚の上の箱と、下のホッパー）
    ex0, ex1, ey0, ey1 = 33.0, 38.6, 8.6, 19.4
    for x in (ex0 + 0.4, ex1 - 0.4):
        for y in (ey0 + 0.4, ey1 - 0.4):
            box("esp_leg", x - 0.3, x + 0.3, y - 0.3, y + 0.3, 0.2, 5.0, steel, parent=P)
    box("esp_hop", ex0 + 0.6, ex1 - 0.6, ey0 + 0.6, ey1 - 0.6, 3.6, 4.95, clad, parent=P)
    box("esp_body", ex0, ex1, ey0, ey1, 5.0, 13.0, clad, parent=P)
    box("esp_roof", ex0 - 0.1, ex1 + 0.1, ey0 - 0.1, ey1 + 0.1, 13.0, 13.4, steel, parent=P)
    for k in range(1, 4):
        y = ey0 + (ey1 - ey0) * k / 4
        box("esp_rib", ex1, ex1 + 0.14, y - 0.15, y + 0.15, 5.0, 13.0, steel, parent=P)
    ladder(P, "+x", ex1, ey1 - 1.2, 0.2, 13.3, steel, rail)
    # 煙道: ボイラー棟 → 集じん器 → 煙突の基部
    box("flue1", 32.0, ex0, 12.5, 16.5, 10.0, 12.6, clad, parent=P)
    box("flue2", ex1, 39.9, 12.4, 15.6, 5.6, 8.0, clad, parent=P)
    # 石炭のコンベヤー（搬入棟の屋根 → ボイラー棟の上）。覆いの箱と、架台 2 つ
    a, b = (56.4, 18.0, 7.4), (32.0, 18.0, 17.4)
    beam("conv", P, a, b, 2.6, 2.4, clad)
    beam("conv_roof", P, (a[0], a[1], a[2] + 2.4), (b[0], b[1], b[2] + 2.4), 2.9, 0.2, steel)
    for xs in (52.6, 48.0):   # 煙突の基部（x 45.1 まで）の外に立てる（#881）
        z = a[2] + (b[2] - a[2]) * (a[0] - xs) / (a[0] - b[0])
        for y in (16.9, 19.1):
            box("trestle", xs - 0.25, xs + 0.25, y - 0.25, y + 0.25, 0.2, z, steel, parent=P)
        box("trestle_t", xs - 0.25, xs + 0.25, 17.15, 18.85, z - 0.6, z - 0.1, steel, parent=P)
        box("trestle_t", xs - 0.25, xs + 0.25, 17.15, 18.85, z * 0.5, z * 0.5 + 0.4, steel, parent=P)
    box("conv_head", 55.0, 59.0, 15.8, 20.2, 7.8, 10.6, clad, parent=P)
    # 配管の橋（ボイラー棟とタービン棟の間、y 28〜31。蒸気の管 3 本）
    for i, (y, r) in enumerate(((29.0, 0.38), (29.9, 0.38), (30.7, 0.26))):
        seg_cyl("steam", P, (11.0 + i * 0.1, y, 12.4), (30.0, y, 12.4), r, rail)
    for x in (12.0, 20.0, 28.0):
        box("pipe_sup", x - 0.15, x + 0.15, 28.2, 31.0, 11.85, 12.0, steel, parent=P)
    # 梯子（煙突の基部、ボイラー棟の +y の面）と、ボイラー棟の屋上の換気筒・小屋
    # ボイラー棟の梯子は付け柱（x = 24）の面に付ける（柱の間は窓と帯があり、前を通ってしまう。#881）
    ladder(P, "+y", BOILER[3] + 0.14, 24.15, 0.7, BOILER[4] - 0.1, steel, rail, t=2.0, step=1.2)
    box("b_penthouse", 10.0, 15.0, 10.0, 14.0, 19.0, 22.0, clad, parent=P)
    for vx, vy in ((20.0, 14.0), (25.0, 22.5), (19.0, 22.5)):
        ventilator(P, vx, vy, 19.05, rail, steel, dark, r=0.55, h=1.2)
    # 油のタンク 2 基（手前の中ほど）と、防油の低い堤
    for tx in (36.5, 47.0):
        tank(P, tx, 65.0, 4.2, 6.5, clad, steel, steel)
        ladder(P, "+y", 65.0 + 4.2, tx + 1.2, 0.2, 6.7, steel, rail, t=2.0, step=1.2)
    for bx in ((30.5, 53.0, 58.8, 59.4), (30.5, 53.0, 70.6, 71.2), (30.5, 31.1, 59.4, 70.6), (52.4, 53.0, 59.4, 70.6)):
        box("bund", *bx, 0.2, 1.1, conc, parent=P)


def grime_marks(P):
    """案 c の地面: 車のわだち（道の上の、広くぼけた暗い帯）・炭の粉（石炭置き場と搬入棟の前の斑）と、窓の下の染み"""
    rut = decal_mat("p_rut", (0.03, 0.03, 0.03), 0.32, 0.32, streaky=0.6)
    ruts(P, [(55.2, 79.0), (55.2, 37.5), (63.0, 31.0)], rut, w=1.3, gauge=2.0, z=0.25)
    ruts(P, [(55.2, 55.2), (20.0, 55.2)], rut, w=1.3, gauge=2.0, z=0.25)
    # 炭の粉: 縁で消える雲の斑（矩形の板だと縁がまっすぐな線に見えた。直し 2 回目）
    dust = dust_mat("p_dust", (0.03, 0.03, 0.032), 0.55)
    for dx in ((50.5, 77.5, 49.0, 76.5), (51.0, 76.5, 24.5, 39.0)):
        box("coaldust", *dx, 0.231, 0.236, dust, parent=P)
    stain = decal_mat("p_stain", (0.08, 0.05, 0.04), 0.55, 0.0, streaky=0.55)
    x0, x1, y0, y1, H = BOILER
    for k in range(6):
        a = x0 + (x1 - x0) * (k + 0.5) / 6
        for zb in (2.6, 10.2):
            wbox(P, "+y", y1, a - 1.1, a + 1.1, 0.006, 0.012, max(0.75, zb - 1.6), zb - 0.25, stain, name="stain")
    for k in range(5):
        a = y0 + (y1 - y0) * (k + 0.5) / 5
        for zb in (2.6, 10.2):
            wbox(P, "+x", x1, a - 1.1, a + 1.1, 0.006, 0.012, max(0.75, zb - 1.6), zb - 0.25, stain, name="stain")


def add_snow(P, snow):
    """雪の変種に足す物（屋根・タンク・コンベヤーの覆い・集じん器の上）。街の建物（warehouse.py・factory.py）と同じ雪の色・載せ方。
    煙突の口には載せない。石炭の山の雪は板でなく、材質にまだらに混ぜる（parts_coal.coal_snow。炭鉱と同じ。#881）。"""
    # 平らな屋根（ボイラー棟・事務所）: 立ち上がりの内側いっぱいに。越屋根・小屋・換気筒の下は箱の中に隠れる
    x0, x1, y0, y1, H = BOILER
    snow_cap("sn_boiler", P, x0 + 0.35, x1 - 0.35, y0 + 0.35, y1 - 0.35, H - 0.9, 0.26, snow, inset=0.0)
    snow_cap("sn_moncap", P, x0 + 4.8, x1 - 4.8, y0 + 8.2, y1 - 8.2, H + 0.85, 0.14, snow, inset=0.05)
    snow_cap("sn_penthouse", P, 10.0, 15.0, 10.0, 14.0, 22.0, 0.14, snow, inset=0.05)
    x0, x1, y0, y1, H = OFFICE
    snow_cap("sn_office", P, x0 + 0.25, x1 - 0.25, y0 + 0.25, y1 - 0.25, H - 0.52, 0.2, snow, inset=0.0)
    # 切妻の屋根（タービン棟・搬入棟）: 波の山の上に雪の板と浅い波（町工場・倉庫と同じ作り）。棟の塊は置かない
    for key, (bx0, bx1, by0, by1, H), rise, ox, oy in (("t", TURBINE, 1.4, 0.15, 0.3), ("h", COALHOUSE, 1.5, 0.2, 0.35)):
        ym = (by0 + by1) / 2
        for bE, sgn in ((by0, -1), (by1, 1)):
            e = bE + sgn * oy
            plate(f"sn_{key}", "x", bx0 - ox, bx1 + ox, e, H - 0.03, ym, H + rise, 0.10, 0.24, snow, P, s0=-0.08)
            roof_sheet(f"sn_{key}W", "x", bx0 - ox, bx1 + ox, e, H - 0.03, ym, H + rise, 0.245, 0.75, 0.03, snow, P, over=0.08)
    # 油のタンクの屋根
    for tx in (36.5, 47.0):
        cone("sn_tank", P, tx, 65.0, 0.2 + 6.5 + 0.03, 0.2 + 6.5 + 4.2 * 0.22 + 0.06, 4.2 + 0.03, 0.45, snow, verts=40)
    # 集じん器の屋根・コンベヤーの覆いの上（斜めの板）・搬入の小屋・煙突の基部の笠・煙道
    snow_cap("sn_esp", P, 32.9, 38.7, 8.5, 19.5, 13.4, 0.16, snow, inset=0.05)
    a, b = (56.4, 18.0, 7.4), (32.0, 18.0, 17.4)
    beam("sn_conv", P, (a[0], a[1], a[2] + 2.6), (b[0], b[1], b[2] + 2.6), 2.5, 0.14, snow)
    snow_cap("sn_head", P, 55.0, 59.0, 15.8, 20.2, 10.6, 0.14, snow, inset=0.05)
    cx, cy = CHIM[0], CHIM[1]
    snow_cap("sn_chbase", P, cx - 3.1, cx + 3.1, cy - 3.1, cy + 3.1, 4.25, 0.14, snow, inset=0.05)
    snow_cap("sn_flue1", P, 32.0, 33.0, 12.5, 16.5, 12.6, 0.1, snow, inset=0.03)
    snow_cap("sn_flue2", P, 38.6, 39.9, 12.4, 15.6, 8.0, 0.1, snow, inset=0.03)
