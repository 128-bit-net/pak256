"""scene.py の画面に番号と凡例を焼き込み、寄りを切り抜く。MIT License。

リポジトリの直下で流す。撮った画面は work/1291/shots から読む。

    python -X utf8 docs/records/2026-12-26_station-front-survey-screens/annotate.py <出力のフォルダ>
"""
import os
import sys

from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, "tools")
from game import jump_center  # noqa: E402

SHOTS, OUT = "work/1291/shots", sys.argv[1]
os.makedirs(OUT, exist_ok=True)
F = "C:/Windows/Fonts/meiryob.ttc"
font = lambda n: ImageFont.truetype(F, n)
LEGEND = {
    1: "駅前の広場の舗装（無地・模様入り）",
    2: "駅舎とホーム・広場をつなぐ通路",
    3: "屋根つきの通路",
    4: "自転車置き場（空・自転車入り）",
    5: "車寄せ・タクシー乗り場（空・車あり）",
    6: "花壇・植え込み・ベンチ",
    7: "広場の中心（時計・像）",
    8: "駅前の店が入る駅舎",
    9: "線路ぎわの柵・駐車場（空・車あり）",
    10: "ホームの屋根の変化（屋根なしの端・待合室）",
    11: "広場の街灯",
}
MARKS = {   # (番号, タイル x, y)。番号は LEGEND と同じ
    "small": ((5, 3), [(1, 3.2, 3.2), (2, 2.6, 2), (3, 6, 2), (4, 1.6, 3), (5, 4, 4), (6, 6.8, 4), (7, 5, 3.4), (9, 10, -0.6), (10, 7, 0.9), (11, 2.4, 4.4)]),
    "big": ((5, 5), [(1, 2, 6), (2, 2.4, 4), (3, 6.6, 4), (4, 0.4, 5), (5, 7.6, 6), (6, 4.5, 8), (7, 4.6, 5.8), (8, 8.4, 4), (9, 10.4, 3.2), (10, 8, 1), (11, 9.4, 5.4)]),
}


def screen(center, x, y):
    cx, cy = jump_center(3, "2560x1440")
    dx, dy = x - center[0], y - center[1]
    return round(cx + (dx - dy) * 128), round(cy + (dx + dy) * 64)


def title(im, text):
    d = ImageDraw.Draw(im)
    f = font(34)
    w = d.textlength(text, font=f)
    d.rectangle((0, 0, w + 28, 52), fill=(20, 24, 32))
    d.text((14, 4), text, font=f, fill=(255, 255, 255))
    return im


def numbered(scene, label):
    im = Image.open(f"{SHOTS}/{scene}-day-all.png").convert("RGB")
    center, marks = MARKS[scene]
    d = ImageDraw.Draw(im)
    for n, x, y in marks:
        px, py = screen(center, x, y)
        d.ellipse((px - 32, py - 32, px + 32, py + 32), fill=(214, 40, 40), outline=(255, 255, 255), width=5)
        d.text((px, py - 2), str(n), font=font(36), fill=(255, 255, 255), anchor="mm")
    keys = [n for n, _, _ in marks]
    rows = (len(keys) + 1) // 2
    out = Image.new("RGB", (im.width, im.height + rows * 56 + 40), (20, 24, 32))
    out.paste(im, (0, 0))
    d = ImageDraw.Draw(out)
    for i, n in enumerate(sorted(keys)):
        px, py = 60 + (i // rows) * 1200, im.height + 20 + (i % rows) * 56
        d.text((px, py), f"{n}  {LEGEND[n]}", font=font(36), fill=(255, 255, 255))
    title(out, f"{label}（今ある物だけ。赤い番号が足りない所）").save(f"{OUT}/2-{scene}-numbered.png")


def crop(name, scene, tile, out, label, size=(1600, 900)):
    im = Image.open(f"{SHOTS}/{name}.png").convert("RGB")
    px, py = screen(MARKS[scene][0], *tile)
    w, h = size
    left = min(max(px - w // 2, 0), im.width - w)
    top = min(max(py - h // 2, 48), im.height - 100 - h)
    title(im.crop((left, top, left + w, top + h)), label).save(f"{OUT}/{out}.png")


numbered("small", "小さな町の駅")
numbered("big", "大きな街の駅")
for mode, ja in (("day", "昼"), ("night", "夜"), ("snow-day", "雪")):
    for scene, jn, tile in (("small", "小さな町の駅", (5, 2)), ("big", "大きな街の駅", (4.5, 5))):
        crop(f"{scene}-{mode}-all", scene, tile, f"2-{scene}-{mode.split('-')[0]}-near", f"{jn} 寄り（{ja}・今ある物だけ）")
for scene, jn, tile in (("small", "小さな町の駅", (5, 2)), ("big", "大きな街の駅", (4.5, 5))):
    crop(f"{scene}-day-paved-all", scene, tile, f"2-{scene}-paved-near", f"{jn} 舗装があるとこう見える（駐機場の舗装で代用）")
for scene, ja in (("small", "小さな町の駅"), ("big", "大きな街の駅")):
    for mode, jm in (("night", "夜"), ("snow-day", "雪"), ("day", "昼")):
        im = Image.open(f"{SHOTS}/{scene}-{mode}-all.png").convert("RGB")
        title(im, f"{ja} 全体（{jm}・今ある物だけ）").save(f"{OUT}/2-{scene}-{mode.split('-')[0]}-all.png")
