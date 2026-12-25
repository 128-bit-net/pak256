"""道のアイコン（tools/way_icons.py。#553）の検査。MIT License。"""
import os
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ami_way  # noqa: E402
import way_icons  # noqa: E402
import way_icon_shape  # noqa: E402
import specialcolors  # noqa: E402
from PIL import Image  # noqa: E402


class ShapeTest(unittest.TestCase):
    """way_icon_shape.py は、ツールバーのアイコンの角の形と、地面の色の丸めと同じ（#1195）。"""

    def test_same_as_toolbar_icons_and_ground(self):
        for folder in (("ground", "temperate"), ("gui",)):
            sys.path.insert(0, os.path.join(way_icons.ROOT, "objects", *folder))
        import draw_ground
        import icon_parts
        for margin in (0, 1):
            self.assertEqual(way_icon_shape.rounded(margin).tobytes(), icon_parts._rounded(margin).tobytes())
        colors = [((c >> 16) & 255, (c >> 8) & 255, c & 255) for c in sorted(specialcolors.SPECIAL)]
        for color in colors + [(-5, 127.6, 300), (0, 0, 0), (255, 255, 255)]:
            self.assertEqual(way_icon_shape.rgba(*color), draw_ground.rgba(*color), color)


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

    def test_write_changes_only_the_icon_cell(self):
        found = ami_way.specs()
        for name in ("pak256_rail", "pak256_rail_depot"):
            with self.subTest(name), tempfile.TemporaryDirectory() as tmp:
                before, dat = way_icons.load_thing(name, found)
                path = os.path.join(tmp, "sheet.png")
                marked = before.copy()
                r, c = way_icons.cell_of(dat["icon"])
                x, y = c * way_icons.CELL, r * way_icons.CELL
                marked.paste((1, 2, 3), (x, y, x + way_icons.CELL, y + way_icons.CELL))  # 前のアイコンの消し残しを見る
                marked.save(path)
                way_icons.write(path, name, found)
                with Image.open(path) as im:
                    after = im.convert("RGB")
                self.assertEqual(after.tobytes(), before.tobytes())

    def test_icons_have_no_special_colors(self):
        """makeobj が特別な色（プレーヤーの色・灯り・透明）として扱う色を使わない。"""
        found = ami_way.specs()
        sheet, dat = way_icons.load_thing("pak256_rail", found)
        bad = next(v for v in sorted(specialcolors.SPECIAL)
                   if (v >> 16, v >> 8 & 255, v & 255) != way_icons.CLEAR)
        ground = Image.new("RGB", (way_icons.ICON, way_icons.ICON), (bad >> 16, bad >> 8 & 255, bad & 255))
        with mock.patch.object(way_icons, "gradient", return_value=ground):  # 地の色が特別な色でもずらして描く
            icon = way_icons.make_icon("pak256_rail", sheet, dat, found)
        used = {r << 16 | g << 8 | b for _, (r, g, b) in icon.getcolors(way_icons.ICON ** 2)}
        self.assertFalse((used - {0xE7FFFF}) & specialcolors.SPECIAL)

    def test_corner_rules(self):
        rail = way_icons.resolve("pak256_rail_catenary", {"obj": "way-object", "waytype": "track"})
        tram = way_icons.resolve("pak256_tram_catenary", {"obj": "way-object", "waytype": "tram_track"})
        self.assertEqual((rail["color"], rail["under"], rail["tr"]), ("rail", "pak256_rail", "@bolt"))
        self.assertEqual((tram["color"], tram["under"]), ("tram", "pak256_tram_track"))
        depot = way_icons.resolve("pak256_rail_depot", {"obj": "building", "type": "depot", "waytype": "track"})
        self.assertEqual(depot["tl"], "@depot")

    def test_monorail_and_elevated_share_the_center(self):
        """高架は脚があっても、道の面を地上と同じ所で切り出す。"""
        for waytype, y in (("monorail_track", way_icons.MONORAIL_ANCHOR), ("track", way_icons.ANCHOR)):
            self.assertEqual(way_icons.deck_center({"waytype": waytype})[1], way_icons.CELL // 2 + y)

    def test_far_tiles_are_under_near_tiles(self):
        """脚のような下に出る絵が、手前のタイルの道の面の上に出ない（奥から重ねる）。"""
        tile = Image.new("RGBA", (way_icons.CELL, way_icons.CELL), (0, 0, 0, 0))
        tile.paste((10, 10, 10, 255), (150, 200, 360, 260))  # 床（隣のタイルと重なるように、横のずれ 128px より広くする）
        tile.paste((200, 0, 0, 255), (150, 260, 360, 340))  # 脚
        big = way_icons.repeated(tile)
        # 手前（左下）のタイルの床と、1 つ奥のタイルの脚が重なる点は床の色
        x, y = way_icons.CELL // 2 + 300, way_icons.CELL // 2 + 230
        self.assertEqual(big.getpixel((x, y))[:3], (10, 10, 10))

    def test_icon_size_matches_menuconf(self):
        """アイコンの大きさは icon_height（本体が拡大も縮小もしない）。"""
        with open(os.path.join(way_icons.ROOT, "config", "menuconf.tab"), encoding="utf-8", errors="replace") as f:
            values = [line.split("=", 1)[1].split("#")[0].strip() for line in f if line.strip().startswith("icon_height")]
        self.assertEqual(values, [str(way_icons.ICON)])


if __name__ == "__main__":
    unittest.main()
