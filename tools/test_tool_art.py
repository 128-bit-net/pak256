"""道具の絵の部品（tools/tool_art.py）と、道具の絵の会社の色の検査。MIT License。"""
import glob
import os
import re
import sys
import unittest

import yaml
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "blender"))
import icon_color  # noqa: E402
import iconsize  # noqa: E402
import playercolor  # noqa: E402
import tool_art  # noqa: E402
from vehicle_testlib import load_module  # noqa: E402

CELL, CLEAR = tool_art.CELL, tool_art.CLEAR
SQUARE = [(60, 60), (200, 60), (200, 200), (60, 200)]
PC1, PC2 = set(playercolor.PC1), set(playercolor.PC2)


def player_face(cv, axis, s, n):
    """会社の色の大きな面を 1 つ持つ、作り物の停留所。"""
    cv.poly(SQUARE, playercolor.PC1[4], player=1.0)


def colors(img):
    return {c for _, c in img.getcolors(img.width * img.height)}


def bluish(c):
    return c[2] - c[0] > 25


def icon_objects():
    """アイコンを持つ全部の物の (名前, 建物の絵の会社の色の種類, アイコンの RGB の絵)。種類は {1, 2} の部分。"""
    sheets = {}

    def cell(folder, ref, size):
        m = re.match(r"(?:>\s*)?(.+?)\.(\d+)\.(\d+)", str(ref).strip())
        path = os.path.join(folder, m[1] + ".png")
        if path not in sheets:
            with Image.open(path) as im:
                rgba = im.convert("RGBA")
            out = Image.new("RGB", rgba.size, CLEAR)
            out.paste(rgba, mask=rgba.getchannel("A").point(lambda v: 255 if v == 255 else 0))
            sheets[path] = out
        r, c = int(m[2]), int(m[3])
        return sheets[path].crop((c * size, r * size, (c + 1) * size, (r + 1) * size))

    def leaves(node):
        if isinstance(node, dict):
            for v in node.values():
                yield from leaves(v)
        elif isinstance(node, list):
            for v in node:
                yield from leaves(v)
        elif node and str(node) != "-":
            yield node

    def kinds(images):
        found = set()
        for im in images:
            got = colors(im)
            found |= ({1} if got & PC1 else set()) | ({2} if got & PC2 else set())
        return found

    for path in sorted(glob.glob(os.path.join(ROOT, "objects", "**", "*.yaml"), recursive=True)):
        with open(path, encoding="utf-8") as f:
            for t in yaml.safe_load_all(f):
                if isinstance(t, dict) and t.get("obj") and t.get("icon") not in (None, "", "-"):
                    size, folder = int(t.get("cell_size", CELL)), os.path.dirname(path)
                    refs = [v for k, n in t.items() if "image" in str(k).lower() for v in leaves(n)]
                    yield t["name"], kinds(cell(folder, v, size) for v in refs), cell(folder, t["icon"], size)
    for path in sorted(glob.glob(os.path.join(ROOT, "infra", "**", "*.dat"), recursive=True)):
        with open(path, encoding="utf-8") as f:
            for obj in re.split(r"(?m)^-{3,}.*$", f.read()):
                d = [(m[1].strip().lower(), m[2].strip()) for m in re.finditer(r"(?m)^([^#=\n]+?)=>?[ \t]*(.*)$", obj)]
                t = dict(d)
                if t.get("obj") == "building" and t.get("icon"):
                    size, folder = int(t.get("cell_size", CELL)), os.path.dirname(path)
                    refs = [v for k, v in d if "image" in k and v not in ("", "-")]
                    yield t["name"], kinds(cell(folder, v, size) for v in refs), cell(folder, t["icon"], size)


