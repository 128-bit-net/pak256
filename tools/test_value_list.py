"""サイトの「値の早見表」（site/spec/values*.md）の表が、元の表から作り直した物と同じことの検査（#1559）。
落ちたら `python -X utf8 tools/value_list.py` を流して、頁の変化を確かめてコミットする（docs/layout.md の「値の早見表の頁」）。
    python -X utf8 -m unittest discover -s tools -p "test_*.py"
"""
import copy
import glob
import os
import re
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import value_list as V  # noqa: E402
import vehicle_list as L  # noqa: E402


def raw_objects():
    """道具の読み方に頼らず、表と dat の文字から拾った物の (obj, type, system_type) の並び。"""
    out = []
    for ext, split in (("yaml", r"^(?=- |obj:)"), ("dat", r"^-")):
        for base in ("objects", "infra"):
            for path in glob.glob(os.path.join(L.ROOT, base, "**", f"*.{ext}"), recursive=True):
                with open(path, encoding="utf-8") as f:
                    for part in re.split(split, f.read(), flags=re.M):
                        def get(key):
                            m = re.search(rf"^[\s-]*{key}\s*[:=]\s*([\w-]+)", part, re.M | re.I)
                            return m.group(1) if m else None
                        if get("obj"):
                            out.append((get("obj").lower(), get("type"), get("system_type")))
    return out


class ValueListTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.values = V.load()
        cls.pages = {name: V.read_page(name) for name in V.PAGES}

    def changed(self, edit):
        """元を edit で変えた写しと、今の頁の違い。"""
        values = copy.deepcopy(self.values)
        edit(values)
        return "\n".join(line for name, blocks in values.blocks().items() for line in L.differences(self.pages[name], blocks))

    def rows(self, name):
        lines = [ln for ln in self.pages[name].splitlines() if ln.startswith("| ")]
        return [ln for ln in lines if not ln.startswith(("| 名前 ", "| --- ", "| dat の値 ")) and "画面の金額" not in ln]

    def tables(self, name):
        """印の中の行だけ。"""
        out = []
        for block in re.findall(r"<!-- 表: .*?-->(.*?)<!-- 表の終わり -->", self.pages[name], re.S):
            out += [ln for ln in block.splitlines() if ln.startswith("| ") and not ln.startswith(("| 名前 ", "| --- "))]
        return out

    def test_pages_match_the_tables(self):
        for name, blocks in self.values.blocks().items():
            self.assertEqual(L.differences(self.pages[name], blocks), [], f"頁と元が違う。{V.COMMAND} で書き直す")

    def test_every_object_is_listed_once(self):
        raw = raw_objects()

        def count(pred):
            return sum(1 for o in raw if pred(o))
        self.assertEqual(len(self.tables("values.md")), count(lambda o: o[0] == "vehicle"))
        self.assertEqual(len(self.tables("values-ways.md")),
                         count(lambda o: o[0] in ("way", "bridge", "tunnel", "way-object") and o[2] != V.RIVER_STYPE))
        buildings = count(lambda o: o[0] == "building" and o[1] in V.BUILDING_KINDS)
        signs = count(lambda o: o[0] == "roadsign")
        self.assertTrue(buildings and signs)
        self.assertEqual(len(self.tables("values-buildings.md")), buildings + signs)

    def test_changing_a_source_fails(self):
        def edit(kind, name, **new):
            def apply(values):
                found = [o for o in values.objs if o["obj"] == kind and o["name"] == name]
                self.assertEqual(len(found), 1, name)
                found[0].update(new)
            return apply
        self.assertIn("| 街の道路 | 地上 | 8001 |", self.changed(edit("way", "pak256_road_city", cost="8001")))
        self.assertIn("| 道路橋 |", self.changed(edit("bridge", "pak256_road_bridge", maintenance="1")))
        self.assertIn("元から作ると:", self.changed(edit("way-object", "pak256_rail_catenary", cost="1")))
        self.assertIn("元から作ると:", self.changed(edit("roadsign", "pak256_rail_signal", cost="1")))
        self.assertIn("元から作ると:", self.changed(edit("building", "pak256_bus_stop", level="3")))
        self.assertIn("元から作ると:", self.changed(edit("building", "pak256_quay", level="7")))
        self.assertIn("元から作ると:", self.changed(edit("building", "pak256_rail_depot", cost="1")))
        self.assertIn("元から作ると: | 乗合馬車 |", self.changed(
            lambda v: v.source.vehicles["pak256_horse_omnibus"].update(cost="1")))
        for key in ("cost_multiply_roadstop", "cost_multiply_station", "cost_multiply_dock", "cost_multiply_post",
                    "cost_multiply_airterminal", "cost_depot_air", "maintenance_building"):
            self.assertIn("元から作ると:", self.changed(lambda v: v.config.update({key: str(int(v.config[key]) + 1)})), key)

    def test_month_length_matches_the_page(self):
        """頁の「維持費は 50 で割る」は、bits_per_month が 19 のときの値（100 ÷ 2^(19-18)）。"""
        self.assertEqual(self.values.config["bits_per_month"], "19", "site/spec/values.md の画面の金額の表を直す")
        self.assertIn("| 50 で割る |", self.pages["values.md"])

    def test_level_of_a_flat_dock_is_one_less(self):
        self.assertEqual(self.values.stored_level({"type": "dock", "level": "6"}), 5)
        self.assertEqual(self.values.stored_level({"type": "habour", "level": "5"}), 5)

    def test_section_links(self):
        for name, page in self.pages.items():
            anchors = set(re.findall(r"\{#([\w-]+)\}", page))
            linked = set(re.findall(r"\]\(#([\w-]+)\)", page))
            self.assertLessEqual(linked, anchors, name)
            self.assertLessEqual({a for a in anchors if a != "reading"}, linked, name)

    def test_unknown_sources_stop(self):
        def wrong(edit):
            with self.assertRaises(L.ListError):
                self.changed(edit)
        wrong(lambda v: v.objs.append({"obj": "building", "name": "x", "type": "shed"}))
        wrong(lambda v: v.objs.append({"obj": "way", "name": "x", "waytype": "decoration"}))
        wrong(lambda v: v.config.pop("cost_multiply_post"))


if __name__ == "__main__":
    unittest.main()
