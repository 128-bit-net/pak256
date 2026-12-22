"""狭軌の車庫（pak256_narrow_rail_depot）のモデル: 板張りの小さい庫（#944 の案。#956）。MIT License。
さびた波板の屋根、脇に薪小屋と水のおけ。会社の色は開き戸・破風板・軒の板・横と裏の引き戸。"""
from parts_depot import CELL, E, FOOT, ORIGIN_Y, VARIANTS, Depot, door, extrude_xz, slope_roof, stripe  # noqa: F401

H, Y0, Y1, T = 6.9, -12.7, 12.5, 0.32     # 庫の半幅・奥・手前・壁の厚み。長さは反対の辺まで（車両がそこから現れるため）
ZE, ZR = 7.12, 8.66           # 軒・棟（半幅 4m の口の端で 7.6m）
DW, DH = door("narrow", "rail")


def build(variant):
    sc = Depot(variant)
    B, C, M, on = sc.B, sc.C, sc.M, sc.on
    sc.door_half, sc.door_h = DW / 2, DH
    stripe(M["plank"], sc.P, "xy", 0.62, 0.17)
    M["inner"] = M["dado"] = M["plank"]
    ground = "snow" if sc.winter else "sand"

    # ---- 地面と中 ----
    sc.at("far")
    sc.plane(-E, -H, -E, E, 0.02, ground, "yard")
    sc.plane(-H, -3.0 + sc.lap, -E, E, 0.03, "sand", "floor")
    sc.plane(3.0, H, Y0, E, 0.03, "sand", "floor")
    sc.stain(-4.4, 10.8, 0.7, 0.5, z=0.045)
    sc.stain(-5.2, 7.6, 0.6, 0.9, z=0.045, k=1.2)
    sc.inside(ZE - 0.1, w=H - T, y0=Y0 + T, y1=Y1 - T, bays=4, windows=False, crane=False, bench=False, power=5.0)
    sc.bench_row(-H + T + 0.3, 5.0)
    sc.drums(-5.6, 10.2, ("rust", "iron"), dy=1.2)
    extrude_xz(sc, "innergable", [(-H + T, ZE - 0.3), (H - T, ZE - 0.3), (H - T, ZE - 0.1), (0, ZR - 0.2), (-H + T, ZE - 0.1)], Y0 + T, Y0 + T + 0.06, "plank")
    B(-H, -H + T, Y0 + T, Y1 - T, FOOT, ZE, "plank", name="wallfar")
    # 庫の左の前: 枕木の山
    for j in range(3):
        for k in range(4 - j):
            B(-12.4 + k * 0.62 + j * 0.31, -11.86 + k * 0.62 + j * 0.31, 7.4, 11.6, 0.02 + j * 0.44, 0.42 + j * 0.44, "wood", name="tie")
    sc.cap(-12.5, -9.9, 7.4, 11.6, 0.44, 0.10)
    sc.at("back")
    gable = [(-H, FOOT), (H, FOOT), (H, ZE), (0, ZR), (-H, ZE)]
    extrude_xz(sc, "wallback", gable, Y0, Y0 + T, "plank")
    if not sc.near:
        back(sc)

    # ---- 入口の妻 ----
    sc.at("entry")
    h = DW / 2
    extrude_xz(sc, "entrywall", [(-H, FOOT), (-h, FOOT), (-h, DH), (h, DH), (h, FOOT), (H, FOOT), (H, ZE), (0, ZR), (-H, ZE)], Y1 - T, Y1, "plank")
    if sc.near:
        on("+y", Y1, -h - 0.35, h + 0.35, -0.10, 0.16, DH, DH + 0.12, "wood", "lintel")
    for s in (-1, 1) if sc.near else ():
        a, b = sorted((s * (h - 0.012), s * (h + 0.35)))
        on("+y", Y1, a, b, -0.2, 0.15, FOOT, DH - 0.012, "wood", "jamb")
        # 外へ開いて妻に付けた戸（会社の色の板。Z の桟は白）
        a, b = sorted((s * (h + 0.42), s * (h + 2.55)))
        for k in range(3):
            w = (b - a) / 3
            sc.pc(a + k * w + 0.03, a + (k + 1) * w - 0.03, Y1 + 0.20, Y1 + 0.34, 0.25, 6.05, shift=-(k % 2), faces=("+y",), base="under", name="leaf")
        for z in (0.75, 3.0, 5.25):
            on("+y", Y1, a, b, 0.30, 0.42, z, z + 0.32, "coping", "ledge")
        on("+y", Y1, *sorted((s * (h + 0.40), s * (h + 0.52))), 0.1, 0.40, 0.2, 6.1, "iron", "hinge")
    if sc.near:
        sc.lamp("+y", Y1, 0.0, DH + 0.55)

    # ---- +x の壁 ----
    sc.at("near")
    B(H - T, H, Y0 + T + 0.01, Y1 - T - 0.01, 0.2, ZE, "plank", name="wallnear")
    on("+x", H, Y0, Y1, -0.02, 0.10, FOOT, 0.45, "stone", "plinth")
    for y in (Y0 + 0.2, -7.9, -3.1, 1.7, 6.5, Y1 - 0.2):
        on("+x", H, y - 0.17, y + 0.17, 0.0, 0.16, 0.3, ZE, "wood", "post")
    for y in (-10.2, 4.1, 9.4):
        sc.window("+x", H, y, 2.45, 2.9, 2.5, 3, 2, frame="coping", lit="all")
    slide(sc, "+x", H, -0.7, 2.4, 3.6)
    # ---- 屋根（さびた波板。3 枚だけ新しい板） ----
    ya, yb = Y0 - 0.25, Y1 + 0.30
    slope_roof(sc, "far", -H - 0.55, ZE - 0.15, 0, ZR, ya, yb, "rust", thick=0.13, period=0.7)
    slope_roof(sc, "near", H + 0.55, ZE - 0.15, 0, ZR, ya, yb, "rust", thick=0.13, period=0.7)
    if not sc.winter:
        for y, a, b in ((-8.2, 0.10, 0.52), (3.6, 0.45, 0.93), (7.8, 0.06, 0.42)):
            x0, z0, x1, z1 = H + 0.55, ZE - 0.15, 0.0, ZR
            p = [(x0 + (x1 - x0) * t, z0 + (z1 - z0) * t) for t in (a, b)]
            extrude_xz(sc, "patch", [(p[0][0], p[0][1] + 0.05), (p[1][0], p[1][1] + 0.05), (p[1][0], p[1][1] + 0.20), (p[0][0], p[0][1] + 0.20)], y - 0.95, y + 0.95, "tin")
        B(-0.32, 0.32, ya, yb, ZR + 0.02, ZR + 0.22, "tin", name="ridge")
    for y in (-6.4, 1.5):                # 煙出しの小さい筒
        sc.ventilator(0, y, ZR + 0.08, 0.70, 0.36)
    # 破風板と軒の板（会社の色）
    face, a, b = ("+y", yb - 0.06, yb + 0.10) if sc.near else ("-y", ya - 0.10, ya + 0.06)
    for s in (-1, 1):
        o = extrude_xz(sc, "barge", [(s * (H + 0.62), ZE - 0.38), (s * (H + 0.62), ZE - 0.02), (0, ZR + 0.28), (0, ZR - 0.08)], a, b, "under")
        sc.company(o, faces=(face,))
    sc.pc(H + 0.44, H + 0.62, ya, yb, ZE - 0.66, ZE - 0.10, faces=("+x",), base="under", name="eave")
    # ---- 右の庭: 薪小屋・水のおけ・手押し車 ----
    yard(sc, ground)
    return sc.finish()


