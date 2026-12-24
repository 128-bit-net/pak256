"""夜の灯りのある絵を、本体の縮小表示と同じ切り捨てで並べて下見する（docs/blender-art.md の「夜の灯り」）。MIT License。Pillow だけ。

使い方（シートの back と front のセルの位置を「列,行」で指定する。--before は灯りを入れる前の絵）:
    python -X utf8 tools/zoom_preview.py <シート.png> --back 0,0 --front 0,1 --before <前のシート.png> -o out.png
本社の front の行は back の 2n 行下。512 のセルは --cell 512 --offset=-128,-128。
多タイルの建物（本社・産業）は --tiles 2x2 を付ける。--back・--front は敷地の左上のタイル (x=0, y=0) のセルで、x は列、y は行に並ぶ。
横は 前の絵の昼・今の昼・今の夜、縦は倍率（等倍から 1/8 まで）。ゲームの表示の近似で、決めるときはゲームでも見る。
"""
import argparse
import math

from PIL import Image

import art_history
import lights
import specialcolors

SCALES = ((1, 1), (3, 4), (5, 8), (1, 2), (3, 8), (1, 4), (1, 8))   # 本体の縮小の段
NIGHT = art_history.NIGHT_LIGHTS                                   # 夜も暗くならない色 → 夜の色（本体の表）
DARK = (0.3, 0.3, 0.4)                                              # 夜の暗さ（目安）
GROUND = (104, 120, 70)                                             # 下に敷く草の色（目安）


def cell(img, col, row, size):
    """シートの 1 セルを RGBA で返す（透明色の画素は α 0）。"""
    c = img.crop((col * size, row * size, (col + 1) * size, (row + 1) * size))
    if c.mode == "RGBA":
        return c
    out = c.convert("RGBA")
    out.putdata([(0, 0, 0, 0) if p[:3] == lights.CLEAR else p for p in out.getdata()])
    return out


