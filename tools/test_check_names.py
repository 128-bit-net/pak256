"""check_names.py の検査（ゲームも makeobj も gh も使わない）。python -X utf8 -m unittest discover -s tools -p "test_*.py" """
import contextlib
import io
import os
import sys
import tempfile
import unittest
import zipfile
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import check_names  # noqa: E402

BUS = ("vehicle", "pak256_bus")
ROAD = ("way", "ami_road_local")


class CheckNamesTest(unittest.TestCase):
    def test_pick_previous(self):
        tags = ["v0.6.0", "v0.10.0", "v0.9.0", "vendor-ami-256-alpha.11"]
        self.assertEqual(check_names.pick_previous(tags), "v0.10.0")
        self.assertEqual(check_names.pick_previous(tags, "v0.10.0"), "v0.9.0")
        self.assertEqual(check_names.pick_previous(tags, "v0.10.0-test"), "v0.9.0")
        self.assertIsNone(check_names.pick_previous(["vendor-ami-256-alpha.11"]))

    def test_compare(self):
        allow = {BUS: "作り直した", ("tree", "pak256_gone"): "前の版より前に消した"}
        self.assertEqual(check_names.compare({BUS, ROAD}, {ROAD}, {}), ([BUS], [], []))
        self.assertEqual(check_names.compare({BUS, ROAD}, {ROAD}, allow), ([], [BUS], [("tree", "pak256_gone")]))
        # 同じ名前でも種類が変われば、無くなった物として扱う
        self.assertEqual(check_names.compare({BUS}, {("way", "pak256_bus")}, {})[0], [BUS])

    def test_read_allow(self):
        with tempfile.TemporaryDirectory() as t:
            path = os.path.join(t, "a.txt")
            with open(path, "w", encoding="utf-8") as f:
                f.write("# 見出し\n\nvehicle pak256_bus # 作り直した（#1）\n")
            self.assertEqual(check_names.read_allow(path), {BUS: "作り直した（#1）"})
            for bad in ("vehicle pak256_bus\n", "vehicle pak256_bus #  \n", "pak256_bus # 理由\n"):
                with open(path, "w", encoding="utf-8") as f:
                    f.write(bad)
                with self.assertRaises(ValueError):
                    check_names.read_allow(path)

    def test_committed_allow_list_is_readable(self):
        check_names.read_allow()

    def test_zip_objects_takes_only_pak_folder(self):
        with tempfile.TemporaryDirectory() as t:
            path = os.path.join(t, "a.zip")
            with zipfile.ZipFile(path, "w") as z:
                for name in ("pak256/a.pak", "pak256/config/b.pak", "other/c.pak", "pak256/demo.sve"):
                    z.writestr(name, b"")
            with mock.patch.object(check_names.check_demo, "pak_objects",
                                   side_effect=lambda d, m: set(os.listdir(d))):
                self.assertEqual(check_names.zip_objects(path), {"a.pak"})

    def run_main(self, new, allow=None, tags=("v0.7.0",), argv=(), old=(BUS, ROAD), ref=("branch", "main")):
        out = io.StringIO()
        with mock.patch.object(check_names, "read_allow", return_value=allow or {}), \
                mock.patch.object(check_names, "release_tags", return_value=list(tags)), \
                mock.patch.object(check_names, "previous_objects", return_value=set(old)), \
                mock.patch.object(check_names.check_demo, "pak_objects", return_value=new), \
                mock.patch.dict(os.environ, {"GITHUB_REF_TYPE": ref[0], "GITHUB_REF_NAME": ref[1]}), \
                contextlib.redirect_stdout(out):
            check_names.main(list(argv))
        return out.getvalue()

    def test_main(self):
        self.run_main({BUS, ROAD})
        with self.assertRaises(SystemExit) as cm:
            self.run_main({ROAD})
        self.assertIn("vehicle pak256_bus", cm.exception.code)
        self.assertIn("作り直した", self.run_main({ROAD}, allow={BUS: "作り直した"}))

    def test_main_on_tag_compares_with_older_release(self):
        out = self.run_main({BUS, ROAD}, tags=("v0.8.0", "v0.7.0"), ref=("tag", "v0.7.1"))
        self.assertIn("v0.7.0 の", out)

    def test_main_fails_when_previous_has_no_objects(self):
        with self.assertRaises(SystemExit):
            self.run_main({BUS}, old=())

    def test_main_passes_without_release_but_fails_when_unreadable(self):
        self.assertIn("無いので", self.run_main(set(), tags=()))
        with mock.patch.object(check_names, "gh", side_effect=ValueError("gh release list が失敗")), \
                self.assertRaises(SystemExit) as cm:
            check_names.main([])
        self.assertIn("失敗", cm.exception.code)


if __name__ == "__main__":
    unittest.main()
