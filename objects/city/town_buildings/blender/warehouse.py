"""倉庫（pak256_warehouse）の Blender モデル。MIT License。

tools/blender/run.py が読む（docs/blender-art.md の「モデルの決まり」）。変種は summer（夏）と winter（冬。屋根に雪）。
- 大きさと位置は Blender にする前の PIL の絵（当時の draw_buildings.py の draw_warehouse）と同じ: 幅 22m（x）× 奥行き 14m（y）、壁 8m、棟まで 1.8m（棟高 9.8m）。
  中心は原点。勾配の浅い切妻で、棟は y の向き。妻は y の両端で、画面の左の面（+y）が妻の表（巻き上げ戸 3 つ・通用口・荷捌きの庇・妻の換気口）、
  右の面（+x）が軒の側（高窓の帯・縦樋）。
- 屋根は波板（形の波。波の筋は軒から棟へ）。外壁は角波の鋼板（材質の縦の縞）。巻き上げ戸は横の筋の波板（スラット）。
- 屋根の描き込み（#1010）: 1 枚の広い面が無地に見えないよう、板の縦の継ぎ目・横の重ね継ぎ・採光板・棟からの薄い汚れの垂れを足す（add_roof_detail）。
- 夜の灯り（tools/lights.py）は、通用口の小窓と、中 2 階の事務所（高窓の帯の、手前の 2 つ）だけ。
- 冬は、屋根の 2 枚の斜面・棟・荷捌きの庇に雪を載せる。壁・窓・戸は夏と同じ。
- 配置 1〜3 は、配置 0 で見えない裏（-y）と左の横（-x）に back の部品を足して回す（配置 0 には足さない）。
  -y = 高い荷受けの台と巻き上げ戸 2 つ（1 つは開いている）・通用口・高窓・事務所の窓・妻の換気口・置いた貨物のコンテナ、
  -x = 鉄の非常階段・通用口・窓・高窓・自動販売機・縦樋。
"""
import math

import bpy

import turns
from common import box, mat
from parts import LIT_IN_A, LIT_IN_TOP, LIT_IN_Z, bmat, decal_mat, light_inside, light_window, snow_mat, snow_cap, wbox
from parts_industrial import (downpipe, gable, gutter, plate, roller_shutter, roof_sheet, steel_door, steel_window,
                              stripe)
from store import BackKit

CELL = 256
ORIGIN_Y = 192
VARIANTS = turns.variants(("summer", "winter"))   # <季節>_<配置の番号>。使うのは 0〜3（render_buildings.py の FOUR）

W, D, H, RH = 22.0, 14.0, 8.0, 1.8     # 幅（x）・奥行き（y）・壁の高さ・棟の高さ（壁の上から）
OV, EAVE = 0.25, 0.35                  # 妻の側の屋根の出・軒の出
RIB, RIB_AMP = 0.75, 0.08              # 屋根の波板の波の間隔・高さ（m）。間隔は 256 で約 3.6px
SIDING = 0.9                           # 外壁の角波の間隔（m。材質の縞。256 で約 4.4px）
SLAT = 0.55                            # 巻き上げ戸のスラットの間隔（m。256 で約 3.3px。0.36m（約 2px）は戸の面で市松になった）
DOORS = (-W / 3, 0.0, W / 3)           # 巻き上げ戸の中心（x）
CANOPY = (-9.0, 9.0, 1.8, 5.0)         # 荷捌きの庇: x の範囲・出・下端の高さ


