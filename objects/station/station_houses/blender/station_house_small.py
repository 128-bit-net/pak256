"""小さい駅舎（pak256_station_house_small。#1086。1×1、待合と改札）の Blender モデル。MIT License。

クリームの壁・赤茶の瓦の切妻に、駅前を向く時計の切妻と車寄せ。線路の側は、ホームと同じ高さの帯と、今の駅の屋根と同じ高さの庇。
会社の色: 庇と車寄せの縁・軒の帯 = 色1、駅名の板 = 色2。
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import parts_house_station as H  # noqa: E402

VARIANTS, CELL, ORIGIN_Y = H.VARIANTS, 256, 192
TILES = None                               # build が、向きごとに決める（run.py が build の後に読む）
E, PZ = H.E, H.PZ
X0, X1, Y0, Y1 = -8.6, 5.4, -9.4, -0.6      # 本体の壁
EAVE, RIDGE = PZ + 3.7, PZ + 6.7
W1, WY0, WE = 10.6, -8.8, PZ + 2.95          # 脇の棟（便所・倉庫）の +x の端・-y の端・軒


def tiled(s, axis_x0, axis_x1, ya, yb, ze, zr, ov=0.75):
    """棟が x の向きの切妻の瓦屋根。軒の帯が会社の色1。"""
    ym = (ya + yb) / 2
    k = (zr - ze) / (yb - ya) * 2
    x0, x1 = axis_x0 - 0.55, axis_x1 + 0.55
    zo = ze - ov * k
    for y, sg in ((ya, -1), (yb, 1)):
        s.ext("x", [(y + sg * ov, zo), (ym, zr), (ym, zr - 0.26), (y + sg * ov, zo - 0.26)], x0 + 0.05, x1 - 0.05, "wood", "roofdeck")
        if sg > 0:                                 # 線路の側は庇の縁が色1（重ねると、雪の絵で点線になる）
            s.company(s.b(x0, x1, *sorted((y + sg * (ov - 0.04), y + sg * (ov + 0.2))), zo - 0.36, zo + 0.10, "under", name="eaveband"))
        if s.winter:
            H.snow_courses("roofsnow", s.P, x0 + 0.05, x1 - 0.05, y + sg * ov, zo, ym, zr, 0.0, 0.26, 0.62, 0.03, 0.06, s.m["snow"])
        else:
            H.roof_courses("tiles", s.P, x0, x1, y + sg * ov, zo, ym, zr, 0.0, 0.62, 0.15, s.m["tile"], s.m["tile_dk"], 0.12)
    if not s.winter:
        s.b(x0 - 0.02, x1 + 0.02, ym - 0.24, ym + 0.24, zr - 0.05, zr + 0.22, "tile_dk", name="ridge")
    for x in (x0, x1 - 0.12):                      # 破風板
        for y, sg in ((ya, -1), (yb, 1)):
            s.ext("x", [(y + sg * ov, zo - 0.02), (ym, zr - 0.02), (ym, zr - 0.42), (y + sg * ov, zo - 0.42)], x, x + 0.12, "frame", "barge")


def build(variant):
    global TILES
    TILES = H.tiles("station_house_small", variant)
    s = H.House(variant)
    b, on = s.b, s.on
    # ---- 敷地 ----
    s.box("pave", -E, E, -9.2, E, 0.05)
    b(-E, E, -E, -9.0, 0.0, PZ - 0.16, "floor_side", name="apronbody")          # ホームと同じ高さの帯（手前の壁の下まで続く床の台）
    b(-E, E, -E, -9.0, PZ - 0.16, PZ, "floor", name="apron")
    b(X0 - 0.5, W1 + 0.4, -9.0, Y1 + 0.35, 0.0, PZ - 0.02, "plinth", name="plinth")
    b(-E, X0 - 0.5, -9.4, -9.04, PZ - 0.02, PZ + 0.16, "kerb", name="apronkerb")
    b(W1 + 0.4, E, -9.4, -9.04, PZ - 0.02, PZ + 0.16, "kerb", name="apronkerb")
    if s.winter:
        b(-E, X0 - 0.6, -10.6, -9.4, PZ - 0.02, PZ + 0.24, "snow", bevel=0.1, name="snowbank")
        b(W1 + 0.5, E, -10.6, -9.4, PZ - 0.02, PZ + 0.24, "snow", bevel=0.1, name="snowbank")
    # ---- 本体 ----
    b(X0, X1, Y0, Y1, PZ - 0.05, EAVE, "wall", name="body")
    ym = (Y0 + Y1) / 2
    s.ext("x", [(Y0, EAVE), (Y1, EAVE), (ym, RIDGE - 0.12)], X0, X1, "wall", "gable")
    b(X0 - 0.07, X1 + 0.07, Y0 - 0.07, Y1 + 0.07, PZ - 0.04, PZ + 0.75, "stone", name="dado")
    for x in (X0, X1):
        for y in (Y0, Y1):
            b(x - 0.12, x + 0.12, y - 0.12, y + 0.12, PZ, EAVE - 0.1, "stone", name="corner")
    tiled(s, X0, X1, Y0, Y1, EAVE, RIDGE)
    # 脇の棟
    b(X1, W1, WY0, Y1 - 1.0, PZ - 0.05, WE, "wall", name="wing")
    b(X1, W1 + 0.07, WY0 - 0.07, Y1 - 0.93, PZ - 0.04, PZ + 0.73, "stone", name="wingdado")
    s.canopy(X1 + 0.1, W1 + 0.5, WY0 - 0.5, Y1 - 0.5, WE, WE + 0.3)
    s.window("+x", W1, -6.6, PZ + 1.35, 1.0, 0.95, mull=0)
    s.window("+x", W1, -3.6, PZ + 1.35, 1.0, 0.95, lit="warm", mull=0)
    s.window("+y", Y1 - 1.0, 9.3, PZ + 1.35, 1.0, 0.95, mull=0)
    on("+y", Y1 - 1.0, 6.5, 7.8, 0.0, 0.1, PZ, PZ + 2.3, "frame", "sideframe")
    on("+y", Y1 - 1.0, 6.65, 7.65, 0.0, 0.14, PZ + 0.03, PZ + 2.15, "door", "sidedoor")
    b(6.3, 8.0, Y1 + 0.3, Y1 + 0.85, 0.0, PZ - 0.3, "slab", name="sidestep")
    b(6.32, 7.98, Y1 + 0.8, Y1 + 1.35, 0.0, PZ - 0.6, "slab", name="sidestep")
    s.window("-y", WY0, 8.0, PZ + 1.35, 2.2, 0.95, lit="warm", mull=2)      # どの向きでも、見える窓のどれかが夜に灯る
    # ---- 駅前の側: 車寄せ・時計の切妻 ----
    c = -1.6                                         # 入口の中心
    s.doors("+y", Y1, c, PZ, 3.4, 2.25, 4)
    for a in (-6.6, 3.4):
        s.window("+y", Y1, a, PZ + 1.05, 2.1, 1.75, lit="warm", mull=1)
    g = 3.1                                          # 切妻の半幅
    gz, gr = EAVE + 0.15, EAVE + 2.75
    s.ext("y", [(c - g + 0.2, EAVE - 0.6), (c + g - 0.2, EAVE - 0.6), (c + g - 0.2, gz), (c, gr - 0.12), (c - g + 0.2, gz)], ym, Y1 + 0.42, "wall", "clockgable")
    for sg in (-1, 1):
        k = (gr - gz) / g
        xo = c + sg * (g + 0.35)
        zo = gz - 0.35 * k
        m = "snow" if s.winter else "tile"
        t = 0.30 if s.winter else 0.16
        s.ext("y", [(xo, zo), (c, gr), (c, gr + t), (xo, zo + t)], ym, Y1 + 0.75, m, "gabletiles")
        for i in range(6 if not s.winter else 0):                    # 瓦の段の影の線
            f0 = (i + 0.02) / 6
            f1 = f0 + 0.045
            q = lambda f, up: (xo + (c - xo) * f, zo + (gr - zo) * f + t + up)
            s.ext("y", [q(f0, -0.1), q(f1, -0.1), q(f1, 0.03), q(f0, 0.03)], ym, Y1 + 0.74, "tile_dk", "gablecourse")
        s.company(s.ext("y", [(xo, zo - 0.34), (c, gr - 0.34), (c, gr + 0.06), (xo, zo + 0.06)], Y1 + 0.62, Y1 + 0.86, "under", "gableband"))
    zc = gz + 0.72
    H.cyl("clockrim", c, Y1 + 0.46, zc, 0.98, 0.16, "y", s.m["wood"], verts=32, parent=s.P)
    H.cyl("clockface", c, Y1 + 0.52, zc, 0.78, 0.12, "y", H.light_mat(s.m["white"], "dial"), verts=32, parent=s.P)
    b(c - 0.07, c + 0.07, Y1 + 0.58, Y1 + 0.61, zc - 0.05, zc + 0.58, "dark", name="hand_m")
    b(c - 0.05, c + 0.44, Y1 + 0.58, Y1 + 0.61, zc - 0.07, zc + 0.07, "dark", name="hand_h")
    # 車寄せ（平たい屋根・柱 2 本・段）
    pz0, pz1 = PZ + 3.0, PZ + 3.3
    s.canopy(c - 3.3, c + 3.3, Y1 + 0.42, Y1 + 3.9, pz0, pz1)
    s.sign("+y", Y1 + 3.9, c - 2.3, c + 2.3, pz0 - 0.10, pz1 + 0.75, 0.16)
    for x in (c - 2.8, c + 2.8):
        b(x - 0.2, x + 0.2, Y1 + 3.2, Y1 + 3.6, 0.0, pz0 - 0.05, "wood", name="porchpost")
        b(x - 0.36, x + 0.36, Y1 + 3.04, Y1 + 3.76, 0.0, PZ + 0.25, "stone", name="porchbase")
    b(c - 3.2, c + 3.2, Y1 + 0.3, Y1 + 2.9, 0.0, PZ, "slab", name="porchfloor")
    for i in range(3):
        b(c - 2.4, c + 2.4, Y1 + 2.9 + 0.45 * i, Y1 + 3.35 + 0.45 * i, 0.0, PZ - 0.225 * (i + 1), "slab", name="step")
    r0, r1, ry0, ry1 = c - 8.6, c - 3.2, Y1 + 0.5, Y1 + 2.0              # 斜路（壁に沿って西へ下りる）
    s.ext("y", [(r0, 0.02), (r1 + 0.02, 0.02), (r1 + 0.02, PZ - 0.01), (r0, 0.07)], ry0, ry1, "slab", "ramp")
    s.ext("y", [(r0, 0.02), (r1, 0.02), (r1, PZ + 0.75), (r0, 0.85)], ry1, ry1 + 0.18, "stone", "rampwall")
    # ---- 妻の側 ----
    for side, p, aa in (("-x", X0, (-7.2, -5.0, -2.8)),):
        for a in aa:
            s.window(side, p, a, PZ + 1.05, 1.2, 1.75, lit="warm" if a == -5.0 else None, mull=0)
    for side, p in (("-x", X0), ("+x", X1)):         # 妻の丸い窓
        x = p + (0.03 if side == "+x" else -0.03)
        H.cyl("roundframe", x, ym, EAVE + 1.15, 0.72, 0.14, "x", s.m["frame"], verts=28, parent=s.P)
        H.cyl("roundglass", x + (0.03 if side == "+x" else -0.03), ym, EAVE + 1.15, 0.52, 0.14, "x", s.m["glass_hi"], verts=28, parent=s.P)
    # ---- 線路の側: 庇・改札・待合のベンチ ----
    s.canopy(X0 - 0.6, X1 + 0.6, -E + 0.55, Y0 + 0.1, *H.D.CANOPY_Z)
    for x in (X0 + 0.4, -3.6, 0.4, X1 - 0.4):
        b(x - 0.15, x + 0.15, -E + 1.15, -E + 1.45, PZ, 3.54, "post", name="railpost")
        b(x - 0.27, x + 0.27, -E + 1.03, -E + 1.57, PZ, PZ + 0.14, "kerb", name="railpostbase")
    on("-y", Y0, c - 2.3, c + 2.3, 0.0, 0.06, PZ, PZ + 2.55, "dark", "gatehole")
    on("-y", Y0, c - 2.3, c + 2.3, 0.03, 0.09, PZ + 1.5, PZ + 2.5, H.light_mat(s.m["glass"], "entrance"), "gatelight")
    for x in (c - 2.3, c - 0.78, c + 0.78, c + 2.3):  # 改札の仕切り
        b(x - 0.16, x + 0.16, Y0 - 1.0, Y0 - 0.08, PZ, PZ + 1.05, "blue", name="gate")
        b(x - 0.18, x + 0.18, Y0 - 1.02, Y0 - 0.06, PZ + 1.05, PZ + 1.15, "white", name="gatetop")
    for a in (-6.9, 3.4):
        s.window("-y", Y0, a, PZ + 1.05, 2.0, 1.6, lit="warm", mull=1)
        b(a - 1.3, a + 1.3, Y0 - 0.75, Y0 - 0.2, PZ + 0.42, PZ + 0.56, "wood", name="railbench")
        b(a - 1.2, a + 1.2, Y0 - 0.6, Y0 - 0.35, PZ, PZ + 0.42, "iron", name="railbenchleg")
    # 煙突
    b(-6.2, -5.2, ym - 1.4, ym - 0.4, RIDGE - 1.2, RIDGE + 1.0, "brick", name="chimney")
    b(-6.35, -5.05, ym - 1.55, ym - 0.25, RIDGE + 1.0, RIDGE + 1.22, "stone", name="chimneycap")
    s.snowcap(-6.35, -5.05, ym - 1.55, ym - 0.25, RIDGE + 1.22, 0.16)
    # ---- 駅前の広場 ----
    s.box("walk", c - 1.9, c + 1.9, Y1 + 4.25, E, 0.07)
    s.planter(-12.2, -5.0, 6.2, 8.6, 0.6, seed=3)
    s.planter(3.0, 7.0, 6.2, 8.6, 0.6, seed=8)
    s.tree(-11.0, 3.6, 5.2, 1.8, 21)
    s.tree(11.2, 10.4, 4.8, 1.7, 33)
    s.planter(9.9, 12.5, 9.1, 11.7, 0.0, seed=9)
    s.bench(-8.6, 9.8)
    s.bench(5.0, 9.8)
    s.lamp(-4.4, 11.4)
    s.lamp(1.9, 11.4)
    s.bikes(8.0, 12.6, 4.0)
    b(7.7, 12.9, 2.95, 3.1, 0.05, 0.75, "plinth", name="rack")
    return s.finish()
