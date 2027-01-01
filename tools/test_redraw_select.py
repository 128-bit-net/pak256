"""redraw_select.py（redraw_check.py --blender --changed の選び方）の検査。本物のリポジトリのつながりと、仮のリポジトリで確かめる（描かない）。"""
import ast
import contextlib
import io
import os
import sys
import types
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import redraw_check as R  # noqa: E402
import redraw_select as S  # noqa: E402
from test_redraw_check import TempRepo  # noqa: E402

VEHICLE = "objects/vehicle/"
RENDER = {
    "emu_trailer": VEHICLE + "rail/emu_trailer/blender/render_emu_trailer.py",
    "narrow_railcar": VEHICLE + "narrow/railcar/blender/render_railcar.py",
    "airport": "objects/airport/blender/render_airport.py",
    "buildings": "objects/city/town_buildings/blender/render_buildings.py",
    "rail": "objects/station/rail_stops/blender/render_rail.py",
    "depots": "objects/station/depots/blender/render_depots.py",
    "construction": "objects/gui/blender/render_construction.py",
    "grass": "objects/ground/temperate/blender/render_grass.py",
    "tram_stop": "objects/station/tram_stops/blender/render_tram_stop.py",
}
# 描くスクリプト → 必ずつながる物。実行時に開いたファイルの記録と、コードの読みで確かめた物。
# 追い方を壊す（import・文字の定数・INPUTS のどれかを外す）と、ここが落ちる
LINKS = {
    "emu_trailer": (VEHICLE + "rail/emu/blender/parts_emu.py", "tools/blender/run.py", "tools/lights.py"),
    "narrow_railcar": (VEHICLE + "rail/railcar/blender/parts_gen1.py", "tools/blender/run.py"),
    "airport": ("objects/airport/draw_airport_large.py", "objects/airport/pavement.py", "objects/airport/blender/approach_lights.png"),
    "buildings": ("objects/city/town_buildings/blender/ground.py", "objects/city/town_buildings/blender/shop.py"),
    "rail": ("objects/station/monorail_stops/blender/monorail_station.py", "objects/station/monorail_stops/layout.py"),
    "depots": ("infra/rail/dims.json", "infra/rail/pak256_rail_depot/way.json", "tools/icons_config.json", "tools/way_icons.py",
               "objects/station/depots/blender/rail.py"),
    "construction": ("objects/gui/tile_art.py", "objects/ground/temperate/ground_art.py",
                     "objects/ground/temperate/blender/grass_base.png"),
    "grass": ("objects/ground/temperate/blender/grass.py", "tools/blender/post.py"),
    "tram_stop": ("objects/station/blender/stop_sheet.py", "tools/tool_art.py"),
}


def reads_text(path):
    """.py が訳の表を指すか。"text/…"・ja.tab / en.tab の定数か、呼び出し（os.path.join・read_text など）の引数か / の右の "text"。
    名前を組み立てて読む形は Graph につながりが出ないので、定数で見る。"""
    with open(path, encoding="utf-8") as f:
        tree = ast.parse(f.read())
    for node in ast.walk(tree):
        if isinstance(node, ast.Constant) and isinstance(node.value, str):
            value = node.value.replace("\\", "/")
            if value.startswith("text/") or "/text/" in value or value in ("ja.tab", "en.tab"):
                return True
        else:
            args = node.args if isinstance(node, ast.Call) else \
                [node.right] if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Div) else []
            if any(isinstance(a, ast.Constant) and a.value == "text" for a in args):
                return True
    return False


class ReadsTextTest(TempRepo):
    def test_it_finds_the_ways_of_reading_the_translations(self):
        for source, expected in (('open("text/ja.tab")', True), ('os.path.join(ROOT, "text", f"{lang}.tab")', True),
                                 ('os.path.join(ROOT, "ja.tab")', True), ('read_text("text", lang + ".tab")', True),
                                 ('ROOT / "text" / name', True), ('spec["text"]', False), ('open("config/menuconf.tab")', False)):
            with self.subTest(source):
                self.put("x.py", source + "\n")
                self.assertEqual(reads_text(os.path.join(self.root, "x.py")), expected)


class RealGraphTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.files = S.repo_files(R.ROOT)
        cls.graph = S.Graph(R.ROOT, cls.files)
        cls.scripts = R.BLENDER_SCRIPTS

    def test_known_links(self):
        for name, wanted in LINKS.items():
            closure = self.graph.closure(RENDER[name])
            with self.subTest(name):
                self.assertEqual([p for p in wanted if p not in closure], [])

    def pick(self, *changed):
        picked, everything = S.select(self.graph, self.scripts, changed, S.output_files(self.files, self.scripts))
        return set(picked), everything

    def test_every_read_of_the_drawing_scripts_is_traced(self):
        # 追いきれない読み方があるスクリプトは、何を変えてもいつも選ばれる（#1108）。増えたら、場所を名指して落ちる。
        # 直し方: 追える書き方にする（import・sys.path に文字の定数で足す）。直せない所だけ redraw_select.py の KNOWN_CALLS に足す
        found = {f"{p}: {c}" for s in self.scripts for p, c in self.graph.untraced(self.graph.closure(s))}
        if found:  # assertEqual の差分は長いと省かれるので、全部の場所を出す
            self.fail("追いきれない読み方:\n" + "\n".join(sorted(found)))

    def test_common_part_selects_every_script(self):
        for part in ("tools/blender/render.py", "tools/blender/post.py", "tools/blender/run.py"):
            with self.subTest(part):
                self.assertEqual(self.pick(part), (set(self.scripts), []))

    def test_oil_scripts_are_selected_by_what_they_read(self):
        # 追える書き方に直した 5 本は、読む部品・表を変えると選ばれる（#1108）
        oil = "objects/industry/oil_chain/blender/"
        renders = {f"{oil}render_{n}.py" for n in ("oil_field", "refinery", "gas_station_a", "gas_station_b")}
        truck = "objects/vehicle/road/oil_truck/blender/render_oil_truck.py"
        for part, wanted in ((oil + "parts_oil.py", renders),
                             ("objects/industry/wood_chain/blender/parts_furniture.py", renders),
                             ("objects/industry/blender/parts_industry.py", renders),
                             ("objects/industry/industry_art.py", renders),  # 表は render_oil_field が読む。同じ blender/ フォルダなので 4 本
                             ("objects/industry/oil_chain/draw_oil_chain.py", renders),
                             ("objects/vehicle/road/oil_truck/blender/oil_truck.py", {truck})):
            with self.subTest(part):
                # 5 本の中では、読むスクリプトだけを選ぶ（いつも選ぶ形に戻っても落ちる）
                self.assertEqual(self.pick(part)[0] & (renders | {truck}), wanted)

    def test_one_model_does_not_select_every_script(self):
        picked, everything = self.pick(VEHICLE + "rail/emu/blender/parts_emu.py")
        self.assertIn(RENDER["emu_trailer"], picked)
        self.assertLess(len(picked), 10)
        self.assertEqual(everything, [])

    def test_output_png_selects_its_script(self):
        picked, everything = self.pick(VEHICLE + "rail/emu_trailer/emu_trailer.png")
        self.assertIn(RENDER["emu_trailer"], picked)
        self.assertEqual(everything, [])

    def test_untraceable_file_selects_every_script(self):
        picked, everything = self.pick("tools/requirements.txt")
        self.assertEqual(picked, set(self.scripts))
        self.assertIn("tools/requirements.txt", everything[0])

    def test_documents_and_tables_select_nothing(self):
        changed = ("docs/layout.md", "README.md", "objects/goods/goods.yaml", "tools/redraw_check.py", "tools/pick_tests_reads.json")
        picked, everything = S.select(self.graph, self.scripts, changed, S.output_files(self.files, self.scripts))
        self.assertEqual((picked, everything), ({}, []))

    def test_the_real_ci_env_can_be_compared(self):
        # 読めない行を ci.env に足すと、比べられずにいつも全部を描くことになる（#1236）
        with open(os.path.join(R.ROOT, "ci.env"), encoding="utf-8") as f:
            self.assertIn("BPY_VERSION", S.env_values(f.read()))

    def test_files_without_pictures_are_ignored(self):
        for path in ("objects/city/.gitkeep", "tools/checkmap.nut", "tools/checkmap_combo.nut", "tools/town_mix_sets.yaml"):
            self.assertTrue(S.ignored(path), path)
            self.assertEqual(self.pick(path), (set(), []), path)
        for path in ("tools/requirements.txt", "tools/ci/setup_cloud.sh", "tools/ci/setup_makeobj.sh", "tools/other.nut", "ci.env"):
            self.assertFalse(S.ignored(path), path)

    def test_readme_texts_select_nothing(self):
        # 配布の zip に入れる説明の文書は、どの描くスクリプトも読まない（#1697）
        for path in ("tools/left_traffic_readme.txt", "tools/source_readme.txt", "tools/zip_readme.txt"):
            self.assertEqual(self.pick(path), (set(), []), path)

    def test_translations_select_nothing(self):
        # 訳の表と dat だけを変えたら、何も選ばない（#1105・#1108）
        self.assertEqual(self.pick("text/ja.tab", "text/en.tab", "objects/vehicle/rail/emu/emu.dat"), (set(), []))

    def test_translations_do_not_change_what_a_part_selects(self):
        for part in (VEHICLE + "rail/emu/blender/parts_emu.py", "tools/blender/post.py"):
            with self.subTest(part):
                self.assertEqual(self.pick(part, "text/ja.tab", "text/en.tab"), self.pick(part))

    def test_drawing_scripts_do_not_read_the_translations(self):
        # text/ を「読まれていなくても全部を流さない物」にした前提。読むようになったら、IGNORED から外すか、ここで直す
        # make_sounds.py は対象の外（tools/ の全部の .py がつながり、訳を読む検査の check_gauge_names.py が入る。絵は描かない）
        for script in (*self.scripts, *(s for s in R.SCRIPTS if s.startswith("objects/"))):
            closure = self.graph.closure(script)
            with self.subTest(script):
                self.assertEqual([p for p in closure if p.startswith("text/")], [])
                self.assertEqual([p for p in closure if p.endswith(".py") and reads_text(os.path.join(R.ROOT, p))], [])

    def test_every_picture_of_blender_selects_its_script(self):
        # 描くスクリプトが物のフォルダの外や下の階に書く絵も、書くスクリプトを選ぶ
        for png, script in (
                ("objects/signal/rail_signal/rail_signal.png", "objects/signal/blender/render_signals.py"),
                ("objects/station/monorail_stops/monorail_station.png", RENDER["rail"]),
                ("objects/station/wide_stops/wide_train_station.png", RENDER["rail"]),
                ("objects/airport/air_stop/air_stop.png", RENDER["airport"])):
            with self.subTest(png):
                picked, everything = self.pick(png)
                self.assertIn(script, picked)
                self.assertEqual(everything, [])


