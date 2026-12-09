"""船と高架のモノレールの走行の画面（shoot_mono.py の ship_run_1・mono_run_1）を、半分の大きさにして左右に並べ、ラベルを焼き込む（#421）。MIT License。

使い方: python -X utf8 compose_run.py <撮った画像のフォルダ> <出力の PNG>
"""
import sys

from PIL import Image, ImageDraw, ImageFont

src, dst = sys.argv[1], sys.argv[2]
FONT = ImageFont.truetype("C:/Windows/Fonts/meiryo.ttc", 18)
sheet = Image.new("RGB", (1606, 30 + 420), (255, 255, 255))
for i, (name, label) in enumerate((("ship_run_1", "運河を走る船（等倍・温暖）"), ("mono_run_1", "高架のモノレールの走行（等倍・温暖）"))):
    im = Image.open(f"{src}/{name}.png").convert("RGB").crop((0, 60, 1600, 880)).resize((800, 410))
    p = Image.new("RGB", (800, 440), (30, 30, 30))
    p.paste(im, (0, 30))
    ImageDraw.Draw(p).text((8, 4), label, fill=(255, 255, 255), font=FONT)
    sheet.paste(p, (i * 806, 0))
sheet.save(dst)
