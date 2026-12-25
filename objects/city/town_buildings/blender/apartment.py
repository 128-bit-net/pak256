"""集合住宅（pak256_apartment）の Blender モデル。MIT License。

tools/blender/run.py が読む（docs/blender-art.md の「モデルの決まり」）。変種は summer（夏）と winter（冬。屋上に雪）と、
向きの番号を付けた summer_<n>・winter_<n>（n = 0〜7。回し方は turns.py。番号の無い名前は番号 0 と同じ）。
夜の灯り（住戸の窓・玄関）は tools/lights.py。
- 大きさと位置は Blender にする前の PIL の絵（当時の draw_buildings.py の draw_apartment）と同じ: 幅 22m（x）× 奥行き 12m（y）、5 階建て（階高 3m）15m、
  屋上の縁 15〜15.6m。中心は原点。画面の左の面（+y）が南のバルコニーの側、右の面（+x）が妻。
- +y の 2〜5 階は、外形の中へ 1.0m 引っ込めたバルコニー（腰壁 1.1m の帯・戸境の隔て板・奥の掃き出し窓）。外接は今の絵と同じ。
  手すりは 256 で 1px 未満なので、腰壁にした。
  奥の掃き出し窓は 2 段のガラス（下を濃く）に、窓ごとのカーテン。
- 1 階は +y に窓 5 つと、今の絵の戸の位置（左から 4 つ目の柱間）に玄関（ガラスの両開きの戸・庇・袖壁・段）。
  +x の妻は各階に窓 3 つ（今の位置）。窓は引き違いで、窓ごとにカーテンの掛け方と色（2 色）を種で選ぶ（parts.window_cur）。
- 屋上はパラペット（笠木付き。角で箱を重ねない）・防水の面（水の染みの大きな斑）・塔屋・高架水槽（設備は少なめ）。
- 汚れは縦の面だけ（材質の雨だれと、+x の窓の下の染み）。1 階の前に植え込み、妻の前に室外機。
- 冬は、屋上の面・パラペットの上・塔屋と水槽の上・玄関の庇に雪。壁・窓・バルコニーは夏と同じ。
- 裏（-y）と裏側の妻（-x）は、番号 1〜3 だけに作る（番号 0 では見えない）: 裏は平らな壁に台所と浴室の窓、屋上より高く張り出す階段室と勝手口。
- 番号 4〜7 は角の形（corner_block）: 角を 45° に落とした L 字。+y の道の側は 5 階で引っ込んだバルコニー、+x の道の側は 4 階で屋上テラス。
  角の 45° の面に玄関と階段の窓の帯。中庭の 2 面は、階段室の張り出しと、張り出すバルコニーの列で変える。
足元の敷地は、番号 0 が ground.py、裏と角の形が site_apartment_2.py。
"""
import math
import os
import random

import bpy

import turns
from common import box
from parts import (ac_unit, bmat, decal_mat, flat_shade_caps, light_inside, light_window, shrub, snow_cap, snow_mat, wbox, window_cur)
from parts_apartment_2 import side_door, snowy_leaves, tree, wall_column
from parts_corner import clip, outset, place, poly, ring
from parts_industrial import downpipe
from parts_town_a import glass_doors
from parts_town_b import roof_unit, wall_pipe

CELL = 256
ORIGIN_Y = 192
VARIANTS = turns.variants(("summer", "winter"))

W, D, H = 22.0, 12.0, 15.0             # 幅（x）・奥行き（y）・屋上の面の高さ
PAR = 0.6                               # パラペットの高さ（今の絵の屋上の縁 15〜15.6m）
FL, NF = 3.0, 5                         # 階高・階の数
BD = 1.0                                # バルコニーの奥行き（外形の中へ引っ込める）
BAYS = 6                                # +y の柱間（今の絵の窓の列）
ENTRANCE_BAY = 3                        # 玄関の柱間（今の絵の戸: 左から 4 つ目）
WIN_X = (-4.0, 0.0, 4.0)                # +x の窓の中心 y（今の位置）
CURTAINS = ("left", "open", "both", "right", "both", "top", "left", "right")

# 裏の面（番号 1〜3）。列は (面に沿った位置, 種類, 幅)。種類は parts_apartment_2.wall_column
BACK = ((-9.6, "win", 1.5), (-7.2, "bath", None), (-5.2, "win", 1.2), (-2.6, "win", 1.2), (-0.9, "bath", None), (5.4, "win", 1.5), (7.5, "bath", None), (9.4, "win", 1.2))
STAIR, STAIR_W, STAIR_D = 2.3, 3.0, 0.9     # 階段室の張り出し（中心・幅・出）
END = ((-3.6, "win", 1.5), (0.4, "bath", None), (3.0, "win", 1.2))
END_DOOR = 0.4
LIT_BACK = {("-y", 0): {1: "warm", 4: "warm_dim"}, ("-y", 2): {2: "warm"}, ("-y", 3): {3: "warm"}, ("-y", 5): {1: "warm_dim", 3: "warm"}, ("-y", 7): {2: "warm"},
            ("-x", 0): {1: "warm", 3: "warm_dim"}, ("-x", 2): {2: "warm", 4: "warm"}}

