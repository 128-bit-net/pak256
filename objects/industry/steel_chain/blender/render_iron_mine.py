"""鉄鉱山（3x3 タイルのシート）の絵を Blender で描いて書き出す（#1185）。MIT License。

使い方（Blender と Pillow が要る。CI では流さない。書き出した PNG は git に入れる）:
    python -X utf8 objects/industry/steel_chain/blender/render_iron_mine.py
途中の絵とログは build/blender/iron_mine/（git 無視）。共通の手順は sheet.py。
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sheet  # noqa: E402

if __name__ == "__main__":
    sheet.main("iron_mine", 3)
