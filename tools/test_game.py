"""game.py の検査（ゲームは起動しない）。python -X utf8 -m unittest discover -s tools -p "test_*.py" """
import bz2
import gzip
import io
import os
import re
import struct
import sys
import subprocess
import tempfile
import threading
import time
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import game  # noqa: E402
import mcp_utf8  # noqa: E402


def put(path, text="x"):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="") as f:
        f.write(text)


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        # tearDown で消すと、テストの addCleanup（プロセスを止めて待つ）より先になり、開いている game.log を消せない（#1683）
        self.addCleanup(self.tmp.cleanup)
        t = self.tmp.name
        self.root = os.path.join(t, "root")
        self.build = os.path.join(self.root, "build")
        put(os.path.join(self.root, "LICENSE.md"), "CC BY-SA 4.0")
        put(os.path.join(self.root, "CREDITS.md"), "表")
        put(os.path.join(self.root, "LICENSES", "A.txt"))
        put(os.path.join(self.root, "config", "simuconf.tab"), "a = 1\n")
        put(os.path.join(self.root, "text", "ja.tab"))
        put(os.path.join(self.build, "pak", "own.one.pak"))
        self.env = os.path.join(t, "env")
        put(os.path.join(self.env, game.EXE), "exe")
        put(os.path.join(self.env, "z.dll"))
        put(os.path.join(self.env, "settings.xml"), "送信用")
        put(os.path.join(self.env, "config", "simuconf.tab"), "base = 1")
        put(os.path.join(self.env, "themes", "t.tab"))
        put(os.path.join(self.env, "pak128", "big.pak"))
        put(os.path.join(self.env, "save", "map.sve"))
        put(os.path.join(self.env, "save", "other.sve"))
        self.work = os.path.join(t, "work")

    def prepare(self, **kw):
        return game.prepare_workdir(self.env, self.work, "map", root=self.root, build=self.build, **kw)

    def read(self, *p):
        with open(os.path.join(self.work, *p), encoding="utf-8", newline="") as f:
            return f.read()



def road_list(*roads):
    """保存データの道路の一覧の形（数と、名前の長さ・名前・登場・退役）を作る。"""
    out = struct.pack("<H", len(roads))
    for name, intro, retire in roads:
        out += struct.pack("<H", len(name)) + name.encode() + struct.pack("<HH", intro, retire)
    return out


class NightTest(unittest.TestCase):
    """pause_at_night: 止めて撮り、明るければ失敗する（ゲームは起動しない）。"""

    def game(self, level, night=True):
        g = game.Game.__new__(game.Game)
        g.night, g.work, g.sent = night, self.tmp.name, []

        def sq(code, timeout=30, player_nr=0):
            g.sent.append(code)
            return "1"

        def capture(path, **kw):
            from PIL import Image
            Image.new("RGB", (100, 200), (level,) * 3).save(path)

        g.sq, g.capture = sq, capture
        return g

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)

    def test_dark_night_passes_and_stays_paused(self):
        g = self.game(30)
        self.assertEqual(g.pause_at_night(), 30)
        self.assertEqual(g.sent, ["debug.pause(); return 1"])

    def test_bright_screen_fails(self):
        with self.assertRaisesRegex(RuntimeError, "夜の画面が明るい"):
            self.game(game.NIGHT_MAX + 1).pause_at_night()

    def test_needs_night_game(self):
        with self.assertRaises(ValueError):
            self.game(30, night=False).pause_at_night()


class SaveRoadTest(Base):
    # 一覧の前後は、道路の一覧に読めない中身
    HEAD = b"Simutrans 0.122.0.64-pak128\n\x00" + bytes(40)
    TAIL = bytes(40) + b"tail"
    OLD = (road_list(("CityRoad_030", 0, 22920), ("Road_040", 22920, 23400), ("Road_050", 23280, 36044))
           + road_list(("Road_070", 22920, 23580), ("Road_090", 23580, 36044), ("Road_055", 20400, 22920),
                       ("Road_030", 0, 20400)))
    CONFIG = ("intercity_road[0] = ami_road_local,0,1930\nintercity_road[1] = ami_road_general,1930,2999\n"
              "# 注釈 city_road[0] = no\ncity_road[0] = ami_road_local,0,2999\n")
    NEW = (road_list(("ami_road_local", 0, 35988))
           + road_list(("ami_road_local", 0, 23160), ("ami_road_general", 23160, 35988)))

    def setUp(self):
        super().setUp()
        put(os.path.join(self.root, "config", "simuconf.tab"), self.CONFIG)
        self.sve = os.path.join(self.env, "save", "map.sve")
        self.data = self.HEAD + self.OLD + self.TAIL

    def put_save(self, raw):
        with open(self.sve, "wb") as f:
            f.write(raw)

    def copy_bytes(self):
        with open(os.path.join(self.work, "save", "map.sve"), "rb") as f:
            return f.read()

    def test_road_settings_follows_game_reading(self):
        conf = os.path.join(self.tmp.name, "s.tab")
        put(conf, "city_road[0] = first\ncity_road[0] = second,1,2\ncity_road[2]=third,1950\nintercity_road[1] = x,1,2\n")
        # [0] の無いキーは返さない。同じキーは先の行。省いた年は 0
        self.assertEqual(game.road_settings(conf), {"city_road": [("first", 0, 0), ("third", 23400, 0)]})

    def test_rewrites_copy_only(self):
        for codec in (gzip, bz2, None):
            with self.subTest(codec=codec):
                raw = codec.compress(self.data) if codec else self.data
                self.put_save(raw)
                self.prepare()
                got = self.copy_bytes()
                self.assertEqual(codec.decompress(got) if codec else got, self.HEAD + self.NEW + self.TAIL)
                with open(self.sve, "rb") as f:
                    self.assertEqual(f.read(), raw)  # 検証環境の保存データは変えない

    def test_keep_save_roads(self):
        self.put_save(gzip.compress(self.data))
        self.prepare(rewrite_roads=False)
        self.assertEqual(gzip.decompress(self.copy_bytes()), self.data)

    def test_list_without_setting_is_kept(self):
        put(os.path.join(self.root, "config", "simuconf.tab"), "city_road[0] = ami_road_local,0,2999\n")
        self.put_save(self.data)
        self.prepare()
        old_inter = self.OLD[len(road_list(("CityRoad_030", 0, 0), ("Road_040", 0, 0), ("Road_050", 0, 0))):]
        self.assertEqual(self.copy_bytes(), self.HEAD + road_list(("ami_road_local", 0, 35988)) + old_inter + self.TAIL)

    def test_simuconf_extra_wins(self):
        self.put_save(self.data)
        self.prepare(simuconf_extra=["city_road[0] = other_road"])
        self.assertIn(road_list(("other_road", 0, 0)), self.copy_bytes())

    def test_unusable_save_is_untouched(self):
        conf = os.path.join(self.tmp.name, "s.tab")
        put(conf, self.CONFIG)
        path = os.path.join(self.tmp.name, "a.sve")
        cases = {"圧縮": b"\x28\xb5\x2f\xfd" + self.data, "展開できない": gzip.compress(self.data)[:20],
                 "0 か所": self.HEAD + self.TAIL,
                 "2 か所": self.HEAD + self.OLD + self.TAIL + self.OLD + self.TAIL}
        for reason, raw in cases.items():
            with self.subTest(reason=reason):
                with open(path, "wb") as f:
                    f.write(raw)
                self.assertIn(reason, game.rewrite_save_roads(path, conf))
                with open(path, "rb") as f:
                    self.assertEqual(f.read(), raw)

    def test_nothing_to_do(self):
        conf = os.path.join(self.tmp.name, "s.tab")
        path = os.path.join(self.tmp.name, "a.sve")
        for config, data in ((self.CONFIG, self.HEAD + self.NEW + self.TAIL), ("a = 1\n", self.data)):
            put(conf, config)
            with open(path, "wb") as f:
                f.write(data)
            self.assertIsNone(game.rewrite_save_roads(path, conf))
            with open(path, "rb") as f:
                self.assertEqual(f.read(), data)

    def test_repo_simuconf_has_both_lists(self):
        wanted = game.road_settings(os.path.join(game.ROOT, "config", "simuconf.tab"))
        self.assertEqual(sorted(wanted), ["city_road", "intercity_road"])

    def test_game_passes_the_switch_to_prepare(self):
        client = os.path.join(self.tmp.name, "mcp_client.py")
        put(client)
        for kwargs, expected in (({}, True), ({"rewrite_roads": False}, False)):
            g = game.Game(self.env, "map", 47880, client=client, work=self.work, root=self.root, **kwargs)
            with mock.patch.object(game, "port_in_use", return_value=False), \
                    mock.patch.object(g, "alive_mcp", return_value=False), \
                    mock.patch.object(game, "prepare_workdir", side_effect=RuntimeError("stop")) as prepare:
                with self.assertRaisesRegex(RuntimeError, "stop"):
                    g.start()
            self.assertEqual(prepare.call_args.kwargs["rewrite_roads"], expected)

    def test_command_passes_the_switch(self):
        for flag, expected in (([], True), (["--keep-save-roads"], False)):
            argv = ["game.py", "--env", self.env, "--save", "map", "--port", "47880", *flag]
            with mock.patch.object(sys, "argv", argv), mock.patch.object(game, "Game") as made:
                made.return_value.__enter__.return_value.left_over = False
                made.return_value.left_over = False
                game.main()
            self.assertEqual(made.call_args.kwargs["rewrite_roads"], expected)


