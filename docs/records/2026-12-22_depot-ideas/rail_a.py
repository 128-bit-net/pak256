"""線路の車庫 案 A（#944）: 今の外形（25.9m 四方・上端 10.78m）のまま作り込んだ、鉄骨の検車庫。会社の色は壁の上の帯と、入口の引き戸 2 枚。MIT License。"""
from parts_depot import CELL, E, FOOT, ORIGIN_Y, VARIANTS, Depot  # noqa: F401

W, T = 12.72, 0.42                 # 壁の外の面・厚み
ZR, ZP, TOP = 9.25, 10.45, 10.78    # 屋根の面・壁の上端・笠木の上面（今と同じ 10.78）
DW, DH = 8.0, 7.6                  # 入口（site/spec の値）


def facade(sc, side, p, bays, a0=-W, a1=W, skip=()):
    """波板の壁の、柱形・窓・腰壁・会社の色の帯。"""
    n = len(bays)
    step = (a1 - a0) / n
    c = 0.39 if side == "+x" else -0.03      # 角は +x の面の腰壁がふさぐ
    sc.on(side, p, a0 - c, a1 + c, -0.02, 0.40, FOOT, 0.55, "conc", "plinth")
    sc.on(side, p, a0, a1, 0.0, 0.10, 0.50, 2.05, "dado2", "dado")
    sc.on(side, p, a0 - 0.05, a1 + 0.05, 0.0, 0.20, 2.02, 2.25 if side == "+x" else 2.23, "coping", "dadocap")
    for i in range(n + 1):
        a = min(a1 - 0.30, max(a0 + 0.30, a0 + step * i))
        sc.on(side, p, a - 0.312, a + 0.312, 0.0, 0.23, 0.30, 8.75, "steel2", "pilaster")
        sc.on(side, p, a - 0.42, a + 0.42, 0.0, 0.36, 0.2, 0.96 if side == "+x" else 0.94, "conc", "pilasterfoot")
    for i, b in enumerate(bays):
        a = a0 + step * (i + 0.5)
        if b == "w":
            sc.window(side, p, a, 3.0, step - 1.5, 4.3, 3, 4)
        elif b == "d":
            sc.window(side, p, a, 4.6, step - 1.5, 2.7, 3, 2)
            sc.door(side, p + (0.10 if side[0] == "+" else -0.10), a, 1.7, 3.0)
            sc.lamp(side, p, a, 3.75)
        elif b == "v":                      # 換気のがらりと、下の配電の箱
            sc.on(side, p, a - 1.35, a + 1.35, 0.0, 0.14, 5.3, 7.4, "coping", "louvreframe")
            for k in range(4):
                sc.on(side, p, a - 1.15, a + 1.15, 0.05, 0.22, 5.50 + k * 0.45, 5.76 + k * 0.45, "steel", "louvre")
            sc.on(side, p, a - 1.1, a + 0.6, 0.0, 0.40, 0.75, 2.75, "steel_lt", "cabinet")
            sc.on(side, p, a - 0.95, a - 0.30, 0.36, 0.44, 1.7, 2.45, "yellow", "cabmark")
            sc.pipe(side, p, a + 1.05, 0.5, 9.0)
    sc.pc(*rect(side, p, a0 - 0.12, a1 + 0.12, 0.0, 0.27), 9.05, 10.47, faces=(side,), base="under", name="band")
    sc.on(side, p, a0 - 0.135, a1 + 0.135, 0.0, 0.31, 8.72, 9.06, "coping", "bandline")


def rect(side, p, a0, a1, d0, d1):
    if side == "+y":
        return a0, a1, p + d0, p + d1
    if side == "-y":
        return a0, a1, p - d1, p - d0
    return p + d0, p + d1, a0, a1


