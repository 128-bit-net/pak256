"""産業の夜の灯り: 敷地の全体の絵に灯りを置いてから、タイルごとのセルに切る。MIT License。Pillow だけ。

灯りの決まりは docs/blender-art.md の「夜の灯り」と docs/player-color.md の「夜と灯りの色」。
全体の絵で置いてから切るので、灯りはタイルの継ぎ目で切れない（本社の blender/render_headquarters.py の lit_parts と同じ考え）。
"""
import os
import sys

from PIL import Image, ImageChops

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "tools"))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "tools", "blender"))
import cells  # noqa: E402
import render  # noqa: E402
import lights  # noqa: E402
import motion  # noqa: E402
import post  # noqa: E402

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import industry_art  # noqa: E402

CELL = 256
KEEP_DIFF = 8       # 配置 0 を描き直した絵と今の絵の、画素の許す差（GPU の描画の揺れ）
KEEP_PIXELS = 200   # 許す差を超えてよい画素の数


def render_layouts(model, work, n, site_origin, blender=None, level=None, anim=None, layouts=1, keep=None, after=None, cell=CELL, keep_pixels=KEEP_PIXELS):
    """向きが layouts 通りの物の 1 枚のシート。配置 0〜layouts-1 の render_seasons を縦に並べる（塊の順と行は industry_art.block_rows）。
    keep（今コミットしてある PNG のパス）があれば、配置 0 の塊はその画素のままにする（GPU の描画は描くたびに 1 段ほど揺れるので）。
    描き直した配置 0 との差が KEEP_DIFF を超える画素があれば止まる（モデルの配置 0 の形が変わっている）。"""
    blocks = []
    for layout in range(layouts):
        tiles = anim and {**anim, "tiles": industry_art.anim_tiles({"w": n, "anim": anim}, layout)}
        blocks.append(render_seasons(model, work, n, site_origin, blender, level, tiles, layout, cell))
        if after:
            after(blocks[-1])
    if keep:
        blocks[0] = keep_block(blocks[0], keep, keep_pixels)
    out = Image.new("RGBA", (blocks[0].width, sum(b.height for b in blocks)), (0, 0, 0, 0))
    y = 0
    for b in blocks:
        out.paste(b, (0, y))
        y += b.height
    return out


