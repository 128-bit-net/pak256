"""陸屋根の 2 階建て（2010 年〜。pak256_house_flat_roof）の Blender モデル。MIT License。#1045。

変種は summer・winter と、向きの番号を付けた summer_<n>・winter_<n>（n = 0〜7。回し方は turns.py）。敷地は site_house_era.py。
- 炭色の 1 階の上に、白い 2 階の箱が張り出し、その下が駐車場所。木の縦格子・階段の塔・屋上の太陽光パネルと板張りの庭。
- 番号 4〜7 は、白い 2 階を街角に沿う L 字にし、脇の道の側の下を駐車場所に、裏の中庭に階段の塔を置く。
"""
import turns
from common import box
from parts import bmat, shrub, snow_cap, wbox
from parts_corner import poly
from parts_facade import back_door, base_mats, boards, car, entrance_door, garden_tree, panes, solar, turned
from parts_roof_planes import Plane, edge_band, root, snow_of, winter, winter_touch

CELL = 256
ORIGIN_Y = 192
VARIANTS = turns.variants(("summer", "winter"))

GX0, GX1, GY0, GY1, GH = -6.6, 1.6, -4.4, 2.6, 3.05       # 1 階（炭色）
UX0, UX1, UY0, UY1, UH = -3.2, 6.6, -4.2, 4.2, 6.35       # 2 階（白。前と右へ張り出す）
TX0, TX1, TY0, TY1, TH = -6.4, -3.2, -4.2, -0.4, 7.3      # 階段の塔（炭色）
TREE = (-8.2, 6.4, 3.6, 1.6, 61)                          # 庭の木（x, y, 高さ, 半径, 葉の種）

# 角の形（番号 4〜7。番号 4 の向き）
CO, CI, CF = -6.8, 0.2, 6.6                  # 翼の端・中庭の壁・街角の壁（x と y で同じ）
CSET = 0.9                                   # 1 階が道の側で引っ込む幅
CPK = -1.3                                 # 駐車場所の奥の行き止まり（y）
CUP = [(CF, CF), (CO, CF), (CO, CI), (CI, CI), (CI, CO), (CF, CO)]
CT0 = CI - 3.0                              # 階段の塔


def build(variant):
    season, n = turns.split(variant)
    P = root("house_flat_roof")
    (corner if turns.is_corner(n) else straight)(P, season, n)
    return turns.turn(P, n)


def mats(P):
    """材質（角の形も同じ物を使う）"""
    m = base_mats(P, (0.88, 0.88, 0.86), sash=(0.035, 0.037, 0.042), trim=(0.60, 0.60, 0.59), metal=0.3, curtain=(0.60, 0.58, 0.54),
                  streak=(1.6, 0.03), grime=(0.10, 0.3, 1.0))
    char = bmat("charcoal", (0.075, 0.080, 0.090), P, rough=0.75, spec=0.3, noise=(2.2, 0.08))
    top = bmat("rooftop", (0.36, 0.355, 0.34), P, rough=0.95, noise=(1.0, 0.06), bump=(20, 0.2))
    cap = bmat("coping", (0.50, 0.51, 0.52), P, rough=0.5)
    capd = bmat("copingdark", (0.17, 0.18, 0.195), P, rough=0.5)
    wood = bmat("timber", (0.50, 0.255, 0.105), P, rough=0.6, noise=(3, 0.12))
    back = bmat("timberback", (0.10, 0.052, 0.026), P, rough=0.8)
    glass = bmat("railglass", (0.30, 0.38, 0.42), P, rough=0.15)
    return m, char, top, cap, capd, wood, back, glass


