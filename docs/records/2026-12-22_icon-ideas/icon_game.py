"""アイコンの案（#912）の共通の部品: 描く下地・地の色・128px の元・本体と同じ縮め方・印。MIT License。Pillow と numpy で動く。

描く下地は 768px 四方（画面の 48px の 16 倍 = 元の絵の 128px の 6 倍）。座標は画面の 48px で書く。
"""
import os
import sys

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
for p in ("tools", os.path.join("objects", "gui"), os.path.join("objects", "ground", "temperate")):
    sys.path.insert(0, os.path.join(ROOT, p))
import specialcolors  # noqa: E402

WORK = os.path.join(ROOT, "build", "icon-ideas")   # 途中の絵（git に入れない）
U = 16              # 下地の 1px（48px の座標）の画素
BIG = 48 * U
MASTER = 128        # objects/gui/menu_*.png のセル

# (名前, 種類, objects/gui/gui_icons.py の種類と番号, 絵に焼き込む字)
ICONS = [
    ("query", "general", ("general", 0), "問い合わせ"),
    ("remove", "remove", ("general", 1), "撤去"),
    ("raise", "general", ("general", 2), "土地を上げる"),
    ("tree", "general", ("general", 11), "木を植える"),
    ("pause", "simple", ("simple", 0), "一時停止"),
    ("under", "simple", ("simple", 15), "地下表示"),
    ("map", "dialog", ("dialog", 2), "地図"),
    ("money", "dialog", ("dialog", 5), "財務"),
    ("halt", "dialog", ("dialog", 14), "停留所の一覧"),
    ("gear", "dialog", ("dialog", 27), "設定"),
    ("rail", "bar", ("bar", 1), "線路"),
    ("road", "bar", ("bar", 4), "道路"),
    ("tram", "bar", ("bar", 3), "路面電車"),
    ("plane", "bar", ("bar", 52), "飛行機"),
    ("slope", "bar", ("bar", 10), "坂 S"),
    ("railx", "remove", ("bar", 46), "線路の撤去"),
]


def grad(c0, c1, size=BIG):
    """左上から右下へのグラデーション（道のアイコン tools/way_icons.py の地と同じ向き）。"""
    t = np.add.outer(np.arange(size), np.arange(size)) / (2 * (size - 1))
    a = np.array(c0)[None, None] * (1 - t[..., None]) + np.array(c1)[None, None] * t[..., None]
    return Image.fromarray(a.round().astype(np.uint8), "RGB").convert("RGBA")


def alpha_mix(im, alpha):
    im = im.copy()
    im.putalpha(alpha)
    return im


def drop_shadow(pic, dx=1.0, dy=1.2, blur=0.7, strength=0.45):
    """絵の右下に落とす、やわらかい影（光は左上）。"""
    a = pic.getchannel("A").filter(ImageFilter.GaussianBlur(blur * U))
    a = ImageChops.offset(a, int(dx * U), int(dy * U)).point(lambda v: int(v * strength))
    ImageDraw.Draw(a).rectangle((0, 0, int(dx * U), BIG), fill=0)
    ImageDraw.Draw(a).rectangle((0, 0, BIG, int(dy * U)), fill=0)
    return alpha_mix(Image.new("RGBA", pic.size, (8, 10, 16, 255)), a)


def outline(pic, width, color=(18, 20, 26)):
    """絵の外側の、濃い縁取り（48px の座標の太さ）。"""
    n = max(3, int(width * U * 2) | 1)
    small = pic.getchannel("A").resize((BIG // 4, BIG // 4), Image.BOX)
    a = small.filter(ImageFilter.MaxFilter(max(3, (n // 4) | 1))).resize((BIG, BIG), Image.BICUBIC)
    return alpha_mix(Image.new("RGBA", pic.size, (*color, 255)), a)


def master(big, size=MASTER):
    """768px の下地を 128px の元にする（面積の平均 → 半透明を切る → 特別な色を避ける）。"""
    im = big.convert("RGBa").resize((size, size), Image.BOX).convert("RGBA")
    px = im.load()
    for y in range(size):
        for x in range(size):
            r, g, b, a = px[x, y]
            px[x, y] = (*specialcolors.safe((r, g, b)), 255) if a >= 128 else (0, 0, 0, 0)
    return im


def game_shrink(im, num=3, den=8):
    """本体の縮め方（rezoom_img）と同じ計算で縮める。

    本体は色を 1 色 5 ビット（0〜31）で持ち、縮めた 1 画素を den × den 個の点に分けて、点の当たる元の画素（番号 = (画素 × den + 点) ÷ num の切り捨て）の
    色を平均し、小数を切り捨てる。透明な点は数えない（全部が透明なら透明）。3/8 では、面積の平均とほぼ同じになる。
    """
    a = np.asarray(im.convert("RGBA")).astype(np.int64)
    w = im.width * num // den
    idx = (np.arange(w)[:, None] * den + np.arange(den)[None]) // num
    rgb, ok = a[..., :3] >> 3, a[..., 3] > 0
    total = np.zeros((w, w, 3), np.int64)
    count = np.zeros((w, w), np.int64)
    for i in range(den):
        for j in range(den):
            pick = np.ix_(idx[:, i], idx[:, j])
            total += rgb[pick] * ok[pick][..., None]
            count += ok[pick]
    out = np.zeros((w, w, 4), np.uint8)
    out[..., :3] = (total // np.maximum(count, 1)[..., None]) << 3
    out[..., 3] = (count > 0) * 255
    return Image.fromarray(out, "RGBA")


def five_bits(im):
    """等倍で出る絵（道のアイコン・カーソル）の、本体での色（1 色 5 ビット）。"""
    a = np.asarray(im.convert("RGBA")).copy()
    a[..., :3] &= 0xF8
    return Image.fromarray(a, "RGBA")


LETTER = {"S": [".####.", "##..##", "##....", ".####.", "....##", "##..##", ".####."]}


def dots(rows, x0, y0, k=2, color=(255, 255, 255), ink=(12, 12, 12)):
    """道のアイコンの数字と同じ、縁取りつきのドットの字（1 点 = 画面の k px。縁取り 1px）。"""
    im = Image.new("RGBA", (BIG, BIG), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    for grow, col in ((1, ink), (0, color)):
        for y, row in enumerate(rows):
            for x, c in enumerate(row):
                if c == "#":
                    d.rectangle(((x0 + x * k - grow) * U, (y0 + y * k - grow) * U, (x0 + (x + 1) * k + grow) * U - 1, (y0 + (y + 1) * k + grow) * U - 1), fill=col)
    return im


def lift(pic, k):
    """絵の色を k 倍に明るくする（透明の度合いは変えない）。"""
    if k == 1:
        return pic
    r, g, b, a = pic.split()
    r, g, b = (v.point(lambda c: min(255, int(c * k))) for v in (r, g, b))
    return Image.merge("RGBA", (r, g, b, a))
