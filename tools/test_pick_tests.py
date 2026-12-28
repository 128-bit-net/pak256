"""pick_tests.py の検査。MIT License。

- 落ちた 9 件（2026-12-27〜28 の PR の CI）の変えたファイルで、落ちた物が選ばれること（表 pick_tests_reads.json の実物で見る）。
    python -X utf8 -m unittest discover -s tools -p "test_pick_tests.py"
"""
import contextlib
import io
import os
import tempfile
import unittest
from unittest import mock

import pick_tests as P

TOWN = "objects/city/town_buildings/"
# (PR, 落ちたコミットの変えたファイルの抜き出し, 落ちたテスト)
FAILURES = (
    ("#1414", ["objects/vehicle/road/horse_omnibus/horse_omnibus.yaml", "objects/vehicle/road/horse_omnibus/horse_omnibus.png",
               "objects/vehicle/road/horse_omnibus/blender/render_horse_omnibus.py", "objects/vehicle/road/draw_vehicles.py",
               "tools/blender/carriage_parts.py"],
     ["test_vehicle_art.py", "test_doc_code.py"]),
    ("#1434 02e22c3f", [TOWN + "shop.png", TOWN + "shop.yaml", "objects/industry/coal_chain/coal_mine.yaml"],
     ["test_special_colors.py", "test_dat_cells.py"]),
    ("#1434 9e127c58", ["objects/industry/coal_chain/coal_mine.yaml", "objects/industry/coal_chain/coal_mine.png"], ["test_dat_cells.py"]),
    ("#1438", [TOWN + "blender/office.py", TOWN + "blender/ground.py"], ["test_blender_art.py"]),
    ("#1443", ["objects/city/town_blocks/draw_town_blocks.py", "objects/city/town_blocks/blender/render_town_blocks.py",
               "tools/blender/kept.py"], ["test_town_blocks.py"]),
    ("#1459", ["objects/airport/air_floodlight/air_floodlight.yaml", "objects/airport/air_paving/air_paving.yaml"],
     ["test_needs_ground.py"]),
    ("#1466", ["objects/airport/terminal/air_terminal.yaml", "text/ja.tab", "text/en.tab"], ["test_text.py"]),
)
IMAGES = (("#1435", "docs/records/2026-12-28_city-rules/compare-plans.png"),
          ("#1482", "docs/records/2026-12-28_cobble-tram-screens/final-day.png"))


class FailedCaseTest(unittest.TestCase):
    def test_tests_are_picked(self):
        for pr, files, expected in FAILURES:
            with self.subTest(pr):
                tests, _ = P.select(files)
                self.assertEqual([t for t in expected if t not in tests], [])
                self.assertLess(len(tests), len(P.test_names()) / 2)

    def test_record_images_are_checked(self):
        for pr, path in IMAGES:
            with self.subTest(pr):
                self.assertIn("記録の画像の大きさ", _would(path))

    def test_big_image_fails(self):
        with tempfile.TemporaryDirectory() as tmp, mock.patch.object(P, "ROOT", tmp):
            with open(os.path.join(tmp, "a.png"), "wb") as f:
                f.write(b"0" * (P.record_image.MAX_BYTES + 1))
            ok, out = P.image_sizes(["a.png"])
            self.assertFalse(ok)
            self.assertIn("a.png", out)


def _would(path):
    """仮のフォルダに同じパスのファイルを置いて、流す物の名前を返す（元の画像は PR の途中の物で、main に無い）。"""
    with tempfile.TemporaryDirectory() as tmp, mock.patch.object(P, "ROOT", tmp):
        full = os.path.join(tmp, path)
        os.makedirs(os.path.dirname(full))
        open(full, "wb").close()
        return [n for n, _, _ in P.doc_checks([path])]


class SelectTest(unittest.TestCase):
    TRACKED = ["a/x/1.yaml", "a/x/2.yaml", "a/y/3.yaml", "a/y/4.yaml", "a/z/5.yaml", "b/6.yaml"]

    def test_compress(self):
        self.assertEqual(P.compress({"a/x/1.yaml", "a/x/2.yaml", "a/y/3.yaml", "a/y/4.yaml"}, self.TRACKED), ["a/*.yaml"])
        self.assertEqual(P.compress({"a/x/1.yaml", "a/x/2.yaml"}, self.TRACKED), ["a/x/*.yaml"])
        self.assertEqual(P.compress({"b/6.yaml"}, self.TRACKED), ["b/6.yaml"])

    def test_select(self):
        with tempfile.TemporaryDirectory() as tmp:
            for name, text in (("test_foo.py", ""), ("test_sweep.py", ""), ("test_new.py", 'glob("objects", "bar.yaml")'),
                               ("test_doc_code.py", "")):
                with open(os.path.join(tmp, name), "w", encoding="utf-8") as f:
                    f.write(text)
            reads = {"test_sweep.py": {"reads": ["objects/*.yaml"]}, "test_foo.py": {"reads": []}, "test_doc_code.py": {"reads": []}}
            tests, unknown = P.select(["objects/c/d.yaml", "tools/foo.py", "x.bin"], reads, tmp)
            self.assertEqual(set(tests), {"test_sweep.py", "test_new.py", "test_foo.py", "test_doc_code.py"})
            self.assertEqual(unknown, ["x.bin"])

    def test_exit_code(self):
        for ok, code in ((True, 0), (False, 1)):
            with mock.patch.object(P, "run_test", return_value=(ok, "")), mock.patch.object(P, "docs_lint", return_value=(True, "")):
                with contextlib.redirect_stdout(io.TextIOWrapper(io.BytesIO(), encoding="utf-8")):
                    self.assertEqual(P.main(["--files", "objects/goods/goods.yaml", "--jobs", "1"]), code)


if __name__ == "__main__":
    unittest.main()
