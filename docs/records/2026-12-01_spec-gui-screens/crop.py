"""#211: shoot.py の画面から、サイトに載せる画像を切り出して並べる。MIT License。

リポジトリの直下で（Pillow が要る）:
    python -X utf8 docs/records/2026-12-01_spec-gui-screens/crop.py <shoot.py の出力>
出力は site/public/spec/gui-screen-*.png。
"""
import os
import sys

from PIL import Image, ImageDraw, ImageFont

SRC = os.path.abspath(sys.argv[1])
OUT = os.path.join("site", "public", "spec")
FONT = ImageFont.truetype("C:/Windows/Fonts/meiryo.ttc", 18)
GAP = 6
WHITE = (255, 255, 255)


def load(name, box):
    return Image.open(os.path.join(SRC, name + ".png")).convert("RGB").crop(box)


def labelled(im, label):
    """画像の上に見出しの帯を足す（絵を隠さない）。"""
    out = Image.new("RGB", (im.width, im.height + 28), (0, 0, 0))
    out.paste(im, (0, 28))
    ImageDraw.Draw(out).text((7, 2), label, font=FONT, fill=WHITE)
    return out


def zoom(im, k=4):
    return im.resize((im.width * k, im.height * k), Image.NEAREST)


def row(cells, name=None):
    w = sum(c.width for c in cells) + GAP * (len(cells) - 1)
    out = Image.new("RGB", (w, max(c.height for c in cells)), WHITE)
    x = 0
    for c in cells:
        out.paste(c, (x, 0))
        x += c.width + GAP
    if name:
        out.save(os.path.join(OUT, name), optimize=True)
    return out


def column(rows, name):
    out = Image.new("RGB", (max(r.width for r in rows), sum(r.height for r in rows) + GAP * (len(rows) - 1)), WHITE)
    y = 0
    for r in rows:
        out.paste(r, (0, y))
        y += r.height + GAP
    out.save(os.path.join(OUT, name), optimize=True)


# ツールバーと線路のサブメニュー（上の帯と窓を切る）
column([labelled(load("toolbar", (0, 0, 1104, 48)), "上のツールバー（左の部分）"),
        labelled(load("menu_rail", (0, 58, 1104, 224)), "線路のツールバー（下の段の青灰色の四角が、pak256 の信号と駅の 192px のアイコン）")],
       "gui-screen-toolbar.png")

# カーソル。飛んだタイルの中心は (896, 575)
BOX = (746, 450, 1046, 670)
row([labelled(load(n, BOX), t) for n, t in
     (("cursor_inquiry", "GeneralTools（0 番）"), ("cursor_builder", "Builder と道路の cursor="),
      ("cursor_marked", "Marked"), ("cursor_signal", "信号の cursor="))], "gui-screen-cursor.png")

# 建てた直後と、建物を隠した所
row([labelled(load("construction", (100, 58, 1450, 870)), "建てた直後（0 番）"),
     labelled(load("hide_city", (100, 58, 1450, 870)), "街の建物を隠した所（7〜9 番）")], "gui-screen-construction.png")

# 歩道の地面（夏と雪の気候、同じ形の道）
row([labelled(load("sidewalk", (0, 110, 560, 700)), "夏（番号 + 0）"),
     labelled(load("sidewalk_snow", (0, 110, 560, 700)), "雪の気候（番号 + 1）")], "gui-screen-sidewalk.png")

labelled(load("tunnel", (420, 370, 1420, 860)), "地下の表示（高さ 0）").save(os.path.join(OUT, "gui-screen-tunnel.png"), optimize=True)
labelled(load("arrow", (0, 110, 700, 700)), "show connected directions").save(os.path.join(OUT, "gui-screen-arrow.png"), optimize=True)

# 記号。小さい物は最近傍で拡大する
top = row([labelled(load("halt_list", (0, 140, 465, 300)), "駅の一覧（駅の種類・旅客・郵便・貨物）"),
           labelled(load("language", (0, 58, 202, 130)), "言語（Flags）"),
           labelled(load("color", (0, 58, 352, 130)), "プレイヤーの色（ColorOptions）")])
mid = row([labelled(load("msgoptions", (320, 200, 554, 330)), "MessageOptions"),
           labelled(load("message", (0, 58, 163, 192)), "Message"),
           labelled(zoom(load("depot", (880, 80, 936, 104))), "Electricity（4 倍。欄に一部隠れる）")]
          + [labelled(zoom(load("season_" + s, (0, 880, 40, 898))), f"{t}（4 倍）")
             for s, t in (("summer", "夏"), ("autumn", "秋"), ("winter", "冬"), ("spring", "春"))])
column([top, mid], "gui-screen-symbols.png")

row([labelled(load("loading", (608, 33, 992, 417)), "BigLogo"),
     labelled(load("title", (818, 292, 946, 420)), "Logo")], "gui-screen-biglogo.png")
print("OK")
