"""title_shot.py の検査（ゲームは起動しない。窓も読まない）。python -X utf8 -m unittest discover -s tools -p "test_*.py" """
import contextlib
import io
import os
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import game  # noqa: E402
import title_shot  # noqa: E402


def put(path, text="x"):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="") as f:
        f.write(text)


class Proc:
    pid = 123

    def __init__(self, code=None):
        self.returncode = code

    def poll(self):
        return self.returncode


class TitleShotTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        t = self.tmp.name
        self.env, self.root, self.work = (os.path.join(t, n) for n in ("env", "root", "work"))
        for rel in (game.EXE, "z.dll", "themes/t.tab", "config/simuconf.tab", "save/a.sve", "settings.xml"):
            put(os.path.join(self.env, rel))
        put(os.path.join(self.root, "demo", "demo.sve"), "demo")
        put(os.path.join(self.root, "build", "pak", "own.one.pak"))
        self.log = os.path.join(t, "game.log")
        put(self.log, "Message: Show banner")

    def tearDown(self):
        self.tmp.cleanup()

    def test_prepare_has_no_save_and_no_settings(self):
        title_shot.prepare(self.env, self.work, root=self.root)
        for rel in (game.EXE, "z.dll", "themes/t.tab", "config/simuconf.tab", "pak256/own.one.pak", "pak256/demo.sve"):
            self.assertTrue(os.path.isfile(os.path.join(self.work, rel)), rel)
        for rel in ("save", "settings.xml"):
            self.assertFalse(os.path.exists(os.path.join(self.work, rel)), rel)

    def test_prepare_refuses_other_folder(self):
        put(os.path.join(self.work, "mine.txt"))
        with self.assertRaises(RuntimeError):
            title_shot.prepare(self.env, self.work, root=self.root)
        self.assertTrue(os.path.isfile(os.path.join(self.work, "mine.txt")))

    def test_command_takes_the_no_save_path(self):
        cmd = title_shot.command(self.work)
        self.assertNotIn("-load", cmd)
        self.assertNotIn("-mcp-port", cmd)
        self.assertIn("pak256/", cmd)
        self.assertIn("-singleuser", cmd)

    def shoot(self, proc, results):
        calls = []

        def capture(pid, out):
            calls.append(pid)
            return results[len(calls) - 1]

        with contextlib.redirect_stdout(io.StringIO()):
            title_shot.shoot(proc, capture, self.log, "o.png", retries=len(results), sleep=lambda s: None)
        return len(calls)

    def test_retries_until_not_black(self):
        self.assertEqual(self.shoot(Proc(), [False, False, True]), 3)
        with self.assertRaises(RuntimeError):
            self.shoot(Proc(), [False, False])

    def test_stops_when_game_ended_or_fatal(self):
        with self.assertRaises(RuntimeError):
            self.shoot(Proc(1), [True])
        put(self.log, "x\nFATAL ERROR: boom\n")
        with self.assertRaises(game.GameFatalError):
            self.shoot(Proc(), [True])

    def test_output_inside_work_is_refused(self):
        with self.assertRaises(RuntimeError):
            title_shot.title_shot(self.env, os.path.join(self.work, "a.png"), self.work, root=self.root)

    def run_tool(self, shoot, left=False, front=None):
        """ゲームの起動と撮影を差し替えて title_shot を流し、起動の代わりの物を返す。Popen の引数は self.popen に残る。"""
        proc = mock.Mock(pid=123)
        proc.poll.return_value = None
        self.out = os.path.join(self.tmp.name, "a.png")
        with mock.patch.object(title_shot.subprocess, "Popen", return_value=proc) as self.popen, \
                mock.patch.object(title_shot.game, "JobObject"), \
                mock.patch.object(title_shot.game, "alive", return_value=left), \
                mock.patch.object(title_shot, "shoot", side_effect=shoot), \
                contextlib.redirect_stdout(io.StringIO()):
            title_shot.title_shot(self.env, self.out, self.work, root=self.root, front=front)
        return proc

    def write_out(self, proc, capture, log_path, out, wait):
        put(out, "new")

    def test_success_closes_game_and_removes_work(self):
        self.run_tool(self.write_out).kill.assert_called_once()
        self.assertTrue(os.path.isfile(self.out))
        self.assertFalse(os.path.exists(self.work))

    @unittest.skipUnless(os.name == "nt", "STARTUPINFO は Windows だけ")
    def test_launches_minimized_without_activating(self):
        with mock.patch.dict(os.environ, {game.FRONT_ENV: ""}):
            self.run_tool(self.write_out)
        self.assertEqual(self.popen.call_args.kwargs["startupinfo"].wShowWindow, game.SW_SHOWMINNOACTIVE)

    def test_front_argument_and_environment_launch_as_before(self):
        self.run_tool(self.write_out, front=True)
        self.assertIsNone(self.popen.call_args.kwargs["startupinfo"])
        with mock.patch.dict(os.environ, {game.FRONT_ENV: "1"}):
            self.run_tool(self.write_out)
        self.assertIsNone(self.popen.call_args.kwargs["startupinfo"])

    def test_restore_goes_behind_without_activating(self):
        user32 = mock.Mock()
        title_shot.restore_behind(user32, 7)
        bottom = mock.call.SetWindowPos(7, 1, 0, 0, 0, 0, 0x13)  # HWND_BOTTOM、大きさ・位置・最前面を変えない
        self.assertEqual(user32.mock_calls, [bottom, mock.call.ShowWindow(7, 4), bottom])  # 4 は SW_SHOWNOACTIVATE

    def test_restores_only_minimized_windows_and_waits(self):
        user32 = mock.Mock()
        user32.IsIconic.side_effect = lambda hwnd: hwnd == 7
        waits = []
        with mock.patch.object(title_shot, "restore_behind") as restore:
            title_shot.restore_minimized(user32, [5, 7], sleep=waits.append)
            restore.assert_called_once_with(user32, 7)
            title_shot.restore_minimized(user32, [5], sleep=waits.append)
            restore.assert_called_once()
        self.assertEqual(waits, [title_shot.RESTORE_WAIT])

    def test_front_is_passed_to_startup_info_on_any_os(self):
        with mock.patch.object(title_shot.game, "startup_info", return_value=None) as info, \
                mock.patch.dict(os.environ, {game.FRONT_ENV: ""}):
            self.run_tool(self.write_out)
            self.run_tool(self.write_out, front=True)
        self.assertEqual([c.args for c in info.call_args_list], [(False,), (True,)])

    def test_command_line_front(self):
        for argv, front in (([], None), (["--front"], True)):
            with mock.patch.object(sys, "argv", ["title_shot.py", "--env", "e", "--out", "o.png", *argv]), \
                    mock.patch.object(title_shot, "title_shot") as run, \
                    contextlib.redirect_stdout(io.StringIO()):
                title_shot.main()
            self.assertIs(run.call_args.kwargs["front"], front, argv)

    def test_old_output_is_not_taken_for_success(self):
        put(os.path.join(self.tmp.name, "a.png"), "old")
        with self.assertRaises(RuntimeError):
            self.run_tool(lambda *a: None)  # 何も書かない
        self.assertFalse(os.path.exists(self.out))

    def test_removes_work_on_failure(self):
        with self.assertRaises(RuntimeError):
            self.run_tool(RuntimeError("撮れない"))
        self.assertFalse(os.path.exists(self.work))

    def test_keeps_work_when_process_remains(self):
        with self.assertRaises(RuntimeError):
            self.run_tool(self.write_out, left=True)
        self.assertTrue(os.path.isdir(self.work))


if __name__ == "__main__":
    unittest.main()