def build(variant):
    sc = Depot(variant)
    B, M = sc.B, sc.M
    sc.door_half, sc.door_h = DW / 2, DH
    from parts_depot import bmat, mat, stripe
    M["clad"] = stripe(bmat("a_clad", (0.55, 0.555, 0.53), sc.P, rough=0.6, spec=0.3, noise=(1.0, 0.04), streak=(1.0, 0.11, True)), sc.P, "xy", 0.85, 0.07)
    M["dado2"] = bmat("a_dado", (0.31, 0.32, 0.31), sc.P, rough=0.9, spec=0.15, noise=(1.5, 0.07), streak=(1.0, 0.15, True), grime=(0.2, 0.3, 1.6))
    M["steel2"] = mat("a_steel", (0.20, 0.235, 0.26), rough=0.5, spec=0.4)

    # ---- 床と中 ----
    sc.floor()
    sc.pit(-4.45, -2.0, 11.9)
    for x, y, rx, ry, k in ((-6.6, 10.6, 0.9, 0.6, 0.3), (-8.3, 7.5, 1.1, 0.7, 1.4), (-6.2, 5.0, 0.6, 1.0, 2.2), (-9.4, 11.0, 0.5, 0.35, 0.9)):
        sc.stain(x, y, rx, ry, k=k)
    sc.plane(-10.3, -10.1, -12.0, 12.3, 0.036, "yellow", "walkline")
    sc.inside(ZR - 0.3)
    sc.drums(-9.2, 9.3, dx=0.2)
    sc.wheelset(-7.0, 8.2, "y")
    sc.wheelset(-7.0, 5.9, "y")

    # ---- 壁 ----
    sc.at("far")
    B(-W, -W + T, -W + T, W - T, FOOT, 9.0, "clad", name="wallfar")
    sc.at("near")
    B(W - T, W, -W + T + 0.02, W - T - 0.02, 0.2, ZP, "clad", name="wallnear")
    facade(sc, "+x", W, "wvwwdw")
    B(-W, -W + T, -W + T, W - T, 9.0, ZP, "clad", name="parapetfar")
    sc.at("back")
    B(-W, W, -W, -W + T, 0.2 if not sc.near else FOOT, 9.0 if sc.near else ZP, "clad", name="wallback")
    if sc.near:
        sc.at("near")
        B(-W, W, -W, -W + T, 9.0, ZP, "clad", name="parapetback")
    else:
        facade(sc, "-y", -W, "wwdwvw")
    sc.at("entry")
    entry(sc)
    if not sc.near:
        sc.at("near")
        B(-W, W, W - T, W, 9.0, ZP, "clad", name="parapetentry")
    # ---- 笠木・屋根 ----
    sc.at("near")
    o, i = W + 0.22, W - T - 0.10
    for r in ((-o, o, i, o), (-o, o, -o, -i), (-o, -i, -i + 0.001, i - 0.001), (i, o, -i + 0.001, i - 0.001)):
        B(*r, ZP, TOP, "coping", name="coping")
        sc.cap(*r, TOP, 0.16, inset=0.06)
    roof(sc)
    return sc.finish()


def entry(sc):
    B = sc.B
    sc.wall_open(W - T, W, -W, W, FOOT, ZP if sc.near else 9.0, DW, DH, "clad")
    if not sc.near:
        return
    h = DW / 2
    for s in (-1, 1):                       # 腰壁・柱・枠・引き戸
        a, b = sorted((s * (h + 0.45), s * (W - 0.03)))
        sc.on("+y", W, a, b, -0.02, 0.40, FOOT, 0.55, "conc", "plinth")
        sc.on("+y", W, a, b, 0.0, 0.10, 0.50, 2.05, "dado2", "dado")
        a, b = sorted((s * (W - 0.6), s * W))
        sc.on("+y", W, a, b, 0.0, 0.23, 0.3, 8.75, "steel2", "pilaster")
        a, b = sorted((s * (h - 0.012), s * (h + 0.42)))
        sc.on("+y", W, a, b, -0.30, 0.19, FOOT, DH + 0.42, "iron", "jamb")
        a, b = sorted((s * (h - 0.02), s * (h + 0.44)))
        for k in range(3):                  # 当たり防ぎの黄と黒
            sc.on("+y", W, a, b, 0.10, 0.205, 0.25 + k * 0.72, 0.61 + k * 0.72, "yellow", "hazard")
        c = s * (h + 0.55 + 1.95)
        leaf(sc, c, 3.8)
    sc.on("+y", W, -h + 0.03, h - 0.03, -0.30, 0.18, DH, DH + 0.42, "iron", "lintel")
    sc.on("+y", W, -8.6, 8.6, 0.0, 0.40, DH + 0.46, DH + 0.80, "steel_lt", "rail")
    sc.lamp("+y", W + 0.02, -10.7, 6.6)
    sc.lamp("+y", W + 0.02, 10.7, 6.6)
    sc.on("+y", W, 10.0, 11.4, 0.0, 0.12, 2.9, 4.6, "coping", "board")
    sc.on("+y", W, 10.15, 11.25, 0.05, 0.16, 3.8, 4.45, "blue", "boardmark")
    sc.on("+y", W, 10.15, 11.25, 0.05, 0.16, 3.05, 3.6, "yellow", "boardmark")
    sc.on("+y", W, -11.4, -10.0, 0.0, 0.34, 0.8, 2.5, "red", "hydrant")
    sc.pc(-W - 0.12, W + 0.12, W, W + 0.27, 9.05, 10.47, faces=("+y",), base="under", name="band")
    sc.on("+y", W, -W - 0.135, W + 0.135, 0.0, 0.31, 8.72, 9.06, "coping", "bandline")


