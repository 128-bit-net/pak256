"""tools/playercolor.py の段の境・面の重なり・過半の決まり。MIT License。"""
import unittest

from PIL import Image

import playercolor

SS = 3
CLEAR = (231, 255, 255)


def square(x0, y0, x1, y1):
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


class PlayerColorTest(unittest.TestCase):
    def test_step_boundaries(self):
        self.assertEqual([playercolor.step(k) for k in (1.06, 1.05, 0.95, 0.94, 0.8, 0.79)], [6, 5, 5, 4, 4, 3])

    def test_majority_and_occlusion(self):
        mask = playercolor.Mask()
        size = (4 * SS, SS)
        mask.polygon(size, square(0, 0, 3 * SS - 1, SS - 1), 1.0)  # 左の 3 画素
        mask.polygon(size, square(SS, 0, 2 * SS - 1, SS - 1))  # 普通の面が 2 画素目を隠す
        mask.polygon(size, square(3 * SS, 0, 3 * SS + 1, 1), 1.0)  # 4 画素目は 9 点中 4 点（過半でない）
        out = mask.apply(Image.new("RGB", (4, 1), (10, 20, 30)), SS, CLEAR)
        band = playercolor.PC1[5]
        self.assertEqual([out.getpixel((x, 0)) for x in range(4)], [band, (10, 20, 30), band, (10, 20, 30)])

    def test_clear_pixels_stay_clear(self):
        mask = playercolor.Mask()
        mask.polygon((SS, SS), square(0, 0, SS - 1, SS - 1), 1.0)
        self.assertEqual(mask.apply(Image.new("RGB", (1, 1), CLEAR), SS, CLEAR).getpixel((0, 0)), CLEAR)


if __name__ == "__main__":
    unittest.main()
