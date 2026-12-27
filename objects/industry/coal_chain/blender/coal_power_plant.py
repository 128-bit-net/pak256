"""石炭火力発電所（pak256_coal_kraftwerk）の Blender モデル（#831。#790 で選んだ案 B）。MIT License。

tools/blender/run.py が読む（docs/blender-art.md の「モデルの決まり」）。描くのは render_coal_power_plant.py。
- 敷地は 3x3 タイル（79.2m 四方）を 1 枚の絵で描き（CELL = 768、原点 = 敷地の中心の地面 (384, 320)）、tools/blender/cells.py で
  タイルごとのセルに切る（`TILES` を持つと run.py がタイル番号の絵も描く）。
- 建物の足跡・高さ・煙突の位置は、前の仮の絵（Pillow。#1146 で消した）のまま:
  ボイラー棟 x 8〜32・y 8〜28・20m、タービン棟 x 8〜52・y 31〜51・14m、煙突の中心 (42, 14)・口 28m（smoketile・smokeoffset が決まっている）、
  石炭の搬入棟 x 56〜72・y 8〜26・8m、開閉所 x 58〜72・y 40〜50、石炭置き場 x 58.2〜74.2・y 54〜70・7m（道に載らないよう、仮の絵より 2.2m 右。#859）。
- 作り: 街の工場（factory.py）とそろえた煉瓦のボイラー棟とタービン棟に、電気集じん器と煙道・石炭のコンベヤーの覆い・配管の橋・梯子・
  換気筒・油のタンク 2 基を足した（案 B）。案 A・C との比べは docs/records/2026-12-21_industry-ideas/。
- 磨き直し（#1242）: 屋根の色違いの板・越屋根・点検台と手すり・配管・屋上の設備・舗装の継ぎ目・重機などを足した（refine と wear）。
- 4 向き（#1430）: 配置 1〜3 で見える -x と -y の面の作り込みは back_sides。配置 0 では置かない。
- 夜の灯り（tools/lights.py。#975）: 建屋の窓の一部（LIT_*）、構内の作業灯（暖色。work_lights）、煙突の頭と中ほどの赤い灯（beacons）。
"""
import math
import os
import random
import sys

import bpy
from mathutils import Vector, noise

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "blender"))
from parts_coal import coal_heap, coal_materials, coal_snow, face_points, foot_points, pile_lumps, snowy  # noqa: E402
from parts_industry import (G, beam, bmat, box, cyl, decal_mat, dust_mat, fence, gantry, ground_mat, ladder, lit_window,  # noqa: E402
                         mat, ruts, seg_cyl, site, snow_ground_mat, snow_mat, tank, transformer, wbox, weather, work_lamp_mat,
                         split_layout, turn_site, turned_variants)
from parts_industrial import gable, plate, roller_shutter, roof_sheet, steel_door, wall_sheet  # noqa: E402
from parts_town_a import cone, ventilator  # noqa: E402
from parts_town_b import parapet_ring  # noqa: E402
from common import light_mat  # noqa: E402
from parts import snow_cap  # noqa: E402
from parts_ground import F  # noqa: E402

CELL = 768
ORIGIN_Y = 320
VARIANTS = turned_variants(("summer", "winter"))   # 配置 1〜3 は末尾に _1〜_3。 夏と雪。雪の変種は、夏の経路を変えない（地面の材質を替え、雪の物を足し、棟の笠を置かない）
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
    variant, layout = split_layout(variant)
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
    wear(P, ground, asphalt, roofm, flat, winter)
    vent_soft = bmat("p_vent_soft", (0.19, 0.20, 0.21), P, rough=0.7, spec=0.2)
    m = {"steel": steel, "clad": clad, "conc": conc, "rail": rail, "panel": panel, "coal": coal["coal"], "vent_soft": vent_soft}
    refine(P, m, winter)
    m.update(brick=brick, coping=coping, sash=sash, g_lo=g_lo, g_hi=g_hi, shut=shut, dark=dark, leaf=leaf, plaster=plaster)
    if layout:                                 # 配置 0 では見えないので置かない（今の絵と画素まで同じにする）
        back_sides(P, m, snow_mat(P, "p_snow", drift=True) if winter else None)
    beacons(P)
    work_lights(P)
    if worn:
        grime_marks(P)
    if winter:
        add_snow(P, snow_mat(P, "p_snow", drift=True))
    return turn_site(P, layout)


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


# ---------- 磨き直しの部品（#1242） ----------
YELLOW = (0.60, 0.40, 0.055)     # 手すりと重機の黄
# 屋根の色違いの板（色, 濃さ, x0, x1, y0, y1）。大きい屋根なので、製材所より弱く、数も増やさない（まだらに見える）
ROOF_PATCHES = (
    ("pale", 0.75, 12.10, 14.35, 46.2, 51.6), ("deep", 0.75, 21.85, 24.10, 41.0, 46.2), ("rust", 0.45, 29.35, 31.60, 46.2, 51.6),
    ("pale", 0.75, 36.10, 38.35, 41.0, 46.2), ("deep", 0.75, 43.60, 45.85, 46.2, 51.6), ("pale", 0.65, 26.35, 28.60, 30.0, 36.0),
    ("deep", 0.75, 59.80, 62.05, 21.6, 26.6), ("pale", 0.75, 66.55, 68.80, 17.0, 21.6),
)
PATCH_COLORS = {"pale": (0.170, 0.175, 0.177), "deep": (0.072, 0.077, 0.083), "rust": (0.175, 0.105, 0.062)}
JOINTS_X, JOINTS_Y = (13.2, 26.4, 39.6, 66.0), (13.2, 26.4, 39.6, 66.0)     # 舗装の継ぎ目
DOZER = (65.2, 75.0)
HOPPER = (69.2, 31.4)
TREES = ((10.0, 75.0, 5.6, 1.9, 3), (31.6, 75.2, 5.0, 1.7, 8), (76.0, 20.5, 5.8, 1.9, 5))


