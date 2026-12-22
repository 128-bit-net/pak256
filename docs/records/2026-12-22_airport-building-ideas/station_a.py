"""空港の駅の案 A: 今の形（細長い平屋と管制塔）のまま、写実的に描き直した物。会社の色は、屋根と庇と塔の縁の帯（色1）と、案内板の面（色2）。MIT License。"""
from parts_airport import *  # noqa: F401,F403
from parts_airport import Site, VARIANTS, bag_cart, plane_icon, stand_small, windows, windsock  # noqa: F401

CELL, ORIGIN_Y = 256, 192
X0, X1, Y0, Y1, H = -12.94, -9.24, -10.56, 10.56, 4.0     # 今の絵のターミナルと同じ
TX0, TX1, TY0, TY1, TH = -12.15, -10.03, -10.03, -7.40, 7.5   # 管制の塔


def build(variant):
    sc = Site(variant)
    B, pc = sc.B, sc.pc
    stand_small(sc)
    # 本体
    B(X0 - 0.04, X1 + 0.06, Y0 - 0.06, Y1 + 0.06, 0, 0.35, "conc", name="plinth")
    B(X0, X1, Y0, Y1, 0.3, H - 0.45, "cream", name="wall")
    # 屋根: 灰の屋根と、縁の帯（色1）
    B(X0 + 0.2, X1 - 0.2, Y0 + 0.2, Y1 - 0.2, H - 0.45, H - 0.08, "membrane", name="roof")
    for y in range(-3, 4):
        B(X0 + 0.35, X1 - 0.35, y * 2.7 + 0.9 - 0.13, y * 2.7 + 0.9 + 0.13, H - 0.08, H - 0.03, "rib", name="rib")
    pc(X1 - 0.3, X1 + 0.12, Y0 - 0.12, Y1 + 0.12, H - 0.62, H, name="fascia")
    pc(X0 - 0.02, X1 - 0.3, Y1 - 0.3, Y1 + 0.12, H - 0.62, H, name="fascia")
    pc(X0 - 0.02, X0 + 0.28, Y0 - 0.12, Y1 - 0.3, H - 0.62, H, name="fascia")
    pc(X0 + 0.28, X1 - 0.3, Y0 - 0.12, Y0 + 0.2, H - 0.62, H, name="fascia")
    # 乗り場の側（+x）: 窓・出入口 2 つ
    windows(sc, "+x", X1, (-8.9, -6.4, 3.4, 5.9, 8.6), 1.7, 1.15, 2.75)
    for a in (-2.9, 0.9):
        B(X1, X1 + 0.10, a - 1.35, a + 1.35, 0.2, 2.75, "white", name="doorframe")
        B(X1, X1 + 0.13, a - 1.15, a - 0.08, 0.3, 2.55, "glass", name="doorglass")
        B(X1, X1 + 0.13, a + 0.08, a + 1.15, 0.3, 2.55, "glass", name="doorglass")
    # 乗り場の庇（柱 4 本。縁が色1）
    cy0, cy1, cx1 = -5.1, 3.1, X1 + 2.3
    B(X1, cx1 - 0.25, cy0 + 0.25, cy1 - 0.25, 2.98, 3.14, "rib", name="canopy")
    pc(cx1 - 0.25, cx1, cy0, cy1, 2.82, 3.2, name="canopyedge")
    pc(X1 + 0.13, cx1 - 0.25, cy1 - 0.25, cy1, 2.82, 3.2, name="canopyedge")
    for y in (cy0 + 0.5, -1.0, cy1 - 0.5):
        B(cx1 - 0.55, cx1 - 0.27, y - 0.14, y + 0.14, 0, 2.98, "white", name="post")
    # 妻（+y）: 通用口と窓
    B(-10.55, -9.65, Y1, Y1 + 0.08, 0.2, 2.45, "white", name="sideframe")
    B(-10.42, -9.78, Y1, Y1 + 0.11, 0.3, 2.32, "door", name="sidedoor")
    windows(sc, "+y", Y1, (-11.75,), 1.3, 1.2, 2.7)
    # 管制の塔: 下は壁、上はガラスの部屋
    B(TX0, TX1, TY0, TY1, H - 0.1, 5.35, "cream", name="tower")
    B(TX0 - 0.35, TX1 + 0.35, TY0 - 0.35, TY1 + 0.35, 5.35, 5.6, "coping", name="cabfloor")
    B(TX0 - 0.12, TX1 + 0.12, TY0 - 0.12, TY1 + 0.12, 5.6, 6.85, "glass_hi", name="cab")
    B(TX0 - 0.16, TX1 + 0.16, TY0 - 0.16, TY1 + 0.16, 5.6, 5.85, "white", name="cabsill")
    for x in (TX0 - 0.12, TX1 + 0.12):
        for y in (TY0 - 0.12, (TY0 + TY1) / 2, TY1 + 0.12):
            B(x - 0.1, x + 0.1, y - 0.1, y + 0.1, 5.6, 6.85, "white", name="cabpost")
    pc(TX0 - 0.45, TX1 + 0.45, TY0 - 0.45, TY1 + 0.45, 6.85, TH - 0.12, faces=("sw", "se"), base="roof", name="cabroof")
    B(TX0 - 0.2, TX1 + 0.2, TY0 - 0.2, TY1 + 0.2, TH - 0.12, TH, "roof", name="cabtop")
    # 屋根の上の案内板（色2 に黒い飛行機。乗り場の側と妻の側から見える）
    B(-11.3, -11.1, 5.4, 5.6, H - 0.1, H + 0.5, "steel", name="signleg")
    B(-11.3, -11.1, 8.6, 8.8, H - 0.1, H + 0.5, "steel", name="signleg")
    pc(-11.35, -11.05, 4.9, 9.3, H + 0.4, H + 2.6, sub=True, name="sign")
    plane_icon(sc, "+x", -11.05, 7.1, H + 1.5, 1.0, "dark", turn=0.0)
    # 外の物
    windsock(sc, -11.6, 12.2, 6.6)
    bag_cart(sc, -7.9, 6.3)
    bag_cart(sc, -7.9, 9.3)
    return sc.finish()