def build(variant):
    variant, n = turns.split(variant)
    P = bpy.data.objects.new("warehouse", None)
    bpy.context.scene.collection.objects.link(P)
    x0, x1, y0, y1 = -W / 2, W / 2, -D / 2, D / 2
    xm = 0.0
    drop = EAVE * RH / (W / 2)
    ze = H - drop
    zr = H + RH

    # 材質。色は今の絵の壁 (112,146,144)・屋根 (176,176,170)・巻き上げ戸 (206,196,160) に寄せた
    wall = bmat("h_wall", (0.18, 0.325, 0.315), P, rough=0.6, spec=0.35, noise=(1.2, 0.05), streak=(1.0, 0.10, True),
                grime=(0.18, 0.4, 1.6))
    # 角波の縞は x + y に沿う: +y の面では x、+x の面では y に沿って並ぶ（1 つの材質で 2 つの面と妻に効く）
    stripe(wall, P, "xy", SIDING, 0.10)
    conc = bmat("h_conc", (0.30, 0.29, 0.27), P, rough=0.95, noise=(6, 0.1), bump=(60, 0.3))
    roofm = bmat("h_roof", (0.26, 0.26, 0.25), P, rough=0.5, spec=0.4, noise=(0.9, 0.06))
    trim = bmat("h_trim", (0.52, 0.53, 0.52), P, rough=0.5, spec=0.4)
    gut = bmat("h_gutter", (0.40, 0.41, 0.40), P, rough=0.5, spec=0.4)
    slat = bmat("h_shutter", (0.72, 0.65, 0.41), P, rough=0.5, spec=0.4, noise=(2.5, 0.04), grime=(0.12, 0.2, 1.2))
    rail = bmat("h_rail", (0.30, 0.31, 0.31), P, rough=0.5, metal=0.3)
    dark = mat("h_dark", (0.02, 0.02, 0.022), rough=0.7)
    sash = bmat("h_sash", (0.36, 0.38, 0.38), P, rough=0.45, metal=0.4)
    g_lo = bmat("h_glass_lo", (0.05, 0.075, 0.10), P, rough=0.08, spec=0.5)
    g_hi = bmat("h_glass_hi", (0.16, 0.21, 0.27), P, rough=0.08, spec=0.5)
    leaf = bmat("h_door", (0.42, 0.43, 0.41), P, rough=0.45, metal=0.2, noise=(8, 0.05))
    canm = bmat("h_canopy", (0.45, 0.46, 0.45), P, rough=0.5, spec=0.4, noise=(1.5, 0.05))

    # 基礎・壁・妻
    box("plinth", x0 - 0.04, x1 + 0.04, y0 - 0.04, y1 + 0.04, 0, 0.4, conc, parent=P)
    box("wall", x0, x1, y0, y1, 0.35, H, wall, parent=P)
    gable("gable", "y", y0, y1, x0, x1, H, zr, wall, P)

    # 屋根: 下地の板と波板（棟は y の向き。斜面は ±x へ下る）
    for nm, bE in (("A", x0 - EAVE), ("B", x1 + EAVE)):
        plate("roofbase" + nm, "y", y0 - OV, y1 + OV, bE, ze, xm, zr, -0.12, 0.02, roofm, P)
        roof_sheet("roof" + nm, "y", y0 - OV, y1 + OV, bE, ze, xm, zr, 0.03, RIB, RIB_AMP, roofm, P, over=0.04)
    add_roof_detail(P, x0, x1, y0, y1, xm, ze, zr)
    box("ridge", xm - 0.3, xm + 0.3, y0 - OV, y1 + OV, zr - 0.06, zr + 0.16, trim, bevel=0.04, parent=P)
    for ye in (y0 - OV - 0.03, y1 + OV - 0.05):
        for bE in (x0 - EAVE, x1 + EAVE):
            plate("verge", "y", ye, ye + 0.08, bE, ze, xm, zr, -0.26, 0.16, trim, P)
    for sgn, xe in ((-1, x0 - EAVE), (1, x1 + EAVE)):
        box("fascia", min(xe, xe - 0.05 * sgn), max(xe, xe - 0.05 * sgn), y0 - OV, y1 + OV, ze - 0.18, ze + 0.02, trim, parent=P)
        gutter("y", y0 - OV, y1 + OV, xe + 0.1 * sgn, ze - 0.14, gut, P)
    for yd in (y0 + 0.3, y1 - 0.3):
        downpipe(P, "+x", x1, yd, 0.35, ze - 0.3, gut, EAVE + 0.1)

    # 妻の表（+y）: 巻き上げ戸 3 つ（3.2×4.2m）・通用口・荷捌きの庇（x -9〜9m、1.8m 出、下端 5.0m）・妻の換気口
    for xd in DOORS:
        roller_shutter(P, "+y", y1, xd, 3.2, 4.2, slat, rail, trim, dark, period=SLAT, amp=0.05)
    before, da = set(P.children), (DOORS[0] + DOORS[1]) / 2
    steel_door(P, "+y", y1, da, 0.9, 2.1, sash, leaf, g_hi, step=conc)
    light_inside(P, before, "+y", da - 0.6, da + 0.6, 1.0, 2.1, {g_hi: "entrance"})   # 戸の小窓（2×3px）は全部。踏み段は細いので光らせない
    cx0, cx1, cd, cz = CANOPY
    wbox(P, "+y", y1, cx0, cx1, 0.0, cd, cz, cz + 0.22, canm, name="canopy")
    wbox(P, "+y", y1, cx0, cx1, cd - 0.06, cd, cz - 0.1, cz, canm, name="canopylip")
    # 妻の換気口: 枠＋暗い面＋上の水切り（羽根を 0.12m で描くと 1px 未満で市松の塊になったので、面 1 枚にした）
    wbox(P, "+y", y1, -0.85, 0.85, -0.02, 0.1, 8.3, 9.1, sash, name="louvframe")
    wbox(P, "+y", y1, -0.72, 0.72, -0.02, 0.12, 8.42, 8.98, dark, name="louv")
    wbox(P, "+y", y1, -0.95, 0.95, 0.0, 0.3, 9.1, 9.2, trim, name="louvhood")

    # 軒の側（+x）: 高窓の帯（y -4.36〜4.36m、z 5.6〜7.0m）に窓 4 つ
    # 1 本の帯の窓を 8 つに割る（窓を 4 つ並べると、隣の水切りが同じ面で重なる）
    band = D - 2 * 0.1 * 26.4
    before, gw = set(P.children), band - 0.24
    steel_window(P, "+x", x1, 0.0, 5.6, gw, 1.4, 8, 1, sash, g_lo, g_hi, trim)
    # warm にしない: 本体の縮小は front の右端の列を落とすことがあり、強い灯りだと打ち消した紫の下の色が出る（#962）
    light_inside(P, before, "+x", gw / 4 + 0.05, gw / 2 - LIT_IN_A, 5.6 + LIT_IN_Z, 7.0 - LIT_IN_TOP, {g_lo: "warm_dim", g_hi: "warm_dim", sash: "floor"})
    wins = [-band / 2 + band / 4 * (i + 0.5) for i in range(4)]

    # 窓の下の錆の垂れ（縦の面だけ）と、戸の脇の汚れ
    rust = decal_mat("h_rust", (0.25, 0.16, 0.09), 0.30, 0.0, streaky=0.6)
    for a in wins:
        wbox(P, "+x", x1, a - 0.8, a + 0.8, 0.006, 0.012, 4.0, 5.4, rust, name="stain")
    soil = decal_mat("h_soil", (0.12, 0.13, 0.12), 0.0, 0.35, streaky=0.3)
    for xd in DOORS:
        for s in (-1, 1):
            a = xd + s * (1.6 + 0.16 + 0.35)
            wbox(P, "+y", y1, a - 0.3, a + 0.3, 0.006, 0.012, 0.4, 1.4, soil, name="soil")

    if n:
        back(P, x0, y0, ze, variant == "winter", dict(conc=conc, trim=trim, gut=gut, slat=slat, dark=dark, sash=sash, g_lo=g_lo, g_hi=g_hi, rust=rust))

    if variant == "winter":
        add_snow(P, x0, x1, y0, y1, xm, ze, zr)
    return turns.turn(P, n)


