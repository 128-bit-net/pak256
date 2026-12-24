"""本社 3 段の絵（4 つの向き × 夏・雪）を Blender で描いて書き出す（#920）。MIT License。

敷地の全体を 1 枚に描き、タイル番号の絵でタイルごとのセルに切る（tools/blender/cells.py。会社の色のマスクも重ねる）。
切ったセルを元の位置に戻した絵が全体の絵と同じであることも、描くたびに確かめる。

使い方（Blender と Pillow が要る。CI では流さない。書き出した PNG は git に入れる）:
    python -X utf8 objects/city/headquarters/blender/render_headquarters.py
    python -X utf8 objects/city/headquarters/blender/render_headquarters.py hq_2                 # 1 つの段だけ
    python -X utf8 objects/city/headquarters/blender/render_headquarters.py hq_2 --only 0_winter  # 途中の絵だけ描き直す（PNG は書かない）
    python -X utf8 objects/city/headquarters/blender/render_headquarters.py hq_2 --assemble       # 描かずに、途中の絵から PNG を組む
シートの並びは ../draw_headquarters.py の STAGES と同じ。途中の絵とログは build/blender/headquarters/<段>/（git 無視）。
全体の 1 枚も、そこの full_<配置>_<季節>.png に書く。
"""
import argparse
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.dirname(HERE)  # objects/city/headquarters/
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
sys.path.insert(0, OUT)
sys.path.insert(0, os.path.join(ROOT, "tools", "blender"))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import cells  # noqa: E402
import lights  # noqa: E402
import motion  # noqa: E402
import post  # noqa: E402
import render  # noqa: E402
from greys import level_art  # noqa: E402
from draw_headquarters import LAYOUTS, SEASONS, STAGES  # noqa: E402

SITE_ORIGIN = {1: (128, 192), 2: (256, 320), 3: (384, 448)}   # 全体の絵の中の、敷地の中心の地面（headquarters.frame の CELL / 2・ORIGIN_Y）
ORIGIN = {256: (128, 192), 512: (256, 320)}                   # セルの中の、足元の菱形の中心
VARIANTS = tuple(f"{d}_{s}" for d in range(LAYOUTS) for s in SEASONS)
SPECK = 4   # これ以下の画素しか灯らない灯りは消す（木・柱・庇に大半が隠れた窓が、夜に点のかけらになる。#1028）


