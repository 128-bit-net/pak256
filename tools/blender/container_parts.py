"""コンテナ 1 つと、その色の材質（広軌の二段積み貨車 #1771 と、標準軌のコンテナ貨車 #1791 が使う）。MIT License。

`blender -b -P tools/blender/run.py -- ...` の中だけで読み込む。座標は親のローカル（m。拡大前）。
"""
from common import box, mat
from road_vehicle_parts import lin
from vehicle_parts import side_y

BOX_HW = 1.22             # コンテナの半幅
TIER = 2.3                # 1 段の高さ


def container(P, m, tag, x0, x1, z0, z1, body, band=None, band_z=(0.36, 0.62), reefer=False):
    """コンテナ 1 つ（x0 > x1）: 面より暗い縁と隅の柱、側面の縦の波、後ろの両開きの戸。band は側面の帯、reefer は前の面の冷やす機械"""
    hw = BOX_HW
    face, rib, edge = m[body], m[body + "_rib"], m[body + "_edge"]
    box(f"cbody{tag}", x1 + 0.03, x0 - 0.03, -hw + 0.03, hw - 0.03, z0 + 0.03, z1 - 0.03, face, parent=P)
    for s in (-1, 1):
        for q, (za, zb) in enumerate(((z0, z0 + 0.17), (z1 - 0.17, z1))):
            box(f"crail{tag}{s}{q}", x1 + 0.01, x0 - 0.01, *side_y(s, hw, -0.14, -0.001), za + 0.001, zb - 0.001, edge, parent=P)
        for q, x in enumerate((x1, x0 - 0.2)):
            box(f"cpost{tag}{s}{q}", x, x + 0.2, *side_y(s, hw, -0.2, 0.0), z0, z1, edge, parent=P)
        n = round((x0 - x1 - 0.4) / 0.88)   # 波は 6px おき
        step = (x0 - x1 - 0.4) / n
        for i in range(n):
            xc = x1 + 0.2 + step * (i + 0.5)
            box(f"cwave{tag}{s}{i}", xc - step * 0.24, xc + step * 0.24, *side_y(s, hw, -0.04, -0.016), z0 + 0.16, z1 - 0.16, rib, parent=P)
        if band:
            box(f"cband{tag}{s}", x1 + 0.19, x0 - 0.19, *side_y(s, hw, -0.04, -0.008), z0 + TIER * band_z[0], z0 + TIER * band_z[1], m[band], parent=P)
    for q, (a, b) in enumerate(((x1, x1 + 0.15), (x0 - 0.15, x0))):   # 端の上下の縁
        for za, zb in ((z0, z0 + 0.17), (z1 - 0.17, z1)):
            box(f"cend{tag}{q}{za:.2f}", a + 0.002, b - 0.002, -hw + 0.19, hw - 0.19, za + 0.002, zb - 0.002, edge, parent=P)
    for i in range(1, 4):   # 屋根の横の継ぎ目
        xc = x1 + (x0 - x1) * i / 4
        box(f"croof{tag}{i}", xc - 0.14, xc + 0.14, -hw + 0.13, hw - 0.13, z1 - 0.05, z1 - 0.012, rib, parent=P)
    # 後ろの端: 両開きの戸の合わせ目と、明るい締め棒 2 本
    box(f"cseam{tag}", x1 + 0.005, x1 + 0.05, -0.07, 0.07, z0 + 0.16, z1 - 0.16, edge, parent=P)
    for y in (-0.55, 0.55):
        box(f"clock{tag}{y}", x1 + 0.004, x1 + 0.05, y - 0.07, y + 0.07, z0 + 0.16, z1 - 0.16, m["bar"], parent=P)
    if reefer:   # 前の端: 冷やす機械（灰の枠と暗い吹き出し口）
        box(f"cunit{tag}", x0 - 0.05, x0 - 0.006, -0.85, 0.85, z0 + 0.3, z1 - 0.3, m["bar"], parent=P)
        box(f"cfan{tag}", x0 - 0.04, x0 - 0.001, -0.6, 0.6, z0 + 1.15, z1 - 0.5, m["dark"], parent=P)
    else:
        for y in (-0.62, 0.0, 0.62):
            box(f"cfw{tag}{y}", x0 - 0.05, x0 - 0.012, y - 0.15, y + 0.15, z0 + 0.16, z1 - 0.16, rib, parent=P)


def paint(prefix, name, rgb, gain=1.1):
    """コンテナの面・波（暗い）・縁（もっと暗い）の材質"""
    return {name + k: mat(f"{prefix}_{name}{k}", lin(rgb, gain * g), rough=0.55, spec=0.4, noise=(3.0, 0.05))
            for k, g in (("", 1.0), ("_rib", 0.84), ("_edge", 0.66))}
