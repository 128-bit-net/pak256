"""町工場（pak256_workshop）の Blender モデル。MIT License。

tools/blender/run.py が読む（docs/blender-art.md の「モデルの決まり」）。変種は summer（夏）・winter（冬。屋根に雪）と、向きの番号を付けた
summer_<n>・winter_<n>（n = 0〜7。回し方は turns.py。#1120）。敷地は番号 0 が ground.py、ほかは site_workshop.py。
- 大きさと位置は Blender にする前の PIL の絵（当時の draw_buildings.py の draw_workshop）と同じ: 平屋、幅 13m（x）× 奥行き 10m（y）、壁 4.5m、棟まで 1.6m（棟高 6.1m）。
  中心は原点。切妻の棟は x の向きで、妻は x の両端。画面の左の面（+y）が表（搬入口・通用口・明かり取りの窓）、右の面（+x）が妻（窓 3 つ・換気扇）。
- 屋根は波板（正弦の波を形で作る。波の筋は軒から棟へ、0.75m ごと = 256 で約 3.6px に誇張。実物は 76mm）。
  軒樋・縦樋・けらばの水切り・棟の包みは戸建て（house_small.py）の作りを写した。
- 夜の灯り（tools/lights.py）は、通用口の小窓と、手前の角の事務所（明かり取りの右の 3 つと、妻の手前の窓）だけ。
- 冬は、屋根の 2 枚の斜面・棟に雪を載せる。雪の上面にも浅い波を残し、波板の屋根と読ませる。壁・窓・戸は夏と同じ。
- 番号 1〜3 は、番号 0 の形に裏（-y）と裏の側の妻（-x）の部品を足して回す（back）。番号 0 の絵には足さない（画素を変えない）。
- 番号 4〜7 は、同じ切妻の棟を T 字に組んだ L 字の形（corner）。長い棟の表が +y の道、奥へ伸びる低い棟の搬入口が +x の道を向く。
"""
import types

import bpy

import turns
from common import box, cyl, mat
from parts import LIT_IN_A, LIT_IN_TOP, LIT_IN_Z, bmat, decal_mat, flat_shade_caps, light_inside, light_window, snow_mat, wbox
from parts_industrial import downpipe, gable, gutter, plate, roller_shutter, roof_sheet, steel_door, steel_window
from parts_roof_planes import beam

CELL = 256
ORIGIN_Y = 192
VARIANTS = turns.variants(("summer", "winter"))

W, D, H, RH = 13.0, 10.0, 4.5, 1.6     # 幅・奥行き・壁の高さ・棟の高さ（壁の上から）
OV, EAVE = 0.25, 0.35                  # 妻の側の屋根の出・軒の出
RIB, RIB_AMP = 0.75, 0.08              # 波板の波の間隔・高さ（m）。間隔は 256 で約 3.6px
SLAT = 0.55                            # 巻き上げ戸のスラットの間隔（m。256 で約 3.3px。0.36m（約 2px）は戸の面で市松になった）

# 差し掛け（裏の壁に付けた、柱と波板の屋根だけの材料置き場。番号 1〜3）。番号 0 で建物の陰に隠れる大きさ（x − y が角の 11.5m を越えない）
SX0, SX1, SD, SZ0, SZ1 = 0.1, 3.6, 2.2, 2.75, 3.5

# 角の形（番号 4 の向き）: 長い棟 A（棟は x の向き）と、裏の壁から奥へ伸びる棟 B（棟は y の向き。A より 0.18m 低く、谷で A の屋根に入る）
AX0, AX1, AY0, AY1 = -8.5, 5.5, -3.5, 5.5
BX0, BX1, BY0 = -2.9, 5.1, -10.0
ASH, BSH = -5.0, -6.3                  # 搬入口の中心（A は x、B は y）


def build(variant):
    season, n = turns.split(variant)
    P = bpy.data.objects.new("workshop", None)
    bpy.context.scene.collection.objects.link(P)
    (corner if turns.is_corner(n) else straight)(P, season, n)
    return turns.turn(P, n)


