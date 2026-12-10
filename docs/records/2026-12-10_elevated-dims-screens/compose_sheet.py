"""#434: 高架と橋脚の前後（線路・道路、温暖・雪、東西・南北、2 倍）をシートのセルから並べる。MIT License。

使い方（リポジトリの直下で。<前のリポジトリ> は #434 の前の版を展開した所。infra/ の絵を読む）:
    python -X utf8 docs/records/2026-12-10_elevated-dims-screens/compose_sheet.py <前のリポジトリ> <後のリポジトリ> <出力のフォルダ>
橋脚の dat は雪でも同じ絵を使うので、雪にも重ねる。
"""
import os
import sys
from PIL import Image, ImageDraw, ImageFont

CELL = 512
RISE = 64  # 高架は橋脚のセルの 64px 上（2 段）
HALF = {"rail": ("4.0", "5.4"), "road": ("10.0", "11.1")}
NAME = {"rail": "線路", "road": "道路"}


def cell(path, r, c):
    im = Image.open(path).convert("RGBA")
    cl = im.crop((c * CELL, r * CELL, (c + 1) * CELL, (r + 1) * CELL))
    bg = cl.getpixel((2, 2))  # セルの背景は透過色の塗り。抜いて重ねる
    px = cl.load()
    for y in range(CELL):
        for x in range(CELL):
            p = px[x, y]
            if all(abs(p[i] - bg[i]) <= 3 for i in range(3)):
                px[x, y] = (0, 0, 0, 0)
    return cl


def compose(kind, root, col, row0, ground):
    elev = os.path.join(root, "infra", kind, f"pak256_{kind}_elev", f"pak256_{kind}_elev.png")
    pier = os.path.join(root, "infra", kind, f"pak256_{kind}_pier", f"pak256_{kind}_pier.png")
    canvas = Image.new("RGBA", (CELL, CELL + RISE), ground)
    canvas.alpha_composite(cell(pier, 0, col), (0, RISE))
    canvas.alpha_composite(cell(elev, row0, col), (0, 0))
    canvas.alpha_composite(cell(elev, row0 + 4, col), (0, 0))
    return canvas.crop((130, 170, 390, 370)).resize((520, 400), Image.NEAREST)


def main():
    before, after, outdir = sys.argv[1:4]
    os.makedirs(outdir, exist_ok=True)
    font = ImageFont.truetype(r"C:\Windows\Fonts\meiryo.ttc", 22)  # Windows の標準の字
    w, h = 520, 400
    for kind in ("rail", "road"):
        rows = []
        for climate, row0, ground in (("温暖", 0, (200, 214, 190, 255)), ("雪", 8, (232, 238, 244, 255))):
            for col, tag in ((3, "東西"), (2, "南北")):
                rows.append((f"{NAME[kind]}の高架・{climate}・{tag}", compose(kind, before, col, row0, ground),
                             compose(kind, after, col, row0, ground)))
        out = Image.new("RGB", (w * 2 + 8, (h + 36) * len(rows)), (255, 255, 255))
        d = ImageDraw.Draw(out)
        for i, (label, b, a) in enumerate(rows):
            y = i * (h + 36)
            d.text((6, y + 4), f"{label}　前（桁の半幅 {HALF[kind][0]}）", fill=(0, 0, 0), font=font)
            d.text((w + 14, y + 4), f"{label}　後（桁の半幅 {HALF[kind][1]}）", fill=(0, 0, 0), font=font)
            out.paste(b.convert("RGB"), (0, y + 36))
            out.paste(a.convert("RGB"), (w + 8, y + 36))
        path = os.path.join(outdir, f"{kind}_before_after.png")
        out.save(path)
        print(path, out.size)


if __name__ == "__main__":
    main()