# 角の形（番号 4〜7。番号 4 の向き）
CO, CN, CE, CT = -11.0, 1.0, 9.0, 3.6       # 妻の面・くぼんだ角（中庭）・道の側の面・45° に落とす辺
CLX, CLB = 3.4, 4                           # バルコニーの範囲の右端（x）と、柱間の数
CF5, CF4 = 5, 4                             # 階の数: +y の棟と角・+x の棟
CDOOR = -3.4                                # +x の道の側の入口（y）
CFP = (2 * CE - CT) / math.sqrt(2)          # 45° の面（升の中心から）
CSTAIR = -5.9                               # 中庭の階段室の張り出し（x）
CYDOOR = -8.0                               # +x の棟の中庭側の戸（y）
CEND = 5.0                                  # +x の棟の妻の通用口（x）
# 番号 5 の夜の灯りが少なくならないよう、ベランダの奥の窓を多めに点ける
LIT_CORNER = {("+y", 1, 1): "warm", ("+y", 2, 3): "warm", ("+y", 4, 0): "warm", ("+y", 3, 2): "warm_dim",
              ("+y", 1, 3): "warm", ("+y", 2, 0): "warm", ("+y", 3, 1): "warm_dim"}
# 面ごとの列: (面, 壁の位置, 階の数, ((位置, 種類, 幅, 始めの階, {階: 灯り}), ...))
CORNER = (
    ("+x", CE, CF4, ((-9.2, "win", 1.5, 0, {2: "warm"}), (-6.4, "win", 1.5, 0, {1: "warm"}), (-0.6, "win", 1.5, 0, {3: "warm_dim"}))),
    ("+x", CE, CF5, ((3.2, "win", 1.9, 0, {1: "warm", 4: "warm"}),)),
    ("-x", CO, CF5, ((2.6, "win", 1.3, 0, {1: "warm"}), (4.5, "bath", None, 1, {}), (6.4, "win", 1.5, 0, {3: "warm", 4: "warm_dim"}))),
    ("-y", CO, CF4, ((2.7, "win", 1.5, 0, {1: "warm_dim"}), (CEND, "bath", None, 1, {}), (7.3, "win", 1.5, 0, {2: "warm"}))),
    ("-y", CN, CF5, ((-9.5, "win", 1.5, 0, {3: "warm"}), (-2.7, "win", 1.2, 0, {1: "warm"}), (-1.0, "bath", None, 0, {}))),
    ("-x", CN, CF4, ((CYDOOR, "bal", 3.6, 1, {2: "warm", 3: "warm"}), (-5.0, "bath", None, 0, {}), (-2.5, "bal", 3.0, 0, {1: "warm_dim", 2: "warm", 3: "warm"}))),
    ("-y", CN, CF5, ((5.2, "win", 1.5, 4, {}), (7.4, "win", 1.5, 4, {4: "warm"}))),
)
# 夜に点く窓 {(面, 階, 柱間か窓): 灯り}（44 のうち 9）。住戸ごとに点く: +y は柱間 1 つが 1 戸、+x の手前の窓（2）は角の住戸、
# 奥の窓（0・1）は裏の住戸。灯りの強さは住戸ごとに変える。光るのはカーテンの無いガラスだけなので、暗いガラスの広く見える窓を選ぶ
# （明るいカーテンに灯りを重ねると、縮小で青緑に寄る。片側だけのカーテンの窓は、光る所が等倍で幅 1px の縦線になる。#1004）
LIT = {("+y", 1, 0): "warm", ("+y", 1, 2): "warm", ("+y", 1, 3): "warm_dim",
       ("+y", 3, 0): "warm", ("+y", 3, 5): "warm", ("+y", 4, 1): "warm",
       ("+x", 1, 1): "warm", ("+x", 3, 0): "warm_dim", ("+x", 4, 2): "warm"}

# 細部の見本（#1244）。環境変数 APT_DETAIL = modest（控えめ）/ full（全部）。未設定なら足さない。見本の間だけで、案が決まったら外す
DETAIL = os.environ.get("APT_DETAIL", "")
# 布の色（線形）。白い腰壁の上でも沈まない、くすんだ中間の明るさ
CLOTH = {"white": (0.70, 0.70, 0.67), "blue": (0.29, 0.38, 0.47), "rose": (0.52, 0.33, 0.27), "sage": (0.36, 0.44, 0.33), "cream": (0.60, 0.48, 0.30)}
# ベランダの小物 {番号: ((階, 柱間, 種類, 色), ...)}。futon = 腰壁に掛けた布団、wash = 竿の洗濯物（2 枚）、ac = 窓の脇の 2 段置きの室外機。
# 灯る窓（LIT・LIT_CORNER）の柱間には置かない。種類の前の + は full だけ
LOGGIA_ITEMS = {
    0: ((4, 4, "futon", "blue"), (3, 2, "wash", "white blue"), (2, 0, "futon", "rose"), (4, 2, "ac", ""), (1, 1, "ac", ""),
        (2, 3, "+wash", "sage white"), (1, 5, "+futon", "sage"), (3, 4, "+ac", "")),
    1: ((4, 0, "futon", "sage"), (3, 3, "wash", "white rose"), (2, 5, "futon", "blue"), (4, 3, "ac", ""), (2, 2, "ac", ""),
        (3, 1, "+futon", "cream"), (1, 4, "+wash", "blue white"), (1, 1, "+ac", "")),
    4: ((4, 2, "futon", "rose"), (3, 0, "wash", "blue white"), (3, 3, "ac", ""), (2, 1, "+futon", "blue"), (1, 2, "+wash", "white sage"), (1, 0, "+ac", "")),
    5: ((4, 3, "wash", "white sage"), (3, 0, "futon", "cream"), (4, 1, "ac", ""), (2, 2, "+wash", "rose white"), (1, 0, "+futon", "sage"), (3, 3, "+ac", "")),
}
# ベランダの無い面の小物 {番号: ((面, 壁の位置, 面に沿った位置, 階, 種類, 色), ...)}。futon・ac は窓の下、rail は張り出すベランダの腰壁
WALL_ITEMS = {
    2: (("-y", -D / 2, -2.6, 3, "futon", "blue"), ("-y", -D / 2, -9.6, 2, "ac", ""), ("-y", -D / 2, 5.4, 3, "ac", ""), ("-x", -W / 2, -3.6, 2, "ac", ""),
        ("-y", -D / 2, 9.4, 1, "+futon", "cream"), ("-x", -W / 2, 3.0, 3, "+futon", "rose"), ("-y", -D / 2, -5.2, 1, "+ac", "")),
    3: (("+x", W / 2, 0.0, 3, "futon", "sage"), ("-y", -D / 2, 9.4, 3, "ac", ""), ("-y", -D / 2, -2.6, 1, "ac", ""), ("+x", W / 2, 4.0, 2, "ac", ""),
        ("-y", -D / 2, -5.2, 2, "+futon", "cream"), ("-y", -D / 2, 5.4, 1, "+futon", "blue"), ("-y", -D / 2, -9.6, 3, "+ac", "")),
    6: (("-x", CN, CYDOOR, 3, "rail", "blue"), ("-x", CN, -2.5, 2, "rail", "rose"), ("-y", CO, 2.7, 2, "ac", ""), ("-x", CO, 2.6, 3, "ac", ""),
        ("-x", CN, CYDOOR, 1, "+rail", "cream"), ("-y", CN, -9.5, 2, "+ac", ""), ("-x", CO, 6.4, 1, "+futon", "sage")),
    7: (("+x", CE, -9.2, 2, "futon", "rose"), ("+x", CE, -0.6, 2, "ac", ""), ("-y", CO, 2.7, 3, "ac", ""), ("+x", CE, 3.2, 3, "+futon", "blue"),
        ("+x", CE, -6.4, 3, "+ac", ""), ("-y", CO, 7.3, 1, "+futon", "cream")),
}


