"""#1076 の行き止まりの駅のホームの長さ。python -X utf8 length.py <worktree> <port> <仮の pak>
場面: 終端 P から東へ線路。P が行き止まりの駅（term）か今の駅（norm）、P+1・P+2 は今の駅。付随車 n 両。"""
import os, sys, time

wt, port, pak = sys.argv[1], int(sys.argv[2]), sys.argv[3]
sys.path.insert(0, os.path.join(wt, "tools"))
from game import Game  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
client = os.environ["SIMUTRANS_MCP_CLIENT"]
src = open(os.path.join(HERE, "stations.py"), encoding="utf-8").read()
LIB = src.split("LIB = r'''")[1].split("'''")[0]
code = ""
CASES = [("term", 1), ("term", 2), ("term", 3), ("norm", 1), ("norm", 2), ("norm", 3)]
for i, (kind, n) in enumerate(CASES):
    x, y = 100, 100 + i * 12
    name = "poc_terminal_station" if kind == "term" else "pak256_train_station"
    code += f'out += way({x}, {y}, {x + 24}, {y}, "pak256_rail") + way({x + 9}, {y}, {x + 9}, {y + 2}, "pak256_rail");\n'
    for k, s in ((0, name), (1, "pak256_train_station"), (2, "pak256_train_station")):
        code += f'stop({x + k}, {y}, "{s}");\n'
    for k in (18, 19, 20, 21, 22):
        code += f'stop({x + k}, {y}, "pak256_train_station");\n'
    code += f'depot({x + 9}, {y + 2}, "pak256_rail_depot");\n'
    cars = '["pak256_diesel_loco"' + ', "pak256_railcar_trailer"' * n + "]"
    code += (f'out += "{kind}{n}=" + run({x + 9}, {y + 2}, wt_rail, {cars}, '
             f'[schedule_entry_x(c({x + 20}, {y}), 0, 0), schedule_entry_x(c({x}, {y}), 0, 0)]) + " ";\n')

with Game(os.environ["SIMUTRANS_CHECK"], "flat_1024_left_3", port, client=client, root=wt, extra_paks=(pak,)) as g:
    print(g.sq(LIB + code + "return out;", timeout=90), flush=True)
    g.sq("debug.set_game_speed(32); return 1")
    seen = {}
    end = time.monotonic() + 45
    while time.monotonic() < end:
        for row in g.sq('local s=""; foreach (c in world.get_convoy_list()) { local p=c.get_pos(); s+=c.id+","+p.x+","+p.y+";" } return s').split(";"):
            if row:
                i, x, y = row.split(",")
                h = seen.setdefault(i, [])
                if not h or h[-1] != int(x):
                    h.append(int(x))
        time.sleep(1)
    for i, h in seen.items():
        print("convoy", i, "x:", h[-8:])
    g.dialog("messages")
    time.sleep(1)
    g.capture(os.path.join(HERE, "1076-msg3.png"))
    g.sq("gui.close_all_windows(); return 1")
    for i, (kind, n) in enumerate(CASES[:3]):
        g.capture_at(os.path.join(HERE, f"1076-len{i}.png"), 101, 100 + i * 12, zoom=3)
