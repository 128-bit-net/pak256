import sys

from PIL import Image, ImageDraw, ImageFont

F = ImageFont.truetype(r"C:\Windows\Fonts\meiryo.ttc", 24)
S = 3


def row(files, labels, box, out, title):
    w, h = (box[2] - box[0]) * S, (box[3] - box[1]) * S
    img = Image.new("RGB", (w * len(files) + 10 * (len(files) - 1), h + 70), (250, 250, 250))
    d = ImageDraw.Draw(img)
    d.text((6, 4), title, font=F, fill=(0, 0, 0))
    for i, (f, lab) in enumerate(zip(files, labels)):
        im = Image.open(f).convert("RGB").crop(box).resize((w, h), Image.NEAREST)
        img.paste(im, (i * (w + 10), 70))
        d.rectangle((i * (w + 10) + 4, 72, i * (w + 10) + 4 + 26 * len(lab), 104), fill=(255, 255, 255))
        d.text((i * (w + 10) + 8, 74), lab, font=F, fill=(0, 0, 0))
    img.save(out)


row([f"work/s1/rail_{i}.png" for i in (1, 2, 3)], ["1回目：置く（両方向）", "2回目：片方", "3回目：もう片方"],
    (760, 480, 1040, 680), "work/s1/rail_after.png", "線路の信号を同じ升で 3 回続けて押した画面（右側通行・等倍の 3 倍・最近傍）。置いた信号の下にカーソル（緑）")
row([f"work/s1/air_{i}.png" for i in (1, 2)], ["1回目：置く", "2回目：向きが変わる"],
    (700, 480, 1100, 680), "work/s1/air_after.png", "誘導路の一方通行の標識を同じ升で 2 回続けて押した画面（3 倍・最近傍）")
