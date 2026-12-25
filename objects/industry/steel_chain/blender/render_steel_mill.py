"""製鉄所（4x4 タイルのシート。溶けた鉄を含む）の絵を Blender で描いて書き出す（#1185）。MIT License。

使い方（Blender と Pillow が要る。CI では流さない。書き出した PNG は git に入れる）:
    python -X utf8 objects/industry/steel_chain/blender/render_steel_mill.py
途中の絵とログは build/blender/steel_mill/（git 無視）。共通の手順は sheet.py。
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sheet  # noqa: E402

if __name__ == "__main__":
    sheet.main("steel_mill", 4)
