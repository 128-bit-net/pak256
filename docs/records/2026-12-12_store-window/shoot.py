"""#516: 量販店の画面の撮影（右側通行）。MIT License。

リポジトリの直下で、先に tools/build.py を流してから:
    python -X utf8 docs/records/2026-12-12_store-window/shoot.py <検証環境> <ポート> <出力フォルダ> [pak のフォルダ]
MCP のクライアントは環境変数 MCP_CLIENT（docs/game-check.md）。保存データは flat_512_left_v64 の写し。
温帯の (100,100) と雪の (460,100) に量販店を 1 軒ずつ置き、4 月（夏の絵）に進めて、拡大 3（等倍）・4（縮小）・0（2 倍）で撮る。
直す前を撮るときは、直す前の絵で組んだ pak のフォルダを 4 つ目に渡す。
"""
import os
import sys
import time

sys.path.insert(0, "tools")
from game import Game  # noqa: E402

env, port, out = sys.argv[1], int(sys.argv[2]), os.path.abspath(sys.argv[3])
pak = os.path.abspath(sys.argv[4]) if len(sys.argv) > 4 else None
os.makedirs(out, exist_ok=True)
SPOTS = {"temperate": (100, 100), "snow": (460, 100)}

with Game(env, "flat_512_left_v64", port, drive="right", pak_dir=pak, simuconf_extra=["show_names = 0"]) as g:
    print("city", g.sq("return command_x(tool_add_city).work(player_x(1), coord3d(100,70,0))", player_nr=1), flush=True)
    for name, (x, y) in SPOTS.items():
        r = g.sq(f'return command_x(tool_build_house).work(player_x(1), coord3d({x},{y},0), "00pak256_store")', player_nr=1)
        print(name, r, flush=True)
    g.settle(20)
    g.wait_month(3)  # 4 月（春は夏の絵。保存データは 3 月の冬で、温帯でも雪の屋根になる）
    time.sleep(8)
    print("month", g.month(), flush=True)
    for name, (x, y) in SPOTS.items():
        desc = g.sq(f"local b=square_x({x},{y}).get_ground_tile().find_object(mo_building); return b ? b.get_desc().get_name() : null")
        print(name, desc, flush=True)
        for zoom in (3, 4, 0):
            g.sq(f"gui.set_zoom({zoom}); gui.close_all_windows(); gui.jump(coord3d({x},{y},0)); return 1")
            time.sleep(3)
            g.capture(os.path.join(out, f"{name}_z{zoom}.png"))
