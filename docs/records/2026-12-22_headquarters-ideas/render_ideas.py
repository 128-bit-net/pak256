"""#906 の本社の案を Blender で描き、タイルごとの 256 のセルに切れるかを確かめて、敷地の 1 枚にする。MIT License。

使い方（リポジトリの直下で。PATH の blender と Pillow が要る。1 本ずつ流す）:
    python -X utf8 docs/records/2026-12-22_headquarters-ideas/render_ideas.py a1 a2 a3 b1 b2 b3
書く物: `<案><段>.png`（等倍。透明色 #E7FFFF。会社の色は、色1・色2 の 8 段の RGB のまま）。
途中の絵とログは build/headquarters_ideas/（git 無視）。
縮め方・セルの切り方は本番と同じ（tools/blender/post.py・cells.py）。cells.render_site は会社の色のマスクを見ないので、ここで重ねる。
"""
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "blender"))
from PIL import Image  # noqa: E402

import cells as C  # noqa: E402
import post  # noqa: E402

# 名前: (モデル, 変種, タイル数, 全体の絵の一辺, 敷地の中心の y)
IDEAS = {**{f"a{v}": ("hq_a.py", str(v), 2, 512, 320) for v in (1, 2, 3)},
         "b1": ("hq_b1.py", "1", 1, 256, 192), "b2": ("hq_b2.py", "2", 2, 512, 320), "b3": ("hq_b3.py", "3", 3, 768, 448)}


def finish(key, work):
    model, v, n, size, oy = IDEAS[key]
    origin = (size // 2, oy)
    raw = os.path.join(work, f"{v}_raw.png")
    full, cs = C.cut(raw, os.path.join(work, f"{v}_tiles.png"), n, n, origin)       # 256 のセルに入らなければ、ここで止まる
    plain = full.copy()
    post.apply_mask(full, os.path.join(work, f"{v}_mask.png"), 3)
    top = 256
    for (tx, ty), c in cs.items():                       # 会社の色を、切ったセルにも重ねる
        wx, wy = C.window(tx, ty, n, n, origin)
        px, src, fp = c.load(), plain.load(), full.load()
        for y in range(256):
            for x in range(256):
                if px[x, y] != post.CLEAR:
                    assert px[x, y] == src[wx + x, wy + y]
                    px[x, y] = fp[wx + x, wy + y]
                    top = min(top, y)
    assert C.reassemble(cs, size, n, n, origin).tobytes() == full.tobytes(), "セルを組み直した絵が 1 枚の絵と違う"
    y0, y1 = full.height, 0
    for y in range(size):
        if any(p != post.CLEAR for p in full.crop((0, y, size, y + 1)).get_flattened_data()):
            y0, y1 = min(y0, y), y + 1
    box = (0, max(0, oy - 64 * n - 128) if n > 1 else 0, size, oy + 64 * n)
    assert box[1] <= y0 and y1 <= box[3], (box, y0, y1)
    full.crop(box).save(os.path.join(HERE, f"{key}.png"), optimize=True)
    print(f"[{key}] 256 のセル {n * n} 枚に入った（一番上の画素はセルの上から {top}px）", flush=True)


def main(*keys):
    import render
    for key in keys or IDEAS:
        t = time.time()
        work = os.path.join(ROOT, "build", "headquarters_ideas", key)
        os.makedirs(work, exist_ok=True)
        render.run_blender(render.command(render.find_blender(None), os.path.join(HERE, IDEAS[key][0]), work, (IDEAS[key][1],)), os.path.join(work, "blender.log"))
        print(f"[{key}] 描画 {time.time() - t:.0f} 秒", flush=True)
        finish(key, work)


if __name__ == "__main__":
    main(*sys.argv[1:])