def rezoom(img, num, den, offset=(0, 0)):
    """{(x, y): 色} を返す。display/simgraph16.cc の rezoom_img と同じく、絵の外接を取り、幅と高さを den の倍数に切り上げてから
    縮める。区画の切り方は、本体の中の位置（外接の左上 + dat のずらし offset）× num を den で割った余りの分だけずれるので、
    右端の列・下端の行が落ちることがある。区画の色は、特別な色（会社の色・光る色・半透明）があれば最初の 1 つ、無ければ 5 ビットの平均。"""
    box = img.getchannel("A").getbbox()
    out = {}
    if not box:
        return out
    x0, y0, x1, y1 = box
    bx, by = x0 + offset[0], y0 + offset[1]
    xr, yr = int(math.fmod(bx * num, den)), int(math.fmod(by * num, den))   # C の余り（負なら負）
    left = int(bx * num / den) - int(offset[0] * num / den)                 # C の割り算（0 の側へ切る）
    top = int(by * num / den) - int(offset[1] * num / den)
    px = img.load()
    for y in range((y1 - y0 + den - 1) // den * num):
        for x in range((x1 - x0 + den - 1) // den * num):
            found = []
            for j in range(den):
                for i in range(den):
                    u = x0 + int((x * den + i - xr) / num)
                    v = y0 + int((y * den + j - yr) / num)
                    if x0 <= u < x1 and y0 <= v < y1 and px[u, v][3]:
                        found.append(px[u, v])
            if not found:
                continue
            special = [p for p in found if p[3] < 255 or p[0] << 16 | p[1] << 8 | p[2] in specialcolors.SPECIAL]
            if special:
                out[left + x, top + y] = special[0]
            else:
                out[left + x, top + y] = tuple((sum(p[k] >> 3 for p in found) // len(found)) << 3 for k in range(3)) + (255,)
    return out


def view(back, front, num, den, night=False, offset=(0, 0)):
    """back に front を重ねた、ある倍率の見た目（RGB）。"""
    return site_view([(0, 0, back, front)], num, den, night, offset)


def site_view(tiles, num, den, night=False, offset=(0, 0)):
    """tiles = [(x, y, back, front)] の敷地を、本体と同じくタイルごとに縮めて置いた、ある倍率の見た目（RGB）。
    画面の位置は、x が右下、y が左下へ、1 タイルで横 128・縦 64（等倍）。奥のタイルから重ねる。"""
    size = tiles[0][2].width
    wx, wy = max(t[0] for t in tiles), max(t[1] for t in tiles)
    w = -(-(size + (wx + wy) * 128) * num // den) + num
    h = -(-(size + (wx + wy) * 64) * num // den) + num
    out = Image.new("RGB", (w, h), GROUND if not night else tuple(int(v * m) for v, m in zip(GROUND, DARK)))
    px = out.load()
    dim = DARK if night else (1, 1, 1)
    for tx, ty, back, front in sorted(tiles, key=lambda t: (t[0] + t[1], t[1])):
        ox, oy = (tx - ty + wy) * 128 * num // den, (tx + ty) * 64 * num // den
        for (x, y), color in rezoom(back, num, den, offset).items():
            c = color[:3]
            if night:
                c = NIGHT.get(c, tuple(int(v * m) for v, m in zip(c, dim)))
            if 0 <= ox + x < w and 0 <= oy + y < h:
                if color[3] < 255:   # 地面の影（半透明の黒。#1010）は、下の色に濃さの分だけ混ぜる
                    c = tuple(u + (v - u) * color[3] // 255 for u, v in zip(px[ox + x, oy + y], c))
                px[ox + x, oy + y] = c
        for (x, y), over in (rezoom(front, num, den, offset) if front else {}).items():
            if 0 <= ox + x < w and 0 <= oy + y < h:
                color = NIGHT.get(over[:3], tuple(int(v * m) for v, m in zip(over[:3], dim))) if night else over[:3]
                wt = 32 if over[3] == 255 else lights.level(over[3]) + 1
                c = px[ox + x, oy + y]
                px[ox + x, oy + y] = tuple(u + (((v - u) * wt) >> 5) for u, v in zip(c, color))
    return out


def extent(tiles):
    """敷地の back の外接（等倍の site_view の座標）。"""
    wy = max(t[1] for t in tiles)
    boxes = []
    for tx, ty, back, _ in tiles:
        x0, y0, x1, y1 = back.getchannel("A").getbbox()
        ox, oy = (tx - ty + wy) * 128, (tx + ty) * 64
        boxes.append((ox + x0, oy + y0, ox + x1, oy + y1))
    return (min(b[0] for b in boxes), min(b[1] for b in boxes), max(b[2] for b in boxes), max(b[3] for b in boxes))


def grid(before, back, front, zoom=4, offset=(0, 0)):
    """倍率を縦に並べた 1 枚。どの倍率も、同じ大きさに拡大して並べる。"""
    return site_grid([(0, 0, before, None)], [(0, 0, back, front)], zoom, offset)


def site_grid(before, now, zoom=4, offset=(0, 0)):
    """before と now は site_view の tiles。"""
    box = extent(now)
    w, h = (box[2] - box[0]) * zoom, (box[3] - box[1]) * zoom
    rows = []
    for num, den in SCALES:
        cols = [site_view(before, num, den, offset=offset), site_view(now, num, den, offset=offset),
                site_view(now, num, den, night=True, offset=offset)]
        s = num / den
        rows.append([c.crop(tuple(int(v * s) for v in box)).resize((w, h), Image.NEAREST) for c in cols])
    out = Image.new("RGB", ((w + 8) * 3, (h + 8) * len(rows)), (255, 255, 255))
    for r, cols in enumerate(rows):
        for i, c in enumerate(cols):
            out.paste(c, ((w + 8) * i, (h + 8) * r))
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("sheet", help="今の絵（シート）")
    ap.add_argument("--back", default="0,0", help="back のセル（列,行）")
    ap.add_argument("--front", help="front のセル（列,行）。省くと重ねない")
    ap.add_argument("--before", help="比べる前の絵（省くと今の back）。--back と同じ位置のセルを使う")
    ap.add_argument("--cell", type=int, default=256, help="セルの px")
    ap.add_argument("--offset", default="0,0", help="dat の位置合わせ（512 のセルは --offset=-128,-128）")
    ap.add_argument("--tiles", default="1x1", help="敷地のタイル数 幅x高さ")
    ap.add_argument("-o", "--out", required=True)
    a = ap.parse_args(argv)
    col, row = (int(v) for v in a.back.split(","))
    img = Image.open(a.sheet)
    before_img = Image.open(a.before) if a.before else None
    nx, ny = (int(v) for v in a.tiles.split("x"))
    fc, fr = (int(v) for v in a.front.split(",")) if a.front else (None, None)
    now, before = [], []
    for y in range(ny):
        for x in range(nx):
            back = cell(img, col + x, row + y, a.cell)
            front = cell(img, fc + x, fr + y, a.cell) if a.front else None
            now.append((x, y, back, front))
            before.append((x, y, cell(before_img, col + x, row + y, a.cell) if before_img else back, None))
    site_grid(before, now, offset=tuple(int(v) for v in a.offset.split(","))).save(a.out)


if __name__ == "__main__":
    main()
