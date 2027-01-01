"""空港のターミナル（#1450）の形: 水平の窓の帯と薄い庇の 1960 年代の形。ウイング wing と本館のホール hall。MIT License。"""
from parts_term import BAY, BY, DH, DW, FY, HFY, HH, HW, HX, light_mat
import parts_finish as O

R0, R1 = 5.25, 7.25     # 2 階の窓の帯の高さ
SHEEN = (9.2,)          # 翼の窓の映り込みは 1 升に 1 組（並べたときに縞に見せない）
HALL_SHEEN = (2.2, 10.2)


def wing(s, x0, x1, ends, kinds, doors, night, bags=True, sheen=SHEEN):
    """翼の形の区間 x0〜x1。ends = 升の端の側。kinds = 裏の 1 階の区画（x0 から 3.3m ごと）、doors = 表の戸の中心。
    night = 窓の灯りの並び（表の 1 階・表の 2 階・裏の 2 階。P.NIGHT の文字を窓 1 枚に 1 つ）。升の端の窓は同じ明るさにして、継ぎ目を見せない。
    sheen = 空の映り込みの組が始まる窓の番号。bags = 裏の 1 階の荷物の口と戸の横の窓に、夜の灯りを付けるか。"""
    on, b = s.on, s.b
    e0, e1 = x0 + (0.3 if -1 in ends else 0), x1 - (0.3 if 1 in ends else 0)
    n = round((x1 - x0) / BAY)
    O.core1(s, e0, e1, x0, FY + 0.35, BY - 1.9, kinds, BAY)
    b(e0, e1, FY + 0.35, BY - 0.35, 4.2, DW - 0.35, "plaster", name="core2")
    # ---- 表 ----
    on("-y", FY, x0, x1, -0.4, 0.05, 0.0, 0.5, "base", "plinth")
    s.glaze("-y", FY, x0, x1, 0.5, 3.75, night[0], sheen=sheen)
    for d in doors:
        s.entrance("-y", FY, d, 2.9, 2.5, 3)
    on("-y", FY, x0, x1, -0.4, 0.0, 3.75, 4.45, "plaster", "band")
    on("-y", FY, x0, x1, -0.4, -0.05, 4.45, R0, "teal", "spandrel")
    s.glaze("-y", FY, x0, x1, R0, R1, night[1], sheen=sheen)
    on("-y", FY, x0, x1, -0.4, 0.0, R1, 7.6, "plaster", "band2")
    on("-y", FY, x0, x1, -0.4, 0.55, 7.42, 7.66, "coping", "eave")
    on("-y", FY, x0, x1, -0.42, 0.0, 7.66, HW - 0.12, "plaster", "parapet")
    on("-y", FY, x0, x1, -0.48, 0.08, HW - 0.12, HW, "coping", "coping")
    # ---- 裏 ----
    for i, k in enumerate(kinds):
        s.bag_bay(x0 + i * BAY, x0 + (i + 1) * BAY, k, 4.1, lit=bags)
    for i in range(0, n + 1, 2):
        c = x0 + i * BAY
        on("+y", BY, max(x0 + 0.02, c - 0.28), min(x1 - 0.02, c + 0.28), -1.95, -0.1, 0.0, 4.2, "plaster", "pier")
    on("+y", BY, x0, x1, -1.95, 0.0, 4.05, 4.5, "coping", "slabedge")
    on("+y", BY, x0, x1, -0.4, -0.08, 4.5, R0 - 0.2, "teal", "spandrel")
    s.glaze("+y", BY, x0, x1, R0 - 0.2, R1 + 0.1, night[2], sheen=sheen)
    on("+y", BY, x0, x1, -0.4, -0.02, R1 + 0.1, HW - 0.12, "plaster", "parapet")
    on("+y", BY, x0, x1, -0.4, 0.03, 7.5, 7.7, "coping", "eave")
    on("+y", BY, x0, x1, -0.48, 0.03, HW - 0.12, HW, "coping", "coping")
    for i, k in enumerate(kinds):                       # 荷物の口の上の短い庇（会社の色の縁）
        if k in ("belt", "cart"):
            a = x0 + i * BAY
            s.company(on("+y", BY, a + 0.32, a + BAY - 0.32, -0.3, 0.04, 3.72, 4.08, "under", "bagfascia"))
    # ---- 庇 ----
    b(x0 - (O.LIP if -1 in ends else 0), x1 + (O.LIP if 1 in ends else 0), FY - 3.3, FY - 0.02, 3.92, 4.10, "slabtop", name="canopy")   # LIP は屋根の板と同じ
    b(x0, x1, FY - 3.3, FY - 0.02, 3.84, 3.92, "soffit", name="soffit")
    s.company(b(x0, x1, FY - 3.52, FY - 3.3, 3.78, 4.14, "under", name="fascia"), only="h_under")
    for i in range(1, n, 2):
        x = x0 + i * BAY
        b(x - 0.13, x + 0.13, FY - 3.0, FY - 2.74, 0.1, 3.86, "tframe", name="post")
    # ---- 端の妻 ----
    for sg in ends:
        s.end(lambda: end(s, sg, x1 if sg > 0 else x0))
    s.deck(x0, x1, FY + 0.35, BY - 0.35, DW, "deckA", ends)
    O.drift(s, x0, x1, FY + 0.40, BY - 0.40, DW + 0.24, HW + 0.12, ends)
    if s.winter:
        for y0, y1 in ((FY - 0.02, FY + 0.42), (BY - 0.42, BY)):
            b(x0, x1, y0, y1, HW - 0.02, HW + 0.15, "snow", name="copingsnow")


