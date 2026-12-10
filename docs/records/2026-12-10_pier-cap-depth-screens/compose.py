"""#435: 橋脚の頭の梁の前後の見本を組む。MIT License。

使い方: python -X utf8 compose.py <前の画面> <後の画面> <出力>（画面は shoot.py の出力のフォルダ）。
道路のパネルは左から 前（6eb3b34、梁 1.3m）・後（梁 1.2m）・差（赤）。線路は前後で同じ絵なので、温暖と雪を並べる。
"""
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

A, B, out = sys.argv[1], sys.argv[2], sys.argv[3]
SCENES = (("only_ew", "柱だけ・東西"), ("only_ns", "柱だけ・南北"), ("elev_end", "高架の手前の端"),
          ("elev_ew", "高架・東西の途中"), ("elev_ns", "高架・南北の途中"))
# 道路だけの場面（shoot_other.py）。画像は 2 倍だけ
OTHER = tuple((f"{t}_{n}", f"{tj}・{nj}") for t, tj in (("only", "柱だけ"), ("elev", "高架を重ねる"))
              for n, nj in (("diag", "斜め"), ("curve", "曲がり"), ("deadend", "行き止まり"), ("slope1", "1 段の坂"),
                            ("slope2", "2 段の坂")))
CLIMATES = (("warm", "温暖"), ("snow", "雪"))
ZOOMS = (("1x", "", "等倍"), ("2x", "_2x", "2倍"))


def label(img, text):
    d = ImageDraw.Draw(img)
    font = ImageFont.truetype("C:/Windows/Fonts/meiryo.ttc", 20 if img.width > 600 else 15)
    d.rectangle([0, 0, d.textlength(text, font=font) + 12, 30], fill=(0, 0, 0))
    d.text((6, 1), text, font=font, fill=(255, 255, 255))
    return img


def crop(path, zoom):
    img = Image.open(path).convert("RGB")
    if zoom == "2x":  # 飛び先の 1 升南東へ飛ぶので、目的の升の中心は (768, 512)
        return img.crop((384, 220, 1152, 700))
    return img.crop((640, 330, 1152, 650))


def diffmark(a, b):
    m = (np.array(a) != np.array(b)).any(axis=2)
    base = (np.array(a) * 0.4).astype(np.uint8)
    base[m] = (255, 40, 40)
    return Image.fromarray(base), int(m.sum())


def stack(rows):
    img = Image.new("RGB", (max(r.width for r in rows), sum(r.height + 4 for r in rows)), (255, 255, 255))
    y = 0
    for r in rows:
        img.paste(r, (0, y))
        y += r.height + 4
    return img


def hcat(ps):
    img = Image.new("RGB", (sum(p.width + 4 for p in ps), ps[0].height), (255, 255, 255))
    x = 0
    for p in ps:
        img.paste(p, (x, 0))
        x += p.width + 4
    return img


for scene, jp in SCENES + OTHER:
    for zoom, suf, zjp in (ZOOMS[1:] if (scene, jp) in OTHER else ZOOMS):
        rows = []
        for clim, cjp in CLIMATES:
            a = crop(f"{A}/road_{scene}_{clim}{suf}.png", zoom)
            b = crop(f"{B}/road_{scene}_{clim}{suf}.png", zoom)
            d, n = diffmark(a, b)
            print("road", scene, clim, zoom, "diff_px", n)
            rows.append(hcat([label(a, f"前 梁1.3m（6eb3b34） {jp}・{cjp}・{zjp}"), label(b, f"後 梁1.2m {jp}・{cjp}・{zjp}"),
                              label(d, f"差（赤）{n}px")]))
        stack(rows).save(f"{out}/road_{scene}_{zoom}.png")
for zoom, suf, zjp in ZOOMS:
    rows = []
    for scene, jp in SCENES:
        rows.append(hcat([label(crop(f"{A}/rail_{scene}_{c}{suf}.png", zoom), f"線路 梁1.2m（前後で同じ） {jp}・{cj}・{zjp}")
                          for c, cj in CLIMATES]))
    stack(rows).save(f"{out}/rail_{zoom}.png")
