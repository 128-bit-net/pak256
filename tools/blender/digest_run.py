"""Blender の中で、モデルを描かずに組み、描くはずの 1 枚ごとの場面の値を書き出す入口。MIT License。

    blender -b --python tools/blender/digest_run.py -- <比べる木の根> <モデルの .py> <出力のフォルダ> （値のファイルは環境変数 PAK256_SCENE_DIGEST）

比べる木（基点の写しか今の木）の common.render を「値を 1 行足すだけ」に差し替えてから、その木の run.py を流す。
描き出し（common.render）を通る所は、絵もマスクもタイル番号の絵も、全部そのときの場面の中身が 1 行になる（#1143）。
基点の木にこの仕組みが無くても使えるように、値の読み方（scene_digest.py）は、この入口のある木の物を使う。
"""
import importlib.util
import os
import runpy
import sys

DIGEST_ENV = "PAK256_SCENE_DIGEST"


def main():
    root, model, outdir = sys.argv[sys.argv.index("--") + 1:]
    here = os.path.dirname(os.path.abspath(__file__))
    spec = importlib.util.spec_from_file_location("scene_digest", os.path.join(here, "scene_digest.py"))
    scene_digest = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(scene_digest)
    blender = os.path.join(root, "tools", "blender")
    sys.path[:0] = [blender, os.path.join(root, "tools")]
    import common  # 比べる木の物

    path = os.environ[DIGEST_ENV]

    def record(picture):
        with open(path, "a", encoding="utf-8") as f:
            f.write(f"{os.path.basename(picture)}\t{scene_digest.scene()}\n")

    common.render = record
    sys.argv = sys.argv[:sys.argv.index("--") + 1] + [model, outdir]
    runpy.run_path(os.path.join(blender, "run.py"), run_name="__main__")


main()
