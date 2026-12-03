"""check_zip.py の検査（makeobj は使わず、合成した pak と zip で見る）。python -X utf8 -m unittest discover -s tools -p "test_*.py" """
import os
import struct
import sys
import tempfile
import unittest
import zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import check_zip  # noqa: E402
import package  # noqa: E402
from test_pakimage import img, node, pak, text  # noqa: E402

SIMUCONF = b"city_road[0] = ami_road_local,0,2999\nintercity_road[0] = ami_road_general,1930,2999\n"


def way(name, wtyp, styp=0, icon=True, version=0x8008):
    """版 8 の道の節。版と位置は本体の読み方の値を直に書く（道具の定数を借りると、定数の誤りに気づけない）。"""
    body = bytearray(40)
    struct.pack_into("<H", body, 0, version)
    body[32] = wtyp
    body[33] = styp
    second = img(0, 0, 1, 1, [0, 1, 5, 0]) if icon else img(0, 0, 0, 0, [])
    cursor = node("CURS", b"", text("c"), text("r"), node("IMG1", b"", img(0, 0, 1, 1, [0, 1, 5, 0]), second))
    return node("WAY", bytes(body), text(name), text("r"), node("X"), node("X"), node("X"), cursor)


ROADS = (way("ami_road_local", 1), way("ami_road_general", 1))
RAIL = way("ami_rail_ballast", 2)


class CheckZipTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = tmp.name
        self.build = os.path.join(self.root, "build")
        self.put("build/pak/ami_road.pak", pak(*ROADS))
        self.put("build/pak/ami_rail.pak", pak(RAIL))
        self.put("build/ami_license.txt", b"AMI license")
        self.put("config/simuconf.tab", SIMUCONF)
        self.put("config/.gitkeep", b"")
        self.put("text/ja.tab", b"ja")
        self.put("vendor/ami/text/ami_ja.tab", b"ami")
        self.put("sound/a.wav", b"wav")
        self.put("demo/demo.sve", b"sve")
        self.put("LICENSE.md", b"CC BY 4.0")
        self.put("CREDITS.md", b"AMI")
        self.put("LICENSES/MIT.txt", b"mit")

    def put(self, rel, data):
        path = os.path.join(self.root, rel)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "wb") as f:
            f.write(data)

    def problems(self, drop=(), change=(), add=()):
        """package.py が集める物から zip を作り、drop を抜き、change を差し替え、add を足して調べる。"""
        entries = {}
        for arc, path in package.collect(self.root, self.build):
            with open(path, "rb") as f:
                entries[arc] = f.read()
        for name in drop:
            del entries[name]
        entries.update(change)
        entries.update(add)
        out = os.path.join(self.root, "a.zip")
        with zipfile.ZipFile(out, "w") as z:
            for name, data in entries.items():
                z.writestr(name, data)
        return "\n".join(check_zip.check(out, self.root))

    def test_package_output_passes(self):
        self.assertEqual(self.problems(), "")

    def test_missing_files(self):
        for name in ("pak256/LICENSES/MIT.txt", "pak256/demo.sve", "pak256/sound/a.wav",
                     "pak256/ami_license.txt", "pak256/text/ami_ja.tab"):
            self.assertIn(f"zip に無い: {name}", self.problems(drop=[name]), name)

    def test_extra_changed_and_outside(self):
        self.assertIn("zip に余分にある: pak256/x.txt", self.problems(add={"pak256/x.txt": b""}))
        self.assertIn("pak256/ の外にある: other/x.txt", self.problems(add={"other/x.txt": b""}))
        self.assertIn("中身が元のファイルと違う: pak256/CREDITS.md",
                      self.problems(change={"pak256/CREDITS.md": b"x"}))

    def test_missing_ways(self):
        out = self.problems(drop=["pak256/ami_road.pak"])
        self.assertIn("zip に無い: pak256/ami_road.pak", out)
        self.assertIn("道路の道が pak に無い", out)
        self.assertNotIn("線路の道", out)
        self.assertIn("道路 ami_road_local が pak に無い", out)
        self.assertIn("線路の道が pak に無い", self.problems(drop=["pak256/ami_rail.pak"]))

    def test_way_that_the_game_does_not_pick(self):
        for bad in (way("t", 2, icon=False), way("t", 2, styp=1), way("t", 7), way("t", 2, styp=5)):
            self.assertIn("線路の道が pak に無い", self.problems(change={"pak256/ami_rail.pak": pak(bad)}))
        for kw in ({"icon": False}, {"styp": 1}):
            roads = pak(way("ami_road_local", 1, **kw), way("ami_road_general", 1, **kw))
            self.assertIn("道路の道が pak に無い", self.problems(change={"pak256/ami_road.pak": roads}))

    def test_road_name(self):
        out = self.problems(change={"pak256/config/simuconf.tab": SIMUCONF.replace(b"_general", b"_gone")})
        self.assertIn("intercity_road の道路 ami_road_gone が pak に無い", out)
        # 同じ名前でも道路でない道は数えない
        out = self.problems(change={"pak256/config/simuconf.tab": SIMUCONF.replace(b"ami_road_local", b"ami_rail_ballast")})
        self.assertIn("city_road の道路 ami_rail_ballast が pak に無い", out)
        out = self.problems(change={"pak256/config/simuconf.tab": b""})
        self.assertIn("city_road[0] の道路名が無い", out)
        self.assertIn("intercity_road[0] の道路名が無い", out)

    def test_unknown_way_version_stops(self):
        bad = pak(way("t", 2, version=0x8009))
        with self.assertRaises(check_zip.pakimage.PakError):
            self.problems(change={"pak256/ami_rail.pak": bad})

    def test_default_zip_needs_exactly_one(self):
        with self.assertRaises(ValueError):
            check_zip.default_zip(self.root)
        self.put("dist/pak256-a.zip", b"")
        self.assertEqual(os.path.basename(check_zip.default_zip(self.root)), "pak256-a.zip")


if __name__ == "__main__":
    unittest.main()