def mats(P):
    """材質（角の形も同じ物を使う）"""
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
    return types.SimpleNamespace(wall=wall, conc=conc, roofm=roofm, trim=trim, gut=gut, shut=shut, rail=rail, dark=dark,
                                 sash=sash, g_lo=g_lo, g_hi=g_hi, leaf=leaf, sill=sill)


def straight(P, season, n):
    """番号 0〜3 の形（正面 +y）"""
    x0, x1, y0, y1 = -W / 2, W / 2, -D / 2, D / 2
    ym = 0.0
    drop = EAVE * RH / (D / 2)
    ze = H - drop                       # 軒先の高さ（斜面の線）
    zr = H + RH                         # 棟の高さ（斜面の線）

    m = mats(P)
    wall, conc, roofm, trim, gut, shut, rail = m.wall, m.conc, m.roofm, m.trim, m.gut, m.shut, m.rail
    dark, sash, g_lo, g_hi, leaf, sill = m.dark, m.sash, m.g_lo, m.g_hi, m.leaf, m.sill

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

    if n:
        back(P, m, x0, y0, season == "winter")
    if season == "winter":
        add_snow(P, x0, x1, y0, y1, ym, ze, zr)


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


# ---------- 裏の部品（番号 1〜3 と、角の形） ----------
def window(P, m, side, p, a, w=1.4, h=1.6, nx=2, ny=2, z=2.2, lit=False):
    """鋼の窓と、水切りの下の染み。灯りは warm_dim だけ（強い灯りにしない理由は straight の事務所の窓）"""
    before = set(P.children)
    steel_window(P, side, p, a, z, w, h, nx, ny, m.sash, m.g_lo, m.g_hi, m.sill)
    if lit:
        light_window(P, before, side, a, z, w, h, "open", {m.g_lo: "warm_dim", m.g_hi: "warm_dim", m.sash: "floor"})
    hw = min(w / 2, 0.8)
    for c in ((a,) if w < 2 else (a - w / 3, a, a + w / 3)):
        stain(P, side, p, c, hw * (1 if w < 2 else 0.8), z)


def stain(P, side, p, a, hw, z):
    mt = decal_mat("w_stain", (0.30, 0.27, 0.22), 0.40, 0.0, streaky=0.55)
    wbox(P, side, p, a - hw, a + hw, 0.006, 0.012, max(0.4, z - 1.1), z - 0.2, mt, name="stain")


def door(P, m, side, p, a):
    """通用口（小窓が灯る）"""
    before = set(P.children)
    steel_door(P, side, p, a, 0.85, 2.1, m.sash, m.leaf, m.g_hi, hood=m.trim, step=m.conc)
    light_inside(P, before, side, a - 0.6, a + 0.6, 1.0, 2.1, {m.g_hi: "entrance"})


def gable_fan(P, m, side, p, a, dz=0.0):
    """妻の三角の換気扇（番号 0 の +x の妻と同じ物）"""
    wbox(P, side, p, a - 0.4, a + 0.4, -0.02, 0.1, 4.62 + dz, 5.32 + dz, m.sash, name="fanframe")
    wbox(P, side, p, a - 0.3, a + 0.3, -0.02, 0.12, 4.7 + dz, 5.22 + dz, m.dark, name="fan")
    wbox(P, side, p, a - 0.45, a + 0.45, 0.0, 0.42, 5.32 + dz, 5.42 + dz, m.trim, name="fanhood")


def drums(P, spots):
    """ドラム缶（番号 0 と同じ大きさと色）"""
    for x, y, c in spots:
        cyl("drum", x, y, 0.44, 0.29, 0.88, "z", bmat(f"w_drum{c[0]}", c, P, rough=0.5, spec=0.4, noise=(6, 0.06)), verts=16, parent=P)


BLUE, RED = (0.04, 0.09, 0.22), (0.20, 0.06, 0.035)


