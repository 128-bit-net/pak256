"""`redraw_check.py --blender --changed` が、場面の中身が基点と同じ物を描かずに済ませる部品。MIT License。

描くスクリプトが Blender に渡すモデルを、基点の写しと今の木の両方で組み、描くはずの 1 枚ごとの場面の値
（tools/blender/scene_digest.py）が全部同じなら、描いても同じ絵になるので描かない（#1143）。
使えるのは、変わったのが Blender の中だけで読む .py（モデル・部品）のときだけ。次のどれかなら描く（`why_draw`）:

- 変わったファイルに、.py 以外の物（絵・表・dat・json）がある。
- 変わった .py を、描くスクリプトが Blender の外で読む（描くスクリプト自身・後の処理・外で import する物）。
- 描き方そのものが変わった（`ALWAYS_DRAW` のファイル、common.py の `DRAW_FUNCTIONS`）。
- 読み方を追いきれない、モデルが見つからない、値を作れない（Blender の失敗など）。
- 基点と今の値が違う。

Blender の版・ドライバ・Pillow を替えたことは git の差に出ないので、そのときは --changed を付けずに全部を描く（redraw_check.py）。
"""
import ast
import hashlib
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tarfile
import threading
import tempfile
from concurrent.futures import ThreadPoolExecutor

import redraw_select as rs

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "blender"))

# 変わったら、場面を比べずに描くファイル（描き方・装置・枠・後の処理）。
# 値を読むだけの digest_run.py・scene_digest.py は描画に使わないので入れない（入れると、直した版との比べが全部になる。#1215）
ALWAYS_DRAW = ("tools/blender/device.py", "tools/blender/iconsize.py", "tools/blender/post.py",
               "tools/blender/priority.py", "tools/blender/render.py", "tools/blender/run.py", "tools/blender/slots.py")
COMMON = "tools/blender/common.py"
# common.py の、描く設定・描き出し・マスクの関数。中身が変わったら描く
DRAW_FUNCTIONS = ("setup", "render", "_render_flat", "_render_data", "render_mask", "render_light_mask", "render_glow_mask",
                  "render_tile_ids")
# これを import する .py は Blender の中でだけ動く（common は bpy を読む）
BLENDER_MODULES = frozenset(("bpy", "bmesh", "mathutils", "common"))
BASE_DIRS = ("tools", "objects", "infra", "config")
SUFFIXES = ("_raw", "_mask", "_glow", "_light", "_tiles")
TIMEOUT = 7200   # 足元の 70 枚あまりは 1 回 15〜30 分かかる（遅い CI の機械でも切れない長さ。#1215）


def top_names(source):
    """モジュールの先頭の段で束ねる名前。"""
    names = set()
    for node in ast.parse(source).body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            names.add(node.name)
        elif isinstance(node, (ast.Import, ast.ImportFrom)):
            names |= {a.asname or a.name.split(".")[0] for a in node.names}
        elif isinstance(node, (ast.Assign, ast.AnnAssign)):
            for target in node.targets if isinstance(node, ast.Assign) else [node.target]:
                names |= {n.id for n in ast.walk(target) if isinstance(n, ast.Name)}
    return names


def one_argument_build(source):
    """build が、引数 1 つ（変種）で呼べる形か。共通の部品の build（ほかの引数が要る）はモデルではない。"""
    for node in ast.parse(source).body:
        if isinstance(node, ast.FunctionDef) and node.name == "build":
            args = node.args
            required = len(args.posonlyargs) + len(args.args) - len(args.defaults)
            return required <= 1 and bool(args.posonlyargs or args.args or args.vararg)
    return True   # import や代入で持つ build は、呼べるとみなす


def is_model_source(path, source):
    """run.py が流せる物（blender/ の下の、VARIANTS と build を持つ .py）の中身か。"""
    if "/blender/" not in path or not path.endswith(".py") or os.path.basename(path).startswith("render_"):
        return False
    try:
        return {"VARIANTS", "build"} <= top_names(source) and one_argument_build(source)
    except (SyntaxError, ValueError):
        return False


def is_model(root, path):
    try:
        with open(os.path.join(root, path), encoding="utf-8") as f:
            return is_model_source(path, f.read())
    except (OSError, ValueError):
        return False