# ---------- 配置 1〜3 の裏（-y）と左の横（-x） ----------
def back(P, x0, y0, ze, winter, m):
    """倉庫の裏: 荷受けの台とコンテナ、横に非常階段"""
    accent = bmat("h_accent", (0.50, 0.15, 0.045), P, rough=0.6, noise=(3, 0.08))
    k = BackKit(P, x0, y0, accent, m["dark"], m["conc"], winter)
    k.shut = m["slat"]                                  # 表の巻き上げ戸と同じ色
    k.groove = bmat("h_groove", (0.44, 0.39, 0.24), P, rough=0.6)
    put = k.put

    def windows(side, a, z, w, h, nx, lit=None):
        before = set(P.children)
        steel_window(P, side, k.face[side], a, z, w, h, nx, 1, m["sash"], m["g_lo"], m["g_hi"], m["trim"])
        if lit:
            light_window(P, before, side, a, z, w, h, "open", {m["g_lo"]: lit, m["g_hi"]: lit, m["sash"]: "floor"})
        wbox(P, side, k.face[side], a - w / 2, a + w / 2, 0.006, 0.012, z - 1.0, z - 0.2, m["rust"], name="stain")

    # 裏: 荷受けの台・巻き上げ戸・通用口・窓・妻の換気口
    k.bay(((-7.0, 0.0), (-2.7, 1.9)), 3.1, 1.1, 4.3, -9.1, -0.6, 1.6, 4.75)
    for j in range(3):                                  # 台へ上る段
        put("-y", -0.6 + 0.35 * j, -0.25 + 0.35 * j, 0.0, 1.3, 0.0, 0.84 - 0.27 * j, m["conc"], "dockstep")
    k.service("-y", 1.9)
    windows("-y", -4.85, 5.8, 6.6, 1.3, 6, "warm_dim")
    for a, lit in ((3.4, "warm"), (6.2, "warm"), (9.0, None)):
        windows("-y", a, 5.0, 1.7, 1.5, 2, lit)
    put("-y", -0.85, 0.85, -0.02, 0.1, 8.3, 9.1, m["sash"], "louvframe")
    put("-y", -0.72, 0.72, -0.02, 0.12, 8.42, 8.98, m["dark"], "louv")
    put("-y", -0.95, 0.95, 0.0, 0.3, 9.1, 9.2, m["trim"], "louvhood")
    # 裏: コンテナ（角の柱・縦の畝・戸の棒）
    ca, cb, cd0, cd1, ch = 4.6, 10.7, 2.3, 4.7, 2.75
    put("-y", ca, cb, cd0, cd1, 0.15, ch, k.crates[2], "container", white=True)
    rib = bmat("h_rib", (0.085, 0.23, 0.42), P, rough=0.6)
    for j in range(8):
        a = ca + 0.55 + 0.69 * j
        put("-y", a - 0.14, a + 0.14, cd1 - 0.02, cd1 + 0.07, 0.4, ch - 0.25, rib, "contrib")
    for a in (ca, cb - 0.2):
        for d in (cd0, cd1 - 0.12):
            put("-y", a - 0.03, a + 0.23, d - 0.03, d + 0.18, 0.0, ch + 0.03, rib, "contpost")
    for z in (0.15, ch - 0.2):
        put("-y", ca, cb, cd1 - 0.02, cd1 + 0.1, z, z + 0.2, rib, "contrail")
        put("-y", ca - 0.06, ca, cd0, cd1, z, z + 0.2, rib, "contrail")
    for d in (cd0 + 0.6, cd0 + 1.2, cd0 + 1.8):
        put("-y", ca - 0.09, ca, d - 0.08, d + 0.08, 0.35, ch - 0.2, k.frame if d != cd0 + 1.2 else m["dark"], "contbar")

    # 左の横: 非常階段・通用口・窓・自動販売機・縦樋
    k.stairs(-6.2, 0.0, [2.65, 5.3])
    k.service("-x", 1.6)
    windows("-x", 3.7, 1.5, 1.5, 1.4, 2, "warm")
    k.vending("-x", 4.75, (accent, k.crates[2]))
    windows("-x", 3.75, 5.6, 5.2, 1.4, 5, "warm_dim")
    windows("-x", -3.95, 5.6, 2.2, 1.4, 2)
    for a in (y0 + 0.3, 0.55):
        put("-x", a - 0.12, a + 0.12, 0.03, 0.27, 0.35, ze - 0.2, m["gut"], "dsp")


