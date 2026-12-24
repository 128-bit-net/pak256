"""段違いの屋根の 2 階建て（1980 年〜。pak256_house_split_roof）の Blender モデル。MIT License。#1045。

変種は summer・winter と、向きの番号を付けた summer_<n>・winter_<n>（n = 0〜7。回し方は turns.py）。敷地は site_house_era.py。
- 白い高い棟と板張りの低い棟に、向きの違う片流れの金属の屋根を 1 枚ずつ。屋根の間の高窓・丸窓・天窓・脇のカーポート。
- 番号 4〜7 は、高い棟を +y の道へ伸ばし、低い棟とカーポートを +x の道へ向ける。
"""
import turns
from common import box, cyl
from parts import bmat, light_inside, shrub, snow_cap, wbox
from parts_facade import back_door, base_mats, boards, car, entrance_door, garden_tree, panes, turned, win
from parts_roof_planes import beam, root, seamed, shed_walls, snow_of, winter, winter_touch

CELL = 256
ORIGIN_Y = 192
VARIANTS = turns.variants(("summer", "winter"))

WX0, WX1, WY0, WY1 = -6.8, -1.2, -4.6, 4.4    # 高い棟（白い壁。屋根は左の奥へ下る）
EX1, EY0, EY1 = 4.4, -4.6, 3.4                # 低い棟（板張り。屋根は右の手前へ下る）
WA, WB = 6.0, 8.6                             # 高い棟の壁の上端（左・右）
EA, EB = 6.4, 3.9                             # 低い棟の壁の上端（左・右）
PX0, PX1, PY0, PY1, PZ = 4.75, 8.3, -3.4, 3.0, 2.55   # カーポート
TREE = (10.4, 9.0, 3.3, 1.4, 51)               # 庭の木（x, y, 高さ, 半径, 葉の種）

# 角の形（番号 4〜7。番号 4 の向き）
CWX0, CWX1, CWY0, CWY1 = -7.4, -1.8, -6.8, 5.8    # 高い棟（白い壁）
CEX1, CEY0, CEY1 = 3.8, -6.8, 1.0                # 低い棟（板張り）
CPX0, CPX1, CPY0, CPY1 = 4.1, 10.2, -6.5, -2.7   # カーポート（車は +x の道へ）


def build(variant):
    season, n = turns.split(variant)
    P = root("house_split_roof")
    (corner if turns.is_corner(n) else straight)(P, season, n)
    return turns.turn(P, n)


def mats(P):
    """材質（角の形も同じ物を使う）"""
    m = base_mats(P, (0.90, 0.88, 0.80), sash=(0.16, 0.11, 0.075), trim=(0.36, 0.20, 0.10), metal=0.2, curtain=(0.66, 0.55, 0.38))
    wood = bmat("siding", (0.46, 0.235, 0.105), P, rough=0.7, noise=(3, 0.10), streak=(1.6, 0.08), grime=(0.15, 0.3, 1.2))
    boards(wood, P, 0.62, 0.70, True, 0.24)
    metal = bmat("roofmetal", (0.36, 0.35, 0.33), P, rough=0.5, spec=0.4, noise=(1.2, 0.05))
    fas = bmat("fascia", (0.20, 0.105, 0.052), P, rough=0.6)
    door = bmat("door", (0.055, 0.15, 0.14), P, rough=0.45)
    sky = bmat("skylight", (0.10, 0.17, 0.24), P, rough=0.08)
    white = bmat("skyframe", (0.70, 0.69, 0.66), P, rough=0.5)
    return m, wood, metal, fas, door, sky, white


def round_window(P, a, z, r, m, lit, WY1=WY1):
    """白い壁の丸窓（枠・ガラス。灯りは内側の四角い範囲だけ）"""
    cyl("rw_frame", a, WY1 + 0.03, z, r + 0.16, 0.14, "y", m["sash"], verts=32, parent=P)
    before = set(P.children)
    cyl("rw_glass", a, WY1 + 0.06, z, r, 0.14, "y", m["g_hi"], verts=32, parent=P)
    if lit:
        light_inside(P, before, "+y", a - r * 0.62, a + r * 0.62, z - r * 0.62, z + r * 0.62, {m["g_hi"]: lit})
    wbox(P, "+y", WY1, a - 0.06, a + 0.06, 0.0, 0.16, z - r, z + r, m["sash"], name="rw_bar")


