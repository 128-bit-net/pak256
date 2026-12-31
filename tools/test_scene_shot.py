"""tools/scene_shot.py の試験（ゲームを起動しない）。MIT License。"""
import glob
import os
import tempfile
import unittest
from unittest import mock

import datgen
import scene_shot as ss

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)


class FakeGame:
    """sq に渡った文に bad があれば、失敗の答えを返す。"""

    def __init__(self, bad=()):
        self.bad, self.codes = bad, []

    def sq(self, code, player_nr=0):
        self.codes.append(code)
        return "ERR 置けていない" if any(b in code for b in self.bad) else "ok"


def scene(name, *ops, **kw):
    return {"name": name, "at": (10, 10), "ops": list(ops), **kw}


class PlaceTest(unittest.TestCase):
    def test_collects_every_failure_and_keeps_going(self):
        scenes = [scene("a", ("station", 1, 1, "stop_x", 3), ("tree", 2, 2, "tree_y")),
                  scene("b", ("factory", 3, 3, "works_z"), ("depot", 4, 4, "depot_w"))]
        g = FakeGame(bad=("stop_x", "works_z"))
        failures = ss.place(g, scenes)
        self.assertEqual(failures, ["a: stop_x (1,1): 置けていない", "b: works_z (3,3): 置けていない"])
        self.assertTrue(any("depot_w" in c for c in g.codes), "失敗の後の物も置く")

    def test_station_row_stops_at_first_failure_of_the_row(self):
        g = FakeGame(bad=("coord3d(2,1,0)",))
        self.assertEqual(len(ss.place(g, [scene("a", ("station", 1, 1, "s", 3))])), 1)
        self.assertEqual(len(g.codes), 2)

    def test_game_stop_names_the_object(self):
        g = mock.Mock()
        g.sq.side_effect = RuntimeError("answer timeout")
        with self.assertRaisesRegex(ss.PlaceError, r"a: tree_y \(2,2\) で止まった"):
            ss.place(g, [scene("a", ("tree", 2, 2, "tree_y"))])

    def test_snow_offset_and_height(self):
        code = ss.squirrel(("way", 1, 2, 3, 2, "w"), 512, 8)[0]
        self.assertIn("coord3d(513,2,8), coord3d(515,2,8)", code)
        self.assertIn("coord3d(513,2,9)", ss.squirrel(("station", 1, 2, "s", 1, 1), 512, 8)[0])

    def test_every_kind_builds_code(self):
        for kind, (low, _, _) in ss.OPS.items():
            args = [1, 2, 3, 4, "n"][-low:] if kind in ("way", "city_road", "wire") else [1, 2, "n"][:low]
            self.assertTrue(ss.squirrel((kind, *args)), kind)


class TableTest(unittest.TestCase):
    def load(self, body, only=()):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "t.py")
            with open(path, "w", encoding="utf-8") as f:
                f.write(body)
            return ss.load_table(path, only)

    def test_rejects_bad_tables(self):
        for body in ("SCENES = []", "SCENES = [{'name': 'a b', 'at': (1, 1), 'ops': []}]",
                     "SCENES = [{'name': 'a', 'at': (1, 1), 'ops': [('nothing', 1)]}]",
                     "SCENES = [{'name': 'a', 'at': (1, 1), 'ops': [('tree', 1, 2)]}]",
                     "SCENES = [{'name': 'a', 'ops': []}]",
                     "SCENES = [{'name': 'a', 'at': (1, 1), 'ops': []}, {'name': 'A', 'at': (1, 1), 'ops': []}]"):
            with self.assertRaises(ValueError, msg=body):
                self.load(body)

    def test_only(self):
        body = "SCENES = [{'name': 'a', 'at': (1, 1), 'ops': []}, {'name': 'b', 'at': (1, 1), 'ops': []}]"
        self.assertEqual([s["name"] for s in self.load(body, ["b"])], ["b"])
        with self.assertRaisesRegex(ValueError, "zz"):
            self.load(body, ["zz"])

    def test_only_brings_needed_scenes(self):
        self.assertEqual([s["name"] for s in ss.load_table(ss.DEFAULT_TABLE, ["town_station"])], ["town_center", "town_station"])
        self.assertIn("house_house_small", [s["name"] for s in ss.load_table(ss.DEFAULT_TABLE, ["house_shop"])])
        for s in ss.load_table(ss.DEFAULT_TABLE):
            self.assertTrue(s["ops"] or s.get("needs"), s["name"])

    def test_default_table_names_exist_in_dats(self):
        """表の物の名前が、dat の元（objects/・infra/ の .yaml と .dat）にある（物の改名で表が古くなったら落ちる）。

        build/ の dat は見ない（CI の検査の段は組まないので、無い）。
        """
        names = set()
        for folder in ("objects", "infra"):
            for path in glob.glob(os.path.join(ROOT, folder, "**", "*.*"), recursive=True):
                if path.endswith(".yaml"):
                    text = datgen.yaml_to_dat(path)
                elif path.endswith(".dat"):
                    with open(path, encoding="utf-8", errors="replace") as f:
                        text = f.read()
                else:
                    continue
                names.update(ln.split("=", 1)[1].strip() for ln in text.splitlines() if ln.lower().startswith("name="))
        used = {op[5] if op[0] in ("way", "city_road", "wire") else op[3]
                for s in ss.load_table(ss.DEFAULT_TABLE) for op in s["ops"] if op[0] != "city"}
        self.assertGreater(len(used), 50)
        self.assertEqual(sorted(used - names), [])


