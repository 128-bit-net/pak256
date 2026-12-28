"""--pak（入れる pak のフォルダ。#170）と、vehicle_check/ の道具の引数（launch.py）が Game に渡る値の検査。ゲームは起動しない。"""
import glob
import importlib.util
import os
import sys
import unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import game  # noqa: E402
import tree_check  # noqa: E402
from test_game import Base, put  # noqa: E402

CHECK = os.path.join(HERE, "vehicle_check")
sys.path.insert(0, CHECK)
import launch  # noqa: E402
# ゲームを起動する道具。river_run.py は起動せず、game.py --interactive で開いたゲームへ流すだけ
LAUNCHERS = ("run", "rail_run", "rail_curve_run", "air_run", "monorail_run", "narrow_run", "wide_run", "tram_run", "freight_run", "wood_run", "platform_short_run", "slope_run")
RIGHT_BY_DEFAULT = ("freight_run", "wood_run", "narrow_run", "wide_run", "platform_short_run")  # 記録の場面と同じ右側通行が既定（--drive left で左に戻せる）
NO_LAUNCH = ("river_run",)
SCENES = ("sound_run", "balance_run")  # --scene を受ける。引数の形がほかと違うので、別に検査する
SAVE_DEFAULT = "flat_1024_left_3"  # --save を省ける道具が開く保存データ（定数を壊しても落ちるように文字列で比べる）
HAS_SAVE_DEFAULT = ("freight_run", "wood_run")
NAMES_HIDDEN = ("tram_run", "freight_run", "wood_run", "balance_run", "sound_run", "platform_short_run")  # 升の名前を出さずに起動する


class Stop(Exception):
    pass


