"""車庫のある 2 階建て（1980 年〜。pak256_house_garage）の Blender モデル。MIT License。#1045。

変種は summer・winter と、向きの番号を付けた summer_<n>・winter_<n>（n = 0〜7。回し方は turns.py）。敷地は site_house_era.py。
- 赤茶の瓦の切妻を交差させた L 字。下半分はれんがタイル、脇に低い切妻の車庫と車。翼と車庫の間に玄関。
- 番号 4〜7 は、翼を街角へ寄せ、翼の 1 階の角を切り欠いて玄関にし、車庫の戸を脇の道（+x）へ向ける。
"""
import turns
from common import box
from parts import ac_unit, bmat, prism, shrub, wbox
from parts_facade import back_door, base_mats, boards, bricks, car, entrance_door, garden_tree, panes, turned, win
from parts_roof_planes import beam, extrude, gable, root, tiled, winter, winter_touch

CELL = 256
ORIGIN_Y = 192
VARIANTS = turns.variants(("summer", "winter"))

X0, X1, Y0, Y1 = -6.8, 2.4, -4.8, 2.2     # 主屋（棟は x の向き）
WX0, WX1, WY = -6.3, -1.5, 4.8            # 表へ出る翼（棟は y の向き）
GX1, GY0, GY1 = 6.9, -4.2, 1.4            # 車庫（主屋の右）
H, K, ZB = 5.5, 0.60, 2.75                # 壁の高さ・勾配・れんがの上端
GH = 2.75                                 # 車庫の壁の高さ
TREE = (-7.9, 7.7, 3.5, 1.55, 41)          # 庭の木（x, y, 高さ, 半径, 葉の種）

# 角の形（番号 4〜7。番号 4 の向き）
CX0, CX1, CY0, CY1 = -7.4, 4.2, -4.6, 2.4     # 主屋（棟は x の向き）
CWX0, CWX1, CWY = -2.2, 3.4, 6.6             # 街角の翼（棟は y の向き。右の軒は主屋の妻より内側）
CEX, CEY = 1.2, 5.1                         # 切り欠いた玄関の奥の壁
CGX0, CGX1, CGY0 = -0.4, 5.9, -9.0           # 車庫（主屋の裏。戸は +x）


def build(variant):
    season, n = turns.split(variant)
    P = root("house_garage")
    (corner if turns.is_corner(n) else straight)(P, season, n)
    return turns.turn(P, n)


def mats(P):
    """材質（角の形も同じ物を使う）"""
    m = base_mats(P, (0.90, 0.82, 0.66), sash=(0.17, 0.115, 0.08), trim=(0.80, 0.77, 0.70), metal=0.2)
    brick = bmat("bricktile", (0.37, 0.165, 0.105), P, rough=0.85, noise=(4, 0.10), bump=(60, 0.2), grime=(0.12, 0.3, 1.0))
    bricks(brick, P)
    tile = bmat("terracotta", (0.56, 0.235, 0.105), P, rough=0.75, spec=0.2, noise=(2.5, 0.13), bump=(30, 0.25))
    butt = bmat("terrabutt", (0.21, 0.075, 0.035), P, rough=0.85)
    door = bmat("door", (0.20, 0.09, 0.04), P, rough=0.5)
    gdoor = bmat("garagedoor", (0.72, 0.68, 0.59), P, rough=0.6)
    boards(gdoor, P, 0.55, 0.72, False, 0.2)
    return m, brick, tile, butt, door, gdoor


def block(P, name, x0, x1, y0, y1, z1, brick, m, zb=ZB):
    """下がれんが・上が明るい壁の箱"""
    box(name + "_plinth", x0 - 0.04, x1 + 0.04, y0 - 0.04, y1 + 0.04, 0, 0.35, m["stone"], parent=P)
    box(name + "_brick", x0, x1, y0, y1, 0.3, min(zb, z1), brick, parent=P)
    if z1 > zb:
        box(name + "_up", x0 + 0.04, x1 - 0.04, y0 + 0.04, y1 - 0.04, zb, z1, m["wall"], parent=P)
        box(name + "_band", x0 - 0.07, x1 + 0.07, y0 - 0.07, y1 + 0.07, zb - 0.08, zb + 0.14, m["trim"], parent=P)


