"""#884 の木の案を Blender で描き、等倍（256）と 2 倍（512）のセルにする。MIT License。

使い方（リポジトリの直下で。PATH の blender と Pillow が要る）:
    python -X utf8 docs/records/2026-12-22_tree-ideas/render_ideas.py zelkova_a_4 cedar_b_4 ...
途中の絵（3 倍）とログは build/tree_ideas/（git 無視）。縮め方は tools/blender/post.py（BOX・α 0.5 以上を不透明・特別な色を避ける）。
等倍は、根元につながらない画素の塊を消す（今の draw_trees.py の drop_orphans と同じ決まり）。2 倍は同じ描画を縮めた、見るための絵。
"""
import argparse
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path[:0] = [os.path.join(ROOT, "tools", "blender"), os.path.join(ROOT, "tools")]
from PIL import Image  # noqa: E402

import post  # noqa: E402
import render  # noqa: E402


def keep_root(img, root):
    """根元を含む塊（斜めもつながりに数える）だけを残し、消した画素の数を返す"""
    px = img.load()
    left = {(x, y) for y in range(img.height) for x in range(img.width) if px[x, y] != post.CLEAR}
    if root not in left:
        raise SystemExit(f"根元 {root} に画素が無い")
    seen = [root]
    left.remove(root)
    for x, y in seen:
        for p in ((x + dx, y + dy) for dx in (-1, 0, 1) for dy in (-1, 0, 1)):
            if p in left:
                left.remove(p)
                seen.append(p)
    for p in left:
        px[p] = post.CLEAR
    return len(left)


def double(raw):
    """3 倍の描画（RGBA）を 2 倍の絵（RGB・透明色）にする"""
    big = raw.convert("RGBa").resize((512, 512), Image.BOX).convert("RGBA")
    out = Image.new("RGB", big.size, post.CLEAR)
    out.paste(post.avoid_special(big.convert("RGB")), mask=big.getchannel("A").point(lambda a: 255 if a >= 128 else 0))
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("variants", nargs="+")
    ap.add_argument("--work", default=os.path.join(ROOT, "build", "tree_ideas"))
    ap.add_argument("--out", default=os.path.join(HERE, "cells"))
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    t = time.time()
    got = render.cells(os.path.join(HERE, "tree_ideas.py"), a.work, a.variants)
    for v, img in got.items():
        n = keep_root(img, (128, 191))
        img.save(os.path.join(a.out, f"{v}.png"))
        if v.endswith("_4"):
            two = double(Image.open(os.path.join(a.work, f"{v}_raw.png")))
            keep_root(two, (256, 382))
            two.save(os.path.join(a.out, f"{v}_2x.png"))
        print(f"{v}: 離れた画素を {n} 個消した", flush=True)
    print(f"{len(got)} 枚 {time.time() - t:.0f} 秒", flush=True)


if __name__ == "__main__":
    main()
