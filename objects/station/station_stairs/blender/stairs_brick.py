"""案 C: れんがの塔と鉄骨の階段（1900〜1949 年。#1693）の Blender モデル。MIT License。

踊り場を支えるれんがの塔と、その上の木の小屋（スレートの方形屋根）。階段は鉄の橋脚に載る木の段、通路は鉄の格子の桁にスレートの切妻。
材質は 1900〜1949 年の停留所（station/blender/parts_old.py）と同じ。会社の色1 は、案内板の枠と、通路の軒の細い帯だけ。
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "..", "..", "blender")]
import parts_old as OLD  # noqa: E402
import parts_stairs as S  # noqa: E402

VARIANTS, CELL, ORIGIN_Y = S.VARIANTS, 256, 192
L = S.L


def gable(s, y0, y1, xc, half, ze, zr, pitch=0.55):
    """棟が y の向きの、スレートの切妻。段ごとに淡さを替え、下端に影の線を置く。"""
    for sg in (-1, 1):
        n = round(half / pitch * 1.15)
        for i in range(n):
            f0, f1 = i / n, (i + 1) / n
            q = lambda f, up: (xc + sg * half * (1 - f), ze + (zr - ze) * f + up)   # noqa: E731
            s.ext("y", [q(f0, 0.0), q(f0, 0.13), q(f1, 0.03), q(f1, -0.05)], y0, y1, f"slate{(i * 2 + (sg > 0)) % 3}", "slates")
            s.ext("y", [q(f0, 0.02), q(f0 - 0.02, 0.15), q(f0 + 0.05, 0.15), q(f0 + 0.05, 0.02)], y0 + 0.02, y1 - 0.02, "slate_d", "course")
    s.b(xc - 0.16, xc + 0.16, y0 - 0.03, y1 + 0.03, zr - 0.02, zr + 0.17, "lead", name="ridge")
    if s.winter:                                             # 雪: 軒先の 1 段はスレートを見せ、上は厚く積もる
        h = zr - ze
        for sg in (-1, 1):
            at = lambda f, up: (xc + sg * half * (1 - f), ze + h * f + up)   # noqa: E731
            s.ext("y", [at(0.17, 0.08), at(0.15, 0.20), at(0.24, 0.30), at(1.0, 0.30), at(1.0, 0.0)], y0 + 0.02, y1, "snow", "roofsnow")
            s.ext("y", [at(0.55, 0.2), at(0.55, 0.312), at(0.66, 0.312), at(0.66, 0.2)], y0 + 0.1, y1 - 0.1, "snow_lo", "snowline")


def hip(s, x0, x1, y0, y1, ze, zr, n=6):
    """方形屋根（スレートの段を、下へ広がる台形の輪で重ねる）と、頭の飾り。"""
    xc, yc, hx, hy = (x0 + x1) / 2, (y0 + y1) / 2, (x1 - x0) / 2, (y1 - y0) / 2

    def ring(f0, f1, z0, z1, m, name):
        v = []
        for f, z in ((f0, z0), (f1, z1)):
            v += [S.G(xc + sx * hx * f, yc + sy * hy * f, z) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        S.V.solid(name, v, [(0, 1, 2, 3), (4, 5, 6, 7)] + [(i, (i + 1) % 4, 4 + (i + 1) % 4, 4 + i) for i in range(4)], s.m[m], s.P)
    for i in range(n):
        a, c = 1 - i / n, max(0.03, 1 - (i + 1) / n)
        z0, z1 = ze + (zr - ze) * i / n, ze + (zr - ze) * (i + 1) / n
        ring(a + 0.03, a + 0.02, z0 - 0.05, z0 + 0.09, "slate_d", "course")
        ring(a + 0.02, c + 0.02, z0 + 0.08, z1 + 0.04, f"slate{(i * 2 + 1) % 3}", "slates")
        if s.winter and i:
            ring(a + 0.07, c + 0.06, z0 + 0.06, z1 + 0.13, "snow_lo" if i == 3 else "snow", "roofsnow")
    s.b(xc - 0.12, xc + 0.12, yc - 0.12, yc + 0.12, zr - 0.1, zr + 0.75, "lead", name="finial")
    S.cyl("finialball", xc, yc, zr + 0.55, 0.22, 0.3, "z", s.m["lead"], verts=14, parent=s.P)


def build(variant):
    s = S.begin(variant)
    s.m.update({f"{k}": v for k, v in OLD.materials(s.P).items() if k not in ("under", "iron", "glass", "glass_hi", "dark", "floor")})
    P = s.P
    s.m.update(
        ironwork=S.bmat("t_ironwork", (0.085, 0.165, 0.125), P, rough=0.5, spec=0.35, noise=(1.2, 0.08)),
        ironlt=S.bmat("t_ironlt", (0.165, 0.275, 0.215), P, rough=0.5, spec=0.35, noise=(1.2, 0.06)),
        plank=S.bmat("t_plank", (0.46, 0.385, 0.30) if s.winter else (0.55, 0.385, 0.215), P, rough=0.9, spec=0.1, noise=(2.0, 0.10)),
        plankdk=S.mat("t_plankdk", (0.12, 0.075, 0.042), rough=0.95, spec=0.05),
    )
    b, Z = s.b, s.Z
    y0, y1 = L.STAIR_Y
    wx0, wx1 = L.WALK_X
    ly0, ly1 = L.LAND_Y
    xc, yc = (wx0 + wx1) / 2, (ly0 + ly1) / 2
    beds = ((-5.4, 1.2, 1.4, 4.8), (6.4, 9.6, -2.8, 0.4))
    lamps = ((-9.6, -5.6), (-9.6, 7.6))
    s.paving([(s.up(t), yc, 0.5, 1.4) for t in (0.46, 0.76)] + [(xc, yc, 1.5, 1.6)]
             + [((a + c) / 2, (d + e) / 2, (c - a) / 2, (e - d) / 2) for a, c, d, e in beds] + [(*p, 0.3, 0.3) for p in lamps])
    # ---- 階段: 木の段・鉄のささら桁・格子の手すり ----
    s.flight("plankdk", "plank", "plankdk", depth=0.25)
    low = [(L.FOOT_X + 0.35, 0.12)] + [(x, z - 0.62) for x, z in s.line[1:]]
    for y in (y0 - 0.02, y1 + 0.02):
        s.band(low, -0.30, 0.12, y - 0.1, y + 0.1, "ironwork", "stringer")
        s.handrail(y, "ironlt", "ironwork", top=1.15, w=0.2, every=2, mid=True)
    for y in (y0, y1):                                       # 上り口の親柱（石の頭）
        b(L.FOOT_X - 0.45, L.FOOT_X + 0.05, y - 0.25, y + 0.25, 0.0, 1.75, "pier", name="newel")
        b(L.FOOT_X - 0.53, L.FOOT_X + 0.13, y - 0.33, y + 0.33, 1.75, 1.98, "stone", name="newelcap")
        s.snowcap(L.FOOT_X - 0.53, L.FOOT_X + 0.13, y - 0.33, y + 0.33, 1.98, 0.16, 0.03)
    # 鉄の橋脚（筋かい）。石の台に載る
    for t in (0.46, 0.76):
        x = s.up(t)
        zt = s.nose(x) - 1.0
        b(x - 0.5, x + 0.5, y0 - 0.15, y1 + 0.15, 0.0, 0.5, "stone", name="bentbase")
        for y in (y0 + 0.1, y1 - 0.1):
            b(x - 0.13, x + 0.13, y - 0.13, y + 0.13, 0.5, zt + 0.3, "ironwork", name="bent")
        k = max(1, round(zt / 2.9))
        for i in range(k):
            q0, q1 = 0.5 + (zt - 0.5) * i / k, 0.5 + (zt - 0.5) * (i + 1) / k
            s.cross((x, y0 + 0.1, q0), (x, y1 - 0.1, q0), (x, y0 + 0.1, q1), (x, y1 - 0.1, q1), 0.15, "ironlt")
            b(x - 0.1, x + 0.1, y0 + 0.1, y1 - 0.1, q1 - 0.1, q1 + 0.1, "ironwork", name="bentbar")
    # ---- れんがの塔 ----
    tx0, tx1, ty0, ty1 = wx0 + 0.05, wx1 - 0.05, ly0 + 0.1, ly1 - 0.05
    b(tx0, tx1, ty0, ty1, 0.0, Z - 0.5, "brick", name="tower")
    b(tx0 - 0.2, tx1 + 0.2, ty0 - 0.1, ty1 + 0.2, 0.0, 0.9, "stone", name="towerfoot")
    for x in (tx0, tx1):                                     # 角の控え柱
        for y in (ty0, ty1):
            b(x - 0.28, x + 0.28, y - 0.18, y + 0.18, 0.9, Z - 0.9, "pier", name="buttress")
    for z in (Z * 0.47,):
        b(tx0 - 0.3, tx1 + 0.3, ty0 - 0.22, ty1 + 0.3, z, z + 0.28, "stone", name="string")
        s.snowcap(tx0 - 0.3, tx1 + 0.3, ty0 - 0.22, ty1 + 0.3, z + 0.28, 0.12, 0.0)
    for i in range(3):                                       # 持ち送りのコーニス
        d = 0.10 + 0.14 * i
        b(tx0 - d, tx1 + d, ty0 - min(d, 0.2), ty1 + d, Z - 0.95 + 0.25 * i, Z - 0.70 + 0.25 * i, ("pier", "brick", "stone")[i], name="cornice")
    for side, p, a in (("+y", ty1, (tx0 + tx1) / 2), ("+x", tx1, (ty0 + ty1) / 2), ("-x", tx0, (ty0 + ty1) / 2), ("-y", ty0, (tx0 + tx1) / 2)):
        for z, h in ((1.9, 2.1), (Z * 0.47 + 1.3, 2.3)):     # 縦長の窓（石の台と頭）
            s.on(side, p, a - 0.62, a + 0.62, -0.05, 0.10, z - 0.15, z + h + 0.3, "stone", "winstone")
            s.on(side, p, a - 0.40, a + 0.40, 0.0, 0.13, z, z + h * 0.6, s.lit("glass", "warm_dim"), "winglass")
            s.on(side, p, a - 0.40, a + 0.40, 0.0, 0.13, z + h * 0.6, z + h, s.lit("glass_hi", "warm_dim"), "winglass")
            s.on(side, p, a - 0.07, a + 0.07, 0.0, 0.16, z, z + h, "cream", "winbar")
    # ---- 踊り場の小屋: 板の腰壁・窓・方形屋根 ----
    b(wx0, wx1, ly0, ly1, Z - 0.2, Z, "plank", name="landing")
    eave = Z + 2.75

    def cabin(side, p, a0, a1, n):
        s.on(side, p, a0, a1, -0.12, 0.0, Z, Z + 1.05, "board", "dado")
        s.on(side, p, a0, a1, -0.14, 0.10, Z + 1.0, Z + 1.2, "cream", "sill")
        s.on(side, p, a0, a1, -0.12, -0.02, Z + 1.2, Z + 2.3, s.lit("glass_hi", "warm_dim"), "lights")
        s.on(side, p, a0, a1, -0.14, 0.06, Z + 2.25, eave, "cream", "frieze")
        for i in range(n + 1):
            a = a0 + (a1 - a0) * i / n
            s.on(side, p, a - 0.1, a + 0.1, -0.12, 0.07, Z, eave, "cream", "cabinpost")
    cabin("+y", ly1, wx0 + 0.05, wx1 - 0.05, 3)
    cabin("+x", wx1, ly0 + 0.05, ly1 - 0.05, 3)
    for y in (ly0 + 0.1, ly1 - 0.1):
        b(wx0 - 0.02, wx0 + 0.2, y - 0.1, y + 0.1, Z, eave, "cream", name="cabinpost")
    b(wx0 - 0.02, wx0 + 0.15, ly0, ly1, Z + 2.25, eave, "cream", name="frieze")
    hip(s, wx0 - 0.5, wx1 + 0.35, ly0 - 0.35, ly1 + 0.5, eave, eave + 2.1)
    # ---- 渡りの通路: 格子の桁・板の床・切妻 ----
    b(wx0 + 0.1, wx1 - 0.1, s.end, ly0, Z - 0.18, Z, "plank", name="deck")
    b(wx0 + 0.3, wx1 - 0.3, s.end + 0.1, ly0, Z - 0.45, Z - 0.18, "plankdk", name="deckbeam")
    ln = ly0 - s.end
    n = max(1, round(ln / 1.5))
    ge = Z + 2.35
    for x in (wx0 + 0.1, wx1 - 0.1):
        b(x - 0.12, x + 0.12, s.end, ly0, Z - 0.45, Z - 0.20, "ironwork", name="chord")
        b(x - 0.12, x + 0.12, s.end, ly0, Z + 1.10, Z + 1.32, "ironwork", name="chord")
        for i in range(n + 1):
            y = s.end + 0.1 + (ln - 0.1) * i / n
            b(x - 0.1, x + 0.1, y - 0.1, y + 0.1, Z - 0.3, ge, "ironwork", name="walkpost")
        for i in range(n):
            q0, q1 = s.end + 0.1 + (ln - 0.1) * i / n, s.end + 0.1 + (ln - 0.1) * (i + 1) / n
            s.cross((x, q0, Z - 0.25), (x, q1, Z - 0.25), (x, q0, Z + 1.15), (x, q1, Z + 1.15), 0.14, "ironlt")
    half = (wx1 - wx0) / 2 + L.ROOF_OUT - 0.02
    gable(s, s.end, ly0 + 0.2, xc, half, ge, ge + 1.15)
    for sg in (-1, 1):
        q = sorted((xc + sg * (half - 0.12), xc + sg * (half + 0.02)))
        s.company(b(*q, s.end, ly0 - 0.3, ge - 0.16, ge + 0.12, "under", name="eaveband"))
    s.ext("y", [(xc - half + 0.2, ge), (xc + half - 0.2, ge), (xc, ge + 1.0)], s.end + 0.03, s.end + 0.15, "cream", "walkgable")
    # ---- 上り口の門（鉄の柱と案内板）と足元 ----
    gx = L.FOOT_X - 0.2
    for y in (y0, y1):
        b(gx - 0.1, gx + 0.1, y - 0.1, y + 0.1, 1.9, 4.1, "ironwork", name="gatepost")
    s.face_sign("-x", gx - 0.02, y0 - 0.1, y1 + 0.1, 3.3, 4.6, 0.14)
    s.face_sign("+x", gx + 0.02, y0 - 0.1, y1 + 0.1, 3.3, 4.6, 0.14)
    for i, (x, c, h) in enumerate(((-3.2, "crate", 1.0), (-1.9, "crate2", 0.85), (-2.7, "crate", 0.0))):
        if h:
            b(x - 0.55, x + 0.55, -7.8 - 0.5, -7.8 + 0.5, 0.05, 0.05 + h, c, name="crate")
            b(x - 0.6, x + 0.6, -7.8 - 0.55, -7.8 + 0.55, 0.05 + h * 0.4, 0.05 + h * 0.58, "batten", name="batten")
            s.snowcap(x - 0.6, x + 0.6, -7.8 - 0.55, -7.8 + 0.55, 0.05 + h, 0.16, 0.05)
    for lx, ly in () if s.icon else lamps:                    # ガス灯の形の街灯。頭と足元の舗装が夜に灯る
        S.H.glow_point(lx, ly, S.PL.D.PAVE_Z, parent=P)
        b(lx - 0.24, lx + 0.24, ly - 0.24, ly + 0.24, 0.0, 0.5, "ironwork", name="lampfoot")
        S.cyl("lamppost", lx, ly, 1.9, 0.12, 3.6, "z", s.m["ironwork"], verts=12, parent=P)
        b(lx - 0.27, lx + 0.27, ly - 0.27, ly + 0.27, 3.6, 4.2, s.lit("lampglass", "lamp_head"), name="lampglass")
        b(lx - 0.36, lx + 0.36, ly - 0.36, ly + 0.36, 4.2, 4.36, "ironwork", name="lampcap")
        s.snowcap(lx - 0.36, lx + 0.36, ly - 0.36, ly + 0.36, 4.36, 0.12, 0.02)
    if not s.icon:
        s.bed(*beds[0], trees=((-3.4, 3.1, 5.2, 1.85, 45),), seed=5)
        s.bed(*beds[1], trees=((8.0, -1.2, 4.2, 1.4, 12),), seed=8)
        S.PL.bench(s, -2.0, 6.3, -1)
        S.PL.bench(s, 3.6, 3.1, -1)
    return s.done()