def build(variant):
    season, n = turns.split(variant)
    P = bpy.data.objects.new("apartment", None)
    bpy.context.scene.collection.objects.link(P)
    m, winter = all_materials(P), season == "winter"
    if turns.is_corner(n):
        corner_block(P, m, winter)
    else:
        straight_block(P, m, winter, n)
    if DETAIL:
        add_detail(P, m, winter, n)
    return turns.turn(P, n)


def all_materials(P):
    """材質。番号 0 の絵が変わらないよう、作る順も変えない"""
    # 色は今の絵の壁 (210,206,196)・屋上 (128,126,120)・戸 (86,90,98) に寄せた。汚れは地面から 0.4〜1.4m だけ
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
    return dict(wall=wall, conc=conc, cap=cap, panel=panel, trim=trim, sash=sash, g_lo=g_lo, g_hi=g_hi, curtains=curtains, roof=roofm, gut=gut, dark=doorframe,
                cur0=curtains[0], cur1=curtains[1], pale=wall, doors=(doorframe,))


def win(P, m, side, p, a, zb, w, h, seed, lit=None, recess=None):
    """窓。recess = (バルコニーの奥の壁, 手前の袖の壁の内側の端): 引っ込んだ奥の窓"""
    rnd = random.Random(seed)
    kind = CURTAINS[rnd.randrange(len(CURTAINS))]
    cm = m["curtains"][rnd.randrange(2)]
    before = set(P.children)
    window_cur(P, side, p, a, zb, w, h, m["sash"], m["g_lo"], m["g_hi"], m["trim"], kind, cm)
    if lit:   # バルコニーの窓は、腰壁に隠れる所から 1px 上までを光らせない
        cut = 0.7 if recess else 0.0
        if recess and kind == "open":   # 角の住戸の窓の右端は、手前の袖の壁に隠れる
            r = min(a + w / 2, recess[1] - BD)
            a, w = (a - w / 2 + r) / 2, r - (a - w / 2)
        light_window(P, before, side, a, zb + cut, w, h - cut, kind, {m["g_lo"]: lit, m["g_hi"]: lit, m["sash"]: "floor"})   # 縦の桟は弱く（消すと縦線 2 本に見える。#1004）


def loggia(P, m, x0, x1, y1, bays, seed, lit):
    """+y の面の 2 階から上の、1.0m 引っ込んだバルコニー（1 階は呼ぶ側が作る）"""
    bay, yb = (x1 - x0) / bays, y1 - BD
    # バルコニーの両端の壁（外形の角を閉じる）
    for (ex0, ex1) in ((x0, x0 + 0.3), (x1 - 0.3, x1)):
        box("bend", ex0, ex1, yb, y1, FL - 0.2, H, m["wall"], parent=P)

    # 2〜5 階のバルコニー: 床の先端（0.2m）・腰壁（1.1m、厚さ 0.15m）・戸境の隔て板・奥の掃き出し窓
    bx0, bx1 = x0 + 0.3, x1 - 0.3
    for f in range(1, NF):
        zf = FL * f
        box(f"slab{f}", bx0, bx1, yb, y1, zf - 0.2, zf, m["wall"], parent=P)
        box(f"para{f}", bx0, bx1, y1 - 0.15, y1, zf, zf + 1.1, m["wall"], parent=P)
        for k in range(1, bays):
            xk = x0 + bay * k
            box("fin", xk - 0.06, xk + 0.06, yb, y1 - 0.16, zf, zf + FL - 0.2, m["panel"], parent=P)
        for i in range(bays):
            a = x0 + bay * (i + 0.5)
            # 掃き出し窓（1.8×2.0m）。ガラスは戸建てと同じ 2 段（下 62% を濃く）。引っ込んだ奥でカーテンもあるので、
            # やや大きな戸建て（art-style 2.6）のような黒い穴には見えず、明るいガラスだけより窓の列として読める（試しの比べ）
            win(P, m, "+y", yb, a, zf + 0.15, 1.8, 2.0, seed + 10 * f + i, lit.get(("+y", f, i)), (yb, x1 - 0.3))
    box("roofslab", bx0, bx1, yb, y1, H - 0.2, H, m["wall"], parent=P)


