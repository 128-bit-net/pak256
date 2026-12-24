"""#1073 の案を Blender で描き、敷地の全体の 1 枚（建物）と 1 向きのセル（車両）にする。MIT License。

使い方（リポジトリの直下で。PATH の blender と Pillow が要る。1 本ずつ流す）:
    python -X utf8 docs/records/2026-12-24_oil-chain-ideas/render_ideas.py <モデルの名前> [変種 ...]
途中の絵（3 倍）とログは build/oil_ideas/<モデル>/（git 無視）。縮め方は本番と同じ tools/blender/post.py と cells.py で、
タイルごとのセルに切れること（高さがセルに収まること）も、描くたびに確かめる。灰色の段は本番と同じ tools/greys.py でそろえ、
灯りは tools/lights.py で重ねる。書く物（このフォルダの art/）: <モデル>_<変種>.png（昼。RGBA）と、灯りの <モデル>_<変種>_front.png。
"""
import importlib.util
import os
import re
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "blender"))
sys.path.insert(0, os.path.join(ROOT, "tools"))
from PIL import Image  # noqa: E402

import cells  # noqa: E402
import greys  # noqa: E402
import lights  # noqa: E402
import post  # noqa: E402
import render  # noqa: E402

ART = os.path.join(HERE, "art")


def consts(name):
    """モデルの .py から CELL・ORIGIN_Y・TILES を読む（bpy が無いので import しない）"""
    text = open(os.path.join(HERE, f"{name}.py"), encoding="utf-8").read()
    env = {}
    for key in ("CELL", "ORIGIN_Y", "S", "SX", "SY", "TILES"):
        hit = re.search(rf"^{key} = (.+?)(?:\s+#.*)?$", text, re.M)
        if hit:
            env[key] = eval(hit.group(1), {}, env)
    return env


def main(name, *variants):
    os.makedirs(ART, exist_ok=True)
    c = consts(name)
    work = os.path.join(ROOT, "build", "oil_ideas", name)
    os.makedirs(work, exist_ok=True)
    t = time.time()
    render.run_blender(render.command(render.find_blender(), os.path.join(HERE, f"{name}.py"), work, variants), os.path.join(work, "blender.log"))
    print(f"[{name}] {len(variants)} 枚 {time.time() - t:.0f} 秒", flush=True)
    for v in variants:
        finish(name, v, work, c)


def finish(name, v, work, c):
    if "TILES" in c:
        _, _, nx, ny = c["TILES"]
        full, parts, _ = cells.assemble(work, v, nx, ny, (c["CELL"] // 2, c["ORIGIN_Y"]))
        tops = [p.convert("RGB") for p in parts.values()]
        head = min(next((y for y in range(256) if any(q.getpixel((x, y)) != post.CLEAR for x in range(256))), 256) for q in tops)
        print(f"[{name}] {v}: {nx}x{ny} のセルに切れた。セルの上の余り {head}px", flush=True)
    else:
        full = post.cell(os.path.join(work, f"{v}_raw.png"), c["CELL"], os.path.join(work, f"{v}_mask.png"), rgba=True)
    greys.level_greys(full)
    mask = os.path.join(work, f"{v}_light.png")
    front = None
    if os.path.isfile(mask):
        light = Image.open(mask).convert("RGBA").getchannel("R")
        full, front = lights.apply(full, light, light.width // full.width, front="TILES" in c)
    elif full.mode == "RGB":
        full, _ = lights.apply(full, Image.new("L", full.size, 0), 1)
    full.save(os.path.join(ART, f"{name}_{v}.png"), optimize=True)
    if front is not None:
        front.save(os.path.join(ART, f"{name}_{v}_front.png"), optimize=True)


if __name__ == "__main__":
    main(*sys.argv[1:])
