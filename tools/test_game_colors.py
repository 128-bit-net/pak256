"""tools/game_colors.py（ゲームの色に落とした見た目と数字）の検査。MIT License。"""
import contextlib
import io
import os
import subprocess
import tempfile
import unittest

import numpy as np
from PIL import Image

import game_colors

CLEAR = (231, 255, 255)


def stripes(a, b, size=16):
    """縦の 1 画素おきに a と b"""
    rgb = np.empty((size, size, 3), np.uint8)
    rgb[:, 0::2], rgb[:, 1::2] = a, b
    return rgb


def read(rgb):
    buf = io.BytesIO()
    Image.fromarray(rgb).save(buf, "PNG")
    buf.seek(0)
    return game_colors.load(buf)


class GameColorsTest(unittest.TestCase):
    def test_shades_inside_one_step_disappear(self):
        rgb, opaque = read(stripes((97, 97, 97), (102, 102, 102)))
        m = game_colors.measure(rgb, opaque)
        self.assertEqual((m["original"], m["game"], m["steps"]), (100.0, 0.0, {12: 100.0}))
        self.assertTrue(game_colors.is_flat(m))

    def test_shades_across_a_step_stay(self):
        rgb, opaque = read(stripes((95, 95, 95), (97, 97, 97)))
        m = game_colors.measure(rgb, opaque)
        self.assertEqual((m["game"], m["magenta"], m["green"]), (100.0, 0.0, 0.0))
        self.assertFalse(game_colors.is_flat(m))

    def test_color_casts(self):
        for color, want in (((48, 40, 48), (100.0, 0.0)), ((48, 40, 40), (100.0, 0.0)), ((40, 48, 40), (0.0, 100.0)),
                            ((48, 48, 40), (0.0, 0.0)), ((48, 48, 32), (0.0, 100.0))):
            rgb, opaque = read(stripes(color, color))
            m = game_colors.measure(rgb, opaque)
            self.assertEqual((m["magenta"], m["green"]), want, color)

    def test_surface_selection(self):
        rgb = stripes((60, 60, 60), (200, 200, 200))
        rgb[0] = CLEAR
        rgba = np.dstack([rgb, np.full(rgb.shape[:2], 255, np.uint8)])
        rgba[1, :, 3] = 0
        got, opaque = read(rgba)
        self.assertEqual(int(opaque.sum()), 14 * 16)
        self.assertEqual(int(game_colors.select(got, opaque, high=100).sum()), 14 * 8)
        self.assertEqual(int(game_colors.select(got, opaque, near="C8C8C8", tol=4).sum()), 14 * 8)
        self.assertEqual(int(game_colors.select(got, opaque, rect=(0, 2, 2, 2)).sum()), 4)
        self.assertEqual(int(game_colors.select(got, opaque, exclude=[(0, 0, 16, 8)]).sum()), 8 * 16)

    def test_survey_finds_only_lost_shades(self):
        for a, b, want in (((97, 97, 97), (102, 102, 102), 0), ((95, 95, 95), (97, 97, 97), 0)):
            self.assertEqual(game_colors.survey(*read(stripes(a, b)))[0], want)  # 2 色は VARIED に足りない
        varied = np.repeat((96 + np.arange(16, dtype=np.uint8) % 8)[None, :, None], 16, axis=0).repeat(3, axis=2)
        self.assertEqual(game_colors.survey(*read(varied))[0], 16 * 16)

    def test_compares_with_the_base_commit(self):
        with tempfile.TemporaryDirectory() as root:
            def git(*args):
                subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", "-c", "commit.gpgsign=false", *args],
                               cwd=root, check=True, capture_output=True)
            git("init", "-q")
            path = os.path.join(root, "絵.png")
            Image.fromarray(stripes((95, 95, 95), (97, 97, 97))).save(path)
            git("add", ".")
            git("commit", "-qm", "before")
            Image.fromarray(stripes((97, 97, 97), (102, 102, 102))).save(path)
            out, here = io.StringIO(), os.getcwd()
            os.chdir(root)
            try:
                with contextlib.redirect_stdout(out):
                    self.assertEqual(game_colors.main(["--base", "HEAD", "--size", "8"]), 0)
            finally:
                os.chdir(here)
            text = out.getvalue()
            self.assertIn("元 100% / ゲーム 100%", text)
            self.assertIn("元 100% / ゲーム 0%", text)
            with Image.open(os.path.join(root, "build", "game_colors", "絵.png")) as figure:
                self.assertEqual(figure.size, ((8 * 4 + 8) * 4 - 8, 8 + 8 + 8 * 4))


if __name__ == "__main__":
    unittest.main()