# 仮のリポジトリの描くスクリプトと、そのつながり
MODEL = "objects/a/blender/model.py"
RENDER_A = "objects/a/blender/render_a.py"
RENDER_B = "objects/b/blender/render_b.py"
FILES = {
    RENDER_A: 'import os\nimport sys\nHERE = os.path.dirname(os.path.abspath(__file__))\n'
              'sys.path.insert(0, os.path.join(HERE, "..", "..", "..", "tools"))\nimport part\n',
    MODEL: 'TEXTURE = "wood.png"\n',
    RENDER_B: 'def draw(name):\n    return open(name + ".txt")\n',
    "tools/part.py": "",
    "tools/unused.py": "",
    "objects/b/name.txt": "x\n",
}


class RealPillowGraphTest(unittest.TestCase):
    """--changed（Blender を使わない側。#1376）の選び方を、本物のつながりで確かめる。"""

    @classmethod
    def setUpClass(cls):
        cls.files = S.repo_files(R.ROOT)
        cls.graph = S.Graph(R.ROOT, cls.files, siblings=False)

    def pick(self, *changed):
        files = sorted(set(self.files) | set(changed))
        picked, everything = S.select(self.graph, R.SCRIPTS, changed, S.pillow_outputs(files, R.SCRIPTS), (), S.PILLOW_IGNORED)
        return set(picked), everything

    def test_every_read_of_the_scripts_is_traced(self):
        # 追いきれない読み方があるスクリプトは、何を変えてもいつも流れて --changed が効かなくなる。増えたら場所を名指して落ちる
        found = {f"{p}: {c}" for s in R.SCRIPTS for p, c in self.graph.untraced(self.graph.closure(s))}
        if found:
            self.fail("追いきれない読み方:\n" + "\n".join(sorted(found)))

    def test_changed_things_select_the_scripts_that_use_them(self):
        ground, gui, river = ("objects/ground/temperate/draw_ground.py", "objects/gui/draw_gui.py", "objects/river/draw_river.py")
        for changed, wanted in (
                ("objects/ground/temperate/ground_art.py", {ground, gui, river}),                      # 共通の部品
                ("config/menuconf.tab", {gui}),                                                        # 読み込む表
                ("objects/signal/rail_signal/rail_signal.png", {"objects/signal/rail_signal/draw_signal.py"}),  # 読み込む素材
                ("objects/power/blender/masts.png", {"objects/power/draw_power.py"}),
                ("objects/ground/Outside/outside.dat", {ground, gui, river}),                          # 出力だけが変わった
                ("sound/pak256_bus.wav", {"tools/make_sounds.py"}),
                ("objects/ground/Outside/outside.png", {ground}),                                      # 出力の PNG だけ
                ("objects/vehicle/water/barge_bulk/barge_bulk.png", {"objects/vehicle/water/draw_ships.py"}),
                ("tools/make_sounds.py", {"tools/make_sounds.py"})):
            with self.subTest(changed):
                picked, everything = self.pick(changed)
                self.assertEqual(everything, [])
                self.assertEqual(picked & wanted, wanted)
                self.assertLess(len(picked), len(R.SCRIPTS))
        picked, _ = self.pick("objects/station/road_stops/bus_stop.yaml")   # コミット済みの表だけ
        self.assertIn("objects/station/road_stops/draw_stops.py", picked)

    def test_untraceable_change_runs_everything(self):
        for changed in ("tools/requirements.txt", "config/simuconf.tab", "new_thing.bin"):
            with self.subTest(changed):
                picked, everything = self.pick(changed)
                self.assertEqual(picked, set(R.SCRIPTS))
                self.assertIn(changed, everything[0])

    def test_documents_and_translations_run_nothing(self):
        self.assertEqual(self.pick("docs/layout.md", "README.md", "text/ja.tab", "site/index.md"), (set(), []))

    def test_scripts_do_not_read_the_translations(self):
        for s in R.SCRIPTS:
            closure = self.graph.closure(s)
            with self.subTest(s):
                self.assertEqual([p for p in closure if p.startswith("text/")], [])