class GameToolTest(Base):
    def test_copies_only_what_is_needed(self):
        placed = self.prepare()
        self.assertEqual(sorted(placed), ["config/simuconf.tab", "own.one.pak", "text/ja.tab"])
        for rel in (game.EXE, "z.dll", "themes/t.tab", "save/map.sve", "pak/own.one.pak", "pak/text/ja.tab"):
            self.assertTrue(os.path.isfile(os.path.join(self.work, *rel.split("/"))), rel)
        for rel in ("settings.xml", "pak128", "save/other.sve", "pak/LICENSE.md"):
            self.assertFalse(os.path.exists(os.path.join(self.work, *rel.split("/"))), rel)

    def test_day_night_off_in_both_simuconf(self):
        self.prepare()
        self.assertEqual(self.read("config", "simuconf.tab"), "base = 1\n\nday_night_shift = 0\n")
        self.assertEqual(self.read("pak", "config", "simuconf.tab"), "a = 1\n\nday_night_shift = 0\n")

    def test_night_fixes_the_level_in_both_simuconf(self):
        self.prepare(night=True, simuconf_extra=["daynight_level = 2"])
        for parts, rest in ((("config", "simuconf.tab"), "base = 1"), (("pak", "config", "simuconf.tab"), "a = 1\n")):
            text = self.read(*parts)
            lines = text.splitlines()
            # 呼ぶ側の行が先（同じキーは先の行が効く）
            self.assertEqual(lines[:3], ["daynight_level = 2", "day_night_shift = 0", "daynight_level = 4"])
            self.assertTrue(text.endswith(rest), text)

    def test_simuconf_extra_goes_before_existing_lines_in_both_files(self):
        # 本体は同じキーを先に書いた行から取るので、足した行はファイルの先頭に来る
        put(os.path.join(self.env, "config", "simuconf.tab"), "show_names = 3\r\n")
        self.prepare(simuconf_extra=["show_names = 0", "tile_height = 8"])
        self.assertEqual(self.read("config", "simuconf.tab"),
                         "show_names = 0\r\ntile_height = 8\r\nshow_names = 3\r\n\r\nday_night_shift = 0\r\n")
        self.assertEqual(self.read("pak", "config", "simuconf.tab"),
                         "show_names = 0\ntile_height = 8\na = 1\n\nday_night_shift = 0\n")

    MENUCONF = (b"simple_tool[2] = 2,c\r\ntoolbar[0][0]=toolbar[1],29,,x\r\ntoolbar[0][1]=dialog_tool[2]\r\n")

    def test_step_year_button_replaces_second_toolbar_slot(self):
        menuconf = os.path.join(self.tmp.name, "menuconf.tab")
        for before in (b"", b"simple_tool[6] = 6,\r\n"):  # 定義が無いときと、あるとき
            with open(menuconf, "wb") as f:
                f.write(before + self.MENUCONF)
            game.add_step_year_button(menuconf)
            with open(menuconf, "rb") as f:
                lines = f.read().splitlines()
            self.assertIn(b"toolbar[0][0]=toolbar[1],29,,x", lines)  # 下の段の参照は残す
            self.assertIn(b"toolbar[0][1]=simple_tool[6]", lines)
            self.assertEqual([x for x in lines if x.startswith(b"simple_tool[6]")], [b"simple_tool[6] = 2,"])

    def test_step_year_button_without_toolbar_slot_fails(self):
        menuconf = os.path.join(self.tmp.name, "menuconf.tab")
        put(menuconf, "simple_tool[6] = 6,\n")
        with self.assertRaises(RuntimeError):
            game.add_step_year_button(menuconf)

    def test_prepare_adds_step_year_button_only_when_asked_and_only_in_copy(self):
        src = os.path.join(self.root, "config", "menuconf.tab")
        with open(src, "wb") as f:
            f.write(self.MENUCONF)
        self.prepare()
        self.assertNotIn("simple_tool[6]", self.read("pak", "config", "menuconf.tab"))
        self.prepare(step_year=True)
        self.assertIn("toolbar[0][1]=simple_tool[6]", self.read("pak", "config", "menuconf.tab"))
        with open(src, "rb") as f:
            self.assertEqual(f.read(), self.MENUCONF)

    # 大きさ 1024・年代設定 無効・開始年 1930 の設定と、今の月 0・年 1930（本体の保存データの並び）
    START_DATA = (b"head" + b"\x00\x04\x00\x00" + b"\x01\x00" + struct.pack("<H", 1930)
                  + b"body" + struct.pack("<ii", 0, 1930) + b"tail")

    def test_with_start_year_sets_timeline_start_year_and_now(self):
        got = game.with_start_year(self.START_DATA, 1900)
        self.assertEqual(got, b"head" + b"\x00\x04\x00\x00" + b"\x01\x01" + struct.pack("<H", 1900)
                         + b"body" + struct.pack("<ii", 0, 1900) + b"tail")

    def test_with_start_year_refuses_when_not_one_place(self):
        for data in (b"nothing", self.START_DATA + self.START_DATA, self.START_DATA.replace(struct.pack("<ii", 0, 1930), b""),
                     self.START_DATA + struct.pack("<ii", 0, 1930)):
            with self.assertRaises(ValueError):
                game.with_start_year(data, 1900)

    def test_prepare_with_start_year_changes_only_the_copy(self):
        src = os.path.join(self.env, "save", "map.sve")
        with open(src, "wb") as f:
            f.write(gzip.compress(self.START_DATA))
        with open(src, "rb") as f:
            before = f.read()
        self.prepare(start_year=1900, rewrite_roads=False)
        with open(os.path.join(self.work, "save", "map.sve"), "rb") as f:
            self.assertEqual(gzip.decompress(f.read()), game.with_start_year(self.START_DATA, 1900))
        with open(src, "rb") as f:
            self.assertEqual(f.read(), before)

    def test_start_year_is_checked_and_passed_to_prepare(self):
        for bad in (1799, 3000, "1900", True):
            with self.assertRaises(ValueError):
                game.check_start_year(bad)
        g = game.Game(self.env, "map", 47880, work=self.work, client=__file__, root=self.root, start_year=1900)
        with mock.patch.object(game, "port_in_use", return_value=False), mock.patch.object(g, "alive_mcp", return_value=False), \
                mock.patch.object(game, "prepare_workdir", side_effect=RuntimeError("stop")) as prepare:
            with self.assertRaisesRegex(RuntimeError, "stop"):
                g.start()
        self.assertEqual(prepare.call_args.kwargs["start_year"], 1900)

    def test_game_passes_step_year_to_prepare(self):
        g = game.Game(self.env, "map", 47880, work=self.work, client=__file__, root=self.root, step_year=True)
        with mock.patch.object(game, "port_in_use", return_value=False), mock.patch.object(g, "alive_mcp", return_value=False), \
                mock.patch.object(game, "prepare_workdir", side_effect=RuntimeError("stop")) as prepare:
            with self.assertRaisesRegex(RuntimeError, "stop"):
                g.start()
        self.assertTrue(prepare.call_args.kwargs["step_year"])

    def test_step_years_clicks_once_per_year_and_waits(self):
        g = game.Game("e", "m", 47880, work="w", client=__file__, step_year=True)
        years, sent = iter(["1930", "1931", "1933"]), []

        def sq(code, **kw):
            sent.append(code)
            return next(years) if "get_time" in code else "1"

        with mock.patch.object(g, "sq", sq), mock.patch.object(g, "check_fatal"), mock.patch.object(g, "_park_mouse"), \
                mock.patch.object(game.time, "sleep"):
            g.step_years(3)
        clicks = [c for c in sent if "gui.click" in c]
        self.assertEqual(clicks, [f"for (local i = 0; i < 3; i++) gui.click(72, 24); return 1"])
        self.assertIsNone(next(years, None))  # 年が着くまで読み直した
        with mock.patch.object(g, "sq", lambda code, **kw: next(over) if "get_time" in code else "1"), \
                mock.patch.object(g, "check_fatal"):
            over = iter(["1930", "1932"])
            with self.assertRaisesRegex(RuntimeError, "年が合わない"):
                g.step_years(1)
        with self.assertRaisesRegex(RuntimeError, "step_year=True"):
            game.Game("e", "m", 47880, work="w", client=__file__).step_years(1)

    def test_simuconf_extra_applies_at_night(self):
        self.prepare(night=True, simuconf_extra=("show_names = 0",))
        self.assertEqual(self.read("config", "simuconf.tab"), "show_names = 0\nday_night_shift = 0\ndaynight_level = 4\nbase = 1")
        self.assertEqual(self.read("pak", "config", "simuconf.tab"), "show_names = 0\nday_night_shift = 0\ndaynight_level = 4\na = 1\n")

    def test_rebuilt_workdir_starts_from_fresh_simuconf(self):
        self.prepare(night=True, simuconf_extra=["show_names = 0"])
        self.prepare(night=True, simuconf_extra=["show_names = 0"])
        self.assertEqual(self.read("pak", "config", "simuconf.tab"), "show_names = 0\nday_night_shift = 0\ndaynight_level = 4\na = 1\n")

    def test_prepend_creates_missing_file(self):
        p = os.path.join(self.tmp.name, "sub", "s.tab")
        game.prepend_lines(p, ["show_names = 0"])
        with open(p, encoding="utf-8") as f:
            self.assertEqual(f.read(), "show_names = 0\n")

    def test_simuconf_extra_rejects_bad_lines_before_touching_workdir(self):
        put(os.path.join(self.work, "old.txt"))
        for bad in ("show_names = 0", ["show_names"], ["a = 1\nb = 2"], ["# a = 1"], ["= 1"], ["-"], [1]):
            with self.assertRaises(ValueError, msg=repr(bad)):
                self.prepare(simuconf_extra=bad)
            with self.assertRaises(ValueError, msg=repr(bad)):
                game.Game("e", "m", 47880, work="w", client=__file__, simuconf_extra=bad)
        self.assertTrue(os.path.isfile(os.path.join(self.work, "old.txt")))

    def test_game_passes_simuconf_extra_to_prepare(self):
        g = game.Game(self.env, "map", 47880, work=self.work, client=__file__, root=self.root, build=self.build,
                      simuconf_extra=["show_names = 0"])
        with mock.patch.object(game, "port_in_use", lambda p: False), \
                mock.patch.object(game.Game, "alive_mcp", lambda self_: False), \
                mock.patch.object(game.subprocess, "Popen", side_effect=OSError("起動しない")):
            with self.assertRaises(OSError):
                g.start()
        self.assertTrue(self.read("pak", "config", "simuconf.tab").startswith("show_names = 0\n"))
        g.stop()

    def test_append_is_idempotent_and_keeps_crlf(self):
        p = os.path.join(self.tmp.name, "s.tab")
        put(p, "a = 1\r\n")
        game.append_day_night_off(p)
        game.append_day_night_off(p)
        with open(p, encoding="utf-8", newline="") as f:
            self.assertEqual(f.read(), "a = 1\r\n\r\nday_night_shift = 0\r\n")

    def test_append_creates_missing_file(self):
        p = os.path.join(self.tmp.name, "sub", "s.tab")
        game.append_day_night_off(p)
        with open(p, encoding="utf-8") as f:
            self.assertEqual(f.read().strip(), "day_night_shift = 0")

    def test_rebuilds_existing_workdir(self):
        put(os.path.join(self.work, "old.txt"))
        self.prepare()
        self.assertFalse(os.path.exists(os.path.join(self.work, "old.txt")))

    def test_extra_pak_is_borrowed(self):
        src = os.path.join(self.tmp.name, "borrow", "road.depot.pak")
        put(src)
        self.assertIn("road.depot.pak", self.prepare(extra_paks=[src]))
        self.assertTrue(os.path.isfile(os.path.join(self.work, "pak", "road.depot.pak")))

    def test_missing_save_or_exe(self):
        with self.assertRaises(RuntimeError):
            game.prepare_workdir(self.env, self.work, "nothing", root=self.root, build=self.build)
        with self.assertRaises(RuntimeError):
            game.prepare_workdir(self.env, self.work, "map", exe="no.exe", root=self.root, build=self.build)

    def test_launch_command(self):
        cmd = game.launch_command("W", "map", 47880)
        for flag in ("-singleuser", "-set_workdir", "-lang", "-load", "-mcp-port", "-objects"):
            self.assertIn(flag, cmd)
        self.assertEqual(cmd[cmd.index("-lang") + 1], "ja")
        self.assertEqual(cmd[cmd.index("-objects") + 1], "pak/")
        self.assertEqual(cmd[cmd.index("-mcp-port") + 1], "47880")
        self.assertEqual(cmd[cmd.index("-set_workdir") + 1], "W")
        self.assertEqual(cmd[cmd.index("-load") + 1], "map")
        for flag in ("-freeplay", "-mute", "-screensize"):
            self.assertIn(flag, cmd)

    def test_launch_command_sound(self):
        load = game.launch_command("W", "map", 47880, sound="load")
        self.assertNotIn("-mute", load)
        self.assertNotIn("-sound", load)  # 読むだけ（本体は -sound が無いと消音で始まる）
        on = game.launch_command("W", "map", 47880, sound="on", extra_args=("-debug", "3"))
        self.assertNotIn("-mute", on)
        self.assertIn("-sound", on)
        self.assertEqual(on[-2:], ["-debug", "3"])
        with self.assertRaises(RuntimeError):
            game.launch_command("W", "map", 47880, sound="off")

    def test_port_range(self):
        with mock.patch.dict(os.environ):
            os.environ.pop(game.PORT_RANGE_ENV, None)
            game.check_port(47880)
            game.check_port(47999)
            game.check_port(47800)
            self.assertEqual((game.PORT_MIN, game.PORT_MAX), (47800, 47999))
            for p in (47799, 48000, 47200):
                with self.assertRaises(RuntimeError):
                    game.check_port(p)

    def test_port_range_from_argument(self):
        with mock.patch.dict(os.environ, {game.PORT_RANGE_ENV: "47500-47599"}):  # 引数が環境変数より先
            for port_range in ("47200-47299", (47200, 47299)):
                game.check_port(47200, port_range)
                game.check_port(47299, port_range)
                for p in (47199, 47300, 47500):
                    with self.assertRaises(RuntimeError):
                        game.check_port(p, port_range)
            game.Game("e", "m", 47200, work="w", client=__file__, port_range="47200-47299")

    def test_port_range_from_environment(self):
        with mock.patch.dict(os.environ, {game.PORT_RANGE_ENV: "47200-47299"}):
            game.Game("e", "m", 47250, work="w", client=__file__)  # port_range を渡さない道具からも効く
            with self.assertRaises(RuntimeError):
                game.check_port(47880)

    def test_port_range_follows_patched_defaults(self):
        # スクリプトで PORT_MIN・PORT_MAX を差し替えて使っている物（#128 より前の書き方）も効く
        with mock.patch.dict(os.environ, {game.PORT_RANGE_ENV: ""}), \
                mock.patch.object(game, "PORT_MIN", 47200), mock.patch.object(game, "PORT_MAX", 47299):
            game.check_port(47200)

    def test_bad_port_range(self):
        for bad in ("47200", "47200-", "a-b", "47299-47200", "0-10", "47200-70000", "1-2-3", (47200,), 47200):
            with self.assertRaises(RuntimeError, msg=repr(bad)):
                game.check_port(47200, bad)
        with mock.patch.dict(os.environ, {game.PORT_RANGE_ENV: "oops"}):
            with self.assertRaisesRegex(RuntimeError, game.PORT_RANGE_ENV):
                game.check_port(47880)


SLEEPER = [sys.executable, "-c", "import time; time.sleep(60)"]


class WorkDirTest(Base):
    """リポジトリの直下に work/ が無い状態（作ったばかりの worktree）。#119。"""

    def default_work(self):
        self.assertFalse(os.path.exists(os.path.join(self.root, "work")))
        return game.default_work(47880, self.root)

    def test_creates_missing_work_parents(self):
        work = self.default_work()
        game.prepare_workdir(self.env, work, "map", root=self.root, build=self.build)
        self.assertTrue(os.path.isfile(os.path.join(work, game.MARK)))

    def test_fails_when_work_cannot_be_made(self):
        work = self.default_work()
        put(os.path.join(self.root, "work"), "フォルダでなくファイル")
        g = game.Game(self.env, "map", 47880, work=work, client=__file__, root=self.root, build=self.build)
        with mock.patch.object(game, "port_in_use", lambda p: False), \
                mock.patch.object(game.Game, "alive_mcp", lambda self_: False), \
                mock.patch.object(game.subprocess, "Popen") as popen:
            with self.assertRaises(OSError):  # コマンドからは例外のまま終わる（終了コードは 0 でない）
                with g:
                    pass
        popen.assert_not_called()


