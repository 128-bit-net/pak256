"""長屋・テラスハウス（pak256_row_house）の Blender モデル。MIT License。

tools/blender/run.py が読む（docs/blender-art.md の「モデルの決まり」）。変種は summer（夏）と winter（冬。屋根に雪）と、
向きの番号を付けた summer_<n>・winter_<n>（n = 0〜7。回し方は turns.py。番号の無い名前は番号 0 と同じ）。
夜の灯り（窓の一部・玄関の上の段）は tools/lights.py。
- 大きさと位置は Blender にする前の PIL の絵（当時の draw_buildings.py の draw_row_house）と同じ: 幅 20m（x）× 奥行き 9m（y）、3 階建ての壁 9m、
  棟まで 2.0m（勾配の浅い切妻）、中心は原点。棟は x の向きで、画面の左の面（+y）が表（軒の側）、右の面（+x）が妻。
- 部品は戸建て（house_small.py）と同じ作り（parts.py・parts_house.py）。屋根は今の絵の灰色を瓦と同じ 0.5m の段で。
- 長屋らしさ: 表を 3 戸（6.67m ずつ）に分け、各戸の 1 階の左の柱間に戸（今の絵の戸の位置と同じ割り）。戸ごとに色を変え、
  小さな庇・踏み段・袖壁を付ける。戸と戸の間（戸境）に縦樋。各戸の窓の前に室外機と植え込み。窓は今の絵と同じ 3.33m の柱間。
- 冬は、屋根の雪だけ変える。壁・窓・庇・植え込みは夏と同じ（中庭の木には雪が載る）。
- 裏（-y）と裏側の妻（-x）は、番号 1〜3 だけに作る（番号 0 では見えない）。戸ごとに勝手口・台所の窓・室外機・排水の管、上の階に窓と浴室の小窓。
- 番号 4〜7 は角の形（L 字。corner_row）: 角を 45° に落とした面に角の戸、+y と +x の面に 1 戸ずつ、くぼんだ側は中庭（勝手口とバルコニー）。
  階数・階高・軒の高さ・屋根の勾配・柱間・色・部品は番号 0〜3 と同じ。
- 玄関の袖壁は、その番号で戸を隠さない側（カメラから遠い側）に付ける（番号 1・5・7 で、道の側の面が画面の右や左へ回ると、左の袖壁が戸を隠した）。
"""
import random

import bpy

import parts_apartment_2 as A2
import turns

from common import box
from parts import ac_unit, bmat, prism, shrub, wbox, window_cur
from parts_corner import S22, C22, gable_roof as gable_roof_apart, outset, place, poly, roof_l
from parts_house import CURTAINS, balcony, gable_roof, gable_vent, lit_glass, lit_step, porch, roof_snow, stains, window

CELL = 256
ORIGIN_Y = 192
VARIANTS = turns.variants(("summer", "winter"))

W, D, H, RH = 20.0, 9.0, 9.0, 2.0
OV, EAVE = 0.45, 0.5
PITCH = 0.5
WIN_W, WIN_H = 1.2, 1.5
FLOORS = (0.95, 3.85, 6.75)             # 窓の下端（階高 3m）
UNITS = 3                               # 戸の数
BAY = W / 6                             # 柱間（今の絵の窓の間隔。6 つの窓）
# 戸ごとの色（木・深緑・紺。線形）
DOOR_COLORS = ((0.22, 0.11, 0.05), (0.05, 0.12, 0.075), (0.055, 0.075, 0.14))
# 夜に点く窓 {(面, 階, 柱間か窓): 灯り}（見える 21 のうち 4 つ）。戸ごとに 1 部屋と、角の戸の妻の側の 1 部屋。
# 左右のガラスが両方見える窓（カーテンが無いか、両端だけ）を選ぶ。片側だけのカーテンの窓は、光る所が等倍で幅 1px の縦線になり、上だけの窓は小さな点になる（#1004）
LIT = {("+y", 2, 0): "warm_dim", ("+y", 2, 2): "warm", ("+y", 1, 5): "warm", ("+x", 2, 1): "warm_dim"}
LIT_DOORS = (0, 2)                      # 玄関の灯りが点く戸（中の戸は消えている）
# 裏の面と裏側の妻（番号 1〜3）。どの番号でも、見える 2 つの面で番号 0 と同じ 4 部屋になる
LIT_BACK = {("-y", 2, 4): "warm_dim", ("-y", 1, 0): "warm", ("-y", 0, 2): "warm", ("-x", 1, 0): "warm_dim"}
LIT_BACK_DOOR = 2                       # 灯りの点く勝手口（戸の番号）

