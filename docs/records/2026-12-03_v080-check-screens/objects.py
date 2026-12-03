"""v0.7.0 の保存データを v0.7.0 と今の zip で読み、地図の物の一覧（車庫・木を含む）を数え、同じ位置の画面を撮る。MIT License。

使い方（リポジトリの直下から。load_save.py の後。環境の写しは work/a08/env_<場面>）:
  python -X utf8 docs/records/2026-12-03_v080-check-screens/objects.py <ポート> <v070 か ci> <land か ship か freight>
数え方は v0.7.0 の記録の common.py の objects。出力は work/a08/objects_<v070 か ci>_<場面>.json と .png。
"""
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "2026-12-02_v070-check-screens"))
sys.path.insert(0, "tools")
from common import objects, shot  # noqa: E402
from game import Game  # noqa: E402

REGION = {"land": (30, 40, 180, 380), "ship": (30, 55, 130, 115), "freight": (90, 115, 215, 160)}
SPOT = {"land": (119, 60, 0), "ship": (74, 104, 0), "freight": (182, 130, 0)}

port, side, kind = int(sys.argv[1]), sys.argv[2], sys.argv[3]
tag = f"objects_{side}_{kind}"
with Game(f"work/a08/env_{kind}", f"v070_{kind}", port, work=f"work/a08/{tag}", rewrite_roads=False,
          simuconf_extra=["show_names = 0"], pak_dir=f"work/a08/{side}/x/pak256") as g:
    x, y, z = SPOT[kind]
    shot(g, x, y, f"work/a08/{tag}.png", z)
    found = objects(g, *REGION[kind])
with open(f"work/a08/{tag}.json", "w", encoding="utf-8") as f:
    json.dump(found, f, ensure_ascii=False, indent=1)
print(tag, len(found), "種類", sum(found.values()), "個")
if g.left_over:
    sys.exit(1)
