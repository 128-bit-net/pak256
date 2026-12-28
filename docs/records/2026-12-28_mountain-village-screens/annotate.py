"""scene.py の全体の画面に番号と凡例を焼き込む。MIT License。

リポジトリの直下で流す。撮った画面は work/1465/shots から読む。

    python -X utf8 docs/records/2026-12-28_mountain-village-screens/annotate.py <出力のフォルダ>
"""
import os
import sys

from PIL import Image, ImageDraw, ImageFont

SHOTS, OUT = "work/1465/shots", sys.argv[1]
FONT = "C:/Windows/Fonts/meiryob.ttc"
ITEMS = (  # (名前, 画面の x, y)
    ("畑（うね・作物）", 560, 900),
    ("茂み・下草", 1560, 470),
    ("岩・露岩", 1700, 270),
    ("農家と納屋（古い家）", 1230, 880),
    ("小さい無人駅の待合", 1000, 660),
    ("柵・低い石積み", 640, 850),
    ("丈の高い草・野の花・はげ地", 1250, 620),
    ("河原（砂利・水辺の草）", 2030, 1310),
    ("細い山道・踏み跡", 1180, 300),
    ("丸太・薪の山", 1560, 1060),
    ("街の外の一軒家・小屋", 2200, 870),
    ("木の電柱と電線", 1290, 1080),
    ("板敷きの簡素な踏切", 640, 510),
)


def main():
    os.makedirs(OUT, exist_ok=True)
    font = lambda n: ImageFont.truetype(FONT, n)
    im = Image.open(f"{SHOTS}/all.png").convert("RGB")
    d = ImageDraw.Draw(im)
    for i, (_, x, y) in enumerate(ITEMS, 1):
        d.ellipse((x - 30, y - 30, x + 30, y + 30), fill=(214, 40, 40), outline=(255, 255, 255), width=5)
        d.text((x, y - 2), str(i), font=font(32), fill=(255, 255, 255), anchor="mm")
    legend = Image.new("RGB", (im.width, 220), (20, 24, 32))
    d = ImageDraw.Draw(legend)
    for i, (name, _, _) in enumerate(ITEMS):
        d.text((20 + (i // 5) * 850, 12 + (i % 5) * 40), f"{i + 1}. {name}", font=font(28), fill=(255, 255, 255))
    out = Image.new("RGB", (im.width, im.height + legend.height))
    out.paste(im, (0, 0))
    out.paste(legend, (0, im.height))
    out.resize((out.width * 3 // 4, out.height * 3 // 4)).save(f"{OUT}/missing-all.jpg", quality=88)
    Image.open(f"{SHOTS}/near.png").convert("RGB").save(f"{OUT}/village-near.jpg", quality=88)


if __name__ == "__main__":
    main()
