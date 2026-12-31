"""pick_tests.py の検査。MIT License。

- 落ちた 9 件（2026-12-27〜28 の PR の CI）の変えたファイルで、落ちた物が選ばれること（表 pick_tests_reads.json の実物で見る）。
    python -X utf8 -m unittest discover -s tools -p "test_pick_tests.py"
"""
import contextlib
import functools
import io
import os
import re
import subprocess
import tempfile
import unittest
from unittest import mock

import pick_tests as P

TOWN = "objects/city/town_buildings/"
# (PR, 落ちたコミットの変えたファイルの抜き出し, 落ちたテスト)
FAILURES = (
    ("#1414", ["objects/vehicle/road/horse_omnibus/horse_omnibus.yaml", "objects/vehicle/road/horse_omnibus/horse_omnibus.png",
               "objects/vehicle/road/horse_omnibus/blender/render_horse_omnibus.py", "objects/vehicle/road/draw_vehicles.py",
               "tools/blender/carriage_parts.py"],
     ["test_vehicle_art.py", "test_doc_code.py"]),
    ("#1434 02e22c3f", [TOWN + "shop.png", TOWN + "shop.yaml", "objects/industry/coal_chain/coal_mine.yaml"],
     ["test_special_colors.py", "test_dat_cells.py"]),
    ("#1434 9e127c58", ["objects/industry/coal_chain/coal_mine.yaml", "objects/industry/coal_chain/coal_mine.png"], ["test_dat_cells.py"]),
    ("#1438", [TOWN + "blender/office.py", TOWN + "blender/ground.py"], ["test_blender_art.py"]),
    ("#1443", ["objects/city/town_blocks/draw_town_blocks.py", "objects/city/town_blocks/blender/render_town_blocks.py",
               "tools/blender/kept.py"], ["test_town_blocks.py"]),
    ("#1459", ["objects/airport/air_floodlight/air_floodlight.yaml", "objects/airport/air_paving/air_paving.yaml"],
     ["test_needs_ground.py"]),
    ("#1466", ["objects/airport/terminal/air_terminal.yaml", "text/ja.tab", "text/en.tab"], ["test_text.py"]),
)
IMAGES = (("#1435", "docs/records/2026-12-28_city-rules/compare-plans.png"),
          ("#1482", "docs/records/2026-12-28_cobble-tram-screens/final-day.png"))

# CI の build ジョブが流す物のうち、PAK_CHECKS に入れない物と理由
ELSEWHERE = {
    "lint_config.py": "test_lint_config.py が config/ の実物を見る。config/*.tab で選ばれる",
    "demo_citycar.py": "doc_checks が simuconf.tab・demo.sve で選ぶ（pak は要らない）",
    "left_traffic.py": "test_left_traffic.py が同じ手で組む。信号の表と絵で選ばれる",
    "grain_check.py": "警告だけで、CI は落ちない",
}


def _git(root, *args):
    return subprocess.run(["git", "-C", root, *args], capture_output=True, check=True).stdout.decode("utf-8")


class FailedCaseTest(unittest.TestCase):
    def test_tests_are_picked(self):
        for pr, files, expected in FAILURES:
            with self.subTest(pr):
                tests, _ = P.select(files)
                self.assertEqual([t for t in expected if t not in tests], [])
                self.assertLess(len(tests), len(P.test_names()) / 2)

    def test_record_images_are_checked(self):
        for pr, path in IMAGES:
            with self.subTest(pr):
                self.assertIn("記録の画像の大きさ", _would(path))

    def test_what_builds_the_pak(self):
        # 新しい種類の節の足し忘れ・消した物は、組んだ pak を見る検査だけが分かる（#1603・#1647）
        scripts = [f"tools/{c[0]}" for chain in P.PAK_CHECKS for c in chain]
        for path in ("objects/industry/x/field.yaml", "infra/road/x/x.dat", "tools/build.py", "tools/pak_meta.py",
                     "tools/removed_names.txt", "demo/demo.sve", "config/simuconf.tab", *scripts):
            self.assertIn(P.PAK_JOB, _would(path), path)
        # way.json は build.py が読まない（dat との食い違いは test_ami_way.py が見る）
        for path in ("docs/a.md", "objects/industry/x/x.png", "infra/road/x/way.json", "infra/road/x/x.png", "config/menuconf.tab"):
            self.assertNotIn(P.PAK_JOB, _would(path), path)
        self.assertIn("test_ami_way.py", P.select(["infra/road/pak256_road/way.json"])[0])

    def test_every_check_of_the_ci_build_job_has_a_place(self):
        """CI の build ジョブに検査を足したら、手元で流すか、流さない理由をここに書く（#1647）。"""
        with open(os.path.join(P.ROOT, ".github", "workflows", "ci.yml"), encoding="utf-8") as f:
            job = re.search(r"(?ms)^  build:\n(.*?)^  \w+:\n", f.read())[1]
        job = re.sub(r"(?m)^\s*#.*$", "", job)
        found = set(re.findall(r"\btools/([\w/-]+\.py)\b", job))
        here = {"build.py"} | {c[0] for chain in P.PAK_CHECKS for c in chain}
        self.assertEqual(found, here | set(ELSEWHERE))
        self.assertEqual(here & set(ELSEWHERE), set())

    def test_big_image_fails(self):
        with tempfile.TemporaryDirectory() as tmp, mock.patch.object(P, "ROOT", tmp):
            with open(os.path.join(tmp, "a.png"), "wb") as f:
                f.write(b"0" * (P.record_image.MAX_BYTES + 1))
            ok, out = P.image_sizes(["a.png"])
            self.assertFalse(ok)
            self.assertIn("a.png", out)


