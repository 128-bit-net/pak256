"""今の絵・案 A・案 B を比べる絵を描く（#912）。MIT License。plan_a.py・plan_b.py・cursors.py の後に流す。

    python -X utf8 docs/records/2026-12-22_icon-ideas/compare.py

アイコンはどれも、128px の元を本体と同じ計算で 48px に縮めた物（icon_game.game_shrink）。4 倍は、それを点のまま拡大した物。
道のアイコンは、置き場のシートの 48px のセルそのまま。ゲームの画面ではなく、手元で並べた絵。字は IPA ゴシック（無ければ番号だけ）。
"""
import os
import sys

from PIL import Image, ImageDraw, ImageFont

import icon_game as ig
from icon_game import HERE, ICONS, ROOT

import draw_gui  # noqa: E402

FONT = "/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf"
GREY, INK = (236, 236, 236), (30, 30, 30)
ROWS = (("now", "今"), ("a", "案 A"), ("b", "案 B"))


def font(size):
    return ImageFont.truetype(FONT, size) if os.path.isfile(FONT) else ImageFont.load_default(size)


def icon48(row, name, key):
    im = draw_gui.tool_icon(*key) if row == "now" else Image.open(os.path.join(HERE, row, name + ".png"))
    return ig.game_shrink(im)


def grid(icons, k, gap, left, path, per_row):
    """icons を per_row 枚ずつ折り返して、今・A・B の 3 段で並べる。"""
    fs = max(11, 5 * k)
    cell, top = 48 * k + gap, fs + 8
    block = top + 3 * cell + 6
    n = -(-len(icons) // per_row)
    out = Image.new("RGB", (left + per_row * cell, n * block), GREY)
    d = ImageDraw.Draw(out)
    for i, (name, _, key, label) in enumerate(icons):
        x, y = left + i % per_row * cell, i // per_row * block
        d.text((x + (cell - gap) / 2, y + top / 2), label, font=font(fs), fill=INK, anchor="mm")
        for j, (row, _) in enumerate(ROWS):
            im = icon48(row, name, key)
            im = im.resize((48 * k, 48 * k), Image.NEAREST)
            out.paste(im, (x, y + top + j * cell), im)
    for b in range(n):
        for j, (_, label) in enumerate(ROWS):
            d.text((left / 2, b * block + top + j * cell + 24 * k), label, font=font(max(13, 4 * k)), fill=INK, anchor="mm")
    out.save(os.path.join(HERE, path))


def way_icon(name):
    import ami_way
    import way_icons as wi
    sheet, dat = wi.load_thing(name, ami_way.specs())
    r, c = wi.cell_of(dat["icon"])
    return ig.five_bits(sheet.crop((c * 512, r * 512, c * 512 + 48, r * 512 + 48)))


MAIN = ["map", "query", "slope", "rail", "road", "tram", "plane", "remove", "raise", "tree", "money", "halt", "gear", "pause", "under", "railx"]
MIXED = ["pak256_rail", "pak256_rail_elev", "pak256_rail_bridge", "pak256_rail_tunnel", "pak256_rail_catenary", "pak256_rail_depot", "*railx", "*rail",
         "pak256_road_city", "pak256_road_inter", "pak256_road_depot", "*road", "pak256_tram_track", "pak256_tram_depot", "*tram", "*query"]


def toolbars():
    """ツールバーの形。1 段目は代表の 16 枚、2 段目は今の線路・道路・車庫のアイコンに案のアイコンを混ぜた物。"""
    keys = {n: k for n, _, k, _ in ICONS}
    w, bar = 16 * 48, 18
    h = bar + 48
    out = Image.new("RGB", (w + 8, 3 * (2 * h + 30)), GREY)
    d = ImageDraw.Draw(out)
    for j, (row, label) in enumerate(ROWS):
        y = j * (2 * h + 30)
        d.text((4, y + 12), label, font=font(15), fill=INK, anchor="lm")
        for b, (title, names) in enumerate((("代表の 16 枚", ["*" + n for n in MAIN]), ("線路・道路・車庫の今のアイコンと混ぜた並び", MIXED))):
            y0 = y + 22 + b * (h + 4)
            d.rectangle((3, y0, w + 4, y0 + h), fill=(150, 150, 150))
            d.rectangle((4, y0, w + 3, y0 + bar - 1), fill=(56, 84, 128))
            d.text((10, y0 + bar / 2), title, font=font(12), fill=(255, 255, 255), anchor="lm")
            for i, n in enumerate(names):
                im = icon48(row, n[1:], keys[n[1:]]) if n[0] == "*" else way_icon(n)
                out.paste(im, (4 + i * 48, y0 + bar), im)
    out.save(os.path.join(HERE, "toolbar_1x.png"))
    out.resize((out.width * 2, out.height * 2), Image.NEAREST).save(os.path.join(HERE, "toolbar_2x.png"))


def cursor_cell(row, i):
    if row != "now":
        return Image.open(os.path.join(HERE, row, ("cursor_query", "cursor_remove")[i] + ".png")).convert("RGBA")
    with Image.open(os.path.join(ROOT, "objects", "gui", "cursor_general.png")) as f:
        return f.convert("RGBA").crop((i * 256, 0, i * 256 + 256, 256))


def ground_tile(climate):
    """気候の地面の模様を、平らなタイルの菱形に切った物（影や気候の境の重ねは無し）。"""
    dg = draw_gui.dg
    with Image.open(os.path.join(ROOT, "objects", "ground", "temperate", "texture-climate.png")) as f:
        tex = f.convert("RGBA").crop((climate * 256, 0, climate * 256 + 256, 256))
    spans = dg.column_span(0, 0, 0, 0)
    m = Image.new("L", (256, 256), 0)
    m.putdata([255 if dg.covered(spans, x, y) else 0 for y in range(256) for x in range(256)])
    tex.putalpha(m)
    return tex


def cursors():
    """地面の上のカーソル（等倍）。本体は 16px 下に描くので、タイルの位置に重なる。"""
    w, h, left, top = 280, 152, 40, 24
    out = Image.new("RGB", (left + 3 * w, top + 4 * (h + 4)), GREY)
    d = ImageDraw.Draw(out)
    for j, (row, label) in enumerate(ROWS):
        d.text((left + j * w + w / 2, top / 2), label, font=font(15), fill=INK, anchor="mm")
    for r, (i, climate, label) in enumerate(((0, 4, "草"), (1, 4, "草"), (0, 7, "雪"), (1, 1, "砂"))):
        tile = ground_tile(climate)
        d.text((left / 2, top + r * (h + 4) + h / 2), label, font=font(15), fill=INK, anchor="mm")
        for j, (row, _) in enumerate(ROWS):
            view = Image.new("RGBA", (w, h), (0, 0, 0, 255))
            ox, oy = (w - 256) // 2, h // 2 - 192
            for a in range(-2, 3):
                for b in range(-2, 3):
                    view.paste(tile, (ox + (a - b) * 128, oy + (a + b) * 64), tile)
            view.alpha_composite(ig.five_bits(cursor_cell(row, i)), (ox, 0), (0, -(oy + 16)))
            out.paste(view.convert("RGB"), (left + j * w, top + r * (h + 4)))
    out.save(os.path.join(HERE, "cursors_1x.png"))


def main():
    grid(ICONS, 1, 18, 44, "compare_1x.png", 8)
    for i in range(4):
        grid(ICONS[4 * i:4 * i + 4], 4, 10, 60, f"compare_4x_{i + 1}.png", 4)
    toolbars()
    cursors()


if __name__ == "__main__":
    sys.exit(main())
