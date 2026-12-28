"""大型の駐機場（pak256_airport_large）のモデル: 低い箱のゲートと 1 本の搭乗橋（#885 の案 A）に、案 B の照明の塔を足した物（#901）。MIT License。
会社の色は、ゲートの屋根の縁と搭乗橋の帯（色1）と、飛行機の印の板（色2）。変種は parts_airport.py（層は全部 = 後ろの絵）。
"""
from common import glow_point
from parts_airport import PLACE_EDGE, T, Site, apron_full, bag_cart, plane_icon, rect, variants, windows

CELL, ORIGIN_Y = 256, 192
GLOW_R = 9.0                       # 床の光の円の半径（m）
VARIANTS = variants("a")
REF = 0.5                           # 胴の真ん中が止まる所の印（つながる辺からの距離。どの向きも升の中央。draw_airport_large.py の REF_ALONG と同じ。tools/test_air_large.py が見る）
X0, X1, Y0, Y1, H = -12.67, -8.98, -5.28, 3.17, 5.0           # ゲート（今の絵と同じ）
BX1, BY0, BY1, BZ0, BZ1 = -3.70, -2.64, -0.53, 3.2, 4.6 + 0.15   # 搭乗橋（今の絵の位置）


def marks(sc):
    """誘導の線（つながる辺から升の中央まで）と、胴の真ん中が止まる所の印（升の中央。#1221）。"""
    w = 0.012 * 26.4
    y = T - REF * 26.4
    rect(sc, -w, w, y, T, 0.028, "yellow", "line")
    rect(sc, -0.16 * 26.4, 0.16 * 26.4, y - 0.014 * 26.4, y + 0.014 * 26.4, 0.038, "yellow", "stopline")


def build(variant):
    sc = Site(variant, PLACE_EDGE)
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
    B(-11.75, -10.55, 1.25, 2.35, H - 0.13, H + 0.40, "steel_lt", name="roofbox")   # 屋上の点検口の箱（#1244。飛行機の印の板に隠れない所）
    # 正面（+x）: 待合の窓・地上の戸。妻（+y）: 窓と戸
    windows(sc, "+x", X1, (1.35,), 2.3, 2.5, 3.9, lit=(1.35,), light="warm")
    B(X1, X1 + 0.1, 0.2, 2.6, 0.2, 2.0, "white", name="shutterframe")
    B(X1, X1 + 0.14, 0.4, 2.4, 0.3, 1.85, "door", name="shutter")
    windows(sc, "+y", Y1, (-10.8,), 2.2, 2.5, 3.9, lit=(-10.8,), light="warm")
    B(-12.2, -11.2, Y1, Y1 + 0.09, 0.2, 2.1, "white", name="sideframe")
    B(-12.05, -11.35, Y1, Y1 + 0.12, 0.3, 1.98, "door", name="sidedoor")
    # 搭乗橋: 箱の胴・ガラスの帯・色1 の帯・先の丸い口
    B(X1, BX1 + 0.6, BY0, BY1, BZ0, BZ1 - 0.12, "offwhite", name="bridge")
    B(X1 + 0.1, BX1 + 0.4, BY1, BY1 + 0.04, BZ0 + 0.62, BZ1 - 0.35, sc.lit("glass_hi", "warm_dim"), name="bridgeglass")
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
    # 飛行機の印の板（屋根の上。色2。番号は、並べると同じ番号になるので使わない）
    for y in (-0.9, 1.9):
        B(X1 - 0.75, X1 - 0.55, y - 0.1, y + 0.1, H - 0.15, H + 0.5, "steel", name="signleg")
    pc(X1 - 0.8, X1 - 0.5, -0.75 - 0.5, 1.75 + 0.5, H + 0.35, H + 2.35, sub=True, name="sign")
    plane_icon(sc, "+x", X1 - 0.5, 0.5, H + 1.35, 0.92, "dark")
    # 照明の塔（奥の角。翼の届きにくい所で、大型機が止まっても場所が分かる）
    mx, my = -11.6, -11.6
    B(mx - 0.55, mx + 0.55, my - 0.55, my + 0.55, 0, 0.6, "conc", name="mastbase")
    B(mx - 0.24, mx + 0.24, my - 0.24, my + 0.24, 0.6, 12.4, "steel_lt", name="mast")
    B(mx - 1.5, mx + 1.5, my + 0.1, my + 0.45, 12.0, 13.2, "steel", name="lampframe")
    for k in range(3):
        B(mx - 1.35 + k * 0.95, mx - 0.55 + k * 0.95, my + 0.44, my + 0.52, 12.15, 13.05, sc.lit("lamp", "lamp"), name="lamp")
    # 雪: ゲートの屋根（縁の色1 は出しておく）・空調・搭乗橋・板と灯りの上
    sc.cap(X0 + 0.28, X1 - 0.3, Y0 + 0.28, Y1 - 0.3, H - 0.12, 0.10, inset=0.02)
    sc.cap(-11.7, -10.3, -4.3, -2.7, H + 0.75, 0.22)
    sc.cap(-11.75, -10.55, 1.25, 2.35, H + 0.40, 0.14)
    sc.cap(X1 + 0.12, BX1 + 0.02, BY0 - 0.08, BY1 + 0.12, BZ1 + 0.02, 0.15)
    sc.cap(BX1 + 0.02, BX1 + 0.75, BY0 - 0.25, BY1 + 0.25, BZ1 + 0.1, 0.15)
    sc.cap(X1 - 0.8, X1 - 0.5, -1.25, 2.25, H + 2.35, 0.14, inset=0.02)
    sc.cap(mx - 1.5, mx + 1.5, my + 0.1, my + 0.45, 13.2, 0.14, inset=0.02)
    for x, y, r in ((0.0, 0.0, 13.0), (-4.0, -4.0, GLOW_R), (-4.0, 4.0, GLOW_R), (4.0, -4.0, GLOW_R), (4.0, 4.0, GLOW_R)):   # 駐機場の床の淡い光（#1449）。ゲートと照明の塔の側から、胴の下まで
        glow_point(x, y, 0.05, parent=sc.P, radius=r)
    bag_cart(sc, -7.6, 6.6)
    bag_cart(sc, -7.6, 9.7)
    return sc.finish()
