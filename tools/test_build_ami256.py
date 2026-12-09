"""build_ami256.py の検査（AMI のリポジトリ・Blender・gh は使わない）。
    python -X utf8 -m unittest discover -s tools -p "test_*.py"
"""
import json
import os
import subprocess
import sys
import tempfile
import unittest
import zipfile
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_ami256 as B  # noqa: E402


class SettingsTest(unittest.TestCase):
    def test_build_env_commit(self):
        self.assertRegex(B.build_commit(), r"^[0-9a-f]{40}$")

    def test_build_env_bad_commit(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "build.env")
            with open(p, "w", encoding="utf-8") as f:
                f.write("AMI_COMMIT=8801a1e\n")
            with self.assertRaises(SystemExit):
                B.build_commit(p)

    def test_version(self):
        self.assertEqual(B.check_version("alpha.4"), "alpha.4")
        for bad in ("Alpha.4", "alpha 4", "../x", "", "-x"):
            with self.assertRaises(SystemExit, msg=bad):
                B.check_version(bad)

    def test_paks(self):
        self.assertEqual(len(B.PAKS), 9)
        self.assertIn("ami_maglev", B.PAKS)
        self.assertIn("ami_narrow", B.PAKS)

    def test_checks_follow_ami(self):
        names = [c[0] for c in B.CHECKS_FULL]
        for name in ("check_snow_edge.py", "check_curve_join.py"):
            self.assertIn(name, names)
            self.assertIn((name,), B.CHECKS_PARTIAL)
        self.assertNotIn("ami_rail_old", B.PAKS)

    def test_icons_check_is_split_into_all_shards_and_cross(self):
        """check_icons.py は --shard 1/n … n/n と --cross を全部流してはじめて全部を検査したことになる（AMI #591）。1 本のままは入れない。"""
        icons = [c for c in B.CHECKS_FULL if c[0] == "check_icons.py"]
        n = B.ICONS_SHARDS
        self.assertGreaterEqual(n, 2)
        self.assertEqual(icons, [("check_icons.py", "--shard", f"{i}/{n}") for i in range(1, n + 1)] + [("check_icons.py", "--cross")])
        self.assertNotIn(("check_icons.py",), B.CHECKS_FULL)
        # 試しの組み（一部の対象だけ）は、絵の無い物を飛ばす 1 本のまま
        self.assertIn(("check_icons.py",), B.CHECKS_PARTIAL)

    def test_checks_include_texts(self):
        for checks in (B.CHECKS_FULL, B.CHECKS_PARTIAL):
            self.assertIn(("check_texts.py",), checks)
            self.assertIn(("check_texts.py", "--self-test"), checks)

    def test_child_env_scrubs(self):
        names = ("BUILD_SKIP_MISSING", "CHECK_SKIP_MISSING", "CHECK_256_FULL", "SHEET_LAYOUT", "SHEET_ONLY",
                 "AMI_ROUND", "AMI_FAMILY", "AMI_SURFACE", "SHEET_DIMS")
        with mock.patch.dict(os.environ, {**{n: "1" for n in names}, "SHEET_PAK_SIZE": "128", "KEEP_ME": "x"}):
            env = B.child_env("blender.exe")
        for n in names:
            self.assertNotIn(n, env)
        self.assertEqual(env["KEEP_ME"], "x")
        self.assertEqual(env["SHEET_PAK_SIZE"], "256")
        self.assertEqual(env["SHEET_BLENDER"], "blender.exe")


class WayEdgesStepTest(unittest.TestCase):
    def run_step(self, result, partial):
        with mock.patch.object(B.check_way_edges, "check", return_value=result) as check, mock.patch("builtins.print"):
            B.step_way_edges("ami", partial)
        check.assert_called_once_with(os.path.join("ami", "src256"), partial)

    def test_passes_and_fails(self):
        self.run_step((3, []), False)
        for result, partial in (((3, ["x"]), False), ((3, ["x"]), True), ((0, []), False)):
            with self.assertRaises(SystemExit, msg=(result, partial)):
                self.run_step(result, partial)

    def test_partial_without_ways(self):
        self.run_step((0, []), True)

    def test_step_check_runs_it(self):
        with mock.patch.object(B, "run"), mock.patch.object(B, "find_dat_linter", return_value="dat_linter"), \
                mock.patch.object(B, "step_way_edges") as edges, mock.patch("builtins.print"):
            B.step_check("ami", {}, False)
        edges.assert_called_once_with("ami", False)