class SelectTest(TempRepo):
    def setUp(self):
        super().setUp()
        for rel, text in FILES.items():
            self.put(rel, text)
        self.put("objects/a/blender/wood.png", "x")
        self.commit()

    def pick(self, *changed, **tables):
        graph = S.Graph(self.root, S.repo_files(self.root) + list(changed), **{"known_calls": {}, "inputs": {}, **tables})
        picked, everything = S.select(graph, (RENDER_A, RENDER_B), changed)
        return picked, everything

    def test_import_and_name_are_followed(self):
        for changed in ("tools/part.py", MODEL, "objects/a/blender/wood.png"):
            with self.subTest(changed):
                picked, everything = self.pick(changed, known_calls={RENDER_B: {"open(name + '.txt')"}})
                self.assertEqual((sorted(picked), everything), ([RENDER_A], []))

    def test_reason_shows_the_chain(self):
        picked, _ = self.pick("objects/a/blender/wood.png", known_calls={RENDER_B: {"open(name + '.txt')"}})
        self.assertIn("objects/a/blender/wood.png ← objects/a/blender/model.py（名前 'wood.png'）", picked[RENDER_A][0])

    def test_unknown_read_is_always_selected(self):
        picked, _ = self.pick("tools/unused.py")
        self.assertEqual(list(picked), [RENDER_B])
        self.assertIn("追いきれない読み方", picked[RENDER_B][0])

    def test_inputs_table_links_assembled_names(self):
        picked, everything = self.pick("objects/b/name.txt", known_calls={RENDER_B: {"open(name + '.txt')"}},
                                       inputs={RENDER_B: ("objects/b/*.txt",)})
        self.assertEqual((list(picked), everything), ([RENDER_B], []))
        # INPUTS を外すと、読むスクリプトを追えないので全部
        picked, everything = self.pick("objects/b/name.txt", known_calls={RENDER_B: {"open(name + '.txt')"}})
        self.assertEqual(len(picked), 2)
        self.assertEqual(len(everything), 1)

    def test_uncomputable_sys_path_is_always_selected(self):
        self.put(RENDER_A, "import os, sys\nsys.path.insert(0, os.environ['X'])\n")
        picked, _ = self.pick("tools/unused.py", known_calls={RENDER_B: {"open(name + '.txt')"}})
        self.assertEqual(list(picked), [RENDER_A])

    def test_deleted_file_is_still_followed(self):
        os.remove(os.path.join(self.root, "tools", "part.py"))
        picked, _ = self.pick("tools/part.py", known_calls={RENDER_B: {"open(name + '.txt')"}})
        self.assertEqual(list(picked), [RENDER_A])

    def test_unmapped_picture_selects_every_script(self):
        self.put("objects/a/blender/unread.png", "x")
        picked, everything = self.pick("objects/a/blender/unread.png", known_calls={RENDER_B: {"open(name + '.txt')"}})
        self.assertEqual((len(picked), len(everything)), (2, 1))

    def test_assembled_model_name_from_another_folder_is_always_selected(self):
        self.put(RENDER_A, 'import os\nOTHER = os.path.join("objects", "b")\ndef draw(k):\n    return os.path.join(OTHER, f"{k}.py")\n')
        picked, _ = self.pick("tools/unused.py", known_calls={RENDER_B: {"open(name + '.txt')"}})
        self.assertEqual(list(picked), [RENDER_A])

    def test_method_name_does_not_hide_the_builtin_read(self):
        self.put(RENDER_A, "class C:\n    def open(self):\n        pass\nopen('x' + 'y')\n")
        picked, _ = self.pick("tools/unused.py", known_calls={RENDER_B: {"open(name + '.txt')"}})
        self.assertEqual(list(picked), [RENDER_A])

    def test_same_name_in_another_folder_is_followed(self):
        self.put(RENDER_A, "NAME = 'render_a.py'\n")
        self.put("objects/b/blender/render_a.py", "")
        graph = S.Graph(self.root, S.repo_files(self.root), known_calls={}, inputs={})
        self.assertIn("objects/b/blender/render_a.py", graph.closure(RENDER_A))

    def test_call_of_a_local_function_is_not_a_read(self):
        self.put(RENDER_A, "def load(k):\n    return k\nload('x')\n")
        picked, _ = self.pick("tools/unused.py", known_calls={RENDER_B: {"open(name + '.txt')"}})
        self.assertEqual(list(picked), [])

    def test_table_value_change_is_a_width_change(self):
        self.put("tools/redraw_check.py", "NEAR_EXCEPTIONS = {\n    'a': (1,),\n}\n")
        self.commit()
        self.put("tools/redraw_check.py", "NEAR_EXCEPTIONS = {\n    'a': (2,),\n}\n")
        self.assertTrue(S.widths_changed(self.root, "HEAD"))

    def test_changed_files_include_uncommitted_new_and_deleted(self):
        self.put(MODEL, "TEXTURE = None\n")
        self.put("objects/a/blender/new.py", "")
        os.remove(os.path.join(self.root, "tools", "unused.py"))
        base, changed = S.changed_files(self.root, "HEAD")
        self.assertEqual(changed, ["objects/a/blender/model.py", "objects/a/blender/new.py", "tools/unused.py"])

    def test_widths_changed(self):
        self.put("tools/redraw_check.py", "NEAR_MAX = 160  # a\n")
        self.commit()
        self.put("tools/redraw_check.py", "NEAR_MAX = 160  # b\nother = 1\n")
        self.assertFalse(S.widths_changed(self.root, "HEAD"))
        self.put("tools/redraw_check.py", "NEAR_MAX = 170\n")
        self.assertTrue(S.widths_changed(self.root, "HEAD"))


