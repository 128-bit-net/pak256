"""踏切・跳ね橋・架線の絵（#955）の検査。コミット済みの PNG の灰色のまだら・警報灯の光る赤・跳ね橋の岸の欠けと、規格の表の寸法を見る。MIT License。

本体は色を 8 段きざみに落とす。赤（緑）だけが 1 段上の灰色の画素が散ると、赤紫（緑）のまだらに見える（tools/test_rail_art.py と同じ見方）。
"""
import json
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
OPEN_COLUMNS = (0, 2)


def source(*parts):
    with open(os.path.join(ROOT, *parts), encoding="utf-8") as f:
        return f.read()


def greenish(colors):
    """(緑の画素の数, 灰色の画素の数)。緑は、8 段きざみで緑が赤と青の両方より上"""
    bad = total = 0
    for count, (r, g, b) in colors:
        if (r, g, b) == CLEAR or max(r, g, b) - min(r, g, b) > 24:
            continue
        total += count
        if g >> 3 > r >> 3 and g >> 3 > b >> 3:
            bad += count
    return bad, total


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
        self.assertIn("ami_way_crossing.py", ami_way.TOOL_FILES)  # 直したら描き直しの対象になる
        text = source("tools", "ami_way_crossing.py")
        found = sheets(*WAY_KINDS)
        self.assertEqual(len(found), 30)
        for name, spec, _ in found:
            start = text.index(f"\n{WAY_KINDS[spec['kind']]} = {{")
            names = re.findall(r'"(\w+)": dict\(', text[start:text.index("\n\n\n", start)])
            self.assertIn(spec.get("look"), names, name)

    def test_lamps_glow_only_in_closed_pictures(self):
        """閉じた絵（夏・雪 × 2 向き × 奥・手前）には警報灯の光る赤があり、開いた絵には無い"""
        found = sheets("crossing")
        self.assertEqual(len(found), 21)
        for name, spec, png in found:
            with self.subTest(name), Image.open(png) as image:
                sheet = image.convert("RGB")
                for row in range(4):
                    for col in range(4):
                        cell = sheet.crop((col * CELL, row * CELL, (col + 1) * CELL, (row + 1) * CELL))
                        count = sum(n for n, color in colors(cell) if color == LAMP)
                        if col in CLOSED_COLUMNS and spec["look"] != "gate":  # 門の踏切に灯りは無い
                            self.assertGreater(count, 8, (row, col))
                        else:
                            self.assertEqual(count, 0, (row, col))

    def test_open_front_pictures_hold_only_the_near_posts(self):
        """開いた絵の手前の絵は、道の手前の 2 基だけ（南北の道路は画面の右半分、東西の道路は左半分。#1555）。線路で分けると左右の両方に出る"""
        found = sheets("crossing")
        self.assertEqual(len(found), 21)
        half = CELL // 2
        for name, spec, png in found:
            with self.subTest(name), Image.open(png) as image:
                sheet = image.convert("RGB")
                for row in (1, 3):
                    for col, empty in zip(OPEN_COLUMNS, (0, half)):
                        left, top = col * CELL, row * CELL
                        seen = colors(sheet.crop((left + empty, top, left + empty + half, top + CELL)))
                        if spec["look"] == "gate":  # 開いた門は道に沿って長いので、手前の扉の先が中央を少し越える（#1676）
                            self.assertLess(sum(n for n, color in seen if color != CLEAR), 300, (name, row, col))
                        else:
                            self.assertEqual(seen, [(half * CELL, CLEAR)], (name, row, col))

    def test_grey_wires_and_masts_stay_grey(self):
        for name, _, png in sheets("catenary", "tram_catenary"):
            with self.subTest(name), Image.open(png) as image:
                sheet = image.convert("RGB")
                sheet.paste(CLEAR, (0, 0, 2 * CELL, CELL))  # アイコンとカーソル
                for label, count in (("赤紫", pinkish), ("緑", greenish)):
                    bad, total = count(colors(sheet))
                    self.assertGreater(total, 5000)
                    self.assertLess(bad / total, 0.005, f"{label}が {bad}/{total}")

    def test_crossings_stay_grey(self):
        """踏切・跳ね橋の夏と雪の絵。写した道路と線路の画素も含むので、許す割合は架線より大きい"""
        for name, _, png in sheets("crossing", "canal_crossing"):
            with Image.open(png) as image:
                sheet = image.convert("RGB")
            for season, top in (("夏", 0), ("雪", 2 * CELL)):
                for label, count in (("赤紫", pinkish), ("緑", greenish)):
                    with self.subTest(name, season=season, color=label):
                        bad, total = count(colors(sheet.crop((0, top, 4 * CELL, top + 2 * CELL))))
                        self.assertGreater(total, 5000)
                        self.assertLess(bad / total, 0.01, f"{bad}/{total}")

    def test_road_below_crossings_do_not_copy_the_road(self):
        """街の道路の踏切（road_below）は道路の下地を写さない。踏板の外は透明で、下の道の way の絵（土の道・石畳の道も）が見える（#1638）。
        奥の絵が道路の直線の画素を覆う割合で見る（踏板は約 3 割。下地を写す踏切は全部）"""
        found = [f for f in sheets("crossing") if f[1].get("road_below")]
        parts = source("tools", "ami_way_crossing.py")
        for line in ("NEAR_EXT = 0.8 ", "= half + NEAR_EXT * M", "PANEL_HALF=self.below_half"):  # 踏板を広げないと道床の裾が帯で残る
            self.assertIn(line, parts)
        self.assertEqual([name for name, _, _ in found], sorted([f"pak256_crossing_{g}_road_{r}" for g in ("narrow", "rail", "wide") for r in ("city", "dirt")]
                                                        + [f"pak256_crossing_gate_{g}_road_city" for g in ("narrow", "rail", "wide")]))
        for name, spec, png in found:
            self.assertFalse(os.path.exists(os.path.splitext(png)[0] + ".road_cells.txt"), name)  # 写さないので控えは無い
            road = os.path.normpath(os.path.join(os.path.dirname(png), spec["ways"][0]))
            with Image.open(png) as a, Image.open(os.path.join(road, os.path.basename(road) + ".png")) as b:
                sheet, plain = a.convert("RGB"), b.convert("RGB")
            for row, road_row in ((0, 0), (2, 4)):  # 夏・雪の奥の絵
                for column, road_column in enumerate((2, 2, 3, 3)):  # way のシートの列 2 は南北、列 3 は東西の直線
                    box = lambda r, c: (c * CELL, r * CELL, (c + 1) * CELL, (r + 1) * CELL)
                    crossing, cell = sheet.crop(box(row, column)).load(), plain.crop(box(road_row, road_column)).load()
                    seen = [(x, y) for y in range(CELL) for x in range(CELL) if cell[x, y] != CLEAR]
                    with self.subTest(name, row=row, column=column):
                        self.assertGreater(len(seen), 3000)
                        self.assertLess(sum(crossing[p] != CLEAR for p in seen) / len(seen), 0.5)

    def test_drawbridge_banks_reach_the_far_edge(self):
        """上がった跳ね橋（狭軌・広軌は床が上がらないので、下りた絵）の奥の岸の路面・線路（夏）に、隣の升との境で欠けが無い（1 列欠けると、下の地面が点々と透ける）。
        手前の境は、手前の隣の升の絵が上に重なるので見ない"""
        found = sheets("canal_crossing")
        self.assertEqual(len(found), 5)
        for name, spec, png in found:
            way = os.path.normpath(os.path.join(os.path.dirname(png), spec["ways"][0]))
            with Image.open(png) as a, Image.open(os.path.join(way, os.path.basename(way) + ".png")) as b:
                bridge, plain = a.convert("RGB").load(), b.convert("RGB").load()
            for column, way_column in zip(OPEN_COLUMNS if ami_way.ami_way_hooks.fixed_drawbridge(spec) else CLOSED_COLUMNS, (2, 3)):  # way のシートの列 2 は南北、列 3 は東西の直線
                seen, holes = 0, []
                for y in range(CELL):
                    for x in range(CELL):
                        # 画面の画素から升の座標（タイル 1 辺 10。ami_way_blender.drawbridge_track と同じ換算）。桁の軸 3.6 より外の岸だけ
                        u, v = (x + 0.5 - CELL / 2) / 12.8, (y + 0.5 - CELL / 2) / 6.4
                        if ((u - v) if way_column == 2 else -(u + v)) / 2 > 4.0 and plain[way_column * CELL + x, y] != CLEAR:
                            seen += 1
                            if bridge[column * CELL + x, y] == CLEAR:
                                holes.append((x, y))
                with self.subTest(name, column=column):
                    self.assertGreater(seen, 300)
                    self.assertEqual(holes, [])

    def test_fixed_drawbridges_hide_the_track_over_the_water(self):
        """床が上がらない狭軌・広軌 × 運河の橋（#974）。本体は線路の way の絵を水の上に描くので、床が道床を全部隠す（隠れないと、砂利が水面に
        はみ出す）。立った床の絵（列 1・3）はシートに残さない"""
        found = [f for f in sheets("canal_crossing") if ami_way.ami_way_hooks.fixed_drawbridge(f[1])]
        self.assertEqual(len(found), 2)
        for name, spec, png in found:
            way = os.path.normpath(os.path.join(os.path.dirname(png), spec["ways"][0]))
            with Image.open(png) as a, Image.open(os.path.join(way, os.path.basename(way) + ".png")) as b:
                sheet, track = a.convert("RGB"), b.convert("RGB")
            for column in CLOSED_COLUMNS:
                self.assertEqual(colors(sheet.crop((column * CELL, 0, (column + 1) * CELL, 4 * CELL))), [(4 * CELL * CELL, CLEAR)], (name, column))
            for row, way_row in ((0, 0), (2, 4)):  # 夏・雪の奥の絵
                for column, way_column in zip(OPEN_COLUMNS, (2, 3)):
                    box = lambda r, c: (c * CELL, r * CELL, (c + 1) * CELL, (r + 1) * CELL)
                    bridge, plain = sheet.crop(box(row, column)).load(), track.crop(box(way_row, way_column)).load()
                    seen = [(x, y) for y in range(CELL) for x in range(CELL) if plain[x, y] != CLEAR]
                    with self.subTest(name, row=row, column=column):
                        self.assertGreater(len(seen), 3000)
                        self.assertEqual([p for p in seen if bridge[p] == CLEAR], [])

    def test_sizes_match_the_standard(self):
        """太さと灯・背板・溝・制御の箱・架線の柱と腕（site/spec/rail.md の表と文）、跳ね橋の欄干（site/spec/canal-monorail-depot.md）。
        変えるときは規格の表も直す。警標・灯・柱の値は test_ami_way.py の test_crossing_values_match_the_standard も見る"""
        parts, blender = source("tools", "ami_way_crossing.py"), source("tools", "ami_way_blender.py")
        for line in ("DISC_D, DISC_T, LAMP_T = 0.84, 0.18, 0.12 ", "CABINET, CABINET_OFF = (1.05, 0.65, 1.66), 2.4 ", "MAST_ARM_H = 0.21 ",
                     "arm=((YELLOW, 1.0), (DARK, 0.65))", 'thick={"road": 0.16, "rail": 0.28}', 'groove = s["FLANGE_W"] / M'):
            self.assertIn(line, parts)
        for key in ("SIGN_W", "SIGN_T", "LAMP_GAP", "LAMP_SIZE", "POST_W", "ARM_W"):  # 直書きに戻ると、dims と表だけが古くなる
            self.assertIn(f's["{key}"]', parts)
            self.assertIn(f'"{key}": ', blender)
        for line in ('self.width, self.thick = s["CAT_POLE_S"], s["CAT_BEAM_T"]', 'self.width, self.thick = s["CAT_MAST_S"], s["CAT_MAST_ARM_T"]'):
            self.assertIn(line, parts)
        rail = json.loads(source("infra", "rail", "pak256_rail_catenary", "way.json"))["dims"]
        for dims in (rail, json.loads(source("infra", "tram", "dims.json"))):
            self.assertEqual((dims["catenary.pole_w"], dims["catenary.beam_t"]), (0.42, 0.17))
        spec = source("site", "spec", "rail.md")
        for text in ("| 警標の板（長さ × 幅） | 2.06 × 0.30 |", "| 灯の直径・中心から横への距離 | 0.54・0.55 |", "| 背板（直径 × 厚さ） | 0.84 × 0.18 |",
                     "| レールの内側の溝 | 0.2 |", "| 警報機の柱の太さ・黄黒の縞の長さ | 0.42・0.79 |", "| 遮断かんの太さ・黄黒の縞の長さ | 0.36・黄 1.0、黒 0.65 |",
                     "柱は直径 0.42 の鋼管です。", "腕は幅 0.17・高さ 0.21 で"):
            self.assertIn(text, spec)
        self.assertIn("| 欄干の柱・手すりの太さ | 道路 0.16・線路 0.28 |", source("site", "spec", "canal-monorail-depot.md"))


if __name__ == "__main__":
    unittest.main()