def leaf(sc, c, w):
    """開けた引き戸 1 枚（会社の色の板・枠・窓・筋交いの代わりの横の桟）。"""
    p, a0, a1, z0, z1 = W, c - w / 2, c + w / 2, 0.25, DH + 0.30
    sc.on("+y", p, a0, a1, 0.12, 0.26, z0, z1, "steel_lt", "leafframe")
    for za, zb, st in ((0.50, 2.55, -1), (2.80, 4.85, 0)):
        for k in range(2):
            xa = a0 + 0.22 + k * (w - 0.44 + 0.2) / 2
            sc.pc(xa, xa + (w - 0.44 - 0.2) / 2, p + 0.18, p + 0.34, za, zb, shift=st, faces=("+y",), base="under", name="leafpanel")
    for k in range(3):
        xa = a0 + 0.22 + k * (w - 0.44 + 0.14) / 3
        sc.on("+y", p, xa, xa + (w - 0.44 - 0.28) / 3, 0.18, 0.31, 5.10, z1 - 0.25, "glass_hi" if k == 1 else "glass", "leafglass")


def roof(sc):
    B, C = sc.B, sc.C
    r = W - T - 0.02
    B(-r, r, -r, r, ZR - 0.25, ZR, "roof", name="roofslab")
    if not sc.winter:
        for k in range(-5, 6):
            if abs(k) > 1:
                sc.plane(k * 2.1 - 0.12, k * 2.1 + 0.12, -r, r, ZR + 0.015, "seam", "seam")
    # 越屋根（道に沿う。両側に窓）
    lx, ly = 2.4, 9.6
    B(-lx, lx, -ly, ly, ZR, 10.62, "steel2", name="lantern")
    for side, p in (("+x", lx),):
        for k in range(7):
            a = -ly + (k + 0.5) * 2 * ly / 7
            sc.on(side, p, a - 1.18, a + 1.18, -0.02, 0.06, ZR + 0.34, 10.45, "glass_hi" if k % 3 else "sky", "lantglass")
    for k in range(3):
        a = -lx + (k + 0.5) * 2 * lx / 3
        for side, p in (("+y", ly), ("-y", -ly)):
            sc.on(side, p, a - 0.62, a + 0.62, -0.02, 0.06, ZR + 0.34, 10.45, "glass_hi", "lantglass")
    B(-lx - 0.32, lx + 0.32, -ly - 0.32, ly + 0.32, 10.62, 10.80, "coping", name="lantroof")
    for k in range(-4, 5):
        B(-lx - 0.2, lx + 0.2, k * 2.1 - 0.1, k * 2.1 + 0.1, 10.80, 10.88, "steel_lt", name="lantrib")
    sc.cap(-lx - 0.32, lx + 0.32, -ly - 0.32, ly + 0.32, 10.86, 0.22, inset=0.30)     # 縁の板を見せて、後ろの屋根の雪と分ける
    # 天窓・換気塔・室外機・点検の口
    for x in (7.6, -7.6):
        for y in (-7.4, -1.4, 4.6):
            B(x - 1.35, x + 1.35, y - 2.0, y + 2.0, ZR, ZR + 0.30, "coping", name="skycurb")
            for k in range(3):
                a = y - 2.0 + (k + 0.5) * 4.0 / 3
                B(x - 1.12, x + 1.12, a - 0.54, a + 0.54, ZR + 0.25, ZR + 0.38, "sky", name="skylight")
    for x, y in ((4.6, 9.6), (4.6, -10.6), (-4.6, 9.6), (-4.6, -10.6)):
        sc.ventilator(x, y, ZR, 0.62, 1.05)
    for y in (8.9, 10.9):
        B(7.0, 9.6, y - 0.75, y + 0.75, ZR + 0.1, ZR + 1.2, "offwhite", name="acbody")
        C(8.3, y, ZR + 1.21, 0.52, 0.06, "z", "steel", name="acfan")
        sc.cap(7.0, 9.6, y - 0.75, y + 0.75, ZR + 1.2, 0.16)
    q = r - 0.02                          # 雪は 1 枚で敷き、天窓・越屋根・設備が頭を出す
    sc.cap(-q, q, -q, q, ZR, 0.25, inset=0.0)
