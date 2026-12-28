"""正方形でない街の建物の絵（配置 0・1 × 夏・雪と、夜の灯り）を Blender で描いて書き出す（#1092）。MIT License。

作りは大きな建物（objects/city/large_buildings/blender/render_large_buildings.py）と同じ: 敷地の全体を 1 枚に描き、タイル番号の絵で升ごとのセルに切る。
使い方（Blender と Pillow が要る。CI では流さない。書き出した PNG は git に入れる）:
    python -X utf8 objects/city/town_blocks/blender/render_town_blocks.py
    python -X utf8 objects/city/town_blocks/blender/render_town_blocks.py row_shops                 # 1 つの物だけ
    python -X utf8 objects/city/town_blocks/blender/render_town_blocks.py row_shops --only 0_winter  # 途中の絵だけ描き直す（PNG は書かない）
    python -X utf8 objects/city/town_blocks/blender/render_town_blocks.py row_shops --assemble    # 描かずに、途中の絵から PNG を組む
シートの並びは ../draw_town_blocks.py と同じ。途中の絵とログは build/blender/town_blocks/<物>/（git 無視）。
"""
import argparse
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.dirname(HERE)  # objects/city/town_blocks/
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "objects", "city", "headquarters", "blender"))
sys.path.insert(0, OUT)
sys.path.insert(0, os.path.join(ROOT, "tools", "blender"))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import cells  # noqa: E402
import lights  # noqa: E402
import post  # noqa: E402
import render  # noqa: E402
from greys import level_art  # noqa: E402
from render_headquarters import light_mask  # noqa: E402
import kept  # noqa: E402
from draw_town_blocks import BUILDINGS, SEASONS, columns, layouts, row, size  # noqa: E402

FRAME, SITE_ORIGIN = 512, (256, 320)   # 全体の絵の一辺と、敷地の中心の地面
BRIGHT, SOFT_ALPHA = 120, 40           # 明るい面の灯りの角を薄くする（大きな建物と同じ）
VARIANTS = tuple(f"{d}_{s}" for d in range(4) for s in SEASONS)


def variants(b):
    return tuple(f"{d}_{s}" for d in range(layouts(b)) for s in SEASONS)


def origin(b):
    """セルの中の、足元の菱形の中心"""
    return (128, 192) if b["cell"] == 256 else (256, 320)


def split(layer, parts, b, nx, ny):
    """全体の絵 layer（RGBA）を、parts（cells.assemble のセル）と同じ画素の分け方で {(tx, ty): セル} に切る"""
    out = {}
    cell = b["cell"]
    for (tx, ty), part in parts.items():
        wx, wy = cells.window(tx, ty, nx, ny, SITE_ORIGIN, cell, origin(b))
        own = post.Image.new("L", part.size)
        own.putdata([0 if p == post.CLEAR else 255 for p in part.get_flattened_data()])
        out[(tx, ty)] = post.Image.new("RGBA", part.size)
        out[(tx, ty)].paste(layer.crop((wx, wy, wx + cell, wy + cell)), (0, 0), own)
    return out


def join(parts, b, nx, ny):
    """セルを元の位置に重ねて戻した全体の絵（RGBA）"""
    out = post.Image.new("RGBA", (FRAME, FRAME))
    for (tx, ty), part in parts.items():
        out.paste(part, cells.window(tx, ty, nx, ny, SITE_ORIGIN, b["cell"], origin(b)),
                  part.getchannel("A").point(lambda a: 255 if a else 0))
    return out


