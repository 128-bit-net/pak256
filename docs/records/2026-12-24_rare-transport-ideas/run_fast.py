"""下見用の入口: tools/blender/run.py を 10 サンプルで流す（案の絵には使わない）。MIT License。"""
import os
import sys

B = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "tools", "blender")
sys.path.insert(0, B)
import common  # noqa: E402

_setup = common.setup
common.setup = lambda cell=256, origin_y=192: _setup(cell, origin_y, samples=10)
with open(os.path.join(B, "run.py"), encoding="utf-8") as f:
    src = f.read()
exec(compile(src, os.path.join(B, "run.py"), "exec"), {"__name__": "__main__", "__file__": os.path.join(B, "run.py")})
