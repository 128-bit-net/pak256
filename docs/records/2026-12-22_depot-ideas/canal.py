"""運河の車庫の案（#944。案 B の作風）: 船の修理場。水路をまたぐ板張りの艇庫と、その手前で水路をまたぐ黄色の門形クレーン。岸に台に載せた小舟。
会社の色は艇庫の軒の帯・妻の帯・クレーンのけたの面。水路の絵（道の絵）の上には何も描かない。MIT License。"""
from parts_depot import CELL, E, FOOT, G, ORIGIN_Y, VARIANTS, Depot, bmat, extrude_xz, mesh_obj, slope_roof, stripe  # noqa: F401
from parts_industry import beam

Q = 10.05                       # 笠石の外（ここから外が岸）
H, T = 11.3, 0.36               # 艇庫の半幅・壁の厚み
Y0, YF = -12.75, 3.4            # 艇庫の奥・手前
ZE, ZR = 7.3, 11.4
DW, DH = 12.0, 7.4
YC = 8.6                        # クレーンの位置


def build(variant):
    sc = Depot(variant, track=Q)
    sc.lap = 0.0
    B, C, M, on = sc.B, sc.C, sc.M, sc.on
    sc.door_half, sc.door_h = DW / 2, DH
    M["board"] = stripe(bmat("c_board", (0.60, 0.61, 0.57), sc.P, rough=0.85, spec=0.2, noise=(1.0, 0.05), streak=(1.0, 0.14, True), grime=(0.28, 0.2, 2.4)), sc.P, "z", 0.55, 0.075)
    M["deck"] = stripe(bmat("c_deck", (0.33, 0.235, 0.15), sc.P, rough=0.9, spec=0.12, noise=(1.5, 0.10), noise2=(0.4, 0.08, 0.42, 0.58)), sc.P, "y", 0.8, 0.13)
    M["crane"] = bmat("c_crane", (0.76, 0.46, 0.03), sc.P, rough=0.6, spec=0.3, noise=(1.0, 0.05), streak=(1.0, 0.10, True))

    # ---- 岸の板張りと、艇庫の中（奥の側） ----
    sc.at("far")
    sc.plane(-E, -Q, -E, E, 0.32, "deck", "quay")
    sc.inside(ZE - 0.1, w=H - T, y0=Y0 + T, y1=YF - T, bays=4, bench=False, windows=False, power=6.0)
    sc.bench_row(-H + T + 0.05, -3.4)
    extrude_xz(sc, "innergable", [(-H + T, ZE - 0.4), (H - T, ZE - 0.4), (H - T, ZE), (0, ZR - 0.3), (-H + T, ZE)], Y0 + T, Y0 + T + 0.06, "inner")
    B(-H, -H + T, Y0 + T, YF - T, FOOT, ZE, "board", name="wallfar")
    legs(sc, -1)
    lumber(sc, -12.0, 4.4)
    sc.at("back")
    extrude_xz(sc, "wallback", [(-H, FOOT), (H, FOOT), (H, ZE), (0, ZR), (-H, ZE)], Y0, Y0 + T, "board")

    # ---- 艇庫の入口の妻 ----
    sc.at("entry")
    h = DW / 2
    # 口がタイルの辺より奥にあるので、口の -x の側の壁は奥の絵に入れる（手前の絵に入れると、口を出た船の上に重なる。中の船の手前には来ない所）
    extrude_xz(sc, "entrywall", [(-H, ZE - 0.02), (-h, ZE - 0.02), (-h, DH), (h, DH), (h, FOOT), (H, FOOT), (H, ZE), (0, ZR), (-H, ZE)], YF - T, YF, "board")
    sc.at("far")
    extrude_xz(sc, "entryleft", [(-H, FOOT), (-h, FOOT), (-h, 9.0), (-H, ZE)], YF - T, YF - 0.03, "board")
    for s in (-1, 1):
        sc.at("far" if s < 0 else "entry")
        a, b = sorted((s * (h - 0.012), s * (h + 0.40)))
        on("+y", YF, a, b, -0.2, 0.22, FOOT, DH - 0.012, "blue", "jamb")
        a, b = sorted((s * (H - 0.5), s * H))
        on("+y", YF, a, b, 0.0, 0.14, 0.3, ZE, "blue", "cornerpost")
        sc.window("+y", YF, s * 8.75, 3.0, 2.5, 2.6, 3, 2, frame="coping")
        sc.C(s * 8.75, YF + 0.10, 6.45, 0.62, 0.2, "y", "orange", verts=20, name="lifebuoy")
        sc.C(s * 8.75, YF + 0.14, 6.45, 0.27, 0.2, "y", "board", verts=16, name="lifebuoyin")
    on("+y", YF, -h - 0.4, h + 0.4, -0.2, 0.24, DH, DH + 0.36, "blue", "lintel")
    sc.pc(-5.6, 5.6, YF + 0.03, YF + 0.20, DH + 0.60, DH + 1.55, faces=("+y",), base="under", name="belt")
    sc.window("+y", YF, 0, 9.45, 2.2, 0.85, 3, 1, frame="coping")
    # ---- +x の壁と屋根 ----
    sc.at("near")
    B(H - T, H, Y0 + T + 0.01, YF - T - 0.01, 0.2, ZE, "board", name="wallnear")
    on("+x", H, Y0, YF, -0.02, 0.12, FOOT, 0.75, "stone", "plinth")
    n = 4
    step = (YF - Y0) / n
    for i in range(n + 1):
        a = min(YF - 0.215, max(Y0 + 0.215, Y0 + i * step))
        on("+x", H, a - 0.2, a + 0.2, 0.0, 0.17, 0.4, ZE - 0.4, "blue", "post")
        if i < n:
            c = Y0 + (i + 0.5) * step
            if i == 2:
                sc.door("+x", H, c, 1.6, 2.9, leaf="blue")
                sc.lamp("+x", H, c, 3.7)
                sc.window("+x", H, c, 4.6, 2.4, 1.3, 3, 1, frame="coping")
            else:
                sc.window("+x", H, c, 2.5, 2.5, 3.4, 3, 3, frame="coping")
    ya, yb = Y0 - 0.2, YF + 0.35
    slope_roof(sc, "far", -H - 0.6, ZE - 0.22, 0, ZR + 0.12, ya, yb, "rust", period=0.85)
    slope_roof(sc, "near", H + 0.6, ZE - 0.22, 0, ZR + 0.12, ya, yb, "rust", period=0.85)
    B(-0.4, 0.4, ya, yb, ZR + 0.10, ZR + 0.36, "steel_lt", name="ridge")
    sc.pc(H + 0.52, H + 0.72, ya, yb, ZE - 0.72, ZE - 0.16, faces=("+x",), base="under", name="eave")
    for s in (-1, 1):
        extrude_xz(sc, "barge", [(s * (H + 0.66), ZE - 0.62), (s * (H + 0.66), ZE - 0.12), (0, ZR + 0.40), (0, ZR - 0.10)], yb - 0.05, yb + 0.12, "coping")
    for y in (-10.6, -6.4, -2.2):         # 明かり取り
        x0, z0, x1, z1 = H + 0.6, ZE - 0.22, 0.0, ZR + 0.12

        def pt(t, d):
            return x0 + (x1 - x0) * t + d * 0.34, z0 + (z1 - z0) * t + d * 0.94
        for nm, m, a, b, d, e in (("skyframe", "steel_lt", 0.30, 0.74, 0.20, 0.0), ("skylight", "sky", 0.32, 0.72, 0.28, 0.16)):
            extrude_xz(sc, nm, [pt(a, 0), pt(b, 0), pt(b, d), pt(a, d)], y - 0.95 + e, y + 0.95 - e, m)
    for y in (-8.5, -4.3, 0.6):
        sc.ventilator(0, y, ZR + 0.3, 0.6, 0.95)

    # ---- 手前の岸: クレーンの脚とけた・小舟・材木 ----
    sc.plane(Q, E, -E, E, 0.32, "deck", "quay")
    legs(sc, 1)
    girder(sc)
    boat(sc, 11.75, 8.9)
    for y in (-9.0, 3.9, 12.4):           # 係船柱
        C(10.5, y, 0.62, 0.26, 0.6, "z", "iron", verts=14, name="bollard")
        C(10.5, y, 0.95, 0.36, 0.14, "z", "iron", verts=14, name="bollardcap")
    sc.at("far")
    for y in (4.2, 12.4):
        C(-10.5, y, 0.62, 0.26, 0.6, "z", "iron", verts=14, name="bollard")
        C(-10.5, y, 0.95, 0.36, 0.14, "z", "iron", verts=14, name="bollardcap")
    return sc.finish()


