"""町工場（pak256_workshop）の Blender モデル。MIT License。

tools/blender/run.py が読む（docs/blender-art.md の「モデルの決まり」）。変種は summer（夏）と winter（冬。屋根に雪）。
- 大きさと位置は Blender にする前の PIL の絵（当時の draw_buildings.py の draw_workshop）と同じ: 平屋、幅 13m（x）× 奥行き 10m（y）、壁 4.5m、棟まで 1.6m（棟高 6.1m）。
  中心は原点。切妻の棟は x の向きで、妻は x の両端。画面の左の面（+y）が表（搬入口・通用口・明かり取りの窓）、右の面（+x）が妻（窓 3 つ・換気扇）。
- 屋根は波板（正弦の波を形で作る。波の筋は軒から棟へ、0.75m ごと = 256 で約 3.6px に誇張。実物は 76mm）。
  軒樋・縦樋・けらばの水切り・棟の包みは戸建て（house_small.py）の作りを写した。
- 夜の灯り（tools/lights.py）は、通用口の小窓と、手前の角の事務所（明かり取りの右の 3 つと、妻の手前の窓）だけ。
- 冬は、屋根の 2 枚の斜面・棟に雪を載せる。雪の上面にも浅い波を残し、波板の屋根と読ませる。壁・窓・戸は夏と同じ。
"""
import bpy

from common import box, cyl, mat
from parts import LIT_IN_A, LIT_IN_TOP, LIT_IN_Z, bmat, decal_mat, light_inside, light_window, snow_mat, wbox
from parts_industrial import downpipe, gable, gutter, plate, roller_shutter, roof_sheet, steel_door, steel_window

CELL = 256
ORIGIN_Y = 192
VARIANTS = ("summer", "winter")

W, D, H, RH = 13.0, 10.0, 4.5, 1.6     # 幅・奥行き・壁の高さ・棟の高さ（壁の上から）
OV, EAVE = 0.25, 0.35                  # 妻の側の屋根の出・軒の出
RIB, RIB_AMP = 0.75, 0.08              # 波板の波の間隔・高さ（m）。間隔は 256 で約 3.6px
SLAT = 0.55                            # 巻き上げ戸のスラットの間隔（m。256 で約 3.3px。0.36m（約 2px）は戸の面で市松になった）


