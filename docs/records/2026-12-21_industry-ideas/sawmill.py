"""製材所（pak256_sawmill）の写実的な絵の案（#790）。MIT License。本番の絵ではない（docs/records の案）。

tools/blender/run.py が読む（docs/blender-art.md の「モデルの決まり」）。変種は案 a・b・c（夏）と、時間が余ったときの雪の 1 案（a_winter）。
- 敷地は 2x2 タイル（52.8m 四方）を 1 枚の絵で描く。CELL = 512、原点（敷地の中心の地面）は (256, 256)。描いた後で上の 384 行に切る。
- 足跡・高さ・煙突の位置は今の絵（objects/industry/wood_chain/draw_wood_chain.py の scene_sawmill）のまま:
  製材の建屋 x 5〜33・y 7〜21・壁 7m（越屋根 y 11.5〜16.5）、ボイラー室 x 38〜48・y 10〜19・5m、煙突 x 45〜47.4・y 6〜8.4・口 16m、
  丸太置き場 x 4〜19・y 29〜37 と y 40〜49、乾燥の上屋 x 27〜49・y 27〜37、出荷を待つ板 x 28〜46・y 41〜49.4。
- 案 a: 街の工場（factory.py）・町工場とそろえた、すっきりした作り（板張りの壁・波板の屋根・越屋根・煉瓦のボイラー室・鋼の煙突）。
- 案 b: a に設備を足した作り（おがくずのサイクロンと貯槽・送りのダクト・丸太の送り台・天井クレーン・梯子・換気筒・水槽）。
- 案 c: a の形に、使い込んだ汚れ（灰色に焼けた板・さびた屋根・煤・地面のわだち・おがくずと樹皮の屑）を足した作り。
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from parts_ideas import (beam, bmat, box, cyl, decal_mat, dust_mat, ground_mat, heap, ladder, log_pile, lumber,  # noqa: E402
                         mat, ruts, seg_cyl, site, snow_mat, tank, wbox, weather)
from parts_industrial import gable, plate, roller_shutter, roof_sheet, steel_door, steel_window, stripe  # noqa: E402
from parts_town_a import cone, ventilator  # noqa: E402

CELL = 512
ORIGIN_Y = 256
VARIANTS = ("a", "b", "c", "a_winter")

S = 52.8
MILL = (5.0, 33.0, 7.0, 21.0, 7.0)
MONITOR = (11.5, 16.5)
BOILER = (38.0, 48.0, 10.0, 19.0, 5.0)
CHIM = (46.2, 7.2, 1.05, 0.9, 16.0)      # 中心 x・y・下の半径・上の半径・口の高さ（今の 2.4m 角の幅に合わせた）
SHED = (27.0, 49.0, 27.0, 37.0)


def build(variant):
    worn = variant == "c"
    extra = variant == "b"
    winter = variant.endswith("winter")
    P = site("sawmill", S / 2, S / 2)

    wood = bmat("s_wood", (0.36, 0.22, 0.12), P, rough=0.85, spec=0.15, noise=(1.8, 0.08), bump=(40, 0.25),
                noise2=(0.4, 0.05, 0.35, 0.65), streak=(1.6, 0.08, True), grime=(0.18, 0.3, 1.2))
    stripe(wood, P, "xy", 0.45, 0.10)          # 縦の板張り（板 0.45m ごとの明暗の縞。256 で約 2px）
    batten = bmat("s_batten", (0.30, 0.18, 0.10), P, rough=0.85, noise=(2, 0.06))
    brick = bmat("s_brick", (0.48, 0.20, 0.13), P, rough=0.92, spec=0.12, noise=(2.2, 0.07), bump=(90, 0.35),
                 streak=(1.4, 0.08, True), grime=(0.16, 0.3, 1.3))
    roofm = bmat("s_roof", (0.13, 0.135, 0.14), P, rough=0.6, spec=0.35, noise=(0.9, 0.08))
    stack_m = bmat("s_stack", (0.13, 0.13, 0.13), P, rough=0.5, spec=0.4, metal=0.3, noise=(2, 0.05),
                   zgrad=(10.0, 15.8, 1.0, 0.55))
    steel = bmat("s_steel", (0.20, 0.22, 0.24), P, rough=0.55, spec=0.4, metal=0.2, noise=(1.0, 0.05))
    galv = bmat("s_galv", (0.36, 0.38, 0.39), P, rough=0.45, spec=0.45, metal=0.3, noise=(1.2, 0.05))
    conc = bmat("s_conc", (0.32, 0.31, 0.29), P, rough=0.95, noise=(6, 0.1), bump=(60, 0.3))
    coping = bmat("s_coping", (0.42, 0.40, 0.36), P, rough=0.8, noise=(3, 0.06))
    sash = bmat("s_sash", (0.20, 0.17, 0.13), P, rough=0.6)
    g_lo = bmat("s_glass_lo", (0.05, 0.075, 0.10), P, rough=0.08, spec=0.5)
    g_hi = bmat("s_glass_hi", (0.16, 0.21, 0.27), P, rough=0.08, spec=0.5)
    shut = bmat("s_shutter", (0.13, 0.15, 0.17), P, rough=0.45, spec=0.45, noise=(3, 0.05))
    rail = bmat("s_rail", (0.20, 0.21, 0.22), P, rough=0.5, metal=0.3)
    leaf = bmat("s_door", (0.24, 0.15, 0.09), P, rough=0.8, noise=(6, 0.06))
    bark = bmat("s_bark", (0.16, 0.10, 0.06), P, rough=0.95, noise=(3.0, 0.18), bump=(25, 0.5))
    cut = bmat("s_cut", (0.62, 0.43, 0.22), P, rough=0.85, noise=(4, 0.08))
    board = bmat("s_board", (0.66, 0.47, 0.25), P, rough=0.8, noise=(1.2, 0.07), bump=(30, 0.15))
    stick = bmat("s_stick", (0.20, 0.13, 0.07), P, rough=0.9)
    dark = mat("s_dark", (0.02, 0.02, 0.022), rough=0.7)
    ground = ground_mat("s_ground", (0.33, 0.29, 0.22), P, worn=worn,
                        dust=((0.45, 0.32, 0.16), 0.35) if worn else None)
    if worn:
        weather(wood, P, (0.21, 0.195, 0.18), 0.7, scale=0.3, lo=0.25, hi=0.55, streak=0.4, low=0.35)
        weather(roofm, P, (0.22, 0.10, 0.04), 0.5, scale=0.45)
        weather(brick, P, (0.08, 0.06, 0.05), 0.3, streak=0.35, low=0.3)
        weather(stack_m, P, (0.22, 0.10, 0.04), 0.4, scale=0.6, streak=0.4)
        weather(board, P, (0.42, 0.36, 0.28), 0.35, scale=0.35)
        weather(steel, P, (0.24, 0.11, 0.05), 0.45, scale=0.6, streak=0.4)

    if winter:
        # 雪の地面（今の雪の絵も敷地の地面を白くしている。直し 1 回目）
        ground = snow_mat(P, "s_snowground", drift=True)
    box("ground", 0, S, 0, S, 0, 0.2, ground, parent=P)
    # 出荷の場の固い土間（コンクリート）
    pad = snow_mat(P, "s_snowground", drift=True) if winter else ground_mat("s_pad", (0.36, 0.35, 0.33), P, worn=worn)
    box("pad", 26.0, 50.0, 39.5, 51.0, 0.2, 0.24, pad, parent=P)

    mill(P, wood, batten, roofm, conc, sash, g_lo, g_hi, shut, rail, dark, leaf, coping, extra)
    boiler(P, brick, roofm, conc, coping, stack_m, steel, dark, leaf, sash, g_hi, galv)
    log_pile(P, 4.0, 19.0, 29.0, 8, 3, bark, cut, r=0.48, seed=11)
    log_pile(P, 4.0, 19.0, 40.0, 9, 3, bark, cut, r=0.48, seed=12)
    dry_shed(P, roofm, wood, steel, board, stick, conc)
    for x in (28.0, 38.0):
        for y in (41.0, 46.0):
            lumber(P, x, x + 8.0, y, y + 3.2, 3, board, stick, lh=0.5, gap=0.12)
    if extra:
        equipment(P, galv, steel, rail, dark, conc, roofm)
    if worn:
        # わだちは広くぼけた帯（細く濃いと線路に見えた。直し 1 回目）と、縁で消える樹皮とおがくずの斑
        rut = decal_mat("s_rut", (0.12, 0.09, 0.06), 0.3, 0.3, streaky=0.6)
        ruts(P, [(24.0, 52.6), (24.0, 38.5), (37.0, 38.5), (50.0, 38.5)], rut, w=1.2, gauge=2.0)
        ruts(P, [(24.0, 38.5), (22.0, 26.0), (8.0, 24.5)], rut, w=1.2, gauge=2.0)
        saw = bmat("s_sawdust", (0.55, 0.40, 0.21), P, rough=0.95, noise=(3, 0.12), bump=(20, 0.4))
        heap("sawdust", P, 34.0, 37.5, 21.5, 25.0, 2.2, saw, seed=7, n=18)
        bits = dust_mat("s_bits", (0.16, 0.10, 0.055), 0.6)
        for bx in ((1.5, 22.0, 26.5, 51.0),):
            box("barkbits", *bx, 0.2, 0.215, bits, parent=P)
        sd = dust_mat("s_sd", (0.50, 0.36, 0.19), 0.55)
        for bx in ((31.0, 40.5, 19.5, 27.5), (26.0, 51.0, 37.0, 41.0)):
            box("sawdustbits", *bx, 0.2, 0.216, sd, parent=P)
    if winter:
        add_snow(P)
    return P


def mill(P, wood, batten, roofm, conc, sash, g_lo, g_hi, shut, rail, dark, leaf, coping, extra):
    x0, x1, y0, y1, H = MILL
    m0, m1 = MONITOR
    rise = 0.7
    box("m_plinth", x0 - 0.04, x1 + 0.04, y0 - 0.04, y1 + 0.04, 0.2, 0.6, conc, parent=P)
    box("m_wall", x0, x1, y0, y1, 0.55, H, wood, parent=P)
    ym = (y0 + y1) / 2
    gable("m_gable", "x", x0, x1, y0, y1, H, H + rise, wood, P)
    # 屋根（波板）は越屋根の下まで。越屋根は y 11.5〜16.5 の立ち上がり（ガラリ）と、上の小さな切妻
    for bE, bR in ((y0 - 0.5, m0 + 0.2), (y1 + 0.5, m1 - 0.2)):
        zR = H + rise * abs(bR - (y0 if bE < ym else y1)) / (ym - y0)
        plate("m_roofbase", "x", x0 - 0.3, x1 + 0.3, bE, H - 0.05, bR, zR, 0.0, 0.1, roofm, P)
        roof_sheet("m_roof", "x", x0 - 0.3, x1 + 0.3, bE, H - 0.05, bR, zR, 0.11, 0.75, 0.08, roofm, P)
    # 越屋根は棟の端から端まで（短く止めると、端の屋根の切れ目から妻の板がのぞいて欠けに見えた）
    box("m_mon", x0 + 0.02, x1 - 0.02, m0 + 0.3, m1 - 0.3, H + 0.2, H + 1.4, wood, parent=P)
    for side, p in (("+y", m1 - 0.3),):
        for k in range(8):
            a = x0 + 3.0 + k * 3.0
            wbox(P, side, p, a - 1.0, a + 1.0, -0.05, 0.02, H + 0.55, H + 1.2, dark, name="louver")
    gable("m_mongable", "x", x0 + 0.02, x1 - 0.02, m0 + 0.3, m1 - 0.3, H + 1.4, H + 1.6, wood, P)
    for bE in (m0 - 0.25, m1 + 0.25):
        plate("m_monroof", "x", x0 - 0.3, x1 + 0.3, bE, H + 1.37, ym, H + 1.62, 0.0, 0.1, roofm, P)
    # 板張りの押し縁（縦の細い材を 1.8m ごと）。+y と +x の面
    for side, p, a0, a1 in (("+y", y1, x0, x1), ("+x", x1, y0, y1)):
        n = round((a1 - a0) / 1.8)
        for k in range(n + 1):
            a = a0 + (a1 - a0) * k / n
            lo, hi = max(a0, a - 0.09), min(a1 + (0.08 if side == "+y" and k == n else 0), a + 0.09)
            wbox(P, side, p, lo, hi, 0.0, 0.08, 0.6, H - 0.02, batten, name="batten")
        wbox(P, side, p, a0, a1 + (0.06 if side == "+y" else 0), 0.0, 0.06, H - 0.35, H - 0.05, batten, name="eaveboard")
    # 窓（今の位置: +y の面、x 7〜31 に 6 つ、z 2.2〜4.4）と、+y の面の西の端の丸太の入口、+x の面の板の出口
    step = 24.0 / 6
    for k in range(6):
        a = 7.0 + step * (k + 0.5)
        if k == 0:
            continue
        steel_window(P, "+y", y1, a, 2.2, 2.4, 2.2, 3, 2, sash, g_lo, g_hi, batten)
    roller_shutter(P, "+y", y1, 8.8, 3.4, 3.6, shut, rail, rail, dark, period=0.55, amp=0.05)
    roller_shutter(P, "+x", x1, 17.5, 3.6, 4.0, shut, rail, rail, dark, period=0.55, amp=0.05)
    steel_door(P, "+x", x1, 11.0, 0.9, 2.1, sash, leaf, g_hi, hood=coping, step=conc)
    for a in (y0 + 2.0, y1 - 1.6):
        steel_window(P, "+x", x1, a, 2.2, 1.6, 1.6, 2, 2, sash, g_lo, g_hi, batten)
    if extra:
        for vx in (10.0, 19.0, 28.0):
            ventilator(P, vx, y0 + 2.3, H + rise * 2.3 / 7.0 - 0.1, rail, coping, dark)


def boiler(P, brick, roofm, conc, coping, stack_m, steel, dark, leaf, sash, g_hi, galv):
    x0, x1, y0, y1, H = BOILER
    box("b_plinth", x0 - 0.04, x1 + 0.04, y0 - 0.04, y1 + 0.04, 0.2, 0.6, conc, parent=P)
    box("b_wall", x0, x1, y0, y1, 0.55, H, brick, parent=P)
    gable("b_gable", "y", y0, y1, x0, x1, H, H + 1.0, brick, P)
    xm = (x0 + x1) / 2
    for bE in (x0, x1):
        plate("b_roofbase", "y", y0 - 0.25, y1 + 0.25, bE + (-0.3 if bE == x0 else 0.3), H - 0.03, xm, H + 1.0, 0.0, 0.1, roofm, P)
        roof_sheet("b_roof", "y", y0 - 0.25, y1 + 0.25, bE + (-0.3 if bE == x0 else 0.3), H - 0.03, xm, H + 1.0, 0.11, 0.75, 0.08, roofm, P)
    steel_door(P, "+y", y1, x0 + 2.5, 1.6, 2.6, sash, leaf, g_hi, hood=coping, step=conc)
    steel_window(P, "+y", y1, x0 + 6.8, 2.0, 1.6, 1.8, 2, 2, sash, g_hi, g_hi, coping)
    steel_window(P, "+x", x1, (y0 + y1) / 2, 2.0, 1.6, 1.8, 2, 2, sash, g_hi, g_hi, coping)
    # 鋼の煙突（基礎・胴・2 本の帯・笠）と、ボイラー室からの煙道
    cx, cy, r0, r1, top = CHIM
    box("c_base", cx - 1.5, cx + 1.5, cy - 1.5, cy + 1.5, 0.2, 1.0, conc, parent=P)
    cone("c_shaft", P, cx, cy, 1.0, top - 0.3, r0, r1, stack_m, verts=32)
    cone("c_cap", P, cx, cy, top - 0.35, top, r1 + 0.12, r1 + 0.12, steel, verts=32)
    cone("c_mouth", P, cx, cy, top - 0.05, top + 0.005, r1 - 0.2, r1 - 0.2, dark, verts=32)
    for zb in (6.0, 11.0):
        cone("c_band", P, cx, cy, zb, zb + 0.25, r0 + 0.05, r0 + 0.04, steel, verts=32)
    box("flue", cx - 0.6, cx + 0.6, cy + 0.6, y0 + 0.3, 3.4, 4.5, galv, parent=P)


def dry_shed(P, roofm, wood, steel, board, stick, conc):
    x0, x1, y0, y1 = SHED
    zb, zf = 4.6, 3.9     # 奥（y0）と手前（y1）の軒の高さ。片流れ
    box("d_back", x0, x1, y0, y0 + 0.6, 0.2, zb - 0.05, wood, parent=P)
    for x in (x0 + 0.3, x0 + 5.5, x0 + 11.0, x0 + 16.5, x1 - 0.3):
        box("d_post", x - 0.15, x + 0.15, y1 - 0.45, y1 - 0.15, 0.2, zf - 0.08, steel, parent=P)
    box("d_beam", x0 + 0.1, x1 - 0.1, y1 - 0.5, y1 - 0.1, zf - 0.38, zf - 0.08, steel, parent=P)
    plate("d_roofbase", "x", x0 - 0.3, x1 + 0.3, y1 + 0.4, zf - 0.06, y0 - 0.3, zb, 0.0, 0.1, roofm, P)
    roof_sheet("d_roof", "x", x0 - 0.3, x1 + 0.3, y1 + 0.4, zf - 0.06, y0 - 0.3, zb, 0.11, 0.75, 0.08, roofm, P)
    # 桟積みの板（今の位置。高さは 2 通り）
    for j, y in enumerate((29.0, 33.0)):
        for i, x in enumerate((28.0, 35.0, 42.0)):
            lumber(P, x, x + 5.6, y, y + 2.8, 4 - ((i + j) % 2) * 2, board, stick, lh=0.5, gap=0.12)


def equipment(P, galv, steel, rail, dark, conc, roofm):
    """案 b の設備: おがくずのサイクロンと貯槽・送りのダクト・丸太の送り台・天井クレーン・梯子・水槽"""
    # おがくずの貯槽（脚の上の箱）とサイクロン（円筒＋下の円錐）
    bx0, bx1, by0, by1 = 34.0, 37.6, 21.8, 25.4
    for x in (bx0 + 0.25, bx1 - 0.25):
        for y in (by0 + 0.25, by1 - 0.25):
            box("bin_leg", x - 0.2, x + 0.2, y - 0.2, y + 0.2, 0.2, 3.4, steel, parent=P)
    box("bin", bx0, bx1, by0, by1, 3.4, 6.2, galv, parent=P)
    box("bin_hop", bx0 + 0.6, bx1 - 0.6, by0 + 0.6, by1 - 0.6, 2.4, 3.4, galv, parent=P)
    cx, cy = (bx0 + bx1) / 2, (by0 + by1) / 2
    cone("cy_cone", P, cx, cy, 6.2, 7.6, 0.35, 1.05, galv, verts=24)
    cone("cy_body", P, cx, cy, 7.6, 9.4, 1.05, 1.05, galv, verts=24)
    cone("cy_top", P, cx, cy, 9.4, 9.6, 1.15, 1.15, steel, verts=24)
    cone("cy_out", P, cx, cy, 9.6, 10.4, 0.35, 0.35, galv, verts=16)
    # 送りのダクト（建屋の越屋根の上 → サイクロンの胴の横）と、貯槽 → ボイラー室
    seg_cyl("duct", P, (27.0, 14.0, 8.9), (31.0, 14.0, 8.9), 0.32, galv)
    seg_cyl("duct", P, (31.0, 14.0, 8.9), (cx - 0.9, cy - 0.6, 8.9), 0.32, galv)
    seg_cyl("duct2", P, (bx1, cy, 4.8), (39.5, 19.0, 4.8), 0.22, galv)
    ladder(P, "+y", by1, bx0 + 0.8, 0.2, 6.2, steel, rail)
    # 煙突の梯子（手前の面に見えるように、+y の側）
    cxx, cyy, r0, _, top = CHIM
    box("c_ladder", cxx - 0.3, cxx + 0.3, cyy + r0 + 0.02, cyy + r0 + 0.14, 1.0, top - 0.5, steel, parent=P)
    # 丸太の送り台（丸太置き場 → 建屋の入口。傾いたチェーンの台と、両脇の枠）
    beam("logdeck", P, (8.8, 28.6, 0.4), (8.8, 21.3, 1.6), 2.4, 0.4, steel)
    for k in range(4):
        y = 22.5 + k * 1.8
        z = 0.4 + 1.2 * (28.6 - y) / 7.3
        box("deckleg", 7.6, 8.0, y - 0.15, y + 0.15, 0.2, z, steel, parent=P)
        box("deckleg", 9.6, 10.0, y - 0.15, y + 0.15, 0.2, z, steel, parent=P)
    # 天井クレーン（丸太置き場の上。2 本の脚の門形と、上の桁・吊り具）
    for x in (2.0, 20.5):
        for y in (28.0, 50.0):
            box("cr_leg", x - 0.25, x + 0.25, y - 0.25, y + 0.25, 0.2, 7.4, steel, parent=P)
        box("cr_girder", x - 0.3, x + 0.3, 27.6, 50.4, 7.4, 8.0, steel, parent=P)
    box("cr_bridge", 1.6, 20.9, 38.0, 39.0, 8.0, 8.7, rail, parent=P)
    box("cr_hoist", 10.0, 11.6, 37.8, 39.2, 7.2, 8.0, rail, parent=P)
    # 水槽（ボイラー室の脇）
    tank(P, 50.2, 23.0, 1.6, 3.2, galv, steel)


def add_snow(P):
    """雪（屋根の斜面と越屋根・上屋・ボイラー室の屋根に雪の板、丸太と板の束の上に薄い雪）。壁は夏と同じ"""
    snow = snow_mat(P)
    x0, x1, y0, y1, H = MILL
    m0, m1 = MONITOR
    ym = (y0 + y1) / 2
    rise = 0.7
    for bE, bR in ((y0 - 0.45, m0 + 0.25), (y1 + 0.45, m1 - 0.25)):
        zR = H + rise * abs(bR - (y0 if bE < ym else y1)) / (ym - y0)
        plate("snowM", "x", x0 - 0.25, x1 + 0.25, bE, H - 0.05, bR, zR, 0.2, 0.36, snow, P)
    for bE in (m0 - 0.2, m1 + 0.2):
        plate("snowMon", "x", x0 - 0.25, x1 + 0.25, bE, H + 1.37, ym, H + 1.62, 0.12, 0.26, snow, P)
    bx0, bx1, by0, by1, bh = BOILER
    xm = (bx0 + bx1) / 2
    for bE in (bx0 - 0.25, bx1 + 0.25):
        plate("snowB", "y", by0 - 0.2, by1 + 0.2, bE, bh - 0.03, xm, bh + 1.0, 0.2, 0.36, snow, P)
    sx0, sx1, sy0, sy1 = SHED
    plate("snowS", "x", sx0 - 0.25, sx1 + 0.25, sy1 + 0.35, 3.84, sy0 - 0.25, 4.6, 0.2, 0.36, snow, P)
    for x in (28.0, 38.0):
        for y in (41.0, 46.0):
            box("snowL", x + 0.05, x + 7.95, y + 0.05, y + 3.15, 0.2 + 3 * 0.5 + 2 * 0.12, 0.2 + 3 * 0.5 + 2 * 0.12 + 0.18,
                snow, parent=P)
    # 丸太の山の上の段に薄い雪（上の段の丸太の上に載る板）
    for y0, n in ((29.0, 8), (40.0, 9)):
        r = 0.48
        ya, yb = y0 + 2 * r, y0 + 3 * r + (n - 3) * 2 * r + r
        box("snowLog", 4.2, 18.8, ya + 0.2, yb - 0.2, 0.2 + r + 2 * 2 * r * 0.866 + r * 0.9, 0.2 + r + 2 * 2 * r * 0.866 + r * 0.9 + 0.12,
            snow, parent=P)
