"""#640: 航空のツールバーを撮る（MIT License）。リポジトリの直下で: python -X utf8 shoot640.py <検証環境> <ポート> <出力>"""
import os, sys, time
sys.path.insert(0, "tools")
from game import Game
env, port, out = sys.argv[1], int(sys.argv[2]), os.path.abspath(sys.argv[3])
os.makedirs(out, exist_ok=True)
with Game(env, "flat_512_left_v64", port, work=os.path.join(out, "_w"), simuconf_extra=["show_names = 0"]) as g:
    g.sq("gui.close_all_windows(); gui.click(120, 24); return 1"); time.sleep(1)
    g.sq("gui.click(408, 24); return 1"); time.sleep(2)
    print(g.sq('local r=""; foreach (w in gui.get_windows()) r+=w.bounds.x+","+w.bounds.y+","+w.bounds.w+","+w.bounds.h+" "; return r'))
    g.capture(os.path.join(out, "air_toolbar.png"), keep_mark=True)
