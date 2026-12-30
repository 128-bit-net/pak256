"""送電線の部品の絵（鉄塔・トンネルの口・地下の溝・変電所）を Blender で描く（#1275）。MIT License。

blender/ の 4 つのモデルを描かせ、このフォルダに masts.png・portals.png・conduits.png・substations.png・icon.png を書く（RGBA。並びは各モデルの VARIANTS の順で、横 8 列）。
ゲームに入れるシートと表は、この部品に電線を足して ../draw_power.py が書く。手順:
    python -X utf8 objects/power/blender/render_power.py            # 1. 部品（Blender が要る。--blender か環境変数 SHEET_BLENDER か PATH）
    python -X utf8 objects/power/draw_power.py                      # 2. シートと表（Pillow と numpy）
モデルの名前を並べると、その部品だけを描く（`render_power.py masts portals`）。
電線の高さ・位置・寸法は ../power_layout.py。CI では流さない。描き直して差が無いかは `tools/redraw_check.py --blender power`。
"""
import argparse
import os
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "blender"))
sys.path.insert(0, os.path.join(ROOT, "tools"))
sys.path.insert(0, os.path.join(ROOT, "objects", "power"))
import power_layout as L  # noqa: E402
import greys  # noqa: E402
import render  # noqa: E402

RED = (0xFF, 0x21, 0x1D, 255)       # 灯りの種類 tail の色
GREEN = (0x01, 0xDD, 0x01, 255)     # 動いている時の表示灯（信号の青と同じ、夜も光る色）


def green(img):
    px = img.load()
    for y in range(img.height):
        for x in range(img.width):
            if px[x, y] == RED:
                px[x, y] = GREEN
    return img


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("parts", nargs="*", help=f"描く部品（{' '.join(L.PARTS)}。既定は全部）")
    ap.add_argument("--blender", help="Blender の実行ファイル")
    ap.add_argument("--work", default=os.path.join(ROOT, "build", "blender", "power"), help="途中の絵とログの置き場")
    a = ap.parse_args(argv)
    if set(a.parts) - set(L.PARTS):
        ap.error(f"知らない部品: {' '.join(sorted(set(a.parts) - set(L.PARTS)))}")
    for part in a.parts or L.PARTS:
        model, names = L.PARTS[part]
        work = os.path.join(os.path.abspath(a.work), part)
        cells = render.cells(os.path.join(HERE, model + ".py"), work, names, a.blender, rgba=True)
        for v in names:
            greys.level_art(cells[v], f"power/blender/{part}")
        if part == "substations":
            render.light_vehicle(cells, work, L.CELL)
            cells = {v: green(c) for v, c in cells.items()}
        size = cells[names[0]].width
        cols = min(L.COLS, len(names))
        out = Image.new("RGBA", (size * cols, size * -(-len(names) // cols)), (0, 0, 0, 0))
        for i, v in enumerate(names):
            out.paste(cells[v], (i % cols * size, i // cols * size))
        out.save(os.path.join(HERE, part + ".png"))
        print(f"[power] {part}.png を書いた", flush=True)


if __name__ == "__main__":
    main()
