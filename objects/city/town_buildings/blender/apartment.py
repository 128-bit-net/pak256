"""集合住宅（pak256_apartment）の Blender モデル。MIT License。

tools/blender/run.py が読む（docs/blender-art.md の「モデルの決まり」）。変種は summer（夏）と winter（冬。屋上に雪）。
夜の灯り（住戸の窓・玄関・玄関の段）は tools/lights.py。
- 大きさと位置は Blender にする前の PIL の絵（当時の draw_buildings.py の draw_apartment）と同じ: 幅 22m（x）× 奥行き 12m（y）、5 階建て（階高 3m）15m、
  屋上の縁 15〜15.6m。中心は原点。画面の左の面（+y）が南のバルコニーの側、右の面（+x）が妻。
- +y の 2〜5 階は、外形の中へ 1.0m 引っ込めたバルコニー（腰壁 1.1m の帯・戸境の隔て板・奥の掃き出し窓）。外接は今の絵と同じ。
  手すりは 256 で 1px 未満なので、腰壁にした。廊下は見えない −y の側にあるとして描かない。
  奥の掃き出し窓は 2 段のガラス（下を濃く）に、窓ごとのカーテン。
- 1 階は +y に窓 5 つと、今の絵の戸の位置（左から 4 つ目の柱間）に玄関（ガラスの両開きの戸・庇・袖壁・段）。
  +x の妻は各階に窓 3 つ（今の位置）。窓は引き違いで、窓ごとにカーテンの掛け方と色（2 色）を種で選ぶ（parts.window_cur）。
- 屋上はパラペット（笠木付き。角で箱を重ねない）・防水の面（水の染みの大きな斑）・塔屋・高架水槽（設備は少なめ）。
- 汚れは縦の面だけ（材質の雨だれと、+x の窓の下の染み）。1 階の前に植え込み、妻の前に室外機。
- 冬は、屋上の面・パラペットの上・塔屋と水槽の上・玄関の庇に雪。壁・窓・バルコニーは夏と同じ。
"""
import random

import bpy

from common import box
from parts import ac_unit, bmat, decal_mat, light_inside, light_window, shrub, snow_cap, snow_mat, wbox, window_cur
from parts_industrial import downpipe
from parts_town_a import glass_doors

CELL = 256
ORIGIN_Y = 192
VARIANTS = ("summer", "winter")

W, D, H = 22.0, 12.0, 15.0             # 幅（x）・奥行き（y）・屋上の面の高さ
PAR = 0.6                               # パラペットの高さ（今の絵の屋上の縁 15〜15.6m）
FL, NF = 3.0, 5                         # 階高・階の数
BD = 1.0                                # バルコニーの奥行き（外形の中へ引っ込める）
BAYS = 6                                # +y の柱間（今の絵の窓の列）
ENTRANCE_BAY = 3                        # 玄関の柱間（今の絵の戸: 左から 4 つ目）
WIN_X = (-4.0, 0.0, 4.0)                # +x の窓の中心 y（今の位置）
CURTAINS = ("left", "open", "both", "right", "both", "top", "left", "right")
# 夜に点く窓 {(面, 階, 柱間か窓): 灯り}（44 のうち 14）。住戸ごとに点く: +y は柱間 1 つが 1 戸、+x の手前の窓（2）は角の住戸、
# 奥の窓（0・1）は裏の住戸。灯りの強さは住戸ごとに変える。光るのはカーテンの無いガラスだけなので、暗いガラスの広く見える窓を選ぶ
# （明るいカーテンに灯りを重ねると、縮小で青緑に寄る）
LIT = {("+y", 1, 0): "warm", ("+y", 1, 2): "warm", ("+y", 1, 3): "warm_dim",
       ("+y", 2, 0): "warm_dim", ("+y", 2, 3): "warm", ("+y", 2, 4): "warm",
       ("+y", 3, 0): "warm", ("+y", 3, 5): "warm",
       ("+y", 4, 1): "warm", ("+y", 4, 4): "warm_dim",
       ("+x", 2, 0): "warm", ("+x", 2, 1): "warm", ("+x", 3, 0): "warm_dim", ("+x", 4, 2): "warm"}