@unittest.skipUnless(os.name == "nt", "taskkill・tasklist が要る（Windows だけ。CI は Linux なので飛ばす）")
class LifecycleTest(Base):
    """ゲームの代わりに眠るだけのプロセスを起動して、閉じ方と片付けを見る（本物のゲームは起動しない）。"""

    def make(self, **kw):
        g = game.Game(self.env, "map", 47880, work=self.work, client=__file__, root=self.root, build=self.build, **kw)
        return g

    def patches(self, sq):
        return (mock.patch.object(game, "launch_command", lambda *a, **k: SLEEPER),
                mock.patch.object(game, "port_in_use", lambda p: False),
                mock.patch.object(game.Game, "sq", sq),
                mock.patch.object(game.Game, "alive_mcp", lambda self_: False),
                mock.patch.object(game.time, "sleep", lambda s: None))

    def run_with(self, sq, **kw):
        g = self.make(**kw)
        ps = self.patches(sq)
        for p in ps:
            p.start()
        self.addCleanup(lambda: [p.stop() for p in ps])
        return g

    def test_normal_close_kills_pid_and_removes_workdir(self):
        g = self.run_with(lambda self_, code, timeout=30: "1")
        with g:
            pid = g.proc.pid
            self.assertTrue(game.alive(pid))
            self.assertTrue(os.path.isdir(self.work))
        self.assertFalse(game.alive(pid))
        self.assertFalse(os.path.exists(self.work))
        self.assertFalse(g.left_over)

    @unittest.skipUnless(os.name == "nt", "Job Object は Windows だけ")
    def test_game_process_is_in_job_and_job_closed_on_stop(self):
        g = self.run_with(lambda self_, code, timeout=30: "1")
        assigned = []
        orig = game.JobObject.assign

        def spy(job, proc):
            ok = orig(job, proc)
            assigned.append((proc.pid, ok))
            return ok
        with mock.patch.object(game.JobObject, "assign", spy):
            with g:
                self.assertIsNotNone(g.job.handle)
                self.assertEqual(assigned, [(g.proc.pid, True)])  # 起動したゲームのプロセスが Job に入った
        self.assertIsNone(g.job)

    def test_job_failure_does_not_stop_the_game(self):
        g = self.run_with(lambda self_, code, timeout=30: "1")
        with mock.patch.object(game, "JobObject", side_effect=OSError("no job")):
            with g:
                self.assertIsNone(g.job)
                self.assertTrue(game.alive(g.proc.pid))
        self.assertFalse(os.path.exists(self.work))

    def test_keep_leaves_workdir(self):
        g = self.run_with(lambda self_, code, timeout=30: "1", keep=True)
        with g:
            pass
        self.assertTrue(os.path.isdir(self.work))

    def test_terminate_process_when_taskkill_leaves_game(self):
        g = self.run_with(lambda self_, code, timeout=30: "1")
        real_run = game.subprocess.run

        def no_taskkill(cmd, *a, **k):
            if cmd[0] == "taskkill":  # 終了の途中で固まったゲームの代わり（taskkill では消えない）
                return game.subprocess.CompletedProcess(cmd, 128, b"", b"")
            return real_run(cmd, *a, **k)
        with mock.patch.object(game.subprocess, "run", no_taskkill):
            with g:
                pid, proc = g.proc.pid, g.proc
                real_wait = proc.wait
                proc.wait = lambda timeout=None: real_wait(timeout=0.2)  # 待つ時間を縮める
        self.assertFalse(game.alive(pid))
        self.assertFalse(g.left_over)

    def test_kill_error_does_not_skip_cleanup(self):
        g = self.run_with(lambda self_, code, timeout=30: "1")
        real_run = game.subprocess.run

        def no_taskkill(cmd, *a, **k):
            if cmd[0] == "taskkill":
                return game.subprocess.CompletedProcess(cmd, 128, b"", b"")
            return real_run(cmd, *a, **k)
        with mock.patch.object(game.subprocess, "run", no_taskkill):
            with g:
                proc = g.proc
                real_wait = proc.wait
                proc.wait = lambda timeout=None: real_wait(timeout=0.2)
                proc.kill = mock.Mock(side_effect=PermissionError("denied"))
        # kill() で止めると、終わる途中のプロセスには断られて returncode だけが決まり、wait() が終わりを待たずに戻る（#1683）
        self.addCleanup(lambda: (real_run(["taskkill", "/PID", str(proc.pid), "/F"], capture_output=True), real_wait(timeout=10)))
        self.assertIsNone(g.job)  # 片付けまで進んだ
        self.assertTrue(g.left_over)  # 残ったことを知らせ、作業フォルダは消さない
        self.assertTrue(os.path.isdir(self.work))

    def test_ended_game_is_not_killed_again(self):
        g = self.run_with(lambda self_, code, timeout=30: "1")
        calls = []
        real_run = game.subprocess.run

        def spy(cmd, *a, **k):
            calls.append(cmd[0])
            return real_run(cmd, *a, **k)
        with mock.patch.object(game.subprocess, "run", spy):
            with g:
                proc = g.proc
                proc.kill()
                proc.wait(timeout=10)
                proc.kill = mock.Mock()
                calls.clear()
        self.assertNotIn("taskkill", calls)  # 終わった番号は、別のプログラムに使い回されうる
        proc.kill.assert_not_called()

    def test_failed_start_still_closes_game(self):
        def never(self_, code, timeout=30):
            raise RuntimeError("no answer")
        g = self.run_with(never)
        pids = []
        orig = game.subprocess.Popen

        def spy(*a, **k):
            p = orig(*a, **k)
            if a and a[0] == SLEEPER:
                pids.append(p.pid)
            return p
        with mock.patch.object(game.subprocess, "Popen", spy), mock.patch.object(game.time, "monotonic", mock.Mock(side_effect=[0, 0, 1, 999])):
            with self.assertRaises(RuntimeError):
                with g:
                    pass
        self.assertEqual(len(pids), 1)
        self.assertFalse(game.alive(pids[0]))
        self.assertFalse(os.path.exists(self.work))

    def test_busy_port_does_not_touch_foreign_workdir(self):
        put(os.path.join(self.work, "theirs.txt"))
        g = self.make()
        with mock.patch.object(game, "port_in_use", lambda p: True):
            with self.assertRaises(RuntimeError):
                with g:
                    pass
        self.assertTrue(os.path.isfile(os.path.join(self.work, "theirs.txt")))

    def test_failed_start_message_has_log_tail(self):
        g = self.make()
        with mock.patch.object(game, "launch_command", lambda *a, **k: [sys.executable, "-c", "print('boom')"]),                 mock.patch.object(game, "port_in_use", lambda p: False),                 mock.patch.object(game.Game, "alive_mcp", lambda self_: False),                 mock.patch.object(game.Game, "sq", lambda *a, **k: (_ for _ in ()).throw(RuntimeError("x"))):
            with self.assertRaises(RuntimeError) as cm:
                with g:
                    pass
        self.assertIn("boom", str(cm.exception))

    def test_left_over_pid_is_reported_and_workdir_kept(self):
        g = self.run_with(lambda self_, code, timeout=30: "1")
        with mock.patch.object(game, "alive", lambda pid: True):
            with g:
                pass
        self.assertTrue(g.left_over)
        self.assertTrue(os.path.isdir(self.work))
        g.proc = None
        # 後始末（テストのゲームの代わりのプロセスは stop で閉じてある）

    def test_port_in_use_sees_listener(self):
        import socket
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as srv:
            srv.bind(("127.0.0.1", 0))
            srv.listen(1)
            self.assertTrue(game.port_in_use(srv.getsockname()[1]))
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as srv:
            srv.bind(("127.0.0.1", 0))
            free = srv.getsockname()[1]
        self.assertFalse(game.port_in_use(free))

    def test_foreign_workdir_untouched_when_port_free(self):
        put(os.path.join(self.work, "theirs.txt"))
        g = self.run_with(lambda self_, code, timeout=30: "1")
        with self.assertRaises(RuntimeError):
            with g:
                pass
        self.assertTrue(os.path.isfile(os.path.join(self.work, "theirs.txt")))

    def test_keep_then_reuse(self):
        g = self.run_with(lambda self_, code, timeout=30: "1", keep=True)
        with g:
            pass
        g2 = self.make()
        with g2:
            pass  # 目印のある作業フォルダは作り直せる（例外にならない）

    def test_check_work_rejects_repo(self):
        with self.assertRaises(RuntimeError):
            game.check_work(self.root, self.env, self.root)
        with self.assertRaises(RuntimeError):
            game.check_work(os.path.dirname(self.root), self.env, self.root)

    def test_check_work_rejects_overlap_and_foreign(self):
        with self.assertRaises(RuntimeError):
            game.check_work(self.env, self.env, self.root)
        with self.assertRaises(RuntimeError):
            game.check_work(os.path.dirname(self.env), self.env, self.root)
        with self.assertRaises(RuntimeError):
            game.check_work(os.path.join(self.env, "sub"), self.env, self.root)
        put(os.path.join(self.work, "x.txt"))
        with self.assertRaises(RuntimeError):
            game.check_work(self.work, self.env, self.root)
        game.check_work(os.path.join(self.tmp.name, "fresh"), self.env, self.root)


class FatalLogTest(Base):
    """game.log の FATAL ERROR を見つける（#132）。ゲームは起動しない。"""

    def game(self):
        g = game.Game("e", "m", 47880, work=self.work, client=__file__)
        g.proc = object()  # 起動したことにする（fatal() は中身を使わない）
        patch = mock.patch.object(game, "FATAL_FLUSH", 0)
        patch.start()
        self.addCleanup(patch.stop)
        return g

    def log(self, text, mode="a"):
        os.makedirs(self.work, exist_ok=True)
        with open(os.path.join(self.work, "game.log"), mode, encoding="utf-8", newline="") as f:
            f.write(text)

    def test_no_log_or_no_fatal(self):
        g = self.game()
        self.assertIsNone(g.fatal())
        self.log("Warning: something\nERROR: not fatal\n")
        self.assertIsNone(g.fatal())
        g.check_fatal()

    def test_finds_fatal_appended_later_even_split(self):
        g = self.game()
        self.log("x" * 100 + "\nFATAL ER")
        self.assertIsNone(g.fatal())
        self.log("ROR: karte_t::load() - No road found at all!\nAborting program execution ...\n")
        message = g.fatal()
        self.assertTrue(message.startswith("FATAL ERROR: karte_t::load() - No road found at all!"), message)
        with self.assertRaises(game.GameFatalError) as cm:
            g.check_fatal()
        self.assertIn("No road found at all!", str(cm.exception))

    def test_loadsave_form(self):
        g = self.game()
        self.log('FATAL ERROR during reading of "a.sve"\n')
        self.assertIsNotNone(g.fatal())

    def test_old_log_is_ignored_before_start(self):
        g = self.game()
        g.proc = None  # 起動の前（--keep で残った前の回の game.log）
        self.log("FATAL ERROR: old\n")
        self.assertIsNone(g.fatal())

    def test_remembered_after_close_and_sends_nothing(self):
        g = self.game()
        self.log("FATAL ERROR: x - y\n")
        self.assertIsNotNone(g.fatal())
        with mock.patch.object(game.subprocess, "Popen", side_effect=AssertionError("送ってはいけない")):
            with self.assertRaises(game.GameFatalError):
                g.sq("return 1")

    def test_finds_notify_window_mark_even_split(self):
        # FATAL ERROR を出さない通知の窓（dr_fatal_notify。#142）。印が読みの境目で割れても見つける
        g = self.game()
        self.log("x" * 100 + "\ndr_fatal_notify: ERR")
        self.assertIsNone(g.fatal())
        self.log("OR: The file 'ground.Outside.pak' was not found in\n'pak'.\n")
        message = g.fatal()
        self.assertTrue(message.startswith("dr_fatal_notify: ERROR: The file 'ground.Outside.pak'"), message)
        with self.assertRaises(game.GameFatalError):
            g.check_fatal()

    def test_earliest_mark_wins(self):
        g = self.game()
        self.log("FATAL ERROR: a\ndr_fatal_notify: ERROR: b\n")
        self.assertTrue(g.fatal().startswith("FATAL ERROR: a"))

    def test_client_wait_is_cut_by_fatal(self):
        # 答えないクライアントを待つ間に FATAL が出たら、timeout を待たずに失敗する
        client = os.path.join(self.tmp.name, "slow.py")
        put(client, "import time\ntime.sleep(60)\n")
        g = self.game()
        g.client = client
        self.log("")
        timer = threading.Timer(1, self.log, args=("FATAL ERROR: x - y\n",))
        timer.start()
        self.addCleanup(timer.cancel)
        start = time.monotonic()
        with self.assertRaises(game.GameFatalError):
            g.sq("return 1", timeout=40)
        self.assertLess(time.monotonic() - start, 15)


class FatalHintTest(unittest.TestCase):
    """way の無い pak の FATAL には、直し方の案内を足す（#379）。ほかの FATAL には足さない。"""

    def test_no_road_and_no_rail_get_hint(self):
        for text in ("FATAL ERROR: way_builder_t::successfully_loaded() - No road found at all!",
                     "FATAL ERROR: schiene_t::schiene_t() - No rail way available!"):
            message = str(game.GameFatalError(text))
            self.assertIn(text, message)
            self.assertIn(game.NO_WAY_HINT, message)

    def test_other_fatal_has_no_hint(self):
        self.assertNotIn(game.NO_WAY_HINT, str(game.GameFatalError("FATAL ERROR: x - at start")))


