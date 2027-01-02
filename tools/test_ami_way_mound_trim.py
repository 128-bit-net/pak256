"""自前のインフラの、道床の端の切り取り（ami_way_trim.py）と坑口の盛り（ami_way_mound.py）の検査。AMI・Blender は使わない。MIT License。

ほかの検査は test_ami_way.py。CI の組の長さをそろえるために分けた（#1810）。
"""
import inspect
import io
import json
import os
import re
import sys
import tempfile
import unittest
from types import SimpleNamespace
from unittest import mock

from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ami_way  # noqa: E402
import ami_way_hooks  # noqa: E402
import ami_way_trim  # noqa: E402
import test_ami_way  # noqa: E402（KindTest の部品。クラスを直に import すると、その検査がここでも流れる）


class TrimEndsTest(unittest.TestCase):
    """曲がり・T 字・十字の角の道床のはみ出しを消したコミット済みのシートと dat（#506）。AMI・Blender は使わない。"""

    def test_trim_ends_is_a_rail_key(self):
        spec = {"kind": "track", "drop": 4, "base": "ami_x", "dat": test_ami_way.KindTest.DAT}
        self.assertTrue(test_ami_way.KindTest().load(dict(spec, trim_ends=True))["trim_ends"])
        elevated = dict(spec, kind="elevated", pier={"base": "ami_x", "offset": 0}, pier_box=[1, 1], trim_ends=True)
        self.assertTrue(test_ami_way.KindTest().load(elevated)["trim_ends"])
        for bad in (dict(spec, trim_ends="yes"), dict(spec, kind="bridge", pier_box=[1, 1], trim_ends=True)):
            with self.assertRaises(SystemExit):
                test_ami_way.KindTest().load(bad)

    def trimmed(self, kind="track"):
        for name, path in ami_way.specs().items():
            spec = ami_way.load_spec(path)
            if spec.get("trim_ends") and spec["kind"] == kind:
                yield name, os.path.join(os.path.dirname(path), name)

    def test_dat_splits_corners_from_diagonals(self):
        self.assertIn("pak256_rail", [name for name, _ in self.trimmed()])
        for name, stem in self.trimmed():
            with open(stem + ".dat", encoding="utf-8") as f:
                text = f.read()
            for season, row in ((0, 2), (1, 6)):
                for col, corner in enumerate(("sw", "nw", "ne", "se")):
                    self.assertIn(f"diagonal[{corner}][{season}]={name}.{row}.{col},", text)
                    self.assertIn(f"image[{corner}][{season}]={name}.{row}.{col + 5},", text)

    # (行, 列): 削って透明になる画素。行は夏（雪は 4 行下）。曲がりは 2 行の 5〜8 列、T 字・十字は 3 行の 5〜9 列
    REMOVED = {
        (2, 5): ((206, 214), (204, 216)), (2, 7): ((305, 214), (307, 216)), (2, 8): ((175, 279), (336, 279)),
        (3, 5): ((305, 214), (175, 279), (336, 279)), (3, 6): ((305, 214),), (3, 7): ((206, 214),),
        (3, 8): ((206, 214), (175, 279), (333, 279)), (3, 9): ((206, 214), (305, 214), (175, 279), (336, 279)),
    }
    KEPT = {(2, 5): ((206, 217), (195, 253)), (2, 7): ((305, 217), (323, 253)), (2, 8): ((180, 279), (331, 279), (266, 287))}  # 消してはいけない画素（斜めの隣に覆われない所と、道床の中）

    @staticmethod
    def parts(row, col):
        """角の形を作るコマ (行, 列)。曲がりは直線、T 字・十字は直線と曲がり（切り替わった絵は残る曲がり）。"""
        if row == 2 and col < 10:
            corner = next(n for n, c in ami_way_trim.CORNERS.items() if c[1] == col)
            return [ami_way_trim.STRAIGHT[edge][0] for edge in corner]
        for name, (first, straight, turns) in ami_way_trim.JUNCTIONS.items():
            for state, cell in enumerate(ami_way_trim.junction_cells(*first)):
                if cell == (row, col):
                    return ([ami_way_trim.LINE_CELL[k] for k in straight]
                            + [(2, ami_way_trim.CORNERS[t][1]) for t in ami_way_trim.cell_turns(name, turns, state)])
        raise ValueError((row, col))

    def rail_only(self, name):
        """レールだけの絵の道（profile.rail_only。#364）。下の位置を決めた画素の検査は道床の画素を指すので、この道には当てない。"""
        return bool(ami_way.load_spec(ami_way.specs()[name]).get("profile", {}).get("rail_only"))

    @unittest.skipUnless(Image, "Pillow が無い")
    def test_committed_sheet_is_trimmed(self):
        """コミットしたシートの角が削れていて、もう 1 回かけても変わらない。"""
        for name, stem in self.trimmed():
            with Image.open(stem + ".png") as im:
                sheet = im.convert("RGB")
            again = sheet.copy()
            spec = ami_way.load_spec(ami_way.specs()[name])
            ami_way_trim.trim(again, self.rail_only(name), ami_way_trim.has_apron(spec),
                              ami_way_trim.rail_offset(ami_way_hooks.dims_of(spec, ami_way.specs()[name])))  # 切り替えの絵（10〜14 列）も含めて変わらない
            self.assertEqual(again.tobytes(), sheet.tobytes(), name)
            if self.rail_only(name):
                continue

            def pixel(row, col, x, y):
                return sheet.getpixel((col * ami_way.CELL_SIZE + x, row * ami_way.CELL_SIZE + y))

            apron = ami_way_trim.has_apron(ami_way.load_spec(ami_way.specs()[name]))
            removed = dict(self.REMOVED)
            for (row, col), points in self.REMOVED.items():
                if row == 3:  # 分岐器が切り替わった時の絵（2・3 行の 10〜14 列）も同じ点が消える（#527）
                    removed[(2, col + 5)] = removed[(3, col + 5)] = points
            for season in (0, 4):
                for (row, col), points in removed.items():
                    for x, y in points:
                        if (row, col, x, y) == (2, 5, 204, 216) and pixel(season, 3, x, y) != ami_way_trim.CLEAR:
                            continue  # どの軌間も、直線のコマにも画素がある点は、直線の帯の外ではない（狭軌は直線の縁の草が出る。#954）
                        if apron and any(pixel(r + season, c, x, y) != ami_way_trim.CLEAR for r, c in self.parts(row, col)):
                            continue  # 路肩のある線路は帯が広く、形を作る直線・曲がりにある点は形の外ではない（#1511）
                        self.assertEqual(pixel(row + season, col, x, y), ami_way_trim.CLEAR, (name, row + season, col, x, y))
                # 切り替えの絵の奥の角は、重なる曲がりと直線があるセル（値 1 の nse・sew・nsew）だけ、y=217 まで直線の画素になっている
                for col, x0, source in ((10, 304, (0, 2)), (13, 204, (0, 3)), (14, 204, (0, 3)), (14, 304, (0, 2))):
                    for y in range(210, 218):
                        for x in range(x0, x0 + 4):
                            want = pixel(source[0] + season, source[1], x, y)
                            if want != ami_way_trim.CLEAR:
                                self.assertEqual(pixel(2 + season, col, x, y), want, (name, season, col, x, y))
                for (row, col), points in self.KEPT.items():
                    for x, y in points:
                        if pixel(row + season, col - 5, x, y) == ami_way_trim.CLEAR:
                            continue  # 切る前の斜めのコマにも無い点（砂利の縁の出入り。#954）
                        self.assertNotEqual(pixel(row + season, col, x, y), ami_way_trim.CLEAR, (name, row + season, col, x, y))
                # 奥の角: 側面の色が重ならないよう、北西の曲がり（2 行 6 列）か直線の画素になっている
                for col, x0, source in ((6, 304, (2, 6)), (7, 204, (2, 6)), (8, 204, (0, 3)), (9, 204, (2, 6)),
                                        (9, 304, (2, 6)), (5, 304, (0, 2))):
                    for y in ami_way_trim.BACK_ROWS:
                        for x in range(x0, x0 + 4):
                            want = pixel(source[0] + season, source[1], x, y)
                            if want != ami_way_trim.CLEAR:
                                self.assertEqual(pixel(3 + season, col, x, y), want, (name, season, col, x, y))

    @unittest.skipUnless(Image, "Pillow が無い")
    def test_trim_stops_the_flat_branch_at_the_outer_rail(self):
        """下側の横向きの枝の奥のレールは、本線の外側のレールより先が本線のコマの画素になる（#1585）。内側は残る。"""
        size, rail_m = ami_way.CELL_SIZE, 0.75
        sheet = Image.new("RGB", (15 * size, 8 * size), ami_way_trim.CLEAR)
        line, branch = (90, 90, 90), (200, 200, 200)
        row = 282  # 標準軌の奥のレールの行
        for x, y, color in ((180, row, line), (200, row, line)):
            sheet.putpixel((2 * size + x, y), color)  # 本線（ns）
        for x in (180, 200):
            sheet.putpixel((5 * size + x, 3 * size + row), branch)  # 分岐 nse
        ami_way_trim._cut_stubs(sheet, 0, {"ns": sheet.crop((2 * size, 0, 3 * size, size)).load(),
                                           "we": sheet.crop((3 * size, 0, 4 * size, size)).load()}, rail_m, ami_way_trim.BOTTOM_ROW)
        self.assertEqual(sheet.getpixel((5 * size + 180, 3 * size + row)), line)
        self.assertEqual(sheet.getpixel((5 * size + 200, 3 * size + row)), branch)

    @unittest.skipUnless(Image, "Pillow が無い")
    def test_trim_removes_straight_end_tips(self):
        """直線の端の角は、縦向きの曲がりの縁より外の、隣の直線が同じ所を描く画素だけが消える（#1585）。"""
        size = ami_way.CELL_SIZE
        sheet = Image.new("RGB", (15 * size, 4 * size), ami_way_trim.CLEAR)
        gray = (90, 90, 90)
        mx, my = ami_way_trim.MID["n"]
        ox, oy = ami_way_trim.OFFSET["n"]
        for x in (mx + 8, mx + 9, mx + 10):  # 直線 ns の端の角（(0,2)）
            sheet.putpixel((2 * size + x, my - 5), gray)
        curve = Image.new("RGB", (size, size), ami_way_trim.CLEAR)
        curve.putpixel((mx + 8 - ox, my - 5 - oy), gray)  # 曲がりの縁は mx+8 まで
        neighbor = Image.new("RGB", (size, size), ami_way_trim.CLEAR)
        for x in (mx + 8, mx + 9):  # 隣の直線は mx+9 まで描く
            neighbor.putpixel((x - ox, my - 5 - oy), gray)
        empty = Image.new("RGB", (size, size), ami_way_trim.CLEAR)
        lines = dict.fromkeys(ami_way_trim.LINE_CELL, empty.load())
        lines[ami_way_trim.STRAIGHT["n"][1]] = neighbor.load()
        ami_way_trim._trim_end_tips(sheet, 0, {"sw": curve.load(), "ne": empty.load()}, lines)
        self.assertEqual([sheet.getpixel((2 * size + x, my - 5)) for x in (mx + 8, mx + 9, mx + 10)],
                         [gray, ami_way_trim.CLEAR, gray])

    @unittest.skipUnless(Image, "Pillow が無い")
    def test_trim_runs_the_tip_and_stub_passes(self):
        """trim は直線の端の角と枝の奥のレールを、trim_elevated は枝の奥のレールを直し、レールの値はシートの両方の季節へ渡る（#1585）。"""
        size = ami_way.CELL_SIZE
        for function, rows, tips_calls in ((ami_way_trim.trim, 8, 2), (ami_way_trim.trim_elevated, 16, 0)):
            sheet = Image.new("RGB", (15 * size, rows * size), ami_way_trim.CLEAR)
            with mock.patch.object(ami_way_trim, "_trim_end_tips") as tips, mock.patch.object(ami_way_trim, "_cut_stubs") as stubs:
                function(sheet, rail_m=0.75)
            self.assertEqual((tips.call_count, stubs.call_count), (tips_calls, 2), function.__name__)
            self.assertEqual({c.args[3] for c in stubs.call_args_list}, {0.75})
        self.assertEqual({side for _, side, _ in ami_way_trim.STUBS}, {-1, 1})
        self.assertEqual(ami_way_trim.rail_offset({"rail.in": 0.5, "rail.out": 1.0}), 0.75)
        self.assertIsNone(ami_way_trim.rail_offset({}))

    def test_flat_rail_head_is_wider(self):
        """画面で横向きの経路のレールの頭だけ太い。スラブと、ほかの向きは変えない（#1585）。Blender の中の部品は偽物にする。"""
        fakes = {name: mock.MagicMock() for name in ("bmesh", "bpy", "mathutils", "ami_way_concrete")}
        with mock.patch.dict(sys.modules, fakes):
            import ami_way_rail

            class Point:
                def __init__(self, x, y):
                    self.x, self.y = x, y

                def __sub__(self, other):
                    return Point(self.x - other.x, self.y - other.y)

            def width(dx, dy, look):
                R = mock.MagicMock()
                track = SimpleNamespace(R=R, rail=(0.7, 0.8), look=look, top=0.2)
                ami_way_rail.Track.rail_head(track, [Point(0, 0), Point(dx, dy)], 1)
                us = [u for u, _ in R.sweep.call_args_list[0].args[1]]
                return max(us) - min(us)

            self.assertAlmostEqual(width(5, 5, {}), width(5, 0, {}) * ami_way_rail.FLAT_HEAD_K)
            self.assertAlmostEqual(width(5, -5, {}), width(5, 0, {}))
            self.assertAlmostEqual(width(5, 5, {"slab": True}), width(5, 0, {}))

    @unittest.skipUnless(Image, "Pillow が無い")
    def test_switched_cells_have_no_stray_pixels(self):
        """切り替わった絵（値 1・2）の画素は、直線か、そのセルに残る曲がりの絵にある画素だけ（消した向きの色が出っ張らない。#581）。"""
        size = ami_way.CELL_SIZE
        for name, stem in self.trimmed():
            with Image.open(stem + ".png") as im:
                sheet = im.convert("RGB")

            def cell(row, col):
                return sheet.crop((col * size, row * size, (col + 1) * size, (row + 1) * size)).load()

            for season in (0, 4):
                for junction, ((_, col), straight, _turns) in ami_way_trim.JUNCTIONS.items():
                    for state in (1, 2):
                        shapes = [ami_way_trim.LINE_CELL[k] for k in straight]
                        shapes += [(2, ami_way_trim.CORNERS[k][1]) for k in ami_way_trim.SWITCH_TURNS[junction][state - 1]]
                        masks = [cell(row + season, c) for row, c in shapes]
                        px = cell(1 + state + season, col + 5)
                        stray = [(x, y) for y in range(size) for x in range(size)
                                 if px[x, y] != ami_way_trim.CLEAR and all(m[x, y] == ami_way_trim.CLEAR for m in masks)]
                        if self.rail_only(name):  # レールだけの道は、新・北南西・十字の状態 2 の奥の角で、横のレールの両端が 3〜5px ずつ直線より長い（2 行・各 10 画素。#364）
                            # 升の境のレールの端は、斜めと直線で 1 画素ずれることがある（セルごとに 3 つまで。描かれた画素の隣だけ。#954）
                            ends = [(x, y) for x, y in stray if y > 280]
                            self.assertLessEqual(len(ends), 3, (name, season, junction, state, ends))
                            for x, y in ends:
                                self.assertTrue(any(m[x + a, y + b] != ami_way_trim.CLEAR for m in masks for a in (-1, 0, 1) for b in (-1, 0, 1)), (name, junction, x, y))
                            stray = [q for q in stray if q not in ends]
                            # 横向きのレールの頭を太くした（#1585）ので、新と十字は 1 画素長い
                            self.assertEqual(len(stray), {"new": 21, "nsw": 20, "nsew": 21}.get(junction, 0) if state == 2 else 0, (name, season, junction, state))
                            self.assertTrue(all(221 <= y <= 223 for _, y in stray), (name, season, junction, state, stray))
                            continue
                        self.assertEqual(stray, [], (name, season, junction, state))

    @unittest.skipUnless(Image, "Pillow が無い")
    def test_trim_keeps_only_the_turns_of_each_cell(self):
        """合成のシートで、T 字・十字のセルは、そのセルに残る曲がりの画素だけを残す（切り替えの絵は残る向きだけ。#581）。
        曲がりごとの目印は、奥の角の帯と、隣のコマとつなぐ窓（_keep_joins）の外に置く。"""
        size, clear = ami_way.CELL_SIZE, ami_way_trim.CLEAR
        probes = {"sw": (220, 253), "nw": (256, 235), "ne": (292, 253), "se": (256, 271)}
        sheet = Image.new("RGB", (15 * size, 8 * size), clear)
        cells = [(name, state, cell, turns) for name, (first, _, turns) in ami_way_trim.JUNCTIONS.items()
                 for state, cell in enumerate(ami_way_trim.junction_cells(*first))]
        for season in ami_way_trim.SEASON_ROWS:
            for corner, (col, _, _) in ami_way_trim.CORNERS.items():
                x, y = probes[corner]
                sheet.putpixel((col * size + x, (2 + season) * size + y), (10, 20, 30))
            for _, _, (row, col), _ in cells:
                for x, y in probes.values():
                    sheet.putpixel((col * size + x, (row + season) * size + y), (10, 20, 30))
            # 奥の角の置きかえは、切り替えの絵では y=217 まで（レールを消した所があるので、直線のレールを写さない）
            for y in (214, 219):
                sheet.putpixel((2 * size + 305, season * size + y), (50, 60, 70))
                sheet.putpixel((10 * size + 305, (2 + season) * size + y), (80, 90, 100))
        ami_way_trim.trim(sheet)
        for season in ami_way_trim.SEASON_ROWS:
            got = [sheet.getpixel((10 * size + 305, (2 + season) * size + y)) for y in (214, 219)]
            self.assertEqual(got, [(50, 60, 70), (80, 90, 100)], season)
        for season in ami_way_trim.SEASON_ROWS:
            for name, state, (row, col), turns in cells:
                kept = {c for c, (x, y) in probes.items() if sheet.getpixel((col * size + x, (row + season) * size + y)) != clear}
                self.assertEqual(kept, set(ami_way_trim.cell_turns(name, turns, state)), (name, state, season))

    @unittest.skipUnless(Image, "Pillow が無い")
    def test_trim_does_not_give_back_gravel_outside_a_junction(self):
        """T 字・十字の、直線と曲がりを重ねた形の外の画素は、斜めの隣に覆われなくても、砂利の地上の線路では戻さない（#954）。
        レールだけの絵は戻す。"""
        size, clear, color = ami_way.CELL_SIZE, ami_way_trim.CLEAR, (10, 20, 30)
        (row, col), x, y = ami_way_trim.JUNCTIONS["sew"][0], 170, 221  # w の辺の中点の窓の中
        for rail_only, want in ((False, clear), (True, color)):
            sheet = Image.new("RGB", (15 * size, 8 * size), clear)
            sheet.putpixel((col * size + x, row * size + y), color)
            ami_way_trim.trim(sheet, rail_only)
            self.assertEqual(sheet.getpixel((col * size + x, row * size + y)), want, rail_only)

    @unittest.skipUnless(Image, "Pillow が無い")
    def test_trim_turns_gravel_over_the_apron_into_earth(self):
        """路肩のある線路は、形のコマが土だけの所の砂利を土の色にする。路肩の無い線路は変えない（#1511）。"""
        size, clear, gravel, earth = ami_way.CELL_SIZE, ami_way_trim.CLEAR, (110, 110, 100), (130, 100, 75)
        (row, col), x, y = ami_way_trim.JUNCTIONS["sew"][0], 170, 221
        for apron, want in ((False, gravel), (True, earth)):
            sheet = Image.new("RGB", (15 * size, 8 * size), clear)
            sheet.putpixel((col * size + x, row * size + y), gravel)
            line_row, line_col = ami_way_trim.LINE_CELL["we"]
            sheet.putpixel((line_col * size + x, line_row * size + y), earth)
            ami_way_trim.trim(sheet, apron=apron)
            self.assertEqual(sheet.getpixel((col * size + x, row * size + y)), want, apron)

    @unittest.skipUnless(Image, "Pillow が無い")
    def test_committed_elevated_sheet_has_clean_back_corners(self):
        """高架の奥の角は、分岐器の絵も含めて直線か北西の曲がりの画素になっている（#527）。"""
        self.assertEqual([name for name, _ in self.trimmed("elevated")], ["pak256_narrow_rail_elev", "pak256_rail_elev", "pak256_rail_fast_elev", "pak256_wide_rail_elev"])
        for name, stem in self.trimmed("elevated"):
            with Image.open(stem + ".png") as im:
                sheet = im.convert("RGB")
            again = sheet.copy()
            ami_way_trim.trim_elevated(again)
            self.assertEqual(again.tobytes(), sheet.tobytes(), name)

            def pixel(row, col, x, y):
                return sheet.getpixel((col * ami_way.CELL_SIZE + x, row * ami_way.CELL_SIZE + y))

            # ((行, 列), 左端の x, 画素の元の (行, 列))。行は夏（雪は 8 行下）
            for (row, col), x0, source in self.ELEVATED_SOURCES:
                for season in (0, 8):
                    for y in range(210, 218 if row == 2 else 226):
                        for x in range(x0, x0 + 4):
                            want = pixel(source[0] + season, source[1], x, y)
                            got = pixel(row + season, col, x, y)
                            if ami_way_trim.CLEAR not in (want, got):
                                self.assertEqual(got, want, (name, row + season, col, x, y))

    # 高架で書き換える所の全部。((行, 列), 左端の x, 画素の元の (行, 列))
    ELEVATED_SOURCES = [((2, 5), 204, (0, 3)), ((2, 7), 304, (0, 2)), ((3, 5), 304, (0, 2)), ((3, 6), 304, (2, 6)),
                        ((3, 7), 204, (2, 6)), ((3, 8), 204, (0, 3)), ((3, 9), 204, (2, 6)), ((3, 9), 304, (2, 6))]
    # 切り替えの絵は、重なる曲がりと直線があるセル（値 1 の nse・sew・nsew）だけ書き換える（#581）
    ELEVATED_SOURCES += [((2, col), x0, source) for col, x0, source in (
        (10, 304, (0, 2)), (13, 204, (0, 3)), (14, 204, (0, 3)), (14, 304, (0, 2)))]

    @unittest.skipUnless(Image, "Pillow が無い")
    def test_trim_elevated_copies_only_the_back_corners(self):
        """セルごとに違う色のシートに掛けて、どの画素がどのセルから来たかを確かめる（#527）。行の範囲は固定の値で見る。"""
        size = ami_way.CELL_SIZE

        def color(row, col):
            return (col * 10, row * 10, 7)

        sheet = Image.new("RGB", (15 * size, 16 * size))
        for row in range(16):
            for col in range(15):
                sheet.paste(color(row, col), (col * size, row * size, (col + 1) * size, (row + 1) * size))
        ami_way_trim.trim_elevated(sheet)
        listed = {(cell, x0) for cell, x0, _ in self.ELEVATED_SOURCES}
        for season in (0, 8):
            for row in (2, 3):
                for col in range(5, 15):
                    for x0 in (204, 304):
                        if ((row, col), x0) not in listed:  # 一覧に無い角は変えない
                            self.assertEqual(sheet.getpixel((col * size + x0, (row + season) * size + 214)),
                                             color(row + season, col), (row + season, col, x0))
        for (row, col), x0, source in self.ELEVATED_SOURCES:
            for season in (0, 8):
                copied = range(210, 218 if row == 2 else 226)
                for y in range(206, 230):
                    for x in range(x0, x0 + 4):
                        want = color(source[0] + season, source[1]) if y in copied else color(row + season, col)
                        self.assertEqual(sheet.getpixel((col * size + x, (row + season) * size + y)), want,
                                         (row + season, col, x, y))
                for x in (x0 - 1, x0 + 4):
                    self.assertEqual(sheet.getpixel((col * size + x, (row + season) * size + 214)),
                                     color(row + season, col), (row + season, col, x))