def straight(P, season, n):
    """番号 0〜3 の形（正面 +y）"""
    m, wood, metal, fas, door, sky, white = mats(P)
    if season == "winter":
        winter(P)

    # 2 つの箱（断面は x-z の台形）
    box("w_plinth", WX0 - 0.04, WX1 + 0.04, WY0 - 0.04, WY1 + 0.04, 0, 0.4, m["stone"], parent=P)
    box("e_plinth", WX1 + 0.1, EX1 + 0.04, EY0 - 0.03, EY1 + 0.04, 0, 0.4, m["stone"], parent=P)
    shed_walls("w_wall", "y", WX0, WX1, WY0, WY1, 0.35, WA, WB, m["wall"], P)
    shed_walls("e_wall", "y", WX1 - 0.1, EX1, EY0 + 0.01, EY1, 0.35, EA, EB, wood, P)

    # 屋根: 高い棟は x の小さい方へ、低い棟は大きい方へ下る
    kw, ke, o = (WB - WA) / (WX1 - WX0), (EA - EB) / (EX1 - WX1), 0.5
    y0, y1 = WY0 - 0.4, WY1 + 0.55
    lo, hi = (WX0 - o, WA - o * kw + 0.12), (WX1 + 0.55, WB + 0.55 * kw + 0.12)
    seamed("w_roof", [(lo[0], y0, lo[1]), (lo[0], y1, lo[1]), (hi[0], y1, hi[1]), (hi[0], y0, hi[1])], metal, P)
    for y in (y0, y1):
        beam("w_verge", (lo[0], y, lo[1]), (hi[0], y, hi[1]), 0.12, 0.42, fas, P, -0.06)
    beam("w_top", (hi[0], y0 - 0.06, hi[1]), (hi[0], y1 + 0.06, hi[1]), 0.12, 0.42, fas, P, -0.06)
    y0, y1 = EY0 - 0.4, EY1 + 0.55
    lo, hi = (EX1 + o, EB - o * ke + 0.12), (WX1 + 0.01, EA + 0.12)
    pl = seamed("e_roof", [(lo[0], y1, lo[1]), (lo[0], y0, lo[1]), (hi[0], y0, hi[1]), (hi[0], y1, hi[1])], metal, P)
    for y in (y0, y1):
        beam("e_verge", (lo[0], y, lo[1]), (hi[0], y, hi[1]), 0.12, 0.42, fas, P, -0.06)
    beam("e_gut", (lo[0] + 0.06, y0 - 0.06, lo[1]), (lo[0] + 0.06, y1 + 0.06, lo[1]), 0.18, 0.3, fas, P, -0.06)

    # 天窓 2 つ（低い棟の屋根）
    for t in (2.2, 5.2):
        pl.slab("sky_f", t, t + 1.7, 2.0, 4.3, 0.05, 0.24, white, P)
        pl.slab("sky_g", t + 0.17, t + 1.53, 2.17, 4.13, 0.10, 0.27, sky, P)

    # 屋根の間の高窓（高い棟の壁が、低い棟の屋根の上に出た所）
    panes(P, "+x", WX1, -3.7, 3.5, 7.0, 8.05, 6, m, lit=(1, 4), light="warm", split=0.45)

    # 高い棟の表: 丸窓・横長の窓・大きな窓
    round_window(P, -2.75, 6.1, 0.72, m, "warm")
    panes(P, "+y", WY1, -6.1, -3.9, 3.9, 4.8, 3, m, lit=(), curtains=(2,), split=0.5)
    panes(P, "+y", WY1, -6.0, -2.2, 0.75, 2.6, 3, m, lit=(2,), curtains=(0,))
    # 低い棟の表: 玄関と、平らな庇、上の横長の窓
    entrance_door(P, "+y", EY1, 0.2, m, door, z=0.42)
    wbox(P, "+y", EY1, WX1 + 0.05, 1.9, -0.02, 1.35, 2.85, 3.05, fas, name="canopy")
    wbox(P, "+y", EY1, 1.55, 1.75, 1.05, 1.25, 0.0, 2.85, fas, name="cpost")
    panes(P, "+y", EY1, -0.4, 1.6, 3.8, 4.7, 2, m, lit=(), curtains=(1,), split=0.5)
    win(P, "+y", EY1, 3.2, 1.05, 1.1, 1.4, m, "both", None)
    # 右の面（カーポートの奥）と裏
    win(P, "+x", EX1, 1.7, 1.0, 1.4, 1.3, m, "open", None)
    win(P, "+x", EX1, -2.6, 1.0, 1.4, 1.3, m, "both", "warm_dim")
    # 裏と左（番号 1〜3 で画面に出る面）: 横長の窓・縦に並ぶ窓・勝手口・株
    panes(P, "-y", WY0, -5.9, -2.3, 0.9, 2.4, 3, m, lit=(1,), curtains=(2,))
    panes(P, "-y", WY0, -5.2, -3.0, 4.0, 5.1, 2, m, curtains=(0,), split=0.5)
    back_door(P, "-y", EY0 + 0.01, 0.4, m, door, 0.38, fas)
    win(P, "-y", EY0 + 0.01, 0.4, 3.75, 1.3, 1.1, m, "both")
    win(P, "-y", EY0 + 0.01, 2.8, 1.0, 1.4, 1.3, m, "open", "warm_dim")
    for a, k, l0, l1 in ((-3.0, "both", None, "warm"), (-0.1, "open", "warm_dim", None), (2.8, "both", None, None)):
        win(P, "-x", WX0, a, 1.0, 1.5, 1.3, m, k, l0)
        win(P, "-x", WX0, a, 3.8, 1.5, 1.2, m, "open", l1)
    for i, (x, y) in enumerate(((-5.6, WY0 - 0.6), (-4.1, WY0 - 0.6), (-2.6, WY0 - 0.6), (2.6, EY0 - 0.6), (3.6, EY0 - 0.6), (WX0 - 0.6, -3.4),
                                (WX0 - 0.6, -1.6), (WX0 - 0.6, 1.4), (WX0 - 0.6, 3.2))):
        shrub(P, x, y, 0.46, 0.7, m["leaf"], 130 + i)

    # カーポート: 薄い屋根・4 本の柱・車
    box("cp_roof", PX0 + 0.05, PX1 - 0.05, PY0 + 0.05, PY1 - 0.05, PZ, PZ + 0.14, metal, parent=P)
    n = 6
    for i in range(1, n):
        y = PY0 + (PY1 - PY0) * i / n
        box("cp_rib", PX0 + 0.12, PX1 - 0.12, y - 0.06, y + 0.06, PZ + 0.13, PZ + 0.22, metal, parent=P)
    for x0, x1, yy0, yy1 in ((PX0, PX1, PY1 - 0.12, PY1 + 0.02), (PX0, PX1, PY0 - 0.02, PY0 + 0.12),
                             (PX1 - 0.12, PX1 + 0.02, PY0 + 0.12, PY1 - 0.12), (PX0 - 0.02, PX0 + 0.12, PY0 + 0.12, PY1 - 0.12)):
        box("cp_edge", x0, x1, yy0, yy1, PZ - 0.12, PZ + 0.24, fas, parent=P)
    for x in (PX0 + 0.15, PX1 - 0.15):
        for y in (PY0 + 0.4, PY1 - 0.4):
            box("cp_post", x - 0.09, x + 0.09, y - 0.09, y + 0.09, 0.0, PZ - 0.05, fas, parent=P)
    car(P, (PX0 + PX1) / 2 + 0.05, 0.2, (0.055, 0.19, 0.115), front=1)
    for i, (x, r) in enumerate(((-6.2, 0.5), (-5.1, 0.45), (-4.0, 0.5), (-2.9, 0.45), (2.6, 0.45), (3.6, 0.5))):
        shrub(P, x, (WY1 if x < WX1 else EY1) + 0.6, r, 0.7, m["leaf"], 120 + i)
    if n:                                       # 番号 1〜3 では、敷地に置くと切れるので建物の側に置く（番号 0 は敷地）
        garden_tree(P, *TREE)
    if season == "winter":
        snow_cap("snowCar", P, PX0 + 0.1, PX1 - 0.1, PY0 + 0.1, PY1 - 0.1, PZ + 0.14, 0.24, snow_of(P))
        winter_touch(P, "fascia", "skyframe")


