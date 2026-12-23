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

    def test_moved_picture_gives_same_image(self):
        _, data = self.data(sheet_with(2, (200, 0, 0)), sheet_with(20, (200, 0, 0)))
        sizes = [(10, 8)]
        a, b = (art_history.compose([data[n]], sizes, 2) for n in ("0", "1"))
        self.assertEqual(a.tobytes(), b.tobytes())

    def test_night_keeps_lit_window_colour(self):
        out = art_history.night_of(sheet_with(2, (0x57, 0x65, 0x6F)))
        self.assertEqual(out.getpixel((2, 4))[:3], (0xD3, 0xC3, 0x80))


if __name__ == "__main__":
    unittest.main()