def straight(P, season, n):
    """番号 0〜3 の形（正面 +y）"""
    m, brick, tile, butt, door, gdoor = mats(P)
    if season == "winter":
        winter(P)

    ym, hd = (Y0 + Y1) / 2, (Y1 - Y0) / 2
    wc, wh = (WX0 + WX1) / 2, (WX1 - WX0) / 2
    block(P, "main", X0, X1, Y0, Y1, H, brick, m)
    block(P, "wing", WX0, WX1, Y1 - 0.5, WY, H - 0.01, brick, m)
    prism("mgable", X0 + 0.04, X1 - 0.04, Y0 + 0.04, Y1 - 0.04, H, H + hd * K - 0.03, m["wall"], P)
    extrude("wgable", [(WX0 + 0.04, H - 0.01), (WX1 - 0.04, H - 0.01), (wc, H + wh * K - 0.04)], "y", ym, WY - 0.04, m["wall"], P)
    gable("mroof", "x", ym, hd, X0, X1, H, K, 0.4, 0.4, 0.5, tile, butt, m["trim"], P)
    yb = ym + (hd * K - wh * K) / K - 0.3                  # 翼の棟が主屋の屋根に当たる所
    gable("wroof", "y", wc, wh, yb, WY, H - 0.01, K, 0.0, 0.45, 0.5, tile, butt, m["trim"], P)

    # 車庫: 低い切妻（棟は y の向き）。戸は表
    gc, gh = (X1 + GX1) / 2, (GX1 - X1) / 2
    box("g_plinth", X1 + 0.1, GX1 + 0.04, GY0 - 0.04, GY1 + 0.04, 0, 0.35, m["stone"], parent=P)
    box("g_wall", X1 - 0.1, GX1, GY0, GY1, 0.3, GH, brick, parent=P)
    extrude("ggable", [(X1 + 0.05, GH), (GX1, GH), (gc, GH + gh * 0.5)], "y", GY0, GY1, m["wall"], P)
    gable("groof", "y", gc, gh, GY0, GY1, GH, 0.5, 0.35, 0.4, 0.35, tile, butt, m["trim"], P)
    wbox(P, "+y", GY1, gc - 1.72, gc + 1.72, -0.02, 0.07, 0.0, 2.42, m["trim"], name="gframe")
    wbox(P, "+y", GY1, gc - 1.55, gc + 1.55, -0.04, 0.10, 0.0, 2.25, gdoor, name="gdoor")

    # 玄関: 翼と車庫の間の入り隅。瓦の下屋を 1 本の柱で支える
    dx = 0.35
    entrance_door(P, "+y", Y1, dx, m, door, z=0.40)
    tiled("proof", [(WX1 - 0.02, Y1 + 1.9, 2.62), (X1 + 0.25, Y1 + 1.9, 2.62), (X1 + 0.25, Y1 + 0.02, 3.35), (WX1 - 0.02, Y1 + 0.02, 3.35)],
          tile, butt, P)
    beam("pgut", (WX1, Y1 + 1.95, 2.52), (X1 + 0.25, Y1 + 1.95, 2.52), 0.18, 0.24, m["trim"], P)
    box("ppost", X1 - 0.12, X1 + 0.12, Y1 + 1.55, Y1 + 1.79, 0.0, 2.55, m["trim"], parent=P)

    # 翼の 1 階の出窓（3 枚）と、その上の小さな屋根
    b0, b1, bd = wc - 1.45, wc + 1.45, 0.7
    wbox(P, "+y", WY, b0, b1, -0.05, bd, 0.0, 0.85, brick, name="bay")
    wbox(P, "+y", WY, b0 + 0.02, b1 - 0.02, -0.05, bd - 0.05, 0.85, 2.5, m["trim"], name="bay_in")
    panes(P, "+y", WY + bd - 0.05, b0 + 0.2, b1 - 0.2, 1.0, 2.3, 3, m, lit=(1,), curtains=(0,))
    wbox(P, "+x", b1 - 0.02, WY + 0.12, WY + bd - 0.17, -0.05, 0.01, 1.0, 2.3, m["g_hi"], name="bay_side")
    tiled("bayroof", [(b0 - 0.15, WY + bd + 0.25, 2.48), (b1 + 0.15, WY + bd + 0.25, 2.48), (b1 + 0.15, WY + 0.02, 3.0), (b0 - 0.15, WY + 0.02, 3.0)],
            tile, butt, P)

    # 2 階の窓と、右の面
    win(P, "+y", WY - 0.04, wc, 3.65, 1.9, 1.35, m, "both", None)
    win(P, "+y", Y1 - 0.04, 0.35, 3.75, 1.5, 1.2, m, "open", "warm")
    win(P, "+x", X1 - 0.04, ym + 0.2, 4.55, 1.5, 1.15, m, "both", "warm_dim")
    win(P, "+x", WX1 - 0.04, 3.5, 3.75, 0.9, 1.2, m, "top", None)
    win(P, "+x", GX1, -1.4, 1.1, 1.5, 0.95, m, "open", None)
    # 裏と左（番号 1〜3 で画面に出る面）: 窓・勝手口・室外機・株
    for a, k, lit in ((-5.2, "both", None), (-2.2, "open", "warm"), (0.9, "both", None)):
        win(P, "-y", Y0 + 0.04, a, 3.75, 1.4, 1.2, m, k, lit)
    win(P, "-y", Y0, -5.0, 1.0, 1.6, 1.2, m, "open", "warm_dim")
    win(P, "-y", Y0, 0.9, 1.0, 1.4, 1.2, m, "both")
    back_door(P, "-y", Y0, -2.2, m, door, 0.35)
    ac_unit(P, "-y", Y0, -0.6, m["trim"], m["g_lo"])
    win(P, "-y", GY0, gc, 1.15, 1.6, 0.95, m, "open")
    for a, up, low in ((ym - 1.8, None, "warm_dim"), (ym + 1.8, "warm", None)):
        win(P, "-x", X0 + 0.04, a, 3.75, 1.4, 1.2, m, "open" if up else "both", up)
        win(P, "-x", X0, a, 1.0, 1.4, 1.2, m, "open" if low else "both", low)
    win(P, "-x", WX0 + 0.04, 3.7, 3.75, 0.9, 1.2, m, "top", None)
    ac_unit(P, "-x", X0, ym, m["trim"], m["g_lo"])
    for i, (x, y) in enumerate(((-6.2, Y0 - 0.6), (-3.9, Y0 - 0.6), (1.4, Y0 - 0.6), (3.4, GY0 - 0.6), (5.6, GY0 - 0.6), (X0 - 0.6, -3.9), (X0 - 0.6, -2.6),
                                (X0 - 0.6, 1.2))):
        shrub(P, x, y, 0.45, 0.75, m["leaf"], 115 + i)

    # 車庫の前の車と、足元の株
    car(P, gc, 6.1, (0.17, 0.235, 0.27), front=1)
    for i, x in enumerate((WX0 + 0.45, WX1 - 0.4)):
        shrub(P, x, WY + 0.55, 0.42, 0.8, m["leaf"], 100 + i)
    for i, y in enumerate((-3.4, -2.4, 0.2)):
        shrub(P, GX1 + 0.6, y, 0.48, 0.75, m["leaf"], 110 + i)
    if n:                                       # 番号 1〜3 では、敷地に置くと切れるので建物の側に置く（番号 0 は敷地）
        garden_tree(P, *TREE)
    if season == "winter":
        winter_touch(P)


