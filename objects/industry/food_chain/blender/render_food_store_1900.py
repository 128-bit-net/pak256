"""食料品店の 1959 年までの形（food_store_1900.py）の絵を描いて書き出す（#1606）。手順は render_food_store.py。MIT License。

使い方（Blender と Pillow と numpy が要る。CI では流さない。書き出した PNG は git に入れる）:
    python -X utf8 objects/industry/food_chain/blender/render_food_store_1900.py
途中の絵とログは build/blender/food_store_1900/（git 無視）。
"""
import render_food_store as R
from draw_food_chain import STORE_OLD

if __name__ == "__main__":
    R.main(STORE_OLD)
