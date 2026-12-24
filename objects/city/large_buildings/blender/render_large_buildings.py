"""2x2 升の大きな市内建築物の絵（4 つの向き × 夏・雪と、夜の灯り）を Blender で描いて書き出す（#1052）。MIT License。

作りは本社（objects/city/headquarters/blender/render_headquarters.py）と同じ: 敷地の全体を 1 枚に描き、タイル番号の絵でタイルごとのセルに切る。
切ったセルを元の位置に戻した絵が全体の絵と同じであることも、組むたびに確かめる（tools/blender/cells.py）。

使い方（Blender と Pillow が要る。CI では流さない。書き出した PNG は git に入れる）:
    python -X utf8 objects/city/large_buildings/blender/render_large_buildings.py
    python -X utf8 objects/city/large_buildings/blender/render_large_buildings.py office_tower_white                 # 1 つの物だけ
    python -X utf8 objects/city/large_buildings/blender/render_large_buildings.py office_tower_white --only 0_winter  # 途中の絵だけ描き直す（PNG は書かない）
    python -X utf8 objects/city/large_buildings/blender/render_large_buildings.py office_tower_white --assemble       # 描かずに、途中の絵から PNG を組む
シートの並びは ../draw_large_buildings.py と同じ。途中の絵とログは build/blender/large_buildings/<物>/（git 無視）。
全体の 1 枚（back・front）も、そこの full_<配置>_<季節>.png・full_<配置>_<季節>_front.png に書く。
--only を並べて別々に流してよい（ログは変種ごとに分かれる。枠は render.py が取る）。
"""
import argparse
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.dirname(HERE)  # objects/city/large_buildings/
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
from draw_large_buildings import BUILDINGS, CELL, LAYOUTS, N, SEASONS  # noqa: E402

SITE_ORIGIN = (384, 448)   # 全体の絵（768）の中の、敷地の中心の地面（parts_large の FRAME・ORIGIN_Y）
ORIGIN = (256, 320)        # セルの中の、足元の菱形の中心
BRIGHT, SOFT_ALPHA = 120, 40   # soften_corners: 明るい面とみなす明るさと、角の α（(段 + 1) が 8 の倍数にならない値。tools/lights.py）
VARIANTS = tuple(f"{d}_{s}" for d in range(LAYOUTS) for s in SEASONS)


def split(layer, parts):
    """全体の絵 layer（RGBA）を、parts（cells.assemble のセル）と同じ画素の分け方で {(tx, ty): セル} に切る"""
    out = {}
    for (tx, ty), part in parts.items():
        wx, wy = cells.window(tx, ty, N, N, SITE_ORIGIN, CELL, ORIGIN)
        own = post.Image.new("L", part.size)
        own.putdata([0 if p == post.CLEAR else 255 for p in part.get_flattened_data()])
        out[(tx, ty)] = post.Image.new("RGBA", part.size)
        out[(tx, ty)].paste(layer.crop((wx, wy, wx + CELL, wy + CELL)), (0, 0), own)
    return out


def join(parts):
    """セルを元の位置に重ねて戻した全体の絵（RGBA）"""
    out = post.Image.new("RGBA", (768, 768))
    for (tx, ty), part in parts.items():
        out.paste(part, cells.window(tx, ty, N, N, SITE_ORIGIN, CELL, ORIGIN), part.getchannel("A").point(lambda a: 255 if a else 0))
    return out