def straight_block(P, m, winter, layout):
    """番号 0〜3 の形（正面 +y）。番号 0 の画素を変えないよう、裏の部品は番号 1〜3 だけに足す"""
    wall, conc, cap, trim, g_hi, roofm, gut, doorframe = (m[k] for k in ("wall", "conc", "cap", "trim", "g_hi", "roof", "gut", "dark"))
    x0, x1, y0, y1 = -W / 2, W / 2, -D / 2, D / 2
    bay = W / BAYS
    yb = y1 - BD                        # バルコニーの奥の壁

    # 基礎・壁の芯（バルコニーの奥まで）・1 階の前の壁
    box("plinth", x0 - 0.04, x1 + 0.04, y0 - 0.04, y1 + 0.04, 0, 0.35, conc, parent=P)
    box("core", x0, x1, y0, yb, 0.3, H, wall, parent=P)
    box("ground", x0, x1, yb, y1, 0.3, FL - 0.2, wall, parent=P)
    loggia(P, m, x0, x1, y1, BAYS, 5000, LIT)

    # 1 階（+y）: 窓 5 つと玄関
    wins = []
    for i in range(BAYS):
        a = x0 + bay * (i + 0.5)
        if i == ENTRANCE_BAY:
            continue
        win(P, m, "+y", y1, a, 0.9, 1.4, 1.6, 4000 + i, LIT.get(("+y", 0, i)))
    ea = x0 + bay * (ENTRANCE_BAY + 0.5)
    before = set(P.children)
    glass_doors(P, "+y", y1, ea, 1.8, 2.3, doorframe, g_hi, doorframe)
    light_inside(P, before, "+y", ea - 0.7, ea + 0.6, 0.27, 1.85, {g_hi: "warm_dim"})   # 灯りの下の端。強い灯りだと、縮小で下端の行が落ちたときに打ち消した紫の色が出る
    wbox(P, "+y", y1, ea - 1.5, ea + 1.5, -0.02, 1.4, 2.6, 2.8, trim, name="canopy")
    wbox(P, "+y", y1, ea + 1.51, ea + 1.67, 0.0, 1.45, 0.0, 2.6, wall, name="wing")
    wbox(P, "+y", y1, ea - 1.3, ea + 1.3, 0.0, 1.2, 0.0, 0.15, conc, name="step")   # 段は光らせない（昼に点々が出た）

    # +x の妻: 各階に窓 3 つ（1.4×1.6m、今の位置）
    for f in range(NF):
        zb = FL * f + 0.9
        for j, a in enumerate(WIN_X):
            win(P, m, "+x", x1, a, zb, 1.4, 1.6, 6000 + 10 * f + j, LIT.get(("+x", f, j)))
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

    if layout:
        back_side(P, m, winter)
    if winter:
        add_snow(P, x0, x1, y0, y1, t, zr, caps, ea)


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


# ---------- 番号 1〜3 の裏 ----------
def stair_bay(P, m, side, p, a, nf, winter, lit, top=0.9):
    """裏の階段室: 壁から張り出し、屋上の縁より top 高い箱。踊り場の窓は住戸の窓と半階ずれ、足元が勝手口"""
    w, q, h = STAIR_W / 2, p, FL * nf + top
    wbox(P, side, q, a - w - 0.04, a + w + 0.04, 0.0, STAIR_D + 0.04, 0.0, 0.33, m["conc"], name="bplinth")
    wbox(P, side, q, a - w, a + w, -2.4, STAIR_D, 0.3, h, m["wall"], name="bay")
    wbox(P, side, q, a - w - 0.07, a + w + 0.07, -2.47, STAIR_D + 0.07, h, h + 0.16, m["cap"], name="baycap")
    q += STAIR_D if side[0] == "+" else -STAIR_D
    for k in range(nf - 1):
        z = FL * k + 3.7
        before = set(P.children)
        wbox(P, side, q, a - 0.92, a + 0.92, -0.02, 0.07, z - 0.14, z + 1.54, m["sash"], name="sframe")
        wbox(P, side, q, a - 0.78, a + 0.78, -0.02, 0.09, z, z + 0.85, m["g_lo"], name="sglass")
        wbox(P, side, q, a - 0.78, a + 0.78, -0.02, 0.09, z + 0.85, z + 1.4, m["g_hi"], name="sglass")
        if k in lit:
            light_inside(P, before, side, a - 0.52, a + 0.52, z + 0.17, z + 1.13, {m["g_lo"]: "warm_dim", m["g_hi"]: "warm_dim"})
    side_door(P, m, side, q, a, (2.2, 1.0), winter)
    if winter:
        wbox(P, side, p, a - w - 0.02, a + w + 0.02, -2.42, STAIR_D + 0.02, h + 0.16, h + 0.29, snow_mat(P), name="snowBay")