def add_roof_detail(P, x0, x1, y0, y1, xm, ze, zr):
    """屋根の 2 枚の斜面に、継ぎ目・採光板・汚れを載せる。波板の山（0.11m）のすぐ上に置き、冬は雪の板（0.24m まで）に隠れる"""
    seam = bmat("h_seam", (0.215, 0.218, 0.214), P, rough=0.6, noise=(2.0, 0.10))
    lap = bmat("h_lap", (0.225, 0.225, 0.218), P, rough=0.6, noise=(1.2, 0.18))
    sky = bmat("h_skylight", (0.40, 0.45, 0.45), P, rough=0.35, spec=0.5, noise=(1.0, 0.08))
    drip = decal_mat("h_drip", (0.12, 0.105, 0.085), 0.22, 0.0, streaky=0.5)
    ya, yb = y0 - OV, y1 + OV
    ln = math.hypot(W / 2 + EAVE, zr - ze)
    for nm, bE in (("A", x0 - EAVE), ("B", x1 + EAVE)):
        def strip(name, y, w, s0, s1, n, m):
            plate(name + nm, "y", y - w / 2, y + w / 2, bE, ze, xm, zr, n - 0.02, n, m, P, s0=s0, s1=s1)
        for i in range(1, 6):                                   # 縦の継ぎ目（棟から軒へ。約 2.4m ごと）
            strip("seam", ya + (yb - ya) * i / 6, 0.16, 0.0, ln - 0.35, 0.135, seam)
        for s in (ln * 0.34, ln * 0.67):                        # 横の重ね継ぎ
            strip("lap", (ya + yb) / 2, yb - ya, s - 0.14, s + 0.14, 0.145, lap)
        for i in (0.5, 2.5, 4.5):                               # 採光板（2 枚の継ぎ目の間）
            strip("sky", ya + (yb - ya) * (i + 0.5) / 6, 1.2, ln * 0.67 + 0.25, ln - 0.9, 0.130, sky)
        for y, w, s0 in ((-5.2, 1.3, 0.30), (-1.4, 1.7, 0.12), (1.9, 1.1, 0.42), (5.6, 1.5, 0.20)):   # 棟からの汚れ
            strip("drip", y, w, ln * s0, ln - 0.3, 0.142, drip)