# 角の形（番号 4〜7。L 字）。道の側の面・妻の面・棟の奥行きの半分・棟の交点・くぼんだ角（中庭）。x と y で同じ
CE, CO, CHALF = 7.4, -8.1, 3.7
CJ, CN = CE - CHALF, CE - 2 * CHALF
CCUT = CE - 2 * CHALF * S22 / (S22 + C22)   # 45° に落とした角の、+y の面・+x の面の端
CBAY = (CCUT - CO) / 4                  # 柱間（番号 0〜3 と同じ約 3.33m）
CBAYS = [CO + CBAY * (i + 0.5) for i in range(4)]
CDOOR = 1                               # +y・+x の面の、戸のある柱間
CYARD = (-6.35, -3.25)                  # 中庭の側の柱間（中心）
# 夜の灯り。番号 4 は +y・+x に 2 部屋ずつ、5〜7 は見える面を合わせて 4 部屋（5 と 7 は道の側の 2 と、妻と中庭に 1 ずつ）
LIT_CORNER = {("+y", 2, 0): "warm_dim", ("+y", 1, 3): "warm", ("+x", 2, 2): "warm", ("+x", 1, 0): "warm_dim",
              ("-x", 1, 1): "warm", ("-y", 2, 0): "warm_dim", ("yard-y", 2, 0): "warm", ("yard-x", 2, 0): "warm"}


def build(variant):
    season, n = turns.split(variant)
    P = bpy.data.objects.new("row_house", None)
    bpy.context.scene.collection.objects.link(P)
    (corner_row if turns.is_corner(n) else straight_row)(P, season, n)
    return turns.turn(P, n)


def materials(P, wall=(0.82, 0.60, 0.40)):
    """材質。色は今の絵の壁 (222,196,168)・屋根 (96,90,96) に寄せた。汚れは地面から 0.4〜1.4m だけ"""
    m = {
        "wall": bmat("plaster", wall, P, rough=0.92, spec=0.15, noise=(2.2, 0.06), bump=(60, 0.12),
                     streak=(1.6, 0.07), grime=(0.18, 0.4, 1.4)),
        "stone": bmat("plinth", (0.30, 0.29, 0.27), P, rough=0.95, noise=(6, 0.1), bump=(60, 0.3)),
        "trim": bmat("trim", (0.75, 0.74, 0.70), P, rough=0.55),
        "sash": bmat("sash", (0.42, 0.42, 0.40), P, rough=0.35, metal=0.6),
        "g_lo": bmat("hglass_lo", (0.05, 0.075, 0.10), P, rough=0.08, spec=0.5),
        "g_hi": bmat("hglass_hi", (0.16, 0.21, 0.27), P, rough=0.08, spec=0.5),
        "curtain": bmat("curtain", (0.62, 0.56, 0.44), P, rough=0.9),
        "dark": bmat("ventdark", (0.04, 0.04, 0.045), P, rough=0.8),
        "acb": bmat("acbody", (0.70, 0.70, 0.67), P, rough=0.5),
        "acf": bmat("acfan", (0.06, 0.06, 0.06), P, rough=0.8),
        "leaf": bmat("leaf", (0.07, 0.15, 0.045), P, rough=0.9, noise=(8, 0.25), bump=(25, 0.6)),
        "roof": (bmat("rooftile", (0.13, 0.115, 0.13), P, rough=0.6, spec=0.3, noise=(2.5, 0.10), bump=(30, 0.25)),
                 bmat("tilebutt", (0.035, 0.03, 0.035), P, rough=0.8),
                 bmat("fascia", (0.62, 0.60, 0.56), P, rough=0.6),
                 bmat("gutter", (0.30, 0.28, 0.26), P, rough=0.5, spec=0.4)),
    }
    for k, c in enumerate(DOOR_COLORS):
        m[f"door{k}"] = bmat(f"door{k}", c, P, rough=0.55, noise=(20, 0.12))
    return m


