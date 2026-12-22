"""大型の駐機場の案 B: 丸いガラスの待合と、2 段に伸びる搭乗橋、奥の角の照明の塔。会社の色は、搭乗橋の側面の全部（色1）と、丸い屋根の上の番号の塔（色2）。MIT License。"""
import math

from parts_airport import *  # noqa: F401,F403
from parts_airport import Site, VARIANTS, apron_full, bag_cart  # noqa: F401
from stand_a import digit_one, marks

CELL, ORIGIN_Y = 256, 192
RX, RY, R = -10.35, -1.6, 2.45    # 丸い待合の中心・半径
H = 5.0


def build(variant):
    sc = Site(variant)
    B, pc, C = sc.B, sc.pc, sc.C
    apron_full(sc)
    marks(sc)
    # 低い棟（待合の後ろの帯）
    B(-12.7, -10.9, -5.28, 3.17, 0, 0.35, "conc", name="plinth")
    B(-12.65, -10.95, -5.25, 3.14, 0.3, 3.5, "offwhite", name="wing")
    B(-12.75, -10.8, -5.35, 3.27, 3.5, 3.78, "coping", name="wingroof")
    B(-12.55, -11.0, -5.15, 3.07, 3.78, 3.8, "membrane", name="wingtop")
    B(-10.95, -10.85, 1.2, 2.7, 0.3, 2.5, "door", name="shutter")
    B(-12.2, -11.4, 3.14, 3.22, 0.3, 2.3, "door", name="sidedoor")
    # 丸い待合: 台・ガラス・柱・庇のような屋根
    C(RX, RY, 0.2, R + 0.08, 0.4, "z", "conc", verts=48, name="base")
    C(RX, RY, 1.55, R - 0.12, 2.4, "z", "offwhite", verts=48, name="lower")
    C(RX, RY, 2.88, R + 0.05, 0.3, "z", "white", verts=48, name="floorband")
    C(RX, RY, 3.75, R - 0.08, 1.6, "z", "glass_hi", verts=48, name="lounge")
    for k in range(12):
        t = math.pi * 2 * (k + 0.5) / 12
        x, y = RX + (R - 0.05) * math.cos(t), RY + (R - 0.05) * math.sin(t)
        B(x - 0.09, x + 0.09, y - 0.09, y + 0.09, 3.0, 4.55, "white", name="mull")
    C(RX, RY, 4.68, R + 0.35, 0.3, "z", "white", verts=48, name="roofrim")
    C(RX, RY, 4.86, R + 0.05, 0.1, "z", "roof", verts=48, name="rooftop")
    # 屋根の上の番号の塔（四角い灯籠。色2）
    B(RX - 0.55, RX + 0.55, RY - 0.55, RY + 0.55, 4.9, 5.15, "steel", name="lanternbase")
    pc(RX - 0.8, RX + 0.8, RY - 0.8, RY + 0.8, 5.15, 7.15, sub=True, name="lantern")
    digit_one(sc, RX + 0.81, RY, 6.15, 1.4)
    # 搭乗橋: 太い筒と、その中から伸びる細い筒。側面は色1
    y0, y1 = RY - 1.05, RY + 1.05
    for (xa, xb, g, za, zb) in ((RX + R - 0.25, -5.75, 0.0, 2.95, 4.95), (-5.75, -3.35, 0.24, 3.12, 4.72)):
        pc(xa, xb, y0 + g, y1 - g, za, zb - 0.14, faces=("sw", "se"), base="offwhite", name="bridge")
        B(xa, xb + 0.06, y0 + g - 0.08, y1 - g + 0.08, zb - 0.14, zb, "silver", name="bridgeroof")
        B(xa, xb + 0.05, y0 + g - 0.06, y1 - g + 0.06, za - 0.14, za, "steel_lt", name="bridgefloor")
        n = 3 if g == 0 else 2                 # 小窓
        for k in range(n):
            x = xa + (xb - xa) * (k + 0.5) / n
            B(x - 0.3, x + 0.3, y1 - g, y1 - g + 0.05, za + 1.0, zb - 0.42, "glass", name="porthole")
    B(-3.45, -2.95, y0 + 0.0, y1 - 0.0, 2.9, 4.95, "steel", name="hood")
    B(-2.95, -2.90, y0 + 0.35, y1 - 0.35, 3.15, 4.6, "sky", name="hooddoor")
    # 橋の脚
    B(-4.75, -4.25, RY - 0.25, RY + 0.25, 1.0, 3.0, "steel_lt", name="leg")
    B(-5.0, -4.0, RY - 1.1, RY + 1.1, 0.72, 1.05, "gsey", name="axle")
    for y in (RY - 0.9, RY + 0.9):
        C(-4.5, y, 0.5, 0.5, 0.45, "y", "tyre", verts=20, name="wheel")
    # 照明の塔（奥の角。翼の届かない所）
    mx, my = -11.6, -11.6
    B(mx - 0.55, mx + 0.55, my - 0.55, my + 0.55, 0, 0.6, "conc", name="mastbase")
    B(mx - 0.24, mx + 0.24, my - 0.24, my + 0.24, 0.6, 12.4, "steel_lt", name="mast")
    B(mx - 1.5, mx + 1.5, my + 0.1, my + 0.45, 12.0, 13.2, "steel", name="lampframe")
    for k in range(3):
        B(mx - 1.35 + k * 0.95, mx - 0.55 + k * 0.95, my + 0.45, my + 0.52, 12.15, 13.05, "lamp", name="lamp")
    bag_cart(sc, -7.9, 6.6)
    bag_cart(sc, -7.9, 9.7)
    return sc.finish()
