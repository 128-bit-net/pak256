"""撮った画面に番号と日本語の説明を焼き込む。出力の名前は 2- で始まる。

使い方: python -X utf8 annotate.py <scene.py の出力のフォルダ>
位置は、撮った画面(2560x1440)の画素。scene.py の見る位置を変えたら直す。
"""
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

FONT = "C:/Windows/Fonts/meiryob.ttc"
# 道具の列と下の帯を除く
TOP, BOTTOM = 48, 1418
LABELS = {
    1: "荷さばき場の舗装（今は芝）",
    2: "護岸（今は芝の坂がそのまま水に入る）",
    3: "コンテナ・タンク・野積みの置き場",
    4: "荷役のクレーン",
    5: "旅客ターミナル・待合所（今は線路の駅舎）",
    6: "灯台",
    7: "大桟橋の上の上屋と搭乗橋",
    8: "防波堤と灯標",
    9: "水の上の飾り（浮標・小舟・海鳥）",
    10: "漁港の一式（漁船・網・魚市場）",
}
IMAGES = {
    "big-day-all": ("大きな港町（夏の昼）の足りない物", [
        (1, 1420, 640), (1, 960, 392), (2, 270, 250), (2, 1243, 757),
        (3, 1215, 690), (4, 760, 480), (5, 1750, 930), (6, 1415, 852),
        (7, 1560, 1195), (8, 1050, 1150), (9, 520, 800)]),
    "small-day-all": ("小さな港町（夏の昼）の足りない物", [
        (1, 1110, 420), (2, 520, 390), (5, 1250, 470), (6, 1900, 1010),
        (7, 1450, 1035), (9, 600, 950), (10, 900, 575)]),
}


def draw(src: Path, dst: Path, title: str, marks: list) -> None:
    body = Image.open(src).convert("RGB").crop((0, TOP, 2560, BOTTOM))
    nums = sorted({n for n, _, _ in marks})
    rows = (len(nums) + 1) // 2
    head, foot = 90, 30 + rows * 64
    out = Image.new("RGB", (2560, head + body.height + foot), (250, 250, 245))
    out.paste(body, (0, head))
    d = ImageDraw.Draw(out)
    big, mid, num = (ImageFont.truetype(FONT, s) for s in (48, 38, 36))
    d.text((30, 14), title, font=big, fill=(20, 20, 20))

    def circle(n, x, y):
        d.ellipse((x - 36, y - 36, x + 36, y + 36), fill=(255, 255, 255))
        d.ellipse((x - 31, y - 31, x + 31, y + 31), fill=(205, 30, 30))
        d.text((x, y), str(n), font=num, fill=(255, 255, 255), anchor="mm")

    for n, x, y in marks:
        circle(n, x, y - TOP + head)
    for i, n in enumerate(nums):
        x = 70 + (i // rows) * 1260
        y = head + body.height + 48 + (i % rows) * 64
        circle(n, x, y)
        d.text((x + 56, y), LABELS[n], font=mid, fill=(20, 20, 20), anchor="lm")
    out.save(dst)
    print(dst)


if __name__ == "__main__":
    folder = Path(sys.argv[1])
    for name, (title, marks) in IMAGES.items():
        draw(folder / f"{name}.png", folder / f"2-{name}.png", title, marks)