class Tint:
    """材質の基本色に、敷地の座標（m）で決めた模様を重ねる。面を足さないので、同じ平面の重なりが起きない。"""

    def __init__(self, material, P):
        self.N, self.L = material.node_tree.nodes, material.node_tree.links
        self.out = next(n for n in self.N if n.type == "BSDF_PRINCIPLED").inputs["Base Color"]
        link = next(k for k in self.L if k.to_socket == self.out)
        self.cur = link.from_socket
        self.L.remove(link)
        tc = self.N.new("ShaderNodeTexCoord")
        tc.object = P
        sep = self.N.new("ShaderNodeSeparateXYZ")
        self.L.new(tc.outputs["Object"], sep.inputs[0])
        self.x, self.y = sep.outputs["X"], self.op("MULTIPLY", sep.outputs["Y"], -1.0)

    def _set(self, socket, v):
        if isinstance(v, (int, float)):
            socket.default_value = v
        else:
            self.L.new(v, socket)

    def op(self, kind, *values):
        n = self.N.new("ShaderNodeMath")
        n.operation = kind
        for i, v in enumerate(values):
            self._set(n.inputs[i], v)
        return n.outputs[0]

    def ramp(self, v, f0, f1, t0=0.0, t1=1.0):
        """v の f0〜f1 を t0〜t1 にする（外は端の値）"""
        n = self.N.new("ShaderNodeMapRange")
        n.clamp = True
        for key, q in (("From Min", f0), ("From Max", f1), ("To Min", t0), ("To Max", t1)):
            n.inputs[key].default_value = q
        self.L.new(v, n.inputs["Value"])
        return n.outputs[0]

    def noise(self, sx, sy, seed=0.0, detail=3):
        """x・y の向きの細かさ（1/m）を分けたむら"""
        c = self.N.new("ShaderNodeCombineXYZ")
        self.L.new(self.op("MULTIPLY", self.x, sx), c.inputs[0])
        self.L.new(self.op("MULTIPLY", self.y, sy), c.inputs[1])
        c.inputs[2].default_value = seed
        n = self.N.new("ShaderNodeTexNoise")
        n.inputs["Scale"].default_value = 1.0
        n.inputs["Detail"].default_value = detail
        self.L.new(c.outputs[0], n.inputs["Vector"])
        return n.outputs["Fac"]

    def blend(self, color, factor):
        n = self.N.new("ShaderNodeMix")
        n.data_type = "RGBA"
        self._set(n.inputs["Factor"], factor)
        self.L.new(self.cur, n.inputs["A"])
        n.inputs["B"].default_value = (*color, 1)
        self.cur = n.outputs["Result"]

    def rect(self, x0, x1, y0, y1, soft=0.02):
        """四角の中なら 1"""
        f = 1.0
        for v, a, b in ((self.x, x0, x1), (self.y, y0, y1)):
            f = self.op("MULTIPLY", f, self.op("MULTIPLY", self.ramp(v, a - soft, a + soft), self.ramp(v, b - soft, b + soft, 1.0, 0.0)))
        return f

    def line(self, v, at, half):
        """v = at の線の上なら 1"""
        return self.ramp(self.op("ABSOLUTE", self.op("SUBTRACT", v, at)), half * 0.6, half * 1.4, 1.0, 0.0)

    def spot(self, x, y, rx, ry, seed):
        """縁の崩れた楕円の汚れ（中心で 1、縁の外で 0）"""
        a = self.op("DIVIDE", self.op("SUBTRACT", self.x, x), rx)
        b = self.op("DIVIDE", self.op("SUBTRACT", self.y, y), ry)
        r = self.op("SQRT", self.op("ADD", self.op("MULTIPLY", a, a), self.op("MULTIPLY", b, b)))
        return self.ramp(self.op("ADD", r, self.noise(0.55, 0.55, seed, 4)), 1.00, 1.60, 1.0, 0.0)

    def done(self):
        self.L.new(self.cur, self.out)


def wear(P, ground, asphalt, roofm, flat, winter):
    """屋根の色違いの板と重ね目、平らな屋上の防水の敷き並べ、舗装の継ぎ目と石炭の汚れ。どれも材質の色だけで描く"""
    t = Tint(roofm, P)
    for color, amount, *r in ROOF_PATCHES:
        t.blend(PATCH_COLORS[color], t.op("MULTIPLY", t.rect(*r), amount))
    for y in (36.0, 46.2, 21.6):
        t.blend((0.060, 0.063, 0.068), t.op("MULTIPLY", t.line(t.y, y, 0.14), 0.45))
    t.done()

    t = Tint(flat, P)
    t.blend((0.120, 0.120, 0.118), t.ramp(t.noise(0.30, 0.30, 7.0, 4), 0.48, 0.64, 0.0, 0.55))      # 水のたまった跡
    for x in (12.6, 17.2, 21.8, 26.4):
        t.blend((0.100, 0.100, 0.100), t.op("MULTIPLY", t.line(t.x, x, 0.16), 0.38))
    t.blend((0.225, 0.222, 0.212), t.op("MULTIPLY", t.rect(17.2, 21.8, 8.0, 16.0), 0.45))             # 張り直した所
    t.blend((0.225, 0.222, 0.212), t.op("MULTIPLY", t.rect(12.0, 17.2, 60.0, 72.0), 0.40))
    t.done()

    t = Tint(ground, P)
    if not winter:
        t.blend((0.270, 0.262, 0.245), t.ramp(t.noise(0.10, 0.10, 3.0, 4), 0.50, 0.66, 0.0, 0.45))
        for v, lines in ((t.x, JOINTS_X), (t.y, JOINTS_Y)):
            for at in lines:
                t.blend((0.150, 0.146, 0.138), t.op("MULTIPLY", t.line(v, at, 0.20), 0.40))
    t.blend((0.080, 0.079, 0.080), t.op("MULTIPLY", t.spot(DOZER[0] + 2.0, DOZER[1] - 0.4, 8.0, 3.4, 11.0), 0.50 if winter else 0.62))
    t.done()

    t = Tint(asphalt, P)
    t.blend((0.150, 0.148, 0.146), t.ramp(t.noise(0.16, 0.16, 5.0, 4), 0.50, 0.62, 0.0, 0.50))      # 打ち直しの明るい所
    t.blend((0.036, 0.036, 0.038), t.op("MULTIPLY", t.spot(*HOPPER, 5.4, 4.0, 13.0), 0.70))
    t.done()


def turned(P, name, x, y, z, turn):
    """向きを変えて置く物の親。中では u = 前、v = 右手（ゲームの向き）。turn は前の向き（度。0 = x、90 = y）"""
    R = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(R)
    R.parent = P
    R.location = G(x, y, z)
    R.rotation_euler = (0.0, 0.0, -math.radians(turn))
    return R


def refine(P, m, winter):
    """設備の細かい部品を足す。m は build の材質（名前 → 材質）"""
    snow = snow_mat(P, "p_snow", drift=True) if winter else None

    def add(key, color, **kw):
        m[key] = bmat("p_" + key, color, P, **kw)
    add("yellow", YELLOW, rough=0.55, spec=0.3, noise=(1.5, 0.05))
    add("tm_cap", (0.222, 0.222, 0.216), rough=0.6, spec=0.3, noise=(1.0, 0.06))
    add("iron", (0.070, 0.070, 0.072), rough=0.7, spec=0.25)
    add("pipe", (0.42, 0.43, 0.42), rough=0.45, spec=0.4, metal=0.2, noise=(1.5, 0.05))
    add("unit", (0.44, 0.45, 0.44), rough=0.6, spec=0.3, noise=(1.5, 0.05))
    add("vent", (0.085, 0.095, 0.105), rough=0.7, spec=0.2)
    add("valve", (0.52, 0.045, 0.030), rough=0.5, spec=0.35)
    add("glass", (0.07, 0.10, 0.13), rough=0.12, spec=0.5)
    add("trunk", (0.15, 0.10, 0.062), rough=0.95)
    for i, c in enumerate(((0.080, 0.150, 0.045), (0.105, 0.185, 0.055))):
        add(f"leaf{i}", c, rough=0.9, spec=0.12, noise=(1.6, 0.22), bump=(5, 0.6))
        if winter:
            snowy(m[f"leaf{i}"], P, 0.92, 0.25, 0.75, scale=1.0, bare=0.30, band=(0.36, 0.56))

    chimney_fittings(P, m)
    boiler_fittings(P, m, snow)
    turbine_monitor(P, m, snow)
    conveyor_fittings(P, m)
    precipitator_ribs(P, m)
    wall_louvers(P, m)
    office_units(P, m, snow)
    tank_fittings(P, m)
    coal_hopper(P, m)
    bulldozer(P, m, snow)
    fence(P, 3.0, 52.0, 0.0, 78.3, 2.0, m["steel"], sides=("+y",), t=1.8, gap=8.0, bottom=False)
    for x, y, h, r, seed in TREES:
        cyl("trunk", x, y, 0.2 + h * 0.33, 0.19, h * 0.66, "z", m["trunk"], verts=8, parent=P)
        F.foliage(P, m[f"leaf{seed % 2}"], x, y, h - r * 0.85, r * 0.92, seed)
        for i in range(3):
            a = 2.1 * i + seed
            F.foliage(P, m[f"leaf{(seed + i) % 2}"], x + 0.5 * r * math.cos(a), y + 0.5 * r * math.sin(a), h - r * 1.2, r * 0.6, seed * 7 + i)