def back_side(P, m, winter):
    y0, x0 = -D / 2, -W / 2
    for i, (a, kind, w) in enumerate(BACK):
        wall_column(P, m, "-y", y0, a, kind, range(NF), 300 + 10 * i, LIT_BACK.get(("-y", i)), w)
    stair_bay(P, m, "-y", y0, STAIR, NF, winter, (0, 2))
    for a in (-6.2, 8.45):
        wall_pipe(P, "-y", y0, a, 0.35, H - 0.1, m["gut"])
    for i, (a, kind, w) in enumerate(END):
        wall_column(P, m, "-x", x0, a, kind, range(1 if a == END_DOOR else 0, NF), 400 + 10 * i, LIT_BACK.get(("-x", i)), w)
    side_door(P, m, "-x", x0, END_DOOR, winter=winter)
    wall_pipe(P, "-x", x0, -1.5, 0.35, H - 0.1, m["gut"])
    fan = bmat("a_acfan", (0.06, 0.06, 0.06), P, rough=0.8)
    for a in (-7.2, 7.5):
        ac_unit(P, "-y", y0, a, m["trim"], fan)
    z0, x = H + 0.08, -6.0   # 塔屋の裏の小窓
    wbox(P, "-y", -4.0, x - 0.6, x + 0.6, -0.02, 0.05, z0 + 0.9, z0 + 1.9, m["trim"], name="lframe")
    wbox(P, "-y", -4.0, x - 0.46, x + 0.46, -0.02, 0.07, z0 + 1.02, z0 + 1.78, m["g_lo"], name="lglass")
    leaf = bmat("a_leaf", (0.07, 0.15, 0.045), P)
    for i, x in enumerate((-10.2, -9.0, -5.6, -4.4, -3.2, -2.0, 5.0, 6.2, 9.6)):
        shrub(P, x, y0 - 0.6, 0.5, 0.78, leaf, 110 + i)
    for i, y in enumerate((-4.6, -3.4, -2.2, 2.4, 3.6, 4.8)):
        shrub(P, x0 - 0.6, y, 0.5, 0.75, leaf, 125 + i)


# ---------- 角の形（番号 4〜7） ----------
def corner_block(P, m, winter):
    """角を 45° に落とした L 字。番号 4 の向き（+y と +x が道）で作る"""
    h5, h4, yb = FL * CF5, FL * CF4, CE - BD
    tall = [(CO, CN), (CE, CN), (CE, CE - CT), (CE - CT, CE), (CO, CE)]
    low = [(CN, CO), (CE, CO), (CE, CN + 0.5), (CN, CN + 0.5)]   # 角の棟の中へ 0.5m 入れて、壁の所で切る（壁の際に縁を作らない）
    poly("plinth", outset([(CO, CN), (CN, CN), (CN, CO), (CE, CO), (CE, CE - CT), (CE - CT, CE), (CO, CE)], 0.04), 0, 0.35, m["conc"], P)
    poly("core", [(CO, CN), (CE, CN), (CE, CE - CT), (CE - CT, CE), (CLX, CE), (CLX, yb), (CO, yb)], 0.3, h5, m["wall"], P)
    box("core4", CN, CE, CO, CN, 0.3, h4, m["wall"], parent=P)
    box("ground", CO, CLX, yb, CE, 0.3, FL - 0.2, m["wall"], parent=P)
    loggia(P, m, CO, CLX, CE, CLB, 5000, LIT_CORNER)
    for i in range(CLB):
        a = CO + (CLX - CO) / CLB * (i + 0.5)
        win(P, m, "+y", CE, a, 0.9, 1.4, 1.6, 4100 + i)
    for k, (side, p, nf, cols) in enumerate(CORNER):
        for i, (a, kind, w, first, lit) in enumerate(cols):
            wall_column(P, m, side, p, a, kind, range(first, nf), 600 + 50 * k + 10 * i, lit, w, depth=1.2, winter=winter)
    corner_face(P, m, winter)
    road_stair(P, m, winter)
    stair_bay(P, m, "-y", CN, CSTAIR, CF5, winter, (1, 3))
    side_door(P, m, "-x", CN, CYDOOR, None, winter)
    side_door(P, m, "-y", CO, CEND, winter=winter)
    wall_pipe(P, "+x", CE, CN - 0.3, 0.35, h4 - 0.1, m["gut"])
    wall_pipe(P, "-x", CO, CN + 0.4, 0.35, h5 - 0.1, m["gut"])
    wall_pipe(P, "-y", CO, CE - 0.4, 0.35, h4 - 0.1, m["gut"])
    fan = bmat("a_acfan", (0.06, 0.06, 0.06), P, rough=0.8)
    ac_unit(P, "-x", CO, 4.5, m["trim"], fan)
    ac_unit(P, "-x", CN, -5.0, m["trim"], fan)
    corner_roof(P, m, winter, tall, low, h5, h4)
    leaf = bmat("a_leaf", (0.07, 0.15, 0.045), P, rough=0.9, noise=(8, 0.25), bump=(25, 0.6))
    for i in range(10):
        shrub(P, -10.4 + 1.4 * i, CE + 0.6, 0.5, 0.8, leaf, 80 + i)
    for i, y in enumerate((-10.2, -8.9, -7.6, -6.3, -1.1, 0.2, 1.5, 2.8, 4.1)):
        shrub(P, CE + 0.6, y, 0.5, 0.8, leaf, 95 + i)
    for i, y in enumerate((1.8, 3.0, 6.0, 7.2)):
        shrub(P, CO - 0.6, y, 0.5, 0.75, leaf, 105 + i)
    m.update(trunk=bmat("a_trunk", (0.15, 0.10, 0.062), P, rough=0.95),
             leaf0=bmat("a_leaf0", (0.095, 0.185, 0.050), P, rough=0.9, spec=0.12, noise=(1.6, 0.22), bump=(5, 0.6)),
             leaf1=bmat("a_leaf1", (0.125, 0.225, 0.062), P, rough=0.9, spec=0.12, noise=(1.6, 0.22), bump=(5, 0.6)))
    tree(P, m, -7.6, -7.6, 4.6, 1.7, 25)
    if winter:
        snowy_leaves(P, m)


