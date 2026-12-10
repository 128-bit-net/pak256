"""尾根（1 段・2 段）をまたぐ高架の線路・道路・モノレールを、温暖と雪で撮る（#426 の ②）。MIT License。

使い方（tools/build.py の後、リポジトリの直下で）:
    python -X utf8 docs/records/2026-12-10_ingame-shots-screens/shoot_ridge.py <検証環境> <出力のフォルダ> <ポート>
橋脚（線路・道路）を先に敷いてから、高架を通しで敷く。尾根は南北に長くする（y±20）。短いと、高架の道路は尾根をよけて斜めに
回り道する。敷いた後に、各升の高架の z と向きを読んで、まっすぐつながっていることを確かめる。
"""
import sys
import time

sys.path.insert(0, "docs/records/2026-12-10_ingame-shots-screens")
from lib426 import SNOW, Shoot, dirs, game, paks  # noqa: E402

env, out, port = sys.argv[1], sys.argv[2], int(sys.argv[3])
extra = paks("rail.pak256_rail", "rail.pak256_rail_elev", "rail.pak256_rail_pier",
             "road.pak256_road_city", "road.pak256_road_elev", "road.pak256_road_pier",
             "monorail.pak256_monorail_track", "monorail.pak256_monorail_track_elev")
# (種類, 橋脚, 高架, 道の種類)。橋脚の無い種類は None
KINDS = (("rail", "pak256_rail_pier", "pak256_rail_elev", "wt_rail"),
         ("road", "pak256_road_pier", "pak256_road_elev", "wt_road"),
         ("mono", None, "pak256_monorail_track_elev", "wt_monorail"))
ROW, HALF = 60, 20
X0, X1 = 76, 102       # 敷く範囲。尾根は x=88〜90 の格子点（升は 88・89）

with game.Game(env, "flat_512_left_v64", port, extra_paks=extra, drive="right", simuconf_extra=["show_names = 0"]) as g:
    s = Shoot(g, out)
    scenes, bad = [], []
    for dx in (0, SNOW):
        y = 40
        for steps in (1, 2):
            for kind, pier, elev, wt in KINDS:
                s.grid(88 + dx, 90 + dx, y - HALF, y + HALF, times=steps)
                if pier:
                    s.way(pier, X0 + dx, y, X1 + dx, y)
                s.way(elev, X0 + dx, y, X1 + dx, y)
                got = [dirs(s, x + dx, y, wt) for x in range(X0, X1 + 1)]
                print(f"[{kind} 段={steps} dx={dx}] z/向き: {' '.join(v or '-' for v in got)}", flush=True)
                # 両端のほかは、東西につながる（向き 10）
                if not all(v.endswith("/10") for v in got[1:-1]):
                    bad.append((kind, steps, dx))
                if dx == 0:
                    scenes.append((f"ridge{steps}_{kind}", y))
                y += ROW
    time.sleep(2)
    for name, y in scenes:
        s.both(name, 89, y, zooms=((3, ""), (0, "_2x")))
    print("つながっていない場面:", bad)
    print("done")
