"""道のアイコン（tools/way_icons.py。#553）の検査。MIT License。"""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ami_way  # noqa: E402
import way_icons  # noqa: E402
from PIL import Image  # noqa: E402


class WayIcons(unittest.TestCase):
    def test_committed_icons_are_current(self):
        """置き場のシートのアイコンのセルが、今のシートと設定から way_icons が描く物と同じ（描き忘れと古い絵を見つける）。"""
        found = ami_way.specs()
        names = [n for n in found if ami_way.load_spec(found[n]).get("kind") not in ami_way.CROSSING_KINDS]
        self.assertTrue(names)
        for name in names:
            with self.subTest(name):
                sheet, dat = way_icons.load_thing(name, found)
                r, c = way_icons.cell_of(dat["icon"])
                x, y = c * way_icons.CELL, r * way_icons.CELL
                cell = sheet.crop((x, y, x + way_icons.CELL, y + way_icons.CELL))
                expected = Image.new("RGB", cell.size, way_icons.CLEAR)
                expected.paste(way_icons.make_icon(name, sheet, dat, found), (0, 0))
                self.assertEqual(cell.tobytes(), expected.tobytes(),
                                 f"python -X utf8 tools/way_icons.py {name} を流してコミットする")

    def test_icon_size_matches_menuconf(self):
        """アイコンの大きさは icon_height（本体が拡大も縮小もしない）。"""
        with open(os.path.join(way_icons.ROOT, "config", "menuconf.tab"), encoding="utf-8", errors="replace") as f:
            values = [line.split("=", 1)[1].split("#")[0].strip() for line in f if line.strip().startswith("icon_height")]
        self.assertEqual(values, [str(way_icons.ICON)])


if __name__ == "__main__":
    unittest.main()
