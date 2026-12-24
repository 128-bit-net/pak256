"""#1071 の案（変則形の街の建物 4 つと観光地 1 つ）を Blender で描き、夏・雪・夜の絵を組み、セルに切れるかを確かめる。MIT License。

使い方（リポジトリの直下で。PATH の blender と Pillow が要る。1 本ずつ流す）:
    python -X utf8 docs/records/2026-12-24_town-shapes-ideas/render_ideas.py row_shops slab_flats corner_l twin_towers stadium
    python -X utf8 docs/records/2026-12-24_town-shapes-ideas/render_ideas.py row_shops --assemble    # 描かずに、途中の絵から組む
    python -X utf8 docs/records/2026-12-24_town-shapes-ideas/render_ideas.py row_shops 0_winter      # その変種だけ描き直して組む
書く物（このフォルダの cells/）: `<案>_<向き>_<季節>.png`（等倍、RGBA。back = 灯りを打ち消していない昼の絵）・`<案>_<向き>_night.png`（夜の見た目の近似、RGBA）。
途中の絵とログは build/town_shapes/<案>/（git 無視）。縮め方・灰色の段・灯りの置き方・セルの切り方は本番と同じ道具（tools/blender/post.py・cells.py、tools/greys.py・lights.py）。
"""
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path[:0] = [os.path.join(ROOT, "tools"), os.path.join(ROOT, "tools", "blender"), os.path.join(ROOT, "objects", "city", "headquarters", "blender")]
from PIL import Image, ImageChops  # noqa: E402

import cells as C  # noqa: E402
import lights  # noqa: E402
import post  # noqa: E402
import zoom_preview as Z  # noqa: E402
from greys import level_greys  # noqa: E402
from render_headquarters import light_mask  # noqa: E402

# 名前: (配置 0 のタイル数 x・y, 全体の絵の一辺, 敷地の中心の y)
IDEAS = {"row_shops": (3, 1, 512, 320), "slab_flats": (3, 1, 512, 340), "corner_l": (2, 2, 512, 320), "twin_towers": (3, 3, 768, 520), "stadium": (4, 4, 1024, 640)}
VARIANTS = ("0_summer", "0_winter", "1_summer", "1_winter", "2_summer")
WORK = os.path.join(ROOT, "build", "town_shapes")
OUT = os.path.join(HERE, "cells")


def night(back, front):
    """夜の見た目の近似（tools/zoom_preview.py の等倍と同じ式）。透明な所は透明のまま"""
    out = Image.new("RGBA", back.size)
    b, f, o = back.load(), front.load(), out.load()
    for y in range(back.height):
        for x in range(back.width):
            p = b[x, y]
            if not p[3]:
                continue
            c = Z.NIGHT.get(p[:3]) or tuple(int(v * d) for v, d in zip(p[:3], Z.DARK))
            q = f[x, y]
            if q[3]:
                n = Z.NIGHT.get(q[:3], q[:3])
                w = (lights.level(q[3]) + 1) / 32
                c = tuple(round(u + (v - u) * w) for u, v in zip(c, n))
            o[x, y] = (*c, 255)
    return out


def finish(key):
    nx, ny, size, oy = IDEAS[key]
    work = os.path.join(WORK, key)
    for v in VARIANTS:
        d = int(v[0])
        tx, ty = (nx, ny) if d % 2 == 0 else (ny, nx)
        need = None
        for cell, origin in ((256, (128, 192)), (512, (256, 320))):      # どの大きさのセルに入るか
            try:
                full, cs = C.cut(os.path.join(work, f"{v}_raw.png"), os.path.join(work, f"{v}_tiles.png"), tx, ty, (size // 2, oy), cell, origin)
            except SystemExit as e:
                if cell == 512:
                    raise
                print(f"[{key}] {v}: 256 のセルに入らない（{e}）", flush=True)
                continue
            assert C.reassemble(cs, size, tx, ty, (size // 2, oy), cell, origin).tobytes() == full.tobytes()
            top = min(ImageChops.difference(c, Image.new("RGB", c.size, post.CLEAR)).getbbox()[1] for c in cs.values() if c.getcolors(1) is None)
            empty = [t for t, c in cs.items() if all(p == post.CLEAR for p in c.getdata())]
            need = f"{cell} のセル {tx * ty} 枚に入る（上の余り {top}px、空の升 {len(empty)}）"
            break
        level_greys(full)
        mask = light_mask(os.path.join(work, f"{v}_light.png"), size)
        back, front = lights.apply(full, mask, mask.width // size)
        lit = sum(1 for a in front.getchannel("A").getdata() if a)
        img = full.convert("RGBA")
        img.putdata([(0, 0, 0, 0) if p[:3] == post.CLEAR else p for p in img.getdata()])
        os.makedirs(OUT, exist_ok=True)
        img.save(os.path.join(OUT, f"{key}_{v}.png"), optimize=True)
        if v in ("0_summer", "1_summer"):
            night(back, front).save(os.path.join(OUT, f"{key}_{d}_night.png"), optimize=True)
        n = sum(1 for a in img.getchannel("A").getdata() if a)
        print(f"[{key}] {v}: {need}、灯りの画素 {lit}（不透明 {n} の {100 * lit / n:.1f}%）", flush=True)


def main(*args):
    import render
    keys = [a for a in args if a in IDEAS] or list(IDEAS)
    for key in keys:
        if "--assemble" not in args:
            for v in [v for v in VARIANTS if v in args] or VARIANTS:
                t = time.time()
                work = os.path.join(WORK, key)
                os.makedirs(work, exist_ok=True)
                render.run_blender(render.command(render.find_blender(None), os.path.join(HERE, f"{key}.py"), work, (v,)), os.path.join(work, f"{v}.log"))
                print(f"[{key}] {v}: 描画 {time.time() - t:.0f} 秒", flush=True)
        finish(key)


if __name__ == "__main__":
    main(*sys.argv[1:])
