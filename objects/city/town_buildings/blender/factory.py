"""工場（pak256_factory）の Blender モデル。MIT License。

tools/blender/run.py が読む（docs/blender-art.md の「モデルの決まり」）。変種は summer（夏）と winter（冬。屋根に雪）。
- 大きさと位置は Blender にする前の PIL の絵（当時の draw_buildings.py の draw_factory）と同じ: 幅 22m（x）× 奥行き 16m（y）、壁 9m、中心は原点。
  のこぎり屋根は 4 連（5.5m ずつ）。斜面は x の向きに 9m → 11m へ上がり、垂直の明かり取りのガラスは x = −5.5・0・5.5・11 で
  +x（画面の右下）を向く（今の絵の向き）。棟は y の向きで、+y の端（画面の左の面）に直角三角形の妻が 4 つ並ぶ。
- 壁は煉瓦（色のむらと、付け柱・帯・笠石の形で出す。目地は 256 で 0.4px なので描かない）。煙突は先細りの円柱（煉瓦。
  上に笠と暗い口、上ほど煤で暗い）で 19m。中心は今の絵と同じ (−5.28, −4.75)。
- +y の面（画面の左）に搬入口（巻き上げ戸 3.7×4.4m）・通用口・鋼製の窓 4 つ（今の位置）と、その上の高窓。
  +x の面（画面の右）に鋼製の窓 4 つと高窓。屋根の斜面に換気筒 3 つ。
- 夜の灯り（tools/lights.py）は、通用口の小窓と、その脇の事務所の窓（LIT）だけ。屋根の明かり取りと高窓は消えている。
- 冬は、屋根の斜面に雪の板と浅い波（町工場と同じ作り）。垂直のガラス面には載せない。煙突の笠・換気筒の笠に薄く。
"""
import math

import bpy

import turns
from common import box, cyl, mat
from parts import bmat, decal_mat, light_inside, light_window, snow_mat, wbox
from parts_industrial import downpipe, plate, roller_shutter, roof_sheet, steel_door, steel_window
from parts_town_a import cone, sheet_span, tri_wall, ventilator

CELL = 256
ORIGIN_Y = 192
VARIANTS = turns.variants(("summer", "winter"))   # <季節>_<配置の番号>。使うのは 0〜3（render_buildings.py の FOUR）

W, D, H = 22.0, 16.0, 9.0              # 幅（x）・奥行き（y）・壁の高さ
NT, RISE = 4, 2.0                       # のこぎりの数・1 つの斜面の上がり（m）
OV = 0.1                                # 妻の側の屋根の出
RIB, RIB_AMP = 0.75, 0.08              # 屋根の波板（スレートの大波）の間隔・高さ。町工場と同じ
SLAT = 0.55                            # 巻き上げ戸のスラットの間隔
CHIM = (-5.28, -4.75, 1.25, 1.05)      # 煙突の中心 x・y・下の半径・上の半径（今の絵の 1.8m 角の幅 約 17px に合わせた）
CHIM_TOP = 19.0
# 前の PIL の絵の窓の割り: +y は x −4.66〜11 を 4 つ、+x は y −8〜8 を 4 つ
WIN_Y = [-4.664 + 15.664 / 4 * (i + 0.5) for i in range(4)]     # +y の面の窓の中心 x
WIN_X = [-6.0, -2.0, 2.0, 6.0]                                    # +x の面の窓の中心 y
DOOR = (-7.568, 3.7, 4.4)                                         # 搬入口の中心 x・幅・高さ
# 夜に点く窓 {(段, 窓): 灯り}（+y の面。17 のうち 3）: 通用口の脇の事務所（1 階の 2 つと、その上の 1 つ）
# 1 階は warm にしない: 本体の縮小は front の右端の列・下端の行を落とすことがあり、強い灯りだと打ち消した紫の下の色が出る（#962）
LIT = {(0, 0): "warm_dim", (0, 1): "warm_dim", (1, 0): "warm"}


