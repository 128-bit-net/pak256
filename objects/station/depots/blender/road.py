"""道路の車庫（pak256_road_depot）のモデル: 整備工場（#944 の案 B。#956）。MIT License。
ゆるい丸屋根の作業場、横に 3 つの作業の口（会社の色の戸・リフトに上げた車・タイヤ）、入口に給油の屋根。
会社の色は給油の屋根の縁・横の屋根の縁・戸・裏の妻の帯、色2 は看板。看板の印は左右対称（向きによって裏返して描くため）。"""
import math

from parts_depot import CELL, E, FOOT, ORIGIN_Y, VARIANTS, Depot, bmat, door, ellipse, extrude_xz, extrude_yz, mat, roundel, stripe, wrench  # noqa: F401
from parts_depot import G, mesh_obj

W, T = 12.70, 0.40
X1 = 8.25                 # 作業場の +x の壁（ここから外は横の作業の口）
YF = 6.9                  # 作業場の入口の壁の外の面。ここから手前は給油の屋根
ZE, RISE = 6.55, 2.05     # 丸屋根の軒・盛り上がり（頂 8.6m。波板・換気塔・雪を足しても高架の床の下面より低い）
ZX = 5.10                 # 横の屋根の上
DW, DH = door("road")      # 入口。奥の壁の口も、給油の屋根の下も同じ
CX = (-W + X1) / 2        # 丸屋根の中心
RX = (X1 + W) / 2


def roofline(d=0.0, a0=0.0, a1=math.pi, n=36):
    return ellipse(CX, ZE + d, RX + d, RISE, a0, a1, n)


def build(variant):
    sc = Depot(variant, track=9.0)
    sc.lap = 0.0
    B, M = sc.B, sc.M
    sc.door_half, sc.door_h = DW / 2, DH
    M["clad"] = stripe(bmat("rb_clad", (0.62, 0.63, 0.61), sc.P, rough=0.65, spec=0.3, noise=(1.0, 0.04), streak=(1.0, 0.11, True), grime=(0.2, 0.3, 2.0)), sc.P, "xy", 0.9, 0.05)

    # 脇に置いた物の色は、車両より目立たないように暗くする
    M["carred"] = mat("rb_car", (0.105, 0.028, 0.024), rough=0.6)
    M["rackc"] = mat("rb_rack", (0.20, 0.085, 0.035), rough=0.8)
    M["chestc"] = mat("rb_chest", (0.11, 0.035, 0.03), rough=0.7)
    M["lift"] = mat("rb_lift", (0.045, 0.075, 0.13), rough=0.6)
    M["pumpred"] = mat("rb_pump", (0.33, 0.035, 0.028), rough=0.6)

    # ---- 床と中（入口の屋根の下は外と同じ床） ----
    sc.floor(x=W, front=True)
    for x, y, rx, ry, k in ((-10.4, 11.6, 0.7, 0.45, 0.3), (-10.8, 4.4, 0.6, 0.8, 1.4)):
        sc.stain(x, y, rx, ry, k=k)
    sc.inside(ZE - 0.1, w=12.3, y1=YF - T, bench=False, crane=False, back=X1 - T, bays=4)
    sc.bench_row(-11.85, 1.6)
    if sc.near:
        extrude_xz(sc, "innergable", [(-W + T, ZE - 0.3)] + [(X1 - T, ZE - 0.3)] + roofline(-0.1), -12.28, -12.2, "inner")
    B(-W, -W + T, -W + T, YF - T, FOOT, ZE, "clad", name="wallfar")

    # ---- 作業場の壁 ----
    sc.at("back")
    body = [(-W, FOOT), (X1, FOOT)] + roofline(0.0 if sc.near else 0.10)
    extrude_xz(sc, "wallback", body, -W, -W + T, "clad")
    if not sc.near:
        back_dress(sc)
    sc.at("entry")
    h = DW / 2
    top = roofline(0.10 if sc.near else 0.0)
    # 口がタイルの辺より奥にあるので、入口が手前の向きでは、口の -x の側の壁は奥の絵に入れる（手前の絵に入れると、口を出た車の上に重なる）
    left = [(-W, DH + 0.1)] if sc.near else [(-W, FOOT), (-h, FOOT)]
    extrude_xz(sc, "entrywall", left + [(-h, DH + 0.1), (h, DH + 0.1), (h, FOOT), (X1, FOOT)] + top, YF - T, YF, "clad")
    if sc.near:
        sc.at("far")
        extrude_xz(sc, "entryleft", [(-W, FOOT), (-h, FOOT), (-h, ZE - 0.1), (-W, ZE - 0.1)], YF - T, YF - 0.03, "clad")
        for s in (-1, 1):
            sc.at("far" if s < 0 else "entry")
            a, b = sorted((s * (h - 0.012), s * (h + 0.4)))
            sc.on("+y", YF, a, b, -0.25, 0.22, FOOT, DH + 0.1, "iron", "jamb")
        sc.at("far")
        sc.window("+y", YF, -h - 2.7, 1.7, 2.6, 2.2, 3, 2, frame="iron")
        sc.at("entry")
        ring = roofline(0.32) + list(reversed(roofline(-0.18)))
        extrude_xz(sc, "rim", ring, YF - T - 0.06, YF + 0.16, "coping")
    sc.at("near")
    B(X1 - T, X1, -W + T + 0.01, YF - T - 0.01, ZX - 0.6, ZE + 0.05, "clad", name="wallupper")
    for k in range(6):
        a = -W + (k + 0.5) * (YF + W) / 6
        sc.window("+x", X1, a, ZX + 0.42, 2.35, 0.78, 3, 1, frame="iron", sill="coping", lit="all")
    roof(sc)
    bays(sc)
    canopy(sc)
    return sc.finish()


