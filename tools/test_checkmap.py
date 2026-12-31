"""checkmap.py の検査（ゲーム無し）。MIT License。
    python -X utf8 -m unittest discover -s tools -p "test_checkmap.py"
"""
import bz2
import gzip
import json
import io
import os
import shutil
import sys
import tempfile
import unittest
import zipfile
from types import SimpleNamespace
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import checkmap  # noqa: E402
import game  # noqa: E402


def item(name, obj="way", waytype="track", **keys):
    d = {"obj": obj, "name": name, "waytype": waytype}
    d.update({k.replace("__", "["): v for k, v in keys.items()})
    return checkmap.make_item(d)


def figure(i, items):
    [(_, fig, why)] = checkmap.plan_item(i, items)
    assert why is None, why
    return fig


def base_items():
    return [item("rail"), item("road", waytype="road"), item("shed", "building", type="depot"),
            item("halt", "building", type="stop"),
            item("shops", "building", "", type="com", dims="3,1,2"),
            item("elev", system_type="1"), item("sign", "roadsign"), item("dot", "symbol", ""),
            item("tree", "tree", ""), item("x", "crossing", "", **{"waytype__0]": "track", "waytype__1]": "road"})]


class KindTest(unittest.TestCase):
    def test_unknown_kind_fails(self):
        with self.assertRaises(ValueError):
            checkmap.check_kinds(base_items() + [item("new", "helipad", "")])
        checkmap.check_kinds(base_items())

    def test_excluded_are_not_placed(self):
        rows = checkmap.layout(checkmap.sections(base_items(), {}), base_items())
        self.assertNotIn("dot", [r["item"]["name"] for r in rows])


class LayoutTest(unittest.TestCase):
    def test_every_item_is_placed_without_overlap(self):
        items = base_items()
        rows = checkmap.layout(checkmap.sections(items, {("way", "rail"): checkmap.CHANGE_NEW}), items)
        names = {r["item"]["name"] for r in rows}
        for i in items:
            if i["obj"] not in checkmap.EXCLUDED:
                self.assertIn(i["name"], names)
        self.assertEqual(rows[0]["section"], "00")
        self.assertEqual(rows[0]["main_no"], next(r["no"] for r in rows[1:] if r["item"]["name"] == "rail"))
        for y in {r["y"] for r in rows}:
            line = sorted((r for r in rows if r["y"] == y), key=lambda r: r["x"])
            for a, b in zip(line, line[1:]):
                self.assertLessEqual(a["x"] + a["w"], b["x"])

    def test_layout_keeps_runways_away_from_the_map_edge(self):
        rows = checkmap.layout(checkmap.sections(base_items(), {}), base_items())
        self.assertGreaterEqual(min(min(r["x"], r["y"]) for r in rows), 15)

    def test_non_square_building_shows_each_facing(self):
        items = base_items()
        shops = next(i for i in items if i["name"] == "shops")
        self.assertEqual([c[4] for c in figure(shops, items).cmds], [0, 1])

    def test_stop_is_placed_in_two_directions(self):
        items = base_items()
        fig = figure(next(i for i in items if i["name"] == "halt"), items)
        self.assertEqual([(c[1], c[2]) for c in fig.cmds if c[0] == "ST"], [(1, 0), (0, 1)])

    def test_extension_never_passes_a_facing_the_building_does_not_have(self):
        """向きの数を超える指定の build_station は本体が assert で落ちる（#1516）。今ある付属の建物の全部で見る。"""
        with tempfile.TemporaryDirectory() as tmp:
            items = checkmap.read_items(checkmap.stage_dats(checkmap.ROOT, tmp))
        seen = 0
        for i in (i for i in items if i["obj"] == "building" and i["type"] == "extension"):
            for _, call, _ in checkmap.plan_item(i, items) or []:
                if isinstance(call, checkmap.F.Figure):
                    ribis = [c[4] for c in call.cmds if c[0] == "ST" and c[3] == i["name"]]
                    facings = [checkmap.EXTENSION_RIBI.index(r) for r in ribis]
                elif call:
                    facings = [checkmap.EXTENSION_RIBI.index(int(call.split(",")[5]))]
                else:
                    continue
                seen += len(facings)
                self.assertTrue(all(f < checkmap.layouts(i) for f in facings), (i["name"], facings))
        self.assertGreater(seen, 0)

    def test_extension_is_placed_only_in_its_own_facings(self):
        for n, ribis in ((1, [4]), (2, [4, 2])):
            items = base_items() + [item("wing", "building", type="extension", dims=f"1,1,{n}")]
            fig = figure(items[-1], items)
            self.assertEqual([c[4] for c in fig.cmds if c[0] == "ST" and c[3] == "wing"], ribis)
            items += [item("wing_bay", "building", type="depot")]  # 口の升に車庫を置く格納庫の形
            self.assertEqual(len(checkmap.plan_item(items[-2], items)), n)

    def test_unknown_building_type_is_reported(self):
        items = base_items() + [item("odd", "building", "", type="zzz")]
        rows = checkmap.layout(checkmap.sections(items, {}), items)
        self.assertTrue(next(r for r in rows if r["item"]["name"] == "odd")["why"])

    def test_combos_do_not_overlap_the_rows_and_fit_the_map(self):
        combos = checkmap.combos()
        self.assertEqual([c[0] for c in combos], list(range(1, 11)))
        self.assertGreater(min(x for _, _, x, _ in combos), checkmap.X_END)
        for n, _, x, y in combos:
            self.assertGreaterEqual(min(x, y), 15)
            self.assertLess(x + checkmap.SNOW_DX + checkmap.COMBO_W, 1024)
            self.assertLess(x + checkmap.COMBO_W, checkmap.SNOW_DX)
            for m, _, x2, y2 in combos:
                if m > n:
                    self.assertTrue(x2 >= x + checkmap.COMBO_W or y2 >= y + checkmap.COMBO_H)

    def test_every_combo_has_a_function(self):
        with open(checkmap.COMBO_NUT, encoding="utf-8") as f:
            nut = f.read()
        for n, _, x, y in checkmap.combos():
            self.assertIn(f"function combo_{n}(x, y)", nut)
            self.assertIn(f"combo_{n}({x}, {y})", checkmap.combo_code("", ["a"], n, x, y))


class NoSignTest(unittest.TestCase):
    def test_no_signs_are_placed_on_the_map(self):
        rows = [("i0", {"x": 16, "y": 16, "call": "f({x}, {y})"})]
        with open(checkmap.NUT, encoding="utf-8") as f:
            lib = f.read()
        codes = [checkmap.batch_code(lib, rows, 0), *(checkmap.combo_code(lib, [], n, x, y) for n, _, x, y in checkmap.combos())]
        g = FakeGame()
        checkmap.lay(g, [{"item": {"obj": "way", "type": ""}, "call": "f({x}, {y})", "x": 16, "y": 16}], [])
        for code in codes + [c for c, _ in g.calls]:
            self.assertNotIn("tool_set_marker", code)


class ComboCodeLengthTest(unittest.TestCase):
    def test_combo_code_fits_in_the_receive_buffer_of_the_game(self):
        with open(checkmap.NUT, encoding="utf-8") as f:
            lib = f.read()
        for n, _, x, y in checkmap.combos():
            code = checkmap.combo_code(lib, ["x" * 32] * checkmap.COMBO_HOUSE_COUNT, n, x + checkmap.SNOW_DX, y)
            # 台本はファイルで渡すので、コマンドの長さの上限は効かない（game.code_to_file）。残る上限は、本体の MCP
            # サーバーが 1 件を受け取る 1 MiB（network/mcp_server.cc の recv_buf）。区画が増えても足りる半分で見る
            self.assertLess(len(json.dumps(code, ensure_ascii=False).encode("utf-8")), 512 * 1024, n)


class ComboShotTest(unittest.TestCase):
    def test_every_joint_is_in_a_full_size_view(self):
        for n, _, _, _ in checkmap.combos():
            centers = checkmap.combo_centers(n)
            for x, y in checkmap.COMBO_JOINTS[n]:
                self.assertTrue(any(abs((x - i) - (y - j)) <= checkmap.FULL_A and abs((x - i) + (y - j)) <= checkmap.FULL_B
                                    for i, j in centers), (n, x, y))
            self.assertLessEqual(len(centers), len(checkmap.COMBO_JOINTS[n]))

    def test_only_combo_numbers_reshoot_the_saved_map(self):
        self.assertTrue(checkmap.only_combos(["c1", "c5"]))
        self.assertFalse(checkmap.only_combos(["c1", "00"]))
        self.assertFalse(checkmap.only_combos([]))
        self.assertFalse(checkmap.only_combos(None))


class FakeGame:
    """lay と snapshot が流す Squirrel を覚える。返事は「全部置けた」と空。"""

    def __init__(self):
        self.calls = []

    def sq(self, code, player_nr=0, timeout=60):
        self.calls.append((code, player_nr))
        if "command_x(tool_add_city)" in code:
            return "None"
        return "done" if "out" in code and "snap(" not in code else ""