def end(s, sg, x):
    """端の妻: 2 階の窓の帯を回し、1 階は白い壁に戸と高い窓。上の端は屋根の板。"""
    side = "+x" if sg > 0 else "-x"
    y0, y1 = FY + 0.4, BY - 0.4

    def on(*a):
        return s.on(side, x, *a)

    on(FY - 0.02, BY - 0.13, -0.3, 0.012, 0.0, 0.5, "base", "endbase")
    # 表のガラスと 2 階の窓の前に出さない（出すと、並べた継ぎ目の窓の帯に白い縦の線が残る）
    on(FY + 0.42, BY - 0.13, -0.3, -0.004, 0.5, 4.45, "plaster", "endwall")
    on(FY + 0.03, FY + 0.42, -0.3, -0.004, 3.75, 4.45, "plaster", "endwall")
    on(y0, y1, -0.3, -0.05, 4.45, R0, "teal", "endspan")
    s.glaze(side, x, y0, y1, R0, R1, "mww..mmm" if sg > 0 else "mmddmwwm", d=-0.2, out=-0.10)
    on(y0, y1, -0.3, -0.004, R1, DW - 0.35, "plaster", "endband")
    for q0, q1 in ((FY + 0.03, y0), (y1, BY - 0.05)):
        on(q0, q1, -0.3, -0.004, R1 + 0.1, HW - 0.13, "plaster", "endcorner")
    c = 7.6
    on(c - 0.85, c + 0.85, -0.1, 0.0, 0.0, 2.75, "dframe", "enddoorframe")
    on(c - 0.68, c + 0.68, -0.05, 0.003, 0.1, 2.55, "teal", "enddoor")
    for a in (1.2, 3.6):
        on(a - 0.95, a + 0.95, -0.1, 0.0, 1.9, 3.3, "tframe", "endwinframe")
        on(a - 0.80, a + 0.80, -0.05, 0.003, 2.05, 3.15, light_mat(s.m["g1"], "warm"), "endwin")


def wing_roof(s, x0):
    """翼 1 升の屋根の設備。同じ絵が何升も並ぶので、大きい物は空調とダクトの 1 組と天窓 1 列だけにし、升の片側に寄せて、残りは空ける。"""
    z = DW
    O.drains(s, O.WING_DRAINS, z)
    s.ahu(x0 + 5.4, 8.9, z, 4.2, 2.3, 1.75, 2)
    s.duct(x0 + 7.5, x0 + 11.0, 8.5, 9.3, z)
    s.duct(x0 + 10.2, x0 + 11.0, 5.4, 8.5, z)
    s.monitor(x0 + 12.4, x0 + 18.6, 4.4, 6.6, z, 5)
    s.hatch(x0 + 15.6, 10.6, z)
    s.vent(x0 + 3.2, 3.0, z, 0.42, 0.8)


