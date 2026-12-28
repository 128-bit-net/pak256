"""再開発の塔（3×3 升）と長い集合住宅（3×1 升）の絵（配置 0〜3 × 夏・雪と、夜の灯り）を Blender で描いて書き出す（#1123）。MIT License。

作りは大きな建物（objects/city/large_buildings/blender/render_large_buildings.py）と同じ: 敷地の全体を 1 枚に描き、タイル番号の絵で升ごとの 512px のセルに切る。
使い方（Blender と Pillow が要る。CI では流さない。書き出した PNG は git に入れる）:
    python -X utf8 objects/city/town_towers/blender/render_town_towers.py
    python -X utf8 objects/city/town_towers/blender/render_town_towers.py twin_towers                  # 1 つの物だけ
    python -X utf8 objects/city/town_towers/blender/render_town_towers.py twin_towers --only 0_winter  # 途中の絵だけ描き直す（PNG は書かない。_draft を付けると粗い試し描き）
    python -X utf8 objects/city/town_towers/blender/render_town_towers.py twin_towers --assemble       # 描かずに、途中の絵から PNG を組む

シートの並び: 1 行 = 配置 1 つ × 季節 1 つ、列 = 敷地の中の升の順（y の行ごとに x。配置 1 は 90 度回った敷地の升）。
上の半分が back（配置の順に夏・雪。配置の数は物ごとで、角地は 2、ほかは 4）、下の半分が同じ並びの front（夜の灯り。tools/lights.py）。row と columns が決める。
途中の絵とログは build/blender/town_towers/<物>/（git 無視）。全体の 1 枚（back・front）も、そこの full_<配置>_<季節>.png・full_<配置>_<季節>_front.png に書く。
"""
import argparse
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.dirname(HERE)  # objects/city/town_towers/
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "objects", "city", "headquarters", "blender"))
sys.path.insert(0, os.path.join(ROOT, "tools", "blender"))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import cells  # noqa: E402
import kept  # noqa: E402
import lights  # noqa: E402
import post  # noqa: E402
import render  # noqa: E402
from greys import level_art  # noqa: E402
from render_headquarters import light_mask  # noqa: E402

LAYOUTS = 4
SEASONS = ("summer", "winter")
CELL, ORIGIN = 512, (256, 320)   # セルの px と、セルの中の足元の菱形の中心
BRIGHT, SOFT_ALPHA = 120, 40   # soften_corners: 明るい面とみなす明るさと、角の α（大きな建物と同じ）
VARIANTS = tuple(f"{d}_{s}" for d in range(LAYOUTS) for s in SEASONS)

# dims は配置 0 の (幅 x, 奥行き y) 升。frame と centre は、全体の絵の一辺と、その中の敷地の中心の地面（モデルの CELL・ORIGIN_Y と同じ値）
BUILDINGS = (
    {"key": "twin_towers", "dims": (3, 3), "frame": 768, "centre": (384, 520)},
    {"key": "slab_flats", "dims": (3, 1), "frame": 512, "centre": (256, 340)},
)


def size(b, layout):
    """配置 layout の敷地の (幅 x, 奥行き y)"""
    x, y = b["dims"]
    return (x, y) if layout % 2 == 0 else (y, x)


def columns(b):
    return b["dims"][0] * b["dims"][1]


def row(layout, winter, front=False):
    return (front * LAYOUTS + layout) * len(SEASONS) + winter


def corner(b, layout, tx, ty):
    """全体の絵の中の、升 (tx, ty) のセルの左上"""
    return cells.window(tx, ty, *size(b, layout), b["centre"], CELL, ORIGIN)


def split(layer, parts, b, layout):
    """全体の絵 layer（RGBA）を、parts（cells.assemble のセル）と同じ画素の分け方で {(tx, ty): セル} に切る"""
    out = {}
    for t, part in parts.items():
        wx, wy = corner(b, layout, *t)
        own = post.Image.new("L", part.size)
        own.putdata([0 if p == post.CLEAR else 255 for p in part.get_flattened_data()])
        out[t] = post.Image.new("RGBA", part.size)
        out[t].paste(layer.crop((wx, wy, wx + CELL, wy + CELL)), (0, 0), own)
    return out


def join(parts, b, layout):
    """セルを元の位置に重ねて戻した全体の絵（RGBA）"""
    out = post.Image.new("RGBA", (b["frame"], b["frame"]))
    for t, part in parts.items():
        out.paste(part, corner(b, layout, *t), part.getchannel("A").point(lambda a: 255 if a else 0))
    return out


