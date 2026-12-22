"""tools/zoom_preview.py（縮小表示の下見）の検査。MIT License。"""
import unittest

from PIL import Image

import zoom_preview


class RezoomTest(unittest.TestCase):
    def sprite(self, width):
        img = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
        for x in range(width):
            for y in range(4):
                img.putpixel((x, y), (80, 80, 80, 255))
        return img

    def test_full_size_keeps_every_pixel(self):
        self.assertEqual(len(zoom_preview.rezoom(self.sprite(5), 1, 1)), 20)

    def test_zoom_out_truncates_width_and_height(self):
        # 幅 5 の絵は半分で 2 列（本体は切り捨てる。端の列が落ちる）
        self.assertEqual(sorted(zoom_preview.rezoom(self.sprite(5), 1, 2)), [(0, 0), (0, 1), (1, 0), (1, 1)])


if __name__ == "__main__":
    unittest.main()
