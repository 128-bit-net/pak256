"""#1444 の撮った画面に番号と日本語の説明を焼き込む。出力の名前は 2- で始まる。

使い方: python -X utf8 annotate.py <scene.py の出力のフォルダ>
位置は、撮った画面(2560x1440)の画素。scene.py の見る位置を変えたら直す。
"""
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

FONT = "C:/Windows/Fonts/meiryob.ttc"
# 道具の列と下の帯を除く
TOP, BOTTOM = 48, 1396
LABELS = {
    1: "ターミナルの建物（今は線路の駅舎）",
    2: "待合と搭乗橋（大型の駐機場と建物が離れている）",
    3: "単独の管制塔（塔は小型の駐機場の絵に付くだけ）",
    4: "駐機場の照明塔（夜は機体が見えにくい）",
    5: "作業車（給油車・荷台車・電源車）",
    6: "貨物の上屋",
    7: "燃料タンク",
    8: "消防車庫",
    9: "空港のフェンス",
    10: "駐車場（今は駅前広場の舗装）",
    11: "吹き流し（今はヘリポートの乗り場だけ）",
}
IMAGES = {
    "small-day-all": ("小さい空港（夏の昼）の足りない物", [
        (1, 1560, 560), (4, 1420, 700), (5, 1780, 900), (6, 2080, 780), (7, 2250, 860),
        (8, 1000, 880), (9, 1000, 420), (10, 1850, 700), (11, 430, 600)]),
    "big-day-all": ("大きい空港（夏の昼）の足りない物", [
        (1, 1500, 520), (2, 1020, 530), (3, 300, 330), (4, 1420, 900), (5, 1900, 1140),
        (6, 2230, 1010), (7, 300, 900), (8, 620, 1160), (9, 700, 250), (10, 2050, 720)]),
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
