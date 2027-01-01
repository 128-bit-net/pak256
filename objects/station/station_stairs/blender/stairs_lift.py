"""案 B: 階段とエレベーターの塔（1990 年〜。#1693）の Blender モデル。MIT License。

踊り場の外に立つガラスの塔と、白い鋼の階段。通路は両側がガラスで、淡い銀の丸い屋根が階段から通路へ続く。
会社の色1 は、塔の頭の帯と、案内板の枠だけ。
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import parts_stairs as S  # noqa: E402

VARIANTS, CELL, ORIGIN_Y = S.VARIANTS, 256, 192
L = S.L
TY = (-9.3, -6.1)                # 塔の y の範囲（x は踊り場と同じ幅）


def vault(half, rise, t=0.16, n=12):
    """丸い屋根の断面 [(横, 高さ)]。"""
    arc = [(half * math.cos(math.pi * i / n), rise * math.sin(math.pi * i / n)) for i in range(n + 1)]
    return [(a * (half + t) / half, h + t) for a, h in arc] + [(a, h) for a, h in reversed(arc)]


def snow_arc(half, rise, t0, t1, a0=42, a1=138, n=10):
    """丸い屋根の頂に積もる雪の断面。両の肩は屋根を見せる（ガラスの筋が残る）。"""
    deg = [math.radians(a0 + (a1 - a0) * i / n) for i in range(n + 1)]
    lo = [((half + t0) * math.cos(a), rise * math.sin(a) + t0) for a in deg]
    hi = [((half + t1) * math.cos(a), rise * math.sin(a) + (t0 + 0.03 if i in (0, n) else t1)) for i, a in enumerate(deg)]
    return hi + lo[::-1]


def glass_wall(s, side, p, a0, a1, z0, z1, n, rows=1, frame="silver", w=0.16):
    """縦の桟で n 枚に割ったガラスの壁。1 枚ごとに、上の空の映りの分け目をずらす。"""
    d = (a1 - a0) / n
    h = (z1 - z0) / rows
    for r in range(rows):
        q0, q1 = z0 + h * r, z0 + h * (r + 1)
        for i in range(n):
            zs = q0 + h * (0.42 + 0.16 * ((i + r) % 2))
            s.on(side, p, a0 + d * i, a0 + d * (i + 1), -0.1, 0.0, q0, zs, s.lit("pane", "floor"), "pane")
            s.on(side, p, a0 + d * i, a0 + d * (i + 1), -0.1, 0.0, zs, q1, s.lit("pane_hi", "floor"), "pane")
        s.on(side, p, a0, a1, -0.05, 0.09, q1 - w / 2, q1 + w / 2, frame, "transom")
    for i in range(n + 1):
        a = a0 + d * i
        s.on(side, p, a - w / 2, a + w / 2, -0.05, 0.07, z0, z1, frame, "mullion")


def build(variant):
    s = S.begin(variant)
    b, Z = s.b, s.Z
    y0, y1 = L.STAIR_Y
    wx0, wx1 = L.WALK_X
    ly0, ly1 = L.LAND_Y
    xc, yc = (wx0 + wx1) / 2, (y0 + y1) / 2
    s.m["whitesteel"] = S.bmat("t_whitesteel", (0.68, 0.69, 0.68), s.P, rough=0.5, spec=0.35, noise=(1.0, 0.03), streak=(1.1, 0.08, True))
    beds = ((-8.3, -2.9, -7.9, -6.2), (-5.6, 1.4, 1.2, 4.6))
    lamps = ((-9.6, -4.4), (-9.6, 7.6))
    s.paving([(xc, -7.7, 1.5, 1.7), (-4.5, L.STAIR_Y[1], 5.5, 0.15)]
             + [((a + c) / 2, (d + e) / 2, (c - a) / 2, (e - d) / 2) for a, c, d, e in beds] + [(*p, 0.2, 0.2) for p in lamps])
    s.b(-12.25, -11.75, y0, y1, 0.0, S.PL.D.PAVE_Z + 0.012, "tactile", name="tactile")          # 上り口の点字ブロック
    s.b(xc - 1.0, xc + 1.0, TY[1] + 0.45, TY[1] + 0.95, 0.0, S.PL.D.PAVE_Z + 0.012, "tactile", name="tactile")
    s.flight("whitesteel", "tread", "riser", depth=0.55, open_to=s.up(0.34))
    # ---- 段の脇: ガラスの手すり（段の形の見える高さから上だけ） ----
    for y in (y0 + 0.06, y1 - 0.06):
        s.band(s.line, 0.34, 0.92, y - 0.04, y + 0.04, "pane_hi", "balustrade")
        s.handrail(y, "rail", "silver", every=4, mid=False)
    # ---- 柱: 丸い白い柱 ----
    m0, m1, mz = s.mid
    for x, top, r in (((m0 + m1) / 2 + 0.1, mz - 0.7, 0.32), (xc, Z - 0.5, 0.42)):
        for y in ((yc,) if r < 0.4 else (ly0 + 0.6,)):
            S.cyl("column", x, y, top / 2, r, top, "z", s.m["whitesteel"], verts=24, parent=s.P)
            S.cyl("columnbase", x, y, 0.15, r + 0.28, 0.3, "z", s.m["plinth"], verts=24, parent=s.P)
    # ---- 踊り場と通路: 白い床の縁・ガラスの壁 ----
    b(wx0, wx1, s.end, ly1, Z - 0.75, Z - 0.02, "whitesteel", name="deck")
    b(wx0 + 0.1, wx1 - 0.1, s.end, ly1, Z - 0.05, Z, s.lit("floor", "floor"), name="deckfloor")
    b(wx0 + 0.35, wx1 - 0.35, s.end + 0.2, ly1 - 0.2, Z - 1.05, Z - 0.75, "silver", name="keel")
    top = Z + L.HEAD - 0.15
    n = max(2, round((ly0 - s.end) / 1.5))
    glass_wall(s, "-x", wx0 + 0.05, s.end + 0.08, ly0, Z + 0.25, top, n)
    glass_wall(s, "+x", wx1 - 0.05, s.end + 0.08, ly1, Z + 0.25, top, n + 2)
    # ---- 丸い屋根: 通路（踊り場の上まで）と、階段 ----
    s.m["shell"] = S.bmat("t_shell", (0.37, 0.43, 0.47), s.P, rough=0.35, spec=0.5, noise=(0.8, 0.05))   # 淡い青灰の樹脂の屋根
    s.m["vaultrib"] = S.mat("t_vaultrib", (0.25, 0.29, 0.32) if s.winter else (0.80, 0.80, 0.78), rough=0.5)       # 雪の日は、白い雪の間に桟の筋が見える色
    half = (wx1 - wx0) / 2 + L.ROOF_OUT - 0.24
    prof = vault(half, 0.95)
    s.ext("y", [(xc + a, top + h) for a, h in prof], s.end, ly1, "shell", "vault")
    k = round((ly1 - s.end) / 1.5)
    rib = vault(half, 0.95, 0.24)
    for i in range(k + 1):
        y = s.end + 0.1 + (ly1 - s.end - 0.2) * i / k
        s.ext("y", [(xc + a, top + h) for a, h in rib], y - 0.1, y + 0.1, "vaultrib", "vaultrib")
        if s.winter and i < k:
            s.ext("y", [(xc + a, top + h) for a, h in snow_arc(half, 0.95, 0.14, 0.27)], y + 0.12, y + (ly1 - s.end - 0.2) / k - 0.12, "snow", "vaultsnow")
    s.ext("y", [(xc + a, top + h) for a, h in [(half * math.cos(math.pi * i / 12), 0.95 * math.sin(math.pi * i / 12)) for i in range(13)]], ly1 - 0.3, ly1 - 0.15, "pane_hi", "vaultend")
    hy = (y1 - y0) / 2 + 0.25
    fx, fz = L.FOOT_X, s.line[0][1]
    gr = (Z - fz) / (L.TOP_X - fx)
    sx, tx = s.up(0.34), wx0 + 0.1
    zat = lambda x: fz + gr * (x - fx) + 0.25 * (tx - x) / (tx - sx) + L.HEAD - 0.15   # noqa: E731

    def sweep(pr, x0, x1, m, name):
        v = [S.G(x, yc + a, zat(x) + h) for x in (x0, x1) for a, h in pr]
        c = len(pr)
        S.V.solid(name, v, [tuple(range(c)), tuple(range(2 * c - 1, c - 1, -1))] + [(i, (i + 1) % c, c + (i + 1) % c, c + i) for i in range(c)], s.m[m], s.P)
    sweep(vault(hy, 0.85), sx, tx, "shell", "stairvault")
    k = round((tx - sx) / 1.3)
    for i in range(k):
        x = sx + 0.1 + (tx - sx - 0.2) * i / k
        sweep(vault(hy, 0.85, 0.24), x - 0.1, x + 0.1, "vaultrib", "stairrib")
        if s.winter:
            sweep(snow_arc(hy, 0.85, 0.14, 0.27), x + 0.12, min(tx, x + (tx - sx - 0.2) / k - 0.12), "snow", "stairsnow")
        if i % 2 == 0:
            for y in (y0 + 0.06, y1 - 0.06):
                b(x - 0.1, x + 0.1, y - 0.1, y + 0.1, s.nose(x) - 0.5, zat(x) + 0.05, "silver", name="roofpost")
    # ---- エレベーターの塔 ----
    t0, t1 = TY
    th = Z + 4.5                                             # 塔の頭
    b(wx0 + 0.1, wx1 - 0.1, t0 + 0.1, t1 - 0.1, 0.0, th - 0.1, "dark", name="shaft")
    base = 3.1
    rows = round((th - 0.9 - base) / 2.6)
    for side, p, a0, a1 in (("+y", t1, wx0, wx1), ("+x", wx1, t0, t1), ("-x", wx0, t0, t1)):
        glass_wall(s, side, p, a0 + 0.15, a1 - 0.15, base, th - 0.9, 2, rows)
        s.on(side, p, a0, a1, -0.1, 0.04, 0.0, base, "whitesteel", "towerbase")
    b(wx0 + 0.1, wx1 - 0.1, t0 - 0.02, t0 + 0.1, Z + 2.6, th - 0.5, "whitesteel", name="towerback")
    glass_wall(s, "-y", t0, wx0 + 0.15, wx1 - 0.15, base, Z - 1.1, 2, rows - 2)      # 踊り場の下の、駅の側の面
    s.on("-y", t0, wx0, wx1, -0.1, 0.04, 0.0, base, "whitesteel", "towerbase")
    for x in (wx0, wx1):
        for y in (t0, t1):
            b(x - 0.17, x + 0.17, y - 0.17, y + 0.17, 0.0, th - 0.3, "whitesteel", name="towerpost")
    cz = Z * 0.50                                            # 上る途中の籠（明るい箱）
    for side, p, a0, a1 in (("+y", t1, wx0, wx1), ("+x", wx1, t0, t1), ("-x", wx0, t0, t1)):
        s.on(side, p, a0 + 0.45, a1 - 0.45, 0.0, 0.05, cz, cz + 2.3, s.lit("cream", "warm_dim"), "cab")
        s.on(side, p, a0 + 0.75, a1 - 0.75, 0.05, 0.07, cz + 0.95, cz + 1.95, s.lit("pane_hi", "warm"), "cabwindow")
    s.company(b(wx0 - 0.25, wx1 + 0.25, t0 - 0.2, t1 + 0.25, th - 0.5, th - 0.05, "under", name="towerband"))
    b(wx0 - 0.1, wx1 + 0.1, t0 - 0.05, t1 + 0.1, th - 0.06, th + 0.08, "silver", name="towerroof")
    b(xc - 0.7, xc + 0.7, (t0 + t1) / 2 - 0.6, (t0 + t1) / 2 + 0.6, th + 0.06, th + 0.55, "metal", name="machine")
    s.snowcap(wx0 - 0.1, wx1 + 0.1, t0 - 0.05, t1 + 0.1, th + 0.08, 0.20, 0.10)
    s.snowcap(xc - 0.7, xc + 0.7, (t0 + t1) / 2 - 0.6, (t0 + t1) / 2 + 0.6, th + 0.55, 0.18, 0.02)
    # 塔の入口（駅前の側）: 銀の戸と、薄い庇
    s.on("+y", t1, xc - 0.95, xc + 0.95, 0.04, 0.12, 0.06, 2.45, "post", "doorframe")
    for c in (-0.41, 0.41):
        s.on("+y", t1, xc + c - 0.36, xc + c + 0.36, 0.06, 0.16, 0.08, 2.25, s.lit("pane_hi", "warm_dim"), "liftdoor")
    b(wx0 + 0.1, wx1 - 0.1, t1, t1 + 1.5, 2.75, 2.97, "whitesteel", name="porch")
    s.snowcap(wx0 + 0.1, wx1 - 0.1, t1 + 0.1, t1 + 1.5, 2.97, 0.14, 0.08)
    # ---- 案内板 ----
    s.face_sign("-x", sx + 0.05, y0 + 0.15, y1 - 0.15, zat(sx) - 0.5, zat(sx) + 0.95)
    s.cycles(-1.4, -7.4)
    if not s.icon:
        for y in (-1.7, -0.3):                                # 駅前の案内板
            b(-9.85, -9.65, y - 0.1, y + 0.1, 0.0, 3.6, "post", name="totem")
        s.face_sign("+x", -9.7, -1.8, 0.0, 1.9, 3.5, 0.14)
        s.face_sign("-x", -9.8, -1.8, 0.0, 1.9, 3.5, 0.14)
        # ---- 足元 ----
        for p in lamps:
            s.street(*p)
        s.bed(*beds[0], seed=4)
        s.bed(*beds[1], trees=((-3.6, 2.9, 4.8, 1.7, 33),), seed=6)
        S.PL.bench(s, -2.0, 6.1, -1)
        S.PL.bench(s, 3.8, 2.9, -1)
    return s.done()
