"""run_tests.py の検査（検査の数の合計と、失敗・0 件のファイルで終了コード 1 になること）。MIT License。
    python -X utf8 -m unittest discover -s tools -p "test_*.py"
"""
import contextlib
import io
import os
import re
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import run_tests  # noqa: E402

PASS = "import unittest\nclass T(unittest.TestCase):\n    def test_a(self): pass\n    @unittest.skip('x')\n    def test_b(self): pass\n"
FAIL = "import unittest\nclass T(unittest.TestCase):\n    def test_a(self): self.fail('NG')\n"
ONE = "import unittest\nclass T(unittest.TestCase):\n    def test_a(self): pass\n"
# 終了コード 0 のまま 1 件も流れない形（モジュールごと飛ばす）
SKIPPED_MODULE = "import unittest\ndef setUpModule(): raise unittest.SkipTest('x')\nclass T(unittest.TestCase):\n    def test_a(self): pass\n"


class RunTestsTest(unittest.TestCase):
    def run_on(self, files, *extra):
        with tempfile.TemporaryDirectory() as folder:
            for name, body in files.items():
                with open(os.path.join(folder, name), "w", encoding="utf-8") as f:
                    f.write(body)
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                code = run_tests.main(["--jobs", "2", *extra], folder=folder)
        return code, out.getvalue()

    def test_counts_are_summed(self):
        code, out = self.run_on({"test_one.py": PASS, "test_two.py": ONE})
        self.assertEqual(code, 0, out)
        self.assertIn("2 ファイル、3 件（飛ばした 1）", out)

    def test_failure_and_no_tests_fail(self):
        for files in ({"test_one.py": PASS, "test_bad.py": FAIL}, {"test_empty.py": ""},
                      {"test_one.py": PASS, "test_skipped.py": SKIPPED_MODULE}, {}):
            code, out = self.run_on(files)
            self.assertEqual(code, 1, out)

    def test_slow_file_missing_from_the_table_is_pointed_out_on_ci(self):
        # 表に無い物は 1 秒と数えるので、重い物が載っていないと組が偏る（#1762）。落とさずに注意だけを出す
        for unlisted, env, listed, expected in ((0, {"GITHUB_ACTIONS": "true"}, {}, True), (0, {"GITHUB_ACTIONS": ""}, {}, False),
                                                (600, {"GITHUB_ACTIONS": "true"}, {}, False),
                                                (0, {"GITHUB_ACTIONS": "true"}, {"test_one.py": 40}, False)):
            with self.subTest(unlisted=unlisted, env=env, listed=listed), mock.patch.dict(os.environ, env), \
                    mock.patch.object(run_tests, "UNLISTED", unlisted), mock.patch.dict(run_tests.WEIGHTS, listed):
                code, out = self.run_on({"test_one.py": ONE})
                self.assertEqual(code, 0, out)
                self.assertEqual("::warning::[run_tests] WEIGHTS に無い重い検査: test_one.py" in out, expected, out)

    def test_docs_selection(self):
        files = {"test_reads.py": "import helper\n" + ONE, "helper.py": "P = ('docs', 'a.txt')\n",
                 "test_plain.py": '"""docs/layout.md を見る、は説明文。"""\n' + ONE}
        code, out = self.run_on(files, "--docs")
        self.assertEqual(code, 0, out)
        self.assertIn("1 ファイル、1 件", out)
        self.assertIn("test_reads.py", out)

    def test_unlisted_reader_fails(self):
        # 名前を組み立てて開くと拾えない。流したときに記録から見つけて止める
        body = ("import os, unittest\nclass T(unittest.TestCase):\n    def test_a(self):\n"
                f"        open(os.path.join({run_tests.ROOT!r}, 'README.' + 'md'), 'rb').close()\n")
        code, out = self.run_on({"test_hidden.py": body})
        self.assertEqual(code, 1, out)
        self.assertIn("README.md", out)

    def test_writing_a_tracked_file_fails(self):
        # 並べて流す別の検査が書きかけを読んで落ちる（#1672）。中身が同じままでも止める。ここでは中身を変えずに、同じ出来事だけを起こす
        head = "import os, sys, tempfile, unittest\nclass T(unittest.TestCase):\n    def test_a(self):\n"
        path = os.path.join(run_tests.ROOT, "ci.env")
        calls = [f"open({path!r}, 'r+b').close()", f"os.close(os.open({path!r}, os.O_WRONLY))", f"sys.audit('os.truncate', {path!r}, 0)",
                 f"sys.audit('os.remove', {path!r}, -1)", f"sys.audit('os.rename', 'x', {path!r}, -1, -1)",
                 f"sys.audit('_winapi.CopyFile2', 'x', {path!r}, 0)"]
        if os.path.isdir("/proc/self/fd"):   # Linux の shutil.rmtree の消し方（名前だけと、フォルダの fd）
            calls.append(f"sys.audit('os.remove', 'ci.env', os.open({run_tests.ROOT!r}, os.O_RDONLY))")
        for call in calls:
            with self.subTest(call):
                code, out = self.run_on({"test_writes.py": f"{head}        {call}\n"})
                self.assertEqual(code, 1, out)
                self.assertIn(f"{run_tests.WROTE}（ci.env）", out)
        for call in (f"open({path!r}, 'rb').close()", "tempfile.TemporaryFile().close()", "sys.audit('os.remove', 'ci.env', 999)",
                     "d = tempfile.TemporaryDirectory(); open(os.path.join(d.name, 'ci.env'), 'w').close(); d.cleanup()",   # 根のファイルと同じ名前
                     f"sys.audit('os.remove', {os.path.join(run_tests.ROOT, 'build', 'no_such_file')!r}, -1)"):   # 読むだけ・外・追跡していない物
            with self.subTest(call):
                code, out = self.run_on({"test_reads.py": f"{head}        {call}\n"})
                self.assertEqual(code, 0, out)

    def test_reading_under_record(self):
        # pick_tests.py --record の中（read_trace を引き継ぐ）でも、中で流す検査は .md だけを文書に数える（#1718）
        body = ("import unittest\nclass T(unittest.TestCase):\n    def test_a(self):\n"
                f"        open({os.path.join(run_tests.ROOT, 'ci.env')!r}, 'rb').close()\n")
        trace = os.path.join(run_tests.HERE, "ci", "read_trace")
        with mock.patch.dict(os.environ, {"PYTHONPATH": trace}):
            code, out = self.run_on({"test_reads.py": body})
        self.assertEqual(code, 0, out)
        other = os.path.join(run_tests.ROOT, "other")   # 記録の置き場でない物は残す
        path = run_tests.python_path(os.pathsep.join((trace, other)))
        self.assertEqual(path.split(os.pathsep), [run_tests.TRACE_DIR, other])

    def test_every_test_file_is_listed(self):
        here = os.path.dirname(os.path.abspath(__file__))
        expected = {n for n in os.listdir(here) if n.startswith("test_") and n.endswith(".py")}
        self.assertEqual(set(run_tests.modules()), expected)

    def test_shards_cover_every_file_once(self):
        names = run_tests.modules()
        for count in range(1, 5):
            parts = [run_tests.shard(names, i, count) for i in range(1, count + 1)]
            self.assertEqual(sorted(n for p in parts for n in p), sorted(names), count)
            self.assertTrue(all(parts), count)

    def test_shard_runs_only_its_part(self):
        files = {"test_one.py": PASS, "test_two.py": ONE, "test_three.py": ONE}
        counts = 0
        for i in (1, 2):
            code, out = self.run_on(files, "--shard", f"{i}/2")
            self.assertEqual(code, 0, out)
            counts += int(re.search(r"ファイル、(\d+) 件", out)[1])
        self.assertEqual(counts, 4)
        with self.assertRaises(SystemExit), contextlib.redirect_stderr(io.StringIO()):
            run_tests.main(["--shard", "3/2"])

    def test_ci_runs_every_shard(self):
        """ci.yml の test の --shard の分母はジョブの数で、組の番号は 1 からの通し（ずれると流れないファイルが出る）。"""
        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        with open(os.path.join(root, ".github", "workflows", "ci.yml"), encoding="utf-8") as f:
            text = f.read()
        self.assertIn("run_tests.py --shard ${{ matrix.shard }}/${{ strategy.job-total }}", text)
        shards = [int(s) for s in re.search(r"shard: \[([\d, ]+)\]", text)[1].split(",")]
        self.assertEqual(shards, list(range(1, len(shards) + 1)))

if __name__ == "__main__":
    unittest.main()