class CheckBudgetTest(unittest.TestCase):
    """check の段を、検査 1 本ごとに続けられる。"""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.state = os.path.join(self.tmp.name, "w.check.json")
        self.ran = []
        self.clock = [0]
        self.names = ["a", "b", "c"]

        def items(ami, env, partial):
            def make(n):
                def f():
                    self.ran.append(n)
                    self.clock[0] += 100
                return f
            return [(n, make(n)) for n in self.names]
        for p in (mock.patch.object(B, "check_items", side_effect=items),
                  mock.patch.object(B.time, "time", side_effect=lambda: self.clock[0]),
                  mock.patch("builtins.print")):
            p.start()
            self.addCleanup(p.stop)

    def test_budget_stops_before_next_and_resumes(self):
        with self.assertRaises(B.Pending):
            B.step_check("ami", {}, False, budget=150, state_path=self.state)
        self.assertEqual(self.ran, ["a", "b"])
        self.assertEqual(B.read_json(self.state, None), ["a", "b"])
        B.step_check("ami", {}, False, budget=150, state_path=self.state)
        self.assertEqual(self.ran, ["a", "b", "c"])

    def test_failed_check_is_not_marked_done(self):
        calls = []

        def items(ami, env, partial):
            def boom():
                calls.append("b")
                raise SystemExit(1)
            return [("a", lambda: calls.append("a")), ("b", boom)]
        with mock.patch.object(B, "check_items", side_effect=items), self.assertRaises(SystemExit):
            B.step_check("ami", {}, False, budget=1000, state_path=self.state)
        self.assertEqual(B.read_json(self.state, None), ["a"])

    def test_stalled_when_no_check_finished_since_last_pending(self):
        """控えが書かれず、止めた時点の済んだ検査が前の回から増えない回は、打ち切る。"""
        prog = os.path.join(self.tmp.name, "w.check_progress.json")
        with self.assertRaises(B.Pending):
            B.step_check("ami", {}, False, budget=150, state_path=self.state, progress_path=prog)
        self.assertEqual(B.read_json(prog, None), 2)
        self.names = ["a", "b", "c"]
        self.clock[0] += 100000  # 続きの回の最初の検査の前に、もう秒数が過ぎている
        ticks = iter(range(0, 10 ** 6, 1000))
        with mock.patch.object(B.time, "time", side_effect=lambda: next(ticks)):
            with self.assertRaises(B.Stalled) as e:
                B.step_check("ami", {}, False, budget=150, state_path=self.state, progress_path=prog)
        self.assertIn("c", str(e.exception))

    def test_deleting_check_state_resets_progress(self):
        prog = os.path.join(self.tmp.name, "w.check_progress.json")
        with self.assertRaises(B.Pending):
            B.step_check("ami", {}, False, budget=150, state_path=self.state, progress_path=prog)
        os.remove(self.state)  # 控えを消して最初からやり直す。前の回の数と比べない
        with self.assertRaises(B.Pending):
            B.step_check("ami", {}, False, budget=150, state_path=self.state, progress_path=prog)

    def test_not_stalled_when_checks_advance(self):
        prog = os.path.join(self.tmp.name, "w.check_progress.json")
        self.names = ["a", "b", "c", "d", "e"]
        with self.assertRaises(B.Pending):
            B.step_check("ami", {}, False, budget=150, state_path=self.state, progress_path=prog)
        with self.assertRaises(B.Pending):
            B.step_check("ami", {}, False, budget=150, state_path=self.state, progress_path=prog)
        self.assertEqual(B.read_json(prog, None), 4)

    def test_stalled_when_budget_is_spent_before_first_check(self):
        """時計が先に進みすぎて 1 本も流せない回が続く。"""
        prog = os.path.join(self.tmp.name, "w.check_progress.json")
        ticks = iter(range(0, 10 ** 6, 1000))
        with mock.patch.object(B.time, "time", side_effect=lambda: next(ticks)):
            with self.assertRaises(B.Pending):
                B.step_check("ami", {}, False, budget=10, state_path=self.state, progress_path=prog)
            with self.assertRaises(B.Stalled):
                B.step_check("ami", {}, False, budget=10, state_path=self.state, progress_path=prog)
        self.assertEqual(self.ran, [])

    def test_without_budget_runs_all_and_keeps_no_state(self):
        B.step_check("ami", {}, False)
        self.assertEqual(self.ran, ["a", "b", "c"])
        self.assertFalse(os.path.exists(self.state))


