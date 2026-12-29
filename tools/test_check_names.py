"""check_names.py・pak_meta.py・released_objects.py の検査（ゲームも makeobj も gh も使わず、合成した pak と表で見る）。
python -X utf8 -m unittest discover -s tools -p "test_*.py" """
import contextlib
import io
import os
import struct
import sys
import tempfile
import unittest
import zipfile
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import check_names  # noqa: E402
import pak_meta  # noqa: E402
import released_objects  # noqa: E402
from test_pakimage import img, node, pak, text  # noqa: E402

FULL = img(0, 0, 1, 1, [0, 1, 5, 0])
EMPTY = img(0, 0, 0, 0, [])


def cursor(icon=True):
    return node("CURS", b"", text("c"), text("r"), node("IMG1", b"", FULL, FULL if icon else EMPTY))


def way(name, wtyp=2, styp=0, speed=100, icon=True):
    """版 8 の道の節。版と位置は本体の読み方の値を直に書く（道具の定数を借りると、定数の誤りに気づけない）。"""
    body = bytearray(40)
    struct.pack_into("<H", body, 0, 0x8008)
    struct.pack_into("<I", body, 18, speed)
    body[32], body[33] = wtyp, styp
    return node("WAY", bytes(body), text(name), text("r"), cursor(icon))


def bridge(name, wtyp=2, speed=100, icon=True):
    body = bytearray(33)
    struct.pack_into("<H", body, 0, 0x800B)
    struct.pack_into("<H", body, 2, speed)
    body[20] = wtyp
    return node("BRDG", bytes(body), text(name), text("r"), cursor(icon))


def crossing(name, wt1, wt2, speed1, speed2):
    return node("CRSS", struct.pack("<HBBHH", 0x8002, wt1, wt2, speed1, speed2) + bytes(13), text(name), text("r"))


def building(name, size=(1, 1), layouts=4, btype=37, extra=0, pictures=None):
    """pictures は向きごとの画素の色（絵の違いを作る）。省くと向きの番号ごとに違う絵。"""
    body = bytearray(47)
    struct.pack_into("<H", body, 0, 0x800C)
    body[2] = btype
    struct.pack_into("<IHH", body, 5, extra, *size)
    body[13] = layouts
    pictures = pictures or list(range(1, layouts + 1))
    tiles = [node("TILE", b"t", node("IMG1", b"", img(0, 0, 1, 1, [0, 1, color, 0])))
             for color in pictures for _ in range(size[0] * size[1])]
    return node("BUIL", bytes(body), text(name), text("r"), *tiles)


def objects(*nodes):
    return pak_meta.read_paks([("a.pak", pak(*nodes))])


BASE = (way("pak256_rail"), way("pak256_road", wtyp=1), bridge("pak256_rail_bridge"),
        building("pak256_house"), building("pak256_depot", btype=33, extra=2))


def table_of(*nodes, tag="v0.1.0"):
    table = released_objects.empty_table()
    released_objects.add_version(table, tag, objects(*nodes))
    return table


def replaced(name, new_node):
    """BASE の name の物を new_node に差し替える（None なら消す）。"""
    out = [n for n in BASE if pak_meta.pakimage.object_name(pak_meta.pakimage.parse_pak(pak(n)).children[0]) != name]
    return out + ([new_node] if new_node else [])