class FatalMainTest(unittest.TestCase):
    """コマンドとしての main() が、エラーの文を出して 0 以外で終わる（#132）。ゲームは偽物（CI でも回る）。"""

    class Fake:
        left_over = False
        work = "w"

        def __init__(self, *a, **k):
            self.closed = False
            FatalMainTest.last = self

        def __enter__(self):
            return self

        def __exit__(self, *exc):
            self.closed = True

        def check_fatal(self):
            raise game.GameFatalError("FATAL ERROR: x - at the end")

    def run_main(self, cls):
        argv = ["game.py", "--env", "e", "--save", "m", "--port", "47880"]
        with mock.patch.object(game, "Game", cls), mock.patch.object(sys, "argv", argv):
            with self.assertRaises(SystemExit) as cm:
                game.main()
        return cm.exception.code  # 文字列の code は、stderr に出して終了コード 1

    def test_fatal_while_starting(self):
        class FailsToStart(self.Fake):
            def __enter__(self):
                raise game.GameFatalError("FATAL ERROR: x - at start")
        self.assertIn("FATAL ERROR: x - at start", self.run_main(FailsToStart))

    def test_fatal_after_last_command_is_not_success(self):
        self.assertIn("FATAL ERROR: x - at the end", self.run_main(self.Fake))
        self.assertTrue(self.last.closed)


@unittest.skipUnless(os.name == "nt", "taskkill・tasklist が要る（Windows だけ。CI は Linux なので飛ばす）")
class FatalStartTest(Base):
    """FATAL ERROR を出して眠る偽のゲームを起動して、待たずに閉じることを見る（#132）。"""

    def test_start_fails_fast_closes_and_cleans(self):
        fake = [sys.executable, "-c",
                "import sys, time; print('FATAL ERROR: x - No road found at all!', file=sys.stderr, flush=True); time.sleep(60)"]
        g = game.Game(self.env, "map", 47880, work=self.work, client=__file__, root=self.root, build=self.build)
        pids = []
        orig = game.subprocess.Popen

        def spy(*a, **k):
            p = orig(*a, **k)
            if a and a[0] == fake:
                pids.append(p.pid)
            return p
        start = time.monotonic()
        with mock.patch.object(game, "launch_command", lambda *a, **k: fake), \
                mock.patch.object(game, "port_in_use", lambda p: False), \
                mock.patch.object(game.Game, "alive_mcp", lambda self_: False), \
                mock.patch.object(game.subprocess, "Popen", spy):
            with self.assertRaises(game.GameFatalError) as cm:
                with g:
                    pass
        self.assertLess(time.monotonic() - start, 30)
        self.assertIn("No road found at all!", str(cm.exception))
        self.assertEqual(len(pids), 1)
        self.assertFalse(game.alive(pids[0]))
        self.assertFalse(os.path.exists(self.work))


class SquirrelCheckTest(unittest.TestCase):
    """run_squirrel に渡す文字列の検査（#59）。"""

    def test_newline_in_string_literal_is_rejected(self):
        with self.assertRaises(ValueError):
            game.check_squirrel('return "a\nb"')  # Python の "\n" は本物の改行になる
        with self.assertRaises(ValueError):
            game.check_squirrel('return "a\r\nb"')

    def test_error_names_the_line(self):
        with self.assertRaises(ValueError) as cm:
            game.check_squirrel('local a = 1;\nlocal b = "x\ny";')
        self.assertIn("2 行目", str(cm.exception))

    def test_multiline_code_and_escapes_are_fine(self):
        game.check_squirrel("local a = 1;\nlocal b = 2;\nreturn a + b")
        game.check_squirrel(r'return "a\nb"')  # 書いた通りの \n（Squirrel の改行の記号）は通る
        game.check_squirrel(r'return "a\"" + "b"')  # 引用符のエスケープ
        game.check_squirrel('// "コメントの引用符\nreturn 1')
        game.check_squirrel('/* " \n " */ return 1')
        game.check_squirrel('return @"a\nb"')  # 逐語の文字列は改行を許す
        game.check_squirrel('local q = \'"\';\nlocal s = "x";')  # 文字リテラル '"'
        game.check_squirrel("local q = '\\'';\nlocal s = \"x\";")  # エスケープした文字リテラル
        game.check_squirrel('# "注釈の引用符\nreturn 1')
        with self.assertRaises(ValueError):  # 文字リテラルの後でも、文字列の改行は弾く
            game.check_squirrel('local q = \'"\';\nreturn "a\nb"')

    def test_sq_stops_before_sending(self):
        g = game.Game("e", "m", 47880, work="w", client=__file__)
        with mock.patch.object(game.Game, "_client", side_effect=AssertionError("送ってはいけない")):
            with self.assertRaises(ValueError):
                g.sq('return "a\nb"')

    def test_sq_file_is_checked_too(self):
        with tempfile.TemporaryDirectory() as t:
            p = os.path.join(t, "a.nut")
            put(p, 'return "x\ny"')
            g = game.Game("e", "m", 47880, work="w", client=__file__)
            with self.assertRaises(ValueError):
                g.sq_file(p)


class DialogSettleTest(unittest.TestCase):
    def game(self):
        g = game.Game("e", "m", 47880, work="w", client=__file__)
        g.sent = []
        patch = mock.patch.object(game.Game, "sq", lambda self_, code, timeout=30, player_nr=0: g.sent.append(code) or "1")
        patch.start()
        self.addCleanup(patch.stop)
        return g

    def clock(self, sleep_effect=None):
        """time.sleep が時計を進める偽の時計。戻り値は sleep に渡った秒の一覧。"""
        now, slept = [0.0], []

        def sleep(sec):
            slept.append(sec)
            now[0] += sec
            if sleep_effect:
                sleep_effect(len(slept))
        for name, fn in (("monotonic", lambda: now[0]), ("sleep", sleep)):
            patch = mock.patch.object(game.time, name, fn)
            patch.start()
            self.addCleanup(patch.stop)
        return slept

    def test_dialog_by_name_and_number(self):
        g = self.game()
        g.dialog("finances")
        g.dialog(15)
        g.dialog("list_factory")
        self.assertEqual(g.sent, ["return gui.open_dialog_tool(5)", "return gui.open_dialog_tool(15)",
                                  "return gui.open_dialog_tool(18)"])

    def test_dialog_numbers_match_docs(self):
        # 収入・編成一覧・産業一覧・貨物の窓（#41・#42・#59 で使った番号）
        self.assertEqual((game.DIALOGS["finances"], game.DIALOGS["list_convoi"], game.DIALOGS["list_goods"],
                          game.DIALOGS["list_factory"]), (5, 15, 17, 18))
        with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "docs", "game-check.md"), encoding="utf-8") as f:
            text = f.read()
        for name, nr in game.DIALOGS.items():
            self.assertIn(f"| {nr} | `{name}` |", text, name)

    def test_dialog_rejects_unknown(self):
        g = self.game()
        for bad in ("nothing", -1, None, True, 1.5):
            with self.assertRaises(ValueError, msg=repr(bad)):
                g.dialog(bad)
        self.assertEqual(g.sent, [])

    def test_settle_speeds_up_then_restores(self):
        g = self.game()
        slept = self.clock()
        g.settle(7)
        self.assertAlmostEqual(sum(slept), 7)
        self.assertLessEqual(max(slept), game.FATAL_POLL)
        self.assertEqual(g.sent, ["debug.set_game_speed(64); return 1", "debug.set_game_speed(1); return 1"])

    def test_settle_restores_speed_when_interrupted(self):
        g = self.game()
        with mock.patch.object(game.time, "sleep", side_effect=KeyboardInterrupt):
            with self.assertRaises(KeyboardInterrupt):
                g.settle(7)
        self.assertEqual(g.sent[-1], "debug.set_game_speed(1); return 1")

    def test_settle_stops_waiting_when_fatal(self):
        # 待ちの途中の FATAL は、秒数を待ち切らずに知らせる（#142）
        g = self.game()

        def die(n):
            if n == 3:
                g.fatal_message = "FATAL ERROR: x - while settling"
        slept = self.clock(die)
        with mock.patch.object(g, "check_fatal", lambda: game.Game.check_fatal(g)), \
                mock.patch.object(g, "fatal", lambda: g.fatal_message):
            with self.assertRaises(game.GameFatalError):
                g.settle(600)
        self.assertEqual(len(slept), 3)

    def ticking(self, *ticks):
        """ticks を順に返す偽のゲーム（最後の値は何度でも返す）。"""
        g, rest = self.game(), list(ticks)

        def sq(self_, code, timeout=30, player_nr=0):
            g.sent.append(code)
            return str(rest.pop(0) if len(rest) > 1 else rest[0]) if code == "return world.get_time().ticks" else "1"
        patch = mock.patch.object(game.Game, "sq", sq)
        patch.start()
        self.addCleanup(patch.stop)
        return g

    def speeds(self, g):
        return [int(c.split("(")[1].split(")")[0]) for c in g.sent if c.startswith("debug.set_game_speed")]

    def test_wait_built_waits_game_ticks_then_restores(self):
        self.assertGreater(game.BUILD_TICKS, 5000)  # 本体は 5000 tick を超えたら建設中の絵を終える
        g = self.ticking(1000, 3000, 1000 + game.BUILD_TICKS, 1001 + game.BUILD_TICKS)
        slept = self.clock()
        g.wait_built()
        self.assertEqual(len(slept), 2)  # ちょうどの tick ではまだ待つ
        self.assertEqual(self.speeds(g), [game.BUILD_SPEED, 1])
        for c in g.sent:
            game.check_squirrel(c)

    def test_wait_built_counts_again_when_ticks_are_reset(self):
        g = self.ticking(9000, 100, 200 + game.BUILD_TICKS)
        slept = self.clock()
        g.wait_built()
        self.assertEqual(len(slept), 1)

    def test_wait_built_fails_at_time_limit_and_restores(self):
        g = self.ticking(1000)  # 時刻が進まない
        slept = self.clock()
        with self.assertRaisesRegex(RuntimeError, "5 秒たっても"):
            g.wait_built(timeout=5)
        self.assertLess(sum(slept), 6)
        self.assertEqual(self.speeds(g), [game.BUILD_SPEED, 1])

    def test_wait_built_restores_speed_when_interrupted(self):
        g = self.ticking(1000)
        with mock.patch.object(game.time, "sleep", side_effect=KeyboardInterrupt):
            with self.assertRaises(KeyboardInterrupt):
                g.wait_built()
        self.assertEqual(self.speeds(g), [game.BUILD_SPEED, 1])

    def test_wait_built_stops_when_fatal(self):
        g = self.ticking(1000)

        def die(n):
            if n == 3:
                g.fatal_message = "FATAL ERROR: x - while building"
        slept = self.clock(die)
        with mock.patch.object(g, "fatal", lambda: g.fatal_message):
            with self.assertRaises(game.GameFatalError):
                g.wait_built()
        self.assertEqual(len(slept), 3)


class PlayerNrTest(unittest.TestCase):
    """player_nr（公共のプレーヤー）で流す（#142）。"""

    def client_args(self, call):
        g = game.Game("e", "m", 47880, work="w", client=__file__)
        sent = []

        def client(self_, *args, timeout):
            sent.append(args)
            return subprocess.CompletedProcess(args, 0, '{"result": "1"}\n', "")
        with mock.patch.object(game.Game, "_client", client):
            call(g)
        return sent[-1]

    def test_sq_passes_player_nr_to_client(self):
        self.assertEqual(self.client_args(lambda g: g.sq("return 1")), ("--player-nr", "0", "--run-squirrel", "return 1"))
        self.assertEqual(self.client_args(lambda g: g.sq("return 1", player_nr=1))[:2], ("--player-nr", "1"))

    def test_helpers_use_the_same_player_in_script_and_call(self):
        for call in (lambda g: g.road(1, 2, 3, 4, player_nr=1), lambda g: g.station(1, 2, "s", player_nr=1),
                     lambda g: g.climate(1, 2, 3, 4, "desert", player_nr=1), lambda g: g.city_road(1, 2, 3, 4)):
            args = self.client_args(call)
            self.assertEqual(args[:2], ("--player-nr", "1"))
            self.assertIn("player_x(1)", args[3])
        self.assertIn("player_x(0)", self.client_args(lambda g: g.road(1, 2, 3, 4))[3])

    def test_city_road(self):
        self.assertEqual(self.client_args(lambda g: g.city_road(1, 2, 3, 4, z=5))[3],
                         'return command_x(tool_build_cityroad).work(player_x(1), coord3d(1,2,5), coord3d(3,4,5), "")')

    def test_sq_file_passes_player_nr(self):
        with tempfile.TemporaryDirectory() as t:
            p = os.path.join(t, "a.nut")
            put(p, "return 1")
            self.assertEqual(self.client_args(lambda g: g.sq_file(p, player_nr=1))[:2], ("--player-nr", "1"))

    def test_bad_player_nr(self):
        g = game.Game("e", "m", 47880, work="w", client=__file__)
        for bad in (-1, 16, True, "1", None):
            with self.assertRaises(ValueError, msg=repr(bad)):
                g.sq("return 1", player_nr=bad)

    def test_player_directive(self):
        calls = []

        class G:
            def sq(self, code, timeout=30, player_nr=0):
                calls.append((code, player_nr))
                return "ok"
        game.run_command(G(), "@player 1 return 1")
        self.assertEqual(calls, [("return 1", 1)])
        for bad in ("@player", "@player 1", "@player x return 1", "@player 1 @capture a.png"):
            with self.assertRaises(ValueError, msg=bad):
                game.run_command(G(), bad)

    def test_main_send_wraps_player_nr(self):
        sent = []
        argv = ["game.py", "--port", "47880", "--player-nr", "1", "--send", "return 1"]
        with mock.patch.object(game, "send_command", lambda inbox, text, timeout: sent.append(text) or (True, "")), \
                mock.patch.object(sys, "argv", argv), self.assertRaises(SystemExit):
            game.main()
        self.assertEqual(sent, ["@player 1 return 1"])
        with mock.patch.object(sys, "argv", argv[:-1] + ["@capture a.png"]), self.assertRaises(SystemExit) as cm:
            game.main()
        self.assertIn("--player-nr", str(cm.exception.code))


