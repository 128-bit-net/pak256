"""#1048 の 2 回目: 桟橋・運河の標識が写る画面（ship-sea・ship-canal・smoke-screen-marker）の切り出し。MIT License。

リポジトリの直下で（Pillow が要る。tools/build.py を流してから撮る）:
    python -X utf8 docs/records/2026-11-27_spec-ship-air-screens/shoot.py <検証環境> <ポート> work/1048/port/ship ship
    python -X utf8 docs/records/2026-12-24_site-screens/smoke_screens.py <ポート> --marker   （環境変数 SIM_ENV に検証環境）
    python -X utf8 docs/records/2026-12-24_site-screens/sea_shoot.py <検証環境> <ポート> work/1048/port/sea
    python -X utf8 docs/records/2026-12-24_site-screens/port_crop.py
船と煙のコマの番号は撮るたびに変わるので、開いて選び直す（箱は撮り方が同じなら使える）。
port-layouts.png は画面でなく site/figures/draw_spec_figures.py が作る。
"""
import os
import sys

from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join("site", "figures"))
from draw_spec_figures import font  # noqa: E402
from PIL import ImageDraw  # noqa: E402

SHIP = os.path.join("work", "1048", "port", "ship")
SEA = os.path.join("work", "1048", "port", "sea")
MARK = os.path.join("work", "1048", "smoke", "screens_marker")
OUT = os.path.join("site", "public", "spec")
BG = (250, 250, 248)


def crop(folder, name, box):
    return Image.open(os.path.join(folder, name + ".png")).convert("RGB").crop(box)


def save(img, name):
    img.quantize(256).save(os.path.join(OUT, name + ".png"), optimize=True)
    print(name, img.size)


def grid(name, cols, gap, top, size, panels):
    """panels は (画像, 見出し)。左右に gap を空けて cols 列に並べ、上に top の高さの見出しを付ける。"""
    w, h = panels[0][0].size
    rows = (len(panels) + cols - 1) // cols
    img = Image.new("RGB", (w * cols + gap * (cols - 1), (h + top) * rows), BG)
    d = ImageDraw.Draw(img)
    for i, (part, label) in enumerate(panels):
        x, y = (i % cols) * (w + gap), (i // cols) * (h + top)
        d.text((x + w / 2, y + 6), label, font=font(size), fill=(30, 30, 30), anchor="ma")
        img.paste(part, (x, y + top))
    save(img, name)


# 箱の大きさと並びは ../2026-11-27_spec-ship-air-screens/crop.py と同じ
grid("ship-sea", 2, 20, 36, 18, [(crop(SEA, "sea_054_81", (880, 240, 1440, 600)), "桟橋と旅客船"),
                                 (crop(SHIP, "quay_still", (560, 480, 1120, 840)), "岸壁")])
save(crop(SHIP, "ship2_32_97_104", (470, 300, 1190, 660)), "ship-canal")
# 並びと箱の大きさは ../2026-12-01_spec-smoke-sound-screens/crop.py の smoke-screen-marker と同じ
grid("smoke-screen-marker", 2, 6, 30, 17, [
    (crop(MARK, "rail_w_03", (585, 365, 1045, 655)), "気動車（左上へ）"),
    (crop(MARK, "rail_e_02", (640, 380, 1100, 670)), "気動車（右下へ）"),
    (crop(MARK, "truck_e_01", (720, 427, 1180, 717)), "道路の試しのトラック（右下へ）"),
    (crop(MARK, "truck_w_00", (685, 400, 1145, 690)), "道路の試しのトラック（左上へ）"),
    (crop(MARK, "ferry_w_01", (595, 370, 1055, 660)), "旅客船（運河。左上へ）"),
    (crop(MARK, "ferry_e_01", (740, 425, 1200, 715)), "旅客船（運河。右下へ）")])
