"""#1171 の案を Blender で描き、敷地の全体の 1 枚（建物）と 1 向きのセル（車両）にする。MIT License。

使い方（リポジトリの直下で。PATH の blender と Pillow・numpy が要る。1 本ずつ流す）:
    python -X utf8 docs/records/2026-12-25_steel-chain-ideas/render_ideas.py <モデルの名前> <変種> [...]
途中の絵（3 倍）とログは build/steel_ideas/<モデル>/（git 無視）。縮め方は本番と同じ tools/blender/post.py と cells.py で、
タイルごとのセル（モデルの TALL。省くと 256）に切れることも、描くたびに確かめる。灰色のそろえ方は製油所と同じ（level.py → tools/greys.py の level_steps・level_greys）。
灯りは tools/lights.py と、溶けた鉄だけ molten.py。書く物（build/steel_ideas/art/）: <モデル>_<変種>.png（RGBA）と <モデル>_<変種>_front.png。
--finish を付けると、描かずに途中の絵から組み直す。
"""
import os
import re
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "objects", "industry", "oil_chain", "blender"))
sys.path.insert(0, os.path.join(ROOT, "tools", "blender"))
sys.path.insert(0, os.path.join(ROOT, "tools"))
sys.path.insert(0, HERE)
import numpy as np  # noqa: E402
from PIL import Image  # noqa: E402

import cells  # noqa: E402
import greys  # noqa: E402
import lights  # noqa: E402
import molten  # noqa: E402
import post  # noqa: E402
import render  # noqa: E402
from level import level  # noqa: E402

ART = os.path.join(ROOT, "build", "steel_ideas", "art")


def consts(name):
    """モデルの .py から定数を読む（bpy が無いので import しない）。今の車両を読むモデルは 512 か 256"""
    text = open(os.path.join(HERE, f"{name}.py"), encoding="utf-8").read()
    env = {"CELL": 512 if "wagon" in name else 256, "ORIGIN_Y": 320 if "wagon" in name else 192}
    for key in ("CELL", "ORIGIN_Y", "S", "TALL", "TILES"):
        hit = re.search(rf"^{key} = (.+?)(?:\s+#.*)?$", text, re.M)
        if hit:
            env[key] = eval(hit.group(1), {}, env)
    return env


def main(name, *variants):
    redraw = "--finish" not in variants
    variants = [v for v in variants if v != "--finish"]
    os.makedirs(ART, exist_ok=True)
    c = consts(name)
    work = os.path.join(ROOT, "build", "steel_ideas", name)
    os.makedirs(work, exist_ok=True)
    if redraw:
        t = time.time()
        render.run_blender(render.command(render.find_blender(), os.path.join(HERE, f"{name}.py"), work, variants), os.path.join(work, "blender.log"))
        print(f"[{name}] {len(variants)} 枚 {time.time() - t:.0f} 秒", flush=True)
    for v in variants:
        finish(name, v, work, c)


def headroom(parts, cell):
    """セルの上の、使っていない行の数（いちばん少ないタイル）"""
    return min(next((y for y in range(cell) if any(q.getpixel((x, y)) != post.CLEAR for x in range(cell))), cell) for q in parts.values())


def finish(name, v, work, c):
    site = "TILES" in c
    if site:
        nx, ny = c["TILES"][2:]
        cell = c.get("TALL", 256)
        org = (cell // 2, 192 if cell == 256 else 320)
        full, parts, _ = cells.assemble(work, v, nx, ny, (c["CELL"] // 2, c["ORIGIN_Y"]), cell, org)
        print(f"[{name}] {v}: {nx}x{ny} の {cell} のセルに切れた。セルの上の余り {headroom(parts, cell)}px", flush=True)
        level(full)
        a = np.array(full)
        spread = a[..., :3].max(axis=2) - a[..., :3].min(axis=2)      # 屋根と舗装の、1 色だけ段のずれた斑。色味のある灰（差が 8 を超える）に掛けると、茶と灰の斑になるので除く
        a[..., :3] = np.where((spread <= 8)[..., None], greys.level_steps(a[..., :3]), a[..., :3])
        full.paste(Image.fromarray(a, full.mode))
    else:
        full = post.cell(os.path.join(work, f"{v}_raw.png"), c["CELL"], os.path.join(work, f"{v}_mask.png"), rgba=True)
    greys.level_greys(full)
    path = os.path.join(work, f"{v}_light.png")
    front = None
    if os.path.isfile(path):
        light = Image.open(path).convert("RGBA").getchannel("R")
        ss = light.width // full.width
        rest, hot = molten.split(light, ss)
        full, front = lights.apply(full, rest, ss, front=site)
        if hot:
            molten.pour(full, front, hot)
            print(f"[{name}] {v}: 溶けた鉄の画素 {len(hot)}", flush=True)
    elif full.mode == "RGB":
        full, _ = lights.apply(full, Image.new("L", full.size, 0), 1)
    full.save(os.path.join(ART, f"{name}_{v}.png"), optimize=True)
    if front is not None:
        front.save(os.path.join(ART, f"{name}_{v}_front.png"), optimize=True)


if __name__ == "__main__":
    main(*sys.argv[1:])
