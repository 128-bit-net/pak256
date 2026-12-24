"""長物用のトラックの 2 代目（pak256_log_truck_2。1960 年）の Blender モデル（#1088）。MIT License。

床の無い骨組みに、枕の横木 3 本と両端の高い支柱。運転台の後ろに守りの枠。積んだ絵は Holz が丸太の俵積み（下から 5・4・3 本）、
Bretter が淡い色の板の束（前後 2 束 × 2 段。上の段は少し狭い）。

tools/blender/run.py が読む（docs/blender-art.md の「モデルの決まり」）。変種は "<行>_<向き>"（行 = empty・Holz・Bretter、向きは V.DIRECTIONS）。
運転台と車台は tools/blender/truck_1960_parts.py（3 台で共通）で、このファイルは荷台と積み荷だけ。
"""
import random

import vehicles as V
from common import box, cyl, mat
from road_vehicle_parts import lin, place, split_variant
from truck_1960_parts import HW, L, SCALE, cab, chassis, materials
from vehicle_parts import hull, side_y

CELL = 256
ORIGIN_Y = 192
ROWS = ("empty", "Holz", "Bretter")
VARIANTS = tuple(f"{r}_{d}" for r in ROWS for d in V.DIRECTIONS)


def bed_materials(m):
    m["bark"] = mat("tr60_bark", lin((116, 78, 48), 1.25), rough=0.9, noise=(9.0, 0.28), bump=(40, 0.6))
    m["bark2"] = mat("tr60_bark2", lin((92, 62, 42), 1.2), rough=0.9, noise=(9.0, 0.28), bump=(40, 0.6))
    m["cut"] = mat("tr60_cut", lin((222, 184, 128), 1.05), rough=0.8, noise=(20.0, 0.1))
    m["stake"] = mat("tr60_stake", lin((160, 164, 168)), rough=0.55)
    m["plank"] = mat("tr60_plank", lin((206, 166, 104), 1.08), rough=0.75, noise=(6.0, 0.08), bump=(80, 0.08))
    m["plank_hi"] = mat("tr60_plank_hi", lin((230, 200, 138), 1.05), rough=0.75, noise=(6.0, 0.08), bump=(80, 0.08))
    m["plank_gap"] = mat("tr60_plank_gap", lin((104, 80, 52)), rough=0.85)


def chains(P, m, xs, top):
    """荷締めの鎖 2 本（枕の間）。top = 鎖の上の高さ。"""
    for k, x in enumerate(((xs[0] + xs[1]) / 2, (xs[1] + xs[2]) / 2)):
        hull(f"chain{k}", [(x + o, y, z) for o in (-0.05, 0.05)
                           for y, z in ((-1.07, 1.3), (-1.07, 1.5), (-0.62, top), (0.62, top), (1.07, 1.5), (1.07, 1.3))], m["frame"], P)


def logs(P, m, x0):
    rnd = random.Random(1074)
    d = 0.42
    for li, n in enumerate((5, 4, 3)):
        z = 1.2 + d / 2 * 0.98 + li * d * 0.82
        for k in range(n):
            y = (k - (n - 1) / 2) * d
            a, b, r = rnd.uniform(0.02, 0.2), rnd.uniform(0.0, 0.2), d / 2 * rnd.uniform(0.93, 1.04)
            xa, xb = x0 - 0.1 - a, -L + 0.03 + b
            cyl(f"log{li}{k}", (xa + xb) / 2, y, z, r, xa - xb, "x", m["bark" if (li + k) % 2 else "bark2"], verts=18, parent=P)
            for q, x in enumerate((xa, xb)):
                cyl(f"cut{li}{k}{q}", x, y, z, r * 0.9, 0.03, "x", m["cut"], verts=18, parent=P)


def planks(P, m, x0):
    """板の束。板を 4 枚ずつ重ね、間の暗い筋で板と分かる。束の下に敷き木。"""
    front, back = x0 - 0.1, -L + 0.1
    mid = (front + back) / 2
    spans = ((front, mid + 0.07), (mid - 0.07, back))
    for t, (z0, hw) in enumerate(((1.26, 1.02), (1.80, 0.86))):
        for b, (a, c) in enumerate(spans):
            for k in range(4):
                z = z0 + k * 0.125
                w = hw - 0.012 * (k % 2)   # 段ごとに 1.2cm ずらす（側面を同じ平面で重ねない。#799）
                box(f"pl{t}{b}{k}", c + 0.008 * (k % 2), a - 0.008 * (k % 2), -w, w, z, z + 0.095, m["plank_hi" if k % 2 else "plank"], parent=P)
                if k < 3:
                    box(f"gap{t}{b}{k}", c + 0.03, a - 0.03, -hw + 0.06, hw - 0.06, z + 0.09, z + 0.13, m["plank_gap"], parent=P)
            for u in (a - 0.4, c + 0.4):
                box(f"dn{t}{b}{u:.2f}", u - 0.08, u + 0.08, -hw - 0.02, hw + 0.02, z0 - 0.06, z0 + 0.004, m["frame"], parent=P)


def bed_log(P, m, x0, load):
    """長物用: 板の床が無い骨組み。枕の横木 3 本の両端に高い支柱、運転台の後ろに守りの枠"""
    x0 -= 0.12
    xs = (x0 - 0.62, (x0 - L) / 2 - 0.2, -L + 0.62)
    for s in (-1, 1):
        box(f"lb{s}", -L + 0.06, x0, *side_y(s, 0.35, 0.0, 0.225), 0.88, 1.02, m["rail"], parent=P)
    for k, x in enumerate(xs):
        box(f"bol{k}", x - 0.13, x + 0.13, -HW + 0.01, HW - 0.01, 1.0, 1.2, m["rail"], bevel=0.02, parent=P)
        for s in (-1, 1):
            box(f"stk{k}{s}", x - 0.085, x + 0.085, *side_y(s, HW - 0.02, -0.17, 0.0), 1.02, 2.16, m["stake"], parent=P)
    for y in (-1.02, -0.36, 0.36, 1.02):
        box(f"hp{y}", x0 - 0.06, x0 + 0.05, y - 0.08, y + 0.08, 0.95, 2.27, m["stake"], parent=P)
    for z in (1.1, 1.63, 2.17):
        box(f"hb{z}", x0 - 0.045, x0 + 0.035, -1.085, 1.085, z, z + 0.13, m["stake"], parent=P)
    if load == "Holz":
        logs(P, m, x0)
        chains(P, m, xs, 2.3)
    elif load == "Bretter":
        planks(P, m, x0)
        chains(P, m, xs, 2.3)


def build(variant):
    row, d = split_variant(variant)
    P = place("log_truck_2", d, SCALE)
    m = materials(bed_materials)
    x0 = cab(P, m)
    chassis(P, m, x0)
    bed_log(P, m, x0, row)
    return P
