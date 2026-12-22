"""モノレールの車庫（pak256_monorail_depot）のモデル: コンクリートの門 4 つに吊った、床の浮いた白い庫（#944 の案。#956）。MIT License。
下から走行路の桁が見える。会社の色は横の窓の下の帯・入口の縁・裏の帯。門の柱とはりの色は、高架の軌道（infra/monorail/pak256_monorail_track_elev）に合わせる。"""
import math

from parts_depot import CELL, E, FOOT, ORIGIN_Y, VARIANTS, Depot, bmat, door, extrude_xz, extrude_yz, mat  # noqa: F401

W, T = 10.6, 0.35                  # 庫の半幅
Y0, Y1 = -12.4, 12.3
Z0, Z1, R = 2.4, 8.10, 1.7         # 床の下・屋根・肩の丸み
DW, DH = door("monorail")
FRAMES = (-10.9, -3.65, 3.65, 10.9)


def shell(d=0.0, n=8):
    """外の形（右の下から反時計回り。肩を丸める）。"""
    w, z1 = W + d, Z1 + d
    pts = [(w, Z0)]
    pts += [(w - R + R * math.cos(t * math.pi / 2 / n), z1 - R + R * math.sin(t * math.pi / 2 / n)) for t in range(n + 1)]
    pts += [(-w + R - R * math.sin(t * math.pi / 2 / n), z1 - R + R * math.cos(t * math.pi / 2 / n)) for t in range(n + 1)]
    return pts + [(-w, Z0)]