def build(variant):
    variant, n = turns.split(variant)
    P = bpy.data.objects.new("factory", None)
    bpy.context.scene.collection.objects.link(P)
    x0, x1, y0, y1 = -W / 2, W / 2, -D / 2, D / 2
    step = W / NT

    # 材質。色は今の絵の壁 (176,108,86)・煙突 (150,82,64)・屋根 (99,101,104)・明かり取り (150,190,205) に寄せた
    brick = bmat("f_brick", (0.50, 0.175, 0.11), P, rough=0.92, spec=0.12, noise=(2.2, 0.07), bump=(90, 0.35),
                 noise2=(0.6, 0.05, 0.35, 0.65), streak=(1.4, 0.08, True), grime=(0.16, 0.3, 1.3))
    cbrick = bmat("f_chimney", (0.36, 0.10, 0.06), P, rough=0.92, spec=0.12, noise=(3.0, 0.08), bump=(90, 0.35),
                  zgrad=(16.0, 18.8, 1.0, 0.55))
    conc = bmat("f_conc", (0.30, 0.29, 0.27), P, rough=0.95, noise=(6, 0.1), bump=(60, 0.3))
    coping = bmat("f_coping", (0.42, 0.40, 0.36), P, rough=0.8, noise=(3, 0.06), streak=(1.2, 0.2, True))
    roofm = bmat("f_roof", (0.11, 0.115, 0.122), P, rough=0.6, spec=0.35, noise=(0.9, 0.08))
    trim = bmat("f_trim", (0.30, 0.31, 0.31), P, rough=0.5, spec=0.4)
    sash = bmat("f_sash", (0.17, 0.21, 0.20), P, rough=0.45, metal=0.4)
    g_lo = bmat("f_glass_lo", (0.05, 0.075, 0.10), P, rough=0.08, spec=0.5)
    g_hi = bmat("f_glass_hi", (0.16, 0.21, 0.27), P, rough=0.08, spec=0.5)
    # 明かり取りは網入りの型板ガラス（光を散らす。今の絵の明るい水色）
    g_sky = bmat("f_glass_sky", (0.30, 0.42, 0.48), P, rough=0.35, spec=0.4, noise=(4, 0.05))
    shut = bmat("f_shutter", (0.10, 0.115, 0.14), P, rough=0.45, spec=0.45, noise=(3, 0.05))
    rail = bmat("f_rail", (0.20, 0.21, 0.22), P, rough=0.5, metal=0.3)
    leaf = bmat("f_door", (0.12, 0.15, 0.15), P, rough=0.45, metal=0.3, noise=(8, 0.05))
    gut = bmat("f_gutter", (0.26, 0.26, 0.25), P, rough=0.5, spec=0.4)
    dark = mat("f_dark", (0.02, 0.02, 0.022), rough=0.7)

    # 基礎・壁・壁の上の帯（笠石）
    box("plinth", x0 - 0.04, x1 + 0.04, y0 - 0.04, y1 + 0.04, 0, 0.4, conc, parent=P)
    box("wall", x0, x1, y0, y1, 0.35, H, brick, parent=P)
    # 帯（煉瓦の持ち送りを、0.08m の出の帯で）: 窓と高窓の間。手前の角（x1, y1）は +y の帯を +x の帯の出まで伸ばして
    # 角を埋める（埋めないと、角の欠けが 1px の黒い点になった）
    wbox(P, "+y", y1, x0, x1 + 0.08, 0.0, 0.08, 4.75, 5.0, brick, name="band")
    wbox(P, "+x", x1, y0, y1, 0.0, 0.08, 4.75, 5.0, brick, name="band")

    # 付け柱（0.6m・出 0.14m）: 窓の間と角。+y は搬入口の右と通用口の所を避ける。手前の角も、+y の付け柱を
    # +x の付け柱の出まで伸ばして角を埋める
    pil_y = [(x0, x0 + 0.6), (-1.05, -0.45), (2.87, 3.47), (6.78, 7.38), (x1 - 0.6, x1 + 0.14)]
    pil_x = [(y0, y0 + 0.6), (-4.3, -3.7), (-0.3, 0.3), (3.7, 4.3), (y1 - 0.6, y1)]
    for side, p, lst in (("+y", y1, pil_y), ("+x", x1, pil_x)):
        for a0, a1 in lst:
            wbox(P, side, p, a0, a1, 0.0, 0.14, 0.4, H - 0.02, brick, name="pilaster")

    # のこぎり屋根: 斜面（下地の板＋大波の板）・垂直の明かり取り・棟の包み・谷の樋・+y と −y の妻（三角）と笠石
    for i in range(NT):
        a, b = x0 + step * i, x0 + step * (i + 1)
        plate(f"roofbase{i}", "y", y0 - OV, y1 + OV, a, H, b, H + RISE, -0.12, 0.02, roofm, P)
        roof_sheet(f"roof{i}", "y", y0 - OV, y1 + OV, a, H, b, H + RISE, 0.03, RIB, RIB_AMP, roofm, P, over=0.0)
        # 明かり取り: ガラスの裏の面（暗い枠の色）と、帯 1 本の窓を方立で割る（窓を並べると枠が重なる）
        box(f"glazeback{i}", b - 0.14, b - 0.04, y0 + 0.3, y1 - 0.3, H, H + RISE, sash, parent=P)
        steel_window(P, "+x", b, 0.0, H + 0.32, D - 0.6 - 0.24, RISE - 0.62, 12, 1, sash, g_sky, g_sky)
        box(f"ridge{i}", b - 0.4, b + 0.1, y0 - OV, y1 + OV, H + RISE - 0.04, H + RISE + 0.16, trim, parent=P)
        if i < NT - 1:
            # 谷の樋（次の斜面の下端）
            box(f"valley{i}", b + 0.1, b + 0.5, y0 - OV, y1 + OV, H - 0.02, H + 0.2, gut, parent=P)
        else:
            box("sill_last", x1 - 0.02, x1 + 0.12, y0, y1, H - 0.06, H + 0.2, coping, parent=P)
        # 妻の三角（+y・−y の端。0.3m 厚）と、斜面に沿った笠石
        tri_wall(f"gableA{i}", P, a, b - 0.14, H, H + RISE - 0.14 * RISE / step, y1 - 0.3, y1, brick)
        tri_wall(f"gableB{i}", P, a, b - 0.14, H, H + RISE - 0.14 * RISE / step, y0, y0 + 0.3, brick)
        for yv in ((y1 - 0.34, y1 + OV + 0.04), (y0 - OV - 0.04, y0 + 0.34)):
            plate(f"verge{i}", "y", yv[0], yv[1], a, H, b, H + RISE, -0.04, 0.2, coping, P)

    # 搬入口（+y）・通用口
    dx, dw, dh = DOOR
    roller_shutter(P, "+y", y1, dx, dw, dh, shut, rail, rail, dark, period=SLAT, amp=0.05)
    # 通用口は搬入口と窓の間（−4.4。−4.1 だと小庇が窓の枠に 0.05m 重なった）
    before = set(P.children)
    steel_door(P, "+y", y1, -4.4, 0.85, 2.1, sash, leaf, g_hi, hood=trim, step=conc)
    light_inside(P, before, "+y", -5.0, -3.8, 1.0, 2.1, {g_hi: "entrance"})   # 戸の小窓（2×3px）は全部。踏み段は細いので光らせない

    # 鋼製の窓（今の位置。2×2 に割る）と、その上の高窓（帯の上、2×2）
    wins = []
    for i, a in enumerate(WIN_Y):
        for row, (zb, h) in enumerate(((1.65, 1.6), (5.7, 1.9))):
            before = set(P.children)
            steel_window(P, "+y", y1, a, zb, 1.4, h, 2, 2, sash, g_lo, g_hi, coping)
            lit = LIT.get((row, i))
            if lit:
                light_window(P, before, "+y", a, zb, 1.4, h, "open", {g_lo: lit, g_hi: lit, sash: "floor"})   # 桟も弱く光らせる（消すと、十字の桟で点の並びに見えた）
        wins += [("+y", y1, a, 1.65), ("+y", y1, a, 5.7)]
    for a in WIN_X:
        steel_window(P, "+x", x1, a, 2.25, 1.4, 1.6, 2, 2, sash, g_lo, g_hi, coping)
        steel_window(P, "+x", x1, a, 5.7, 1.4, 1.9, 2, 2, sash, g_lo, g_hi, coping)
        wins += [("+x", x1, a, 2.25), ("+x", x1, a, 5.7)]
    # 搬入口の上の高窓
    steel_window(P, "+y", y1, dx, 5.7, 1.4, 1.9, 2, 2, sash, g_lo, g_hi, coping)
    wins.append(("+y", y1, dx, 5.7))

    # 縦樋: 谷の水を +y の妻から下ろす（x = −5.5 は搬入口の脇へ寄せる。x = 5.5 は窓に当たるので内樋とし、描かない）と、右の角
    # 上端は笠石・谷の樋の中まで伸ばす（樋の上と笠石の間に隙間があると、1px の黒い点になった）
    for xd in (-5.3, 0.0):
        downpipe(P, "+y", y1, xd, 0.4, H + 0.12, gut, 0.17)
    downpipe(P, "+x", x1, y1 - 0.75, 0.4, H + 0.12, gut, 0.17)

    # 窓の下の染み（水切りから下へ、縦の筋）。壁から 0.006〜0.012m 浮かせた半透明の薄い板
    stain = decal_mat("f_stain", (0.16, 0.10, 0.08), 0.40, 0.0, streaky=0.55)
    for side, p, a, zb in wins:
        z1 = zb - 0.22
        z0 = max(0.45, zb - 1.3)
        if side == "+y" and zb > 5 and a == dx:
            continue
        wbox(P, side, p, a - 0.72, a + 0.72, 0.006, 0.012, z0, z1, stain, name="stain")

    # 煙突（先細りの煉瓦の円柱、笠、暗い口）
    cx, cy, r0, r1 = CHIM
    zc0, zc1 = H - 0.6, CHIM_TOP - 0.35

    def rad(z):
        return r0 + (r1 - r0) * (z - zc0) / (zc1 - zc0)
    cone("chimney", P, cx, cy, zc0, zc1, r0, r1, cbrick)
    cone("chimcap", P, cx, cy, CHIM_TOP - 0.4, CHIM_TOP, r1 + 0.12, r1 + 0.12, coping, verts=32)
    cone("chimmouth", P, cx, cy, CHIM_TOP - 0.05, CHIM_TOP + 0.005, r1 - 0.25, r1 - 0.25, dark, verts=32)
    cone("chimband", P, cx, cy, 13.6, 13.85, rad(13.6) + 0.05, rad(13.85) + 0.05, coping, verts=32)

    # 屋根の換気筒（斜面の中ほど）
    vents = []
    for i, (vx, vy) in ((1, (-2.4, -3.0)), (2, (2.9, 2.5)), (3, (8.6, -1.0))):
        a = x0 + step * i
        zs = H + RISE * (vx - a) / step
        vents.append((vx, vy, zs))
        ventilator(P, vx, vy, zs - 0.1, trim, coping, dark)

    if variant == "winter":
        add_snow(P, x0, y0, y1, step, vents)
    return turns.turn(P, n)