class PakChecksTest(unittest.TestCase):
    """pak を組む検査は、道具を呼ぶ所を差し替えて、順と結果だけを見る。"""

    def run_with(self, fail=()):
        calls = []

        def tool(script, *args):
            calls.append(script)
            if script == "check_zip.py":  # 引数なしだと dist/ のほかの zip を見る
                self.assertEqual(args, (P.PAK_ZIPS[0],))
            return script not in fail, f"{script} のログ\n"

        with tempfile.TemporaryDirectory() as tmp, mock.patch.object(P, "ROOT", tmp), mock.patch.object(P, "run_tool", side_effect=tool):
            for path in P.PAK_ZIPS:
                os.makedirs(os.path.dirname(os.path.join(tmp, path)), exist_ok=True)
                open(os.path.join(tmp, path), "wb").close()
            ok, out = P.pak_checks()
            left = [path for path in P.PAK_ZIPS if os.path.exists(os.path.join(tmp, path))]
        return ok, out, calls, left

    def test_builds_once_and_removes_the_zips(self):
        ok, out, calls, left = self.run_with()
        self.assertTrue(ok)
        self.assertEqual((calls[0], calls.count("build.py"), out, left), ("build.py", 1, "", []))
        self.assertEqual(sorted(calls[1:]), sorted(c[0] for chain in P.PAK_CHECKS for c in chain))
        self.assertLess(calls.index("package.py"), calls.index("check_zip.py"))

    def test_each_failure_is_told_and_the_others_still_run(self):
        ok, out, calls, left = self.run_with(("check_names.py", "package.py"))
        self.assertFalse(ok)
        self.assertIn("check_names.py のログ", out)
        self.assertIn("package.py のログ", out)
        self.assertNotIn("check_demo.py のログ", out)
        self.assertIn("check_demo.py", calls)
        self.assertNotIn("check_zip.py", calls)  # zip が無いので流さない
        self.assertEqual(left, [])

    def test_failed_build_stops(self):
        ok, out, calls, _ = self.run_with(("build.py",))
        self.assertFalse(ok)
        self.assertIn("build.py のログ", out)
        self.assertEqual(calls, ["build.py"])


def _would(path):
    """仮のフォルダに同じパスのファイルを置いて、流す物の名前を返す（元の画像は PR の途中の物で、main に無い）。"""
    with tempfile.TemporaryDirectory() as tmp, mock.patch.object(P, "ROOT", tmp):
        full = os.path.join(tmp, path)
        os.makedirs(os.path.dirname(full))
        open(full, "wb").close()
        return [n for n, _, _ in P.doc_checks([path])]


