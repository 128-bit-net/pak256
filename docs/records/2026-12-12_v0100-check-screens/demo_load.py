"""MIT License。配布の zip の demo.sve を、zip の中身だけで読んで撮る。

使い方（リポジトリの直下から）: python -X utf8 docs/records/2026-12-12_v0100-check-screens/demo_load.py <demo.sve を save/ に置いた環境の写し> <ポート>
zip の展開先は work/a08/ci/x/pak256。
"""
import shutil
import sys
import time

sys.path.insert(0, "tools")
from game import Game  # noqa: E402

env, port = sys.argv[1], int(sys.argv[2])
work = "work/a08/demo"
with Game(env, "demo", port, work=work, keep=True, rewrite_roads=False, extra_args=["-log", "-debug", "3"],
          pak_dir="work/a08/ci/x/pak256") as g:
    time.sleep(3)
    g.capture("work/a08/demo.png")
shutil.copyfile(f"{work}/simu.log", "work/a08/demo.log")
sys.exit(1 if g.left_over else 0)