def legs(sc, s):
    """門形クレーンの脚（A の形）と、足元の台車・レール。s = -1 は奥の岸、1 は手前の岸。"""
    M = sc.M
    x = s * 10.75
    sc.B(x - 0.16, x + 0.16, YF + 0.5, 13.1, 0.33, 0.50, "steel_lt", name="cranerail")
    for d in (-1, 1):
        beam("leg", sc.P, (x, YC + d * 2.3, 0.9), (x, YC + d * 0.75, 9.4), 0.62, 0.62, M["crane"])
        sc.B(x - 0.38, x + 0.38, YC + d * 2.3 - 0.75, YC + d * 2.3 + 0.75, 0.48, 1.15, "iron", name="bogie")
    sc.B(x - 0.24, x + 0.24, YC - 1.75, YC + 1.75, 3.6, 4.05, "crane", name="legtie")


def girder(sc):
    """けた（会社の色の面と黄の縁）・トロリ・運転室・つり具。"""
    B, C = sc.B, sc.C
    x0, x1 = -12.6, 12.6
    for y in (YC - 0.85, YC + 0.85):
        B(x0, x1, y - 0.28, y + 0.28, 9.3, 10.75, "crane", name="girder")
    sc.pc(x0 + 0.35, x1 - 0.35, YC + 1.05, YC + 1.20, 9.58, 10.50, faces=("+y",), base="under", name="girderpc")
    for x in (x0, x1 - 0.5):
        B(x - 0.03, x + 0.53, YC - 1.2, YC + 1.12, 9.25, 10.80, "crane", name="girderend")
    B(1.4, 4.4, YC - 1.25, YC + 1.25, 10.76, 11.75, "steel_lt", name="trolley")
    B(1.9, 3.2, YC - 0.8, YC + 0.9, 11.75, 12.35, "crane", name="hoist")
    C(3.8, YC, 12.0, 0.42, 1.9, "y", "iron", name="drum")
    B(6.6, 8.9, YC + 1.25, YC + 2.7, 7.75, 9.7, "crane", name="cab")
    sc.on("+y", YC + 2.7, 6.85, 8.65, -0.02, 0.06, 8.35, 9.45, "glass_hi", "cabglass")
    sc.on("+x", 8.9, YC + 1.45, YC + 2.5, -0.02, 0.06, 8.35, 9.45, "glass", "cabglass")
    B(2.75, 3.05, YC - 0.15, YC + 0.15, 8.45, 10.8, "iron", name="rope")
    B(2.35, 3.45, YC - 0.35, YC + 0.35, 7.75, 8.5, "red", name="hook")


