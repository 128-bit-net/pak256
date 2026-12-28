"""家具工場（pak256_furniture_factory）の Blender モデル（#887。#868 の案から選ばれた案 A）。MIT License。

夏（変種 summer）と雪（winter）。2x2 タイル（52.8m 四方）の敷地を 1 枚で描き、tools/blender/cells.py でタイルごとのセルに切る。
tools/blender/run.py が読む形（CELL・ORIGIN_Y・VARIANTS・TILES・build）。描くのは同じフォルダの render_furniture_factory.py。
会社の色は無い。夜の灯り（tools/lights.py。#975）: 作業場の窓の一部（LIT_*。のこぎり屋根のガラスは 5 連のうち 2 連）、事務所の窓の一部、
荷台のひさしの作業灯（暖色）と、ひさしの上の看板。座標は敷地の北の角が原点（x = 画面の右下、y = 画面の左下、z = 上。m）。

40m の棟に、のこぎり屋根を 5 連（ガラスの上端の包みまで 9.6m）。手前に煉瓦の事務所・荷台とひさし（家具の印の看板）・板の束。
雪の変種は、形と場所を変えずに、上を向く面へ雪を足す（Kit の cap・disc・sheet は、夏には何も置かない）。
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import parts_furniture as F  # noqa: E402
from parts_furniture import S, Z0, Kit, bmat, light_window, lit, site  # noqa: E402
from parts_industry import work_lamp  # noqa: E402
from parts_industrial import plate, roof_sheet  # noqa: E402
from parts_town_a import tri_wall, ventilator  # noqa: E402

from parts_industry import split_layout, turn_site, turned_variants  # noqa: E402

CELL = 512
ORIGIN_Y = 256
VARIANTS = turned_variants(("summer", "winter"))   # 配置 1〜3 は末尾に _1〜_3
TILES = (S / 2, S / 2, 2, 2)   # run.py がタイル番号の絵も描く（tools/blender/cells.py）

LIT_SAW = {2: "warm_dim", 3: "warm_dim"}                       # のこぎり屋根のガラス（奥からの番号）。操業している区画
LIT_SIDE = {14.25: "warm", 19.75: "warm"}                      # 右の壁の窓（中心の y）
LIT_FRONT = {(1, -1.75): "warm", (1, 1.75): "warm"}            # 手前の壁の大きな窓（間、中心のずれ）
LIT_OFFICE = {("+y", 1, 1): "warm", ("+y", 1, 2): "warm", ("+y", 1, 3): "warm_dim", ("+x", 1, 1): "warm_dim", ("+x", 1, 2): "warm"}


def build(variant):
    variant, layout = split_layout(variant)
    P = site("furniture_factory", S / 2, S / 2)
    m = F.common_mats(P)
    materials(P, m)
    if variant == "winter":
        F.winter(P, m, ("yard",))
    draw(P, m, layout)
    turn_site(P, layout)
    return P


def office_sides(k, x0, x1, y0, y1, floors, nx, ny, w=1.5, h=1.75, frame="sash_w", lintel="coping", skip=()):
    """事務所の窓（+y に nx 枚、+x に ny 枚）。floors は窓の下端の高さ。skip は窓を置かない (面, 階, 番号)"""
    for fi, z in enumerate(floors):
        for side, p, a0, a1, n in (("+y", y1, x0, x1, nx), ("+x", x1, y0, y1, ny)):
            step = (a1 - a0 - 1.0) / n
            for i in range(n):
                if (side, fi, i) not in skip:
                    F.window(k, side, p, a0 + 0.5 + step * (i + 0.5), z, w, h, 2, 2, frame, lintel=lintel)
                    if (side, fi, i) in LIT_OFFICE:
                        light_window(k, side, p, a0 + 0.5 + step * (i + 0.5), z, w, h, 2, LIT_OFFICE[side, fi, i], frame)


def truss_canopy(k, x0, x1, y0, y1, zf, zb, posts, roof="canopy", tie="steel"):
    """荷台のひさし。奥 zb から手前 zf へ少し下がる板・手前の鼻隠し・柱（または腕木）"""
    k.convex(roof, [(x0, y0, zb), (x1, y0, zb), (x1, y1, zf), (x0, y1, zf), (x0, y0, zb + 0.22), (x1, y0, zb + 0.22), (x1, y1, zf + 0.22), (x0, y1, zf + 0.22)], F.QUADS)
    k.box("trim", x0 - 0.05, x1 + 0.05, y1 + 0.005, y1 + 0.16, zf - 0.12, zf + 0.30)
    n = round((x1 - x0) / 2.0)
    for i in range(1, n):       # 板の継ぎ目の押さえ
        x = x0 + (x1 - x0) * i / n
        k.bar("trim", (x, y0, zb + 0.24), (x, y1, zf + 0.24), 0.14, 0.1)
    if "snow" in k.m:          # ひさしの上の雪（押さえと鼻隠しの上まで覆う）
        k.convex("snow", [(x0 + 0.03, y0, zb + 0.18), (x1 - 0.03, y0, zb + 0.18), (x1 - 0.03, y1 + 0.13, zf + 0.17), (x0 + 0.03, y1 + 0.13, zf + 0.17),
                          (x0 + 0.12, y0, zb + 0.38), (x1 - 0.12, y0, zb + 0.38), (x1 - 0.12, y1 + 0.04, zf + 0.38), (x0 + 0.12, y1 + 0.04, zf + 0.38)], F.QUADS)
    for x in posts:
        k.box(tie, x - 0.14, x + 0.14, y1 - 0.45, y1 - 0.17, Z0, zf + 0.02)


# ---------- 組み立て ----------
def materials(P, m):
    def add(key, color, **kw):
        m[key] = bmat("fa_" + key, color, P, **kw)
    add("render", (0.60, 0.535, 0.40), rough=0.88, spec=0.16, noise=(1.4, 0.06), noise2=(0.35, 0.05, 0.35, 0.65), streak=(1.2, 0.10, True), grime=(0.18, 1.0, 2.6))
    add("canopy", (0.215, 0.255, 0.265), rough=0.6, spec=0.3, noise=(1.0, 0.07))
    add("tar", (0.150, 0.145, 0.135), rough=0.93, spec=0.14, noise=(1.0, 0.08), noise2=(0.3, 0.10, 0.4, 0.6), bump=(30, 0.2))
    m["dock"], m["dock_step"] = m["coping"].copy(), m["concrete"].copy()      # 荷台の上面と段（冬に雪を混ぜないので、名前を分ける）
    m["yard"] = F.ground("fa_yard", (0.405, 0.385, 0.345), P, panel=(4.4, 4.4), var=0.085, joint=0.74, blobs=[
        (35, 36, 18, 6, 0.50), (24.5, 40, 4.5, 14, 0.42), (49.5, 24, 4, 26, 0.38), (36, 46, 14, 7, 0.34)])


def draw(P, m, layout=0):
    k = Kit(P, m, "ff")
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
    k.cap(X1 + 0.02, X1 + 0.36, Y0 - 0.1, Y1 + 0.26, H + 0.16, 0.10, 0.02)
    # のこぎり屋根: 奥へ上る斜面と、右を向くガラス
    for i in range(N):
        a, b = X0 + st * i, X0 + st * (i + 1)
        plate(f"rb{i}", "y", Y0 - 0.15, Y1 + 0.15, a, H, b, TOP, -0.12, 0.02, m["roof"], P)
        roof_sheet(f"rs{i}", "y", Y0 - 0.15, Y1 + 0.15, a, H, b, TOP, 0.03, 0.8, 0.09, m["roof"], P)
        k.box("sash", b - 0.14, b - 0.04, Y0 + 0.3, Y1 - 0.3, H, TOP - 0.02)
        F.window(k, "+x", b, (Y0 + Y1) / 2, H + 0.42, Y1 - Y0 - 1.0, TOP - H - 0.72, 14, 2, "trim", "sky", "sky", None, bar=0.12)
        if i in LIT_SAW:
            light_window(k, "+x", b, (Y0 + Y1) / 2, H + 0.42, Y1 - Y0 - 1.0, TOP - H - 0.72, 2, LIT_SAW[i], "trim", "sky", "sky")
        k.box("trim", b - 0.5, b + 0.16, Y0 - 0.2, Y1 + 0.2, TOP - 0.04, 9.6)
        k.cap(b - 0.5, b + 0.16, Y0 - 0.2, Y1 + 0.2, 9.6, 0.13, 0.02)
        k.sheet("y", Y0 + 0.28, Y1 - 0.28, a, H, b - 0.3, H + (TOP - H) * (st - 0.3) / st, 0.12, s0=0.0 if i == 0 else 0.3)
        if i < N - 1:
            k.box("steel", b + 0.10, b + 0.62, Y0 - 0.1, Y1 + 0.1, H - 0.02, H + 0.22)
            k.cap(b + 0.06, b + 0.72, Y0 + 0.28, Y1 - 0.28, H + 0.22, 0.15, 0.0)     # 谷の樋にたまる雪
        for ya, yb in ((Y1 - 0.3, Y1 - 0.002), (Y0 + 0.002, Y0 + 0.3)):
            tri_wall(f"tri{i}", P, a, b - 0.15, H, TOP - 0.05, ya, yb, m["render"])
        for ya, yb in ((Y1 - 0.34, Y1 + 0.28), (Y0 - 0.28, Y0 + 0.34)):
            plate(f"verge{i}", "y", ya, yb, a + 0.02, H, b - 0.02, TOP, -0.10, 0.18, m["coping"], P)
            if "snow" in m:
                plate(f"verge_snow{i}", "y", ya + 0.03, yb - 0.03, a + 0.06, H, b - 0.06, H + (TOP - H) * (st - 0.06) / st, 0.10, 0.285, m["snow"], P)
        # 妻の丸い換気口（ガラリ）
        c = b - 2.0
        k.prism("coping", "+y", Y1, [(c + 0.62 * F.math.cos(t * F.math.pi / 8), H + 0.86 + 0.62 * F.math.sin(t * F.math.pi / 8)) for t in range(16)], -0.05, 0.10)
        k.prism("steel", "+y", Y1, [(c + 0.42 * F.math.cos(t * F.math.pi / 8), H + 0.86 + 0.42 * F.math.sin(t * F.math.pi / 8)) for t in range(16)], -0.05, 0.14)
    for i, vx, vy in ((0, 10.4, 12.0), (1, 18.0, 21.0), (2, 26.2, 12.0), (3, 34.2, 21.0), (4, 42.0, 12.0)):
        vz = H + (TOP - H) * (vx - X0 - st * i) / st - 0.12
        ventilator(P, vx, vy, vz, m["trim"], m["coping"], m["dark"], r=0.42, h=0.85)
        k.disc(vx, vy, vz + 1.05, 0.55, 0.14)
    # 窓: +y の左の 2 間は大きな鋼の窓、右の 3 間は荷台の戸口
    for i in range(2):
        for d in (-1.75, 1.75):
            F.window(k, "+y", Y1, X0 + st * (i + 0.5) + d, 2.1, 2.5, 3.5, 3, 4)
            if (i, d) in LIT_FRONT:
                light_window(k, "+y", Y1, X0 + st * (i + 0.5) + d, 2.1, 2.5, 3.5, 4, LIT_FRONT[i, d], nx=3)
    for c in (8.95, 14.25, 19.75, 25.0):
        F.window(k, "+x", X1, c, 1.95, 3.1, 2.35, 4, 3)
        if c in LIT_SIDE:
            light_window(k, "+x", X1, c, 1.95, 3.1, 2.35, 3, LIT_SIDE[c], nx=4)
    # 右の壁の看板（椅子・机・洋服だんす）
    k.wall("wood", "+x", X1, 8.4, 25.6, 0.0, 0.30, 4.72, 6.10)
    k.cap(X1 + 0.02, X1 + 0.32, 8.4, 25.6, 6.10, 0.11, 0.0)
    for name, c, w in (("sofa", 23.2, 2.3), ("chair", 19.6, 1.1), ("table", 16.6, 2.0), ("wardrobe", 13.6, 1.2), ("bed", 10.6, 2.4)):
        F.icon(k, "cream", name, "+x", X1 + 0.30, c, 4.90, w, 1.05)

    # 荷台（高さ 1.1m）・戸口 3 つ・ひさし・積み出しを待つ家具
    DZ = 1.30
    k.box("concrete", 22.5, 46.9, Y1 + 0.26, 33.2, Z0, DZ - 0.14)
    k.box("dock", 22.4, 47.0, Y1 + 0.26, 33.32, DZ - 0.14, DZ)
    k.cap(22.4, 47.0, 32.66, 33.32, DZ, 0.10)                                # 荷台の雪はひさしの外の縁だけ（家具の足元と、ひさしの下は雪が無い）
    k.cap(45.2, 47.0, 31.3, 32.74, DZ, 0.09, 0.03)
    for i in range(8):                                                       # 荷台の当て木
        k.wall("post", "+y", 33.2, 23.6 + i * 3.1, 24.0 + i * 3.1, 0, 0.14, 0.35, DZ - 0.2)
    for j in range(4):                                                       # 段
        k.box("dock_step", 20.9 + 0.4 * j, 22.5, 29.8, 32.2, Z0 + 0.27 * j, Z0 + 0.27 * (j + 1))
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
    for x in (28.2, 43.8):                                                   # 夜の作業灯（ひさしの鼻隠しの面。看板の両脇に 1 つずつ）
        work_lamp(P, x, 31.24, 5.02)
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
    k.wall(lit(k, "cream", "white"), "+y", 30.56, 30.0, 42.0, 0.03, 0.062, 5.55, 7.65)      # 夜は看板の地が光り、家具の印が影になる
    k.cap(29.4, 42.6, 30.28, 30.62, 8.10, 0.14, 0.0)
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
    k.cap(ox0 + t - 0.03, ox1 - t + 0.03, oy0 + t - 0.03, oy1 - t + 0.03, z0 + 0.06, 0.12, 0.0)
    for a0, a1, b0, b1 in ((ox0 - 0.08, ox1 + 0.08, oy0 - 0.08, oy0 + t), (ox0 - 0.08, ox1 + 0.08, oy1 - t, oy1 + 0.08),
                           (ox0 - 0.08, ox0 + t, oy0 + t - 0.1, oy1 - t + 0.1), (ox1 - t, ox1 + 0.08, oy0 + t - 0.1, oy1 - t + 0.1)):
        k.cap(a0, a1, b0, b1, z1, 0.10 if a1 - a0 > 2 else 0.095)
    k.box("trim", 10.0, 13.4, 38.6, 41.4, z0 + 0.06, z0 + 0.36)               # 階段室の明かり取り
    k.frustum("sky", (10.15, 13.25, 38.75, 41.25), z0 + 0.36, (10.9, 12.5, 39.5, 40.5), z0 + 0.62)
    k.box("trim", 16.6, 18.2, 37.4, 38.8, z0 + 0.06, z0 + 0.7)
    k.cap(16.6, 18.2, 37.4, 38.8, z0 + 0.7, 0.14)
    office_sides(k, ox0, ox1, oy0, oy1, (1.45, 4.45), 5, 3, skip=(("+y", 0, 2),))
    F.plank_door(k, "+y", oy1, 14.0, 0.62, 1.7, 2.3, "door", "sash_w", "glass_hi")
    k.box("coping", 12.5, 15.5, oy1 + 0.02, oy1 + 1.35, 3.12, 3.36)
    k.cap(12.5, 15.5, oy1 + 0.04, oy1 + 1.35, 3.36, 0.14)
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
    if layout:
        back_factory(k, P)
        back_office(k)
        back_yard(k)
    k.flush()


# ---------- 回した向き（配置 1〜3）だけで見える裏の面（#1431）。配置 0 では作らない ----------
def back_window(k, side, p, a, z, w, h, nx, ny, name=None, frame="sash", lintel=None):
    """窓と、name があれば夜の灯り"""
    F.window(k, side, p, a, z, w, h, nx, ny, frame, lintel=lintel)
    if name:
        light_window(k, side, p, a, z, w, h, ny, name, frame, nx=nx)


def awning(k, side, p, a, w, z, out):
    """戸口の上の小さなひさし（板・鼻隠し・腕木。冬は雪）"""
    k.wall("canopy", side, p, a - w / 2, a + w / 2, -0.02, out, z, z + 0.2)
    k.wall("trim", side, p, a - w / 2 - 0.05, a + w / 2 + 0.05, out, out + 0.14, z - 0.1, z + 0.27)
    s = 1 if side[0] == "+" else -1
    for u in (a - w / 2 + 0.25, a + w / 2 - 0.25):
        ends = [(u, p + s * d, h) if side[1] == "y" else (p + s * d, u, h) for d, h in ((out - 0.15, z), (0.05, z - 0.95))]
        k.bar("steel", *ends, 0.14)
    d = sorted((p, p + s * (out + 0.12)))
    xy = (a - w / 2, a + w / 2, *d) if side[1] == "y" else (*d, a - w / 2, a + w / 2)
    k.cap(*xy, z + 0.2, 0.18)


def back_factory(k, P):
    """工場の棟の裏: -y（のこぎりの妻が並ぶ長い面）と -x（軒の面）"""
    X0, X1, Y0, Y1, H, st = 6.0, 46.0, 6.0, 28.0, 6.75, 8.0
    # -y: 付け柱・妻の換気口・窓・裏の搬入口
    for i in range(6):
        c = min(max(X0 + st * i, X0 + 0.34), X1 - 0.34)
        k.wall("brick", "-y", Y0, c - 0.42, c + 0.42, -0.1, 0.24, 1.42, H - 0.02)
    for i in range(5):
        c = X0 + st * (i + 1) - 2.0
        for mt, r, d in (("coping", 0.62, 0.10), ("steel", 0.42, 0.14)):
            k.prism(mt, "-y", Y0, [(c + r * F.math.cos(t * F.math.pi / 8), H + 0.86 + r * F.math.sin(t * F.math.pi / 8)) for t in range(16)], -0.05, d)
    for x, name in ((8.25, None), (11.75, None), (24.25, "warm"), (27.75, "warm"), (32.4, None), (40.25, "warm_dim"), (43.75, None)):
        back_window(k, "-y", Y0, x, 2.1, 2.5, 3.5, 3, 4, name)
    F.shutter(k, "-y", Y0 - 0.17, 18.0, Z0, 4.0, 3.5)
    awning(k, "-y", Y0, 18.0, 5.8, 4.75, 1.7)
    k.box("concrete", 15.6, 20.4, 3.9, Y0 - 0.1, Z0, Z0 + 0.10)
    for x in (15.5, 20.5):                                                   # 戸口の両脇の車止め
        k.rod("trim", x, 4.0, Z0, 1.25, 0.16, n=10)
    work_lamp(P, 18.0, Y0 - 1.94, 4.86)
    # 集塵機: 壁の上の太い管で木くずを集め、サイクロンで落として下の箱に受ける
    cx, cy, zd = 36.6, 3.7, 6.2
    k.box("trim", 23.0, cx - 0.9, Y0 - 0.80, Y0 - 0.26, zd - 0.27, zd + 0.27)
    k.cap(23.0, cx - 0.9, Y0 - 0.80, Y0 - 0.26, zd + 0.27, 0.10, 0.02)
    for x in (23.0, 26.0, 30.0, 34.0):                                       # 管の継ぎ目と受け
        k.box("steel", x - 0.09, x + 0.09, Y0 - 0.86, Y0 - 0.02, zd - 0.33, zd + 0.33)
    for x in (22.95, 30.0):                                                  # 壁の中の機械から上がる枝管
        k.box("trim", x - 0.21, x + 0.21, Y0 - 0.68, Y0 - 0.26, 2.0, zd - 0.2)
        k.box("steel", x - 0.27, x + 0.27, Y0 - 0.74, Y0 - 0.02, 1.75, 2.1)
    k.bar("trim", (cx - 1.0, Y0 - 0.53, zd), (cx - 0.35, cy + 0.6, zd), 0.54)
    k.rod("trim", cx, cy, 4.9, 7.3, 1.25, n=24)
    k.rod("trim", cx, cy, 2.5, 4.9, 0.32, 1.25, n=24)
    for z in (4.86, 7.22):
        k.rod("steel", cx, cy, z, z + 0.16, 1.33, n=24)
    k.disc(cx, cy, 7.38, 1.28, 0.16)
    k.rod("trim", cx, cy, 7.3, 8.2, 0.45)
    k.rod("steel", cx, cy, 8.2, 8.36, 0.68)
    k.disc(cx, cy, 8.36, 0.66, 0.13)
    for sx in (-1, 1):
        for sy in (-1, 1):
            k.box("steel", cx + sx * 1.12 - 0.09, cx + sx * 1.12 + 0.09, cy + sy * 1.12 - 0.09, cy + sy * 1.12 + 0.09, Z0, 5.0)
        k.bar("steel", (cx + sx * 1.12, cy - 1.12, 2.4), (cx + sx * 1.12, cy + 1.12, 4.6), 0.10)
        k.bar("steel", (cx - 1.12, cy + sx * 1.12, 2.4), (cx + 1.12, cy + sx * 1.12, 4.6), 0.10)
    k.box("shutter", cx - 0.95, cx + 0.95, cy - 0.95, cy + 0.95, Z0 + 0.1, 1.55)
    k.frustum("board2", (cx - 0.85, cx + 0.85, cy - 0.85, cy + 0.85), 1.5, (cx - 0.2, cx + 0.2, cy - 0.2, cy + 0.2), 2.05)
    # -x: 付け柱・軒の帯と樋・窓・通用の大戸
    for c in (Y0 + 0.35, 11.5, 17.0, 22.5, Y1 - 0.42):
        k.wall("brick", "-x", X0, c - 0.42, c + 0.42, -0.1, 0.24, 1.42, H - 0.02)
    k.wall("brick", "-x", X0, Y0, Y1, -0.1, 0.17, H - 0.62, H - 0.10)
    k.wall("steel", "-x", X0, Y0 - 0.1, Y1 + 0.1, 0.0, 0.42, H - 0.12, H + 0.10)
    k.cap(X0 - 0.42, X0 - 0.02, Y0 - 0.1, Y1 + 0.1, H + 0.10, 0.12, 0.02)
    for c in (11.5, 22.5):                                                   # たて樋
        k.wall("steel", "-x", X0, c - 0.12, c + 0.12, 0.22, 0.44, Z0, H - 0.1)
    for c, name in ((8.95, None), (19.75, "warm"), (25.0, "warm")):
        back_window(k, "-x", X0, c, 1.95, 3.1, 2.9, 4, 3, name)
    F.plank_door(k, "-x", X0 - 0.17, 14.25, Z0, 3.2, 3.2, "door", "sash_w", "glass_hi")
    awning(k, "-x", X0, 14.25, 4.4, 4.2, 1.4)
    k.box("concrete", 4.6, X0 - 0.1, 12.3, 16.2, Z0, Z0 + 0.10)


def back_office(k):
    """事務所の裏: -x（外階段と 2 階の戸）と -y（裏口）"""
    ox0, ox1, oy0, oy1 = 7.0, 21.0, 35.0, 46.0
    ys = [oy0 + 0.5 + 10.0 / 3 * (i + 0.5) for i in range(3)]
    xs = [ox0 + 0.5 + 2.6 * (i + 0.5) for i in range(5)]
    on = {("-x", 1, 1): "warm", ("-x", 0, 2): "warm_dim", ("-y", 1, 1): "warm", ("-y", 1, 2): "warm_dim", ("-y", 0, 4): "warm"}
    for fi, z in enumerate((1.45, 4.45)):
        for side, p, cs in (("-x", ox0, ys), ("-y", oy0, xs)):
            for i, a in enumerate(cs):
                if (side, fi, i) not in (("-x", 1, 0), ("-x", 0, 1), ("-y", 0, 2)):
                    back_window(k, side, p, a, z, 1.5, 1.75, 2, 2, on.get((side, fi, i)), "sash_w", "coping")
    # 裏口
    F.plank_door(k, "-y", oy0 - 0.09, xs[2], Z0 + 0.2, 1.5, 2.3, "door", "sash_w", "glass_hi")
    k.box("concrete", xs[2] - 1.1, xs[2] + 1.1, oy0 - 1.2, oy0 - 0.05, Z0, Z0 + 0.2)
    k.box("coping", xs[2] - 1.3, xs[2] + 1.3, oy0 - 1.15, oy0 - 0.02, 3.12, 3.36)
    k.cap(xs[2] - 1.3, xs[2] + 1.3, oy0 - 1.15, oy0 - 0.02, 3.36, 0.14)
    # 鉄の外階段: 2 階の戸の前の踊り場から +y の側へ下りる
    zl, xa, xb, y0, y1, y2 = 3.98, 5.65, 6.85, 36.1, 38.3, 43.6
    F.plank_door(k, "-x", ox0 - 0.02, ys[0], zl, 1.2, 2.1, "door", "sash_w", "glass_hi")
    k.box("steel", xa, xb + 0.05, y0, y1, zl - 0.16, zl)
    k.cap(xa, xb, y0, y1, zl, 0.10)
    n = 12
    for i in range(n):
        y, z = y1 + (y2 - y1) * i / n, zl - (zl - Z0) * (i + 1) / (n + 1)
        k.box("trim", xa + 0.05, xb - 0.05, y, y + (y2 - y1) / n + 0.04, z - 0.10, z)
    for x in (xa, xb):
        k.bar("steel", (x, y1, zl - 0.15), (x, y2, Z0 + 0.1), 0.10, 0.30)
    k.bar("steel", (xa, y1, zl + 1.0), (xa, y2, Z0 + 1.2), 0.10)             # 手すり
    k.box("steel", xa - 0.05, xa + 0.05, y0, y1, zl + 0.95, zl + 1.05)
    k.box("steel", xa, xb, y0 - 0.05, y0 + 0.05, zl + 0.95, zl + 1.05)
    for y in (y0, (y0 + y1) / 2, y1):
        k.box("steel", xa - 0.05, xa + 0.05, y - 0.05, y + 0.05, zl, zl + 1.0)
    for i in range(1, 4):
        y, z = y1 + (y2 - y1) * i / 3, zl + (Z0 + 0.2 - zl) * i / 3
        k.box("steel", xa - 0.05, xa + 0.05, y - 0.05, y + 0.05, z - 0.1, z + 1.0)
    for y in (y0 + 0.1, y1 - 0.1):
        k.box("steel", xa, xa + 0.16, y - 0.08, y + 0.08, Z0, zl - 0.1)
    for a in (oy0 + 0.25, oy1 - 0.25):                                       # たて樋
        k.wall("steel", "-x", ox0, a - 0.10, a + 0.10, 0.09, 0.28, Z0, 6.5)


def crate_back(k, x, y, w, d, h):
    """F.crate の木枠（表の 2 面にだけ付く）を、裏の 2 面にも付ける"""
    x0, x1, y0, y1, z1, t = x - w / 2, x + w / 2, y - d / 2, y + d / 2, Z0 + h, 0.2
    for a0, a1, side, p in ((x0, x1, "-y", y0), (y0, y1, "-x", x0)):
        k.wall("crate_hi", side, p, a0, a1, 0, 0.05, Z0 + 0.12, Z0 + 0.12 + t)
        k.wall("crate_hi", side, p, a0, a1, 0, 0.05, z1 - t, z1)
        for a in (a0, a1 - t) if a1 - a0 < 2 else (a0, (a0 + a1 - t) / 2, a1 - t):
            k.wall("crate_hi", side, p, a, a + t, 0, 0.04, Z0 + 0.12 + t, z1 - t)


def back_yard(k):
    """裏の通路の置き物、元からある木枠の荷と看板の背面"""
    for c in ((30.2, 37.4, 2.8, 2.2, 2.3), (33.6, 37.6, 2.4, 2.0, 1.6), (41.0, 37.2, 3.0, 2.2, 1.7), (49.6, 17.4, 2.2, 2.4, 2.0), (49.4, 20.6, 1.8, 2.0, 1.3)):
        crate_back(k, *c)
    for c in ((22.9, 3.6, 2.0, 1.8, 1.6), (3.9, 9.6, 2.0, 2.2, 1.7)):
        F.crate(k, *c)
        crate_back(k, *c)
    F.lumber(k, 7.6, 13.6, 2.4, 4.9, 2, 11, strips=3)
    F.lumber(k, 25.6, 31.4, 2.6, 4.8, 1, 12, strips=3)
    F.lumber(k, 2.3, 4.9, 19.0, 25.4, 2, 13, strips=6)
    for x, y in ((41.2, 4.6), (42.2, 4.5), (41.7, 3.7)):                     # 塗料・接着剤のドラム缶
        k.rod("door", x, y, Z0, Z0 + 1.0, 0.43)
        for z in (0.33, 0.66):
            k.rod("trim", x, y, Z0 + z - 0.03, Z0 + z + 0.03, 0.46)
        k.rod("trim", x, y, Z0 + 1.0, Z0 + 1.04, 0.38)
        k.disc(x, y, Z0 + 1.04, 0.44, 0.13)
    # ひさしの上の看板の背面: 枠と桟
    for z in (5.12, 6.5, 7.86):
        k.wall("post", "-y", 30.30, 29.4, 42.6, 0, 0.09, z, z + 0.22)
    for i in range(6):
        x = 29.4 + 2.596 * i
        k.wall("post", "-y", 30.30, x, x + 0.22, 0, 0.13, 5.10, 8.08)


def wall_run(k, axis, a0, a1, p, h=1.75):
    """敷地の奥の煉瓦の塀（厚さ 0.35m）・笠石・4.4m ごとの控え柱"""
    def b(mt, u0, u1, d0, d1, z0, z1):
        k.box(mt, *((u0, u1, p + d0, p + d1) if axis == "x" else (p + d0, p + d1, u0, u1)), z0, z1)
    n = round((a1 - a0) / 4.4)
    b("brick", a0, a1, -0.17, 0.17, Z0, h)
    b("coping", a0 - 0.02, a1 + 0.02, -0.26, 0.26, h, h + 0.16)
    b2 = (lambda u0, u1, d, z: k.cap(u0, u1, p - d, p + d, z)) if axis == "x" else (lambda u0, u1, d, z: k.cap(p - d, p + d, u0, u1, z))
    b2(a0, a1, 0.26, h + 0.16)
    for i in range(1, n + 1):
        c = a0 + (a1 - a0) * i / n - (0.2 if i == n else 0)
        b("brick", c - 0.3, c + 0.3, -0.30, 0.30, Z0, h + 0.2)
        b("coping", c - 0.38, c + 0.38, -0.38, 0.38, h + 0.2, h + 0.38)
        b2(c - 0.38, c + 0.38, 0.38, h + 0.38)
