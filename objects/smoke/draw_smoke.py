"""煙の物（obj=smoke）の dat と、出る位置を確かめる印を書き出す（docs/smoke.md）。MIT License。

絵（chimney.png など）は Blender で描く（blender/render_smoke.py）。このスクリプトは絵を書かない。値の表は smoke_spec.py。

本体の煙は、絵のコマ（image[0]〜）を寿命の間に順に出し、少しずつ昇らせて左へ流す（obj/wolke.cc）。絵に向きは無い。
256 のセルの中の粒の中心が、出る位置との差になる:
- 工場の煙は、工場の dat の smoketile・smokeoffset がセルの左上のずれを決める。粒はセルの (128, 128) に描く。
- 車両の煙は、車両の基準点（タイルの中心 = セルの (128, 192)）の 32px 上に出る（vehicle_t::make_smoke）。
  粒をセルの (128, 192 - 上げる px) に描くと、出る高さが 32px + 上げる px になる。

yaml でなく dat を書き出すのは、煙の名前が画面に出ず、訳（text/）を置かないため（tools/test_text.py は yaml の名前を数える）。

使い方（書き出した dat は git に入れる）:
    python -X utf8 objects/smoke/draw_smoke.py
出る位置を確かめる印（桃色の不透明な丸。dat と PNG を別の場所に書く。git に入れない。Pillow が要る）:
    python -X utf8 objects/smoke/draw_smoke.py --marker --out build/smoke_marker
"""
import argparse
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from smoke_spec import CELL, SMOKES, frame_values  # noqa: E402

MARKER = (255, 40, 200, 255)


def marker_sheet(spec):
    """1 種の印。粒の中心に、コマごとの半径の丸を置く。"""
    from PIL import Image, ImageDraw
    out = Image.new("RGBA", (CELL * spec["frames"], CELL), (0, 0, 0, 0))
    cx, cy = spec["center"]
    for i, r in enumerate(frame_values(spec, "radius")):
        x = i * CELL + cx
        ImageDraw.Draw(out).ellipse([x - r, cy - r, x + r, cy + r], fill=MARKER)
    return out


def dat_text():
    lines = ["# 煙の物。この dat は draw_smoke.py が書き出す（絵は blender/render_smoke.py）。直すときはスクリプトを直して流し直す。"]
    for spec in SMOKES:
        lines += [
            "obj=smoke",
            f"name={spec['name']}",
            "copyright=pak256.LongScale チーム",
            f"# {spec['title']}",
        ]
        lines += [f"image[{i}]={spec['stem']}.0.{i}" for i in range(spec["frames"])]
        lines.append("-")
    return "\n".join(lines) + "\n"


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--marker", action="store_true", help="出る位置を確かめる印の PNG も書く（git に入れない）")
    ap.add_argument("--out", help="書き出す場所（省くとこのフォルダ。--marker では必ず渡す）")
    args = ap.parse_args()
    if args.marker and (not args.out or os.path.abspath(args.out) == HERE):
        ap.error("--marker は --out で別の場所に書く（コミットした絵を上書きしないため）")
    out = args.out or HERE
    os.makedirs(out, exist_ok=True)
    if args.marker:
        for spec in SMOKES:
            marker_sheet(spec).save(os.path.join(out, spec["stem"] + ".png"))
    with open(os.path.join(out, "smoke.dat"), "w", encoding="utf-8", newline="\n") as f:
        f.write(dat_text())


if __name__ == "__main__":
    main()
