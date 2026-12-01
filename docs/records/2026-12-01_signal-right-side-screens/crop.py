"""#221: shoot.py の出力から、直す前後の比較の画像と、仕様のページの信号の画面を作る。MIT License。

リポジトリの直下で:
    python -X utf8 docs/records/2026-12-01_signal-right-side-screens/crop.py <直す前の出力> <直した後の出力>
直す前の出力は、直す前の pak を shoot.py の --pak で撮った物。出力は、このフォルダ（比較の画像）と site/public/spec/signal-screen.png。
"""
import os
import sys

from PIL import Image, ImageDraw, ImageFont

before, after = sys.argv[1], sys.argv[2]
HERE = os.path.dirname(os.path.abspath(__file__))
DIRS = [("s", "s（南へ進む）"), ("w", "w（西へ進む）"), ("n", "n（北へ進む）"), ("e", "e（東へ進む）")]
BOX = (100, 40, 380, 280)  # 撮った 480x320 から切り出す範囲
W, H = BOX[2] - BOX[0], BOX[3] - BOX[1]
font = ImageFont.truetype("C:/Windows/Fonts/meiryo.ttc", 16)
INK, RED, BG = (30, 30, 30), (160, 30, 30), (250, 250, 248)


def sheet(name, drive_left, kinds, title):
    """行 = signals_on_left × 直す前後 × kinds、列 = 4 つの向き。"""
    rows = [(src, s, k, w, f"{label}、signals_on_left={s}、{wl}{kl}") for s in (0, 1)
            for src, label in ((before, "直す前"), (after, "直した後")) for k, w, wl, kl in kinds]
    im = Image.new("RGB", (4 * (W + 4), 52 + len(rows) * (H + 26)), BG)
    d = ImageDraw.Draw(im)
    d.text((8, 4), f"{title}、drive_left={drive_left}（flat_512_left_v64、温帯。信号は s (90,70)・w (66,60)・n (100,66)・e (70,70)、両方向は x+60）",
           font=font, fill=INK)
    for c, (_, label) in enumerate(DIRS):
        d.text((c * (W + 4) + W // 2, 28), label, font=font, fill=INK, anchor="ma")
    for r, (src, s, k, w, label) in enumerate(rows):
        y = 52 + r * (H + 26)
        d.text((8, y + 2), label, font=font, fill=RED)
        for c, (key, _) in enumerate(DIRS):
            im.paste(Image.open(f"{src}/d{drive_left}-s{s}_{w}_{k}_{key}.png").convert("RGB").crop(BOX), (c * (W + 4), y + 26))
    im.quantize(256).save(os.path.join(HERE, name), optimize=True)


for dl in (0, 1):
    sheet(f"dl{dl}_train.png", dl, (("train", "1w", "片方向", ""), ("train", "2w", "両方向", "")), "列車あり")
    sheet(f"dl{dl}_empty.png", dl, (("empty", "1w", "片方向", ""), ("empty", "2w", "両方向", "")), "列車なし")

# 仕様のページの画面: 右側通行の地図（drive_left=0、signals_on_left=0）。列車がいないとき、手前の側の信号の脇、奥の側の信号の脇（2 倍の最近傍）
pair = Image.new("RGB", (1240, 440), BG)
d = ImageDraw.Draw(pair)
big = ImageFont.truetype("C:/Windows/Fonts/meiryo.ttc", 18)
for i, (name, area, label) in enumerate((("d0-s0_1w_empty_n", (200, 60, 400, 260), "列車が脇にいないとき"),
                                         ("d0-s0_1w_train_n", (200, 60, 400, 260), "手前の側の信号（n）の脇"),
                                         ("d0-s0_1w_train_s", (60, 60, 260, 260), "奥の側の信号（s）の脇"))):
    art = Image.open(f"{after}/{name}.png").convert("RGB").crop(area).resize((400, 400), Image.NEAREST)
    pair.paste(art, (i * 420, 40))
    d.text((i * 420 + 200, 8), label, font=big, fill=INK, anchor="ma")
pair.quantize(256).save("site/public/spec/signal-screen.png", optimize=True)