def load(name):
    spec = importlib.util.spec_from_file_location(f"vehicle_check_{name}", os.path.join(CHECK, name + ".py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class RunScriptArgumentTest(Base):
    def game_kwargs(self, name, *extra):
        module = load(name)
        argv = [name + ".py", "--env", self.env, "--save", "map", "--port", "47900",
                "--out", os.path.join(self.work, "out"), *extra]
        with mock.patch.object(sys, "argv", argv), mock.patch.object(launch, "Game", side_effect=Stop) as made:
            with self.assertRaises(Stop):
                module.main()
        return made.call_args.kwargs

    def test_env_save_port_and_client_are_passed(self):
        for name in LAUNCHERS:
            with self.subTest(name):
                module = load(name)
                argv = [name + ".py", "--env", self.env, "--save", "map", "--port", "47900",
                        "--out", os.path.join(self.work, "out"), "--mcp-client", "client.py"]
                with mock.patch.object(sys, "argv", argv), mock.patch.object(launch, "Game", side_effect=Stop) as made:
                    with self.assertRaises(Stop):
                        module.main()
                self.assertEqual(made.call_args.args, (self.env, "map", 47900))
                self.assertEqual(made.call_args.kwargs["client"], "client.py")

    def call(self, name, argv):
        """道具の main を、Game を止めて動かす。返すのは (Game の呼び出し, 終了の例外)。"""
        module = load(name)
        with mock.patch.object(sys, "argv", [name + ".py", *argv]), mock.patch("sys.stderr"), \
                mock.patch.object(launch, "Game", side_effect=Stop) as made:
            with self.assertRaises((Stop, SystemExit)) as caught:
                module.main()
        return made, caught.exception

    def required(self, name, without=()):
        """道具を起動できる最小の引数。without の名前の組は外す。"""
        pairs = {"--env": self.env, "--save": "map", "--port": "47900", "--out": os.path.join(self.work, "out")}
        if name == "sound_run":
            del pairs["--save"], pairs["--out"]
            pairs["--scene"] = "bus"
        if name == "balance_run":
            pairs["--scene"] = "rail"
        return [a for key, value in pairs.items() if key not in without for a in (key, value)]

    def test_out_and_save_are_required(self):
        for name in LAUNCHERS:
            for option in ("--out",) if name in HAS_SAVE_DEFAULT else ("--out", "--save"):
                with self.subTest(name + " " + option):
                    made, error = self.call(name, self.required(name, (option,)))
                    self.assertEqual(getattr(error, "code", None), 2)
                    self.assertFalse(made.called)

    def test_environment_and_save_defaults(self):
        for name in LAUNCHERS + SCENES:
            with self.subTest(name), mock.patch.dict(os.environ, {"PAK256_GAME_ENV": self.env, "MCP_CLIENT": "env_client.py"}):
                defaults = name in HAS_SAVE_DEFAULT + SCENES
                made, _ = self.call(name, self.required(name, ("--env", "--save") if defaults else ("--env",)))
                self.assertEqual(made.call_args.args, (self.env, SAVE_DEFAULT if defaults else "map", 47900))
                self.assertEqual(made.call_args.kwargs["client"], "env_client.py")

    def test_extra_options_of_each_tool(self):
        for name in LAUNCHERS + SCENES:
            with self.subTest(name):
                made, _ = self.call(name, self.required(name))
                want = ["show_names = 0"] if name in NAMES_HIDDEN else None
                self.assertEqual(made.call_args.kwargs.get("simuconf_extra"), want)
        made, _ = self.call("run", self.required("run") + ["--extra-pak", "a.pak"])
        self.assertEqual(made.call_args.kwargs["extra_paks"], ["a.pak"])

    def test_stops_without_env(self):
        for name in LAUNCHERS + SCENES:
            with self.subTest(name):
                made, error = self.call(name, self.required(name, ("--env",)) + ["--env", ""])
                self.assertIn("PAK256_GAME_ENV", str(error))
                self.assertFalse(made.called)

    def test_every_run_script_is_listed(self):
        names = {os.path.basename(p)[:-3] for p in glob.glob(os.path.join(CHECK, "*run.py"))}
        self.assertEqual(names, set(LAUNCHERS) | set(NO_LAUNCH) | set(SCENES))

    def test_default_is_none_and_given_folder_is_passed(self):
        for name in LAUNCHERS:
            with self.subTest(name):
                self.assertIsNone(self.game_kwargs(name)["pak_dir"])
                self.assertEqual(self.game_kwargs(name, "--pak", "some/pak256")["pak_dir"], "some/pak256")

    def test_drive_default_and_given_side_are_passed(self):
        for name in LAUNCHERS:
            with self.subTest(name):
                want = "right" if name in RIGHT_BY_DEFAULT else None
                self.assertEqual(self.game_kwargs(name)["drive"], want)
                self.assertEqual(self.game_kwargs(name, "--drive", "left")["drive"], "left")
                self.assertEqual(self.game_kwargs(name, "--lang", "en")["lang"], "en")

    def test_balance_run_passes_pak_and_drive(self):
        module = load("balance_run")
        for extra, drive in (((), "right"), (("--drive", "left"), "left")):
            argv = ["balance_run.py", "--env", self.env, "--port", "47900", "--scene", "rail",
                    "--out", os.path.join(self.work, "out.json"), "--pak", "some/pak256", *extra]
            with mock.patch.object(sys, "argv", argv), mock.patch.object(launch, "Game", side_effect=Stop) as made:
                with self.assertRaises(Stop):
                    module.main()
            self.assertEqual((made.call_args.kwargs["pak_dir"], made.call_args.kwargs["drive"]), ("some/pak256", drive))

    def test_sound_run_passes_pak_and_sound_mode(self):
        module = load("sound_run")
        for extra, sound in (((), "on"), (("--check",), "load")):
            argv = ["sound_run.py", "--env", self.env, "--port", "47900", "--scene", "bus", "--pak", "some/pak256", *extra]
            with mock.patch.object(sys, "argv", argv), mock.patch.object(launch, "Game", side_effect=Stop) as made:
                with self.assertRaises(Stop):
                    module.main()
            self.assertEqual((made.call_args.kwargs["pak_dir"], made.call_args.kwargs["sound"]), ("some/pak256", sound))


class TreeCheckArgumentTest(Base):
    def run_main(self, *extra):
        argv = ["tree_check.py", "--env", self.env, "--port", "47900", "--out", os.path.join(self.work, "out"), *extra]
        with mock.patch.object(sys, "argv", argv), mock.patch.object(tree_check, "Game", side_effect=Stop) as made, \
                mock.patch.object(tree_check, "montage") as montaged:
            with self.assertRaises((Stop, SystemExit)) as caught:
                tree_check.main()
        self.assertFalse(montaged.called)
        return made, caught.exception

    def test_default_is_none_and_given_folder_is_passed(self):
        for extra, want in (((), None), (("--pak", "some/pak256"), "some/pak256")):
            made, _ = self.run_main(*extra)
            self.assertEqual(made.call_args.kwargs["pak_dir"], want)

    def test_rejects_pak_with_montage(self):
        made, error = self.run_main("--montage", os.path.join(self.work, "montage"), "--pak", "some/pak256")
        self.assertIsInstance(error, SystemExit)
        self.assertIn("--pak", str(error))
        self.assertFalse(made.called)


class GameCommandTest(unittest.TestCase):
    def run_main(self, *argv):
        with mock.patch.object(sys, "argv", ["game.py", "--port", "47900", *argv]), \
                mock.patch.object(game, "Game", side_effect=Stop) as made, \
                mock.patch.object(game.subprocess, "run") as built, \
                mock.patch.object(game, "send_command") as sent:
            with self.assertRaises((Stop, SystemExit)) as caught:
                game.main()
        self.assertFalse(built.called)
        self.assertFalse(sent.called)
        return made, caught.exception

    def test_passes_pak(self):
        for extra, want in (((), None), (("--pak", "some/pak256"), "some/pak256")):
            made, _ = self.run_main("--env", "e", "--save", "map", *extra)
            self.assertEqual(made.call_args.kwargs["pak_dir"], want)

    def test_passes_simuconf(self):
        made, _ = self.run_main("--env", "e", "--save", "map", "--simuconf", "a = 1", "--simuconf", "b = 2")
        self.assertEqual(made.call_args.kwargs["simuconf_extra"], ["a = 1", "b = 2"])

    def test_passes_start_year(self):
        for extra, want in (((), None), (("--start-year", "1900"), 1900)):
            made, _ = self.run_main("--env", "e", "--save", "map", *extra)
            self.assertEqual(made.call_args.kwargs["start_year"], want)

    def test_rejects_start_year_out_of_range_or_with_send(self):
        for argv in (("--env", "e", "--save", "map", "--start-year", "1700"),
                     ("--send", "return 1", "--start-year", "1900")):
            made, error = self.run_main(*argv)
            self.assertIsInstance(error, SystemExit)
            self.assertIn("--start-year", str(error))
            self.assertFalse(made.called)

    def test_night_capture_checks_brightness_before_shooting(self):
        with mock.patch.object(sys, "argv", ["game.py", "--port", "47900", "--env", "e", "--save", "map", "--night",
                                             "--capture", "a.png"]), mock.patch.object(game, "Game") as made:
            g = made.return_value.__enter__.return_value
            g.left_over = False
            g.pause_at_night.return_value = 30
            game.main()
        calls = [c[0] for c in g.method_calls]
        self.assertLess(calls.index("pause_at_night"), calls.index("capture"))

    def test_rejects_pak_with_build_or_send(self):
        for argv in (("--env", "e", "--save", "map", "--build", "--pak", "p"),
                     ("--send", "return 1", "--pak", "p")):
            made, error = self.run_main(*argv)
            self.assertIsInstance(error, SystemExit)
            self.assertIn("--pak", str(error))
            self.assertFalse(made.called)


class PakDirTest(Base):
    """pak_dir を指定して作業フォルダを用意する。"""

    def setUp(self):
        super().setUp()
        self.dist = os.path.join(os.path.dirname(self.root), "dist-pak256")
        put(os.path.join(self.dist, "dist.pak"), "dist")

    def copied(self):
        base = os.path.join(self.work, game.PAK_DIR)
        return {os.path.relpath(os.path.join(d, n), base).replace(os.sep, "/")
                for d, _, names in os.walk(base) for n in names}

    def prepare_dist(self, **kw):
        return game.prepare_workdir(self.env, self.work, "map", root=self.root, build=self.build,
                                    pak_dir=self.dist, **kw)

    def test_extracted_zip_does_not_mix_repository_files(self):
        put(os.path.join(self.dist, "config", "simuconf.tab"), "# dist\n")
        put(os.path.join(self.dist, "text", "dist.tab"))
        put(os.path.join(self.dist, "demo.sve"), "demo")
        put(os.path.join(self.dist, "LICENSE.md"))
        put(os.path.join(self.root, "text", "repo.tab"))
        self.prepare_dist()
        self.assertEqual(self.copied(), {"dist.pak", "config/simuconf.tab", "text/dist.tab", "demo.sve"})
        self.assertIn("# dist", self.read(self.work, game.PAK_DIR, "config", "simuconf.tab"))

    def test_folder_without_config_uses_repository_files(self):
        put(os.path.join(self.root, "config", "simuconf.tab"), "# repo\n")
        put(os.path.join(self.root, "text", "repo.tab"))
        put(os.path.join(self.root, "demo", "demo.sve"), "demo")
        self.prepare_dist()
        self.assertEqual(self.copied(), {"dist.pak", "config/simuconf.tab", "text/ja.tab", "text/repo.tab", "demo.sve"})
        self.assertIn("# repo", self.read(self.work, game.PAK_DIR, "config", "simuconf.tab"))

    def test_bad_folder_stops_before_touching_workdir(self):
        self.prepare()
        kept = os.path.join(self.work, "keep.txt")
        put(kept)
        empty = os.path.join(os.path.dirname(self.root), "empty")
        os.makedirs(empty)
        no_conf = os.path.join(os.path.dirname(self.root), "no-conf")
        put(os.path.join(no_conf, "a.pak"))
        os.makedirs(os.path.join(no_conf, "config"))
        inside = os.path.join(self.work, game.PAK_DIR)
        for folder in ("", empty, no_conf, os.path.join(empty, "nothing"), inside):
            with self.subTest(folder):
                with self.assertRaises(RuntimeError):
                    game.prepare_workdir(self.env, self.work, "map", root=self.root, build=self.build, pak_dir=folder)
                self.assertTrue(os.path.isfile(kept))

    def test_game_keeps_absolute_path_and_passes_it(self):
        g = game.Game(self.env, "map", 47900, work=self.work, client=__file__, root=self.root, pak_dir="some/pak256")
        self.assertEqual(g.pak_dir, os.path.abspath("some/pak256"))
        with mock.patch.object(game, "port_in_use", return_value=False), \
                mock.patch.object(g, "alive_mcp", return_value=False), \
                mock.patch.object(game, "prepare_workdir", side_effect=Stop) as prepare:
            with self.assertRaises(Stop):
                g.start()
        self.assertEqual(prepare.call_args.kwargs["pak_dir"], os.path.abspath("some/pak256"))


if __name__ == "__main__":
    unittest.main()
