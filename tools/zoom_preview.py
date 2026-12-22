"""夜の灯りのある絵を、本体の縮小表示と同じ切り捨てで並べて下見する（docs/blender-art.md の「夜の灯り」）。MIT License。Pillow だけ。

使い方（シートの back と front のセルの位置を「列,行」で指定する。--before は灯りを入れる前の絵）:
    python -X utf8 tools/zoom_preview.py <シート.png> --back 0,0 --front 0,1 --before <前のシート.png> -o out.png
横は 前の絵の昼・今の昼・今の夜、縦は倍率（等倍・3/4・5/8・1/2・1/4）。ゲームの表示の近似で、決めるときはゲームでも見る。
"""
import argparse

from PIL import Image

import lights

SCALES = ((1, 1), (3, 4), (5, 8), (1, 2), (1, 4))
NIGHT = {lights._rgb(c): (0xD3, 0xC3, 0x80) for c in lights._WARM}   # 夜に光る色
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


def rezoom(img, num, den, front=False):
    """{(x, y): 色} を返す。display/simgraph16.cc の rezoom_img と同じく、絵の外接で切り、幅と高さを切り捨てる
    （右端の列・下端の行が落ちることがある）。区画の色は、front は最初の不透明の画素、ほかは 5 ビットの平均。"""
    box = img.getchannel("A").getbbox()
    out = {}
    if not box:
        return out
    x0, y0, x1, y1 = box
    px = img.load()
    for y in range((y1 - y0) * num // den):
        for x in range((x1 - x0) * num // den):
            found = []
            for j in range(den):
                for i in range(den):
                    u = x0 + int((x * den + i - x0 * num % den) / num)
                    v = y0 + int((y * den + j - y0 * num % den) / num)
                    if x0 <= u < x1 and y0 <= v < y1 and px[u, v][3]:
                        found.append(px[u, v])
            if found:
                c = found[0] if front else tuple((sum(p[k] >> 3 for p in found) // len(found)) << 3 for k in range(3)) + (255,)
                out[x0 * num // den + x, y0 * num // den + y] = c
    return out


def view(back, front, num, den, night=False):
    """back に front を重ねた、ある倍率の見た目（RGB）。"""
    size = back.width * num // den
    out = Image.new("RGB", (size, size))
    px = out.load()
    b = rezoom(back, num, den)
    f = rezoom(front, num, den, front=True) if front else {}
    dim = DARK if night else (1, 1, 1)
    for y in range(size):
        for x in range(size):
            c = tuple(int(v * m) for v, m in zip(b.get((x, y), GROUND)[:3], dim))
            if (x, y) in f:
                over = f[x, y]
                color = NIGHT.get(over[:3], over[:3]) if night else over[:3]
                w = 32 if over[3] == 255 else lights.level(over[3]) + 1
                c = tuple(u + (((v - u) * w) >> 5) for u, v in zip(c, color))
            px[x, y] = c
    return out


def grid(before, back, front, zoom=4):
    """倍率を縦に並べた 1 枚。どの倍率も、同じ大きさに拡大して並べる。"""
    box = back.getchannel("A").getbbox()
    w, h = (box[2] - box[0]) * zoom, (box[3] - box[1]) * zoom
    rows = []
    for num, den in SCALES:
        cols = [view(before, None, num, den), view(back, front, num, den), view(back, front, num, den, night=True)]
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
    ap.add_argument("-o", "--out", required=True)
    a = ap.parse_args(argv)
    col, row = (int(v) for v in a.back.split(","))
    img = Image.open(a.sheet)
    back = cell(img, col, row, a.cell)
    front = cell(img, *(int(v) for v in a.front.split(",")), a.cell) if a.front else None
    before = cell(Image.open(a.before), col, row, a.cell) if a.before else back
    grid(before, back, front).save(a.out)


if __name__ == "__main__":
    main()
