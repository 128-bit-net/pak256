"""前の絵と後の絵を、場面ごとに左右（前 | 後）に並べ、ラベルを焼き込む（#371）。MIT License。

使い方: python -X utf8 compose_ba.py <前の画像のフォルダ> <後の画像のフォルダ> <出力のフォルダ> <場面の名前>...
場面の名前は shoot_rest.py の tag（例 bridge_ew_head）。<tag>_warm.png・<tag>_snow.png（等倍、拡大 3）と
<tag>_warm_2x.png・<tag>_snow_2x.png（2 倍、拡大 0）を読み、気候ごとに 1 枚（<tag>_<warm|snow>.png）にする。
等倍は飛んだタイルの中心 (896, 575)、2 倍は (768, 512) のまわりの 760x440 を切り出す。2 倍が無い場面は等倍だけ。
"""
import os
import sys

from PIL import Image, ImageDraw, ImageFont

W, H, BAR = 760, 440, 30
CENTERS = {"": (896, 575), "_2x": (768, 512)}
LABELS = {"": "等倍（拡大 3）", "_2x": "2 倍（拡大 0）"}
CLIM = {"warm": "温暖", "snow": "雪"}
FONT = ImageFont.truetype(os.environ.get("LABEL_FONT", "meiryo.ttc"), 18)  # 日本語が出る書体（既定は Windows の Meiryo）


def panel(path, label):
    im = Image.open(path).convert("RGB")
    cx, cy = CENTERS[label[0]]
    top = max(60, cy - H // 2)
    crop = im.crop((cx - W // 2, top, cx + W // 2, top + H))
    out = Image.new("RGB", (W, H + BAR), (30, 30, 30))
    out.paste(crop, (0, BAR))
    ImageDraw.Draw(out).text((8, 4), label[1], fill=(255, 255, 255), font=FONT)
    return out


def compose(before, after, dst, tag, climate):
    rows = []
    for suffix in CENTERS:
        pb, pa = f"{before}/{tag}_{climate}{suffix}.png", f"{after}/{tag}_{climate}{suffix}.png"
        if not (os.path.exists(pb) and os.path.exists(pa)):
            continue
        head = f"{tag}・{CLIM[climate]}・{LABELS[suffix]}"
        rows.append((panel(pb, (suffix, f"前（#409 の前）  {head}")), panel(pa, (suffix, f"後（今の main）  {head}"))))
    if not rows:
        return
    sheet = Image.new("RGB", (W * 2 + 6, (H + BAR) * len(rows) + 6 * (len(rows) - 1)), (255, 255, 255))
    for r, (a, b) in enumerate(rows):
        sheet.paste(a, (0, r * (H + BAR + 6)))
        sheet.paste(b, (W + 6, r * (H + BAR + 6)))
    os.makedirs(dst, exist_ok=True)
    sheet.save(f"{dst}/{tag}_{climate}.png")
    print("compose", tag, climate)


if __name__ == "__main__":
    before, after, dst = sys.argv[1:4]
    for t in sys.argv[4:]:
        for c in CLIM:
            compose(before, after, dst, t, c)
