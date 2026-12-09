"""尾根（1 段・2 段）をまたぐ高架の線路・道路・モノレールと、地上の坂の道を、温暖と雪で撮る（#426 の ②）。MIT License。

使い方（tools/build.py の後、リポジトリの直下で）:
    python -X utf8 docs/records/2026-12-10_ingame-shots-screens/shoot_ridge.py <検証環境> <出力のフォルダ> <ポート>
橋脚（線路・道路）を先に東西に通しで敷き、高架は 1 升ずつ、始点の z を地面の高さにして敷く（道路の高架は、通しで敷くと尾根の升が
抜ける。docs/records/2026-12-10_ingame-shots.md）。敷いた後に、各升の高架の z を数えて、抜けが無いことを確かめる。
環境変数 SCENES（カンマ区切り）で撮る場面を絞れる。
"""
import os
import sys
import time

sys.path.insert(0, "docs/records/2026-12-09_ingame-check-screens")
import lib421  # noqa: E402
from lib421 import SNOW, Shoot, game, paks  # noqa: E402

env, out, port = sys.argv[1], sys.argv[2], int(sys.argv[3])
extra = paks("rail.pak256_rail", "rail.pak256_rail_elev", "rail.pak256_rail_pier",
             "road.pak256_road_city", "road.pak256_road_elev", "road.pak256_road_pier",
             "monorail.pak256_monorail_track", "monorail.pak256_monorail_track_elev")
# (種類, 橋脚, 高架, 道の種類 wt)。橋脚の無い種類は None
KINDS = (("rail", "pak256_rail_pier", "pak256_rail_elev", "wt_rail"),
         ("road", "pak256_road_pier", "pak256_road_elev", "wt_road"),
         ("mono", None, "pak256_monorail_track_elev", "wt_monorail"))
ROW = 14
X0, X1 = 76, 102       # 敷く範囲。尾根は x=88〜90 の 3 列（東西に 2 升）
RIDGE = (88, 90)

with game.Game(env, "flat_512_left_v64", port, extra_paks=extra, drive="right", simuconf_extra=["show_names = 0"]) as g:
    s = Shoot(g, out)
    rows = []
    for dx in (0, SNOW):
        y = 40
        for steps in (1, 2):
            for kind, pier, elev, wt in KINDS:
                rows.append((kind, steps, y))
                s.grid(RIDGE[0] + dx, RIDGE[1] + dx, y - 3, y + 4, times=steps)
                if pier:
                    s.way(pier, X0 + dx, y, X1 + dx, y)
                missing = []
                for x in range(X0, X1):
                    gz = int(s.sq(f"return square_x({x + dx},{y}).get_ground_tile().z", quiet=True))
                    s.sq(f'return command_x(tool_build_way).work(player_x(0), coord3d({x + dx},{y},{gz}), '
                         f'coord3d({x + 1 + dx},{y},{gz}), "{elev}")', quiet=True)
                # 各升の高架の z（地面の高さ + 2 のはず）と、抜け
                zs = []
                for x in range(X0, X1 + 1):
                    zs.append(s.ways_at(x + dx, y, wt).strip() or "-")
                    if zs[-1] == "-":
                        missing.append(x)
                print(f"[{kind} 段={steps} dx={dx}] 高架の z: {' '.join(zs)}", flush=True)
                print(f"[{kind} 段={steps} dx={dx}] 抜けた升: {missing}", flush=True)
                y += ROW
    time.sleep(2)
    for dx_name, dx in (("warm", 0), ("snow", SNOW)):
        for kind, steps, y in rows[:len(rows) // 2]:
            name = f"ridge{steps}_{kind}"
            only = os.environ.get("SCENES")
            if only and name not in only.split(","):
                continue
            for zoom, suffix in ((3, ""), (0, "_2x")):
                s.shoot(f"{name}_{dx_name}{suffix}", 89 + dx, y, zoom)
    print("done")
