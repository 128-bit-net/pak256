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

SIMUCONF = b"city_road[0] = pak256_road_city,0,2999\nintercity_road[0] = pak256_road_inter,1930,2999\n"


def way(name, wtyp, styp=0, icon=True, version=0x8008):
    """版 8 の道の節。版と位置は本体の読み方の値を直に書く（道具の定数を借りると、定数の誤りに気づけない）。"""
    body = bytearray(40)
    struct.pack_into("<H", body, 0, version)
    body[32] = wtyp
    body[33] = styp
    second = img(0, 0, 1, 1, [0, 1, 5, 0]) if icon else img(0, 0, 0, 0, [])
    cursor = node("CURS", b"", text("c"), text("r"), node("IMG1", b"", img(0, 0, 1, 1, [0, 1, 5, 0]), second))
    return node("WAY", bytes(body), text(name), text("r"), node("X"), node("X"), node("X"), cursor)


ROADS = (way("pak256_road_city", 1), way("pak256_road_inter", 1))
RAIL = way("pak256_rail", 2)


class CheckZipTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = tmp.name
        self.build = os.path.join(self.root, "build")
        self.put("build/pak/road.pak", pak(*ROADS))
        self.put("build/pak/rail.pak", pak(RAIL))
        self.put("config/simuconf.tab", SIMUCONF)
        self.put("config/.gitkeep", b"")
        self.put("text/ja.tab", b"ja")
        self.put("sound/a.wav", b"wav")
        self.put("tool/t/tool.nut", b"nut")
        self.put("compat.tab", b"old\nnew\n")
        self.put("demo/demo.sve", b"sve")
        self.put("LICENSE.md", b"CC BY 4.0")
        self.put("CREDITS.md", b"credits")
        self.put("LICENSES/MIT.txt", b"mit")

    def put(self, rel, data):
        path = os.path.join(self.root, rel)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "wb") as f:
            f.write(data)

    def problems(self, drop=(), change=(), add=(), drop_readme=(), zip_name="pak256-v9.9.9.zip"):
        """package.py が集める物から zip を作り、drop を抜き、change を差し替え、add を足して調べる。"""
        entries = {}
        for arc, path in package.collect(self.root, self.build):
            with open(path, "rb") as f:
                entries[arc] = f.read()
        for name in drop:
            del entries[name]
        entries["pak256/readme.txt"] = package.readme("v9.9.9")
        for name in drop_readme:
            del entries[name]
        entries.update(change)
        entries.update(add)
        out = os.path.join(self.root, zip_name)
        with zipfile.ZipFile(out, "w") as z:
            for name, data in entries.items():
                z.writestr(name, data)
        return "\n".join(check_zip.check(out, self.root))

    def test_package_output_passes(self):
        self.assertEqual(self.problems(), "")

    def test_missing_files(self):
        for name in ("pak256/LICENSES/MIT.txt", "pak256/demo.sve", "pak256/sound/a.wav"):
            self.assertIn(f"zip に無い: {name}", self.problems(drop=[name]), name)

    def test_extra_changed_and_outside(self):
        self.assertIn("zip に余分にある: pak256/x.txt", self.problems(add={"pak256/x.txt": b""}))
        self.assertIn("pak256/ の外にある: other/x.txt", self.problems(add={"other/x.txt": b""}))
        self.assertIn("中身が元のファイルと違う: pak256/CREDITS.md",
                      self.problems(change={"pak256/CREDITS.md": b"x"}))

    def test_readme(self):
        name = "pak256/readme.txt"
        self.assertIn(f"zip に無い: {name}", self.problems(drop_readme=[name]))
        data = package.readme("v9.9.9")
        self.assertTrue(data.startswith(b"\xef\xbb\xbf"))
        self.assertIn("版の番号: v9.9.9\r\n".encode("utf-8"), data)
        self.assertNotIn(b"\n", data.replace(b"\r\n", b""))
        for bad in (package.readme("v9.9.8"), data.replace(b"\r\n", b"\n"), data[3:]):
            self.assertIn(f"{name} が元", self.problems(change={name: bad}))
        self.assertIn("pak256-<版>.zip でない", self.problems(zip_name="a.zip"))

    def test_missing_ways(self):
        out = self.problems(drop=["pak256/road.pak"])
        self.assertIn("zip に無い: pak256/road.pak", out)
        self.assertIn("道路の道が pak に無い", out)
        self.assertNotIn("線路の道", out)
        self.assertIn("道路 pak256_road_city が pak に無い", out)
        self.assertIn("線路の道が pak に無い", self.problems(drop=["pak256/rail.pak"]))

    def test_way_that_the_game_does_not_pick(self):
        for bad in (way("t", 2, icon=False), way("t", 2, styp=1), way("t", 7), way("t", 2, styp=5)):
            self.assertIn("線路の道が pak に無い", self.problems(change={"pak256/rail.pak": pak(bad)}))
        for kw in ({"icon": False}, {"styp": 1}):
            roads = pak(way("pak256_road_city", 1, **kw), way("pak256_road_inter", 1, **kw))
            self.assertIn("道路の道が pak に無い", self.problems(change={"pak256/road.pak": roads}))

    def test_road_name(self):
        out = self.problems(change={"pak256/config/simuconf.tab": SIMUCONF.replace(b"pak256_road_inter", b"pak256_road_gone")})
        self.assertIn("intercity_road の道路 pak256_road_gone が pak に無い", out)
        # 同じ名前でも道路でない道は数えない
        out = self.problems(change={"pak256/config/simuconf.tab": SIMUCONF.replace(b"pak256_road_city", b"pak256_rail")})
        self.assertIn("city_road の道路 pak256_rail が pak に無い", out)
        out = self.problems(change={"pak256/config/simuconf.tab": b""})
        self.assertIn("city_road[0] の道路名が無い", out)
        self.assertIn("intercity_road[0] の道路名が無い", out)

    def test_unknown_way_version_stops(self):
        bad = pak(way("t", 2, version=0x8009))
        with self.assertRaises(check_zip.pakimage.PakError):
            self.problems(change={"pak256/rail.pak": bad})

    def test_default_zip_needs_exactly_one(self):
        with self.assertRaises(ValueError):
            check_zip.default_zip(self.root)
        self.put("dist/pak256-a.zip", b"")
        self.assertEqual(os.path.basename(check_zip.default_zip(self.root)), "pak256-a.zip")


if __name__ == "__main__":
    unittest.main()
