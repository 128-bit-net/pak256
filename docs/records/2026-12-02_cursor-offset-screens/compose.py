"""#236: shoot.py の前後の画面から、記録と PR に載せる画像を並べる。MIT License。

リポジトリの直下で（Pillow が要る）:
    python -X utf8 docs/records/2026-12-02_cursor-offset-screens/compose.py <直す前の出力> <直した後の出力>
"""
import os
import sys

from PIL import Image, ImageDraw, ImageFont

BEFORE, AFTER = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
OUT = os.path.dirname(os.path.abspath(__file__))
FONT = ImageFont.truetype("C:/Windows/Fonts/meiryo.ttc", 16)
BOX = (746, 450, 1046, 670)  # 飛んだタイルの中心は (896, 575)
GAP = 6
SCALE = 1


def cell(src, name, label):
    im = Image.open(os.path.join(src, name + ".png")).convert("RGB").crop(BOX)
    out = Image.new("RGB", (im.width, im.height + 26), (0, 0, 0))
    out.paste(im, (0, 26))
    ImageDraw.Draw(out).text((7, 1), label, font=FONT, fill=(255, 255, 255))
    return out


def grid(rows, name):
    w = sum(c.width for c in rows[0]) + GAP * (len(rows[0]) - 1)
    h = sum(r[0].height for r in rows) + GAP * (len(rows) - 1)
    out = Image.new("RGB", (w, h), (255, 255, 255))
    y = 0
    for r in rows:
        x = 0
        for c in r:
            out.paste(c, (x, y))
            x += c.width + GAP
        y += r[0].height + GAP
    out.save(os.path.join(OUT, name), optimize=True)


# 置いた物の上に、道具のカーソルを重ねた所。信号は両方向 → 片方向（南へ。赤）の上に、青のカーソル
grid([[cell(src, name, f"{when}: {label}") for src, when in ((BEFORE, "直す前"), (AFTER, "直した後"))]
      for name, label in (("over_signal", "信号（210,120）"), ("over_taxiway", "誘導路（240,102）"),
                          ("over_runway", "滑走路（246,102）"))], "over.png")
# 草の上のカーソル（置く前の見え方）
grid([[cell(src, name, f"{when}: {label}") for src, when in ((BEFORE, "直す前"), (AFTER, "直した後"))]
      for name, label in (("cursor_signal", "信号（200,106）"), ("cursor_taxiway", "誘導路（200,100）"),
                          ("cursor_runway", "滑走路（206,100）"))], "cursor.png")
# 坂（直した後）。カーソルは坂の下の高さで、置いた信号は向きで高さが違う
grid([[cell(AFTER, "cursor_slope", "カーソル（230,150）"), cell(AFTER, "placed_slope_w", "西向き（230,142）"),
       cell(AFTER, "placed_slope_e", "東向き（230,158）")]], "slope.png")
# 信号の向きごと（直した後の置いた物）
grid([[cell(AFTER, "placed_signal_" + d, f"{t}（{x},{y}）") for d, t, x, y in
       (("s", "南へ", 222, 120), ("n", "北へ", 216, 120), ("w", "西へ", 197, 136), ("e", "東へ", 207, 136))]], "directions.png")
# カーソルの絵の無い道具（直した後。前と同じ画素）
grid([[cell(AFTER, n, t) for n, t in (("cursor_station", "鉄道の駅（206,106）"), ("cursor_hangar", "格納庫（212,100）"),
                                      ("cursor_airstop", "空港の駅（212,106）"))]], "nocursor.png")
print("OK")
