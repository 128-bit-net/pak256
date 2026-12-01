"""今の配布の zip で、上の帯の船・道路・線路の道具を開いて撮る。MIT License。

使い方（リポジトリの直下から）: python -X utf8 docs/records/2026-12-01_v060-check-screens/toolbars.py <検証環境> <ポート>
押す x は、起動直後の画面（1600x900）の絵の位置（船 360、道路 264、線路 216）。
"""
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *  # noqa: E402,F401,F403

with Game(sys.argv[1], "flat_512_left_v64", int(sys.argv[2]), work=f"{V}/toolbar", **pak("ci")) as g:
    g.sq("gui.close_all_windows(); return 1")
    for name, x in (("ship", 360), ("rail", 216), ("road", 264), ("tram", 312)):
        g.sq(f"gui.close_all_windows(); gui.click({x}, 24); return 1")
        time.sleep(3)
        g.capture(f"{V}/tool_{name}.png")
if g.left_over:
    sys.exit(1)