class KindTest(unittest.TestCase):
    """街の建物を種ごとに選ぶ（#1096）。本物のつながりで確かめる。"""
    DIR = "objects/city/town_buildings/"

    @classmethod
    def setUpClass(cls):
        cls.graph = S.Graph(R.ROOT, S.repo_files(R.ROOT))
        cls.script = RENDER["buildings"]
        cls.keys = R.split_keys(R.ROOT, cls.script)

    def kinds(self, *changed, **kw):
        return S.pick_kinds(self.graph, self.script, self.keys, changed, **kw)

    def test_one_model_or_picture_selects_only_that_kind(self):
        self.assertEqual(self.kinds(self.DIR + "blender/shop.py"), ["shop"])
        self.assertEqual(self.kinds(self.DIR + "office.png", self.DIR + "blender/factory.py"), ["office", "factory"])
        # 敷地の部品（site_apartment_2.py。#1068）が寸法を読むモデルは、足元が共通なので全部
        self.assertEqual(self.kinds(self.DIR + "blender/apartment.py"), list(self.keys))

    def test_model_read_by_a_yard_selects_every_kind(self):
        # row_house は house_small と house_wide が読み、house_wide は足元（site_house_wide.py。#1120）が読むので、全部
        self.assertEqual(self.kinds(self.DIR + "blender/row_house.py"), list(self.keys))

    def test_model_read_only_by_another_model_selects_the_two(self):
        # 足元を経ない 2 モデル（本物のつながりには無いので、作り物で確かめる）
        class Fake:
            modules = {self.DIR + "blender/a.py": types.SimpleNamespace(imports={"b"}),
                       self.DIR + "blender/b.py": types.SimpleNamespace(imports=set())}

            def closure(self, script):
                return {script, *self.modules}

            def untraced(self, closure):
                return []

        keys = ["a", "b", "c"]
        picked = S.pick_kinds(Fake(), self.DIR + "blender/render_x.py", keys, [self.DIR + "blender/b.py"])
        self.assertEqual(picked, ["a", "b"])

    def test_common_parts_select_every_kind(self):
        for part in (self.DIR + "blender/ground.py", self.DIR + "blender/turns.py", self.DIR + "blender/parts.py",
                     self.DIR + "blender/render_buildings.py", "tools/blender/render.py", "tools/greys.py"):
            with self.subTest(part):
                self.assertEqual(self.kinds(part, self.DIR + "blender/shop.py"), list(self.keys))

    def test_untraceable_read_selects_every_kind(self):
        with mock.patch.object(self.graph, "untraced", return_value=[("x.py", "open(p)")]):
            self.assertEqual(self.kinds(self.DIR + "blender/shop.py"), list(self.keys))

    def test_ground_loads_only_the_model_of_its_own_kind(self):
        """pick_kinds は import だけを追う。足元が別の種のモデルを load() で読むようになったら、ここで落ちる。"""
        with open(os.path.join(R.ROOT, self.DIR, "blender", "ground.py"), encoding="utf-8") as f:
            tree = ast.parse(f.read())
        seen = 0
        for fn in (n for n in tree.body if isinstance(n, ast.FunctionDef)):
            for node in ast.walk(fn):
                if isinstance(node, ast.Call) and getattr(node.func, "id", "") == "load" and isinstance(node.args[0], ast.Constant):
                    seen += 1
                    self.assertTrue(fn.name == node.args[0].value or fn.name.startswith(node.args[0].value + "_"), fn.name)
        self.assertGreater(seen, 0)

    def test_doubt_selects_every_kind(self):
        self.assertEqual(self.kinds(self.DIR + "blender/shop.py", everything=["追えない"]), list(self.keys))


