"""ci/docs_only.py の検査と、site.yml の paths の検査。MIT License。
    python -X utf8 -m unittest discover -s tools -p "test_docs_only.py"
"""
import contextlib
import fnmatch
import io
import os
import re
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "ci"))
import docs_only  # noqa: E402

# 変更の例: (足すか直すパス, 文書だけか, site.yml が走るか)
CASES = {
    "docs の md だけ": (["docs/layout.md"], True, False),
    "docs/standards.md だけ": (["docs/standards.md"], True, True),
    "site の md だけ": (["site/spec/rail.md"], True, True),
    "md と py": (["docs/layout.md", "tools/build.py"], False, False),
    "記録の md と画像": (["docs/records/2026-01-01_x.md", "docs/records/2026-01-01_x-screens/a.png"], True, False),
    "記録でない画像": (["docs/layout.md", "objects/a.png"], False, False),
    "記録でない docs の画像": (["docs/figures/a.png"], False, False),
    "記録の下のスクリプト":(["docs/records/2026-01-01_x-screens/a.py"], False, False),
}


class Repo:
    def __init__(self, folder):
        self.folder = folder
        self.git("init", "-q", "-b", "main")
        self.write("docs/old.md", "old\n")
        self.commit()

    def git(self, *args):
        cmd = ["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", "-c", "commit.gpgsign=false", *args]
        return subprocess.run(cmd, cwd=self.folder, check=True, stdout=subprocess.PIPE).stdout.decode().strip()

    def write(self, path, body):
        full = os.path.join(self.folder, path)
        os.makedirs(os.path.dirname(full), exist_ok=True)
        with open(full, "w", encoding="utf-8") as f:
            f.write(body)

    def commit(self):
        self.git("add", "-A")
        self.git("commit", "-q", "-m", "x")
        return self.git("rev-parse", "HEAD")

    def merge_commit(self):
        """今の HEAD を、PR の checkout と同じ形（親が基点と枝の合わせコミット）にする。"""
        head = self.git("rev-parse", "HEAD")
        base = self.git("rev-parse", "HEAD^")
        self.git("checkout", "-q", "--detach", base)
        self.git("merge", "-q", "--no-ff", "-m", "merge", head)


class DocsOnlyTest(unittest.TestCase):
    def decide_pr(self, change):
        with tempfile.TemporaryDirectory() as folder:
            repo = Repo(folder)
            change(repo)
            repo.commit()
            repo.merge_commit()
            return docs_only.decide({"GITHUB_EVENT_NAME": "pull_request"}, folder)[0]

    def test_cases(self):
        for label, (paths, expected, _) in CASES.items():
            with self.subTest(label):
                self.assertEqual(self.decide_pr(lambda r: [r.write(p, "new\n") for p in paths]), expected)

    def test_delete_and_rename_run_everything(self):
        self.assertFalse(self.decide_pr(lambda r: r.git("rm", "-q", "docs/old.md")))
        self.assertFalse(self.decide_pr(lambda r: r.git("mv", "docs/old.md", "docs/new.md")))

    def test_push(self):
        with tempfile.TemporaryDirectory() as folder:
            repo = Repo(folder)
            repo.git("remote", "add", "origin", folder)
            before = repo.git("rev-parse", "HEAD")
            repo.write("a.py", "x\n")
            middle = repo.commit()
            repo.write("docs/old.md", "new\n")
            repo.commit()
            env = {"GITHUB_EVENT_NAME": "push", "GITHUB_REF_TYPE": "branch"}
            self.assertTrue(docs_only.decide(dict(env, PUSH_BEFORE=middle), folder)[0])
            # 1 回の push に何コミットあっても、前の先端から比べる
            self.assertFalse(docs_only.decide(dict(env, PUSH_BEFORE=before), folder)[0])
            self.assertFalse(docs_only.decide(dict(env, PUSH_BEFORE="0" * 40), folder)[0])
            tag = dict(env, GITHUB_REF_TYPE="tag", PUSH_BEFORE=middle)
            self.assertFalse(docs_only.decide(tag, folder)[0])

    def test_failure_is_false(self):
        with tempfile.TemporaryDirectory() as folder:
            Repo(folder)
            out = os.path.join(folder, "output")
            for env in ({"GITHUB_EVENT_NAME": "pull_request"},  # 合わせコミットでない
                        {"GITHUB_EVENT_NAME": "push", "PUSH_BEFORE": "1" * 40},  # 取れない
                        {"GITHUB_EVENT_NAME": "workflow_dispatch"}):
                with contextlib.redirect_stdout(io.StringIO()):
                    self.assertEqual(docs_only.main(dict(env, GITHUB_OUTPUT=out), folder), 0)
            with open(out, encoding="utf-8") as f:
                self.assertEqual(f.read(), "docs_only=false\n" * 3)

    def test_ci_conditions(self):
        """ci.yml の条件。崩れると、コードの変更で検査が飛ぶか、タグで release が飛ぶ。"""
        with open(os.path.join(HERE, "..", ".github", "workflows", "ci.yml"), encoding="utf-8") as f:
            text = f.read()
        jobs = dict(zip(*[iter(re.split(r"^  ([a-z]+):\n", text.split("\njobs:\n")[1], flags=re.M)[1:])] * 2))
        skip = "    if: ${{ !cancelled() && needs.changes.outputs.docs_only != 'true' }}\n"
        for name in ("build", "redraw"):
            self.assertIn("    needs: changes\n", jobs[name])
            self.assertIn(skip, jobs[name])
        self.assertIn("    needs: changes\n    if: ${{ !cancelled() }}\n", jobs["test"])
        self.assertIn(" ${{ needs.changes.outputs.docs_only == 'true' && '--docs' || '' }}\n", jobs["test"])
        self.assertIn("    needs: [build, test]\n", jobs["release"])
        self.assertIn("    if: ${{ !cancelled() && github.ref_type == 'tag' && needs.build.result == 'success'"
                      " && needs.test.result == 'success' }}\n", jobs["release"])

    def test_without_merge_commit_is_false(self):
        """合わせコミットでなければ、最後のコミットが文書だけでも全部を流す。"""
        with tempfile.TemporaryDirectory() as folder:
            repo = Repo(folder)
            repo.write("a.py", "x\n")
            repo.commit()
            repo.write("docs/old.md", "new\n")
            repo.commit()
            with contextlib.redirect_stdout(io.StringIO()) as out:
                docs_only.main({"GITHUB_EVENT_NAME": "pull_request"}, folder)
            self.assertIn("docs_only=false", out.getvalue())

    def test_site_paths(self):
        with open(os.path.join(HERE, "..", ".github", "workflows", "site.yml"), encoding="utf-8") as f:
            lists = re.findall(r"^ +paths: \[(.*)\]$", f.read(), re.M)
        self.assertEqual(len(lists), 2)
        self.assertEqual(lists[0], lists[1], "push と pull_request の paths は同じにする")
        patterns = re.findall(r'"([^"]+)"', lists[0])
        for label, (paths, _, site) in CASES.items():
            with self.subTest(label):
                self.assertEqual(any(fnmatch.fnmatchcase(p, q) for p in paths for q in patterns), site)


if __name__ == "__main__":
    unittest.main()