def hall(s):
    b, on = s.b, s.on
    X = HX
    b(-X + 0.35, X - 0.35, HFY + 0.35, BY - 0.35, 4.2, DH - 0.4, "plaster", name="core2")
    # ---- 表: 全面のガラスと太い横の帯 ----
    on("-y", HFY, -X, X, -0.4, 0.05, 0.0, 0.5, "base", "plinth")
    s.glaze("-y", HFY, -X + 0.5, X - 0.5, 0.5, 4.0, "w" * 14, sheen=HALL_SHEEN)
    s.glaze("-y", HFY, -X + 0.5, X - 0.5, 4.5, 7.7, "wwmmwwwwwwwwmm", split=0.5, sheen=HALL_SHEEN)
    s.glaze("-y", HFY, -X + 0.5, X - 0.5, 8.05, 11.0, "mmmmwwwwwmmwww", split=0.45, sheen=HALL_SHEEN)
    for z0, z1, o in ((4.0, 4.5, 0.1), (7.6, 8.1, 0.34), (11.0, 11.5, 0.2)):
        on("-y", HFY, -X, X, -0.4, o, z0, z1, "coping", "hband")
    for x in (-X, X - 0.5):
        on("-y", HFY, x, x + 0.5, -0.4, 0.13, 0.0, 11.5, "plaster", "hcorner")
    for d in (-7.0, 0.0, 7.0):
        s.entrance("-y", HFY, d, 4.2, 2.7, 4)
    # ---- 裏 ----
    kinds = ("roll", "cart", "belt", "roll", "staff", "belt", "roll", "rolluld")
    w = 2 * X / 8
    O.core1(s, -X + 0.35, X - 0.35, -X, HFY + 0.35, BY - 1.9, kinds, w)
    for i, k in enumerate(kinds):
        s.bag_bay(-X + i * w, -X + (i + 1) * w, k, 4.1, lit=i in (1, 5))   # 夜の灯りは、離れた 2 つの口だけ
        if k in ("belt", "cart"):
            s.company(on("+y", BY, -X + i * w + 0.32, -X + (i + 1) * w - 0.32, -0.3, 0.04, 3.72, 4.08, "under", "bagfascia"))
    for i in range(0, 9, 2):
        c = -X + i * w
        on("+y", BY, max(-X, c - 0.3), min(X, c + 0.3), -1.95, -0.1, 0.0, 4.2, "plaster", "pier")
    on("+y", BY, -X, X, -1.95, 0.02, 4.05, 4.5, "coping", "slabedge")
    s.glaze("+y", BY, -X + 0.5, X - 0.5, 5.0, 7.9, "w" * 14, split=0.5, sheen=HALL_SHEEN)
    s.glaze("+y", BY, -X + 0.5, X - 0.5, 8.3, 11.0, "wwwwmmwwwwwwmm", split=0.45, sheen=HALL_SHEEN)
    on("+y", BY, -X + 0.5, X - 0.5, -0.4, -0.08, 4.5, 5.0, "teal", "hspan")
    for z0, z1 in ((7.9, 8.3), (11.0, 11.5)):
        on("+y", BY, -X, X, -0.4, 0.02, z0, z1, "coping", "hband")
    for x in (-X, X - 0.5):
        on("+y", BY, x, x + 0.5, -0.4, 0.03, 4.2, 11.5, "plaster", "hcorner")
    # ---- 横の面（翼の屋根の上） ----
    for side, p in (("+x", X), ("-x", -X)):
        on(side, p, HFY + 0.4, BY - 0.4, -0.4, 0.0, 0.0, 9.35, "plaster", "sidewall")
        s.glaze(side, p, HFY + 0.4, BY - 0.4, 9.35, 11.0, "m" * 8, split=0.5)
        on(side, p, HFY + 0.4, BY - 0.4, -0.4, 0.0, 11.0, 11.5, "coping", "sideband")
    # ---- 薄い屋根: 奥まった暗い帯の上に、外へ出る板 ----
    b(-X + 0.3, X - 0.3, HFY + 0.3, BY - 0.45, 11.45, 12.0, "dframe", name="shadowgap")
    rx, ry0 = X + 0.85, HFY - 1.9
    b(-rx + 0.02, rx - 0.02, ry0 + 0.02, BY - 0.02, 11.95, 12.05, "soffit", name="roofsoffit")
    b(-rx + 0.3, rx - 0.3, ry0 + 0.3, BY - 0.3, 12.05, DH, "hallA", name="hallroof")
    for r in ((-rx, rx, ry0, ry0 + 0.4), (-rx, rx, BY - 0.4, BY), (-rx, -rx + 0.4, ry0 + 0.4, BY - 0.4), (rx - 0.4, rx, ry0 + 0.4, BY - 0.4)):
        b(*r, 11.98, HH - 0.2, "coping", name="halledge")
        if s.winter:
            b(*r, HH - 0.22, HH - 0.04, "snow", name="edgesnow")
    if s.winter:
        b(-rx + 0.35, rx - 0.35, ry0 + 0.35, BY - 0.35, DH - 0.02, DH + 0.2, "snowhall", name="hallsnow")
        O.drift(s, -rx + 0.38, rx - 0.38, ry0 + 0.38, BY - 0.38, DH + 0.2, HH - 0.02)
    # 屋根の上: 一段高い明かり取り（薄い板をもう 1 枚）と設備
    z = DH
    O.drains(s, O.HALL_DRAINS, z)
    b(-7.6, 3.6, 0.4, 6.0, z - 0.02, z + 0.35, "coping", name="lanternbase")
    b(-7.3, 3.3, 0.7, 5.7, z + 0.3, z + 1.5, "g1", name="lanterncore")
    for side, p, a0, a1, n in (("+y", 5.8, -7.4, 3.4, 8), ("-y", 0.6, -7.4, 3.4, 8), ("+x", 3.4, 0.6, 5.8, 4), ("-x", -7.4, 0.6, 5.8, 4)):
        s.glaze(side, p, a0, a1, z + 0.35, z + 1.45, "w" * n, d=-0.08, frame="tframe", bar=0.17, out=0.05, rail=False)
    b(-8.2, 4.2, -0.2, 6.6, z + 1.45, z + 1.72, "slabtop", name="lanternroof")
    s.snowcap(-8.2, 4.2, -0.2, 6.6, z + 1.72, 0.22, 0.0)
    s.ahu(8.6, 8.9, z, 5.0, 2.6, 1.9, 2)
    s.duct(5.2, 6.1, 8.4, 9.4, z)
    s.duct(4.4, 5.2, 6.9, 9.4, z)
    s.ahu(9.2, 1.4, z, 2.6, 2.0, 1.4, 1, "unit2")
    s.hatch(-10.8, 9.6, z, 1.5)
    s.vent(-5.2, 9.8, z, 0.5, 0.9)
    s.vent(-3.2, 9.0, z, 0.5, 0.9)
    s.vent(12.0, 4.6, z, 0.45, 0.8)
    s.pads(((-10.8, 8.4), (-10.8, 2.0)), z)
    s.pads(((-9.6, 7.9), (2.8, 7.9)), z)
    # ---- 表の大きい庇 ----
    c0, c1, cy = -11.0, 11.0, -9.0
    b(c0, c1, cy, HFY - 0.15, 4.62, 4.84, "slabtop", name="porte")
    b(c0, c1, cy, HFY - 0.15, 4.5, 4.62, "soffit", name="portesoffit")
    for r in ((c0 - 0.25, c1 + 0.25, cy - 0.25, cy), (c0 - 0.25, c0, cy, HFY - 0.15), (c1, c1 + 0.25, cy, HFY - 0.15)):
        s.company(b(*r, 4.44, 4.9, "under", name="portefascia"), only="h_under")
    for i in range(5):                                  # 庇の丸い明かり取り
        x = -8.8 + 4.4 * i
        s.drum("domerim", x, -6.0, 4.8, 5.0, 0.95, "coping", 24)
        s.drum("dome", x, -6.0, 4.8, 5.08, 0.74, light_mat(s.m["skyl2"], "warm"), 24)
    for x in (-9.6, -3.2, 3.2, 9.6):
        b(x - 0.17, x + 0.17, -8.6, -8.26, 0.0, 4.5, "tframe", name="portepost")
        b(x - 0.36, x + 0.36, -8.79, -8.07, 0.0, 0.2, "tkerb", name="postbase")