def chimney_fittings(P, m):
    """煙突の点検台 2 段（黄の手すり）・はしご・鉄の輪 3。輪郭と赤い灯（beacons）に掛からないよう、画面の正面に収める"""
    cx, cy, r0, r1, top = CHIM

    def rad(z):
        return r0 + (r1 - r0) * (z - 4.2) / (top - 0.5 - 4.2)
    for z in (8.6, 16.0, 25.4):
        cone("c_hoop", P, cx, cy, z, z + 0.24, rad(z) + 0.05, rad(z + 0.24) + 0.05, m["iron"], verts=40)
    R = turned(P, "c_ladder", cx, cy, 0.0, 70)
    lean = -math.atan2(rad(4.3) - rad(27.2), 27.2 - 4.3)
    zm = (4.3 + 27.2) / 2
    for v in (-0.31, 0.31):
        o = box("c_lrail", rad(zm) + 0.08, rad(zm) + 0.20, v - 0.065, v + 0.065, 4.3, 27.2, m["pipe"], parent=R)
        o.rotation_euler = (0.0, lean, 0.0)
    for i in range(24):
        z = 4.9 + i * 0.95
        box("c_lrung", rad(z) + 0.09, rad(z) + 0.18, -0.26, 0.26, z, z + 0.13, m["pipe"], parent=R)
    R = turned(P, "c_platform", cx, cy, 0.0, 45)
    for z in (17.2, 23.3):
        r, w = rad(z), 1.18
        box("c_deck", r * 0.55, r + 0.90, -w, w, z - 0.16, z, m["steel"], parent=R)
        box("c_rail", r + 0.76, r + 0.90, -w, w, z + 0.92, z + 1.07, m["yellow"], parent=R)
        for v in (-w + 0.07, w - 0.07):
            box("c_rail_side", r * 0.70, r + 0.76, v - 0.07, v + 0.07, z + 0.92, z + 1.07, m["yellow"], parent=R)
        for v in (-w + 0.07, 0.0, w - 0.07):
            box("c_post", r + 0.77, r + 0.89, v - 0.06, v + 0.06, z, z + 0.93, m["yellow"], parent=R)


def roof_unit(P, m, x, y, z, w, d, h, snow):
    """屋上の空調の箱（側面の暗い格子・上のファン）。z は屋上の面"""
    box("ac_foot", x - w / 2 + 0.1, x + w / 2 - 0.1, y - d / 2 + 0.1, y + d / 2 - 0.1, z - 0.05, z + 0.2, m["iron"], parent=P)
    box("ac_body", x - w / 2, x + w / 2, y - d / 2, y + d / 2, z + 0.18, z + h, m["unit"], bevel=0.04, parent=P)
    wbox(P, "+y", y + d / 2, x - w / 2 + 0.25, x + w / 2 - 0.25, -0.02, 0.03, z + 0.45, z + h - 0.22, m["vent"], name="ac_grille")
    if snow:
        snow_cap("sn_ac", P, x - w / 2, x + w / 2, y - d / 2, y + d / 2, z + h - 0.02, 0.15, snow, inset=0.05)
    else:
        cyl("ac_fan", x, y, z + h + 0.02, min(w, d) * 0.33, 0.12, "z", m["vent"], verts=20, parent=P)


def boiler_fittings(P, m, snow):
    """ボイラー棟: 屋上の水槽・安全弁の管 3・空調 1、手前の角の点検台、タービン棟へ渡す蒸気の管 3。
    台と管は、夜に灯る窓（LIT_BOILER）の前に掛からない高さと位置に置く"""
    x0, x1, y0, y1, H = BOILER
    z = H - 0.9
    # 水槽
    wx, wy = 14.2, 24.0
    for sx in (-0.85, 0.85):
        for sy in (-0.85, 0.85):
            box("wt_leg", wx + sx - 0.12, wx + sx + 0.12, wy + sy - 0.12, wy + sy + 0.12, z - 0.05, z + 0.75, m["iron"], parent=P)
    cyl("wt_body", wx, wy, z + 1.70, 1.45, 2.0, "z", m["pipe"], verts=32, parent=P)
    cyl("wt_band", wx, wy, z + 1.70, 1.49, 0.16, "z", m["steel"], verts=32, parent=P)
    cone("wt_lid", P, wx, wy, z + 2.68, z + 2.98, 1.55, 0.25, snow or m["steel"], verts=32)
    # 安全弁の管（束ねて屋上へ抜く）
    box("sv_base", 22.9, 27.1, 11.6, 12.6, z - 0.05, z + 0.35, m["steel"], parent=P)
    for x in (23.5, 25.0, 26.5):
        cyl("sv_pipe", x, 12.1, z + 1.25, 0.24, 2.3, "z", m["pipe"], verts=14, parent=P)
        cyl("sv_cap", x, 12.1, z + 2.40, 0.36, 0.26, "z", m["steel"], verts=14, parent=P)
    roof_unit(P, m, 28.6, 24.6, z, 2.6, 2.0, 1.45, snow)
    # 手前の角の点検台
    zd = 15.76
    box("b_deckY", 28.5, x1 + 1.0, y1 + 0.05, y1 + 1.0, zd, zd + 0.17, m["steel"], parent=P)
    box("b_deckX", x1 + 0.05, x1 + 1.0, 24.5, y1 + 0.05, zd, zd + 0.17, m["steel"], parent=P)
    zr = zd + 1.12
    box("b_railY", 28.5, x1 + 1.0, y1 + 0.86, y1 + 1.0, zr, zr + 0.15, m["yellow"], parent=P)
    box("b_railX", x1 + 0.86, x1 + 1.0, 24.5, y1 + 0.86, zr, zr + 0.15, m["yellow"], parent=P)
    for x, y in ((28.57, y1 + 0.93), (30.75, y1 + 0.93), (x1 + 0.93, y1 + 0.93), (x1 + 0.93, 26.7), (x1 + 0.93, 24.57)):
        box("b_post", x - 0.06, x + 0.06, y - 0.06, y + 0.06, zd + 0.1, zr + 0.01, m["yellow"], parent=P)
    # 蒸気の管（ボイラー棟の壁 → タービン棟の屋根。目に見える高さの橋）
    zp = 15.30
    for x in (13.0, 14.4, 15.8):     # これより左は、敷地の輪郭の外へ出る
        seg_cyl("st_pipe", P, (x, y1 - 0.1, zp), (x, 33.4, zp), 0.33, m["pipe"])
        cyl("st_drop", x, 33.4, 14.75, 0.33, 1.2, "z", m["pipe"], verts=16, parent=P)
        cyl("st_elbow", x, 33.4, zp, 0.335, 0.66, "x", m["pipe"], verts=16, parent=P)
        cyl("st_flange", x, 30.4, zp, 0.40, 0.24, "y", m["steel"], verts=16, parent=P)
    box("st_support", 12.4, 16.4, 31.7, 32.0, 13.9, zp - 0.30, m["steel"], parent=P)