class SelectTest(unittest.TestCase):
    TRACKED = ["a/x/1.yaml", "a/x/2.yaml", "a/y/3.yaml", "a/y/4.yaml", "a/z/5.yaml", "b/6.yaml"]

    def test_compress(self):
        self.assertEqual(P.compress({"a/x/1.yaml", "a/x/2.yaml", "a/y/3.yaml", "a/y/4.yaml"}, self.TRACKED), ["a/*.yaml"])
        self.assertEqual(P.compress({"a/x/1.yaml", "a/x/2.yaml"}, self.TRACKED), ["a/x/*.yaml"])
        self.assertEqual(P.compress({"b/6.yaml"}, self.TRACKED), ["b/6.yaml"])

    def test_select(self):
        with tempfile.TemporaryDirectory() as tmp:
            for name, text in (("test_foo.py", ""), ("test_sweep.py", ""), ("test_new.py", 'glob("objects", "bar.yaml")'),
                               ("test_doc_code.py", "")):
                with open(os.path.join(tmp, name), "w", encoding="utf-8") as f:
                    f.write(text)
            reads = {"test_sweep.py": {"reads": ["objects/*.yaml"]}, "test_foo.py": {"reads": []}, "test_doc_code.py": {"reads": []}}
            tests, unknown = P.select(["objects/c/d.yaml", "tools/foo.py", "x.bin"], reads, tmp)
            self.assertEqual(set(tests), {"test_sweep.py", "test_new.py", "test_foo.py", "test_doc_code.py"})
            self.assertEqual(unknown, ["x.bin"])

    def test_new_and_deleted_files_under_listed_dirs(self):
        with tempfile.TemporaryDirectory() as tmp:
            for name in ("test_depot.py", "test_other.py"):
                open(os.path.join(tmp, name), "w").close()
            reads = {"test_depot.py": {"reads": ["infra/rail/x_depot/x.dat"], "lists": ["infra", "infra/rail"]},
                     "test_other.py": {"reads": ["infra/rail/x_depot/x.dat"], "lists": []}}
            known = {"infra/rail/x_depot/x.dat"}
            tests, _ = P.select(["infra/maglev/m_depot/m.dat"], reads, tmp, known)
            self.assertEqual(set(tests), {"test_depot.py"})
            tests, unknown = P.select(["infra/maglev/m_depot/m.png"], reads, tmp, known)
            self.assertEqual(unknown, ["infra/maglev/m_depot/m.png"])

    def test_compress_dirs(self):
        tracked = ["a/x/1", "a/y/2", "b/z/3"]
        self.assertEqual(P.compress_dirs({"a", "a/x", "a/y", "b"}, tracked), ["a/**", "b"])

    def test_changed_files(self):
        """足した（未追跡も）・消した・移した物が、前と後の名前で出る。"""
        with tempfile.TemporaryDirectory() as tmp:
            def git(*args):
                _git(tmp, "-c", "user.name=t", "-c", "user.email=t@example.invalid", "-c", "commit.gpgsign=false",
                     "-c", "core.autocrlf=false", *args)

            def put(name, text):
                with open(os.path.join(tmp, name), "w", encoding="utf-8") as f:
                    f.write(text)

            git("init", "-q", "-b", "main")
            put("keep", "1")
            put("gone", "2")
            put("old", "3")
            git("add", "-A")
            git("commit", "-q", "-m", "a")
            git("checkout", "-q", "-b", "work")
            git("mv", "old", "moved")
            git("rm", "-q", "gone")
            git("commit", "-q", "-m", "b")
            put("untracked", "4")
            with mock.patch.object(P, "ROOT", tmp), mock.patch.object(P, "git", functools.partial(_git, tmp)):
                self.assertEqual(P.changed_files("main"), ["gone", "moved", "old", "untracked"])
                self.assertEqual(P.base_files("main"), {"keep"})

    def test_writing_a_tracked_file_fails(self):
        # CI の run_tests.py と同じく、追跡しているファイルに書いたテストは失敗にする（#1672）
        for writes, expected in (([], True), (["ci.env"], False)):
            with mock.patch.object(P.run_tests, "run_module", return_value=("test_a.py", True, 1, 0, 0.1, "", [], writes)):
                ok, out = P.run_test("test_a.py")
                self.assertEqual(ok, expected)
                self.assertEqual("ci.env" in out, not expected)

    def test_exit_code(self):
        for ok, code in ((True, 0), (False, 1)):
            with mock.patch.object(P, "run_test", return_value=(ok, "")), mock.patch.object(P, "docs_lint", return_value=(True, "")), \
                    mock.patch.object(P, "pak_checks", return_value=(True, "")):
                with contextlib.redirect_stdout(io.TextIOWrapper(io.BytesIO(), encoding="utf-8")):
                    self.assertEqual(P.main(["--files", "objects/goods/goods.yaml", "--jobs", "1"]), code)


if __name__ == "__main__":
    unittest.main()
