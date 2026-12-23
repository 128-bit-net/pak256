"""#1048: #914 の shoot.py の出力を、今の絵で撮り直した画面から切り出して site/public/spec/ に書く。MIT License。

リポジトリの直下で（Pillow が要る。見出しの文字は Windows のメイリオ）:
    python -X utf8 docs/records/2026-12-24_site-screens/crop.py <出力の親フォルダ>
親フォルダの下に、../2026-12-22_spec-screens/shoot.py の組ごとのフォルダ（road・stop・…・buildings）と、
tools/vehicle_check/ の rail_curve_run・tram_run・monorail_run の出力を置いておく（流し方は shoot.py の先頭）。切り出しの箱は #914 の crop.py と同じで、連番のコマと、歩行者・road-trucks の箱だけ選び直した。
near_NN・cars_NN・corner_se_NN は、流すたびに写る物が変わる連番。撮り直すときは画像を目で見て、使うコマと切り出しを選び直す。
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


save("road-vehicles", crop("stop/near_10", (496, 396, 1296, 876)))  # 上の建物の上の金額の表示を避けて下げる
save("road-trucks", crop("stop/near_01", (760, 390, 1560, 870)))
save("road-citycars", crop("road/cars_02", (406, 336, 1206, 816)))
save("pedestrians", crop("stop/near_02", (660, 460, 980, 710), 3))  # 男性・女性・子どもがそろう箱
save("rail-curve", crop("rail_curve_run/corner_se_01_70_70", (580, 365, 1200, 685)))
save("rail-tram", crop("tram_run/road_stop_0", (620, 420, 1300, 750)))
save("rail-monorail", crop("monorail_run/elevated", (565, 322, 1185, 662)))
save("road-tram", crop("tram/road_tram_z0c", (257, 69, 1377, 669)))
save("rail-station", crop("rail/rail_station_z0c", (0, 60, 1148, 690)))
save("scale-road", crop("scaleroad/scale_road_a", (170, 210, 1430, 848)))
save("scale-rail", crop("scalerail/scale_rail_a", (145, 158, 1405, 754)))
save("building-town", crop("buildings/summer_town", (0, 58, 1600, 855)))
save("building-winter", crop("buildings/winter_town", (0, 58, 1600, 855)))
save("industry-chain", crop("buildings/summer_industry", (100, 80, 1450, 860)))
save("industry-wood-chain", crop("buildings/summer_chain5", (0, 60, 1600, 870)))
save("gui-screen-construction", side(
    labelled(crop("gui/construction", (214, 58, 1564, 867)), "停留所を建てた直後（0 番）"),
    labelled(crop("gui/hide_city", (0, 58, 1350, 867)), "街の建物を隠した所（7〜9 番）")))
save("gui-screen-sidewalk", side(
    labelled(crop("gui/sidewalk", (0, 110, 560, 700)), "夏（番号 + 0）"),
    labelled(crop("gui/sidewalk_snow", (0, 110, 560, 700)), "雪の気候（番号 + 1）")))
save("gui-screen-tunnel", labelled(crop("gui/tunnel_2", (383, 248, 1383, 868)), "地下の表示（高さ 0）"))
save("gui-screen-arrow", side(
    labelled(crop("gui/arrow", (588, 397, 1188, 733)), "交差点と曲がり（夏）"),
    labelled(crop("gui/arrow_snow", (775, 367, 1375, 703)), "一方通行の曲がり（雪の気候）")))
save("air-large", crop("airlarge/air_large", (0, 58, 1600, 870)))


# ---- 空港: ../2026-12-22_airport-pavement-redraw/site_crop.py の箱で、飛んでいる機の位置だけ選び直す。出力は親フォルダの airin/ ----
def air(name, box):
    return crop("airin/" + name, box)


def save_air(name, im):
    save(name, im.quantize(256))


def pair(parts):
    out = Image.new("RGB", (sum(i.width for i, _ in parts) + 20, parts[0][0].height + 36), (250, 250, 248))
    d, x = ImageDraw.Draw(out), 0
    font = ImageFont.truetype("C:/Windows/Fonts/meiryo.ttc", 18)
    for im, label in parts:
        out.paste(im, (x, 36))
        d.text((x + im.width / 2, 6), label, font=font, fill=(30, 30, 30), anchor="ma")
        x += im.width + 20
    return out


save_air("air-airport", air("airport", (180, 60, 1580, 840)))
save_air("air-plane", pair([(air("parked", (500, 440, 980, 760)), "駅に停まった旅客機"),
                            (air("fly_0", (870, 340, 1350, 660)), "離陸した直後（下の黒い形が影）")]))
save_air("air-apron", air("apron", (0, 58, 1600, 878)))
save_air("air-large-airliner", air("mixed", (0, 58, 1600, 878)))


# ---- 煙: smoke_screens.py（../2026-12-22_smoke-check/screens.py の写し）の撮り方。箱は同じで、コマを選び直す。出力は親フォルダの smoke/screens/ ----
def smoke_grid(name, box, panels):
    w, h = box[2] - box[0], box[3] - box[1]
    rows = (len(panels) + 1) // 2
    img = Image.new("RGB", (w * 2 + 6, (h + 30) * rows + 6 * (rows - 1)), (250, 250, 248))
    d = ImageDraw.Draw(img)
    font = ImageFont.truetype("C:/Windows/Fonts/meiryo.ttc", 17)
    for i, (label, shot) in enumerate(panels):
        x, y = (i % 2) * (w + 6), (i // 2) * (h + 36)
        d.text((x + 8, y + 5), label, fill=(30, 30, 30), font=font)
        img.paste(crop("smoke/screens/" + shot, box), (x, y + 30))
    save(name, img)


smoke_grid("smoke-screen-rail", (656, 370, 1216, 710), [
    ("右下へ", "rail_e_05"), ("左上へ", "rail_w_03"), ("右上へ", "rail_n_04"), ("左下へ", "rail_s_00")])
smoke_grid("smoke-screen-truck", (656, 420, 1216, 700), [("右下へ", "truck_e_00"), ("左上へ", "truck_w_00")])


# ---- 駅: ../2026-11-27_spec-stations-screens/crop.py の 4 枚の箱（信号の画面は撮り直さない）。
#      rail は親の st/rail、荷役所は右側通行で撮った st/road_r（shoot.py の Game に drive="right" を足した。前の画面の向きに合わせる）、tram は tram_run、mono は monorail_run の出力 ----
def station(name, path, box, size=None):
    im = crop(path, box)
    if size:
        im = im.resize(size, Image.NEAREST)
    save(name, im.quantize(256))


station("station-rail", "st/rail/station_02", (60, 60, 660, 400))
station("station-truck", "st/road_r/truck_stop_05", (280, 120, 640, 360), (720, 480))
station("station-tram", "tram_run/own_stop_0", (560, 340, 1160, 700))
station("station-monorail", "monorail_run/ground_station", (690, 480, 1290, 840))


# ---- gui-infra-icons: icon-check の site_shot.py が撮った toolbar.png（出力は親フォルダの icon/）の、線路のツールバーの先頭 6 個を 2 倍にする ----
save("gui-infra-icons", crop("icon/toolbar", (0, 80, 288, 128), 2))


# ---- 地面: ../2026-12-01_spec-tree-ground-screens/crop.py と同じ組み方で、坂の 2 つは箱を選び直し、雪線と壁は flat_1024_left_3 で撮った物を使う。
#      出力は親フォルダの tg3/（slopes）・tg2_hills/・tg2_ground/ ----
def hill(path, box, label):
    im = crop(path, box).resize((792, 408), Image.LANCZOS)
    font = ImageFont.truetype("C:/Windows/Fonts/meiryo.ttc", 18)
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, d.textlength(label, font=font) + 14, 28], fill=(0, 0, 0))
    d.text((7, 2), label, font=font, fill=(255, 255, 255))
    return im


slopes = [hill("tg3/hill_single", (236, 230, 1556, 910), "1 段の坂"), hill("tg3/hill_double", (236, 380, 1556, 1060), "2 段の坂")]
both = Image.new("RGB", (792 * 2 + 4, 408), (255, 255, 255))
both.paste(slopes[0], (0, 0))
both.paste(slopes[1], (796, 0))
save("ground-screen-slopes", both)
save("ground-screen-snowline", crop("tg2_hills/snow_zoom8", (250, 473, 1350, 1033)))
save("ground-screen-walls", crop("tg2_ground/walls", (336, 160, 1456, 800)))
