"""広軌の車庫の案（#944。案 B の作風）: 背の高い鉄骨の大きい庫。肩が斜めのガラスの屋根、間口いっぱいの大扉（会社の色）を中央だけ開けた形。MIT License。"""
from parts_depot import CELL, E, FOOT, ORIGIN_Y, VARIANTS, Depot, bmat, extrude_xz, mat, stripe  # noqa: F401

W, T = 12.60, 0.42
ZS, ZT, XT = 8.7, 12.7, 7.6          # 肩の高さ・屋根の高さ・屋根の平らな所の半幅
DW, DH = 8.0, 7.6
ZD = 9.7                              # 大扉の上


def shape(up=0.0, out=0.0):
    return [(W + out, ZS + up), (XT + out * 0.6, ZT + up), (-XT - out * 0.6, ZT + up), (-W - out, ZS + up)]


def build(variant):
    sc = Depot(variant)
    B, M, on = sc.B, sc.M, sc.on
    sc.door_half, sc.door_h = DW / 2, DH
    M["clad"] = stripe(bmat("w_clad", (0.20, 0.285, 0.31), sc.P, rough=0.6, spec=0.3, noise=(1.0, 0.05), streak=(1.0, 0.13, True), grime=(0.2, 0.4, 2.2)), sc.P, "xy", 0.8, 0.09)
    M["frame"] = mat("w_frame", (0.62, 0.63, 0.61), rough=0.55)

    sc.floor()
    sc.pit(-4.45, -2.0, 11.7)
    for x, y, rx, ry, k in ((-6.8, 10.4, 1.0, 0.7, 0.3), (-8.0, 7.0, 0.9, 0.7, 1.4)):
        sc.stain(x, y, rx, ry, k=k)
    sc.inside(ZS - 0.1, w=12.15, y0=-12.2, y1=12.0)
    for y in (9.3, 6.9):                  # 大きい輪軸
        sc.wheelset(-7.4, y, "y", r=0.85)
    B(-W, -W + T, -W + T, W - T, FOOT, ZS, "clad", name="wallfar")
    sc.at("back")
    extrude_xz(sc, "wallback", [(-W, FOOT), (W, FOOT)] + shape(-0.1), -W, -W + T, "clad")

    # ---- 入口の面 ----
    sc.at("entry")
    h, p = DW / 2, W
    extrude_xz(sc, "entrywall", [(-W, FOOT), (-h, FOOT), (-h, DH), (h, DH), (h, FOOT), (W, FOOT)] + shape(0.25), W - T, W, "clad")
    ring = [(W + 0.12, FOOT)] + [(x * 1.01, z + 0.32) for x, z in shape()] + [(-W - 0.12, FOOT), (-W + 0.62, FOOT)] + \
        [(-W + 0.62, ZS - 0.10), (-XT + 0.25, ZT - 0.42), (XT - 0.25, ZT - 0.42), (W - 0.62, ZS - 0.10)] + [(W - 0.62, FOOT)]
    extrude_xz(sc, "portal", ring, W - T - 0.05, W + 0.42, "frame")          # 門の形の白い縁
    n = 4
    for s in (-1, 1):                      # 大扉: 片側に折りたたんだ 4 枚（会社の色）
        a0, a1 = h + 0.35, W - 0.75
        w = (a1 - a0) / n
        for k in range(n):
            a, b = sorted((s * (a0 + k * w + 0.05), s * (a0 + (k + 1) * w - 0.05)))
            d = 0.10 if k % 2 else 0.0
            on("+y", p, a, b, 0.04, 0.16 + d, 0.2, ZD - 0.1, "steel_lt", "leafframe")
            for z0, z1, st in ((0.45, 2.7, -1), (2.95, 5.2, 0)):
                sc.pc(a + 0.14, b - 0.14, p + 0.08, p + 0.24 + d, z0, z1, shift=st, faces=("+y",), base="under", name="leafpc")
            on("+y", p, a + 0.16, b - 0.16, 0.08, 0.22 + d, 5.5, 7.35, "glass_hi", "leafglass")
            sc.pc(a + 0.14, b - 0.14, p + 0.08, p + 0.24 + d, 7.6, ZD - 0.3, faces=("+y",), base="under", name="leafpc")
        a, b = sorted((s * (h - 0.012), s * (h + 0.32)))
        on("+y", p, a, b, -0.3, 0.20, FOOT, DH - 0.012, "yellow", "jamb")
    on("+y", p, -h - 0.32, h + 0.32, -0.3, 0.21, DH, DH + 0.36, "iron", "lintel")
    for k in range(5):                     # 口の上の窓
        a = -h + (k + 0.5) * DW / 5
        on("+y", p, a - 0.66, a + 0.66, 0.0, 0.12, DH + 0.62, ZD - 0.25, "glass_hi", "transom")
    on("+y", p, -W + 0.7, W - 0.7, 0.0, 0.40, ZD, ZD + 0.42, "steel_lt", "doorrail")
    for k in range(7):                     # 妻の上の窓の列
        a = -6.6 + k * 2.2
        on("+y", p, a - 0.92, a + 0.92, 0.0, 0.10, 10.45, 11.75, "glass" if k % 3 else "glass_hi", "gableglass")
        on("+y", p, a - 0.05, a + 0.05, 0.02, 0.15, 10.42, 11.78, "frame", "gablebar")
    on("+y", p, -7.7, 7.7, 0.0, 0.16, 10.22, 10.46, "frame", "gablesill")

    # ---- +x の壁と、斜めのガラスの肩 ----
    sc.at("near")
    B(W - T, W, -W + 0.01, W - T - 0.02, 0.2, ZS, "clad", name="wallnear")
    on("+x", W, -W, W + 0.1, -0.02, 0.38, FOOT, 0.7, "conc", "plinth")
    m = 6
    step = 2 * W / m
    for i in range(m + 1):
        a = min(W - 0.45, max(-W + 0.34, -W + i * step))
        on("+x", W, a - 0.34, a + 0.34, 0.0, 0.34, 0.3, ZS - 0.05, "frame", "column")
        rib(sc, a)
        if i < m:
            c = -W + (i + 0.5) * step
            if i == 2:
                sc.shutter("+x", W, c, step - 1.6, 4.6)
            elif i == 4:
                sc.door("+x", W, c, 1.8, 3.1, leaf="orange")
                sc.lamp("+x", W, c, 3.9)
            else:
                sc.window("+x", W, c, 2.0, step - 1.6, 2.6, 3, 2, frame="frame")
    sc.pc(W + 0.02, W + 0.24, -W - 0.05, W + 0.02, 6.25, 7.55, faces=("+x",), base="under", name="belt")
    on("+x", W, -W - 0.05, W + 0.02, 0.0, 0.42, ZS - 0.22, ZS + 0.12, "steel_lt", "gutter")
    for s, y0, y1 in ((1, -W + T, W - T), (-1, -W + T, W - T)):
        x0, x1 = s * (W - 0.05), s * XT
        extrude_xz(sc, "shoulder", [(x0, ZS), (x1, ZT), (x1, ZT - 0.3), (x0 - s * 0.3, ZS - 0.1)], y0, y1, "roof" if s < 0 else "iron")
        if s > 0:
            glazing(sc, x0, x1, y0, y1)
    B(-XT - 0.02, XT + 0.02, -W + T, W - T - 0.05, ZT - 0.3, ZT + 0.02, "roof", name="rooftop")
    top(sc)
    return sc.finish()