def corner_face(P, m, winter):
    """角の 45° の面: 玄関（ガラスの戸・庇・段）と、上の階の階段の窓の帯、屋上の縁の上の立ち上がり"""
    before, h = set(P.children), FL * CF5
    for s in (-1, 1):   # 窓の帯の両脇の付け柱
        wbox(P, "+y", CFP, s * 1.75 - 0.2, s * 1.75 + 0.2, -0.02, 0.22, FL - 0.1, h + PAR + 0.5, m["trim"], name="pier")
    for k in range(CF5 - 1):
        z = FL * k + 3.7
        glass = set(P.children)
        wbox(P, "+y", CFP, -1.42, 1.42, -0.02, 0.07, z - 0.14, z + 2.04, m["sash"], name="sframe")
        wbox(P, "+y", CFP, -1.28, 1.28, -0.02, 0.09, z, z + 1.15, m["g_lo"], name="sglass")
        wbox(P, "+y", CFP, -1.28, 1.28, -0.02, 0.09, z + 1.15, z + 1.9, m["g_hi"], name="sglass")
        if k in (0, 2):
            light_inside(P, glass, "+y", -1.02, 1.02, z + 0.17, z + 1.63, {m["g_lo"]: "warm_dim", m["g_hi"]: "warm_dim"})
        wbox(P, "+y", CFP, -0.07, 0.07, -0.02, 0.12, z, z + 1.9, m["trim"], name="smull")
    wbox(P, "+y", CFP, -1.95, 1.95, -0.3, 0.12, h + PAR - 0.02, h + PAR + 0.75, m["wall"], name="crown")
    wbox(P, "+y", CFP, -2.02, 2.02, -0.37, 0.19, h + PAR + 0.75, h + PAR + 0.9, m["cap"], name="crowncap")
    glass = set(P.children)
    glass_doors(P, "+y", CFP, 0.0, 1.9, 2.35, m["dark"], m["g_hi"], m["dark"])
    light_inside(P, glass, "+y", -0.7, 0.7, 0.3, 1.85, {m["g_hi"]: "warm_dim"})
    wbox(P, "+y", CFP, -1.8, 1.8, -0.02, 1.3, 2.62, 2.86, m["trim"], name="canopy")
    wbox(P, "+y", CFP, -1.4, 1.4, 0.0, 1.2, 0.0, 0.15, m["conc"], name="step")
    for s in (-1.68, 1.68):   # 両脇の袖壁（無いと、番号 5・7 で横から見た庇が宙に浮く）
        wbox(P, "+y", CFP, s - 0.1, s + 0.1, -0.02, 1.26, 0.0, 2.63, m["wall"], name="wing")
    if winter:
        wbox(P, "+y", CFP, -1.76, 1.76, 0.25, 1.26, 2.86, 2.98, snow_mat(P), name="snowCanopy")
        wbox(P, "+y", CFP, -1.98, 1.98, -0.34, 0.16, h + PAR + 0.9, h + PAR + 1.0, snow_mat(P), name="snowCrown")
    place(P, before, (0, 0), 45)


def road_stair(P, m, winter):
    """+x の道の側の入口: 半階ずれた階段の窓の列と、庇と袖壁のある玄関"""
    a = CDOOR
    for k in range(CF4 - 1):
        z = FL * k + 3.7
        before = set(P.children)
        wbox(P, "+x", CE, a - 0.72, a + 0.72, -0.02, 0.07, z - 0.14, z + 1.54, m["sash"], name="sframe")
        wbox(P, "+x", CE, a - 0.58, a + 0.58, -0.02, 0.09, z, z + 0.85, m["g_lo"], name="sglass")
        wbox(P, "+x", CE, a - 0.58, a + 0.58, -0.02, 0.09, z + 0.85, z + 1.4, m["g_hi"], name="sglass")
        if k == 1:
            light_inside(P, before, "+x", a - 0.32, a + 0.32, z + 0.17, z + 1.13, {m["g_lo"]: "warm_dim", m["g_hi"]: "warm_dim"})
    before = set(P.children)
    glass_doors(P, "+x", CE, a, 1.6, 2.25, m["dark"], m["g_hi"], m["dark"])
    light_inside(P, before, "+x", a - 0.55, a + 0.55, 0.3, 1.8, {m["g_hi"]: "warm_dim"})
    wbox(P, "+x", CE, a - 1.3, a + 1.3, -0.02, 1.2, 2.6, 2.8, m["trim"], name="canopy")
    wbox(P, "+x", CE, a - 1.1, a + 1.1, 0.0, 1.1, 0.0, 0.15, m["conc"], name="step")
    if winter:
        wbox(P, "+x", CE, a - 1.26, a + 1.26, 0.02, 1.16, 2.8, 2.92, snow_mat(P), name="snowCanopy")


