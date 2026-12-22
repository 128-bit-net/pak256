"""#884 の案の絵を、今の木の検査（tools/test_trees.py）と同じ決まりで確かめ、明るさとざらつきを測る。MIT License。Pillow だけ。

使い方（リポジトリの直下で）: python -X utf8 docs/records/2026-12-22_tree-ideas/check_ideas.py
- 高さ・幅が表の ±5%、根元を含む 1 つの塊、特別な色が無い、透明でない画素に半透明が無い（RGB で書くので α が無い）。外れたら終了コード 1。
- 明るさ・差（標準偏差）・ざらつき（となり 3×3 の中央値との差の平均。縁の画素は除く）を、今の絵・建物と並べて出す。
"""
import os
import statistics
import sys

from PIL import Image, ImageFilter

import compose as C

sys.path.insert(0, os.path.join(C.ROOT, "tools"))
import test_trees as T  # noqa: E402

SIZE = {k: v for k, v in T.doc_species().items() if k in C.NAMES}


def problems(path, sp, age):
    im = Image.open(path)
    if im.mode != "RGB" or im.size != (256, 256):
        return [f"{im.mode} {im.size}"], None
    sheet = Image.new("RGB", (1280, 256), T.CLEAR)      # 検査の部品はシートの形で見るので、5 段とも同じ絵を並べる
    for i in range(5):
        sheet.paste(im, (i * 256, 0))
    out = [p for p in T.blob_problems(sheet)] + T.special_colors(sheet)
    x0, y0, x1, y1 = T.cell_bbox(im, 0)
    k = (age + 1) / 5
    h, w = (y1 - y0) / T.PX_H, (x1 - x0) / T.PX_W
    for name, got, want in (("高さ", h, SIZE[sp][0] * k), ("幅", w, SIZE[sp][1] * k)):
        if abs(got / want - 1) > 0.05:
            out.append(f"{name} {got:.2f}m（{want:.2f}m のはず）")
    return out, f"高さ {h:.2f}m 幅 {w:.2f}m"


def tone(img):
    k = [a > 0 for a in img.getchannel("A").get_flattened_data()]
    g = img.convert("RGB").convert("L")
    v, md = list(g.get_flattened_data()), list(g.filter(ImageFilter.MedianFilter(3)).get_flattened_data())
    inner = list(img.getchannel("A").filter(ImageFilter.MinFilter(3)).get_flattened_data())
    lum = [a for a, on in zip(v, k) if on]
    return f"明るさ {statistics.fmean(lum):.1f} 差 {statistics.pstdev(lum):.1f} ざらつき {statistics.fmean(abs(a - b) for a, b, i in zip(v, md, inner) if i):.1f}"


def main():
    bad = 0
    for f in sorted(os.listdir(C.CELLS)):
        if f.endswith("_2x.png"):
            continue
        sp, plan, age = f[:-4].split("_")
        got, size = problems(os.path.join(C.CELLS, f), sp, int(age))
        bad += len(got)
        print(f"{f[:-4]}: {size} {'、'.join(got) or '問題なし'}")
    for sp in C.NAMES:
        for lk in C.LOOK:
            print(f"{C.NAMES[sp]} {C.TITLE[lk]}: {tone(C.tree(sp, lk))}")
    for b in ("shop", "house_small", "apartment"):
        im = Image.open(os.path.join(C.ROOT, "objects", "city", "town_buildings", f"{b}.png")).convert("RGB").crop((0, 0, 256, 256))
        print(f"{b}: {tone(C.to_rgba(im))}")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
