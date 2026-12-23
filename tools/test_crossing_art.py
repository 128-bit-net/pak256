"""踏切・跳ね橋・架線の絵（#955）の検査。コミット済みの PNG の、灰色のまだらと警報灯の光る赤を見る。MIT License。

本体は色を 8 段きざみに落とす。赤だけが 1 段上の灰色の画素が散ると、赤紫のまだらに見える（tools/test_rail_art.py と同じ見方）。
"""
import os
import re
import sys
import unittest

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import ami_way  # noqa: E402
from test_rail_art import CELL, CLEAR, colors, pinkish  # noqa: E402

LAMP = (0xFF, 0x21, 0x1D)
WAY_KINDS = {"crossing": "CROSSINGS", "canal_crossing": "DRAWBRIDGES", "catenary": "MASTS", "tram_catenary": "MASTS"}
# dat のキー（踏切の向きと開閉）ごとの、奥の絵のセルの列（AMI の並び）。奇数の列が閉じた絵
CLOSED_COLUMNS = (1, 3)


def sheets(*kinds):
    """[(名前, way.json の中身, PNG の道)]"""
    found = []
    for name, path in sorted(ami_way.specs().items()):
        spec = ami_way.load_spec(path)
        if spec["kind"] in kinds:
            found.append((name, spec, os.path.join(os.path.dirname(path), name + ".png")))
    return found


class CrossingArtTest(unittest.TestCase):
    def test_every_sheet_uses_a_known_look(self):
        """look は ami_way_crossing の表の名前（Blender の外では読めないので、ソースで見る）"""
        with open(os.path.join(ROOT, "tools", "ami_way_crossing.py"), encoding="utf-8") as f:
            text = f.read()
        found = sheets(*WAY_KINDS)
        self.assertEqual(len(found), 13)
        for name, spec, _ in found:
            start = text.index(f"\n{WAY_KINDS[spec['kind']]} = {{")
            names = re.findall(r'"(\w+)": dict\(', text[start:text.index("\n\n\n", start)])
            self.assertIn(spec.get("look"), names, name)

    def test_lamps_glow_only_in_closed_pictures(self):
        """閉じた絵（夏・雪 × 2 向き × 奥・手前）には警報灯の光る赤があり、開いた絵には無い"""
        found = sheets("crossing")
        self.assertEqual(len(found), 6)
        for name, _, png in found:
            with self.subTest(name), Image.open(png) as image:
                sheet = image.convert("RGB")
                for row in range(4):
                    for col in range(4):
                        cell = sheet.crop((col * CELL, row * CELL, (col + 1) * CELL, (row + 1) * CELL))
                        count = sum(n for n, color in colors(cell) if color == LAMP)
                        if col in CLOSED_COLUMNS:
                            self.assertGreater(count, 8, (row, col))
                        else:
                            self.assertEqual(count, 0, (row, col))

    def test_no_pink_in_grey_wires_and_masts(self):
        for name, _, png in sheets("catenary", "tram_catenary"):
            with self.subTest(name), Image.open(png) as image:
                sheet = image.convert("RGB")
                sheet.paste(CLEAR, (0, 0, 2 * CELL, CELL))  # アイコンとカーソル
                bad, total = pinkish(colors(sheet))
                self.assertGreater(total, 5000)
                self.assertLess(bad / total, 0.005, f"赤紫が {bad}/{total}")

    def test_no_pink_in_crossings(self):
        """踏切・跳ね橋の夏の絵。写した道路と線路の画素も含むので、許す割合は架線より大きい"""
        for name, _, png in sheets("crossing", "canal_crossing"):
            with self.subTest(name), Image.open(png) as image:
                bad, total = pinkish(colors(image.convert("RGB").crop((0, 0, 4 * CELL, 2 * CELL))))
                self.assertGreater(total, 5000)
                self.assertLess(bad / total, 0.01, f"赤紫が {bad}/{total}")


if __name__ == "__main__":
    unittest.main()
