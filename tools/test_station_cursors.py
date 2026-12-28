"""駅・停留所・港・空港の建物のカーソル（tools/station_cursors.py。#1162）の検査。MIT License。"""
import glob
import os
import re
import sys
import tempfile
import unittest

import yaml
from PIL import Image, ImageDraw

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
        self.assertGreaterEqual(len(names), 6)

    def test_new_multi_tile_building_is_shrunk_too(self):
        """後から足した 2 升以上の物も、表の名前に関係なく同じ形になる（全部の升が出て、敷地の幅が 1 升に、底が升の底に）。"""
        with tempfile.TemporaryDirectory() as folder:
            colours = [(200, 0, 0), (0, 200, 0), (0, 0, 200), (200, 200, 0), (0, 200, 200), (200, 0, 200)]
            sheet = Image.new("RGBA", (256 * len(colours), 256), (0, 0, 0, 0))
            for i, c in enumerate(colours):
                ImageDraw.Draw(sheet).polygon([(i * 256, 192), (i * 256 + 128, 128), (i * 256 + 255, 192), (i * 256 + 128, 255)],
                                              fill=c + (255,))
            sheet.save(os.path.join(folder, "new_house.png"))
            for width, depth in ((2, 2), (3, 1), (1, 6)):
                tiles = {y: {x: {0: {0: f"new_house.0.{y * width + x}"}} for x in range(width)} for y in range(depth)}
                obj = {"type": "extension", "dims": f"{width},{depth},1", "backimage": {0: tiles}}
                with self.subTest(dims=obj["dims"]):
                    out = station_cursors.compose(os.path.join(folder, "new_house.yaml"), obj)[0]
                    for got, want in zip(out.getbbox(alpha_only=True), (0, 128, 256, 256)):
                        self.assertAlmostEqual(got, want, delta=2)
                    scale = 2 / (width + depth)
                    for y in range(depth):  # 各升の菱形の中心に、その升の色が出る
                        for x in range(width):
                            cx = ((x - y) * 128 + 128 + (depth - 1) * 128) * scale
                            cy = 128 + ((x + y) * 64 + 192 - 128) * scale
                            self.assertEqual(out.getpixel((int(cx), int(cy)))[:3], colours[y * width + x])
            station_cursors._sheet.cache_clear()

    def test_front_tile_covers_back_tile(self):
        """高い絵は、手前の升が奥の升の上に重なる。"""
        with tempfile.TemporaryDirectory() as folder:
            sheet = Image.new("RGBA", (512, 256), (0, 0, 0, 0))
            sheet.paste((200, 0, 0, 255), (0, 0, 256, 256))
            sheet.paste((0, 200, 0, 255), (256, 0, 512, 256))
            sheet.save(os.path.join(folder, "tall.png"))
            obj = {"type": "extension", "dims": "1,2,1", "backimage": {0: {0: {0: {0: {0: "tall.0.0"}}}, 1: {0: {0: {0: "tall.0.1"}}}}}}
            out = station_cursors.compose(os.path.join(folder, "tall.yaml"), obj)[0]
            self.assertEqual(out.getpixel((128, 150))[:3], (0, 200, 0))  # 重なる所は手前 (y=1) の色
            station_cursors._sheet.cache_clear()

    def test_shrink_edges_and_company_colors(self):
        """透ける縁に背景の色が混ざらない。会社の色は 8 段の合計が半分を超えれば残り、平均が特別な色になったらずらす。"""
        rgb = lambda v: (v >> 16, v >> 8 & 255, v & 255)
        big = Image.new("RGBA", (8, 2), (0, 0, 0, 0))
        big.putpixel((0, 0), (200, 100, 50, 255))  # 透明の中の 1 画素
        one, two = rgb(specialcolors.SPECIAL_COLORS[8]), rgb(specialcolors.SPECIAL_COLORS[9])
        for x, y, c in ((2, 0, one), (3, 0, one), (2, 1, two), (3, 1, (9, 9, 9))):  # 同じ組の 2 段で 3/4
            big.putpixel((x, y), c + (255,))
        near = rgb(0x6B6B6B)
        for i, d in enumerate((-4, 4, -2, 2)):  # 平均がちょうど 0x6B6B6B
            big.putpixel((4 + i % 2, i // 2), tuple(v + d for v in near) + (255,))
        big = big.crop((0, 0, 8, 2))
        out = station_cursors._shrink(big.resize((512, 128), Image.NEAREST), 1 / 128, 0, 0)
        self.assertEqual(out.getpixel((0, 0))[:3], (200, 100, 50))
        self.assertEqual(out.getpixel((0, 0))[3], 64)
        self.assertEqual(out.getpixel((1, 0))[:3], one)
        self.assertNotIn((lambda p: p[0] << 16 | p[1] << 8 | p[2])(out.getpixel((2, 0))), specialcolors.SPECIAL)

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