def straight_row(P, season, n):
    """番号 0〜3 の形（正面 +y）。番号 0 の画素を変えないよう、裏の部品と、重なる面をずらした屋根は番号 1〜3 だけ"""
    back = n > 0
    x0, x1, y0, y1 = -W / 2, W / 2, -D / 2, D / 2

    m = materials(P)
    box("plinth", x0 - 0.04, x1 + 0.04, y0 - 0.04, y1 + 0.04, 0, 0.44 if back else 0.45, m["stone"], parent=P)
    box("wall", x0, x1, y0, y1, 0.4, H, m["wall"], parent=P)
    prism("gable", x0, x1, y0, y1, H, H + RH, m["wall"], P)

    # 屋根。縦樋は両端と戸境（3 戸の境）
    bounds = [x0 + BAY * 2 * k for k in range(1, UNITS)]
    ds = (x0 + 0.25, *bounds, x1 - 0.25)
    if back:
        ym, ze, zr = gable_roof_apart(P, x0, x1, y0, y1, H, RH, OV, EAVE, PITCH, m["roof"], ds)
    else:
        ym, ze, zr = gable_roof(P, x0, x1, y0, y1, H, RH, OV, EAVE, PITCH, *m["roof"], ds)

    bays = [x0 + BAY * (i + 0.5) for i in range(6)]
    wins = []
    # 表（+y）: 1 階は各戸の左の柱間が戸、右が窓。2・3 階は 6 つの柱間に窓
    for fl, zb in enumerate(FLOORS):
        for i, a in enumerate(bays):
            if fl == 0 and i % 2 == 0:
                continue
            window(P, "+y", y1, a, zb, WIN_W, WIN_H, m, 1000 + 10 * fl + i, LIT.get(("+y", fl, i)))
            wins.append(("+y", y1, a, zb, WIN_W))
    # 妻（+x）: 各階 2 つ
    for fl, zb in enumerate(FLOORS):
        for i, a in enumerate((-2.25, 2.25)):
            window(P, "+x", x1, a, zb, WIN_W, WIN_H, m, 3000 + 10 * fl + i, LIT.get(("+x", fl, i)))
            wins.append(("+x", x1, a, zb, WIN_W))
    gable_vent(P, "+x", x1, 0.0, H + 0.55, m["trim"], m["dark"])

    # 戸（各戸の左の柱間）: 戸ごとの色、庇（1.5m 幅・出 0.8m）、袖壁は戸境の側（左）
    wing = -(turns.near_end(n, "+y") or 1)
    for k in range(UNITS):
        ad = bays[2 * k]
        porch(P, "+y", y1, ad, m, m[f"door{k}"], wing=wing, canopy=(0.75, 0.8), lit=k in LIT_DOORS)
        ac_unit(P, "+y", y1, ad + 1.75, m["acb"], m["acf"])
        shrub(P, bays[2 * k + 1], y1 + 0.55, 0.55, 0.85, m["leaf"], 60 + k)
    # 妻の前の植え込み
    for j, sy in enumerate((-3.4, 0.0)):
        shrub(P, x1 + 0.55, sy, 0.5, 0.8, m["leaf"], 70 + j)

    stains(P, wins, (("+y", y1, bays[1] + 1.4, 4.6, 5.6, 0.45), ("+y", y1, 2.83, 1.0, 2.2, 0.3),
                     ("+x", x1, 0.3, 1.2, 2.8, 0.55), ("+x", x1, -0.4, 6.1, 6.6, 0.4)))

    if back:
        back_side(P, m, x0, y0, bays)
    if season == "winter":
        if back:
            A2.gable_snow(P, x0, x1, y0, y1, OV, EAVE, PITCH, ym, ze, zr)
        else:
            roof_snow(P, x0, x1, y0, y1, OV, EAVE, PITCH, ym, ze, zr)


