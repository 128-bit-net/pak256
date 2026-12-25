"""産業の夜の灯り: 敷地の全体の絵に灯りを置いてから、タイルごとのセルに切る。MIT License。Pillow だけ。

灯りの決まりは docs/blender-art.md の「夜の灯り」と docs/player-color.md の「夜と灯りの色」。
全体の絵で置いてから切るので、灯りはタイルの継ぎ目で切れない（本社の blender/render_headquarters.py の lit_parts と同じ考え）。
"""
import os
import sys

from PIL import Image

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "tools"))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "tools", "blender"))
import cells  # noqa: E402
import render  # noqa: E402
import lights  # noqa: E402
import motion  # noqa: E402
import post  # noqa: E402

CELL = 256


def render_seasons(model, work, n, site_origin, blender=None, level=None, anim=None):
    """夏・雪を描き、灯りを置いて切った 1 枚のシート（stack の並び）を返す。level は灰色の段をそろえる後処理（tools/greys.py）で、
    昼の打ち消しを崩さないよう、灯りを置く前にかける。全体の 1 枚は work の full_<季節>.png に書く。
    anim（表の anim。phases と tiles）があれば動く部品があり、front の行がコマの数だけ並ぶ（tools/blender/motion.py）。"""
    if anim:
        return trim(stack([moving_layers(model, os.path.join(os.path.abspath(work), s), s, n, site_origin, anim["phases"], blender, level)
                           for s in ("summer", "winter")]), anim, n, n)
    seasons = []
    for season in ("summer", "winter"):
        w = os.path.join(os.path.abspath(work), season)
        full, parts, _ = cells.render_site(model, w, season, n, n, site_origin, blender)
        full.save(os.path.join(os.path.abspath(work), f"full_{season}.png"))
        if level:
            level(full)
        seasons.append(layers(full, parts, os.path.join(w, f"{season}_light.png"), n, n, site_origin))
    return stack(seasons)


def moving_layers(model, work, season, n, site_origin, phases, blender=None, level=None):
    """動く部品のある季節を描き、(back, front のコマ 0, コマ 1, ...) を返す。全体の 1 枚は work の full_<変種>.png。"""
    names = [season, f"{season}_base"] + [f"{season}_p{p}" for p in range(1, phases)]
    os.makedirs(work, exist_ok=True)
    render.run_blender(render.command(render.find_blender(blender), model, work, names), os.path.join(work, "blender.log"))
    full, maps = {}, {}
    for v in names:
        full[v], _, _ = cells.assemble(work, v, n, n, site_origin)
        maps[v] = cells.tile_map(full[v], Image.open(os.path.join(work, f"{v}_tiles.png")), full[v].width)
        if level:
            level(full[v])
        full[v].save(os.path.join(os.path.dirname(work), f"full_{v}.png"))
    frames = [season] + names[2:]
    mask = Image.open(os.path.join(work, f"{season}_light.png")).convert("RGBA").getchannel("R")
    moved, back, fronts = motion.split(full[f"{season}_base"], [full[v] for v in frames], mask)
    still = motion.owners(maps[season], maps[f"{season}_base"], moved)
    out = [motion.cut(back, still, n, n, site_origin, CELL, cells.ORIGIN)]
    for v, front in zip(frames, fronts):
        out.append(motion.cut(front, motion.owners(still, maps[v], moved), n, n, site_origin, CELL, cells.ORIGIN))
    return tuple(out)


def layers(full, parts, mask_path, nx, ny, site_origin, glow_path=None):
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
        sheet = Image.new("RGBA", (CELL * nx, CELL * ny), (0, 0, 0, 0))
        for (tx, ty), part in parts.items():
            wx, wy = cells.window(tx, ty, nx, ny, site_origin)
            own = Image.new("L", part.size)
            own.putdata([0 if p == post.CLEAR else 255 for p in part.getdata()])
            sheet.paste(layer.crop((wx, wy, wx + CELL, wy + CELL)), (tx * CELL, ty * CELL), own)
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
