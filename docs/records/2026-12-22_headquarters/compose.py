"""#920 の本社の絵を並べて、PR と記録の画像を作る（Pillow だけ）。MIT License。

    python -X utf8 docs/records/2026-12-22_headquarters/compose.py

コミットした本番のシート（objects/city/headquarters/*.png）のセルを敷地の位置に戻して使う（ゲームが重ねる形と同じ）。
- `<段>_summer.png`・`<段>_winter.png`: 4 つの向き（等倍）
- `front_2x.png`・`back_2x.png`: 2 段目の正面（南）と裏（北）の夏と雪（2 倍）
- `town_summer.png`・`town_winter.png`: 街の建物（今の絵）と升目に合わせて並べた絵（等倍）
- `colors.png`: 会社の色 4 組（等倍）。組の値は OTRP（f201998）の display/simgraph16.cc の special_pal
地面は無地で、ゲームの地面ではない。名前の書体は IPA ゴシック。
"""
import os
import sys

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path[:0] = [os.path.join(ROOT, "tools"), os.path.join(ROOT, "tools", "blender"), os.path.join(ROOT, "objects", "city", "headquarters")]
import cells  # noqa: E402
import playercolor  # noqa: E402
from draw_headquarters import STAGES  # noqa: E402

CLEAR, GRASS, SNOW, BG = (231, 255, 255), (104, 124, 78), (213, 218, 224), (60, 62, 66)
FONT = "/usr/share/fonts/opentype/ipafont-gothic/ipagp.ttf"
SIZE, MIDDLE = {1: 256, 2: 512, 3: 768}, {1: 192, 2: 320, 3: 448}
FACING = ("配置 0 正面が南", "配置 1 正面が東", "配置 2 正面が北", "配置 3 正面が西")
STAGE = {st["key"]: st for st in STAGES}


def ramp(text):
    v = [int(t) for t in text.split()]
    return tuple(tuple(v[i:i + 3]) for i in range(0, 24, 3))


RED = ramp("64 0 0 96 0 0 128 0 0 192 0 0 255 0 0 255 64 64 255 96 96 255 128 128")                                # 16
GREY = ramp("88 88 88 107 107 107 125 125 125 144 144 144 162 162 162 181 181 181 200 200 200 219 219 219")          # 1
BRICK = ramp("63 18 12 90 38 30 117 58 42 145 78 55 172 98 67 200 118 80 227 138 92 255 159 105")                   # 14
GREEN = ramp("34 59 10 44 80 14 53 101 18 63 122 22 77 143 29 92 164 37 106 185 44 121 207 52")                     # 5
OCHRE = ramp("54 19 29 82 44 44 110 69 58 139 95 72 168 121 86 197 147 101 226 173 115 255 199 130")                # 11
SCHEMES = (("青 + 黄（既定。組 0・3）", playercolor.PC1, playercolor.PC2), ("赤 + 灰（組 16・1）", RED, GREY),
           ("煉瓦色 + 緑（組 14・5）", BRICK, GREEN), ("黄土色 + 青（組 11・0）", OCHRE, playercolor.PC1))


def rgba(img, scheme=None):
    """透明色を α 0 にする。scheme を渡すと、会社の色の段を別の組に替える"""
    table = {CLEAR: (0, 0, 0, 0)}
    if scheme:
        table.update({a: b + (255,) for a, b in zip(playercolor.PALETTE, tuple(scheme[1]) + tuple(scheme[2]))})
    img = img.convert("RGBA")
    img.putdata([table.get(p[:3], p) for p in img.get_flattened_data()])
    return img


