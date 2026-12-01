"""shoot.py の連番から、煙の出ているコマを選んで切り抜き、サイトの画面を作る（#212 の記録）。MIT License。

リポジトリの直下で、shoot.py の後に流す（Pillow が要る）:
    python -X utf8 docs/records/2026-12-01_spec-smoke-sound-screens/crop.py
コマの番号は 2026-12-01 の撮影で選んだ値。撮り直すと煙の出るコマは変わるので、開いて選び直す。
"""
import os
import sys

from PIL import Image, ImageDraw

sys.path.insert(0, os.path.join("site", "figures"))
from draw_spec_figures import font  # noqa: E402

SHOTS = os.path.join("work", "spec212", "shots")
OUT = os.path.join("site", "public", "spec")


def grid(name, cols, box, panels):
    """panels は (コマの名前, 見出し)。box は撮った画面（1600x900）の切り抜き。等倍のまま並べる。"""
    w, h = box[2] - box[0], box[3] - box[1]
    rows = (len(panels) + cols - 1) // cols
    img = Image.new("RGB", (w * cols + 6 * (cols - 1), (h + 30) * rows), (250, 250, 248))
    d = ImageDraw.Draw(img)
    for i, (shot, label) in enumerate(panels):
        x, y = (i % cols) * (w + 6), (i // cols) * (h + 30)
        d.text((x + 8, y + 5), label, font=font(17), fill=(30, 30, 30))
        img.paste(Image.open(os.path.join(SHOTS, shot + ".png")).convert("RGB").crop(box), (x, y + 30))
    img.save(os.path.join(OUT, name), optimize=True)


grid("smoke-screen-plant.png", 2, (716, 150, 1216, 700),
     (("plant_temperate_07", "温帯"), ("plant_snow_04", "雪")))
grid("smoke-screen-rail.png", 2, (656, 370, 1216, 710),
     (("rail_e_08", "右下へ"), ("rail_w_07", "左上へ"), ("rail_n_07", "右上へ"), ("rail_s_06", "左下へ")))
grid("smoke-screen-marker.png", 2, (676, 400, 1136, 690),
     (("rail_w_marker_01", "気動車（左上へ）"), ("rail_e_marker_00", "気動車（右下へ）"),
      ("ferry_s_marker_01", "旅客船（海。左下へ）"), ("ferry_e_marker_01", "旅客船（運河。右下へ）")))
grid("smoke-screen-ship.png", 2, (596, 360, 1196, 720),
     (("ferry_e_02", "旅客船（運河。右下へ）"), ("ferry_s_02", "旅客船（海。左下へ）"),
      ("cargo_n_03", "貨物船（海。右上へ）"), ("cargo_w_01", "貨物船（運河。左上へ）")))
grid("smoke-screen-truck.png", 2, (656, 420, 1216, 700),
     (("truck_e_07", "右下へ"), ("truck_w_03", "左上へ")))
print("OK")