def add_snow(P, x0, x1, y0, y1, xm, ze, zr):
    """屋根の雪（町工場と同じ作り）。波の山の上に雪の板と浅い波、軒先の垂れ。荷捌きの庇の上にも薄く"""
    from common import cyl
    snow = snow_mat(P)
    ys0, ys1 = y0 - OV + 0.02, y1 + OV - 0.02
    for nm, bE in (("A", x0 - EAVE), ("B", x1 + EAVE)):
        plate("snow" + nm, "y", ys0, ys1, bE, ze, xm, zr, 0.10, 0.24, snow, P, s0=-0.08)
        roof_sheet("snowW" + nm, "y", ys0, ys1, bE, ze, xm, zr, 0.245, RIB, 0.03, snow, P, over=0.08)
        sgn = -1 if nm == "A" else 1
        cyl("snowEave", bE + 0.02 * sgn, 0, ze + 0.06, 0.11, ys1 - ys0, "y", snow, verts=16, parent=P)
    # 棟の塊は置かない（勾配が浅く、塊の日陰の側面が棟に灰の線として出た）。2 枚の雪の板が棟で交わる
    cx0, cx1, cd, cz = CANOPY
    snow_cap("snowCanopy", P, cx0, cx1, y1 + 0.02, y1 + cd, cz + 0.22, 0.14, snow, inset=0.04)
