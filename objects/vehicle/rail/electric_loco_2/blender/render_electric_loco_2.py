"""Blender で描く電気機関車 2 形（pak256_electric_loco_2。#734）の絵を書き出す（docs/blender-art.md・docs/vehicles.md の「線路の車両」）。MIT License。

このフォルダの electric_loco_2.py（Blender の中で動くモデル）を tools/blender で 8 方向描かせ、512 のセルを dat の emptyimage の順
（s,w,sw,se,n,e,ne,nw）に横に並べた 4096x512 を、このフォルダの 1 つ上（objects/vehicle/rail/electric_loco_2/）の
`electric_loco_2.png` に書く（--out で書く場所を替えられる）。表（.yaml）は draw_trains.py が書く。
PNG は、ほかの線路の車両と同じ RGBA（透明は α 0、不透明は α 255）にする（tools/test_vehicle_rail.py は α で外接枠を見る）。

使い方（Blender と Pillow が要る。Blender は --blender か環境変数 SHEET_BLENDER か PATH）:
    python -X utf8 objects/vehicle/rail/electric_loco_2/blender/render_electric_loco_2.py
    python -X utf8 .../render_electric_loco_2.py sw se --work build/my_work   # 試し（PNG は書かない）
    python -X utf8 .../render_electric_loco_2.py --work work/734/render --out work/734/electric_loco_2   # 見本（objects/ に書かない）
方向を絞ると、途中の絵（--work）だけを描き、PNG は書かない（8 方向そろったときだけ書く）。
リポジトリの根は、このファイルから上へ tools/blender/render.py のある所まで辿って決める（work/ でも objects/ でも同じファイルで動く）。
CI では流さない（CI は Blender を持たない）。
"""
import argparse
import os
import sys

from PIL import Image, ImageChops

HERE = os.path.dirname(os.path.abspath(__file__))


def _find_root(start):
    d = start
    while True:
        if os.path.isfile(os.path.join(d, "tools", "blender", "render.py")):
            return d
        up = os.path.dirname(d)
        if up == d:
            sys.exit("[electric_loco_2] リポジトリの根（tools/blender/render.py）が見つからない")
        d = up


ROOT = _find_root(HERE)
sys.path.insert(0, os.path.join(ROOT, "tools", "blender"))
import post  # noqa: E402
import render  # noqa: E402

OUT = os.path.dirname(HERE)  # 物のフォルダ（objects/vehicle/rail/electric_loco_2/）
KEYS = ("electric_loco_2",)
DIRECTIONS = ("s", "w", "sw", "se", "n", "e", "ne", "nw")  # tools/vehicles.py の DIRECTIONS（dat の emptyimage の順）
CELL = 512


def to_rgba(cell):
    """post のセル（RGB・透明色 #E7FFFF）を、透明を α 0 にした RGBA にする。不透明な画素は特別な色を避けてあるので、透明色には当たらない。"""
    clear = None
    for band, value in zip(cell.convert("RGB").split(), post.CLEAR):
        hit = band.point(lambda v, value=value: 255 if v == value else 0)
        clear = hit if clear is None else ImageChops.multiply(clear, hit)
    alpha = ImageChops.invert(clear)
    return Image.composite(cell.convert("RGBA"), Image.new("RGBA", cell.size, (0, 0, 0, 0)), alpha)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("directions", nargs="*", help=f"描く方向（{' '.join(DIRECTIONS)}。省くと全部で、PNG を書く）")
    ap.add_argument("--blender", help="Blender の実行ファイル（省くと環境変数 SHEET_BLENDER、PATH の blender）")
    ap.add_argument("--work", default=os.path.join(ROOT, "build", "blender", "electric_loco_2"), help="途中の絵とログの置き場")
    ap.add_argument("--out", default=OUT, help="8 方向そろったときに PNG を書くフォルダ（省くと物のフォルダ）")
    a = ap.parse_args(argv)
    unknown = [d for d in a.directions if d not in DIRECTIONS]
    if unknown:
        ap.error(f"知らない方向: {' '.join(unknown)}")
    dirs = tuple(d for d in DIRECTIONS if d in a.directions) or DIRECTIONS
    for key in KEYS:
        work = os.path.join(os.path.abspath(a.work), key)
        cells = render.cells(os.path.join(HERE, f"{key}.py"), work, dirs, a.blender, cell=CELL)
        if dirs != DIRECTIONS:
            for d in dirs:   # 試しの方向も RGBA のセルを残す（見て確かめるため）
                to_rgba(cells[d]).save(os.path.join(work, f"{d}_cell.png"))
            print(f"[electric_loco_2] {' '.join(dirs)} を {work} に描いた（PNG は 8 方向そろったときだけ書く）", flush=True)
            continue
        sheet = Image.new("RGBA", (CELL * len(DIRECTIONS), CELL), (0, 0, 0, 0))
        for i, d in enumerate(DIRECTIONS):
            sheet.paste(to_rgba(cells[d]), (i * CELL, 0))
        os.makedirs(a.out, exist_ok=True)
        path = os.path.join(os.path.abspath(a.out), f"{key}.png")
        sheet.save(path)
        print(f"[electric_loco_2] {path} を書いた", flush=True)


if __name__ == "__main__":
    main()
