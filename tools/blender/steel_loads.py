"""Blender で描く車両の、鋼材（Stahl）の積み荷: 横に寝かせたコイル（丸めた鋼板）と、受ける木のくさび（#1185）。MIT License。

`blender -b -P tools/blender/run.py -- ...` の中だけで読み込む（bpy が要る。モデルは `from steel_loads import ...`）。
標準軌の貨車（objects/vehicle/rail/steel_wagon）と道路のトラック（objects/vehicle/road/steel_truck）が共有する。形は案（#1171）の物。
座標はモデルの座標（親のローカル。m、拡大の前）: x = 前（前の端が 0、後ろへ負）、y = 右、z = 上。
"""
from common import cyl, mat
from vehicle_parts import hull


def materials(prefix):
    return {
        "coil": mat(prefix + "_coil", (0.330, 0.350, 0.375), rough=0.36, metal=0.4, spec=0.5, noise=(3.0, 0.05)),
        "coil_end": mat(prefix + "_coil_end", (0.50, 0.515, 0.535), rough=0.42, metal=0.3, spec=0.5),
        "core": mat(prefix + "_core", (0.020, 0.020, 0.022), rough=0.8),
        "band": mat(prefix + "_band", (0.060, 0.062, 0.068), rough=0.6),
        "chock": mat(prefix + "_chock", (0.230, 0.140, 0.075), rough=0.9),
    }


def coil(P, m, tag, x, z, r, hw, kz):
    """コイル 1 本（軸は左右、半径 r、半幅 hw）。z は下の面、kz は親の拡大で縦に伸びる分を打ち消す倍率（横から見て丸くする）。
    端の面は、縁・巻きの帯・真ん中の穴を 6mm ずつ外へずらした円板（同じ平面で重ねない。#799）"""
    parts = [cyl(f"coil{tag}", x, 0, 0, r, 2 * hw, "y", m["coil"], verts=40, parent=P),
             cyl(f"coilband{tag}", x, 0, 0, r * 1.012, 0.16, "y", m["band"], verts=40, parent=P)]
    for s in (-1, 1):
        for k, (f, key) in enumerate(((0.96, "coil_end"), (0.70, "coil"), (0.64, "coil_end"), (0.36, "core"))):
            parts.append(cyl(f"coilend{tag}{s}{k}", x, s * (hw + 0.002 + 0.006 * k), 0, r * f, 0.03, "y", m[key], verts=40, parent=P))
    for o in parts:
        o.scale = (1, 1, kz)
        o.location.z = z + r * kz


def chocks(P, m, xs, z, r, hw):
    """コイルの前後を止める木のくさび（xs はコイルの中心の並び。空の絵にも置く）"""
    for i, x in enumerate(xs):
        for s in (-1, 1):
            hull(f"chock{i}{s}", [(x + s * a, y, z + b) for a, b in ((r * 0.42, 0.0), (r * 1.05, 0.0), (r * 1.05, r * 0.42), (r * 0.80, r * 0.42)) for y in (-hw, hw)],
                 m["chock"], P)
