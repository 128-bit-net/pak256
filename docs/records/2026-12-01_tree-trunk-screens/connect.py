"""#234: 木のセルごとに、幹と樹冠がつながっているかを画素で数える。MIT License。

透明でない画素の塊（斜めに接する画素もつながりに数える）を数える。1 つならつながっている。
2 つ目から後の塊は色を塗って、シートの画像に出す。リポジトリの直下で（Pillow が要る）:
    python -X utf8 docs/records/2026-12-01_tree-trunk-screens/connect.py <木のシートのフォルダ> <出力フォルダ>
標準出力は、種類・見た目ごとに age 0〜4 の塊の数（Markdown の表）。
"""
import os
import sys

from PIL import Image, ImageDraw

sys.path.insert(0, os.path.join("objects", "scenery", "trees"))
import draw_trees as T  # noqa: E402

COLORS = [(220, 40, 40), (30, 90, 220), (240, 160, 0), (180, 0, 180), (0, 160, 160)]


def parts(cell):
    px = cell.load()
    left = {(x, y) for y in range(256) for x in range(256) if px[x, y] != T.CLEAR}
    out = []
    while left:
        part = [left.pop()]
        for x, y in part:
            for p in ((x + dx, y + dy) for dx in (-1, 0, 1) for dy in (-1, 0, 1)):
                if p in left:
                    left.remove(p)
                    part.append(p)
        out.append(part)
    return sorted(out, key=len, reverse=True)


def main(src, out):
    os.makedirs(out, exist_ok=True)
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
                counts.append(len(found))
                im.paste((150, 170, 140), (ox + 1, oy + 1, ox + 255, oy + 255))
                mask = Image.new("L", cell.size)
                mask.putdata([0 if cell.getpixel((x, y)) == T.CLEAR else 255 for y in range(256) for x in range(256)])
                im.paste(cell, (ox, oy), mask)
                for i, part in enumerate(found[1:]):
                    for x, y in part:
                        im.putpixel((ox + x, oy + y), COLORS[i % len(COLORS)])
                d.text((ox + 4, oy + 4), f"{sp} {look} age{age} parts={len(found)}", fill=(0, 0, 0))
            print(f"| {sp} | {look} | " + " | ".join(str(c) for c in counts) + " |")
        im.save(os.path.join(out, sp + ".png"), optimize=True)


main(sys.argv[1], sys.argv[2])
