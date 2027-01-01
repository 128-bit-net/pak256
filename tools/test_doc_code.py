"""文書とコードの食い違いの検査（#797）。名前と数だけを見る。文の言い回しは見ない。記録（docs/records/）は見ない。

1. docs/layout.md の「道具」の節に、tools/ の全ファイルがあること。節にあって実物の無い名前が無いこと。
2. `--drive` を受ける道具の並びが、tools/test_run_pak.py の表と docs/game-check.md で同じこと。
3. docs/ の文書が指す `tools/…`・`objects/…` などのパスが実在すること。
4. docs/smoke.md の煙の表の「使う物」の名前が、表（.yaml）の `smoke:` と同じこと。

落ちたときは、メッセージの指すファイルに、書かれている名前を足す（または消す）。
    python -X utf8 tools/test_doc_code.py
"""
import glob
import os
import re
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)

FILE_EXT = (".py", ".json", ".txt", ".nut", ".sh", ".yaml", ".mjs", ".tsv")
SECTION_START = "## 道具"
SECTION_END = "## 全部を描き直して差を確かめる"
BLENDER_PARA = "物をまたいで使う Blender の描画の道具は"
SKIP_DIRS = {"__pycache__"}


def read(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
        return f.read()


def tool_files(folder=os.path.join(ROOT, "tools")):
    """tools/ の全ファイルの、tools/ からの相対パス（/ 区切り）。"""
    out = []
    for dirpath, dirnames, names in os.walk(folder):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
        for n in names:
            out.append(os.path.relpath(os.path.join(dirpath, n), folder).replace(os.sep, "/"))
    return sorted(out)


def ticks(text):
    return re.findall(r"`([^`]+)`", text)


def file_like(token):
    return token.endswith(FILE_EXT) and not re.search(r"[\s<>*{}]", token)


def section(text, start, end):
    m = re.search(r"^" + re.escape(start) + r"$", text, re.M)
    e = re.search(r"^" + re.escape(end) + r"$", text, re.M)
    if not m or not e or e.start() < m.start():
        raise AssertionError(f"docs/layout.md の `{start}` から `{end}` までの節が読めない。見出しを戻すか、この検査の SECTION_START・SECTION_END を直す")
    return text[m.start():e.start()]


def tools_table_problems(layout, files):
    """layout.md の全文と tools/ のファイル一覧（相対パス）から、食い違いの文の一覧を返す。"""
    body = section(layout, SECTION_START, SECTION_END)
    rows = [[c.strip() for c in ln.strip().strip("|").split("|", 1)] for ln in body.splitlines() if ln.startswith("| `")]
    first = set()  # 1 列目の名前
    check_row = ""  # vehicle_check/ の行の 2 列目
    for col1, col2 in rows:
        names = ticks(col1)
        first.update(t for t in names if file_like(t))
        if "vehicle_check/" in names:
            check_row = col2
    blender = next((p for p in body.split("\n\n") if p.startswith(BLENDER_PARA)), "")
    where = {"blender/": (blender, "「道具」の節の『" + BLENDER_PARA + "』の段落"),
             "vehicle_check/": (check_row, "「道具」の節の表の `vehicle_check/` の行")}
    problems = []
    if not blender:
        problems.append(f"docs/layout.md の「道具」の節に、『{BLENDER_PARA}』で始まる段落が無い。段落を戻すか、この検査の BLENDER_PARA を直す")
    if not check_row:
        problems.append("docs/layout.md の「道具」の表に 1 列目が `vehicle_check/` の行が無い。行を戻すか、この検査を直す")
    for f in files:
        folder = f.split("/")[0] + "/" if "/" in f else ""
        base = f.split("/")[-1]
        if folder in where:
            text, label = where[folder]
            if not text:
                continue  # 段落・行が無いことは上で 1 件だけ出す
            if base not in {t.split("/")[-1] for t in ticks(text) if file_like(t)}:
                problems.append(f"tools/{f} が docs/layout.md の{label}に無い。`{base}` を足す")
        elif f not in first:
            problems.append(f"tools/{f} が docs/layout.md の「道具」の表に無い。1 列目に `{f}` の行（または既にある行の名前）を足す")
    for t in sorted(first):
        if t not in files:
            problems.append(f"docs/layout.md の「道具」の表の `{t}` は tools/ に無い。名前を直すか、消す")
    for label, text, folder in (("『" + BLENDER_PARA + "』の段落", blender, "blender/"), ("表の `vehicle_check/` の行", check_row, "vehicle_check/")):
        for t in sorted({t for t in ticks(text) if file_like(t)}):
            if folder + t.split("/")[-1] not in files and t not in files:
                problems.append(f"docs/layout.md の「道具」の節の{label}の `{t}` は tools/{folder} にも tools/ にも無い。名前を直すか、消す")
    return problems


def drive_lists(game_check):
    """game-check.md の `--drive` を受ける道具の並び: (全部, 既定が right) の名前の集合。"""
    line = next((ln for ln in game_check.splitlines() if "tools/vehicle_check/" in ln and "--drive" in ln and "既定が" in ln), None)
    if line is None:
        return None
    names = {t[:-3] for t in ticks(line) if t.endswith(".py")}
    head = line[:line.index("既定が")]
    right = {t[:-3] for t in ticks(line[head.rindex("（") if "（" in head else head.rindex("("):line.index("既定が")]) if t.endswith(".py")}
    return names, right


def drive_problems(game_check, launchers, scenes, right):
    got = drive_lists(game_check)
    if got is None:
        return ["docs/game-check.md から `--drive` を受ける道具の並び（`tools/vehicle_check/`・`--drive`・「既定が」を含む行）が読めない。行を戻すか、この検査を直す"]
    names, doc_right = got
    out = []
    for label, want, have in (("道具の並び", set(launchers) | set(scenes), names), ("既定が right の並び", set(right), doc_right)):
        for n in sorted(want - have):
            out.append(f"docs/game-check.md の {label}に `{n}.py` が無い。足す（正は tools/test_run_pak.py の表）")
        for n in sorted(have - want):
            out.append(f"docs/game-check.md の {label}の `{n}.py` は tools/test_run_pak.py の表に無い。消すか、表に足す")
    return out


PATH_RE = re.compile(r"`((?:tools|objects|infra|config|docs|text|sound|demo|site)/[^`\s]*)`")


def path_problems(name, text, exists):
    out = []
    for m in PATH_RE.finditer(text):
        p = re.sub(r"(:\d+|#L\d+)$", "", m.group(1).rstrip(".,:"))
        if re.search(r"[*<>{}$|\[\]…]|\.\.\.|YYYY", p):
            continue
        if p.startswith("docs/records"):
            continue  # 記録は見ない（CI の作業ツリーには無いことがある）
        if not exists(p):
            out.append(f"{name} の `{p}` が実在しない。パスを直すか、消す")
    return out


def smoke_users(table_text):
    """煙の表の行ごとの、`pak256_` で始まる使う物の名前（名前が書いてある行だけ）。名前の無い行は空の集合。"""
    out = {}
    for ln in table_text.splitlines():
        cols = [c.strip() for c in ln.strip().strip("|").split("|")]
        if len(cols) >= 2 and re.fullmatch(r"`pak256_smoke_\w+`", cols[0]):
            names = {t for t in ticks(cols[1]) if t.startswith("pak256_")}
            out[cols[0].strip("`")] = names
    return out


def yaml_smokes(root=ROOT):
    """{煙の名前: {表の name の集合}}。"""
    out = {}
    for p in glob.glob(os.path.join(root, "objects", "**", "*.yaml"), recursive=True):
        with open(p, encoding="utf-8") as f:
            text = f.read()
        s = re.search(r"^smoke:\s*([^\s#]+)", text, re.M)
        n = re.search(r"^name:\s*([^\s#]+)", text, re.M)
        if s and n:
            out.setdefault(s.group(1), set()).add(n.group(1))
    return out


def smoke_problems(smoke_md, actual):
    out = []
    users = smoke_users(smoke_md)
    if not users:
        out.append("docs/smoke.md の煙の表（1 列目が `pak256_smoke_…` の行）が読めない。表を戻すか、この検査を直す")
    for smoke in sorted(set(actual) - set(users)):
        out.append(f"docs/smoke.md の煙の表に `{smoke}` の行が無い。足す（表に `smoke: {smoke}` がある）")
    for smoke, doc in users.items():
        if not doc:
            continue  # 名前を書かない行（工場・船など）は、行があることだけ見る
        have = actual.get(smoke, set())
        for n in sorted(have - doc):
            out.append(f"docs/smoke.md の `{smoke}` の「使う物」に `{n}` が無い。足す（表に `smoke: {smoke}` がある）")
        for n in sorted(doc - have):
            out.append(f"docs/smoke.md の `{smoke}` の「使う物」の `{n}` の表に `smoke: {smoke}` が無い。消すか、表に足す")
    return out


LAYOUT = (
    "## 道具\n\n| ファイル | すること |\n|---|---|\n"
    "| `a.py` | あ |\n| `b.py`・`test_b.py` | い |\n| `ci/x.sh` | う |\n"
    "| `vehicle_check/` | `r.py`・`s.nut`・`a.py` |\n\n"
    + BLENDER_PARA + "置く（`c.py` = 場面）。\n\n## 全部を描き直して差を確かめる\n")
FILES = ["a.py", "b.py", "test_b.py", "ci/x.sh", "vehicle_check/r.py", "vehicle_check/s.nut", "blender/c.py"]


class FakeTest(unittest.TestCase):
    """検査そのものが、足す・消す・数を変えるで落ちること（仮のデータ）。"""

    def test_clean(self):
        self.assertEqual(tools_table_problems(LAYOUT, FILES), [])

    def test_new_tool_not_in_doc(self):
        for f in ("new.py", "ci/new.sh", "vehicle_check/new.py", "blender/new.py"):
            with self.subTest(f):
                (msg,) = tools_table_problems(LAYOUT, FILES + [f])
                self.assertIn(f"tools/{f}", msg)

    def test_doc_name_without_file(self):
        (msg,) = tools_table_problems(LAYOUT, [f for f in FILES if f != "b.py"])
        self.assertIn("`b.py` は tools/ に無い", msg)
        self.assertEqual(len(tools_table_problems(LAYOUT, [f for f in FILES if f != "blender/c.py"])), 1)

    def test_wording_change_is_ignored(self):
        self.assertEqual(tools_table_problems(LAYOUT.replace("あ", "別の言い方"), FILES), [])

    def test_drive_list(self):
        doc = "- `tools/vehicle_check/` の走らせる道具（`run.py`・`a_run.py`）も `--drive` を受ける（`a_run.py` は既定が right）。"
        self.assertEqual(drive_problems(doc, ["run", "a_run"], [], ["a_run"]), [])
        self.assertEqual(len(drive_problems(doc, ["run", "a_run", "b_run"], [], ["a_run"])), 1)
        self.assertEqual(len(drive_problems(doc, ["run"], [], ["a_run"])), 1)
        self.assertEqual(len(drive_problems(doc, ["run", "a_run"], [], [])), 1)
        self.assertEqual(drive_problems(doc.replace("を受ける", "を受けます"), ["run", "a_run"], [], ["a_run"]), [])
        self.assertEqual(len(drive_problems("無い", [], [], [])), 1)
        self.assertEqual(drive_problems(doc.replace("（", "(").replace("）", ")"), ["run", "a_run"], [], ["a_run"]), [])

    def test_path(self):
        text = "`tools/a.py` と `tools/b.py` と `tools/*.py` と `docs/records/x.md` と `tools/a.py:12`"
        (msg,) = path_problems("X.md", text, lambda p: p == "tools/a.py")
        self.assertIn("tools/b.py", msg)

    def test_smoke(self):
        md = "| `pak256_smoke_a` | `pak256_x`・`pak256_y` |\n| `pak256_smoke_b` | 工場 |\n"
        self.assertEqual(smoke_problems(md, {"pak256_smoke_a": {"pak256_x", "pak256_y"}}), [])
        self.assertEqual(len(smoke_problems(md, {"pak256_smoke_a": {"pak256_x"}})), 1)
        self.assertEqual(len(smoke_problems(md, {"pak256_smoke_a": {"pak256_x", "pak256_y", "pak256_z"}})), 1)


class RealTest(unittest.TestCase):
    def test_tools_table(self):
        problems = tools_table_problems(read("docs/layout.md"), tool_files())
        self.assertEqual(problems, [], "\n" + "\n".join(problems))

    def test_drive_list(self):
        import test_run_pak as T
        # balance_run は表の SCENES にいて、既定が right（test_run_pak の test_balance_run_passes_pak_and_drive が守る）
        problems = drive_problems(read("docs/game-check.md"), T.LAUNCHERS, T.SCENES, T.RIGHT_BY_DEFAULT + ("balance_run",))
        self.assertEqual(problems, [], "\n" + "\n".join(problems))

    def test_doc_paths_exist(self):
        problems = []
        for p in sorted(glob.glob(os.path.join(ROOT, "docs", "*.md"))) + [os.path.join(ROOT, n) for n in ("README.md", "CONTRIBUTING.md", "AGENTS.md")]:
            name = os.path.relpath(p, ROOT).replace(os.sep, "/")
            problems += path_problems(name, read(name), lambda q: os.path.exists(os.path.join(ROOT, q)))
        self.assertEqual(problems, [], "\n" + "\n".join(problems))

    def test_smoke_users(self):
        problems = smoke_problems(read("docs/smoke.md"), yaml_smokes())
        self.assertEqual(problems, [], "\n" + "\n".join(problems))


if __name__ == "__main__":
    unittest.main()