# ---------- 裏の部品（番号 1〜7） ----------
def open_seed(seed):
    """灯す窓の種: 左右のガラスが両方見えるカーテンの掛け方（open・both）になる種を、seed から順に探す（#1004）"""
    while CURTAINS[random.Random(seed).randrange(len(CURTAINS))] not in ("open", "both"):
        seed += 7001
    return seed


def room(P, m, wins, side, p, a, fl, seed, lit=None):
    """部屋の窓（番号 0 と同じ大きさ）。wins に、染みを付ける窓を足す"""
    window(P, side, p, a, FLOORS[fl], WIN_W, WIN_H, m, open_seed(seed) if lit else seed, lit)
    wins.append((side, p, a, FLOORS[fl], WIN_W))


def bath_window(P, m, wins, side, p, a, fl):
    """浴室の小窓（すりガラスの明るい面だけ。0.7×0.7m）"""
    z = FLOORS[fl] + 0.7
    window_cur(P, side, p, a, z, 0.7, 0.7, m["sash"], m["g_hi"], m["g_hi"], m["trim"], "open", m["curtain"])
    wins.append((side, p, a, z, 0.7))


def back_door(P, m, side, p, a, door, lit=False):
    """勝手口: 戸 0.8×2.0m・白い枠・明かり取り・小庇（出 0.6m）・踏み段（0.44m。玄関の下の段と上の段の間は作らない）"""
    wbox(P, side, p, a - 0.55, a + 0.55, -0.02, 0.08, 0.4, 2.6, m["trim"], name="bdframe")
    wbox(P, side, p, a - 0.42, a + 0.42, -0.06, 0.1, 0.45, 2.47, door, name="bdoor")
    wbox(P, side, p, a - 0.24, a + 0.24, -0.06, 0.12, 1.5, 2.25, m["g_hi"], name="bdglass")
    wbox(P, side, p, a - 0.8, a + 0.8, -0.02, 0.65, 2.78, 2.94, m["trim"], name="bdcanopy")
    before = set(P.children)
    wbox(P, side, p, a - 0.65, a + 0.65, 0.0, 0.62, 0.0, 0.38, m["stone"], name="bdstep")
    if lit:
        lit_step(P, before, side, p, a, m["stone"])


def pipe(P, m, side, p, a, z1=7.9):
    """浴室と台所の排水の管: 壁に沿う縦の管と、上の階ごとの受けの箱"""
    wbox(P, side, p, a - 0.08, a + 0.08, 0.03, 0.18, 0.3, z1, m["roof"][3], name="pipe")
    for z in (4.0, 6.9):
        wbox(P, side, p, a - 0.16, a + 0.16, 0.02, 0.24, z, z + 0.3, m["roof"][3], name="pipebox")


def meters(P, m, side, p, a):
    """電気とガスの計器の箱（0.62×0.85m。明るい灰に暗い窓）"""
    wbox(P, side, p, a - 0.31, a + 0.31, 0.0, 0.2, 1.05, 1.9, m["acb"], name="meter")
    wbox(P, side, p, a - 0.17, a + 0.17, 0.0, 0.22, 1.45, 1.75, m["acf"], name="meterwin")


