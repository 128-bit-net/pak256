"""描いている途中で見る絵（#912）。MIT License。今・案 A・案 B を、本体の縮め方の 48px で並べ、等倍と 4 倍で出す。

    python -X utf8 docs/records/2026-12-22_icon-ideas/look.py <出力.png> [名前 ...]
"""
import os
import sys

from PIL import Image

import icon_game as ig


def now(kind, n):
    import draw_gui
    return ig.game_shrink(draw_gui.tool_icon(kind, n))


def main():
    out, *names = sys.argv[1:]
    rows = [r for r in ig.ICONS if not names or r[0] in names]
    sheet = Image.new("RGBA", (len(rows) * 52, 3 * 52), (150, 150, 150, 255))
    for i, (name, _, key, _) in enumerate(rows):
        ims = [now(*key)] + [ig.game_shrink(Image.open(p)) if os.path.isfile(p) else None
                             for p in (os.path.join(ig.HERE, s, name + ".png") for s in "ab")]
        for j, im in enumerate(ims):
            if im:
                sheet.alpha_composite(im, (i * 52 + 2, j * 52 + 2))
    big = Image.new("RGBA", (sheet.width * 4, sheet.height * 5), (150, 150, 150, 255))
    big.paste(sheet, (0, 0))
    big.paste(sheet.resize((sheet.width * 4, sheet.height * 4), Image.NEAREST), (0, sheet.height))
    big.save(out)


if __name__ == "__main__":
    main()
