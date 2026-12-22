"""運河の車庫（pak256_canal_depot）のモデル: 船の修理場（#944 の案。#956）。MIT License。
水路をまたぐ板張りの艇庫と、その手前で水路をまたぐ黄色の門形クレーン。岸に台に載せた小舟。会社の色は艇庫の軒・妻の帯・クレーンのけたの面。
水路の絵（道の絵）の上には何も描かない。クレーンのけたも高架の床の下面より低いので、つり具は水路の上でなく手前の岸の上に下げる。"""
from parts_depot import CELL, E, FOOT, G, ORIGIN_Y, VARIANTS, Depot, bmat, door, extrude_xz, mesh_obj, slope_roof, stripe  # noqa: F401
from parts_industry import beam

Q = 10.05                       # 笠石の外（ここから外が岸）
H, T = 11.3, 0.36               # 艇庫の半幅・壁の厚み
Y0, YF = -12.75, 3.4            # 艇庫の奥・手前
ZE, ZR = 6.70, 8.66          # 軒・棟（半幅 6m の口の端で 7.6m）
DW, DH = door("canal")
YC = 10.9                       # クレーンの位置。口の辺に寄せる（手前の絵のけたが、出ていく船の上に重なる間を短くする）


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
    extrude_xz(sc, "innergable", [(-H + T, ZE - 0.4), (H - T, ZE - 0.4), (H - T, ZE - 0.1), (0, ZR - 0.2), (-H + T, ZE - 0.1)], Y0 + T, Y0 + T + 0.06, "inner")
    B(-H, -H + T, Y0 + T, YF - T, FOOT, ZE, "board", name="wallfar")
    legs(sc, -1)
    lumber(sc, -12.0, 4.4)
    sc.at("back")
    extrude_xz(sc, "wallback", [(-H, FOOT), (H, FOOT), (H, ZE), (0, ZR), (-H, ZE)], Y0, Y0 + T, "board")
    if not sc.near:
        back(sc)

    # ---- 艇庫の入口の妻 ----
    sc.at("entry")
    h = DW / 2
    # 口がタイルの辺より奥にあるので、口の -x の側の壁は奥の絵に入れる（手前の絵に入れると、口を出た船の上に重なる。中の船の手前には来ない所）
    extrude_xz(sc, "entrywall", [(-H, ZE - 0.3), (-h, ZE - 0.3), (-h, DH), (h, DH), (h, FOOT), (H, FOOT), (H, ZE - 0.03), (0, ZR - 0.03), (-H, ZE - 0.03)], YF - T, YF, "board")
    sc.at("far")
    extrude_xz(sc, "entryleft", [(-H, FOOT), (-h, FOOT), (-h, ZE + (ZR - ZE) * (1 - h / H) - 0.02), (-H, ZE - 0.02)], YF - T, YF - 0.03, "board")
    for s in (-1, 1):
        sc.at("far" if s < 0 else "entry")
        a, b = sorted((s * (h - 0.012), s * (h + 0.40)))
        on("+y", YF, a, b, -0.2, 0.22, FOOT, ZE - 0.3 if s < 0 else DH - 0.012, "blue", "jamb")
        if s < 0:                          # 上の方は、壁の上の帯と同じ手前の絵に入れる（奥の絵に入れると、帯の端の面が黒く出る）
            sc.at("entry")
            on("+y", YF, a, b, -0.2 - 0.17, 0.23, ZE - 0.31, DH + 0.10, "blue", "jamb")
            sc.at("far")
        a, b = sorted((s * (H - 0.5), s * H))
        on("+y", YF, a, b, 0.0, 0.14, 0.3, ZE, "blue", "cornerpost")
        sc.window("+y", YF, s * 8.75, 2.5, 2.5, 2.4, 3, 2, frame="coping", lit=s > 0)
        sc.C(s * 8.75, YF + 0.10, 5.95, 0.58, 0.2, "y", "orange", verts=20, name="lifebuoy")
        sc.C(s * 8.75, YF + 0.14, 5.95, 0.26, 0.2, "y", "board", verts=16, name="lifebuoyin")
    if sc.near:
        on("+y", YF, -h - 0.1, h + 0.1, -0.2, 0.24, DH, DH + 0.14, "blue", "lintel")
        sc.pc(-2.9, 2.9, YF + 0.03, YF + 0.20, DH + 0.16, DH + 0.66, faces=("+y",), base="under", name="belt")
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
                sc.window("+x", H, c, 4.3, 2.4, 1.2, 3, 1, frame="coping")
            else:
                sc.window("+x", H, c, 2.2, 2.5, 3.2, 3, 3, frame="coping", lit=True)
    ya, yb = Y0 - 0.2, YF + 0.35
    slope_roof(sc, "far", -H - 0.6, ZE - 0.12, 0, ZR, ya, yb, "rust", thick=0.17, period=0.85)
    slope_roof(sc, "near", H + 0.6, ZE - 0.12, 0, ZR, ya, yb, "rust", thick=0.17, period=0.85)
    B(-0.4, 0.4, ya, yb, ZR + 0.02, ZR + (0.30 if sc.winter else 0.22), "snow" if sc.winter else "steel_lt", name="ridge")
    sc.pc(H + 0.52, H + 0.72, ya, yb, ZE - 0.70, ZE - 0.10, faces=("+x",), base="under", name="eave")
    for s in (-1, 1):                      # 破風板（手前に来る妻）
        a, b = (yb - 0.05, yb + 0.12) if sc.near else (ya - 0.12, ya + 0.05)
        extrude_xz(sc, "barge", [(s * (H + 0.66), ZE - 0.40), (s * (H + 0.66), ZE - 0.02), (0, ZR + 0.26), (0, ZR - 0.12)], a, b, "coping")
    for y in () if sc.winter else (-10.6, -6.4, -2.2):         # 明かり取り
        x0, z0, x1, z1 = H + 0.6, ZE - 0.12, 0.0, ZR

        def pt(t, d):
            return x0 + (x1 - x0) * t + d * 0.34, z0 + (z1 - z0) * t + d * 0.94
        for nm, m, a, b, d, e in (("skyframe", "steel_lt", 0.30, 0.74, 0.20, 0.0), ("skylight", "sky", 0.32, 0.72, 0.28, 0.16)):
            extrude_xz(sc, nm, [pt(a, 0), pt(b, 0), pt(b, d), pt(a, d)], y - 0.95 + e, y + 0.95 - e, m)
    for y in (-8.5, -4.3, 0.6):
        sc.ventilator(0, y, ZR + 0.10, 0.70, 0.34)

    if sc.winter:                          # 岸の雪（道の絵の幅の外だけ）
        sc.at("far")
        sc.plane(-E, -Q, YF + 0.02, E, 0.34, "snow", "quaysnow")
        sc.plane(-E, -H - 0.1, -E, YF + 0.02, 0.34, "snow", "quaysnow")
        sc.at("near")
        sc.plane(Q, E, YF + 0.02, E, 0.34, "snow", "quaysnow")
        sc.plane(H + 0.1, E, -E, YF + 0.02, 0.34, "snow", "quaysnow")

    # ---- 手前の岸: クレーンの脚とけた・小舟・材木 ----
    sc.plane(Q, E, -E, E, 0.32, "deck", "quay")
    legs(sc, 1)
    girder(sc)
    boat(sc, 12.02, 7.3)
    for y in (-9.0, 3.9):           # 係船柱
        C(10.5, y, 0.62, 0.26, 0.6, "z", "iron", verts=14, name="bollard")
        C(10.5, y, 0.95, 0.36, 0.14, "z", "iron", verts=14, name="bollardcap")
    sc.at("far")
    for y in (3.9,):
        C(-10.5, y, 0.62, 0.26, 0.6, "z", "iron", verts=14, name="bollard")
        C(-10.5, y, 0.95, 0.36, 0.14, "z", "iron", verts=14, name="bollardcap")
    return sc.finish()


