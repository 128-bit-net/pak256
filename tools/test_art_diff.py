"""tools/art_diff.py の検査。"""
import os
import sys
import unittest

from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import art_diff  # noqa: E402


def sheet(*boxes, size=(8, 4)):
    """透過色の地に (色, 箱) を塗ったシート。セルの 1 辺は 4。"""
    im = Image.new("RGB", size, art_diff.KEY)
    for colour, box in boxes:
        im.paste(colour, box)
    return im


class ArtDiffTest(unittest.TestCase):
    def test_colour_change_has_no_outline_difference(self):
        lines = art_diff.report(sheet(((1, 2, 3), (0, 0, 2, 2))), sheet(((9, 2, 3), (0, 0, 2, 2))), 4)
        self.assertEqual(lines[:3], ["外形の差: なし", "変わった画素: 1 セル・4 画素", "  0.0: 4（外形 0）"])

    def test_shape_change_and_snow_pairs(self):
        base = sheet(((1, 2, 3), (0, 0, 2, 2)), ((1, 2, 3), (4, 0, 6, 2)))
        case = sheet(((1, 2, 3), (0, 0, 2, 3)), ((1, 2, 3), (4, 0, 6, 2)), ((5, 5, 5), (4, 0, 5, 1)))
        lines = art_diff.report(base, case, 4, [((0, 0), (0, 1))])
        self.assertEqual(lines[0], "外形の差: 1 セル・2 画素")
        self.assertEqual(lines[1], "変わった画素: 2 セル・3 画素")
        self.assertEqual(lines[-1], "雪/夏 0.0=0.1: 1/2")

    def test_alpha_zero_is_transparent_and_sizes_may_differ(self):
        clear = Image.new("RGBA", (4, 4), (10, 20, 30, 0))
        self.assertEqual(art_diff.report(clear, sheet(), 4), ["外形の差: なし", "変わった画素: なし"])

    def test_snow_cell_outside_the_sheet_is_refused(self):
        for pair in (((0, 0), (1, 0)), ((0, 2), (0, 0))):
            with self.assertRaises(ValueError):
                art_diff.report(sheet(), sheet(), 4, [pair])

    def test_bad_cell_text_is_refused(self):
        for text in ("0.0", "0=1", "a.0=1.0"):
            with self.assertRaises(ValueError):
                art_diff.parse_pair(text)


if __name__ == "__main__":
    unittest.main()