def fill_edge(full, parts):
    """敷地の下の 2 辺で、1 画素おきに空く画素を、すぐ上の画素の色で塗る（full と、その画素を持つセルの両方。街の建物の shadow.fill_edge と同じ）。
    空けたままだと、手前の歩道との間に芝が点線で見える。塗った数を返す"""
    px, count = full.load(), 0
    x0, w = SITE_ORIGIN[0] - 128 * N, 256 * N
    for x in range(w):
        at = (x0 + x, SITE_ORIGIN[1] + min(x, w - 1 - x) // 2)
        up, side = (at[0], at[1] - 1), (x0 + (x ^ 1), at[1])
        if px[at] != post.CLEAR or post.CLEAR in (px[up], px[side]):
            continue
        for (tx, ty), part in parts.items():
            wx, wy = cells.window(tx, ty, N, N, SITE_ORIGIN, CELL, ORIGIN)
            q = (up[0] - wx, up[1] - wy)
            if 0 <= q[0] < CELL and 0 <= q[1] < CELL - 1 and part.getpixel(q) != post.CLEAR:
                part.putpixel((q[0], q[1] + 1), px[up])
                px[at] = px[up]
                count += 1
                break
    return count


def soften_corners(back, front):
    """明るい面（ガラスの屋根）の灯りの角の画素を、さらに薄くする。角は昼の打ち消しをしない（lights.corner）ので、そのままだと、
    斜めの縁の階段の角が、昼に暗い点線に見える"""
    fp, bp = front.load(), back.load()
    box = front.getbbox() or (0, 0, 0, 0)
    lit = {(x, y) for y in range(box[1], box[3]) for x in range(box[0], box[2]) if fp[x, y][3]}
    for x, y in lit:
        if sum(bp[x, y][:3]) > BRIGHT * 3 and lights.corner(lit, x, y):
            fp[x, y] = fp[x, y][:3] + (min(fp[x, y][3], SOFT_ALPHA),)


def sheet(b, work):
    """途中の絵から、物 b のシート（RGBA。上の 4 行が back、下の 4 行が front）を組む"""
    w, h = CELL * N * LAYOUTS, CELL * N * len(SEASONS)
    out = post.Image.new("RGBA", (w, h * 2))
    for v in VARIANTS:
        d, s = v.split("_")
        full, parts, _ = cells.assemble(work, v, N, N, SITE_ORIGIN, CELL, ORIGIN)
        fill_edge(full, parts)
        path = os.path.join(work, f"{v}_light.png")
        if not os.path.isfile(path):
            raise SystemExit(f"灯りのマスクが無い: {path}")
        mask = light_mask(path, full.width)
        # 灰色の段をそろえてから灯りを置き（昼の打ち消しを崩さない）、置いてから切る（灯りが升の境で切れない）
        layers = lights.apply(level_art(full, f"city/large_buildings/{b['key']}"), mask, mask.width // full.width)
        soften_corners(*layers)
        for i, (layer, name) in enumerate(zip(layers, ("", "_front"))):
            layer.save(os.path.join(work, f"full_{v}{name}.png"))
            got = split(layer, parts)
            if join(got).tobytes() != layer.tobytes():
                raise SystemExit(f"{b['key']} {v}{name}: 升に切って戻した絵が、全体の絵と違う")
            for (tx, ty), part in got.items():
                out.paste(part, ((int(d) * N + tx) * CELL, ((i * len(SEASONS) + SEASONS.index(s)) * N + ty) * CELL))
    return out


def main(argv=None):
    keys = [b["key"] for b in BUILDINGS]
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("names", nargs="*", help=f"描く物（{' '.join(keys)}。省くと全部）")
    ap.add_argument("--blender", help="Blender の実行ファイル（省くと環境変数 SHEET_BLENDER、PATH の blender）")
    ap.add_argument("--work", default=os.path.join(ROOT, "build", "blender", "large_buildings"), help="途中の絵とログの置き場")
    ap.add_argument("--only", nargs="+", choices=VARIANTS + tuple(f"{v}_draft" for v in VARIANTS), help="描く変種（<配置>_<季節>。_draft は粗い試し描き）。途中の絵だけを描く")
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
            names = a.only or VARIANTS
            render.run_blender(render.command(render.find_blender(a.blender), os.path.join(HERE, f"{b['key']}.py"), work, names),
                               os.path.join(work, f"blender_{names[0]}.log"))
        if a.only:
            print(f"[large_buildings] {b['key']} の {' '.join(a.only)} を {work} に描いた（PNG は --assemble で組む）", flush=True)
            continue
        sheet(b, work).save(os.path.join(OUT, f"{b['key']}.png"), optimize=True)
        print(f"[large_buildings] {b['key']}.png を書いた", flush=True)


if __name__ == "__main__":
    main()