# ---------- 角の形（番号 4〜7） ----------
def corner(P, season, n):
    """番号 4 の向き（+y と +x が道）で作る"""
    m, wood, metal, fas, door, sky, white = mats(P)
    if season == "winter":
        winter(P)
    box("w_plinth", CWX0 - 0.04, CWX1 + 0.04, CWY0 - 0.04, CWY1 + 0.04, 0, 0.4, m["stone"], parent=P)
    box("e_plinth", CWX1 + 0.1, CEX1 + 0.04, CEY0 - 0.03, CEY1 + 0.04, 0, 0.39, m["stone"], parent=P)
    shed_walls("w_wall", "y", CWX0, CWX1, CWY0, CWY1, 0.35, WA, WB, m["wall"], P)
    shed_walls("e_wall", "y", CWX1 - 0.1, CEX1, CEY0 + 0.01, CEY1, 0.35, EA, EB, wood, P)
    # 屋根 2 枚（番号 0 と同じ勾配・縁）
    kw, ke, o = (WB - WA) / (CWX1 - CWX0), (EA - EB) / (CEX1 - CWX1), 0.5
    y0, y1 = CWY0 - 0.4, CWY1 + 0.55
    lo, hi = (CWX0 - o, WA - o * kw + 0.12), (CWX1 + 0.55, WB + 0.55 * kw + 0.12)
    seamed("w_roof", [(lo[0], y0, lo[1]), (lo[0], y1, lo[1]), (hi[0], y1, hi[1]), (hi[0], y0, hi[1])], metal, P)
    for y in (y0, y1):
        beam("w_verge", (lo[0], y, lo[1]), (hi[0], y, hi[1]), 0.12, 0.42, fas, P, -0.06)
    beam("w_top", (hi[0], y0 - 0.06, hi[1]), (hi[0], y1 + 0.06, hi[1]), 0.12, 0.42, fas, P, -0.06)
    beam("w_gut", (lo[0] - 0.06, y0 - 0.06, lo[1]), (lo[0] - 0.06, y1 + 0.06, lo[1]), 0.18, 0.3, fas, P, -0.06)
    y0, y1 = CEY0 - 0.4, CEY1 + 0.55
    lo, hi = (CEX1 + o, EB - o * ke + 0.12), (CWX1 + 0.01, EA + 0.12)
    pl = seamed("e_roof", [(lo[0], y1, lo[1]), (lo[0], y0, lo[1]), (hi[0], y0, hi[1]), (hi[0], y1, hi[1])], metal, P)
    for y in (y0, y1):
        beam("e_verge", (lo[0], y, lo[1]), (hi[0], y, hi[1]), 0.12, 0.42, fas, P, -0.06)
    beam("e_gut", (lo[0] + 0.06, y0 - 0.06, lo[1]), (lo[0] + 0.06, y1 + 0.06, lo[1]), 0.18, 0.3, fas, P, -0.06)
    for t in (1.8, 4.9):
        pl.slab("sky_f", t, t + 1.7, 2.0, 4.3, 0.05, 0.24, white, P)
        pl.slab("sky_g", t + 0.17, t + 1.53, 2.17, 4.13, 0.10, 0.27, sky, P)

    # 高い棟: 屋根の間の高窓、庭の側の大きな窓、表の丸窓、左と裏の窓
    panes(P, "+x", CWX1, -6.0, 5.0, 7.0, 8.05, 9, m, lit=(1, 4, 7), split=0.45)
    panes(P, "+x", CWX1, 2.1, 5.1, 0.75, 2.6, 3, m, lit=(1,), curtains=(2,))
    panes(P, "+x", CWX1, 2.3, 4.9, 3.9, 5.1, 3, m, curtains=(0,), split=0.5)
    round_window(P, -3.35, 6.1, 0.72, m, "warm", WY1=CWY1)
    panes(P, "+y", CWY1, -6.7, -4.5, 3.9, 4.8, 3, m, curtains=(2,), split=0.5)
    panes(P, "+y", CWY1, -6.6, -2.8, 0.75, 2.6, 3, m, lit=(2,), curtains=(0,))
    for a, k, l0, l1 in ((-4.9, "both", None, "warm"), (-0.6, "open", "warm_dim", None), (3.7, "both", None, None)):
        win(P, "-x", CWX0, a, 1.0, 1.5, 1.3, m, k, l0)
        win(P, "-x", CWX0, a, 3.8, 1.5, 1.2, m, "open", l1)
    panes(P, "-y", CWY0, -6.4, -3.0, 0.9, 2.4, 3, m, lit=(1,), curtains=(2,))
    panes(P, "-y", CWY0, -5.9, -3.5, 4.0, 5.1, 2, m, curtains=(0,), split=0.5)
    # 低い棟: 玄関（+y の面。入り隅の側）と庇、上の横長の窓、裏
    entrance_door(P, "+y", CEY1, -0.4, m, door, z=0.42)
    wbox(P, "+y", CEY1, CWX1 + 0.05, 1.3, -0.02, 1.35, 2.85, 3.05, fas, name="canopy")
    wbox(P, "+y", CEY1, 0.95, 1.15, 1.05, 1.25, 0.0, 2.85, fas, name="cpost")
    panes(P, "+y", CEY1, -1.0, 1.0, 3.8, 4.7, 2, m, curtains=(1,), split=0.5)
    win(P, "+y", CEY1, 2.6, 1.05, 1.1, 1.4, m, "both", None)
    win(P, "+x", CEX1, -0.8, 1.0, 1.4, 1.3, m, "open", "warm")
    back_door(P, "-y", CEY0 + 0.01, 0.2, m, door, 0.38, fas)
    win(P, "-y", CEY0 + 0.01, 2.4, 1.0, 1.3, 1.3, m, "both", "warm_dim")
    win(P, "-y", CEY0 + 0.01, 0.2, 3.75, 1.3, 1.1, m, "both")
    wbox(P, "+x", CEX1, -5.2, -4.2, -0.02, 0.08, 0.35, 2.4, fas, name="sidedoor")

    # カーポート: 薄い屋根・4 本の柱・車（+x へ出る）
    box("cp_roof", CPX0 + 0.05, CPX1 - 0.05, CPY0 + 0.05, CPY1 - 0.05, PZ, PZ + 0.14, metal, parent=P)
    for i in range(1, 7):
        x = CPX0 + (CPX1 - CPX0) * i / 7
        box("cp_rib", x - 0.06, x + 0.06, CPY0 + 0.12, CPY1 - 0.12, PZ + 0.13, PZ + 0.22, metal, parent=P)
    for x0, x1, a, b in ((CPX0, CPX1, CPY1 - 0.12, CPY1 + 0.02), (CPX0, CPX1, CPY0 - 0.02, CPY0 + 0.12),
                         (CPX1 - 0.12, CPX1 + 0.02, CPY0 + 0.12, CPY1 - 0.12), (CPX0 - 0.02, CPX0 + 0.12, CPY0 + 0.12, CPY1 - 0.12)):
        box("cp_edge", x0, x1, a, b, PZ - 0.12, PZ + 0.24, fas, parent=P)
    for x in (CPX0 + 0.4, CPX1 - 0.4):
        for y in (CPY0 + 0.15, CPY1 - 0.15):
            box("cp_post", x - 0.09, x + 0.09, y - 0.09, y + 0.09, 0.0, PZ - 0.05, fas, parent=P)
    turned(P, (7.5, (CPY0 + CPY1) / 2), 90, lambda: car(P, 0, 0, (0.055, 0.19, 0.115), front=1))
    for i, (x, y) in enumerate(((-6.8, CWY1 + 0.6), (-5.7, CWY1 + 0.6), (-4.6, CWY1 + 0.6), (-3.5, CWY1 + 0.6), (CWX1 + 0.6, 2.6), (CWX1 + 0.6, 3.6),
                                (CWX1 + 0.6, 4.6), (2.2, CEY1 + 0.6), (3.2, CEY1 + 0.6),
                                (CWX0 - 0.6, -5.4), (CWX0 - 0.6, -4.4), (CWX0 - 0.6, 3.2), (CWX0 - 0.6, 4.2), (-5.6, CWY0 - 0.6), (-4.0, CWY0 - 0.6),
                                (2.4, CEY0 - 0.6))):
        shrub(P, x, y, 0.47, 0.7, m["leaf"], 120 + i)
    garden_tree(P, 9.0, 8.4, 3.3, 1.4, 51)
    if season == "winter":
        snow_cap("snowCar", P, CPX0 + 0.1, CPX1 - 0.1, CPY0 + 0.1, CPY1 - 0.1, PZ + 0.14, 0.24, snow_of(P))
        winter_touch(P, "fascia", "skyframe")
