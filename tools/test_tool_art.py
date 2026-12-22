"""道具の絵の部品（tools/tool_art.py）と、道具の絵に会社の色が入らないことの検査。MIT License。"""
import glob
import os
import sys
import unittest

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "blender"))
import iconsize  # noqa: E402
import specialcolors  # noqa: E402
import tool_art  # noqa: E402
from vehicle_testlib import load_module  # noqa: E402

CELL, CLEAR = tool_art.CELL, tool_art.CLEAR
SQUARE = [(60, 60), (200, 60), (200, 200), (60, 200)]
PAINT = (200, 100, 50)  # 会社の色の面の、描いた色


def player_face(cv, axis, s, n):
    """会社の色の大きな面を 1 つ持つ、作り物の停留所。"""
    cv.poly(SQUARE, PAINT, player=1.0)


def colors(img):
    return {c for _, c in img.getcolors(img.width * img.height)}


class ToolIconTest(unittest.TestCase):
    """道具の絵は縮めるので、会社の色にした絵を元にすると、面が青の段のまま残る。描いた色が残ることを見る。"""

    def check(self, sheet, icon_row):
        cell = colors(sheet.crop((0, 0, CELL, CELL)))
        self.assertTrue({c[0] << 16 | c[1] << 8 | c[2] for c in cell} & specialcolors.PLAYER1, "シートの絵には会社の色が入る")
        self.assertIn(PAINT, colors(sheet.crop((0, icon_row * CELL, CELL, (icon_row + 1) * CELL))), "道具の絵は描いた色")

    def test_road_stop_icon_is_painted(self):
        road = load_module("road_stops_for_tool_art", "station", "road_stops", "draw_stops.py")
        self.check(road.sheet({"back": player_face, "front": player_face}), 2)


class ToolArtTest(unittest.TestCase):
    def test_icon_is_a_rounded_plate_at_the_top_left(self):
        art = Image.new("RGB", (CELL, CELL), CLEAR)
        art.paste((10, 120, 10), (100, 100, 140, 160))
        icon = tool_art.tool_icon(art, (84, 104, 134))
        self.assertEqual(tool_art.mask(icon).getbbox(), (0, 0, tool_art.ICON_SIZE, tool_art.ICON_SIZE))
        self.assertEqual(icon.getpixel((0, 0)), CLEAR)  # 角は透明色

    def test_focus_keys_are_sheets_and_change_the_crop(self):
        # 綴り違いや改名のキーは、黙って「全体を収める」側に落ちる
        for key in tool_art.FOCUS:
            self.assertTrue(glob.glob(os.path.join(HERE, "..", "objects", "**", key + ".png"), recursive=True), key)
        art = Image.new("RGB", (CELL * 4, CELL * 4), CLEAR)
        art.paste((10, 120, 10), (100, 100, 900, 900))
        plain = tool_art.tool_icon(art, (84, 104, 134))
        for key in tool_art.FOCUS:
            self.assertNotEqual(tool_art.tool_icon(art, (84, 104, 134), key).tobytes(), plain.tobytes(), key)

    def test_icon_source_is_drawn_larger_only_for_icon_variants_of_one_cell(self):
        for name in ("icon", "icon_0", "icon_dark", "b-rail_signal-icon"):
            self.assertEqual(iconsize.scale(name, CELL), 4, name)
        self.assertEqual(iconsize.scale("b0", CELL), 1)
        self.assertEqual(iconsize.scale("icon", CELL * 3), 1)

    def test_raised_moves_up_and_refuses_to_cut(self):
        art = Image.new("RGB", (CELL, CELL), CLEAR)
        art.putpixel((5, 100), (1, 2, 3))
        self.assertEqual(tool_art.raised(art).getpixel((5, 100 - tool_art.CURSOR_RAISE)), (1, 2, 3))
        art.putpixel((5, tool_art.CURSOR_RAISE - 1), (1, 2, 3))
        with self.assertRaises(AssertionError):
            tool_art.raised(art)

    def test_raised_apart_moves_down_from_the_placed_art(self):
        # 置く絵から下へ CURSOR_APART（本体の 16px 下げを含めて）。下の端が切れるなら止める
        art = Image.new("RGB", (CELL, CELL), CLEAR)
        art.putpixel((5, 100), (1, 2, 3))
        moved = tool_art.raised_apart(art)
        self.assertEqual(moved.getpixel((5, 100 + tool_art.CURSOR_APART - tool_art.CURSOR_RAISE)), (1, 2, 3))
        # 値は決まり（置く絵から下へ 44px = 本体の 16px 下げ + セルの中で 28px。#610）。境目は 28 行目
        self.assertEqual((tool_art.CURSOR_APART, tool_art.CURSOR_RAISE), (44, 16))
        edge = Image.new("RGB", (CELL, CELL), CLEAR)
        edge.putpixel((5, CELL - 28), (1, 2, 3))
        with self.assertRaises(AssertionError):
            tool_art.raised_apart(edge)
        edge = Image.new("RGB", (CELL, CELL), CLEAR)
        edge.putpixel((5, CELL - 29), (1, 2, 3))
        self.assertEqual(tool_art.raised_apart(edge).getpixel((5, CELL - 1)), (1, 2, 3))


if __name__ == "__main__":
    unittest.main()