def fill_edge(full, parts, b, nx, ny):
    """敷地の下の 2 辺で、1 画素おきに空く画素を、すぐ上の画素の色で塗る（全体の絵とセルの両方）。塗った数を返す。
    空けたままだと、手前の歩道との間に芝が点線で見える"""
    px, count, cell = full.load(), 0, b["cell"]
    cx, cy = SITE_ORIGIN
    x0, width = cx - 64 * (nx + ny), 128 * (nx + ny)
    south = cx + 64 * (nx - ny)
    west_y, east_y = cy + 32 * (ny - nx), cy + 32 * (nx - ny)
    for x in range(x0, x0 + width):
        at = (x, west_y + (x - x0) // 2 if x < south else east_y + (x0 + width - 1 - x) // 2)
        up, side = (at[0], at[1] - 1), (x0 + ((x - x0) ^ 1), at[1])
        if px[at] != post.CLEAR or post.CLEAR in (px[up], px[side]):
            continue
        for (tx, ty), part in parts.items():
            wx, wy = cells.window(tx, ty, nx, ny, SITE_ORIGIN, cell, origin(b))
            q = (up[0] - wx, up[1] - wy)
            if 0 <= q[0] < cell and 0 <= q[1] < cell - 1 and part.getpixel(q) != post.CLEAR:
                part.putpixel((q[0], q[1] + 1), px[up])
                px[at] = px[up]
                count += 1
                break
    return count


def soften_corners(back, front):
    """明るい面の灯りの角の画素を、さらに薄くする（大きな建物と同じ。斜めの縁の角が昼に暗い点線に見えないように）"""
    fp, bp = front.load(), back.load()
    box = front.getbbox() or (0, 0, 0, 0)
    lit = {(x, y) for y in range(box[1], box[3]) for x in range(box[0], box[2]) if fp[x, y][3]}
    for x, y in lit:
        if sum(bp[x, y][:3]) > BRIGHT * 3 and lights.corner(lit, x, y):
            fp[x, y] = fp[x, y][:3] + (min(fp[x, y][3], SOFT_ALPHA),)


def sheet(b, work):
    """途中の絵から、物 b のシート（RGBA。上の 4 行が back、下の 4 行が front）を組む"""
    cell = b["cell"]
    old = kept.load(os.path.join(OUT, f"{b['key']}.png"), cell, columns(b)) if layouts(b) > kept.OLD_LAYOUTS else None
    out = post.Image.new("RGBA", (cell * columns(b), cell * layouts(b) * len(SEASONS) * 2))
    for v in variants(b):
        d, s = int(v.split("_")[0]), v.split("_")[1]
        nx, ny = size(b, d)
        full, parts, _ = cells.assemble(work, v, nx, ny, SITE_ORIGIN, cell, origin(b))
        fill_edge(full, parts, b, nx, ny)
        path = os.path.join(work, f"{v}_light.png")
        if not os.path.isfile(path):
            raise SystemExit(f"灯りのマスクが無い: {path}")
        mask = light_mask(path, full.width)
        # 灰色の段をそろえてから灯りを置き（昼の打ち消しを崩さない）、置いてから切る（灯りが升の境で切れない）
        layers = lights.apply(level_art(full, f"city/town_blocks/{b['key']}"), mask, mask.width // full.width)
        soften_corners(*layers)
        for i, (layer, name) in enumerate(zip(layers, ("", "_front"))):
            layer.save(os.path.join(work, f"full_{v}{name}.png"))
            got = split(layer, parts, b, nx, ny)
            if join(got, b, nx, ny).tobytes() != layer.tobytes():
                raise SystemExit(f"{b['key']} {v}{name}: 升に切って戻した絵が、全体の絵と違う")
            for (tx, ty), part in got.items():
                out.paste(part, ((ty * nx + tx) * cell, row(b, d, s == "winter", bool(i)) * cell))
        if old and d < kept.OLD_LAYOUTS:
            for front in (False, True):
                kept.restore(out, old, cell, row(b, d, s == "winter", front), kept.old_row(old, d, s == "winter", front, cell), f"{b['key']} {v}")
    return out


def main(argv=None):
    keys = [b["key"] for b in BUILDINGS]
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("names", nargs="*", help=f"描く物（{' '.join(keys)}。省くと全部）")
    ap.add_argument("--blender", help="Blender の実行ファイル（省くと環境変数 SHEET_BLENDER、PATH の blender）")
    ap.add_argument("--work", default=os.path.join(ROOT, "build", "blender", "town_blocks"), help="途中の絵とログの置き場")
    ap.add_argument("--only", nargs="+", choices=VARIANTS, help="描く変種（<配置>_<季節>）。途中の絵だけを描く")
    ap.add_argument("--assemble", action="store_true", help="描かずに、途中の絵（全部の変種）からシートを組む")
    a = ap.parse_args(argv)
    unknown = set(a.names) - set(keys)
    if unknown:
        ap.error(f"知らない名前: {' '.join(sorted(unknown))}")
    if a.only and a.assemble:
        ap.error("--only と --assemble は一緒に使わない")
    for b in BUILDINGS:
        if a.names and b["key"] not in a.names:
            continue
        work = os.path.join(os.path.abspath(a.work), b["key"])
        os.makedirs(work, exist_ok=True)
        if not a.assemble:
            names = a.only or variants(b)
            render.run_blender(render.command(render.find_blender(a.blender), os.path.join(HERE, f"{b['key']}.py"), work, names),
                               os.path.join(work, f"blender_{names[0]}.log"))
        if a.only:
            print(f"[town_blocks] {b['key']} の {' '.join(a.only)} を {work} に描いた（PNG は --assemble で組む）", flush=True)
            continue
        sheet(b, work).save(os.path.join(OUT, f"{b['key']}.png"), optimize=True)
        print(f"[town_blocks] {b['key']}.png を書いた", flush=True)


if __name__ == "__main__":
    main()