class CheckTest(unittest.TestCase):
    def setUp(self):
        self.table = table_of(*BASE)

    def shapes(self, name, new_node):
        return "\n".join(check_names.check_shapes(self.table, objects(*replaced(name, new_node))))

    def lost(self, name, new_node):
        return "\n".join(check_names.check_groups(self.table, objects(*replaced(name, new_node))))

    def test_same_passes_and_added_layouts_pass(self):
        new = objects(*BASE, building("pak256_more"))
        self.assertEqual(check_names.check_shapes(self.table, new), [])
        self.assertEqual(check_names.check_groups(self.table, new), [])
        self.assertEqual(self.shapes("pak256_house", building("pak256_house", layouts=8)), "")

    def test_removed_names(self):
        new = objects(*replaced("pak256_house", None))
        gone = ("building", "pak256_house")
        self.assertEqual(check_names.check_removed(self.table, new, {})[0], [gone])
        stop, passed, unused = check_names.check_removed(self.table, new, {gone: "理由", ("tree", "x"): "理由"})
        self.assertEqual((stop, passed, unused), ([], [gone], [("tree", "x")]))
        # 同じ名前でも種類が変われば、無くなった物として扱う
        new = objects(*replaced("pak256_house", bridge("pak256_house")))
        self.assertIn(gone, check_names.check_removed(self.table, new, {})[0])

    def test_size_type_and_direction_changes_stop(self):
        self.assertIn("size が [1, 1] から [2, 1]", self.shapes("pak256_house", building("pak256_house", size=(2, 1))))
        self.assertIn("向きの数が 4 から 2", self.shapes("pak256_house", building("pak256_house", layouts=2)))
        self.assertIn("extra が 2 から 1", self.shapes("pak256_depot", building("pak256_depot", btype=33, extra=1)))
        self.assertIn("waytype が 2 から 1", self.shapes("pak256_rail", way("pak256_rail", wtyp=1)))
        self.assertIn("system が 0 から 1", self.shapes("pak256_rail", way("pak256_rail", styp=1)))
        self.assertIn("waytype が 2 から 1", self.shapes("pak256_rail_bridge", bridge("pak256_rail_bridge", wtyp=1)))

    def test_swapped_layouts_stop_but_redraw_passes(self):
        swapped = self.shapes("pak256_house", building("pak256_house", pictures=[2, 1, 3, 4]))
        self.assertIn("向き 0 の絵が、v0.1.0 の向き 1 の絵", swapped)
        self.assertEqual(self.shapes("pak256_house", building("pak256_house", pictures=[11, 12, 13, 14])), "")

    def test_shape_of_every_released_version_is_compared(self):
        released_objects.add_version(self.table, "v0.2.0", objects(*replaced("pak256_house", None)))
        self.assertIn("size", self.shapes("pak256_house", building("pak256_house", size=(2, 2))))

    def test_last_way_and_bridge_stop(self):
        self.assertIn("way の waytype 1・system_type 0 が 1 つも無い", self.lost("pak256_road", None))
        self.assertIn("bridge の waytype 2", self.lost("pak256_rail_bridge", None))
        self.assertIn("道具の欄から消える", self.lost("pak256_road", way("pak256_road", wtyp=1, icon=False)))
        self.assertIn("道具の欄から消える",
                      self.lost("pak256_rail_bridge", bridge("pak256_rail_bridge", icon=False)))
        # 別の名前で残っていれば通る
        self.assertEqual(self.lost("pak256_road", way("pak256_road_2", wtyp=1)), "")

    def test_power_line_system_type_is_ignored(self):
        self.table = table_of(*BASE, way("pak256_cable", wtyp=128, styp=0, icon=False))
        new = objects(*BASE, way("pak256_cable", wtyp=128, styp=64, icon=False))
        self.assertEqual(check_names.check_shapes(self.table, new), [])

    def test_notices(self):
        ways = (way("pak256_rail", speed=100), way("pak256_road", wtyp=1, speed=80))
        crossings = (crossing("slow", 1, 2, 80, 100), crossing("fast", 1, 2, 200, 200))
        table = table_of(*ways, *crossings)
        self.assertEqual(check_names.notices(table, objects(*ways, *crossings)), [])
        told = "\n".join(check_names.notices(table, objects(way("pak256_rail", speed=150), ways[1], *crossings)))
        self.assertIn("pak256_rail の最高速度が 100 から 150", told)
        self.assertIn("pak256_road と pak256_rail の踏切が slow から fast", told)