class CiEnvTest(TempRepo):
    """ci.env は中身を比べる（#1236）。"""

    ENV = "# 道具の版\nMAKEOBJ_TAG=125.0\nPYTHON_VERSION=3.12\nBPY_VERSION=4.5.16\nDOCS_LINT_REF=v1.1.0\nNODE_VERSION=22\nOTRP_TAG=v1\nOTRP_COMMIT=aa\nOTRP_LINUX_SHA256=bb\n"

    def setUp(self):
        super().setUp()
        self.put(RENDER_A, "")
        self.put(RENDER_B, "")
        self.put("tools/redraw_check.py", "NEAR_MAX = 160\n")
        self.put("ci.env", self.ENV)
        self.commit()

    def picked(self, source):
        self.put("ci.env", source)
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            return R.pick_changed(self.root, (RENDER_A, RENDER_B), "HEAD")

    def test_otrp_values_select_nothing(self):
        source = self.ENV.replace("=v1\n", "=v2\n").replace("=aa", "=cc").replace("=bb", "=dd")
        self.assertEqual(self.picked(source), [])

    def test_comments_and_blank_lines_select_nothing(self):
        self.assertEqual(self.picked("# 書き直した\n\n" + self.ENV + "  # BPY_VERSION=9\n"), [])

    def test_values_that_do_not_draw_select_nothing(self):
        source = self.ENV.replace("125.0", "126.0").replace("v1.1.0", "v1.2.0").replace("22", "24")
        self.assertEqual(self.picked(source + "MAKEOBJ_FALLBACK_URL=https://example.com/a%20b.zip\n"), [])

    def test_bpy_version_selects_everything(self):
        self.assertEqual(self.picked(self.ENV.replace("4.5.16", "4.5.17")), [RENDER_A, RENDER_B])

    def test_doubt_selects_everything(self):
        for source in (self.ENV.replace("3.12", "3.13"), self.ENV + "NEW_VERSION=1\n", self.ENV.replace("BPY_VERSION=4.5.16\n", ""),
                       self.ENV + "export BPY_VERSION=5\n", self.ENV + "MAKEOBJ_TAG=1;BPY_VERSION=5\n",
                       self.ENV.replace("4.5.16", "4.5.16 # x"), self.ENV + "NODE_VERSION=\"22\n"):
            with self.subTest(source=source):
                self.assertEqual(self.picked(source), [RENDER_A, RENDER_B])

    def test_new_or_deleted_file_selects_everything(self):
        os.remove(os.path.join(self.root, "ci.env"))
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(R.pick_changed(self.root, (RENDER_A, RENDER_B), "HEAD"), [RENDER_A, RENDER_B])