def slide(sc, side, p, a, w, h):
    """横に引く板戸（会社の色の板・白い桟・上のレール）。"""
    n = 4
    for k in range(n):
        x0, x1 = a - w / 2 + w * k / n, a - w / 2 + w * (k + 1) / n
        sc.company(sc.on(side, p, x0 + 0.02, x1 - 0.02, 0.06, 0.20, 0.25, h, "under", "leaf"), shift=-(k % 2), faces=(side,))
    for z in (0.5, h * 0.52, h - 0.45):
        sc.on(side, p, a - w / 2, a + w / 2, 0.08, 0.27, z, z + 0.24, "coping", "ledge")
    sc.on(side, p, a - w / 2 - 0.3, a + w * 1.05, 0.0, 0.26, h + 0.02, h + 0.20, "iron", "rail")


def back(sc):
    """裏の妻（向き 2・3 で手前に来る）: 腰の石・柱・引き戸・窓。"""
    on, p = sc.on, Y0
    on("-y", p, -H, H, -0.02, 0.10, FOOT, 0.45, "stone", "plinth")
    for x in (-H + 0.2, -2.4, 2.4, H - 0.2):
        on("-y", p, x - 0.17, x + 0.17, 0.0, 0.16, 0.3, ZE + 0.05, "wood", "post")
    on("-y", p, -H, H, 0.0, 0.14, 5.55, 5.80, "wood", "tie")
    slide(sc, "-y", p, 0.0, 3.2, 4.4)
    for x in (-4.6, 4.6):
        sc.window("-y", p, x, 2.5, 2.3, 2.0, 3, 2, frame="coping", lit="all" if x > 0 else True)
    sc.window("-y", p, 0.0, 6.35, 1.9, 0.95, 2, 1, frame="coping")