def outer_closure(graph, script, models):
    """描くスクリプトが Blender の外で読むファイル。モデルは、import した物だけを数える（パスを渡すだけの物は数えない）。"""
    def blender_only(path):   # 先頭で bpy を読む物は Blender の外では動かない（その先も外で読まない）
        return path.endswith(".py") and bool(top_imports(os.path.join(graph.root, path)) & BLENDER_MODULES)

    search = {os.path.dirname(script)}
    seen, queue = {script}, [script]
    while queue:
        path = queue.pop()
        mod = graph.modules.get(path)
        if mod is None:
            continue
        search |= set(mod.path_dirs) | {os.path.dirname(path)}
        # 記録（docs/）に残る同じ名前の .py は、描くスクリプトが import する物ではない
        imported = {p for stem in mod.imports for p in graph.by_stem.get(stem, ()) if not p.startswith("docs/")}
        targets = imported | {p for p in graph.edges(path, search) if p not in models}
        for target in targets - seen:
            if blender_only(target):
                continue
            seen.add(target)
            queue.append(target)
    return seen


def draw_functions(source):
    """common.py の DRAW_FUNCTIONS と、render が呼ぶ関数（先の先まで）の中身。render は値の書き出しに差し替えるので、その先は値に出ない。"""
    functions = {n.name: n for n in ast.parse(source).body if isinstance(n, ast.FunctionDef)}
    names, queue = set(DRAW_FUNCTIONS), ["render"]
    while queue:
        node = functions.get(queue.pop())
        for used in ast.walk(node) if node else ():
            if isinstance(used, ast.Name) and used.id in functions and used.id not in names:
                names.add(used.id)
                queue.append(used.id)
    return {name: ast.dump(node) for name, node in functions.items() if name in names}


def top_imports(path):
    """モジュールの先頭の段に直に書いた import の名前。if・try や関数の中の物は数えない
    （外でも読めるファイルの書き方なので、Blender だけの物とは見ない）。"""
    try:
        with open(path, encoding="utf-8") as f:
            body = ast.parse(f.read()).body
    except (OSError, SyntaxError, ValueError):
        return set()
    names = set()
    for node in body:
        if isinstance(node, ast.Import):
            names |= {a.name.split(".")[0] for a in node.names}
        elif isinstance(node, ast.ImportFrom) and node.module:
            names.add(node.module.split(".")[0])
    return names


def variant_of(picture):
    """値の 1 行の絵の名前（<変種>_raw.png など）から、変種の名前。"""
    stem = picture[:-4] if picture.endswith(".png") else picture
    for suffix in SUFFIXES:
        if stem.endswith(suffix):
            return stem[:-len(suffix)]
    return stem


def blender_digest(tree, model, kind=None, report=print):
    """tree の model を描かずに組んで、値の並びを返す。Blender の枠を 1 つ取る。kind を渡すと、その物の変種だけを組む。"""
    import render
    import slots

    blender = render.find_blender()
    pool = render._slot_pool()
    held = []
    with tempfile.TemporaryDirectory() as work:
        out = os.path.join(work, "digest.txt")
        env = dict(os.environ, PYTHONUTF8="1", PYTHONDONTWRITEBYTECODE="1", PAK256_SCENE_DIGEST=out, PAK256_BLENDER_DEVICE="cpu",
                   PAK256_SCENE_KIND=kind or "")
        cmd = [blender, "--threads", "2", "-b", "--factory-startup", "--python-exit-code", "1", "--python",
               os.path.join(HERE, "blender", "digest_run.py"), "--", tree, os.path.join(tree, model), work]
        try:
            if pool:
                render_slots, slot_pool = pool
                gate = render_slots.SlotPool(os.path.join(slot_pool.directory, "pak256-gather"), 1)
                held = slots.acquire(slot_pool, gate, low=1, high=1, report=report)
            r = subprocess.run(cmd, env=env, capture_output=True, timeout=TIMEOUT)
        finally:
            slots.release(held)
        log = r.stdout.decode("utf-8", "replace") + r.stderr.decode("utf-8", "replace")
        if r.returncode != 0 or "Traceback" in log:
            raise RuntimeError(f"Blender が失敗した（終了コード {r.returncode}）: {render.exception_line(log) or log[-500:]}")
        with open(out, encoding="utf-8") as f:
            entries = [line.split("\t") for line in f.read().splitlines()]
    if not entries:
        raise RuntimeError("描く所が 1 つも無い")
    return entries


