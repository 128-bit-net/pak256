"""下見用の入口: tools/blender/run.py を、少ないサンプル・車両のある所だけで流す（残す絵には使わない）。MIT License。"""
import os
import sys

B = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "tools", "blender")
sys.path.insert(0, B)
import common  # noqa: E402

_setup = common.setup


def setup(cell=256, origin_y=192):
    sc = _setup(cell, origin_y, samples=10)
    r = sc.render
    r.use_border = True   # 車両は原点から 110px の内。縦は原点の上 130px・下 70px
    half = 115 / cell
    r.border_min_x, r.border_max_x = max(0.0, 0.5 - half), min(1.0, 0.5 + half)
    r.border_min_y, r.border_max_y = max(0.0, 1 - (origin_y + 75) / cell), min(1.0, 1 - (origin_y - 130) / cell)
    return sc


common.setup = setup
with open(os.path.join(B, "run.py"), encoding="utf-8") as f:
    src = f.read()
exec(compile(src, os.path.join(B, "run.py"), "exec"), {"__name__": "__main__", "__file__": os.path.join(B, "run.py")})
