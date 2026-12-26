"""撮った画面を切り出して site/public/spec/ に書く（#1269）。MIT License。

リポジトリの直下で:
    python -X utf8 docs/records/2026-12-26_screens-1269/crop.py <出力の親フォルダ>
親フォルダの下に、air（site_shoot.py の small・apron・mixed と airlarge/）・air2（飛んでいる機を撮り直した small）・
buildings（shoot.py の buildings）・ship（#207 の ship）・sea（sea_shoot.py）・tunnel（canal_tunnel_shoot.py）を置く（流し方は ../2026-12-26_screens-1269.md）。
切り出しの箱は前の回と同じ（飛んでいる機と ship-canal は選び直し、canal-tunnel-ferry は新しく決めた）。色は減らさない。
飛んでいる機・船・トンネルのコマの名前は流すたびに変わるので、流し直すときは選び直す。
"""
import os
import sys

from PIL import Image, ImageDraw, ImageFont

SRC = sys.argv[1]
SITE = os.path.join("site", "public", "spec")
FONT = ImageFont.truetype("C:/Windows/Fonts/meiryo.ttc", 18)


def crop(name, box):
    return Image.open(os.path.join(SRC, name + ".png")).convert("RGB").crop(box)


def save(name, im):
    im.save(os.path.join(SITE, name + ".png"), optimize=True)
    print(name, im.size)


def pair(parts, name):
    out = Image.new("RGB", (sum(i.width for i, _ in parts) + 20, parts[0][0].height + 36), (250, 250, 248))
    d, x = ImageDraw.Draw(out), 0
    for im, label in parts:
        out.paste(im, (x, 36))
        d.text((x + im.width / 2, 6), label, font=FONT, fill=(30, 30, 30), anchor="ma")
        x += im.width + 20
    save(name, out)


save("air-airport", crop("air/airport", (180, 60, 1580, 840)))
pair([(crop("air/parked", (500, 440, 980, 760)), "駅に停まった旅客機"),
      (crop("air2/fly_1", (960, 450, 1440, 770)), "離陸した直後（下の黒い形が影）")], "air-plane")
save("air-large", crop("air/airlarge/air_large", (0, 58, 1600, 870)))
save("air-apron", crop("air/apron", (0, 58, 1600, 878)))
save("air-large-airliner", crop("air/mixed", (0, 58, 1600, 878)))
save("industry-chain", crop("buildings/summer_industry", (100, 80, 1450, 860)))
save("industry-wood-chain", crop("buildings/summer_chain5", (0, 60, 1600, 870)))
# 船: ../2026-11-27_spec-ship-air-screens/shoot.py の ship と ../2026-12-24_site-screens/sea_shoot.py の出力（ship/・sea/）。並びは port_crop.py と同じ
pair([(crop("sea/sea_041_80", (880, 240, 1440, 600)), "桟橋と旅客船"),
      (crop("ship/quay_still", (560, 480, 1120, 840)), "岸壁")], "ship-sea")
save("ship-canal", crop("ship/ship2_38_97_104", (565, 390, 1285, 750)))
# 運河のトンネル: canal_tunnel_shoot.py の出力（tunnel/）
save("canal-tunnel-ferry", crop("tunnel/c_26_93", (348, 270, 1068, 630)))