def back(sc):
    """裏の妻（向き 2・3 で手前に来る）: 角の柱・窓・戸・会社の色の帯・浮き輪。"""
    on, p = sc.on, Y0
    on("-y", p, -H, H, -0.02, 0.12, FOOT, 0.75, "stone", "plinth")
    for x in (-H + 0.25, -3.9, 3.9, H - 0.25):
        on("-y", p, x - 0.22, x + 0.22, 0.0, 0.17, 0.4, ZE - 0.15, "blue", "post")
    sc.pc(-H + 0.5, H - 0.5, p - 0.22, p - 0.02, 5.85, 6.55, faces=("-y",), base="under", name="belt")
    for x in (-7.5, 7.5):
        sc.window("-y", p, x, 2.2, 4.2, 2.9, 4, 3, frame="coping", lit=x > 0)
    sc.door("-y", p, 0.0, 3.4, 3.7, leaf="blue")
    for s in (-1, 1):
        sc.C(s * 2.75, p - 0.10, 2.7, 0.58, 0.2, "y", "orange", verts=20, name="lifebuoy")
        sc.C(s * 2.75, p - 0.14, 2.7, 0.26, 0.2, "y", "board", verts=16, name="lifebuoyin")
    sc.window("-y", p, 0.0, 6.95, 2.6, 0.75, 3, 1, frame="coping")