def bottles(P, m, side, p, a):
    """溶接のガスのボンベ 3 本と、壁の受けの棒"""
    green, grey = bmat("w_gas0", (0.05, 0.13, 0.08), P, rough=0.45), bmat("w_gas1", (0.30, 0.31, 0.31), P, rough=0.45)
    for i, mt in enumerate((grey, green, grey)):
        c, d = a + 0.42 * (i - 1), 0.3
        x, y = {"+y": (c, p + d), "-y": (c, p - d), "+x": (p + d, c), "-x": (p - d, c)}[side]
        flat_shade_caps([cyl("gas", x, y, 0.80, 0.18, 1.6, "z", mt, verts=14, parent=P)])
        cyl("gascap", x, y, 1.68, 0.09, 0.2, "z", m.sash, verts=10, parent=P)
    wbox(P, side, p, a - 0.72, a + 0.72, 0.48, 0.54, 1.05, 1.17, m.rail, name="gasbar")


def meter_box(P, m, side, p, a):
    """配電の箱と、軒へ上がる管"""
    wbox(P, side, p, a - 0.36, a + 0.36, 0.0, 0.28, 1.15, 2.15, m.trim, name="mbox")
    wbox(P, side, p, a - 0.06, a + 0.06, 0.02, 0.16, 2.15, 4.1, m.gut, name="mpipe")


def lean_to(P, m, y0, winter):
    """差し掛け: 細い柱 3 本・桁・波板の片流れの屋根。下に鋼材の束"""
    ye, w = y0 - SD, SX1 - SX0
    post = m.rail
    for x in (SX0 + 0.1, (SX0 + SX1) / 2, SX1 - 0.1):
        box("lpost", x - 0.08, x + 0.08, ye + 0.17, ye + 0.33, 0.05, SZ0 - 0.02, post, parent=P)
    box("lbeam", SX0, SX1, ye + 0.15, ye + 0.35, SZ0 - 0.2, SZ0 - 0.03, post, parent=P)
    a0, a1 = SX0 - 0.15, SX1 + 0.15
    plate("lbase", "x", a0, a1, ye, SZ0, y0, SZ1, -0.06, 0.02, m.roofm, P)
    roof_sheet("lroof", "x", a0, a1, ye, SZ0, y0, SZ1, 0.03, RIB, RIB_AMP, m.roofm, P, over=0.04)
    box("lfascia", a0, a1, ye - 0.05, ye, SZ0 - 0.16, SZ0 + 0.03, m.trim, parent=P)
    for x in (a0 - 0.05, a1 - 0.03):
        plate("lverge", "x", x, x + 0.08, ye, SZ0, y0, SZ1, -0.16, 0.15, m.trim, P)
    box("lflash", a0, a1, y0 - 0.12, y0 + 0.02, SZ1 + 0.02, SZ1 + 0.2, m.trim, parent=P)
    # 鋼材: 枕木 2 本の上に太い管 5 本（細いと 1〜2px の点の並びに見えた）
    pipe, rust = bmat("w_pipe", (0.20, 0.235, 0.265), P, rough=0.6, spec=0.3), bmat("w_bar", (0.27, 0.125, 0.06), P, rough=0.75, spec=0.2, noise=(3, 0.12))
    for x in (SX0 + 0.75, SX1 - 0.75):
        box("bolster", x - 0.1, x + 0.1, ye + 0.45, y0 - 0.25, 0.05, 0.22, post, parent=P)
    for d, z, mt in ((0.0, 0.46, pipe), (0.5, 0.46, pipe), (1.0, 0.46, rust), (0.25, 0.89, pipe), (0.75, 0.89, rust)):
        cyl("steel", (SX0 + SX1) / 2, ye + 0.68 + d, z, 0.24, w - 0.7, "x", mt, verts=16, parent=P)
    if winter:
        snow = snow_mat(P)
        plate("lsnow", "x", a0 + 0.02, a1 - 0.02, ye, SZ0, y0, SZ1, 0.10, 0.22, snow, P, s0=-0.06)
        roof_sheet("lsnowW", "x", a0 + 0.02, a1 - 0.02, ye, SZ0, y0, SZ1, 0.225, RIB, 0.03, snow, P, over=0.06)
        cyl("lsnowE", (a0 + a1) / 2, ye - 0.02, SZ0 + 0.06, 0.09, a1 - a0 - 0.04, "x", snow, verts=16, parent=P)