def corner_roof(P, m, winter, tall, low, h5, h4):
    """屋上: 5 階の面に塔屋と換気の煙突、4 階の面はテラス（角の棟からの戸・水槽・室外機）"""
    for pts, h in ((tall, h5), (low, h4)):
        before = set(P.children)
        ring("parapet", pts, 0.25, 0.0, h - 0.01, h + PAR - 0.1, m["wall"], P)
        ring("coping", pts, 0.27, 0.04, h + PAR - 0.1, h + PAR, m["cap"], P)
        poly("roofin", outset(pts, -0.24), h - 0.02, h + 0.08, m["roof"], P)
        if winter:
            poly("snowRoof", outset(pts, -0.23), h + 0.06, h + 0.33, snow_mat(P, "snow_roof", drift=True), P)
            ring("snowPar", pts, 0.25, 0.02, h + PAR, h + PAR + 0.1, snow_mat(P), P)
        if pts is low:
            for o in set(P.children) - before:
                clip(o, (0, CN), (0, 1))
    mech = bmat("a_mech", (0.62, 0.60, 0.55), P, rough=0.8, noise=(2, 0.06), streak=(1.2, 0.08, True))
    frp = bmat("a_frp", (0.58, 0.60, 0.57), P, rough=0.6, noise=(3, 0.04))
    z5, z4 = h5 + 0.08, h4 + 0.08
    box("pent", 1.6, 4.8, 2.6, 5.6, z5, z5 + 2.4, mech, parent=P)
    box("pentcap", 1.5, 4.9, 2.5, 5.7, z5 + 2.4, z5 + 2.55, m["cap"], parent=P)
    wbox(P, "-x", 1.6, 3.6, 4.6, -0.02, 0.05, z5, z5 + 2.0, m["dark"], name="pentdoor")
    wbox(P, "+y", 5.6, 2.7, 3.7, -0.02, 0.05, z5 + 0.9, z5 + 1.9, m["g_lo"], name="pentwin")
    stacks = (-8.6, -4.0)
    for x in stacks:   # 換気の煙突
        box("stack", x - 0.7, x + 0.7, 4.4, 5.4, z5, z5 + 1.3, mech, parent=P)
        box("stackcap", x - 0.8, x + 0.8, 4.3, 5.5, z5 + 1.3, z5 + 1.45, m["cap"], parent=P)
    wbox(P, "-y", CN, 2.5, 3.7, -0.02, 0.06, z4, z4 + 2.2, m["trim"], name="rdframe")   # テラスへ出る戸
    wbox(P, "-y", CN, 2.64, 3.56, -0.02, 0.09, z4, z4 + 2.06, m["dark"], name="rdoor")
    box("tankbase", 3.6, 6.4, -9.2, -6.8, z4, z4 + 0.5, m["conc"], parent=P)
    box("tank", 3.8, 6.2, -9.0, -7.0, z4 + 0.5, z4 + 2.0, frp, parent=P)
    flat, units = [], ((3.0, -4.2), (4.6, -4.2))
    fan = bmat("a_acfan", (0.06, 0.06, 0.06), P, rough=0.8)
    for x, y in units:
        roof_unit(P, x, y, z4, m["trim"], fan, flat)
    flat_shade_caps(flat)
    if winter:
        snow = snow_mat(P)
        snow_cap("snowPent", P, 1.5, 4.9, 2.5, 5.7, z5 + 2.55, 0.15, snow, inset=0.05)
        snow_cap("snowTank", P, 3.8, 6.2, -9.0, -7.0, z4 + 2.0, 0.15, snow, inset=0.04)
        for x in stacks:
            snow_cap("snowStack", P, x - 0.8, x + 0.8, 4.3, 5.5, z5 + 1.45, 0.13, snow, inset=0.04)
        for x, y in units:
            snow_cap("snowUnit", P, x - 0.5, x + 0.5, y - 0.4, y + 0.4, z4 + 0.79, 0.12, snow)


# ---------- 細部の見本（APT_DETAIL） ----------
def add_detail(P, m, winter, n):
    """ベランダの仕切りの小口・洗濯物・室外機・屋上の物。今の部品には触らず、足すだけ"""
    full = DETAIL == "full"
    m.update({f"cloth_{k}": bmat(f"a_cloth_{k}", c, P, rough=0.95, spec=0.1) for k, c in CLOTH.items()})
    m["unit"] = bmat("a_unit", (0.60, 0.60, 0.57), P, rough=0.5)
    m["fan"] = bmat("a_unitfan", (0.16, 0.16, 0.16), P, rough=0.8)
    corner = turns.is_corner(n)
    if n in LOGGIA_ITEMS:
        x0, x1, y1, bays = (CO, CLX, CE, CLB) if corner else (-W / 2, W / 2, D / 2, BAYS)
        loggia_detail(P, m, x0, (x1 - x0) / bays, y1, bays, 1 if n % 4 == 0 else -1, chosen(LOGGIA_ITEMS[n], 2, full), full)
    for side, p, a, f, kind, color in chosen(WALL_ITEMS.get(n, ()), 4, full):
        wall_item(P, m, side, p, a, FL * f, kind, color)
    roof_detail(P, m, winter, n, corner, full)


def chosen(items, k, full):
    """full だけの物（種類 [k] の頭が +）を選り分ける"""
    return [t[:k] + (t[k].lstrip("+"),) + t[k + 1:] for t in items if full or t[k][0] != "+"]


def loggia_detail(P, m, x0, bay, y1, bays, near, items, full):
    """near: カメラに近い側（+1 = +x）。手前の物は奥の壁の near と逆の側を隠すので、仕切りの小口は near の側へ太らせ、窓に掛けない"""
    wide = 0.30 if full else 0.20
    for f in range(1, NF):
        for k in range(1, bays):
            a, b = sorted((x0 + bay * k - 0.07 * near, x0 + bay * k + (wide - 0.07) * near))
            box("finface", a, b, y1 - 0.22, y1 - 0.03, FL * f + 1.09, FL * (f + 1) - 0.19, m["wall"], parent=P)
    for f, i, kind, color in items:
        a, z = x0 + bay * (i + 0.5), FL * f
        if kind == "futon":
            futon(P, m, "+y", y1, a + 0.3 * near, z + 1.1, color, 0.15)
        elif kind == "wash":
            for k, c in enumerate(color.split()):   # 2 枚とも幅 3px より広く、すき間を空けない
                c0 = a - 0.3 * near - 0.72 + 0.72 * k
                box("wash", c0, c0 + 0.72, y1 - 0.5, y1 - 0.44 + 0.02 * k, z + (1.1 if k else 1.4), z + 2.2, m[f"cloth_{c}"], parent=P)
        else:   # 窓の脇の、奥の壁の中ほど（奥の壁は、上の階の床に隠れて下から 2.0m までしか見えない）
            hung_unit(P, m, "+y", y1 - BD, a - 1.3 * near, z + 1.3)


