"""#1390 船の道具の窓を撮る台本。MIT License。先に `python -X utf8 tools/build.py` で pak を組む。

    python -X utf8 docs/records/2026-12-27_port-survey-screens/toolbar.py <検証環境> <ポート> [--out work/port-survey/toolbar.png]

画面の上の帯の船のボタン（toolbar[0][7]。x = 360）を押して、道具の窓を開いた画面を撮る。
"""
import argparse
import os
import sys
import time

sys.path.insert(0, "tools")
from game import Game  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("env")
    ap.add_argument("port", type=int)
    ap.add_argument("--out", default="work/port-survey/toolbar.png")
    a = ap.parse_args()
    os.makedirs(os.path.dirname(a.out), exist_ok=True)
    with Game(a.env, "flat_1024_left_3", a.port, drive="right", screensize="1600x900") as g:
        g.sq("gui.close_all_windows(); gui.click(360, 24); return 1")
        time.sleep(3)
        g.capture(a.out, keep_mark=True)


if __name__ == "__main__":
    main()
