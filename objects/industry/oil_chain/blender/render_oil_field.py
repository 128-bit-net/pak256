"""油田の絵（2x2 タイルのシート。向きごとの塊に、夏・雪の back と、コマの順の front）を Blender で描いて書き出す（#1087）。MIT License。

曲面の灰色の斑は level.py でならしてから、tools/greys.py でそろえる。灯りは ../../blender/lit.py。

使い方（Blender と Pillow が要る。CI では流さない。書き出した PNG は git に入れる）:
    python -X utf8 objects/industry/oil_chain/blender/render_oil_field.py
途中の絵とログは build/blender/oil_field/（git 無視）。
"""
import argparse
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "blender"))
sys.path.insert(0, os.path.join(ROOT, "objects", "industry", "blender"))
sys.path.insert(0, os.path.join(ROOT, "tools"))
from greys import level_art  # noqa: E402
import lit  # noqa: E402
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.dirname(HERE))
from level import level  # noqa: E402
from draw_oil_chain import OIL_FIELD  # noqa: E402

OUT = os.path.dirname(HERE)  # objects/industry/oil_chain/
SITE_ORIGIN = (256, 256)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--blender", help="Blender の実行ファイル（省くと環境変数 SHEET_BLENDER、PATH の blender）")
    ap.add_argument("--work", default=os.path.join(ROOT, "build", "blender", "oil_field"), help="途中の絵とログの置き場")
    a = ap.parse_args(argv)
    png = os.path.join(OUT, "oil_field.png")
    sheet = lit.render_layouts(os.path.join(HERE, "oil_field.py"), a.work, 2, SITE_ORIGIN, a.blender,
                               level=lambda img: level_art(level(img), "industry/oil_chain/oil_field"), anim=OIL_FIELD["anim"], layouts=OIL_FIELD["layouts"], keep=png)
    sheet.save(png, optimize=True)
    print("[oil_field] oil_field.png を書いた", flush=True)


if __name__ == "__main__":
    main()