def add_snow(P, x0, y0, y1, step, vents):
    """屋根の雪（町工場と同じ作り）。斜面ごとに、波の山の上に雪の板と浅い波。下端は谷の樋の手前、上端は棟の包みの手前で止め、
    垂直のガラス面には載せない。煙突の笠と換気筒の笠に薄い雪（口は暗いまま）。"""
    snow = snow_mat(P)
    ys0, ys1 = y0 - OV + 0.02, y1 + OV - 0.02
    ln = math.hypot(step, RISE)
    for i in range(NT):
        a, b = x0 + step * i, x0 + step * (i + 1)
        s0 = 0.55 if i > 0 else 0.05
        s1 = ln - 0.45
        plate(f"snow{i}", "y", ys0, ys1, a, H, b, H + RISE, 0.10, 0.24, snow, P, s0=s0, s1=s1)
        sheet_span(f"snowW{i}", P, ys0, ys1, a, H, b, H + RISE, 0.245, RIB, 0.03, snow, s0, s1)
    cx, cy, r0, r1 = CHIM
    cyl("snowChim", cx, cy, CHIM_TOP + 0.04, r1 + 0.1, 0.08, "z", snow, verts=32, parent=P)
    cone("chimmouthW", P, cx, cy, CHIM_TOP + 0.05, CHIM_TOP + 0.085, r1 - 0.28, r1 - 0.28,
         mat("f_dark", (0.02, 0.02, 0.022), rough=0.7), verts=32)
    for vx, vy, zs in vents:
        cyl("snowVent", vx, vy, zs - 0.1 + 0.8 + 0.22, 0.45, 0.07, "z", snow, verts=16, parent=P)
