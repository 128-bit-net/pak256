"""駅・停留所・港・空港の建物のカーソル（tools/station_cursors.py。#1162）の検査。MIT License。"""
import glob
import os
import re
import sys
import unittest

import yaml
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import specialcolors  # noqa: E402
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

    def test_floor_glow_keeps_special_colors(self):
        """床の光（#1288）を重ねても、下の絵の会社の色・光る色の画素はカーソルに残る。"""
        hit = {(v >> 16, v >> 8 & 255, v & 255) for v in specialcolors.SPECIAL_COLORS}

        def special(im):
            return {i for i, p in enumerate(im.get_flattened_data()) if p[3] and p[:3] in hit}

        def without_glow(node):
            if isinstance(node, dict):
                return {k: without_glow(v) for k, v in node.items()}
            return "-" if "_glow." in str(node) else node

        checked = 0
        for path, obj in station_cursors.tables():
            if "_glow." not in str(obj.get("backimage")):
                continue
            plain = dict(obj, backimage=without_glow(obj["backimage"]))
            with self.subTest(name=station_cursors.name_of(path)):
                self.assertEqual(special(station_cursors.compose(path, obj)[0]), special(station_cursors.compose(path, plain)[0]))
            checked += 1
        self.assertGreater(checked, 20)

    def test_no_building_is_left_out(self):
        """道具の読む置き場の外に、道具で建てる建物の表が増えていないこと（増えたら station_cursors.DIRS を直す）。"""
        listed = {os.path.normpath(path) for path, _ in station_cursors.tables()}
        for base in ("objects", "infra"):
            for path in glob.glob(os.path.join(station_cursors.ROOT, base, "**", "*.yaml"), recursive=True):
                with open(path, encoding="utf-8") as f:
                    data = yaml.safe_load(f)
                for obj in data if isinstance(data, list) else [data]:
                    if isinstance(obj, dict) and obj.get("obj") == "building" and obj.get("type") in station_cursors.TYPES:
                        self.assertIn(os.path.normpath(path), listed)

    def test_alone_layout_and_pressed_tile(self):
        """単独で建てた形の向きと、全部の升を使う。"""
        found = {station_cursors.name_of(path): (station_cursors.layout_of(path, obj), len(station_cursors.tiles_of(path, obj)),
                                                 obj["cursor"]) for path, obj in station_cursors.tables()}
        self.assertEqual(found["bus_stop"], (6, 1, "bus_stop_cursor.0.0,0,-16"))
        self.assertEqual(found["large_berth"][0], 15)
        self.assertEqual(found["monorail_station_elev"][2], "monorail_station_elev_cursor.0.0,0,-4")
        self.assertEqual(found["hangar_3x3"][1], 8)  # 口の升は絵が無い
        self.assertEqual(found["runway_overrun"][1], 12)

    def test_multi_tile_cursor_shows_whole_building(self):
        """2 升以上の物は、全部の升が 1 升の中に縮めて出る（#1503）。どの物も敷地の幅（左右の端）が 1 升に収まる。"""
        names = []
        for path, obj in station_cursors.tables():
            if len(station_cursors.tiles_of(path, obj)) < 2:
                continue
            names.append(station_cursors.name_of(path))
            with self.subTest(name=names[-1]):
                box = station_cursors.compose(path, obj)[0].getbbox(alpha_only=True)
                self.assertGreater(box[2] - box[0], 180)  # 1 升（256px）の幅の多くを使う（過走帯は端の舗装が無く 192）
                self.assertGreater(box[3], 200)  # 押した升の菱形（下半分）に載る
        self.assertEqual(sorted(names), ["air_terminal", "approach_lights", "hangar_3x3", "large_jetty", "runway_overrun",
                                         "station_house_large"])

    def test_shrink_keeps_special_colors(self):
        """縮めるとき、覆う面積の半分を超える特別な色はそのまま残り、半分以下は平均に混ざる。平均で特別な色は作らない。"""
        special = specialcolors.SPECIAL_COLORS[0]
        c = (special >> 16, special >> 8 & 255, special & 255, 255)
        big = Image.new("RGBA", (512, 512), (0, 0, 0, 0))
        big.paste((10, 20, 30, 255), (0, 256, 512, 512))
        big.paste(c, (0, 256, 2, 258))  # 1 画素分の全部
        big.paste(c, (100, 256, 101, 258))  # 半分
        out = station_cursors._shrink(big, 0.5, 0, 0)
        self.assertEqual(out.getpixel((0, 128)), c)
        self.assertNotEqual(out.getpixel((50, 128))[:3], c[:3])
        self.assertEqual(out.getpixel((0, 0))[3], 0)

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
                self.assertRegex(f.read(), re.compile(r"(?m)^cursor=[^-\s]"), path)


if __name__ == "__main__":
    unittest.main()