class PlayerColorIconTest(unittest.TestCase):
    """道具の絵の会社の色（#1162）。"""

    def test_road_stop_icon_has_the_player_color(self):
        road = load_module("road_stops_for_tool_art", "station", "road_stops", "draw_stops.py")
        sheet = road.sheet({"back": player_face, "front": player_face})
        for row in (0, 2):
            self.assertTrue(colors(sheet.crop((0, row * CELL, CELL, (row + 1) * CELL))) & PC1, row)

    def test_player_pixels_fill_whole_screen_pixels(self):
        """会社の色は 4 × 4 画素（画面の 1px）にそろい、まわりに固定の青が混ざらない。"""
        art = Image.new("RGB", (CELL, CELL), CLEAR)
        art.paste((150, 140, 130), (40, 40, 220, 220))
        art.paste(playercolor.PC1[5], (61, 63, 150, 131))
        icon = tool_art.tool_icon(art, (120, 110, 100))
        px, n = icon.load(), 0
        for y in range(0, 192, 4):
            for x in range(0, 192, 4):
                block = [px[x + i, y + k] for i in range(4) for k in range(4)]
                n += block[0] in PC1
                self.assertEqual(sum(c in PC1 for c in block) in (0, 16), True, (x, y))
        self.assertGreater(n, 100)
        self.assertEqual([c for c in colors(icon) - PC1 - {CLEAR} if bluish(c)], [])

    def test_art_without_player_color_is_not_changed(self):
        art = Image.new("RGB", (8, 8), (10, 20, 30))
        plain, steps = icon_color.split(art)
        self.assertIs(plain, art)
        self.assertEqual(icon_color.shrunk(steps, (0, 0, 8, 8), 4), {})

    def test_share_of_a_screen_pixel(self):
        """縮めた 1 画素の 3 割以上が会社の色なら、その画素を会社の色にする（細い帯が途切れない）。"""
        art = Image.new("RGB", (64, 64), (90, 90, 90))
        art.paste(playercolor.PC1[3], (0, 6, 64, 10))
        steps = icon_color.split(art)[1]
        self.assertEqual(icon_color.shrunk(steps, (0, 0, 64, 64), 8), {})   # 2 つの行に 25% ずつ
        self.assertEqual(icon_color.shrunk(steps, (0, 1, 64, 65), 8), {(x, 0): playercolor.PC1[3] for x in range(8)})   # 37.5% と 12.5%

    def test_most_frequent_step_of_either_color_wins(self):
        """色1 と色2 を合わせて割合を数え、一番多い段の色にする。"""
        art = Image.new("RGB", (8, 8), (90, 90, 90))
        art.paste(playercolor.PC2[4], (0, 0, 8, 5))
        art.paste(playercolor.PC1[2], (0, 5, 8, 7))
        steps = icon_color.split(art)[1]
        self.assertEqual(icon_color.shrunk(steps, (0, 0, 8, 8), 1), {(0, 0): playercolor.PC2[4]})

    def test_player_color_does_not_cover_the_plate_edge(self):
        """地の縁（画面の 1px）には、会社の色を置かない。"""
        art = Image.new("RGB", (CELL, CELL), CLEAR)
        art.paste(playercolor.PC1[5], (0, 0, CELL, CELL))
        icon = tool_art.tool_icon(art, (120, 110, 100), None)
        size = tool_art.ICON_SIZE
        edge = colors(icon.crop((0, 0, size, 4))) | colors(icon.crop((0, size - 4, size, size)))
        self.assertFalse(edge & PC1)
        self.assertIn(icon.getpixel((size // 2, size // 2)), PC1)

    def test_every_building_with_player_color_shows_it_in_the_icon(self):
        """建物の絵に会社の色がある物は、アイコンにもある。無い物のアイコンには無い。"""
        seen = 0
        for name, building, icon in icon_objects():
            got = colors(icon)
            with self.subTest(name=name):
                if building:
                    seen += 1
                    self.assertTrue(got & (PC1 | PC2), "建物の会社の色がアイコンに無い")
                else:
                    self.assertFalse(got & (PC1 | PC2), "建物に無い会社の色がアイコンにある")
                if icon.width == CELL:   # 192px のアイコン（48px の物は、本体が縮めない）
                    px = icon.load()
                    for y in range(0, 192, 4):
                        for x in range(0, 192, 4):
                            block = {px[x + i, y + k] for i in range(4) for k in range(4)}
                            self.assertTrue(len(block) == 1 or not block & (PC1 | PC2), (x, y))
        self.assertGreaterEqual(seen, 43)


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
