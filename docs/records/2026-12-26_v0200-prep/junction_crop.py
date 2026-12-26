"""#1239: 交差点のわだち（#1220）の後に撮った画面を切り出す（使い捨て）。MIT License。

リポジトリの直下で: python -X utf8 docs/records/2026-12-26_v0200-prep/junction_crop.py <撮った画面の親フォルダ> <出力フォルダ> [名前...]
箱は ../2026-12-24_site-screens/crop.py と ../2026-12-25_site-screens/crop.py と同じで、流すたびに変わる連番のコマと箱だけ選び直した。
出力フォルダに作業用の場所を渡して今の画像と見比べ、差し替える物だけ、名前を付けて site/public/spec/ に書く。
"""
import os
import sys

from PIL import Image, ImageDraw, ImageFont

ROOT, OUT, ONLY = sys.argv[1], sys.argv[2], sys.argv[3:]
LABEL = ImageFont.truetype("C:/Windows/Fonts/meiryo.ttc", 18)
SMOKE = ImageFont.truetype("C:/Windows/Fonts/meiryo.ttc", 17)
os.makedirs(OUT, exist_ok=True)


def crop(name, box, scale=1):
    im = Image.open(os.path.join(ROOT, name + ".png")).convert("RGB").crop(box)
    return im.resize((im.width * scale, im.height * scale), Image.NEAREST) if scale != 1 else im


def labelled(im, label):
    out = Image.new("RGB", (im.width, im.height + 28), (0, 0, 0))
    out.paste(im, (0, 28))
    ImageDraw.Draw(out).text((7, 2), label, font=LABEL, fill=(255, 255, 255))
    return out


def side(a, b):
    out = Image.new("RGB", (a.width + b.width + 6, a.height), (255, 255, 255))
    out.paste(a, (0, 0))
    out.paste(b, (a.width + 6, 0))
    return out


def smoke(box, panels):
    w, h = box[2] - box[0], box[3] - box[1]
    out = Image.new("RGB", (w * 2 + 6, h + 30), (250, 250, 248))
    for i, (label, name) in enumerate(panels):
        ImageDraw.Draw(out).text((i * (w + 6) + 8, 5), label, fill=(30, 30, 30), font=SMOKE)
        out.paste(crop("smoke/screens/" + name, box), (i * (w + 6), 30))
    return out


IMAGES = {
    "road-vehicles": lambda: crop("stop/near_01", (640, 340, 1440, 820)),
    "road-trucks": lambda: crop("stop/near_02", (700, 380, 1500, 860)),
    "road-citycars": lambda: crop("road/cars_00", (500, 350, 1300, 830)),
    "pedestrians": lambda: crop("road/cars_09", (374, 240, 694, 490), 3),  # 男性・女性・子どもと交差点
    "scale-road": lambda: crop("scaleroad/scale_road_a", (170, 210, 1430, 848)),
    "road-tram": lambda: crop("tram/road_tram_z0c", (257, 69, 1377, 669)),
    "building-town": lambda: crop("town2/summer_63_143", (0, 170, 1600, 967)),  # town_shots.py の出力
    "building-winter": lambda: crop("town2/winter_63_143", (0, 170, 1600, 967)),
    "industry-wood-chain": lambda: crop("buildings/summer_chain5", (0, 60, 1600, 870)),
    "station-truck": lambda: crop("st/road_r/truck_stop_05", (280, 120, 640, 360)).resize((720, 480), Image.NEAREST).quantize(256),
    "station-tram": lambda: crop("tram_run/own_stop_0", (560, 340, 1160, 700)).quantize(256),
    "rail-tram": lambda: crop("tram_run/road_stop_0", (620, 420, 1300, 750)),
    "smoke-screen-truck": lambda: smoke((656, 420, 1216, 700), [("右下へ", "truck_e_02"), ("左上へ", "truck_w_00")]),
    "gui-screen-construction": lambda: side(
        labelled(crop("gui/construction", (214, 58, 1564, 867)), "停留所を建てた直後（0 番）"),
        labelled(crop("gui/hide_city", (0, 58, 1350, 867)), "街の建物を隠した所（7〜9 番）")),
    "gui-screen-sidewalk": lambda: side(
        labelled(crop("gui/sidewalk", (0, 110, 560, 700)), "夏（番号 + 0）"),
        labelled(crop("gui/sidewalk_snow", (0, 110, 560, 700)), "雪の気候（番号 + 1）")),
    "gui-screen-arrow": lambda: side(
        labelled(crop("gui/arrow", (588, 397, 1188, 733)), "交差点と曲がり（夏）"),
        labelled(crop("gui/arrow_snow", (775, 367, 1375, 703)), "一方通行の曲がり（雪の気候）")),
}
for name in ONLY or IMAGES:
    IMAGES[name]().save(os.path.join(OUT, name + ".png"), optimize=True)
    print(name)
