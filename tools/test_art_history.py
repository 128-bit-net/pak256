"""tools/art_history.py の検査: 位置だけの違いは同じ画像になり、変わった物にだけ線が付く。MIT License。"""
import unittest

from PIL import Image

import art_history


def sheet_with(x, color):
    img = Image.new("RGBA", (32, 32), art_history.CLEAR + (255,))
    img.paste(color + (255,), (x, 4, x + 6, 10))
    return img


class ArtHistoryTest(unittest.TestCase):
    def data(self, *sheets):
        item = {"cell": 32, "col": 0, "row": 0}
        config = {"items": [item], "versions": [{"name": str(n)} for n in range(len(sheets))]}
        data = {str(n): [None if s is None else art_history.cut(s, item)] for n, s in enumerate(sheets)}
        return config, data

    def test_changed_ignores_position_and_missing_versions(self):
        config, data = self.data(None, sheet_with(2, (200, 0, 0)), None, sheet_with(20, (200, 0, 0)), sheet_with(20, (0, 0, 200)))
        marks = art_history.changed(config, data)
        self.assertEqual([marks[str(n)][0] for n in range(5)], [False, True, False, False, True])

    def test_compose_centres_each_picture_and_marks_only_the_changed(self):
        parts = [Image.new("RGBA", (4, 4), (200, 0, 0, 255)), Image.new("RGBA", (6, 2), (0, 0, 200, 255))]
        sizes = [(10, 8), (8, 8)]   # 物より大きい枠の中央に置く
        out = art_history.compose([parts], sizes, 1, marks=[False, True])
        left = art_history.SIDE, art_history.SIDE + 10 + art_history.GAP
        top = art_history.TOP
        self.assertEqual(out.getpixel((left[0] + 3, top + 2)), (200, 0, 0))
        self.assertEqual(out.getpixel((left[0] + 2, top + 2)), art_history.BACKGROUND)
        self.assertEqual(out.getpixel((left[1] + 1, top + 3)), (0, 0, 200))
        line = top + 8 + art_history.LINE_DROP
        self.assertEqual(out.getpixel((left[1] + 1, line)), (255, 255, 255))
        self.assertEqual(out.getpixel((left[0] + 3, line)), art_history.BACKGROUND)

    def test_night_darkens_and_keeps_lit_window_colour(self):
        lit = art_history.night_of(sheet_with(2, (0x57, 0x65, 0x6F)))
        self.assertEqual(lit.getpixel((2, 4))[:3], (0xD3, 0xC3, 0x80))
        plain = art_history.night_of(sheet_with(2, (200, 100, 200)))
        self.assertEqual(plain.getpixel((2, 4))[:3], (63, 31, 94))


if __name__ == "__main__":
    unittest.main()
