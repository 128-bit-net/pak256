"""家具店（pak256_furniture_store）の Blender モデル（#887。#868 の案から選ばれた案 B）。MIT License。

夏（変種 summer）と雪（winter）。2x2 タイル（52.8m 四方）の敷地を 1 枚で描き、tools/blender/cells.py でタイルごとのセルに切る。
tools/blender/run.py が読む形（CELL・ORIGIN_Y・VARIANTS・TILES・build）。描くのは同じフォルダの render_furniture_store.py。
会社の色は無い。夜の灯り（tools/lights.py。#975）は、1 階の店の窓と入口の全部、2 階の一部（LIT_UPPER）、看板の印。座標は敷地の北の角が原点（x = 画面の右下、y = 画面の左下、z = 上。m）。
看板は文字を使わず、家具の形の印（parts_furniture.ICONS）だけで描く。

2 階建ての店の正面が、部屋ごとに家具を並べた 8 つの陳列窓。奥の波板の倉庫が右へ張り出し、手前の面が荷さばき場（荷台・箱車）。広場に大きな椅子の飾り。
雪の変種は、形と場所を変えずに、上を向く面へ雪を足す（Kit の cap・disc・sheet は、夏には何も置かない）。
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import parts_furniture as F  # noqa: E402
from parts_furniture import S, Z0, Kit, bmat, lit, site  # noqa: E402
from parts import light_inside  # noqa: E402
from parts_industrial import gable, plate, roof_sheet, wall_sheet  # noqa: E402
from parts_town_a import ventilator  # noqa: E402

from parts_industry import split_layout, turn_site, turned_variants  # noqa: E402

CELL = 512
ORIGIN_Y = 256
# 動き（#1018）: 季節だけの名前がコマ 0、_p1〜_p3 がコマ 1〜3、_base は動く部品（屋上の空調の羽根）の無い絵
VARIANTS = turned_variants(("summer", "summer_base", "summer_p1", "summer_p2", "summer_p3",
            "winter", "winter_base", "winter_p1", "winter_p2", "winter_p3"))   # 配置 1〜3 は末尾に _1〜_3
PHASES = 4
FAN_W = 0.18            # 空調の羽根（中心を通る 1 本の板）の幅
TILES = (S / 2, S / 2, 2, 2)   # run.py がタイル番号の絵も描く（tools/blender/cells.py）
MARK = Z0 + 0.025   # 白線の上面
LIT_LOWER = "warm_dim"                  # 1 階の店の窓は全部。濃い灯り（warm）にすると、窓が一色になって中の家具が読めなかった
LIT_UPPER = {1: "floor", 4: "floor"}   # 2 階で点く陳列窓（左からの番号）。1 階より弱く
X_DOOR = (19.0, 27.0)   # 入口のひさしの下（冬に雪の無い所）


def build(variant):
    variant, layout = split_layout(variant)
    season, _, part = variant.partition("_")
    phase = None if part == "base" else int(part[1:] or 0)
    P = site("furniture_store", S / 2, S / 2)
    m = F.common_mats(P)
    materials(P, m)
    if season == "winter":
        F.winter(P, m, ("yard", "asphalt", "paving"), (("unit", 0.95), ("van", 0.95), *((f"car{i}", 0.96) for i in range(6)), ("carglass", 0.55)))
    draw(P, m, phase)
    if layout:
        back(P, m)
    turn_site(P, layout)
    return P


def bmatk(m, P, key, color, **kw):
    m[key] = bmat("fs_" + key, color, P, **kw)


def parapet(k, x0, x1, y0, y1, z0, z1, wall, cap="coping", t=0.45, out=0.14):
    """屋上の縁 4 枚と笠木"""
    zc = z1 - 0.16
    for a0, a1, b0, b1 in ((x0, x1, y0, y0 + t), (x0, x1, y1 - t, y1), (x0, x0 + t, y0 + t, y1 - t), (x1 - t, x1, y0 + t, y1 - t)):
        k.box(wall, a0, a1, b0, b1, z0, zc)
    k.box(cap, x0 - out, x1 + out, y0 - out, y0 + t, zc, z1)
    k.box(cap, x0 - out, x1 + out, y1 - t, y1 + out, zc, z1)
    k.box(cap, x0 - out, x0 + t, y0 + t, y1 - t, zc, z1)
    k.box(cap, x1 - t, x1 + out, y0 + t, y1 - t, zc, z1)
    k.cap(x0 - out, x1 + out, y0 - out, y0 + t, z1, 0.12)
    k.cap(x0 - out, x1 + out, y1 - t, y1 + out, z1, 0.12)
    k.cap(x0 - out, x0 + t, y0 + t - 0.1, y1 - t + 0.1, z1, 0.115)
    k.cap(x1 - t, x1 + out, y0 + t - 0.1, y1 - t + 0.1, z1, 0.115)


def hvac(k, x0, x1, y0, y1, z0, z1, fans, phase):
    """屋上の空調の機械（架台・箱・よろい戸・上の扇の口）。phase はコマの番号で、羽根だけを回す（None は羽根を作らない）。
    羽根は中心を通る 1 本の板なので、4 コマで半回転（180 度）して継ぎ目なく続く"""
    k.box("unit_d", x0 + 0.1, x1 - 0.1, y0 + 0.1, y1 - 0.1, z0 - 0.05, z0 + 0.22)
    k.box("unit", x0, x1, y0, y1, z0 + 0.22, z1 - 0.07)
    n = max(2, round((x1 - x0) / 1.6))
    for i in range(n):
        a = x0 + (x1 - x0) * (i + 0.5) / n
        k.wall("unit_d", "+y", y1, a - 0.55, a + 0.55, -0.05, 0.04, z0 + 0.4, z1 - 0.3)
    n = max(1, round((y1 - y0) / 1.8))
    for i in range(n):
        a = y0 + (y1 - y0) * (i + 0.5) / n
        k.wall("unit_d", "+x", x1, a - 0.6, a + 0.6, -0.05, 0.04, z0 + 0.4, z1 - 0.3)
    r = min(0.85, (y1 - y0) * 0.30, (x1 - x0) / fans / 2 - 0.2)
    for i in range(fans):
        a = x0 + (x1 - x0) * (i + 0.5) / fans
        k.rod("trim", a, (y0 + y1) / 2, z1 - 0.1, z1, r + 0.14, n=24)
        k.rod("dark", a, (y0 + y1) / 2, z1 - 0.1, z1 + 0.015, r, n=24)
        if phase is not None:
            t = math.pi * phase / PHASES
            dx, dy = r * math.cos(t), r * math.sin(t)
            c = (y0 + y1) / 2
            k.bar("unit", (a - dx, c - dy, z1 + 0.02), (a + dx, c + dy, z1 + 0.02), FAN_W, 0.04)


def dome(k, x, y, z, w=1.5, d=2.2):
    k.box("trim", x - w / 2, x + w / 2, y - d / 2, y + d / 2, z - 0.05, z + 0.26)
    k.frustum("sky", (x - w / 2 + 0.12, x + w / 2 - 0.12, y - d / 2 + 0.12, y + d / 2 - 0.12), z + 0.26, (x - w / 4, x + w / 4, y - d / 4, y + d / 4), z + 0.52)


def lit_window(k, side, p, a0, a1, d, z0, zm, z1, name, g=0.14):
    """ガラス（前面が壁から d。zm から上は明るいガラス）の内側だけを点ける。縁 g m は元のガラスのまま（光を窓枠に掛けない）"""
    for glass, lo, hi in (("glass_lo", z0 + g, zm), ("glass_hi", zm, z1 - g)):
        if hi > lo:
            k.wall(lit(k, glass, name), side, p, a0 + g, a1 - g, d - 0.01, d + 0.002, lo, hi)


def display(k, p, a0, a1, z0, z1, back, depth, panes, frame="frame", floor="wood_hi", rug=None, light=None):
    """+y の面の陳列窓: 奥の壁紙・床・枠・方立・薄いガラス。中の家具は呼ぶ側が置く（床の高さ z0 + 0.1）"""
    k.wall(back, "+y", p - depth, a0, a1, -0.05, 0.05, z0, z1)
    k.box(back, a0, a0 + 0.07, p - depth + 0.05, p - 0.31, z0 + 0.1, z1)      # 左の袖の壁も壁紙に（画面で見える側）
    k.box(floor, a0 + 0.001, a1, p - depth + 0.05, p - 0.02, z0, z0 + 0.1)
    if rug:
        k.box(rug, a0 + (a1 - a0) * 0.22, a1 - (a1 - a0) * 0.22, p - depth + 0.25, p - 0.25, z0 + 0.1, z0 + 0.13)
    # ガラスは窓ごとに別の物にする。灯りのマスクは面の材質を素の色で描き、奥の壁や家具はガラスに隠れるので、点けるのはガラスの板（縁は残す）
    g = Kit(k.P, k.m, "fs_window")
    g.wall("pane", "+y", p, a0, a1, -0.12, -0.09, z0 + 0.1, z1)
    before = set(k.P.children)
    g.flush()
    if light:
        light_inside(k.P, before, "+y", a0 + 0.12, a1 - 0.2, z0 + 0.25, z1 - 0.3, {k.m["pane"]: light})
    for i in range(1, panes):
        c = a0 + (a1 - a0) * i / panes
        k.wall(frame, "+y", p, c - 0.06, c + 0.06, -0.14, 0.03, z0 + 0.1, z1)
    f = 0.20
    k.wall(frame, "+y", p, a0 - f, a0, -0.3, 0.12, z0 - f, z1 + f)
    k.wall(frame, "+y", p, a1, a1 + f, -0.3, 0.12, z0 - f, z1 + f)
    k.wall(frame, "+y", p, a0, a1, -0.3, 0.12, z1, z1 + f)
    k.wall(frame, "+y", p, a0, a1, -0.3, 0.12, z0 - f, z0)


def room(k, kind, c, y, z, w):
    """陳列窓の中の 1 部屋（c は窓の中心、y は家具の並ぶ線、z は床）"""
    if kind == "living":
        F.sofa(k, c - 0.9, y, z, 0, 1.4, "fabric2", "fabric2_hi")
        lamp(k, c + 1.1, y - 0.1, z)
        F.drawers(k, c + 2.2, y, z, 0, 1.25, "wood", "wood_hi", w=1.0, h=0.8, n=2)
    elif kind == "living2":
        F.sofa(k, c + 0.9, y, z, 0, 1.4)
        lamp(k, c - 1.1, y - 0.1, z)
        F.wardrobe(k, c - 2.2, y - 0.1, z, 0, 1.15, w=1.1)
    elif kind == "dining":
        F.table(k, c, y, z, 0, 1.4, w=1.9)
        F.chair(k, c - 2.1, y, z, 1, 1.5, "wood", "fabric2")
        F.chair(k, c + 2.1, y, z, 3, 1.5, "wood", "fabric2")
    elif kind == "bed":
        F.bed(k, c - 0.8, y, z, 1, 1.2, "wood", "linen", "fabric", 1.1)
        F.wardrobe(k, c + 2.0, y - 0.1, z, 0, 1.2, w=1.2)
    elif kind == "storage":
        F.wardrobe(k, c - 2.1, y, z, 0, 1.2, "wood_hi", "wood")
        F.wardrobe(k, c - 0.4, y, z, 0, 1.2, "wood", "wood_hi")
        F.drawers(k, c + 1.3, y, z, 0, 1.3, "wood_hi", "wood")
        F.chair(k, c + 2.5, y + 0.1, z, 0, 1.4, "wood", "fabric2")
    elif kind == "study":
        F.table(k, c - 1.0, y, z, 0, 1.35, "wood", "wood_hi", 1.7)
        F.chair(k, c + 0.7, y, z, 3, 1.5, "wood_hi", "fabric2")
        F.wardrobe(k, c + 2.1, y - 0.1, z, 0, 1.15, "wood", "wood_hi", w=1.2)


def lamp(k, x, y, z):
    k.rod("steel", x, y, z, z + 0.08, 0.32, n=12)
    k.rod("steel", x, y, z + 0.08, z + 1.5, 0.06, n=8)
    k.rod("cream", x, y, z + 1.5, z + 2.1, 0.44, 0.26, n=16)


def stalls(k, x0, n, w, y0, y1, head=True):
    """駐車の枠の線（幅 0.24m。等倍で 1px 強）。冬は雪の下で見えない"""
    if "snow" in k.m:
        return
    for i in range(n + 1):
        k.box("line", x0 + i * w - 0.12, x0 + i * w + 0.12, y0 + 0.24, y1, Z0 - 0.05, MARK)
    if head:
        k.box("line", x0 - 0.12, x0 + n * w + 0.12, y0, y0 + 0.24, Z0 - 0.05, MARK)


def zebra(k, x0, x1, y0, y1, n):
    w = (x1 - x0) / (2 * n - 1)
    for i in range(n):
        k.box("line", x0 + 2 * i * w, x0 + (2 * i + 1) * w, y0, y1, Z0 - 0.05, MARK)


def arrow(k, x, y, d):
    """車の通り道の矢印（x の向き d = ±1）"""
    k.box("line", *sorted((x - d * 1.6, x + d * 0.4)), y - 0.17, y + 0.17, Z0 - 0.05, MARK)
    k.convex("line", [(x + d * 0.4, y - 0.62, z) if i == 0 else ((x + d * 1.7, y, z) if i == 1 else (x + d * 0.4, y + 0.62, z)) for z in (Z0 - 0.05, MARK) for i in range(3)],
             [(0, 1, 2), (3, 4, 5), (0, 1, 4, 3), (1, 2, 5, 4), (2, 0, 3, 5)])


def planter(k, P, m, x0, x1, y0, y1, seed, trees=(), h=0.95):
    k.box("coping", x0, x1, y0, y1, 0.1, Z0 + 0.2)
    k.box("soil", x0 + 0.22, x1 - 0.22, y0 + 0.22, y1 - 0.22, 0.1, Z0 + 0.26)
    F.hedge(P, m, x0 + 0.3, x1 - 0.3, y0 + 0.3, y1 - 0.3, h, seed)
    for i, (x, y, th, r) in enumerate(trees):
        F.tree(k, P, m, x, y, th, r, seed + i)


# ---------- 裏の面の部品（配置 1〜3 だけ。古い家具店 furniture_store_b.py も使う） ----------
def out_at(side, p, a, d, z):
    """壁の面 side（位置 p）に沿った a、壁から外への深さ d、高さ z の点"""
    q = p + (d if side[0] == "+" else -d)
    return (a, q, z) if side[1] == "y" else (q, a, z)


def out_cap(k, side, p, a0, a1, d0, d1, z, t=0.13, e=0.02):
    """壁から外へ出た物の上の雪"""
    (xa, ya, _), (xb, yb, _) = out_at(side, p, a0, d0, z), out_at(side, p, a1, d1, z)
    k.cap(*sorted((xa, xb)), *sorted((ya, yb)), z, t, e)


def back_stair(k, side, p, top0, top1, foot, zt, deck, rail, d0=0.12, d1=1.35):
    """外階段: 踊り場（top0〜top1、高さ zt）から、壁に沿って foot まで下りる"""
    a = top0 if foot < top0 else top1
    n = max(4, round((zt - Z0) / 0.36))
    for i in range(n):
        q0, q1 = a + (foot - a) * i / n, a + (foot - a) * (i + 1) / n
        z = zt - (zt - Z0) * (i + 1) / (n + 1)
        k.wall(deck, side, p, *sorted((q0, q1)), d0, d1, z - 0.13, z)
        out_cap(k, side, p, *sorted((q0, q1)), d0, d1, z, 0.08, 0.0)
    k.wall(deck, side, p, top0, top1, 0.0, d1 + 0.05, zt - 0.18, zt)
    out_cap(k, side, p, top0, top1, 0.02, d1 + 0.05, zt, 0.1)
    for d in (d0 + 0.02, d1):
        k.bar(rail, out_at(side, p, a, d, zt - 0.16), out_at(side, p, foot, d, Z0 + 0.05), 0.12, 0.30)
    far = top1 if a == top0 else top0
    pts = [(far, 0.1), (far, d1), (a, d1)]
    for (a0, e0), (a1, e1) in zip(pts, pts[1:]):
        k.bar(rail, out_at(side, p, a0, e0, zt + 1.0), out_at(side, p, a1, e1, zt + 1.0), 0.12)
    k.bar(rail, out_at(side, p, a, d1, zt + 1.0), out_at(side, p, foot, d1, Z0 + 1.05), 0.12)
    for i in range(4):
        t = i / 3
        q, z = a + (foot - a) * t, zt + (Z0 - zt) * t
        k.bar(rail, out_at(side, p, q, d1, z), out_at(side, p, q, d1, z + 1.0), 0.11)
    for q in (top0 + 0.08, top1 - 0.08):
        k.bar(rail, out_at(side, p, q, d1 - 0.05, Z0), out_at(side, p, q, d1 - 0.05, zt - 0.1), 0.16)
    k.bar(rail, out_at(side, p, far, d1, zt), out_at(side, p, far, d1, zt + 1.0), 0.11)


def crate_back(k, x, y, w, d, h, z=Z0, frame="crate_hi"):
    """木枠の荷 F.crate（引数は同じ）の、裏の 2 面（-x・-y）の枠"""
    t, e = 0.2, 0.05
    for a0, a1, side, p in ((x - w / 2, x + w / 2, "-y", y - d / 2), (y - d / 2, y + d / 2, "-x", x - w / 2)):
        k.wall(frame, side, p, a0, a1, 0, e, z + 0.12, z + 0.12 + t)
        k.wall(frame, side, p, a0, a1, 0, e, z + h - t, z + h)
        for a in (a0, a1 - t) if a1 - a0 < 2 else (a0, (a0 + a1 - t) / 2, a1 - t):
            k.wall(frame, side, p, a, a + t, 0, e - 0.01, z + 0.12 + t, z + h - t)


def crate4(k, *a, **kw):
    F.crate(k, *a, **kw)
    crate_back(k, *a)


def back_window(k, side, p, a, z, w, h, nx, ny, light=None, frame="frame", sill="frame"):
    """裏の壁の窓。light があれば、桟ごと点ける"""
    F.window(k, side, p, a, z, w, h, nx, ny, frame, sill=sill)
    if light:
        a0, a1, zm = a - w / 2 + 0.16, a + w / 2 - 0.16, z + h * 0.6
        k.wall(lit(k, "glass_lo", light), side, p, a0, a1, 0, 0.022, z + 0.16, zm)
        k.wall(lit(k, "glass_hi", light), side, p, a0, a1, 0, 0.022, zm, z + h - 0.16)
        for i in range(1, nx):
            c = a - w / 2 + i * w / nx
            k.wall(lit(k, frame, "floor"), side, p, c - 0.056, c + 0.056, 0.04, 0.075, z + 0.16, z + h - 0.16)


def glass_doors(k, side, p, a, w, h, n, z=Z0):
    """ガラス戸 n 枚と上の明かり取り（夜は入口の灯り）"""
    k.wall("frame", side, p, a - w / 2 - 0.16, a + w / 2 + 0.16, 0, 0.12, z, z + h + 0.16)
    for i in range(n):
        c0, c1 = a - w / 2 + w * i / n + 0.05, a - w / 2 + w * (i + 1) / n - 0.05
        for glass, z0, z1 in (("glass_lo", z + 0.2, z + h * 0.72), ("glass_hi", z + h * 0.72 + 0.14, z + h)):
            k.wall(glass, side, p, c0, c1, 0, 0.15, z0, z1)
            k.wall(lit(k, glass, "entrance"), side, p, c0 + 0.12, c1 - 0.12, 0, 0.165, z0 + 0.12, z1 - 0.1)


def canopy(k, side, p, a0, a1, out, z, edge="frame", top="band"):
    k.wall(edge, side, p, a0, a1, 0, out, z, z + 0.26)
    k.wall(top, side, p, a0 + 0.14, a1 - 0.14, 0, out - 0.14, z + 0.26, z + 0.31)
    out_cap(k, side, p, a0, a1, 0.02, out, z + 0.31, 0.13)


def sign(k, side, p, a0, a1, z0, z1, icons):
    """家具の印の看板（右の壁と同じ作り）"""
    k.wall("band", side, p, a0, a1, 0, 0.2, z0, z1)
    for q0, q1 in ((z0 - 0.16, z0), (z1, z1 + 0.16)):
        k.wall("frame", side, p, a0 - 0.16, a1 + 0.16, 0, 0.28, q0, q1)
    out_cap(k, side, p, a0 - 0.16, a1 + 0.16, 0.02, 0.29, z1 + 0.16, 0.11, 0.0)
    q = p + (0.2 if side[0] == "+" else -0.2)
    for name, c, w in icons:
        F.icon(k, lit(k, "cream", "white"), name, side, q, c, z0 + 0.36, w, z1 - z0 - 0.72, 0, 0.09)


def bin_(k, x, y, w=1.3, d=0.9, h=1.15, mt="door"):
    """ふた付きのごみ箱"""
    k.box("dark", x - w / 2 + 0.1, x + w / 2 - 0.1, y - d / 2 + 0.1, y + d / 2 - 0.1, Z0, Z0 + 0.15)
    k.box(mt, x - w / 2, x + w / 2, y - d / 2, y + d / 2, Z0 + 0.15, Z0 + h)
    k.box("unit_d", x - w / 2 - 0.06, x + w / 2 + 0.06, y - d / 2 - 0.06, y + d / 2 + 0.06, Z0 + h, Z0 + h + 0.12)
    k.cap(x - w / 2, x + w / 2, y - d / 2, y + d / 2, Z0 + h + 0.12, 0.13)


def condenser(k, side, p, a, z, w=1.7, h=1.35):
    """壁の際の室外機（丸い吹き出し口）"""
    k.wall("unit", side, p, a - w / 2, a + w / 2, 0.2, 1.0, z + 0.12, z + h)
    k.wall("unit_d", side, p, a - w / 2 + 0.1, a + w / 2 - 0.1, 0.25, 0.95, z, z + 0.13)
    ring = [(a + 0.5 * math.cos(math.pi * i / 8), z + 0.12 + (h - 0.12) / 2 + 0.5 * math.sin(math.pi * i / 8)) for i in range(16)]
    k.prism("dark", side, p, ring, 0.9, 1.03)
    k.wall("unit", side, p, a - 0.5, a + 0.5, 0.9, 1.05, z + h / 2 + 0.01, z + h / 2 + 0.11)
    out_cap(k, side, p, a - w / 2, a + w / 2, 0.2, 1.0, z + h, 0.13)


def bay_window(k, p, a0, a1, z0, z1, out):
    """左の壁（-x の面）から張り出した陳列窓。中に長椅子・明かり・引き出し"""
    k.wall("wall_lo", "-x", p, a0 - 0.2, a1 + 0.2, 0, out + 0.05, Z0, z0 - 0.1)
    k.wall("wood_hi", "-x", p, a0, a1, 0, out - 0.02, z0 - 0.1, z0)
    k.wall("paper2", "-x", p, a0, a1, 0, 0.06, z0, z1)
    g = Kit(k.P, k.m, "fs_bay")
    g.wall("pane", "-x", p, a0, a1, out - 0.06, out - 0.02, z0, z1)
    before = set(k.P.children)
    g.flush()
    light_inside(k.P, before, "-x", a0 + 0.15, a1 - 0.15, z0 + 0.15, z1 - 0.2, {k.m["pane"]: LIT_LOWER})
    for a in (a0 - 0.2, a1):
        k.wall("frame", "-x", p, a, a + 0.2, out - 0.14, out + 0.08, z0 - 0.1, z1)
        k.wall("frame", "-x", p, a, a + 0.2, 0, 0.16, z0 - 0.1, z1)
    for i in (1, 2):
        c = a0 + (a1 - a0) * i / 3
        k.wall("frame", "-x", p, c - 0.06, c + 0.06, out - 0.1, out + 0.04, z0, z1)
    k.wall("frame", "-x", p, a0 - 0.2, a1 + 0.2, out - 0.14, out + 0.1, z0 - 0.2, z0)
    k.wall("frame", "-x", p, a0 - 0.28, a1 + 0.28, 0, out + 0.14, z1, z1 + 0.24)
    k.wall("band", "-x", p, a0 - 0.14, a1 + 0.14, 0, out, z1 + 0.24, z1 + 0.29)
    out_cap(k, "-x", p, a0 - 0.26, a1 + 0.26, 0.02, out + 0.13, z1 + 0.29, 0.14)
    c = (a0 + a1) / 2
    F.sofa(k, p - 0.62, c - 0.7, z0, 3, 1.15, "fabric2", "fabric2_hi")
    lamp(k, p - 0.62, c + 1.05, z0)
    F.drawers(k, p - 0.5, c + 2.0, z0, 3, 1.15, w=0.9)


def back(P, m):
    """配置 1〜3 で見える裏の面: 店の左の壁（-x）と、倉庫の左の妻（-x）・裏の壁（-y）"""
    k = Kit(P, m, "fsb")
    # 店の左の壁: 張り出した陳列窓・脇の入口・看板・2 階の非常口と外階段
    X, WY, WX = 5.0, 3.6, 5.0
    k.box("paving", 1.4, X, 19.9, 31.0, 0.1, Z0 + 0.12)
    k.box("coping", 1.4, X, 19.65, 19.9, 0.1, Z0 + 0.13)
    k.wall("wall_lo", "-x", X, 16.5, 31.0, 0, 0.1, Z0, 0.95)
    bay_window(k, X, 24.7, 30.3, 0.85, 3.7, 1.35)
    glass_doors(k, "-x", X, 22.2, 2.7, 2.7, 2, Z0 + 0.12)
    canopy(k, "-x", X, 20.4, 24.0, 1.7, 3.45)
    sign(k, "-x", X, 21.0, 30.3, 5.25, 7.95, (("lamp", 29.0, 1.5), ("sofa", 25.8, 3.5), ("wardrobe", 22.4, 1.7)))
    back_stair(k, "-x", X, 17.0, 19.7, 10.4, 4.6, "trim", "steel")
    F.plank_door(k, "-x", X, 18.3, 4.6, 1.5, 2.2, "door", "frame")
    canopy(k, "-x", X, 17.2, 19.4, 1.0, 7.1, "trim", "trim")
    k.rod("trim", X - 0.2, 16.85, Z0, 8.3, 0.13, n=10)
    for y in (17.8, 19.0):                                            # 踊り場の下のごみ箱
        bin_(k, X - 0.75, y, 0.9, 1.0)
    F.hedge(P, m, 1.6, 2.5, 26.2, 30.6, 0.75, 21)
    # 倉庫の左の妻: 巻き上げ戸・高窓・よろい戸
    k.wall("concrete", "-x", WX, WY - 0.12, 16.5, 0, 0.12, Z0, 1.0)
    wall_sheet("whb_x", P, "-x", WX, WY, 16.5, 1.0, 6.6, 0.01, 0.8, 0.08, m["clad"])
    k.wall("trim", "-x", WX, WY - 0.12, WY + 0.2, 0, 0.16, 1.0, 6.5)
    F.shutter(k, "-x", WX - 0.13, 7.0, Z0, 3.6, 3.3)
    canopy(k, "-x", WX, 4.9, 9.1, 1.7, 4.2, "trim", "trim")
    back_window(k, "-x", WX - 0.09, 13.4, 4.25, 3.4, 1.3, 4, 1, "warm_dim", sill="trim")
    back_window(k, "-x", WX - 0.09, 7.0, 5.0, 3.4, 0.9, 4, 1, sill="trim")
    crate4(k, 3.9, 11.6, 1.5, 1.7, 1.2)
    crate4(k, 1.5, 4.4, 1.8, 1.8, 1.5)
    # 倉庫の裏の壁: 荷の戸口 2 つ・直売の入口と看板・高窓・室外機・縦どい
    wall_sheet("whb_y", P, "-y", WY, 5.0, 51.0, 1.0, 6.5, 0.01, 0.8, 0.08, m["clad"])
    k.box("trim", 4.7, 51.3, WY - 0.56, WY - 0.38, 6.2, 6.5)
    for x in (5.15, 13.0, 23.2, 36.0, 50.85):
        k.box("trim", x - 0.17, x + 0.17, WY - 0.17, WY, 1.0, 6.45)
    for x in (13.0, 23.2, 36.0):
        k.rod("coping", x, WY - 0.3, Z0, 6.3, 0.12, n=10)
    p = WY - 0.09
    F.plank_door(k, "-y", p - 0.03, 6.9, Z0, 1.5, 2.4, "door", "frame", "glass_hi")
    canopy(k, "-y", WY, 5.8, 8.0, 1.2, 3.05, "trim", "trim")
    back_window(k, "-y", p, 10.6, 1.7, 2.8, 1.7, 3, 1, "warm_dim")
    back_window(k, "-y", p, 8.9, 4.5, 5.6, 1.1, 6, 1)
    for c in (15.7, 20.5):
        F.shutter(k, "-y", WY - 0.13, c, Z0, 3.6, 3.3)
        for q in (-2.05, 2.05):
            k.box("line", c + q - 0.16, c + q + 0.16, 2.9, 3.22, Z0, Z0 + 1.0)
    canopy(k, "-y", WY, 13.3, 22.9, 1.9, 4.3)
    back_window(k, "-y", p, 18.1, 5.05, 7.0, 0.85, 7, 1, "warm_dim", sill=None)
    glass_doors(k, "-y", WY - 0.12, 29.6, 3.2, 2.7, 3)
    for c, w in ((26.0, 2.9), (33.2, 2.9)):
        back_window(k, "-y", WY - 0.12, c, 1.05, w, 1.95, 3, 1, LIT_LOWER)
    canopy(k, "-y", WY, 24.0, 35.2, 1.5, 3.3)
    sign(k, "-y", WY - 0.1, 24.4, 34.8, 4.05, 6.05, (("chair", 25.9, 1.3), ("table", 28.5, 2.2), ("bed", 31.4, 2.4), ("lamp", 33.8, 1.1)))
    k.box("paving", 23.9, 35.3, 1.0, WY - 0.1, 0.1, Z0 + 0.06)
    for x in (24.7, 34.5):
        k.box("coping", x - 0.6, x + 0.6, 1.3, 2.1, Z0, Z0 + 0.6)
        k.box("soil", x - 0.48, x + 0.48, 1.42, 1.98, Z0, Z0 + 0.63)
        F.foliage(P, m["leaf1"], x, 1.7, Z0 + 0.95, 0.55, 31 + int(x))
    for c in (39.4, 47.4):
        back_window(k, "-y", p, c, 3.7, 4.6, 1.4, 5, 1, "warm_dim" if c < 40 else None)
    for a in (38.2, 40.4):
        condenser(k, "-y", WY, a, Z0)
    k.box("trim", 42.6, 43.8, WY - 0.75, WY - 0.05, 1.5, 6.1)                 # 換気の縦のダクト
    k.box("unit_d", 42.8, 43.6, WY - 0.79, WY - 0.7, 1.8, 3.0)
    k.box("unit", 42.35, 44.05, WY - 1.0, WY - 0.05, Z0, 1.5)
    bin_(k, 12.0, 2.6)
    F.plank_door(k, "-y", p - 0.03, 46.0, Z0, 1.5, 2.4, "door", "frame", "glass_hi")
    crate4(k, 48.6, 2.3, 1.9, 1.7, 1.6)
    crate4(k, 50.4, 2.2, 1.2, 1.3, 1.1)
    # 車と荷の裏の側・屋上の階段室
    for x, y, d in ((48.6, 23.1, 1), (47.2, 39.5, -1)):
        F.icon(k, "van", "chair", "-x", x - 1.1, y - d * 1.0, Z0 + 1.2, 1.35, 1.35, 0.0, 0.04)
    for a in ((43.4, 22.6, 2.2, 2.0, 1.9), (43.2, 25.4, 1.8, 1.8, 1.3), (50.4, 18.6, 1.4, 1.4, 1.3, 1.25)):
        crate_back(k, *a)
    k.wall("unit_d", "-y", 18.4, 36.3, 37.7, 0, 0.05, 8.75, 9.75)
    k.flush()


# ---------- 組み立て ----------
def materials(P, m):
    m["pane"] = F.pane_mat()
    bmatk(m, P, "line", (0.60, 0.59, 0.55), rough=0.9, spec=0.12, noise=(2.5, 0.10))
    bmatk(m, P, "unit", (0.44, 0.455, 0.45), rough=0.55, spec=0.3, noise=(1.5, 0.05))
    bmatk(m, P, "unit_d", (0.23, 0.245, 0.25), rough=0.6, spec=0.3)
    m["asphalt"] = F.ground("fs_asphalt", (0.118, 0.118, 0.122), P, blobs=[
        (26, 37.5, 27, 3.4, 0.55), (49, 24, 3.4, 26, 0.5), (12, 44, 3, 3, 0.4), (30, 44, 3, 3, 0.4)], dirt=(0.178, 0.172, 0.162), noise_=(2.8, 0.10), big=0.08)
    m["paving"] = F.ground("fs_paving", (0.400, 0.365, 0.310), P, panel=(1.3, 1.3), var=0.07, joint=0.78)
    m["rooftop"] = F.ground("fs_rooftop", (0.235, 0.232, 0.222), P, panel=(20.0, 2.6), var=0.045, joint=0.80, blobs=[
        (14, 22, 7, 5, 0.35), (34, 12, 9, 5, 0.35), (36, 25, 6, 3, 0.3)], dirt=(0.15, 0.147, 0.14))
    bmatk(m, P, "wall", (0.255, 0.155, 0.105), rough=0.85, spec=0.18, noise=(1.6, 0.08), noise2=(0.4, 0.06, 0.35, 0.65), bump=(60, 0.2), streak=(1.2, 0.08, True))
    bmatk(m, P, "wall_lo", (0.165, 0.150, 0.140), rough=0.85, spec=0.18, noise=(1.8, 0.06))
    bmatk(m, P, "frame", (0.70, 0.655, 0.555), rough=0.6, spec=0.3, noise=(1.5, 0.03))
    bmatk(m, P, "band", (0.052, 0.150, 0.148), rough=0.5, spec=0.35, noise=(1.0, 0.05))
    bmatk(m, P, "clad", (0.47, 0.455, 0.40), rough=0.62, spec=0.28, noise=(1.2, 0.05), noise2=(0.3, 0.05, 0.35, 0.65))
    bmatk(m, P, "whroof", (0.300, 0.325, 0.325), rough=0.58, spec=0.32, noise=(0.9, 0.07), noise2=(0.2, 0.05, 0.35, 0.65))
    bmatk(m, P, "van", (0.052, 0.150, 0.148), rough=0.4, spec=0.45)
    bmatk(m, P, "vanbox", (0.66, 0.63, 0.55), rough=0.5, spec=0.35, noise=(1.0, 0.03))
    for i, c in enumerate(((0.80, 0.68, 0.44), (0.46, 0.62, 0.52), (0.78, 0.50, 0.32), (0.46, 0.56, 0.66), (0.84, 0.77, 0.64))):
        bmatk(m, P, f"paper{i}", c, rough=0.9, spec=0.1)
        F.lit_paper(m[f"paper{i}"])
    m["dock"] = m["coping"].copy()      # 荷台の上面（冬に雪を混ぜないので、名前を分ける）
    m["yard"] = F.ground("fs_yard", (0.330, 0.320, 0.298), P, panel=(3.8, 3.8), var=0.06, joint=0.76, blobs=[(47, 26, 5, 4, 0.55), (47, 17, 5, 4, 0.55)])
    m["lane"], m["porch"] = m["asphalt"], m["paving"]      # 冬も雪の無い所: 除雪した車の通り道と、入口のひさしの下


def draw(P, m, phase):
    k = Kit(P, m, "fs")
    k.box("asphalt", 0, S, 0, S, 0, Z0)
    if "snow" in m:
        k.box("lane", 15.66, S - 0.001, 36.66, 41.0, 0.1, Z0 + 0.01)
        k.box("porch", X_DOOR[0], X_DOOR[1], 31.05, 33.9, 0.1, Z0 + 0.14)
    X0, X1, Y0, Y1, DEP, U = 5.0, 41.0, 16.5, 31.0, 1.8, 7.2
    FL = ((0.70, 3.95), (4.95, 7.85))                                          # 1 階・2 階の陳列窓の下と上
    k.box("wall", X0, X1, Y0, Y1 - DEP, Z0, 8.35)
    k.box("wall_lo", X0, X1, Y1 - DEP, Y1, Z0, FL[0][0] - 0.2)
    k.box("wall", X0, X1, Y1 - DEP, Y1, FL[0][1] + 0.2, FL[1][0] - 0.2)
    k.box("wall", X0, X1, Y1 - DEP, Y1, FL[1][1] + 0.2, 8.35)
    parapet(k, X0, X1, Y0, Y1, 8.35, 9.0, "wall", "frame")
    k.box("rooftop", X0 + 0.45, X1 - 0.45, Y0 + 0.45, Y1 - 0.45, 8.35, 8.42)
    k.cap(X0 + 0.42, X1 - 0.42, Y0 + 0.42, Y1 - 0.42, 8.42, 0.12, 0.0)
    rooms = (("living", "dining", None, "bed", "storage"), ("bed", "study", None, "living2", "dining"))
    papers = ((0, 1, None, 3, 2), (2, 3, None, 0, 1))
    for fi, (z0, z1) in enumerate(FL):
        for u in range(5):
            a, b = X0 + U * u + 0.55, X0 + U * (u + 1) - 0.55
            if u == 2:
                continue
            display(k, Y1, a, b, z0, z1, f"paper{papers[fi][u]}", DEP, 3, rug="linen" if (fi + u) % 2 == 0 else None,
                    light=LIT_UPPER.get(u) if fi else LIT_LOWER)
            room(k, rooms[fi][u], (a + b) / 2, Y1 - 1.0, z0 + 0.1, b - a)
        for u in range(6):                                                    # 窓の間の壁
            a = X0 + U * u
            k.box("wall" if fi else "wall_lo", max(X0, a - 0.53), min(X1, a + 0.53), Y1 - DEP, Y1, z0 - 0.2, z1 + 0.2)   # 窓の枠の内側の面とそろえない（ガラス越しに黒い筋が出た）
    for u in range(1, 5):                                                      # 縦の付け柱（2 階分）
        a = X0 + U * u
        k.wall("wall", "+y", Y1, a - 0.2, a + 0.2, -0.02, 0.24, Z0, 8.3)
    # 入口: 2 階分のガラスと、丸い看板・ひさし
    a, b = X0 + 2 * U + 0.55, X0 + 3 * U - 0.55
    k.box("wall_lo", a, b, Y1 - DEP, Y1 - 0.5, Z0, 8.05)
    k.wall("frame", "+y", Y1 - 0.5, a + 0.1, b - 0.1, 0, 0.14, Z0, 7.95)
    for i in range(4):
        c0 = a + 0.28 + (b - a - 0.56) * i / 4
        c1 = c0 + (b - a - 0.56) / 4 - 0.14
        k.wall("glass_lo", "+y", Y1 - 0.5, c0, c1, 0, 0.17, 0.45, 2.75)
        k.wall("glass_hi", "+y", Y1 - 0.5, c0, c1, 0, 0.17, 2.95, 3.85)
        k.wall("glass_lo", "+y", Y1 - 0.5, c0, c1, 0, 0.17, 4.95, 6.3)
        k.wall("glass_hi", "+y", Y1 - 0.5, c0, c1, 0, 0.17, 6.45, 7.8)
        lit_window(k, "+y", Y1 - 0.5, c0, c1, 0.17, 0.45, 2.75, 2.75, "entrance")
        lit_window(k, "+y", Y1 - 0.5, c0, c1, 0.17, 2.95, 2.95, 3.85, "entrance")
    k.box("frame", a - 0.9, b + 0.9, Y1 + 0.25, Y1 + 3.0, 4.10, 4.42)
    k.box("band", a - 0.7, b + 0.7, Y1 + 0.25, Y1 + 2.8, 4.42, 4.48)
    k.cap(a - 0.88, b + 0.88, Y1 + 0.26, Y1 + 2.98, 4.47, 0.15, 0.03)
    for x in (a - 0.5, b + 0.5):
        k.rod("steel", x, Y1 + 2.6, Z0, 4.10, 0.14, n=12)
    # ひさしの上に立つ家具の印（板を抜いた形の看板）
    k.box("band", a - 0.35, b + 0.35, Y1 + 2.1, Y1 + 2.45, 4.48, 7.05)
    k.box("frame", a - 0.5, b + 0.5, Y1 + 2.05, Y1 + 2.5, 7.05, 7.2)
    k.cap(a - 0.5, b + 0.5, Y1 + 2.05, Y1 + 2.5, 7.2, 0.14, 0.02)
    F.icon(k, lit(k, "cream", "white"), "sofa", "+y", Y1 + 2.45, (a + b) / 2, 4.78, 4.2, 2.0, 0, 0.1)
    # 右の壁: 看板・横長の窓
    k.wall("band", "+x", X1, 17.4, 30.2, 0, 0.2, 5.25, 7.95)
    for z0, z1 in ((5.09, 5.25), (7.95, 8.11)):
        k.wall("frame", "+x", X1, 17.24, 30.36, 0, 0.28, z0, z1)
    k.cap(X1 + 0.02, X1 + 0.29, 17.24, 30.36, 8.11, 0.11, 0.0)
    for name, c, w in (("chair", 28.6, 1.8), ("table", 25.4, 3.0), ("bed", 20.6, 4.2)):
        F.icon(k, lit(k, "cream", "white"), name, "+x", X1 + 0.2, c, 5.62, w, 1.95, 0, 0.09)
    k.wall("wall_lo", "+x", X1, Y0, Y1, 0, 0.1, Z0, 0.95)
    for c in (23.2, 27.6):
        F.window(k, "+x", X1, c, 1.6, 3.2, 2.2, 4, 1, "frame", sill="frame")
        lit_window(k, "+x", X1, c - 1.6, c + 1.6, 0.012, 1.6, 1.6 + 2.2 * 0.6, 3.8, LIT_LOWER)
    # 屋上
    RT = 8.42
    hvac(k, 11.0, 19.0, 18.6, 23.6, RT, 10.35, 3, phase)
    hvac(k, 23.6, 26.8, 19.4, 21.9, RT, 9.75, 2, phase)
    k.box("unit", 19.0, 23.6, 20.2, 21.0, RT + 0.25, RT + 0.8)
    for x in (20.0, 22.6):
        k.box("unit_d", x - 0.12, x + 0.12, 20.3, 20.9, RT - 0.02, RT + 0.26)
    for x in (9.5, 16.0, 22.5, 29.0, 35.5):
        dome(k, x, 27.0, RT, 2.2, 2.2)
    k.box("wall_lo", 35.6, 38.4, 18.4, 21.0, RT - 0.02, 10.1)
    k.box("frame", 35.45, 38.55, 18.25, 21.15, 10.1, 10.24)
    k.cap(35.45, 38.55, 18.25, 21.15, 10.24, 0.15)
    k.wall("door", "+y", 21.0, 36.5, 37.5, -0.05, 0.05, RT, 9.9)

    # 奥の倉庫（波板。右へ張り出し、手前の面に荷さばきの戸口）
    wx0, wx1, wy0, wy1, wh, wr = 5.0, 51.0, 3.6, Y0, 6.6, 7.9
    ym = (wy0 + wy1) / 2
    k.box("clad", wx0, wx1, wy0, wy1 - 0.002, Z0, wh)
    k.box("concrete", wx0, wx1 + 0.12, wy0 - 0.12, wy1 + 0.10, Z0, 1.0)
    wall_sheet("wh_y", P, "+y", wy1, X1, wx1, 1.0, wh - 0.02, 0.01, 0.8, 0.08, m["clad"])
    wall_sheet("wh_x", P, "+x", wx1, wy0, wy1, 1.0, wh, 0.01, 0.8, 0.08, m["clad"])
    gable("wh_g", "x", wx0 + 0.02, wx1 + 0.11, wy0, wy1 - 0.01, wh - 0.08, wr - 0.10, m["clad"], P)
    plate("wh_r0", "x", wx0 - 0.3, wx1 + 0.35, wy0 - 0.4, wh - 0.1, ym, wr, 0.0, 0.10, m["whroof"], P)
    roof_sheet("wh_s0", "x", wx0 - 0.3, wx1 + 0.35, wy0 - 0.4, wh - 0.1, ym, wr, 0.13, 0.8, 0.09, m["whroof"], P)
    k.sheet("x", wx0 - 0.32, wx1 + 0.405, wy0 - 0.4, wh - 0.1, ym, wr, 0.22, ridge=True)
    # 手前の斜面: 店の後ろは壁まで、右の張り出しは軒まで
    ze = wh - 0.1
    for a0, a1, over in ((wx0 - 0.3, X1 + 0.15, 0.0), (X1 + 0.15, wx1 + 0.35, 0.4)):
        zz = ze + (wr - ze) * (0.4 - over) / (wy1 + 0.4 - ym)
        plate("wh_r1", "x", a0, a1, wy1 + over, zz, ym, wr, 0.0, 0.10, m["whroof"], P)
        roof_sheet("wh_s1", "x", a0, a1, wy1 + over, zz, ym, wr, 0.13, 0.8, 0.09, m["whroof"], P)
        k.sheet("x", a0 - (0.0 if over else 0.02), a1 + (0.05 if over else 0.03), wy1 + over, zz, ym, wr, 0.245 if over else 0.24, ridge=True)   # 継ぎ目は少し重ねる
    plate("wh_fl", "x", X1 - 0.06, X1 + 0.44, wy1 + 0.02, ze + (wr - ze) * 0.38 / (wy1 + 0.4 - ym), ym, wr, 0.16, 0.27, m["trim"], P)   # 店の壁の際の水切り
    k.box("trim", wx0 - 0.33, wx1 + 0.38, ym - 0.3, ym + 0.3, wr + 0.05, wr + 0.27)
    k.cap(wx0 - 0.35, wx1 + 0.42, ym - 0.36, ym + 0.36, wr + 0.27, 0.10, 0.0)
    k.box("trim", X1 + 0.15, wx1 + 0.36, wy1 + 0.36, wy1 + 0.46, wh - 0.42, wh)
    for y in (wy0 + 0.05, wy1 - 0.05):
        k.box("trim", wx1 - 0.12, wx1 + 0.16, y - 0.14, y + 0.16, 1.0, wh - 0.05)
    for c in (6.6, 13.4):
        F.window(k, "+x", wx1 + 0.09, c, 3.4, 3.4, 1.3, 4, 1, "frame", sill="trim")
    for x in (12.0, 20.0, 28.0, 36.0, 44.0):
        vz = wr - (ym - 7.0) * (wr - ze) / (ym - wy0 + 0.4) - 0.1
        ventilator(P, x, 7.0, vz, m["trim"], m["coping"], m["dark"], r=0.42, h=0.8)
        k.disc(x, 7.0, vz + 1.0, 0.55, 0.14)

    # 荷さばき場: 荷台・戸口 2 つ・ひさし・箱車・運び出す家具
    k.box("yard", X1, S - 0.001, 0.001, 33.0, 0.1, Z0 + 0.02)
    DZ = 1.25
    k.box("concrete", X1 + 0.12, 51.6, wy1 + 0.12, 19.6, 0.1, DZ - 0.14)
    k.box("dock", X1 + 0.12, 51.7, wy1 + 0.12, 19.72, DZ - 0.14, DZ)
    k.cap(X1 + 0.12, 51.7, 19.42, 19.72, DZ, 0.09, 0.02)                      # 荷台の雪はひさしの外の縁だけ（家具の足元は雪が無い）
    for c in (43.6, 48.6):
        for q in (-1.5, 1.5):
            k.wall("dark", "+y", 19.6, c + q - 0.2, c + q + 0.2, 0, 0.14, 0.4, DZ - 0.2)
    F.shutter(k, "+y", wy1 + 0.06, 48.6, DZ, 3.4, 2.6)
    k.wall("steel", "+y", wy1, 41.9, 45.5, 0, 0.13, DZ, DZ + 2.9)
    k.wall("dark", "+y", wy1, 42.1, 45.3, 0, 0.15, DZ + 0.02, DZ + 2.7)
    k.box("frame", X1 + 0.3, 51.3, wy1 + 0.14, 18.5, 4.72, 4.94)
    k.cap(X1 + 0.3, 51.3, wy1 + 0.16, 18.5, 4.94, 0.15)
    for x in (41.5, 46.1, 51.0):
        k.bar("steel", (x, 18.3, 4.7), (x, wy1 + 0.1, 3.7), 0.16)
    F.van(P, m, 48.6, 23.1, (0, 1))
    F.wardrobe(k, 42.2, 18.9, DZ, 0, 1.15)
    F.sofa(k, 44.8, 18.9, DZ, 0, 1.15, "fabric2", "fabric2_hi")
    F.crate(k, 50.4, 18.6, 1.4, 1.4, 1.3, DZ, snow=False)
    F.crate(k, 43.4, 22.6, 2.2, 2.0, 1.9)
    F.crate(k, 43.2, 25.4, 1.8, 1.8, 1.3)
    F.wardrobe(k, 44.6, 28.0, Z0, 0, 1.15, "wood_hi", "wood")
    F.table(k, 43.0, 28.6, Z0, 1, 1.15)
    k.cap(43.78, 45.42, 27.62, 28.43, Z0 + 1.15 * 2.05, 0.13, 0.02)            # 外に出した洋服だんすと机の上
    k.cap(42.45, 43.55, 27.62, 29.58, Z0 + 1.15 * 0.77, 0.12, 0.02)

    # 店の前の広場と、大きな椅子の飾り
    k.box("paving", 1.4, X1, Y1, 36.4, 0.1, Z0 + 0.12)
    k.box("coping", 1.4, X1, 36.4, 36.65, 0.1, Z0 + 0.13)
    k.box("paving", 1.4, 15.4, 36.65, 51.4, 0.1, Z0 + 0.12)
    k.box("coping", 15.4, 15.65, 36.65, 51.4, 0.1, Z0 + 0.13)
    k.rod("coping", 8.4, 43.6, 0.1, Z0 + 0.62, 3.9, n=40)
    k.rod("concrete", 8.4, 43.6, 0.1, Z0 + 0.68, 3.5, n=40)
    k.disc(8.4, 43.6, Z0 + 0.68, 3.45, 0.10)
    F.giant_chair(k, 8.4, 43.8, Z0 + 0.67, 5.0)
    planter(k, P, m, 2.0, 4.0, 37.6, 50.8, 4, ((3.0, 39.4, 5.4, 1.6), (3.0, 48.6, 5.6, 1.7)))
    planter(k, P, m, 5.4, 14.6, 49.2, 50.8, 6)
    # 駐車場
    w = 3.96
    stalls(k, 17.6, 6, w, 41.2, 47.6)
    for i, c, d in ((0, 3, 1), (1, 1, 1), (3, 0, -1), (5, 4, 1)):
        F.car(P, m, 17.6 + w * (i + 0.5), 44.5, (0, d), f"car{c}", wagon=c in (1, 4), roof_load="crate_hi" if c == 4 else None)
    zebra(k, 20.0, 26.0, 37.0, 40.4, 6)
    arrow(k, 33.0, 38.9, -1)
    planter(k, P, m, 17.4, 41.6, 49.8, 51.6, 8, ((21.0, 50.7, 5.2, 1.6), (30.0, 50.7, 5.4, 1.6), (39.2, 50.7, 5.2, 1.6)))
    F.van(P, m, 47.2, 39.5, (0, -1), icon_name="chair")
    k.flush()
