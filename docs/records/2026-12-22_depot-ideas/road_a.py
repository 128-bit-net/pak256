"""道路の車庫 案 A（#944）: 今の外形（25.9m 四方・上端 10.78m）のまま作り込んだ、板張りのバスとトラックの車庫。
会社の色は入口の上の広い板・壁の上の帯・横の巻き上げ戸。MIT License。"""
from parts_depot import CELL, E, FOOT, ORIGIN_Y, VARIANTS, Depot, bmat, mat, stripe  # noqa: F401

W, T = 12.72, 0.42
ZR, ZP, TOP = 9.25, 10.45, 10.78
DW, DH = 15.0, 5.8


def dress(sc, side, p, bays, a0=-W, a1=W):
    """横の壁・裏の壁: 腰の石、下に巻き上げ戸か窓、上に横に長い窓、会社の色の帯。"""
    n = len(bays)
    step = (a1 - a0) / n
    on = sc.on
    c = 0.39 if side == "+x" else -0.03      # 角は +x の面の腰壁がふさぐ
    on(side, p, a0 - c, a1 + c, -0.02, 0.40, FOOT, 0.50, "conc", "plinth")
    for i in range(n + 1):
        a = min(a1 - 0.26, max(a0 + 0.26, a0 + step * i))
        on(side, p, a - 0.26, a + 0.26, 0.0, 0.24, 0.3, 8.75, "pilas", "pilaster")
    for i, b in enumerate(bays):
        a = a0 + step * (i + 0.5)
        sc.window(side, p, a, 6.55, step - 1.3, 1.65, 4, 1, frame="iron")
        if b == "s":
            sc.shutter(side, p, a, step - 1.7, 4.3, z0=0.15)
            for s in (-1, 1):
                c = a + s * (step / 2 - 0.42)
                on(side, p, c - 0.13, c + 0.13, 0.16, 0.42, 0.0, 1.15, "yellow", "bollard")
        elif b == "d":
            sc.door(side, p, a - 1.1, 1.7, 2.9, leaf="blue")
            sc.lamp(side, p, a - 1.1, 3.75)
            sc.window(side, p, a + 1.35, 1.9, 1.7, 1.9, 2, 1, frame="iron")
        elif b == "p":                       # タイヤの山と、配電の箱
            sc.window(side, p, a, 3.0, step - 2.2, 1.7, 3, 1, frame="iron")
            on(side, p, a - 1.7, a - 0.3, 0.0, 0.43, 0.55, 2.2, "steel_lt", "cabinet")
            on(side, p, a - 1.5, a - 0.95, 0.36, 0.47, 1.4, 1.95, "yellow", "cabmark")
            on(side, p, a + 0.3, a + 1.8, 0.0, 0.43, 0.45, 1.9, "red", "hydrant")
    faces = dict(faces=(side,), base="under", name="band")
    x = (p, p + 0.27, a0 - 0.12, a1 + 0.12) if side == "+x" else (a0 - 0.12, a1 + 0.12, p - 0.27, p)
    sc.pc(*x, 9.05, 10.47, **faces)
    on(side, p, a0 - 0.135, a1 + 0.135, 0.0, 0.31, 8.72, 9.06, "coping", "bandline")


