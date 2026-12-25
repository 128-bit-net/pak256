"""#1171 の案の車両が共有する、鉱石と鋼材の積み荷（材質・山・コイル・形鋼）。Blender の中で動く。MIT License。

座標はモデルの座標（親のローカル。m、拡大の前）: x = 前（前の端が 0、後ろへ負）、y = 右、z = 上。
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
for _p in ("objects/vehicle/rail/coal_wagon/blender", "objects/vehicle/rail/log_wagon/blender", "objects/vehicle/road/coal_truck_2/blender", "objects/vehicle/road/log_truck_2/blender"):
    sys.path.insert(0, os.path.join(ROOT, _p))
from common import box, cyl, mat  # noqa: E402
from road_vehicle_parts import lin, mound  # noqa: E402,F401
from vehicle_parts import hull  # noqa: E402


def load_mats(prefix):
    return {
        "ore": mat(prefix + "_ore", (0.235, 0.072, 0.034), rough=0.95, spec=0.08, noise=(9.0, 0.35), bump=(22, 0.8)),
        "coil": mat(prefix + "_coil", (0.330, 0.350, 0.375), rough=0.36, metal=0.4, spec=0.5, noise=(3.0, 0.05)),
        "coil_e": mat(prefix + "_coil_e", (0.50, 0.515, 0.535), rough=0.42, metal=0.3, spec=0.5),
        "core": mat(prefix + "_core", (0.020, 0.020, 0.022), rough=0.8),
        "band": mat(prefix + "_band", (0.060, 0.062, 0.068), rough=0.6),
        "hbeam": mat(prefix + "_beamload", (0.175, 0.195, 0.225), rough=0.65, spec=0.25, noise=(5.0, 0.08)),
        "hbeam_hi": mat(prefix + "_beamload_hi", (0.300, 0.325, 0.360), rough=0.62, spec=0.25, noise=(5.0, 0.06)),
        "chock": mat(prefix + "_chock", (0.230, 0.140, 0.075), rough=0.9),
    }


def coil(P, q, tag, x, z, r, hw, kz=1.0):
    """丸めた鋼板 1 本（軸は左右。z は下の面。kz = 縦の拡大を打ち消す倍率）"""
    parts = [cyl(f"coil{tag}", x, 0, 0, r, 2 * hw, "y", q["coil"], verts=40, parent=P),
             cyl(f"coilb{tag}", x, 0, 0, r * 1.012, 0.16, "y", q["band"], verts=40, parent=P)]
    for s in (-1, 1):
        parts.append(cyl(f"coile{tag}{s}", x, s * (hw + 0.002), 0, r * 0.96, 0.03, "y", q["coil_e"], verts=40, parent=P))
        parts.append(cyl(f"coilr{tag}{s}", x, s * (hw + 0.008), 0, r * 0.70, 0.03, "y", q["coil"], verts=36, parent=P))
        parts.append(cyl(f"coils{tag}{s}", x, s * (hw + 0.014), 0, r * 0.64, 0.03, "y", q["coil_e"], verts=36, parent=P))
        parts.append(cyl(f"coilc{tag}{s}", x, s * (hw + 0.02), 0, r * 0.36, 0.03, "y", q["core"], verts=28, parent=P))
    for o in parts:
        o.scale = (1, 1, kz)
        o.location.z = z + r * kz
    return parts


def chocks(P, q, xs, z, r, hw):
    """コイルを受ける木のくさび（前後に 1 つずつ）"""
    for i, x in enumerate(xs):
        for s in (-1, 1):
            hull(f"chk{i}{s}", [(x + s * a, y, z + b) for a, b in ((r * 0.42, 0.0), (r * 1.05, 0.0), (r * 1.05, r * 0.42), (r * 0.80, r * 0.42)) for y in (-hw, hw)], q["chock"], P)


def beams(P, q, x0, x1, z, n, tiers, w=0.44, h=0.40, gap=0.07, t=0.085):
    """形鋼の山（x0 > x1。横に n 本、tiers 段）。端に H の断面、段の間に敷き木、締め帯"""
    for k in range(tiers):
        zz = z + 0.08 + k * (h + 0.08)
        for i, f in enumerate((0.12, 0.5, 0.88)):
            x = x0 + (x1 - x0) * f
            box(f"dun{k}{i}", x - 0.07, x + 0.07, -n * (w + gap) / 2, n * (w + gap) / 2, zz - 0.08, zz + 0.005, q["chock"], parent=P)
        for i in range(n):
            y = (i - (n - 1) / 2) * (w + gap)
            m = q["hbeam" if (i + k) % 2 else "hbeam_hi"]
            a, b = x1 + 0.05 * ((i * 3 + k) % 3), x0 - 0.05 * ((i + k * 2) % 3)
            box(f"bmA{k}{i}", a, b, y - w / 2, y + w / 2, zz, zz + t, m, parent=P)
            box(f"bmB{k}{i}", a + 0.01, b - 0.01, y - t / 2, y + t / 2, zz + t, zz + h - t, m, parent=P)
            box(f"bmC{k}{i}", a, b, y - w / 2, y + w / 2, zz + h - t, zz + h, m, parent=P)
    top = z + 0.08 + tiers * (h + 0.08) - 0.08
    e = n * (w + gap) / 2 - gap / 2
    for i, f in enumerate((0.3, 0.7)):
        x = x0 + (x1 - x0) * f
        box(f"bst{i}", x - 0.05, x + 0.05, -e - 0.02, e + 0.02, top - 0.01, top + 0.025, q["band"], parent=P)
        for s in (-1, 1):
            box(f"bss{i}{s}", x - 0.05, x + 0.05, *sorted((s * e, s * (e + 0.025))), z + 0.02, top + 0.02, q["band"], parent=P)


def ellipse(cx, cz, rx, rz, n):
    return [(cx + rx * math.cos(2 * math.pi * i / n), cz + rz * math.sin(2 * math.pi * i / n)) for i in range(n)]
