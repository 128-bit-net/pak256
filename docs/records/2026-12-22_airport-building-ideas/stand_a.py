"""大型の駐機場の案 A: 今の形（低い箱のゲートと 1 本の搭乗橋）のまま、写実的に描き直した物。会社の色は、ゲートの屋根の縁と搭乗橋の帯（色1）と、乗り場の番号の板（色2）。MIT License。"""
from parts_airport import *  # noqa: F401,F403
from parts_airport import Site, VARIANTS, apron_full, bag_cart, rect, windows  # noqa: F401

CELL, ORIGIN_Y = 256, 192
X0, X1, Y0, Y1, H = -12.67, -8.98, -5.28, 3.17, 5.0           # ゲート（今の絵と同じ）
BX1, BY0, BY1, BZ0, BZ1 = -3.70, -2.64, -0.53, 3.2, 4.6 + 0.15   # 搭乗橋（今の絵の位置）


def marks(sc):
    """誘導の線と、胴の真ん中が止まる所の印（今の絵と同じ位置）。"""
    w = 0.012 * 26.4
    rect(sc, -w, w, -T, T, 0.028, "yellow", "line")
    rect(sc, -0.16 * 26.4, 0.16 * 26.4, -0.014 * 26.4, 0.014 * 26.4, 0.038, "yellow", "stopline")


def digit_one(sc, x, y, z, h, m="dark"):
    """番号の「1」（+x の面）。"""
    sc.B(x, x + 0.04, y - 0.16, y + 0.16, z - h / 2, z + h / 2, m, name="digit")
    sc.B(x, x + 0.04, y + 0.16, y + 0.42, z + h / 2 - 0.34, z + h / 2 - 0.02, m, name="digit")


def build(variant):
    sc = Site(variant)
    B, pc = sc.B, sc.pc
    apron_full(sc)
    marks(sc)
    B(X0 - 0.05, X1 + 0.06, Y0 - 0.06, Y1 + 0.06, 0, 0.35, "conc", name="plinth")
    B(X0, X1, Y0, Y1, 0.3, H - 0.5, "cream", name="wall")
    B(X0 + 0.25, X1 - 0.25, Y0 + 0.25, Y1 - 0.25, H - 0.5, H - 0.12, "membrane", name="roof")
    z0, z1 = H - 0.62, H
    pc(X1 - 0.3, X1 + 0.1, Y0 - 0.1, Y1 + 0.1, z0, z1, name="edge")
    pc(X0 - 0.05, X1 - 0.3, Y1 - 0.3, Y1 + 0.1, z0, z1, name="edge")
    pc(X0 - 0.05, X0 + 0.28, Y0 - 0.1, Y1 - 0.3, z0, z1, name="edge")
    pc(X0 + 0.28, X1 - 0.3, Y0 - 0.1, Y0 + 0.28, z0, z1, name="edge")
    B(-11.7, -10.3, -4.3, -2.7, H - 0.13, H + 0.75, "steel_lt", name="aircon")
    sc.C(-11.0, -3.5, H + 0.78, 0.45, 0.12, "z", "dark", name="fan")
    # 正面（+x）: 待合の窓・地上の戸。妻（+y）: 窓と戸
    windows(sc, "+x", X1, (1.35,), 2.3, 2.5, 3.9)
    B(X1, X1 + 0.1, 0.2, 2.6, 0.2, 2.0, "white", name="shutterframe")
    B(X1, X1 + 0.14, 0.4, 2.4, 0.3, 1.85, "door", name="shutter")
    windows(sc, "+y", Y1, (-10.8,), 2.2, 2.5, 3.9)
    B(-12.2, -11.2, Y1, Y1 + 0.09, 0.2, 2.1, "white", name="sideframe")
    B(-12.05, -11.35, Y1, Y1 + 0.12, 0.3, 1.98, "door", name="sidedoor")
    # 搭乗橋: 箱の胴・ガラスの帯・色1 の帯・先の丸い口
    B(X1, BX1 + 0.6, BY0, BY1, BZ0, BZ1 - 0.12, "offwhite", name="bridge")
    B(X1 + 0.1, BX1 + 0.4, BY1, BY1 + 0.04, BZ0 + 0.62, BZ1 - 0.35, "glass_hi", name="bridgeglass")
    for x in (-7.8, -6.6, -5.4, -4.2):
        B(x - 0.09, x + 0.09, BY1, BY1 + 0.07, BZ0 + 0.55, BZ1 - 0.3, "white", name="bridgepost")
    pc(X1 + 0.1, BX1 + 0.62, BY1 - 0.02, BY1 + 0.10, BZ0 - 0.05, BZ0 + 0.55, name="bridgeband")
    B(X1 + 0.1, BX1 + 0.65, BY0 - 0.08, BY1 + 0.12, BZ1 - 0.12, BZ1 + 0.02, "roof", name="bridgeroof")
    B(BX1 + 0.02, BX1 + 0.75, BY0 - 0.25, BY1 + 0.25, BZ0 - 0.1, BZ1 + 0.1, "steel", name="hood")
    B(BX1 + 0.75, BX1 + 0.80, BY0 + 0.25, BY1 - 0.25, BZ0 + 0.1, BZ1 - 0.25, "sky", name="hooddoor")
    # 橋の脚（2 本の柱と車輪の台）
    for y in (BY0 + 0.3, BY1 - 0.3):
        B(-4.22, -3.88, y - 0.18, y + 0.2, 0.75, BZ0, "steel_lt", name="leg")
    B(-4.35, -3.75, BY0 + 0.05, BY1 - 0.05, 0.75, 1.1, "gsey", name="axle")
    for y in (BY0 + 0.25, BY1 - 0.25):
        sc.C(-4.05, y, 0.45, 0.45, 0.46, "y", "tyre", verts=20, name="wheel")
    # 乗り場の番号の板（屋根の上。色2）
    for y in (-0.9, 1.9):
        B(X1 - 0.75, X1 - 0.55, y - 0.1, y + 0.1, H - 0.15, H + 0.5, "steel", name="signleg")
    pc(X1 - 0.8, X1 - 0.5, -0.75 - 0.5, 1.75 + 0.5, H + 0.35, H + 2.35, sub=True, name="sign")
    digit_one(sc, X1 - 0.49, 0.5, H + 1.35, 1.45)
    bag_cart(sc, -7.6, 6.6)
    bag_cart(sc, -7.6, 9.7)
    return sc.finish()
