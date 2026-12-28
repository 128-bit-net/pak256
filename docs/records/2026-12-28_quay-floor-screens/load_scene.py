import os, sys, time
sys.path.insert(0, "tools")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from game import Game
import basin
env, port, out, cx, cy = sys.argv[1], int(sys.argv[2]), sys.argv[3], int(sys.argv[4]), int(sys.argv[5])
try:
    with Game(env, "harbor1471", port, drive="right", screensize="2560x1440", lang="ja", simuconf_extra=["show_names = 0"]) as g:
        time.sleep(5)
        print("建物:", g.sq(basin.COUNT.format(x=250, y=130)))
        g.capture_at(out, cx, cy, 3)
finally:
    os.remove(os.path.join(env, "save", "harbor1471.sve"))