PARENT = """
import os, subprocess, sys, time
sys.path.insert(0, {tools!r})
import game
job = game.JobObject()
child = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(120)"])
print(child.pid, job.assign(child), flush=True)
time.sleep(120)
"""


@unittest.skipUnless(os.name == "nt", "Job Object は Windows だけ")
class JobObjectTest(unittest.TestCase):
    def test_child_dies_when_parent_is_force_killed(self):
        tools = os.path.dirname(os.path.abspath(__file__))
        parent = subprocess.Popen([sys.executable, "-X", "utf8", "-c", PARENT.format(tools=tools)], stdout=subprocess.PIPE, text=True)
        try:
            pid, assigned = parent.stdout.readline().split()
            pid = int(pid)
            self.assertEqual(assigned, "True")
            self.assertTrue(game.alive(pid))
            parent.kill()  # TaskStop と同じ強制終了（with も finally も走らない）
            parent.wait(timeout=10)
            for _ in range(50):
                if not game.alive(pid):
                    break
                time.sleep(0.1)
            self.assertFalse(game.alive(pid), "親の強制終了の後も子が残った")
        finally:
            parent.kill()
            parent.stdout.close()
            if "pid" in locals() and game.alive(pid):
                subprocess.run(["taskkill", "/PID", str(pid), "/F"], capture_output=True)


class ClimateMonthTest(unittest.TestCase):
    """気候を塗る手と、月を進める手（#109・#1665）。ゲームは偽物。"""

    def game(self, months=()):
        """months は読むたびの月。0 = 最初の年の 1 月からの月の数で、12 以上は翌年（最後の値は何度でも返す）。"""
        g = game.Game("e", "m", 47880, work="w", client=__file__)
        g.sent, g.speeds = [], []   # speeds は本体に入った速さ（月を読む命令の中で決まる分も）
        rest = list(months)

        def sq(self_, code, timeout=30, player_nr=0):
            g.sent.append(code)
            if not code.startswith("local t = world.get_time(); "):
                if m := re.fullmatch(r"debug\.set_game_speed\((\d+)\); return 1", code):
                    g.speeds.append(int(m[1]))
                return "1"
            month = 1930 * 12 + (rest.pop(0) if len(rest) > 1 else rest[0])
            if m := re.search(r"set_game_speed\(m >= (\d+) \? 1 : m >= (\d+) \? (\d+) : (\d+)\); return m$", code):
                want, near, slow, fast = map(int, m.groups())
                g.speeds.append(1 if month >= want else slow if month >= near else fast)
            return str(month)
        patch = mock.patch.object(game.Game, "sq", sq)
        patch.start()
        self.addCleanup(patch.stop)
        return g

    def test_climate_paints_rectangle(self):
        g = self.game()
        g.climate(1, 2, 3, 4, "desert")
        g.climate(1, 2, 3, 4, 7, z=14)
        self.assertEqual(g.sent, [
            'return command_x(tool_set_climate).work(player_x(0), coord3d(1,2,0), coord3d(3,4,0), "1")',
            'return command_x(tool_set_climate).work(player_x(0), coord3d(1,2,14), coord3d(3,4,14), "7")'])
        for c in g.sent:
            game.check_squirrel(c)

    def test_climate_rejects_water_and_unknown(self):
        g = self.game()
        for bad in (0, 8, -1, "water", "snow", None, True, 1.0):
            with self.assertRaises(ValueError, msg=repr(bad)):
                g.climate(1, 1, 2, 2, bad)
        self.assertEqual(g.sent, [])

    def test_season_table(self):
        # 本体の month_to_season（1〜3 月 冬・4〜5 月 春・6〜9 月 夏・10〜11 月 秋・12 月 冬）
        self.assertEqual(game.MONTH_TO_SEASON, (2,) * 3 + (3,) * 2 + (0,) * 4 + (1,) * 2 + (2,))
        # 撮る月が、その季節（0 夏・1 秋・2 冬・3 春）に当たる
        for name, nr in (("summer", 0), ("autumn", 1), ("winter", 2), ("spring", 3)):
            self.assertEqual(game.MONTH_TO_SEASON[game.SEASON_MONTHS[name]], nr, name)

    NORMAL = "debug.set_game_speed(1); return 1"

    def test_wait_month_advances_then_restores_speed(self):
        g = self.game([3, 4, 5, 6])
        with mock.patch.object(game.time, "sleep"):
            g.wait_month(6)
        self.assertEqual(g.speeds, [64, 64, 1])
        self.assertEqual(len(g.sent), 4)  # 月を読む命令が速さも戻す（読んでから戻すまでに月が進まない）
        for c in g.sent:
            game.check_squirrel(c)

    def test_wait_month_speed_for_shots(self):
        # 速く進めるのは 2 か月前に入るまで。PC が混んで読みが遅れても、撮る月を過ぎないように（#1665）
        for months, want in (([1, 2, 3, 4, 5, 6], [200, 200, 64, 64, 1]), ([5, 5, 6], [64, 1]), ([2, 3, 3, 6], [200, 200, 1])):
            g = self.game(months)
            with mock.patch.object(game.time, "sleep"):
                g.wait_month(6, speed=game.SHOT_MONTH_SPEED)
            self.assertEqual(g.speeds, want, months)
        g = self.game([4, 5, 6])
        with mock.patch.object(game.time, "sleep"):
            g.wait_month(6, speed=16)   # 遅い速さを渡したときは、目的の月の前も速くしない
        self.assertEqual(g.speeds, [16, 1])

    def test_wait_month_goes_to_next_year(self):
        g = self.game([9, 10, 11, 12])
        with mock.patch.object(game.time, "sleep"):
            g.wait_month(0)
        self.assertEqual(g.speeds, [64, 64, 1])

    def test_wait_month_fails_when_month_is_passed(self):
        # 読みが遅れて月を飛び越した。翌年まで進めず、速さを戻して失敗にする（#1665）
        for months in ([4, 5, 7], [4, 4, 8], [10, 11, 13]):
            g = self.game(months)
            target = 0 if months[0] == 10 else 6
            with mock.patch.object(game.time, "sleep"), self.assertRaisesRegex(RuntimeError, "過ぎた", msg=months):
                g.wait_month(target)
            self.assertEqual(g.speeds, [64, 1], months)

    def test_wait_month_does_nothing_when_already_there(self):
        g = self.game([6])
        g.wait_month(6)
        self.assertEqual(g.speeds, [])

    def test_wait_month_restores_speed_on_timeout_and_interrupt(self):
        g = self.game([1])
        with mock.patch.object(game.time, "sleep"), mock.patch.object(game.time, "monotonic", side_effect=[0, 0, 999]):
            with self.assertRaisesRegex(RuntimeError, "10 秒たっても"):
                g.wait_month(6, timeout=10)
        self.assertEqual(g.sent[-1], self.NORMAL)
        g.sent.clear()
        with mock.patch.object(game.time, "sleep", side_effect=KeyboardInterrupt):
            with self.assertRaises(KeyboardInterrupt):
                g.wait_month(6)
        self.assertEqual(g.sent[-1], self.NORMAL)

    def test_wait_month_rejects_bad_month(self):
        g = self.game([1])
        for bad in (-1, 12, "6", None, True):
            with self.assertRaises(ValueError, msg=repr(bad)):
                g.wait_month(bad)
        self.assertEqual(g.sent, [])


