"""scene.py の pose・layout の画面を一覧の 1 枚にする。MIT License。

使い方: python -X utf8 sheets.py <scene.py の出力のフォルダ>
"""
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

F = ImageFont.truetype("C:/Windows/Fonts/meiryob.ttc", 21)


def pose(folder):
    rows = [("ju52", "Ju 52 級（小型）"), ("dc3", "DC-3 級（小型）"), ("md90", "MD-90 級（大型の駐機場）"), ("a300", "A300 級（大型の駐機場）"), ("777", "777 級（大型の駐機場）")]
    cols = [("N", "誘導路が北 → 機首は南"), ("E", "誘導路が東 → 機首は西"), ("S", "誘導路が南 → 機首は北"), ("W", "誘導路が西 → 機首は東")]
    W, H = 640, 480
    sheet = Image.new("RGB", (W * 4, (H + 36) * 5), (250, 250, 245))
    d = ImageDraw.Draw(sheet)
    for r, (k, label) in enumerate(rows):
        for c, (s, cl) in enumerate(cols):
            im = Image.open(folder / f"pose-day-{k}-{s}.png").convert("RGB")
            cx, cy = 1190, 955
            half = (640, 480) if k not in ("ju52", "dc3") else (450, 338)
            crop = im.crop((cx - half[0], cy - half[1] - 40, cx + half[0], cy + half[1] - 40)).resize((W, H), Image.LANCZOS)
            y = r * (H + 36)
            sheet.paste(crop, (c * W, y + 36))
            d.text((c * W + 8, y + 2), f"{label}・{cl}", font=F, fill=(20, 20, 20))
    sheet.save(folder / "pose-sheet.png")


def layout(folder):
    names = [("a", "一直線（5升）"), ("b", "L字（6升）"), ("c", "コの字（9升）"), ("d", "渡り廊下（4升）"), ("e", "本館だけ（1升）")]
    W, H = 800, 560
    sheet = Image.new("RGB", (W * 3, (H + 44) * 2), (250, 250, 245))
    d = ImageDraw.Draw(sheet)
    for i, (k, label) in enumerate(names):
        im = Image.open(folder / f"layout-day-{k}.png").convert("RGB")
        cx, cy = (1300 if k == "c" else 1408), 832  # コの字は左へ寄せないと腕が切れる
        crop = im.crop((cx - 600, cy - 420, cx + 600, cy + 420)).resize((W, H), Image.LANCZOS)
        x, y = (i % 3) * W, (i // 3) * (H + 44)
        sheet.paste(crop, (x, y + 44))
        d.text((x + 10, y + 4), label, font=F, fill=(20, 20, 20))
    sheet.save(folder / "layout-sheet.png")


if __name__ == "__main__":
    out = Path(sys.argv[1])
    pose(out)
    layout(out)