def yard(sc, ground):
    B, C, M = sc.B, sc.C, sc.M
    sc.plane(H, E, -E, E, 0.02, ground, "yard")
    x0, x1, y0, y1 = H + 0.35, 11.4, -11.9, -4.4
    for x in (x1 - 0.3,):
        for y in (y0 + 0.3, (y0 + y1) / 2, y1 - 0.3):
            B(x - 0.17, x + 0.17, y - 0.17, y + 0.17, 0.0, 3.0, "wood", name="shedpost")
    slope_roof(sc, "shed", x1 + 0.35, 3.0, H + 0.02, 4.5, y0 - 0.2, y1 + 0.2, "tin", thick=0.13, period=0.7)
    for j in range(4):
        for k in range(8):
            C(9.4 + 0.012 * (j % 2), y0 + 0.75 + k * 0.84 + (j % 2) * 0.12, 0.42 + j * 0.62, 0.36, 3.0, "x", "plank", verts=10, name="log")
            C(9.42, y0 + 0.75 + k * 0.84 + (j % 2) * 0.12, 0.42 + j * 0.62, 0.29, 3.02, "x", "wood", verts=10, name="logcut")
    cx, cy = 10.2, 6.2                    # 水のおけ（台に載せた木のおけ）
    for sx in (-1, 1):
        for sy in (-1, 1):
            B(cx + sx * 1.05 - 0.18, cx + sx * 1.05 + 0.18, cy + sy * 1.05 - 0.18, cy + sy * 1.05 + 0.18, 0.0, 2.7, "wood", name="leg")
    for z in (1.2,):
        for s in (-1, 1):
            B(cx - 1.05, cx + 1.05, cy + s * 1.05 - 0.1, cy + s * 1.05 + 0.1, z, z + 0.22, "wood", name="brace")
            B(cx + s * 1.05 - 0.1, cx + s * 1.05 + 0.1, cy - 1.05, cy + 1.05, z + 0.01, z + 0.23, "wood", name="brace")
    B(cx - 1.6, cx + 1.6, cy - 1.6, cy + 1.6, 2.7, 2.95, "wood", name="deck")
    C(cx, cy, 4.15, 1.55, 2.4, "z", "plank", verts=28, name="tub")
    for z in (3.3, 5.0):
        C(cx, cy, z, 1.62, 0.22, "z", "iron", verts=28, name="hoop")
    C(cx, cy, 5.42, 1.66, 0.16, "z", "tin", verts=28, name="lid")
    sc.wheelset(9.0, 0.6, "x")
    sc.wheelset(9.2, -1.4, "x")
    sc.drums(11.4, 10.0, ("rust", "iron"), dy=1.2)
    if sc.winter:
        C(cx, cy, 5.56, 1.55, 0.16, "z", "snow", verts=28, name="lidsnow")
        for y in (10.0, 11.2):
            C(11.4, y, 1.31, 0.44, 0.12, "z", "snow", name="drumsnow")