# ---------- 角の形（番号 4〜7） ----------
def corner(P, season, n):
    """番号 4 の向き（+y と +x が道）で作る"""
    m, brick, tile, butt, door, gdoor = mats(P)
    if season == "winter":
        winter(P)
    ym, hd = (CY0 + CY1) / 2, (CY1 - CY0) / 2
    wc, wh = (CWX0 + CWX1) / 2, (CWX1 - CWX0) / 2
    block(P, "main", CX0, CX1, CY0, CY1, H, brick, m)
    # 翼: 1 階は角を切り欠いた 2 つの箱、2 階は張り出す
    for i, (a0, a1, b0, b1) in enumerate(((CWX0, CEX, CY1 - 0.5, CWY), (CEX - 0.2, CWX1, CY1 - 0.5, CEY))):
        box("wing_plinth", a0 - 0.04, a1 + 0.04, b0, b1 + 0.04, 0, 0.35 - 0.01 * i, m["stone"], parent=P)
        box("wing_brick", a0, a1, b0, b1, 0.3, ZB - 0.01 * i, brick, parent=P)
    box("wing_up", CWX0 + 0.04, CWX1 - 0.04, CY1 - 0.5, CWY - 0.04, ZB, H - 0.01, m["wall"], parent=P)
    box("wing_band", CWX0 - 0.07, CWX1 + 0.07, CY1 - 0.4, CWY + 0.07, ZB - 0.10, ZB + 0.14, m["trim"], parent=P)
    prism("mgable", CX0 + 0.04, CX1 - 0.04, CY0 + 0.04, CY1 - 0.04, H, H + hd * K - 0.03, m["wall"], P)
    extrude("wgable", [(CWX0 + 0.04, H - 0.01), (CWX1 - 0.04, H - 0.01), (wc, H + wh * K - 0.04)], "y", ym, CWY - 0.04, m["wall"], P)
    gable("mroof", "x", ym, hd, CX0, CX1, H, K, 0.4, 0.4, 0.5, tile, butt, m["trim"], P)
    yb = ym + (hd - wh) - 0.3
    gable("wroof", "y", wc, wh, yb, CWY, H - 0.01, K, 0.0, 0.45, 0.5, tile, butt, m["trim"], P)

    # 玄関: 角の柱、床、+y を向く戸、+x の側の縦長の窓
    box("porch_floor", CEX - 0.05, CWX1 + 0.17, CEY - 0.05, CWY + 0.1, 0.0, 0.255, m["stone"], parent=P)
    wbox(P, "+y", CEY, CEX, CWX1 - 0.12, -0.02, 0.04, 0.3, ZB - 0.12, m["wall"], name="recess")     # 奥の壁は明るく（濃い戸を読ませる）
    wbox(P, "+x", CEX, CEY + 0.04, CWY - 0.12, -0.02, 0.04, 0.3, ZB - 0.12, m["wall"], name="recess")
    entrance_door(P, "+y", CEY + 0.04, 2.55, m, door, z=0.42, w=0.95, frame=m["trim"], steps=0.9)
    panes(P, "+x", CEX + 0.04, 5.5, 6.2, 0.9, 2.3, 1, m, lit=(0,))
    a, b = CWX1 - 0.16, CWY - 0.16
    box("ppostb", a - 0.18, a + 0.18, b - 0.18, b + 0.18, 0.0, 0.7, brick, parent=P)
    box("ppost", a - 0.09, a + 0.09, b - 0.09, b + 0.09, 0.65, ZB - 0.08, m["trim"], parent=P)

    # 翼の表の出窓と小さな屋根、2 階の窓
    bc = (CWX0 + CEX) / 2
    b0, b1, bd = bc - 1.3, bc + 1.3, 0.7
    wbox(P, "+y", CWY, b0, b1, -0.05, bd, 0.0, 0.85, brick, name="bay")
    wbox(P, "+y", CWY, b0 + 0.02, b1 - 0.02, -0.05, bd - 0.05, 0.85, 2.5, m["trim"], name="bay_in")
    panes(P, "+y", CWY + bd - 0.05, b0 + 0.2, b1 - 0.2, 1.0, 2.3, 3, m, lit=(1,), curtains=(0,))
    for side, p in (("+x", b1 - 0.02), ("-x", b0 + 0.02)):
        wbox(P, side, p, CWY + 0.12, CWY + bd - 0.17, -0.05, 0.01, 1.0, 2.3, m["g_hi"], name="bay_side")
    tiled("bayroof", [(b0 - 0.15, CWY + bd + 0.25, 2.48), (b1 + 0.15, CWY + bd + 0.25, 2.48), (b1 + 0.15, CWY + 0.02, 3.0), (b0 - 0.15, CWY + 0.02, 3.0)],
            tile, butt, P)
    win(P, "+y", CWY - 0.04, wc, 3.65, 1.9, 1.35, m, "both", None)
    win(P, "+x", CWX1 - 0.04, 4.6, 3.7, 1.6, 1.25, m, "open", "warm")
    win(P, "+x", CWX1, 3.75, 1.0, 1.4, 1.2, m, "both")
    win(P, "-x", CWX0 + 0.04, 4.6, 3.7, 1.3, 1.2, m, "both", None)
    win(P, "-x", CWX0, 4.6, 1.0, 1.3, 1.2, m, "open", "warm_dim")

    # 主屋: 表の左・妻の 2 面・裏
    panes(P, "+y", CY1, -6.4, -2.6, 0.75, 2.3, 3, m, lit=(0,), curtains=(2,))
    for a, k in ((-5.9, "both"), (-3.1, "open")):
        win(P, "+y", CY1 - 0.04, a, 3.7, 1.4, 1.2, m, k, None)
    win(P, "+x", CX1 - 0.04, ym - 0.6, 4.3, 1.5, 1.2, m, "both", "warm_dim")
    win(P, "+x", CX1, ym - 0.6, 1.0, 1.5, 1.2, m, "left")
    for a, lit in ((ym - 1.6, None), (ym + 1.6, "warm")):
        win(P, "-x", CX0 + 0.04, a, 3.7, 1.4, 1.2, m, "open" if lit else "both", lit)
        win(P, "-x", CX0, a, 1.0, 1.4, 1.2, m, "both")
    for a, k, lit in ((-5.9, "both", None), (-3.0, "open", "warm"), (1.8, "both", None)):
        win(P, "-y", CY0 + 0.04, a, 3.7, 1.4, 1.2, m, k, lit)
    win(P, "-y", CY0, -5.9, 1.0, 1.5, 1.2, m, "open", "warm_dim")
    back_door(P, "-y", CY0, -3.0, m, door)
    ac_unit(P, "-y", CY0, -1.5, m["trim"], m["g_lo"])
    ac_unit(P, "-x", CX0, ym, m["trim"], m["g_lo"])

    # 車庫: 低い切妻（棟は x の向き）。戸は脇の道へ
    gc, gh = (CGY0 + CY0) / 2, (CY0 - CGY0) / 2
    box("g_plinth", CGX0 - 0.04, CGX1 + 0.04, CGY0 - 0.04, CY0 - 0.1, 0, 0.34, m["stone"], parent=P)
    box("g_wall", CGX0, CGX1, CGY0, CY0 + 0.1, 0.3, GH, brick, parent=P)
    extrude("ggable", [(CGY0, GH), (CY0 - 0.05, GH), (gc, GH + gh * 0.5)], "x", CGX0, CGX1, m["wall"], P)
    gable("groof", "x", gc, gh, CGX0, CGX1, GH, 0.5, 0.35, 0.4, 0.35, tile, butt, m["trim"], P)
    wbox(P, "+x", CGX1, gc - 1.72, gc + 1.72, -0.02, 0.07, 0.0, 2.42, m["trim"], name="gframe")
    wbox(P, "+x", CGX1, gc - 1.55, gc + 1.55, -0.04, 0.10, 0.0, 2.25, gdoor, name="gdoor")
    for a in (0.9, 3.7):
        win(P, "-y", CGY0, a, 1.15, 1.4, 0.95, m, "open")
    win(P, "-x", CGX0, gc - 0.6, 1.15, 1.3, 0.95, m, "open")
    turned(P, (9.6, gc), 90, lambda: car(P, 0, 0, (0.17, 0.235, 0.27), front=1))

    for i, (x, y) in enumerate(((CWX0 + 0.4, CWY + 0.6), (-6.6, CY1 + 0.6), (-4.6, CY1 + 0.6), (-3.6, CY1 + 0.6), (CX1 + 0.6, -3.6), (CX1 + 0.6, 0.6),
                                (CX1 + 0.6, 1.6), (CWX1 + 0.6, 3.2), (CWX1 + 0.6, 4.2),
                                (CX0 - 0.6, -3.8), (CX0 - 0.6, 1.8), (CX0 - 0.6, 0.9), (-6.9, CY0 - 0.6), (-4.6, CY0 - 0.6), (0.9, CGY0 - 0.6),
                                (2.3, CGY0 - 0.6), (3.7, CGY0 - 0.6))):
        shrub(P, x, y, 0.45, 0.75, m["leaf"], 100 + i)
    garden_tree(P, -8.8, 8.2, 3.5, 1.55, 41)
    if season == "winter":
        winter_touch(P)