class InboxTest(unittest.TestCase):
    """開いたままのゲームへ命令を流す入口（#85）。ゲームは偽物。"""

    class Fake:
        proc = None

        def __init__(self):
            self.calls = []

        def sq(self, code, timeout=30):
            self.calls.append(("sq", code))
            if code == "boom":
                raise RuntimeError("bad")
            return "r:" + code

        def capture(self, path):
            self.calls.append(("capture", path))

        def dialog(self, which):
            self.calls.append(("dialog", which))
            return "d"

        def settle(self, sec):
            self.calls.append(("settle", sec))

        def wait_built(self):
            self.calls.append(("built",))

        def wait_month(self, month):
            self.calls.append(("month", month))

        fatal_message = None

        def fatal(self):
            return self.fatal_message

        def check_fatal(self):
            if self.fatal_message is not None:
                raise game.GameFatalError(self.fatal_message)

    def test_serve_stops_when_fatal_while_idle(self):
        g = self.Fake()
        g.fatal_message = "FATAL ERROR: x - idle"
        with tempfile.TemporaryDirectory() as t:
            with self.assertRaises(game.GameFatalError):
                game.serve_inbox(g, os.path.join(t, "inbox"), 30, 0.01, lambda *_: None)

    def test_serve_writes_out_then_stops_when_command_hits_fatal(self):
        class Dies(self.Fake):
            def sq(self, code, timeout=30):
                self.fatal_message = "FATAL ERROR: x - during command"
                self.check_fatal()

        with tempfile.TemporaryDirectory() as t:
            inbox = os.path.join(t, "inbox")
            put(os.path.join(inbox, "1.cmd"), "return 1")
            put(os.path.join(inbox, "2.cmd"), "return 2")
            with mock.patch.object(game, "FATAL_SEND_WAIT", 0), self.assertRaises(game.GameFatalError):
                game.serve_inbox(Dies(), inbox, 30, 0.01, lambda *_: None)
            with open(os.path.join(inbox, "1.out"), encoding="utf-8") as f:
                out = f.read()
            self.assertTrue(out.startswith("error\n"))
            self.assertIn("during command", out)
            # 待っていた次の命令は流さず、理由を返す（#142）
            self.assertFalse(os.path.exists(os.path.join(inbox, "2.cmd")))
            with open(os.path.join(inbox, "2.out"), encoding="utf-8") as f:
                out = f.read()
            self.assertTrue(out.startswith("error\n"))
            self.assertIn("流さなかった", out)
            self.assertIn("during command", out)

    def test_run_command(self):
        g = self.Fake()
        self.assertEqual(game.run_command(g, "return 1"), "r:return 1")
        game.run_command(g, "@capture a.png")
        game.run_command(g, "@dialog 5")
        game.run_command(g, "@dialog finances")
        game.run_command(g, "@settle")
        game.run_command(g, "@settle 3")
        self.assertEqual(game.run_command(g, "@built"), "built")
        self.assertEqual(g.calls[1:], [("capture", "a.png"), ("dialog", 5), ("dialog", "finances"),
                                       ("settle", 15), ("settle", 3), ("built",)])
        with self.assertRaises(ValueError):
            game.run_command(g, "@nothing")
        with self.assertRaises(ValueError):
            game.run_command(g, "@capture")
        game.run_command(g, "@month 0")
        self.assertEqual(g.calls[-1], ("month", 0))
        with self.assertRaises(ValueError):
            game.run_command(g, "@month winter")

    def test_capture_at_directive(self):
        calls = []

        class G:
            def capture_at(self, path, x, y, zoom=3):
                calls.append((path, x, y, zoom))
                return (896, 576)
        self.assertEqual(game.run_command(G(), "@capture_at 44,40 my dir/a.png"), "my dir/a.png 中心=(896,576)")
        game.run_command(G(), "@capture_at 44,40,0 a.png")
        self.assertEqual(calls, [("my dir/a.png", 44, 40, 3), ("a.png", 44, 40, 0)])
        for bad in ("@capture_at", "@capture_at 44,40", "@capture_at a.png", "@capture_at 44 a.png",
                    "@capture_at -1,40 a.png", "@capture_at 44,40,10 a.png", "@capture_at 1,2,3,4 a.png"):
            with self.assertRaises(ValueError, msg=bad):
                game.run_command(G(), bad)

    def test_capture_at_jumps_then_captures(self):
        calls = []
        g = object.__new__(game.Game)
        g.jump = lambda x, y, zoom: calls.append(("jump", x, y, zoom)) or (1, 2)
        g.capture = lambda path: calls.append(("capture", path))
        with mock.patch.object(game, "JUMP_WAIT", 0):
            self.assertEqual(g.capture_at("a.png", 44, 40, 2), (1, 2))
        self.assertEqual(calls, [("jump", 44, 40, 2), ("capture", "a.png")])

    def test_capture_at_removes_old_image_when_jump_fails(self):
        def jump(x, y, zoom):
            raise RuntimeError("飛べない")
        g = object.__new__(game.Game)
        g.jump = jump
        with tempfile.TemporaryDirectory() as t:
            path = os.path.join(t, "a.png")
            put(path, "old")
            with self.assertRaises(RuntimeError):
                g.capture_at(path, 600, 100)
            self.assertFalse(os.path.exists(path))

    def test_main_at_captures_at_position_after_scripts(self):
        calls = []

        class FakeGame:
            left_over = False

            def __init__(self, *args, **kwargs):
                pass

            def __enter__(self):
                return self

            def __exit__(self, *exc):
                return False

            def sq_file(self, path, player_nr=0):
                calls.append(("script", path))

            def capture(self, path):
                calls.append(("capture", path))

            def capture_at(self, path, x, y, zoom=3):
                calls.append(("capture_at", path, x, y, zoom))
                return (1, 2)

            def check_fatal(self):
                pass

        argv = ["game.py", "--port", "47880", "--env", "e", "--save", "s",
                "--script", "a.nut", "--capture", "a.png", "--at", "44,40,5"]
        with mock.patch.object(game, "Game", FakeGame), mock.patch.object(sys, "argv", argv):
            game.main()
        self.assertEqual(calls, [("script", "a.nut"), ("capture_at", "a.png", 44, 40, 5)])

    def test_main_at_argument_errors_before_launch(self):
        base = ["game.py", "--port", "47880"]
        for extra, word in ((["--at", "1,2"], "--capture"), (["--at", "1", "--capture", "a.png"], "--at"),
                            (["--at", "1,2", "--send", "return 1"], "@capture_at")):
            with mock.patch.object(sys, "argv", base + extra), self.assertRaises(SystemExit) as cm:
                game.main()
            self.assertIn(word, str(cm.exception.code), extra)

    def test_main_send_resolves_capture_at_path(self):
        sent = []
        argv = ["game.py", "--port", "47880", "--send", "@capture_at 1,2,3 work/a.png"]
        with mock.patch.object(game, "send_command", lambda inbox, text, timeout: sent.append(text) or (True, "")), \
                mock.patch.object(sys, "argv", argv), self.assertRaises(SystemExit):
            game.main()
        self.assertEqual(sent, [f"@capture_at 1,2,3 {os.path.abspath('work/a.png')}"])

    def test_host_path_reads_git_bash_form(self):
        # Git Bash は、文の中のパスを直さずに渡す（#1626）。/c/… を abspath にかけると E:\c\… になる
        import ntpath
        for given in ("/c/tmp/a.png", "C:/tmp/a.png", "C:\\tmp\\a.png"):
            self.assertEqual(ntpath.normpath(game.host_path(given, windows=True)), "C:\\tmp\\a.png", given)
        self.assertEqual(game.host_path("/e/a.png", windows=True), "E:/a.png")
        self.assertEqual(game.host_path("/c", windows=True), "C:/")
        for same in ("work/a.png", "a.png", "//server/share/a.png", ""):
            self.assertEqual(game.host_path(same, windows=True), same)
        for bad in ("/tmp/a.png", "/a.png", "/cc/a.png"):
            with self.assertRaises(ValueError, msg=bad) as cm:
                game.host_path(bad, windows=True)
            self.assertIn("C:/", str(cm.exception))
        for posix in ("/c/a.png", "/tmp/a.png"):
            self.assertEqual(game.host_path(posix, windows=False), posix)

    def test_main_send_converts_git_bash_path(self):
        sent = []
        for text in ("@capture /c/tmp/a.png", "@capture_at 1,2,3 /c/tmp/a.png"):
            argv = ["game.py", "--port", "47880", "--send", text]
            with mock.patch.object(game, "WINDOWS", True), mock.patch.object(sys, "argv", argv), \
                    mock.patch.object(game, "send_command", lambda inbox, t, timeout: sent.append(t) or (True, "")), \
                    self.assertRaises(SystemExit):
                game.main()
        self.assertEqual(sent, [f"@capture {os.path.abspath('C:/tmp/a.png')}",
                                f"@capture_at 1,2,3 {os.path.abspath('C:/tmp/a.png')}"])

    def test_unknown_slash_path_stops_before_anything(self):
        def never(*args, **kwargs):
            raise AssertionError("ここまで来てはいけない")
        base = ["game.py", "--port", "47880"]
        launch = ["--env", "e", "--save", "s"]
        for extra in (["--send", "@capture /tmp/a.png"], ["--send", "@capture_at 1,2 /tmp/a.png"],
                      launch + ["--capture", "/tmp/a.png"], launch + ["--work", "/tmp/w"],
                      ["--env", "/tmp/e", "--save", "s"]):
            with mock.patch.object(game, "WINDOWS", True), mock.patch.object(sys, "argv", base + extra), \
                    mock.patch.object(game, "send_command", never), mock.patch.object(game, "Game", never), \
                    self.assertRaises(SystemExit) as cm:
                game.main()
            self.assertIn("C:/", str(cm.exception.code), extra)

    def test_capture_writes_git_bash_path_to_the_drive(self):
        # 撮る所は偽物にして、実際のドライブには何も作らない
        taken, moved = [], []
        g = object.__new__(game.Game)
        g._capture_once = lambda path, timeout=30: taken.append(path)
        with mock.patch.object(game, "WINDOWS", True), mock.patch.object(os, "replace", lambda a, b: moved.append(b)), \
                mock.patch.object(os.path, "isfile", lambda p: False):
            g.capture("/c/tmp/a.png", keep_mark=True)
        self.assertEqual((taken, moved), (["C:/tmp/a.png.part.png"], ["C:/tmp/a.png"]))

    def test_main_passes_converted_capture_and_work(self):
        got = []

        class FakeGame:
            left_over = False

            def __init__(self, *args, **kwargs):
                got.append(kwargs["work"])

            def __enter__(self):
                return self

            def __exit__(self, *exc):
                return False

            def capture(self, path):
                got.append(path)

            def check_fatal(self):
                pass

        argv = ["game.py", "--port", "47880", "--env", "e", "--save", "s", "--work", "/c/tmp/w", "--capture", "/c/tmp/a.png"]
        with mock.patch.object(game, "WINDOWS", True), mock.patch.object(game, "Game", FakeGame), \
                mock.patch.object(sys, "argv", argv):
            game.main()
        self.assertEqual(got, ["C:/tmp/w", "C:/tmp/a.png"])

    def test_capture_rejects_unknown_slash_path_without_side_effects(self):
        # 見張る側（@capture・@capture_at）と、Game を直に使う道具の口。飛ぶ・フォルダを作るより前に止まる
        g = object.__new__(game.Game)
        with mock.patch.object(game, "WINDOWS", True), mock.patch.object(os, "makedirs") as made:
            for text in ("@capture /tmp/a.png", "@capture_at 1,2 /tmp/a.png"):
                with self.assertRaisesRegex(ValueError, "C:/", msg=text):
                    game.run_command(g, text)
        made.assert_not_called()

    def test_serve_and_send_round_trip(self):
        import threading
        with tempfile.TemporaryDirectory() as t:
            inbox = os.path.join(t, "inbox")
            g = self.Fake()
            th = threading.Thread(target=game.serve_inbox, args=(g, inbox, 30, 0.02, lambda *_: None))
            th.start()
            while not os.path.isdir(inbox):
                time.sleep(0.01)
            self.assertEqual(game.send_command(inbox, "return 1", 5), (True, "r:return 1"))
            ok, body = game.send_command(inbox, "boom", 5)
            self.assertFalse(ok)
            self.assertIn("RuntimeError: bad", body)
            self.assertEqual(game.send_command(inbox, "return 2", 5), (True, "r:return 2"))  # 失敗の後も続く
            self.assertEqual(game.send_command(inbox, "@quit", 5), (True, "bye"))
            th.join(5)
            self.assertFalse(th.is_alive())

    def test_idle_limit_stops(self):
        with tempfile.TemporaryDirectory() as t:
            game.serve_inbox(self.Fake(), os.path.join(t, "inbox"), 0.1, 0.02, lambda *_: None)

    def test_send_fails_fast_when_inbox_disappears(self):
        import shutil
        import threading
        with tempfile.TemporaryDirectory() as t:
            inbox = os.path.join(t, "inbox")
            os.makedirs(inbox)
            threading.Timer(0.3, shutil.rmtree, args=(inbox,)).start()
            start = time.monotonic()
            with self.assertRaises(RuntimeError):
                game.send_command(inbox, "return 1", 30)
            self.assertLess(time.monotonic() - start, 10)

    def test_withdrawn_command_does_not_crash_server(self):
        real_open = open
        calls = []

        def flaky(path, *a, **k):
            if str(path).endswith(".cmd") and not calls:
                calls.append(1)
                raise FileNotFoundError(path)
            return real_open(path, *a, **k)

        with tempfile.TemporaryDirectory() as t:
            inbox = os.path.join(t, "inbox")
            os.makedirs(inbox)
            put(os.path.join(inbox, "1.cmd"), "@quit")
            with mock.patch("builtins.open", flaky):
                game.serve_inbox(self.Fake(), inbox, 30, 0.01, lambda *_: None)
            self.assertTrue(os.path.isfile(os.path.join(inbox, "1.out")))

    def test_waiting_send_says_which_command_is_running(self):
        # 前の命令が長くて順番が来なかった 2 つ目の送りに、理由を返す（#142）
        release = threading.Event()
        self.addCleanup(release.set)  # 途中で落ちても見張りの待ちを解く

        class Slow(self.Fake):
            def sq(self, code, timeout=30, player_nr=0):
                if code.startswith("long"):
                    release.wait(10)
                return "done"

        with tempfile.TemporaryDirectory() as t:
            inbox = os.path.join(t, "inbox")
            th = threading.Thread(target=game.serve_inbox, args=(Slow(), inbox, 30, 0.02, lambda *_: None))
            th.start()
            first = []
            while not os.path.isdir(inbox):
                time.sleep(0.01)
            sender = threading.Thread(target=lambda: first.append(game.send_command(inbox, "long_one()", 10)))
            sender.start()
            while not os.path.isfile(os.path.join(inbox, game.BUSY)):
                time.sleep(0.01)
            with self.assertRaises(RuntimeError) as cm:
                game.send_command(inbox, "return 2", 0.3)
            self.assertIn("long_one()", str(cm.exception))
            self.assertIn("順番が来なかった", str(cm.exception))
            self.assertEqual([n for n in os.listdir(inbox) if n.endswith(".cmd")], [])  # 取り下げた
            release.set()
            sender.join(10)
            self.assertEqual(first, [(True, "done")])
            self.assertFalse(os.path.exists(os.path.join(inbox, game.BUSY)))
            game.send_command(inbox, "@quit", 5)
            th.join(5)

    def test_busy_file_failure_does_not_stop_the_command(self):
        # 送る側が busy を開いている間の PermissionError で、命令を失わない（#142）
        with tempfile.TemporaryDirectory() as t:
            inbox = os.path.join(t, "inbox")
            put(os.path.join(inbox, "1.cmd"), "@quit")
            real = game.write_result

            def locked(path, body):
                if os.path.basename(path) == game.BUSY:
                    raise PermissionError(path)
                real(path, body)
            with mock.patch.object(game, "write_result", locked):
                game.serve_inbox(self.Fake(), inbox, 30, 0.01, lambda *_: None)
            self.assertTrue(os.path.isfile(os.path.join(inbox, "1.out")))

    def test_send_without_game_fails(self):
        with tempfile.TemporaryDirectory() as t:
            with self.assertRaises(RuntimeError):
                game.send_command(os.path.join(t, "inbox"), "return 1", 1)


