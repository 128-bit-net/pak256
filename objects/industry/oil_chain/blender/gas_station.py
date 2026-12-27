"""給油所（1x1 タイル。#1087。案は #1073）の Blender モデル。MIT License。

tools/blender/run.py が読む（docs/blender-art.md の「モデルの決まり」）。描くのは render_gas_station_a.py・render_gas_station_b.py。
変種: old_summer・old_winter（案 A。1930 年代。瓦の寄棟の店から、道の側へ屋根が張り出し、丸い球の載った給油機 2 台）、
new_summer・new_winter（案 B。1970 年代以降。大きな平屋根の下に給油機 4 台、奥にガラスの店、道に向けた看板の塔）。
看板はしずくの印だけ（会社の名前・商標は入れない）。
4 向き（#1430）: 配置 1〜3 で見える -x と -y の面の作り込みは back_sides。配置 0 では置かない。
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import parts_oil as O  # noqa: E402
from parts_oil import F, Z0  # noqa: E402
from parts_industry import light_mat, site  # noqa: E402

CELL = 256
ORIGIN_Y = 192
S = 26.4
VARIANTS = ("old_summer", "old_winter", "new_summer", "new_winter")
TILES = (S / 2, S / 2, 1, 1)


def build(variant, back=False):
    era, _, season = variant.partition("_")
    P = site("gas_station", S / 2, S / 2)
    m = O.oil_mats(P)
    add(m, P)
    if season == "winter":
        O.winter(P, m, ("side",))
        F.snowy(m["tile"], P, 0.0)
    k = O.Kit(P, m, "gs")
    (old if era == "old" else new)(k, P, m)
    if back:                                   # 配置 0 では見えないので置かない（今の絵と画素まで同じにする）
        back_sides(k, era)
    k.flush()
    return P


def add(m, P):
    def b(key, color, **kw):
        m[key] = O.bmat("gs_" + key, color, P, **kw)
    m["apron"] = F.ground("gs_apron", (0.375, 0.365, 0.335), P, panel=(3.3, 3.3), var=0.05, joint=0.78, dirt=(0.150, 0.140, 0.125), noise_=(2.6, 0.06), blobs=[(13, 17, 8, 3.0, 0.45), (13, 22, 9, 2.4, 0.3)])
    m["tarmac"] = F.ground("gs_tarmac", (0.130, 0.130, 0.134), P, dirt=(0.075, 0.074, 0.074), noise_=(3.0, 0.09), big=0.06, blobs=[(10, 14, 6, 2, 0.5), (17, 14, 6, 2, 0.5), (13, 20, 8, 2, 0.4)])
    m["side"] = F.ground("gs_side", (0.40, 0.37, 0.315), P, panel=(1.65, 1.65), var=0.06, joint=0.80)
    b("plaster", (0.70, 0.66, 0.56), rough=0.85, spec=0.18, noise=(1.6, 0.03), streak=(1.2, 0.05, True), grime=(0.14, 0.2, 1.2))
    b("tile", (0.335, 0.125, 0.078), rough=0.8, spec=0.2, noise=(2.4, 0.10))
    b("tile_d", (0.165, 0.058, 0.040), rough=0.85, spec=0.15, noise=(2.4, 0.08))
    b("enamel_r", (0.52, 0.060, 0.040), rough=0.3, spec=0.5)
    b("enamel_w", (0.72, 0.71, 0.67), rough=0.35, spec=0.45)
    b("globe", (0.80, 0.77, 0.66), rough=0.3, spec=0.5)
    b("green", (0.045, 0.170, 0.120), rough=0.45, spec=0.35)
    b("canopy", (0.70, 0.70, 0.68), rough=0.5, spec=0.3, noise=(1.0, 0.02))
    b("band_r", (0.040, 0.205, 0.215), rough=0.4, spec=0.4)
    b("band_y", (0.66, 0.30, 0.070), rough=0.4, spec=0.4)
    b("soffit", (0.60, 0.60, 0.58), rough=0.6, spec=0.2)
    b("unit", (0.44, 0.455, 0.45), rough=0.55, spec=0.3, noise=(1.5, 0.05))
    b("panel", (0.44, 0.45, 0.44), rough=0.55, spec=0.3, noise=(1.2, 0.04))
    for i, c in enumerate(((0.62, 0.18, 0.10), (0.70, 0.55, 0.16), (0.16, 0.34, 0.42), (0.66, 0.63, 0.54))):
        b(f"goods{i}", c, rough=0.7, spec=0.2)
    m["pane"] = light_mat(F.pane_mat("gs_pane", alpha=0.10), "warm_dim")      # 店のガラスは全部灯す（奥の棚は、灯りの下に薄く残る）
    b("paper", (0.72, 0.62, 0.44), rough=0.9, spec=0.1)
    F.lit_paper(m["paper"], 0.28)
    b("dry", (0.46, 0.44, 0.40), rough=0.82, spec=0.2, noise=(3, 0.05))      # 屋根の下の島（冬も雪を載せない）


# ---------- 給油機 ----------
def pump_old(k, x, y):
    """1930 年代の給油機: 丸みのある赤い胴、白い文字盤、上に乳白色の球、横のホース"""
    k.lathe("dark", (x, y, Z0 + 0.15), ((0.50, 0.0), (0.50, 0.16), (0.0, 0.16)), n=16)
    k.lathe("enamel_r", (x, y, Z0 + 0.3), ((0.44, 0.0), (0.40, 0.14), (0.38, 1.30), (0.44, 1.42), (0.44, 2.02), (0.30, 2.18), (0.0, 2.2)), n=20)
    for side, p in (("+y", y + 0.40), ("+x", x + 0.40)):
        a = x if side == "+y" else y
        k.wall("enamel_w", side, p, a - 0.27, a + 0.27, -0.12, 0.08, Z0 + 1.72, Z0 + 2.26)
        k.wall("dark", side, p, a - 0.05, a + 0.05, 0.07, 0.095, Z0 + 1.92, Z0 + 2.14)
    g = [(0.0, 0.0), (0.16, 0.02), (0.30, 0.14), (0.38, 0.36), (0.30, 0.60), (0.16, 0.72), (0.0, 0.75)]
    k.lathe(F.lit(k, "globe", "warm"), (x, y, Z0 + 2.48), g, n=18)
    k.tube("dark", ((x + 0.42, y + 0.2, Z0 + 1.7), (x + 0.75, y + 0.35, Z0 + 1.5), (x + 0.75, y + 0.35, Z0 + 0.7), (x + 0.42, y + 0.3, Z0 + 0.9)), 0.075, 8)


def pump_new(k, x, y, mt="band_r"):
    """1970 年代以降の給油機: 四角い箱、上に色の帯、両側に計器と 2 本のホース（ホースは y の両側）"""
    k.box("panel", x - 0.55, x + 0.55, y - 0.36, y + 0.36, Z0 + 0.18, Z0 + 1.30)
    k.box("enamel_w", x - 0.55, x + 0.55, y - 0.36, y + 0.36, Z0 + 1.30, Z0 + 1.98)
    k.box(mt, x - 0.60, x + 0.60, y - 0.41, y + 0.41, Z0 + 1.98, Z0 + 2.32)
    k.wall("dark", "+y", y + 0.36, x - 0.38, x + 0.38, 0, 0.03, Z0 + 1.42, Z0 + 1.84)
    k.wall(F.lit(k, "glass_lo", "entrance"), "+y", y + 0.36, x - 0.36, x + 0.36, 0, 0.04, Z0 + 1.44, Z0 + 1.82)      # 計器の窓
    k.wall(mt, "+y", y + 0.36, x - 0.55, x + 0.55, 0, 0.02, Z0 + 0.62, Z0 + 0.82)
    k.wall("dark", "+x", x + 0.55, y - 0.2, y + 0.2, 0, 0.05, Z0 + 0.9, Z0 + 1.5)
    k.tube("dark", ((x + 0.62, y + 0.1, Z0 + 1.6), (x + 0.92, y + 0.22, Z0 + 1.6), (x + 0.92, y + 0.22, Z0 + 0.55), (x + 0.62, y + 0.25, Z0 + 0.95)), 0.07, 8)


def island(k, x0, x1, y0, y1, mt="coping"):
    k.box(mt, x0, x1, y0, y1, Z0, Z0 + 0.18)
    for x in (x0 - 0.02, x1 - 0.23):
        k.box("guard", x, x + 0.25, y0 - 0.01, y1 + 0.01, Z0, Z0 + 0.19)


def hip_roof(k, x0, x1, y0, y1, z, rise, o=0.6, step=0.5):
    """寄棟の瓦屋根。瓦の段を、少しずつ小さい台を重ねて形で出す（棟は長い辺の向き）"""
    x0, x1, y0, y1 = x0 - o, x1 + o, y0 - o, y1 + o
    half = min(x1 - x0, y1 - y0) / 2
    k.box("trim" if "snow" in k.m else "tile_d", x0, x1, y0, y1, z - 0.18, z)
    n = round(half / step)
    for i in range(n):
        a, b = half * i / n, half * (i + 1) / n
        za, zb = z + rise * i / n, z + rise * (i + 1) / n
        e = 0.0 if i == 0 else 0.06
        for mt, dz, q in ((("tile", 0.12, 0.0),) if "snow" not in k.m else (("tile", 0.10, 0.0), ("snow", 0.26, 0.05))):
            k.frustum(mt, (x0 + a - e + q, x1 - a + e - q, y0 + a - e + q, y1 - a + e - q), za + (0.0 if mt == "tile" else 0.04),
                      (x0 + b, x1 - b, y0 + min(b, half - 0.02), y1 - min(b, half - 0.02)), zb + dz)
        if "snow" not in k.m:      # 段の下の影の線
            k.box("tile_d", x0 + a - e + 0.02, x1 - a + e - 0.02, y0 + a - e + 0.02, y1 - a + e - 0.02, za - 0.03, za + 0.02)
    if "snow" not in k.m:
        k.box("tile_d", x0 + half - 0.1, x1 - half + 0.1, (y0 + y1) / 2 - 0.16, (y0 + y1) / 2 + 0.16, z + rise + 0.02, z + rise + 0.24)


def drop_sign(k, x, y, h, r=1.0, mt="enamel_w", mark="enamel_r", pole="enamel_w", base=0.25):
    """道に向けた丸い看板（しずくの印。両面のうち見える 2 面のために、+y と +x に 1 枚ずつの箱形にする）"""
    k.rod(pole, x, y, Z0, Z0 + h - 0.1, 0.13, n=12)
    k.box("coping", x - 0.45, x + 0.45, y - 0.45, y + 0.45, Z0, Z0 + base)
    lit = F.lit(k, mt, "white")
    k.box("trim", x - r - 0.08, x + r + 0.08, y - 0.30, y + 0.24, Z0 + h - 0.08, Z0 + h + 2 * r + 0.08)
    k.wall(lit, "+y", y + 0.24, x - r + 0.06, x + r - 0.06, 0, 0.03, Z0 + h + 0.06, Z0 + h + 2 * r - 0.06)
    O.drop(k, mark, "+y", y + 0.27, x, Z0 + h + 0.22, 2 * r - 0.44, 0, 0.04)


# ---------- 案 A: 1930 年代 ----------
def old(k, P, m):
    k.box("apron", 0, S, 0, S, 0, Z0)
    k.box("side", 0.02, S - 0.02, 0.02, 4.0, 0.1, Z0 + 0.02)
    x0, x1, y0, y1, h = 5.0, 15.4, 4.6, 11.0, 3.5
    k.box("brick", x0 - 0.06, x1 + 0.06, y0 - 0.06, y1 + 0.06, Z0, Z0 + 0.95)
    k.box("coping", x0 - 0.1, x1 + 0.1, y0 - 0.1, y1 + 0.1, Z0 + 0.95, Z0 + 1.07)
    k.box("plaster", x0, x1, y0, y1, Z0 + 1.0, Z0 + h)
    # 店の窓と戸
    for a, w, lit in ((x0 + 2.0, 2.4, "warm"), (x1 - 2.0, 2.4, "warm")):
        F.window(k, "+y", y1, a, Z0 + 1.3, w, 1.6, 3, 2, frame="green")
        F.light_window(k, "+y", y1, a, Z0 + 1.3, w, 1.6, 2, lit, frame="green", nx=3)
    a = (x0 + x1) / 2
    k.wall("green", "+y", y1, a - 0.75, a + 0.75, 0, 0.12, Z0 + 0.1, Z0 + 2.75)
    k.wall(F.lit(k, "glass_hi", "entrance"), "+y", y1, a - 0.48, a + 0.48, 0, 0.14, Z0 + 1.35, Z0 + 2.45)
    k.wall("concrete", "+y", y1, a - 1.0, a + 1.0, 0, 0.8, Z0, Z0 + 0.12)
    F.window(k, "+x", x1, y0 + 1.7, Z0 + 1.4, 1.5, 1.4, 2, 2, frame="green")
    k.wall("enamel_r", "+x", x1, y1 - 2.0, y1 - 0.8, 0.0, 0.08, Z0 + 1.45, Z0 + 2.65)      # 琺瑯の板の看板（しずく）
    O.drop(k, "enamel_w", "+x", x1 + 0.08, y1 - 1.4, Z0 + 1.6, 0.9, 0, 0.03)
    hip_roof(k, x0, x1, y0, y1, Z0 + h, 2.7)
    k.box("brick", x0 + 1.6, x0 + 2.5, y0 + 1.2, y0 + 2.1, Z0 + h, Z0 + h + 3.4)            # 暖炉の煙突
    k.box("coping", x0 + 1.5, x0 + 2.6, y0 + 1.1, y0 + 2.2, Z0 + h + 3.4, Z0 + h + 3.6)
    k.cap(x0 + 1.5, x0 + 2.6, y0 + 1.1, y0 + 2.2, Z0 + h + 3.6, 0.12)
    # 張り出しの屋根（煉瓦の柱 2 本）。下に給油機
    cx0, cx1, cy1 = 6.4, 14.0, 18.6
    for x in (cx0 + 0.5, cx1 - 0.5):
        k.box("brick", x - 0.5, x + 0.5, cy1 - 1.2, cy1 - 0.2, Z0, Z0 + 1.5)
        k.box("coping", x - 0.56, x + 0.56, cy1 - 1.26, cy1 - 0.14, Z0 + 1.5, Z0 + 1.64)
        k.box("plaster", x - 0.3, x + 0.3, cy1 - 1.0, cy1 - 0.4, Z0 + 1.6, Z0 + h)
    k.box("plaster", cx0, cx1, y1 + 0.02, cy1, Z0 + h - 0.35, Z0 + h - 0.05)
    hip_roof(k, cx0, cx1, y1 - 2.6, cy1, Z0 + h, 1.9, o=0.5)
    O.lamp(k, (cx0 + cx1) / 2 - 1.6, cy1 + 0.04, Z0 + h - 0.24)
    O.lamp(k, (cx0 + cx1) / 2 + 1.6, cy1 + 0.04, Z0 + h - 0.24)
    island(k, 7.8, 13.0, 20.2, 21.6)
    for x in (9.0, 11.8):
        pump_old(k, x, 20.9)
    k.lathe("enamel_r", (10.4, 20.9, Z0 + 0.18), ((0.22, 0.0), (0.22, 0.7), (0.0, 0.7)), n=12)
    # 整備の小屋（片流れ・戸 1 枚）と、外の物
    gx0, gx1, gy0, gy1 = 16.2, 23.4, 4.8, 11.0
    k.box("brick", gx0, gx1, gy0, gy1, Z0, Z0 + 0.95)
    k.box("plaster", gx0 + 0.04, gx1 - 0.04, gy0 + 0.04, gy1 - 0.04, Z0 + 0.95, Z0 + 3.5)
    for b in ((gx0 - 0.1, gx1 + 0.12, gy0 - 0.1, gy0 + 0.3), (gx0 - 0.1, gx1 + 0.12, gy1 - 0.3, gy1 + 0.12), (gx0 - 0.1, gx0 + 0.3, gy0 + 0.3, gy1 - 0.3), (gx1 - 0.3, gx1 + 0.12, gy0 + 0.3, gy1 - 0.3)):
        k.box("coping", *b, Z0 + 3.5, Z0 + 4.1)
    k.box("roof", gx0 + 0.3, gx1 - 0.3, gy0 + 0.3, gy1 - 0.3, Z0 + 3.4, Z0 + 3.62)
    k.cap(gx0 + 0.3, gx1 - 0.3, gy0 + 0.3, gy1 - 0.3, Z0 + 3.62, 0.2, 0.0)
    F.plank_door(k, "+y", gy1, (gx0 + gx1) / 2, Z0, 3.6, 2.8, leaf="green", frame="trim", glass="glass_hi")
    F.window(k, "+x", gx1, (gy0 + gy1) / 2, Z0 + 1.4, 2.2, 1.4, 3, 2, frame="green")
    F.light_window(k, "+x", gx1, (gy0 + gy1) / 2, Z0 + 1.4, 2.2, 1.4, 2, "warm_dim", frame="green", nx=3)
    for i in range(4):                                                                     # タイヤの山
        k.lathe("tyre", (22.6, 12.4, Z0 + 0.24 * i), ((0.24, 0.02), (0.50, 0.0), (0.56, 0.11), (0.50, 0.22), (0.24, 0.20)), n=18)
    for i, mt in enumerate(("enamel_r", "green")):
        k.lathe(mt, (21.0 - 0.75 * i, 12.2, Z0), ((0.31, 0.0), (0.31, 0.92), (0.26, 0.92), (0.26, 0.88), (0.0, 0.88)), n=14)
    k.box("coping", 18.6, 24.2, 21.4, 24.0, Z0, Z0 + 0.22)                                  # 看板の足元の植え込み
    k.box("soil", 18.85, 23.95, 21.65, 23.75, Z0 + 0.1, Z0 + 0.25)
    F.hedge(P, m, 19.0, 20.8, 21.8, 23.6, 0.8, 6)
    F.hedge(P, m, 22.0, 23.8, 21.8, 23.6, 0.8, 7)
    drop_sign(k, 21.4, 22.7, 4.2, 0.95, base=0.23)      # 土の上面（Z0 + 0.25）より下へ沈める（同じ高さは小片、上は明るい四角になる。#1109）
    O.oldcar(k, P, m, 10.2, 23.4, (1, 0), "lorry2")
    F.hedge(P, m, 1.0, 2.4, 5.2, 13.0, 1.0, 3)
    F.tree(k, P, m, 2.6, 2.6, 5.6, 1.7, 8)
    F.tree(k, P, m, 23.8, 2.4, 5.0, 1.5, 9)


# ---------- 案 B: 1970 年代以降 ----------
def new(k, P, m):
    k.box("tarmac", 0, S, 0, S, 0, Z0)
    k.box("apron", 1.6, 20.4, 12.2, 23.4, 0.1, Z0 + 0.02)
    k.box("side", 0.02, S - 0.02, 0.02, 9.0, 0.1, Z0 + 0.06)
    # 店: 前がガラスの平屋
    x0, x1, y0, y1, h = 7.4, 22.8, 1.6, 7.2, 4.0
    k.box("panel", x0, x1, y0, y1 - 1.4, Z0, Z0 + h)
    k.box("panel", x0, x0 + 0.35, y1 - 1.4, y1, Z0, Z0 + h)
    k.box("panel", x1 - 0.35, x1, y1 - 1.4, y1, Z0, Z0 + h)
    k.box("panel", x0 + 0.35, x1 - 0.35, y1 - 1.4, y1, Z0 + 2.95, Z0 + h)
    k.box("side", x0 + 0.35, x1 - 0.35, y1 - 1.4, y1, Z0, Z0 + 0.12)
    k.box("paper", x0 + 0.36, x1 - 0.36, y1 - 1.4, y1 - 1.32, Z0 + 0.12, Z0 + 2.95)
    for i in range(9):                                                                     # 棚の品（色の塊）
        a = x0 + 0.75 + 1.57 * i
        if i == 4:
            continue
        for lv in range(2):
            k.box(f"goods{(i * 3 + lv) % 4}", a, a + 1.05, y1 - 1.3, y1 - 0.75, Z0 + 0.2 + 0.72 * lv, Z0 + 0.78 + 0.72 * lv)
    n = 8
    for i in range(n + 1):
        a = x0 + 0.35 + (x1 - x0 - 0.7) * i / n
        k.box("enamel_w", a - 0.07, a + 0.07, y1 - 0.12, y1 + 0.03, Z0 + 0.1, Z0 + 2.95)
    k.box("enamel_w", x0 + 0.35, x1 - 0.35, y1 - 0.1, y1 + 0.01, Z0 + 0.1, Z0 + 0.34)
    k.box("pane", x0 + 0.35, x1 - 0.35, y1 - 0.06, y1 - 0.04, Z0 + 0.34, Z0 + 2.95)
    F.window(k, "+x", x1, y0 + 2.2, Z0 + 1.3, 1.8, 1.3, 2, 1, frame="enamel_w")
    k.box("canopy", x0 - 0.35, x1 + 0.35, y0 - 0.3, y1 + 0.75, Z0 + h, Z0 + h + 0.75)
    k.wall("band_r", "+y", y1 + 0.75, x0 - 0.35, x1 + 0.38, 0, 0.03, Z0 + h + 0.16, Z0 + h + 0.46)
    k.wall("band_r", "+x", x1 + 0.35, y0 - 0.3, y1 + 0.78, 0, 0.03, Z0 + h + 0.16, Z0 + h + 0.46)
    k.box("roof", x0, x1, y0 + 0.05, y1 + 0.4, Z0 + h + 0.7, Z0 + h + 0.78)
    k.cap(x0 - 0.3, x1 + 0.3, y0 - 0.25, y1 + 0.7, Z0 + h + 0.76, 0.18)
    for x in (11.0, 17.4):
        k.box("unit", x, x + 1.6, y0 + 1.2, y0 + 2.4, Z0 + h + 0.76, Z0 + h + 1.6)
        k.lathe("dark", (x + 0.8, y0 + 1.8, Z0 + h + 1.61), ((0.44, 0.0), (0.0, 0.002)), n=14)
        k.cap(x, x + 1.6, y0 + 1.2, y0 + 2.4, Z0 + h + 1.6, 0.12)
    # 給油の島 2 つ（給油機 2 台ずつ）と、大きな屋根
    for y in (15.2, 20.6):
        island(k, 4.6, 17.4, y - 0.65, y + 0.65, "dry")
        for x in (8.0, 14.0):
            pump_new(k, x, y, "band_r" if x < 10 else "band_y")
        for x in (5.6, 16.4):
            k.box("canopy", x - 0.24, x + 0.24, y - 0.24, y + 0.24, Z0 + 0.15, Z0 + 4.7)
            k.box("band_r", x - 0.26, x + 0.26, y - 0.26, y + 0.26, Z0 + 0.9, Z0 + 1.2)
    cx0, cx1, cy0, cy1, zc = 2.6, 19.4, 13.0, 22.8, Z0 + 4.7
    k.box("soffit", cx0 + 0.05, cx1 - 0.05, cy0 + 0.05, cy1 - 0.05, zc, zc + 0.06)
    k.box("canopy", cx0, cx1, cy0, cy1, zc + 0.05, zc + 1.0)
    k.box("roof", cx0 + 0.35, cx1 - 0.35, cy0 + 0.35, cy1 - 0.35, zc + 0.9, zc + 1.02)
    for i in range(1, 6):
        a = cx0 + (cx1 - cx0) * i / 6
        k.box("deck", a - 0.1, a + 0.1, cy0 + 0.36, cy1 - 0.36, zc + 1.0, zc + 1.1)
    k.cap(cx0 + 0.05, cx1 - 0.05, cy0 + 0.05, cy1 - 0.05, zc + 1.02, 0.2)
    for side, p, a0, a1 in (("+y", cy1, cx0, cx1 + 0.04), ("+x", cx1, cy0, cy1 + 0.04)):     # 縁の色の帯と、細い灰の線
        k.wall("band_r", side, p, a0, a1, 0, 0.04, zc + 0.52, zc + 0.86)
        k.wall("deck", side, p, a0, a1, 0, 0.035, zc + 0.20, zc + 0.36)
    lit = F.lit(k, "enamel_w", "white")
    k.wall("canopy", "+y", cy1, 9.7, 12.3, 0.0, 0.07, zc + 0.0, zc + 1.3)
    k.wall(lit, "+y", cy1, 9.85, 12.15, 0.0, 0.09, zc + 0.12, zc + 1.18)
    O.drop(k, "band_r", "+y", cy1 + 0.09, 11.0, zc + 0.2, 0.92, 0, 0.03)
    for x in (5.6, 11.0, 16.4):
        O.lamp(k, x, cy1 + 0.02, zc - 0.05)
    for y in (15.2, 20.6):
        O.lamp(k, cx1 + 0.02, y, zc - 0.05)
    drop_sign(k, 23.6, 15.4, 5.4, 1.15, pole="canopy", mark="band_r")
    for i, x in enumerate((11.6, 15.4, 19.2)):
        k.box("line", x - 0.06, x + 0.06, 9.2, 11.6, Z0, Z0 + 0.012)
    F.car(P, m, 11.6, 17.9, (1, 0), "car2")
    F.car(P, m, 7.6, 24.6, (1, 0), "car5", wagon=True)
    F.car(P, m, 17.3, 11.0, (0, -1), "car0")
    F.hedge(P, m, 1.0, 2.2, 1.0, 8.4, 0.9, 3)
    F.hedge(P, m, 24.4, 25.6, 1.0, 8.4, 0.9, 4)
    F.tree(k, P, m, 4.2, 3.6, 5.8, 1.8, 9)
    # 空気入れと水の台
    k.box("enamel_w", 22.0, 22.6, 9.6, 10.1, Z0, Z0 + 1.3)
    k.box("band_y", 21.98, 22.62, 9.58, 10.12, Z0 + 1.0, Z0 + 1.32)


# ---------- 裏の面（配置 1〜3 で見える -x と -y。#1430） ----------
def back_sides(k, era):
    """裏の面の物をまとめて置く。どの配置でも同じ形にする（配置 0 では陰に入る）"""
    (old_back if era == "old" else new_back)(k)


def back_window(k, side, p, a, z, w, h, nx, ny, name, frame):
    """夜に点く裏の窓"""
    F.window(k, side, p, a, z, w, h, nx, ny, frame=frame)
    F.light_window(k, side, p, a, z, w, h, ny, name, frame=frame, nx=nx)


def back_door(k, side, p, a, w, h, leaf, frame, lamp=True):
    """片開きの裏口: 枠・戸・夜に点く小窓・踏み段・上の作業灯"""
    k.wall(frame, side, p, a - w / 2 - 0.16, a + w / 2 + 0.16, -0.05, 0.12, Z0, Z0 + h + 0.16)
    k.wall(leaf, side, p, a - w / 2, a + w / 2, 0.0, 0.16, Z0 + 0.12, Z0 + h)
    k.wall(F.lit(k, "glass_hi", "entrance"), side, p, a - w / 2 + 0.2, a + w / 2 - 0.2, 0.0, 0.18, Z0 + h * 0.56, Z0 + h * 0.90)
    k.wall("concrete", side, p, a - w / 2 - 0.3, a + w / 2 + 0.3, 0.0, 0.75, Z0, Z0 + 0.13)
    if lamp:
        s = 0.22 if side[0] == "+" else -0.22
        x, y = (a, p + s) if side[1] == "y" else (p + s, a)
        O.lamp(k, x, y, Z0 + h + 0.34, 0.12)


def back_crate(k, x0, x1, y0, y1, z, h):
    """木箱。縁の明るい枠を、裏から見える -x と -y の面に付ける"""
    k.box("crate", x0, x1, y0, y1, z, z + h)
    for side, p, a0, a1 in (("-y", y0, x0, x1), ("-x", x0, y0, y1)):
        for z0 in (z, z + h - 0.18):
            k.wall("crate_hi", side, p, a0, a1, 0.0, 0.05, z0, z0 + 0.18)
        for a in (a0, a1 - 0.18):
            k.wall("crate_hi", side, p, a, a + 0.18, 0.0, 0.04, z + 0.18, z + h - 0.18)
    k.cap(x0, x1, y0, y1, z + h, 0.14)


def back_drum(k, x, y, mt):
    """ドラム缶（胴の帯 2 本）"""
    k.lathe(mt, (x, y, Z0), ((0.34, 0.0), (0.34, 1.0), (0.29, 1.0), (0.29, 0.95), (0.0, 0.95)), n=16)
    for z in (0.32, 0.66):
        k.lathe("trim", (x, y, Z0 + z), ((0.35, 0.0), (0.37, 0.03), (0.35, 0.06)), n=16)
    k.disc(x, y, Z0 + 0.97, 0.36, 0.1)


def old_back(k):
    x0, x1, y0 = 5.0, 15.4, 4.6            # 店（old と同じ）
    # 店の -x の面: 裏口・窓・ドラム缶
    back_door(k, "-x", x0, 9.4, 1.15, 2.45, "green", "trim")
    back_window(k, "-x", x0, 6.6, Z0 + 1.35, 1.9, 1.35, 2, 2, "warm", "green")
    for y, mt in ((7.55, "pipe_g"), (8.2, "enamel_r")):
        back_drum(k, x0 - 0.55, y, mt)
    # 店の -y の面: 窓 2 つの間に、架台に載った暖房の油のタンク。右に木箱
    back_window(k, "-y", y0, 6.7, Z0 + 1.35, 1.7, 1.35, 2, 2, "warm", "green")
    back_window(k, "-y", y0, 13.4, Z0 + 1.35, 1.9, 1.35, 2, 2, "warm_dim", "green")
    tx0, tx1, ty, tz, r = 8.7, 11.5, y0 - 0.95, Z0 + 1.35, 0.62
    k.lathe("pipe_r", (tx0, ty, tz), ((0.0, 0.0), (r * 0.7, 0.06), (r, 0.22), (r, tx1 - tx0 - 0.22), (r * 0.7, tx1 - tx0 - 0.06), (0.0, tx1 - tx0)), axis="x", n=24)
    for x in (tx0 + 0.6, tx1 - 0.6):
        k.box("coping", x - 0.16, x + 0.16, ty - 0.5, ty + 0.5, Z0, tz - 0.35)
        k.lathe("trim", (x - 0.07, ty, tz), ((r + 0.01, 0.0), (r + 0.04, 0.02), (r + 0.04, 0.12), (r + 0.01, 0.14)), axis="x", n=24)
    k.tube("pipe", ((tx0 + 1.4, ty, tz + r - 0.05), (tx0 + 1.4, ty, tz + r + 0.28), (tx0 + 1.4, y0 + 0.05, tz + r + 0.28)), 0.08, 8)
    back_crate(k, 12.5, 13.5, y0 - 1.0, y0 - 0.15, Z0, 0.85)
    back_crate(k, 13.6, 14.3, y0 - 0.85, y0 - 0.15, Z0, 0.65)
    for side, p, a in (("-y", y0, x0 + 0.3), ("-y", y0, 12.0), ("-x", x0, 10.65)):      # 雨どい
        k.wall("green", side, p, a - 0.08, a + 0.08, 0.06, 0.22, Z0 + 0.05, Z0 + 3.35)
    # 整備の小屋の -y の面: 鋼の窓・裏口・立てかけたタイヤ・雨どい
    gy0 = 4.8
    back_window(k, "-y", gy0, 18.2, Z0 + 1.4, 2.2, 1.45, 3, 2, "warm_dim", "green")
    back_door(k, "-y", gy0, 21.4, 1.15, 2.45, "green", "trim")
    for i in range(3):
        k.lathe("tyre", (19.95, gy0 - 0.65, Z0 + 0.24 * i), ((0.24, 0.02), (0.44, 0.0), (0.50, 0.11), (0.44, 0.22), (0.24, 0.20)), n=18)
    k.disc(19.95, gy0 - 0.65, Z0 + 0.70, 0.46, 0.1)
    k.wall("green", "-y", gy0, 22.86, 23.02, 0.04, 0.20, Z0 + 0.05, Z0 + 3.5)
    sign_back(k, 21.4, 22.7, 4.2, 0.95, "enamel_r")


def sign_back(k, x, y, h, r, mark):
    """道の看板（drop_sign）の裏の -y の面にも、同じしずくの印"""
    k.wall(F.lit(k, "enamel_w", "white"), "-y", y - 0.30, x - r + 0.06, x + r - 0.06, 0, 0.03, Z0 + h + 0.06, Z0 + h + 2 * r - 0.06)
    O.drop(k, mark, "-y", y - 0.33, x, Z0 + h + 0.22, 2 * r - 0.44, 0, 0.04)


def cooler(k, y0, y1, mt):
    """店の -x の壁の前の、明るい扉の自動販売機"""
    x0, x1 = 6.55, 7.36
    k.box(mt, x0, x1, y0, y1, Z0 + 0.06, Z0 + 2.05)
    k.wall(F.lit(k, "enamel_w", "white"), "-x", x0, y0 + 0.13, y1 - 0.13, 0.0, 0.03, Z0 + 0.95, Z0 + 1.88)
    for lv in range(2):                      # 見本の列
        for i in range(3):
            a = y0 + 0.2 + (y1 - y0 - 0.4) * (i + 0.5) / 3
            k.wall(f"goods{(i + lv) % 3}", "-x", x0, a - 0.09, a + 0.09, 0.0, 0.05, Z0 + 1.03 + 0.43 * lv, Z0 + 1.32 + 0.43 * lv)
    k.wall("dark", "-x", x0, y0 + 0.2, y1 - 0.2, 0.0, 0.03, Z0 + 0.32, Z0 + 0.58)
    k.cap(x0, x1, y0, y1, Z0 + 2.05, 0.12)


def new_back(k):
    x0, x1, y0, y1, h = 7.4, 22.8, 1.6, 7.2, 4.0      # 店（new と同じ）
    # 店の -y の面: ごみの箱・搬入のシャッター・裏口・高窓・室外機・ダクト
    for x, mt in ((8.25, "pipe_g"), (9.2, "band_y")):
        k.frustum(mt, (x - 0.32, x + 0.32, y0 - 0.85, y0 - 0.2), Z0 + 0.1, (x - 0.40, x + 0.40, y0 - 0.95, y0 - 0.12), Z0 + 1.15)
        k.box("dark", x - 0.36, x + 0.36, y0 - 0.88, y0 - 0.16, Z0, Z0 + 0.1)
        k.box("deck", x - 0.43, x + 0.43, y0 - 0.99, y0 - 0.1, Z0 + 1.15, Z0 + 1.27)
    F.shutter(k, "-y", y0, 11.6, Z0, 2.7, 2.6)
    for x in (10.0, 13.2):
        k.rod("guard", x, y0 - 0.75, Z0, Z0 + 0.95, 0.11, n=10)
    O.lamp(k, 11.6, y0 - 0.45, Z0 + 3.35, 0.12)
    back_door(k, "-y", y0, 14.5, 1.15, 2.4, "band_r", "enamel_w")
    back_window(k, "-y", y0, 17.0, Z0 + 1.9, 1.9, 1.0, 2, 1, "warm", "enamel_w")
    for x in (18.75, 20.15):
        k.box("coping", x - 0.62, x + 0.62, y0 - 1.05, y0 - 0.15, Z0, Z0 + 0.15)
        k.box("enamel_w", x - 0.58, x + 0.58, y0 - 1.0, y0 - 0.2, Z0 + 0.15, Z0 + 1.45)
        k.lathe("dark", (x, y0 - 1.01, Z0 + 0.82), ((0.46, 0.0), (0.0, -0.01)), axis="y", n=18)
        k.lathe("trim", (x, y0 - 1.03, Z0 + 0.82), ((0.14, 0.0), (0.0, -0.01)), axis="y", n=10)
        k.cap(x - 0.58, x + 0.58, y0 - 1.0, y0 - 0.2, Z0 + 1.45, 0.12)
        k.tube("pipe", ((x + 0.3, y0 - 0.3, Z0 + 1.4), (x + 0.3, y0 - 0.12, Z0 + 1.9), (x + 0.3, y0 - 0.12, Z0 + h - 0.05)), 0.08, 8)
    k.wall("clad", "-y", y0, 21.35, 22.05, 0.0, 0.5, Z0 + 0.9, Z0 + h - 0.02)            # 壁を上るダクトと吸い込み口
    k.wall("dark", "-y", y0, 21.45, 21.95, 0.45, 0.52, Z0 + 1.05, Z0 + 1.6)
    for z in (2.0, 3.0):
        k.wall("clad_seam", "-y", y0, 21.31, 22.09, 0.0, 0.54, Z0 + z, Z0 + z + 0.1)
    # 店の -x の面: 窓と自動販売機 2 台
    back_window(k, "-x", x0, 3.0, Z0 + 1.35, 1.7, 1.3, 2, 1, "warm", "enamel_w")
    cooler(k, 4.45, 5.4, "enamel_r")
    cooler(k, 5.5, 6.35, "band_r")
    # 店の屋根の縁の帯（表と同じ高さ。端は、表から見える角の手前で止める）
    k.wall("band_r", "-y", y0 - 0.3, x0 - 0.33, x1 + 0.28, 0, 0.03, Z0 + h + 0.16, Z0 + h + 0.46)
    k.wall("band_r", "-x", x0 - 0.35, y0 - 0.33, y1 + 0.68, 0, 0.03, Z0 + h + 0.16, Z0 + h + 0.46)
    # 大きな屋根の縁の帯・しずくの看板・縁の灯り
    cx0, cx1, cy0, cy1, zc = 2.6, 19.4, 13.0, 22.8, Z0 + 4.7
    for side, p, a0, a1 in (("-y", cy0, cx0 - 0.04, cx1 - 0.07), ("-x", cx0, cy0 - 0.04, cy1 - 0.07)):
        k.wall("band_r", side, p, a0, a1, 0, 0.04, zc + 0.52, zc + 0.86)
        k.wall("deck", side, p, a0, a1, 0, 0.035, zc + 0.20, zc + 0.36)
    k.wall("canopy", "-y", cy0, 9.8, 12.2, 0.0, 0.07, zc + 0.02, zc + 0.92)
    k.wall(F.lit(k, "enamel_w", "white"), "-y", cy0, 9.92, 12.08, 0.0, 0.09, zc + 0.08, zc + 0.86)
    O.drop(k, "band_r", "-y", cy0 - 0.09, 11.0, zc + 0.12, 0.70, 0, 0.03)
    for x in (5.6, 11.0, 16.4):
        O.lamp(k, x, cy0 - 0.02, zc - 0.05)
    for y in (15.2, 20.6):
        O.lamp(k, cx0 - 0.02, y, zc - 0.05)
    # 給油機の裏の計器の窓と色の帯
    for y in (15.2, 20.6):
        for x, mt in ((8.0, "band_r"), (14.0, "band_y")):
            k.wall("dark", "-y", y - 0.36, x - 0.38, x + 0.38, 0, 0.03, Z0 + 1.42, Z0 + 1.84)
            k.wall(F.lit(k, "glass_lo", "entrance"), "-y", y - 0.36, x - 0.36, x + 0.36, 0, 0.04, Z0 + 1.44, Z0 + 1.82)
            k.wall(mt, "-y", y - 0.36, x - 0.53, x + 0.50, 0, 0.02, Z0 + 0.62, Z0 + 0.82)
    sign_back(k, 23.6, 15.4, 5.4, 1.15, "band_r")