def flat_roof(P, x0, x1, y0, y1, z, m_wall, m_top, m_cap, h=0.4, t=0.26):
    """陸屋根の縁（立ち上がりの 4 枚の壁と笠木）と屋上の面。箱の上端 z の上に載せる"""
    box("rooftop", x0 + t, x1 - t, y0 + t, y1 - t, z, z + 0.06, m_top, parent=P)
    for a0, a1, b0, b1 in ((x0, x1, y1 - t, y1), (x0, x1, y0, y0 + t), (x0, x0 + t, y0 + t, y1 - t), (x1 - t, x1, y0 + t, y1 - t)):
        box("parapet", a0, a1, b0, b1, z, z + h, m_wall, parent=P)
    c = 0.05
    for a0, a1, b0, b1 in ((x0 - c, x1 + c, y1 - t - c, y1 + c), (x0 - c, x1 + c, y0 - c, y0 + t + c),
                           (x0 - c, x0 + t + c, y0 + t + c, y1 - t - c), (x1 - t - c, x1 + c, y0 + t + c, y1 - t - c)):
        box("coping", a0, a1, b0, b1, z + h, z + h + 0.1, m_cap, parent=P)


def louver(P, side, p, a0, a1, z0, z1, m_bar, m_back, pitch=0.62, w=0.3):
    """木の縦格子（暗い下地の前に、太い縦の板）"""
    wbox(P, side, p, a0, a1, -0.02, 0.05, z0 - 0.05, z1 + 0.05, m_back, name="lv_back")
    n = round((a1 - a0 - w) / pitch)
    for i in range(n + 1):
        a = a0 + (a1 - a0 - w) * i / n
        wbox(P, side, p, a, a + w, 0.04, 0.2, z0, z1, m_bar, name="lv")


