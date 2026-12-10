"""#421 の compose.py を、切り出しを広げて使う（#426）。MIT License。

使い方: python -X utf8 compose426.py <撮った画像のフォルダ> <出力のフォルダ> <幅> <高さ> <場面の名前>...
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "2026-12-09_ingame-check-screens"))
import compose  # noqa: E402

src, dst, compose.W, compose.H = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
for title in sys.argv[5:]:
    compose.compose(src, dst, title)