class ComboWiringTest(unittest.TestCase):
    def test_lay_places_every_combo_on_both_sides(self):
        g = FakeGame()
        checkmap.lay(g, [], ["house"])
        for n, _, x, y in checkmap.combos():
            for dx in (0, checkmap.SNOW_DX):
                call = [p for code, p in g.calls if f"combo_{n}({x + dx}, {y})" in code and "r(\"combo" in code]
                self.assertEqual(call, [checkmap.combo_player(n)], (n, dx))
        self.assertEqual(checkmap.combo_player(7), 1)

    def test_failed_combo_is_recorded(self):
        class Failing(FakeGame):
            def sq(self, code, player_nr=0, timeout=60):
                super().sq(code, player_nr, timeout)
                return "NG combo3|だめ\ndone" if "r(\"combo3\"" in code else ("None" if "command_x(tool_add_city)" in code else "done")

        ng, _, _ = checkmap.lay(Failing(), [], ["house"])
        self.assertEqual(ng, {("combo3", "温暖"): "だめ", ("combo3", "降雪"): "だめ"})

    def test_snapshot_covers_every_combo(self):
        rects = checkmap.combo_rects()
        self.assertEqual(len(rects), 20)
        query = checkmap.cell_query([], rects)
        for n, _, x, y in checkmap.combos():
            for dx in (0, checkmap.SNOW_DX):
                self.assertIn(f'snap("c{n}@{x + dx}", {x + dx}, {y + 1}', query)

    def test_compare_flags_a_lost_car_only_on_citycar_cells(self):
        rows = [{"item": {"obj": "citycar"}, "no": "14-01"}, {"item": {"obj": "way"}, "no": "09-01"}]

        def state(cars):
            return ({}, cars, {})

        out = checkmap.compare(rows, state({"i0@5": 1, "i1@9": 1, "c7@322": 1}), state({"i0@5": 0, "i1@9": 0, "c7@322": 0}))
        self.assertEqual(len(out), 1, out)
        self.assertIn("14-01", out[0])
        self.assertEqual(checkmap.compare(rows, state({"i0@5": 1, "i1@9": 0, "c7@322": 0}),
                                          state({"i0@5": 2, "i1@9": 1, "c7@322": 1})), [])

    def test_snapshot_pauses_and_restores(self):
        for was, fail in ((False, False), (False, True), (True, False)):
            class Game(FakeGame):
                paused = was
                during = []

                def sq(self, code, player_nr=0, timeout=60):
                    super().sq(code, player_nr, timeout)
                    if "is_paused" in code:
                        return "1" if self.paused else "0"
                    if "debug.pause()" in code:  # 本体の pause は止めるだけ
                        self.paused = True
                    elif "set_game_speed(1)" in code:
                        self.paused = False
                    else:
                        self.during.append(self.paused)
                        if fail and "snap(" in code:
                            raise RuntimeError("boom")
                    return ""

            g = Game()
            g.during = []
            if fail:
                with self.assertRaises(RuntimeError):
                    checkmap.snapshot(g, [])
            else:
                checkmap.snapshot(g, [])
            self.assertEqual(g.paused, was, (was, fail))
            self.assertTrue(g.during and all(g.during), (was, fail, g.during))

    def test_save_map_keeps_the_game_paused_until_saved(self):
        """数えた後に時間を進めてから保存すると、その間に消えた車が食い違いになる（#1580）。"""
        for was, saved in ((False, "None"), (False, "失敗"), (True, "None")):
            class Game(FakeGame):
                paused = was
                at_save = None

                def sq(self, code, player_nr=0, timeout=60):
                    super().sq(code, player_nr, timeout)
                    if "is_paused" in code:
                        return "1" if self.paused else "0"
                    if "debug.pause()" in code:
                        self.paused = True
                    elif "set_game_speed(1)" in code:
                        self.paused = False
                    elif "save_game" in code:
                        self.at_save = (self.paused, sum("set_game_speed" in c for c, _ in self.calls))
                        return saved
                    return ""

            g = Game()
            if saved == "None":
                self.assertEqual(checkmap.save_map(g, [], "x"), ({}, {}, {}))
            else:
                with self.assertRaises(RuntimeError):
                    checkmap.save_map(g, [], "x")
            # 保存の時点で停止していて、数えてから保存までに一度も時間を進めていない
            self.assertEqual(g.at_save, (True, 0), (was, saved))
            self.assertEqual(g.paused, was, (was, saved))

    def test_reopen_reports_unknown_citycar_in_log(self):
        line = "Warning: private_car_t::rdwr(): Object 'x' not found in table, trying random stadtauto object type"
        with tempfile.TemporaryDirectory() as d:
            with open(os.path.join(d, "simu.log"), "w", encoding="utf-8") as f:
                f.write(line + "\n")

            class Opened:
                def __init__(self, *args, **kwargs):
                    self.work = d

                def __enter__(self):
                    return self

                def __exit__(self, *exc):
                    return False

                def settle(self, seconds):
                    pass

            a = SimpleNamespace(env="env", port=1, mcp_client=None, port_range=None, pak=None)
            state = ({}, {}, {})
            with mock.patch.object(checkmap, "load_env", return_value=os.path.join(d, "env")), \
                    mock.patch.object(checkmap.game, "Game", Opened), \
                    mock.patch.object(checkmap, "snapshot", return_value=state), \
                    mock.patch.object(checkmap, "months", side_effect=[0, checkmap.AGE_MONTHS]):
                out = checkmap.reopen(a, "x.sve", "x", [], [], [], state)
        self.assertEqual(len(out), 1, out)
        self.assertIn("街の車の種類", out[0])

    def test_citycar_log_reports_unknown_car(self):
        line = "Warning: private_car_t::rdwr(): Object 'x' not found in table, trying random stadtauto object type"
        self.assertEqual(len(checkmap.check_citycar_log("ok\n" + line + "\n")), 1)
        self.assertEqual(checkmap.check_citycar_log("ok\n"), [])

    def test_compare_names_a_changed_combo(self):
        out = checkmap.compare([], ({"c3@322": ["a"]}, {}, {}), ({"c3@322": []}, {}, {}))
        self.assertTrue(out[0].startswith("組み合わせ 3 "), out)

    def test_crossing_tiles_match_the_script(self):
        with open(checkmap.COMBO_NUT, encoding="utf-8") as f:
            nut = f.read()
        self.assertIn("foreach (p in [" + ", ".join(f"[{x}, {y}]" for x, y in checkmap.COMBO_CROSSINGS[3]) + "])", nut)

    def test_combo_houses_are_one_tile_town_buildings(self):
        def house(name, kind, dims):
            return dict(obj="building", type=kind, name=name, keys={"dims": dims})

        items = [house("a", "res", "1,1,8"), house("b", "com", "2,2,4"), house("c", "cur", "1,1,1"), house("d", "com", "1,1,1")]
        self.assertEqual(checkmap.combo_houses(items), ["a", "d"])


class ReshootTest(unittest.TestCase):
    def test_combo_shots_are_taken_from_the_saved_map_without_name_tags(self):
        opened, shots = [], []

        class Shooting:
            def __init__(self, *args, **kwargs):
                opened.append(kwargs)

            def __enter__(self):
                return self

            def __exit__(self, *exc):
                return False

            def capture_at(self, path, x, y, zoom=3):
                shots.append((os.path.basename(path), x, y, zoom))

        with tempfile.TemporaryDirectory() as d:
            old = os.path.join(d, "shots", "combo_3_09.png")
            os.makedirs(os.path.dirname(old))
            open(old, "w").close()
            a = SimpleNamespace(env="env", port=1, mcp_client=None, port_range=None, pak=None, night=False)
            with mock.patch.object(checkmap, "load_env", return_value=os.path.join(d, "env")), \
                    mock.patch.object(checkmap.game, "Game", Shooting):
                checkmap.shoot_combos(a, "x.sve", "x", d, ["c3"])
            self.assertFalse(os.path.exists(old))
        self.assertEqual(opened[0]["simuconf_extra"], ["show_names = 0"])
        self.assertFalse(opened[0]["night"])
        x, y = next((x, y) for n, _, x, y in checkmap.combos() if n == 3)
        i, j = checkmap.combo_centers(3)[0]
        self.assertIn(("combo_3.png", x + 12, y + 10, 8), shots)
        self.assertIn(("combo_3_01.png", x + i, y + j, 3), shots)
        self.assertIn(("combo_3_01_snow.png", x + checkmap.SNOW_DX + i, y + j, 3), shots)
        self.assertEqual({n.split("_")[1].split(".")[0] for n, _, _, _ in shots}, {"3"})

    def test_night_shots_go_to_their_own_folder_and_keep_day_shots(self):
        events = []

        class Shooting:
            def __init__(self, *args, **kwargs):
                events.append(("open", kwargs["night"]))

            def __enter__(self):
                return self

            def __exit__(self, *exc):
                return False

            def pause_at_night(self):
                events.append(("night",))

            def capture_at(self, path, x, y, zoom=3):
                events.append(("shot", os.path.basename(os.path.dirname(path))))

        with tempfile.TemporaryDirectory() as d:
            day = os.path.join(d, "shots", "combo_3.png")
            os.makedirs(os.path.dirname(day))
            open(day, "w").close()
            a = SimpleNamespace(env="env", port=1, mcp_client=None, port_range=None, pak=None, night=True)
            with mock.patch.object(checkmap, "load_env", return_value=os.path.join(d, "env")), \
                    mock.patch.object(checkmap.game, "Game", Shooting):
                checkmap.shoot_combos(a, "x.sve", "x", d, ["c3"])
            self.assertTrue(os.path.exists(day))
        self.assertEqual(events[:2], [("open", True), ("night",)])
        self.assertEqual({e[1] for e in events[2:]}, {"shots_night"})

    def test_night_is_only_for_combos(self):
        base = ["checkmap.py", "--env", "env", "--port", "1", "--no-build", "--version", "test_night", "--night"]
        cases = (["--shots", "crossing"], ["--shots", "c3", "00"], ["--shots"], [],
                 ["--shots", "c3", "--plan"], ["--shots", "c3", "--zip"], ["--shots", "c3", "--check-zip"])
        for rest in cases:
            with self.subTest(rest=rest), mock.patch.object(sys, "argv", base + rest), \
                    mock.patch.object(checkmap.shutil, "rmtree", side_effect=AssertionError("出力を消している")), \
                    mock.patch.object(checkmap.game, "Game", side_effect=AssertionError("起動している")), \
                    mock.patch.object(sys, "stderr", new_callable=io.StringIO) as err:
                with self.assertRaises(SystemExit) as caught:
                    checkmap.main()
                self.assertEqual(caught.exception.code, 2)
                self.assertIn("--night は", err.getvalue())

    def test_reshoot_keeps_the_saved_map(self):
        out = os.path.join(checkmap.ROOT, "work", "checkmap", "test_reshoot")
        sve = os.path.join(out, "pak256_checkmap_test_reshoot.sve")
        os.makedirs(out, exist_ok=True)
        self.addCleanup(shutil.rmtree, out, True)
        open(sve, "w").close()
        argv = ["checkmap.py", "--env", "env", "--port", "1", "--no-build", "--version", "test_reshoot", "--shots", "c3"]
        with mock.patch.object(sys, "argv", argv), mock.patch.object(checkmap, "shoot_combos") as shoot, \
                mock.patch.object(checkmap.game, "Game", side_effect=AssertionError("置き直している")):
            self.assertEqual(checkmap.main(), 0)
        self.assertEqual(shoot.call_args.args[1:], (sve, "pak256_checkmap_test_reshoot", out, ["c3"]))
        self.assertTrue(os.path.isfile(sve))