def rib(sc, y):
    """肩の斜面に沿う白い骨。"""
    a, b = max(-W + 0.45, y - 0.24), min(W - T - 0.12, y + 0.24)
    extrude_xz(sc, "rib", [(W + 0.12, ZS), (W + 0.30, ZS + 0.12), (XT + 0.12, ZT + 0.34), (XT - 0.5, ZT + 0.34), (XT - 0.5, ZT)], a, b, "frame")


def glazing(sc, x0, x1, y0, y1):
    """斜めのガラスの板（6 区画 × 上下 3 段）。"""
    n, m = 12, 3
    for i in range(n):
        a, b = y0 + (y1 - y0) * i / n + 0.09, y0 + (y1 - y0) * (i + 1) / n - 0.09
        for j in range(m):
            t0, t1 = 0.06 + 0.90 * j / m, 0.06 + 0.90 * (j + 1) / m - 0.035

            def pt(t, d):
                return x0 + (x1 - x0) * t + d * 0.62, ZS + (ZT - ZS) * t + d * 0.78
            extrude_xz(sc, "shoulderglass", [pt(t0, 0.0), pt(t1, 0.0), pt(t1, 0.14), pt(t0, 0.14)], a, b, "sky" if (i + 2 * j) % 5 else "glass_hi")


def top(sc):
    B, C = sc.B, sc.C
    for k in range(-5, 6):
        sc.plane(-XT + 0.1, XT - 0.6, k * 2.1 - 0.1, k * 2.1 + 0.1, ZT + 0.035, "seam", "seam")
    for y in (-9.2, -4.6, 0.0, 4.6, 9.2):  # 屋根の上の大きい換気の箱
        B(-3.6, 0.6, y - 1.0, y + 1.0, ZT, ZT + 0.85, "steel_lt", name="ventbox")
        B(-3.9, 0.9, y - 1.25, y + 1.25, ZT + 0.85, ZT + 1.02, "coping", name="ventlid")
    for y in (-6.9, -2.3, 2.3, 6.9):
        sc.ventilator(3.7, y, ZT, 0.62, 1.0)
