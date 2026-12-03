"""check.py が撮った画面（shot_*.png）から、記録に載せる所を切り抜く。MIT License。
使い方: python -X utf8 docs/records/2026-12-04_gauge-screens/crops.py work/360
等倍（拡大の番号 3）の画面は、飛んだタイルの中心 (896, 575) の周りを 640x360 で切り抜いて 2 倍にする。
2 倍（番号 0）の画面は、線路の通る所を 400x200 で切り抜いて 2 倍にする（元の 4 倍）。
"""
import os
import sys

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = sys.argv[1]
F = ImageFont.truetype("meiryo.ttc", 18)

ONE = {  # 名前: 見出し
    "S11_S13": "S11 曲がり・S12 分岐・S13 直角（赤 = 試しの標準軌、下 = AMI の狭軌）",
    "S14_slope": "S14 坂（試しの道の坂の絵は直線の流用）",
    "S15_tunnel": "S15 狭軌のトンネルの坑口に、試しの標準軌を重ねた",
    "S16_bridge": "S16 線路の橋の端に狭軌は重ならず、狭軌は橋の下の地面に敷かれた",
    "S30_S35_narrow_tram": "S32・S33 試しの路面軌道の扱いの狭軌（青の線）を、AMI の線路に重ねた（画面の中の所）",
    "run_line": "走らせる線: 普通の線路と試しの標準軌のつなぎ目、重ねた区間の信号",
}
TWO = {
    "S01_ami_tram_narrow_2x": "S01 AMI の路面軌道（上）と AMI の狭軌（下）。路面軌道の敷石が狭軌を隠す（4 倍）",
    "S03_ami_tram_maglev_2x": "S03 AMI の路面軌道とリニア。路面軌道のレールがリニアの手前の壁に隠れる（4 倍）",
}


def label(im, text):
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, im.width, 30], fill=(255, 255, 255))
    d.text((8, 4), text, font=F, fill=(0, 0, 0))
    return im


for name, title in ONE.items():
    p = os.path.join(SRC, f"shot_{name}.png")
    if not os.path.exists(p):
        print("無い", p)
        continue
    im = Image.open(p).convert("RGB").crop((896 - 320, 575 - 220, 896 + 320, 575 + 140)).resize((1280, 720), Image.NEAREST)
    label(im, title).save(os.path.join(HERE, f"{name}.png"))
for name, title in TWO.items():
    p = os.path.join(SRC, f"shot_{name}.png")
    im = Image.open(p).convert("RGB").crop((300, 480, 700, 680)).resize((800, 400), Image.NEAREST)
    label(im, title).save(os.path.join(HERE, f"{name}.png"))
print("ok")