class ContentTest(TempRepo):
    """中身が同じ .py と requirements.txt は、変わっていないと数える（#1396）。"""

    REQUIREMENTS = "# 部品\nPyYAML==6.0.4\n\n# 絵\nPillow==13.0.0\n"
    MODEL = '"""説明。"""\n\n\ndef build(v):\n    """形。"""\n    return v + 1  # 足す\n'

    def setUp(self):
        super().setUp()
        self.put(RENDER_A, self.MODEL)
        self.put(RENDER_B, "")
        self.put("tools/redraw_check.py", "NEAR_MAX = 160\n")
        self.put("tools/requirements.txt", self.REQUIREMENTS)
        self.commit()

    def picked(self, path, source):
        self.put(path, source)
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            return R.pick_changed(self.root, (RENDER_A, RENDER_B), "HEAD")

    def test_comments_in_requirements_select_nothing(self):
        self.assertEqual(self.picked("tools/requirements.txt", "# 書き直した\nPyYAML==6.0.4\nPillow==13.0.0\n\n\n"), [])

    def test_comments_and_docstrings_in_py_select_nothing(self):
        source = '# 頭\n"""別の説明。"""\ndef build(v):\n    """別の形。\n\n    2 行目。"""\n\n    return v + 1\n'
        self.assertEqual(self.picked(RENDER_A, source), [])

    def test_version_change_in_requirements_selects_everything(self):
        source = self.REQUIREMENTS.replace("13.0.0", "13.0.1")
        self.assertEqual(self.picked("tools/requirements.txt", source), [RENDER_A, RENDER_B])

    def test_doubt_in_requirements_selects_everything(self):
        for source in (self.REQUIREMENTS + "numpy==2.5.3\n", self.REQUIREMENTS.replace("Pillow==13.0.0\n", ""),
                       self.REQUIREMENTS.replace("13.0.0", "13.0.0 # x"), self.REQUIREMENTS.replace("6.0.4", "6.0.4 \\")):
            with self.subTest(source=source):
                self.assertEqual(self.picked("tools/requirements.txt", source), [RENDER_A, RENDER_B])

    def test_code_changes_in_py_select_the_script(self):
        for source in (self.MODEL.replace("v + 1", "v + 2"), self.MODEL.replace('    """形。"""\n', ""),
                       self.MODEL.replace("# 足す", "+ 0"), self.MODEL + "(\n"):
            with self.subTest(source=source):
                self.assertEqual(self.picked(RENDER_A, source), [RENDER_A])

    def test_continuation_in_requirements_is_not_compared(self):
        source = "PyYAML==6.0.4 \\\n    --hash=x\n"
        self.put("tools/requirements.txt", source)
        self.commit()
        self.assertEqual(self.picked("tools/requirements.txt", "# x\n" + source), [RENDER_A, RENDER_B])

    def test_broken_py_is_not_the_same(self):
        self.put(RENDER_A, "(\n")
        self.commit()
        self.assertFalse(S.content_same(self.root, "HEAD", RENDER_A, S.code_shape))

    def test_comment_in_one_kind_does_not_select_the_kind(self):
        split = "objects/city/town_buildings/blender/render_buildings.py"
        folder = os.path.dirname(split)
        self.put(split, 'KEYS = ("house", "shop")\n')
        for key in ("house", "shop"):
            self.put(f"{folder}/{key}.py", "x = 1\n")
            self.put(f"{os.path.dirname(folder)}/{key}.png", "old")
        self.commit()
        self.put(f"{folder}/shop.py", "# x\nx = 1\n")
        self.put(f"{os.path.dirname(folder)}/house.png", "new")
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            got = R.pick_changed(self.root, (split,), "HEAD")
        self.assertEqual(got, [f"{split}:house"], out.getvalue())

    def test_new_requirements_selects_everything(self):
        os.remove(os.path.join(self.root, "tools/requirements.txt"))
        self.commit()
        self.assertEqual(self.picked("tools/requirements.txt", self.REQUIREMENTS), [RENDER_A, RENDER_B])

    def test_deleted_requirements_selects_everything(self):
        os.remove(os.path.join(self.root, "tools/requirements.txt"))
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(R.pick_changed(self.root, (RENDER_A, RENDER_B), "HEAD"), [RENDER_A, RENDER_B])


