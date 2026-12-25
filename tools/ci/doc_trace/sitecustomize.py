"""検査が開いた、リポジトリの中の文書（.md）を記録する。MIT License。

tools/run_tests.py が、このフォルダを PYTHONPATH の先頭に置いて検査を流す。Python は起動のときに sitecustomize を読むので、
検査が起こした子の Python にも効く（-I・-S・-E で起こした子と、Python でない子には効かない）。
環境変数 PAK256_DOC_TRACE が記録先のファイル。無ければ何も記録しない。
このファイルが隠した元の sitecustomize（Python の配り方によってある）は、続けて読む。
"""
import os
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
        if event != "open" or not isinstance(args[0], (str, bytes, os.PathLike)):
            return
        path = os.fsdecode(args[0])
        if not path.lower().endswith(".md"):
            return
        path = os.path.realpath(path)
        if path.startswith(root) and path not in seen:
            seen.add(path)
            os.write(fd, (path[len(root):].replace(os.sep, "/") + "\n").encode("utf-8"))

    sys.addaudithook(hook)


def _chain():
    """このフォルダを除いた sys.path で、次の sitecustomize を読む。"""
    here = os.path.dirname(os.path.abspath(__file__))
    rest = [p for p in sys.path if os.path.abspath(p or ".") != here]
    spec = PathFinder.find_spec("sitecustomize", rest)
    if spec and spec.loader:
        spec.loader.exec_module(module_from_spec(spec))


_chain()
_install()
