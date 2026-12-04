"""自前のインフラ（infra/）と tools/ami_way.py の検査。AMI・Blender は使わない。MIT License。"""
import json
import os
import re
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ami_way  # noqa: E402
import build  # noqa: E402
import package  # noqa: E402

try:
    from PIL import Image
except ImportError:  # pragma: no cover
    Image = None

AMI_DAT = """# AMI: ami_road_local（CC BY 4.0）
obj=way
name=ami_road_local
copyright=AMI (CC BY 4.0)
intro_year=1900
topspeed=40
cost=5000
maintenance=100
icon=> ami_road_local.0.0
cursor=ami_road_local.0.1,-128,-64
image[ns][0]=ami_road_local.0.2,-128,-64
"""
VALUES = {"intro_year": 1950, "topspeed": 60, "cost": 1, "maintenance": 2}
REF_RE = re.compile(r"=(?:> )?([a-z0-9_]+)\.(\d+)\.(\d+)")


class ConvertTest(unittest.TestCase):
    def test_names_values_and_refs(self):
        out = ami_way.convert_dat(AMI_DAT, "ami_road_local", "pak256_road_x", VALUES).splitlines()
        for line in ("name=pak256_road_x", "copyright=128na（AMI） / 改変: pak256.LongScale チーム", "cell_size=512", "intro_year=1950",
                     "topspeed=60", "cost=1", "maintenance=2", "icon=> pak256_road_x.0.0",
                     "cursor=pak256_road_x.0.1,-128,-64", "image[ns][0]=pak256_road_x.0.2,-128,-64"):
            self.assertIn(line, out)
        self.assertNotIn("ami_road_local.", "\n".join(out))

    def test_missing_key_stops(self):
        with self.assertRaises(SystemExit):
            ami_way.convert_dat(AMI_DAT.replace("cost=5000\n", ""), "ami_road_local", "pak256_road_x", VALUES)


class SpecTest(unittest.TestCase):
    SPEC = {"base": "ami_road_local", "profile": {}, "dat": VALUES}

    def load(self, extra):
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "way.json")
            with open(path, "w", encoding="utf-8") as f:
                json.dump(dict(self.SPEC, **extra), f)
            return ami_way.load_spec(path)

    def test_dims_is_optional(self):
        self.assertNotIn("dims", self.load({}))
        self.assertEqual(self.load({"dims": {"road.half": 9.5}})["dims"], {"road.half": 9.5})

    def test_bad_dims_stops(self):
        for extra in ({"dims": []}, {"dims": {"road.half": "9"}}, {"dims": {"road.half": True}}, {"dim": {}}):
            with self.assertRaises(SystemExit):
                self.load(extra)


class CommittedTest(unittest.TestCase):
    """コミットした dat と PNG が way.json と合うこと。"""

    def test_dat_matches_spec(self):
        found = ami_way.specs()
        self.assertTrue(found)
        for name, path in found.items():
            spec = ami_way.load_spec(path)
            with open(os.path.join(os.path.dirname(path), name + ".dat"), encoding="utf-8") as f:
                lines = f.read().splitlines()
            self.assertIn(f"name={name}", lines)
            for key, value in spec["dat"].items():
                self.assertIn(f"{key}={value}", lines)

    @unittest.skipUnless(Image, "Pillow が無い")
    def test_refs_are_inside_sheet_and_drawn(self):
        for name, path in ami_way.specs().items():
            folder = os.path.dirname(path)
            with Image.open(os.path.join(folder, name + ".png")) as im:
                sheet = im.convert("RGB")
            with open(os.path.join(folder, name + ".dat"), encoding="utf-8") as f:
                refs = REF_RE.findall(f.read())
            self.assertTrue(refs)
            size = ami_way.CELL_SIZE
            for ref, row, col in refs:
                self.assertEqual(ref, name)
                box = (int(col) * size, int(row) * size, (int(col) + 1) * size, (int(row) + 1) * size)
                self.assertTrue(box[2] <= sheet.width and box[3] <= sheet.height, (name, row, col))
                # 透明色だけのセルを指していない
                self.assertGreater(len(sheet.crop(box).getcolors(size * size)), 1, (name, row, col))


class NotInZipTest(unittest.TestCase):
    """自前のインフラは build/pak_infra/ に組み、配布の zip の材料に入らない。"""

    def test_collect_skips_infra(self):
        with tempfile.TemporaryDirectory() as root:
            for rel in ("build/pak/a.pak", "build/pak_infra/road.pak256_road_x.pak"):
                path = os.path.join(root, *rel.split("/"))
                os.makedirs(os.path.dirname(path), exist_ok=True)
                with open(path, "wb") as f:
                    f.write(b"x")
            arcs = [arc for arc, _ in package.collect_runtime(root, os.path.join(root, "build"))]
        self.assertEqual(arcs, ["pak256/a.pak"])

    def test_infra_is_built_into_own_folder(self):
        with mock.patch.object(build, "makeobj") as makeobj, mock.patch.object(build, "stage", return_value=("r", "d")), \
                mock.patch.object(build.os, "makedirs"):
            build.build_infra()
        self.assertTrue(makeobj.call_args_list)
        for call in makeobj.call_args_list:
            self.assertEqual(call.args[2], build.INFRA_PAK_OUT)
        self.assertNotEqual(build.INFRA_PAK_OUT, build.PAK_OUT)


if __name__ == "__main__":
    unittest.main()
