"""配布の zip の demo.sve を -load で読み、直後の画面・設定・編成を出す。MIT License。

使い方（リポジトリの直下から。先に mkenv.py で zip の demo.sve を work/a06/envdemo/ に置く）:
  python -X utf8 docs/records/2026-12-01_v060-check-screens/demo_load.py <ポート>
画像は work/a06/demo_loaded.png、ログは work/a06/logs/demo.log。
"""
import os
import shutil
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *  # noqa: E402,F401,F403

work = f"{V}/demo"
with Game(f"{V}/envdemo", "demo", int(sys.argv[1]), work=work, keep=True, rewrite_roads=False, sound="load",
          extra_args=DEBUG, **pak("ci")) as g:
    g.capture(f"{V}/demo_loaded.png")  # 足りない物の窓があれば映る
    read_setting(g, "demo")
    print("[settings]", g.sq(SETTINGS), flush=True)
    for cid, row in sorted(convoys(g).items()):
        print("[convoy]", cid, row, flush=True)
os.makedirs(f"{V}/logs", exist_ok=True)
shutil.copyfile(f"{work}/simu.log", f"{V}/logs/demo.log")
if g.left_over:
    sys.exit(1)
