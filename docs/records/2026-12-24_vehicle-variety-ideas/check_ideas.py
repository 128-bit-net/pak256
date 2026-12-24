"""#1074 の案のシートを数で確かめる（numpy と Pillow）。MIT License。

    python -X utf8 docs/records/2026-12-24_vehicle-variety-ideas/check_ideas.py

シートごとに 1 行: 半透明の画素・決めた物（会社の色1・車両の灯り）のほかの特別な色・離れた画素のかたまり・灰色のまだら
（8 段に落とした灰色で、赤と青が緑より 1 段上 = 赤紫、緑が上 = 緑）の割合・会社の色の割合・外接枠のずれ（決まりの位置との差の最大）・PNG の大きさ。
"""
import os
import sys

import numpy as np
from PIL import Image

import compose as C

sys.path.insert(0, os.path.join(C.ROOT, "tools"))
import playercolor  # noqa: E402
import vehicles as V  # noqa: E402
from specialcolors import SPECIAL_COLORS  # noqa: E402

PC1 = {r << 16 | g << 8 | b for r, g, b in playercolor.PALETTE[:8]}
LIGHTS = {0x57656F, 0x4D4D4D, 0xC9C9C9, 0xFF211D}
ROAD_W, RAIL_W = {"bus": 2.5 * 1.22, "truck": 2.5 * 1.40}, {"tram": 2.2 * 1.40, "emu": 2.8 * 1.40}


def islands(a):
    left = set(zip(*np.nonzero(a)))
    n = 0
    while left:
        todo, n = [left.pop()], n + 1
        while todo:
            y, x = todo.pop()
            for q in ((y + i, x + j) for i in (-1, 0, 1) for j in (-1, 0, 1)):
                if q in left:
                    left.remove(q)
                    todo.append(q)
    return n


def frame(name, d, size):
    """決まりの足元（前の端が基準点、長さ length、幅）の、画面の左・右・下（車輪の下端は地面）"""
    road = name[1] == "-" or name.startswith("bus")
    w = ROAD_W["bus" if name.startswith("bus") else "truck"] if road else RAIL_W[name[:3] if name.startswith("emu") else "tram"]
    pts = [V.to_screen(x, y) for x, y in V.footprint(d, C.length(name), w, V.FRONT_UNITS, centered=not road)]
    off = (size - 256) // 2
    return min(p[0] for p in pts) + off, max(p[0] for p in pts) + off, max(p[1] for p in pts) + off


def main():
    bad = 0
    for name, (f, size, _) in C.IDEAS.items():
        half = other = loose = 0
        grey = purple = green = pc = opaque = 0
        worst = [0.0, 0.0, 0.0]
        for d in C.DIRS:
            im = C.cell(name, d)
            a = im[..., 3] > 0
            half += int(((im[..., 3] > 0) & (im[..., 3] < 255)).sum())
            code = (im[..., 0].astype(int) << 16 | im[..., 1].astype(int) << 8 | im[..., 2])[a]
            special = np.isin(code, list(SPECIAL_COLORS))
            other += int((special & ~np.isin(code, list(PC1 | LIGHTS))).sum())
            pc, opaque = pc + int(np.isin(code, list(PC1)).sum()), opaque + code.size
            loose += islands(a) - 1
            rgb = im[..., :3][a].astype(int)
            g = (rgb.max(1) - rgb.min(1) <= 24) & ~special
            q = rgb[g] >> 3
            grey += int(g.sum())
            purple += int(((q[:, 0] > q[:, 1]) & (q[:, 2] > q[:, 1])).sum())
            green += int(((q[:, 1] > q[:, 0]) & (q[:, 1] > q[:, 2])).sum())
            x0, _, x1, y1 = C.trim(im)
            left, right, low = frame(name, d, size)
            worst = [max(w, abs(v)) for w, v in zip(worst, (x0 - left, x1 - right, y1 - low))]
        kb = os.path.getsize(os.path.join(C.HERE, f + ".png")) / 1024
        bad += half + other + loose
        print(f"{f}: 半透明 {half}、ほかの特別な色 {other}、離れたかたまり {loose}、赤紫 {purple / grey:.2%}、緑 {green / grey:.2%}、会社の色 {pc / opaque:.0%}、"
              f"枠との差 左 {worst[0]:.1f} 右 {worst[1]:.1f} 下 {worst[2]:.1f}px、{kb:.0f}KB")
    print("直す所あり" if bad else "半透明・特別な色・離れたかたまりは 0")


if __name__ == "__main__":
    main()
