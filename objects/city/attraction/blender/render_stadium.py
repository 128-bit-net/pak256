"""競技場（4×4 の観光地）の絵（4 つの向き × 夏・雪、夜の灯り）を Blender で描いて書き出す（#1113・#1093）。MIT License。

敷地の全体を 1 枚に描き、タイル番号の絵でタイルごとのセルに切る（tools/blender/cells.py）。舗装の下の辺の 1 画素おきの空きは埋める（shadow.edge_gaps）。
夜の灯りは全体の絵に置いてから、back（昼の絵）と front（半透明の光る色）を同じ分け方で切る。シートを組み直した絵が全体の絵と同じであることも、組むたびに確かめる。

使い方（Blender と Pillow が要る。CI では流さない。書き出した PNG は git に入れる）:
    python -X utf8 objects/city/attraction/blender/render_stadium.py
    python -X utf8 objects/city/attraction/blender/render_stadium.py --only 0_winter   # 途中の絵だけ描き直す（PNG は書かない）
    python -X utf8 objects/city/attraction/blender/render_stadium.py --assemble        # 描かずに、途中の絵から PNG を組む
書く物: ../stadium.png。途中の絵とログは build/blender/attraction/stadium/（git 無視）。全体の 1 枚も、そこの full_<配置>_<季節>.png（昼）と
back_・front_<配置>_<季節>.png（灯りを分けた物）に書く。

シートの並び（512 のセル。本社と同じ）: 列 = 配置（0 南・1 東・2 北・3 西） × 4 + タイルの x、
行 = 灯り（0 back・1 front） × 8 + 季節（0 夏・1 雪） × 4 + タイルの y。
"""
import argparse
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.dirname(HERE)  # objects/city/attraction/
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "objects", "city", "headquarters", "blender"))
sys.path.insert(0, os.path.join(ROOT, "tools", "blender"))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import cells  # noqa: E402
import lights  # noqa: E402
import post  # noqa: E402
import render  # noqa: E402
import shadow  # noqa: E402
from greys import level_art  # noqa: E402
from render_headquarters import light_mask  # noqa: E402
from specialcolors import safe  # noqa: E402

Image = post.Image
LAYOUTS, SEASONS = 4, ("summer", "winter")
N, CELL, ORIGIN = 4, 512, (256, 320)       # 敷地の一辺（タイル）・セルの px・セルの中の足元の菱形の中心
SITE_ORIGIN = (512, 640)                   # 全体の絵の中の敷地の中心（stadium.py の CELL / 2・ORIGIN_Y）
VARIANTS = tuple(f"{d}_{s}" for d in range(LAYOUTS) for s in SEASONS)
GLOW = lights.alpha_of(5)                  # 芝の薄い灯り（floor の印の面）の α。lights.LIGHTS の floor（110）では、夜に芝だけが黄色く浮く
GLOW_EDGE = lights.alpha_of(2)             # その縁の角の画素の α（light）


def fill_bottom(full, parts):
    """敷地の下の 2 辺の、1 画素おきに空く画素を、すぐ上の画素の色で塗る（全体の絵とセルの両方）。塗った数を返す"""
    n = 0
    for tx, ty in sorted(parts):
        if tx < N - 1 and ty < N - 1:
            continue
        x0, y0 = cells.window(tx, ty, N, N, SITE_ORIGIN)
        tile = full.crop((x0, y0, x0 + 256, y0 + 256)).convert("RGBA")
        tile.putdata([(0, 0, 0, 0) if p[:3] == post.CLEAR else p for p in tile.getdata()])
        wx, wy = cells.window(tx, ty, N, N, SITE_ORIGIN, CELL, ORIGIN)
        for y, x in zip(*shadow.edge_gaps(tile).nonzero()):
            x, y = x0 + int(x), y0 + int(y)
            c = full.getpixel((x, y - 1))
            full.putpixel((x, y), c)
            parts[(tx, ty)].putpixel((x - wx, y - wy), c)
            n += 1
    return n


def light(full, path, glow_path=None):
    """全体の絵に夜の灯りを置いて (back, front) を返す。芝の薄い灯り（floor の印の面）だけは、濃さと縁をここで決める。
    芝の縁は 2:1 の階段なので、角の画素が 1 つおきに並ぶ。角は昼の色を打ち消さない決まり（lights.corner）で、ふつうの濃さ（CORNER_ALPHA）だと
    昼に点線に見える。角の灯りを、昼の色が 1 段も変わらないほど薄くする。"""
    mask = light_mask(path, full.width)
    ss = mask.width // full.width
    src = mask.load()
    floor = lights.value("floor")
    glow = set()
    for y in range(full.height):
        for x in range(full.width):
            if src[x * ss + 1, y * ss + 1] == floor and lights.pick([src[x * ss + i, y * ss + j] for j in range(ss) for i in range(ss)]) == "floor":
                glow.add((x, y))
    back, front = lights.apply(full, mask.point(lambda v: 0 if v == floor else v), ss)
    bp, fp = back.load(), front.load()
    colors = lights.LIGHTS["floor"][0]
    for x, y in glow:
        if lights.corner(glow, x, y):
            fp[x, y] = (colors[0] >> 16, colors[0] >> 8 & 255, colors[0] & 255, GLOW_EDGE)
        else:
            c, a, under = lights.compensate(bp[x, y][:3], colors, GLOW)
            fp[x, y] = (c >> 16, c >> 8 & 255, c & 255, a)
            bp[x, y] = (*safe(under), 255)
    if glow_path:
        lights.ground_glow_file(back, front, glow_path)
    return back, front