def build(variant):
    P = bpy.data.objects.new("workshop", None)
    bpy.context.scene.collection.objects.link(P)
    x0, x1, y0, y1 = -W / 2, W / 2, -D / 2, D / 2
    ym = 0.0
    drop = EAVE * RH / (D / 2)
    ze = H - drop                       # 軒先の高さ（斜面の線）
    zr = H + RH                         # 棟の高さ（斜面の線）

    # 材質。色は今の絵の壁 (168,166,156)・屋根 (112,118,126)・搬入口 (84,90,100) に寄せた。汚れは地面から 0.3〜1.3m だけ
    wall = bmat("w_wall", (0.455, 0.44, 0.385), P, rough=0.9, spec=0.15, noise=(2.0, 0.06), bump=(60, 0.12),
                streak=(1.4, 0.08, True), grime=(0.16, 0.3, 1.3))
    conc = bmat("w_conc", (0.30, 0.29, 0.27), P, rough=0.95, noise=(6, 0.1), bump=(60, 0.3))
    roofm = bmat("w_roof", (0.14, 0.158, 0.186), P, rough=0.5, spec=0.45, noise=(0.9, 0.08))
    trim = bmat("w_trim", (0.30, 0.31, 0.32), P, rough=0.5, spec=0.4)
    gut = bmat("w_gutter", (0.26, 0.26, 0.25), P, rough=0.5, spec=0.4)
    shut = bmat("w_shutter", (0.10, 0.115, 0.14), P, rough=0.45, spec=0.45, noise=(3, 0.05))
    rail = bmat("w_rail", (0.20, 0.21, 0.22), P, rough=0.5, metal=0.3)
    dark = mat("w_dark", (0.02, 0.02, 0.022), rough=0.7)
    sash = bmat("w_sash", (0.32, 0.34, 0.34), P, rough=0.45, metal=0.4)
    g_lo = bmat("w_glass_lo", (0.05, 0.075, 0.10), P, rough=0.08, spec=0.5)
    g_hi = bmat("w_glass_hi", (0.16, 0.21, 0.27), P, rough=0.08, spec=0.5)
    leaf = bmat("w_door", (0.12, 0.15, 0.15), P, rough=0.45, metal=0.3, noise=(8, 0.05))
    sill = bmat("w_sill", (0.55, 0.55, 0.52), P, rough=0.6)

    # 基礎・壁・妻
    box("plinth", x0 - 0.04, x1 + 0.04, y0 - 0.04, y1 + 0.04, 0, 0.3, conc, parent=P)
    box("wall", x0, x1, y0, y1, 0.25, H, wall, parent=P)
    gable("gable", "x", x0, x1, y0, y1, H, zr, wall, P)

    # 屋根: 下地の板（斜面の線の下 0.12m〜上 0.02m）と、その上 0.03m からの波板
    for nm, (bE, sgn) in (("A", (y0 - EAVE, -1)), ("B", (y1 + EAVE, 1))):
        plate("roofbase" + nm, "x", x0 - OV, x1 + OV, bE, ze, ym, zr, -0.12, 0.02, roofm, P)
        roof_sheet("roof" + nm, "x", x0 - OV, x1 + OV, bE, ze, ym, zr, 0.03, RIB, RIB_AMP, roofm, P, over=0.04)
    # 棟の包み（波の山より 0.05m 上）
    box("ridge", x0 - OV, x1 + OV, ym - 0.28, ym + 0.28, zr - 0.06, zr + 0.16, trim, bevel=0.04, parent=P)
    # けらばの水切り（妻の端、斜面に沿った板）と、軒の鼻先の水切り
    for xe in (x0 - OV - 0.03, x1 + OV - 0.05):
        for (bE, bR) in ((y0 - EAVE, ym), (y1 + EAVE, ym)):
            plate("verge", "x", xe, xe + 0.08, bE, ze, bR, zr, -0.26, 0.16, trim, P)
    for sgn, ye in ((-1, y0 - EAVE), (1, y1 + EAVE)):
        box("fascia", x0 - OV, x1 + OV, min(ye, ye - 0.05 * sgn), max(ye, ye - 0.05 * sgn), ze - 0.18, ze + 0.02, trim, parent=P)
        gutter("x", x0 - OV, x1 + OV, ye + 0.1 * sgn, ze - 0.14, gut, P)
    for xd in (x0 + 0.25, x1 - 0.25):
        downpipe(P, "+y", y1, xd, 0.25, ze - 0.3, gut, EAVE + 0.1)

    # 表（+y）: 搬入口（巻き上げ戸 3.7×3.6m）・通用口・明かり取りの窓 3 つ（帯 x 0.36〜4.92m、z 2.2〜3.2m）
    roller_shutter(P, "+y", y1, -3.07, 3.7, 3.6, shut, rail, rail, dark, period=SLAT, amp=0.05)
    before = set(P.children)
    steel_door(P, "+y", y1, -0.35, 0.85, 2.1, sash, leaf, g_hi, hood=trim, step=conc)
    light_inside(P, before, "+y", -0.95, 0.25, 1.0, 2.1, {g_hi: "entrance"})   # 戸の小窓（2×3px）は全部。踏み段は細いので光らせない
    # 明かり取りは 1 本の帯の窓を 6 つに割る（窓を 3 つ並べると、隣の枠と水切りが同じ面で重なる）
    before = set(P.children)
    steel_window(P, "+y", y1, 2.64, 2.2, 4.3, 1.0, 6, 1, sash, g_lo, g_hi, sill)
    # 事務所の窓は warm にしない: 本体の縮小は front の右端の列・下端の行を落とすことがあり、強い灯りだと打ち消した紫の下の色が出る（#962）
    light_inside(P, before, "+y", 2.64 + 0.05, 2.64 + 2.15 - LIT_IN_A, 2.2 + LIT_IN_Z, 3.2 - LIT_IN_TOP, {g_lo: "warm_dim", g_hi: "warm_dim", sash: "floor"})   # 桟も弱く光らせる（消すと点の並びに見えた）
    wins = [("+y", y1, 2.64 + d, 2.2, 0.7) for d in (-1.45, 0.0, 1.45)]
    # 妻（+x）: 窓 3 つ（1.4×1.6m、z 2.2〜3.8m）と、妻の三角の換気扇（フード付き）
    for a in (y0 + D / 6, 0.0, y1 - D / 6):
        before = set(P.children)
        steel_window(P, "+x", x1, a, 2.2, 1.4, 1.6, 2, 2, sash, g_lo, g_hi, sill)
        if a > 1:
            light_window(P, before, "+x", a, 2.2, 1.4, 1.6, "open", {g_lo: "warm_dim", g_hi: "warm_dim", sash: "floor"})
        wins.append(("+x", x1, a, 2.2, 0.8))
    wbox(P, "+x", x1, -0.4, 0.4, -0.02, 0.1, 4.62, 5.32, sash, name="fanframe")
    wbox(P, "+x", x1, -0.3, 0.3, -0.02, 0.12, 4.7, 5.22, dark, name="fan")
    wbox(P, "+x", x1, -0.45, 0.45, 0.0, 0.42, 5.32, 5.42, trim, name="fanhood")

    # 窓の下の染み（水切りから下へ、縦の筋）。壁から 0.006〜0.012m 浮かせた半透明の薄い板
    stain = decal_mat("w_stain", (0.30, 0.27, 0.22), 0.40, 0.0, streaky=0.55)
    for side, p, a, zb, hw in wins:
        wbox(P, side, p, a - hw, a + hw, 0.006, 0.012, max(0.4, zb - 1.1), zb - 0.2, stain, name="stain")

    # 外の物: 妻の前（窓の間）にドラム缶 2 本（径 0.58m・0.88m。青と赤茶）
    for (dx, dy, c) in ((x1 + 0.5, -1.35, (0.04, 0.09, 0.22)), (x1 + 0.5, -2.0, (0.20, 0.06, 0.035))):
        cyl("drum", dx, dy, 0.44, 0.29, 0.88, "z", bmat(f"w_drum{c[0]}", c, P, rough=0.5, spec=0.4, noise=(6, 0.06)),
            verts=16, parent=P)

    if variant == "winter":
        add_snow(P, x0, x1, y0, y1, ym, ze, zr)
    return P


def add_snow(P, x0, x1, y0, y1, ym, ze, zr):
    """屋根の雪。波の山（斜面の線から 0.11m）の上 0.06〜0.20m に雪の板、その上に浅い波（0.03m）を同じ間隔で残す。
    軒先は 0.08m 先へ出し、下に丸い垂れ。棟は丸い塊で両側をつなぐ。"""
    snow = snow_mat(P)
    xs0, xs1 = x0 - OV + 0.02, x1 + OV - 0.02
    for nm, bE in (("A", y0 - EAVE), ("B", y1 + EAVE)):
        plate("snow" + nm, "x", xs0, xs1, bE, ze, ym, zr, 0.10, 0.24, snow, P, s0=-0.08)
        roof_sheet("snowW" + nm, "x", xs0, xs1, bE, ze, ym, zr, 0.245, RIB, 0.03, snow, P, over=0.08)
        sgn = -1 if nm == "A" else 1
        cyl("snowEave", 0, bE + 0.02 * sgn, ze + 0.06, 0.11, xs1 - xs0, "x", snow, verts=16, parent=P)
    box("snowRidge", xs0, xs1, ym - 0.36, ym + 0.36, zr - 0.05, zr + 0.36, snow, bevel=0.14, parent=P, seg=3)