# 表の歩道に置く物 PLAN（parts_front.py の関数の名前と引数）・道へ抜ける口 OPEN（中心, 半分の幅）・濃い平板の縦の筋 PATH（x0, x1, y0, y1。目地 1.65m に合わせる）。
# 口は、隣の道のバス停の待つ所の後ろ（升の中央）と本館の入口の正面。口の前には何も置かない。
# 木は、影が升の境で切れないように、境から 6m ほど離す。ウイングは同じ絵が何升も並ぶので、物の間を全部違う長さにする
OPEN_WING = ((0.0, 2.5),)
PATH_WING = ((-1.65, 1.65, -13.2, -8.25), (-3.3, 0.0, -6.6, FY))
PLAN_WING = (("bed", -11.5, -5.3, 3, ((-6.5, 4.7, 1.45, 21),)), ("bench", -9.0, -8.45), ("litter", -4.3, -9.7), ("lamp", 3.9, -9.9),
             ("tree", 6.4, 5.3, 1.6, 34), ("carts", 8.7, -9.7, 4), ("bed", 11.2, 12.8, 8))
OPEN_MAIN = ((-13.2, 2.5), (0.0, 3.0), (13.2, 2.5))
PATH_MAIN = ((-14.85, -11.55, -13.2, -8.25), (-3.3, 3.3, -13.2, -8.25), (-3.3, 3.3, -6.6, HFY), (11.55, 14.85, -13.2, -8.25))
PLAN_MAIN = (("bed", -25.0, -19.6, 3, ((-20.5, 4.7, 1.45, 21),), True), ("bench", -23.0, -8.45), ("board", -17.5, -9.9),
             ("litter", -10.2, -10.6), ("lamp", -9.1, -11.0), ("tub", -6.9, -10.9, 2.6, 5), ("tub", -4.3, -10.9, 1.5, 14),
             ("tub", 4.7, -10.9, 2.2, 7), ("seat", 7.3, -10.9), ("lamp", 9.4, -11.0),
             ("bed", 16.5, 20.9, 6, ((18.6, 4.8, 1.5, 34),), True), ("bench", 18.9, -8.45), ("carts", 22.3, -9.7, 6))
