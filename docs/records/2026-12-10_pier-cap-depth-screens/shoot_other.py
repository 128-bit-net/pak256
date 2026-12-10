"""#435: 道路の橋脚の頭の梁を、斜め・曲がり・行き止まり・坂（1 段・2 段）で温暖と雪に撮る。MIT License。

使い方（リポジトリの直下で）: python -X utf8 docs/records/2026-12-10_pier-cap-depth-screens/shoot_other.py <検証環境> <出力> <ポート> <pak_infra のフォルダ>
前の pak を撮るときは、6eb3b34 から組んだ build/pak_infra のフォルダを渡す。
"""
import os
import sys
import time

env, out, port, infra = sys.argv[1], sys.argv[2], int(sys.argv[3]), sys.argv[4]
os.environ["INFRA_DIR"] = infra
sys.path.insert(0, os.path.abspath("docs/records/2026-12-10_rail-rest-screens"))
sys.path.insert(0, os.path.abspath("tools"))
from lib371 import SNOW, Shoot, game, paks  # noqa: E402

PIER, ELEV = "pak256_road_pier", "pak256_road_elev"
SETS = (("only", (PIER,), 100), ("elev", (PIER, ELEV), 60))  # 柱だけ・高架を重ねる


def slope_way(s, name, y, x0, x1, r0, r1):
    """台地 r0..r1 をまたぐ道を引く。高架は 1 回で引くと台地の所が敷けないので、台地の前後は 1 升ずつ引く。"""
    points = [x0, x1] if name == PIER else [x0, *range(r0 - 2, r1 + 3), x1]
    spans = list(zip(points, points[1:]))
    if name != PIER:
        spans += [(r0, r1), (r0 - 2, r1 + 2)]  # 台地の上はまとめて引き足さないと抜ける
    for a, b in spans:
        s.way(name, a, y, b, y)


def diag_way(s, name, x, y):
    """(x, y) から (x+6, y+6) への斜め。高架は 1 回で引くと柱と別の升の階段を通るので、柱の升に沿って 1 升ずつ引く。"""
    if name == PIER:
        s.way(name, x, y, x + 6, y + 6)
        return
    found = s.sq(
        f'local r = ""; for (local y = {y}; y <= {y + 6}; y++) for (local x = {x}; x <= {x + 6}; x++) '
        f'{{ local t = tile_x(x,y,0); if (t.is_valid() && t.has_way(wt_monorail)) r += x + ":" + y + " " }} return r', quiet=True)
    cells = [tuple(map(int, c.split(":"))) for c in found.split()]
    for (x1, y1), (x2, y2) in zip(cells, cells[1:]):
        s.way(name, x1, y1, x2, y2)


with game.Game(env, "flat_512_left_v64", port, extra_paks=paks("road.pak256_road_elev", "road.pak256_road_pier",
                                                              "road.pak256_road_bridge"),
               drive="right", simuconf_extra=["show_names = 0"]) as g:
    s = Shoot(g, out)
    for dx in (0, SNOW):
        for tag, names, y in SETS:
            s.grid(88 + dx, 90 + dx, y - 3, y + 4)            # 1 段の尾根
            s.grid(118 + dx, 121 + dx, y - 3, y + 4, times=2)  # 2 段の尾根
            for name in names:
                diag_way(s, name, 46 + dx, y)                  # 斜め（先に敷く）
                s.way(name, 40 + dx, y, 46 + dx, y)            # 曲がりと行き止まり
                slope_way(s, name, y, 80 + dx, 98 + dx, 88 + dx, 90 + dx)     # 1 段の坂
                slope_way(s, name, y, 110 + dx, 130 + dx, 118 + dx, 121 + dx)  # 2 段の坂
            for x, py in ((49, y + 3), (89, y), (119, y)):
                print(tag, dx, (x, py), "pier:", s.ways_at(x + dx, py, "wt_monorail"), "road:", s.ways_at(x + dx, py, "wt_road"))
        for x0, x1, y in ((80, 98, 60), (110, 130, 60)):
            print("elev", dx, (x0, x1), s.sq(
                f'local r = ""; for (local x = {x0 + dx}; x <= {x1 + dx}; x++) {{ local n = 0; '
                f'for (local z = 0; z <= 8; z++) {{ local t = tile_x(x,{y},z); '
                f'if (t.is_valid() && t.has_way(wt_road)) n = 1 }} r += n }} return r', quiet=True), flush=True)
    time.sleep(2)
    for tag, names, y in SETS:
        for name, x, py in (("diag", 49, y + 4), ("curve", 46, y), ("deadend", 40, y), ("slope1", 89, y), ("slope2", 120, y)):
            s.both(f"road_{tag}_{name}", x, py, zooms=((3, ""), (0, "_2x")))
    print("done")
