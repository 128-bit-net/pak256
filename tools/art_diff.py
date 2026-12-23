"""絵の案を土台と比べて、外形の差と変わった画素を数える（#1055。手本は AMI の report.outline_diff・changed_pixels。AMI #1077）。

使い方:
    python -X utf8 tools/art_diff.py <土台.png> <案.png> [--cell 256] [--snow 0.0=1.0 …]

- 外形の差: 不透明な画素の形が違うセルと画素の数。色だけを変えた案は 0 になる（意図した所だけが変わったかを確かめる）。
- 変わった画素: 形が違う画素と、両方不透明で色が違う画素。セル（行.列）ごとに出す。
- --snow 夏のセル=雪のセル: 雪で変わった画素 / 夏で変わった画素を並べる。雪の数が夏より少ないセルは、雪の絵で細部が消えていないかを目で確かめる。
  夏と雪が別のシートなら、この道具を 2 回流して比べる。
透明は、透過色 (231,255,255) か アルファ 0。大きさが違うシートは、大きい方に合わせて右と下を透明で広げる。
"""
import argparse
import sys

from PIL import Image, ImageChops

KEY = (231, 255, 255)


def _any_band(im):
    """RGB の差の絵の、どれかの帯が 0 でない画素を 255 にしたマスク"""
    r, g, b = im.split()[:3]
    return ImageChops.lighter(ImageChops.lighter(r, g), b).point(lambda v: 255 if v else 0)


def _opaque(im):
    alpha = im.getchannel("A").point(lambda v: 255 if v else 0)
    keyed = _any_band(ImageChops.difference(im.convert("RGB"), Image.new("RGB", im.size, KEY)))
    return ImageChops.darker(alpha, keyed)


def diff_masks(base, case):
    """(外形が違う画素, 変わった画素) のマスク（L。255 が違う所）。"""
    size = (max(base.width, case.width), max(base.height, case.height))
    ims = []
    for im in (base, case):
        canvas = Image.new("RGBA", size, (0, 0, 0, 0))
        canvas.paste(im.convert("RGBA"), (0, 0))
        ims.append(canvas)
    ma, mb = (_opaque(im) for im in ims)
    outline = ImageChops.difference(ma, mb)
    colour = _any_band(ImageChops.difference(ims[0].convert("RGB"), ims[1].convert("RGB")))
    both = ImageChops.darker(ma, mb)
    return outline, ImageChops.lighter(outline, ImageChops.darker(both, colour))


def cell_counts(mask, cell):
    """{(行, 列): 画素数}。0 のセルは入れない。"""
    out = {}
    for row, y in enumerate(range(0, mask.height, cell)):
        for col, x in enumerate(range(0, mask.width, cell)):
            n = mask.crop((x, y, min(x + cell, mask.width), min(y + cell, mask.height))).histogram()[255]
            if n:
                out[(row, col)] = n
    return out


def parse_cell(text):
    row, sep, col = text.partition(".")
    if not (sep and row.isdigit() and col.isdigit()):
        raise ValueError(f"セルは 行.列 の形: {text!r}")
    return int(row), int(col)


def parse_pair(text):
    summer, sep, snow = text.partition("=")
    if not sep:
        raise ValueError(f"--snow は 夏のセル=雪のセル の形: {text!r}")
    return parse_cell(summer), parse_cell(snow)


def report(base, case, cell=256, pairs=()):
    """出力の行の一覧。"""
    outline, changed = diff_masks(base, case)
    shape, pixels = cell_counts(outline, cell), cell_counts(changed, cell)
    lines = [f"外形の差: {len(shape)} セル・{sum(shape.values())} 画素" if shape else "外形の差: なし",
             f"変わった画素: {len(pixels)} セル・{sum(pixels.values())} 画素" if pixels else "変わった画素: なし"]
    lines += [f"  {r}.{c}: {n}（外形 {shape.get((r, c), 0)}）" for (r, c), n in sorted(pixels.items())]
    for summer, snow in pairs:
        for r, c in (summer, snow):
            if r * cell >= changed.height or c * cell >= changed.width:
                raise ValueError(f"--snow のセル {r}.{c} がシートの外")
        lines.append(f"雪/夏 {summer[0]}.{summer[1]}={snow[0]}.{snow[1]}: {pixels.get(snow, 0)}/{pixels.get(summer, 0)}")
    return lines


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("base")
    ap.add_argument("case")
    ap.add_argument("--cell", type=int, default=256, help="セルの 1 辺（px。既定 256）")
    ap.add_argument("--snow", action="append", default=[], help="夏のセル=雪のセル（行.列。何度でも）")
    args = ap.parse_args(argv)
    if args.cell < 1:
        ap.error("--cell は 1 以上")
    try:
        pairs = [parse_pair(p) for p in args.snow]
        with Image.open(args.base) as base, Image.open(args.case) as case:
            print("\n".join(report(base, case, args.cell, pairs)))
    except (OSError, ValueError) as e:
        print(f"[art_diff] {e}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