class MoundTest(unittest.TestCase):
    """坑口の上を草の盛りかコンクリートの覆いにする部品（ami_way_mound.py。#1353）。AMI・Blender は使わない。"""

    def test_wiring(self):
        """道具と地面の絵が変わったら描き直す。塗り替えは灰色をそろえた後、アイコンの前。"""
        self.assertLessEqual({"ami_way_mound.py", "ami_way_mound_parts.py"}, set(ami_way.TOOL_FILES))
        spec = {"kind": "tunnel", "drop": 4, "base": "ami_x", "dat": dict(test_ami_way.KindTest.DAT, way="pak256_x")}
        self.assertTrue(test_ami_way.KindTest().load(dict(spec, mound="grass"))["mound"])
        bridge = {k: v for k, v in spec.items() if k != "drop"}
        for bad in (dict(spec, mound=True), dict(bridge, kind="road_bridge", mound="grass")):
            with self.assertRaises(SystemExit), mock.patch("sys.stderr", new_callable=io.StringIO):
                test_ami_way.KindTest().load(bad)
        found = ami_way.specs()
        tunnels = [n for n, p in found.items() if ami_way.load_spec(p)["kind"] in ami_way.TUNNEL_KINDS]
        self.assertEqual(len(tunnels), 7)
        for name in tunnels:  # 坑口は全部この形
            self.assertTrue(ami_way.load_spec(found[name]).get("mound"), name)
            self.assertIsNotNone(ami_way.done_state(name, found, "1" * 40)["climate"], name)
        self.assertIsNone(ami_way.done_state("pak256_rail_bridge", found, "1" * 40)["climate"])
        text = inspect.getsource(ami_way.render)
        self.assertLess(text.index("level_sheet(stage"), text.index("mound_mouths(stage"))
        self.assertLess(text.index("mound_mouths(stage"), text.index("icons(stage)"))

    CORNERS = {"n": (0, 0, 2, 2), "s": (2, 2, 0, 0), "e": (0, 2, 2, 0), "w": (2, 0, 0, 2)}  # 口の升の角の高さ（sw・se・ne・nw）

    @staticmethod
    def unground(corners, ribi):
        """本体が口の升の地面のうち描かない画素（256 の升）。道が ribi（"n"・"w" の並び）へつながるとき、grund.cc の clip_way_background は
        升の北・西の辺（nw の角の高さだけ上げる）の外を切り抜く。口の線から数えるので、ami_way_mound.unground とは別に書く"""
        import numpy as np
        sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "objects", "ground", "temperate"))
        try:
            import draw_ground
        finally:
            del sys.path[0]
        ground = np.asarray(draw_ground.lightmap(*corners))[..., 3] > 0
        y, x = np.mgrid[0:256, 0:256]
        top, out = 128 - 32 * corners[3], np.zeros((256, 256), bool)
        if "n" in ribi:
            out |= y < top + (x - 128) / 2
        if "w" in ribi:
            out |= y < top + (127 - x) / 2
        return ground & out

    def test_no_gap_where_the_game_draws_no_ground(self):
        """口の升の地面は、道が横にもつながると（並んだ運河）本体が一部を描かず、前の画面の色が残る。そこは手前の絵を透明にしない
        （奥の絵も同じ線で切り抜かれるので、手前の絵で見る）。6 種 × 4 向き × 端 × 夏・雪のすべてで（#1353）"""
        import numpy as np
        from PIL import Image
        areas = {face: self.unground(c, "nw") for face, c in self.CORNERS.items()}
        self.assertEqual({face: int(a.sum()) > 1500 for face, a in areas.items()}, {"n": False, "s": True, "e": True, "w": False})
        tunnels = [p for p in ami_way.specs().values() if ami_way.load_spec(p)["kind"] in ami_way.TUNNEL_KINDS]
        self.assertEqual(len(tunnels), 7)
        for path in tunnels:
            base = os.path.join(os.path.dirname(path), os.path.basename(os.path.dirname(path)))
            with Image.open(base + ".png") as im:
                solid = (np.asarray(im.convert("RGB")) != (231, 255, 255)).any(-1)
            for face, area in areas.items():
                for end in ami_way.mouth_ends(base + ".dat"):
                    for season in (0, 1):
                        row, col = ami_way.dat_cell(base + ".dat", f"frontimage[{face}{end}][{season}]")
                        cell = solid[row * 512 + 64:row * 512 + 320, col * 512 + 128:col * 512 + 384]
                        self.assertEqual(int((area & ~cell).sum()), 0, f"{base} {face}{end} {season}: 地面の無い所が透明")

    def test_shape_fits_the_bore(self):
        """壁の上の縁は、下がっても穴の角に掛からない。土は正面の壁より高くなく、坂の面より低くない。"""
        import numpy as np
        M = ami_way.ami_way_mound
        s, t = np.meshgrid(np.linspace(M.DEEP, M.TILE, 60), np.linspace(-5, 5, 61), indexing="ij")
        for bore in (1.70, 2.2, 3.60, 4.66):  # 線路・モノレール、間、運河、道路
            shape = M.Shape.around(bore, 1.5, 2.9)
            self.assertGreater(float(shape.wall_top(bore)) - M.COPING, 3.03, bore)  # 笠石の下の端が、穴（高さ 8m）の角より上
            self.assertLess(shape.wing, M.TILE / 2)
            for face in M.DIRS:
                for opened in ((), (1,), (-1,), (1, -1)):
                    z = shape.height(s, t, *M.world(face, s, t), opened)
                    self.assertLessEqual(float(z.max()), M.TOP + 0.02, (bore, face, opened))
                    self.assertGreaterEqual(float((z - M.slope(s)).min()), -0.2, (bore, face, opened))
                    # 真ん中は、手前から奥まで壁の上の高さ（坂の面のままだと、手前で 2 段ほど低い）
                    self.assertGreater(float(z[(abs(t) < 1) & (s < 9)].min()), M.TOP - 0.45, (bore, face, opened))
                    for u in (1, -1):  # 隣に口の無い側の端は、坂の面へ落ちる。口のある側は落ちない
                        rise = (z - M.slope(s))[(t * u > 4.99) & (s > 3.5) & (s < 7)]
                        self.assertTrue(rise.min() > 0.8 if u in opened else rise.max() < 0.8, (bore, face, opened, u))

    def test_neighbours_meet_at_the_border(self):
        """並べた口の土は、升の境で高さがつながり、壁の上の高さのまま（両方とも坂の面まで落ちていても差は 0 なので、高さも見る）。"""
        import numpy as np
        M = ami_way.ami_way_mound
        shape, s = M.Shape.around(1.70, 1.5, 2.9), np.linspace(M.DEEP, M.TILE, 80)
        for face in M.DIRS:
            a, b = (shape.height(s, t, *M.world(face, s, t), (1, -1)) for t in (np.full_like(s, 5.0), np.full_like(s, -5.0)))
            self.assertLess(float(abs(a - b).max()), 1e-6, face)
            self.assertGreater(float(min(a.min(), b.min())), M.TOP - 0.45, face)
        for u in (1, -1):  # 片側だけに隣があるときも、その側の境は同じ高さ。壁の上の縁も下がらない
            z = shape.height(s, np.full_like(s, 5.0 * u), *M.world("n", s, np.full_like(s, 5.0 * u)), (u,))
            self.assertGreater(float(z.min()), M.TOP - 0.45, u)
            self.assertAlmostEqual(float(shape.wall_top(5.0 * u, (u,))), M.TOP)
            self.assertLess(float(shape.wall_top(-5.0 * u, (u,))), M.TOP - 1)

    def test_slab_is_flat_and_as_wide_as_the_road(self):
        """コンクリートの覆いは、上の面が壁の上の縁より下がらず、奥の端で坂の上の端の高さに届き、穴の狭い口も道路の幅（#1615）。"""
        import numpy as np
        M = ami_way.ami_way_mound
        narrow, road = M.Slab.around(1.70, 1.5, 2.9), M.Slab.around(M.ROAD_BORE, 1.5, 2.9)
        self.assertEqual(narrow.wing, road.wing)
        s, t = np.meshgrid(np.linspace(M.DEEP, M.TILE, 60), np.linspace(-5, 5, 61), indexing="ij")
        for opened in ((), (1,), (1, -1)):
            top = narrow.top(s, t, opened)
            self.assertGreaterEqual(float((top - narrow.wall_top(t, opened)).min()), -1e-6, opened)
            np.testing.assert_allclose(top[-1], M.TOP, atol=1e-6)
            z = narrow.height(s, t, *M.world("n", s, t), opened)
            self.assertGreaterEqual(float((z - M.slope(s)).min()), -1e-6, opened)

    # 口の壁の、画面で奥（上）になる側（t の符号）。この側の上の角は、後ろに土が重ならず、外形の角になる
    FAR = {"n": 1, "s": -1, "e": 1, "w": -1}

    @staticmethod
    def pixel(face, s, t, z):
        """口の座標 (s, t, z) の、升の絵（512）の上の (行, 列)"""
        M = ami_way.ami_way_mound
        x, y = M.world(face, s, t)
        return int(256 + 6.4 * (x - y) - 64 / M.TOP * z), int(256 + 12.8 * (x + y))

    def test_committed_sheets_are_mounds(self):
        """コミットした 6 種の絵が、箱でなく土の形。箱の壁の上の奥の角だった所は、隣に口が無ければ透明、あれば絵がある。
        壁の真ん中は上まで絵がある。4 向き × 端 × 夏・雪。"""
        import numpy as np
        from PIL import Image
        M = ami_way.ami_way_mound
        checked = 0
        for name, path in ami_way.specs().items():
            if ami_way.load_spec(path)["kind"] not in ami_way.TUNNEL_KINDS:
                continue
            checked += 1
            base = os.path.join(os.path.dirname(path), name)
            with Image.open(base + ".png") as im:
                solid = (np.asarray(im.convert("RGB")) != M.CLEAR).any(-1)
            for face in M.DIRS:
                for end in ami_way.mouth_ends(base + ".dat"):
                    for season in (0, 1):
                        row, col = ami_way.dat_cell(base + ".dat", f"frontimage[{face}{end}][{season}]")
                        cell = solid[row * 512:(row + 1) * 512, col * 512:(col + 1) * 512]
                        where = (name, face, end, season)
                        joined = end in ("m", "r" if self.FAR[face] > 0 else "l")
                        self.assertEqual(bool(cell[self.pixel(face, 0.0, 4.9 * self.FAR[face], M.TOP - 0.25)]), joined, where)
                        self.assertTrue(cell[self.pixel(face, 0.0, 0.0, M.TOP - 0.15)], where)
        self.assertEqual(checked, 7)

    def test_committed_seen_mouths_hide_the_bank(self):
        """コミットした 6 種の手前を向く口（n・w）の手前の絵は、口の升の車両が坂の面の上に出る所を塞ぐ（#1420）。
        車両の屋根の高さの点を、奥行きを変えて見る。"""
        import numpy as np
        from PIL import Image
        M = ami_way.ami_way_mound
        checked = 0
        for name, path in ami_way.specs().items():
            if ami_way.load_spec(path)["kind"] not in ami_way.TUNNEL_KINDS:
                continue
            checked += 1
            base = os.path.join(os.path.dirname(path), name)
            with Image.open(base + ".png") as im:
                solid = (np.asarray(im.convert("RGB")) != M.CLEAR).any(-1)
            for face in M.SEEN:
                for end in ami_way.mouth_ends(base + ".dat"):
                    for season in (0, 1):
                        row, col = ami_way.dat_cell(base + ".dat", f"frontimage[{face}{end}][{season}]")
                        cell = solid[row * 512:(row + 1) * 512, col * 512:(col + 1) * 512]
                        # 口の面から奥へ (s)、横 (t)、高さ (z)。盛りだけだった前の絵では、10 より奥が抜ける
                        for point in ((5.0, 0.0, 2.8), (10.0, 0.0, 2.8), (11.0, -1.2, 2.0), (11.0, 1.2, 2.8), (12.0, 0.0, 2.0), (13.0, 0.0, 1.0)):
                            self.assertTrue(cell[self.pixel(face, *point)], (name, face, end, season, point))
        self.assertEqual(checked, 7)

    def test_apply_repaints_only_the_outside(self):
        """計算で作った箱の坑口を塗り替える。壁の低い所・穴の中は同じ画素のまま、外形の外へ出ず、車両の届く所は隠したまま、
        本体が地面を描かないことのある所も塗る。上の角は消え、壁は渡した素材の色、土は夏と雪で違う色になる。隣に口のある側は、
        壁の角も、その奥の土も、升の端まで続く。奥の絵も同じに塗り替わり、手前の絵との違いは、奥を向く口の車両より後ろの土だけ
        （車両の空間は、実装の vehicle を使わずに数える）。寸法は、その画素がいちばん多い道路の口。"""
        import numpy as np
        from PIL import Image
        M = ami_way.ami_way_mound
        bore, opened = 4.66, {"": (), "m": (1, -1)}
        shape = M.Shape.around(bore, 3.598, 3.03)

        def cast(face, inside):
            """視線を上から降ろして、inside(s, t, z) に初めて入る点。(座標と有無) の配列"""
            out = np.zeros((M.CELL, M.CELL, 4), np.float32)
            part = out[M.WINDOW]
            for z in np.arange(M.TOP, -0.001, -0.02):
                x, y = M.point(z)
                new = (part[..., 3] == 0) & inside(*M.along(face, x, y), z)
                part[new] = np.stack([x, y, np.full_like(x, z), np.ones_like(x)], -1)[new]
            return out

        def at(face, end, season, front):
            return "nsew".index(face), ("", "m").index(end) * 4 + season * 2 + front

        wall_rgb, inner = (200, 40, 40), (10, 10, 60)
        sheet = np.empty((4 * M.CELL, 8 * M.CELL, 3), np.uint8)
        sheet[:] = M.CLEAR
        with Image.open(os.path.join(ami_way.ROOT, M.GROUND)) as im:
            ground = np.asarray(im.convert("RGB"))
        noise = np.random.default_rng(1353).integers(-12, 13, (M.CELL, M.CELL, 1))
        boxes = {}
        with tempfile.TemporaryDirectory() as folder:
            with open(os.path.join(folder, "shape.json"), "w", encoding="utf-8") as f:
                json.dump(vars(shape), f)
            for face in M.DIRS:
                hole = lambda s, t, z: (abs(t) < bore) & (z < 3.2)
                box = cast(face, lambda s, t, z: (s >= 0) & (s <= M.TILE) & (abs(t) <= 5) & ~hole(s, t, z))
                boxes[face] = box
                paint = np.clip(np.array((150, 130, 100)) + noise, 0, 255)
                s, t = M.along(face, box[..., 0], box[..., 1])
                inside = (s > 0.06) & (s < 9.9) & (abs(t) < bore + 0.05) & (box[..., 2] < 3.2)
                paint = np.where(inside[..., None], inner, paint)
                for end, sides in opened.items():
                    low = cast(face, lambda s, t, z: (s >= 0) & (s <= M.DEEP) & (abs(t) <= 5) & (z <= shape.wall_top(t, sides)) & ~hole(s, t, z))
                    color = np.zeros((M.CELL, M.CELL, 4), np.float32)
                    color[..., :3], color[..., 3] = np.array(wall_rgb) / 255, low[..., 3]
                    np.savez(os.path.join(folder, f"{face}{end}.npz"), opened=np.array(sides, int), box=box, wall=color, wall_snow=color, wall_pos=low)
                    for season in (0, 1):
                        for front in (0, 1):
                            r, c = at(face, end, season, front)
                            cell = sheet[r * 512:(r + 1) * 512, c * 512:(c + 1) * 512]
                            cell[box[..., 3] > 0] = paint[box[..., 3] > 0]
            before = sheet.copy()
            out = M.apply(sheet, ground, folder, at, tuple(opened), "grass")
            slab = M.apply(sheet, ground, folder, at, tuple(opened), "concrete")
        np.testing.assert_array_equal(sheet, before)  # 渡した配列は変えない
        self.assertFalse(((slab != M.CLEAR).any(-1) & (sheet == M.CLEAR).all(-1)).any())  # 覆いも外形の外へ出ない
        self.assertTrue((slab != sheet).any())
        for face, box in boxes.items():
            s, t = M.along(face, box[..., 0], box[..., 1])
            had, z = box[..., 3] > 0, box[..., 2]
            keep = had & ((s > 0.06) & (s < 9.9) & (abs(t) < bore + 0.05) & (z < 3.2) | (s < 0.05) & (abs(t) < 4.9) & (z < 1.4))
            car = cast(face, lambda s, t, z: (s > -5) & (s < 10) & (abs(t) < shape.car_half) & (z < shape.car_tall))
            need = cast(face, lambda s, t, z: (s > 0) & (s < 16) & (abs(t) < shape.car_half) & (z < shape.car_tall))[..., 3] > 0
            near = np.zeros_like(need)
            near[M.WINDOW] = M.along(face, *M.point(M.TOP))[0] < M.TILE
            need &= near  # 坂の上の端より手前（先は、奥の升の地面が隠す）
            self.assertGreater(int((need & had).sum()), 5000, face)
            bare = np.zeros_like(had)
            bare[64:320, 128:384] = self.unground(self.CORNERS[face], "nw")
            for end in opened:
                shown, cells = [], {}
                for season in (0, 1):
                    for front in (0, 1):
                        r, c = at(face, end, season, front)
                        old, new = (v[r * 512:(r + 1) * 512, c * 512:(c + 1) * 512].astype(int) for v in (sheet, out))
                        solid, where = (new != M.CLEAR).any(-1), (face, end, season, front)
                        self.assertFalse((solid & ~had).any(), where)
                        self.assertTrue((new == old)[keep].all(), where)
                        cells[season, front] = new, solid
                        if front:
                            self.assertTrue(solid[(need | bare) & had].all(), where)
                            for depth, down in ((0.0, 0.25), (5.0, 0.35)):  # 壁の角と、奥の土
                                corner = self.pixel(face, depth, 4.9 * self.FAR[face], M.TOP - down)
                                self.assertEqual(bool(solid[corner]), bool(end), (where, depth))
                            wall = (abs(new - np.array(wall_rgb)) < 10).all(-1)
                            self.assertGreater(int(wall.sum()), 200, where)
                            shown.append(new[solid & had & ~keep & ~wall & (z > M.TOP - 0.1) & (s > 3)])
                    (back, on), (new, seen) = cells[season, 0], cells[season, 1]
                    self.assertTrue((back == new)[seen].all(), (face, end, season))  # 奥の絵も同じに塗り替わる
                    behind = on & ~seen & (car[..., 3] > 0)
                    # 手前を向く口の土は、必ず手前の絵に入る（#1420）。奥を向く 1 本の口（s・e）の裾は車両の後ろになる所がある（27〜59 画素）
                    if face in "se" and not end:
                        self.assertGreater(int(behind.sum()), 20, (face, end, season))
                    else:
                        self.assertEqual(int(behind.sum()), 0, (face, end, season))
                summer, snow = (v.mean(0) for v in shown)
                self.assertGreater(summer[0] - summer[2], 20, (face, end))   # 土と草は赤が青より強い（黄緑の草。#1615）
                self.assertGreater(snow[2] - snow[0], 5, (face, end))        # 雪は青白い
                self.assertGreater(snow[2], summer[2] + 40, (face, end))

    def test_grass_tufts_on_the_seen_side_only(self):
        """裾の草の株は、見える側の裾の、土のある升の範囲だけに出る。隣に坑口のある側には出ない（#1697）"""
        import types
        import numpy as np
        M = ami_way.ami_way_mound
        for face, u in M.VISIBLE.items():
            x, y = M.point(1.0)
            s, t = M.along(face, x, y)
            mouth = types.SimpleNamespace(face=face, opened=(), x=x, y=y, s=s, t=t)
            hill = np.ones_like(s, bool)
            tufts = M.Mouth._tufts(mouth, hill)
            self.assertGreater(int(tufts.sum()), 100, face)
            self.assertTrue((t * u > 3.4)[tufts].all(), (face, "見える側の外"))
            self.assertEqual(int(M.Mouth._tufts(mouth, ~hill).sum()), 0, face)
            mouth.opened = (u,)
            self.assertEqual(int(M.Mouth._tufts(mouth, hill).sum()), 0, (face, "隣に口"))

    def test_grass_snow_is_stepped_with_a_rim(self):
        """草の盛りの雪は、本体の雪の明るさの段だけで塗り（ぼかしで坂へ薄れない）、上の縁に影があり、奥を向く口の下の縁には影が無い（#1723）。"""
        import numpy as np
        from PIL import Image
        M = ami_way.ami_way_mound
        shape = M.Shape.around(4.66, 3.598, 3.03)
        drawn = []
        real = M.Mouth._snow

        def keep(mouth, paint):
            out = real(mouth, paint)
            drawn.append((mouth, paint, out))
            return out

        def cast(face):
            out = np.zeros((M.CELL, M.CELL, 4), np.float32)
            part = out[M.WINDOW]
            for z in np.arange(M.TOP, -0.001, -0.02):
                x, y = M.point(z)
                s, t = M.along(face, x, y)
                new = (part[..., 3] == 0) & (s >= 0) & (s <= M.TILE) & (abs(t) <= 5)
                part[new] = np.stack([x, y, np.full_like(x, z), np.ones_like(x)], -1)[new]
            return out

        def at(face, end, season, front):
            return "nsew".index(face), season * 2 + front

        with Image.open(os.path.join(ami_way.ROOT, M.GROUND)) as im:
            ground = np.asarray(im.convert("RGB"))
        sheet = np.empty((4 * M.CELL, 4 * M.CELL, 3), np.uint8)
        sheet[:] = M.CLEAR
        with tempfile.TemporaryDirectory() as folder, mock.patch.object(M.Mouth, "_snow", keep):
            with open(os.path.join(folder, "shape.json"), "w", encoding="utf-8") as f:
                json.dump(vars(shape), f)
            for face in M.DIRS:
                box = cast(face)
                blank = np.zeros((M.CELL, M.CELL, 4), np.float32)
                np.savez(os.path.join(folder, f"{face}.npz"), opened=np.array((), int), box=box, wall=blank, wall_snow=blank, wall_pos=blank)
                for season in (0, 1):
                    for front in (0, 1):
                        r, c = at(face, "", season, front)
                        sheet[r * 512:(r + 1) * 512, c * 512:(c + 1) * 512][box[..., 3] > 0] = (150, 130, 100)
            M.apply(sheet, ground, folder, at, ("",), "grass")
        self.assertEqual(len(drawn), 4)
        for mouth, paint, out in drawn:
            level = round(mouth.ground * 16)
            dim = level * 0.76 if level >= 16 else level - 1  # 日陰の坂の影は 1 段だけ暗い（3 段だと濃い灰色の線に見える。#1697）
            steps = [level - 1, level, level + 1, level + 2 * np.sign(16 - level), min(level * 1.2, 17.0), dim]
            colors = np.stack([paint.snow(np.full_like(mouth.s, k / 16)) for k in steps])
            earth = mouth.earth
            self.assertTrue((colors == out).all(-1).any(0)[earth].all(), (mouth.face, "段に無い色"))
            shadow = mouth.rim
            self.assertTrue((out == colors[-1]).all(-1)[shadow].all(), (mouth.face, "縁の影の段"))
            self.assertGreater(int(shadow.sum()), 50, (mouth.face, "縁の影が無い"))
            if mouth.face not in M.SEEN:
                below = ~np.roll(mouth.earth | mouth.wall, -6, 0)
                self.assertEqual(int((shadow & below).sum()), 0, (mouth.face, "下の縁に影"))

    def test_light_is_the_grounds(self):
        """面の明るさは、本体が地面の絵に掛ける光（LightTexture を 8 段に切った値 ÷ 16）と、平らと 2 段の坂で同じ。"""
        import numpy as np
        M = ami_way.ami_way_mound
        with open(os.path.join(ami_way.ROOT, "objects", "ground", "temperate", "draw_ground.py"), encoding="utf-8") as f:
            text = f.read()
        shade, lit = (int(re.search(rf"^{name} = \{{1: \d+, 2: (\d+)\}}", text, re.M)[1]) for name in ("SHADE", "LIT"))
        n = float(np.hypot(M.TILE, M.TOP))
        want = {"n": lit // 8 / 16, "e": lit // 8 / 16, "s": shade // 8 / 16, "w": shade // 8 / 16}
        self.assertAlmostEqual(float(M.daylight(0.0, 0.0, 1.0)), 134 // 8 / 16, delta=0.01)
        for face, (dx, dy) in M.DIRS.items():
            self.assertAlmostEqual(float(M.daylight(-dx * M.TOP / n, -dy * M.TOP / n, M.TILE / n)), want[face], delta=0.02, msg=face)


if __name__ == "__main__":
    unittest.main()
