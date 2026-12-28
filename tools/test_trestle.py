"""谷を渡る鉄橋（pak256_*_rail_bridge_trestle。#1445）の確かめ。MIT License。

シートは今の橋のシートに部材を重ねた物（objects/bridge/trestle/blender/render_trestle.py）。床・レール・枕木の画素と dat の値が今の橋と同じで、
今の橋の青い鋼が残らないことを見る。
"""
import os
import re
import unittest

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CLEAR = (231, 255, 255)
CELL = 512
PAIRS = (("rail", "pak256_rail_bridge"), ("narrow", "pak256_narrow_rail_bridge"))
PILLAR_ROW = 2  # 橋脚のセルの行（描き直す）
CURSOR_SIGN = 188  # カーソルのセル（0.1）のこの行より上は道具の印。塗り替えない


def path(group, name, ext):
    return os.path.join(ROOT, "infra", group, name, f"{name}.{ext}")


def steel(p):
    """今の橋の青い鋼（render_trestle.py の repaint が塗り替える画素）。塗り替えた灰緑は B が G より暗い。"""
    return p[2] - p[0] >= 12 and max(p) < 172


def blue(p):
    return steel(p) and p[2] > p[1]


def dat_lines(group, name):
    with open(path(group, name, "dat"), encoding="utf-8") as f:
        return [ln for ln in f.read().split("\n") if ln and not ln.startswith("#")]


class TrestleTest(unittest.TestCase):
    def test_dat_is_same_as_current_bridge(self):
        for group, name in PAIRS:
            new = name + "_trestle"
            want = [re.sub(re.escape(name) + r"(?=\.\d)", new, ln).replace(f"name={name}", f"name={new}") for ln in dat_lines(group, name)]
            self.assertEqual(dat_lines(group, new), want, new)

    def test_deck_pixels_unchanged_and_no_blue(self):
        for group, name in PAIRS:
            new = name + "_trestle"
            with Image.open(path(group, name, "png")) as a, Image.open(path(group, new, "png")) as b:
                self.assertEqual(a.size, b.size, new)
                old, got = a.convert("RGB").load(), b.convert("RGB").load()
                changed, left = [], []
                for y in range(a.height):
                    if y // CELL == PILLAR_ROW:
                        continue
                    for x in range(a.width):
                        if (y < CELL and x < CELL) or (y < CURSOR_SIGN and CELL <= x < 2 * CELL):  # アイコンとカーソルの印
                            continue
                        p, q = old[x, y], got[x, y]
                        if p != CLEAR and not steel(p) and p != q:
                            changed.append((x, y))
                        if q != CLEAR and blue(q):
                            left.append((x, y))
            self.assertEqual((len(changed), changed[:5]), (0, []), f"{new}: 今の橋の床・レールの画素が変わった")
            self.assertEqual((len(left), left[:5]), (0, []), f"{new}: 青い鋼が残る")


if __name__ == "__main__":
    unittest.main()
