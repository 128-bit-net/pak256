"""MIT License。配布の zip の中身だけで 3 場面を置いて走らせ、保存する（2026-12-11_v090-check-screens/make_new.py に、読む zip の指定を足した物）。

使い方（リポジトリの直下から）: python -X utf8 docs/records/2026-12-12_v0100-check-screens/make_new.py <検証環境> <ポート> <land|ship|freight> <v070|ci>
zip の展開先は work/a08/<v070|ci>/x/pak256（名前の v070 は道具の側の決め打ちで、中身は比べる前の版 v0.9.0 の zip を置く）。
"""
import os
import sys
import types

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
rec = os.path.join(ROOT, "docs", "records")
v070 = os.path.join(rec, "2026-12-02_v070-check-screens")
sys.path[:0] = [v070, "tools", "tools/vehicle_check"]
import common  # noqa: E402

setup = open(os.path.join(ROOT, common.SETUP), encoding="utf-8").read()
for a in ("ami_road_depot", "ami_rail_depot"):
    setup = setup.replace(a, a.replace("ami_", "pak256_"))
common.SETUP = os.path.join(ROOT, "work", "setup_new.nut")
os.makedirs(os.path.dirname(common.SETUP), exist_ok=True)
open(common.SETUP, "w", encoding="utf-8").write(setup)
common.SETUP_HEAD = 'local WAY = "pak256_road_city"; local RWAY = "pak256_rail"; '
src = open(os.path.join(v070, "scenes.py"), encoding="utf-8").read().replace("ami_rail_ballast", "pak256_rail")
scenes = types.ModuleType("scenes")
scenes.__file__ = os.path.join(v070, "scenes.py")
exec(compile(src, scenes.__file__, "exec"), scenes.__dict__)
sys.modules["scenes"] = scenes
sys.path.insert(0, os.path.join(rec, "2026-12-03_v080-check-screens"))
import make_save  # noqa: E402

env, port, kind, side = sys.argv[1:5]
sys.argv = ["make_save.py", env, port, kind, side]
make_save.main()
