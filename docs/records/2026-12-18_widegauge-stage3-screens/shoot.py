"""広軌 段 3（#656）の車庫・信号・駅を、標準軌と並べてゲームで撮る。MIT License。

使い方（リポジトリの直下から。build/pak は tools/build.py で組んでおく）:
    python -X utf8 docs/records/2026-12-18_widegauge-stage3-screens/shoot.py --env <検証環境> --port <ポート> --out <出力先> [--snow]
場面は wide_stage3_scene.nut。標準軌（pak256_rail）を (OX, OY)、広軌（pak256_wide_rail）を (OX, OY+36) に同じ並びで置き、
それぞれ撮る（<out>/<plain|snow>_<名前>_<std|wide>_z<拡大>.png）。右側通行（drive="right"）。
"""
import argparse
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(REPO, "tools"))
from game import Game  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--env", required=True)
ap.add_argument("--port", type=int, required=True)
ap.add_argument("--out", required=True)
ap.add_argument("--snow", action="store_true")
a = ap.parse_args()
os.makedirs(a.out, exist_ok=True)
OX, OY, Z, tag = (612, 100, 8, "snow") if a.snow else (100, 100, 0, "plain")
SETS = {
    "std": dict(dy=0, way="pak256_rail", wt="wt_rail", depot="pak256_rail_depot", sig="pak256_rail_signal",
                st1="pak256_train_station", st2="pak256_freight_station"),
    "wide": dict(dy=36, way="pak256_wide_rail", wt="wt_maglev", depot="pak256_wide_rail_depot", sig="pak256_wide_signal",
                 st1="pak256_wide_train_station", st2="pak256_wide_freight_station"),
}
# (名前, 中心の x の差, 中心の y の差, 拡大の番号の列)。拡大 3 = 等倍、0 = 2 倍
VIEWS = (("depot", 9, 3, (3, 0)), ("signalew", 4, 14, (3, 0)), ("signalns", 12, 14, (3, 0)),
         ("station", 14, 28, (3, 4)), ("stationclose", 3, 28, (0,)), ("stationns", 22, 28, (3, 0)))
with Game(a.env, "flat_1024_left_3", a.port, drive="right", simuconf_extra=["show_names = 0"]) as g:
    for key, s in SETS.items():
        head = "OX <- %d; OY <- %d; Z <- %d; WAY <- \"%s\"; WT <- %s; DEPOT <- \"%s\"; SIG <- \"%s\"; ST1 <- \"%s\"; ST2 <- \"%s\";\n" % (
            OX, OY + s["dy"], Z, s["way"], s["wt"], s["depot"], s["sig"], s["st1"], s["st2"])
        out = g.sq_file(os.path.join(HERE, "wide_stage3_scene.nut"), head=head, timeout=120)
        print(key, out, flush=True)
    g.settle(30)
    for key, s in SETS.items():
        for name, cx, cy, zooms in VIEWS:
            for zm in zooms:
                p = os.path.join(a.out, "%s_%s_%s_z%d.png" % (tag, name, key, zm))
                g.capture_at(p, OX + cx, OY + s["dy"] + cy, zm)
                print("撮った", p, flush=True)