class CheckItemsTest(unittest.TestCase):
    """check_items の中身（流す検査の並びと、それぞれの引数）。"""

    def items(self, partial):
        calls = []
        with mock.patch.object(B, "run", side_effect=lambda cmd, **k: calls.append(cmd[3:])), \
                mock.patch.object(B, "find_dat_linter", return_value="dat_linter"), \
                mock.patch.object(B, "step_way_edges", side_effect=lambda ami, p: calls.append("way")):
            items = B.check_items("ami", {}, partial)
            for _, func in items:
                func()
        return [n for n, _ in items], calls

    def test_full(self):
        names, calls = self.items(False)
        self.assertEqual(names[:len(B.CHECKS_FULL)], [" ".join(c) for c in B.CHECKS_FULL])
        self.assertEqual(names[-2:], ["way_edges", "dat_linter lint --tile-size 512 src256"])
        self.assertEqual(calls[:len(B.CHECKS_FULL)], [list(c) for c in B.CHECKS_FULL])  # late-binding の取り違えが無い
        self.assertEqual(calls[len(B.CHECKS_FULL)], "way")

    def test_partial_has_no_linter(self):
        names, calls = self.items(True)
        self.assertEqual(names, [" ".join(c) for c in B.CHECKS_PARTIAL] + ["way_edges"])
        self.assertEqual(calls[:len(B.CHECKS_PARTIAL)], [list(c) for c in B.CHECKS_PARTIAL])


class StepTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)

    def icons(self, log_text, code=0):
        def fake_run(cmd, cwd, env, stdout, stderr, timeout):
            stdout.write(log_text)
            return mock.Mock(returncode=code)
        with mock.patch.object(B.subprocess, "run", side_effect=fake_run):
            B.step_icons(self.tmp.name, {}, "blender.exe")

    def test_icons_ok(self):
        self.icons("[icon] ok\nBlender quit\n")

    def test_icons_traceback_with_exit_0(self):
        with self.assertRaises(SystemExit):
            self.icons("Traceback (most recent call last):\nRuntimeError: x\nBlender quit\n")

    MISSING_LOG = (
        "[icon] ok\n"
        "[icon] 読むシートが無いので 2 物を飛ばした（アイコン・カーソルを書いていない）。要るなら描いてから流し直す\n"
        "[icon] 無いシート（2 枚）: sheet_a sheet_b\n"
        "[icon] 飛ばした物: obj_x obj_y\n"
        "Blender quit\n")

    def test_icons_missing_sheets_with_exit_0(self):
        with self.assertRaises(SystemExit), mock.patch("builtins.print"):
            self.icons(self.MISSING_LOG)

    def test_icons_missing_message_names(self):
        with self.assertRaises(SystemExit), mock.patch.object(B, "die", side_effect=SystemExit) as die:
            self.icons(self.MISSING_LOG)
        msg = die.call_args[0][0]
        self.assertIn("無いシート: sheet_a sheet_b", msg)
        self.assertIn("飛ばした物: obj_x obj_y", msg)

    def test_parse_icons_missing(self):
        self.assertEqual(B.parse_icons_missing(self.MISSING_LOG), (["sheet_a", "sheet_b"], ["obj_x", "obj_y"]))
        self.assertIsNone(B.parse_icons_missing("[icon] ok\n[icon] removed a.png\n"))
        # 言い回しが変わっても「シートが無い」の行があれば止める（名前は読めなくてよい）
        self.assertEqual(B.parse_icons_missing("[icon] シートが無いので飛ばした\n"), ([], []))
        # [icon] の行でない文では反応しない
        self.assertIsNone(B.parse_icons_missing("note: シートが無い\n"))

    def test_icons_exit_code(self):
        with self.assertRaises(SystemExit):
            self.icons("", code=1)

    def test_resume_steps(self):
        self.assertEqual(B.resume_steps([], "dat"), [])
        self.assertEqual(B.resume_steps(["dat", "render", "icons", "check"], "icons"), ["dat", "render"])
        with self.assertRaises(SystemExit):
            B.resume_steps([], "icons")  # 控えが無いのに途中から
        with self.assertRaises(SystemExit):
            B.resume_steps(["dat"], "icons")

    def render_fake(self, results):
        calls = []

        def fake(ami, env, blender, stage):
            calls.append(list(stage))
            return results.pop(0)
        return calls, fake

    def test_render_stages_ok(self):
        calls, fake = self.render_fake([[], []])
        self.assertEqual(B.render_stages("ami", {}, "b", ["a", "x", "c"], ["x"], fake), [])
        self.assertEqual(calls, [["a", "c"], ["x"]])

    def test_render_stages_retry_keeps_stage_order(self):
        calls, fake = self.render_fake([["c"], ["x"], [], []])
        self.assertEqual(B.render_stages("ami", {}, "b", ["a", "x", "c"], ["x"], fake), ["c", "x"])
        self.assertEqual(calls, [["a", "c"], ["x"], ["c"], ["x"]])

    def test_render_stages_fails_twice(self):
        calls, fake = self.render_fake([["a"], [], ["a"]])
        with self.assertRaises(SystemExit):
            B.render_stages("ami", {}, "b", ["a", "x"], ["x"], fake)

    def test_tree_changes(self):
        repo = os.path.join(self.tmp.name, "repo")
        src = os.path.join(repo, "addons", "ami", "src256")
        os.makedirs(src)

        def git(*args):
            subprocess.run(["git", "-C", repo, *args], check=True, capture_output=True)
        git("init", "-q")
        git("config", "core.autocrlf", "false")
        files = {"addons/ami/src256/a.dat": "x\n", "addons/ami/src256/a.png": "p", "addons/ami/src256/b.dat": "y\n",
                 "tools/t.py": "t\n"}
        for name, text in files.items():
            os.makedirs(os.path.dirname(os.path.join(repo, name)), exist_ok=True)
            with open(os.path.join(repo, name), "w", encoding="utf-8", newline="") as f:
                f.write(text)
        git("add", "-A")
        git("-c", "user.name=t", "-c", "user.email=t@example.invalid", "commit", "-q", "-m", "x")
        self.assertEqual(B.tree_changes(repo), [])

        def write(name, text):
            with open(os.path.join(repo, name), "w", encoding="utf-8", newline="") as f:
                f.write(text)
        write("addons/ami/src256/a.png", "q")       # 描き直した絵: 数えない
        write("addons/ami/src256/b.dat", "y\r\n")   # 行末だけ: 数えない
        self.assertEqual(B.tree_changes(repo), [])
        write("addons/ami/src256/a.dat", "z\n")     # dat の中身: 数える
        write("addons/ami/src256/new.dat", "n\n")   # 新しい dat: 数える
        write("tools/t.py", "u\n")                  # 道具: 数える
        self.assertEqual(sorted(B.tree_changes(repo)),
                         ["addons/ami/src256/a.dat", "addons/ami/src256/new.dat", "tools/t.py"])

    def test_steps_roundtrip(self):
        wt = os.path.join(self.tmp.name, "wt")
        self.assertEqual(B.read_steps(wt), [])
        B.write_steps(wt, ["dat", "render"])
        self.assertEqual(B.read_steps(wt), ["dat", "render"])


class ChunkTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.state = os.path.join(self.tmp.name, "wt.render.json")
        self.done = set()      # AMI の済みの印の代わり
        self.fail = {}         # 対象 -> 残りの失敗の回数
        self.calls = []
        p = mock.patch("builtins.print")
        p.start()
        self.addCleanup(p.stop)

    def render(self, ami, env, blender, part):
        todo = [t for t in part if t not in self.done]
        self.calls.append(todo)
        failed = []
        for t in todo:
            if self.fail.get(t):
                self.fail[t] -= 1
                failed.append(t)
            else:
                self.done.add(t)
        return failed, len(todo)

    def run_all(self, targets, later, size):
        """Pending の間は呼び直す（コマンドを流し直すのと同じ）。(描き直した対象, 呼び出しの数) を返す。"""
        for n in range(1, 50):
            try:
                return B.render_chunk("ami", {}, "b", targets, later, size, self.state, self.render), n
            except B.Pending:
                pass
        self.fail("終わらない（終了コード 3 が続く）")

    def drawn(self):
        return [c for c in self.calls if c]

    def test_one_chunk_per_call_and_stage_order(self):
        retried, n = self.run_all(["a", "x", "b", "c"], ["x"], 2)
        self.assertEqual(retried, [])
        self.assertEqual(self.drawn(), [["a", "b"], ["c"], ["x"]])
        self.assertEqual(n, 4)  # 描く 3 回と、全部飛ばして終わる 1 回

    def test_failed_is_retried_after_its_stage_before_next(self):
        self.fail = {"a": 1}
        retried, _ = self.run_all(["a", "x", "b", "c"], ["x"], 2)
        self.assertEqual(retried, ["a"])
        self.assertEqual(self.drawn(), [["a", "b"], ["c"], ["a"], ["x"]])

    def test_state_survives_between_calls(self):
        self.fail = {"a": 1}
        with self.assertRaises(B.Pending):
            B.render_chunk("ami", {}, "b", ["a", "b"], [], 1, self.state, self.render)
        self.assertEqual(B.read_json(self.state, None), {"deferred": ["a"], "retried": [], "last": {"part": ["a"], "drawn": 1, "fp": ""}})

    def test_stalled_when_same_chunk_drawn_again_without_marks(self):
        """描いても済んだ印が書かれない（毎回同じかたまりを描く）と、2 回目で打ち切る。"""
        def render(ami, env, blender, part):
            self.calls.append(list(part))
            return [], len(part)  # 印は増えない（done に入れない）
        with self.assertRaises(B.Pending):
            B.render_chunk("ami", {}, "b", ["a", "b", "c"], [], 2, self.state, render)
        with self.assertRaises(B.Stalled) as e:
            B.render_chunk("ami", {}, "b", ["a", "b", "c"], [], 2, self.state, render)
        self.assertIn("a b", str(e.exception))
        self.assertNotIn("last", B.read_json(self.state, {}))  # 直した後の流し直しは、また 1 回描ける
        with self.assertRaises(B.Pending):
            B.render_chunk("ami", {}, "b", ["a", "b", "c"], [], 2, self.state, render)

    def test_same_chunk_after_tool_change_or_fewer_drawn_is_progress(self):
        """道具を直した（指紋が変わった）回と、描き直しで描く数が減った回は、同じかたまりでも進みとみなす。"""
        def render(n):
            return lambda ami, env, blender, part: ([], n)
        with self.assertRaises(B.Pending):
            B.render_chunk("ami", {}, "b", ["a", "b"], [], 2, self.state, render(2), fingerprint="x")
        with self.assertRaises(B.Pending):  # 指紋が変わった
            B.render_chunk("ami", {}, "b", ["a", "b"], [], 2, self.state, render(2), fingerprint="y")
        with self.assertRaises(B.Pending):  # 描いた数が減った（描き直しの途中）
            B.render_chunk("ami", {}, "b", ["a", "b"], [], 2, self.state, render(1), fingerprint="y")
        with self.assertRaises(B.Stalled):  # 同じ数・同じ指紋
            B.render_chunk("ami", {}, "b", ["a", "b"], [], 2, self.state, render(1), fingerprint="y")

    def test_progress_with_new_failure_is_not_stalled(self):
        """同じかたまりでも、新しく落ちた対象があれば進んでいる（落ちた対象は飛ばされる）。"""
        self.fail = {"a": 5}
        with self.assertRaises(B.Pending):
            B.render_chunk("ami", {}, "b", ["a", "b"], [], 2, self.state, self.render)
        B.write_json(self.state, {"deferred": [], "retried": [], "last": {"part": ["a", "b"], "drawn": 2, "fp": ""}})
        self.done.clear()
        with self.assertRaises(B.Pending):
            B.render_chunk("ami", {}, "b", ["a", "b"], [], 2, self.state, self.render)

    def test_retry_fails(self):
        self.fail = {"a": 2}
        with self.assertRaises(SystemExit):
            self.run_all(["a", "x"], ["x"], 2)
        self.assertNotIn(["x"], self.calls)  # 2 段目は始めない

    def test_parse_render_drawn(self):
        self.assertEqual(B.parse_render_drawn("[render] 描き終えているので飛ばす: 2 対象（描くのは 3 対象）: a b\n"), 3)
        self.assertIsNone(B.parse_render_drawn("[render] done in 1s\n"))

    def test_chunk_render_uses_skip(self):
        seen = {}

        def fake_parallel(ami, env, blender, targets, skip=False, info=None):
            seen["skip"] = skip
            info["drawn"] = 1
            return []

        def fake_chunk(ami, env, blender, targets, later, size, state, render, fingerprint=""):
            seen["size"] = size
            render(ami, env, blender, targets)
            return []
        with mock.patch.object(B, "read_catalog", return_value={"targets": ["a"], "later": []}), \
                mock.patch.object(B, "render_parallel", fake_parallel), mock.patch.object(B, "render_chunk", fake_chunk):
            B.step_render("ami", {}, None, "b", skip=False, chunk=5, state_path="s")
        self.assertEqual(seen, {"skip": True, "size": 5})

    def test_skip_flag_only_when_asked(self):
        for skip in (False, True):
            proc = mock.Mock(stdout=[b"[render] done in 1s\n"])
            proc.wait.return_value = 0
            proc.poll.return_value = 0
            with mock.patch.object(B.subprocess, "Popen", return_value=proc) as popen:
                B.render_parallel("ami", {}, "b", ["a"], skip=skip)
            self.assertEqual("--skip-existing" in popen.call_args[0][0], skip)