def back_side(P, m, x0, y0, bays):
    """番号 1〜3 の裏の面（-y）と裏側の妻（-x）。戸ごとに、左の柱間が台所と部屋、右の柱間が勝手口と浴室"""
    wins = []
    for k in range(UNITS):
        ak, ab = bays[2 * k], bays[2 * k + 1]
        for fl in range(3):
            room(P, m, wins, "-y", y0, ak, fl, 2000 + 10 * fl + 2 * k, LIT_BACK.get(("-y", fl, 2 * k)))
            if fl:
                bath_window(P, m, wins, "-y", y0, ab, fl)
        back_door(P, m, "-y", y0, ab, m[f"door{k}"], lit=k == LIT_BACK_DOOR)
        ac_unit(P, "-y", y0, ak + 1.45, m["acb"], m["acf"])
        pipe(P, m, "-y", y0, ab - 0.85)
        shrub(P, ak, y0 - 0.55, 0.5, 0.8, m["leaf"], 90 + k)
    for fl in range(3):
        for i, a in enumerate((-2.25, 2.25)):
            room(P, m, wins, "-x", x0, a, fl, 4000 + 10 * fl + i, LIT_BACK.get(("-x", fl, i)))
    gable_vent(P, "-x", x0, 0.0, H + 0.55, m["trim"], m["dark"])
    meters(P, m, "-x", x0, 0.2)
    for j, sy in enumerate((3.4, -1.2)):
        shrub(P, x0 - 0.55, sy, 0.5, 0.8, m["leaf"], 95 + j)
    stains(P, wins, (("-y", y0, bays[1] + 0.3, 5.5, 6.2, 0.4), ("-y", y0, bays[4] + 1.35, 6.2, 7.3, 0.35), ("-y", y0, bays[2] - 1.1, 1.2, 2.4, 0.35),
                     ("-x", x0, -0.2, 5.9, 6.8, 0.5), ("-x", x0, 0.5, 3.2, 3.8, 0.4)))


