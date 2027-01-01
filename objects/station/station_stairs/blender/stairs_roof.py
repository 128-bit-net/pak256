"""案 A: 屋根つきの階段（標準軌は 1950 年〜、モノレールは 1930 年〜。#1693）の Blender モデル。MIT License。

コンクリートの段と柱、青緑の鋼の桁、クリームの腰板。灰の折板の屋根が、階段の傾きに沿って渡りの通路まで続く。
会社の色1 は、屋根の縁の細い帯と、案内板の枠だけ。
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import parts_stairs as S  # noqa: E402

VARIANTS, CELL, ORIGIN_Y = S.VARIANTS, 256, 192
L = S.L


def model(s):
    """屋根つきの階段と通路を組む（線路の側の低い形 stairs_low.py も使う）。"""
    b, Z = s.b, s.Z
    y0, y1 = L.STAIR_Y
    wx0, wx1 = s.walk
    ly0, ly1 = L.LAND_Y
    m0, m1, mz = s.mid
    xm, xc = (m0 + m1) / 2 + 0.1, (wx0 + wx1) / 2
    beds = ((-5.6, 1.6, 1.2, 4.6), (6.0, 9.6, -2.6, 1.0))
    lamps = ((-9.6, -5.6), (-9.6, 7.6))
    s.paving([(xm, -10.8, 0.9, 1.2), (xc, -10.8, 1.2, 1.2), (s.foot + 6.4, L.STAIR_Y[1], 5.5, 0.15)]
             + [((a + c) / 2, (d + e) / 2, (c - a) / 2, (e - d) / 2) for a, c, d, e in beds] + [(*p, 0.2, 0.2) for p in lamps])
    s.flight("conc2", "tread", "riser", open_to=s.up(0.33))
    for y in (y0 + 0.08, y1 - 0.08):
        s.handrail(y, "rail", "post")
    # ---- 柱: 途中の踊り場の下・上の踊り場の下（T 形） ----
    b(xm - 0.45, xm + 0.45, y0 + 0.5, y1 - 0.5, 0.0, mz - 1.0, "conc2", name="pier")
    b(xc - 0.6, xc + 0.6, ly0 + 0.6, ly1 - 0.6, 0.0, Z - 1.5, "conc2", name="pier")
    s.ext("y", [(xc - 0.6, Z - 2.1), (xc + 0.6, Z - 2.1), (wx1 - 0.1, Z - 1.25), (wx1 - 0.1, Z - 0.9), (wx0 + 0.1, Z - 0.9), (wx0 + 0.1, Z - 1.25)], ly0 + 0.55, ly1 - 0.55, "conc2", "pierhead")
    for x, h, q0, q1, zt in ((xm, 0.45, y0 + 0.5, y1 - 0.5, mz - 1.9), (xc, 0.6, ly0 + 0.6, ly1 - 0.6, Z - 2.7)):   # 柱の面の縦の溝
        for side, p, a in (("-x", x - h, (q0 + q1) / 2), ("+x", x + h, (q0 + q1) / 2), ("-y", q0, x), ("+y", q1, x)):
            s.on(side, p, a - 0.16, a + 0.16, -0.05, 0.012, 0.9, zt, "floor_side", "groove")
    for x, h in ((xm, 0.9), (xc, 1.2)):
        b(x - h, x + h, y0 + 0.1, y1 - 0.1, 0.0, 0.3, "plinth", name="footing")
    # ---- 踊り場と渡りの通路: 鋼の桁・床・腰板 ----
    b(wx0, wx1, s.end, ly1, Z - 0.22, Z, "floor", name="deck")
    for x0, x1 in ((wx0, wx0 + 0.25), (wx1 - 0.25, wx1)):
        b(x0, x1, s.end, ly1, Z - 1.0, Z - 0.2, "steel", name="girder")
    b(wx0 + 0.25, wx1 - 0.25, ly1 - 0.25, ly1, Z - 1.0, Z - 0.2, "steel", name="girder")
    b(wx0 + 0.25, wx1 - 0.25, s.end + 0.3, ly1 - 0.3, Z - 0.6, Z - 0.22, "dark", name="under")
    n = max(2, round((ly0 - s.end) / 1.65))
    for i in range(n + 1):
        y = s.end + 0.12 + (ly0 - s.end - 0.12) * i / n
        for side, p in (("-x", wx0), ("+x", wx1)):
            s.on(side, p, y - 0.1, y + 0.1, 0.0, 0.10, Z - 1.0, Z - 0.2, "steel_lt", "stiff")
    top = Z + L.HEAD

    b(wx0 + 0.2, wx1 - 0.2, s.end + 0.05, ly1 - 0.2, Z, Z + 0.012, s.lit("floor", "floor"), name="litfloor")   # 駅の側の口から見える床

    def wall(side, p, a0, a1, posts):
        s.on(side, p, a0, a1, -0.12, 0.05, Z - 0.1, Z + 1.0, "cream", "panel")
        s.on(side, p, a0, a1, -0.16, 0.12, Z + 1.0, Z + 1.18, "rail", "panelcap")
        # 窓: 下は濃く、上は空の映り。夜は中の灯りが淡く透ける
        s.on(side, p, a0, a1, -0.10, -0.03, Z + 1.18, Z + 1.95, s.lit("pane", "warm_dim"), "window")
        s.on(side, p, a0, a1, -0.10, -0.03, Z + 1.95, top, s.lit("pane_hi", "warm_dim"), "window")
        for k in range(posts + 1):
            a = a0 + 0.1 + (a1 - a0 - 0.2) * k / posts
            s.on(side, p, a - 0.1, a + 0.1, -0.16, 0.09, Z - 0.1, top, "post", "wallpost")
    wall("+x", wx1, s.end, ly1, n + 2)
    wall("-x", wx0, s.end, ly0, n)
    wall("+y", ly1, wx0, wx1, 2)
    if s.closed:                                              # 通路の終わりが見える向き: 壁と桁で閉じる
        wall("-y", s.end, wx0, wx1, 2)
        b(wx0, wx1, s.end, s.end + 0.25, Z - 1.0, Z - 0.1, "steel", name="girder")
    # ---- 屋根: 通路と踊り場は平ら、階段は傾きに沿う ----
    o, t = L.ROOF_OUT, 0.30
    rx0, rx1, ry1 = wx0 - o, wx1 + o, ly1 + o
    bw = 0.28
    b(rx0 + bw, rx1 - bw, s.end, ry1 - bw, top, top + t - 0.04, "metal", name="roof")
    for q in ((rx1 - bw, rx1, s.end, ry1), (rx0, rx0 + bw, s.end, ly0 - o), (rx0 + bw, rx1 - bw, ry1 - bw, ry1)) + (((rx0, rx1, s.end - bw, s.end),) if s.closed else ()):
        s.company(b(*q, top - 0.10, top + t, "under", name="fascia"))
    k = int((ry1 - bw - s.end) // 1.1)
    for i in range(k + 1):
        y = s.end + 0.15 + (ry1 - bw - s.end - 0.3) * i / k
        b(rx0 + bw, rx1 - bw, y - 0.13, y + 0.13, top + t - 0.05, top + t + 0.05, "rib", name="rib")
    # 雪: 会社の色の縁は、画面の手前の側だけ残す（奥の側は、雪の厚みの後ろで 1px 未満になり点線に見えるので覆う）
    e = {k: 0.02 if k in s.back else bw + 0.01 for k in ("-x", "+x", "-y", "+y")}
    if s.winter:
        b(rx0 + e["-x"], rx1 - e["+x"], s.end + 0.04, ry1 - e["+y"], top + t - 0.06, top + t + 0.17, "snow", bevel=0.05, name="roofsnow")
        for i in range(k + 1):
            y = s.end + 0.15 + (ry1 - bw - s.end - 0.3) * i / k
            b(rx0 + e["-x"] + 0.1, rx1 - e["+x"] - 0.1, y - 0.11, y + 0.11, top + t + 0.10, top + t + 0.178, "snow_lo", name="snowline")
    # 階段の屋根は、下の 3 分の 1 を空けて始まる（屋根の下の段は、見下ろすと隠れるので、段の読める所を残す）
    (fx, fz), (tx, tz) = (s.foot, s.line[0][1]), (rx0 + bw, Z)
    gr = (tz - fz) / (s.top - fx)
    sx = s.up(0.33)
    line = [(sx, fz + gr * (sx - fx) + 0.25), (tx, top - L.HEAD + 0.0)]
    sy0, sy1 = y0 - o, y1 + o
    zat = lambda x: line[0][1] + (line[1][1] - line[0][1]) * (x - sx) / (tx - sx)   # noqa: E731
    hd = L.HEAD
    s.band(line, hd, hd + t - 0.04, sy0 + bw, sy1 - bw, "metal", "sloperoof")
    for a0, a1 in ((sy0, sy0 + bw), (sy1 - bw, sy1)):
        s.company(s.band(line, hd - 0.10, hd + t, a0, a1, "under", "slopefascia"))
    s.company(b(sx - 0.25, sx, sy0, sy1, zat(sx) + hd - 0.25, zat(sx) + hd + t - 0.02, "under", name="endfascia"))
    k = round((tx - sx) / 1.0)
    for i in range(1, k):
        x = sx + (tx - sx) * i / k
        s.band([(x - 0.11, zat(x - 0.11)), (x + 0.11, zat(x + 0.11))], hd + t - 0.05, hd + t + 0.05, sy0 + bw, sy1 - bw, "rib", "rib")
    if s.winter:
        q0, q1 = sy0 + e["-y"], sy1 - e["+y"]
        up = [(x, z) for x, z in line]
        if "-x" not in s.back:                                # 上り口の側の縁が手前なら、色の帯を見せる
            up[0] = (sx + 0.05, zat(sx + 0.05))
        s.band(up, hd + t - 0.06, hd + t + 0.17, q0, q1, "snow", "slopesnow")
        for i in range(1, k):
            x = sx + (tx - sx) * i / k
            s.band([(x - 0.10, zat(x - 0.10)), (x + 0.10, zat(x + 0.10))], hd + t + 0.10, hd + t + 0.178, q0 + 0.1, q1 - 0.1, "snow_lo", "snowline")
    for i in range(4):                                        # 屋根の柱
        x = sx + 0.3 + (tx - sx - 0.9) * i / 3
        for y in (y0 + 0.08, y1 - 0.08):
            b(x - 0.11, x + 0.11, y - 0.11, y + 0.11, s.nose(x) - 0.6, zat(x) + hd, "post", name="roofpost")
    # ---- 案内板: 上り口の上と、踊り場の外 ----
    s.face_sign("-x", sx - 0.25, y0 + 0.1, y1 - 0.1, zat(sx) + hd - 1.45, zat(sx) + hd - 0.15)
    s.face_sign("+y", ly1 + 0.1, wx0 + 0.3, wx1 - 0.3, Z - 1.25, Z + 0.15)
    # ---- 足元 ----
    s.cycles(-2.6, -7.6)
    if not s.icon:
        for p in lamps:
            s.street(*p)
        s.bed(*beds[0], trees=((-3.6, 2.9, 4.9, 1.75, 21),), seed=4)
        s.bed(*beds[1], trees=((7.8, -0.8, 4.2, 1.45, 33),), seed=7)
        S.PL.bench(s, -2.0, 6.1, -1)
        S.PL.bench(s, 3.9, 2.9, -1)


def build(variant):
    s = S.begin(variant)
    model(s)
    return s.done()