class BuildSplitTest(unittest.TestCase):
    """cmd_build の分け方（段の処理は差し替える）。"""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        os.makedirs(os.path.join(self.tmp.name, "repo", "addons", "ami"))
        self.blender = os.path.join(self.tmp.name, "blender.exe")
        open(self.blender, "w").close()
        work = os.path.join(self.tmp.name, "work")
        os.makedirs(work)
        self.mocks = {}
        for name, value in (("WORK", work), ("git", mock.Mock(return_value="a" * 40)), ("prepare_worktree", mock.Mock()),
                            ("find_dat_linter", mock.Mock()), ("has_skip", mock.Mock(return_value=True)),
                            ("step_dat", mock.Mock()), ("step_render", mock.Mock(return_value=["t"])),
                            ("step_icons", mock.Mock()), ("step_check", mock.Mock()), ("step_build", mock.Mock()),
                            ("step_release", mock.Mock()), ("collect", mock.Mock())):
            p = mock.patch.object(B, name, value)
            self.mocks[name] = p.start()
            self.addCleanup(p.stop)
        self.wt = os.path.join(work, "a" * 12)
        self.out = []
        p = mock.patch("builtins.print", side_effect=lambda *a, **k: self.out.append(" ".join(map(str, a))))
        p.start()
        self.addCleanup(p.stop)

    def build(self, *extra):
        B.main(["build", "--version", "v", "--ami-repo", os.path.join(self.tmp.name, "repo"), "--blender", self.blender,
                "--keep", *extra])

    def test_chunk_needs_new_ami(self):
        self.mocks["has_skip"].return_value = False
        with self.assertRaises(SystemExit):
            self.build("--render-chunk", "5")
        self.mocks["prepare_worktree"].assert_not_called()

    def test_pending_keeps_render_undone(self):
        self.mocks["step_render"].side_effect = B.Pending()
        with self.assertRaises(SystemExit) as e:
            self.build("--render-chunk", "5")
        self.assertEqual(e.exception.code, 3)
        self.assertEqual(B.read_steps(self.wt), ["dat"])
        self.assertTrue(any("--resume --from render" in x and "--render-chunk 5" in x for x in self.out))
        self.mocks["collect"].assert_not_called()

    def test_to_then_rest_gives_all_steps(self):
        self.build("--to", "render")
        self.mocks["collect"].assert_not_called()
        self.assertTrue(any("--resume --from icons" in x for x in self.out))
        self.build("--resume", "--from", "icons")
        self.mocks["collect"].assert_called_once()
        self.assertEqual(B.read_steps(self.wt), list(B.STEPS))  # upload が受け付ける控え
        self.assertEqual(B.read_json(B.retried_file(self.wt), None), ["t"])
        self.mocks["step_render"].assert_called_once()

    def test_render_gets_skip_and_chunk(self):
        self.build("--render-chunk", "7", "--to", "render")
        kwargs = self.mocks["step_render"].call_args.kwargs
        self.assertTrue(kwargs["skip"])
        self.assertEqual(kwargs["chunk"], 7)
        self.mocks["has_skip"].return_value = False
        self.build("--resume", "--from", "render", "--to", "render")
        self.assertFalse(self.mocks["step_render"].call_args.kwargs["skip"])

    def test_retried_kept_when_resuming_without_chunk(self):
        self.build("--to", "render")
        self.mocks["step_render"].return_value = ["u"]
        self.build("--resume", "--from", "render", "--to", "render")
        self.assertEqual(B.read_json(B.retried_file(self.wt), None), ["t", "u"])

    def test_new_build_clears_state(self):
        B.write_json(B.render_state_file(self.wt), {"deferred": ["z"], "retried": []})
        os.makedirs(self.wt)
        self.build("--to", "dat")
        self.assertFalse(os.path.exists(B.render_state_file(self.wt)))

    def test_next_command(self):
        ns = mock.Mock(version="v", ref="r", ami_repo=None, blender=B.os.environ.get("SHEET_BLENDER", B.DEFAULT_BLENDER),
                       only=["a", "b"], render_chunk=9, check_budget=300, to_step="check", keep=True)
        cmd = B.next_command(ns, "c" * 40, "render")
        for part in ("--resume --from render", "--ref " + "c" * 40, "--only a b", "--render-chunk 9", "--check-budget 300", "--to check", "--keep"):
            self.assertIn(part, cmd)
        later = B.next_command(ns, "c" * 40, "build")
        self.assertNotIn("--render-chunk", later)
        self.assertNotIn("--check-budget", later)
        self.assertNotIn("--to", B.next_command(ns, "c" * 40, "release"))

    def test_check_pending_exits_3_and_keeps_state(self):
        self.mocks["step_check"].side_effect = B.Pending()
        with self.assertRaises(SystemExit) as e:
            self.build("--check-budget", "60")
        self.assertEqual(e.exception.code, 3)
        self.assertEqual(B.read_steps(self.wt), ["dat", "render", "icons"])
        self.assertTrue(any("--resume --from check" in x and "--check-budget 60" in x for x in self.out))
        self.assertEqual(self.mocks["step_check"].call_args.kwargs["budget"], 60)

    def test_render_stalled_exits_4_without_next_command(self):
        self.mocks["step_render"].side_effect = B.Stalled("進まない")
        with self.assertRaises(SystemExit) as e:
            self.build("--render-chunk", "5")
        self.assertEqual(e.exception.code, 4)
        self.assertEqual(B.read_steps(self.wt), ["dat"])
        self.assertFalse(any("--resume --from render" in x for x in self.out))
        self.assertTrue(any("進まない" in x for x in self.out))

    def test_check_stalled_exits_4(self):
        self.mocks["step_check"].side_effect = B.Stalled("進まない")
        with self.assertRaises(SystemExit) as e:
            self.build("--check-budget", "60")
        self.assertEqual(e.exception.code, 4)
        self.assertFalse(any("--resume --from check" in x for x in self.out))

    def test_check_progress_cleared_with_state(self):
        self.build("--to", "icons")
        B.write_json(B.check_state_file(self.wt), ["x"])
        B.write_json(B.check_progress_file(self.wt), 1)
        self.build("--resume", "--from", "check", "--to", "check", "--check-budget", "60")
        self.assertFalse(os.path.exists(B.check_progress_file(self.wt)))

    def test_check_state_removed_after_check_finishes(self):
        self.build("--to", "icons")
        B.write_json(B.check_state_file(self.wt), ["x"])
        self.build("--resume", "--from", "check", "--to", "check", "--check-budget", "60")
        self.assertFalse(os.path.exists(B.check_state_file(self.wt)))

    def test_check_state_cleared_only_when_redrawing(self):
        self.build("--to", "icons")
        B.write_json(B.check_state_file(self.wt), ["x"])
        self.mocks["step_check"].side_effect = B.Pending()
        with self.assertRaises(SystemExit):
            self.build("--resume", "--from", "check", "--to", "check", "--check-budget", "60")
        self.assertEqual(B.read_json(B.check_state_file(self.wt), None), ["x"])
        self.build("--resume", "--from", "icons", "--to", "icons", "--check-budget", "60")
        self.assertFalse(os.path.exists(B.check_state_file(self.wt)))

    def test_to_before_from(self):
        with mock.patch("sys.stderr"), self.assertRaises(SystemExit):
            self.build("--resume", "--from", "build", "--to", "render")