class ReuseTest(unittest.TestCase):
    """--reuse（#1579）。何を消すか・何を残すかと、保存データと通行の向きの渡し方。"""
    VERSION = "test_reuse"

    def setUp(self):
        self.out = os.path.join(checkmap.ROOT, "work", "checkmap", self.VERSION)
        shutil.rmtree(self.out, ignore_errors=True)
        self.addCleanup(shutil.rmtree, self.out, True)
        self.sve = os.path.join(self.out, f"pak256_checkmap_{self.VERSION}.sve")
        self.kept = [self.sve] + [os.path.join(self.out, *p.split("/")) for p in
                                  ("index.md", "index.tsv", "shots/overview.png", "shots/48_01.png", "shots/combo_3.png",
                                   "shots_left/combo_4.png", "shots_night/combo_3.png")]
        for path in self.kept:
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "w") as f:
                f.write("前の出力")
        self.opened, self.removed, self.copied = [], [], []
        tmp = tempfile.TemporaryDirectory()  # load_env の写しの代わり（実物の work/checkmap/shoot を消さない）
        self.addCleanup(tmp.cleanup)
        self.copy = os.path.join(tmp.name, "env_copy")

    def run_main(self, rest, on_left):
        opened = self.opened

        class Shooting:
            def __init__(self, env, save, port, **kwargs):
                opened.append((save, kwargs))

            def __enter__(self):
                return self

            def __exit__(self, *exc):
                return False

            def pause_at_night(self):
                pass

            def sq(self, code, **kwargs):
                return ("true" if on_left else "false") if "get_drive_on_left" in code else "1"

            def capture_at(self, path, x, y, zoom=3):
                with open(path, "w") as f:
                    f.write("新しい画面")

        rmtree = shutil.rmtree

        def record(path, *args, **kwargs):
            self.removed.append("写し" if path == self.copy else os.path.relpath(path, checkmap.ROOT).replace(os.sep, "/"))
            rmtree(path, *args, **kwargs)

        def load_env(env, dest, sve):
            self.copied.append((os.path.relpath(dest, checkmap.ROOT).replace(os.sep, "/"), sve))
            return self.copy

        argv = ["checkmap.py", "--env", "env", "--port", "1", "--no-build", "--version", self.VERSION] + rest
        with mock.patch.object(sys, "argv", argv), mock.patch.object(checkmap, "load_env", load_env), \
                mock.patch.object(checkmap.game, "Game", Shooting), mock.patch.object(checkmap.shutil, "rmtree", record):
            return checkmap.main()

    def read(self, path):
        with open(path) as f:
            return f.read()

    def files(self):
        return {os.path.relpath(os.path.join(d, n), self.out).replace(os.sep, "/")
                for d, _, names in os.walk(self.out) for n in names}

    def test_left_shots_keep_every_earlier_output(self):
        before = self.files()
        items = checkmap.read_items(checkmap.stage_dats(checkmap.ROOT, os.path.join(checkmap.ROOT, "work", "checkmap", "dat")))
        rows = checkmap.layout(checkmap.sections(items, {}), items)
        crossing = checkmap.shot_sections(["crossing"], rows)[0]
        self.assertEqual(self.run_main(["--reuse", "--drive", "left", "--shots", crossing, "c3"], on_left=True), 0)
        for path in self.kept:
            self.assertEqual(self.read(path), "前の出力", path)
        new = self.files() - before
        self.assertIn(f"shots_left/{crossing}_01.png", new)
        self.assertIn("shots_left/combo_3.png", new)
        self.assertEqual({n.split("/")[0] for n in new}, {"shots_left"})
        self.assertEqual(set(self.removed), {"work/checkmap/dat", "写し"})
        self.assertEqual(self.copied, [("work/checkmap/shoot", self.sve)] * 2)
        self.assertEqual([(s, k["drive"], k["rewrite_roads"]) for s, k in self.opened],
                         [(f"pak256_checkmap_{self.VERSION}", "left", False)] * 2)

    def test_reshoot_in_the_same_direction_replaces_only_the_chosen_combo(self):
        self.assertEqual(self.run_main(["--reuse", "--shots", "c3"], on_left=False), 0)
        self.assertEqual(self.read(os.path.join(self.out, "shots", "combo_3.png")), "新しい画面")
        for path in self.kept:
            if not path.endswith(os.path.join("shots", "combo_3.png")):
                self.assertEqual(self.read(path), "前の出力", path)
        self.assertIsNone(self.opened[0][1]["drive"])  # 省けば保存データのまま

    def assert_kept(self, *replaced):
        for path in self.kept:
            if os.path.relpath(path, self.out).replace(os.sep, "/") not in replaced:
                self.assertEqual(self.read(path), "前の出力", path)

    def test_left_save_without_drive_keeps_the_right_side_shots(self):
        before = self.files()
        self.assertEqual(self.run_main(["--reuse", "--shots", "c3"], on_left=True), 0)
        self.assert_kept()
        self.assertEqual({n.split("/")[0] for n in self.files() - before}, {"shots_left"})

    def test_night_and_left_signals_have_their_own_folders(self):
        for rest, on_left, folder, replaced in ((["--night"], False, "shots_night", ["shots_night/combo_3.png"]),
                                                (["--night"], True, "shots_night_left", []),
                                                (["--drive", "left-signals"], True, "shots_left_signals", [])):
            with self.subTest(rest=rest, on_left=on_left):
                self.setUp()
                before = self.files()

                self.assertEqual(self.run_main(["--reuse", "--shots", "c3"] + rest, on_left=on_left), 0)
                self.assert_kept(*replaced)
                if replaced:
                    self.assertEqual(self.read(os.path.join(self.out, folder, "combo_3.png")), "新しい画面")
                    self.assertEqual({n.split("/")[0] for n in self.files() - before}, {folder})
                else:
                    self.assertIn(f"{folder}/combo_3.png", self.files() - before)
                    self.assertEqual({n.split("/")[0] for n in self.files() - before}, {folder})

    def test_no_numbers_shoots_the_sections_and_the_combos(self):
        with mock.patch.object(checkmap, "shoot") as sections, mock.patch.object(checkmap, "shoot_combos") as combos:
            self.assertEqual(self.run_main(["--reuse", "--shots"], on_left=False), 0)
        self.assertEqual(sections.call_args.args[3], [])
        self.assertEqual(combos.call_args.args[4], [])

    def test_given_save_is_loaded_by_its_name(self):
        with tempfile.TemporaryDirectory() as d:
            other = os.path.join(d, "left_map.sve")
            open(other, "w").close()
            self.assertEqual(self.run_main(["--reuse", other, "--shots", "c3"], on_left=True), 0)
            self.assertEqual([p for _, p in self.copied], [other])
        self.assertEqual([s for s, _ in self.opened], ["left_map"])

    def test_bad_arguments_stop_before_deleting_anything(self):
        inside = os.path.join(checkmap.ROOT, "work", "checkmap", "shoot", "test_reuse_inside.sve")
        os.makedirs(os.path.dirname(inside), exist_ok=True)
        open(inside, "w").close()
        self.addCleanup(os.remove, inside)
        base = ["checkmap.py", "--env", "env", "--port", "1", "--no-build", "--version", self.VERSION]
        gone = [os.path.join(checkmap.ROOT, "work", *p, "test_reuse_inside.sve")
                for p in (("checkmap", "dat"), ("checkmap", "old"), ("game",))]
        dotted = os.path.join(self.out, "a.b.sve")
        for path in gone + [dotted]:
            os.makedirs(os.path.dirname(path), exist_ok=True)
            open(path, "w").close()
            self.addCleanup(lambda p=path: os.path.isfile(p) and os.remove(p))
        cases = (["--reuse"], ["--reuse", "--plan", "--shots", "c3"], ["--reuse", "--zip", "--shots", "c3"],
                 ["--reuse", "--check-zip", "--shots", "c3"], ["--drive", "left", "--shots", "c3"],
                 ["--reuse", "no_such.sve", "--shots", "c3"], ["--reuse", inside, "--shots", "c3"],
                 ["--reuse", self.kept[1], "--shots", "c3"], ["--reuse", dotted, "--shots", "c3"],
                 *(["--reuse", p, "--shots", "c3"] for p in gone))
        for rest in cases:
            with self.subTest(rest=rest), mock.patch.object(sys, "argv", base + rest), \
                    mock.patch.object(checkmap.shutil, "rmtree", side_effect=AssertionError("消している")), \
                    mock.patch.object(checkmap.game, "Game", side_effect=AssertionError("起動している")), \
                    mock.patch.object(sys, "stderr", new_callable=io.StringIO):
                with self.assertRaises(SystemExit) as caught:
                    checkmap.main()
                self.assertEqual(caught.exception.code, 2)
        self.assertTrue(os.path.isfile(inside))