def build(variant):
    sc = Depot(variant, track=9.0)
    sc.lap = 0.0
    B, M = sc.B, sc.M
    sc.door_half, sc.door_h = DW / 2, DH
    M["clad"] = stripe(bmat("ra_clad", (0.60, 0.565, 0.47), sc.P, rough=0.7, spec=0.25, noise=(1.0, 0.04), streak=(1.0, 0.11, True), grime=(0.2, 0.4, 2.2)), sc.P, "z", 1.05, 0.045)
    M["pilas"] = bmat("ra_pilas", (0.42, 0.395, 0.33), sc.P, rough=0.8, spec=0.2, streak=(1.0, 0.14, True))

    # ---- 床と中 ----
    sc.floor()
    for x, y, rx, ry, k in ((-10.6, 11.2, 0.7, 0.5, 0.3), (-10.2, 1.6, 0.6, 0.8, 1.4)):
        sc.stain(x, y, rx, ry, k=k)
    for y in range(-11, 12, 2):              # 床の端の黄の印と、溝のふた
        sc.plane(-9.32, -9.05, y - 0.7, y + 0.7, 0.036, "yellow", "edge")
    sc.inside(ZR - 0.3, bench=False)
    sc.bench_row(-11.85, 4.6)
    for k, (y, n) in enumerate(((10.1, 4), (11.4, 3), (3.2, 5))):   # タイヤの山
        for i in range(n):
            sc.C(-11.2 + 0.05 * (i % 2), y, 0.24 + i * 0.44, 0.62, 0.40, "z", "tyre", name="tyre")
            sc.C(-11.2 + 0.05 * (i % 2), y, 0.25 + i * 0.44, 0.30, 0.42, "z", "steel_lt", verts=12, name="hub")

    # ---- 壁 ----
    B(-W, -W + T, -W + T, W - T, FOOT, 9.0, "clad", name="wallfar")
    sc.at("near")
    B(W - T, W, -W + T + 0.02, W - T - 0.02, 0.2, ZP, "clad", name="wallnear")
    dress(sc, "+x", W, "psds")
    B(-W, -W + T, -W + T, W - T, 9.0, ZP, "clad", name="parapetfar")
    sc.at("back")
    B(-W, W, -W, -W + T, FOOT if sc.near else 0.2, 9.0 if sc.near else ZP, "clad", name="wallback")
    if sc.near:
        sc.at("near")
        B(-W, W, -W, -W + T, 9.0, ZP, "clad", name="parapetback")
    else:
        dress(sc, "-y", -W, "dpsp")
    sc.at("entry")
    entry(sc)
    if not sc.near:
        sc.at("near")
        B(-W, W, W - T, W, 9.0, ZP, "clad", name="parapetentry")
    sc.at("near")
    o, i = W + 0.22, W - T - 0.10
    for r in ((-o, o, i, o), (-o, o, -o, -i), (-o, -i, -i + 0.001, i - 0.001), (i, o, -i + 0.001, i - 0.001)):
        B(*r, ZP, TOP, "coping", name="coping")
        sc.cap(*r, TOP, 0.16, inset=0.06)
    roof(sc)
    return sc.finish()


def entry(sc):
    on = sc.on
    sc.wall_open(W - T, W, -W, W, FOOT, ZP if sc.near else 9.0, DW, DH, "clad")
    if not sc.near:
        return
    h = DW / 2
    for s in (-1, 1):
        a, b = sorted((s * (h + 0.5), s * (W - 0.03)))
        on("+y", W, a, b, -0.02, 0.40, FOOT, 0.50, "conc", "plinth")
        a, b = sorted((s * (W - 0.52), s * W))
        on("+y", W, a, b, 0.0, 0.24, 0.3, 8.75, "pilas", "pilaster")
        a, b = sorted((s * (h - 0.012), s * (h + 0.50)))
        on("+y", W, a, b, -0.30, 0.19, FOOT, DH + 0.60, "iron", "jamb")
        a, b = sorted((s * (h - 0.02), s * (h + 0.52)))
        for k in range(3):
            on("+y", W, a, b, 0.10, 0.205, 0.25 + k * 0.72, 0.61 + k * 0.72, "yellow", "hazard")
        c = s * (h + 2.45)
        sc.window("+y", W, c, 6.55, 2.7, 1.65, 3, 1, frame="iron")
        sc.lamp("+y", W, c, 5.55)
    sc.door("+y", W, h + 2.45, 1.7, 2.9, leaf="blue")
    sc.window("+y", W, -h - 2.45, 2.0, 2.4, 2.4, 2, 2, frame="iron")
    on("+y", W, -h + 0.03, h - 0.03, -0.32, 0.18, DH, DH + 0.60, "steel_lt", "shutbox")           # 巻き上げた戸の箱
    for k in range(-3, 4):
        on("+y", W, k * 2.3 - 0.10, k * 2.3 + 0.10, 0.10, 0.23, DH + 0.02, DH + 0.58, "iron", "shutrib")
    # 入口の上の広い板（会社の色）と、中央の丸い印（補助色）
    on("+y", W, -h - 0.05, h + 0.05, 0.0, 0.22, DH + 0.72, 8.66, "coping", "signframe")
    n = 6
    for k in range(n):
        a = -h + 0.12 + k * (DW - 0.24) / n
        sc.pc(a + 0.05, a + (DW - 0.24) / n - 0.05, W + 0.10, W + 0.29, DH + 0.90, 8.48, faces=("+y",), base="under", name="sign")
    z = (DH + 0.72 + 8.66) / 2
    sc.C(0, W + 0.22, z, 1.12, 0.26, "y", "coping", verts=32, name="signrim")
    sc.company(sc.C(0, W + 0.27, z, 0.93, 0.26, "y", "under", verts=32, name="round"), sub=True, faces=("+y",))
    for r, d, m in ((0.66, 0.02, "tyre"), (0.36, 0.04, "coping"), (0.16, 0.06, "iron")):       # タイヤの印
        sc.C(0, W + 0.27 + d, z, r, 0.26, "y", m, verts=24, name="wheelmark")
    sc.pc(-W - 0.12, W + 0.12, W, W + 0.27, 9.05, 10.47, faces=("+y",), base="under", name="band")
    on("+y", W, -W - 0.135, W + 0.135, 0.0, 0.31, 8.72, 9.06, "coping", "bandline")