class StagesTest(unittest.TestCase):
    def test_later_goes_second_in_order(self):
        targets = ["road", "ami_crossing_road", "canal", "monorail", "monorail_tunnel", "rail"]
        later = ["ami_crossing_road", "monorail_tunnel", "not_asked"]
        self.assertEqual(B.split_stages(targets, later),
                         [["road", "canal", "monorail", "rail"], ["ami_crossing_road", "monorail_tunnel"]])

    def test_parse_render_failed(self):
        self.assertEqual(B.parse_render_failed("[render] a: ok (1s)\n[render] done in 12s"), [])
        self.assertEqual(B.parse_render_failed("[render] done in 1358s, failed: a b\n"), ["a", "b"])
        self.assertIsNone(B.parse_render_failed("Traceback\n"))

    def test_no_empty_stage(self):
        self.assertEqual(B.split_stages(["road"], ["x"]), [["road"]])


class RewriteEnvTest(unittest.TestCase):
    TEXT = ("# AMI_VERSION: AMI の版（例 ami-256-alpha.2）\n"
            "AMI_VERSION=ami-256-alpha.2\n"
            "AMI_ZIP_URL=https://x/old.zip\n"
            "AMI_ZIP_SHA256=aaa\n")

    def test_replace_and_append(self):
        out = B.rewrite_env(self.TEXT, {"AMI_VERSION": "ami-256-alpha.4", "AMI_ZIP_SHA256": "bbb", "AMI_COMMIT": "c" * 40})
        self.assertEqual(out.splitlines(), [
            "# AMI_VERSION: AMI の版（例 ami-256-alpha.2）",
            "AMI_VERSION=ami-256-alpha.4",
            "AMI_ZIP_URL=https://x/old.zip",
            "AMI_ZIP_SHA256=bbb",
            "AMI_COMMIT=" + "c" * 40,
        ])
        self.assertTrue(out.endswith("\n") and "\r\n" not in out)

    def test_keeps_crlf(self):
        out = B.rewrite_env(self.TEXT.replace("\n", "\r\n"), {"AMI_VERSION": "v"})
        self.assertIn("AMI_VERSION=v\r\n", out)
        self.assertNotIn("\n", out.replace("\r\n", ""))

    def test_url(self):
        self.assertEqual(B.release_url("vendor-ami-256-alpha.4", "ami-256-alpha.4.zip"),
                         "https://github.com/128-bit-net/pak256/releases/download/vendor-ami-256-alpha.4/ami-256-alpha.4.zip")