def turbine_monitor(P, m, snow):
    """タービン棟の棟の越屋根（長さ 31m。側面に換気のよろい窓の帯）"""
    a, b, ym, z0, z1 = 14.5, 45.5, 41.0, 15.0, 16.45
    box("tm_body", a, b, ym - 1.05, ym + 1.05, z0, z1, m["panel"], parent=P)
    wbox(P, "+y", ym + 1.05, a + 0.4, b - 0.4, -0.03, 0.03, 15.62, 16.28, m["vent_soft"], name="tm_louver")   # 区切ると、雪の 1/4 で点線に見える
    wbox(P, "+x", b, ym - 0.7, ym + 0.7, -0.03, 0.03, 15.72, 16.28, m["vent_soft"], name="tm_louver_end")
    box("tm_cap", a - 0.25, b + 0.25, ym - 1.35, ym + 1.35, z1 - 0.02, z1 + 0.18, m["tm_cap"], parent=P)
    if snow:
        snow_cap("sn_tm", P, a - 0.25, b + 0.25, ym - 1.35, ym + 1.35, z1 + 0.16, 0.16, snow, inset=0.05)


def conveyor_fittings(P, m):
    """コンベヤーの覆いの窓 6・継ぎ目の帯 5 と、架台の筋交い"""
    a, b = (56.4, 18.0, 7.4), (32.0, 18.0, 17.4)

    def z(x):
        return a[2] + (b[2] - a[2]) * (a[0] - x) / (a[0] - b[0])
    for x in (53.2, 47.2, 44.4, 41.7, 37.4, 34.3):     # 作業灯（x = 50・40）を避ける
        beam("cv_win", P, (x + 0.75, 19.31, z(x + 0.75) + 0.72), (x - 0.75, 19.31, z(x - 0.75) + 0.72), 0.08, 0.80, m["glass"])
    for x in (51.4, 48.6, 45.8, 38.7, 35.8):
        beam("cv_joint", P, (x + 0.17, 18.0, z(x + 0.17) - 0.04), (x - 0.17, 18.0, z(x - 0.17) - 0.04), 2.76, 2.45, m["steel"])
        beam("cv_joint_top", P, (x + 0.17, 18.0, z(x + 0.17) + 2.42), (x - 0.17, 18.0, z(x - 0.17) + 2.42), 3.02, 0.25, m["clad"])
    for x, w in ((48.0, 52.6), (52.6, 48.0)):
        seg_cyl("cv_brace", P, (x, 19.1, 0.5), (w, 19.1, z(w) - 0.9), 0.15, m["steel"], verts=8)


def precipitator_ribs(P, m):
    """集じん器の +y の面の補強の縦筋と帯、煙道の継ぎ目の枠"""
    ex0, ex1, ey1 = 33.0, 38.6, 19.4
    for x in (34.4, 35.8, 37.2):
        box("esp_ribY", x - 0.15, x + 0.15, ey1 - 0.02, ey1 + 0.14, 5.02, 12.98, m["steel"], parent=P)
    box("esp_band", ex0, ex1 + 0.10, ey1 - 0.02, ey1 + 0.10, 8.9, 9.2, m["steel"], parent=P)
    box("fl_joint1", 32.35, 32.65, 12.38, 16.62, 9.88, 12.72, m["steel"], parent=P)
    for x in (38.95, 39.55):
        box("fl_joint2", x - 0.13, x + 0.13, 12.28, 15.72, 5.48, 8.12, m["steel"], parent=P)


def wall_louvers(P, m):
    """搬入棟の +x の壁の換気のよろい窓 2 と、ボイラー棟の屋上の小屋の口（広い無地の面を割る）"""
    for y in (12.6, 21.4):
        wbox(P, "+x", COALHOUSE[1], y - 1.5, y + 1.5, 0.0, 0.16, 4.7, 6.3, m["steel"], name="h_louver_frame")
        wbox(P, "+x", COALHOUSE[1], y - 1.25, y + 1.25, 0.10, 0.19, 4.95, 6.05, m["vent"], name="h_louver")
    wbox(P, "+y", 14.0, 11.2, 13.8, -0.02, 0.05, 20.2, 21.4, m["vent"], name="ph_louver")


def office_units(P, m, snow):
    z = OFFICE[4] - 0.52
    roof_unit(P, m, 16.4, 66.6, z, 2.2, 1.7, 1.25, snow)
    roof_unit(P, m, 21.8, 66.6, z, 2.2, 1.7, 1.25, snow)


