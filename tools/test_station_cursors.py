"""駅・停留所・港・空港の建物のカーソル（tools/station_cursors.py。#1162）の検査。MIT License。"""
import glob
import os
import re
import sys
import unittest

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import station_cursors  # noqa: E402


class StationCursorTest(unittest.TestCase):
    def test_every_building_has_current_cursor(self):
        """道具で建てる建物は、表に cursor があり、PNG が今のシートから組んだ物と同じ（描き忘れ・付け忘れを見つける）。"""
        count = 0
        for path, obj in station_cursors.tables():
            name = station_cursors.name_of(path)
            with self.subTest(name=name):
                self.assertEqual(obj.get("cursor"), station_cursors.cursor_value(path, obj), f"{name}: 表の cursor")
                with Image.open(station_cursors.png_path(path)) as im:
                    self.assertEqual(im.convert("RGBA").tobytes(), station_cursors.compose(path, obj)[0].tobytes(),
                                     f"{name}: python -X utf8 tools/station_cursors.py を流していない")
            count += 1
        self.assertGreaterEqual(count, 38)

    def test_cursor_has_a_picture(self):
        for path, _ in station_cursors.tables():
            with Image.open(station_cursors.png_path(path)) as im:
                self.assertIsNotNone(im.convert("RGBA").getbbox(alpha_only=True), station_cursors.name_of(path))

    def test_depot_dats_have_cursor(self):
        """車庫（手で書いた dat）にもカーソルがある。"""
        dats = glob.glob(os.path.join(station_cursors.ROOT, "infra", "*", "*_depot", "*.dat"))
        self.assertTrue(dats)
        for path in dats:
            with open(path, encoding="utf-8") as f:
                self.assertRegex(f.read(), re.compile(r"(?m)^cursor="), path)


if __name__ == "__main__":
    unittest.main()