# ---------- 角の形（番号 4〜7） ----------
def corner_row(P, season, n):
    """角に沿う L 字の長屋。番号 4 の向き（+y と +x が道）で作る"""
    m = materials(P, wall=(0.51, 0.60, 0.47))   # 角の土地の棟は薄い灰緑の壁（#1120。番号 0〜3 と別の棟に見せる）
    winter = season == "winter"
    plan = [(CO, CN), (CN, CN), (CN, CO), (CE, CO), (CE, CCUT), (CCUT, CE), (CO, CE)]
    poly("plinth", outset(plan, 0.04), 0, 0.44, m["stone"], P)
    poly("wall", plan, 0.4, H, m["wall"], P)
    ds = (CO - CJ + 0.25, CO + 2 * CBAY - CJ, CCUT - CJ - 0.22)     # 端・戸境・角の戸との境
    roof_l(P, CJ, CHALF, H, RH * CHALF / (D / 2), CJ - CO, OV, EAVE, PITCH, m["roof"], m["wall"], ds, winter)

    wins = []
    # 道の側の 2 面: 番号 0 の表と同じ作り（戸・室外機・窓の下の植え込み）
    for k, side in enumerate(("+y", "+x")):
        for fl in range(3):
            for i, a in enumerate(CBAYS):
                if fl or i != CDOOR:
                    room(P, m, wins, side, CE, a, fl, 1000 + 300 * k + 10 * fl + i, LIT_CORNER.get((side, fl, i)))
        ad = CBAYS[CDOOR]
        porch(P, side, CE, ad, m, m[f"door{2 * k}"], wing=-(turns.near_end(n, side) or 1), canopy=(0.75, 0.8), lit=k == 1)
        ac_unit(P, side, CE, ad + 1.75, m["acb"], m["acf"])
        for i in (0, 2, 3):
            q = (CBAYS[i] + (0.25 if i == 2 else 0), CE + 0.55)
            shrub(P, *(q[::-1] if k else q), 0.55, 0.85, m["leaf"], 60 + 5 * k + i)
    # 妻の 2 面
    for k, side in enumerate(("-x", "-y")):
        for fl in range(3):
            for i, a in enumerate((CJ - 1.8, CJ + 1.8)):
                room(P, m, wins, side, CO, a, fl, 2000 + 300 * k + 10 * fl + i, LIT_CORNER.get((side, fl, i)))
        gable_vent(P, side, CO, CJ, H + 0.4, m["trim"], m["dark"])
        meters(P, m, side, CO, CJ)
        for i, a in enumerate((CJ - 1.7, CJ + 1.9)):
            q = (CO - 0.55, a)
            shrub(P, *(q[::-1] if k else q), 0.5, 0.8, m["leaf"], 80 + 5 * k + i)
    # 中庭の側の 2 面: 1 階は勝手口と台所の窓、上の階はバルコニーと掃き出し窓（ガラスは明るい側だけ。art-style.md の 2.6）
    pale = dict(m, g_lo=m["g_hi"])
    a0, a1 = CYARD
    for k, side in enumerate(("-y", "-x")):
        for fl in (1, 2):
            z = FLOORS[fl] - 0.55
            for i, a in enumerate(CYARD):
                lit, seed = LIT_CORNER.get(("yard" + side, fl, i)), 3000 + 300 * k + 10 * fl + i
                before = set(P.children)
                window(P, side, CN, a, z, 1.5, 2.0, pale, open_seed(seed) if lit else seed)
                if lit:                                     # 腰壁に隠れる下の 0.5m は光らせない
                    kind = CURTAINS[random.Random(open_seed(seed)).randrange(len(CURTAINS))]
                    lit_glass(P, before, side, a, z + 0.5, 1.5, 1.5, m["g_hi"], m["g_hi"], m["sash"], kind, lit)
            balcony(P, side, CN, a0 - 1.15, a1 + 1.15, 1.0, z - 0.2, m["trim"], m["wall"], m["trim"])
        back_door(P, m, side, CN, a0, m[f"door{2 * k}"], lit=k == 0)
        room(P, m, wins, side, CN, a1, 0, 3100 + k)
        ac_unit(P, side, CN, (a0 + a1) / 2, m["acb"], m["acf"])
    stains(P, wins, (("+y", CE, CBAYS[2] + 1.5, 4.4, 5.6, 0.4), ("+x", CE, CBAYS[1] + 1.2, 6.2, 7.3, 0.35), ("-x", CO, CJ - 0.1, 5.9, 6.8, 0.5),
                     ("-y", CO, CJ + 0.1, 3.2, 4.2, 0.45)))

    # 45° に落とした面: 角の戸（広い庇と 2 本の柱、両脇に縦長の窓）と、上の 2 階に広い窓
    before = set(P.children)
    porch(P, "+y", CHALF, 0.0, m, m["door1"], wing=0, canopy=(1.4, 1.25), lit=True)
    wbox(P, "+y", CHALF, -1.46, 1.46, 1.17, 1.31, 2.84, 3.12, m["trim"], name="canopyedge")
    wbox(P, "+y", CHALF, -1.43, 1.43, 0.0, 1.32, 0.0, 0.16, m["stone"], name="porchbase")
    for s in (-1, 1):
        wbox(P, "+y", CHALF, s * 1.22 - 0.1, s * 1.22 + 0.1, 0.98, 1.15, 0.0, 2.92, m["trim"], name="post")
        wbox(P, "+y", CHALF, s * 1.0 - 0.24, s * 1.0 + 0.24, -0.02, 0.07, 0.95, 2.55, m["trim"], name="sideframe")
        wbox(P, "+y", CHALF, s * 1.0 - 0.14, s * 1.0 + 0.14, -0.02, 0.09, 1.07, 2.43, m["g_lo"], name="sideglass")
    front = [("+y", CHALF, 0.0, FLOORS[fl], 1.7) for fl in (1, 2)]
    for fl in (1, 2):
        window(P, "+y", CHALF, 0.0, FLOORS[fl], 1.7, WIN_H, m, 5001 + 3 * fl)
    stains(P, front, ())
    place(P, before, (CJ, CJ), 45)

    # 中庭の木（番号 6 で建物の手前に来るので、敷地でなく建物の側に置く）
    m["trunk"] = bmat("h_trunk", (0.15, 0.10, 0.062), P, rough=0.95)
    for k, c in enumerate(((0.095, 0.185, 0.050), (0.125, 0.225, 0.062))):
        m[f"leaf{k}"] = bmat(f"h_leaf{k}", c, P, rough=0.9, spec=0.12, noise=(1.6, 0.22), bump=(5, 0.6))
    A2.tree(P, m, -6.9, -6.7, 3.3, 1.35, 31)     # これより高い・奥だと、番号 4 で屋根の谷の上に葉の先が出る
    if winter:
        A2.snowy_leaves(P, m)