class TableTest(unittest.TestCase):
    def test_version_tags(self):
        tags = ["v0.6.0", "v0.10.0", "v0.9.0", "vendor-ami-256-alpha.11"]
        self.assertEqual(released_objects.version_tags(tags), ["v0.6.0", "v0.9.0", "v0.10.0"])
        self.assertEqual(released_objects.version_tags(tags, "v0.10.0"), ["v0.6.0", "v0.9.0"])
        self.assertEqual(released_objects.version_tags(tags, "v0.10.0-test"), ["v0.6.0", "v0.9.0"])

    def test_save_and_load(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "t.json")
            table = table_of(*BASE)
            released_objects.save(table, path)
            self.assertEqual(released_objects.load(path), table)
        with self.assertRaises(ValueError):
            released_objects.add_version(table, "v0.0.9", objects(*BASE))
        with self.assertRaises(ValueError):
            released_objects.add_version(table, "v0.2.0", {})

    def test_read_zip_takes_only_pak_folder(self):
        with tempfile.TemporaryDirectory() as t:
            path = os.path.join(t, "a.zip")
            with zipfile.ZipFile(path, "w") as z:
                z.writestr("pak256/a.pak", pak(way("a")))
                z.writestr("pak256/config/b.pak", pak(way("b")))
                z.writestr("other/c.pak", pak(way("c")))
            self.assertEqual(set(pak_meta.read_zip(path)), {("way", "a")})

    def test_unknown_node_version_fails(self):
        body = bytearray(47)
        struct.pack_into("<H", body, 0, 0x800B)
        with self.assertRaises(pak_meta.pakimage.PakError):
            objects(node("BUIL", bytes(body), text("x")))

    def test_committed_table_and_allow_list_are_readable(self):
        table = released_objects.load()
        allow = check_names.read_allow()
        keys = set(check_names.old_keys(table))
        self.assertEqual(sorted(set(allow) - keys), [])


class MainTest(unittest.TestCase):
    def test_read_allow(self):
        bus = ("vehicle", "pak256_bus")
        with tempfile.TemporaryDirectory() as t:
            path = os.path.join(t, "a.txt")
            with open(path, "w", encoding="utf-8") as f:
                f.write("# 見出し\n\nvehicle pak256_bus # 作り直した（#1）\n")
            self.assertEqual(check_names.read_allow(path), {bus: "作り直した（#1）"})
            for bad in ("vehicle pak256_bus\n", "vehicle pak256_bus #  \n", "pak256_bus # 理由\n"):
                with open(path, "w", encoding="utf-8") as f:
                    f.write(bad)
                with self.assertRaises(ValueError):
                    check_names.read_allow(path)

    def run_main(self, new, allow=None, tags=("v0.1.0",)):
        out = io.StringIO()
        with mock.patch.object(check_names, "read_allow", return_value=allow or {}), \
                mock.patch.object(released_objects, "load", return_value=table_of(*BASE)), \
                mock.patch.object(released_objects, "release_tags", return_value=list(tags)), \
                mock.patch.object(released_objects, "release_objects", return_value=objects(*BASE, way("new_one"))), \
                mock.patch.object(pak_meta, "read_dir", return_value=new), \
                contextlib.redirect_stdout(out):
            check_names.main([])
        return out.getvalue()

    def test_main(self):
        self.assertIn("変わっていない", self.run_main(objects(*BASE)))
        with self.assertRaises(SystemExit) as cm:
            self.run_main(objects(*replaced("pak256_house", None)))
        self.assertIn("building pak256_house", cm.exception.code)
        self.run_main(objects(*replaced("pak256_house", None)), allow={("building", "pak256_house"): "理由"})
        # 最後の 1 つは、一覧に書いても止める
        with self.assertRaises(SystemExit) as cm:
            self.run_main(objects(*replaced("pak256_road", None)), allow={("way", "pak256_road"): "理由"})
        self.assertIn("道か橋の種類が無くなる", cm.exception.code)

    def test_main_takes_releases_missing_from_table(self):
        with self.assertRaises(SystemExit) as cm:
            self.run_main(objects(*BASE), tags=("v0.1.0", "v0.2.0"))
        self.assertIn("way new_one", cm.exception.code)

    def test_main_fails_when_releases_unreadable(self):
        with mock.patch.object(released_objects, "gh", side_effect=ValueError("gh release list が失敗")), \
                self.assertRaises(SystemExit) as cm:
            check_names.main([])
        self.assertIn("失敗", cm.exception.code)


if __name__ == "__main__":
    unittest.main()
