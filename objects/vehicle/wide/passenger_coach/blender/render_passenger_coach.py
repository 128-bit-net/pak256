"""Blender で描く広軌の客車（#733）の絵を書き出す（docs/blender-art.md・docs/vehicles.md の「広軌の車両」）。MIT License。

このフォルダの passenger_coach.py（Blender の中で動くモデル）を tools/blender で 8 方向描かせ、512 のセルを dat の emptyimage の順
（s,w,sw,se,n,e,ne,nw）に横に並べた 4096x512 の RGBA を書く。既定は `objects/vehicle/wide/passenger_coach/passenger_coach.png`（表の .yaml は書かない）。
PNG は、ほかの線路の車両と同じ RGBA（透明は α 0、不透明は α 255）にする（tools/test_vehicle_wide.py は α で外接枠を見る）。

使い方（Blender と Pillow が要る。Blender は --blender か環境変数 SHEET_BLENDER か PATH）:
    python -X utf8 objects/vehicle/wide/passenger_coach/blender/render_passenger_coach.py
    python -X utf8 objects/vehicle/wide/passenger_coach/blender/render_passenger_coach.py s sw se     # 方向を絞って試す
    python -X utf8 objects/vehicle/wide/passenger_coach/blender/render_passenger_coach.py --assemble   # 描かずに、途中の絵からシートだけ組む
    python -X utf8 objects/vehicle/wide/passenger_coach/blender/render_passenger_coach.py --out work/s733/sheets --name wide_passenger_coach.png   # 見本
方向を絞ったときも、途中の絵（--work）に 8 方向そろっていればシートを組む（4 方向ずつに分けて描ける）。形を直したら 8 方向とも描き直す
（組むときは、そこにある途中の絵を新旧を問わず使う）。1 回の Blender の呼び出しは 10 分まで（render.TIMEOUT を 600 秒にする）。
"""
import argparse
import os
import sys

from PIL import Image, ImageChops

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "blender"))
import post  # noqa: E402
import render  # noqa: E402

stem_dir = "wide_passenger_coach"   # 途中の絵の置き場（標準軌の build/blender/passenger_coach_2 と分ける）
KEYS = ("passenger_coach",)
DIRECTIONS = ("s", "w", "sw", "se", "n", "e", "ne", "nw")  # tools/vehicles.py の DIRECTIONS（dat の emptyimage の順）
CELL = 512
TIMEOUT = 600


def to_rgba(cell):
    """post のセル（RGB・透明色 #E7FFFF）を、透明を α 0 にした RGBA にする。不透明な画素は特別な色を避けてあるので、透明色には当たらない。"""
    clear = None
    for band, value in zip(cell.convert("RGB").split(), post.CLEAR):
        hit = band.point(lambda v, value=value: 255 if v == value else 0)
        clear = hit if clear is None else ImageChops.multiply(clear, hit)
    alpha = ImageChops.invert(clear)
    return Image.composite(cell.convert("RGBA"), Image.new("RGBA", cell.size, (0, 0, 0, 0)), alpha)


def assemble(workdir, out_png):
    """途中の絵（<方向>_raw.png）が 8 方向そろっていれば、シートを組んで書く。そろっていなければ False。"""
    raws = [os.path.join(workdir, f"{d}_raw.png") for d in DIRECTIONS]
    if not all(os.path.isfile(p) for p in raws):
        return False
    sheet = Image.new("RGBA", (CELL * len(DIRECTIONS), CELL), (0, 0, 0, 0))
    for i, p in enumerate(raws):
        sheet.paste(to_rgba(post.cell(p, CELL)), (i * CELL, 0))
    sheet.save(out_png)
    return True


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("directions", nargs="*", help=f"描く方向（{' '.join(DIRECTIONS)}。省くと全部）")
    ap.add_argument("--blender", help="Blender の実行ファイル（省くと環境変数 SHEET_BLENDER、PATH の blender）")
    ap.add_argument("--out", default=os.path.dirname(HERE), help="シートの置き場（既定は物のフォルダ）")
    ap.add_argument("--name", help="シートのファイル名（既定は <物>.png）")
    ap.add_argument("--work", default=os.path.join(ROOT, "build", "blender", stem_dir), help="途中の絵とログの置き場（既定は build/blender/wide_passenger_coach。git 無視）")
    ap.add_argument("--assemble", action="store_true", help="描かずに、途中の絵からシートだけ組む")
    a = ap.parse_args(argv)
    unknown = [d for d in a.directions if d not in DIRECTIONS]
    if unknown:
        ap.error(f"知らない方向: {' '.join(unknown)}")
    dirs = tuple(d for d in DIRECTIONS if d in a.directions) or DIRECTIONS
    out = os.path.abspath(a.out)
    work = os.path.abspath(a.work)
    os.makedirs(out, exist_ok=True)
    render.TIMEOUT = TIMEOUT
    for key in KEYS:
        kw = os.path.join(work, key)
        if not a.assemble:
            render.cells(os.path.join(HERE, f"{key}.py"), kw, dirs, a.blender, cell=CELL)
            print(f"[{key}] {' '.join(dirs)} を {kw} に描いた", flush=True)
        png = os.path.join(out, a.name or f"{key}.png")
        if assemble(kw, png):
            print(f"[{key}] {png} を書いた", flush=True)
        else:
            print(f"[{key}] 途中の絵が 8 方向そろっていないので、シートは書かない", flush=True)


if __name__ == "__main__":
    main()