def split(layer, parts):
    """全体の絵の層を、parts と同じ画素の分け方でタイルごとに切って並べた 1 枚"""
    img = Image.new("RGBA", (CELL * N, CELL * N))
    for (tx, ty), part in parts.items():
        wx, wy = cells.window(tx, ty, N, N, SITE_ORIGIN, CELL, ORIGIN)
        own = Image.new("L", part.size)
        own.putdata([0 if p == post.CLEAR else 255 for p in part.getdata()])
        img.paste(layer.crop((wx, wy, wx + CELL, wy + CELL)), (tx * CELL, ty * CELL), own)
    return img


def joined(img):
    """split の逆: タイルごとの絵を、敷地の元の位置に戻した 1 枚"""
    out = Image.new("RGBA", (2 * SITE_ORIGIN[0],) * 2)
    for ty in range(N):
        for tx in range(N):
            c = img.crop((tx * CELL, ty * CELL, (tx + 1) * CELL, (ty + 1) * CELL))
            out.paste(c, cells.window(tx, ty, N, N, SITE_ORIGIN, CELL, ORIGIN), c.getchannel("A").point(lambda a: 255 if a else 0))
    return out


def assemble(work, v):
    """途中の絵から、変種 v の (back, front) のセルの並びを組む"""
    full, parts, _ = cells.assemble(work, v, N, N, SITE_ORIGIN, CELL, ORIGIN)
    filled = fill_bottom(full, parts)
    empty = [t for t, c in parts.items() if c.getcolors(1)]
    if empty:
        raise SystemExit(f"{v}: 空のタイルがある: {empty}")
    level_art(full, "city/attraction/stadium")
    day = full.convert("RGBA")
    day.putdata([(0, 0, 0, 0) if p[:3] == post.CLEAR else p for p in day.getdata()])
    day.save(os.path.join(work, f"full_{v}.png"))
    out = []
    for name, layer in zip(("back", "front"), light(full, os.path.join(work, f"{v}_light.png"), os.path.join(work, f"{v}_glow.png"))):
        img = split(layer, parts)
        if joined(img).tobytes() != layer.tobytes():
            raise SystemExit(f"{v}: セルを組み直した {name} が、1 枚の絵と違う")
        layer.save(os.path.join(work, f"{name}_{v}.png"))
        out.append(img)
    top = min(c.getchannel("A").getbbox()[1] for c in (out[0].crop((x * CELL, y * CELL, (x + 1) * CELL, (y + 1) * CELL)) for y in range(N) for x in range(N)))
    n = sum(1 for a in day.getchannel("A").getdata() if a)
    lit = sum(1 for a in layer.getchannel("A").getdata() if a)
    print(f"[stadium] {v}: 空のタイル 0、セルの上の余り {top}px、埋めた縁の画素 {filled}、灯り {lit} 画素（{100 * lit / n:.1f}%）", flush=True)
    return out


def sheet(work):
    w, h = CELL * N, CELL * N * len(SEASONS)
    out = Image.new("RGBA", (w * LAYOUTS, h * 2))
    for v in VARIANTS:
        d, s = v.split("_")
        for i, img in enumerate(assemble(work, v)):
            out.paste(img, (int(d) * w, i * h + SEASONS.index(s) * CELL * N))
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--blender", help="Blender の実行ファイル（省くと環境変数 SHEET_BLENDER、PATH の blender）")
    ap.add_argument("--work", default=os.path.join(ROOT, "build", "blender", "attraction", "stadium"), help="途中の絵とログの置き場")
    ap.add_argument("--only", nargs="+", choices=VARIANTS, help="描く変種（<配置>_<季節>）。途中の絵だけを描く")
    ap.add_argument("--assemble", action="store_true", help="描かずに、途中の絵（全部の変種）からシートを組む")
    a = ap.parse_args(argv)
    if a.only and a.assemble:
        ap.error("--only と --assemble は一緒に使わない")
    work = os.path.abspath(a.work)
    os.makedirs(work, exist_ok=True)
    if not a.assemble:
        render.run_blender(render.command(render.find_blender(a.blender), os.path.join(HERE, "stadium.py"), work, a.only or VARIANTS), os.path.join(work, "blender.log"))
    if a.only:
        print(f"[stadium] {' '.join(a.only)} を {work} に描いた（PNG は --assemble で組む）", flush=True)
        return
    sheet(work).save(os.path.join(OUT, "stadium.png"), optimize=True)
    print("[stadium] stadium.png を書いた", flush=True)


if __name__ == "__main__":
    main()
