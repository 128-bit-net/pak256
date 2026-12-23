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
import lights  # noqa: E402
import post  # noqa: E402

CELL = 256


def render_seasons(model, work, n, site_origin, blender=None, level=None):
    """夏・雪を描き、灯りを置いて切った 1 枚のシート（stack の並び）を返す。level は灰色の段をそろえる後処理（tools/greys.py）で、
    昼の打ち消しを崩さないよう、灯りを置く前にかける。全体の 1 枚は work の full_<季節>.png に書く。"""
    seasons = []
    for season in ("summer", "winter"):
        w = os.path.join(os.path.abspath(work), season)
        full, parts, _ = cells.render_site(model, w, season, n, n, site_origin, blender)
        full.save(os.path.join(os.path.abspath(work), f"full_{season}.png"))
        if level:
            level(full)
        seasons.append(layers(full, parts, os.path.join(w, f"{season}_light.png"), n, n, site_origin))
    return stack(seasons)


def layers(full, parts, mask_path, nx, ny, site_origin):
    """(back, front) の RGBA のシート（どちらも 256*nx x 256*ny）を返す。
    full は敷地の全体の絵（灰色の段をそろえる物は、そろえた後。昼の打ち消しを崩さないよう）、parts は cells.assemble のセル、
    mask_path は灯りのマスク（`<変種>_light.png`）。画素の持ち主のタイルは parts と同じ。"""
    if not os.path.isfile(mask_path):
        raise SystemExit(f"灯りのマスクが無い: {mask_path}")
    mask = Image.open(mask_path).convert("RGBA").getchannel("R")
    out = []
    for layer in lights.apply(full, mask, mask.width // full.width):
        sheet = Image.new("RGBA", (CELL * nx, CELL * ny), (0, 0, 0, 0))
        for (tx, ty), part in parts.items():
            wx, wy = cells.window(tx, ty, nx, ny, site_origin)
            own = Image.new("L", part.size)
            own.putdata([0 if p == post.CLEAR else 255 for p in part.getdata()])
            sheet.paste(layer.crop((wx, wy, wx + CELL, wy + CELL)), (tx * CELL, ty * CELL), own)
        out.append(sheet)
    return tuple(out)


def stack(seasons):
    """季節ごとの (back, front) の並びを、back の行の下に front の行を足した 1 枚にする（表の行は industry_art.table の lit）。"""
    rows = [s[0] for s in seasons] + [s[1] for s in seasons]
    out = Image.new("RGBA", (rows[0].width, sum(r.height for r in rows)), (0, 0, 0, 0))
    y = 0
    for r in rows:
        out.paste(r, (0, y))
        y += r.height
    return out
