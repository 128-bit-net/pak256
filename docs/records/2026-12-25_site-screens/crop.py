"""#1207: 2026-12-25 に撮り直した画面を site/public/spec/ に切り出す。MIT License。

リポジトリの直下で: python -X utf8 docs/records/2026-12-25_site-screens/crop.py <撮った画面の親フォルダ> <煙の撮影の親フォルダ>
組ごとのフォルダ名は ../2026-12-24_site-screens/crop.py の先頭の説明と同じ（路面軌道は tram/、荷役所は st/road_r/）。煙は smoke_screens.py の出力（work/1048）。
ここに無い画像（空港の大型機・街・産業など）は、同じ親フォルダに対して ../2026-12-24_site-screens/crop.py の箱で切り出した。
"""
import os
import sys

from PIL import Image, ImageDraw, ImageFont

src = open("docs/records/2026-12-24_site-screens/crop.py", encoding="utf-8").read()
ns = {"__name__": "crop"}
smoke_root = os.path.abspath(sys.argv[2])
exec(src.split('save("road-vehicles"')[0], ns)
crop, save, labelled = ns["crop"], ns["save"], ns["labelled"]

save("road-vehicles", crop("stop/near_08", (300, 250, 1100, 730)))
save("road-trucks", crop("stop/near_08", (700, 380, 1500, 860)))
save("road-citycars", crop("road/cars_04", (700, 360, 1500, 840)))
save("pedestrians", crop("road/cars_13", (1160, 240, 1480, 490), 3))
def pair(parts):
    from PIL import ImageDraw, ImageFont
    out = Image.new("RGB", (sum(i.width for i, _ in parts) + 20, parts[0][0].height + 36), (250, 250, 248))
    d, x = ImageDraw.Draw(out), 0
    font = ImageFont.truetype("C:/Windows/Fonts/meiryo.ttc", 18)
    for im, label in parts:
        out.paste(im, (x, 36))
        d.text((x + im.width / 2, 6), label, font=font, fill=(30, 30, 30), anchor="ma")
        x += im.width + 20
    return out
save("air-plane", pair([(crop("airin/parked", (500, 440, 980, 760)), "駅に停まった旅客機"),
                        (crop("airin/fly_1", (832, 392, 1312, 712)), "離陸した直後（下の黒い形が影）")]).quantize(256))
save("road-tram", crop("tram/road_tram_z0c", (257, 69, 1377, 669)))
save("station-truck", crop("st/road_r/truck_stop_05", (280, 120, 640, 360)).resize((720, 480), Image.NEAREST).quantize(256))
# ツールバー: 線路の段は 16 個で折り返すので、2 段とも写す
top = labelled(crop("icon/toolbar", (0, 0, 1152, 48)), "上のツールバー（左の部分）")
rail = labelled(crop("icon/toolbar", (0, 58, 768, 176)), "線路のツールバー")
sheet = Image.new("RGB", (top.width, top.height + rail.height + 6), (255, 255, 255))
sheet.paste(top, (0, 0))
sheet.paste(rail, (0, top.height + 6))
save("gui-screen-toolbar", sheet)
save("rail-tram", crop("tram_run/road_stop_0", (620, 420, 1300, 750)))
save("rail-monorail", crop("monorail_run/elevated", (565, 322, 1185, 662)))
save("station-tram", crop("tram_run/own_stop_0", (560, 340, 1160, 700)).quantize(256))
save("station-monorail", crop("monorail_run/ground_station", (690, 480, 1290, 840)).quantize(256))

exec(src[src.index("def smoke_grid"):src.index('smoke_grid("smoke-screen-rail"')], ns)
ns["ROOT"] = smoke_root
ns["smoke_grid"]("smoke-screen-truck", (656, 420, 1216, 700), [("右下へ", "truck_e_02"), ("左上へ", "truck_w_00")])

# カーソルは、撮影の道具が出す 4 つを前と同じ 3 つに切る（site_shot.py を流した後に）
cursor = os.path.join(ns["SITE"], "gui-screen-cursor.png")
Image.open(cursor).crop((0, 0, 912, 248)).save(cursor, optimize=True)
