"""家具工場（pak256_furniture_factory）の Blender モデルの案（#868）。変種 a・b が案 A・案 B。MIT License。

tools/blender/run.py が読む形（CELL・ORIGIN_Y・VARIANTS・build）。描くのは render_ideas.py。
敷地は 2x2 タイル（52.8m 四方）を 1 枚で描く。夏だけ。会社の色・夜の灯りは無い。座標は敷地の北の角が原点（m）。

- 案 a: 今の並びのまま。40m の棟に、のこぎり屋根を 5 連（ガラスの上端の包みまで 9.6m）。手前に煉瓦の事務所・荷台とひさし・板の束
- 案 b: 煉瓦の古い棟（切妻と越屋根。9.6m）に、波板の新しい棟を足した形。長い荷台と、手前いっぱいの板の置き場
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import parts_furniture as F  # noqa: E402
from parts_furniture import S, Z0, Kit, bmat, site, weather  # noqa: E402
from parts_industrial import gable, gutter, plate, roof_sheet, wall_sheet  # noqa: E402
from parts_town_a import cone, tri_wall, ventilator  # noqa: E402

CELL = 512
ORIGIN_Y = 256
VARIANTS = ("a", "b")


def build(variant):
    P = site(f"furniture_factory_{variant}", S / 2, S / 2)
    m = F.common_mats(P)
    {"a": build_a, "b": build_b}[variant](P, m)
    return P


def office_sides(k, x0, x1, y0, y1, floors, nx, ny, w=1.5, h=1.75, frame="sash_w", lintel="coping", skip=()):
    """事務所の窓（+y に nx 枚、+x に ny 枚）。floors は窓の下端の高さ。skip は窓を置かない (面, 階, 番号)"""
    for fi, z in enumerate(floors):
        for side, p, a0, a1, n in (("+y", y1, x0, x1, nx), ("+x", x1, y0, y1, ny)):
            step = (a1 - a0 - 1.0) / n
            for i in range(n):
                if (side, fi, i) not in skip:
                    F.window(k, side, p, a0 + 0.5 + step * (i + 0.5), z, w, h, 2, 2, frame, lintel=lintel)


def truss_canopy(k, x0, x1, y0, y1, zf, zb, posts, roof="canopy", tie="steel"):
    """荷台のひさし。奥 zb から手前 zf へ少し下がる板・手前の鼻隠し・柱（または腕木）"""
    k.convex(roof, [(x0, y0, zb), (x1, y0, zb), (x1, y1, zf), (x0, y1, zf), (x0, y0, zb + 0.22), (x1, y0, zb + 0.22), (x1, y1, zf + 0.22), (x0, y1, zf + 0.22)], F.QUADS)
    k.box("trim", x0 - 0.05, x1 + 0.05, y1 + 0.005, y1 + 0.16, zf - 0.12, zf + 0.30)
    n = round((x1 - x0) / 2.0)
    for i in range(1, n):       # 板の継ぎ目の押さえ
        x = x0 + (x1 - x0) * i / n
        k.bar("trim", (x, y0, zb + 0.24), (x, y1, zf + 0.24), 0.14, 0.1)
    for x in posts:
        k.box(tie, x - 0.14, x + 0.14, y1 - 0.45, y1 - 0.17, Z0, zf + 0.02)


# ==================== 案 A ====================
def build_a(P, m):
    def add(key, color, **kw):
        m[key] = bmat("fa_" + key, color, P, **kw)
    add("render", (0.60, 0.535, 0.40), rough=0.88, spec=0.16, noise=(1.4, 0.06), noise2=(0.35, 0.05, 0.35, 0.65), streak=(1.2, 0.10, True), grime=(0.18, 1.0, 2.6))
    add("canopy", (0.215, 0.255, 0.265), rough=0.6, spec=0.3, noise=(1.0, 0.07))
    add("tar", (0.150, 0.145, 0.135), rough=0.93, spec=0.14, noise=(1.0, 0.08), noise2=(0.3, 0.10, 0.4, 0.6), bump=(30, 0.2))
    m["yard"] = F.ground("fa_yard", (0.405, 0.385, 0.345), P, panel=(4.4, 4.4), var=0.085, joint=0.74, blobs=[
        (35, 36, 18, 6, 0.50), (24.5, 40, 4.5, 14, 0.42), (49.5, 24, 4, 26, 0.38), (36, 46, 14, 7, 0.34)])
    k = Kit(P, m, "a")
    k.box("yard", 0, S, 0, S, 0, Z0)

    # 工場の棟
    X0, X1, Y0, Y1, H, TOP, N = 6.0, 46.0, 6.0, 28.0, 6.75, 9.42, 5
    st = (X1 - X0) / N
    k.box("render", X0, X1, Y0, Y1, Z0, H)
    k.box("brick", X0 - 0.10, X1 + 0.10, Y0 - 0.10, Y1 + 0.10, Z0, 1.25)
    k.box("coping", X0 - 0.16, X1 + 0.16, Y0 - 0.16, Y1 + 0.16, 1.25, 1.42)
    for i in range(N + 1):                                                   # 付け柱（煉瓦）
        c = min(max(X0 + st * i, X0 + 0.34), X1 - 0.20)
        k.wall("brick", "+y", Y1, c - 0.42, c + 0.42, -0.1, 0.24, 1.42, H - 0.02)
    for c in (Y0 + 0.35, 11.5, 17.0, 22.5, Y1 - 0.42):
        k.wall("brick", "+x", X1, c - 0.42, c + 0.42, -0.1, 0.24, 1.42, H - 0.02)
    k.wall("brick", "+x", X1, Y0, Y1 - 0.001, -0.1, 0.17, H - 0.62, H - 0.03)      # 軒の煉瓦の帯
    k.wall("coping", "+x", X1, Y0 - 0.1, Y1 + 0.26, -0.1, 0.36, H - 0.03, H + 0.16)
    # のこぎり屋根: 奥へ上る斜面と、右を向くガラス
    for i in range(N):
        a, b = X0 + st * i, X0 + st * (i + 1)
        plate(f"rb{i}", "y", Y0 - 0.15, Y1 + 0.15, a, H, b, TOP, -0.12, 0.02, m["roof"], P)
        roof_sheet(f"rs{i}", "y", Y0 - 0.15, Y1 + 0.15, a, H, b, TOP, 0.03, 0.8, 0.09, m["roof"], P)
        k.box("sash", b - 0.14, b - 0.04, Y0 + 0.3, Y1 - 0.3, H, TOP - 0.02)
        F.window(k, "+x", b, (Y0 + Y1) / 2, H + 0.42, Y1 - Y0 - 1.0, TOP - H - 0.72, 14, 2, "trim", "sky", "sky", None, bar=0.12)
        k.box("trim", b - 0.5, b + 0.16, Y0 - 0.2, Y1 + 0.2, TOP - 0.04, 9.6)
        if i < N - 1:
            k.box("steel", b + 0.10, b + 0.62, Y0 - 0.1, Y1 + 0.1, H - 0.02, H + 0.22)
        for ya, yb in ((Y1 - 0.3, Y1 - 0.002), (Y0 + 0.002, Y0 + 0.3)):
            tri_wall(f"tri{i}", P, a, b - 0.15, H, TOP - 0.05, ya, yb, m["render"])
        for ya, yb in ((Y1 - 0.34, Y1 + 0.28), (Y0 - 0.28, Y0 + 0.34)):
            plate(f"verge{i}", "y", ya, yb, a + 0.02, H, b - 0.02, TOP, -0.10, 0.18, m["coping"], P)
        # 妻の丸い換気口（ガラリ）
        c = b - 2.0
        k.prism("coping", "+y", Y1, [(c + 0.62 * F.math.cos(t * F.math.pi / 8), H + 0.86 + 0.62 * F.math.sin(t * F.math.pi / 8)) for t in range(16)], -0.05, 0.10)
        k.prism("steel", "+y", Y1, [(c + 0.42 * F.math.cos(t * F.math.pi / 8), H + 0.86 + 0.42 * F.math.sin(t * F.math.pi / 8)) for t in range(16)], -0.05, 0.14)
    for i, vx, vy in ((0, 10.4, 12.0), (1, 18.0, 21.0), (2, 26.2, 12.0), (3, 34.2, 21.0), (4, 42.0, 12.0)):
        ventilator(P, vx, vy, H + (TOP - H) * (vx - X0 - st * i) / st - 0.12, m["trim"], m["coping"], m["dark"], r=0.42, h=0.85)
    # 窓: +y の左の 2 間は大きな鋼の窓、右の 3 間は荷台の戸口
    for i in range(2):
        for d in (-1.75, 1.75):
            F.window(k, "+y", Y1, X0 + st * (i + 0.5) + d, 2.1, 2.5, 3.5, 3, 4)
    for c in (8.95, 14.25, 19.75, 25.0):
        F.window(k, "+x", X1, c, 1.95, 3.1, 2.35, 4, 3)
    # 右の壁の看板（椅子・机・洋服だんす）
    k.wall("wood", "+x", X1, 8.4, 25.6, 0.0, 0.30, 4.72, 6.10)
    for name, c, w in (("sofa", 23.2, 2.3), ("chair", 19.6, 1.1), ("table", 16.6, 2.0), ("wardrobe", 13.6, 1.2), ("bed", 10.6, 2.4)):
        F.icon(k, "cream", name, "+x", X1 + 0.30, c, 4.90, w, 1.05)

    # 荷台（高さ 1.1m）・戸口 3 つ・ひさし・積み出しを待つ家具
    DZ = 1.30
    k.box("concrete", 22.5, 46.9, Y1 + 0.26, 33.2, Z0, DZ - 0.14)
    k.box("coping", 22.4, 47.0, Y1 + 0.26, 33.32, DZ - 0.14, DZ)
    for i in range(8):                                                       # 荷台の当て木
        k.wall("post", "+y", 33.2, 23.6 + i * 3.1, 24.0 + i * 3.1, 0, 0.14, 0.35, DZ - 0.2)
    for j in range(4):                                                       # 段
        k.box("concrete", 20.9 + 0.4 * j, 22.5, 29.8, 32.2, Z0 + 0.27 * j, Z0 + 0.27 * (j + 1))
    doors = [X0 + st * (i + 0.5) for i in (2, 3, 4)]
    for j, c in enumerate(doors):
        if j == 1:                                                           # 真ん中は開いていて、奥が暗い
            k.wall("steel", "+y", Y1, c - 2.0, c + 2.0, -0.05, 0.14, DZ, DZ + 3.3)
            k.wall("dark", "+y", Y1, c - 1.75, c + 1.75, -0.05, 0.15, DZ + 0.02, DZ + 2.7)
            k.wall("shutter", "+y", Y1, c - 1.75, c + 1.75, -0.05, 0.17, DZ + 2.7, DZ + 3.1)
        else:
            F.shutter(k, "+y", Y1 + 0.02, c, DZ, 3.6, 2.9)
    truss_canopy(k, 22.4, 47.0, Y1 + 0.02, 31.0, 4.95, 5.25, ())
    for x in (22.9, 30.0, 38.0, 46.4):                                       # 腕木（柱を立てず、荷台の家具を見せる）
        k.bar("steel", (x, 30.8, 4.95), (x, Y1 + 0.1, 3.5), 0.2)
    for a in (30.0, 38.0):
        k.wall("brick", "+y", Y1, a - 0.41, a + 0.41, 0.0, 0.26, DZ, 4.8)
    F.wardrobe(k, 24.4, 31.7, DZ, 0, 1.2)
    F.wardrobe(k, 26.3, 31.7, DZ, 0, 1.2, "wood_hi", "wood")
    F.sofa(k, 29.4, 31.7, DZ, 0, 1.25, "fabric2", "fabric2_hi")
    F.table(k, 33.4, 31.9, DZ, 0, 1.3)
    for i in range(3):
        F.chair(k, 35.7 + 1.2 * i, 32.0, DZ, 0, 1.5, "wood_hi", "fabric")
    F.drawers(k, 40.4, 31.9, DZ, 0, 1.35, "wood_hi", "wood")
    F.sofa(k, 43.6, 31.7, DZ, 0, 1.25)
    # ひさしの上の看板
    k.box("wood", 29.4, 42.6, 30.30, 30.56, 5.10, 8.10)
    k.wall("cream", "+y", 30.56, 29.7, 42.3, 0, 0.06, 5.36, 7.84)
    F.icon(k, "wood", "chair", "+y", 30.62, 31.7, 5.62, 1.75, 1.95)
    F.icon(k, "wood", "table", "+y", 30.62, 36.0, 5.62, 2.9, 1.8)
    F.icon(k, "wood", "wardrobe", "+y", 30.62, 40.2, 5.62, 2.0, 1.95)
    for x in (31.0, 41.0):
        k.bar("steel", (x, 30.35, 7.2), (x, 28.4, 5.45), 0.14)

    # 事務所（煉瓦 2 階建て・平らな屋根と縁）
    ox0, ox1, oy0, oy1, OH = 7.0, 21.0, 35.0, 46.0, 6.55
    k.box("brick", ox0, ox1, oy0, oy1, Z0, OH)
    k.box("concrete", ox0 - 0.09, ox1 + 0.09, oy0 - 0.09, oy1 + 0.09, Z0, 0.85)
    k.box("coping", ox0 - 0.10, ox1 + 0.10, oy0 - 0.10, oy1 + 0.10, 3.72, 3.98)
    for d, z0, z1 in ((0.16, OH - 0.02, OH + 0.22), (0.32, OH + 0.22, OH + 0.42)):
        k.box("coping", ox0 - d, ox1 + d, oy0 - d, oy1 + d, z0, z1)
    t = 0.42                                                                  # 屋上の縁（4 枚）
    z0, z1 = OH + 0.42, 7.2
    k.box("brick", ox0, ox1, oy0, oy0 + t, z0, z1 - 0.1)
    k.box("brick", ox0, ox1, oy1 - t, oy1, z0, z1 - 0.1)
    k.box("brick", ox0, ox0 + t, oy0 + t, oy1 - t, z0, z1 - 0.1)
    k.box("brick", ox1 - t, ox1, oy0 + t, oy1 - t, z0, z1 - 0.1)
    k.box("coping", ox0 - 0.08, ox1 + 0.08, oy0 - 0.08, oy0 + t, z1 - 0.1, z1)
    k.box("coping", ox0 - 0.08, ox1 + 0.08, oy1 - t, oy1 + 0.08, z1 - 0.1, z1)
    k.box("coping", ox0 - 0.08, ox0 + t, oy0 + t, oy1 - t, z1 - 0.1, z1)
    k.box("coping", ox1 - t, ox1 + 0.08, oy0 + t, oy1 - t, z1 - 0.1, z1)
    k.box("tar", ox0 + t, ox1 - t, oy0 + t, oy1 - t, z0, z0 + 0.06)
    k.box("trim", 10.0, 13.4, 38.6, 41.4, z0 + 0.06, z0 + 0.36)               # 階段室の明かり取り
    k.frustum("sky", (10.15, 13.25, 38.75, 41.25), z0 + 0.36, (10.9, 12.5, 39.5, 40.5), z0 + 0.62)
    k.box("trim", 16.6, 18.2, 37.4, 38.8, z0 + 0.06, z0 + 0.7)
    office_sides(k, ox0, ox1, oy0, oy1, (1.45, 4.45), 5, 3, skip=(("+y", 0, 2),))
    F.plank_door(k, "+y", oy1, 14.0, 0.62, 1.7, 2.3, "door", "sash_w", "glass_hi")
    k.box("coping", 12.5, 15.5, oy1 + 0.02, oy1 + 1.35, 3.12, 3.36)
    for j in range(2):
        k.box("concrete", 12.6 - 0.35 * (1 - j), 15.4 + 0.35 * (1 - j), oy1 + 0.09, oy1 + 1.5 - 0.45 * j, Z0 + 0.2 * j, Z0 + 0.2 * (j + 1))

    # 板の束・木枠の荷・荷車
    F.lumber(k, 27.0, 35.0, 43.0, 46.4, 3, 1)
    F.lumber(k, 37.0, 45.0, 43.0, 46.4, 3, 2)
    F.lumber(k, 38.6, 46.6, 47.8, 50.2, 1, 3)
    F.crate(k, 30.2, 37.4, 2.8, 2.2, 2.3)
    F.crate(k, 33.6, 37.6, 2.4, 2.0, 1.6)
    F.crate(k, 41.0, 37.2, 3.0, 2.2, 1.7)
    F.handcart(k, P, m, 47.0, 38.2)
    F.lumber(k, 48.2, 51.0, 8.0, 14.4, 2, 4, strips=6)
    F.crate(k, 49.6, 17.4, 2.2, 2.4, 2.0)
    F.crate(k, 49.4, 20.6, 1.8, 2.0, 1.3)
    # 奥の塀と、事務所の脇・右の植え込み
    wall_run(k, "x", 0.7, S - 0.7, 0.9)
    wall_run(k, "y", 1.3, S - 1.2, 0.9)
    F.tree(k, P, m, 49.4, 4.2, 6.6, 2.1, 8)
    F.tree(k, P, m, 3.6, 34.0, 7.6, 2.2, 2)
    F.tree(k, P, m, 3.6, 43.0, 6.8, 2.0, 5)
    k.box("soil", 6.6, 12.0, 46.5, 47.5, Z0, Z0 + 0.12)
    k.box("soil", 16.0, 21.4, 46.5, 47.5, Z0, Z0 + 0.12)
    F.hedge(P, m, 6.7, 11.9, 46.55, 47.45, 0.95, 3)
    F.hedge(P, m, 16.1, 21.3, 46.55, 47.45, 0.95, 4)
    k.flush()


def wall_run(k, axis, a0, a1, p, h=1.75):
    """敷地の奥の煉瓦の塀（厚さ 0.35m）・笠石・4.4m ごとの控え柱"""
    def b(mt, u0, u1, d0, d1, z0, z1):
        k.box(mt, *((u0, u1, p + d0, p + d1) if axis == "x" else (p + d0, p + d1, u0, u1)), z0, z1)
    n = round((a1 - a0) / 4.4)
    b("brick", a0, a1, -0.17, 0.17, Z0, h)
    b("coping", a0 - 0.02, a1 + 0.02, -0.26, 0.26, h, h + 0.16)
    for i in range(1, n + 1):
        c = a0 + (a1 - a0) * i / n - (0.2 if i == n else 0)
        b("brick", c - 0.3, c + 0.3, -0.30, 0.30, Z0, h + 0.2)
        b("coping", c - 0.38, c + 0.38, -0.38, 0.38, h + 0.2, h + 0.38)


# ==================== 案 B ====================
def build_b(P, m):
    def add(key, color, **kw):
        m[key] = bmat("fb_" + key, color, P, **kw)
    add("clad", (0.44, 0.47, 0.41), rough=0.62, spec=0.28, noise=(1.2, 0.05), noise2=(0.3, 0.04, 0.35, 0.65))
    weather(m["clad"], P, (0.22, 0.17, 0.11), 0.22, scale=0.4, lo=0.54, hi=0.76, streak=0.26)
    add("newroof", (0.275, 0.300, 0.300), rough=0.58, spec=0.32, noise=(0.9, 0.07))
    weather(m["newroof"], P, (0.17, 0.12, 0.08), 0.28, scale=0.28, lo=0.54, hi=0.76)
    add("slate", (0.165, 0.150, 0.158), rough=0.7, spec=0.28, noise=(1.6, 0.12), noise2=(0.4, 0.07, 0.35, 0.65))
    add("canopy", (0.215, 0.255, 0.265), rough=0.6, spec=0.3, noise=(1.0, 0.07))
    add("duct", (0.38, 0.415, 0.42), rough=0.48, metal=0.25, spec=0.34, noise=(1.8, 0.045))
    m["yard"] = F.ground("fb_yard", (0.390, 0.342, 0.262), P, blobs=[
        (36, 35, 20, 5, 0.42), (21, 42, 4.0, 14, 0.36), (50, 24, 3.6, 26, 0.30)], noise_=(3.2, 0.09), big=0.08, dirt=(0.165, 0.140, 0.108))
    m["slab"] = F.ground("fb_slab", (0.335, 0.325, 0.300), P, panel=(3.4, 3.4))
    m["setts"] = F.ground("fb_setts", (0.300, 0.288, 0.268), P, panel=(1.1, 0.8), var=0.13, joint=0.72)
    k = Kit(P, m, "b")
    k.box("yard", 0, S, 0, S, 0, Z0)
    k.box("setts", 22.6, S - 0.001, 32.4, 37.2, 0.1, Z0 + 0.03)              # 荷台の前の石畳の道
    k.box("setts", 47.6, S - 0.002, 2.0, 32.4, 0.1, Z0 + 0.03)

    # 煉瓦の古い棟（棟は y の向き。手前の妻に半円の窓）
    X0, X1, Y0, Y1, H, R = 5.0, 21.0, 5.0, 31.0, 5.8, 8.3
    xm = (X0 + X1) / 2
    k.box("brick", X0, X1, Y0, Y1, Z0, H)
    k.box("concrete", X0 - 0.12, X1 + 0.12, Y0 - 0.12, Y1 + 0.12, Z0, 0.95)
    gable("gable", "y", Y0 + 0.02, Y1 - 0.001, X0, X1, H, R, m["brick"], P)
    k.wall("coping", "+y", Y1, X0 - 0.05, X1 + 0.05, -0.02, 0.13, 5.62, 5.86)
    for c in (X0 + 0.44, 9.2, 16.8, X1 - 0.44):
        k.wall("brick", "+y", Y1, c - 0.42, c + 0.42, -0.02, 0.26, 0.95, 5.62)
    for c, w in ((7.3, 2.0), (18.7, 2.0)):
        F.arch_window(k, "+y", Y1, c, 1.75, w, 3.45, 3, 4)
    F.arch_window(k, "+y", Y1, 10.75, 1.75, 1.7, 3.45, 2, 4)
    F.arch_window(k, "+y", Y1, 15.25, 1.75, 1.7, 3.45, 2, 4)
    F.plank_door(k, "+y", Y1, xm, 0.45, 2.0, 2.7, "door", "sash", "glass_hi")
    k.box("concrete", xm - 1.5, xm + 1.5, Y1 + 0.12, Y1 + 0.9, Z0, 0.42)
    # 妻の上の、椅子の印の丸い板
    for r, mt, d in ((1.18, "coping", 0.10), (0.98, "cream", 0.14)):
        k.prism(mt, "+y", Y1, [(xm + r * F.math.cos(t * F.math.pi / 12), 6.98 + r * F.math.sin(t * F.math.pi / 12)) for t in range(24)], -0.05, d)
    F.icon(k, "wood", "chair", "+y", Y1 + 0.14, xm, 6.36, 1.05, 1.22)
    for sx, xe in ((-1, X0 - 0.35), (1, X1 + 0.35)):                          # 屋根（スレートの段は板の継ぎ目で）
        ze = H - 0.12
        plate("sl_b", "y", Y0 - 0.12, Y1 + 0.12, xe, ze, xm, R, -0.06, 0.10, m["slate"], P)
        n = 7
        ln = F.math.hypot(xm - xe, R - ze)
        for i in range(n):
            plate("sl_c", "y", Y0 - 0.10, Y1 + 0.10, xe, ze, xm, R, 0.06, 0.17, m["slate"], P, s0=ln * i / n, s1=ln * (i + 0.72) / n)
        for ya, yb in ((Y1 - 0.32, Y1 + 0.34), (Y0 - 0.34, Y0 + 0.32)):
            plate("copeb", "y", ya, yb + 0.012 * sx, xe - sx * -0.02, ze, xm, R, -0.12, 0.34, m["coping"], P)
        gutter("y", Y0 - 0.1, Y1 - 0.36, xe + sx * 0.1, ze + 0.0, m["trim"], P, r=0.15)
    # 越屋根（天窓）
    my0, my1, hw = Y0 + 3.0, Y1 - 3.4, 1.55
    k.box("sash", xm - hw, xm + hw, my0, my1, R - 1.0, 9.08)
    F.window(k, "+x", xm + hw, (my0 + my1) / 2, 8.02, my1 - my0 - 0.6, 0.86, 14, 1, "trim", "sky", "sky", None, bar=0.12)
    F.window(k, "+y", my1, xm, 8.42, 2.2, 0.50, 3, 1, "trim", "sky", "sky", None, fw=0.1)
    for xe in (xm - hw - 0.3, xm + hw + 0.3):
        plate("mo_b", "y", my0 - 0.3, my1 + 0.35, xe, 9.06, xm, 9.42, -0.02, 0.10, m["slate"], P)
    k.box("trim", xm - 0.22, xm + 0.22, my0 - 0.32, my1 + 0.37, 9.42, 9.6)
    # 新しい棟とのあいだの側の窓（奥の +x の壁の上だけ見える）は置かない

    # 波板の新しい棟（棟は x の向き。透ける板の天窓）
    nx0, nx1, ny0, ny1, nh, nr = X1, 47.0, 8.0, 27.5, 6.2, 7.6
    ym = (ny0 + ny1) / 2
    k.box("clad", nx0, nx1, ny0, ny1, Z0, nh)
    k.box("concrete", nx0, nx1 + 0.12, ny0 - 0.12, ny1 + 0.12, Z0, 1.0)
    wall_sheet("nw_y", P, "+y", ny1, nx0, nx1, 1.0, nh - 0.02, 0.01, 0.8, 0.08, m["clad"])
    wall_sheet("nw_x", P, "+x", nx1, ny0, ny1, 1.0, nh, 0.01, 0.8, 0.08, m["clad"])
    gable("ngable", "x", nx0 + 0.02, nx1 + 0.05, ny0, ny1, nh - 0.08, nr - 0.10, m["clad"], P)
    for ye in (ny0 - 0.4, ny1 + 0.4):
        plate("nr_b", "x", nx0, nx1 + 0.35, ye, nh - 0.10, ym, nr, 0.0, 0.10, m["newroof"], P)
        roof_sheet("nr_s", "x", nx0, nx1 + 0.35, ye, nh - 0.10, ym, nr, 0.11, 0.8, 0.09, m["newroof"], P)
    ln = F.math.hypot(ym - ny0 + 0.4, nr - nh + 0.1)
    for i in range(4):                                                        # 手前の斜面の天窓
        c = nx0 + 4.3 + i * 5.9
        plate("sk_f", "x", c - 1.15, c + 1.15, ny1 + 0.4, nh - 0.10, ym, nr, 0.05, 0.36, m["trim"], P, s0=2.4, s1=ln - 1.6)
        for j in range(3):
            q0 = 2.4 + (ln - 4.0) * j / 3 + 0.14
            plate("sk_g", "x", c - 1.0, c + 1.0, ny1 + 0.4, nh - 0.10, ym, nr, 0.3, 0.42, m["sky"], P, s0=q0, s1=q0 + (ln - 4.0) / 3 - 0.24)
    k.box("trim", nx0 + 0.35, nx1 + 0.38, ym - 0.3, ym + 0.3, nr + 0.05, nr + 0.27)
    k.box("trim", nx0 + 0.3, nx1 + 0.36, ny1 + 0.36, ny1 + 0.46, nh - 0.42, nh + 0.0)
    for y in (ny0 + 0.05, ny1 - 0.05):
        k.box("trim", nx1 - 0.12, nx1 + 0.16, y - 0.14, y + 0.16, 1.0, nh - 0.05)
    for c in (11.3, 17.75, 24.2):
        F.window(k, "+x", nx1 + 0.09, c, 2.3, 4.2, 1.7, 5, 2)

    # 集じん機（新しい棟の右の脇）と、屋根へ上がる管
    cx, cy = 49.7, 14.2
    for sx in (-1, 1):
        for sy in (-1, 1):
            k.box("steel", cx + sx * 1.05 - 0.13, cx + sx * 1.05 + 0.13, cy + sy * 1.05 - 0.13, cy + sy * 1.05 + 0.13, Z0, 4.9)
    k.box("steel", cx - 1.25, cx + 1.25, cy - 1.25, cy + 1.25, 4.75, 5.0)
    cone("cyc_c", P, cx, cy, 2.4, 5.0, 0.32, 1.25, m["duct"])
    cone("cyc_b", P, cx, cy, 5.0, 7.5, 1.35, 1.35, m["duct"])
    cone("cyc_t", P, cx, cy, 7.5, 8.1, 1.42, 0.5, m["trim"])
    cone("cyc_p", P, cx, cy, 8.0, 8.7, 0.42, 0.42, m["duct"])
    k.box("board0", cx - 0.9, cx + 0.9, cy - 0.9, cy + 0.9, Z0, 1.2)          # 木くずの箱
    k.box("post", cx - 1.0, cx + 1.0, cy + 0.88, cy + 1.0, Z0, 1.35)
    k.box("post", cx + 0.88, cx + 1.0, cy - 1.0, cy + 0.88, Z0, 1.35)
    F_pipe(P, m, (nx1 - 3.0, cy, 7.72), (cx - 1.0, cy, 7.0))

    # 長い荷台とひさし・積み出しを待つ家具
    DZ = 1.30
    k.box("concrete", nx0 + 0.9, 47.0, ny1 + 0.14, 32.0, Z0, DZ - 0.14)
    k.box("coping", nx0 + 0.85, 47.1, ny1 + 0.14, 32.12, DZ - 0.14, DZ)
    for i in range(8):
        k.wall("post", "+y", 32.0, 23.2 + i * 3.15, 23.6 + i * 3.15, 0, 0.14, 0.35, DZ - 0.2)
    for i, c in enumerate((25.6, 34.0, 42.4)):
        if i == 1:
            k.wall("steel", "+y", ny1, c - 2.2, c + 2.2, -0.05, 0.14, DZ, DZ + 3.2)
            k.wall("dark", "+y", ny1, c - 1.95, c + 1.95, -0.05, 0.16, DZ + 0.02, DZ + 2.9)
        else:
            F.shutter(k, "+y", ny1 + 0.06, c, DZ, 3.8, 2.7)
    truss_canopy(k, nx0 + 0.8, 47.3, ny1 + 0.12, 30.4, 5.0, 5.35, ())
    for x in (22.4, 29.8, 38.2, 46.6):                                       # 腕木（柱を立てず、荷台を見せる）
        k.bar("steel", (x, 30.2, 4.95), (x, ny1 + 0.1, 3.3), 0.2)
    F.wardrobe(k, 23.2, 30.9, DZ, 0, 1.2)
    F.wardrobe(k, 25.0, 30.9, DZ, 0, 1.2, "wood_hi", "wood")
    F.sofa(k, 28.4, 30.8, DZ, 0, 1.25, "fabric2", "fabric2_hi")
    F.table(k, 32.6, 30.9, DZ, 0, 1.3)
    F.chair(k, 34.9, 31.0, DZ, 0, 1.5, "wood_hi", "fabric")
    F.chair(k, 36.1, 31.0, DZ, 0, 1.5, "wood_hi", "fabric")
    F.chair(k, 37.3, 31.0, DZ, 0, 1.5, "wood_hi", "fabric")
    F.drawers(k, 39.8, 30.9, DZ, 0, 1.35, "wood_hi", "wood")
    F.bed(k, 42.6, 30.2, DZ, 0, 1.15)
    F.crate(k, 45.4, 30.8, 2.0, 1.7, 1.9, DZ)

    # 事務所（白い目地の煉瓦・寄棟）
    ox0, ox1, oy0, oy1, OH = 5.0, 17.0, 37.5, 47.0, 5.55
    k.box("brick", ox0, ox1, oy0, oy1, Z0, OH)
    k.box("concrete", ox0 - 0.09, ox1 + 0.09, oy0 - 0.09, oy1 + 0.09, Z0, 0.8)
    k.box("coping", ox0 - 0.10, ox1 + 0.10, oy0 - 0.10, oy1 + 0.10, 3.14, 3.36)
    k.box("sash_w", ox0 - 0.5, ox1 + 0.5, oy0 - 0.5, oy1 + 0.5, OH - 0.02, OH + 0.24)
    hip(k, ox0 - 0.55, ox1 + 0.55, oy0 - 0.55, oy1 + 0.55, OH + 0.24, 7.12)
    office_sides(k, ox0, ox1, oy0, oy1, (1.25, 3.72), 4, 3, 1.4, 1.4, skip=(("+y", 0, 1),))
    F.plank_door(k, "+y", oy1, 9.62, 0.5, 1.5, 2.1, "door", "sash_w")
    k.box("sash_w", 8.4, 10.9, oy1 + 0.02, oy1 + 1.2, 2.82, 3.04)
    k.box("concrete", 8.5, 10.8, oy1 + 0.09, oy1 + 1.3, Z0, 0.46)

    # 板の置き場: 土間の上に束を 2 列、奥に立て掛けた板、上屋の下の束
    k.box("slab", 23.0, 50.4, 38.6, 51.2, 0.1, Z0 + 0.02)
    for i, (x, tiers) in enumerate(((23.8, 2), (32.4, 3))):
        F.lumber(k, x, x + 7.4, 46.6, 49.8, tiers, 20 + i)
        F.lumber(k, x, x + 7.4, 41.6, 44.6, 3 if i == 0 else 2, 30 + i)
    lean_shed(k, 41.4, 50.0, 40.6, 50.2)
    F.leaning_boards(k, 23.6, 30.6, 39.2, 3.1, 7)
    F.crate(k, 34.6, 39.7, 2.4, 1.6, 1.5)
    F.handcart(k, P, m, 18.4, 34.6)
    wall_run(k, "x", 0.7, S - 0.7, 0.9)
    wall_run(k, "y", 1.3, S - 1.2, 0.9)
    F.tree(k, P, m, 3.4, 35.6, 7.2, 2.1, 3)
    F.tree(k, P, m, 3.2, 49.6, 6.4, 1.9, 6)
    k.box("soil", 11.6, 17.2, 47.5, 48.5, Z0, Z0 + 0.12)
    F.hedge(P, m, 11.7, 17.1, 47.55, 48.45, 0.95, 5)
    k.flush()


def F_pipe(P, m, a, b, r=0.34):
    from parts_industry import seg_cyl
    seg_cyl("duct", P, a, b, r, m["duct"], verts=20)
    seg_cyl("duct_d", P, (a[0], a[1], a[2] + 0.1), (a[0], a[1], a[2] - 1.2), r, m["duct"], verts=20)


def hip(k, x0, x1, y0, y1, z0, z1, mt="slate"):
    """寄棟の屋根（段を 6 つに割って、段ごとに少し浮かせる）と、棟の瓦"""
    n = 6
    d = (y1 - y0) / 2
    for i in range(n):
        a, b = d * i / n, d * (i + 1) / n
        za, zb = z0 + (z1 - z0) * i / n, z0 + (z1 - z0) * (i + 1) / n
        k.frustum(mt, (x0 + a, x1 - a, y0 + a, y1 - a), za + 0.10, (x0 + b, x1 - b, y0 + b - 0.001, y1 - b + 0.001), zb + 0.02)
        k.box(mt, x0 + a, x1 - a, y0 + a, y1 - a, za, za + 0.10)
    ym = (y0 + y1) / 2
    k.box("trim", x0 + d - 0.1, x1 - d + 0.1, ym - 0.16, ym + 0.16, z1 - 0.06, z1 + 0.08)
    for sx, ex in ((1, x0), (-1, x1)):
        for sy, ey in ((1, y0), (-1, y1)):
            k.bar("trim", (ex + sx * 0.1, ey + sy * 0.1, z0 + 0.2), (ex + sx * d, ym, z1 + 0.0), 0.24, 0.12)


def lean_shed(k, x0, x1, y0, y1):
    """板の上屋（柱 6 本・片流れの波板。手前と右が開いている）。下に板の束"""
    zf, zb = 3.5, 4.3
    for x in (x0 + 0.3, x1 - 0.3):
        for y in (y0 + 0.3, (y0 + y1) / 2, y1 - 0.5):
            k.box("post", x - 0.16, x + 0.16, y - 0.16, y + 0.16, Z0, zb - (zb - zf) * (y - y0) / (y1 - y0))
        k.bar("post", (x, y0, zb - 0.12), (x, y1 - 0.2, zf - 0.12), 0.24, 0.28)
    k.box("post", x0, x1, y0, y0 + 0.14, Z0, zb - 0.2)
    plate("shb", "x", x0 - 0.3, x1 + 0.3, y1 + 0.2, zf, y0 - 0.3, zb + 0.04, 0.02, 0.12, k.m["newroof"], k.P)
    roof_sheet("shs", "x", x0 - 0.3, x1 + 0.3, y1 + 0.2, zf, y0 - 0.3, zb + 0.04, 0.13, 0.8, 0.09, k.m["newroof"], k.P)
    F.lumber(k, x0 + 0.8, x1 - 0.8, y0 + 0.9, y0 + 4.2, 3, 41)
    F.lumber(k, x0 + 0.8, x1 - 0.8, y0 + 5.0, y1 - 1.0, 2, 42)
