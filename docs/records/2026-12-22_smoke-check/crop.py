"""work/922/screens の撮った画面から site/public/spec/ の煙の画面を組む。"""
import sys
from pathlib import Path
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "site" / "figures"))
from draw_spec_figures import font  # noqa: E402

SHOTS = HERE / "screens"
OUT = ROOT / "site" / "public" / "spec"


def grid(name, box, panels):
    w, h = box[2] - box[0], box[3] - box[1]
    rows = (len(panels) + 1) // 2
    img = Image.new("RGB", (w * 2 + 6, (h + 30) * rows + 6 * (rows - 1)), (250, 250, 248))
    d = ImageDraw.Draw(img)
    for i, (label, shot) in enumerate(panels):
        x, y = (i % 2) * (w + 6), (i // 2) * (h + 36)
        d.text((x + 8, y + 5), label, fill=(30, 30, 30), font=font(17))
        img.paste(Image.open(SHOTS / shot).convert("RGB").crop(box), (x, y + 30))
    img.save(OUT / name)


grid("smoke-screen-rail.png", (656, 370, 1216, 710), [
    ("右下へ", "rail_e_05.png"), ("左上へ", "rail_w_02.png"),
    ("右上へ", "rail_n_06.png"), ("左下へ", "rail_s_04.png")])
grid("smoke-screen-truck.png", (656, 420, 1216, 700), [
    ("右下へ", "truck_e_04.png"), ("左上へ", "truck_w_00.png")])
