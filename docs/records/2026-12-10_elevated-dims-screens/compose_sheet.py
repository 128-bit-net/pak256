"""#434: 高架と橋脚の前後（線路・道路、温暖・雪、東西・南北、2 倍）。前は 2b4ed58（issue-4340 の worktree）の絵、後は今の infra/。"""
import os
from PIL import Image, ImageDraw, ImageFont

WT = r"E:\addon_dev\pak256\.claude\worktrees\issue-434"
BEFORE = r"E:\addon_dev\pak256\.claude\worktrees\issue-4340"
S = r"C:\Users\ichik\AppData\Local\Temp\claude\s\971844727311\scratchpad\434"
CELL = 512
RISE = 64
FONT = ImageFont.truetype(r"C:\Windows\Fonts\meiryo.ttc", 22)
HALF = {"rail": ("4.0", "5.4"), "road": ("10.0", "11.1")}
NAME = {"rail": "線路", "road": "道路"}


def cell(path, r, c):
    im = Image.open(path).convert("RGBA")
    cl = im.crop((c * CELL, r * CELL, (c + 1) * CELL, (r + 1) * CELL))
    bg = cl.getpixel((2, 2))
    px = cl.load()
    for y in range(CELL):
        for x in range(CELL):
            p = px[x, y]
            if abs(p[0] - bg[0]) <= 3 and abs(p[1] - bg[1]) <= 3 and abs(p[2] - bg[2]) <= 3:
                px[x, y] = (0, 0, 0, 0)
    return cl


def compose(kind, root, col, row0, ground):
    elev = os.path.join(root, "infra", kind, f"pak256_{kind}_elev", f"pak256_{kind}_elev.png")
    pier = os.path.join(root, "infra", kind, f"pak256_{kind}_pier", f"pak256_{kind}_pier.png")
    canvas = Image.new("RGBA", (CELL, CELL + RISE), ground)
    if row0 == 0:  # 橋脚のシートは温暖だけ
        canvas.alpha_composite(cell(pier, 0, col), (0, RISE))
    canvas.alpha_composite(cell(elev, row0, col), (0, 0))
    canvas.alpha_composite(cell(elev, row0 + 4, col), (0, 0))
    return canvas.crop((130, 170, 390, 370)).resize((520, 400), Image.NEAREST)


def main():
    w, h = 520, 400
    for kind in ("rail", "road"):
        rows = []
        for climate, row0, ground in (("温暖", 0, (200, 214, 190, 255)), ("雪", 8, (232, 238, 244, 255))):
            for col, tag in ((3, "東西"), (2, "南北")):
                rows.append((f"{NAME[kind]}の高架・{climate}・{tag}", compose(kind, BEFORE, col, row0, ground), compose(kind, WT, col, row0, ground)))
        out = Image.new("RGB", (w * 2 + 8, (h + 36) * len(rows)), (255, 255, 255))
        d = ImageDraw.Draw(out)
        for i, (label, b, a) in enumerate(rows):
            y = i * (h + 36)
            d.text((6, y + 4), f"{label}　前（桁の半幅 {HALF[kind][0]}）", fill=(0, 0, 0), font=FONT)
            d.text((w + 14, y + 4), f"{label}　後（桁の半幅 {HALF[kind][1]}）", fill=(0, 0, 0), font=FONT)
            out.paste(b.convert("RGB"), (0, y + 36))
            out.paste(a.convert("RGB"), (w + 8, y + 36))
        path = os.path.join(S, "out", f"{kind}_before_after.png")
        out.save(path)
        print(path, out.size)


if __name__ == "__main__":
    main()
