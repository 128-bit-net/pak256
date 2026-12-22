"""#914: shoot.py の出力を切り出して site/public/spec/ に書く。MIT License。

リポジトリの直下で（Pillow が要る。見出しの文字は Windows のメイリオ）:
    python -X utf8 docs/records/2026-12-22_spec-screens/crop.py <出力の親フォルダ>
親フォルダの下に、shoot.py の組ごとのフォルダ（road・stop・…・buildings）と、
tools/vehicle_check/ の rail_curve_run・tram_run・monorail_run の出力を置いておく。
"""
import os
import sys

from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.abspath(sys.argv[1])
SITE = os.path.join("site", "public", "spec")
FONT = ImageFont.truetype("C:/Windows/Fonts/meiryo.ttc", 18)
BAR, GAP = 28, 6


def crop(name, box, scale=1):
    im = Image.open(os.path.join(ROOT, name + ".png")).convert("RGB").crop(box)
    if scale != 1:
        im = im.resize((im.width * scale, im.height * scale), Image.NEAREST)
    return im


def labelled(im, label):
    out = Image.new("RGB", (im.width, im.height + BAR), (0, 0, 0))
    out.paste(im, (0, BAR))
    ImageDraw.Draw(out).text((7, 2), label, font=FONT, fill=(255, 255, 255))
    return out


def side(*ims):
    out = Image.new("RGB", (sum(i.width for i in ims) + GAP * (len(ims) - 1), ims[0].height), (255, 255, 255))
    x = 0
    for i in ims:
        out.paste(i, (x, 0))
        x += i.width + GAP
    return out


def save(name, im):
    im.save(os.path.join(SITE, name + ".png"), optimize=True)
    print(name, im.size)


TOWN = (496, 276, 1296, 756)  # 800×480
save("road-vehicles", crop("stop/near_02", (496, 376, 1296, 856)))  # 上の建物の上の金額の表示を避けて下げる
save("road-trucks", crop("stop/near_04", TOWN))
save("road-citycars", crop("road/cars_01", TOWN))
save("pedestrians", crop("stop/near_02", (815, 440, 1135, 640), 3))
save("rail-curve", crop("rail_curve_run/corner_se_01_70_70", (580, 365, 1200, 685)))
save("rail-tram", crop("tram_run/road_stop_0", (620, 420, 1300, 750)))
save("rail-monorail", crop("monorail_run/elevated", (565, 322, 1185, 662)))
save("road-tram", crop("tram/road_tram_z0b", (257, 275, 1377, 875)))
save("rail-station", crop("rail/rail_station_z0b", (0, 270, 1148, 870)))
save("scale-road", crop("scaleroad/scale_road_a", (170, 210, 1430, 848)))
save("scale-rail", crop("scalerail/scale_rail_a", (145, 158, 1405, 758)))
save("building-town", crop("buildings/summer_town", (260, 55, 1540, 855)))
save("building-winter", crop("buildings/winter_town", (260, 55, 1540, 855)))
save("industry-chain", crop("buildings/summer_industry", (100, 80, 1450, 860)))
save("industry-wood-chain", crop("buildings/summer_chain5", (0, 60, 1600, 870)))
save("gui-screen-construction", side(
    labelled(crop("gui/construction", (214, 55, 1564, 867)), "停留所を建てた直後（0 番）"),
    labelled(crop("gui/hide_city", (0, 55, 1350, 867)), "街の建物を隠した所（7〜9 番）")))
save("gui-screen-sidewalk", side(
    labelled(crop("gui/sidewalk", (0, 110, 560, 700)), "夏（番号 + 0）"),
    labelled(crop("gui/sidewalk_snow", (0, 110, 560, 700)), "雪の気候（番号 + 1）")))
save("gui-screen-tunnel", labelled(crop("gui/tunnel_2", (383, 248, 1383, 868)), "地下の表示（高さ 0）"))
save("gui-screen-arrow", side(
    labelled(crop("gui/arrow", (588, 397, 1188, 737)), "交差点と曲がり（夏）"),
    labelled(crop("gui/arrow_snow", (775, 367, 1375, 707)), "一方通行の曲がり（雪の気候）")))
save("air-large", crop("airlarge/air_large", (0, 50, 1600, 870)))