def roof(sc):
    B, C = sc.B, sc.C
    r = W - T - 0.02
    B(-r, r, -r, r, ZR - 0.25, ZR, "roof", name="roofslab")
    # 道に直交する明かり取りの帯 3 本（三角の頭）
    ys = (-7.6, -0.6, 6.4)
    from parts_depot import extrude_yz
    for y in ys:
        B(-9.2, 9.2, y - 1.45, y + 1.45, ZR, ZR + 0.42, "coping", name="skycurb")
        extrude_yz(sc, "skylight", [(y - 1.25, ZR + 0.40), (y + 1.25, ZR + 0.40), (y, ZR + 1.30)], -8.95, 8.95, "sky")
        for k in range(11):
            x = -8.95 + k * 17.9 / 10
            extrude_yz(sc, "skyrib", [(y - 1.33, ZR + 0.40), (y + 1.33, ZR + 0.40), (y, ZR + 1.37)], x - 0.11, x + 0.11, "coping")
    # 換気の箱と、横に走る風道、室外機
    for x in (-6.6, -2.2, 2.2, 6.6):
        y = -4.1
        B(x - 0.95, x + 0.95, y - 0.95, y + 0.95, ZR, ZR + 0.85, "steel_lt", name="fanbox")
        C(x, y, ZR + 0.88, 0.72, 0.10, "z", "iron", name="fan")
        C(x, y, ZR + 0.95, 0.22, 0.06, "z", "coping", verts=12, name="fanhub")
    B(-8.0, 5.4, 2.45, 3.35, ZR + 0.25, ZR + 1.05, "silver", name="ductroof")
    for x in (-7.0, -3.0, 1.0, 4.6):
        B(x - 0.14, x + 0.14, 2.38, 3.42, ZR, ZR + 1.12, "steel_lt", name="ductband")
    for x in (7.0, 9.2):
        B(x - 0.9, x + 0.9, 2.1, 3.6, ZR + 0.12, ZR + 1.15, "offwhite", name="acbody")
        C(x, 2.85, ZR + 1.16, 0.55, 0.06, "z", "iron", name="acfan")
    for x in (-8.5, -3.0, 3.0, 8.5):
        sc.ventilator(x, 10.2, ZR, 0.55, 1.0)
    if sc.winter:
        q = r - 0.02
        sc.cap(-q, q, -q, q, ZR, 0.30, inset=0.0)       # 1 枚で敷き、明かり取り・設備が頭を出す
        for x in (-6.6, -2.2, 2.2, 6.6):
            sc.cap(x - 0.95, x + 0.95, -5.05, -3.15, ZR + 0.85, 0.16)
        sc.cap(-8.0, 5.4, 2.45, 3.35, ZR + 1.10, 0.18)
        for x in (7.0, 9.2):
            sc.cap(x - 0.9, x + 0.9, 2.1, 3.6, ZR + 1.15, 0.16)