def load(key, layout=0, winter=False, scheme=None):
    """シートのセルを敷地の位置に戻した 1 枚。下は敷地の下の角、上は一番高い画素で切る"""
    st = STAGE[key]
    n, c = st["n"], st["cell"]
    with Image.open(os.path.join(ROOT, "objects", "city", "headquarters", f"{key}.png")) as im:
        sheet = im.copy()
    got = {}
    for y in range(n):
        for x in range(n):
            col, row = layout * n + x, (n if winter else 0) + y
            got[(x, y)] = sheet.crop((col * c, row * c, (col + 1) * c, (row + 1) * c))
    full = cells.reassemble(got, SIZE[n], n, n, (SIZE[n] // 2, MIDDLE[n]), c, {256: (128, 192), 512: (256, 320)}[c])
    full = rgba(full, scheme)
    return full.crop((0, 0, full.width, MIDDLE[n] + 64 * n))


def label(img, xy, text, size=16):
    f = ImageFont.truetype(FONT, size)
    d = ImageDraw.Draw(img)
    b = d.textbbox(xy, text, font=f)
    d.rectangle((b[0] - 6, b[1] - 4, b[2] + 6, b[3] + 4), fill=(20, 20, 22))
    d.text(xy, text, font=f, fill=(255, 255, 255))


def tile(im, winter, text, k=1):
    """敷地の周りに地面の菱形を敷いた 1 枚（k 倍）"""
    top = max(0, im.getbbox()[1] - 34)
    out = Image.new("RGBA", im.size, BG + (255,))
    w, h = im.size
    ImageDraw.Draw(out).polygon([(w // 2, h - w // 2), (w, h - w // 4), (w // 2, h), (0, h - w // 4)], fill=SNOW if winter else GRASS)
    out.alpha_composite(im)
    out = out.crop((0, top, w, h)).convert("RGB").resize((w * k, (h - top) * k), Image.NEAREST)
    label(out, (8, 8), text, 16 if k == 1 else 24)
    return out


def table(ims, cols, path, pad=10):
    w, rows = max(i.width for i in ims), [ims[i:i + cols] for i in range(0, len(ims), cols)]
    out = Image.new("RGB", (w * cols + pad * (cols + 1), sum(max(i.height for i in r) + pad for r in rows) + pad), BG)
    y = pad
    for r in rows:
        h = max(i.height for i in r)
        for i, im in enumerate(r):
            out.paste(im, (pad + i * (w + pad), y + h - im.height))
        y += h + pad
    out.save(os.path.join(HERE, path), optimize=True)


def town(winter):
    """升目に置いた街。1 段目・2 段目・3 段目を、街の建物の間に置く。道は x の向き 1 本"""
    hq = [("hq_1", 1, 3), ("hq_2", 3, 2), ("hq_3", 6, 1)]
    houses = [("house_small", 0, 3), ("house_wide", 0, 2), ("office", 1, 2), ("house_small", 2, 3), ("shop", 2, 2), ("apartment", 2, 1), ("house_small", 1, 1), ("office", 3, 1),
              ("house_wide", 4, 1), ("house_small", 5, 3), ("shop", 5, 2), ("office", 5, 1), ("house_small", 4, 0), ("store", 5, 0), ("office", 7, 0), ("apartment", 8, 0),
              ("office", 9, 1), ("house_wide", 9, 2), ("townhall", 9, 0), ("house_small", 9, 3),
              ("house_small", 0, 5), ("office", 2, 5), ("house_wide", 4, 5), ("shop", 5, 5), ("house_small", 7, 5), ("office", 9, 5)]
    nx, ny, ry = 10, 6, 4
    ox, oy = ny * 128, 290                               # 升 (0, 0) の菱形の上の頂点
    out = Image.new("RGBA", ((nx + ny) * 128, (nx + ny) * 64 + oy), BG + (255,))
    ImageDraw.Draw(out).polygon([(ox, oy), (ox + nx * 128, oy + nx * 64), (ox + (nx - ny) * 128, oy + (nx + ny) * 64), (ox - ny * 128, oy + ny * 64)], fill=SNOW if winter else GRASS)

    def top(x, y):
        return ox + (x - y) * 128, oy + (x + y) * 64

    def paste(im, x, y):
        l, t = max(0, -x), max(0, -y)
        out.alpha_composite(im.crop((l, t, im.width, im.height)), (max(0, x), max(0, y)))
    road = rgba(Image.open(os.path.join(ROOT, "infra", "road", "pak256_road_city", "pak256_road_city.png")).crop((3 * 512, 0, 4 * 512, 512)))
    for x in range(nx):
        tx, ty = top(x, ry)
        paste(road, tx - 256, ty - 192)                  # 512 のセルの (256, 256) が菱形の中心
    # ゲームと同じく、升ごとに奥（x + y の小さい升）から重ねる
    todo = [(x + y, x, n) for n, x, y in houses]
    draw = {}
    for name, x, y in houses:
        im = rgba(Image.open(os.path.join(ROOT, "objects", "city", "town_buildings", f"{name}.png")).crop((256 * winter, 0, 256 * winter + 256, 256)))
        draw[(x, y)] = (im, (128, 128))
    for key, x0, y0 in hq:
        st = STAGE[key]
        n, c = st["n"], st["cell"]
        sheet = Image.open(os.path.join(ROOT, "objects", "city", "headquarters", f"{key}.png"))
        for y in range(n):
            for x in range(n):
                row = (n if winter else 0) + y
                draw[(x0 + x, y0 + y)] = (rgba(sheet.crop((x * c, row * c, (x + 1) * c, (row + 1) * c))), (c // 2, 128 if c == 256 else 256))
    assert len(todo) + sum(STAGE[k]["n"] ** 2 for k, _, _ in hq) == len(draw), "升が重なっている"
    for x, y in sorted(draw, key=lambda p: (p[0] + p[1], p[0])):
        im, (ax, ay) = draw[(x, y)]
        tx, ty = top(x, y)
        paste(im, tx - ax, ty - ay)
    res = out.convert("RGB")
    for i, (key, x, y) in enumerate(hq):
        n = STAGE[key]["n"]
        tx, ty = top(x + n, y + n)
        label(res, (tx - 40, ty + 24), f"{i + 1} 段目")
    label(res, (12, 12), "街に並べた本社（街の建物・道路は今の絵。等倍）" + ("雪" if winter else "夏"), 18)
    res.save(os.path.join(HERE, f"town_{'winter' if winter else 'summer'}.png"), optimize=True)


def main():
    for i, key in enumerate(STAGE):
        for winter in (False, True):
            ims = [tile(load(key, d, winter), winter, f"{i + 1} 段目 {FACING[d]}") for d in range(4)]
            table(ims, 4 if i == 0 else 2, f"{key}_{'winter' if winter else 'summer'}.png")
    for name, d in (("front", 0), ("back", 2)):
        table([tile(load("hq_2", d, w), w, f"2 段目 {FACING[d]} {'雪' if w else '夏'}（2 倍）", 2) for w in (False, True)], 2, f"{name}_2x.png")
    ims = []
    for s in SCHEMES:
        ims += [tile(load(key, d, False, s), False, s[0]) for key, d in (("hq_1", 0), ("hq_2", 0), ("hq_2", 2))]
    table(ims, 3, "colors.png")
    town(False)
    town(True)


if __name__ == "__main__":
    main()