class Scene:
    """1 回の検査の分の、基点の写し・つながり・場面の値。`check(unit)` を単位ごとに呼ぶ。"""

    def __init__(self, root, scripts, keys_of, base=None, digest=None, report=print):
        """scripts は描くスクリプトの全部、keys_of(script) は物ごとに分ける物の名前（分けなければ None）。
        digest(tree, model, kind=None) は値の並び（試験で差し替える。kind は共有のモデルのときだけ渡す）。"""
        self.root, self.keys_of = root, keys_of
        self.base, self.changed = rs.changed_files(root, base)
        files = rs.repo_files(root)
        self.graph = rs.Graph(root, sorted(set(files) | set(self.changed)))
        self.outputs = rs.output_files(set(files) | set(self.changed), scripts)
        self.digest = digest or (lambda tree, model, kind=None: blender_digest(tree, model, kind, report))
        self.cache = {}
        self.lock = threading.RLock()   # 並べて流すとき、基点の写しと値の json を同時に作らない
        # コメントか説明文だけの変更は、描き方の変更にも数えない（#1396）
        self.changed = rs.effective(self.changed, rs.harmless_changes(root, self.base, self.changed))
        self._drawing = self.select_all(scripts) or self.drawing_changed() or ""

    # ---- 描くかどうか ----

    def select_all(self, scripts):
        """--changed が全部を選んだ理由（幅の変更・追えないファイル）があれば、場面を比べずに全部描く。無ければ None（まだ見ていない）。"""
        if "tools/redraw_check.py" in self.changed and rs.widths_changed(self.root, self.base):
            return "NEAR_* の幅が変わった"
        harmless = rs.harmless_changes(self.root, self.base, self.changed)  # ci.env だけが残る
        everything = rs.select(self.graph, scripts, self.changed, self.outputs, harmless)[1]
        return everything[0] if everything else None

    def lost(self, path):
        """消えたか、基点ではモデルだったのに今はモデルでない。"""
        if not os.path.isfile(os.path.join(self.root, path)):
            return True
        if is_model(self.root, path):
            return False
        old = subprocess.run(["git", "show", f"{self.base}:{path}"], cwd=self.root, capture_output=True)
        return old.returncode == 0 and is_model_source(path, old.stdout.decode("utf-8", "replace"))

    def relevant(self, script, closure):
        """変わったファイルのうち、この描くスクリプトに関わる物。"""
        return [p for p in self.changed
                if not p.endswith(".md") and (p in closure or script in self.outputs.get(p, ()))]

    def drawing_changed(self):
        """描き方そのものが変わっていれば、その理由。"""
        for path in self.changed:
            if path in ALWAYS_DRAW:
                return f"描き方のファイルが変わった: {path}"
        if COMMON in self.changed:
            old = subprocess.run(["git", "show", f"{self.base}:{COMMON}"], cwd=self.root, capture_output=True)
            try:
                with open(os.path.join(self.root, COMMON), encoding="utf-8") as f:
                    new = draw_functions(f.read())
                if old.returncode != 0 or draw_functions(old.stdout.decode("utf-8")) != new:
                    return f"{COMMON} の描く設定・描き出しの関数が変わった"
            except (OSError, SyntaxError, ValueError) as error:
                return f"{COMMON} を読めない: {error}"
        return None

    def why_draw(self, unit):
        """描く理由。描かなくてよければ None。"""
        script, _, kind = unit.partition(":")
        if self._drawing:
            return self._drawing
        closure = self.graph.closure(script)
        if self.graph.untraced(closure):
            return "読み方を追いきれないファイルがある"
        models = {p for p in closure if is_model(self.root, p)}
        outer = outer_closure(self.graph, script, models)
        for path in self.relevant(script, closure):
            if self.lost(path):
                return f"ファイルが消えたか、モデルでなくなった: {path}"
            if not path.endswith(".py"):
                return f".py 以外が変わった: {path}"
            if path in outer:
                return f"Blender の外で読むファイルが変わった: {path}"
        if kind:
            folder = os.path.dirname(script)
            others = {f"{folder}/{k}.py" for k in self.keys_of(script) if k != kind}
            models -= others
        if not models:
            return "モデルが見つからない"
        for model in sorted(models):
            if not os.path.isfile(os.path.join(self.root, model)):
                return f"モデルが無くなった: {model}"
            shared = None
            if kind and model != f"{os.path.dirname(script)}/{kind}.py":   # 「物|除く物」（digest_run.kind_variants）
                shared = "|".join([kind] + [k for k in self.keys_of(script) if k.startswith(kind + "_")])
            try:
                old, new = self.both(model, shared)
            except (OSError, RuntimeError, ValueError, subprocess.SubprocessError, tarfile.TarError) as error:
                return f"場面の値を作れない: {model}: {error}"
            if not new or old != new:
                differ = sorted({variant_of(e[0]) for e in set(map(tuple, old)) ^ set(map(tuple, new))})
                return f"場面が違う: {model}（{' '.join(differ[:4])}{' ほか' if len(differ) > 4 else ''}）"
        return None

    # ---- 場面の値 ----

    def both(self, model, kind=None):
        """(基点の値, 今の値)。それぞれ [(絵の名前, 値), ...]。1 回の検査の中では 1 度だけ作る。"""
        if (model, kind) not in self.cache:
            with ThreadPoolExecutor(max_workers=2) as pool:
                old = pool.submit(self.base_digest, model, kind)
                new = pool.submit(self.digest, self.root, model, *([kind] if kind else []))
                self.cache[model, kind] = (old.result(), new.result())
        return self.cache[model, kind]

    def scene_dir(self):
        return os.path.join(self.root, "build", "redraw", "scene")

    def base_digest(self, model, kind=None):
        """基点の写しの値。値の読み方と Blender が同じなら、前の回に取っておいた物を使う。"""
        path = os.path.join(self.scene_dir(), f"{self.base}-{self.tool_key()}.json")
        name = f"{model}:{kind}" if kind else model

        def load():
            try:
                with open(path, encoding="utf-8") as f:
                    return json.load(f)
            except (OSError, ValueError):
                return {}

        with self.lock:
            saved = load()
            tree = None if name in saved else self.base_tree()
        if name not in saved:
            entries = self.digest(tree, model, *([kind] if kind else []))
            with self.lock:
                saved = load()
                saved[name] = entries
                os.makedirs(os.path.dirname(path), exist_ok=True)
                with open(path, "w", encoding="utf-8") as f:
                    json.dump(saved, f)
        return [list(e) for e in saved[name]]

    def tool_key(self):
        """基点の値を使い回せるかを見る値: 値の読み方のファイルと、Blender の実行ファイル。"""
        h = hashlib.sha1()
        for name in ("digest_run.py", "scene_digest.py"):
            with open(os.path.join(HERE, "blender", name), "rb") as f:
                h.update(f.read().replace(b"\r\n", b"\n"))
        blender = os.environ.get("SHEET_BLENDER") or ""
        h.update(blender.encode("utf-8", "surrogateescape"))
        if os.path.isfile(blender):
            h.update(str((os.path.getsize(blender), int(os.path.getmtime(blender)))).encode())
        return h.hexdigest()[:12]

    def prune(self):
        """ほかの基点の写しを消す（1 つ 100MB ほど。値の json は残す）。"""
        if os.path.isdir(self.scene_dir()):
            for name in os.listdir(self.scene_dir()):
                if re.fullmatch(r"[0-9a-f]{40}", name) and name != self.base:
                    shutil.rmtree(os.path.join(self.scene_dir(), name), ignore_errors=True)

    def base_tree(self):
        """基点の写し（build/redraw/scene/<SHA>/）。無ければ git archive で作る。"""
        tree = os.path.join(self.scene_dir(), self.base)
        done = os.path.join(tree, ".done")
        if not os.path.isfile(done):
            self.prune()
            dirs = [d for d in BASE_DIRS if subprocess.run(["git", "cat-file", "-e", f"{self.base}:{d}"], cwd=self.root,
                                                           capture_output=True).returncode == 0]
            r = subprocess.run(["git", "archive", "--format=tar", self.base, "--", *dirs], cwd=self.root, capture_output=True)
            if r.returncode != 0:
                raise RuntimeError(f"git archive が失敗した: {r.stderr.decode('utf-8', 'replace').strip()}")
            with tarfile.open(fileobj=io.BytesIO(r.stdout)) as tar:
                tar.extractall(tree, filter="data")
            open(done, "w").close()
        return tree