ZG = 7.52                       # けたの下面（口の高さ 7.4m より上）


def legs(sc, s):
    """門形クレーンの脚（A の形）と、足元の台車・レール。s = -1 は奥の岸、1 は手前の岸。"""
    M = sc.M
    x = s * 10.75
    sc.B(x - 0.16, x + 0.16, YF + 0.5, 13.1, 0.33, 0.50, "steel_lt", name="cranerail")
    for d in (-1, 1):
        beam("leg", sc.P, (x, YC + d * 1.55, 0.9), (x, YC + d * 0.75, ZG + 0.05), 0.62, 0.62, M["crane"])
        sc.B(x - 0.38, x + 0.38, YC + d * 1.55 - 0.65, YC + d * 1.55 + 0.65, 0.48, 1.15, "iron", name="bogie")
    sc.B(x - 0.24, x + 0.24, YC - 1.3, YC + 1.3, 3.2, 3.62, "crane", name="legtie")


def girder(sc):
    """けた（会社の色の面と黄の縁）・トロリ・運転室・つり具（手前の岸の上）。"""
    B, C = sc.B, sc.C
    x0, x1, z1 = -12.6, 12.6, ZG + 1.05
    for y in (YC - 0.85, YC + 0.85):
        B(x0, x1, y - 0.28, y + 0.28, ZG, z1, "crane", name="girder")
        sc.cap(x0, x1, y - 0.28, y + 0.28, z1, 0.10, inset=0.03)
    sc.pc(x0 + 0.55, x1 - 0.55, YC + 1.05, YC + 1.20, ZG + 0.18, z1 - 0.18, faces=("+y",), base="under", name="girderpc")
    sc.pc(x0 + 0.55, x1 - 0.55, YC - 1.20, YC - 1.05, ZG + 0.18, z1 - 0.18, faces=("-y",), base="under", name="girderpc")
    for x in (x0, x1 - 0.5):
        B(x - 0.03, x + 0.53, YC - 1.24, YC + 1.24, ZG - 0.04, z1 + 0.04, "crane", name="girderend")
    B(7.9, 10.6, YC - 1.25, YC + 1.25, z1 + 0.01, z1 + 0.30, "steel_lt", name="trolley")
    B(8.4, 9.3, YC - 0.9, YC + 0.9, z1 + 0.30, z1 + 0.54, "crane", name="hoist")
    C(9.9, YC, z1 + 0.28, 0.27, 1.9, "y", "iron", name="drum")
    B(6.7, 8.7, YC - 0.75, YC + 0.95, ZG - 1.55, ZG + 0.02, "crane", name="cab")
    sc.on("+y", YC + 0.95, 6.95, 8.45, -0.02, 0.06, ZG - 1.05, ZG - 0.18, "glass_hi", "cabglass")
    sc.on("+x", 8.7, YC - 0.55, YC + 0.75, -0.02, 0.06, ZG - 1.05, ZG - 0.18, "glass", "cabglass")
    B(9.75, 9.95, YC - 0.12, YC + 0.12, 5.2, z1, "iron", name="rope")
    B(9.45, 10.25, YC - 0.35, YC + 0.35, 4.55, 5.25, "red", name="hook")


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
