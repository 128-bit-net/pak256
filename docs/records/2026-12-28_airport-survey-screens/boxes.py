"""#1444 並べ方の確かめに使う仮の箱（無地）の pak を作る。MIT License。main の pak には入れない。

    python -X utf8 docs/records/2026-12-28_airport-survey-screens/boxes.py <出力のフォルダ> <makeobj>

箱は 1x1 の付属の建物（waytype: air）で、4 向き。屋根の赤い帯の辺が、その向きの番号に対応する
辺（本体の付属の建物の向き: 0 = 停留所が北・1 = 西・2 = 南・3 = 東）。
"""
import os
import subprocess
import sys

from PIL import Image, ImageDraw

# (name, 屋根の色, 高さ px)
BOXES = [("zz_box_main", (230, 150, 60), 70), ("zz_box_annex", (80, 130, 220), 56), ("zz_box_low", (170, 130, 90), 34),
         ("zz_box_corner", (90, 170, 90), 56), ("zz_box_bridge", (200, 200, 200), 24)]
# 屋根の辺の端の 2 点（菱形の角: 上 T・右 R・下 B・左 L）。北は右上の辺、西は左上、南は左下、東は右下。
EDGES = ["TR", "LT", "BL", "RB"]


def cell(color, h, rot):
    im = Image.new("RGBA", (256, 256), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    base = {"T": (128, 140), "R": (232, 192), "B": (128, 244), "L": (24, 192)}
    top = {k: (x, y - h) for k, (x, y) in base.items()}
    shade = lambda f: tuple(int(c * f) for c in color) + (255,)
    d.polygon([base["L"], base["B"], top["B"], top["L"]], fill=shade(0.75))
    d.polygon([base["B"], base["R"], top["R"], top["B"]], fill=shade(0.55))
    d.polygon([top["T"], top["R"], top["B"], top["L"]], fill=shade(1.0), outline=(40, 40, 40, 255))
    a, b = EDGES[rot]
    d.line([top[a], top[b]], fill=(220, 30, 30, 255), width=12)
    return im


def flood_cell(pole=True):
    """照明塔の仮の絵: 床は駐機場に近い灰色の舗装、真ん中に柱と灯。向きは無い。pole=False は舗装だけ。"""
    im = Image.new("RGBA", (256, 256), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.polygon([(128, 128), (255, 192), (128, 255), (0, 192)], fill=(140, 140, 136, 255))
    if not pole:
        return im
    d.line([(128, 192), (128, 60)], fill=(60, 60, 60, 255), width=5)
    d.rectangle([112, 48, 144, 62], fill=(250, 230, 120, 255), outline=(40, 40, 40, 255))
    return im


def main():
    out, makeobj = sys.argv[1], sys.argv[2]
    os.makedirs(out, exist_ok=True)
    for name, color, h in BOXES + [("zz_box_flood", None, 0), ("zz_box_pave", None, 0)]:
        sheet = Image.new("RGBA", (1024, 256), (0, 0, 0, 0))
        for r in range(4):
            sheet.paste(cell(color, h, r) if color else flood_cell(name == "zz_box_flood"), (r * 256, 0))
        sheet.save(os.path.join(out, name + ".png"))
        lines = ["obj=building", f"name={name}", "type=extension", "waytype=air", "level=1", "dims=1,1,4",
                 "needs_ground=1", "enables_pax=1", "enables_post=1", "intro_year=1900",
                 f"icon=> {name}.0.0", f"cursor={name}.0.0,0,-16"]
        lines += [f"backimage[{r}][0][0][0][0][0]={name}.0.{r}" for r in range(4)]
        with open(os.path.join(out, name + ".dat"), "w", encoding="utf-8", newline="") as f:
            f.write("\n".join(lines) + "\n")
        res = subprocess.run([makeobj, "PAK256", f"building.{name}.pak", name + ".dat"], cwd=out, capture_output=True)
        text = res.stdout.decode(errors="replace") + res.stderr.decode(errors="replace")
        if res.returncode or "Warning" in text or "ERROR" in text:
            sys.exit(text)
        print(name)


if __name__ == "__main__":
    main()
