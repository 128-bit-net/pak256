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
        self.assertIn("v0.1.0 の向き 0 の絵が、向き 1 の絵", swapped)
        self.assertEqual(self.shapes("pak256_house", building("pak256_house", pictures=[11, 12, 13, 14])), "")

    def test_only_the_decided_swap_passes(self):
        """#1550 で決めた向き i と i^8 の入れ替えだけを、入れ替える前の版との比べで通す。"""
        old = list(range(1, 17))
        swapped = old[8:] + old[:8]
        other = [old[1], old[0]] + old[2:]
        name, key = "pak256_train_station", "building pak256_train_station"
        table = table_of(building(name, layouts=16, pictures=old))
        self.assertEqual(check_names.check_shapes(table, objects(building(name, layouts=16, pictures=swapped))), [])
        self.assertTrue(check_names.check_shapes(table, objects(building(name, layouts=16, pictures=other))))
        # 一覧に無い名前は止める
        table = table_of(building("h", layouts=16, pictures=old))
        self.assertTrue(check_names.check_shapes(table, objects(building("h", layouts=16, pictures=swapped))))
        # 入れ替えた後の版が表に入ったら、戻すと止める
        table = table_of(building(name, layouts=16, pictures=swapped))
        table["objects"][key]["last"] = "v0.25.0"
        self.assertTrue(check_names.check_shapes(table, objects(building(name, layouts=16, pictures=old))))

    def test_drawing_shared_layouts_apart_passes(self):
        table = table_of(building("h", pictures=[1, 2, 1, 2]))
        self.assertEqual(check_names.check_shapes(table, objects(building("h", pictures=[1, 2, 3, 4]))), [])
        self.assertTrue(check_names.check_shapes(table, objects(building("h", pictures=[2, 1, 2, 1]))))

    def test_shape_of_every_released_version_is_compared(self):
        released_objects.add_version(self.table, "v0.2.0",
                                     objects(*replaced("pak256_house", building("pak256_house", size=(2, 2)))))
        # 最新の版の形に合っていても、前の版の形と違えば止める
        self.assertIn("size が [1, 1] から [2, 2]", self.shapes("pak256_house", building("pak256_house", size=(2, 2))))

    def test_inserted_layout_and_becoming_depot_stop(self):
        inserted = self.shapes("pak256_house", building("pak256_house", layouts=8, pictures=[1, 9, 2, 3, 4, 5, 6, 7]))
        self.assertIn("向き 1 の絵が、向き 2 の絵", inserted)
        self.assertIn("建物の種類が", self.shapes("pak256_house", building("pak256_house", btype=33, extra=2)))

    def test_other_kinds_shape(self):
        def body(version, size, at, value):
            b = bytearray(size)
            struct.pack_into("<H", b, 0, 0x8000 | version)
            b[at] = value
            return bytes(b)

        # (節, 版, 長さ, waytype の位置)。位置は本体の reader の値を直に書く
        for kind, version, size, at in (("TUNL", 6, 32, 22), ("SIGN", 6, 28, 23), ("WYOB", 2, 28, 26),
                                        ("VHCL", 13, 57, 50)):
            make = lambda wt: node(kind, body(version, size, at, wt), text("x"), text("r"))  # noqa: E731
            table = table_of(make(2))
            self.assertIn("waytype が 2 から 1", "".join(check_names.check_shapes(table, objects(make(1)))), kind)
        factory = lambda size: node("FACT", b"f", building("pak256_mill", size=size))  # noqa: E731
        table = table_of(factory((1, 1)))
        self.assertIn("size", "".join(check_names.check_shapes(table, objects(factory((2, 1))))))
        for btype in (11, 33, 34, 35, 36):
            make = lambda extra: building("b", btype=btype, extra=extra)  # noqa: E731
            self.assertIn("extra", "".join(check_names.check_shapes(table_of(make(1)), objects(make(2)))), btype)

    def test_last_crossing_tunnel_and_system_type_stop(self):
        tunnel = bytearray(32)
        struct.pack_into("<H", tunnel, 0, 0x8006)
        tunnel[22] = 2
        table = table_of(way("flat"), way("elev", styp=1), crossing("x", 1, 2, 80, 80),
                         node("TUNL", bytes(tunnel), text("t"), text("r")))
        lost = "\n".join(check_names.check_groups(table, objects(way("flat"))))
        self.assertIn("way の waytype 2・system_type 1 が 1 つも無い", lost)
        self.assertIn("waytype 1 と 2 の踏切", lost)
        self.assertIn("tunnel の waytype 2", lost)
        # トンネルはアイコンが無くなっても、残っていれば止めない（道と橋だけが道具の欄を見る）
        table = table_of(node("TUNL", bytes(tunnel), text("t"), text("r"), cursor()))
        hidden = node("TUNL", bytes(tunnel), text("t"), text("r"), cursor(False))
        self.assertEqual(check_names.check_groups(table, objects(hidden)), [])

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
        crossings = (crossing("a_slow", 1, 2, 80, 100), crossing("z_fast", 1, 2, 200, 200))
        table = table_of(*ways, *crossings)
        self.assertEqual(check_names.notices(table, objects(*ways, *crossings)), [])
        told = "\n".join(check_names.notices(table, objects(way("pak256_rail", speed=150), ways[1], *crossings)))
        self.assertIn("pak256_rail の最高速度が 100 から 150", told)
        self.assertIn("pak256_road と pak256_rail の踏切が a_slow から z_fast", told)

    def test_notice_text_for_bridge(self):
        table = table_of(bridge("b", speed=100))
        self.assertIn("置いてある橋・トンネルの上にも", check_names.notices(table, objects(bridge("b", speed=80)))[0])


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
            released_objects.add_version(table, "v0.1.0", objects(*BASE))
        with self.assertRaises(ValueError):
            released_objects.add_version(table, "v0.2.0", {})

    def test_older_and_prerelease_versions_can_be_added_later(self):
        table = table_of(building("b", size=(2, 2)), tag="v0.2.0")
        released_objects.add_version(table, "v0.1.1", objects(building("b")))
        released_objects.add_version(table, "v0.2.0-beta", objects(building("b", size=(2, 2))))
        self.assertEqual(table["versions"], ["v0.1.1", "v0.2.0-beta", "v0.2.0"])
        entry = table["objects"]["building b"]
        self.assertEqual((entry["first"], entry["last"]), ("v0.1.1", "v0.2.0"))
        self.assertEqual([s["size"] for s in entry["shapes"]], [[1, 1], [2, 2]])

    def test_release_tags_keep_prereleases(self):
        with mock.patch.object(released_objects, "gh", return_value='[{"tagName": "v0.2.0"}]') as gh:
            self.assertEqual(released_objects.release_tags("o/r"), ["v0.2.0"])
        self.assertIn("--exclude-drafts", gh.call_args[0][0])
        self.assertNotIn("--exclude-pre-releases", gh.call_args[0][0])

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
        released_objects.load()
        check_names.read_allow()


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
        self.assertIn("種類が無くなる", cm.exception.code)

    def test_main_stops_on_shape_change_and_prints_notices(self):
        with self.assertRaises(SystemExit) as cm:
            self.run_main(objects(*replaced("pak256_house", building("pak256_house", size=(2, 1)))))
        self.assertIn("置いてある物が壊れる", cm.exception.code)
        self.assertIn("知らせ:", self.run_main(objects(*replaced("pak256_rail", way("pak256_rail", speed=150)))))

    def test_main_on_tag_asks_for_older_releases(self):
        with mock.patch.dict(os.environ, {"GITHUB_REF_TYPE": "tag", "GITHUB_REF_NAME": "v0.3.0"}), \
                mock.patch.object(check_names, "released_table", return_value=table_of(*BASE)) as table, \
                mock.patch.object(pak_meta, "read_dir", return_value=objects(*BASE)), \
                contextlib.redirect_stdout(io.StringIO()):
            check_names.main([])
        self.assertEqual(table.call_args[0][1], "v0.3.0")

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
