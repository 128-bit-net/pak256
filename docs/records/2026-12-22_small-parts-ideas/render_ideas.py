"""#931 の案のうち、Blender で描く物を描いて cells/ に書く。MIT License。

使い方（リポジトリの直下で。PATH の blender と numpy・Pillow が要る。1 本ずつ流す）:
    python -X utf8 docs/records/2026-12-22_small-parts-ideas/render_ideas.py [site_a fence_b power ...]   名前の頭で選ぶ（省くと全部）
途中の絵（3 倍）とログは build/small_parts_ideas/（git 無視）。縮め方は本番と同じ tools/blender/post.py。
"""
import os
import sys
import time

import numpy as np
from PIL import Image

import tile_art as T

sys.path.insert(0, os.path.join(T.ROOT, "tools", "blender"))
import render  # noqa: E402

CELLS = os.path.join(T.HERE, "cells")
WORK = os.path.join(T.ROOT, "build", "small_parts_ideas")
SITES = ("site_a", "site_b")
OTHERS = [f"fence_{i}_{k}" for i in "ab" for k in ("left", "back", "both")] + [f"power_{k}_{f}" for k in ("source", "dest") for f in (0, 1)]
COLUMNS = {"left": (0, 128), "back": (128, 256), "both": (0, 256)}      # 柵の絵を置く列


def finish(name, imgs):
    a = np.array(imgs[name])
    if name.startswith("site"):
        # 地面は菱形の画素だけ、菱形の外は柵などの絵だけにする（隣の升とのすき間も重なりも出ない）
        _, mask = T.sample(np.ones((T.N, T.N)))
        a = np.where(mask[..., None], a, np.array(imgs[name + "_things"]))
        assert (a[mask][:, 3] == 255).all(), "菱形に穴がある"
        out = f"construction_{name[-1]}"
    elif name.startswith("fence"):
        lo, hi = COLUMNS[name.split("_")[2]]
        a[:, :lo], a[:, hi:] = 0, 0
        out = name
    else:
        _, kind, frame = name.split("_")
        out = f"power_{kind}_b_{frame}"
    a[a[..., 3] == 0] = 0
    os.makedirs(CELLS, exist_ok=True)
    Image.fromarray(a).save(os.path.join(CELLS, out + ".png"), optimize=True)


def main(*heads):
    names = [n for n in (*SITES, *OTHERS) if not heads or n.startswith(tuple(heads))]
    variants = [v for n in names for v in ((n, n + "_things") if n in SITES else (n,))]
    t = time.time()
    imgs = render.cells(os.path.join(T.HERE, "models.py"), WORK, variants, rgba=True)
    for n in names:
        finish(n, imgs)
    print(f"{len(variants)} 枚 {time.time() - t:.0f} 秒", flush=True)


if __name__ == "__main__":
    main(*sys.argv[1:])