class NameShotTest(unittest.TestCase):
    """--names（#1719）。物の名前で選んで、温暖と雪の側を撮る。"""

    def rows(self):
        return [dict(item=dict(name="a", obj="tunnel"), key="changed", call="c", x=0, y=0, w=4, h=4),
                dict(item=dict(name="a", obj="tunnel"), key="track:tunnel", call="c", x=20, y=30, w=4, h=4),
                dict(item=dict(name="v", obj="vehicle"), key="track:vehicle", call="c", x=40, y=30, w=4, h=4),
                dict(item=dict(name="none", obj="tree"), key="tree", call=None, x=60, y=30, w=4, h=4)]

    def test_name_rows_skips_the_changed_copy(self):
        self.assertEqual([r["x"] for r in checkmap.name_rows(self.rows(), ["a"])["a"]], [20])

    def test_unknown_or_unplaceable_names_fail(self):
        for n in ("b", "none"):
            with self.subTest(n=n), self.assertRaisesRegex(ValueError, n):
                checkmap.name_rows(self.rows(), [n])

    def test_every_cell_of_a_name_has_its_own_images(self):
        shots = []

        class Shooting:
            def capture_at(self, path, x, y, zoom=3):
                shots.append(os.path.basename(path))

        rows = self.rows() + [dict(item=dict(name="a", obj="tunnel"), key="track:tunnel", call="c", x=50, y=30, w=4, h=4)]
        with tempfile.TemporaryDirectory() as d:
            checkmap.name_shots(Shooting(), checkmap.name_rows(rows, ["a"]), d)
        self.assertEqual(shots, ["name_a-1.png", "name_a-1_snow.png", "name_a-2.png", "name_a-2_snow.png"])

    def test_snow_side_and_old_images(self):
        shots = []

        class Shooting:
            def capture_at(self, path, x, y, zoom=3):
                shots.append((os.path.basename(path), x))

        with tempfile.TemporaryDirectory() as d:
            for f in ("name_a-2.png", "name_a_b.png", "name_a_2.png"):
                open(os.path.join(d, f), "w").close()
            checkmap.name_shots(Shooting(), checkmap.name_rows(self.rows(), ["a", "v"]), d)
            self.assertEqual(sorted(os.listdir(d)), ["name_a_2.png", "name_a_b.png"])  # 名前が続く別の物の画像は残す
        self.assertEqual([n for n, _ in shots], ["name_a.png", "name_a_snow.png", "name_v.png"])
        self.assertEqual(shots[1][1] - shots[0][1], checkmap.SNOW_DX)

    def test_night_names_open_at_night_and_shoot(self):
        opened, shot = [], []

        class Shooting:
            def __init__(self, *args, **kwargs):
                opened.append(kwargs)

            def __enter__(self):
                return self

            def __exit__(self, *exc):
                return False

            def sq(self, code, **kwargs):
                return "false"

            def pause_at_night(self):
                shot.append("night")

            def capture_at(self, path, x, y, zoom=3):
                shot.append(os.path.relpath(path, out).replace(os.sep, "/"))

        out = os.path.join(checkmap.ROOT, "work", "checkmap", "test_names")
        os.makedirs(out, exist_ok=True)
        self.addCleanup(shutil.rmtree, out, True)
        open(os.path.join(out, "pak256_checkmap_test_names.sve"), "w").close()
        argv = ["checkmap.py", "--env", "env", "--port", "1", "--no-build", "--version", "test_names", "--reuse",
                "--night", "--names", "pak256_canal_tunnel"]
        with mock.patch.object(sys, "argv", argv), mock.patch.object(checkmap, "load_env", return_value="env_copy"), \
                mock.patch.object(checkmap.game, "Game", Shooting), mock.patch.object(checkmap, "reuse_shoot") as sections:
            self.assertEqual(checkmap.main(), 0)
        sections.assert_not_called()
        self.assertTrue(opened[0]["night"])
        self.assertEqual(shot, ["night", "shots_night/name_pak256_canal_tunnel.png",
                                "shots_night/name_pak256_canal_tunnel_snow.png"])

    def test_night_with_all_sections_is_refused(self):
        argv = ["checkmap.py", "--env", "env", "--port", "1", "--no-build", "--version", "test_names", "--reuse",
                "--night", "--shots", "--names", "pak256_canal_tunnel"]
        with mock.patch.object(sys, "argv", argv), mock.patch.object(sys, "stderr", new_callable=io.StringIO) as err, \
                mock.patch.object(checkmap.game, "Game", side_effect=AssertionError("起動している")):
            with self.assertRaises(SystemExit):
                checkmap.main()
        self.assertIn("--night は", err.getvalue())

    def test_names_need_reuse(self):
        argv = ["checkmap.py", "--env", "env", "--port", "1", "--no-build", "--version", "test_names",
                "--names", "pak256_canal_tunnel"]
        with mock.patch.object(sys, "argv", argv), mock.patch.object(sys, "stderr", new_callable=io.StringIO) as err, \
                mock.patch.object(checkmap.shutil, "rmtree", side_effect=AssertionError("消している")):
            with self.assertRaises(SystemExit):
                checkmap.main()
        self.assertIn("--names は --reuse", err.getvalue())


class CallTest(unittest.TestCase):
    def calls(self, i, items):
        return [c for _, c, _ in checkmap.plan_item(i, items)]

    def test_crossing_uses_the_road_of_its_speed(self):
        items = [item("rail", topspeed="160"), item("road_city", waytype="road", topspeed="40"),
                 item("road_inter", waytype="road", topspeed="120")]
        for speed, road in (("40", "road_city"), ("120", "road_inter")):
            x = item("x", "crossing", "", **{"waytype__0]": "road", "waytype__1]": "track", "speed__0]": speed, "speed__1]": "160"})
            self.assertIn(road, {c[5] for c in figure(x, items + [x]).cmds})

    def test_extension_passes_direction_and_footprint(self):
        ext = item("house", "building", type="extension", dims="2,1,4")
        fig = figure(ext, base_items() + [ext])
        # build_station の向きは南 4・東 2・北 1・西 8。停留所の 2 つは -1
        self.assertEqual([c[4] for c in fig.cmds if c[0] == "ST"], [-1, -1, 4, 2, 1, 8])
        self.assertEqual((fig.w, fig.h), (3, 5))

    def test_extension_places_its_bay_depot(self):
        ext = item("house", "building", type="extension", dims="3,3,4")
        bay = item("house_bay", "building", type="depot")
        calls = self.calls(ext, base_items() + [ext, bay])
        self.assertEqual(len(calls), 4)
        for call in calls:
            self.assertTrue(call.endswith(', "house_bay")'), call)

    def test_city_building_shows_all_eight_layouts(self):
        house = item("house", "building", "", type="res", dims="1,1,8")
        self.assertEqual(len(figure(house, base_items() + [house]).checks), 8)


# ---- 図に、見せたい向きとつなぎ方がそろっているか（#1404） ----
N, E, S, W = (0, -1), (1, 0), (0, 1), (-1, 0)
DIRS = (N, E, S, W)
F = checkmap.F
NS, EW = frozenset((N, S)), frozenset((E, W))
ENDS = {frozenset((d,)) for d in DIRS}
BENDS = {frozenset((a, b)) for a in (N, S) for b in (E, W)}
JOINTS = {frozenset(DIRS) - {d} for d in DIRS} | {frozenset(DIRS)}
RIBIS = ENDS | BENDS | JOINTS | {NS, EW}  # 1 本の道がタイルで取れる形の全部（15 通り）
SLOPES1 = {F.EAST1, F.WEST1, F.NORTH1, F.SOUTH1}
SLOPES2 = {F.EAST2, F.WEST2, F.NORTH2, F.SOUTH2}


def cmds(fig, *ops):
    return [c for c in fig.cmds if c[0] in ops]


