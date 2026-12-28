"""検査が開いたファイルと、中身の一覧を取ったフォルダ（行の頭が D:）を記録する（tools/pick_tests.py --record が使う）。MIT License。

tools/ci/doc_trace/sitecustomize.py の全ファイル版。環境変数 PAK256_DOC_TRACE が記録先（run_tests.run_module が渡し、行の並びにして返す）。
"""
import os
import re
import sys
from importlib.machinery import PathFinder
from importlib.util import module_from_spec


def _install():
    log = os.environ.get("PAK256_DOC_TRACE")
    if not log:
        return
    root = os.path.realpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..")) + os.sep
    seen = set()
    fd = os.open(log, os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o666)

    def hook(event, args):
        if event not in ("open", "os.listdir", "os.scandir") or not args or not isinstance(args[0], (str, bytes, os.PathLike)):
            return
        if event != "open":
            # import と unittest の検査探しの一覧は、足したファイルを当てる元にしない（全部の検査が当たる）
            caller = sys._getframe(1).f_code.co_filename.replace(os.sep, "/")
            if "importlib" in caller or "/unittest/" in caller:
                return
        path = os.path.realpath(os.fsdecode(args[0]))
        if not (path + os.sep).startswith(root):
            return
        rel = path[len(root):].replace(os.sep, "/")
        rel = re.sub(r"__pycache__/([^./]+)\..*\.pyc.*$", r"\1.py", rel)  # import は .pyc を開く
        if event != "open":
            rel = "D:" + (rel or ".")
        if rel not in seen:
            seen.add(rel)
            os.write(fd, (rel + "\n").encode("utf-8"))

    sys.addaudithook(hook)


def _chain():
    """このフォルダと doc_trace を除いた sys.path で、次の sitecustomize を読む。

    検査が中で run_tests.run_module を呼ぶと doc_trace が先になり、そこからここへ来る。doc_trace を除かないと読み合いになる。
    """
    here = os.path.dirname(os.path.abspath(__file__))
    skip = {here, os.path.join(os.path.dirname(here), "doc_trace")}
    rest = [p for p in sys.path if os.path.abspath(p or ".") not in skip]
    spec = PathFinder.find_spec("sitecustomize", rest)
    if spec and spec.loader:
        spec.loader.exec_module(module_from_spec(spec))


_chain()
_install()