class SheetTest(unittest.TestCase):
    def test_groups_and_status_bar_is_cut(self):
        from PIL import Image
        with tempfile.TemporaryDirectory() as d:
            shot = os.path.join(d, "a.png")
            im = Image.new("RGB", (800, 600), (0, 128, 0))
            im.paste((255, 0, 0), (0, 600 - ss.BAR_BOTTOM, 800, 600))
            im.save(shot)
            scenes = [scene("a", group="g1", crop=(400, 600)), scene("b", group="g2", crop=(100, 100))]
            paths = ss.group_sheets(d, scenes, {"a": (shot, (400, 300)), "b": (shot, (400, 300))})
            self.assertEqual([os.path.basename(p) for p in paths], ["group_g1.png", "group_g2.png"])
            with Image.open(paths[0]) as sheet:
                self.assertNotIn((255, 0, 0), {c for _, c in sheet.getcolors(1 << 16)})

    def test_game_arguments(self):
        """--night は Game に渡り、利用者の --simuconf は名札を消す行より先（先の行が勝つ）。"""
        game = mock.MagicMock(side_effect=RuntimeError("stop"))
        with tempfile.TemporaryDirectory() as d, mock.patch.object(ss, "Game", game), self.assertRaises(SystemExit):
            ss.main([d, "47801", "--out", d, "--night", "--simuconf", "show_names = 1"])
        self.assertTrue(game.call_args.kwargs["night"])
        self.assertEqual(game.call_args.kwargs["simuconf_extra"], ["show_names = 1", "show_names = 0"])

    def test_month_is_fast_only_without_a_city(self):
        """街を置く場面と、街や車両があるかもしれない別の保存データでは、月を速く進めない（#1665）。"""
        def speed(*scenes, opts=()):
            game = mock.MagicMock()
            g = game.return_value.__enter__.return_value
            g.sq.return_value = "ok"
            g.capture_at.side_effect = RuntimeError("stop")     # 月を進めた後の、最初の撮影で止める
            with tempfile.TemporaryDirectory() as d, mock.patch.object(ss, "Game", game), \
                    mock.patch.object(ss, "load_table", return_value=list(scenes)), self.assertRaisesRegex(SystemExit, "stop"):
                ss.main([d, "47801", "--out", d, *opts])
            return g.wait_month.call_args.kwargs["speed"]
        way, town = scene("a", ("way", 1, 1, 2, 1, "r")), scene("b", ("way", 1, 1, 2, 1, "r"), ("city", 5, 5))
        self.assertEqual(speed(way), ss.SHOT_MONTH_SPEED)
        self.assertEqual(speed(way, town), ss.MONTH_SPEED)
        self.assertEqual(speed(way, opts=("--save", "demo")), ss.MONTH_SPEED)

    def test_failure_leaves_no_old_output(self):
        with tempfile.TemporaryDirectory() as d:
            old = os.path.join(d, "group_stations.png")
            open(old, "wb").close()
            game = mock.MagicMock()
            game.return_value.__enter__.return_value.sq.return_value = "ERR x"
            with mock.patch.object(ss, "Game", game), self.assertRaisesRegex(SystemExit, "置けなかった物"):
                ss.main([d, "47801", "--out", d, "--only", "st_rail"])
            self.assertEqual(os.listdir(d), [])


if __name__ == "__main__":
    unittest.main()
