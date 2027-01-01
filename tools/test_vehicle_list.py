"""サイトの「乗り物の一覧」（site/vehicles.md）の表が、車両の表と訳から作り直した物と同じことの検査（#1366）。
落ちたら `python -X utf8 tools/vehicle_list.py` を流して、頁の変化を確かめてコミットする（docs/layout.md の「乗り物の一覧の頁」）。
    python -X utf8 -m unittest discover -s tools -p "test_*.py"
"""
import copy
import glob
import os
import re
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import vehicle_list as L  # noqa: E402


class VehicleListTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = L.load_source()
        cls.page = L.read_page()

    def changed(self, edit):
        """元を edit で変えた写しと、今の頁の違い。"""
        source = copy.deepcopy(self.source)
        edit(source)
        return "\n".join(L.differences(self.page, source.blocks()))

    def test_page_matches_the_tables(self):
        self.assertEqual(L.differences(self.page, self.source.blocks()), [], f"頁と元が違う。{L.COMMAND} で書き直す")

    def test_food_table_in_play_page(self):
        """はじめての遊び方の「食品を運ぶ」の車両の表は、道路・線路・運河の穀物と加工食品の車両の全部で、年が表と同じ（#1724）。"""
        with open(os.path.join(L.ROOT, "site", "play.md"), encoding="utf-8") as f:
            body = f.read().split("<!-- 食品の車両の表 -->")[1].split("<!-- 食品の車両の表の終わり -->")[0]
        have = []
        for line in body.splitlines():
            if line.startswith(("| 穀物 |", "| 加工食品 |")):
                goods, name, way, intro, retire = [c.strip() for c in line.strip("|").split("|")]
                have.append((goods, name.split("（")[0], way, intro, retire))
        ways = {"road": "道路", "track": "線路", "water": "運河"}
        s = self.source
        want = []
        for goods in ("穀物", "加工食品"):
            freights = {g for g in s.goods if g != "None" and s.ja(g) == goods}
            catg = {s.goods[g]["catg"] for g in freights}
            want += [(goods, s.ja(v["name"]), ways[v["waytype"]], L.when(v, "intro"), L.when(v, "retire"))
                     for v in s.vehicles.values()
                     if v["waytype"] in ways and int(v.get("payload", 0)) and s.goods[v["freight"]]["catg"] in catg]
        self.assertEqual(sorted(have), sorted(want))

    def test_every_vehicle_is_listed_once(self):
        """道具の読み方に頼らず、表と dat の文字から数えた車両が、1 行ずつ載っている。"""
        found = []
        for ext, head, name in (("yaml", r"^\s*(?:- )?obj:\s*vehicle\b", r"^\s*(?:- )?name:\s*(\S+)"), ("dat", r"^obj=vehicle\b", r"^name=(\S+)")):
            for base in ("objects", "infra"):
                for path in glob.glob(os.path.join(L.ROOT, base, "**", f"*.{ext}"), recursive=True):
                    with open(path, encoding="utf-8") as f:
                        text = f.read()
                    if re.search(head, text, re.M):
                        self.assertEqual(len(re.findall(head, text, re.M)), len(re.findall(name, text, re.M)), path)
                        found += re.findall(name, text, re.M)
        self.assertTrue(found)
        rows = [ln.split(" | ")[0][2:] for ln in self.page.splitlines() if ln.startswith("| ")]
        rows = [r for r in rows if r not in (L.HEADER[0], "---")]
        self.assertEqual(sorted(rows), sorted(self.source.names[n] for n in found))
        self.assertIn(f"全部で {len(found)} 種類", self.page)

    def test_changing_a_source_fails(self):
        for key, value in (("speed", "41"), ("payload", "70"), ("intro_year", "1948"), ("retire_year", "1964"), ("freight", "Post")):
            self.assertIn("元から作ると: | バス |", self.changed(lambda s: s.vehicles["pak256_bus"].update({key: value})), key)
        self.assertIn("| 大きいバス |", self.changed(lambda s: s.names.update(pak256_bus="大きいバス")))
        self.assertIn("| 新しい車庫 か ", self.changed(lambda s: s.names.update(pak256_road_depot="新しい車庫")))
        self.assertIn("| バス |", self.changed(lambda s: s.vehicles.pop("pak256_bus")))
        self.assertIn(f"全部で {len(self.source.vehicles) + 1} 種類",
                      self.changed(lambda s: s.vehicles.update(new=dict(s.vehicles["pak256_bus"]))))

    def test_editing_the_page_fails(self):
        self.assertTrue(L.differences(self.page.replace("旅客 69 人", "旅客 68 人"), self.source.blocks()))
        for broken in (self.page.replace(L.marker("道路"), ""), self.page.replace(L.END, "", 1)):
            with self.assertRaises(L.ListError):
                L.differences(broken, self.source.blocks())

    def test_needs(self):
        def needs(name):
            return self.source.needs(self.source.vehicles[name])
        self.assertEqual(needs("pak256_bus"), ["道路"])
        self.assertEqual(needs("pak256_airship_cargo"), ["ヘリポートの乗り場"])   # 空港の駅は貨物を扱わない
        self.assertEqual(needs("pak256_emu"), ["線路", "線路の架線"])
        self.assertIn("線路の架線", needs("pak256_emu_trailer"))       # 引く車両がどれも電気
        self.assertNotIn("線路の架線", needs("pak256_passenger_coach"))  # 電気でない機関車でも引ける
        self.assertEqual(needs("pak256_barge_oil"), ["水路", "後ろに 押し船"])
        self.assertEqual(needs("pak256_helicopter"), ["ヘリポートの乗り場"])
        self.assertEqual(needs("pak256_airliner"), ["滑走路と空港"])

    def test_unknown_sources_stop(self):
        def wrong(edit):
            with self.assertRaises(L.ListError):
                self.changed(edit)
        wrong(lambda s: s.vehicles["pak256_bus"].update(waytype="decoration"))
        wrong(lambda s: s.vehicles["pak256_bus"].update(engine_type="electric"))  # 道路の架線は無い
        wrong(lambda s: s.vehicles["pak256_bus"].update(power="0"))
        wrong(lambda s: s.goods["Post"].update(metric="liter"))
        wrong(lambda s: s.names.pop("pak256_bus"))
        wrong(lambda s: s.vehicles.pop("pak256_push_tug"))


if __name__ == "__main__":
    unittest.main()