class DriveLangTest(unittest.TestCase):
    """通行の向きの切り替えと言語の引数（#245）。ゲームは起動せず、設定の窓を偽物で置き換える。"""
    WX, WY, WH = 100, 50, 700

    def fake(self, left=True, signals=False, effective=True, readable=True, tmp=None):
        """設定の窓を持つ偽のゲーム。effective が False ならクリックしても値が変わらない。"""
        from PIL import Image
        g = game.Game("e", "m", 47880, work=tmp, client=__file__)
        state = {"drive_left": left, "signals_on_left": signals, "open": False}
        g.log = log = []

        def sq(code, timeout=30, player_nr=0):
            log.append(code)
            if "open_dialog_tool" in code:
                state["open"] = True
            elif "close_all_windows" in code:
                state["open"] = False
            elif "get_windows" in code:
                return f"{self.WX},{self.WY},{self.WH}" if state["open"] else ""
            elif "get_drive_on_left" in code:
                return "true" if state["drive_left"] else "false"
            elif "gui.click" in code:
                x, y = (int(v) for v in code[code.index("(") + 1:code.index(")")].split(","))
                self.assertEqual(x, self.WX + game.BOX_X)
                for name, by in game.DRIVE_BOXES.items():
                    if y == self.WY + by and effective:
                        state[name] = not state[name]
            return "1"

        def capture(path, timeout=30, keep_mark=False):
            self.assertTrue(keep_mark)  # 窓のチェックを読む撮影は、世界の外へのクリックを送らない
            im = Image.new("RGB", (400, 900), (30, 30, 30) if not readable else game.BOX_OFF)
            for name, by in game.DRIVE_BOXES.items():
                if readable:
                    im.putpixel((self.WX + game.BOX_X, self.WY + by), game.BOX_ON if state[name] else game.BOX_OFF)
            im.save(path)

        g.sq, g.capture = sq, capture
        g.state = state
        return g

    def run_set(self, side, **kw):
        with tempfile.TemporaryDirectory() as t, mock.patch.object(game.time, "sleep", lambda s: None):
            g = self.fake(tmp=t, **kw)
            g.set_drive(side)
            return g

    def clicks(self, g):
        return [c for c in g.log if "gui.click" in c]

    def test_right_from_left_map(self):
        g = self.run_set("right", left=True, signals=False)
        self.assertEqual(self.clicks(g), [f"gui.click({self.WX + game.BOX_X}, {self.WY + game.DRIVE_BOXES['drive_left']}); return 1"])
        self.assertEqual((g.state["drive_left"], g.state["signals_on_left"]), (False, False))
        self.assertEqual(g.log[-1], "return settings.get_drive_on_left()")  # 閉じた後に確かめた

    def test_right_also_clears_signals(self):
        g = self.run_set("right", left=True, signals=True)
        self.assertEqual(len(self.clicks(g)), 2)
        self.assertEqual((g.state["drive_left"], g.state["signals_on_left"]), (False, False))

    def test_right_already_right_clicks_nothing(self):
        g = self.run_set("right", left=False, signals=False)
        self.assertEqual(self.clicks(g), [])

    def test_left_from_right_map_keeps_signals(self):
        g = self.run_set("left", left=False, signals=False)
        self.assertEqual(len(self.clicks(g)), 1)
        self.assertEqual((g.state["drive_left"], g.state["signals_on_left"]), (True, False))

    def test_left_signals_sets_both(self):
        g = self.run_set("left-signals", left=False, signals=False)
        self.assertEqual(len(self.clicks(g)), 2)
        self.assertEqual((g.state["drive_left"], g.state["signals_on_left"]), (True, True))

    def test_left_signals_on_left_map_still_checks_signals(self):
        g = self.run_set("left-signals", left=True, signals=False)
        self.assertEqual(len(self.clicks(g)), 1)
        self.assertTrue(g.state["signals_on_left"])

    def test_left_signals_stops_when_signals_box_stays_off(self):
        original = self.fake

        def fake(**kw):
            g = original(**kw)
            sq = g.sq
            signals_y = self.WY + game.DRIVE_BOXES["signals_on_left"]

            def stubborn(code, **k):  # signals_on_left のクリックだけ効かない
                if "gui.click" in code and code.endswith(f", {signals_y}); return 1"):
                    g.log.append(code)
                    return "1"
                return sq(code, **k)

            g.sq = stubborn
            return g

        self.fake = fake
        with self.assertRaises(RuntimeError) as cm:
            self.run_set("left-signals", left=False, signals=False)
        self.assertIn("狙いと違う", str(cm.exception))

    def test_left_already_left_does_not_open_window(self):
        g = self.run_set("left", left=True)
        self.assertEqual(g.log, ["return settings.get_drive_on_left()"])

    def test_stops_when_value_does_not_change(self):
        with self.assertRaises(RuntimeError) as cm:
            self.run_set("right", left=True, effective=False)
        self.assertIn("切り替わらなかった", str(cm.exception))

    def test_stops_when_window_unreadable(self):
        with self.assertRaises(RuntimeError) as cm:
            self.run_set("right", left=True, readable=False)
        self.assertIn("読めない", str(cm.exception))

    def test_rejects_unknown_side(self):
        for bad in ("both", "", 1, True):
            with self.assertRaises(ValueError, msg=repr(bad)):
                game.drive_wants(bad)
        with self.assertRaises(ValueError):
            game.Game("e", "m", 47880, drive="up")
        self.assertIsNone(game.Game("e", "m", 47880).drive)

    def test_read_boxes(self):
        from PIL import Image
        im = Image.new("RGB", (300, 300), game.BOX_OFF)
        im.putpixel((10 + game.BOX_X, 20 + game.DRIVE_BOXES["drive_left"]), game.BOX_ON)
        self.assertEqual(game.read_boxes(im, 10, 20), {"drive_left": True, "signals_on_left": False})
        im.putpixel((10 + game.BOX_X, 20 + game.DRIVE_BOXES["signals_on_left"]), (1, 2, 3))
        self.assertIsNone(game.read_boxes(im, 10, 20))

    def test_lang_default_and_choice(self):
        cmd = game.launch_command("W", "map", 47880)
        self.assertEqual(cmd[cmd.index("-lang") + 1], "ja")
        cmd = game.launch_command("W", "map", 47880, lang="en")
        self.assertEqual(cmd[cmd.index("-lang") + 1], "en")
        self.assertEqual(game.Game("e", "m", 47880).lang, "ja")
        for bad in ("", "japanese", "j a", "-x", None, 1):
            with self.assertRaises(ValueError, msg=repr(bad)):
                game.launch_command("W", "map", 47880, lang=bad)

    def enter(self, drive, set_drive_error=None):
        """偽の本体で Game を with に入れる。set_drive・stop の呼びを返す。"""
        calls = []
        fake_proc = mock.Mock(pid=1, **{"poll.return_value": None})
        with tempfile.TemporaryDirectory() as t:
            g = game.Game("e", "m", 47880, work=os.path.join(t, "w"), client=__file__, drive=drive)
            os.makedirs(g.work)

            def set_drive(side, *a, **k):
                calls.append(("set_drive", side))
                if set_drive_error:
                    raise set_drive_error
            with mock.patch.object(game, "prepare_workdir"), mock.patch.object(game, "check_work"), \
                    mock.patch.object(game, "port_in_use", lambda p: False), \
                    mock.patch.object(game, "JobObject", side_effect=OSError("no job")), \
                    mock.patch.object(game.subprocess, "Popen", return_value=fake_proc), \
                    mock.patch.object(game.Game, "alive_mcp", lambda self_: False), \
                    mock.patch.object(game.Game, "check_fatal", lambda self_: None), \
                    mock.patch.object(game.Game, "sq", lambda self_, *a, **k: "1"), \
                    mock.patch.object(game.Game, "set_drive", lambda self_, side, *a, **k: set_drive(side)), \
                    mock.patch.object(game.Game, "stop", lambda self_: calls.append(("stop",))):
                try:
                    with g:
                        pass
                except RuntimeError as e:
                    calls.append(("error", str(e)))
        return calls

    def test_start_switches_drive_after_mcp_answers(self):
        self.assertEqual(self.enter("right"), [("set_drive", "right"), ("stop",)])
        self.assertEqual(self.enter("left"), [("set_drive", "left"), ("stop",)])
        self.assertEqual(self.enter(None), [("stop",)])  # 省けば切り替えない（今と同じ）

    def test_start_closes_game_when_switch_fails(self):
        calls = self.enter("right", RuntimeError("通行の向きが right に切り替わらなかった"))
        self.assertEqual(calls[0], ("set_drive", "right"))
        self.assertEqual(calls.count(("stop",)), 1)  # 失敗でも閉じる
        self.assertIn(("error", "通行の向きが right に切り替わらなかった"), calls)  # 起動中の無応答として待ち直さない

    def test_arguments(self):
        import argparse
        ap = argparse.ArgumentParser()
        game.add_drive_arguments(ap)
        self.assertEqual(game.game_options(ap.parse_args([])), {"drive": None, "lang": "ja"})
        self.assertEqual(game.game_options(ap.parse_args(["--drive", "right", "--lang", "en"])), {"drive": "right", "lang": "en"})
        with mock.patch("sys.stderr"), self.assertRaises(SystemExit):
            ap.parse_args(["--drive", "up"])

    def test_vehicle_check_tools_take_the_options(self):
        # 走らせる道具のすべてが --drive・--lang を Game に渡す（古い注記「変えられない」も残さない）
        d = os.path.join(os.path.dirname(os.path.abspath(__file__)), "vehicle_check")
        for name in ("air_run", "monorail_run", "narrow_run", "rail_curve_run", "rail_run", "run", "sound_run", "tram_run", "wide_run"):
            with open(os.path.join(d, name + ".py"), encoding="utf-8") as f:
                text = f.read()
            # 引数と起動は launch.py（add_drive_arguments・game_options はそこで呼ぶ）
            self.assertIn("launch.add_run_arguments(ap", text, name)
            self.assertIn("launch.open_game(args", text, name)
        with open(os.path.join(d, "run.py"), encoding="utf-8") as f:
            self.assertNotIn("スクリプトからは変えられない", f.read())


class WindowTest(Base):
    """最前面を奪わない起動（最小化・非アクティブ）と、戻す指定（#522）。"""

    def setUp(self):
        super().setUp()
        env = mock.patch.dict(os.environ)
        env.start()
        self.addCleanup(env.stop)
        os.environ.pop(game.FRONT_ENV, None)

    def test_front_from_argument_then_environment(self):
        self.assertFalse(game.resolve_front())
        for value, want in (("", False), ("0", False), ("1", True)):
            os.environ[game.FRONT_ENV] = value
            self.assertIs(game.resolve_front(), want, value)
        self.assertFalse(game.resolve_front(False))  # 引数が環境変数より先
        os.environ[game.FRONT_ENV] = "yes"
        with self.assertRaisesRegex(RuntimeError, game.FRONT_ENV):
            game.resolve_front()
        os.environ[game.FRONT_ENV] = "0"
        self.assertTrue(game.Game("e", "m", 47880, work="w", client=__file__, front=True).front)
        os.environ[game.FRONT_ENV] = "1"  # --front を持たない道具は、環境変数だけで手前に出す
        self.assertTrue(game.Game("e", "m", 47880, work="w", client=__file__).front)

    def test_option(self):
        import argparse
        ap = argparse.ArgumentParser()
        game.add_drive_arguments(ap)
        self.assertNotIn("front", game.game_options(ap.parse_args([])))  # 環境変数を上書きしない
        self.assertIs(game.game_options(ap.parse_args(["--front"]))["front"], True)

    @unittest.skipUnless(os.name == "nt", "STARTUPINFO は Windows だけ")
    def test_startup_info(self):
        si = game.startup_info(False)
        self.assertTrue(si.dwFlags & game.subprocess.STARTF_USESHOWWINDOW)
        self.assertEqual(si.wShowWindow, 7)  # SW_SHOWMINNOACTIVE。4（非アクティブで手前）では窓が隠れる
        self.assertIsNone(game.startup_info(True))

    def start(self, **kw):
        """start() を通して、(Popen に渡った startupinfo, 流した Squirrel) を返す。ゲームは起動しない。"""
        g = game.Game(self.env, "map", 47880, work=self.work, client=__file__, root=self.root, build=self.build, **kw)
        popen = mock.Mock(return_value=mock.Mock(pid=1, poll=lambda: None))
        codes = []

        def sq(self_, code, **k):
            codes.append(code)
            return "1"

        with mock.patch.object(game, "port_in_use", lambda p: False), \
                mock.patch.object(game.Game, "alive_mcp", lambda self_: False), \
                mock.patch.object(game, "JobObject", side_effect=OSError("no job")), \
                mock.patch.object(game.subprocess, "Popen", popen), \
                mock.patch.object(game.Game, "sq", sq), \
                mock.patch.object(game.Game, "set_drive", lambda self_, side: codes.append("set_drive")), \
                mock.patch.object(game.time, "sleep", lambda s: None):
            g.start()
        return popen.call_args.kwargs["startupinfo"], codes

    @unittest.skipUnless(os.name == "nt", "STARTUPINFO は Windows だけ")
    def test_start_is_minimized_and_parks_mouse(self):
        si, codes = self.start()
        self.assertEqual(si.wShowWindow, game.SW_SHOWMINNOACTIVE)
        self.assertEqual(sum("gui.click(-10000000" in c for c in codes), 1)

    @unittest.skipUnless(os.name == "nt", "STARTUPINFO は Windows だけ")
    def test_parks_mouse_before_and_after_drive_switch(self):
        _, codes = self.start(drive="right")
        steps = [c if c == "set_drive" else "click" for c in codes if c == "set_drive" or "gui.click" in c]
        self.assertEqual(steps, ["click", "set_drive", "click"])

    def test_start_in_front(self):
        si, codes = self.start(front=True)
        self.assertIsNone(si)
        self.assertEqual(sum("gui.click" in c for c in codes), 0)