class CompareTest(unittest.TestCase):
    def test_same_names(self):
        ok, lines = B.compare({"a.pak": 10, "b.pak": 5}, {"a.pak": 12, "b.pak": 5},
                              {"a.pak": {("way", "x")}, "b.pak": set()}, {"a.pak": {("way", "x"), ("way", "y")}, "b.pak": set()})
        self.assertTrue(ok)
        self.assertIn("a.pak: A 10 B / B 12 B（差 -2）", lines)
        self.assertIn("    B だけ: way y", lines)

    def test_missing_pak(self):
        ok, lines = B.compare({"a.pak": 1}, {"a.pak": 1, "b.pak": 2}, None, None)
        self.assertFalse(ok)
        self.assertTrue(any(line.startswith("b.pak: 片方だけ") for line in lines))


class UploadTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        d = self.tmp.name
        self.dist = os.path.join(d, "dist")
        os.makedirs(self.dist)
        self.env_file = os.path.join(d, "ami.env")
        with open(self.env_file, "w", encoding="utf-8") as f:
            f.write("AMI_VERSION=ami-256-alpha.3\nAMI_ZIP_URL=u\nAMI_ZIP_SHA256=s\n")
        self.zip = os.path.join(self.dist, "ami-256-alpha.9.zip")
        with zipfile.ZipFile(self.zip, "w") as z:
            for p in B.PAKS:
                z.writestr(p + ".pak", b"x")
        self.commit = B.build_commit()
        self.patches = [mock.patch.object(B, "DIST", self.dist), mock.patch.object(B.fetch_ami, "ENV_FILE", self.env_file)]
        for p in self.patches:
            p.start()
            self.addCleanup(p.stop)

    def manifest(self, **over):
        m = {"version": "ami-256-alpha.9", "ami_commit": self.commit, "partial": False, "steps": list(B.STEPS),
             "tree_changes": [], "tools": {"blender": "Blender 4", "makeobj": "Makeobj version 60"},
             "zip_sha256": B.sha256_file(self.zip), "paks": {}}
        m.update(over)
        with open(os.path.join(self.dist, "ami-256-alpha.9.json"), "w", encoding="utf-8") as f:
            json.dump(m, f)

    def upload(self, *extra):
        with mock.patch.object(B, "run") as run, mock.patch.object(B, "tag_exists", return_value=False) as te:
            B.main(["upload", "--version", "alpha.9", *extra])
        return run, te

    def env_text(self):
        with open(self.env_file, encoding="utf-8") as f:
            return f.read()

    def test_uploads_and_rewrites(self):
        self.manifest()
        run, _ = self.upload()
        cmd = run.call_args[0][0]
        self.assertEqual(cmd[:4], ["gh", "release", "create", "vendor-ami-256-alpha.9"])
        self.assertIn("--prerelease", cmd)
        self.assertIn("--latest=false", cmd)
        env = self.env_text()
        self.assertIn("AMI_VERSION=ami-256-alpha.9\n", env)
        self.assertIn("releases/download/vendor-ami-256-alpha.9/ami-256-alpha.9.zip\n", env)
        self.assertIn("AMI_ZIP_SHA256=" + B.sha256_file(self.zip), env)
        self.assertIn("AMI_COMMIT=" + self.commit, env)

    def test_dry_run_changes_nothing(self):
        self.manifest()
        before = self.env_text()
        run, _ = self.upload("--dry-run")
        run.assert_not_called()
        self.assertEqual(self.env_text(), before)

    def test_refuses_partial(self):
        self.manifest(partial=True)
        with self.assertRaises(SystemExit):
            self.upload()

    def test_refuses_other_commit(self):
        self.manifest(ami_commit="0" * 40)
        with self.assertRaises(SystemExit):
            self.upload()

    def test_refuses_skipped_steps(self):
        self.manifest(steps=["build", "release"])
        with self.assertRaises(SystemExit):
            self.upload()

    def test_refuses_old_manifest_without_steps(self):
        self.manifest(steps=None)
        with self.assertRaises(SystemExit):
            self.upload()

    def test_refuses_missing_tool_versions(self):
        self.manifest(tools={"blender": "", "makeobj": "Makeobj version 60"})
        with self.assertRaises(SystemExit):
            self.upload()

    def test_refuses_tree_changes(self):
        self.manifest(tree_changes=["tools/blender/sheetlib/core.py"])
        with self.assertRaises(SystemExit):
            self.upload()

    def test_refuses_changed_zip(self):
        self.manifest(zip_sha256="0" * 64)
        with self.assertRaises(SystemExit):
            self.upload()

    def test_refuses_existing_tag(self):
        self.manifest()
        with mock.patch.object(B, "run") as run, mock.patch.object(B, "tag_exists", return_value=True):
            with self.assertRaises(SystemExit):
                B.main(["upload", "--version", "alpha.9"])
        run.assert_not_called()


if __name__ == "__main__":
    unittest.main()