def origin_of(cell):
    """cell のセルの中の、タイルの菱形の中心。256 より大きいセルは、表の位置合わせ -(cell - 256) / 2 でその分を戻す。"""
    return tuple(c + (cell - CELL) // 2 for c in cells.ORIGIN)


def keep_block(block, png, pixels=KEEP_PIXELS):
    """block の代わりに png の左上の同じ大きさを返す。2 つが KEEP_DIFF より違う画素が pixels（大きい物は render_layouts の keep_pixels）を超えれば止まる。"""
    with Image.open(png) as img:
        old = img.convert("RGBA").crop((0, 0, block.width, block.height))
    diff = ImageChops.difference(old, block).split()
    worst = diff[0]
    for band in diff[1:]:
        worst = ImageChops.lighter(worst, band)
    over = sum(worst.histogram()[KEEP_DIFF + 1:])
    print(f"[lit] 配置 0 の今の絵との差: {KEEP_DIFF} を超える画素 {over}、最大 {worst.getextrema()[1]}", flush=True)
    if over > pixels:
        raise SystemExit(f"配置 0 の絵が今の PNG と違う（{over} 画素）")
    return old


def render_seasons(model, work, n, site_origin, blender=None, level=None, anim=None, layout=0, cell=CELL):
    """夏・雪を描き、灯りを置いて切った 1 枚のシート（stack の並び）を返す。level は灰色の段をそろえる後処理（tools/greys.py）で、
    昼の打ち消しを崩さないよう、灯りを置く前にかける。全体の 1 枚は work の full_<季節>.png に書く。
    anim（表の anim。phases と tiles）があれば動く部品があり、front の行がコマの数だけ並ぶ（tools/blender/motion.py）。"""
    suffix = f"_{layout}" if layout else ""
    if anim:
        return trim(stack([moving_layers(model, os.path.join(os.path.abspath(work), s + suffix), s, n, site_origin, anim["phases"], blender, level, suffix)
                           for s in ("summer", "winter")]), anim, n, n)
    seasons = []
    for season in ("summer", "winter"):
        variant = season + suffix
        w = os.path.join(os.path.abspath(work), variant)
        full, parts, _ = cells.render_site(model, w, variant, n, n, site_origin, blender, cell, origin_of(cell))
        full.save(os.path.join(os.path.abspath(work), f"full_{variant}.png"))
        if level:
            level(full)
        seasons.append(layers(full, parts, os.path.join(w, f"{variant}_light.png"), n, n, site_origin, cell=cell))
    return stack(seasons)


def moving_layers(model, work, season, n, site_origin, phases, blender=None, level=None, suffix=""):
    """動く部品のある季節を描き、(back, front のコマ 0, コマ 1, ...) を返す。全体の 1 枚は work の full_<変種>.png。"""
    names = [v + suffix for v in [season, f"{season}_base"] + [f"{season}_p{p}" for p in range(1, phases)]]
    os.makedirs(work, exist_ok=True)
    render.run_blender(render.command(render.find_blender(blender), model, work, names), os.path.join(work, "blender.log"))
    full, maps = {}, {}
    for v in names:
        full[v], _, _ = cells.assemble(work, v, n, n, site_origin)
        maps[v] = cells.tile_map(full[v], Image.open(os.path.join(work, f"{v}_tiles.png")), full[v].width)
        if level:
            level(full[v])
        full[v].save(os.path.join(os.path.dirname(work), f"full_{v}.png"))
    season, base = names[0], names[1]
    frames = [season] + names[2:]
    mask = Image.open(os.path.join(work, f"{season}_light.png")).convert("RGBA").getchannel("R")
    moved, back, fronts = motion.split(full[base], [full[f] for f in frames], mask)
    still = motion.owners(maps[season], maps[base], moved)
    out = [motion.cut(back, still, n, n, site_origin, CELL, cells.ORIGIN)]
    for f, front in zip(frames, fronts):
        out.append(motion.cut(front, motion.owners(still, maps[f], moved), n, n, site_origin, CELL, cells.ORIGIN))
    return tuple(out)


def layers(full, parts, mask_path, nx, ny, site_origin, glow_path=None, cell=CELL):
    """(back, front) の RGBA のシート（どちらも 256*nx x 256*ny）を返す。
    full は敷地の全体の絵（灰色の段をそろえる物は、そろえた後。昼の打ち消しを崩さないよう）、parts は cells.assemble のセル、
    mask_path は灯りのマスク（`<変種>_light.png`）。画素の持ち主のタイルは parts と同じ。
    glow_path（`<変種>_glow.png`）を渡すと、街灯の足元の淡い光も重ねる（lights.ground_glow。#1126）。"""
    if not os.path.isfile(mask_path):
        raise SystemExit(f"灯りのマスクが無い: {mask_path}")
    mask = Image.open(mask_path).convert("RGBA").getchannel("R")
    out = []
    mask, molten = lights.split_molten(mask, mask.width // full.width)   # 溶けた鉄（#1185）
    back, front = lights.apply(full, mask, mask.width // full.width)
    lights.pour_molten(back, front, molten)
    if glow_path:
        if not os.path.isfile(glow_path):
            raise SystemExit(f"光のマスクが無い: {glow_path}")
        glow = Image.open(glow_path).convert("RGBA").getchannel("R")
        lights.ground_glow(back, front, glow, glow.width // full.width)
    for layer in (back, front):
        sheet = Image.new("RGBA", (cell * nx, cell * ny), (0, 0, 0, 0))
        for (tx, ty), part in parts.items():
            wx, wy = cells.window(tx, ty, nx, ny, site_origin, cell, origin_of(cell))
            own = Image.new("L", part.size)
            own.putdata([0 if p == post.CLEAR else 255 for p in part.getdata()])
            sheet.paste(layer.crop((wx, wy, wx + cell, wy + cell)), (tx * cell, ty * cell), own)
        out.append(sheet)
    return tuple(out)


def trim(sheet, anim, w, h):
    """表が引かないセル（動かないタイルのコマ 1 以降の front）を空にし、末尾の空の行を切る（test_industry が、引かれない絵とシートの大きさを見る）"""
    empty = Image.new("RGBA", (CELL, CELL), (0, 0, 0, 0))
    for p in range(1, anim["phases"]):
        for season in range(2):
            for y in range(h):
                for x in range(w):
                    if (x, y) not in anim["tiles"]:
                        first, this = (sheet.crop((x * CELL, ((2 * (1 + q) + season) * h + y) * CELL, (x + 1) * CELL, ((2 * (1 + q) + season) * h + y + 1) * CELL))
                                       for q in (0, p))
                        if this.tobytes() != first.tobytes():   # 動く部品が、表に書いていないタイルにはみ出している
                            raise SystemExit(f"タイル ({x}, {y}) はコマの表に無いのに、コマ {p} の絵がコマ 0 と違う")
                        sheet.paste(empty, (x * CELL, ((2 * (1 + p) + season) * h + y) * CELL))
    rows = (2 * anim["phases"] + 1) * h + max(y for _, y in anim["tiles"]) + 1
    return sheet.crop((0, 0, sheet.width, rows * CELL))


def stack(seasons):
    """季節ごとの (back, front, ...) の並びを、back の行の下に front の行（コマの順）を足した 1 枚にする（表の行は industry_art.table の lit）。"""
    rows = [s[i] for i in range(len(seasons[0])) for s in seasons]
    out = Image.new("RGBA", (rows[0].width, sum(r.height for r in rows)), (0, 0, 0, 0))
    y = 0
    for r in rows:
        out.paste(r, (0, y))
        y += r.height
    return out