def back(P, m, x0, y0, winter):
    """番号 1〜3 で見える裏: -y に帯の窓・通用口・差し掛け・窓、-x の妻に窓 2 つ・通用口・換気扇・ボンベ・配電の箱"""
    before = set(P.children)
    c, w = -4.0, 4.0
    steel_window(P, "-y", y0, c, 2.2, w, 1.0, 6, 1, m.sash, m.g_lo, m.g_hi, m.sill)
    light_inside(P, before, "-y", c - w / 2 + LIT_IN_A, c + 0.62, 2.2 + LIT_IN_Z, 3.2 - LIT_IN_TOP,
                 {m.g_lo: "warm_dim", m.g_hi: "warm_dim", m.sash: "floor"})
    for d in (-1.35, 0.0, 1.35):
        stain(P, "-y", y0, c + d, 0.65, 2.2)
    door(P, m, "-y", y0, -0.95)
    lean_to(P, m, y0, winter)
    window(P, m, "-y", y0, 5.0, lit=True)
    for xd in (x0 + 0.25, -x0 - 0.25):
        downpipe(P, "-y", y0, xd, 0.25, H - EAVE * RH / (D / 2) - 0.3, m.gut, EAVE + 0.1)
    for a, lit in ((-D / 3, True), (D / 3, False)):
        window(P, m, "-x", x0, a, lit=lit)
    door(P, m, "-x", x0, 0.75)
    gable_fan(P, m, "-x", x0, 0.0)
    meter_box(P, m, "-x", x0, -0.75)
    bottles(P, m, "-x", x0, -1.95)