def build(variant):
    sc = Depot(variant)
    B, C, M, on = sc.B, sc.C, sc.M, sc.on
    sc.door_half, sc.door_h = DW / 2, DH
    M["skin"] = bmat("m_skin", (0.66, 0.67, 0.66), sc.P, rough=0.45, spec=0.4, noise=(0.8, 0.03), streak=(1.0, 0.10, True))
    M["concr"] = bmat("m_conc", (0.30, 0.30, 0.275), sc.P, rough=0.95, spec=0.15, noise=(1.4, 0.04), streak=(1.0, 0.13, True), grime=(0.16, 0.0, 1.6))

    # ---- 地面の舗装・中の床（桁の両脇の高いホーム） ----
    # 奥の側の舗装は、桁（高さ 1.85m）に隠れる幅を空ける（奥の絵は桁の絵の上に重なるので、描くと桁の上の面を消す）
    sc.at("far")
    sc.plane(-E, -3.45, -E, E, 0.02, "slab", "pad")
    sc.plane(1.35, E, -E, E, 0.02, "slab", "pad")
    for y in (-8.8, -4.4, 0.0, 4.4, 8.8):
        for a, b in ((-E, -3.45), (1.35, E)):
            sc.plane(a, b, y - 0.09, y + 0.09, 0.034, "joint", "joint")
    if sc.winter:                          # 庫の下に入らない縁だけに積もる
        for a, b in ((-E, -W - 1.55), (W + 1.55, E)):
            sc.plane(a, b, -E, E, 0.045, "snow", "padsnow")
    B(-W + 0.05, -3.05, Y0 + T, Y1 - T, 2.05, 2.45, "slab", name="deck")
    B(-3.30, -3.02, Y0 + T + 0.012, Y1 - T - 0.012, 2.0, 2.5, "yellow", name="deckedge")
    B(-W, -W + T, Y0 + T, Y1 - T, Z0, Z1 - R, "skin", name="wallfar")
    on("+x", -W + T, Y0 + T, Y1 - T, 0.0, 0.05, 2.45, Z1 - 0.8, "inner", "innerface")
    on("+x", -W + T, Y0 + T, Y1 - T, 0.0, 0.10, 2.45, 3.6, "dado", "dado")
    for i in range(6):
        y = -10.2 + i * 4.1
        sc.window("+x", -W + T + 0.06, y, 4.5, 2.6, 1.6, 3, 1, frame="coping")
        on("+x", -W + T, min(y + 1.85, Y1 - 1.0), min(y + 2.25, Y1 - 0.6), 0.0, 0.35, 2.45, Z1 - 0.8, "steel_lt", "column")
        on("+x", -W + T, y - 0.9, y + 0.9, 0.5, 0.8, 4.1, 4.28, "lampglass", "tube")
    B(-9.7, -8.3, 5.4, 9.6, 3.3, 3.5, "wood", name="benchtop")
    for y in (5.6, 9.3):
        B(-9.6, -8.4, y - 0.12, y + 0.12, 2.45, 3.3, "steel", name="benchleg")
    B(-9.5, -8.5, 6.4, 7.6, 2.5, 3.25, "red", name="drawer")
    B(-9.3, -8.6, 8.0, 8.7, 3.5, 3.95, "yellow", name="toolbox")
    for y, m in ((9.6, "blue"), (8.2, "red")):
        C(-5.4, y, 3.1, 0.5, 1.25, "z", m, name="drum")
    sc.lights([(-6.5, -8), (-6.5, 0), (-6.5, 8)], 2.6, Z1 - 0.8, 6.0)
    sc.at("back")
    extrude_xz(sc, "wallback", shell(), Y0, Y0 + T, "skin")
    if not sc.near:
        back(sc)

    # ---- 入口の面 ----
    sc.at("entry")
    h = DW / 2
    s = shell()
    extrude_xz(sc, "entrywall", s + [(-h, Z0), (-h, DH), (h, DH), (h, Z0)], Y1 - T, Y1, "skin")
    zp = DH + 0.62                         # 入口の縁の上
    for k in (-1, 1):
        a, b = sorted((k * (h - 0.012), k * (h + 0.75)))
        sc.pc(a, b, Y1 - 0.2, Y1 + 0.28, Z0 - 0.02, DH - 0.012, faces=("+y",), base="under", name="portalpc")
        a, b = sorted((k * (h + 0.75), k * (h + 0.95)))
        on("+y", Y1, a, b, -0.1, 0.22, Z0, zp + 0.14, "iron", "portalrim")
        for j in range(2):                 # 開けて壁に寄せたガラスの戸
            c = k * (h + 2.0 + j * 1.85)
            sc.window("+y", Y1, c, 3.3, 1.5, 2.9, 1, 2, frame="iron", sill="steel_lt")
        sc.lamp("+y", Y1, k * (h + 6.0), 6.2)
        on("+y", Y1, *sorted((k * (h + 5.0), k * (W - 0.35))), 0.0, 0.10, 3.2, 4.0, "steel", "louvre")
    sc.pc(-h - 0.75, h + 0.75, Y1 - 0.2, Y1 + 0.29, DH, zp, faces=("+y",), base="under", name="portalpc")
    on("+y", Y1, -h - 0.95, h + 0.95, -0.1, 0.24, zp, zp + 0.15, "iron", "portalrim")
    on("+y", Y1, -W + 0.02, -h - 0.96, -0.1, 0.16, Z0 - 0.25, Z0 + 0.30, "steel_lt", "sill")
    on("+y", Y1, h + 0.96, W - 0.02, -0.1, 0.16, Z0 - 0.25, Z0 + 0.30, "steel_lt", "sill")

    # ---- +x の壁・屋根（外の形を押し出した殻） ----
    sc.at("near")
    out, inn = shell(), shell(-0.3)
    cut = [p for p in out if p[0] > 0 or p[1] > Z1 - R - 0.01]       # -x の壁は奥の絵に任せる
    cin = [p for p in inn if p[0] > 0 or p[1] > Z1 - R - 0.31]
    o = extrude_xz(sc, "shell", cut + list(reversed(cin)), Y0 + T + 0.01, Y1 - T - 0.01, "skin")
    for p in o.data.polygons:
        p.use_smooth = False
    B(3.02, W - 0.32, Y0 + T, Y1 - T, 2.05, 2.45, "slab", name="deck")
    n = 7
    for i in range(3):                     # 門の間の横長の窓と会社の色の帯
        a0, a1 = FRAMES[i] + 0.75, FRAMES[i + 1] - 0.75
        on("+x", W, a0, a1, -0.02, 0.06, 4.45, 6.0, "lit" if i != 1 else "glass", "ribbon")
        on("+x", W, a0, a1, -0.02, 0.07, 5.45, 6.0, "lit", "ribbonhi")
        for k in range(5):
            c = a0 + (a1 - a0) * k / 4
            c = min(a1 - 0.07, max(a0 + 0.07, c))
            on("+x", W, c - 0.07, c + 0.07, 0.0, 0.14, 4.4, 6.05, "iron", "mullion")
        for z in (4.32, 5.97):
            on("+x", W, a0, a1, 0.0, 0.17, z, z + 0.16, "iron", "ribbonrim")
        sc.pc(W + 0.01, W + 0.15, a0 - 0.1, a1 + 0.1, 2.98, 4.18, faces=("+x",), base="under", name="belt")
    on("+x", W, Y0, Y1, -0.2, 0.14, Z0 - 0.25, Z0 + 0.32, "steel_lt", "sill")
    # 屋根の筋・明かり取り・設備
    for y in range(-11, 12, 2):
        if min(abs(y - f) for f in FRAMES) > 0.8:
            B(-W + R, W - R, y - 0.08, y + 0.08, Z1, Z1 + 0.09, "steel_lt", name="roofseam") if not sc.winter else None
    for i in range(3):
        a0, a1 = FRAMES[i] + 1.3, FRAMES[i + 1] - 1.3
        for x in (-4.6, 3.4):
            B(x - 0.2, x + 1.9, a0, a1, Z1, Z1 + 0.30, "coping", name="skycurb")
            m = 3
            for k in range(m):
                b0, b1 = a0 + (a1 - a0) * k / m + 0.12, a0 + (a1 - a0) * (k + 1) / m - 0.12
                B(x, x + 1.7, b0, b1, Z1 + 0.26, Z1 + 0.38, "sky", name="skylight")
    for y in (-7.3, 0.0, 7.3):
        B(-1.1, 1.0, y - 1.3, y + 1.3, Z1 + 0.05, Z1 + 0.80, "offwhite", name="acbody")
        C(-0.05, y, Z1 + 0.82, 0.70, 0.08, "z", "iron", name="acfan")
        sc.cap(-1.1, 1.0, y - 1.3, y + 1.3, Z1 + 0.80, 0.12, inset=0.08)
    if sc.winter:                          # 門の間の屋根の雪（明かり取りの箱は雪の上に出る）
        ends = [Y0 + 0.25] + [v for f in FRAMES for v in (f - 0.62, f + 0.62)] + [Y1 - 0.25]
        for a, b in zip(ends[::2], ends[1::2]):
            if b - a > 0.5:
                sc.cap(-W + R * 0.75, W - R * 0.75, a, b, Z1, 0.20)
    # ---- 門（コンクリートの柱とはり） ----
    for y in FRAMES:
        frame(sc, y)
    return sc.finish()