class CursorMarkTest(unittest.TestCase):
    """マウスの升の印を見つけて、写らないように撮る（#265）。"""

    MARK = (248, 224, 0)

    def diamond(self, im, cx, cy, w, color=None, fill=False, thick=3):
        from PIL import ImageDraw
        color = color or self.MARK
        h = w // 2
        pts = [(cx, cy - h // 2), (cx + w // 2, cy), (cx, cy + h // 2), (cx - w // 2, cy)]
        d = ImageDraw.Draw(im)
        if fill:
            d.polygon(pts, fill=color)
        else:
            d.polygon(pts, outline=color)
            d.line(pts + [pts[0]], fill=color, width=thick)

    def find(self, im):
        with tempfile.TemporaryDirectory() as t:
            p = os.path.join(t, "a.png")
            im.save(p)
            return game.find_cursor_mark(p)

    def test_finds_the_mark_in_both_recorded_colors(self):
        from PIL import Image
        for color in ((248, 224, 0), (255, 230, 0)):
            im = Image.new("RGB", (1600, 900), (60, 130, 50))
            self.diamond(im, 900, 450, 256, color)
            self.assertTrue(self.find(im), color)

    def test_finds_the_mark_at_other_zooms(self):
        from PIL import Image
        for w in (64, 128, 512):
            im = Image.new("RGB", (1600, 900), (60, 130, 50))
            self.diamond(im, 800, 450, w)
            self.assertTrue(self.find(im), w)

    def test_no_mark_on_plain_screens(self):
        from PIL import Image
        self.assertFalse(self.find(Image.new("RGB", (1600, 900), (60, 130, 50))))

    def test_yellow_art_is_not_the_mark(self):
        from PIL import Image, ImageDraw
        base = lambda: Image.new("RGB", (1600, 900), (60, 130, 50))  # noqa: E731
        im = base()  # 黄の野原
        ImageDraw.Draw(im).rectangle((100, 100, 900, 700), fill=self.MARK)
        self.assertFalse(self.find(im))
        im = base()  # 黄の菱形（中まで塗った看板・屋根）
        self.diamond(im, 900, 450, 256, fill=True)
        self.assertFalse(self.find(im))
        im = base()  # 黄の細い線・小さな物
        ImageDraw.Draw(im).rectangle((300, 300, 320, 310), fill=self.MARK)
        ImageDraw.Draw(im).line((100, 800, 700, 800), fill=self.MARK, width=2)
        self.assertFalse(self.find(im))
        im = base()  # 黄の長方形の枠（菱形でない）
        ImageDraw.Draw(im).rectangle((600, 300, 856, 428), outline=self.MARK, width=3)
        self.assertFalse(self.find(im))
        im = base()  # 菱形の枠の形でも、色が違う（赤）
        self.diamond(im, 900, 450, 256, (200, 40, 40))
        self.assertFalse(self.find(im))

    def test_mark_next_to_a_big_yellow_field(self):
        from PIL import Image, ImageDraw
        im = Image.new("RGB", (1600, 900), (60, 130, 50))
        ImageDraw.Draw(im).rectangle((0, 100, 300, 500), fill=self.MARK)
        self.diamond(im, 900, 450, 256)
        self.assertTrue(self.find(im))

    def fake(self, marks):
        """撮るたびに marks の先頭から印の有無を返す偽の Game。"""
        g = game.Game("e", "m", 47880)
        g.log, g.shots = [], 0
        marks = list(marks)

        def sq(code, timeout=30, player_nr=0):
            g.log.append(code)
            return "1"

        def once(path, timeout=30):
            from PIL import Image
            g.shots += 1
            im = Image.new("RGB", (1600, 900), (60, 130, 50))
            if marks.pop(0):
                self.diamond(im, 900, 450, 256)
            im.save(path)
        g.sq, g._capture_once = sq, once
        return g

    def setUp(self):
        p = mock.patch.object(game.time, "sleep", lambda s: None)
        p.start()
        self.addCleanup(p.stop)

    def test_capture_rejects_zero_tries(self):
        with tempfile.TemporaryDirectory() as t:
            with self.assertRaises(ValueError):
                self.fake([False]).capture(os.path.join(t, "a.png"), tries=0)

    def test_big_yellow_field_does_not_hide_a_mark_elsewhere(self):
        from PIL import Image, ImageDraw
        im = Image.new("RGB", (1600, 900), (60, 130, 50))
        ImageDraw.Draw(im).rectangle((0, 100, 300, 500), fill=self.MARK)  # MARK_MAX_PIXELS を超える
        self.diamond(im, 900, 450, 256)
        self.assertTrue(self.find(im))
        self.assertFalse(self.find(Image.new("RGB", (1600, 900), self.MARK)))  # 全面が黄でも落ちずに終わる

    def test_capture_clears_the_mark_before_each_shot(self):
        with tempfile.TemporaryDirectory() as t:
            g = self.fake([False])
            g.capture(os.path.join(t, "a.png"))
            self.assertEqual(g.log, [f"gui.click({game.CURSOR_OFF[0]}, {game.CURSOR_OFF[1]}); return 1"])
            self.assertEqual(g.shots, 1)
            self.assertTrue(os.path.isfile(os.path.join(t, "a.png")))

    def test_capture_retakes_until_the_mark_is_gone(self):
        with tempfile.TemporaryDirectory() as t:
            g = self.fake([True, True, False])
            g.capture(os.path.join(t, "a.png"))
            self.assertEqual(g.shots, 3)
            self.assertEqual(len(g.log), 3)  # 撮り直すたびに消す

    def test_capture_fails_when_the_mark_stays(self):
        with tempfile.TemporaryDirectory() as t:
            g = self.fake([True] * game.CURSOR_TRIES)
            p = os.path.join(t, "a.png")
            with self.assertRaises(RuntimeError) as cm:
                g.capture(p)
            self.assertIn("印", str(cm.exception))
            self.assertEqual(g.shots, game.CURSOR_TRIES)
            self.assertFalse(os.path.isfile(p))  # 印の写った画像は残さない

    def test_stopped_capture_leaves_nothing_at_the_path(self):
        with tempfile.TemporaryDirectory() as t:
            g = self.fake([False])
            p = os.path.join(t, "a.png")

            def stop(path, timeout=30):
                with open(path, "wb") as f:
                    f.write(b"half")
                raise KeyboardInterrupt

            g._capture_once = stop
            with self.assertRaises(KeyboardInterrupt):
                g.capture(p)
            self.assertFalse(os.path.exists(p))

    def test_keep_mark_leaves_the_mark_and_sends_no_click(self):
        with tempfile.TemporaryDirectory() as t:
            g = self.fake([True])
            p = os.path.join(t, "a.png")
            g.capture(p, keep_mark=True)
            self.assertEqual((g.log, g.shots), ([], 1))
            self.assertTrue(game.find_cursor_mark(p))

    def test_off_click_passes_the_squirrel_check(self):
        game.check_squirrel(f"gui.click({game.CURSOR_OFF[0]}, {game.CURSOR_OFF[1]}); return 1")


class Utf8ClientTest(unittest.TestCase):
    """コードの日本語を化けさせずに本体へ送る（#362）。"""

    def test_sq_sends_japanese_as_utf8_through_the_client(self):
        # mcp_client.py と同じ形（send と main）の偽物。送った行をそのまま result に返す
        fake = r"""
import json, sys

class Sock:
    def sendall(self, data):
        self.data = data

def send(sock, message):
    sock.sendall(json.dumps(message).encode("utf-8"))

def main():
    sock = Sock()
    send(sock, {"code": sys.argv[sys.argv.index("--run-squirrel") + 1]})
    print(json.dumps({"result": sock.data.decode("utf-8")}))
    return 0
"""
        with tempfile.TemporaryDirectory() as t:
            client = os.path.join(t, "mcp_client.py")
            put(client, fake)
            g = game.Game("e", "m", 47880, work="w", client=client)
            sent = g.sq('return "日本語"')
            self.assertFalse(os.path.exists(os.path.join(t, "__pycache__")))
        self.assertIn('return \\"日本語\\"', sent)
        self.assertNotIn("\\u65e5", sent)

    def test_sq_passes_code_longer_than_the_command_line(self):
        # 偽のクライアントは、受け取ったコードの長さと末尾を返す（#1312）
        fake = r"""
import json, sys

def send(sock, message):
    pass

def main():
    code = sys.argv[sys.argv.index("--run-squirrel") + 1]
    print(json.dumps({"result": "%d %s" % (len(code), code[-12:])}))
    return 0
"""
        code = "// 長い台本\n" * 9000 + 'return "末尾"'
        made = []
        real = game.code_to_file

        def keep(args):
            out = real(args)
            made.append(out[1])
            return out

        with tempfile.TemporaryDirectory() as t:
            client = os.path.join(t, "mcp_client.py")
            put(client, fake)
            g = game.Game("e", "m", 47880, work="w", client=client)
            with mock.patch.object(game, "code_to_file", keep):
                got = g.sq(code)
        self.assertEqual(got, f"{len(code)} {code[-12:]}")
        self.assertFalse(os.path.exists(made[0]))

    def test_send_ends_with_a_newline(self):
        # 本体は改行が来るまで処理しない
        sock = mock.Mock()
        mcp_utf8.send(sock, {"a": "日"})
        sock.sendall.assert_called_once_with('{"a": "日"}\n'.encode("utf-8"))


class MissingWayTest(unittest.TestCase):
    """回り道を知らせる（#362）。"""

    def road(self, results, *args):
        g = game.Game("e", "m", 47880, work="w", client=__file__)
        sent = []

        def sq(self_, code, **kw):
            sent.append(code)
            return results[len(sent) - 1]
        err = io.StringIO()
        with mock.patch.object(game.Game, "sq", sq), mock.patch("sys.stderr", err):
            result = g.road(*args)
        return result, sent, err.getvalue()

    def test_warns_when_tiles_are_missing_and_keeps_the_result(self):
        result, sent, err = self.road(["None", "3,5 4,5 "], 1, 5, 6, 5, "w")
        self.assertEqual((result, len(sent)), ("None", 2))
        self.assertIn("3,5 4,5", err)

    def test_silent_when_no_tile_has_the_way(self):
        # 高架・送電線は地面の道にならないので、全部の升が「無い」になる
        self.assertEqual(self.road(["None", "1,5 2,5 3,5 "], 1, 5, 3, 5, "w")[2], "")

    def test_vertical_and_reversed_line_and_name_with_options(self):
        _, sent, err = self.road(["None", "7,3 "], 7, 5, 7, 2, "w,1,0,0,0")
        self.assertIn("for(local x=7;x<=7;x++) for(local y=2;y<=5;y++)", sent[1])
        self.assertIn('get_name()=="w")', sent[1])
        self.assertIn("7,3", err)
        _, sent, _ = self.road(["None", ""], 6, 5, 1, 5, "w")
        self.assertIn("for(local x=1;x<=6;x++) for(local y=5;y<=5;y++)", sent[1])

    def test_silent_when_all_tiles_have_the_way(self):
        self.assertEqual(self.road(["None", ""], 1, 5, 6, 5, "w")[2], "")

    def test_no_scan_after_failure_or_for_a_bent_line(self):
        self.assertEqual(len(self.road(["error text"], 1, 5, 6, 5, "w")[1]), 1)
        self.assertEqual(len(self.road(["None"], 1, 5, 6, 9, "w")[1]), 1)

    def test_missing_way_rejects_a_bent_line(self):
        with self.assertRaises(ValueError):
            game.Game("e", "m", 47880, work="w", client=__file__).missing_way(1, 2, 3, 4, "w")


class JumpCenterTest(unittest.TestCase):
    """gui.jump で飛んだタイルの中心の画面の座標（#362。拡大 2〜5 はゲームの実測と 1px 以内、0・1 は式の値）。"""

    def test_matches_the_measured_values(self):
        measured = {2: (851, 594), 3: (896, 575), 4: (864, 527), 5: (880, 519)}
        for zoom, (mx, my) in measured.items():
            x, y = game.jump_center(zoom)
            self.assertLessEqual(abs(x - mx), 1, zoom)
            self.assertLessEqual(abs(y - my), 1, zoom)
        self.assertEqual(game.jump_center(0), (768, 768))
        self.assertEqual(game.jump_center(1), (960, 672))

    def test_game_jump_sends_zoom_and_position_and_returns_the_center(self):
        g = game.Game("e", "m", 47880, work="w", client=__file__)
        with mock.patch.object(game.Game, "sq", return_value="true") as sq:
            self.assertEqual(g.jump(44, 40, zoom=2), game.jump_center(2))
        code = sq.call_args[0][0]
        self.assertIn("gui.set_zoom(2)", code)
        self.assertIn("return gui.jump(coord3d(44,40,0))", code)
        with mock.patch.object(game.Game, "sq", return_value="false"):
            with self.assertRaises(RuntimeError):
                g.jump(-1, 0)

    def test_rejects_a_bad_zoom(self):
        for zoom in (-1, 10, True, "3"):
            with self.assertRaises(ValueError):
                game.jump_center(zoom)


class ExeNameTest(unittest.TestCase):
    def test_path_is_refused(self):
        for value in (r"C:\x\sim.exe", "env/sim.exe", "..\\sim.exe"):
            with self.subTest(value=value), self.assertRaisesRegex(SystemExit, "名前だけを渡す"):
                game.exe_name(value)
        self.assertEqual(game.exe_name("sim-WinGDI64-OTRPv65.exe"), "sim-WinGDI64-OTRPv65.exe")
        self.assertEqual(game.exe_name(None), game.exe_name(""))
        with self.assertRaisesRegex(SystemExit, "名前だけを渡す"):
            game.exe_name("C:sim.exe")

    def test_import_stops_before_running_anything(self):
        done = subprocess.run([sys.executable, "-X", "utf8", "-c", "import game"], cwd=game.HERE, capture_output=True,
                              encoding="utf-8", env=dict(os.environ, **{game.EXE_ENV: "env/sim.exe", "PYTHONUTF8": "1"}))
        self.assertNotEqual(done.returncode, 0)
        self.assertIn("名前だけを渡す", done.stderr)


if __name__ == "__main__":
    unittest.main()
