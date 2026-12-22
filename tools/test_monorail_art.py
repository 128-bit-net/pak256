"""モノレールの軌道・高架・トンネルの絵に、灰色のまだら（#942）が無いことと、灰色をそろえる加工（ami_way_hooks.level_greys）の検査。MIT License。

本体は色を 8 段きざみに落とす。灰色の赤と緑が段の境の両側に分かれると、赤が 1 段上の画素が散って、まだらに見える。
コミット済みの PNG で、その画素の割合を見る。
"""
import os
import sys
import unittest

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ami_way_hooks  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SHEETS = [f"infra/monorail/{name}/{name}.png" for name in
          ("pak256_monorail_track", "pak256_monorail_track_elev", "pak256_monorail_track_tunnel")]
CLEAR = (231, 255, 255)
GREY_RANGE = 32  # 3 色の差がこれ以下なら灰色とみなす
LIMIT = 0.01


def reddish(image):
    """(赤が緑より上の段にある灰色の画素の数, 灰色の画素の数)"""
    rgb = image.convert("RGB")
    bad = total = 0
    for count, (r, g, b) in rgb.getcolors(rgb.width * rgb.height):
        if (r, g, b) == CLEAR or max(r, g, b) - min(r, g, b) > GREY_RANGE:
            continue
        total += count
        if r >> 3 > g >> 3:
            bad += count
    return bad, total


class MonorailArtTest(unittest.TestCase):
    def test_grey_is_not_mottled(self):
        for sheet in SHEETS:
            with self.subTest(sheet), Image.open(os.path.join(ROOT, sheet)) as image:
                bad, total = reddish(image)
                self.assertGreater(total, 10000, "灰色の画素が少なすぎる（読む絵が違う）")
                self.assertLess(bad / total, LIMIT, f"赤が緑より 1 段上の灰色が {bad}/{total}")

    def test_check_finds_mottle(self):
        """赤だけを段の境の上に出した画素を 10% 混ぜると、割合に出る"""
        image = Image.new("RGB", (100, 100), (103, 103, 100))
        image.paste((104, 103, 100), (0, 0, 100, 5))
        image.paste(CLEAR, (0, 50, 100, 100))
        self.assertEqual(reddish(image), (500, 5000))


def filled(rgb, size=9):
    return np.full((size, size, 3), rgb, np.uint8)


class LevelGreysTest(unittest.TestCase):
    def test_three_channels_share_a_step(self):
        out = ami_way_hooks.level_greys(filled((104, 103, 100)))
        self.assertEqual(set(np.unique(out >> 3)), {103 >> 3})

    def test_lone_dot_is_smoothed_and_line_is_kept(self):
        image = filled((100, 100, 100))
        image[4, 4] = 108
        self.assertEqual(ami_way_hooks.level_greys(image)[4, 4, 1] >> 3, 100 >> 3)
        image[4, :] = 108
        self.assertEqual(set(ami_way_hooks.level_greys(image)[4, :, 1] >> 3), {108 >> 3})

    def test_never_makes_a_glowing_color(self):
        for grey in ami_way_hooks.GLOWING_GREYS:
            with self.subTest(hex(grey)):
                r, g, b = (int(c) for c in ami_way_hooks.level_greys(filled((grey, grey, grey - 1)))[4, 4])
                self.assertFalse(r == g == b and g in ami_way_hooks.GLOWING_GREYS, (r, g, b))

    def test_leaves_colors_and_clear_untouched(self):
        for rgb in (CLEAR, (200, 60, 40), (90, 130, 96)):
            with self.subTest(rgb):
                np.testing.assert_array_equal(ami_way_hooks.level_greys(filled(rgb)), filled(rgb))


if __name__ == "__main__":
    unittest.main()
