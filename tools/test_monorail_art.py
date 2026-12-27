"""モノレールの軌道・高架・橋・トンネルの絵に、灰色のまだら（#942）が無いことの検査（加工そのものの検査は test_greys.py）。MIT License。

本体は色を 8 段きざみに落とす。灰色の赤と緑が段の境の両側に分かれると、赤が 1 段上の画素が散って、まだらに見える。
コミット済みの PNG で、その画素の割合を見る。
"""
import os
import unittest

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SHEETS = [f"infra/monorail/{name}/{name}.png" for name in
          ("pak256_monorail_track", "pak256_monorail_track_elev", "pak256_monorail_track_tunnel", "pak256_monorail_track_bridge")]
CLEAR = (231, 255, 255)
GREY_RANGE = 32  # 3 色の差がこれ以下なら灰色とみなす
LIMIT = 0.01
# 坑口の土（茶色。差 25〜32 の画素がある。#1353）を灰色に数えない。greys.level_steps が灰色とみなす幅と同じ
MOUND_RANGE = 24


def reddish(image, grey_range=GREY_RANGE):
    """(赤が緑より上の段にある灰色の画素の数, 灰色の画素の数)"""
    rgb = image.convert("RGB")
    bad = total = 0
    for count, (r, g, b) in rgb.getcolors(rgb.width * rgb.height):
        if (r, g, b) == CLEAR or max(r, g, b) - min(r, g, b) > grey_range:
            continue
        total += count
        if r >> 3 > g >> 3:
            bad += count
    return bad, total


class MonorailArtTest(unittest.TestCase):
    def test_grey_is_not_mottled(self):
        for sheet in SHEETS:
            with self.subTest(sheet), Image.open(os.path.join(ROOT, sheet)) as image:
                bad, total = reddish(image, MOUND_RANGE if "_tunnel" in sheet else GREY_RANGE)
                self.assertGreater(total, 10000, "灰色の画素が少なすぎる（読む絵が違う）")
                self.assertLess(bad / total, LIMIT, f"赤が緑より 1 段上の灰色が {bad}/{total}")

    def test_check_finds_mottle(self):
        """赤だけを段の境の上に出した画素を 10% 混ぜると、割合に出る"""
        image = Image.new("RGB", (100, 100), (103, 103, 100))
        image.paste((104, 103, 100), (0, 0, 100, 5))
        image.paste(CLEAR, (0, 50, 100, 100))
        self.assertEqual(reddish(image), (500, 5000))


if __name__ == "__main__":
    unittest.main()