# ---------- 角の形（番号 4〜7） ----------
def corner(P, season, n):
    """番号 4 の向き（+y と +x が道）で作る"""
    m = mats(P)
    k = RH / ((AY1 - AY0) / 2)                       # 屋根の勾配（2 つの棟で同じにして、谷を 45° にする）
    ya, xb = (AY0 + AY1) / 2, (BX0 + BX1) / 2        # 棟の位置
    zr, zb = H + RH, H + k * (BX1 - BX0) / 2
    ze = H - k * EAVE
    yv = ya - (zr - zb) / k                          # B の棟が A の裏の斜面に当たる所
    yj = AY0 - EAVE                                  # A の裏の軒の線
    for nm, r in (("A", (AX0, AX1, AY0, AY1)), ("B", (BX0, BX1, BY0, AY0 + 0.3))):
        g = 0.04 if nm == "A" else 0.035
        box("plinth" + nm, r[0] - g, r[1] + g, r[2] - g, r[3] + (g if nm == "A" else 0), 0, 0.3 if nm == "A" else 0.295, m.conc, parent=P)
        box("wall" + nm, *r, 0.25, H if nm == "A" else H - 0.005, m.wall, parent=P)
    gable("gableA", "x", AX0, AX1, AY0, AY1, H, zr, m.wall, P)
    gable("gableB", "y", BY0, AY0, BX0, BX1, H, zb, m.wall, P)

    # 屋根。B の板は A の斜面の中まで伸ばし、見える境が谷になる
    def roof(axis, a0, a1, b0, b1, z1, nm):
        bm = (b0 + b1) / 2
        for bE in (b0 - EAVE, b1 + EAVE):
            plate("roofbase" + nm, axis, a0, a1, bE, ze, bm, z1, -0.12, 0.02, m.roofm, P)
            roof_sheet("roof" + nm, axis, a0, a1, bE, ze, bm, z1, 0.03, RIB, RIB_AMP, m.roofm, P, over=0.04)
    roof("x", AX0 - OV, AX1 + OV, AY0, AY1, zr, "A")
    roof("y", BY0 - OV, yv, BX0, BX1, zb, "B")
    box("ridge", AX0 - OV, AX1 + OV, ya - 0.28, ya + 0.28, zr - 0.06, zr + 0.16, m.trim, bevel=0.04, parent=P)
    box("ridgeB", xb - 0.28, xb + 0.28, BY0 - OV, yv + 0.1, zb - 0.06, zb + 0.16, m.trim, bevel=0.04, parent=P)
    for xe in (AX0 - OV - 0.03, AX1 + OV - 0.05):
        for bE in (AY0 - EAVE, AY1 + EAVE):
            plate("verge", "x", xe, xe + 0.08, bE, ze, ya, zr, -0.26, 0.16, m.trim, P)
    for bE in (BX0 - EAVE, BX1 + EAVE):
        plate("verge", "y", BY0 - OV - 0.03, BY0 - OV + 0.05, bE, ze, xb, zb, -0.26, 0.16, m.trim, P)
    for x in (BX0 - EAVE, BX1 + EAVE):               # 谷の板
        beam("valley", (x, yj, ze), (xb, yv, zb), 0.34, 0.08, m.trim, P, 0.10)
    # 軒の鼻先と樋: A の表、A の裏（B の手前まで）、B の両側
    e = AY1 + EAVE
    box("fascia", AX0 - OV, AX1 + OV, e - 0.05, e, ze - 0.18, ze + 0.02, m.trim, parent=P)
    gutter("x", AX0 - OV, AX1 + OV, e + 0.1, ze - 0.14, m.gut, P)
    bw = BX0 - EAVE
    box("fascia", AX0 - OV, bw, yj, yj + 0.05, ze - 0.18, ze + 0.02, m.trim, parent=P)
    box("fascia", AX1, AX1 + OV, yj, yj + 0.05, ze - 0.18, ze + 0.02, m.trim, parent=P)
    gutter("x", AX0 - OV, bw - 0.1, yj - 0.1, ze - 0.14, m.gut, P)
    for x, s in ((bw, -1), (BX1 + EAVE, 1)):
        box("fascia", min(x, x - 0.05 * s), max(x, x - 0.05 * s), BY0 - OV, yj, ze - 0.18, ze + 0.02, m.trim, parent=P)
        gutter("y", BY0 - OV, yj, x + 0.1 * s, ze - 0.14, m.gut, P)
    for side, p, a in (("+y", AY1, AX0 + 0.25), ("+y", AY1, AX1 - 0.25), ("-y", AY0, AX0 + 0.25),
                       ("+x", BX1, BY0 + 0.25), ("-x", BX0, BY0 + 0.25)):
        downpipe(P, side, p, a, 0.25, ze - 0.3, m.gut, EAVE + 0.1)

    # A の表（+y）: 番号 0 と同じ並び（搬入口・通用口・事務所の帯の窓。右の 3 つが灯る）
    roller_shutter(P, "+y", AY1, ASH, 3.7, 3.6, m.shut, m.rail, m.rail, m.dark, period=SLAT, amp=0.05)
    door(P, m, "+y", AY1, -1.9)
    c, w = 2.15, 4.3
    before = set(P.children)
    steel_window(P, "+y", AY1, c, 2.2, w, 1.0, 6, 1, m.sash, m.g_lo, m.g_hi, m.sill)
    lights = {m.g_lo: "warm_dim", m.g_hi: "warm_dim", m.sash: "floor"}
    light_inside(P, before, "+y", c + 0.05, c + w / 2 - LIT_IN_A, 2.2 + LIT_IN_Z, 3.2 - LIT_IN_TOP, lights)
    for d in (-1.45, 0.0, 1.45):
        stain(P, "+y", AY1, c + d, 0.7, 2.2)
    # A の +x の妻: 窓 3 つ（両端が灯る）と換気扇
    for a in (-1.9, 1.0, 3.9):
        window(P, m, "+x", AX1, a, lit=a != 1.0)
    gable_fan(P, m, "+x", AX1, ya)
    drums(P, ((AX1 + 0.5, 2.15, BLUE), (AX1 + 0.5, 2.8, RED)))
    # B の +x: 2 つめの搬入口と、奥の窓
    roller_shutter(P, "+x", BX1, BSH, 3.4, 3.6, m.shut, m.rail, m.rail, m.dark, period=SLAT, amp=0.05)
    window(P, m, "+x", BX1, -9.0, w=1.1, nx=2, lit=True)
    # B の -y の妻: 窓 3 つ（番号 7 の手前が灯る）と換気扇
    for a in (-1.4, 1.1, 3.6):
        window(P, m, "-y", BY0, a, lit=a > 3)
    gable_fan(P, m, "-y", BY0, xb, -0.12)
    # B の -x（中庭の側）: 帯の窓。A の裏（中庭の側）: 窓と通用口
    before = set(P.children)
    c, w = -7.3, 3.6
    steel_window(P, "-x", BX0, c, 2.2, w, 1.0, 5, 1, m.sash, m.g_lo, m.g_hi, m.sill)
    light_inside(P, before, "-x", c - w / 2 + LIT_IN_A, c + 0.31, 2.2 + LIT_IN_Z, 3.2 - LIT_IN_TOP, lights)
    for d in (-1.1, 0.0, 1.1):
        stain(P, "-x", BX0, c + d, 0.55, 2.2)
    window(P, m, "-y", AY0, -6.8, lit=True)
    door(P, m, "-y", AY0, -4.6)
    # A の -x の妻: 番号 1〜3 と同じ並び
    for a in (-2.0, 4.0):
        window(P, m, "-x", AX0, a, lit=True)
    door(P, m, "-x", AX0, 1.75)
    gable_fan(P, m, "-x", AX0, ya)
    meter_box(P, m, "-x", AX0, 0.25)
    bottles(P, m, "-x", AX0, -0.75)

    if season == "winter":
        corner_snow(P, ya, xb, ze, zr, zb, yv)


