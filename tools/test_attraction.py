"""競技場（objects/city/attraction/。#1093）の表と絵の検査。MIT License。

- 表（.yaml）が draw_attraction.py の出力と同じ。街の成長で建つ観光地（build_time あり）で、登場は 1950 年以降、4 つの向き。訳がある。
- 4 つの向き × 16 升 × 季節の参照がそろい、back の引くセルが空でない。夜の灯りの front が、どの向き・季節にもある。
    python -X utf8 -m unittest tools/test_attraction.py
"""
import os
import sys
import unittest

import yaml
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
FOLDER = os.path.join(ROOT, "objects", "city", "attraction")
sys.path[:0] = [FOLDER]
import draw_attraction as D  # noqa: E402

CELL, N = D.CELL, D.N


class StadiumTest(unittest.TestCase):
    def test_table(self):
        for b in D.BUILDINGS:
            with open(os.path.join(FOLDER, f"{b['key']}.yaml"), encoding="utf-8") as f:
                text = f.read()
            self.assertEqual(text, D.table(b))
            d = yaml.safe_load(text)
            self.assertEqual((d["obj"], d["type"], d["dims"]), ("building", "cur", f"{N},{N},{D.LAYOUTS}"))
            self.assertGreater(d["build_time"], 0)
            self.assertGreaterEqual(d["intro_year"], 1950)
            for lang in ("ja", "en"):
                with open(os.path.join(ROOT, "text", f"{lang}.tab"), encoding="utf-8") as f:
                    self.assertIn(d["name"], f.read().splitlines())

    def test_cells(self):
        for b in D.BUILDINGS:
            with Image.open(os.path.join(FOLDER, f"{b['key']}.png")) as im:
                self.assertEqual(im.mode, "RGBA")
                self.assertEqual(im.size, (CELL * N * D.LAYOUTS, CELL * N * len(D.SEASONS) * 2))
                sheet = im.copy()
            d = yaml.safe_load(D.table(b))
            lit = set()
            for image in ("backimage", "frontimage"):
                for layout, ys in d[image].items():
                    for y, xs in ys.items():
                        for x, heights in xs.items():
                            for season, ref in heights[0][0].items():
                                name, *offset = ref.split(",")
                                stem, row, col = name.split(".")
                                self.assertEqual((stem, offset), (b["key"], ["-128", "-128"]))
                                box = (int(col) * CELL, int(row) * CELL, (int(col) + 1) * CELL, (int(row) + 1) * CELL)
                                empty = sheet.crop(box).getchannel("A").getbbox() is None
                                if image == "backimage":
                                    self.assertFalse(empty, ref)
                                elif not empty:
                                    lit.add((layout, season))
            self.assertEqual(lit, {(layout, s) for layout in range(D.LAYOUTS) for s in range(4)})


if __name__ == "__main__":
    unittest.main()