class CommandTest(TempRepo):
    """redraw_check.py --blender --changed の流し方。"""

    def setUp(self):
        super().setUp()
        self.put(RENDER_A, "")
        self.put(RENDER_B, "")
        self.put("tools/redraw_check.py", "NEAR_MAX = 160\n")
        self.commit()
        self.drawn = []

    def run_changed(self, **kw):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = R.check_blender(self.root, (RENDER_A, RENDER_B), changed=True, base="HEAD",
                                   render=lambda root, script: self.drawn.append(script) or 0, **kw)
        return code, out.getvalue()

    def test_draws_only_the_changed_one(self):
        self.put(RENDER_A, "x = 1\n")
        code, out = self.run_changed()
        self.assertEqual((code, self.drawn), (0, [RENDER_A]))
        self.assertIn("1 本を選んだ・1 本は選ばない", out)

    def test_list_draws_nothing(self):
        self.put(RENDER_A, "x = 1\n")
        code, out = self.run_changed(list_only=True)
        self.assertEqual((code, self.drawn), (0, []))
        self.assertIn(f"選んだ: {RENDER_A}", out)

    def test_width_change_draws_everything(self):
        self.put("tools/redraw_check.py", "NEAR_MAX = 170\n")
        code, out = self.run_changed(list_only=True)
        self.assertIn("全部の 2 本を選ぶ", out)

    def test_nothing_to_draw(self):
        code, out = self.run_changed()
        self.assertEqual((code, self.drawn), (0, []))
        self.assertIn("描き直す物は無い", out)

    def test_arguments(self):
        self.assertTrue(R.parse_blender_args(["--changed", "--base", "abc", "--list"])["changed"])
        self.assertIsNone(R.parse_blender_args(["--base", "abc"]))
        self.assertIsNone(R.parse_blender_args(["--changed", "emu"]))
        self.assertIsNone(R.parse_blender_args(["--changed", "--base"]))


if __name__ == "__main__":
    unittest.main()