def ribis(fig, op="W", name=None):
    """op の命令で敷く物の、タイル → つながる向き。name で敷く物を絞る。"""
    out = {}
    for c in cmds(fig, op):
        if name not in (None, c[5]):
            continue
        line = F.tiles((c[1], c[2]), (c[3], c[4]))
        for a, b in zip(line, line[1:]):
            d = (b[0] - a[0], b[1] - a[1])
            out.setdefault(a, set()).add(d)
            out.setdefault(b, set()).add((-d[0], -d[1]))
    return {p: frozenset(v) for p, v in out.items()}


def cross_last(fig, op, name):
    """十字を作る 2 本が最後か（曲がりに枝を足すと、つながらず 2 本目の way になる）。坂は道より先か。"""
    center = next(p for p, r in ribis(fig, op, name).items() if r == frozenset(DIRS))
    through = [center in F.tiles((c[1], c[2]), (c[3], c[4])) for c in cmds(fig, op) if c[5] == name]
    ops = [c[0] for c in fig.cmds]
    slopes_first = "S" not in ops[ops.index("W" if op == "O" else op):]
    return slopes_first and through[-2:] == [True, True] and len(through) > 2


def bends(net, at=None):
    """曲がりを、斜め（隣が逆向きの曲がり）と直角に分けた、向きの 2 組。"""
    diagonal, square = set(), set()
    for (x, y), r in net.items():
        if r in BENDS and (at is None or (x, y) in at):
            back = frozenset((-i, -j) for i, j in r)
            (diagonal if any(net.get((x + i, y + j)) == back for i, j in r) else square).add(r)
    return diagonal, square


def slopes(fig):
    return {(c[1], c[2]): c[3] for c in cmds(fig, "S")}


def checked(fig, kind):
    return {(c[1], c[2]) for c in fig.checks if c[0] == kind}


def runs(values):
    """隣り合う値の並びの長さ（長い順）。"""
    out = []
    for i, v in enumerate(sorted(values)):
        if i and v - 1 == sorted(values)[i - 1]:
            out[-1] += 1
        else:
            out.append(1)
    return sorted(out, reverse=True)


def placed(fig, op):
    return [(c[1], c[2]) for c in cmds(fig, op)]


