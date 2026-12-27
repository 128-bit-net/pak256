"""下見用の入口: tools/blender/run.py を 12 サンプルで、車両のある真ん中だけ流す（残す絵には使わない）。MIT License。"""
import os
import sys

B = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "tools", "blender")
sys.path.insert(0, B)
import common  # noqa: E402

_setup = common.setup


def setup(cell=256, origin_y=192):
    sc = _setup(cell, origin_y, samples=12)
    r = sc.render
    r.use_border, r.use_crop_to_border = True, False
    r.border_min_x, r.border_max_x, r.border_min_y, r.border_max_y = 0.14, 0.86, 0.02, 0.56   # y は下から
    return sc


common.setup = setup
with open(os.path.join(B, "run.py"), encoding="utf-8") as f:
    src = f.read()
exec(compile(src, os.path.join(B, "run.py"), "exec"), {"__name__": "__main__", "__file__": os.path.join(B, "run.py")})
