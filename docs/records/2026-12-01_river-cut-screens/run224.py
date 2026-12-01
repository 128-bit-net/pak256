"""#224: 地図の拡大で川を引き、向きの先に川が無い升を数えて撮る。MIT License。

リポジトリの直下で、先に tools/build.py を流してから:
    python -X utf8 docs/records/2026-12-01_river-cut-screens/run224.py <検証環境> <ポート> <出力> [河川の数の「増やす」の回数]
MCP のクライアントは環境変数 MCP_CLIENT（docs/game-check.md）。出力に bad.txt（見つけた升）・river224.sve・画面ができる。
"""
import os
import shutil
import sys
import time

sys.path.insert(0, "tools")
from game import Game  # noqa: E402

env, port, out = sys.argv[1], int(sys.argv[2]), os.path.abspath(sys.argv[3])
SCR = os.path.dirname(os.path.abspath(__file__))
os.makedirs(out, exist_ok=True)


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


terrain = read("tools/vehicle_check/river_terrain.nut")
enlarge = read("tools/vehicle_check/river_enlarge.nut")
scan = read(os.path.join(SCR, "scan224.nut"))

with Game(env, "flat_512_left_v64", port, work=out + "/_w", simuconf_extra=["show_names = 0"]) as g:
    for y0 in range(100, 320, 20):
        g.sq(f"local STEP = 0, Y0 = {y0}, HILL = 0;\n" + terrain, timeout=280)
    print(g.sq("local STEP = 2, Y0 = 0, HILL = 0;\n" + terrain, timeout=280), flush=True)
    for hill in range(12):
        g.sq(f"local STEP = 1, Y0 = 0, HILL = {hill};\n" + terrain, timeout=280)
    print("terrain done", flush=True)
    g.sq("gui.close_all_windows(); return gui.open_dialog_tool(24)")
    for what, n in (("size", 0), ("climate", 0), ("rivers", int(sys.argv[4]) if len(sys.argv) > 4 else 9), ("start", 0)):
        r = g.sq(f'local WHAT = "{what}", N = {n};\n' + enlarge, timeout=280)
        print(what, r, flush=True)
        if r.startswith("no "):
            sys.exit(r)
        time.sleep(1)
    total, rows = 0, []
    for x0 in range(0, 640, 40):
        r = g.sq(f"local X0 = {x0}, X1 = {x0 + 40};\n" + scan, timeout=200)
        parts = [p for p in r.split(";") if p]
        total += int(parts[0].split("=")[1])
        rows += parts[1:]
    print("river tiles", total, "bad", len(rows), flush=True)
    with open(out + "/bad.txt", "w", encoding="utf-8") as f:
        f.write("kind x y z dirs slope desc dir nz nway nslope\n" + "\n".join(rows) + "\n")
    g.sq('world.save_game("river224"); return 1', timeout=120)
    time.sleep(5)
    sve = out + "/_w/save/river224.sve"
    if os.path.isfile(sve):
        shutil.copy(sve, out + "/river224.sve")
        print("saved", flush=True)
    # 撮る: 平らな升の A と B を、離れた物から順に
    done = []
    for row in rows:
        c = row.split()
        kind, x, y, z, slope = c[0], int(c[1]), int(c[2]), int(c[3]), c[5]
        if slope != "0" or any(abs(x - a) + abs(y - b) < 20 for a, b in done):
            continue
        done.append((x, y))
        g.sq(f"gui.set_zoom(3); gui.close_all_windows(); gui.jump(coord3d({x},{y},{z})); return 1")
        time.sleep(1.0)
        g.capture(f"{out}/{kind}_{x}_{y}.png")
        print("shot", row, flush=True)
        if len(done) >= 8:
            break
    if g.left_over:
        sys.exit(1)