def back_dress(sc):
    """裏の妻: 窓・戸・換気の羽根・会社の色の帯と丸い印。"""
    p, on = -W, sc.on
    on("-y", p, -W - 0.02, X1 + 0.02, -0.02, 0.40, FOOT, 0.55, "conc", "plinth")
    ring = roofline(0.32) + list(reversed(roofline(-0.18)))
    extrude_xz(sc, "rim", ring, -W - 0.16, -W + T + 0.06, "coping")
    for x in (-10.2, -6.6, 2.4, 6.0):
        sc.window("-y", p, x, 2.0, 2.5, 2.3, 3, 2, frame="iron", lit=x in (-6.6, 6.0))
    sc.door("-y", p, -2.2, 1.8, 2.9, leaf="blue")
    sc.lamp("-y", p, -2.2, 3.8)
    sc.pc(-W, X1, p - 0.20, p, 5.20, 6.20, faces=("-y",), base="under", name="belt")
    on("-y", p, -W, X1, 0.0, 0.14, 4.95, 5.21, "coping", "beltline")
    roundel(sc, "-y", p, CX, 7.36, 0.95, "tyre")
    for x in (-8.3, 3.9):                 # 換気の羽根
        on("-y", p, x - 0.85, x + 0.85, 0.0, 0.16, 6.45, 7.35, "steel_lt", "fanframe")
        sc.C(x, p - 0.16, 6.90, 0.42, 0.08, "y", "iron", verts=16, name="fan")


