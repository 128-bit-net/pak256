"""長物用のトラックの 3 代目（pak256_log_truck_3。1995 年）の Blender モデル（#1775）。MIT License。

床の無い骨組みに、U 字の枠（枕と高い支柱。朱色）4 組と、運転台を守る金属の板。積んだ絵は Holz が短く切りそろえた丸太の山 2 つ（前後）、
Bretter が板の束（前後 3 束 × 左右 2 列 × 2 段）。2 代目（灰の支柱 3 組・1 本物の長い丸太）とは、支柱の色と数・荷の分かれ方・3 軸の車輪で分かれる。

tools/blender/run.py が読む（docs/blender-art.md の「モデルの決まり」）。変種は "<行>_<向き>"（行 = empty・Holz・Bretter、向きは V.DIRECTIONS）。
運転台と車台は tools/blender/truck_1995_parts.py（3 台で共通）で、このファイルは荷台と積み荷だけ。
"""
import random

import vehicles as V
from common import box, cyl, mat
from road_vehicle_parts import lin, place, split_variant
from truck_1995_parts import BED_X, HW, L, SCALE, cab, chassis, materials
from vehicle_parts import hull, side_y

CELL = 256
ORIGIN_Y = 192
ROWS = ("empty", "Holz", "Bretter")
VARIANTS = tuple(f"{r}_{d}" for r in ROWS for d in V.DIRECTIONS)

BED_Z = 1.22          # 枕の上の端（荷の下）
STAKE_TOP = 2.62


def bed_materials(m):
    for k, rgb in enumerate(((126, 88, 56), (104, 72, 48), (142, 104, 70))):
        m[f"bark{k}"] = mat(f"tr95_bark{k}", lin(rgb, 1.2), rough=0.9, noise=(9.0, 0.26), bump=(40, 0.6))
    m["cut"] = mat("tr95_cut", lin((226, 190, 134), 1.05), rough=0.8, noise=(20.0, 0.1))
    m["stake"] = mat("tr95_stake", lin((204, 84, 44), 1.1), rough=0.5)
    m["guardp"] = mat("tr95_guardp", lin((168, 172, 176)), rough=0.5, metal=0.2)
    m["plank"] = mat("tr95_plank", lin((208, 168, 106), 1.08), rough=0.75, noise=(6.0, 0.08), bump=(80, 0.08))
    m["plank_hi"] = mat("tr95_plank_hi", lin((232, 202, 142), 1.05), rough=0.75, noise=(6.0, 0.08), bump=(80, 0.08))
    m["gap"] = mat("tr95_gap", lin((96, 74, 48)), rough=0.85)
    m["strap"] = mat("tr95_strap", lin((52, 54, 58)), rough=0.8)


def logs(P, m, spans):
    """短い丸太の山（下から 5・4・5・4 本の俵積み）。端は固定の種で少しずらす"""
    rnd = random.Random(1775)
    d = 0.385
    for b, (x0, x1) in enumerate(spans):
        for li, n in enumerate((5, 4, 5, 4)):
            z = BED_Z + d / 2 + li * d * 0.84
            for k in range(n):
                y = (k - (n - 1) / 2) * d * 1.04
                xa, xb, r = x0 - rnd.uniform(0.0, 0.14), x1 + rnd.uniform(0.0, 0.14), d / 2 * rnd.uniform(0.92, 1.05)
                cyl(f"log{b}{li}{k}", (xa + xb) / 2, y, z, r, xa - xb, "x", m[f"bark{rnd.randrange(3)}"], verts=16, parent=P)
                for q, x in enumerate((xa, xb)):
                    cyl(f"cut{b}{li}{k}{q}", x, y, z, r * 0.88, 0.03, "x", m["cut"], verts=16, parent=P)