def futon(P, m, side, p, a, top, color, t):
    """腰壁（厚さ t、上端 top）に掛けた布団 1.2×0.75m。外へは 0.06m だけ"""
    wbox(P, side, p, a - 0.6, a + 0.6, -t - 0.06, 0.06, top - 0.02, top + 0.07, m[f"cloth_{color}"], name="futontop")
    wbox(P, side, p, a - 0.6, a + 0.6, 0.0, 0.06, top - 0.75, top - 0.01, m[f"cloth_{color}"], name="futon")


def hung_unit(P, m, side, p, a, z):
    """壁の金具に載せた室外機 0.84×0.36×0.62m。吹き出しは真っ黒にしない（縮小で黒い点に見える）"""
    wbox(P, side, p, a - 0.42, a + 0.42, 0.06, 0.42, z, z + 0.62, m["unit"], name="hac")
    wbox(P, side, p, a - 0.26, a + 0.18, 0.42, 0.44, z + 0.09, z + 0.53, m["fan"], name="hacfan")


def wall_item(P, m, side, p, a, z, kind, color):
    if kind == "ac":
        hung_unit(P, m, side, p, a, z + 0.02)
    elif kind == "futon":   # 窓の水切り（出 0.12m）の上から垂らす
        wbox(P, side, p, a - 0.55, a + 0.55, 0.0, 0.16, z + 0.1, z + 0.86, m[f"cloth_{color}"], name="futon")
    else:   # 張り出すベランダ（出 1.2m、笠木は 0.03m 外）の上端 1.19m
        q = p + (1.23 if side[0] == "+" else -1.23)
        futon(P, m, side, q, a, z + 1.19, color, 0.2)


def roof_detail(P, m, winter, n, corner, full):
    """屋上: 室外機・水槽の台の縁と管・防水の継ぎ目"""
    flat, snow = [], snow_mat(P) if winter else None
    if corner:
        z, tank = FL * CF4 + 0.08, (3.8, 6.2, -9.0, -7.0)
        units, zu = [(-1.2, 5.0)] if full else [], FL * CF5 + 0.08       # 4 階のテラスに今ある 2 台と合わせて 3
        seams = ((-6.4, -6.2, CN + 0.26, CE - 0.26, zu), (-1.4, -1.2, CN + 0.26, CE - 0.26, zu), (CN + 0.26, CE - 0.26, -2.6, -2.4, z))
    else:
        z = zu = H + 0.08
        tank = (2.8, 5.0, -3.6, -1.6)
        units = [(-1.6, 3.0), (1.0, 3.0)] + ([(8.2, -2.4)] if full else [])
        seams = tuple((x - 0.1, x + 0.1, -D / 2 + 0.26, D / 2 - 0.26, z) for x in (-5.4, 0.0, 5.7))
    for x, y in units:
        roof_unit(P, x, y, zu, m["trim"], m["fan"], flat)
        if winter:
            snow_cap("snowUnit", P, x - 0.5, x + 0.5, y - 0.4, y + 0.4, zu + 0.79, 0.12, snow)
    flat_shade_caps(flat)
    # 水槽: 台の下の広い縁と、日の当たる左に見える面（番号 2 は階段室に隠れるので右）を下りて短く走り、立ち上がりの箱に入る管（冬は横の管が雪の下）
    tx0, tx1, ty0, ty1 = tank
    box("tankcurb", tx0 - 0.5, tx1 + 0.5, ty0 - 0.5, ty1 + 0.5, z - 0.02, z + 0.2, m["gut"], parent=P)
    side = turns.seen(n)[1 if n == 2 else 0]
    p = {"+x": tx1, "-x": tx0, "+y": ty1, "-y": ty0}[side]
    lo, hi = (ty0, ty1) if side[1] == "x" else (tx0, tx1)
    a = (lo + hi) / 2
    wbox(P, side, p, a - 0.12, a + 0.12, 0.02, 0.26, z + 0.2, z + 1.7, m["gut"], name="tankpipe")
    wbox(P, side, p, a - 0.12, a + 0.12, 0.26, 1.0, z + 0.21, z + 0.42, m["gut"], name="tankrun")
    wbox(P, side, p, a - 0.3, a + 0.3, 0.9, 1.5, z - 0.01, z + 0.6, m["cap"], name="pipebox")
    if winter:
        wbox(P, side, p, a - 0.27, a + 0.27, 0.93, 1.47, z + 0.6, z + 0.7, snow, name="snowPipebox")
    # 継ぎ目: 屋上の面と同じむらで、色だけ薄く暗い帯（0.2m ≒ 1px）
    k = 0.80 if full else 0.88
    seam = bmat("a_seam", tuple(k * c for c in (0.19, 0.185, 0.17)), P, rough=0.85, noise=(0.8, 0.10), noise2=(0.35, 0.12, 0.44, 0.56))
    for x0, x1, y0, y1, zs in seams if full else seams[1:2]:
        box("seam", x0, x1, y0, y1, zs - 0.01, zs + 0.012, seam, parent=P)
