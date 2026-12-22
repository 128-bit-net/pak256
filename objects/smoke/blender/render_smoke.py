"""煙 4 種の絵（chimney.png・diesel.png・steam.png・ship.png）を Blender で描いて書き出す（docs/smoke.md）。MIT License。

シートは 256 のセルを横にコマの順に並べた RGBA（半透明を残す。縮め方は finish.py）。dat は書かない（../draw_smoke.py が書く）。値の表は ../smoke_spec.py。

使い方（Blender と Pillow が要る。CI では流さない。書き出した PNG は git に入れる）:
    python -X utf8 objects/smoke/blender/render_smoke.py               # 4 種
    python -X utf8 objects/smoke/blender/render_smoke.py steam ship    # 種類を絞る
    python -X utf8 objects/smoke/blender/render_smoke.py --assemble    # 描かずに、途中の絵からシートだけ組む（不透明度・色だけを変えたとき。濃さ thick・模様 seed は描き直す）
途中の絵とログは build/blender/smoke/<煙>/（git 無視）。
"""
import argparse
import os
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.dirname(HERE)  # objects/smoke/
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path[:0] = [os.path.join(ROOT, "tools", "blender"), HERE, OUT]
import finish  # noqa: E402
import render  # noqa: E402
from smoke_spec import BY_STEM  # noqa: E402


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("smokes", nargs="*", help=f"描く煙（{' '.join(BY_STEM)}。省くと全部）")
    ap.add_argument("--assemble", action="store_true", help="描かずに、途中の絵からシートだけ組む")
    ap.add_argument("--blender", help="Blender の実行ファイル（省くと環境変数 SHEET_BLENDER、PATH の blender）")
    ap.add_argument("--work", default=os.path.join(ROOT, "build", "blender", "smoke"), help="途中の絵とログの置き場")
    ap.add_argument("--out", default=OUT, help="シートの置き場")
    a = ap.parse_args(argv)
    unknown = [s for s in a.smokes if s not in BY_STEM]
    if unknown:
        ap.error(f"知らない煙: {' '.join(unknown)}")
    os.makedirs(a.out, exist_ok=True)
    for stem in a.smokes or BY_STEM:
        spec, work = BY_STEM[stem], os.path.join(os.path.abspath(a.work), stem)
        if not a.assemble:
            os.makedirs(work, exist_ok=True)
            names = [f"{stem}_{i}" for i in range(spec["frames"])]
            cmd = render.command(render.find_blender(a.blender), os.path.join(HERE, "smoke.py"), work, names)
            render.run_blender(cmd, os.path.join(work, "blender.log"))
        raws = []
        for i in range(spec["frames"]):
            path = finish.raw_path(work, stem, i)
            if not os.path.isfile(path):
                sys.exit(f"[smoke] 途中の絵が無い: {path}")
            with Image.open(path) as im:
                raws.append(im.convert("RGBA"))
        finish.sheet(spec, raws).save(os.path.join(a.out, f"{stem}.png"), optimize=True)
        print(f"[smoke] {stem}.png を書いた（{spec['frames']} コマ）", flush=True)


if __name__ == "__main__":
    main()