class FigureTest(unittest.TestCase):
    def assert_full_net(self, net):
        self.assertEqual(set(net.values()), RIBIS)
        self.assertEqual(bends(net), (BENDS, BENDS))

    def test_way_figures_show_every_shape_and_slope(self):
        road = item("road", waytype="road")
        slope_art = {"imageup[3][0]": "x"}
        ways = [item("rail", **slope_art), item("flat"), item("elev", system_type="1", **slope_art),
                item("tram", waytype="tram_track", system_type="7", **slope_art),
                item("river", waytype="water", system_type="255", **slope_art)]
        for way in ways:
            with self.subTest(way["name"]):
                fig = figure(way, [road, way])
                op = "RV" if way["name"] == "river" else "W"
                net = ribis(fig, op, way["name"])
                self.assert_full_net(net)
                self.assertTrue(cross_last(fig, op, way["name"]))
                self.assertEqual(checked(fig, "way"), set(net))
                on = {v for p, v in slopes(fig).items() if p in net}
                self.assertEqual(on, set() if way["name"] == "flat" else SLOPES1 | SLOPES2)
                if way["name"] == "tram":
                    self.assertEqual(ribis(fig, op, "road"), net)
        wire = item("wire", "way-object", own_waytype="electrified_track")
        fig = figure(wire, [item("rail"), wire])
        self.assert_full_net(ribis(fig, "O"))
        self.assertTrue(cross_last(fig, "W", "rail") and cross_last(fig, "O", "wire"))
        self.assertEqual({v for p, v in slopes(fig).items() if p in ribis(fig, "O")}, SLOPES1 | SLOPES2)
        self.assertEqual(ribis(fig, "O"), ribis(fig))
        self.assertEqual(checked(fig, "obj"), set(ribis(fig)))
        self.assertTrue(checked(fig, "electric"))

    def test_power_line_shows_every_shape_and_both_slope_heights(self):
        line = item("line", waytype="power")
        fig = figure(line, [line])
        net = ribis(fig)
        self.assertEqual(set(net.values()), RIBIS)
        self.assertEqual({v for p, v in slopes(fig).items() if p in net}, {F.EAST1, F.WEST1, F.EAST2, F.WEST2})
        self.assertEqual(checked(fig, "power"), set(net))

    def test_bridge_figure_shows_both_directions_from_flat_and_slope(self):
        for keys, heights in (({}, [SLOPES1]), ({"backstart2[n][0]": "x"}, [SLOPES1, SLOPES1 | {F.EAST2, F.WEST2}])):
            bridge = item("b", "bridge", pillar_distance="5", **keys)
            fig = figure(bridge, [bridge])
            up = slopes(fig)
            spans = [((c[1], c[2]), (c[3], c[4])) for c in cmds(fig, "B")]
            for axis, want in ((0, {F.EAST1, F.WEST1} if len(heights) == 1 else {F.EAST1, F.WEST1, F.EAST2, F.WEST2}),
                               (1, {F.NORTH1, F.SOUTH1})):
                mine = [(a, b) for a, b in spans if a[1 - axis] == b[1 - axis]]
                self.assertEqual({up[p] for span in mine for p in span if p in up}, want, (keys, axis))
                self.assertTrue(any(p not in up for span in mine for p in span), (keys, axis))  # 平らな端もある
                for a, b in mine:
                    self.assertGreater(abs(b[axis] - a[axis]), 5)  # 橋脚が出る長さ
            self.assertEqual(checked(fig, "bridge"), {p for span in spans for p in span})
        short = item("s", "bridge", pillar_distance="5", max_length="3")
        for c in cmds(figure(short, [short]), "B"):
            self.assertLessEqual(abs(c[3] - c[1]) + abs(c[4] - c[2]), 3)

    def test_tunnel_figure_shows_every_mouth_and_a_through_one(self):
        for keys, rows in (({}, [1]), ({"backimage[nl][0]": "x"}, [3, 1])):
            tunnel = item("t", "tunnel", **keys)
            fig = figure(tunnel, [tunnel])
            mouths = {p: v for p, v in slopes(fig).items() if v in SLOPES2}
            self.assertEqual(checked(fig, "tunnel"), set(mouths))
            built = cmds(fig, "T")
            through = sum(c[4] == 0 for c in built)  # 0 は向かいの口まで掘る（2 口）
            self.assertEqual(len(built) + through, len(mouths))
            self.assertGreater(through, 0)
            self.assertEqual(len({(c[1], c[2]) for c in built}), len(built))  # 同じ口に 2 度建てない
            for face in SLOPES2:
                axis = 1 if face in (F.EAST2, F.WEST2) else 0  # 坑口が並ぶ向き
                lines = {}
                for p, v in mouths.items():
                    if v == face:
                        lines.setdefault(p[1 - axis], []).append(p[axis])
                # 並べた台は 3 つ隣り合わせ（l・m・r が出る）、1 本の台は 1 つ
                self.assertEqual(sorted((n for v in lines.values() for n in runs(v)), reverse=True), rows, (keys, face))
            for c in cmds(fig, "T"):
                self.assertIn((c[1], c[2]), mouths)

    def test_inside_of_tunnel_is_read_in_both_directions(self):
        for waytype, kind in (("track", "uway"), ("power", "upower")):
            way = item("in", waytype=waytype, system_type="64")
            tunnel = item("t", "tunnel", waytype, way="in")
            fig = figure(way, [way, tunnel])
            up = slopes(fig)
            faces = set()
            for x, y in checked(fig, kind):
                self.assertEqual(up[(x, y)], F.ALL_UP)
                for c in cmds(fig, "T"):
                    if abs(c[1] - x) + abs(c[2] - y) == 1:
                        faces.add(up[(c[1], c[2])])
            self.assertTrue(faces & {F.EAST2, F.WEST2} and faces & {F.SOUTH2, F.NORTH2}, faces)  # 東西と南北
            mouths = [v for v in up.values() if v in SLOPES2]
            self.assertEqual(sorted(mouths), sorted(SLOPES2))
            self.assertEqual(len(checked(fig, kind)), 2)
            self.assertEqual(len(cmds(fig, "T")), 2)

    def test_crossing_figure_crosses_in_both_directions(self):
        x = item("x", "crossing", "", **{"waytype__0]": "track", "waytype__1]": "road"})
        fig = figure(x, [item("rail"), item("road", waytype="road"), x])
        rail, road = ribis(fig, name="rail"), ribis(fig, name="road")
        at = checked(fig, "cross")
        self.assertEqual(at, set(rail) & set(road))
        self.assertEqual(sorted((tuple(sorted(rail[p])), tuple(sorted(road[p]))) for p in at),
                         sorted((tuple(sorted(a)), tuple(sorted(b))) for a, b in ((NS, EW), (EW, NS))))

    def test_depot_and_stop_figures_face_every_way(self):
        rail = item("rail")
        depot = item("d", "building", type="depot")
        fig = figure(depot, [rail, depot])
        self.assertEqual({ribis(fig)[p] for p in placed(fig, "DP")}, ENDS)
        self.assertEqual(checked(fig, "depot"), set(placed(fig, "DP")))
        straights = {NS, EW}
        non_joint = ENDS | BENDS | straights
        for layout, waytype, want in ((2, "air", ENDS), (4, "track", ENDS), (8, "track", ENDS | straights),
                                      (16, "track", ENDS | straights), (48, "track", non_joint), (112, "track", non_joint),
                                      (2, "track", None)):
            with self.subTest(layout=layout, waytype=waytype):
                way = item("w", waytype=waytype)
                stop = item("s", "building", waytype, type="stop", dims=f"1,1,{layout}")
                fig = figure(stop, [way, stop])
                net, spots, up = ribis(fig), placed(fig, "ST"), slopes(fig)
                got = {net[p] for p in spots}
                self.assertEqual(checked(fig, "building"), set(spots))
                if want is None:  # 向き 2 通りは、南北と東西
                    self.assertEqual({NS if r & NS else EW for r in got}, straights)
                    continue
                # 48 通りは坂の位置を外すと南北の直線が残らない（今の pak256 に 48 通りの停留所は無い）
                self.assertEqual(want - got, {NS} if layout == 48 else set())
                self.assertLessEqual(got, want)
                if layout == 16:  # 隣り合うホーム
                    for r, step in ((EW, (0, 1)), (NS, (1, 0))):
                        self.assertTrue(any(net[p] == r and (p[0] + step[0], p[1] + step[1]) in spots for p in spots), r)
                if layout > 16:
                    self.assertEqual(bends(net, spots)[0], BENDS)  # 斜めの 4 向きに駅がある
                    self.assertEqual({up[p] for p in spots if p in up}, SLOPES1 | SLOPES2 if layout > 48 else set())

    def test_extension_and_landmark_show_every_facing(self):
        items = [item("rail"), item("halt", "building", type="stop")]
        ext = item("e", "building", type="extension", dims="2,1,4")
        fig = figure(ext, items + [ext])
        mine = [c for c in cmds(fig, "ST") if c[3] == "e"]
        self.assertEqual(sorted(c[4] for c in mine), [1, 2, 4, 8])
        line = {p[1] for p in ribis(fig)}
        self.assertEqual(len(line), 1)
        self.assertEqual(sorted(c[2] < min(line) for c in mine), [False, False, True, True])  # 線の両側
        self.assertEqual(sorted((c[1], c[2]) for c in cmds(fig, "ST") if c[3] == "halt"), [(0, max(line)), (max(ribis(fig))[0], max(line))])
        self.assertEqual(checked(fig, "building"), {(c[1], c[2]) for c in mine})
        for layout in (1, 4, 8):
            house = item("h", "building", "", type="res", dims=f"2,2,{layout}")
            fig = figure(house, [house])
            self.assertEqual([c[4] for c in cmds(fig, "HS")], list(range(layout)))
            spots = placed(fig, "HS")
            self.assertEqual(checked(fig, "building"), set(spots))
            for i, a in enumerate(spots):
                for b in spots[i + 1:]:
                    self.assertTrue(abs(a[0] - b[0]) >= 2 or abs(a[1] - b[1]) >= 2, (a, b))

    def test_signal_and_sign_figures_stand_on_every_branch(self):
        road = item("road", waytype="road")
        light = item("light", "roadsign", "road", **{"image__16]": "x"})
        fig = figure(light, [road, light])
        net = ribis(fig)
        self.assertEqual(sorted(sorted(net[p]) for p in placed(fig, "SG")), sorted(sorted(r) for r in JOINTS))
        self.assertTrue(cross_last(fig, "W", "road"))  # 外周が先、中の 2 本が後
        self.assertEqual(checked(fig, "sign"), set(placed(fig, "SG")))
        for single in ("0", "1"):
            sign = item("sign", "roadsign", "road", single_way=single)
            fig = figure(sign, [road, sign])
            net, spots = ribis(fig), placed(fig, "SG")
            center = next(p for p, r in net.items() if r == frozenset(DIRS))
            self.assertEqual({(x - center[0], y - center[1]) for x, y in spots}, set(DIRS))
            self.assertEqual(checked(fig, "sign"), set(spots))
            self.assertEqual(sorted(spots.count(p) for p in set(spots)), [1, 1, 2, 2] if single == "1" else [1, 1, 1, 1])

    def test_harbour_figure_faces_every_side(self):
        for typ, quay in (("habour", False), ("dock", True)):
            port = item("p", "building", "", type=typ)
            fig = figure(port, [port])
            [sea] = cmds(fig, "SEA")
            self.assertEqual(sea[6], quay)
            middle = checkmap.HARBOUR_M + checkmap.HARBOUR_K // 2
            sides = set()
            for x, y in placed(fig, "HT"):
                dx, dy = x - middle, y - middle
                sides.add((0, (dy > 0) - (dy < 0)) if abs(dy) > abs(dx) else ((dx > 0) - (dx < 0), 0))
            self.assertEqual(sides, set(DIRS))
            self.assertEqual(checked(fig, "building"), set(placed(fig, "HT")))

    def test_mixed_tunnels_show_both_mouths_of_every_tunnel(self):
        items = [item("a", "tunnel"), item("b", "tunnel")]
        for mix, faces in zip(checkmap.mix_items(items), ({F.NORTH2, F.SOUTH2}, {F.EAST2, F.WEST2})):
            fig = figure(mix, items)
            up = slopes(fig)
            got = sorted((c[3], up[(c[1], c[2])]) for c in fig.checks if c[0] == "tunnel")
            self.assertEqual(got, sorted((n, face) for n in ("a", "a", "b") for face in faces))

    def test_every_figure_of_this_pak_places_and_reads_things(self):
        with tempfile.TemporaryDirectory() as d:
            items = checkmap.read_items(checkmap.stage_dats(checkmap.ROOT, d))
        count = 0
        for i in items + checkmap.mix_items(items):
            if i["obj"] in checkmap.EXCLUDED:
                continue
            figures = checkmap.figure_items(i, items)
            if figures is None:  # 図にしないのは、この種類と、車庫を足す格納庫（_bay）だけ
                bay = any(o["type"] == "depot" and o["name"] == i["name"] + "_bay" for o in items)
                self.assertTrue(i["obj"] in ("vehicle", "factory", "tree", "ground_obj", "citycar") or bay, i["name"])
                continue
            for _, fig, why in figures:
                with self.subTest(i["name"]):
                    if why and "_crossing_gate_" in i["name"]:  # 年代設定の無い地図では今の姿が出るので置かない（#1676）
                        self.assertIn("年代設定の無い地図では", why)
                        continue
                    self.assertIsNone(why)
                    self.assertTrue(fig.cmds and fig.checks)
                    read = {(c[1], c[2]) for c in fig.checks}
                    inside = {c[0] for c in fig.checks} <= {"uway", "upower"}  # 中を読む図は、坑口でなく中を読む
                    for c in cmds(fig, "ST", "DP", "HS", "SG", "HT", *(() if inside else ("T",))):
                        if not (c[0] == "ST" and c[3] != i["name"]):  # 付属の建物の付属先は読まない
                            self.assertIn((c[1], c[2]), read, c)
                    mine = [c[3] for c in cmds(fig, "DP", "HS", "SG", "ST", "HT")] + [c[5] for c in cmds(fig, "B")]
                    mine += [c[3] for c in cmds(fig, "T")] + [c[5] for c in cmds(fig, "W", "RV")]
                    if i["obj"] in ("building", "roadsign", "bridge", "tunnel", "way") and not inside:  # 中を読む図が敷くのはトンネル
                        self.assertIn(i["name"], mine)
                    for c in cmds(fig, "B"):
                        self.assertLessEqual({(c[1], c[2]), (c[3], c[4])}, read)
                    for x, y in read:
                        self.assertTrue(0 <= x < fig.w and 0 <= y < fig.h, (x, y))
                    count += 1
        self.assertGreater(count, 200)


def vehicle(name, payload=0, power=0, prev=(), nxt=()):
    keys = {"payload": str(payload), "power": str(power)}
    keys.update({f"constraint__prev][{i}]": v for i, v in enumerate(prev)})
    keys.update({f"constraint__next][{i}]": v for i, v in enumerate(nxt)})
    return item(name, "vehicle", "track", **keys)


class ConsistTest(unittest.TestCase):
    def names(self, v, pool):
        out = checkmap.consist(v, pool)
        return out and [x["name"] for x in out]

    def test_wagon_gets_engine_and_engine_gets_wagon(self):
        loco, wagon = vehicle("loco", power=100), vehicle("wagon", payload=10)
        self.assertEqual(self.names(wagon, [loco, wagon]), ["loco", "wagon"])
        self.assertEqual(self.names(loco, [loco, wagon]), ["loco", "wagon"])

    def test_required_partners_end_the_train(self):
        lead = vehicle("lead", 10, 100, prev=["none"], nxt=["mid"])
        mid = vehicle("mid", 10, 100, prev=["lead", "mid"], nxt=["mid", "tail"])
        tail = vehicle("tail", 10, 100, prev=["mid"], nxt=["none"])
        for v in (lead, mid, tail):
            self.assertEqual(self.names(v, [lead, mid, tail]), ["lead", "mid", "tail"])

    def test_impossible_consist(self):
        self.assertIsNone(self.names(vehicle("lonely", 10, 100, nxt=["missing"]), []))


