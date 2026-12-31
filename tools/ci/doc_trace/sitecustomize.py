"""検査が開いたリポジトリの中の文書（.md）と、書こうとしたリポジトリの中のファイルを記録する。MIT License。

tools/run_tests.py が、このフォルダを PYTHONPATH の先頭に置いて検査を流す。Python は起動のときに sitecustomize を読むので、
検査が起こした子の Python にも効く（-I・-S・-E で起こした子と、Python でない子には効かない）。
環境変数 PAK256_DOC_TRACE が開いた .md の、PAK256_WRITE_TRACE が書こうとしたファイル（書ける形で開く・消す・名前を変える）の記録先。
無いほうは記録しない。Python の外で書く物（git・makeobj など）は記録に出ない。
このファイルが隠した元の sitecustomize（Python の配り方によってある）は、続けて読む。
"""
import os
import sys
from importlib.machinery import PathFinder
from importlib.util import module_from_spec


WRITE = os.O_WRONLY | os.O_RDWR


def _written(event, args):
    """監査の出来事が書き換えるファイル。"""
    if event == "open":
        return args[:1] if isinstance(args[2], int) and args[2] & WRITE else ()
    return args[:2] if event == "os.rename" else args[:1] if event in ("os.remove", "os.truncate") else ()


def _install():
    """記録先のある物だけを記録する監査の口を付ける。"""
    docs, writes = (_recorder(os.environ.get(k)) for k in ("PAK256_DOC_TRACE", "PAK256_WRITE_TRACE"))
    if not docs and not writes:
        return

    def hook(event, args):
        if docs and event == "open" and isinstance(args[0], (str, bytes, os.PathLike)) and os.fsdecode(args[0]).lower().endswith(".md"):
            docs(args[0])
        if writes:
            for path in _written(event, args):
                if isinstance(path, (str, bytes, os.PathLike)) and "__pycache__" not in os.fsdecode(path):
                    writes(path)

    sys.addaudithook(hook)


def _recorder(log):
    """リポジトリの中のパスを、根からの形で log に 1 回ずつ足す関数。log が無ければ None。"""
    if not log:
        return None
    root = os.path.realpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..")) + os.sep
    seen = set()
    fd = os.open(log, os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o666)

    def record(path):
        path = os.path.realpath(os.fsdecode(path))
        if path.startswith(root) and path not in seen:
            seen.add(path)
            os.write(fd, (path[len(root):].replace(os.sep, "/") + "\n").encode("utf-8"))

    return record


def _chain():
    """このフォルダを除いた sys.path で、次の sitecustomize を読む。"""
    here = os.path.dirname(os.path.abspath(__file__))
    rest = [p for p in sys.path if os.path.abspath(p or ".") != here]
    spec = PathFinder.find_spec("sitecustomize", rest)
    if spec and spec.loader:
        spec.loader.exec_module(module_from_spec(spec))


_chain()
_install()