def back(sc):
    """裏の面（向き 2・3 で手前に来る）: 横長の窓・会社の色の帯・点検の戸・換気の羽根。"""
    on = sc.on
    sc.pc(-W + 0.3, W - 0.3, Y0 - 0.16, Y0 - 0.01, 2.98, 4.18, faces=("-y",), base="under", name="belt")
    for x in (-6.6, 6.6):
        sc.window("-y", Y0, x, 4.6, 4.4, 1.5, 4, 1, frame="iron", sill="steel_lt")
    on("-y", Y0, -2.3, 2.3, -0.02, 0.12, 4.5, 6.3, "steel_lt", "louvreframe")
    for k in range(5):
        on("-y", Y0, -2.1, 2.1, 0.0, 0.18, 4.66 + k * 0.32, 4.80 + k * 0.32, "steel", "louvre")
    # 床の下の点検室（桁の絵の幅を空けた舗装の切れ目を、手前の絵で塞ぐ。車両より手前なので、車両は隠れてよい所）
    sc.B(-4.0, 4.0, Y0 + 0.02, Y0 + 0.6, FOOT, Z0 - 0.02, "concr", name="service")
    on("-y", Y0 + 0.02, -0.75, 0.75, 0.0, 0.10, 0.1, 2.05, "steel", "servicedoor")
    sc.plane(-4.0, 4.0, -E, Y0 + 0.05, 0.025, "slab", "servicepad")
    on("-y", Y0, -W + 0.02, W - 0.02, -0.1, 0.16, Z0 - 0.25, Z0 + 0.30, "steel_lt", "sill")


def frame(sc, y):
    d = 0.52
    sc.at("near")                          # 奥の側の柱も手前の絵に入れる（はりとの継ぎ目に点が出ない。桁の上の車両の手前には来ない所）
    for s in (-1, 1):
        x0, x1 = sorted((s * (W + 0.18), s * (W + 1.45)))
        sc.B(x0, x1, y - d, y + d, FOOT, 7.6, "concr", bevel=0.08, name="pier")
        a, b = sorted((s * (W + 0.02), s * (W + 1.75)))
        sc.B(a, b, y - d - 0.3, y + d + 0.3, FOOT, 0.62, "concr", bevel=0.06, name="footing")
        a, b = sorted((s * (W - 1.4), s * (W + 0.5)))
        sc.B(a, b, y - d + 0.05, y + d - 0.05, 1.45, 2.14, "concr", name="bracket")
    zt = 8.98
    pts = [(W + 1.45, 7.55), (W + 1.45, 8.3), (W + 0.65, zt), (-W - 0.65, zt), (-W - 1.45, 8.3), (-W - 1.45, 7.55), (-W - 0.19, 7.0),
           (-W + 0.35, 7.42), (-W + 0.85, 7.82), (-W + 1.6, Z1 + 0.03), (W - 1.6, Z1 + 0.03), (W - 0.85, 7.82), (W - 0.35, 7.42), (W + 0.19, 7.0)]
    sc.cap(-W - 0.6, W + 0.6, y - d, y + d, zt, 0.12, inset=0.06)
    extrude_xz(sc, "beam", pts, y - d - 0.012, y + d + 0.012, "concr")
