"""MIT License。配布の zip の demo.sve を、zip の中身だけで読んで撮り、本体のログを残す。

使い方（リポジトリの直下から）: python -X utf8 docs/records/2026-12-12_v0100-check-screens/demo_load.py <各版の demo.sve を save/demo_<版>.sve に置いた環境の写し> <ポート> <v070 か ci>
zip の展開先は work/a08/<版>/x/pak256（v070 には v0.9.0 の zip を置く）。出力は work/a08/demo_<版>.png と .log。
"""
import shutil
import sys
import time

sys.path.insert(0, "tools")
from game import Game  # noqa: E402

env, port, side = sys.argv[1], int(sys.argv[2]), sys.argv[3]
work = f"work/a08/demo_{side}"
with Game(env, f"demo_{side}", port, work=work, keep=True, rewrite_roads=False, extra_args=["-log", "-debug", "3"],
          pak_dir=f"work/a08/{side}/x/pak256") as g:
    time.sleep(3)
    g.capture(f"work/a08/demo_{side}.png")
shutil.copyfile(f"{work}/simu.log", f"work/a08/demo_{side}.log")
sys.exit(1 if g.left_over else 0)