def planks(P, m, x0, x1, packs):
    """板の束: 前後 packs 束 × 左右 2 列 × 2 段。板の重なりは暗い筋で見せる"""
    w = (x0 - x1) / packs
    for i in range(packs):
        a, c = x0 - i * w - 0.07, x0 - (i + 1) * w + 0.07
        for t, z0 in enumerate((BED_Z + 0.05, BED_Z + 0.71)):
            for s in (-1, 1):
                y0, y1 = side_y(s, 0.06, 0.0, 0.96 - 0.05 * t)
                box(f"core{i}{t}{s}", c + 0.03, a - 0.03, y0 + 0.03, y1 - 0.03, z0, z0 + 0.52, m["gap"], parent=P)
                for k in range(3):
                    e = 0.012 * (k % 2)
                    box(f"pl{i}{t}{s}{k}", c + e, a - e, y0 + e, y1 - e, z0 + k * 0.19, z0 + k * 0.19 + 0.15, m["plank_hi" if (k + i + t) % 2 else "plank"], parent=P)
                for q, x in enumerate((a - w * 0.25, c + w * 0.25)):   # 束ねた帯
                    box(f"st{i}{t}{s}{q}", x - 0.04, x + 0.04, y0 - 0.012, y1 + 0.012, z0 - 0.05, z0 + 0.545, m["strap"], parent=P)


def bed(P, m, x0, x1, load, pairs=2, packs=3):
    """骨組みの荷台（前の端 x0・後ろの端 x1）。pairs = 丸太の山の数（山 1 つに枠 2 組）、packs = 板の束の前後の数"""
    span = (x0 - 0.16 - x1) / pairs
    piles = [(x0 - 0.16 - k * span - 0.05, x0 - 0.16 - (k + 1) * span + (0.05 if k < pairs - 1 else 0.02)) for k in range(pairs)]
    xs = [x for a, b in piles for x in (a - (a - b) * 0.2, b + (a - b) * 0.2)]
    for s in (-1, 1):
        box(f"lb{s}", x1 + 0.05, x0, *side_y(s, 0.4, 0.0, 0.2), 0.9, 1.06, m["rail"], parent=P)
        box(f"edge{s}", x1 + 0.05, x0 - 0.1, *side_y(s, HW - 0.14, 0.0, 0.08), 0.94, 1.05, m["cover_dk"], parent=P)
    for k, x in enumerate(xs):
        box(f"bol{k}", x - 0.11, x + 0.11, -HW + 0.03, HW - 0.03, 1.0, BED_Z, m["stake"], bevel=0.02, parent=P)
        for s in (-1, 1):   # 支柱は上へ細くなる
            hull(f"stk{k}{s}", [(x + q * h, s * y, z) for z, h, ys in ((1.02, 0.11, (HW - 0.2, HW - 0.02)), (STAKE_TOP, 0.07, (HW - 0.15, HW - 0.02)))
                                for q in (-1, 1) for y in ys], m["stake"], P)
    # 運転台を守る板: 枠と、横の桟の入った金属の板
    box("guard", x0 - 0.05, x0 + 0.02, -HW + 0.1, HW - 0.1, 1.0, STAKE_TOP, m["guardp"], parent=P)
    for k, z in enumerate((1.4, 1.8, 2.2)):
        box(f"guardl{k}", x0 - 0.065, x0 + 0.035, -HW + 0.16, HW - 0.16, z - 0.04, z + 0.04, m["cover_dk"], parent=P)
    for s in (-1, 1):
        box(f"guardp{s}", x0 - 0.08, x0 + 0.05, *side_y(s, HW - 0.04, -0.14, 0.0), 0.96, STAKE_TOP + 0.05, m["stake"], parent=P)
    if load == "Holz":
        logs(P, m, piles)
    elif load == "Bretter":
        planks(P, m, x0 - 0.12, x1, packs)


def build(variant):
    row, d = split_variant(variant)
    P = place("log_truck_3", d, SCALE)
    m = materials(bed_materials)
    cab(P, m)
    chassis(P, m)
    bed(P, m, BED_X, -L, row)
    return P