def light_mask(path, width):
    """灯りのマスク（R の値 = 灯りの番号）を読み、front に重ねる灯りのかけら（斜めも含めてつながる SPECK 画素以下の塊）を消して返す。
    width は全体の絵の幅（マスクはその整数倍）。"""
    mask = post.Image.open(path).convert("RGBA").getchannel("R")
    ss = mask.width // width
    src = mask.load()
    over = set()
    box = mask.getbbox() or (0, 0, 0, 0)
    for y in range(box[1] // ss, (box[3] + ss - 1) // ss):
        for x in range(box[0] // ss, (box[2] + ss - 1) // ss):
            name = lights.pick([src[x * ss + i, y * ss + j] for j in range(ss) for i in range(ss)])
            if name and lights.LIGHTS[name][2] == "over":
                over.add((x, y))
    while over:
        stack = [over.pop()]
        blob = list(stack)
        while stack:
            x, y = stack.pop()
            for q in ((x + i, y + j) for i in (-1, 0, 1) for j in (-1, 0, 1)):
                if q in over:
                    over.remove(q)
                    stack.append(q)
                    blob.append(q)
        if len(blob) <= SPECK:
            for x, y in blob:
                mask.paste(0, (x * ss, y * ss, (x + 1) * ss, (y + 1) * ss))
    return mask


def motion_names(v, phases):
    """変種 v の、動く部品の無い絵と、コマ 1 以降の変種の名前"""
    return [f"{v}_base"] + [f"{v}_p{p}" for p in range(1, phases)]


def variants(st):
    """段 st を描くのに要る変種"""
    n = st["anim"]["phases"] if st.get("anim") else 1
    return [w for v in VARIANTS for w in [v] + (motion_names(v, n) if n > 1 else [])]


def sheet(st, work):
    """途中の絵から、段 st のシートを組む。灯りのある段（lit）は RGBA で、下に front の行（back と同じ並び）を足す"""
    n, cell, lit = st["n"], st["cell"], st.get("lit")
    phases = st["anim"]["phases"] if st.get("anim") else 1
    size = (cell * n * LAYOUTS, cell * n * len(SEASONS))
    out = post.Image.new("RGBA", (size[0], size[1] * (1 + phases))) if lit else post.Image.new("RGB", size, post.CLEAR)
    name = f"city/headquarters/{st['key']}"
    for v in VARIANTS:
        d, s = v.split("_")
        full, parts, part = cells.assemble(work, v, n, n, SITE_ORIGIN[n], cell, ORIGIN[cell], player=True)
        full.save(os.path.join(work, f"full_{v}.png"))
        at = (int(d) * n * cell, SEASONS.index(s) * n * cell)
        if lit:
            imgs = moving_parts(st, work, v, full, name) if phases > 1 else lit_parts(level_art(full, name), parts, os.path.join(work, f"{v}_light.png"), n, cell, os.path.join(work, f"{v}_glow.png"))
            for i, img in enumerate(imgs):
                out.paste(img, (at[0], at[1] + i * size[1]))
        else:
            out.paste(part, at)
    return out if lit else level_art(out, name)


def moving_parts(st, work, v, full, name):
    """旗の動く段の変種 v: (back, front のコマ 0, コマ 1, ...) をタイルごとに切って並べる（tools/blender/motion.py）"""
    n, cell = st["n"], st["cell"]
    names = [v] + motion_names(v, st["anim"]["phases"])
    fulls, maps = {v: full}, {}
    for w in names:
        if w != v:
            fulls[w] = cells.assemble(work, w, n, n, SITE_ORIGIN[n], cell, ORIGIN[cell], player=True)[0]
        maps[w] = cells.tile_map(fulls[w], post.Image.open(os.path.join(work, f"{w}_tiles.png")), fulls[w].width)
        level_art(fulls[w], name)
    frames = [v] + names[2:]
    base = f"{v}_base"
    for w in frames:
        motion.color_edges(fulls[base], fulls[w], os.path.join(work, f"{w}_mask.png"))
    mask = light_mask(os.path.join(work, f"{v}_light.png"), fulls[base].width)
    moved, back, fronts = motion.split(fulls[base], [fulls[w] for w in frames], mask, os.path.join(work, f"{v}_glow.png"))
    still = motion.owners(maps[v], maps[base], moved)
    out = [motion.cut(back, still, n, n, SITE_ORIGIN[n], cell, ORIGIN[cell])]
    for w, front in zip(frames, fronts):
        out.append(motion.cut(front, motion.owners(still, maps[w], moved), n, n, SITE_ORIGIN[n], cell, ORIGIN[cell]))
    return out


def lit_parts(full, parts, mask_path, n, cell, glow_path=None):
    """灰色の段をそろえた全体の絵 full に灯りを置き（lights.apply。昼の打ち消しを崩さないよう、段をそろえた後に置く）、
    (back, front) を、どちらも parts（cells.assemble のセル）と同じ画素の分け方でタイルごとに切って並べる。
    全体の絵で置いてから切るので、灯りはタイルの継ぎ目で切れない。"""
    if not os.path.isfile(mask_path):
        raise SystemExit(f"灯りのマスクが無い: {mask_path}")
    mask = light_mask(mask_path, full.width)
    out = []
    back, front = lights.apply(full, mask, mask.width // full.width)
    if glow_path:
        lights.ground_glow_file(back, front, glow_path)
    for layer in (back, front):
        img = post.Image.new("RGBA", (cell * n, cell * n))
        for (tx, ty), part in parts.items():
            wx, wy = cells.window(tx, ty, n, n, SITE_ORIGIN[n], cell, ORIGIN[cell])
            own = post.Image.new("L", part.size)
            own.putdata([0 if p == post.CLEAR else 255 for p in part.getdata()])
            img.paste(layer.crop((wx, wy, wx + cell, wy + cell)), (tx * cell, ty * cell), own)
        out.append(img)
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("stages", nargs="*", help="描く段（hq_1 hq_2 hq_3。省くと全部）")
    ap.add_argument("--blender", help="Blender の実行ファイル（省くと環境変数 SHEET_BLENDER、PATH の blender）")
    ap.add_argument("--work", default=os.path.join(ROOT, "build", "blender", "headquarters"), help="途中の絵とログの置き場")
    ap.add_argument("--only", nargs="+", choices=sorted({w for st in STAGES for w in variants(st)}), help="描く変種（<配置>_<季節>）。途中の絵だけを描く")
    ap.add_argument("--assemble", action="store_true", help="描かずに、途中の絵（全部の変種）からシートを組む")
    a = ap.parse_args(argv)
    unknown = set(a.stages) - {st["key"] for st in STAGES}
    if unknown:
        ap.error(f"知らない段: {' '.join(sorted(unknown))}")
    if a.only and a.assemble:
        ap.error("--only と --assemble は一緒に使わない")
    for st in STAGES:
        if a.stages and st["key"] not in a.stages:
            continue
        work = os.path.join(os.path.abspath(a.work), st["key"])
        os.makedirs(work, exist_ok=True)
        if not a.assemble:
            render.run_blender(render.command(render.find_blender(a.blender), os.path.join(HERE, f"{st['key']}.py"), work, a.only or variants(st)),
                               os.path.join(work, "blender.log"))
        if a.only:
            print(f"[headquarters] {st['key']} の {' '.join(a.only)} を {work} に描いた（PNG は --assemble で組む）", flush=True)
            continue
        sheet(st, work).save(os.path.join(OUT, f"{st['key']}.png"), optimize=True)
        print(f"[headquarters] {st['key']}.png を書いた", flush=True)


if __name__ == "__main__":
    main()
