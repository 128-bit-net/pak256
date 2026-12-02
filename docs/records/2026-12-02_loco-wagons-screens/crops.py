"""撮った画面（shoot.py の出力）から、機関車（青灰色 (64,88,120) の面）のまわりを切り抜いて拡大し、1 枚に並べる。MIT License。

    python -X utf8 docs/records/2026-12-02_loco-wagons-screens/crops.py <出力の PNG> <画面の PNG>...
"""
import sys

from PIL import Image, ImageDraw

LOCO = (64, 88, 120)


def find(img):
    px = img.load()
    xs, ys = [], []
    for y in range(60, img.height - 30):
        for x in range(img.width):
            r, g, b = px[x, y][:3]
            if abs(r - LOCO[0]) < 40 and abs(g - LOCO[1]) < 40 and abs(b - LOCO[2]) < 40 and b > r + 25:
                xs.append(x)
                ys.append(y)
    return (sum(xs) // len(xs), sum(ys) // len(ys)) if xs else None


def main():
    out, files = sys.argv[1], sys.argv[2:]
    W, H, S = 520, 260, 2
    sheet = Image.new("RGB", (W * S, (H * S + 24) * len(files)), (30, 30, 30))
    d = ImageDraw.Draw(sheet)
    for i, f in enumerate(files):
        img = Image.open(f).convert("RGB")
        c = find(img)
        if c is None:
            print("機関車が見つからない:", f)
            continue
        cx, cy = c
        box = (cx - 360, cy - 130, cx + 160, cy + 130)
        crop = img.crop(box).resize((W * S, H * S), Image.NEAREST)
        sheet.paste(crop, (0, i * (H * S + 24) + 24))
        d.text((6, i * (H * S + 24) + 4), f.replace("\\", "/").split("/")[-1], fill=(255, 255, 255))
    sheet.save(out)
    print(sheet.size)


main()