def bottom(b, layout):
    """敷地の下の 2 辺の画素 (x, y) の並び（左の角から右の角まで）"""
    (nx, ny), (cx, cy) = size(b, layout), b["centre"]
    x0, x1, south = cx - 64 * (nx + ny), cx + 64 * (nx + ny), cx + 64 * (nx - ny)
    return [(x, cy + 32 * (ny - nx) + (x - x0) // 2 if x < south else cy + 32 * (nx - ny) + (x1 - 1 - x) // 2) for x in range(x0, x1)]


def fill_edge(full, parts, b, layout):
    """敷地の下の 2 辺で、1 画素おきに空く画素を、すぐ上の画素の色で塗る（全体の絵と、その画素を持つセルの両方。街の建物の shadow.fill_edge と同じ）。
    空けたままだと、手前の歩道との間に芝が点線で見える。塗った数を返す"""
    px, count, edge = full.load(), 0, bottom(b, layout)
    for i, at in enumerate(edge):
        up, side = (at[0], at[1] - 1), (edge[i ^ 1][0], at[1])
        if px[at] != post.CLEAR or post.CLEAR in (px[up], px[side]):
            continue
        for t, part in parts.items():
            wx, wy = corner(b, layout, *t)
            q = (up[0] - wx, up[1] - wy)
            if 0 <= q[0] < CELL and 0 <= q[1] < CELL - 1 and part.getpixel(q) != post.CLEAR:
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
    """途中の絵から、物 b のシート（RGBA。上の半分が back、下の半分が front）を組む"""
    old = kept.load(os.path.join(OUT, f"{b['key']}.png"), CELL, columns(b))
    out = post.Image.new("RGBA", (CELL * columns(b), CELL * len(VARIANTS) * 2))
    for v in VARIANTS:
        d, s = int(v.split("_")[0]), v.split("_")[1]
        nx, ny = size(b, d)
        full, parts, _ = cells.assemble(work, v, nx, ny, b["centre"], CELL, ORIGIN)
        filled = fill_edge(full, parts, b, d)
        path = os.path.join(work, f"{v}_light.png")
        if not os.path.isfile(path):
            raise SystemExit(f"灯りのマスクが無い: {path}")
        mask = light_mask(path, full.width)
        # 灰色の段をそろえてから灯りを置き（昼の打ち消しを崩さない）、置いてから切る（灯りが升の境で切れない）
        layers = lights.apply(level_art(full, f"city/town_towers/{b['key']}"), mask, mask.width // full.width)
        soften_corners(*layers)
        for i, (layer, name) in enumerate(zip(layers, ("", "_front"))):
            layer.save(os.path.join(work, f"full_{v}{name}.png"))
            got = split(layer, parts, b, d)
            if join(got, b, d).tobytes() != layer.tobytes():
                raise SystemExit(f"{b['key']} {v}{name}: 升に切って戻した絵が、全体の絵と違う")
            for (tx, ty), part in got.items():
                if not i and not part.getbbox():
                    raise SystemExit(f"{b['key']} {v}: 升 ({tx}, {ty}) が空")
                out.paste(part, ((ty * nx + tx) * CELL, row(d, s == "winter", bool(i)) * CELL))
        top = min(part.getbbox()[1] for part in split(layers[0], parts, b, d).values())
        lit = sum(1 for a in layers[1].getchannel("A").get_flattened_data() if a)
        if old and d < kept.OLD_LAYOUTS:
            for front in (False, True):
                kept.restore(out, old, CELL, row(d, s == "winter", front), kept.old_row(old, d, s == "winter", front, CELL), f"{b['key']} {v}")
        print(f"[town_towers] {b['key']} {v}: 升 {len(parts)}、セルの上の余り {top}px、下の辺で塗った画素 {filled}、灯りの画素 {lit}", flush=True)
    return out


def main(argv=None):
    keys = [b["key"] for b in BUILDINGS]
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("names", nargs="*", help=f"描く物（{' '.join(keys)}。省くと全部）")
    ap.add_argument("--blender", help="Blender の実行ファイル（省くと環境変数 SHEET_BLENDER、PATH の blender）")
    ap.add_argument("--work", default=os.path.join(ROOT, "build", "blender", "town_towers"), help="途中の絵とログの置き場")
    ap.add_argument("--only", nargs="+", choices=VARIANTS + tuple(f"{v}_draft" for v in VARIANTS), help="描く変種（<配置>_<季節>）。途中の絵だけを描く")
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
            print(f"[town_towers] {b['key']} の {' '.join(a.only)} を {work} に描いた（PNG は --assemble で組む）", flush=True)
            continue
        sheet(b, work).save(os.path.join(OUT, f"{b['key']}.png"), optimize=True)
        print(f"[town_towers] {b['key']}.png を書いた", flush=True)


if __name__ == "__main__":
    main()