class OutputTest(unittest.TestCase):
    def test_overview_centers_cover_the_range(self):
        x2, y2 = 500, 200
        centers = checkmap.tiles(x2, y2)
        half = checkmap.OVERVIEW_STEP // 2
        for x in range(0, x2 + 1, 10):
            for y in range(0, y2 + 1, 10):
                self.assertTrue(any(abs((x - y) - (cx - cy)) <= half + 8 and abs((x + y) - (cx + cy)) <= half + 8
                                    for cx, cy in centers), (x, y))

    def test_views_show_whole_cells(self):
        """画面 1 枚の升は、撮る位置と拡大率で、どの角も道具の帯と下の帯の間に来る。"""
        cell = lambda x, w, h: dict(x=x, y=10, w=w, h=h, section="01")
        rows = [cell(20 + 12 * i, 10, 8) for i in range(4)] + [cell(80, 40, 40), dict(cell(130, 3, 8), call=checkmap.F.Figure())]
        shown = []
        for chunk, _ in checkmap.views(rows):
            x, y, zoom = checkmap.shot_view(chunk)
            num, den = game.ZOOM_RATIOS[zoom]
            r = game.TILE_RASTER * num // den
            sx, sy = game.jump_center(zoom)
            for c in chunk:
                shown.append(c)
                w, h = checkmap.box(c)
                x0, y0, s = c["x"], c["y"], int("call" in c)
                x1, y1 = x0 + s + w - 1, y0 + s + h - 1
                for i, j in ((x0, y0), (x1, y0), (x0, y1), (x1, y1)):
                    px, py = sx + ((i - x) - (j - y)) * r // 2, sy + ((i - x) + (j - y)) * r // 4
                    self.assertTrue(0 <= px <= 1600 and 58 <= py <= 878, (chunk, zoom, px, py))
        self.assertEqual(shown, rows)

    def test_parse_figures(self):
        text = ("ok 3 cells\nC i1 rail 3/4|way 2,2: way -（build_way rail: ）\nC i2 road 0/4|way 0,0: way -\n"
                "C i3 wire#electric 1/2|electric 3,0: not electrified\n")
        ng, shape = checkmap.parse_figures(text, 3, {"i1", "i2", "i3"})
        self.assertEqual(ng, {"i2": "way 0,0: way -", "i3": "electric 3,0: not electrified"})
        strict, none = checkmap.parse_figures(text, 3)
        self.assertEqual((sorted(strict), none), (["i1", "i2", "i3"], {}))
        self.assertEqual(shape, {"i1": "一部（3/4）|way 2,2: way -（build_way rail: 道ができない）"})
        with self.assertRaises(ValueError):
            checkmap.parse_figures("ok 2 cells\n", 3)

    def test_mixed_tunnel_mouths(self):
        items = base_items() + [item("b_tunnel", "tunnel"), item("a_tunnel", "tunnel", "road")]
        rows = checkmap.layout(checkmap.sections(items, {}), items)
        ns, ew = [r for r in rows if r["item"]["obj"] == checkmap.MIX]
        self.assertEqual(ns["item"]["tunnels"], ["a_tunnel", "a_tunnel", "b_tunnel"])
        self.assertEqual((ns["call"].w, ns["call"].h), (3, 3))
        self.assertEqual([(c[1], c[2]) for c in ew["call"].cmds if c[0] == "T"], [(0, 0), (0, 1), (0, 2)])

    def test_tunnel_only_way_is_shown_inside_its_tunnel(self):
        """system_type 64 の道は検証マップで地上に敷かず、way: で使うトンネルを掘って中を見る（#1383）。名前では分けない。"""
        only = item("hidden", waytype="power", system_type="64")
        tunnel = item("any_tunnel", "tunnel", "power", way="hidden")
        [(variant, fig, why)] = checkmap.plan_item(only, base_items() + [only, tunnel])
        self.assertEqual((variant, why), (checkmap.UNDERGROUND, None))
        self.assertEqual([c[0] for c in fig.cmds if c[0] in ("W", "T")], ["T", "T"])
        self.assertEqual([c[0] for c in fig.checks], ["upower", "upower"])
        [(_, fig, why)] = checkmap.plan_item(only, base_items() + [only])
        self.assertIsNone(fig)
        self.assertIn("トンネルが無い", why)

    def test_tunnel_and_bridge_figures_follow_the_art(self):
        """3 本並べた坑口と 2 段の橋は、その絵（dat のキー）を持つ物にだけ敷く。"""
        plain, three = item("t1", "tunnel"), item("t3", "tunnel", **{"backimage[nl][0]": "x"})
        low = item("b1", "bridge", pillar_distance="2")
        high = item("b2", "bridge", pillar_distance="2", **{"backstart2[n][0]": "x"})
        items = base_items() + [plain, three, low, high]
        count = lambda it, op: sum(c[0] == op for c in figure(it, items).cmds)
        self.assertGreater(count(three, "T"), count(plain, "T"))
        self.assertEqual(count(high, "B"), count(low, "B") + 1)

    def test_figure_code_places_cells(self):
        items = base_items()
        rows = checkmap.layout(checkmap.sections(items, {}), items)
        r = next(r for r in rows if r["item"]["name"] == "rail")
        with open(checkmap.LAY_NUT, encoding="utf-8") as f:
            code = checkmap.figure_code(f.read(), [("i0", r)], checkmap.SNOW_DX)
        self.assertIn(f'local CELLS = [["i0",{r["x"] + 1 + checkmap.SNOW_DX},{r["y"] + 1},', code)

    def test_parse_output(self):
        ng, shape, ids = checkmap.parse_output("NG i1|desc が無い\nSHAPE i2|直線だけ|x\nID i3|7\ndone")
        self.assertEqual((ng, shape, ids), ({"i1": "desc が無い"}, {"i2": "直線だけ|x"}, {"i3": "7"}))
        with self.assertRaises(ValueError):
            checkmap.parse_output("Call function failed")

    def test_crossing_log(self):
        line = "ERROR: crossing_t::finish_rd:\tway/ground missing at {},{} => ignore\n"
        self.assertEqual(checkmap.check_crossing_log(line.format(1, 2) + line.format(3, 4), [(1, 2), (3, 4)]), [])
        for text in (line.format(1, 2), line.format(1, 2) * 2, line.format(1, 2) + line.format(9, 9),
                     line.format(1, 2) + line.format(3, 4) + "disjoint diagonal legs\n",
                     line.format(1, 2) + line.format(3, 4) + "requested for waytypes\n"):
            self.assertTrue(checkmap.check_crossing_log(text, [(1, 2), (3, 4)]), text)

    def test_compare_finds_lost_things_but_not_new_trees(self):
        rows = [dict(no="01-01", item={"obj": "citycar"})]
        before = ({"i0@8": ["8,10,0,way,rail", "8,10,0,tree,oak"]}, {"i0@8": 1}, {"3": (1, 2, False)})
        grown = ({"i0@8": ["8,10,0,way,rail", "8,10,0,tree,oak", "9,10,0,tree,oak"]}, {"i0@8": 1}, {"3": (1, 2, False)})
        self.assertEqual(checkmap.compare(rows, before, grown), [])
        lost = ({"i0@8": ["8,10,0,tree,oak"]}, {"i0@8": 0}, {})
        self.assertEqual(len(checkmap.compare(rows, before, lost)), 3)

    def test_harbour_is_read_down_to_the_sea(self):
        quay = item("quay", "building", "", type="dock")
        self.assertIn('snap("i0@8", 8, 11, 23, 25);', checkmap.cell_query([("i0", dict(x=8, y=10, w=16, h=16, item=quay))]))

    def test_lists_report_missing_and_excluded(self):
        items = base_items()
        rows = checkmap.layout(checkmap.sections(items, {}), items)
        with tempfile.TemporaryDirectory() as d:
            bad = checkmap.write_lists(d, rows, {}, {}, {("i0", "温暖"): "desc が無い"}, {}, items, ["条件"], ["食い違いの文"])
            self.assertEqual(bad, 1)
            with open(os.path.join(d, "missing.tsv"), encoding="utf-8") as f:
                self.assertIn("温暖: desc が無い", f.read())
            with open(os.path.join(d, "index.md"), encoding="utf-8") as f:
                text = f.read()
            self.assertIn("食い違いの文", text)
            self.assertIn("| symbol | 1 |", text)

    def test_failed_combo_is_reported_as_missing(self):
        items = base_items()
        rows = checkmap.layout(checkmap.sections(items, {}), items)
        with tempfile.TemporaryDirectory() as d:
            bad = checkmap.write_lists(d, rows, {}, {}, {("combo2", "降雪"): "橋が無い"}, {}, items, ["条件"])
            self.assertEqual(bad, 1)
            with open(os.path.join(d, "missing.tsv"), encoding="utf-8") as f:
                self.assertIn("降雪: 橋が無い", f.read())