def corner_snow(P, ya, xb, ze, zr, zb, yv):
    """2 つの棟の雪（作りは add_snow と同じ）。谷は雪でつながる"""
    snow = snow_mat(P)
    yj = AY0 - EAVE
    for axis, a0, a1, b0, b1, z1 in (("x", AX0 - OV + 0.02, AX1 + OV - 0.02, AY0, AY1, zr), ("y", BY0 - OV + 0.02, yv, BX0, BX1, zb)):
        bm = (b0 + b1) / 2
        for bE in (b0 - EAVE, b1 + EAVE):
            plate("snow", axis, a0, a1, bE, ze, bm, z1, 0.10, 0.24, snow, P, s0=-0.08)
            roof_sheet("snowW", axis, a0, a1, bE, ze, bm, z1, 0.245, RIB, 0.03, snow, P, over=0.08)
    ends = ((AX0 - OV + 0.02, AX1 + OV - 0.02, AY1 + EAVE + 0.02), (AX0 - OV + 0.02, BX0 - EAVE, yj - 0.02))
    for a0, a1, y in ends:
        cyl("snowEave", (a0 + a1) / 2, y, ze + 0.06, 0.11, a1 - a0, "x", snow, verts=16, parent=P)
    for x in (BX0 - EAVE - 0.02, BX1 + EAVE + 0.02):
        cyl("snowEave", x, (BY0 - OV + yj) / 2, ze + 0.06, 0.11, yj - BY0 + OV - 0.04, "y", snow, verts=16, parent=P)
    box("snowRidge", AX0 - OV + 0.02, AX1 + OV - 0.02, ya - 0.36, ya + 0.36, zr - 0.05, zr + 0.36, snow, bevel=0.14, parent=P, seg=3)
    box("snowRidgeB", xb - 0.36, xb + 0.36, BY0 - OV + 0.02, yv + 0.2, zb - 0.05, zb + 0.36, snow, bevel=0.14, parent=P, seg=3)