def straight(P, season, n):
    """番号 0〜3 の形（正面 +y）"""
    m, char, top, cap, capd, wood, back, glass = mats(P)
    if season == "winter":
        winter(P)

    # 箱: 1 階・階段の塔・張り出す 2 階
    box("g_box", GX0, GX1, GY0, GY1, 0.0, GH, char, parent=P)
    box("t_box", TX0, TX1, TY0, TY1, GH, TH, char, parent=P)
    box("u_box", UX0, UX1, UY0, UY1, GH, UH, m["wall"], parent=P)
    box("u_soffit", UX0 + 0.1, UX1 - 0.1, UY0 + 0.1, UY1 - 0.1, GH - 0.06, GH + 0.02, wood, parent=P)
    flat_roof(P, UX0, UX1, UY0, UY1, UH, m["wall"], top, cap)
    flat_roof(P, TX0, TX1, TY0, TY1, TH, char, top, capd, h=0.3)

    # 1 階の屋上のテラス（塔の前）: 床と手すりのガラス
    box("terrace", GX0 + 0.1, UX0, TY1, GY1 - 0.1, GH, GH + 0.08, wood, parent=P)
    for a0, a1, b0, b1 in ((GX0, UX0, GY1 - 0.12, GY1), (GX0, GX0 + 0.12, TY1, GY1 - 0.12)):
        box("rail", a0, a1, b0, b1, GH, GH + 0.85, glass, parent=P)
        box("railcap", a0, a1, b0, b1, GH + 0.85, GH + 0.97, cap, parent=P)
    panes(P, "+y", TY1, -5.8, -3.8, GH + 0.2, GH + 2.3, 2, m, lit=(1,), split=0.6)

    # 駐車場所: 奥の壁（木）・右の袖壁・手前の角の柱
    box("pk_back", GX1, UX1 - 0.1, -1.9, -1.65, 0.0, GH - 0.06, wood, parent=P)
    box("pk_wing", UX1 - 0.35, UX1 - 0.05, UY0 + 0.05, -1.9, 0.0, GH - 0.06, m["wall"], parent=P)
    box("pk_post", UX1 - 0.42, UX1 - 0.12, UY1 - 0.45, UY1 - 0.15, 0.0, GH - 0.06, char, parent=P)

    # 2 階の表: 左に木の格子、右に大きな窓。右の面: 横長の窓と格子
    louver(P, "+y", UY1, UX0 + 0.35, -0.3, GH + 0.35, UH - 0.3, wood, back)
    panes(P, "+y", UY1, 0.7, 5.6, GH + 0.75, UH - 0.55, 4, m, lit=(1,), curtains=(3,))
    panes(P, "+x", UX1, -0.2, 3.2, GH + 1.0, UH - 0.75, 3, m, lit=(1,), light="warm_dim", curtains=(0,))
    louver(P, "+x", UX1, -3.4, -1.3, GH + 0.35, UH - 0.3, wood, back)
    # 1 階の表: 玄関（木の壁の中）と縦長の窓
    wbox(P, "+y", GY1, -2.6, 1.4, -0.02, 0.05, 0.0, GH - 0.06, wood, name="entry")
    entrance_door(P, "+y", GY1 + 0.05, -0.6, m, char, z=0.24, w=1.1, h=2.2, frame=m["sash"], steps=1.0)
    panes(P, "+y", GY1, -6.0, -3.2, 0.45, 2.45, 3, m, lit=(1,), curtains=(0,), floor=True)
    # 裏と左（番号 1〜3 で画面に出る面）: 2 階の横長の窓・塔の縦長の小窓・木の壁の勝手口・テラスへの窓
    panes(P, "-y", UY0, -2.4, 0.6, GH + 1.0, UH - 0.75, 3, m, lit=(1,), curtains=(2,))
    louver(P, "-y", UY0, 1.5, 3.1, GH + 0.35, UH - 0.3, wood, back)
    panes(P, "-y", UY0, 3.9, 6.0, GH + 1.0, UH - 0.75, 2, m, lit=(0,), light="warm_dim")
    for side, p, a in (("-y", TY0, -4.8), ("-x", TX0, -2.3)):
        for k, z in enumerate((3.5, 5.6)):
            panes(P, side, p, a - 0.4, a + 0.4, z, z + 1.3, 1, m, lit=(0,) if (k == 0) == (side == "-y") else (), light="warm_dim")
    wbox(P, "-y", GY0, -2.4, 1.3, -0.02, 0.05, 0.0, GH - 0.06, wood, name="entry")
    back_door(P, "-y", GY0 - 0.05, -0.6, m, char, 0.24)
    panes(P, "-y", GY0, -5.9, -3.6, 0.9, 2.3, 3, m, curtains=(0,))
    panes(P, "-x", GX0, -3.4, -1.2, 0.9, 2.3, 2, m, lit=(0,))
    panes(P, "-x", GX0, 0.2, 1.8, 0.45, 2.45, 2, m, curtains=(1,), floor=True)
    panes(P, "-x", UX0, 0.5, 3.4, GH + 0.3, UH - 0.75, 3, m, lit=(1,), curtains=(0,))
    for i, (x, y) in enumerate(((-5.6, GY0 - 0.6), (-4.7, GY0 - 0.6), (-3.8, GY0 - 0.6), (GX0 - 0.6, -3.2), (GX0 - 0.6, -2.2), (GX0 - 0.6, -1.2))):
        shrub(P, x, y, 0.46, 0.65, m["leaf"], 150 + i)

    # 屋上: 奥の半分に太陽光パネル（手前へ傾けた 1 列）、手前の半分は板張りの庭（植え込みの箱・長いす）
    y, z = -3.5, UH + 0.28
    pl = Plane((UX0 + 0.8, y + 2.35, z), (UX1 - 0.8, y + 2.35, z), (UX0 + 0.8, y, z + 0.85))
    ln = (2.35 ** 2 + 0.85 ** 2) ** 0.5
    solar(P, pl, 0.0, UX1 - UX0 - 1.6, 0.0, ln, 6, 2, base=0.0)
    for x in (UX0 + 1.4, (UX0 + UX1) / 2, UX1 - 1.4):
        box("pv_leg", x - 0.08, x + 0.08, y + 0.05, y + 0.2, UH + 0.05, z + 0.75, cap, parent=P)

    z = UH + 0.06
    plank = bmat("roofplank", (0.46, 0.27, 0.13), P, rough=0.75, noise=(3, 0.12))
    boards(plank, P, 0.62, 0.74, True, 0.22)
    box("rdeck", UX0 + 0.5, UX1 - 2.6, 0.0, UY1 - 0.45, z - 0.02, z + 0.14, plank, parent=P)
    box("rbed", UX1 - 2.35, UX1 - 0.45, 0.0, UY1 - 0.45, z - 0.02, z + 0.38, back, parent=P)
    box("rsoil", UX1 - 2.2, UX1 - 0.6, 0.15, UY1 - 0.6, z + 0.3, z + 0.42, m["leaf"], parent=P)
    for i in range(8):
        before = set(P.children)
        shrub(P, UX1 - 1.85 + 0.9 * (i % 2), 0.6 + 0.85 * (i // 2), 0.5, 0.5 + 0.15 * (i % 3), m["leaf"], 180 + i)
        for o in set(P.children) - before:
            o.location.z += z + 0.38
    box("rbench", UX0 + 1.0, UX0 + 1.55, 0.6, 2.9, z + 0.14, z + 0.52, cap, parent=P)
    box("rtable", UX0 + 2.5, UX0 + 3.5, 1.2, 2.2, z + 0.14, z + 0.6, cap, parent=P)

    car(P, 4.0, 1.75, (0.20, 0.30, 0.42), front=1)
    for i, x in enumerate((-6.0, -5.1, -4.2, -3.3)):
        shrub(P, x, GY1 + 0.6, 0.46, 0.65, m["leaf"], 140 + i)
    if n:                                       # 番号 1〜3 では、敷地に置くと切れるので建物の側に置く（番号 0 は敷地）
        garden_tree(P, *TREE)
    if season == "winter":
        t = 0.28                                                         # 屋上の雪は縁の内側に平らに積もる（机・長いす・植え込みは頭を出す）
        snow_cap("snowTop", P, UX0 + t, UX1 - t, UY0 + t, UY1 - t, UH + 0.05, 0.28, snow_of(P), inset=0.0, bevel=0.0)
        snow_cap("snowTower", P, TX0 + t, TX1 - t, TY0 + t, TY1 - t, TH + 0.05, 0.18, snow_of(P), inset=0.0, bevel=0.0)
        snow_cap("snowTerrace", P, GX0 + 0.14, UX0, TY1, GY1 - 0.14, GH + 0.07, 0.2, snow_of(P))
        winter_touch(P, "coping", "timber")


# ---------- 角の形（番号 4〜7） ----------
def corner(P, season, n):
    """番号 4 の向き（+y と +x が道）で作る"""
    m, char, top, cap, capd, wood, back, glass = mats(P)
    if season == "winter":
        winter(P)
    g, j = CF - CSET, CI + 0.3
    poly("g_box", [(CO + 0.3, j), (j, j), (j, CPK), (g, CPK), (g, g), (CO + 0.3, g)], 0.0, GH, char, P)
    box("u_box", CO, CF, CI, CF, GH, UH, m["wall"], parent=P)
    box("u_box", CI, CF, CO, CI + 0.1, GH, UH, m["wall"], parent=P)
    box("u_soffit", CO + 0.1, CF - 0.1, CI + 0.1, CF - 0.1, GH - 0.06, GH + 0.02, wood, parent=P)
    box("u_soffit", CI + 0.1, CF - 0.1, CO + 0.1, CI + 0.1, GH - 0.06, GH + 0.02, wood, parent=P)
    box("t_box", CT0, CI + 0.35, CT0, CI + 0.35, 0.0, TH, char, parent=P)
    flat_roof(P, CT0, CI + 0.35, CT0, CI + 0.35, TH, char, top, capd, h=0.3)
    # 2 階の屋上と縁
    box("rooftop", CO + 0.1, CF - 0.1, CI + 0.1, CF - 0.1, UH, UH + 0.06, top, parent=P)
    box("rooftop", CI + 0.1, CF - 0.1, CO + 0.1, CI + 0.1, UH, UH + 0.06, top, parent=P)
    edge_band(P, "parapet", CUP, range(6), -0.26, 0.0, UH, UH + 0.4, m["wall"])
    edge_band(P, "coping", CUP, range(6), -0.31, 0.05, UH + 0.4, UH + 0.5, cap)

    # 駐車場所: 奥の木の壁・角の柱・車
    box("pk_back", j - 0.2, j + 0.05, CO + 0.4, CPK, 0.0, GH - 0.06, wood, parent=P)
    for x, y in ((CF - 0.3, CO + 0.3), (CI + 0.4, CO + 0.3)):
        box("pk_post", x - 0.15, x + 0.15, y - 0.15, y + 0.15, 0.0, GH - 0.06, char, parent=P)
    turned(P, (3.75, (CO + CPK) / 2 + 0.05), 90, lambda: car(P, 0, 0, (0.20, 0.30, 0.42), front=1))

    # 2 階: 道の側は格子と大きな窓、中庭と端は横長の窓
    z0, z1 = GH + 0.75, UH - 0.55
    louver(P, "+y", CF, CO + 0.35, -4.4, GH + 0.35, UH - 0.3, wood, back)
    panes(P, "+y", CF, -3.5, 1.4, z0, z1, 4, m, lit=(1,), curtains=(3,))
    panes(P, "+y", CF, 2.9, 5.8, z0, z1, 2, m, lit=(0,))
    panes(P, "+x", CF, 2.4, 5.8, z0, z1, 3, m, lit=(1,), light="warm_dim", curtains=(0,))
    louver(P, "+x", CF, -1.2, 1.4, GH + 0.35, UH - 0.3, wood, back)
    panes(P, "+x", CF, -6.0, -2.3, z0, z1, 3, m, lit=(2,), curtains=(1,))
    for side in ("-x", "-y"):
        panes(P, side, CO, 1.6, 5.2, GH + 1.0, UH - 0.75, 3, m, lit=(1,) if side == "-x" else (0,), curtains=(2,))
        panes(P, side, CI, -6.1, -3.6, GH + 1.0, UH - 0.75, 2, m, lit=(1,) if side == "-y" else ())
        for k, z in enumerate((0.9, 3.4, 5.6)):                          # 塔の縦長の小窓
            panes(P, side, CT0, -1.7, -0.9, z, z + 1.3, 1, m, lit=(0,) if (k == 1) == (side == "-y") else (), light="warm_dim")
    # 1 階: 玄関（木の壁の中）と縦長の窓、裏の勝手口
    wbox(P, "+y", g, -2.9, 1.1, -0.02, 0.05, 0.0, GH - 0.06, wood, name="entry")
    entrance_door(P, "+y", g + 0.05, -0.9, m, char, z=0.24, w=1.1, h=2.2, frame=m["sash"], steps=0.8)
    panes(P, "+y", g, -6.0, -3.5, 0.45, 2.45, 3, m, lit=(1,), curtains=(0,), floor=True)
    panes(P, "+y", g, 2.2, 5.0, 0.45, 2.45, 3, m, lit=(2,), curtains=(1,), floor=True)
    panes(P, "+x", g, 0.6, 4.9, 0.45, 2.45, 4, m, lit=(3,), curtains=(0,), floor=True)
    panes(P, "-x", CO + 0.3, 2.0, 4.4, 0.9, 2.3, 2, m, lit=(0,))
    wbox(P, "-y", j, CO + 0.4, CT0 - 0.05, -0.02, 0.05, 0.0, GH - 0.06, wood, name="entry")
    back_door(P, "-y", j - 0.05, -4.6, m, char, 0.24)
    wbox(P, "-x", j - 0.2, CO + 0.5, CPK - 0.1, -0.02, 0.05, 0.0, GH - 0.1, wood, name="pk_back2")

    # 屋上: 裏寄りに太陽光パネル 1 列、道の側は板張りの庭と植え込み
    z = UH + 0.28
    pl = Plane((CO + 0.6, 3.0, z), (CF - 0.6, 3.0, z), (CO + 0.6, 0.65, z + 0.85))
    solar(P, pl, 0.0, CF - CO - 1.2, 0.0, (2.35 ** 2 + 0.85 ** 2) ** 0.5, 8, 2, base=0.0)
    for k in range(4):
        x = CO + 1.2 + k * (CF - CO - 2.4) / 3
        box("pv_leg", x - 0.08, x + 0.08, 0.7, 0.85, UH + 0.05, z + 0.75, cap, parent=P)
    z = UH + 0.06
    plank = bmat("roofplank", (0.46, 0.27, 0.13), P, rough=0.75, noise=(3, 0.12))
    boards(plank, P, 0.62, 0.74, True, 0.22)
    box("rdeck", CO + 0.5, 3.6, 3.5, CF - 0.45, z - 0.02, z + 0.14, plank, parent=P)
    box("rdeck", CI + 0.6, CF - 0.45, -3.6, -0.1, z - 0.02, z + 0.14, plank, parent=P)
    for a0, a1, b0, b1 in ((3.9, CF - 0.45, 3.5, CF - 0.45), (CI + 0.6, CF - 0.45, CO + 0.5, -3.9)):
        box("rbed", a0, a1, b0, b1, z - 0.02, z + 0.38, back, parent=P)
        box("rsoil", a0 + 0.14, a1 - 0.14, b0 + 0.14, b1 - 0.14, z + 0.3, z + 0.42, m["leaf"], parent=P)
        nx, ny = round((a1 - a0) / 0.85), round((b1 - b0) / 0.85)
        for i in range(nx * ny):
            before = set(P.children)
            shrub(P, a0 + (a1 - a0) * (i % nx + 0.5) / nx, b0 + (b1 - b0) * (i // nx + 0.5) / ny, 0.46, 0.5 + 0.15 * (i % 3), m["leaf"], 180 + i)
            for o in set(P.children) - before:
                o.location.z += z + 0.38
    box("rbench", -5.6, -3.4, 5.2, 5.75, z + 0.14, z + 0.52, cap, parent=P)
    box("rtable", -1.6, -0.6, 4.4, 5.4, z + 0.14, z + 0.6, cap, parent=P)
    box("rtable", 2.6, 3.6, -2.4, -1.4, z + 0.14, z + 0.6, cap, parent=P)
    for i, (x, y) in enumerate(((-5.8, g + 0.6), (-4.9, g + 0.6), (-4.0, g + 0.6), (2.6, g + 0.6), (3.6, g + 0.6), (4.6, g + 0.6), (g + 0.6, 1.2),
                                (g + 0.6, 2.4), (g + 0.6, 3.6),
                                (CO - 0.4, 2.0), (CO - 0.4, 3.2), (CO - 0.4, 4.4), (-1.4, CT0 - 0.6), (CT0 - 0.6, -1.4))):
        shrub(P, x, y, 0.46, 0.65, m["leaf"], 140 + i)
    garden_tree(P, -9.2, -9.2, 3.4, 1.5, 61)                                   # 裏の角。番号 6 で塔の足元と勝手口を隠さない
    if season == "winter":
        t = 0.28
        for r in ((CO + t, CF - t, CI + t, CF - t), (CI + t, CF - t, CO + t, CI + t)):
            snow_cap("snowTop", P, *r, UH + 0.05, 0.28, snow_of(P), inset=0.0, bevel=0.0)
        snow_cap("snowTower", P, CT0 + t, CI + 0.35 - t, CT0 + t, CI + 0.35 - t, TH + 0.05, 0.18, snow_of(P), inset=0.0, bevel=0.0)
        winter_touch(P, "coping", "timber")