class ZipTest(unittest.TestCase):
    VERSION = "v9.8.7"
    SVE = "pak256_checkmap_v9_8_7.sve"

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.out, self.dist = os.path.join(tmp.name, "out"), os.path.join(tmp.name, "dist")
        os.makedirs(os.path.join(self.out, "shots"))
        items = base_items()
        self.items, self.rows = items, checkmap.layout(checkmap.sections(items, {}), items)
        self.lists()
        for name in (self.SVE, "simu.log", os.path.join("shots", "overview.png")):
            self.write(name, "x")

    def lists(self, ng=None, problems=()):
        checkmap.write_lists(self.out, self.rows, {}, {}, ng or {}, {}, self.items, ["条件"], problems)

    def write(self, name, text):
        with open(os.path.join(self.out, name), "w", encoding="utf-8") as f:
            f.write(text)

    def pack(self):
        return checkmap.pack_zip(self.out, self.VERSION, self.dist)

    def fails(self, word):
        with self.assertRaisesRegex(ValueError, word):
            self.pack()
        self.assertFalse(os.path.exists(os.path.join(self.dist, f"pak256-{self.VERSION}-checkmap.zip")))

    def test_zip_holds_only_the_three_files(self):
        path = self.pack()
        self.assertEqual(os.path.basename(path), "pak256-v9.8.7-checkmap.zip")
        with zipfile.ZipFile(path) as z:
            self.assertEqual(z.namelist(), [self.SVE, "index.md", "index.tsv"])
            for name in z.namelist():
                with open(os.path.join(self.out, name), "rb") as f:
                    self.assertEqual(z.read(name), f.read(), name)

    def test_stops_when_a_file_is_missing(self):
        for name in (self.SVE, "index.md", "index.tsv", "missing.tsv"):
            path = os.path.join(self.out, name)
            os.rename(path, path + ".bak")
            self.fails(name)
            os.rename(path + ".bak", path)

    def test_stops_with_two_saves(self):
        self.write("pak256_checkmap_v9_8_6.sve", "x")
        self.fails("保存データが 2 個")

    def test_stops_with_missing_things_and_removes_the_old_zip(self):
        self.pack()
        self.lists(ng={("i0", "温暖"): "desc が無い"})
        self.fails("置けなかった物が 1 件")

    def test_stops_with_problems_after_reload(self):
        self.lists(problems=["食い違いの文"])
        self.fails("食い違い")

    def test_zip_option_needs_no_game(self):
        argv = ["checkmap.py", "--zip", "--version", self.VERSION]
        with mock.patch.object(sys, "argv", argv), mock.patch.object(checkmap, "pack_zip", side_effect=ValueError("無い")) as pack, \
                mock.patch.object(checkmap.game, "Game", side_effect=AssertionError("起動した")):
            with self.assertRaises(SystemExit) as ex:
                checkmap.main()
        self.assertIn("zip を作らない", ex.exception.code)
        self.assertEqual(pack.call_args.args, (os.path.join(checkmap.ROOT, "work", "checkmap", self.VERSION), self.VERSION))
        with mock.patch.object(sys, "argv", argv), mock.patch.object(checkmap, "pack_zip", return_value=checkmap.ROOT):
            self.assertEqual(checkmap.main(), 0)


class CheckZipTest(unittest.TestCase):
    VERSION = "v9.8.7"
    SVE = "pak256_checkmap_v9_8_7.sve"
    # 本物の名前やパスを書かない。作り物の語を渡して確かめる
    WORDS = [("ユーザー名", "taro_dummy"), ("検証環境", "Q:/dummy/env_folder")]

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.zip, self.dest = os.path.join(tmp.name, "a.zip"), os.path.join(tmp.name, "x")

    def make(self, sve=b"Simutrans 124", md=b"md", tsv=b"tsv", extra=()):
        with zipfile.ZipFile(self.zip, "w") as z:
            for name, data in ((self.SVE, bz2.compress(sve)), ("index.md", md), ("index.tsv", tsv)) + tuple(extra):
                z.writestr(name, data)

    def check(self):
        return checkmap.check_zip(self.zip, self.VERSION, self.dest, self.WORDS)

    def test_clean_zip_has_no_problem(self):
        self.make()
        self.assertEqual(self.check(), [])

    def test_finds_names_and_paths_in_every_file(self):
        for kwargs, file in ((dict(sve=b"Simutrans Q:\\dummy\\env_folder\\save"), self.SVE),
                             (dict(md=b"by TARO_DUMMY"), "index.md"),
                             (dict(tsv="C:\\Users\\someone\\x".encode()), "index.tsv"),
                             (dict(tsv=b"/home/someone/x"), "index.tsv"),
                             (dict(tsv=b"D:/Users/someone"), "index.tsv")):
            self.make(**kwargs)
            problems = self.check()
            self.assertTrue(problems and all(p.startswith(file) for p in problems), (kwargs, problems))

    def test_each_form_is_found(self):
        self.assertEqual([k for k, _ in checkmap.private_hits(b"D:/Users/someone", [])], ["ユーザーのフォルダ"])
        self.assertTrue(checkmap.private_hits("名前は太郎".encode("cp932"), [("ユーザー名", "太郎")]))
        self.assertEqual(checkmap.unpack_save(gzip.compress(b"abc taro_dummy")), b"abc taro_dummy")

    def test_rejects_other_contents_and_unknown_compression(self):
        self.make(extra=(("simu.log", b"x"),))
        with self.assertRaisesRegex(ValueError, "3 つと違う"):
            self.check()
        with zipfile.ZipFile(self.zip, "w") as z:
            for name in (self.SVE, "index.md", "index.tsv"):
                z.writestr(name, b"(\xb5/\xfd\x00")
        with self.assertRaisesRegex(ValueError, "圧縮の形"):
            self.check()

    def test_words_come_from_the_running_environment(self):
        with mock.patch.object(checkmap.getpass, "getuser", return_value="taro_dummy"):
            words = dict(checkmap.private_words("some/env"))
        self.assertEqual(words["ユーザー名"], "taro_dummy")
        self.assertEqual(words["検証環境"], os.path.abspath("some/env"))
        self.assertEqual(words["リポジトリ"], checkmap.ROOT)
        self.assertEqual(words["ホーム"], os.path.expanduser("~"))

    def test_log_warnings_skip_the_known_crossing_lines(self):
        log = ("ERROR: crossing_t::finish_rd:\tway/ground missing at 1,2 => ignore\nERROR: obj_reader_t:\tfailed\n"
               "Warning: x:\ty\nMessage: ok\n")
        self.assertEqual(len(checkmap.log_warnings(log)), 2)

    def run_main(self, result, **kwargs):
        self.make(**kwargs)
        argv = ["checkmap.py", "--check-zip", "--env", "env", "--port", "1", "--version", self.VERSION]
        with mock.patch.object(sys, "argv", argv), mock.patch.object(checkmap, "zip_path", return_value=self.zip), \
                mock.patch.object(checkmap, "ROOT", os.path.dirname(self.zip)), \
                mock.patch.object(checkmap, "private_words", return_value=self.WORDS), \
                mock.patch.object(checkmap, "open_saved", return_value=result):
            return checkmap.main()

    def test_exit_code(self):
        ok = ((1024, 1024), 90, [])
        self.assertEqual(self.run_main(ok), 0)
        self.assertEqual(self.run_main(ok, md=b"taro_dummy"), 1)
        self.assertEqual(self.run_main(((256, 256), 90, [])), 1)
        self.assertEqual(self.run_main(((1024, 1024), 0, [])), 1)
        self.assertEqual(self.run_main(ok, extra=(("simu.log", b"x"),)), 1)


class ShotSectionsTest(unittest.TestCase):
    def test_crossing_means_every_crossing_section(self):
        items = base_items()
        rows = checkmap.layout(checkmap.sections(items, {("way", "rail"): checkmap.CHANGE_NEW}), items)
        numbers = checkmap.shot_sections(["crossing", "c1"], rows)
        want = sorted({r["section"] for r in rows if r["item"]["obj"] == "crossing" and r["key"] != "changed"})
        self.assertEqual(numbers, want + ["c1"])
        self.assertTrue(want)
        self.assertFalse(checkmap.only_combos(numbers))

    def test_main_accepts_crossing(self):
        self.addCleanup(shutil.rmtree, os.path.join(checkmap.ROOT, "work", "checkmap", "test_crossing"), True)
        argv = ["checkmap.py", "--plan", "--version", "test_crossing", "--shots", "crossing"]
        with mock.patch.object(sys, "argv", argv):
            checkmap.main()  # 番号にならないと「--shots に無い区画の番号」で SystemExit


class DatTest(unittest.TestCase):
    def test_changes(self):
        from PIL import Image
        with tempfile.TemporaryDirectory() as d:
            out = []
            for folder, color in (("old", 1), ("new", 2)):
                os.mkdir(os.path.join(d, folder))
                with open(os.path.join(d, folder, "a.dat"), "w", encoding="utf-8") as f:
                    f.write("obj=tree\nname=a\ncell_size=4\nimage[0]=p.0.1\n---\nobj=tree\nname=b\ncell_size=4\nimage[0]=p.0.0\n")
                im = Image.new("RGBA", (8, 4), (9, 9, 9, 255))
                im.paste((color, 0, 0, 255), (4, 0, 8, 4))  # a が指すセルだけ色が違う
                im.save(os.path.join(d, folder, "p.png"))
                out.append(checkmap.read_items([os.path.join(d, folder)]))
            self.assertEqual(checkmap.changes(out[1], out[0]), {("tree", "a"): checkmap.CHANGE_PIC})
            out[1][1]["keys"]["speed"] = "9"
            self.assertEqual(checkmap.changes(out[1], out[0]),
                             {("tree", "a"): checkmap.CHANGE_PIC, ("tree", "b"): checkmap.CHANGE_DAT})
            self.assertEqual(checkmap.changes(out[1], []), {("tree", "a"): checkmap.CHANGE_NEW, ("tree", "b"): checkmap.CHANGE_NEW})


if __name__ == "__main__":
    unittest.main()