def tank_fittings(P, m):
    """油のタンク: 梯子の上の黄の手すり（手前の弧だけ）、2 基をつなぐ配管と赤い弁 2"""
    for tx in (36.5, 47.0):
        n, a0, a1, r = 8, 20.0, 125.0, 4.02
        pts = [(tx + r * math.cos(math.radians(a0 + (a1 - a0) * i / n)), 65.0 + r * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]
        for i, (p, q) in enumerate(zip(pts, pts[1:])):     # 継ぎ目で同じ平面が重ならないよう、1 本おきに少し下げる
            z = 7.62 - 0.012 * (i % 2)
            beam("tk_rail", P, (*p, z), (*q, z), 0.14 - 0.02 * (i % 2), 0.15, m["yellow"])
        for p in pts[::2]:
            box("tk_post", p[0] - 0.06, p[0] + 0.06, p[1] - 0.06, p[1] + 0.06, 6.7, 7.63, m["yellow"], parent=P)
        seg_cyl("tk_branch", P, (tx - 1.6, 68.6, 1.55), (tx - 1.6, 70.0, 1.55), 0.24, m["pipe"])
        cyl("tk_valve", tx - 1.6, 70.0, 2.00, 0.13, 0.60, "z", m["iron"], verts=10, parent=P)
        cyl("tk_wheel", tx - 1.6, 70.0, 2.36, 0.46, 0.20, "z", m["valve"], verts=16, parent=P)
    seg_cyl("tk_pipe", P, (33.2, 70.0, 1.55), (51.6, 70.0, 1.55), 0.25, m["pipe"])
    cyl("tk_down", 51.6, 70.0, 0.90, 0.25, 1.40, "z", m["pipe"], verts=16, parent=P)
    for x in (33.6, 40.6, 50.2):
        box("tk_support", x - 0.14, x + 0.14, 69.86, 70.14, 0.2, 1.40, m["steel"], parent=P)


def coal_hopper(P, m):
    """石炭の受け口（搬入棟の前の広場。縁の低い枠・格子・中の石炭）"""
    x, y = HOPPER
    w, d = 2.4, 1.9
    for r in ((x - w, x + w, y - d, y - d + 0.35), (x - w, x + w, y + d - 0.35, y + d), (x - w, x - w + 0.35, y - d + 0.35, y + d - 0.35), (x + w - 0.35, x + w, y - d + 0.35, y + d - 0.35)):
        box("hp_curb", *r, 0.2, 0.80, m["conc"], parent=P)
    coal_heap(P, "hp_coal", lambda a, b: 0.62 - 0.12 * math.hypot((a - x) / 1.2, (b - y) / 0.9) ** 2 + 0.10 * noise.noise(Vector((a * 1.7, b * 1.7, 3.0))),
              x - w + 0.3, x + w - 0.3, y - d + 0.3, y + d - 0.3, 0.2, 0.2, m["coal"])
    for k in (-1, 0, 1):
        box("hp_bar", x + k * 1.05 - 0.11, x + k * 1.05 + 0.11, y - d + 0.1, y + d - 0.1, 0.78, 0.95, m["yellow"], parent=P)


def bulldozer(P, m, snow):
    """石炭を押すブルドーザー（長さ 4.6m・幅 2.5m・高さ 2.9m。鉄鉱山の重機と同じく、実物の大きさのまま）"""
    R = turned(P, "bulldozer", *DOZER, 0.2, 0)

    def b(name, *a, **kw):
        return box(name, *a[:6], m[a[6]], parent=R, **kw)
    for v in (-0.98, 0.98):
        b("dz_track", -1.95, 1.65, v - 0.28, v + 0.28, 0.02, 0.92, "iron", bevel=0.22)
        b("dz_frame", -1.30, 1.05, v - 0.31, v + 0.31, 0.34, 0.60, "steel")
        b("dz_arm", 0.20, 2.32, v + (0.33 if v > 0 else -0.51), v + (0.51 if v > 0 else -0.33), 0.42, 0.66, "yellow")
    b("dz_body", -1.75, 1.50, -0.68, 0.68, 0.50, 1.25, "yellow")
    b("dz_hood", 0.02, 1.62, -0.60, 0.60, 1.20, 1.98, "yellow", bevel=0.07)
    b("dz_grille", 1.58, 1.67, -0.44, 0.44, 1.05, 1.80, "iron")
    b("dz_stack", 0.80, 0.98, -0.30, -0.12, 1.95, 2.70, "iron")
    b("dz_cab", -1.38, 0.04, -0.74, 0.74, 1.22, 2.72, "yellow")
    b("dz_glassY", -1.18, -0.16, 0.70, 0.78, 1.72, 2.52, "glass")
    b("dz_glassX", 0.00, 0.08, -0.56, 0.56, 2.02, 2.52, "glass")
    b("dz_roof", -1.48, 0.16, -0.84, 0.84, 2.70, 2.86, "yellow", bevel=0.03)
    b("dz_blade", 2.28, 2.46, -1.62, 1.62, 0.06, 1.28, "yellow")
    b("dz_edge", 2.44, 2.51, -1.60, 1.60, 0.04, 0.26, "steel")
    if snow:
        box("sn_dz", -1.42, 0.10, -0.78, 0.78, 2.84, 2.96, snow, bevel=0.03, parent=R)
        box("sn_dzh", 0.14, 1.54, -0.54, 0.54, 1.96, 2.05, snow, bevel=0.03, parent=R)
    x, y = DOZER[0] + 3.65, DOZER[1]
    coal_heap(P, "dz_coal", lambda a, b: 1.05 * (1.0 - math.hypot((a - x) / 1.25, (b - y) / 1.9)) + 0.18 * noise.noise(Vector((a * 1.6, b * 1.6, 9.0))),
              x - 1.05, x + 1.6, y - 2.2, y + 2.2, 0.2, 0.2, m["coal"])


# ---------- 裏の面（#1430） ----------
# 配置 0 で陰に入る条件: 壁から d m 出た所は、壁の面に沿って d m 先・0.82d m 上の所が、建物の中に収まっていること
def back_window(P, m, side, p, a, z, w, h, nx, ny, lit=None):
    lit_window(P, lit, side, p, a, z, w, h, nx, ny, m["sash"], m["g_lo"], m["g_hi"], m["coping"])


def back_lamp(P, side, p, a, z):
    """壁の作業灯（戸の上）"""
    wbox(P, side, p, a - 0.09, a + 0.09, 0.0, 0.24, z, z + 0.16, work_lamp_mat(), name="worklamp")


def back_door(P, m, side, p, a, z=0.2, w=1.0, h=2.2):
    """通用口（床の高さ z を選べる）。枠・扉・小窓・小庇"""
    for name, half, d, z0, z1, key in (("dframe", w / 2 + 0.14, 0.08, z, z + h + 0.14, "coping"), ("door", w / 2, 0.11, z, z + h, "leaf"),
                                       ("dglass", w * 0.27, 0.13, z + h - 0.85, z + h - 0.25, "g_hi"), ("dhood", w / 2 + 0.3, 0.55, z + h + 0.25, z + h + 0.40, "steel")):
        wbox(P, side, p, a - half, a + half, -0.02, d, z0, z1, m[key], name=name)


def back_louver(P, m, side, p, a0, a1, z0, z1):
    """換気のよろい窓（枠・暗い奥・横の羽根）"""
    wbox(P, side, p, a0 - 0.18, a1 + 0.18, 0.0, 0.14, z0 - 0.18, z1 + 0.18, m["steel"], name="lv_frame")
    wbox(P, side, p, a0, a1, 0.05, 0.16, z0, z1, m["vent"], name="lv_dark")
    n = max(2, round((z1 - z0) / 0.6))
    for k in range(n):
        z = z0 + (z1 - z0) * (k + 0.5) / n
        wbox(P, side, p, a0, a1, 0.10, 0.24, z - 0.12, z + 0.12, m["pipe"], name="lv_slat")


def back_pipe(P, m, side, p, a, z0, z1, r=0.2, key="pipe"):
    """壁に沿って立つ管と、留め具"""
    d = r + 0.12
    x, y = {"-x": (p - d, a), "-y": (a, p - d)}[side]
    cyl("bk_pipe", x, y, (z0 + z1) / 2, r, z1 - z0, "z", m[key], verts=14, parent=P)
    n = max(2, round((z1 - z0) / 4.5))
    for k in range(n):
        z = z0 + (z1 - z0) * (k + 0.5) / n
        wbox(P, side, p, a - r - 0.1, a + r + 0.1, 0.0, d + r + 0.06, z - 0.1, z + 0.1, m["steel"], name="bk_clamp")


def back_unit(P, m, snow, x0, x1, y0, y1, h, side, base=0.2):
    """地面に置く冷却・空調の箱（前の面の格子・上のファン）"""
    box("bu_foot", x0 + 0.1, x1 - 0.1, y0 + 0.1, y1 - 0.1, base - 0.02, base + 0.2, m["iron"], parent=P)
    z = base + h
    box("bu_body", x0, x1, y0, y1, base + 0.18, z, m["unit"], bevel=0.04, parent=P)
    a0, a1, p = (y0, y1, x0) if side == "-x" else (x0, x1, y0)
    wbox(P, side, p, a0 + 0.25, a1 - 0.25, -0.02, 0.04, base + 0.5, z - 0.3, m["vent"], name="bu_grille")
    if snow:
        snow_cap("sn_bu", P, x0, x1, y0, y1, z - 0.02, 0.15, snow, inset=0.05)
    else:
        cyl("bu_fan", (x0 + x1) / 2, (y0 + y1) / 2, z + 0.03, min(x1 - x0, y1 - y0) * 0.34, 0.12, "z", m["vent"], verts=20, parent=P)


def back_frame(P, m, side, p, posts, half, z0, z1, bands, key):
    """裏の壁の付け柱と帯。端の柱は、配置 0 の輪郭に出ないよう、呼ぶ側で手前の角から離す"""
    for a in posts:
        wbox(P, side, p, a - half, a + half, 0.0, 0.14, z0, z1, m[key], name="bk_pil")
    for z in bands:
        wbox(P, side, p, posts[0] - half, posts[-1] + half, 0.0, 0.1, z, z + 0.3, m["coping"], name="bk_band")


def back_sides(P, m, snow):
    """配置 1〜3 で見える裏の面（-x・-y）の物をまとめて置く。どの配置でも同じ形にする（配置 0 では陰に入る）"""
    boiler_back_y(P, m, snow)
    boiler_back_x(P, m, snow)
    turbine_back_x(P, m, snow)
    turbine_back_y(P, m)
    coal_house_back(P, m, snow)
    office_back(P, m, snow)
    precipitator_back(P, m)
    chimney_back(P, m)


def boiler_back_y(P, m, snow):
    """ボイラー棟の -y の面: 押し込みの送風機と太い風道、灰のサイロ、灰の搬出口、通用口"""
    x0, x1, y0, _, H = BOILER
    back_frame(P, m, "-y", y0, (8.35, 12.0, 16.0, 20.0, 24.0, 28.0, 31.4), 0.35, 0.7, H - 1.02, (9.2, 15.6), "brick")
    lit = {(1, 0): "warm", (1, 2): "warm", (1, 3): "warm", (0, 3): "warm_dim", (2, 4): "warm_dim", (2, 5): "warm"}
    for k in range(6):
        a = x0 + 4 * k + 2.0
        if k == 3:
            back_window(P, m, "-y", y0, a, 2.6, 2.0, 5.6, 2, 4, lit.get((0, k)))
        if k in (0, 2, 3, 5):
            back_window(P, m, "-y", y0, a, 10.2, 2.0, 4.6, 2, 3, lit.get((1, k)))
        back_window(P, m, "-y", y0, a, 16.3, 2.0, 1.8, 2, 1, lit.get((2, k)))
    # 灰の搬出口と、その上のよろい窓
    roller_shutter(P, "-y", y0, 10.1, 2.9, 4.2, m["shut"], m["rail"], m["rail"], m["dark"], period=0.55, amp=0.05)
    back_lamp(P, "-y", y0, 10.1, 5.1)
    back_louver(P, m, "-y", y0, 8.9, 11.3, 6.4, 8.2)
    # 送風機の小屋（丸い吸い込み口 2 つ）と、壁へ入る太い風道
    box("fd_house", 12.7, 19.3, 4.8, y0, 0.2, 4.0, m["clad"], parent=P)
    box("fd_roof", 12.55, 19.45, 4.65, y0, 4.0, 4.25, m["steel"], parent=P)
    for x in (14.4, 17.6):
        cyl("fd_ring", x, 4.72, 2.15, 1.25, 0.30, "y", m["pipe"], verts=28, parent=P)
        cyl("fd_mouth", x, 4.66, 2.15, 0.98, 0.30, "y", m["vent"], verts=28, parent=P)
        cyl("fd_hub", x, 4.60, 2.15, 0.30, 0.30, "y", m["pipe"], verts=16, parent=P)
    box("fd_duct", 12.9, 15.1, 5.9, 7.8, 4.2, 14.6, m["clad"], parent=P)
    box("fd_elbow", 12.9, 15.1, 7.7, y0 + 0.05, 12.3, 14.6, m["clad"], parent=P)
    for z in (6.4, 9.0, 11.6, 14.45):
        box("fd_joint", 12.75, 15.25, 5.75, 7.95, z, z + 0.3, m["steel"], parent=P)
    # 灰のサイロ（脚の上の円筒と下の漏斗）と、壁からの管
    sx, sy, sr = 25.9, 5.7, 1.65
    for dx in (-1.2, 1.2):
        for dy in (-1.2, 1.2):
            box("ash_leg", sx + dx - 0.15, sx + dx + 0.15, sy + dy - 0.15, sy + dy + 0.15, 0.2, 5.2, m["steel"], parent=P)
    cone("ash_hopper", P, sx, sy, 2.9, 5.0, 0.4, sr, m["steel"], verts=28)
    cyl("ash_body", sx, sy, 7.6, sr, 5.2, "z", m["pipe"], verts=32, parent=P)
    for z in (5.1, 7.6, 10.05):
        cyl("ash_ring", sx, sy, z, sr + 0.07, 0.24, "z", m["steel"], verts=32, parent=P)
    cone("ash_top", P, sx, sy, 10.2, 10.8, sr + 0.05, 0.4, snow or m["steel"], verts=32)
    seg_cyl("ash_pipe", P, (sx, sy, 11.7), (sx, y0 + 0.1, 11.7), 0.27, m["pipe"])
    cyl("ash_drop", sx, sy, 11.2, 0.27, 1.3, "z", m["pipe"], verts=16, parent=P)
    # 通用口と制御の箱
    back_door(P, m, "-y", y0, 29.9)
    back_lamp(P, "-y", y0, 29.9, 3.3)
    back_louver(P, m, "-y", y0, 28.9, 30.8, 5.6, 7.6)
    back_pipe(P, m, "-y", y0, 20.0, 0.7, H - 1.2)
    if snow:
        snow_cap("sn_fd", P, 12.55, 19.45, 4.65, y0, 4.25, 0.15, snow, inset=0.05)


def boiler_back_x(P, m, snow):
    """ボイラー棟の -x の面: 折り返しの避難階段と各階の戸、縦の窓、蒸気の管、灰の箱、空気だめ"""
    x0, _, y0, y1, H = BOILER
    back_frame(P, m, "-x", x0, (8.35, 12.0, 16.0, 20.0, 24.0, 27.4), 0.35, 0.7, H - 1.02, (9.2, 15.6), "brick")
    lit = {(0, 1): "warm", (1, 0): "warm", (1, 1): "warm_dim", (2, 2): "warm", (2, 3): "warm"}
    for k in range(4):
        a = y0 + 4 * k + 2.0
        if k < 2:
            back_window(P, m, "-x", x0, a, 2.6, 2.0, 5.6, 2, 4, lit.get((0, k)))
            back_window(P, m, "-x", x0, a, 10.2, 2.0, 4.6, 2, 3, lit.get((1, k)))
        if k != 3:
            back_window(P, m, "-x", x0, a, 16.3, 2.0, 1.8, 2, 1, lit.get((2, k)))
    for z, h, name in ((2.6, 5.6, "warm_dim"), (10.2, 4.6, None)):
        back_window(P, m, "-x", x0, 26.45, z, 1.1, h, 1, 3, name)
    # 避難階段。踊り場は左右で交互、4.7m ずつ上がる
    lo, hi, d0, d1 = (16.0, 18.3), (23.3, 25.7), 0.15, 1.55
    levels = ((4.9, hi), (9.6, lo), (14.3, hi))
    xa, xb = x0 - d1, x0 - d0
    xm = (xa + xb) / 2
    start = (lo[1], 0.25)
    for z, (a0, a1) in levels:
        near = a0 if a0 > 20 else a1
        beam("es_flight", P, (xm, start[0], start[1] - 0.25), (xm, near, z - 0.25), d1 - d0 - 0.1, 0.28, m["steel"])
        for dz in (0.55, 1.0):
            beam("es_rail", P, (xa + 0.07, start[0], start[1] + dz), (xa + 0.07, near, z + dz), 0.13, 0.14, m["yellow"])
        box("es_deck", xa, xb, a0, a1, z - 0.25, z, m["steel"], parent=P)
        box("es_drail", xa, xa + 0.14, a0, a1, z + 1.0, z + 1.14, m["yellow"], parent=P)
        far = a1 if near == a0 else a0
        box("es_drail_end", xa + 0.14, xb, far - 0.07, far + 0.07, z + 1.0, z + 1.14, m["yellow"], parent=P)
        for a in (a0 + 0.07, a1 - 0.07):
            box("es_post", xa + 0.01, xa + 0.13, a - 0.06, a + 0.06, z, z + 1.0, m["yellow"], parent=P)
        ad = 24.95 if near == a0 else 17.1
        back_door(P, m, "-x", x0, ad, z, 0.95, 2.1)
        back_lamp(P, "-x", x0, ad + (0.0 if near == a0 else 0.1), z + 2.65)
        start = (near, z)
    for a, top in ((lo[0] + 0.1, 9.4), (lo[1] - 0.1, 9.4), (hi[0] + 0.1, 14.1), (hi[1] - 0.1, 14.1)):
        box("es_leg", xa + 0.02, xa + 0.2, a - 0.1, a + 0.1, 0.2, top, m["steel"], parent=P)
    # 縦の管 2 本（付け柱の横）
    for a in (11.75, 12.35):
        back_pipe(P, m, "-x", x0 - 0.14, a, 0.6, H - 1.3, 0.2)
    # 灰の箱（炭がらの入れ物）と、横置きの空気だめ
    box("skip", 4.9, 7.0, 8.8, 11.4, 0.35, 1.75, m["leaf"], bevel=0.05, parent=P)
    box("skip_rim", 4.78, 7.12, 8.68, 11.52, 1.62, 1.82, m["steel"], parent=P)
    box("skip_fill", 5.0, 6.9, 8.9, 11.3, 1.75, 1.92, snow or m["coal"], parent=P)
    for a in (13.3, 15.1):
        box("air_saddle", 5.5, 7.1, a - 0.18, a + 0.18, 0.2, 1.0, m["conc"], parent=P)
    cyl("air_tank", 6.3, 14.2, 1.55, 0.85, 3.2, "y", m["pipe"], verts=28, parent=P)
    for a in (13.3, 15.1):
        cyl("air_band", 6.3, a, 1.55, 0.90, 0.2, "y", m["steel"], verts=28, parent=P)


def turbine_back_x(P, m, snow):
    """タービン棟の -x の妻: 上の大きな窓の列、発電機の搬出口、通用口、油冷却器 3 台"""
    x0, _, y0, y1, H = TURBINE
    back_frame(P, m, "-x", x0, (31.32, 36.0, 41.0, 46.0, 50.5), 0.3, 0.7, H - 0.02, (5.6,), "panel")
    for k, name in enumerate((None, "warm", "warm", "warm_dim")):
        back_window(P, m, "-x", x0, y0 + 5 * k + 2.5, 7.4, 3.7, 4.8, 4, 2, name)
    back_louver(P, m, "-x", x0, 32.1, 35.0, 3.3, 5.0)
    roller_shutter(P, "-x", x0, 38.5, 3.8, 4.6, m["shut"], m["rail"], m["rail"], m["dark"], period=0.55, amp=0.05)
    back_lamp(P, "-x", x0, 38.5, 6.05)
    back_window(P, m, "-x", x0, 43.5, 2.2, 2.6, 2.2, 2, 2, "warm_dim")
    back_door(P, m, "-x", x0, 48.2)
    back_lamp(P, "-x", x0, 48.2, 3.3)
    for a in (31.6, 33.7):
        back_unit(P, m, snow, 5.4, 7.2, a, a + 1.8, 2.0, "-x")
    back_pipe(P, m, "-x", x0 - 0.14, 46.0, 0.6, H - 0.4)


def turbine_back_y(P, m):
    """タービン棟の -y の長い壁（ボイラー棟の陰に入らない x 30〜52）: 窓の列、復水器の冷却水の太い管 2 本とポンプ、戸"""
    x0, x1, y0, _, H = TURBINE
    back_frame(P, m, "-y", y0, (30.3, 35.5, 41.0, 46.5, 51.5), 0.3, 0.7, H - 0.12, (5.6,), "panel")
    for k, name in enumerate(("warm_dim", "warm", "warm", None)):
        back_window(P, m, "-y", y0, 32.75 + 5.5 * k, 7.4, 4.2, 4.8, 4, 2, name)
    back_window(P, m, "-y", y0, 33.0, 2.2, 2.6, 2.2, 2, 2)
    back_door(P, m, "-y", y0, 37.3)
    back_lamp(P, "-y", y0, 37.3, 3.3)
    back_window(P, m, "-y", y0, 49.0, 2.2, 2.6, 2.2, 2, 2, "warm")
    for x in (42.3, 44.6):
        seg_cyl("cw_pipe", P, (x, y0 + 0.1, 3.3), (x, 29.3, 3.3), 0.55, m["pipe"])
        cyl("cw_drop", x, 29.3, 1.8, 0.55, 3.2, "z", m["pipe"], verts=20, parent=P)
        cyl("cw_elbow", x, 29.3, 3.3, 0.57, 1.12, "x", m["pipe"], verts=20, parent=P)
        cyl("cw_flange", x, 29.3, 1.7, 0.74, 0.26, "z", m["steel"], verts=20, parent=P)
        cyl("cw_wheel", x, 28.66, 2.3, 0.42, 0.18, "y", m["valve"], verts=16, parent=P)
    box("cw_base", 41.3, 45.6, 28.4, 30.2, 0.2, 0.75, m["conc"], parent=P)
    back_pipe(P, m, "-y", y0 - 0.14, 46.5, 0.6, H - 0.5)


def coal_house_back(P, m, snow):
    """石炭の搬入棟の裏: 波板、高い窓の帯、-y に搬出口と集じん機、-x に戸とよろい窓"""
    x0, x1, y0, y1, H = COALHOUSE
    sheet = wall_sheet("h_sheetYb", P, "-y", y0, x0 + 0.1, x1 - 0.2, 0.9, H - 0.05, 0.01, 0.6, 0.07, m["clad"])
    for v in sheet.data.vertices:     # 戸の幅の波板は、下の端を巻き取りの箱の中まで上げる（coal_house と同じ）
        if v.co.z < 1.0 and abs(v.co.x - 59.4) < 1.9:
            v.co.z = 4.5
    wall_sheet("h_sheetXb", P, "-x", x0, y0 + 0.1, y1 - 0.2, 0.9, H - 0.05, 0.01, 0.6, 0.07, m["clad"])
    for side, p, a in (("-y", y0, x0 + 0.2), ("-y", y0, x1 - 0.4), ("-x", x0, y0 + 0.2), ("-x", x0, y1 - 0.4)):
        wbox(P, side, p, a - 0.18, a + 0.18, 0.0, 0.16, 0.7, H - 0.1, m["steel"], name="corner")
    # -y: 搬出口・集じん機（箱と漏斗と、壁へ入る風道）・高窓
    roller_shutter(P, "-y", y0, 59.4, 3.6, 4.2, m["shut"], m["rail"], m["rail"], m["dark"], period=0.55, amp=0.05)
    back_lamp(P, "-y", y0 - 0.08, 59.4, 5.2)
    for x, name in ((64.2, "warm_dim"), (69.6, None)):
        back_window(P, m, "-y", y0 - 0.08, x, 5.3, 2.8, 1.5, 3, 1, name)
    for x in (65.0, 67.4):
        for y in (5.7, 7.1):
            box("dc_leg", x - 0.13, x + 0.13, y - 0.13, y + 0.13, 0.2, 2.2, m["steel"], parent=P)
    box("dc_body", 64.8, 67.6, 5.5, 7.3, 2.0, 4.6, m["pipe"], parent=P)
    box("dc_band", 64.7, 67.7, 5.4, 7.4, 3.1, 3.35, m["steel"], parent=P)
    box("dc_roof", 64.7, 67.7, 5.4, 7.4, 4.6, 4.8, m["steel"], parent=P)
    cone("dc_hopper", P, 66.2, 6.4, 0.9, 2.05, 0.25, 0.85, m["steel"], verts=20)
    seg_cyl("dc_duct", P, (66.9, 7.2, 4.0), (66.9, y0 + 0.1, 4.0), 0.4, m["pipe"])
    back_door(P, m, "-y", y0 - 0.06, 69.9)
    # -x: 戸・よろい窓・高窓
    back_door(P, m, "-x", x0 - 0.06, 10.4)
    back_lamp(P, "-x", x0 - 0.08, 10.4, 3.3)
    back_window(P, m, "-x", x0 - 0.08, 13.6, 5.0, 2.8, 1.6, 3, 1, "warm")
    back_louver(P, m, "-x", x0 - 0.06, 21.6, 24.4, 4.8, 6.3)
    back_unit(P, m, snow, 53.6, 55.4, 12.6, 14.4, 1.9, "-x")
    if snow:
        snow_cap("sn_dc", P, 64.7, 67.7, 5.4, 7.4, 4.8, 0.14, snow, inset=0.05)


def office_back(P, m, snow):
    """事務所の裏: -x に窓 2 段と通用口、-y に窓と外階段、室外機、雨どい"""
    x0, x1, y0, y1, H = OFFICE
    lit = {("x", 1, 1): "warm", ("x", 1, 2): "warm_dim", ("x", 0, 3): "warm_dim", ("y", 1, 0): "warm_dim", ("y", 1, 4): "warm", ("y", 0, 5): "warm_dim"}
    for row, z in enumerate((1.3, 4.3)):
        for k in range(4):
            if (row, k) != (0, 1):
                back_window(P, m, "-x", x0, y0 + 1.6 + k * 2.2, z, 1.4, 1.5, 2, 1, lit.get(("x", row, k)))
        for k in range(6):
            if (row, k) not in ((0, 1), (0, 2), (1, 3)):
                back_window(P, m, "-y", y0, x0 + 1.5 + k * 2.2, z, 1.4, 1.5, 2, 1, lit.get(("y", row, k)))
    back_door(P, m, "-x", x0, y0 + 3.8)
    back_lamp(P, "-x", x0, y0 + 3.8, 3.25)
    # 2 階の戸へ上がる外階段
    top, ya, yb = 3.6, y0 - 1.25, y0 - 0.1
    ym = (ya + yb) / 2
    beam("os_flight", P, (13.0, ym, 0.0), (17.6, ym, top - 0.25), 1.05, 0.28, m["steel"])
    beam("os_rail", P, (13.0, ya + 0.07, 1.2), (17.6, ya + 0.07, top + 0.95), 0.13, 0.14, m["yellow"])
    box("os_deck", 17.6, 19.9, ya, yb, top - 0.25, top, m["steel"], parent=P)
    box("os_drail", 17.6, 19.9, ya, ya + 0.14, top + 0.95, top + 1.09, m["yellow"], parent=P)
    box("os_drail_end", 19.76, 19.9, ya + 0.14, yb, top + 0.95, top + 1.09, m["yellow"], parent=P)
    for x in (13.1, 15.3, 17.7, 19.83):
        z = max(0.0, min(top, (x - 13.0) / 4.6 * top))
        box("os_post", x - 0.06, x + 0.06, ya + 0.01, ya + 0.13, z, z + 0.97, m["yellow"], parent=P)
    for x in (17.75, 19.75):
        box("os_leg", x - 0.1, x + 0.1, ya + 0.02, ya + 0.22, 0.2, top - 0.25, m["steel"], parent=P)
    back_door(P, m, "-y", y0, 18.9, top, 0.95, 2.1)
    back_unit(P, m, snow, 20.6, 22.0, 59.3, 60.5, 1.3, "-y")
    back_unit(P, m, snow, 10.3, 11.5, 67.2, 68.6, 1.3, "-x")
    back_pipe(P, m, "-x", x0, y1 - 0.75, 0.5, H - 0.7, 0.14)


def precipitator_back(P, m):
    """集じん器の -y の面: 補強の縦筋と帯、黄の手すりの点検台、点検口"""
    y0 = 8.6
    for x in (33.3, 34.7, 36.1, 37.5, 38.25):
        wbox(P, "-y", y0, x - 0.15, x + 0.15, -0.02, 0.14, 5.02, 12.98, m["steel"], name="esp_ribB")
    wbox(P, "-y", y0, 33.1, 38.3, 0.1, 1.05, 8.7, 8.9, m["steel"], name="esp_deck")
    wbox(P, "-y", y0, 33.1, 37.5, 0.92, 1.05, 9.85, 10.0, m["yellow"], name="esp_drail")
    for x in (33.2, 35.3, 37.4):
        wbox(P, "-y", y0, x - 0.06, x + 0.06, 0.92, 1.05, 8.9, 9.9, m["yellow"], name="esp_dpost")
    for x in (34.0, 36.8):
        wbox(P, "-y", y0, x - 0.4, x + 0.4, 0.0, 0.18, 9.1, 10.9, m["leaf"], name="esp_hatch")


def chimney_back(P, m):
    """煙突の基部の裏の点検口と制御の箱、裏から見える赤い灯（beacons と同じ高さと大きさ。配置 0 では口の縁の陰）"""
    cx, cy, r0, r1, top = CHIM
    back_door(P, m, "-y", cy - 3.0, cx - 1.3)
    back_lamp(P, "-y", cy - 3.0, cx - 1.3, 3.2)
    wbox(P, "-y", cy - 3.0, cx + 0.5, cx + 2.0, 0.0, 0.7, 0.4, 2.3, m["unit"], name="ch_cabinet")
    wbox(P, "-y", cy - 3.0, cx + 0.7, cx + 1.8, 0.6, 0.75, 1.3, 2.0, m["vent"], name="ch_grille")
    red = light_mat(mat("p_beacon_b", (0.75, 0.02, 0.015), rough=0.4), "tail")
    for z, r, angles in ((top - 0.54, r1 + 0.15, (172, 278)), (20.36, 1.70, (225,))):
        for q in angles:
            x, y = cx + r * math.cos(math.radians(q)), cy + r * math.sin(math.radians(q))
            box("beacon", x - 0.15, x + 0.15, y - 0.15, y + 0.15, z, z + 0.26, red, parent=P)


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
