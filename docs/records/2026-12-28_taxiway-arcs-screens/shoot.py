"""#1467 の本番の画面を撮る（リポジトリの直下で）。MIT License。引数: 場面(day|night|snow) ポート"""
import os
import sys
import time

ROOT = os.getcwd()
sys.path.insert(0, os.path.join(ROOT, "tools"))
from game import Game  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
mode, port = sys.argv[1], int(sys.argv[2])
OUT = os.path.join(ROOT, "work", "1467", mode)
os.makedirs(OUT, exist_ok=True)
SPOTS = {"L_cross": (110, 104), "L_T": (114, 104), "L_corner": (102, 104), "L_double_mouth": (112, 101),
         "L_double_T": (112, 104), "L_apron": (106, 106), "S_cross": (166, 103), "S_T": (171, 103),
         "S_corner": (162, 103), "S_double": (168, 102), "S_mouth": (162, 100)}
with Game(os.environ["GAME_ENV"], "flat_1024_left_3", port, pak_dir=os.path.join(ROOT, "build", "pak"),
          night=(mode == "night"), simuconf_extra=["show_names = 0"]) as g:
    with open(os.path.join(HERE, "scene.nut"), encoding="utf-8") as f:
        print("[scene]", g.sq(f.read(), timeout=120), flush=True)
    g.settle(20)
    if mode == "snow":
        print("[climate]", g.climate(90, 90, 195, 170, "arctic", player_nr=1), flush=True)
        g.settle(5)
    g.sq("debug.set_game_speed(0); return 1")
    if mode == "night":
        print("[night]", g.pause_at_night(110, 104), flush=True)
    rots = range(4) if mode == "day" else range(1)
    for r in rots:
        for k, (x, y) in SPOTS.items():
            g.capture_at(os.path.join(OUT, f"{k}_r{r}.png"), x, y, 3)
        if mode == "day" and r < 3:
            g.sq("gui.click(1511, 24); return 1", player_nr=0)
            time.sleep(3)
    print("[done]", flush=True)
