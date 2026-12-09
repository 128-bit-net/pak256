"""shoot_nodrop.py の drop（今の main）と keep（追加画像を外さない）を、場面ごとに左右に並べてラベルを焼き込む（#421）。MIT License。

使い方: python -X utf8 compare_nodrop.py <撮った画像のフォルダ> <出力のフォルダ>
等倍は (896, 575)、2 倍（x+1, y+1 へ飛んだ物）は (768, 512) のまわりの 640x400 を切り出す。
"""
import os
import sys

from PIL import Image, ImageDraw, ImageFont

src, dst = sys.argv[1], sys.argv[2]
W, H, BAR = 640, 400, 30
FONT = ImageFont.truetype("C:/Windows/Fonts/meiryo.ttc", 18)
SCENES = ("opp_tee", "adj_cross", "tee_n", "tee_s", "tee_e", "tee_w", "cross", "elev_cross", "elev_tee", "elev_adj_cross")
os.makedirs(dst, exist_ok=True)


def panel(path, label, center):
    im = Image.open(path).convert("RGB")
    cx, cy = center
    top = max(60, cy - H // 2)
    out = Image.new("RGB", (W, H + BAR), (30, 30, 30))
    out.paste(im.crop((cx - W // 2, top, cx + W // 2, top + H)), (0, BAR))
    ImageDraw.Draw(out).text((8, 4), label, fill=(255, 255, 255), font=FONT)
    return out


for tag in SCENES:
    for suffix, center, name in (("", (896, 575), "等倍"), ("_2x", (768, 512), "2 倍")):
        a, b = f"{src}/{tag}_drop{suffix}.png", f"{src}/{tag}_keep{suffix}.png"
        if not (os.path.exists(a) and os.path.exists(b)):
            continue
        sheet = Image.new("RGB", (W * 2 + 6, H + BAR), (255, 255, 255))
        sheet.paste(panel(a, f"{tag} {name}・追加画像を外す（今の main）", center), (0, 0))
        sheet.paste(panel(b, f"{tag} {name}・追加画像を外さない", center), (W + 6, 0))
        sheet.save(f"{dst}/{tag}{suffix}.png")
        print("compare", tag + suffix)
