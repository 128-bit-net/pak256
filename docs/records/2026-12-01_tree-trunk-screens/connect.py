"""#234: 木のセルごとに、幹と樹冠がつながっているかを画素で数える。MIT License。

透明でない画素の塊（斜めに接する画素もつながりに数える）を数える。1 つならつながっている。
2 つ目から後の塊は色を塗って、シートの画像に出す。リポジトリの直下で（Pillow が要る）:
    python -X utf8 docs/records/2026-12-01_tree-trunk-screens/connect.py <木のシートのフォルダ> <出力フォルダ>
標準出力は、種類・見た目ごとに age 0〜4 の塊の数（Markdown の表）。数は「斜めも数える/上下左右だけ」。
3 つ目の引数に直す前のシートのフォルダを渡すと、透明でない画素の外接枠が違うセルも出す:
    python -X utf8 docs/records/2026-12-01_tree-trunk-screens/connect.py <後> <出力フォルダ> <前>
直す前のシートは `git show <直す前のコミット>:objects/scenery/trees/<名前>.png > <フォルダ>/<名前>.png` で取り出す。
"""
import os
import sys

from PIL import Image, ImageDraw

sys.path.insert(0, os.path.join("objects", "scenery", "trees"))
import draw_trees as T  # noqa: E402

COLORS = [(220, 40, 40), (30, 90, 220), (240, 160, 0), (180, 0, 180), (0, 160, 160)]


AROUND8 = [(dx, dy) for dx in (-1, 0, 1) for dy in (-1, 0, 1)]
AROUND4 = [(1, 0), (-1, 0), (0, 1), (0, -1)]


def parts(cell, around=AROUND8):
    px = cell.load()
    left = {(x, y) for y in range(256) for x in range(256) if px[x, y] != T.CLEAR}
    out = []
    while left:
        part = [left.pop()]
        for x, y in part:
            for p in ((x + dx, y + dy) for dx, dy in around):
                if p in left:
                    left.remove(p)
                    part.append(p)
        out.append(part)
    return sorted(out, key=len, reverse=True)


def main(src, out, before=None):
    os.makedirs(out, exist_ok=True)
    compared, moved = 0, []
    print("| 種類 | 見た目 | age 0 | age 1 | age 2 | age 3 | age 4 |")
    print("|---|---|---|---|---|---|---|")
    for sp, spec in T.SPECIES.items():
        sheet = Image.open(os.path.join(src, sp + ".png")).convert("RGB")
        im = Image.new("RGB", (256 * 5, 256 * len(spec["looks"])), (255, 255, 255))
        d = ImageDraw.Draw(im)
        for row, look in enumerate(spec["looks"]):
            counts = []
            for age in range(5):
                ox, oy = age * 256, row * 256
                cell = sheet.crop((ox, oy, ox + 256, oy + 256))
                found = parts(cell)
                counts.append(f"{len(found)}/{len(parts(cell, AROUND4))}")
                if before:
                    old = Image.open(os.path.join(before, sp + ".png")).convert("RGB").crop((ox, oy, ox + 256, oy + 256))
                    compared += 1
                    if T.bbox(old) != T.bbox(cell):
                        moved.append(f"{sp} {look} age{age}: {T.bbox(old)} -> {T.bbox(cell)}")
                im.paste((150, 170, 140), (ox + 1, oy + 1, ox + 255, oy + 255))
                mask = Image.new("L", cell.size)
                mask.putdata([0 if cell.getpixel((x, y)) == T.CLEAR else 255 for y in range(256) for x in range(256)])
                im.paste(cell, (ox, oy), mask)
                for i, part in enumerate(found[1:]):
                    for x, y in part:
                        im.putpixel((ox + x, oy + y), COLORS[i % len(COLORS)])
                d.text((ox + 4, oy + 4), f"{sp} {look} age{age} parts={len(found)}", fill=(0, 0, 0))
            print(f"| {sp} | {look} | " + " | ".join(counts) + " |")
        im.save(os.path.join(out, sp + ".png"), optimize=True)
    if before:
        print(f"外接枠を比べた {compared} セルのうち、違うセル {len(moved)}")
        for line in moved:
            print(line)


main(*sys.argv[1:4])
