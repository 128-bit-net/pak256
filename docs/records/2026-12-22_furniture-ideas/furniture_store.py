"""家具店（pak256_furniture_store）の Blender モデルの案（#868）。変種 a・b が案 A・案 B。MIT License。

tools/blender/run.py が読む形（CELL・ORIGIN_Y・VARIANTS・build）。描くのは render_ideas.py。
敷地は 2x2 タイル（52.8m 四方）を 1 枚で描く。夏だけ。会社の色・夜の灯りは無い。座標は敷地の北の角が原点（m）。
看板は文字を使わず、家具の形の印（parts_furniture.ICONS）だけで描く。

- 案 a: 今の並びのまま。大きな箱の店・家具の印を並べた看板の帯・入口のひさし・10 台の駐車場
- 案 b: 正面の 2 つの階が、部屋ごとに家具を並べた陳列窓。奥の波板の倉庫が右へ張り出し、手前の面が荷さばき場（荷台・箱車）。広場に大きな椅子の飾り
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import parts_furniture as F  # noqa: E402
from parts_furniture import S, Z0, Kit, bmat, site  # noqa: E402
from parts_industrial import gable, plate, roof_sheet, wall_sheet  # noqa: E402
from parts_town_a import ventilator  # noqa: E402

CELL = 512
ORIGIN_Y = 256
VARIANTS = ("a", "b")
MARK = Z0 + 0.025   # 白線の上面


def build(variant):
    P = site(f"furniture_store_{variant}", S / 2, S / 2)
    m = F.common_mats(P)
    m["pane"] = F.pane_mat()
    bmatk(m, P, "line", (0.60, 0.59, 0.55), rough=0.9, spec=0.12, noise=(2.5, 0.10))
    bmatk(m, P, "unit", (0.44, 0.455, 0.45), rough=0.55, spec=0.3, noise=(1.5, 0.05))
    bmatk(m, P, "unit_d", (0.23, 0.245, 0.25), rough=0.6, spec=0.3)
    m["asphalt"] = F.ground("fs_asphalt", (0.118, 0.118, 0.122), P, blobs=[
        (26, 37.5, 27, 3.4, 0.55), (49, 24, 3.4, 26, 0.5), (12, 44, 3, 3, 0.4), (30, 44, 3, 3, 0.4)], dirt=(0.178, 0.172, 0.162), noise_=(2.8, 0.10), big=0.08)
    m["paving"] = F.ground("fs_paving", (0.400, 0.365, 0.310), P, panel=(1.3, 1.3), var=0.07, joint=0.78)
    m["rooftop"] = F.ground("fs_rooftop", (0.235, 0.232, 0.222), P, panel=(20.0, 2.6), var=0.045, joint=0.80, blobs=[
        (14, 22, 7, 5, 0.35), (34, 12, 9, 5, 0.35), (36, 25, 6, 3, 0.3)], dirt=(0.15, 0.147, 0.14))
    {"a": build_a, "b": build_b}[variant](P, m)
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


def hvac(k, x0, x1, y0, y1, z0, z1, fans):
    """屋上の空調の機械（架台・箱・よろい戸・上の扇の口）"""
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
        k.box("unit", a - r, a + r, (y0 + y1) / 2 - 0.09, (y0 + y1) / 2 + 0.09, z1, z1 + 0.04)


def dome(k, x, y, z, w=1.5, d=2.2):
    k.box("trim", x - w / 2, x + w / 2, y - d / 2, y + d / 2, z - 0.05, z + 0.26)
    k.frustum("sky", (x - w / 2 + 0.12, x + w / 2 - 0.12, y - d / 2 + 0.12, y + d / 2 - 0.12), z + 0.26, (x - w / 4, x + w / 4, y - d / 4, y + d / 4), z + 0.52)


def display(k, p, a0, a1, z0, z1, back, depth, panes, frame="frame", floor="wood_hi", rug=None):
    """+y の面の陳列窓: 奥の壁紙・床・枠・方立・薄いガラス。中の家具は呼ぶ側が置く（床の高さ z0 + 0.1）"""
    k.wall(back, "+y", p - depth, a0, a1, -0.05, 0.05, z0, z1)
    k.box(back, a0, a0 + 0.07, p - depth + 0.05, p - 0.31, z0 + 0.1, z1)      # 左の袖の壁も壁紙に（画面で見える側）
    k.box(floor, a0 + 0.001, a1, p - depth + 0.05, p - 0.02, z0, z0 + 0.1)
    if rug:
        k.box(rug, a0 + (a1 - a0) * 0.22, a1 - (a1 - a0) * 0.22, p - depth + 0.25, p - 0.25, z0 + 0.1, z0 + 0.13)
    k.wall("pane", "+y", p, a0, a1, -0.12, -0.09, z0 + 0.1, z1)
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
    """駐車の枠の線（幅 0.24m。等倍で 1px 強）"""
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


# ==================== 案 A ====================
def build_a(P, m):
    bmatk(m, P, "wall", (0.66, 0.59, 0.47), rough=0.86, spec=0.18, noise=(1.3, 0.05), noise2=(0.3, 0.04, 0.35, 0.65), streak=(1.1, 0.08, True), grime=(0.15, 0.4, 1.8))
    bmatk(m, P, "wall_lo", (0.36, 0.315, 0.255), rough=0.88, spec=0.16, noise=(1.8, 0.06))
    bmatk(m, P, "band", (0.285, 0.046, 0.058), rough=0.5, spec=0.35, noise=(1.0, 0.05))
    bmatk(m, P, "band_d", (0.175, 0.028, 0.036), rough=0.5, spec=0.35)
    bmatk(m, P, "frame", (0.30, 0.31, 0.305), rough=0.45, spec=0.4, metal=0.2)
    for i, c in enumerate(((0.80, 0.70, 0.50), (0.52, 0.62, 0.54), (0.76, 0.56, 0.38))):
        bmatk(m, P, f"paper{i}", c, rough=0.9, spec=0.1)
        F.lit_paper(m[f"paper{i}"])
    bmatk(m, P, "canopy", (0.225, 0.265, 0.275), rough=0.55, spec=0.32, noise=(1.0, 0.06))
    k = Kit(P, m, "a")
    k.box("asphalt", 0, S, 0, S, 0, Z0)
    X0, X1, Y0, Y1 = 5.0, 45.0, 5.0, 31.0
    G0, G1, DEP = 0.75, 3.75, 1.7       # 1 階の陳列窓の下・上・奥行き
    k.box("wall_lo", X0, X1, Y0, Y1 - DEP, Z0, G1 + 0.2)                       # 1 階（窓の奥の壁まで）
    k.box("wall", X0, X1, Y0, Y1, G1 + 0.2, 8.35)                             # 上の壁
    k.box("wall_lo", X0, X1, Y1 - DEP, Y1, Z0, G0 - 0.2)                       # 窓の腰
    parapet(k, X0, X1, Y0, Y1, 8.35, 9.0, "wall")
    k.box("rooftop", X0 + 0.45, X1 - 0.45, Y0 + 0.45, Y1 - 0.45, 8.35, 8.42)
    k.box("paving", X0 - 1.6, X1 + 1.6, Y1, 35.6, 0.1, Z0 + 0.12)              # 店の前の歩道
    k.box("coping", X0 - 1.6, X1 + 1.6, 35.6, 35.85, 0.1, Z0 + 0.13)
    k.box("paving", X1, X1 + 1.6, Y0, Y1, 0.1, Z0 + 0.12)
    # 陳列窓: 入口の左右に 3 つずつ
    edges = [(5.5, 9.5), (10.1, 14.1), (14.7, 18.7), (31.3, 35.3), (35.9, 39.9), (40.5, 44.5)]
    for i, (a, b) in enumerate(edges):
        display(k, Y1, a + 0.2, b - 0.2, G0, G1, f"paper{i % 3}", DEP, 2)
    for a in (X0, 9.5, 14.1, 18.7, 30.7, 35.3, 39.9, 44.5):                     # 窓の間の柱
        b = {X0: 5.5, 18.7: 19.3, 30.7: 31.3, 44.5: X1}.get(a, a + 0.6)
        k.box("wall", a, b, Y1 - DEP, Y1, G0 - 0.2, G1 + 0.2)
    y, z = Y1 - 0.95, G0 + 0.1
    F.sofa(k, 7.5, y, z, 0, 1.4, "fabric2", "fabric2_hi")
    F.wardrobe(k, 11.3, y, z, 0, 1.2)
    F.drawers(k, 13.0, y, z, 0, 1.2)
    F.table(k, 16.7, y, z, 0, 1.3)
    F.chair(k, 15.6, y - 0.1, z, 1, 1.4, "wood", "fabric")
    F.chair(k, 17.8, y - 0.1, z, 3, 1.4, "wood", "fabric")
    F.bed(k, 33.2, y, z, 1, 1.15, "wood", "linen", "fabric", 1.1)
    F.sofa(k, 37.4, y, z, 0, 1.3)
    lamp(k, 39.3, y - 0.2, z)
    F.wardrobe(k, 41.7, y, z, 0, 1.2, "wood_hi", "wood")
    F.chair(k, 43.4, y, z, 0, 1.5, "wood", "fabric2")
    # 入口（ひさし・ガラスの戸・太い柱）
    k.box("wall_lo", 19.3, 30.7, Y1 - DEP, Y1 - 0.35, Z0, G1 + 0.2)
    k.wall("frame", "+y", Y1 - 0.35, 20.2, 29.8, 0, 0.16, Z0 + 0.12, 3.75)
    for i in range(6):
        a = 20.4 + 1.55 * i
        k.wall("glass_lo", "+y", Y1 - 0.35, a, a + 1.4, 0, 0.19, Z0 + 0.3, 2.75)
        k.wall("glass_hi", "+y", Y1 - 0.35, a, a + 1.4, 0, 0.19, 2.95, 3.6)
    k.box("band", 19.0, 31.0, Y1 + 0.24, 35.0, 3.95, 4.62)
    k.box("coping", 18.9, 31.1, Y1 + 0.24, 35.1, 4.62, 4.78)
    k.box("band_d", 19.4, 30.6, Y1 + 0.24, 34.6, 4.78, 4.84)
    for x in (19.8, 30.2):
        k.box("coping", x - 0.35, x + 0.35, 33.9, 34.6, Z0, 3.95)
    # 看板の帯（正面と右）と家具の印
    BZ0, BZ1 = 5.35, 8.05
    k.wall("band", "+y", Y1, X0 - 0.2, X1 + 0.24, 0, 0.22, BZ0, BZ1)
    k.wall("band", "+x", X1, Y0 - 0.2, Y1, 0, 0.24, BZ0, BZ1)
    for z0, z1 in ((BZ0 - 0.16, BZ0), (BZ1, BZ1 + 0.16)):
        k.wall("cream", "+y", Y1, X0 - 0.3, X1 + 0.34, 0, 0.32, z0, z1)
        k.wall("cream", "+x", X1, Y0 - 0.3, Y1, 0, 0.34, z0, z1)
    iz, ih = BZ0 + 0.38, 1.95
    for name, c, w in (("sofa", 9.6, 3.9), ("chair", 16.0, 1.75), ("table", 21.8, 3.2), ("lamp", 26.6, 1.7), ("wardrobe", 31.0, 2.0), ("bed", 37.4, 4.4)):
        F.icon(k, "cream", name, "+y", Y1 + 0.22, c, iz, w, ih, 0, 0.09)
    for name, c, w in (("sofa", 25.6, 3.9), ("chair", 20.0, 1.75), ("table", 14.8, 3.2), ("wardrobe", 9.6, 2.0)):
        F.icon(k, "cream", name, "+x", X1 + 0.24, c, iz, w, ih, 0, 0.09)
    # 右の面: 横長の窓・通用口・付け柱
    for c in (9.4, 14.2, 19.0, 23.8):
        F.window(k, "+x", X1, c, 1.7, 3.2, 1.9, 4, 1, "frame", sill="coping")
    F.plank_door(k, "+x", X1, 28.2, Z0 + 0.12, 1.6, 2.3, "door", "frame")
    k.wall("coping", "+x", X1, 27.0, 29.4, 0, 1.0, 2.95, 3.15)
    for c in (Y0 + 0.3, 11.8, 16.6, 21.4, 26.2, Y1 - 0.4):
        k.wall("wall_lo", "+x", X1, c - 0.3, c + 0.3, -0.05, 0.16, Z0, BZ0 - 0.16)
    # 屋上: 空調の大きな箱・小さい箱・明かり取り・管
    RT = 8.42
    hvac(k, 12.0, 20.0, 11.0, 17.0, RT, 10.35, 3)
    hvac(k, 25.5, 28.7, 10.0, 12.4, RT, 9.75, 2)
    hvac(k, 25.5, 28.7, 14.4, 16.8, RT, 9.75, 2)
    k.box("unit", 20.0, 25.5, 13.0, 13.9, RT + 0.25, RT + 0.85)
    for x in (21.2, 24.3):
        k.box("unit_d", x - 0.12, x + 0.12, 13.1, 13.8, RT - 0.02, RT + 0.26)
    for x in (10.0, 17.0, 24.0, 31.0, 38.0):
        dome(k, x, 24.0, RT, 2.2, 2.8)
    for x in (34.5, 40.0):
        dome(k, x, 12.5, RT, 2.2, 2.8)
    k.box("wall_lo", 7.0, 9.6, 7.0, 9.4, RT - 0.02, 10.2)                      # 屋上へ出る小屋
    k.box("coping", 6.85, 9.75, 6.85, 9.55, 10.2, 10.34)
    k.wall("door", "+y", 9.4, 7.8, 8.8, -0.05, 0.05, RT, 9.95)

    # 屋上の点検の通路（明るい板）
    for i in range(6):
        k.box("coping", 10.4 + 1.5 * i, 11.7 + 1.5 * i, 7.8, 9.0, RT - 0.02, RT + 0.05)

    # 駐車場
    stalls(k, 6.0, 10, 4.4 * 0.9, 40.0, 46.6)
    w = 4.4 * 0.9
    cars = ((0, 0, 1), (2, 1, -1), (3, 2, 1), (5, 3, 1), (6, 4, -1), (7, 5, 1))
    for i, c, d in cars:
        F.car(P, m, 6.0 + w * (i + 0.5), 43.4, (0, d), f"car{c}", wagon=c in (1, 4), roof_load="crate_hi" if c == 4 else None)
    zebra(k, 22.0, 28.0, 36.2, 39.4, 6)
    arrow(k, 12.0, 37.9, 1)
    arrow(k, 38.0, 37.9, 1)
    planter(k, P, m, 2.0, 24.0, 49.6, 51.6, 3, ((4.6, 50.6, 5.6, 1.7), (13.0, 50.6, 5.2, 1.6)))
    planter(k, P, m, 28.0, 45.0, 49.6, 51.6, 9, ((30.6, 50.6, 5.4, 1.6), (39.6, 50.6, 5.2, 1.6)))
    planter(k, P, m, 1.4, 4.4, 40.2, 46.6, 5, ((2.9, 43.4, 5.4, 1.6),))
    # 台車置き場（屋根の下。歩道の右の端）
    for x in (47.4, 51.0):
        for y in (33.4, 38.6):
            k.box("steel", x - 0.1, x + 0.1, y - 0.1, y + 0.1, Z0, 2.5)
    k.frustum("canopy", (47.1, 51.3, 33.0, 39.0), 2.5, (47.1, 51.3, 33.5, 38.5), 2.70)
    for i in range(4):
        y = 34.2 + i * 1.2
        k.box("trim", 47.9, 50.5, y - 0.4, y + 0.4, Z0 + 0.28, Z0 + 0.42)
        k.box("steel", 47.9, 48.05, y - 0.38, y + 0.38, Z0 + 0.42, Z0 + 1.15)
        for x in (48.1, 50.0):
            k.box("tyre", x, x + 0.3, y - 0.34, y + 0.34, Z0, Z0 + 0.28)
    # 道に向けた看板の塔（椅子の印）
    pylon(k, 48.6, 49.6, 8.6)
    k.flush()


def pylon(k, x, y, h, w=3.0, d=0.8, face="band"):
    """道に向けた看板の塔。2 本の柱の上に、椅子の印の板（+y と +x の両方の面）"""
    k.box("coping", x - w / 2 - 0.5, x + w / 2 + 0.5, y - d / 2 - 0.5, y + d / 2 + 0.5, 0.1, Z0 + 0.35)
    for s in (-1, 1):
        k.box("steel", x + s * (w / 2 - 0.4) - 0.17, x + s * (w / 2 - 0.4) + 0.17, y - 0.17, y + 0.17, Z0 + 0.3, h - 3.2)
    k.box("cream", x - w / 2, x + w / 2, y - d / 2, y + d / 2, h - 3.3, h)
    k.wall(face, "+y", y + d / 2, x - w / 2 + 0.2, x + w / 2 - 0.2, 0, 0.05, h - 3.1, h - 0.2)
    k.wall(face, "+x", x + w / 2, y - d / 2 + 0.14, y + d / 2 - 0.14, 0, 0.05, h - 3.1, h - 0.2)
    F.icon(k, "cream", "chair", "+y", y + d / 2 + 0.05, x, h - 2.75, 1.8, 2.2, 0, 0.08)


# ==================== 案 B ====================
def build_b(P, m):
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
    m["yard"] = F.ground("fs_yard", (0.330, 0.320, 0.298), P, panel=(3.8, 3.8), var=0.06, joint=0.76, blobs=[(47, 26, 5, 4, 0.55), (47, 17, 5, 4, 0.55)])
    k = Kit(P, m, "b")
    k.box("asphalt", 0, S, 0, S, 0, Z0)
    X0, X1, Y0, Y1, DEP, U = 5.0, 41.0, 16.5, 31.0, 1.8, 7.2
    FL = ((0.70, 3.95), (4.95, 7.85))                                          # 1 階・2 階の陳列窓の下と上
    k.box("wall", X0, X1, Y0, Y1 - DEP, Z0, 8.35)
    k.box("wall_lo", X0, X1, Y1 - DEP, Y1, Z0, FL[0][0] - 0.2)
    k.box("wall", X0, X1, Y1 - DEP, Y1, FL[0][1] + 0.2, FL[1][0] - 0.2)
    k.box("wall", X0, X1, Y1 - DEP, Y1, FL[1][1] + 0.2, 8.35)
    parapet(k, X0, X1, Y0, Y1, 8.35, 9.0, "wall", "frame")
    k.box("rooftop", X0 + 0.45, X1 - 0.45, Y0 + 0.45, Y1 - 0.45, 8.35, 8.42)
    rooms = (("living", "dining", None, "bed", "storage"), ("bed", "study", None, "living2", "dining"))
    papers = ((0, 1, None, 3, 2), (2, 3, None, 0, 1))
    for fi, (z0, z1) in enumerate(FL):
        for u in range(5):
            a, b = X0 + U * u + 0.55, X0 + U * (u + 1) - 0.55
            if u == 2:
                continue
            display(k, Y1, a, b, z0, z1, f"paper{papers[fi][u]}", DEP, 3, rug="linen" if (fi + u) % 2 == 0 else None)
            room(k, rooms[fi][u], (a + b) / 2, Y1 - 1.0, z0 + 0.1, b - a)
        for u in range(6):                                                    # 窓の間の壁
            a = X0 + U * u
            k.box("wall" if fi else "wall_lo", max(X0, a - 0.55), min(X1, a + 0.55), Y1 - DEP, Y1, z0 - 0.2, z1 + 0.2)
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
    k.box("frame", a - 0.9, b + 0.9, Y1 + 0.25, Y1 + 3.0, 4.10, 4.42)
    k.box("band", a - 0.7, b + 0.7, Y1 + 0.25, Y1 + 2.8, 4.42, 4.48)
    for x in (a - 0.5, b + 0.5):
        k.rod("steel", x, Y1 + 2.6, Z0, 4.10, 0.14, n=12)
    # ひさしの上に立つ家具の印（板を抜いた形の看板）
    k.box("band", a - 0.35, b + 0.35, Y1 + 2.1, Y1 + 2.45, 4.48, 7.05)
    k.box("frame", a - 0.5, b + 0.5, Y1 + 2.05, Y1 + 2.5, 7.05, 7.2)
    F.icon(k, "cream", "sofa", "+y", Y1 + 2.45, (a + b) / 2, 4.78, 4.2, 2.0, 0, 0.1)
    # 右の壁: 看板・横長の窓
    k.wall("band", "+x", X1, 17.4, 30.2, 0, 0.2, 5.25, 7.95)
    for z0, z1 in ((5.09, 5.25), (7.95, 8.11)):
        k.wall("frame", "+x", X1, 17.24, 30.36, 0, 0.28, z0, z1)
    for name, c, w in (("chair", 28.6, 1.8), ("table", 25.4, 3.0), ("bed", 20.6, 4.2)):
        F.icon(k, "cream", name, "+x", X1 + 0.2, c, 5.62, w, 1.95, 0, 0.09)
    k.wall("wall_lo", "+x", X1, Y0, Y1, 0, 0.1, Z0, 0.95)
    for c in (23.2, 27.6):
        F.window(k, "+x", X1, c, 1.6, 3.2, 2.2, 4, 1, "frame", sill="frame")
    # 屋上
    RT = 8.42
    hvac(k, 11.0, 19.0, 18.6, 23.6, RT, 10.35, 3)
    hvac(k, 23.6, 26.8, 19.4, 21.9, RT, 9.75, 2)
    k.box("unit", 19.0, 23.6, 20.2, 21.0, RT + 0.25, RT + 0.8)
    for x in (20.0, 22.6):
        k.box("unit_d", x - 0.12, x + 0.12, 20.3, 20.9, RT - 0.02, RT + 0.26)
    for x in (9.5, 16.0, 22.5, 29.0, 35.5):
        dome(k, x, 27.0, RT, 2.2, 2.2)
    k.box("wall_lo", 35.6, 38.4, 18.4, 21.0, RT - 0.02, 10.1)
    k.box("frame", 35.45, 38.55, 18.25, 21.15, 10.1, 10.24)
    k.wall("door", "+y", 21.0, 36.5, 37.5, -0.05, 0.05, RT, 9.9)

    # 奥の倉庫（波板。右へ張り出し、手前の面に荷さばきの戸口）
    wx0, wx1, wy0, wy1, wh, wr = 5.0, 51.0, 3.6, Y0, 6.6, 7.9
    ym = (wy0 + wy1) / 2
    k.box("clad", wx0, wx1, wy0, wy1 - 0.002, Z0, wh)
    k.box("concrete", wx0, wx1 + 0.12, wy0 - 0.12, wy1 + 0.10, Z0, 1.0)
    wall_sheet("wh_y", P, "+y", wy1, X1, wx1, 1.0, wh - 0.02, 0.01, 0.8, 0.08, m["clad"])
    wall_sheet("wh_x", P, "+x", wx1, wy0, wy1, 1.0, wh, 0.01, 0.8, 0.08, m["clad"])
    gable("wh_g", "x", wx0 + 0.02, wx1 + 0.05, wy0, wy1 - 0.01, wh - 0.08, wr - 0.10, m["clad"], P)
    plate("wh_r0", "x", wx0 - 0.3, wx1 + 0.35, wy0 - 0.4, wh - 0.1, ym, wr, 0.0, 0.10, m["whroof"], P)
    roof_sheet("wh_s0", "x", wx0 - 0.3, wx1 + 0.35, wy0 - 0.4, wh - 0.1, ym, wr, 0.13, 0.8, 0.09, m["whroof"], P)
    # 手前の斜面: 店の後ろは壁まで、右の張り出しは軒まで
    ze = wh - 0.1
    for a0, a1, over in ((wx0 - 0.3, X1 + 0.15, 0.0), (X1 + 0.15, wx1 + 0.35, 0.4)):
        zz = ze + (wr - ze) * (0.4 - over) / (wy1 + 0.4 - ym)
        plate("wh_r1", "x", a0, a1, wy1 + over, zz, ym, wr, 0.0, 0.10, m["whroof"], P)
        roof_sheet("wh_s1", "x", a0, a1, wy1 + over, zz, ym, wr, 0.13, 0.8, 0.09, m["whroof"], P)
    plate("wh_fl", "x", X1 - 0.06, X1 + 0.44, wy1 + 0.02, ze + (wr - ze) * 0.38 / (wy1 + 0.4 - ym), ym, wr, 0.16, 0.27, m["trim"], P)   # 店の壁の際の水切り
    k.box("trim", wx0 - 0.33, wx1 + 0.38, ym - 0.3, ym + 0.3, wr + 0.05, wr + 0.27)
    k.box("trim", X1 + 0.15, wx1 + 0.36, wy1 + 0.36, wy1 + 0.46, wh - 0.42, wh)
    for y in (wy0 + 0.05, wy1 - 0.05):
        k.box("trim", wx1 - 0.12, wx1 + 0.16, y - 0.14, y + 0.16, 1.0, wh - 0.05)
    for c in (6.6, 13.4):
        F.window(k, "+x", wx1 + 0.09, c, 3.4, 3.4, 1.3, 4, 1, "frame", sill="trim")
    for x in (12.0, 20.0, 28.0, 36.0, 44.0):
        ventilator(P, x, 7.0, wr - (ym - 7.0) * (wr - ze) / (ym - wy0 + 0.4) - 0.1, m["trim"], m["coping"], m["dark"], r=0.42, h=0.8)

    # 荷さばき場: 荷台・戸口 2 つ・ひさし・箱車・運び出す家具
    k.box("yard", X1, S - 0.001, 0.001, 33.0, 0.1, Z0 + 0.02)
    DZ = 1.25
    k.box("concrete", X1 + 0.12, 51.6, wy1 + 0.12, 19.6, 0.1, DZ - 0.14)
    k.box("coping", X1 + 0.12, 51.7, wy1 + 0.12, 19.72, DZ - 0.14, DZ)
    for c in (43.6, 48.6):
        for q in (-1.5, 1.5):
            k.wall("dark", "+y", 19.6, c + q - 0.2, c + q + 0.2, 0, 0.14, 0.4, DZ - 0.2)
    F.shutter(k, "+y", wy1 + 0.06, 48.6, DZ, 3.4, 2.6)
    k.wall("steel", "+y", wy1, 41.9, 45.5, 0, 0.13, DZ, DZ + 2.9)
    k.wall("dark", "+y", wy1, 42.1, 45.3, 0, 0.15, DZ + 0.02, DZ + 2.7)
    k.box("frame", X1 + 0.3, 51.3, wy1 + 0.14, 18.5, 4.72, 4.94)
    for x in (41.5, 46.1, 51.0):
        k.bar("steel", (x, 18.3, 4.7), (x, wy1 + 0.1, 3.7), 0.16)
    F.van(P, m, 48.6, 23.1, (0, 1))
    F.wardrobe(k, 42.2, 18.9, DZ, 0, 1.15)
    F.sofa(k, 44.8, 18.9, DZ, 0, 1.15, "fabric2", "fabric2_hi")
    F.crate(k, 50.4, 18.6, 1.4, 1.4, 1.3, DZ)
    F.crate(k, 43.4, 22.6, 2.2, 2.0, 1.9)
    F.crate(k, 43.2, 25.4, 1.8, 1.8, 1.3)
    F.wardrobe(k, 44.6, 28.0, Z0, 0, 1.15, "wood_hi", "wood")
    F.table(k, 43.0, 28.6, Z0, 1, 1.15)

    # 店の前の広場と、大きな椅子の飾り
    k.box("paving", 1.4, X1, Y1, 36.4, 0.1, Z0 + 0.12)
    k.box("coping", 1.4, X1, 36.4, 36.65, 0.1, Z0 + 0.13)
    k.box("paving", 1.4, 15.4, 36.65, 51.4, 0.1, Z0 + 0.12)
    k.box("coping", 15.4, 15.65, 36.65, 51.4, 0.1, Z0 + 0.13)
    k.rod("coping", 8.4, 43.6, 0.1, Z0 + 0.62, 3.9, n=40)
    k.rod("concrete", 8.4, 43.6, 0.1, Z0 + 0.68, 3.5, n=40)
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
