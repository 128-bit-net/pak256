"""まくらぎをタイルの辺の上にそろえた後の画面を、右側通行で撮る（#498）。MIT License。

    python -X utf8 docs/records/2026-12-12_rail-end-ties-screens/shoot.py <検証環境> <出力のフォルダ> <ポート>

tools/build.py の後に、リポジトリの直下で流す。全画面（1600x900）を <出力>/full/ に撮り、飛んだ升を画面の中ほどに置いて
切り抜いた物を <出力>/<場面>.png に置く。どれも 2 倍（拡大 0）。
"""
import os
import sys
import time

from PIL import Image

sys.path.insert(0, "tools")
import game  # noqa: E402

env, out, port = sys.argv[1], sys.argv[2], int(sys.argv[3])
RAIL = "pak256_rail"
os.makedirs(f"{out}/full", exist_ok=True)

with game.Game(env, "flat_512_left_v64", port, drive="right", simuconf_extra=["show_names = 0"]) as g:
    left = g.sq("return settings.get_drive_on_left()")
    print("drive_on_left:", left, flush=True)
    if left != "false":
        raise SystemExit("右側通行になっていない")

    def way(x1, y1, x2, y2, name=RAIL):
        print("way", name, (x1, y1, x2, y2), repr(g.road(x1, y1, x2, y2, way=name)), flush=True)

    way(40, 40, 46, 40)    # 東西の短い線（西と東の行き止まり）
    way(60, 37, 60, 43)    # 南北の短い線（北と南の行き止まり）
    way(70, 40, 76, 46)    # 斜め（両端が行き止まり）
    way(86, 40, 100, 40)   # 分岐の本線
    way(92, 40, 96, 44)    # 分かれる線
    way(96, 44, 100, 44)
    print(g.sq("for (local x = 116; x <= 118; x++) for (local y = 36; y <= 45; y++) "
               "command_x.grid_raise(player_x(0), coord3d(x, y, 0)); return 1"), flush=True)
    way(112, 40, 122, 40)  # 坂と、その先の行き止まり
    way(40, 60, 46, 60, "pak256_rail_elev")  # 高架の行き止まり
    way(70, 60, 76, 66, "pak256_rail_elev")  # 高架の斜め
    time.sleep(2)

    def shot(name, x, y):
        cx, cy = g.jump(x + 1, y + 1, 0)  # 2 倍は 1 升南東へ飛んで、目的の升を画面の中ほどに置く
        cy -= 256
        time.sleep(1.0)
        full = f"{out}/full/{name}.png"
        g.capture(full)
        Image.open(full).crop((cx - 448, cy - 260, cx + 448, cy + 260)).save(f"{out}/{name}.png")
        print("shot", name, flush=True)

    shot("end_w", 41, 40)
    shot("end_e", 45, 40)
    shot("end_n", 60, 38)
    shot("end_s", 60, 42)
    shot("diag_start", 71, 41)
    shot("diag_end", 75, 45)
    shot("switch", 96, 41)
    shot("switch_out", 96, 44)
    shot("slope", 117, 40)
    shot("elev_end", 40, 59)  # 高架は 2 段上に描かれるので、1 升奥へ飛ぶ
    shot("elev_diag", 71, 61)
    print("done", flush=True)