def build(variant):
    P = bpy.data.objects.new("apartment", None)
    bpy.context.scene.collection.objects.link(P)
    x0, x1, y0, y1 = -W / 2, W / 2, -D / 2, D / 2
    bay = W / BAYS
    yb = y1 - BD                        # バルコニーの奥の壁

    # 材質。色は今の絵の壁 (210,206,196)・屋上 (128,126,120)・戸 (86,90,98) に寄せた。汚れは地面から 0.4〜1.4m だけ
    wall = bmat("a_wall", (0.73, 0.70, 0.62), P, rough=0.92, spec=0.15, noise=(2.2, 0.05), bump=(60, 0.1),
                streak=(1.4, 0.08, True), grime=(0.15, 0.4, 1.4))
    conc = bmat("a_conc", (0.30, 0.29, 0.27), P, rough=0.95, noise=(6, 0.1), bump=(60, 0.3))
    cap = bmat("a_cap", (0.55, 0.55, 0.52), P, rough=0.5, noise=(2, 0.05), streak=(0.9, 0.3, True))
    panel = bmat("a_panel", (0.62, 0.62, 0.58), P, rough=0.6)              # 隔て板
    trim = bmat("a_trim", (0.75, 0.74, 0.70), P, rough=0.55)
    sash = bmat("a_sash", (0.42, 0.42, 0.40), P, rough=0.35, metal=0.6)
    g_lo = bmat("a_glass_lo", (0.05, 0.075, 0.10), P, rough=0.08, spec=0.5)
    g_hi = bmat("a_glass_hi", (0.16, 0.21, 0.27), P, rough=0.08, spec=0.5)
    curtains = (bmat("a_curtain", (0.62, 0.56, 0.44), P, rough=0.9),
                bmat("a_curtain2", (0.55, 0.57, 0.56), P, rough=0.9))
    roofm = bmat("a_roof", (0.19, 0.185, 0.17), P, rough=0.85, noise=(0.8, 0.10), bump=(40, 0.15),
                 noise2=(0.35, 0.12, 0.44, 0.56))
    gut = bmat("a_gutter", (0.42, 0.42, 0.40), P, rough=0.5, spec=0.4)
    doorframe = bmat("a_doorframe", (0.10, 0.105, 0.115), P, rough=0.4, metal=0.5)

    def win(side, p, a, zb, w, h, seed, lit=None):
        rnd = random.Random(seed)
        kind = CURTAINS[rnd.randrange(len(CURTAINS))]
        cm = curtains[rnd.randrange(2)]
        before = set(P.children)
        window_cur(P, side, p, a, zb, w, h, sash, g_lo, g_hi, trim, kind, cm)
        if lit:   # バルコニーの窓は、腰壁に隠れる所から 1px 上までを光らせない
            cut = 0.7 if p == yb else 0.0
            if p == yb and kind == "open":   # 角の住戸の窓の右端は、手前の袖の壁（x1 - 0.3）に隠れる
                r = min(a + w / 2, x1 - 0.3 - BD)
                a, w = (a - w / 2 + r) / 2, r - (a - w / 2)
            light_window(P, before, side, a, zb + cut, w, h - cut, kind, {g_lo: lit, g_hi: lit})

    # 基礎・壁の芯（バルコニーの奥まで）・1 階の前の壁
    box("plinth", x0 - 0.04, x1 + 0.04, y0 - 0.04, y1 + 0.04, 0, 0.35, conc, parent=P)
    box("core", x0, x1, y0, yb, 0.3, H, wall, parent=P)
    box("ground", x0, x1, yb, y1, 0.3, FL - 0.2, wall, parent=P)
    # バルコニーの両端の壁（外形の角を閉じる）
    for (ex0, ex1) in ((x0, x0 + 0.3), (x1 - 0.3, x1)):
        box("bend", ex0, ex1, yb, y1, FL - 0.2, H, wall, parent=P)

    # 2〜5 階のバルコニー: 床の先端（0.2m）・腰壁（1.1m、厚さ 0.15m）・戸境の隔て板・奥の掃き出し窓
    bx0, bx1 = x0 + 0.3, x1 - 0.3
    for f in range(1, NF):
        zf = FL * f
        box(f"slab{f}", bx0, bx1, yb, y1, zf - 0.2, zf, wall, parent=P)
        box(f"para{f}", bx0, bx1, y1 - 0.15, y1, zf, zf + 1.1, wall, parent=P)
        for k in range(1, BAYS):
            xk = x0 + bay * k
            box("fin", xk - 0.06, xk + 0.06, yb, y1 - 0.16, zf, zf + FL - 0.2, panel, parent=P)
        for i in range(BAYS):
            a = x0 + bay * (i + 0.5)
            # 掃き出し窓（1.8×2.0m）。ガラスは戸建てと同じ 2 段（下 62% を濃く）。引っ込んだ奥でカーテンもあるので、
            # やや大きな戸建て（art-style 2.6）のような黒い穴には見えず、明るいガラスだけより窓の列として読める（試しの比べ）
            win("+y", yb, a, zf + 0.15, 1.8, 2.0, 5000 + 10 * f + i, LIT.get(("+y", f, i)))
    box("roofslab", bx0, bx1, yb, y1, H - 0.2, H, wall, parent=P)

    # 1 階（+y）: 窓 5 つと玄関
    wins = []
    for i in range(BAYS):
        a = x0 + bay * (i + 0.5)
        if i == ENTRANCE_BAY:
            continue
        win("+y", y1, a, 0.9, 1.4, 1.6, 4000 + i, LIT.get(("+y", 0, i)))
    ea = x0 + bay * (ENTRANCE_BAY + 0.5)
    before = set(P.children)
    glass_doors(P, "+y", y1, ea, 1.8, 2.3, doorframe, g_hi, doorframe)
    light_inside(P, before, "+y", ea - 0.7, ea + 0.6, 0.27, 1.85, {g_hi: "entrance"})
    wbox(P, "+y", y1, ea - 1.5, ea + 1.5, -0.02, 1.4, 2.6, 2.8, trim, name="canopy")
    wbox(P, "+y", y1, ea + 1.51, ea + 1.67, 0.0, 1.45, 0.0, 2.6, wall, name="wing")
    before = set(P.children)
    wbox(P, "+y", y1, ea - 1.3, ea + 1.3, 0.0, 1.2, 0.0, 0.15, conc, name="step")
    light_inside(P, before, "+y", ea - 1.1, ea + 1.1, None, None, {conc: "floor"}, y1 + 0.1, y1 + 1.0)   # 庇の下の灯りが当たる

    # +x の妻: 各階に窓 3 つ（1.4×1.6m、今の位置）
    for f in range(NF):
        zb = FL * f + 0.9
        for j, a in enumerate(WIN_X):
            win("+x", x1, a, zb, 1.4, 1.6, 6000 + 10 * f + j, LIT.get(("+x", f, j)))
            wins.append(("+x", x1, a, zb))
    # 縦樋は屋上のドレンから下ろす。上に集水器（0.36m 角）を付け、笠木の影で暗い点が出ないようにする
    downpipe(P, "+x", x1, y0 + 0.35, 0.35, H - 0.1, gut, 0.17)
    wbox(P, "+x", x1, y0 + 0.17, y0 + 0.53, 0.02, 0.26, H - 0.25, H + 0.15, gut, name="header")

    # 窓の下の染み（水切りから下へ、縦の筋）
    stain = decal_mat("a_stain", (0.40, 0.37, 0.32), 0.38, 0.0, streaky=0.55)
    for side, p, a, zb in wins:
        wbox(P, side, p, a - 0.8, a + 0.8, 0.006, 0.012, max(0.5, zb - 1.1), zb - 0.2, stain, name="stain")

    # 屋上: パラペット（厚さ 0.25m、角で箱を重ねない）と笠木（0.04m 外へ）・防水の面
    t = 0.25
    pars = ((x0, x1, y0, y0 + t), (x0, x1, y1 - t, y1), (x0, x0 + t, y0 + t, y1 - t), (x1 - t, x1, y0 + t, y1 - t))
    for (ax0, ax1, ay0, ay1) in pars:
        box("parapet", ax0, ax1, ay0, ay1, H, H + PAR - 0.1, wall, parent=P)
    caps = ((x0 - 0.04, x1 + 0.04, y0 - 0.04, y0 + t + 0.02), (x0 - 0.04, x1 + 0.04, y1 - t - 0.02, y1 + 0.04),
            (x0 - 0.04, x0 + t + 0.02, y0 + t + 0.02, y1 - t - 0.02), (x1 - t - 0.02, x1 + 0.04, y0 + t + 0.02, y1 - t - 0.02))
    for (ax0, ax1, ay0, ay1) in caps:
        box("coping", ax0, ax1, ay0, ay1, H + PAR - 0.1, H + PAR, cap, parent=P)
    zr = H + 0.08
    box("roofin", x0 + t, x1 - t, y0 + t, y1 - t, H - 0.02, zr, roofm, parent=P)

    # 塔屋（階段）と高架水槽（コンクリートの台の上の FRP の箱）
    mech = bmat("a_mech", (0.62, 0.60, 0.55), P, rough=0.8, noise=(2, 0.06), streak=(1.2, 0.08, True))
    frp = bmat("a_frp", (0.58, 0.60, 0.57), P, rough=0.6, noise=(3, 0.04))
    box("pent", -7.6, -4.4, -4.0, -0.8, zr, zr + 2.5, mech, parent=P)
    box("pentcap", -7.7, -4.3, -4.1, -0.7, zr + 2.5, zr + 2.65, cap, parent=P)
    wbox(P, "+y", -0.8, -6.6, -5.7, -0.02, 0.05, zr, zr + 2.0, doorframe, name="pentdoor")
    box("tankbase", 2.6, 5.2, -3.8, -1.4, zr, zr + 0.5, conc, parent=P)
    box("tank", 2.8, 5.0, -3.6, -1.6, zr + 0.5, zr + 2.0, frp, parent=P)
    for k in range(1, 3):
        box("tankrib", 2.8 + 0.733 * k - 0.04, 2.8 + 0.733 * k + 0.04, -1.6, -1.56, zr + 0.5, zr + 2.0, frp, parent=P)

    # 外の物: 1 階の窓の前の植え込み、妻の前の室外機
    leaf = bmat("a_leaf", (0.07, 0.15, 0.045), P, rough=0.9, noise=(8, 0.25), bump=(25, 0.6))
    for i in range(BAYS):
        if i == ENTRANCE_BAY:
            continue
        a = x0 + bay * (i + 0.5)
        shrub(P, a - 0.6, y1 + 0.55, 0.5, 0.8, leaf, 80 + i)
        shrub(P, a + 0.6, y1 + 0.55, 0.45, 0.75, leaf, 90 + i)
    acb = bmat("a_acbody", (0.70, 0.70, 0.67), P, rough=0.5)
    acf = bmat("a_acfan", (0.06, 0.06, 0.06), P, rough=0.8)
    for a in (-2.0, 2.0):
        ac_unit(P, "+x", x1, a, acb, acf)

    if variant == "winter":
        add_snow(P, x0, x1, y0, y1, t, zr, caps, ea)
    return P


def add_snow(P, x0, x1, y0, y1, t, zr, caps, ea):
    """屋上の雪。屋上の面（パラペットの内側）に 0.25m、笠木・塔屋・水槽の上と玄関の庇に薄い塊。"""
    snow = snow_mat(P)
    box("snowRoof", x0 + t - 0.02, x1 - t + 0.02, y0 + t - 0.02, y1 - t + 0.02, zr - 0.02, zr + 0.25,
        snow_mat(P, "snow_roof", drift=True), parent=P)
    for (ax0, ax1, ay0, ay1) in caps:
        snow_cap("snowPar", P, ax0, ax1, ay0, ay1, H + PAR, 0.10, snow)
    snow_cap("snowPent", P, -7.7, -4.3, -4.1, -0.7, zr + 2.65, 0.15, snow, inset=0.05)
    snow_cap("snowTank", P, 2.8, 5.0, -3.6, -1.6, zr + 2.0, 0.15, snow, inset=0.04)
    snow_cap("snowCanopy", P, ea - 1.5, ea + 1.5, y1 + 0.02, y1 + 1.4, 2.8, 0.12, snow, inset=0.04)
