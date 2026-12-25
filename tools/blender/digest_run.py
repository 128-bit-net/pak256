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
KIND_ENV = "PAK256_SCENE_KIND"


def kind_variants(names, spec):
    """その物の変種（と ref）。名前で合う物が無ければ、空（run.py は全部を組む。迷うときは多く比べる）。
    spec は「物|除く物|…」。除く物は、名前がその物で始まる別の物（apartment に対する apartment_gable。その変種は別の単位が比べる）。"""
    kind, *others = spec.split("|")
    picked = [v for v in names if v == "ref" or v.startswith(kind + "_") and not v.startswith(tuple(o + "_" for o in others))]
    return picked if any(v != "ref" for v in picked) else []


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
    variants = []
    kind = os.environ.get(KIND_ENV)
    if kind:   # 物ごとに分けて流すときの、ほかの物とも共有するモデル（足元など）は、その物の変種だけを組む
        sys.path.insert(0, os.path.dirname(model))
        spec = importlib.util.spec_from_file_location("digest_model", model)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        variants = kind_variants(mod.VARIANTS, kind)
    sys.argv = sys.argv[:sys.argv.index("--") + 1] + [model, outdir, *variants]
    runpy.run_path(os.path.join(blender, "run.py"), run_name="__main__")


if __name__ == "__main__":
    main()