def roof(sc):
    """波の筋が弧に沿う丸屋根・明かり取り・棟の換気。"""
    y0, y1 = -W + T + 0.02, YF - T - 0.02
    period, seg = 1.0, 8
    cnt = round((y1 - y0) / period * seg)
    n = 40
    v, f = [], []
    for i in range(cnt + 1):
        y = y0 + (y1 - y0) * i / cnt
        h = 0.05 + 0.055 * (1 - math.cos(2 * math.pi * (y - y0) / period))
        for x, z in roofline(h, n=n):
            v.append(G(x, y, z))
    for i in range(cnt):
        for k in range(n):
            f.append((i * (n + 1) + k, i * (n + 1) + k + 1, (i + 1) * (n + 1) + k + 1, (i + 1) * (n + 1) + k))
    o = mesh_obj("vault", v, f, sc.M["tin"], sc.P)
    if o.data.polygons[len(f) // 2].normal.z < 0:
        o.data.flip_normals()
    for p in o.data.polygons:
        p.use_smooth = True
    for y in (-9.6, -4.6, 0.4, 4.6):
        for nm, m, lo, hi, d in (("skyframe", "coping", -0.1, 0.15, 0.0), ("skylight", "sky", 0.0, 0.20, 0.16)):
            a0, a1 = 0.80 + d * 0.12, 1.22 - d * 0.12
            pts = roofline(hi, a0, a1, 10) + list(reversed(roofline(lo, a0, a1, 10)))
            extrude_xz(sc, nm, pts, y - 0.85 + d, y + 0.85 - d, m)
    for y in (-10.4, -6.4, -2.4, 1.6, 5.2):
        sc.ventilator(CX, y, ZE + RISE + 0.04, 0.70, 0.42)
    if sc.winter:
        # 雪は棟の側だけに残し、明かり取りの所は切る
        for a0, a1, ya, yb in ((1.27, 2.80, y0 + 0.1, y1 - 0.1),) + tuple((0.42, 1.27, ya, yb) for ya, yb in ((y0 + 0.1, -10.6), (-8.6, -5.6), (-3.6, -0.6), (1.4, 3.6), (5.6, y1 - 0.1))):
            pts = roofline(0.30, a0, a1, 14) + list(reversed(roofline(0.02, a0, a1, 14)))
            o = extrude_xz(sc, "sn", pts, ya, yb, "snow")
            md = o.modifiers.new("b", "BEVEL")
            md.width, md.segments, md.limit_method = 0.12, 2, "ANGLE"


def bays(sc):
    """横の低い建物。+x の面に作業の口が 3 つ: 閉じた戸（会社の色）・リフトに上げた車・タイヤの棚。"""
    B, on = sc.B, sc.on
    y0, y1 = -W, YF
    n = 3
    step = (y1 - y0) / n
    top = 4.05                            # 口の高さ
    wo = step - 1.1                       # 口の幅
    # 壁（口を開けた 1 枚）
    pts = [(y0, FOOT)]
    for i in range(n):
        c = y0 + (i + 0.5) * step
        pts += [(c - wo / 2, FOOT), (c - wo / 2, top), (c + wo / 2, top), (c + wo / 2, FOOT)]
    pts += [(y1, FOOT), (y1, ZX - 0.2), (y0, ZX - 0.2)]
    extrude_yz(sc, "baywall", pts, W - T, W, "clad")
    B(X1 + 0.01, W - T - 0.01, y0 + 0.012, y0 + T, FOOT, ZX - 0.2, "clad", name="bayend")
    B(X1 + 0.01, W - T - 0.01, y1 - T, y1 - 0.012, FOOT, ZX - 0.2, "clad", name="bayend")
    B(X1, W - 0.05, y0 + 0.05, y1 - 0.05, ZX - 0.5, ZX - 0.08, "roof", name="bayroof")
    for r in ((X1 + 0.02, W + 0.12, y1 - 0.42, y1 + 0.12), (X1 + 0.02, W + 0.12, y0 - 0.12, y0 + 0.42), (W - 0.42, W + 0.12, y0 + 0.43, y1 - 0.43)):
        B(*r, ZX - 0.22, ZX + 0.12, "coping", name="baycoping")
        sc.cap(*r, ZX + 0.12, 0.14, inset=0.05)
    sc.cap(X1 + 0.05, W - 0.45, y0 + 0.45, y1 - 0.45, ZX - 0.08, 0.26, inset=0.0)
    sc.pc(W, W + 0.20, y0 - 0.1, y1 + 0.1, 4.12, ZX - 0.24, faces=("+x",), base="under", name="bayfascia")
    # 中
    sc.plane(X1 - 0.02, E - 0.05, y0 + 0.03, y1 - 0.03, 0.025, "slab", "bayfloor")
    B(X1 - 0.05, X1 + 0.05, y0 + T, y1 - T, 0.0, ZX - 0.5, "inner", name="bayback")
    B(X1 + 0.05, X1 + 0.10, y0 + T, y1 - T, 0.0, 1.5, "dado", name="baydado")
    for i in range(1, n):
        c = y0 + i * step
        B(X1 + 0.1, W - T - 0.01, c - 0.18, c + 0.18, 0.02, ZX - 0.5, "inner", name="partition")
    sc.lights([(10.3, y0 + step * 1.5), (10.3, y0 + step * 2.5)], 2.6, ZX - 0.62, 4.0)
    for i in range(n + 1):                # 柱の足の黄の当たり防ぎ
        c = min(y1 - 0.55, max(y0 + 0.55, y0 + i * step))
        on("+x", W, c - 0.38, c + 0.38, 0.0, 0.16, FOOT, 1.0, "yellow", "guard")
    c = y0 + 0.5 * step
    sc.shutter("+x", W - 0.12, c, wo - 0.4, top - 0.45, z0=0.1)
    c = y0 + 1.5 * step
    car(sc, 11.35, c, 0.75)
    for s in (-1, 1):                     # 2 本柱のリフト
        B(11.1, 11.6, c + s * 2.5 - 0.18, c + s * 2.5 + 0.18, 0.02, 3.5, "lift", name="liftpost")
        B(10.95, 11.75, c + s * 2.5 - 0.32, c + s * 2.5 + 0.32, 0.02, 0.18, "lift", name="liftfoot")
        B(10.6, 12.1, *sorted((c + s * 2.4, c + s * 0.9)), 0.55, 0.75, "steel", name="liftarm")
    c = y0 + 2.5 * step
    for k in range(3):                    # タイヤの棚
        a = c - 1.75 + k * 1.15
        for j in range(2):
            sc.C(11.6, a, 0.62 + j * 1.18, 0.54, 0.45, "x", "tyre", name="tyre")
            sc.C(11.63, a, 0.62 + j * 1.18, 0.25, 0.47, "x", "steel_lt", verts=12, name="hub")
    for z in (0.05, 1.22, 2.38):
        B(11.0, 12.1, c - 2.35, c + 1.2, z - 0.05, z + 0.05, "rackc", name="rack")
    B(11.0, 12.0, c + 1.4, c + 2.4, 0.12, 1.45, "chestc", name="chest")
    B(10.95, 12.05, c + 1.35, c + 2.45, 1.45, 1.56, "steel", name="chesttop")


def car(sc, x, y, z):
    """リフトに上げた乗用車（横向き。長さ 4.3m）。"""
    B = sc.B
    B(x - 0.85, x + 0.85, y - 2.15, y + 2.15, z + 0.12, z + 0.80, "carred", bevel=0.12, name="carbody")
    B(x - 0.74, x + 0.74, y - 1.0, y + 1.25, z + 0.78, z + 1.38, "glass", bevel=0.12, name="carcab")
    B(x - 0.70, x + 0.70, y - 0.85, y + 1.1, z + 1.36, z + 1.46, "carred", bevel=0.04, name="carroof")
    B(x + 0.70, x + 0.78, y + 0.08, y + 0.22, z + 0.78, z + 1.36, "carred", name="carpillar")
    for s in (-1, 1):
        sc.C(x, y + s * 1.35, z + 0.10, 0.36, 1.78, "x", "tyre", name="carwheel")
        sc.C(x, y + s * 1.35, z + 0.10, 0.18, 1.82, "x", "coping", verts=12, name="carhub")


def canopy(sc):
    """入口の給油の屋根: 会社の色の縁・柱・給油機。"""
    B = sc.B
    x0, x1, y0, y1, z0, z1 = -12.95, 12.95, YF + 0.22, 13.0, 5.86, 6.80
    B(x0 + 0.12, x1 - 0.12, y0 + 0.02, y1 - 0.12, z0, z1 - 0.10, "offwhite", name="canopy")
    B(x0, x1, y1 - 0.14, y1 + 0.02, z1 - 0.20, z1 + 0.02, "coping", name="canrim")
    B(x1 - 0.14, x1 + 0.02, y0, y1 - 0.15, z1 - 0.20, z1 + 0.02, "coping", name="canrim")
    sc.pc(x0, x1, y1 - 0.12, y1 + 0.06, z0 + 0.02, z1 - 0.21, faces=("+y",) if sc.near else (), base="under", name="canpc")
    sc.pc(x1 - 0.12, x1 + 0.06, y0, y1 - 0.13, z0 + 0.02, z1 - 0.21, faces=("+x",), base="under", name="canpc")
    if not sc.winter:
        for k in range(1, 9):
            x = x0 + (x1 - x0) * k / 9
            B(x - 0.09, x + 0.09, y0 + 0.1, y1 - 0.2, z1 - 0.11, z1 - 0.02, "steel_lt", name="canrib")
    sc.cap(x0 + 0.1, x1 - 0.1, y0 + 0.25, y1 - 0.12, z1 - 0.10, 0.30)
    # 屋根の上の看板（補助色）。スパナは真横に置いて左右対称にする（向き 1 は裏返しの絵なので、傾けると逆を向く）
    if sc.near:
        for x in (-2.0, 2.0):
            B(x - 0.15, x + 0.15, 11.3, 11.6, z1 - 0.1, z1 + 0.35, "iron", name="signpost")
        B(-3.0, 3.0, 11.2, 11.7, z1 + 0.30, z1 + 2.0, "coping", name="signbox")
        sc.pc(-2.8, 2.8, 11.6, 11.78, z1 + 0.46, z1 + 1.84, sub=True, faces=("+y",), base="under", name="sign")
        wrench(sc, "+y", 11.78, 0, z1 + 1.15, 1.32, "dark", 0.012, 0.05, turn=math.radians(90))
        sc.cap(-3.0, 3.0, 11.2, 11.7, z1 + 2.0, 0.16)
    for s, side in ((-1, "far"), (1, "near")):
        sc.at(side)
        x = s * 10.0
        B(x - 0.95, x + 0.95, 7.7, 12.7, 0.02, 0.24, "curb", name="island")
        for y in (8.2, 12.2):
            B(x - 0.24, x + 0.24, y - 0.24, y + 0.24, 0.2, z0 + 0.03, "white", name="canpost")
            B(x - 0.30, x + 0.30, y - 0.30, y + 0.30, 0.2, 1.1, "yellow", name="canfoot")
        for y in (9.5, 11.0):
            B(x - 0.45, x + 0.45, y - 0.42, y + 0.42, 0.22, 2.25, "offwhite", name="pump")
            for e in (-1, 1):
                sc.on("+x" if e > 0 else "-x", x + e * 0.45, y - 0.34, y + 0.34, 0.0, 0.06, 1.35, 1.95, "dark", "pumpface")
                sc.on("+x" if e > 0 else "-x", x + e * 0.45, y - 0.38, y + 0.38, 0.0, 0.05, 0.35, 0.95, "pumpred", "pumpred")
            sc.on("+y", y + 0.42, x - 0.36, x + 0.36, 0.0, 0.05, 0.35, 0.95, "pumpred", "pumpred")
            B(x - 0.52, x + 0.52, y - 0.48, y + 0.48, 2.25, 2.50, "pumpred", name="pumptop")