def boat(sc, x, y):
    """台に載せた小舟（長さ 6m。舳先が +y）。"""
    P = sc.P
    prof = [(-3.0, 0.62, 0.0), (-1.6, 0.92, 0.02), (0.2, 1.0, 0.05), (1.7, 0.78, 0.16), (2.7, 0.34, 0.34), (3.15, 0.04, 0.50)]
    v, f = [], []
    for a, w, lift in prof:
        for px, pz in ((-w, 1.25 + lift), (-w * 0.72, 0.45 + lift), (0, 0.12 + lift), (w * 0.72, 0.45 + lift), (w, 1.25 + lift)):
            v.append(G(x + px, y + a, 0.85 + pz))
    for i in range(len(prof) - 1):
        for k in range(4):
            f.append((i * 5 + k, i * 5 + k + 1, i * 5 + k + 6, i * 5 + k + 5))
        f.append((i * 5, i * 5 + 5, i * 5 + 9, i * 5 + 4))
    f.append((0, 4, 3, 2, 1))
    o = mesh_obj("boat", v, f, sc.M["green"], P)
    from parts_depot import _make_consistent
    _make_consistent(o)
    sc.B(x - 0.55, x + 0.55, y - 1.9, y - 0.3, 2.05, 2.75, "offwhite", name="boatcab")
    sc.B(x - 0.62, x + 0.62, y - 2.0, y - 0.2, 2.75, 2.88, "wood", name="boatroof")
    sc.B(x + 0.53, x + 0.60, y - 1.6, y - 0.6, 2.25, 2.62, "glass_hi", name="boatglass")
    for a in (-1.9, 1.3):
        sc.B(x - 0.95, x + 0.95, y + a - 0.18, y + a + 0.18, 0.33, 1.05, "wood", name="cradle")


def lumber(sc, x, y):
    for j in range(3):
        for k in range(3):
            sc.B(x - 0.75 + k * 0.52, x - 0.29 + k * 0.52, y, y + 3.2, 0.34 + j * 0.36, 0.66 + j * 0.36, "wood", name="lumber")
